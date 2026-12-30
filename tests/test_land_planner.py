"""Pins `deck.py lands` — the measured land swap planner (2026-12-28) — and the two lands the
simulator behind it learned with it (Urborg, Yavimaya).

The gains themselves are Monte Carlo figures on a roster that changes, so what is pinned is
structure: the fast comparison equals a full replay, a land that does more than make mana is
never cut, the retest drops a swap that does not hold, and nothing is written. Oracle text is
real (G-67)."""
import hashlib
import os
import random
import subprocess
import sys

import pytest

import deck as D

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, U, B, R, G = (D._COLOR_BIT[c] for c in "WUBRG")

URBORG = "Each land is a Swamp in addition to its other land types."
DRAGONSKULL = ("This land enters tapped unless you control a Swamp or a Mountain.\n"
               "{T}: Add {B} or {R}.")
BLAZEMIRE = "{T}: Add {B}.\n{T}: Add {R}. Activate only if you control a Swamp or a Mountain."
DELTA = ("{T}, Pay 1 life, Sacrifice this land: Search your library for an Island or Swamp "
         "card, put it onto the battlefield, then shuffle.")
WILDS = ("{T}, Sacrifice this land: Search your library for a basic land card, put it onto "
         "the battlefield tapped, then shuffle.")
CAVES = "This land enters tapped.\nWhen this land enters, you gain 1 life.\n{T}: Add {B} or {R}."
MOOR = ("This land enters tapped. As it enters, choose a color other than black.\n"
        "{T}: Add {B} or one mana of the chosen color.")


def basic(n):
    return D.sim_land_model(n, "", "Basic Land")


def land(n, text, tline="Land"):
    return D.sim_land_model(n, text, tline)


class TestTypeGranters:
    def test_every_land_taps_for_the_granted_colour(self):
        urborg = land("Urborg, Tomb of Yawgmoth", URBORG, "Legendary Land")
        assert urborg["grants"] == B and urborg["free"] == 0
        assert D._sim_mana_masks([urborg, basic("Forest")]) == [B, G | B]
        assert D._sim_mana_masks([basic("Forest")]) == [G]

    def test_it_meets_a_checkland_and_a_gate(self):
        urborg, summit = land("Urborg", URBORG), land("Dragonskull Summit", DRAGONSKULL)
        assert not D._sim_enters_untapped(summit, [basic("Forest")], 2, [])
        assert D._sim_enters_untapped(summit, [urborg], 2, [])
        verge = land("Blazemire Verge", BLAZEMIRE)
        assert D._sim_mana_masks([verge, basic("Forest")])[0] == B
        assert D._sim_mana_masks([verge, urborg])[0] == B | R


class TestFastComparison:
    """`_LandTrial.diff` skips games the swap cannot touch; it must equal replaying them all."""

    REQS = {"a": (2, 2, ((B, 1),)), "b": (3, 3, ((B, 1), (U, 1))), "c": (5, 5, ((U, 2),))}

    @pytest.mark.parametrize("new", [
        basic("Island"), land("Watery Grave", "({T}: Add {U} or {B}.)", "Land — Island Swamp"),
        land("Polluted Delta", DELTA), land("Evolving Wilds", WILDS),
        land("Urborg", URBORG)], ids=lambda m: m["name"])
    @pytest.mark.parametrize("fetches", [0, 3])
    def test_equals_a_full_replay(self, new, fetches):
        models = ([basic("Swamp")] * 8 + [basic("Island")] * 6
                  + [land("Polluted Delta", DELTA)] * fetches + [None] * 23)
        trial = D._LandTrial(self.REQS, commander="b")
        base = trial.play(models, 300, 5)
        slot = random.Random(new["name"]).randrange(14 + fetches)
        changed = list(models)
        changed[slot] = new
        full = trial.play(changed, 300, 5)
        gain, _se, cmd = trial.diff(models, base, {slot: new}, 5)
        assert gain == pytest.approx(100 * (sum(s for s, _ in full) - sum(s for s, _ in base))
                                     / 300)
        assert cmd == pytest.approx(100 * (sum(c for _, c in full) - sum(c for _, c in base))
                                    / 300)

    def test_its_score_is_the_consistency_tempo_mean(self):
        models = [basic("Swamp")] * 9 + [land("Thriving Moor", MOOR)] * 8 + [None] * 23
        got = D._LandTrial(self.REQS).play(models, 400, 11)
        ref = D.simulate_tempo(models, self.REQS, games=400, seed=11)["tempo"]
        assert sum(s for s, _ in got) / 400 == pytest.approx(sum(ref.values()) / 3)


class TestLandExtras:
    @pytest.mark.parametrize("name", [
        "Blood Crypt", "Furycalm Snarl", "Thriving Moor", "Starting Town", "Mana Confluence",
        "Polluted Delta", "Evolving Wilds", "Brokers Hideout", "Dreamroot Cascade",
        "Blazemire Verge", "Battlefield Forge", "Command Tower", "Urborg, Tomb of Yawgmoth",
        "Needleverge Pathway // Pillarverge Pathway", "Gleaming Bastion", "Reflecting Pool"])
    def test_a_land_that_only_makes_mana(self, name):
        assert D.land_extras(D.load_card_data()[name.lower()]["text"]) == ([], None)

    @pytest.mark.parametrize("name, rider", [
        ("Temple of Triumph", "scry"), ("Undercity Sewers", "surveil"),
        ("Bloodfell Caves", "life"), ("Abraded Bluffs", "ping"), ("Raffine's Tower", "cycling")])
    def test_a_small_extra_is_named(self, name, rider):
        assert D.land_extras(D.load_card_data()[name.lower()]["text"]) == ([rider], None)

    @pytest.mark.parametrize("name", [
        "Rogue's Passage", "Sunbaked Canyon", "Cavern of Souls", "Fire Nation Palace",
        "Three Tree City", "Otawara, Soaring City", "Restless Anchorage", "Lotus Field",
        "Plaza of Heroes"])
    def test_a_real_ability_is_quoted(self, name):
        text = D.load_card_data()[name.lower()]["text"]
        other = D.land_extras(text)[1]
        assert other and other in D._REMINDER_RE.sub("", text)


def _reason(land_name, *others, meta=None, **kw):
    cd = D.load_card_data()
    cards = [(1, n, "", "") for n in (land_name, *others)]
    return D.land_keep_reason(land_name, cd, D.land_keep_context(meta or {}, cards, cd), **kw)


class TestKeepReasons:
    def test_a_plain_dual_may_go(self):
        assert _reason("Furycalm Snarl", "Lightning Helix") is None

    def test_protect_header_and_kept_note(self):
        assert "protect" in _reason("Furycalm Snarl", meta={"protect": "Furycalm Snarl"})
        assert "notes" in _reason("Furycalm Snarl",
                                  meta={"notes": "2026-12-01 lands. KEPT: Furycalm Snarl."})
        assert _reason("Furycalm Snarl", meta={"notes": "−Furycalm Snarl measured −0.2."}) is None

    def test_an_artifact_land_is_kept(self):
        # `_primary_type` reads "Artifact Land" as "Land", so the first draft cut two of
        # these out of artifact deck 110.
        assert "artifact" in _reason("Ancient Den")

    def test_a_doubler_must_double_a_LANDS_trigger(self):
        assert "Elesh Norn" in _reason("Bloodfell Caves", "Elesh Norn, Mother of Machines")
        assert "Yarok" in _reason("Undercity Sewers", "Yarok, the Desecrated")
        assert _reason("Bloodfell Caves", "Teysa Karlov") is None      # a creature dying
        assert _reason("Bloodfell Caves", "Panharmonicon") is None     # artifact or creature

    def test_life_is_kept_only_where_the_deck_is_built_on_it(self):
        pay = ["Ajani's Pridemate", "Starscape Cleric", "Fiendish Panda"]
        assert "life gained" in _reason("Bloodfell Caves", *pay)
        assert _reason("Bloodfell Caves", *pay[:2]) is None

    def test_an_untapped_condition_the_simulation_cannot_see(self):
        assert "cannot see" in _reason("Theorix Annex")          # a planeswalker
        assert "cannot see" in _reason("Elven Passage")          # behold an Elf
        # "a Swamp or a MOUNTain" is not a Mount: the simulator reads checklands.
        assert _reason("Dragonskull Summit") is None
        assert _reason("Razortrap Gorge") is None                # 13 life: tapped early

    def test_a_card_counting_the_land_type(self):
        assert "Molten Man" in _reason("Mountain", "Molten Man, Inferno Incarnate")
        assert "Molten Man" in _reason("Blood Crypt", "Molten Man, Inferno Incarnate")
        assert _reason("Swamp", "Molten Man, Inferno Incarnate") is None

    def test_basics_a_fetch_or_gate_needs(self):
        assert "last basic" in _reason("Swamp", basics={"Swamp": 1, "Island": 5}, needs={"B"})
        assert _reason("Swamp", basics={"Swamp": 2, "Island": 5}, needs={"B"}) is None
        assert "searches" in _reason("Swamp", basics={"Swamp": 3}, fetches=3)
        assert _reason("Swamp", basics={"Swamp": 4}, fetches=3) is None

    def test_a_card_that_searches_again_and_again_needs_more_than_one(self):
        # Counted as a single search until 2026-12-29, and not at all without a fetch land.
        threats = "Threats Around Every Corner"
        assert "searches" in _reason("Swamp", threats, basics={"Swamp": 5})
        assert _reason("Swamp", threats, basics={"Swamp": 6}) is None
        assert "searches" in _reason("Swamp", "Planar Engineering", basics={"Swamp": 4})

    def test_a_card_counting_basics_keeps_them_all(self):
        assert "Phylath" in _reason("Swamp", "Phylath, World Sculptor", basics={"Swamp": 20})
        # Domain counts TYPES, which a shockland has too.
        assert _reason("Swamp", "Leyline Binding", basics={"Swamp": 20}) is None


def _ctx(*names, meta=None):
    cd = D.load_card_data()
    return D.land_keep_context(meta or {}, [(1, n, "", "") for n in names], cd)


class TestBasicSearches:
    @pytest.mark.parametrize("name,n", [
        ("Shared Roots", 1), ("Bushwhack", 1), ("Wayfarer's Bauble", 1),
        ("Cycle of Renewal", 2), ("Planar Engineering", 4), ("Point the Way", 3),
        ("Threats Around Every Corner", 5), ("The Earth King", 5),
        ("Koth, Fire of Resistance", 5), ("Journeyer's Kite", 5),
        ("Path to Exile", 0), ("Lightning Helix", 0)])
    def test_how_many_basics_a_card_may_look_for(self, name, n):
        assert D.basic_search_count(D.load_card_data()[name.lower()]["text"]) == n

    def test_a_swap_may_not_leave_a_search_with_nothing_to_find(self):
        wilds, forest = land("Evolving Wilds", WILDS), basic("Forest")
        dual = land("Blazemire Verge", BLAZEMIRE)
        ctx = _ctx("Shared Roots")
        deck = [forest, forest, wilds, dual, None]              # two basics, two searches
        assert D.basic_shortage(deck, ctx) == 0
        assert D.land_swap_refused(deck, 3, wilds, ctx)         # a third search
        assert D.land_swap_refused(deck, 0, dual, ctx)          # one basic fewer
        assert not D.land_swap_refused(deck, 3, forest, ctx)
        # A deck already short may still trade like for like.
        assert not D.land_swap_refused([forest, wilds, wilds], 1, wilds, ctx)


class TestBasicsChange:
    def test_cutting_the_last_card_that_searches_for_a_basic(self):
        """`deck.py lands 129` crashed: the plan cut Prismatic Vista, its only basic search."""
        assert "No card would search" in D._basics_change((12, "one search"), None)

    def test_the_other_cases(self):
        assert D._basics_change(None, None) == ""
        assert D._basics_change((12, "a"), (12, "a")) == ""
        assert D._basics_change((12, "a"), (11, "b")) == "12 → 11. b."


class TestReplayedFetches:
    """A fetch land played again from the graveyard searches again (2026-12-29)."""

    def test_a_drawn_card_counts_less_than_a_commander_and_two_count_once(self):
        ice, szarel = "Icetill Explorer", "Szarel, Genesis Shepherd"
        assert _ctx("Shared Roots")["replay_more"] == 0
        assert _ctx(ice)["replay_more"] == _ctx(ice, "Ancient Greenwarden")["replay_more"] == 2
        assert _ctx(szarel, meta={"commander": szarel})["replay_more"] == 4

    def test_it_counts_only_with_a_fetch_to_replay(self):
        ctx = _ctx("Icetill Explorer")
        assert (D.basic_searches(0, ctx), D.basic_searches(1, ctx)) == (0, 3)
        wilds, forest = land("Evolving Wilds", WILDS), basic("Forest")
        dual = land("Blazemire Verge", BLAZEMIRE)
        deck = [forest, forest, forest, wilds]                  # three basics, three searches
        assert D.land_swap_refused(deck, 0, dual, ctx)
        assert not D.land_swap_refused(deck, 0, dual, _ctx("Lightning Helix"))

    def test_a_true_fetch_is_replayed_too(self):
        delta, swamp = land("Polluted Delta", DELTA), basic("Swamp")
        deck = [delta, swamp, swamp, swamp]
        assert (D._starved_fetches(deck), D._starved_fetches(deck, 4)) == (0, 2)


class TestSwapNotes:
    """`swap` says what the planner would refuse; a hand-typed land swap used to skip it."""

    def _notes(self, cut, add, *names, meta=None):
        cd = D.load_card_data()
        before = [(1, n, "", "") for n in names]
        after = D._cards_after_swap(before, cut, add, ("", ""))
        return D.land_change_notes(meta or {}, before, after, cut, add, cd)

    def test_a_search_left_short(self):
        got = self._notes("Forest", "Llanowar Wastes", "Forest", "Shared Roots")
        assert got[0] == ("⚠ basics: cards here may search for 1, and the deck would run 0 "
                          "(1 now)") and len(got) == 1

    def test_a_spell_that_searches_is_asked_too(self):
        got = self._notes("Lightning Helix", "Planar Engineering", "Forest", "Lightning Helix")
        assert "search for 4" in got[0]

    def test_a_land_that_sacrifices_itself(self):
        names = ("Evolving Wilds", "Forest", "Forest", *TestLandsThatSacrificeThemselves.PAYOFFS)
        got = self._notes("Evolving Wilds", "Llanowar Wastes", *names)
        assert got[-1].startswith("⚠ Evolving Wilds sacrifices itself, and Evolution Sage")
        assert not any("sacrifices" in x for x in self._notes(
            "Evolving Wilds", "Fabled Passage", *names))

    def test_a_land_with_a_real_ability(self):
        got = self._notes("Boseiju, Who Endures", "Llanowar Wastes", "Boseiju, Who Endures")
        assert got and got[0].startswith("ⓘ the land planner would keep Boseiju")

    def test_nothing_to_say(self):
        assert self._notes("Lightning Helix", "Lava Coil", "Lightning Helix", "Forest") == []
        assert self._notes("Llanowar Wastes", "Blooming Marsh", "Llanowar Wastes") == []

    def test_a_basic_leaving_with_enough_left_is_said_quietly(self):
        got = self._notes("Swamp", "Llanowar Wastes", "Swamp", "Forest", "Forest", "Shared Roots")
        assert got[0].startswith("ⓘ basics: 3 → 2. 1 card(s) here search for one")


class TestLandsThatSacrificeThemselves:
    PAYOFFS = ["Evolution Sage", "Ancient Greenwarden", "Titania, Protector of Argoth"]

    def test_three_payoffs_or_the_commander(self):
        assert _ctx(*self.PAYOFFS)["sac_why"]
        assert _ctx(*self.PAYOFFS[:2])["sac_why"] is None
        hamza = "Hamza, Might of the Yathan"
        assert _ctx(hamza)["sac_why"] is None
        assert "Hamza" in _ctx(hamza, meta={"commander": hamza})["sac_why"]

    @pytest.mark.parametrize("name,pays", [
        ("Korvold, Fae-Cursed King", True), ("Icetill Explorer", True),
        ("World Shaper", True), ("Yuma, Proud Protector", True),
        ("Zuran Orb", False),                       # sacrificing a land is its COST
        ("Wrenn and Realmbreaker", False),          # an ultimate's emblem
        ("Sarulf, Realm Eater", False)])            # an opponent's permanent
    def test_what_counts_as_a_payoff(self, name, pays):
        assert (name in _ctx(name)["sac"]) is pays

    def test_only_another_such_land_replaces_one(self):
        wilds, delta = land("Evolving Wilds", WILDS), land("Polluted Delta", DELTA)
        dual, swamp = land("Blazemire Verge", BLAZEMIRE), basic("Swamp")
        deck = [wilds, swamp, swamp, swamp]
        ctx, plain = _ctx(*self.PAYOFFS), _ctx("Lightning Helix")
        assert D.land_swap_refused(deck, 0, dual, ctx)
        assert not D.land_swap_refused(deck, 0, delta, ctx)
        assert not D.land_swap_refused(deck, 0, dual, plain)
        assert not D.land_swap_refused(deck, 0, dual, ctx, allow={"evolving wilds"})

    def test_such_lands_never_crowd_out_the_other_cuts(self):
        wilds, swamp = land("Evolving Wilds", WILDS), basic("Swamp")
        models = [wilds] * 8 + [swamp] * 8
        order = list(range(16))
        assert D._weak_slots(order, models, _ctx("Lightning Helix"), 3) == [0, 1, 2]
        assert D._weak_slots(order, models, _ctx(*self.PAYOFFS), 3) == [8, 9, 10, 0, 1, 2]


@pytest.fixture
def quick(monkeypatch):
    """The whole search on few games: these tests read its rules, not its figures."""
    for k, v in (("_LP_SCREEN", 40), ("_LP_CROSS", 80), ("_LP_FINAL", 160)):
        monkeypatch.setattr(D, k, v)


def _files():
    out = {}
    for base, dirs, names in os.walk(os.path.join(REPO_ROOT, "decks")):
        for n in names:
            with open(os.path.join(base, n), "rb") as fh:
                out[os.path.join(base, n)] = hashlib.sha1(fh.read()).hexdigest()
    with open(D.RECS_CSV, "rb") as fh:
        out["recs"] = hashlib.sha1(fh.read()).hexdigest()
    return out


class TestPlan:
    def test_a_brawl_plan_obeys_its_rules_and_writes_nothing(self, quick):
        d = D.find_deck("98")
        meta, cards = D.parse_deck_file(d["path"])
        cd, before = D.load_card_data(), _files()
        r = D.plan_lands(d, retest_games=400)
        assert r["ok"] and _files() == before
        lock = D.commander_identity_lock(meta, cd)
        have = {D._ms_key(n) for _q, n, _s, _c in cards}
        cuts, adds = [s["cut"] for s in r["swaps"]], [s["add"] for s in r["swaps"]]
        assert not {c for c in cuts if "only another" not in r["kept"].get(c, "only another")}
        nonbasic = [a for a in adds if a.lower() not in D.BASICS]
        assert len(set(nonbasic)) == len(nonbasic)                       # singleton
        assert not {D._ms_key(a) for a in nonbasic} & have
        assert all(D.card_colors(cd[a.lower()]["colors"]) <= lock for a in nonbasic)
        after = D._cards_after_swaps(cards, r["swaps"])
        assert sum(c[0] for c in after) == sum(c[0] for c in cards)

        def short(cs):
            return sum(max(0, f - t) for _n, t, f in D.fetch_target_pressure(cs, cd))
        assert short(after) <= short(cards)     # never adds a fetch with nothing to find

    def test_the_same_answer_twice(self, quick):
        a, b = (D.plan_lands(D.find_deck("1"), max_swaps=2, retest_games=400) for _ in "ab")
        assert [(s["cut"], s["add"], s["gain"]) for s in a["swaps"]] == \
               [(s["cut"], s["add"], s["gain"]) for s in b["swaps"]]

    def test_ownership_filters(self, quick):
        d = D.find_deck("1")
        own = D.plan_lands(d, owned=True, max_swaps=1, retest_games=100)["info"]
        craft = D.plan_lands(d, unowned=True, max_swaps=1, retest_games=100)["info"]
        assert all(i["owned"] is None or i["owned"] > 0 for i in own.values())
        assert all(not i["owned"] for i in craft.values())
        assert not {n for n in own if n.lower() not in D.BASICS} & set(craft)

    def test_keep_and_allow_are_obeyed(self, quick):
        d = D.find_deck("1")
        r = D.plan_lands(d, keep=["Swamp"], allow=["Fire Nation Palace"], max_swaps=2,
                         retest_games=100)
        assert r["kept"]["Swamp"] == "you asked to keep it"
        assert "Fire Nation Palace" not in r["kept"]
        assert "Swamp" not in [s["cut"] for s in r["swaps"]]

    def test_the_retest_drops_a_swap_that_does_not_hold(self, quick, monkeypatch):
        # The search sees real gains; on the retest's own shuffles every swap is worth
        # nothing, which is what a lucky search looks like.
        real, retest = D._LandTrial.diff, D.TEMPO_SEED + 900

        def diff(self, models, base, changes, seed):
            return (0.0, 0.0, 0.0) if seed == retest else real(self, models, base, changes, seed)
        monkeypatch.setattr(D._LandTrial, "diff", diff)
        r = D.plan_lands(D.find_deck("1"), max_swaps=2, retest_games=50)
        assert len(r["dropped"]) == 2 and not r["swaps"] and r["gain"] == 0

    def test_unpriceable_lands_are_left_out_and_named(self, quick):
        r = D.plan_lands(D.find_deck("98"), max_swaps=1, retest_games=100)
        assert {"Lotus Field", "Gemstone Caverns", "Aether Hub"} <= set(r["unpriced"])
        assert not set(r["unpriced"]) & set(r["info"])


class TestPlanRespectsTheDeck:
    def test_a_landfall_deck_keeps_its_fetches(self, quick):
        # Deck 88 before this rule: −Vibrant Cityscape +Brushland.
        d = D.find_deck("88")
        r = D.plan_lands(d, retest_games=200, spells=True)
        cd = D.load_card_data()

        def fetches(n):
            return D._land_model(n, cd, "WUBRG")["fetch"] is not None
        assert r["ctx"]["sac_why"] and any("sacrifices itself" in w for w in r["kept"].values())
        assert all(fetches(s["add"]) for s in r["swaps"] if fetches(s["cut"]))
        assert not any(fetches(g["cut"]) for g in r["spells"])
        have, said = r["basics"]
        assert have == sum(q for q, n, *_ in D.parse_deck_file(d["path"])[1]
                           if n.lower() in D.BASICS)
        assert "Point the Way" in said


class TestSpellsPlayableAsLands:
    """2026-12-29: Bridgeworks Battle and Sink into Stupor were found for deck 125 by hand,
    because every land question read a card by its front face alone."""

    def _face(self, name):
        cd = D.load_card_data()[name.lower()]
        return D.lib.spell_land_text(cd["type"], cd["text"])

    @pytest.mark.parametrize("name, made", [
        ("Sink into Stupor // Soporific Springs", "{U}"),
        ("Bridgeworks Battle", "{G}"),                       # the front name alone resolves too
        ("Stump Stomp // Burnwillow Clearing", "{R} or {G}"),
        ("Jwari Disruption // Jwari Ruins", "{U}")])
    def test_a_modal_card_has_a_land_face(self, name, made):
        assert f"Add {made}." in self._face(name)

    @pytest.mark.parametrize("name", [
        "Ojer Axonil, Deepest Might // Temple of Power",      # transforms on dying
        "Growing Rites of Itlimoc // Itlimoc, Cradle of the Sun",
        "Sidequest: Catch a Fish // Cooking Campsite",        # says it only on the front
        "Needleverge Pathway // Pillarverge Pathway",         # already a land
        "Jidoor, Aristocratic Capital // Overture", "Lightning Helix", "Forest"])
    def test_a_card_that_is_no_choice_of_land_has_none(self, name):
        cd = D.load_card_data().get(name.lower()) or {"type": "Basic Land — Forest", "text": ""}
        assert D.lib.spell_land_text(cd["type"], cd["text"]) == ""

    def test_it_is_a_source_and_a_land_drop_but_not_a_land(self):
        cards = [(8, "Forest", "", ""), (1, "Stump Stomp // Burnwillow Clearing", "", ""),
                 (1, "Bridgeworks Battle // Tanglespan Bridgeworks", "", ""),
                 (1, "Ojer Axonil, Deepest Might // Temple of Power", "", "")]
        src, nlands, total, notes = D.deck_source_profile(cards, {}, {}, D.load_card_data())
        assert (nlands, total) == (8, 11) and (src["G"], src["R"]) == (10, 1)
        assert D.spell_land_count(notes) == 2
        assert [n for _q, n in notes["spell"]] == [
            "Bridgeworks Battle // Tanglespan Bridgeworks (G, tapped unless you pay life)",
            "Stump Stomp // Burnwillow Clearing (R/G, tapped)"]

    def test_the_opening_hand_counts_it_against_screw_and_never_toward_flood(self):
        plain, more = D.opening_land_stats(100, 35), D.opening_land_stats(100, 35, spell_lands=2)
        lands = D.opening_land_stats(100, 37)
        assert more["flood"] == plain["flood"] < lands["flood"]
        assert more["screw"] == lands["screw"] < plain["screw"]
        assert all(more[k] == lands[k] > plain[k] for k in ("hit2", "hit3", "hit4"))
        assert more["keepable"] > lands["keepable"] > plain["keepable"]
        assert more["keepable"] + more["screw"] + more["flood"] == pytest.approx(1)
        assert D._keepable_at(35, 100, 2) == more["keepable"]
        assert D._keepable_at(35, 100) == pytest.approx(plain["keepable"])

    def test_the_two_simulations_read_the_same_card(self):
        cd = D.load_card_data()
        name = "Sink into Stupor // Soporific Springs"
        names, models = D._land_slots([(1, name, "", ""), (1, "Lightning Helix", "", "")], cd, None)
        assert names == [name, None] and models[1] is None
        assert (models[0]["free"], models[0]["enter"], models[0]["spell"]) == (U, "shock", True)
        assert not models[0]["types"]                         # not an Island: it meets no gate

    def test_the_simulation_plays_a_card_that_is_only_a_land_first(self):
        # One land drop, two equal candidates: the colourless extra only the plain land makes
        # shows which was played. The names would pick the spell on their own.
        spell = D._spell_land_model("Zz", "{T}: Add {U}.")
        plain = land("Aa", "{T}: Add {U}.\n{T}: Add {B}.")
        for hand in ([spell, plain], [plain, spell]):
            assert D._sim_play(hand + [None] * 10, {U: 1}, 1) == [U | B]

    def test_it_is_never_proposed_as_a_cut(self):
        assert "also a spell" in _reason("Sink into Stupor // Soporific Springs")

    def test_the_land_recommender_lists_them_apart(self):
        d = D.find_deck("125")
        _m, cards = D.parse_deck_file(d["path"])
        have = {D._ms_key(n) for _q, n, _s, _c in cards}
        res = D.suggest_lands(d, limit=0)
        spells = {p["name"]: p for p in res["spells"]}
        assert "Jwari Disruption // Jwari Ruins" in spells
        assert not {D._ms_key(n) for n in spells} & have      # singleton
        assert all(set(p["produces"]) <= set("UG") for p in spells.values())
        assert not set(spells) & {p["name"] for p in res["picks"]}
        assert not any(p["face"] for p in res["picks"])

    def test_the_plan_prices_a_spell_against_the_land_it_replaces(self, quick, monkeypatch):
        monkeypatch.setattr(D, "LAND_FIT_GAMES", 200)
        d = D.find_deck("125")
        r = D.plan_lands(d, max_swaps=1, retest_games=100, spells=True)
        assert r["spells"] and [g["gain"] for g in r["spells"]] == sorted(
            (g["gain"] for g in r["spells"]), reverse=True)
        named = [p["name"] for g in r["spells"] for p in g["cards"]]
        assert len(named) == len(set(named)) and "Jwari Disruption // Jwari Ruins" in named
        assert not {g["cut"] for g in r["spells"]} & set(r["kept"])
        assert not set(named) & {s["add"] for s in r["swaps"]}
        assert D.plan_lands(d, max_swaps=1, retest_games=100)["spells"] == []


class TestCommandLine:
    @pytest.mark.parametrize("args, said", [
        (["--owned", "--unowned"], "contradict"), (["--max", "0"], "at least 1"),
        (["--keep", "Not A Card Here"], "is not a card in deck")])
    def test_bad_input_is_refused(self, args, said):
        r = subprocess.run([sys.executable, "scripts/deck.py", "lands", "1", *args],
                           capture_output=True, text=True, cwd=REPO_ROOT, timeout=60)
        assert r.returncode == 1 and said in r.stderr
