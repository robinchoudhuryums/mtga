"""Direct tests for deck.py's analysis MODELS — the layer that had none.

These 21 functions were reachable only through their own `cmd_*`, so they were observed
only through printed output. That is thin cover for a model whose failure is a wrong
NUMBER rather than a crash: `deck_quality_vector` is the core of the F10 guard that
`/apply-changes` runs around EVERY swap, and a change to it passed silently unless it
happened to move a tier band far enough for `check_tier` to notice.

Everything here runs against a SYNTHETIC card universe rather than the live CSVs. That is
deliberate: a test asserting "deck 3 has interaction 8" is really a test of the current
roster and starts failing the next time the deck is tuned, which trains people to ignore
it. These assert the model's CONTRACT — that the pieces agree with each other, that a
change in the input moves the output in the right direction — so they keep working as the
collection changes, the same property `check_rankings` was built for.
"""
import argparse

import pytest

import deck


# --------------------------------------------------------------------------- #
# A small, fully-controlled card universe.
# --------------------------------------------------------------------------- #
def _card(name, type_line, text="", colors="", power="", toughness=""):
    return {"name": name, "type": type_line, "text": text, "colors": colors,
            "power": power, "toughness": toughness}


UNIVERSE = {
    # Two unambiguous removal spells -> interaction. One instant, one sorcery, so the
    # speed split in interaction_profile is observable.
    "zap": _card("Zap", "Instant", "Destroy target creature.", "B"),
    "slow zap": _card("Slow Zap", "Sorcery", "Destroy target creature.", "B"),
    # Answers a NONCREATURE permanent — the axis interaction_profile adds over the count.
    "shatter": _card("Shatter", "Instant", "Destroy target artifact or enchantment.", "B"),
    # Repeatable draw -> card advantage (a single cantrip deliberately would not count).
    "arena": _card("Arena", "Enchantment",
                   "At the beginning of your upkeep, you draw a card and you lose 1 life.", "B"),
    "bear": _card("Bear", "Creature — Bear", "", "B", "2", "2"),
    "big bear": _card("Big Bear", "Creature — Bear", "", "B", "5", "5"),
    # Off-colour: identity R in a mono-B deck, and its cost demands R, so it is
    # genuinely UNCASTABLE rather than a hybrid you pay on-colour.
    "red bear": _card("Red Bear", "Creature — Bear", "", "R", "2", "2"),
    # Printed `*` power — card_power returns None and board_power must NOT fold it in
    # as 0 (G-16). Every X-creature and every "power equal to" card is this shape.
    "star bear": _card("Star Bear", "Creature — Bear",
                       "Star Bear's power is equal to the number of cards in your hand.",
                       "B", "*", "3"),
    # Printed ZERO power, which is REAL and common — the BS4-32 trap. It must count as a
    # genuine 0, not read as unknown.
    "zero bear": _card("Zero Bear", "Creature — Bear", "", "B", "0", "4"),
    # A Vehicle is not a creature until crewed, so it is reported apart, never summed in.
    "wagon": _card("Wagon", "Artifact — Vehicle", "Crew 2", "B", "4", "4"),
    # --- nonland mana sources, for uncounted_mana_sources ---
    "dork": _card("Dork", "Creature — Elf Druid", "{T}: Add {B}.", "B", "1", "1"),
    "rock": _card("Rock", "Artifact", "{T}: Add one mana of any color.", ""),
    # An extra MANA cost makes it a filter, not a source on the turn you need the colour
    # — counted but LABELLED, exactly as a land's is (G-35).
    "filter rock": _card("Filter Rock", "Artifact", "{1}, {T}: Add one mana of any color.", ""),
    # "Spend this mana only …" is NOT counted for a land, so it must not be counted here
    # either, or the disclosure would contradict the rule it complements.
    "narrow dork": _card("Narrow Dork", "Creature — Elf Druid",
                         "{T}: Add {B}. Spend this mana only to cast creature spells.",
                         "B", "1", "1"),
    # A GRANTED ability upgrades lands you already count; it is not a new source.
    "grantor": _card("Grantor", "Enchantment",
                     "Lands you control have \"{T}: Add one mana of any color.\"", "B"),
    # A ritual is one-shot, not a source — and an instant/sorcery is excluded by type.
    "ritual": _card("Ritual", "Sorcery", "Add {B}{B}{B}.", "B"),
    # 2026-10-06: the two engines the disclosure was silent on (deck 21) — a Vivid dork
    # whose colour depends on the BOARD, and a grant of a mana ability to CREATURES — plus
    # an ENTERS-triggered one-shot and an ATTACK-triggered recurring source.
    "vivid dork": _card("Vivid Dork", "Creature — Elf Druid",
                        "{T}: For each color among permanents you control, add one mana "
                        "of that color.", "G", "1", "1"),
    "dork lord": _card("Dork Lord", "Enchantment",
                       "Creatures you control have \"{T}: Add one mana of any color.\"", "G"),
    "etb burst": _card("Etb Burst", "Creature — Dragon",
                       "When this creature enters, add four mana in any combination of "
                       "colors.", "R", "4", "4"),
    "attack battery": _card("Attack Battery", "Creature — Human",
                            "Whenever this creature attacks, add {R}.", "R", "2", "2"),
    # Firebending's mana is ALL in reminder text, which every reader strips (2026-10-25).
    "firebender": _card("Firebender", "Creature — Human Soldier",
                        "Menace\nFirebending 1 (Whenever this creature attacks, add {R}. "
                        "This mana lasts until end of combat.)", "R", "2", "3"),
    "swamp": _card("Swamp", "Basic Land — Swamp", "", ""),
    # An any-colour land has COLOURLESS identity, so a count that sums land identity reads
    # it as no source at all — the G-38 holdout in `deck_needs`. Only `deck_source_profile`
    # reads what the land's TEXT produces.
    "prism land": _card("Prism Land", "Land", "{T}: Add one mana of any color.", ""),
}

MANA = {
    "zap": ("{1}{B}", 2), "slow zap": ("{1}{B}", 2), "shatter": ("{1}{B}", 2),
    "arena": ("{2}{B}", 3), "bear": ("{1}{B}", 2), "big bear": ("{4}{B}", 5),
    "red bear": ("{1}{R}", 2), "swamp": ("", 0),
    "star bear": ("{1}{B}", 2), "zero bear": ("{1}{B}", 2), "wagon": ("{2}", 2),
    "dork": ("{B}", 1), "rock": ("{2}", 2), "filter rock": ("{2}", 2),
    "narrow dork": ("{B}", 1), "grantor": ("{1}{B}", 2), "ritual": ("{B}", 1),
    "prism land": ("", 0),
}

META = {
    "zap": {"colors": {"B"}, "synergies": ["removal"]},
    "slow zap": {"colors": {"B"}, "synergies": ["removal"]},
    "shatter": {"colors": {"B"}, "synergies": ["removal"]},
    "arena": {"colors": {"B"}, "synergies": ["card draw"]},
    "bear": {"colors": {"B"}, "synergies": ["Bear"]},
    "big bear": {"colors": {"B"}, "synergies": ["Bear"]},
    "red bear": {"colors": {"R"}, "synergies": ["Bear"]},
    "star bear": {"colors": {"B"}, "synergies": ["Bear"]},
    "zero bear": {"colors": {"B"}, "synergies": ["Bear"]},
    "wagon": {"colors": {"B"}, "synergies": ["artifacts"]},
    "dork": {"colors": {"B"}, "synergies": ["ramp"]},
    "rock": {"colors": set(), "synergies": ["ramp"]},
    "filter rock": {"colors": set(), "synergies": ["ramp"]},
    "narrow dork": {"colors": {"B"}, "synergies": ["ramp"]},
    "grantor": {"colors": {"B"}, "synergies": ["ramp"]},
    "ritual": {"colors": {"B"}, "synergies": ["ramp"]},
    "prism land": {"colors": set(), "synergies": []},
}


@pytest.fixture
def synth(tmp_path, monkeypatch):
    """Build a deck from `lines` against the synthetic universe, with every reference
    table monkeypatched. Returns a factory so each test shapes its own deck."""
    def build(lines, header="#: name: Synth\n#: format: standard\n#: colors: B\n",
              owned=None):
        path = tmp_path / "deck.txt"
        path.write_text(header + "\n" + "\n".join(lines) + "\n", encoding="utf-8")
        qty = {k: 4 for k in UNIVERSE} if owned is None else owned
        monkeypatch.setattr(deck, "load_card_data", lambda: UNIVERSE)
        monkeypatch.setattr(deck, "load_mana", lambda: MANA)
        monkeypatch.setattr(deck, "load_card_meta", lambda: META)
        monkeypatch.setattr(deck, "load_collection", lambda: ({}, {}, qty))
        monkeypatch.setattr(deck, "load_legalities", lambda: {})
        return {"id": "synth", "name": "Synth", "path": str(path),
                "core": "synth", "variant": None}
    return build


# --------------------------------------------------------------------------- #
class TestDeckQualityVector:
    """The F10 guard's core. `/apply-changes` snapshots this before a swap and compares
    after, so a swap that worsens the deck self-catches — which only works if the vector
    actually moves when the deck does."""

    def test_counts_interaction_and_card_advantage(self, synth):
        v = deck.deck_quality_vector(synth(["2 Zap", "1 Arena", "1 Bear", "20 Swamp"]))
        assert v["interaction"] == 2          # quantity-weighted: 2 copies of Zap
        assert v["card_advantage"] == 1

    def test_agrees_with_the_canonical_role_tally(self, synth):
        """Three views used to disagree by +/-1; role_tally is now the single source and
        the vector must not drift from it."""
        d = synth(["2 Zap", "1 Slow Zap", "1 Arena", "1 Bear", "20 Swamp"])
        _, cards = deck.parse_deck_file(d["path"])
        tally = deck.role_tally(cards, UNIVERSE)
        v = deck.deck_quality_vector(d)
        assert v["interaction"] == tally["interaction"]
        assert v["card_advantage"] == tally["card_advantage"]

    def test_buildable_flips_when_the_collection_is_short(self, synth):
        full = synth(["4 Zap", "20 Swamp"])
        assert deck.deck_quality_vector(full)["buildable"] is True
        short = synth(["4 Zap", "20 Swamp"], owned={"zap": 1, "swamp": 4})
        v = deck.deck_quality_vector(short)
        assert v["buildable"] is False and v["short"] == 1

    def test_a_card_absent_from_the_collection_reads_as_missing(self, synth):
        v = deck.deck_quality_vector(synth(["1 Zap", "20 Swamp"], owned={"swamp": 4}))
        assert v["missing"] == 1 and v["buildable"] is False

    def test_an_off_colour_card_is_uncastable(self, synth):
        """Red Bear costs {1}{R} in a mono-B deck — a strict off-colour pip, not a
        hybrid you pay on-colour."""
        v = deck.deck_quality_vector(synth(["1 Red Bear", "20 Swamp"]))
        assert v["uncastable"] == 1

    def test_curve_is_the_average_nonland_mana_value(self, synth):
        # Bear 2 + Big Bear 5 -> 3.5; the 20 Swamps must not drag it toward 0.
        v = deck.deck_quality_vector(synth(["1 Bear", "1 Big Bear", "20 Swamp"]))
        assert v["avg_mv"] == pytest.approx(3.5, abs=0.01)

    def test_early_drops_counts_two_mana_and_below(self, synth):
        v = deck.deck_quality_vector(synth(["3 Bear", "1 Big Bear", "20 Swamp"]))
        assert v["early_drops"] == 3

    def test_creatures_are_quantity_weighted(self, synth):
        v = deck.deck_quality_vector(synth(["3 Bear", "1 Zap", "20 Swamp"]))
        assert v["creatures"] == 3

    def test_the_vector_moves_when_the_deck_does(self, synth):
        """The property /apply-changes actually depends on: swapping a threat for an
        answer must show up as more interaction."""
        before = deck.deck_quality_vector(synth(["2 Bear", "20 Swamp"]))
        after = deck.deck_quality_vector(synth(["1 Bear", "1 Zap", "20 Swamp"]))
        assert after["interaction"] > before["interaction"]


class TestTierGap:
    """`tier --to A` turns the gap into a wildcard-spend plan, so the arithmetic has to
    be right in both directions: what is missing, and when nothing is."""

    def test_a_deck_already_at_the_floor_has_no_gap(self):
        vec = {"interaction": 9, "card_advantage": 4, "uncastable": 0}
        gap = deck.tier_gap(vec, "A")
        assert gap["met"] is True and gap["add_interaction"] == 0

    def test_reports_the_missing_interaction(self):
        vec = {"interaction": 2, "card_advantage": 0, "uncastable": 0}
        gap = deck.tier_gap(vec, "A")
        assert gap["met"] is False and gap["add_interaction"] > 0

    def test_an_uncastable_stray_is_reported_as_a_fix(self):
        """CLAUDE.md: any uncastable stray caps a deck at C, so climbing past it means
        fixing the stray, not adding removal."""
        vec = {"interaction": 9, "card_advantage": 4, "uncastable": 2}
        assert deck.tier_gap(vec, "A")["fix_uncastable"] == 2

    def test_a_lower_target_is_easier_than_a_higher_one(self):
        vec = {"interaction": 3, "card_advantage": 1, "uncastable": 0}
        assert (deck.tier_gap(vec, "B")["add_interaction"]
                <= deck.tier_gap(vec, "A")["add_interaction"])


class TestInteractionProfile:
    """Beyond the raw count: how much of the interaction is instant-speed, and how much
    can answer a noncreature permanent."""

    def _cards(self, *names):
        return [(1, n, None, None) for n in names]

    def test_splits_by_speed(self):
        p = deck.interaction_profile(self._cards("Zap", "Slow Zap"), UNIVERSE)
        assert p["total"] == 2 and p["instant"] == 1 and p["sorcery"] == 1

    def test_flags_an_all_sorcery_suite(self):
        # The flags need total >= 3 before they fire — below that the sample is too
        # small to mean anything, which is the same restraint count_conf shows.
        p = deck.interaction_profile([(3, "Slow Zap", None, None)], UNIVERSE)
        assert p["total"] == 3 and p["instant"] == 0
        assert any("sorcery" in f.lower() for f in p["flags"])

    def test_the_flags_stay_quiet_below_the_sample_floor(self):
        assert deck.interaction_profile([(1, "Slow Zap", None, None)],
                                        UNIVERSE)["flags"] == []

    def test_counts_a_noncreature_answer(self):
        p = deck.interaction_profile(self._cards("Zap", "Shatter"), UNIVERSE)
        assert p["noncreature"] >= 1

    def test_flags_having_no_noncreature_answer(self):
        p = deck.interaction_profile(
            [(2, "Zap", None, None), (2, "Slow Zap", None, None)], UNIVERSE)
        assert p["noncreature"] == 0
        assert any("noncreature" in f.lower() for f in p["flags"])

    def test_an_empty_suite_is_not_an_error(self):
        assert deck.interaction_profile(self._cards("Bear"), UNIVERSE)["total"] == 0

    def test_a_flash_grant_is_disclosed_not_counted(self):
        # Deck 110 (2026-11-30): Gandalf the White lets every artifact answer be cast at
        # instant speed, but only while he is in play, so the count stays put.
        u = dict(UNIVERSE)
        u["gandalf the white"] = {"name": "Gandalf the White",
                                  "type": "Legendary Creature — Avatar Wizard",
                                  "text": "Flash\nYou may cast legendary spells and artifact "
                                          "spells as though they had flash."}
        u["glass casket"] = {"name": "Glass Casket", "type": "Artifact",
                             "text": "When this artifact enters, exile target creature an "
                                     "opponent controls with mana value 3 or less until "
                                     "this artifact leaves the battlefield."}
        p = deck.interaction_profile(
            [(3, "Glass Casket", None, None), (1, "Slow Zap", None, None),
             (1, "Gandalf the White", None, None)], u)
        assert p["instant"] == 0 and p["sorcery"] == 4
        assert p["granted"] == {"Gandalf the White": 3}      # the sorcery is not an artifact
        assert any("Gandalf the White in play" in f for f in p["flags"])

    def test_a_one_turn_flash_spell_is_not_a_grant(self):
        assert deck._flash_grant_classes(
            "You may cast spells this turn as though they had flash. Draw a card.") is None
        assert deck._flash_grant_classes(
            "You may cast aura and equipment spells as though they had flash.") == ["aura", "equipment"]


class TestDeckRoleCounts:
    def test_matches_role_tally(self):
        cards = [(2, "Zap", None, None), (1, "Arena", None, None)]
        i, ca = deck.deck_role_counts(cards, UNIVERSE)
        tally = deck.role_tally(cards, UNIVERSE)
        assert (i, ca) == (tally["interaction"], tally["card_advantage"])

    def test_is_quantity_weighted(self):
        assert deck.deck_role_counts([(3, "Zap", None, None)], UNIVERSE)[0] == 3


class TestLegalityReport:
    """The pure legality engine shared by `legal` (one deck, verbose) and `audit`
    (roster). A disagreement between those two would be invisible without this."""

    def _cards(self, *pairs):
        return [(q, n, None, None) for q, n in pairs]

    def test_a_legal_standard_deck_has_no_problems(self):
        meta = {"format": "standard"}
        rep = deck.legality_report(meta, self._cards((4, "Zap"), (56, "Swamp")),
                                   "standard", {}, carddata=UNIVERSE)
        assert rep["problems"] == []

    def test_flags_a_deck_under_the_size_minimum(self):
        rep = deck.legality_report({"format": "standard"}, self._cards((4, "Zap")),
                                   "standard", {}, carddata=UNIVERSE)
        assert rep["total"] == 4 and rep["min_size"] == 60
        assert any("60" in str(p) or "size" in str(p).lower() for p in rep["problems"])

    def test_flags_more_than_four_copies(self):
        rep = deck.legality_report({"format": "standard"},
                                   self._cards((5, "Zap"), (55, "Swamp")),
                                   "standard", {}, carddata=UNIVERSE)
        assert any("Zap" in str(p) for p in rep["problems"])

    def test_basics_are_exempt_from_the_copy_limit(self):
        """Unlimited basics is the whole reason the limit can't be a blanket rule."""
        rep = deck.legality_report({"format": "standard"},
                                   self._cards((4, "Zap"), (56, "Swamp")),
                                   "standard", {}, carddata=UNIVERSE)
        assert not any("Swamp" in str(p) for p in rep["problems"])

    def test_a_pool_absent_card_is_unverified_not_illegal(self):
        """WIP decks hold craft targets the pool may not carry; treating those as
        illegal would false-flag every work-in-progress list."""
        rep = deck.legality_report({"format": "standard"},
                                   self._cards((4, "Zap"), (56, "Swamp")),
                                   "standard", {}, carddata=UNIVERSE)
        assert not any("Zap" in str(p) for p in rep["problems"])


class TestLegalityCardRulesAndBrawlShape:
    """BS11-01/02/03: a card's own copy-limit text, the EXACT Brawl size, and the
    colour identity of basic lands in a commander deck."""

    CD = {
        "slime": {"name": "Slime", "type": "Sorcery", "colors": "G",
                  "text": "A deck can have any number of cards named Slime."},
        "dwarves": {"name": "Dwarves", "type": "Creature", "colors": "R",
                    "text": "A deck can have up to seven cards named Dwarves."},
        "zap": {"name": "Zap", "type": "Instant", "colors": "G", "text": "Zap."},
        "hero": {"name": "Hero", "type": "Legendary Creature — Human", "colors": "G",
                 "text": ""},
        "forest": {"name": "Forest", "type": "Basic Land — Forest", "colors": "G",
                   "text": ""},
        "mountain": {"name": "Mountain", "type": "Basic Land — Mountain", "colors": "R",
                     "text": ""},
    }

    def _cards(self, *pairs):
        return [(q, n, None, None) for q, n in pairs]

    def test_any_number_named_is_not_capped(self):
        rep = deck.legality_report({}, self._cards((10, "Slime"), (50, "Forest")),
                                   "standard", {}, carddata=self.CD)
        assert rep["problems"] == []

    def test_up_to_seven_named_caps_at_seven(self):
        ok = deck.legality_report({}, self._cards((7, "Dwarves"), (53, "Forest")),
                                  "standard", {}, carddata=self.CD)
        bad = deck.legality_report({}, self._cards((8, "Dwarves"), (52, "Forest")),
                                   "standard", {}, carddata=self.CD)
        assert ok["problems"] == []
        assert any("max 7" in p for p in bad["problems"])

    def test_the_override_also_lifts_singleton(self):
        rep = deck.legality_report({"commander": "Hero"},
                                   self._cards((1, "Hero"), (9, "Slime"), (50, "Forest")),
                                   "Standard Brawl", {}, carddata=self.CD)
        assert not any("Slime" in p for p in rep["problems"])

    def test_a_brawl_deck_over_its_size_is_illegal(self):
        rep = deck.legality_report({"commander": "Hero"},
                                   self._cards((1, "Hero"), (61, "Forest")),
                                   "Standard Brawl", {}, carddata=self.CD)
        assert any("exactly 60" in p for p in rep["problems"])

    def test_a_standard_deck_over_sixty_is_fine(self):
        rep = deck.legality_report({}, self._cards((4, "Zap"), (57, "Forest")),
                                   "standard", {}, carddata=self.CD)
        assert rep["problems"] == []

    def test_an_off_identity_basic_is_flagged_in_brawl(self):
        rep = deck.legality_report({"commander": "Hero"},
                                   self._cards((1, "Hero"), (55, "Forest"), (4, "Mountain")),
                                   "Standard Brawl", {}, carddata=self.CD)
        assert any("Mountain" in p and "identity" in p for p in rep["problems"])
        assert not any("copies" in p for p in rep["problems"])


class TestPureHelpers:
    """Small pure functions with no test at all — cheap to pin, and each one feeds a
    display or a flag someone reads."""

    def test_creature_subtypes_reads_after_the_em_dash(self):
        # NOTE deck.creature_subtypes returns a LIST; lib._creature_subtypes is a
        # separate function returning a SET. Pinning the shape so a caller doing set
        # arithmetic on the wrong one fails here rather than at a call site.
        assert deck.creature_subtypes("Creature — Human Warrior") == ["Human", "Warrior"]

    def test_creature_subtypes_spans_both_faces(self):
        got = set(deck.creature_subtypes("Creature — Human // Creature — Werewolf"))
        assert {"Human", "Werewolf"} <= got

    def test_creature_subtypes_ignores_a_noncreature_line(self):
        assert deck.creature_subtypes("Artifact — Equipment") == []

    def test_deck_status_is_the_lowercased_first_word(self):
        assert deck.deck_status({"status": "Example placeholder"}) == "example"

    def test_deck_status_is_empty_when_unset(self):
        assert deck.deck_status({}) == ""

    def test_context_flags_catches_an_x_cost(self):
        assert deck.context_flags("Deal X damage to any target.", "{X}{R}")

    def test_context_flags_is_empty_for_a_plain_card(self):
        assert deck.context_flags("Destroy target creature.", "{1}{B}") == []

    def test_read_flags_returns_a_list(self):
        assert isinstance(deck.read_flags("Destroy target creature.", "{1}{B}"), list)


class TestEffectRedundancy:
    """The virtual-copies model behind `redundancy`: how many DISTINCT cards provide
    each effect, which is what lets a singleton deck be consistent without duplicates."""

    def test_buckets_distinct_cards_by_effect(self, synth):
        d = synth(["1 Zap", "1 Slow Zap", "1 Shatter", "20 Swamp"])
        buckets = deck.effect_redundancy(d)
        removal = [b for k, b in buckets.items() if "removal" in k.lower()]
        assert removal and max(b["depth"] for b in removal) >= 3

    def test_depth_counts_distinct_cards_not_copies(self, synth):
        """Four copies of one card is ONE virtual copy — the entire point of the model,
        since duplicates don't reduce the variance a singleton deck is fighting."""
        d = synth(["4 Zap", "20 Swamp"])
        buckets = deck.effect_redundancy(d)
        removal = [b for k, b in buckets.items() if "removal" in k.lower()]
        assert removal and max(b["depth"] for b in removal) == 1


class TestDeckNeeds:
    """The STRUCTURAL profile behind `suggest --needs/--ramp/--interaction` — the axes
    the theme model is blind to."""

    def test_reports_an_interaction_shortfall(self, synth):
        needs = deck.deck_needs(synth(["4 Bear", "20 Swamp"]))
        assert needs["interaction"] == 0 and needs["int_short"] > 0

    def test_a_well_defended_deck_is_not_short(self, synth):
        needs = deck.deck_needs(synth(
            ["2 Zap", "2 Slow Zap", "2 Shatter", "1 Bear", "20 Swamp"]))
        assert needs["interaction"] >= 6 and needs["int_short"] == 0

    def test_a_100_card_format_scales_the_interaction_minimum(self, synth):
        """The one COUNT on the needs profile is scaled per 60 like the tier floor: six
        answers clear a 60-card deck's minimum of 5 but not a 100-card deck's 9. Before
        2026-09-29 a Brawl deck read "adequate" here on a 60-card target."""
        hdr = "#: name: Synth\n#: format: Brawl\n#: colors: B\n"
        big = deck.deck_needs(synth(
            ["2 Zap", "2 Slow Zap", "2 Shatter", "54 Bear", "40 Swamp"], header=hdr))
        assert big["int_target"] == 9
        assert 6 <= big["interaction"] < 9 and big["int_short"]

    def test_the_scaling_is_keyed_on_the_format_not_the_count(self, synth):
        """A 61-card Standard deck and a 60-card (Standard) Brawl deck keep the 60-card
        minimum; only a 100-card format scales, the same rule `floor_requirements` uses."""
        std = deck.deck_needs(synth(["2 Zap", "2 Slow Zap", "2 Shatter", "35 Bear", "20 Swamp"]))
        assert std["int_target"] == 5 and not std["int_short"]
        hdr = "#: name: Synth\n#: format: Brawl\n#: colors: B\n"
        b60 = deck.deck_needs(synth(
            ["2 Zap", "2 Slow Zap", "2 Shatter", "34 Bear", "20 Swamp"], header=hdr))
        assert b60["int_target"] == 5
        assert deck._scale_count(7, 100 / 60) == deck.floor_requirements(
            {"floor_scale": 100 / 60}, "A")[0]

    def test_sources_are_the_shared_manabase_count(self, synth):
        """G-38: `deck_needs` summed land colour IDENTITY, so an any-colour land (colourless
        identity) read as NO source while `consistency` counted it — deck 30's `--needs`
        header said G 15 / R 10 / U 12 beside U 13 / R 11 / G 15. It now reads
        `deck_color_sources`, the count `consistency`, `mana` and `suggest --lands` print,
        so the two cannot disagree; `deficit` (which `--ramp` ranks on) follows it."""
        d = synth(["4 Bear", "4 Prism Land", "16 Swamp"])
        needs = deck.deck_needs(d)
        _m, cards = deck.parse_deck_file(d["path"])
        shared = deck.deck_color_sources(cards, deck.load_card_meta(), deck.load_card_data())
        assert needs["sources"]["B"] == 20             # identity-summing read 16
        assert needs["sources"] == {c: shared[c] for c in needs["colors"]}

    def test_a_top_heavy_deck_wants_acceleration(self, synth):
        heavy = deck.deck_needs(synth(["8 Big Bear", "20 Swamp"]))
        light = deck.deck_needs(synth(["8 Bear", "20 Swamp"]))
        assert heavy["avg_mv"] > light["avg_mv"]
        assert heavy["accel"] >= light["accel"]


# --------------------------------------------------------------------------- #
# Pool-backed models. These need a card POOL and a deck DIRECTORY, not just a
# card universe, so they get a second fixture. Same design as check_suggest.py's
# wiring anchor — a synthetic world with the module globals repointed — but its
# cards are chosen to isolate the rarity floor, so reusing that fixture would
# make these tests depend on choices made for a different question.
# --------------------------------------------------------------------------- #
POOL_HEADER = ["Card Name", "Type", "Card Text", "Color(s)", "Synergies",
               "Set Code", "Collector #", "Rarity", "Legalities", "Released"]

# (name, type, text, colors, tags, rarity). Deliberately spans every axis the eight
# pool-backed models read: removal, a mana dork, a dual land, an on-theme body.
POOL_CARDS = [
    ("Pool Zap", "Instant", "Destroy target creature.", "B", "removal", "Common"),
    ("Pool Wrath", "Sorcery", "Destroy all creatures.", "B", "removal", "Rare"),
    ("Pool Dork", "Creature — Elf", "{T}: Add {B}.", "B", "ramp;mana", "Common"),
    ("Pool Rock", "Artifact", "{T}: Add one mana of any color.", "", "ramp;mana", "Uncommon"),
    ("Pool Dual", "Land", "{T}: Add {B} or {G}.", "", "", "Rare"),
    # A land-TYPE fetch, a second whose types a Swamp deck never holds, and a typed dual.
    ("Pool Type Fetch", "Land", "{T}, Pay 1 life, Sacrifice this land: Search your library "
     "for a Swamp or Forest card, put it onto the battlefield, then shuffle.",
     "", "sacrifice; ramp; pay life", "Rare"),
    ("Pool Whiff Fetch", "Land", "{T}, Pay 1 life, Sacrifice this land: Search your library "
     "for a Mountain or Plains card, put it onto the battlefield, then shuffle.",
     "", "sacrifice; ramp; pay life", "Rare"),
    ("Pool Typed Dual", "Land — Swamp Island", "({T}: Add {U} or {B}.)", "UB", "", "Rare"),
    ("Pool Offcolor Land", "Land", "{T}: Add {W} or {U}.", "", "", "Rare"),
    ("Pool Bear", "Creature — Bear", "", "B", "Bear", "Common"),
    ("Pool Counters Guy", "Creature — Elf",
     "When this enters, put a +1/+1 counter on target creature.", "B", "counters", "Uncommon"),
    # Spot removal that is NOT Standard-legal — owned_role_fillers used to offer this,
    # because only its craft-side sibling applied the format check.
    ("Pool Historic Zap", "Instant", "Destroy target creature.", "B", "removal", "Rare"),
    # A double-faced card. `load_card_data` keys a DFC under BOTH its full name and its
    # front face, and both rows carry the same display name — so it printed twice.
    ("Pool Door // Pool Attic", "Enchantment — Room",
     "When you unlock this door, you draw two cards and you lose 2 life.",
     "B", "card draw", "Rare"),
    # A MULTIPLIER, plus a body that FEEDS its axis. Needed for the cuts wiring test:
    # a doubler carries no synergy tags and no functional role, so both halves of the
    # cut score read it as filler unless the multiplier co-signal is actually consulted.
    ("Pool Doubler", "Creature — Wizard",
     "If a triggered ability of a creature you control triggers, that ability "
     "triggers an additional time.", "B", "", "Rare"),
    ("Pool Trigger Body", "Creature — Bear",
     "Whenever this creature attacks, you gain 1 life.", "B", "lifegain", "Common"),
    ("Pool Scaler", "Creature — Horror",
     "Affinity for Bears", "B", "", "Rare"),
]

# Per-card legality overrides; anything unlisted is Standard-legal.
POOL_LEGALITIES = {"pool historic zap": {"historic"}}


@pytest.fixture
def world(tmp_path, monkeypatch):
    """A synthetic pool + deck directory with deck.py's module globals repointed.

    `owned` selects which pool cards the collection holds, so the owned-vs-craft split
    the fillers depend on is controllable rather than inherited from the real library."""
    def build(deck_lines, owned=(), colors="B"):
        pool = tmp_path / "pool.csv"
        import csv as _csv
        with open(pool, "w", newline="", encoding="utf-8") as fh:
            w = _csv.DictWriter(fh, fieldnames=POOL_HEADER)
            w.writeheader()
            for i, (n, ty, tx, col, tags, rar) in enumerate(POOL_CARDS):
                w.writerow({"Card Name": n, "Type": ty, "Card Text": tx,
                            "Color(s)": col or "Colorless", "Synergies": tags,
                            "Set Code": "SYN", "Collector #": str(i), "Rarity": rar,
                            "Legalities": ";".join(
                                sorted(POOL_LEGALITIES.get(n.lower(), {"standard"}))),
                            "Released": "2024-01-01"})
        ddir = tmp_path / "90-synth"
        ddir.mkdir(exist_ok=True)
        (ddir / "deck.txt").write_text(
            f"#: name: Synth\n#: format: Standard\n#: colors: {colors}\n\n"
            + "\n".join(deck_lines) + "\n", encoding="utf-8")

        carddata = {n.lower(): _card(n, ty, tx, col) for n, ty, tx, col, _t, _r in POOL_CARDS}
        # Mirror load_card_data's DFC convention: the full "Front // Back" name AND the
        # front face both resolve, to the SAME display name.
        for n, ty, tx, col, _t, _r in POOL_CARDS:
            if " // " in n:
                carddata[n.split(" // ")[0].lower()] = _card(n, ty, tx, col)
        carddata.update(UNIVERSE)
        cardmeta = {n.lower(): {"colors": set(col) if col else set(),
                                "synergies": [t for t in tags.split(";") if t]}
                    for n, _ty, _tx, col, tags, _r in POOL_CARDS}
        cardmeta.update(META)
        mana = {n.lower(): ("{1}{B}", 2) for n, *_ in POOL_CARDS}
        mana.update(MANA)
        rar = {n.lower(): deck.WC_LETTER[r.lower()] for n, _ty, _tx, _c, _t, r in POOL_CARDS}

        monkeypatch.setattr(deck, "POOL_CSV", str(pool))
        monkeypatch.setattr(deck, "DECKS_DIR", str(tmp_path))
        monkeypatch.setattr(deck, "load_card_data", lambda: carddata)
        monkeypatch.setattr(deck, "load_card_meta", lambda: cardmeta)
        monkeypatch.setattr(deck, "load_mana", lambda: mana)
        monkeypatch.setattr(deck, "load_rarities", lambda: rar)
        monkeypatch.setattr(deck, "load_legalities",
                            lambda: {n.lower(): POOL_LEGALITIES.get(n.lower(), {"standard"})
                                     for n, *_ in POOL_CARDS})
        monkeypatch.setattr(deck, "load_collection",
                            lambda: ({}, {}, {n.lower(): 4 for n in owned}))
        # Repoint the match record too, or `audit_roster` reads the REAL matches.csv
        # and the games-played column stops being hermetic. Left ABSENT by default,
        # which is the healthy state the loader has to degrade to.
        monkeypatch.setattr(deck, "MATCHES_CSV", str(tmp_path / "matches.csv"))
        deck.load_match_counts.cache_clear()
        d = deck.find_deck("90")
        assert d is not None, "synthetic deck did not resolve — harness broken"
        return d
    return build


class TestRoleFillers:
    """`redundancy` proposes virtual copies from these: owned cards fill a thin effect at
    zero wildcard cost, craft targets fill it for wildcards. The split has to be real."""

    def test_owned_fillers_are_limited_to_what_you_own(self, world):
        d = world(["1 Bear", "20 Swamp"], owned=["Pool Zap"])
        names = [r[1] for r in deck.owned_role_fillers(d, {"Removal (spot)"})]
        assert "Pool Zap" in names
        assert "Pool Wrath" not in names        # in the pool, not in the collection

    def test_craft_fillers_are_limited_to_what_you_do_NOT_own(self, world):
        # Pool Wrath is a SWEEPER, not spot removal — "Destroy all creatures" and
        # "Destroy target creature" are different roles, which is the distinction
        # `redundancy` buckets on.
        d = world(["1 Bear", "20 Swamp"], owned=["Pool Zap"])
        names = [r[2] for r in deck.craft_role_fillers(d, {"Sweeper"})]
        assert "Pool Wrath" in names
        assert "Pool Zap" not in names          # owned, so it is not a craft target

    def test_spot_removal_and_a_sweeper_are_different_roles(self, world):
        """Pinning the distinction the filler split depends on."""
        d = world(["1 Bear", "20 Swamp"], owned=["Pool Zap", "Pool Wrath"])
        spot = [r[1] for r in deck.owned_role_fillers(d, {"Removal (spot)"})]
        sweep = [r[1] for r in deck.owned_role_fillers(d, {"Sweeper"})]
        assert "Pool Zap" in spot and "Pool Wrath" not in spot
        assert "Pool Wrath" in sweep

    def test_a_card_already_in_the_deck_is_not_offered(self, world):
        d = world(["1 Pool Zap", "20 Swamp"], owned=["Pool Zap", "Pool Wrath"])
        names = [r[1] for r in deck.owned_role_fillers(d, {"Removal (spot)"})]
        assert "Pool Zap" not in names

    def test_a_maindecked_dfc_is_not_offered_under_its_other_spelling(self, world):
        """BS2-19: carddata keys a DFC under BOTH spellings, and the raw-name in_deck
        filter suppressed only the spelling the deck file used — the other key sailed
        through and the deck was offered its OWN maindecked card as a 0-wildcard
        filler (25 such rows roster-wide at full limit, reaching `tier --to` and
        `redundancy`)."""
        d = world(["1 Pool Door", "20 Swamp"], owned=["Pool Door"])
        names = [r[1] for r in deck.owned_role_fillers(d, {"Card advantage"})]
        assert all("Pool Door" not in n for n in names), names

    def test_an_unowned_maindecked_dfc_is_not_offered_as_a_craft(self, world):
        """The craft sibling has the same join; the owned_qty skip only masks the
        owned case — a WIP craft target already maindecked under its front name was
        offered as a craft for its own deck."""
        d = world(["1 Pool Door", "20 Swamp"], owned=[])
        names = [r[2] for r in deck.craft_role_fillers(d, {"Card advantage"})]
        assert all("Pool Door" not in n for n in names), names

    def test_owned_fillers_exclude_a_card_illegal_in_the_deck_format(self, world):
        """Owning a card is not a licence to play it. `craft_role_fillers` always applied
        the format check and its owned sibling did not, so `tier --to A` printed one list
        labelled format-legal and an unfiltered one directly above it — and offered Deadly
        Dispute, with no Standard legality, to a Standard deck."""
        d = world(["1 Bear", "20 Swamp"], owned=["Pool Zap", "Pool Historic Zap"])
        names = [r[1] for r in deck.owned_role_fillers(d, {"Removal (spot)"})]
        assert "Pool Zap" in names                # Standard-legal, and owned
        assert "Pool Historic Zap" not in names   # owned, but not legal in this format

    def test_owned_fillers_list_a_double_faced_card_once(self, world):
        """`load_card_data` keys a DFC under both its full name and its front face, and
        both rows carry the same display name — so it consumed two lines of a six-line
        list. Exposed by the format filter, but present the whole time."""
        d = world(["1 Bear", "20 Swamp"], owned=["Pool Door"])
        names = [r[1] for r in deck.owned_role_fillers(d, {"Card advantage"})]
        assert names.count("Pool Door // Pool Attic") == 1

    def _doubler_keep(self, world, feeders):
        """Pool Doubler's keep-score in a deck with `feeders` copies of a card that feeds
        its axis. Isolates the multiplier term: the doubler carries no synergy tags, no
        functional role, and no shared creature type with the feeders, so every OTHER
        component of its keep-score is identical across the two decks."""
        lines = ["1 Pool Doubler", "20 Swamp"]
        if feeders:
            lines.insert(1, f"{feeders} Pool Trigger Body")
        rows, *_ = deck.rank_cut_candidates(world(lines))
        return {r[1]: r[0] for r in rows}["Pool Doubler"]

    def test_cuts_consults_the_multiplier_co_signal(self, world):
        """WIRING anchor. `_cuts_multiplier_adj` being bounded and monotonic says nothing
        about whether `rank_cut_candidates` ever CALLS it — and it did not, which is how
        Delney (a doubler with 10 feeders) ranked as the WEAKEST card in deck 46 while
        `suggest-homes`, reading the same primitive, scored it correctly. A doubler has no
        synergy tags and no functional role, so both halves of the cut score read it as
        filler; only the co-signal can tell it apart, and only if it is consulted."""
        # Feeder counts come from the AXIS's own calibration, never a literal. Pool
        # Doubler is a `triggers` doubler, and when that axis was recalibrated (floor
        # 5 -> 20, since its roster MINIMUM is 10) the hardcoded 6 fell below the floor:
        # the anchor then could not tell "not wired" from "correctly zero", which is the
        # bug it exists to catch wearing the fix's clothes.
        floor = deck.doubler_calib("triggers")[0]
        assert self._doubler_keep(world, floor + 5) > self._doubler_keep(world, 0), (
            "rank_cut_candidates is not consulting _cuts_multiplier_adj — a doubler must "
            "be harder to cut in a deck that actually feeds its axis")

    def test_a_doubler_with_nothing_to_double_gets_no_credit(self, world):
        """The other half: ZERO below the AXIS floor, so a doubler in a deck that barely
        feeds its axis stays genuinely cuttable."""
        below = deck.doubler_calib("triggers")[0] - 1
        assert self._doubler_keep(world, below) == self._doubler_keep(world, 0)

    def _scaler_keep(self, world, bodies):
        """Pool Scaler's keep-score in a deck with `bodies` copies of the type its cost
        scales with. Isolates the term: the scaler shares no synergy tag or role with the
        bodies, so every other component of its keep-score is identical."""
        lines = ["1 Pool Scaler", "20 Swamp"]
        if bodies:
            lines.insert(1, f"{bodies} Pool Trigger Body")
        rows, *_ = deck.rank_cut_candidates(world(lines))
        return {r[1]: r[0] for r in rows}["Pool Scaler"]

    def test_cuts_consults_the_cost_scaling_co_signal(self, world):
        """WIRING anchor, the twin of the multiplier one above. A card the deck makes
        CHEAP is not filler — but both halves of the cut score price it at its printed
        cost, so only the co-signal can tell it apart, and only if it is consulted.
        Counts come from the calibration constant, never a literal."""
        n = deck._COST_SCALE_MIN_SOURCES + 6
        assert self._scaler_keep(world, n) > self._scaler_keep(world, 0)

    def test_a_scaler_the_deck_does_not_supply_gets_no_credit(self, world):
        below = deck._COST_SCALE_MIN_SOURCES - 1
        assert self._scaler_keep(world, below) == self._scaler_keep(world, 0)

    def test_functional_theme_options_returns_cards_carrying_the_theme(self, world):
        d = world(["1 Bear", "20 Swamp"], owned=["Pool Counters Guy"])
        names = [r[1] for r in deck.functional_theme_options(d, "counters")]
        assert "Pool Counters Guy" in names


class TestStructuralSuggesters:
    """The NEEDS model — the axes theme-based `suggest` is structurally blind to, since
    it filters candidates to cards sharing a synergy tag and a land rarely has one."""

    def test_suggest_lands_offers_a_land_that_produces_your_colour(self, world):
        d = world(["1 Bear", "20 Swamp"], owned=["Pool Dual", "Pool Offcolor Land"])
        res = deck.suggest_lands(d, owned=True)
        assert res["ok"] is True
        names = [p["name"] for p in res["picks"]]
        assert "Pool Dual" in names               # produces B

    def test_suggest_lands_excludes_an_off_colour_land(self, world):
        """A W/U land fixes nothing in a mono-B deck, so it must not be recommended."""
        d = world(["1 Bear", "20 Swamp"], owned=["Pool Dual", "Pool Offcolor Land"])
        names = [p["name"] for p in deck.suggest_lands(d, owned=True)["picks"]]
        assert "Pool Offcolor Land" not in names

    def test_suggest_lands_offers_a_land_type_fetch(self, world):
        """2026-12-27: the ten true fetch lands print no mana, so the recommender skipped
        them as making nothing. Prod is what the deck's own lands let one reach."""
        d = world(["1 Bear", "1 Pool Typed Dual", "19 Swamp"], colors="UB",
                  owned=["Pool Type Fetch", "Pool Whiff Fetch"])
        by_name = {p["name"]: p for p in deck.suggest_lands(d, limit=0)["picks"]}
        fetch = by_name["Pool Type Fetch"]
        assert fetch["produces"] == "UB" and fetch["finds"] == 20     # the dual gives it {U}
        assert fetch["fix"] == by_name["Pool Typed Dual"]["fix"]      # both untapped, both UB
        assert "Pool Whiff Fetch" not in by_name                      # nothing to find

    def test_a_dual_wins_an_exact_tie_with_a_fetch(self, world):
        d = world(["1 Bear", "1 Pool Typed Dual", "19 Swamp"], colors="UB")
        picks = {p["name"]: (i, p["score"])
                 for i, p in enumerate(deck.suggest_lands(d, limit=0)["picks"])}
        dual, fetch = picks["Pool Typed Dual"], picks["Pool Type Fetch"]
        assert dual[1] > fetch[1] or dual[0] < fetch[0]

    def test_suggest_lands_offers_another_copy_of_a_land_the_deck_runs(self, world):
        """THE RECOMMENDER'S LARGEST BLIND SPOT until 2026-09-20. `suggest` proper must
        skip a card the deck runs (proposing it again is the G-04 `+In` staleness bug) and
        `suggest_lands` inherited that filter verbatim — so it was structurally unable to
        say the thing that fixes most manabases: play a second copy of the untapped dual
        you already run. Standard holds exactly THREE untapped W/U duals; decks 16 and 79
        each ran singletons of all three, and duplicating them was the whole fix for both.
        Roster-wide after the change, 58 of 112 decks' #1 land pick is a duplicate."""
        d = world(["1 Bear", "1 Pool Dual", "19 Swamp"], owned=["Pool Dual"])
        picks = deck.suggest_lands(d, owned=True)["picks"]
        by_name = {p["name"]: p for p in picks}
        assert "Pool Dual" in by_name
        assert by_name["Pool Dual"]["in_deck"] == 1      # labelled, not passed off as new

    def test_suggest_lands_stops_at_the_format_copy_limit(self, world):
        """The only reason left to exclude a land — four is all Standard allows, so a
        fifth is not a recommendation, it is an illegal deck."""
        d = world(["1 Bear", "4 Pool Dual", "16 Swamp"], owned=["Pool Dual"])
        names = [p["name"] for p in deck.suggest_lands(d, owned=True)["picks"]]
        assert "Pool Dual" not in names

    def test_suggest_lands_never_proposes_a_basic(self, world):
        """Basics are unlimited in Arena, so a `+Swamp` row proposes a 25th land rather
        than a card — the same carve-out G-04 makes for the flex block."""
        d = world(["1 Bear", "20 Swamp"], owned=["Pool Dual"])
        names = [p["name"].lower() for p in deck.suggest_lands(d, owned=True)["picks"]]
        assert "swamp" not in names

    def test_suggest_mana_offers_repeatable_sources(self, world):
        d = world(["1 Big Bear", "20 Swamp"], owned=["Pool Dork", "Pool Rock"])
        needs = deck.deck_needs(d)
        names = [r["name"] for r in deck.suggest_mana(d, needs, owned=True)]
        assert "Pool Dork" in names or "Pool Rock" in names

    def test_suggest_mana_does_not_offer_a_creature_with_no_mana_ability(self, world):
        d = world(["1 Big Bear", "20 Swamp"], owned=["Pool Dork", "Pool Bear"])
        needs = deck.deck_needs(d)
        names = [r["name"] for r in deck.suggest_mana(d, needs, owned=True)]
        assert "Pool Bear" not in names

    def test_suggest_interaction_surfaces_removal(self, world):
        d = world(["4 Bear", "20 Swamp"], owned=["Pool Zap", "Pool Wrath"])
        needs = deck.deck_needs(d)
        names = [r["name"] for r in deck.suggest_interaction(d, needs, owned=True)]
        assert "Pool Zap" in names

    def test_suggest_interaction_surfaces_OFF_THEME_removal(self, world):
        """The whole point: theme-`suggest` filters to cards sharing a tag, so removal
        with no shared theme is invisible to it. This path must not do that."""
        d = world(["4 Pool Counters Guy", "20 Swamp"], owned=["Pool Zap"])
        needs = deck.deck_needs(d)
        names = [r["name"] for r in deck.suggest_interaction(d, needs, owned=True)]
        assert "Pool Zap" in names        # shares no theme with a counters deck


class TestRosterWideModels:
    def test_audit_roster_scores_every_deck(self, world):
        world(["1 Bear", "20 Swamp"], owned=["Pool Zap"])
        rows = deck.audit_roster()
        assert len(rows) == 1 and rows[0]["id"] == "90"
        assert rows[0]["verdict"] in ("TUNE", "craft", "review", "ok")
        # Batch E's report-only castability count rides on the same row (`Crv` column).
        assert isinstance(rows[0]["crv"], int) and rows[0]["crv"] >= 0

    def test_audit_roster_agrees_with_audit_deck(self, world):
        """`audit_roster` is a composition of `audit_deck`; the CLI and the dashboard both
        depend on them not diverging."""
        d = world(["1 Bear", "20 Swamp"], owned=["Pool Zap"])
        one = deck.audit_deck(d, by_name_qty=deck.load_collection()[2],
                              carddata=deck.load_card_data(), mana=deck.load_mana(),
                              leg=deck.load_legalities(), cmeta=deck.load_card_meta())
        assert deck.audit_roster()[0]["verdict"] == one["verdict"]

    def test_played_defaults_to_zero_with_no_record(self, world):
        """matches.csv is deliberately NOT an invariant — the project ran without one
        for its whole life — so its absence must be an ordinary zero, never a raise."""
        world(["1 Bear", "20 Swamp"], owned=["Pool Zap"])
        assert deck.load_match_counts() == {}
        assert deck.audit_roster()[0]["played"] == 0

    def _record(self, world, tmp_path, rows, header=None):
        import parse_matches as pm
        d = world(["1 Bear", "20 Swamp"], owned=["Pool Zap"])
        (tmp_path / "matches.csv").write_text(
            ",".join(header or pm.HEADER) + "\n" + "".join(r + "\n" for r in rows),
            encoding="utf-8")
        deck.load_match_counts.cache_clear()
        return d

    def test_played_counts_matches_per_deck(self, world, tmp_path):
        self._record(world, tmp_path, [
            "2026-08-07,m1,90,Arena Deck,guid,Av,Play,W,1,0,Av2,Success",
            "2026-08-07,m2,90,Arena Deck,guid,Av,Play,L,0,1,Av2,Success",
            "2026-08-07,m3,91,Other,guid2,Av,Play,W,1,0,Av2,Success"])
        assert deck.load_match_counts() == {"90": 2, "91": 1}
        assert deck.audit_roster()[0]["played"] == 2

    def test_an_unreadable_result_still_counts_as_played(self, world, tmp_path):
        """It counts ROWS, not results. A match with a mangled Result cell was still
        played, and this column's only job is 'has this deck been tested'."""
        self._record(world, tmp_path, [
            "2026-08-07,m1,90,A,g,Av,Play,,0,0,Av2,Success",
            "2026-08-07,m2,90,A,g,Av,Play,?,0,0,Av2,Success"])
        assert deck.load_match_counts() == {"90": 2}

    def test_a_voided_match_is_not_a_match_played(self, world, tmp_path):
        """The owner voided it (stepped away). The row stays so a re-paste cannot re-add
        it, but it tested nothing — the one thing this column answers."""
        import parse_matches as pm
        self._record(world, tmp_path, [
            "2026-08-07,m1,90,A,g,Av,Play,W,1,0,Av2,Success",
            f"2026-08-07,m2,90,A,g,Av,Play,{pm.VOID},0,1,Av2,Success"])
        assert deck.load_match_counts() == {"90": 1}

    def test_an_unattributed_match_belongs_to_no_deck(self, world, tmp_path):
        self._record(world, tmp_path,
                     ["2026-07-27,m1,,,,Av,Play,L,0,1,Av2,Success"])
        assert deck.load_match_counts() == {}

    def test_a_pre_rename_csv_is_read_through_the_owning_module(self, world, tmp_path):
        """Delegating to `parse_matches.load_matches` rather than a local DictReader is
        what makes the avatar-column migration apply here for free. A second reader
        would have to re-implement it — and would silently not."""
        self._record(world, tmp_path,
                     ["2026-07-27,m1,90,Avatar_X,Play,L,0,1,Avatar_Y,Success"],
                     header=["Date", "Match ID", "Deck", "Course ID", "Event", "Result",
                             "Games Won", "Games Lost", "Opponent Course", "Reason"])
        assert deck.load_match_counts() == {"90": 1}

    def test_the_loader_reads_the_path_the_CACHE_is_watching(self, world, tmp_path):
        """`pm.load_matches()`' default binds MATCHES_CSV at DEFINITION time, so a bare
        call reads the real record forever while `_file_memo` keys on the repointed
        path. The two disagreeing is the stale-cache wiring bug `_file_memo`'s own
        docstring describes — and it made every fixture above pass against live data."""
        self._record(world, tmp_path,
                     ["2026-08-07,m1,90,A,g,Av,Play,W,1,0,Av2,Success"])
        assert deck.load_match_counts() == {"90": 1}
        (tmp_path / "matches.csv").unlink()
        deck.load_match_counts.cache_clear()
        assert deck.load_match_counts() == {}, "read a path the cache is not watching"

    def test_an_UNREADABLE_record_degrades_instead_of_raising(self, world, tmp_path):
        """The absent-file case never reaches the `except` — `load_matches` checks
        os.path.exists and returns []. So the degrade path had no test at all until a
        mutation pass replaced the handler with `raise` and every test stayed green.
        A directory where the CSV should be is the cheap real trigger (IsADirectoryError),
        and standing in for the whole class: an unreadable file, a permission error, a
        parse_matches that fails to import. None of them may take the roster audit down —
        matches.csv is optional data, and `audit` is the roster's triage surface."""
        world(["1 Bear", "20 Swamp"], owned=["Pool Zap"])
        (tmp_path / "matches.csv").mkdir()
        deck.load_match_counts.cache_clear()
        assert deck.load_match_counts() == {}
        assert deck.audit_roster()[0]["played"] == 0      # and the audit still runs

    def test_played_NEVER_reaches_the_verdict(self, world):
        """The load-bearing property. Outcome data at these sample sizes must not
        re-sort a structural triage: 2 games is noise, `--report` refuses to read it,
        and the same restraint keeps the protection axis (G-25) out of `tier_band`."""
        d = world(["1 Bear", "20 Swamp"], owned=["Pool Zap"])
        refs = dict(by_name_qty=deck.load_collection()[2], carddata=deck.load_card_data(),
                    mana=deck.load_mana(), leg=deck.load_legalities(),
                    cmeta=deck.load_card_meta())
        graded = [deck.audit_deck(d, **refs, played=p)
                  for p in ({}, {"90": 1}, {"90": 999})]
        scored = [{k: v for k, v in g.items() if k != "played"} for g in graded]
        assert scored[0] == scored[1] == scored[2]
        assert [g["played"] for g in graded] == [0, 1, 999]

    def test_audit_deck_still_works_without_the_played_kwarg(self, world):
        """build_dashboard.py calls audit_deck with explicit kwargs and does not pass
        this one; a required parameter would have broken the dashboard build."""
        d = world(["1 Bear", "20 Swamp"], owned=["Pool Zap"])
        r = deck.audit_deck(d, by_name_qty=deck.load_collection()[2],
                            carddata=deck.load_card_data(), mana=deck.load_mana(),
                            leg=deck.load_legalities(), cmeta=deck.load_card_meta())
        assert r["played"] == 0 and r["verdict"] in ("TUNE", "craft", "review", "ok")

    def test_an_empty_record_is_reported_as_a_GAP_not_as_zero_play(
            self, world, capsys):
        """A column of dots means either 'never played' or 'no record exists', and only
        one of those is about the decks. Saying which is the difference between a
        finding and a gap — the failure this subsystem already shipped once."""
        world(["1 Bear", "20 Swamp"], owned=["Pool Zap"])
        deck.cmd_audit(argparse.Namespace(flagged=False, by_tier=False))
        out = capsys.readouterr().out
        assert "Pld" in out
        assert "missing RECORD" in out and "not 99 untested decks" not in out.split("Pld")[0]

    def test_a_match_on_an_unknown_deck_id_is_flagged(self, world, tmp_path, capsys):
        """Orphaned counts are invisible in a per-deck table — they would just quietly
        stop appearing when a deck is renamed or deleted."""
        self._record(world, tmp_path, [
            "2026-08-07,m1,90,A,g,Av,Play,W,1,0,Av2,Success",
            "2026-08-07,m2,ZZ9,A,g,Av,Play,L,0,1,Av2,Success"])
        deck.cmd_audit(argparse.Namespace(flagged=False, by_tier=False))
        out = capsys.readouterr().out
        assert "unknown deck id" in out and "ZZ9" in out

    def test_brawl_readiness_reports_distance_per_deck(self, world):
        world(["4 Bear", "20 Swamp"], owned=["Pool Zap"])
        rows = deck.brawl_readiness()
        assert len(rows) == 1
        row = rows[0]
        assert row["id"] == "90" and isinstance(row["distance"], int)

    def test_brawl_readiness_counts_duplicates_as_distance(self, world):
        """Brawl is singleton, so 4 copies of a card is 3 cards to trim — the dominant
        term in 'how far is this from a legal conversion'."""
        world(["4 Bear", "20 Swamp"], owned=["Pool Zap"])
        many = deck.brawl_readiness()[0]
        world(["1 Bear", "20 Swamp"], owned=["Pool Zap"])
        few = deck.brawl_readiness()[0]
        assert many["dup"] > few["dup"]


class TestPoolStaleness:
    """`suggest` warns when the pool's legality snapshot is old. The degrade path matters
    more than the happy one: a missing or malformed sidecar must read as "unknown", not
    crash and not silently report 0 days (which would suppress the warning forever)."""

    def test_reads_the_sidecar(self, tmp_path, monkeypatch):
        import datetime
        stamp = tmp_path / "card-pool.build"
        stamp.write_text((datetime.date.today()
                          - datetime.timedelta(days=5)).isoformat(), encoding="utf-8")
        monkeypatch.setattr(deck, "POOL_BUILD_STAMP", str(stamp))
        assert deck.pool_staleness_days() == 5

    def test_a_missing_sidecar_is_unknown_not_zero(self, tmp_path, monkeypatch):
        monkeypatch.setattr(deck, "POOL_BUILD_STAMP", str(tmp_path / "nope"))
        assert deck.pool_staleness_days() is None

    def test_a_malformed_sidecar_is_unknown_not_a_crash(self, tmp_path, monkeypatch):
        stamp = tmp_path / "card-pool.build"
        stamp.write_text("not a date", encoding="utf-8")
        monkeypatch.setattr(deck, "POOL_BUILD_STAMP", str(stamp))
        assert deck.pool_staleness_days() is None


class TestTierConsistency:
    """The soft roster warning: a claimed `#: tier:` letter two or more bands above the
    tier its measurable vector supports is inflated or stale. Never auto-assigns — it
    only flags a letter to re-grade, since tier is a human judgement."""

    def _deck(self, synth, tier, lines):
        return synth(lines, header=f"#: name: Synth\n#: format: standard\n"
                                   f"#: colors: B\n#: tier: {tier} — synthetic\n")

    def test_an_ungraded_deck_does_not_mismatch(self, synth):
        d = synth(["2 Zap", "20 Swamp"])
        claimed, _implied, mismatch, _msg = deck.tier_consistency(d)
        assert claimed in ("", None) and mismatch is False

    def test_a_wildly_inflated_letter_is_flagged(self, synth):
        """S claimed on a deck with no interaction and no card advantage."""
        d = self._deck(synth, "S", ["8 Bear", "20 Swamp"])
        _claimed, _implied, mismatch, msg = deck.tier_consistency(d)
        assert mismatch is True and msg

    def test_a_defensible_letter_is_not_flagged(self, synth):
        """One band above the floor is fine — that band credits the intangibles the
        metrics can't see, which is why only >=2 bands is reported."""
        d = self._deck(synth, "D", ["8 Bear", "20 Swamp"])
        _claimed, _implied, mismatch, _msg = deck.tier_consistency(d)
        assert mismatch is False


class TestXCostCards:
    """An {X} spell is priced at MV 1 because X counts as 0 off the stack. That is
    correct for castability and cast-on-curve probability, and WRONG as a curve
    reading — it books a card you cast for four as a one-drop. `x_cost_cards` is the
    report-only flag that says so; it must never feed the quality vector, because a
    new term in `tier_band` would silently re-grade the roster."""

    CD = {
        "wildwood scourge": {"type": "Creature — Hydra", "text": "enters with X +1/+1 counters"},
        "bear": {"type": "Creature — Bear", "text": ""},
        "forest": {"type": "Basic Land — Forest", "text": ""},
        "lumbering worldwagon": {"type": "Artifact — Vehicle", "text": ""},
    }
    MANA = {
        "wildwood scourge": ("{X}{G}", 1),
        "bear": ("{1}{G}", 2),
        "lumbering worldwagon": ("{2}{G}", 3),
    }

    @staticmethod
    def _cards(names):
        return [(1, n, "SET", "1") for n in names]

    def test_an_x_spell_is_flagged_with_its_printed_cost(self):
        out = deck.x_cost_cards(self._cards(["Wildwood Scourge", "Bear"]), self.CD, self.MANA)
        assert out == [("Wildwood Scourge", "{X}{G}")]

    def test_a_fixed_cost_card_is_not_flagged(self):
        out = deck.x_cost_cards(self._cards(["Bear", "Lumbering Worldwagon"]), self.CD, self.MANA)
        assert out == []

    def test_lands_and_duplicates_are_excluded(self):
        """A land has no curve slot, and a 4-of should report once, not four times."""
        cards = self._cards(["Wildwood Scourge", "Wildwood Scourge", "Forest"])
        assert deck.x_cost_cards(cards, self.CD, self.MANA) == [("Wildwood Scourge", "{X}{G}")]

    def test_the_flag_does_not_reach_the_quality_vector(self):
        """Report-only by design — `tier_band` must not see it (see the protection axis)."""
        import inspect
        src = inspect.getsource(deck.deck_quality_vector) + inspect.getsource(deck.tier_band)
        assert "x_cost_cards" not in src


class TestQualityVectorOwnership:
    """BS2-22: deck_quality_vector compared ownership per LINE, the exact bug
    cmd_list records as fixed and cmd_check aggregates against — a card split
    across two printing lines read buildable while `check` said short, and
    preflight folds `buildable` into its READY/BLOCKED verdict."""

    def test_a_card_split_across_lines_compares_its_total(self, world):
        # 3 + 2 = 5 needed against 4 owned: per-line (4>=3, 4>=2) read buildable.
        d = world(["3 Pool Zap", "2 Pool Zap", "20 Swamp"], owned=["Pool Zap"])
        vec = deck.deck_quality_vector(d)
        assert vec["buildable"] is False

    def test_an_unsplit_deck_is_unchanged(self, world):
        d = world(["4 Pool Zap", "20 Swamp"], owned=["Pool Zap"])
        assert deck.deck_quality_vector(d)["buildable"] is True


class TestBatch4Corrections:
    """Batch 4's small correctness set — each a documented rule applied in one place and
    not another, so the failure is two surfaces disagreeing rather than a crash."""

    def test_power_threshold_counts_a_printed_zero(self):
        """BS4-32: `card_power(...) or -1` collapses a printed 0 to unknown. Every
        X-creature is 0/0, so a "power 0 or greater" gate must still count them — and the
        idiom sat in the very function G-16 documents the rule for."""
        cd = {
            "zero body": {"name": "Zero Body", "type": "Creature — Elemental",
                          "text": "", "power": "0", "toughness": "0"},
            "payoff": {"name": "Payoff", "type": "Enchantment",
                       "text": "Whenever a creature you control with power 0 or greater "
                               "enters, draw a card.", "power": "", "toughness": ""},
        }
        cards = [(1, "Zero Body", "TST", "1"), (1, "Payoff", "TST", "2")]
        flags = deck.power_threshold_flags(cards, cd)
        # The 0/0 body MEETS a 0-bar, so the payoff must NOT be reported as under-supported.
        assert all(f[0] != "Payoff" for f in flags), flags

    def test_deck_shape_does_not_call_a_creatureless_deck_TALL(self):
        """BS4-33: the `creatures <= 14` nudge fired unconditionally, so a 0-creature
        spells deck scored tall 2 and printed "TALL — few bodies, effects that scale one
        creature UP" with an EMPTY tall-cards list. The honest verdict was unreachable."""
        shape = deck.deck_shape([], {}, {})
        assert shape["creatures"] == 0
        assert "TALL" not in shape["axis"]
        assert shape["axis"] == "no board-growth axis"


class TestTaggerSeesTypesTheCardOnlyTALKSAbout:
    """Two holes of one family, both found by a card returning NO home at all.

    `_TRIBAL_PAYOFF_RES` demanded `search your library for a X card`, so Last Light of
    Durin's Day — "search your hand and/or library for a Dragon card" — carried no
    Dragon theme and never reached the roster's 23-Mountain, 18-Dragon deck. And card
    TYPES are excluded from the tribal path by design (they are types, not tribes)
    while `TYPE_TAGS` reads only the TYPE LINE, so a card that CARES about a type had
    no tag for it: Canyon Vaulter's themes were `Kor, Pilot` while "saddles a Mount or
    crews a Vehicle" — the entire card — was invisible, and `suggest-homes` returned
    zero decks. That is K-03's stated Gilgamesh residual.

    Measured old-vs-new across all 16,067 pool rows: 180 cards change, 196 tags gained,
    NOTHING lost."""

    def _tags(self, type_line, text):
        import tag_synergies
        return set(tag_synergies.tags_for({"Type": type_line, "Card Text": text}))

    def test_a_tutor_that_searches_hand_and_library_still_names_its_tribe(self):
        tags = self._tags("Enchantment",
                          "If it has six or more quest counters on it, sacrifice it. "
                          "If you do, search your hand and/or library for a Dragon card "
                          "and put it onto the battlefield.")
        assert "Dragon" in tags

    def test_a_card_that_only_interacts_with_a_type_carries_that_type(self):
        tags = self._tags("Creature — Kor Pilot",
                          "Whenever this creature saddles a Mount or crews a Vehicle "
                          "during your main phase, that Mount or Vehicle gains flying "
                          "until end of turn.")
        # `vehicle`, not `Vehicle`: one spelling per theme since BS11-78.
        assert {"Mount", "vehicle"} <= tags

    def test_MOUNTAIN_IS_NOT_A_MOUNT(self):
        """`'Mount' in type_line` matches 'Mountain' — the substring trap `card_colors`
        documents one file over, and it bit the ad-hoc count that measured this fix
        (24 Mounts reported in a deck holding one). The patterns use \\b for exactly
        this reason; a basic land must never read as a Mount."""
        assert "Mount" not in self._tags("Basic Land — Mountain", "({T}: Add {R}.)")
        assert "Mount" not in self._tags(
            "Sorcery", "Search your library for a Mountain card, then shuffle.")

    def test_basic_land_types_still_tag_their_land_matters_payoffs(self):
        """Suppressing basic types globally was TRIED and measured wrong: it minted zero
        new tags to prevent and silently stripped 28 real payoffs (Corrupt, Tendrils of
        Corruption, Gates Ablaze, Eluge). The count settled it, not the reasoning."""
        assert "Swamp" in self._tags(
            "Sorcery", "Corrupt deals damage to any target equal to the number of "
                       "Swamps you control. You gain that much life.")


class TestCheatCostCards:
    """The mirror of `x_cost_cards`: the curve, `avg_mv` and `_clock_score` read the
    PRINTED cost, so a Warp / Plot / Foretell body books at a price you never pay —
    Bygone Colossus (Warp {3}) reads as a nine-drop and on its own moved 56b's aggro floor
    A -> B (pile analysis §5.7 item 6). Report-only by the same G-60 discipline. Fixtures
    are the cards' REAL text (G-67)."""

    CD = {
        "bygone colossus": {"type": "Artifact Creature — Robot Giant",
                            "text": "Warp {3} (You may cast this card from your hand for its "
                                    "warp cost. Exile this creature at the beginning of the next "
                                    "end step, then you may cast it from exile on a later turn.)"},
        "stingerback terror": {"type": "Creature — Scorpion Dragon",
                               "text": "Flying, trample\nThis creature gets -1/-1 for each card "
                                       "in your hand.\nPlot {2}{R} (You may pay {2}{R} and exile "
                                       "this card from your hand. Cast it as a sorcery on a later "
                                       "turn without paying its mana cost. Plot only as a sorcery.)"},
        "tannuk, steadfast second": {"type": "Legendary Creature — Kavu Pilot",
                                     "text": "Other creatures you control have haste.\nArtifact "
                                             "cards and red creature cards in your hand have warp "
                                             "{2}{R}. (You may cast a card from your hand for its "
                                             "warp cost.)"},
        "bear": {"type": "Creature — Bear", "text": ""},
        "forest": {"type": "Basic Land — Forest", "text": ""},
    }
    MANA = {
        "bygone colossus": ("{9}", 9),
        "stingerback terror": ("{3}{R}", 4),
        "tannuk, steadfast second": ("{2}{R}", 3),
        "bear": ("{1}{G}", 2),
    }

    @staticmethod
    def _cards(names):
        return [(1, n, "SET", "1") for n in names]

    def test_a_warp_body_is_flagged_with_both_costs(self):
        out = deck.cheat_cost_cards(self._cards(["Bygone Colossus", "Bear"]), self.CD, self.MANA)
        assert out == [("Bygone Colossus", "{9}", "warp", "{3}", 3)]

    def test_plot_is_priced_from_the_keyword_not_the_reminder_text(self):
        # Plot's reminder quotes the cost again ("You may pay {2}{R}"); the keyword line is
        # what is read, and MV 3 < 4 flags it.
        out = deck.cheat_cost_cards(self._cards(["Stingerback Terror"]), self.CD, self.MANA)
        assert out == [("Stingerback Terror", "{3}{R}", "plot", "{2}{R}", 3)]

    def test_a_card_that_GRANTS_warp_is_not_itself_cheaper(self):
        # Tannuk's own cost is {2}{R}; "have warp {2}{R}" reduces his targets, not him.
        assert deck.cheat_cost_cards(self._cards(["Tannuk, Steadfast Second"]),
                                     self.CD, self.MANA) == []

    def test_fixed_cost_cards_lands_and_duplicates_are_excluded(self):
        cards = self._cards(["Bear", "Forest", "Bygone Colossus", "Bygone Colossus"])
        out = deck.cheat_cost_cards(cards, self.CD, self.MANA)
        assert [n for n, *_r in out] == ["Bygone Colossus"]

    def test_the_flag_does_not_reach_the_quality_vector(self):
        """Report-only by design — `tier_band` must not see it (the X-cost rule, in reverse)."""
        import inspect
        src = (inspect.getsource(deck.deck_quality_vector) + inspect.getsource(deck.tier_band)
               + inspect.getsource(deck._clock_score))
        assert "cheat_cost_cards" not in src


class TestLandUtilityTieBreak:
    """`suggest --lands` scores FIXING and nothing read the rider, so Temple of Triumph,
    Boros Guildgate, Sun-Blessed Peak and Wind-Scarred Crag tied at 10.9 (2026-09-06). The
    rider is a SORT-KEY tie-break, never a score term: the smallest fixing step between
    land classes is 0.1, so any additive nudge would re-rank lands on something other than
    fixing. Real land text (G-67)."""

    TEMPLE = ("This land enters tapped.\nWhen this land enters, scry 1. (Look at the top card "
              "of your library. You may put that card on the bottom.)\n{T}: Add {R} or {W}.")
    PEAK = "This land enters tapped.\n{T}: Add {R} or {W}.\n{4}, {T}, Sacrifice this land: Draw a card."
    GATE = "This land enters tapped.\n{T}: Add {R} or {W}."
    BLUFFS = ("This land enters tapped.\nWhen this land enters, it deals 1 damage to target "
              "opponent.\n{T}: Add {R} or {W}.")
    CRAG = "This land enters tapped.\nWhen this land enters, you gain 1 life.\n{T}: Add {R} or {W}."
    RIDGE = ("This land enters tapped.\n{T}: Add {R} or {G}.\n{2}{R}{G}: This land becomes a 3/4 "
             "red and green Dinosaur creature until end of turn. It's still a land.")
    PARLOR = ("({T}: Add {R} or {W}.)\nThis land enters tapped.\nWhen this land enters, surveil "
              "1. (Look at the top card of your library. You may put it into your graveyard.)")

    def test_each_rider_is_read_and_a_vanilla_dual_scores_zero(self):
        assert deck._land_utility(self.GATE) == (0.0, "")
        assert deck._land_utility(self.TEMPLE) == (0.30, "scry")
        assert deck._land_utility(self.PARLOR) == (0.30, "surveil")
        assert deck._land_utility(self.PEAK) == (0.40, "draw")
        assert deck._land_utility(self.BLUFFS) == (0.20, "ping")
        assert deck._land_utility(self.CRAG) == (0.10, "life")
        assert deck._land_utility(self.RIDGE) == (0.40, "creature")

    def test_the_rider_is_bounded_and_reminder_text_is_ignored(self):
        assert all(v <= 0.4 for v, _l, _rx in deck._LAND_UTILITY_CUES)
        # Only the reminder mentions scrying — no ability does.
        assert deck._land_utility("{T}: Add {G}. (Scry 1 is not something this land does.)") == (0.0, "")

    def test_tie_break_orders_equal_scores_by_rider_and_never_crosses_a_score(self):
        picks = [
            {"name": "Boros Guildgate", "score": 10.9, "util": 0.0},
            {"name": "Sun-Blessed Peak", "score": 10.9, "util": 0.4},
            {"name": "Temple of Triumph", "score": 10.9, "util": 0.3},
            {"name": "Blazemire Verge", "score": 9.1, "util": 0.0},
            {"name": "Kavaron, Memorial World", "score": 8.8, "util": 0.4},   # rider, lower score
        ]
        picks.sort(key=lambda p: (-p["score"], -p["util"], p["name"].lower()))
        assert [p["name"] for p in picks] == ["Sun-Blessed Peak", "Temple of Triumph",
                                              "Boros Guildgate", "Blazemire Verge",
                                              "Kavaron, Memorial World"]

    def test_the_live_recommender_keeps_util_out_of_the_score(self):
        d = deck.find_deck("56")
        if not d:                                   # roster-dependent
            return
        res = deck.suggest_lands(d, owned=True, limit=0)
        for p in res["picks"]:
            assert p["score"] == round(p["fix"] + p["syn"] + p["short"], 2), p["name"]
            assert "util" in p and 0.0 <= p["util"] <= 0.4
        scores = [p["score"] for p in res["picks"]]
        assert scores == sorted(scores, reverse=True)      # score order is untouched


class TestCheatCostGrantsAndEffectiveCurve:
    """Follow-ons to `cheat_cost_cards`: a card that GRANTS an alternative cost (Tannuk)
    is named, and the curve the deck would have with alt costs substituted is reported —
    both report-only, the vector keeps the printed curve."""

    CD = dict(TestCheatCostCards.CD)
    MANA = dict(TestCheatCostCards.MANA)

    @staticmethod
    def _cards(names, q=1):
        return [(q, n, "SET", "1") for n in names]

    def test_a_grant_is_named_with_its_scope(self):
        out = deck.cheat_cost_grants(self._cards(["Tannuk, Steadfast Second", "Bear"]), self.CD)
        assert out == [("Tannuk, Steadfast Second", "warp", "{2}{R}",
                        "Artifact cards and red creature cards in your hand")]

    def test_a_card_with_its_own_warp_is_not_a_grant(self):
        assert deck.cheat_cost_grants(self._cards(["Bygone Colossus"]), self.CD) == []

    def test_effective_avg_mv_substitutes_alt_costs_and_is_quantity_weighted(self):
        cards = [(1, "Bygone Colossus", "SET", "1"), (3, "Bear", "SET", "1"), (1, "Forest", "SET", "1")]
        eff, printed, with_grants = deck.effective_avg_mv(cards, self.CD, self.MANA)
        assert printed == round((9 + 3 * 2) / 4, 2)
        assert eff == round((3 + 3 * 2) / 4, 2)
        assert with_grants is None                      # no grant in this list

    def test_a_grant_is_applied_to_the_cards_in_its_scope_only(self):
        cd = dict(self.CD)
        cd["red dragon"] = {"type": "Creature — Dragon", "text": "Flying", "colors": "R"}
        cd["green bear"] = {"type": "Creature — Bear", "text": "", "colors": "G"}
        cd["rock"] = {"type": "Artifact", "text": "", "colors": ""}
        mana = dict(self.MANA, **{"red dragon": ("{4}{R}", 5), "green bear": ("{4}{G}", 5),
                                  "rock": ("{5}", 5)})
        cards = [(1, "Tannuk, Steadfast Second", "", ""), (1, "Red Dragon", "", ""),
                 (1, "Green Bear", "", ""), (1, "Rock", "", "")]
        eff, printed, with_grants = deck.effective_avg_mv(cards, cd, mana)
        # Tannuk 3 + dragon 5 + bear 5 + rock 5 = 18/4; the grant (warp {2}{R} = 3) reaches
        # the red creature and the artifact, never the green bear: 3 + 3 + 5 + 3 = 14/4.
        assert printed == 4.5 and eff == 4.5 and with_grants == 3.5

    def test_grant_scope_parsing_needs_a_known_type(self):
        assert deck._grant_scope_matches("artifact cards and red creature cards in your hand",
                                         {"type": "Creature — Dragon", "colors": "R"})
        assert not deck._grant_scope_matches("artifact cards and red creature cards in your hand",
                                             {"type": "Creature — Bear", "colors": "G"})
        assert not deck._grant_scope_matches("cards in your hand", {"type": "Creature", "colors": "R"})

    def test_no_cheat_cost_card_means_no_advisory(self):
        assert deck.effective_avg_mv(self._cards(["Bear"]), self.CD, self.MANA) is None

    def test_neither_reaches_the_vector_or_the_floor(self):
        import inspect
        src = (inspect.getsource(deck.deck_quality_vector) + inspect.getsource(deck.tier_band)
               + inspect.getsource(deck._clock_score))
        assert "effective_avg_mv" not in src and "cheat_cost_grants" not in src
        assert "_grant_scope_matches" not in src

    # --- G-02: a split / Room / Adventure cost is priced at its FRONT face ---------
    # `mana_value` on the raw `A // B` string sums BOTH halves (its own docstring says
    # to pass one face), so this function recomputing from entry[0] made the "printed"
    # figure it reports disagree with `deck_quality_vector`'s `avg_mv` — which reads the
    # stored, front-faced entry[1] — on 27 of 112 decks, by up to +0.45. Found 2026-09-15
    # when an Adventure card entered deck 50a and `tier` printed both numbers in one
    # block. Real card text (G-67).
    SPLIT_CD = {"thranduil, sindarin liege // silvan rally": {
        "type": "Legendary Creature — Elf Noble // Sorcery — Adventure",
        "text": "Other Elves you control get +1/+1.\nLandfall — Whenever a land you "
                "control enters, create a 1/1 green Elf creature token."}}
    SPLIT_RAW = "{2}{G/U}{G/U} // {1}{G/U}{G/U}"

    def test_a_split_cost_is_priced_at_the_front_face_not_both_halves(self):
        cd = dict(self.CD, **self.SPLIT_CD)
        mana = dict(self.MANA,
                    **{"thranduil, sindarin liege // silvan rally": (self.SPLIT_RAW, 4)})
        cards = [(1, "Thranduil, Sindarin Liege // Silvan Rally", "HOB", "166"),
                 (1, "Bygone Colossus", "SET", "1")]
        eff, printed, _g = deck.effective_avg_mv(cards, cd, mana)
        assert printed == round((4 + 9) / 2, 2)      # front face 4, NOT the combined 7
        assert eff == round((4 + 3) / 2, 2)          # Colossus warps to 3

    def test_the_raw_split_cost_really_does_over_read(self):
        """The control: without it the assertion above could pass for the wrong reason."""
        assert deck.mana_value(self.SPLIT_RAW) == 7
        assert deck.mana_value(deck.front_face_cost(self.SPLIT_RAW)) == 4

    # --- impending: the keyword carries a COUNT the other eight do not ------------
    # `_ALT_COST_RE` matched keyword-then-cost, and "Impending 4—{1}{G}{G}" puts a digit
    # between them, so all six impending cards booked at their printed MV. Worse than a
    # wrong figure: `effective_avg_mv` returns None when nothing is priced, so SEVEN of
    # the nine decks holding one printed no advisory at all. Real card text (G-67).
    IMP_CD = {"overlord of the hauntwoods": {
        "type": "Enchantment Creature — Avatar Horror",
        "text": "Impending 4—{1}{G}{G}\nWhenever this permanent enters or attacks, create "
                "a tapped colorless land token named Everywhere that is every basic land type."}}
    IMP_MANA = {"overlord of the hauntwoods": ("{3}{G}{G}", 5)}

    def test_impending_is_priced_past_its_count(self):
        cards = [(1, "Overlord of the Hauntwoods", "DSK", "194")]
        assert deck.cheat_cost_cards(cards, self.IMP_CD, self.IMP_MANA) == [
            ("Overlord of the Hauntwoods", "{3}{G}{G}", "impending", "{1}{G}{G}", 3)]

    def test_the_impending_delay_is_disclosed_with_its_turn_count(self):
        cards = [(1, "Overlord of the Hauntwoods", "DSK", "194")]
        note = deck.impending_delay_note(cards, self.IMP_CD, self.IMP_MANA)
        assert note and "Overlord of the Hauntwoods (4 turns)" in note
        assert "NOT a creature" in note

    def test_no_impending_card_means_no_delay_note(self):
        """It must not fire on a warp/plot deck — the delay is impending's alone."""
        assert deck.impending_delay_note(self._cards(["Bygone Colossus"]),
                                         self.CD, self.MANA) is None

    def test_every_priced_keyword_is_also_flagged_cheaper(self):
        """Two tables answer "is this cheaper than it looks": `CHEAPER_KW` drives the ◊
        list and `_ALT_COST_RE` drives the ⌁ one. `impending` was in the second and not
        the first (2026-09-15), so deck 17's Overlord was named by ⌁ and missing from ◊.
        The general form is the gate: a new priced keyword must land in both."""
        import re as _re
        alt = _re.search(r"\\b\(([a-z|]+)\)\\b", deck._ALT_COST_RE.pattern)
        assert alt, "the keyword alternation moved — re-derive this test"
        kws = set(alt.group(1).split("|"))
        assert kws, "no keywords parsed out of _ALT_COST_RE"
        missing = sorted(kws - {k.lower() for k in deck.CHEAPER_KW})
        assert not missing, (
            f"{missing} carry a priced alternative cost but are not in CHEAPER_KW, so the "
            "◊ 'effective cost may be LOWER' list omits them while the ⌁ cheat-cost list "
            "names them.")

    def test_the_delay_note_does_not_reach_the_vector(self):
        import inspect
        src = (inspect.getsource(deck.deck_quality_vector) + inspect.getsource(deck.tier_band)
               + inspect.getsource(deck._clock_score))
        assert "impending_delay_note" not in src and "_IMPENDING_RE" not in src

    def test_cheat_cost_cards_compares_against_the_front_face_too(self):
        """Latent at the fix — 0 of the 616 `//`-cost rows also carry warp/plot/foretell —
        but the comparison is a MANA-VALUE test, so a combined total would admit a card
        whose alternative cost is not actually cheaper."""
        cd = dict(self.SPLIT_CD)
        cd["thranduil, sindarin liege // silvan rally"] = dict(
            cd["thranduil, sindarin liege // silvan rally"],
            text="Other Elves you control get +1/+1.\nWarp {5} (You may cast this card "
                 "from your hand for its warp cost.)")
        mana = {"thranduil, sindarin liege // silvan rally": (self.SPLIT_RAW, 4)}
        cards = [(1, "Thranduil, Sindarin Liege // Silvan Rally", "HOB", "166")]
        # warp {5} is DEARER than the {2}{G/U}{G/U} front face (4) and cheaper only than
        # the bogus combined 7, so reading the raw cost would flag it as a discount.
        assert deck.cheat_cost_cards(cards, cd, mana) == []


class TestTypedSinkLabel:
    IRON_HILLS = ("This land enters tapped.\n{T}: Add {R} or {W}.\n{2}{R}{W}, {T}, Sacrifice this "
                  "land: Put two +1/+1 counters on target Dwarf you control. Activate only as a sorcery.")
    MANSION = "This land enters tapped.\n{T}: Add {R} or {G}.\n{4}, {T}: Surveil 1."

    def test_a_type_restricted_sink_is_labelled_and_worth_the_same_tiebreak(self):
        assert deck._land_utility(self.IRON_HILLS) == (0.30, "sink~")
        assert deck._land_utility(self.MANSION) == (0.30, "sink")


class TestBoardPower:
    """The board-presence axis (added 2026-09-18). Every model here graded a deck on
    resilience and theme and none of them asked how big its creatures are, so a deck could
    clear an A floor while fielding nothing that closes a game. These pin the three things
    that make the number trustworthy: it is quantity-weighted, it never invents a value for
    an unprintable one, and it does NOT reach the tier floor."""

    def test_sums_printed_power_quantity_weighted(self, synth):
        d = synth(["2 Bear", "1 Big Bear", "20 Swamp"])
        _m, cards = deck.parse_deck_file(d["path"])
        bp = deck.board_power(cards, UNIVERSE)
        assert bp["power"] == 2 * 2 + 5        # two 2/2s plus one 5/5
        assert bp["creatures"] == 3
        assert bp["unknown"] == 0

    def test_a_star_power_creature_is_unknown_not_zero(self, synth):
        """`card_power` returns None for a printed `*`, and folding that in as 0 would
        report a confident number the card cannot support (G-16)."""
        d = synth(["1 Bear", "2 Star Bear", "20 Swamp"])
        _m, cards = deck.parse_deck_file(d["path"])
        bp = deck.board_power(cards, UNIVERSE)
        assert bp["power"] == 2                # the Bear alone
        assert bp["unknown"] == 2              # quantity-weighted, like the counts it sits beside
        assert bp["creatures"] == 3            # …but still a creature on the board
        assert "unknown power" in deck.board_power_note(bp)

    def test_a_printed_zero_is_a_real_zero(self, synth):
        """The BS4-32 trap one function over: `card_power(0)` is a genuine 0, so a
        `card_power(...) or ...` would silently reclassify the commonest real zero there
        is as unknown."""
        d = synth(["1 Zero Bear", "20 Swamp"])
        _m, cards = deck.parse_deck_file(d["path"])
        bp = deck.board_power(cards, UNIVERSE)
        assert bp["power"] == 0 and bp["unknown"] == 0 and bp["creatures"] == 1

    def test_a_vehicle_is_reported_apart_never_summed_in(self, synth):
        d = synth(["1 Bear", "1 Wagon", "20 Swamp"])
        _m, cards = deck.parse_deck_file(d["path"])
        bp = deck.board_power(cards, UNIVERSE)
        assert bp["power"] == 2                # the Wagon's 4 is NOT in the total
        assert bp["creatures"] == 1
        assert bp["vehicles"] == 1 and bp["vehicle_power"] == 4
        assert "once crewed" in deck.board_power_note(bp)

    def test_the_vector_creature_count_is_the_same_definition(self, synth):
        """`deck_quality_vector` used to run its own `"Creature" in _primary_type(...)`
        tally beside this one — two answers to one question (G-70). It calls the helper
        now, and this is what keeps it that way."""
        d = synth(["2 Bear", "1 Big Bear", "1 Star Bear", "1 Wagon", "20 Swamp"])
        _m, cards = deck.parse_deck_file(d["path"])
        v = deck.deck_quality_vector(d)
        assert v["creatures"] == deck.board_power(cards, UNIVERSE)["creatures"]
        assert v["board_power"] == deck.board_power(cards, UNIVERSE)["power"]

    def test_board_power_does_not_move_the_tier_floor(self, synth):
        """REPORT-ONLY is a design constraint, not an implementation detail: a new term in
        `tier_band` would silently re-grade the whole roster, which is why the protection
        axis (G-25) and the X-cost advisory (G-60) are kept out too. Two decks identical
        but for creature SIZE must land in the same band."""
        small = deck.deck_quality_vector(synth(["4 Bear", "2 Zap", "1 Arena", "20 Swamp"]))
        big = deck.deck_quality_vector(synth(["4 Big Bear", "2 Zap", "1 Arena", "20 Swamp"]))
        assert big["board_power"] > small["board_power"]
        assert deck.tier_band(big) == deck.tier_band(small)


class TestAuditedFigureKeys:
    """The rationale audit's self-disclosure. A clean bill means "every figure I have a
    pattern for is current", and without this list that reads as the stronger claim."""

    def test_every_pattern_key_is_represented(self):
        """Derived from the table, never hand-listed — so adding a pattern cannot leave
        the disclosure behind."""
        labels = " · ".join(deck.audited_figure_keys())
        for _rx, key in deck._RATIONALE_FIGURES:
            token = "colour sources" if key.startswith("sources_") else key.replace("_", " ")
            token = "avg MV" if key == "avg_mv" else token
            assert token in labels, f"{key} has a pattern but no disclosed label"

    def test_board_power_is_registered(self):
        """The finding itself: deck 41's board-power figure went stale twice in one
        session while the audit reported the block current."""
        assert "board power" in deck.audited_figure_keys()


class TestUncountedManaSources:
    """`consistency` prices every figure off the LAND count (G-35) while `suggest --ramp`
    recommends the nonland sources that count cannot see — two surfaces disagreeing by
    construction, with neither saying so. Decks 23 and 41 had each hand-written the
    workaround into their own `#: notes:` before this existed. These pin the exclusions,
    which are the whole reason the disclosure is trustworthy: they are `land_production`'s
    own rules, so the disclosure and the land count cannot drift apart."""

    def _names(self, synth, lines):
        d = synth(lines)
        _m, cards = deck.parse_deck_file(d["path"])
        return {n for _q, n, _c, _cond in deck.uncounted_mana_sources(cards, UNIVERSE)}

    def test_a_nonland_permanent_that_makes_mana_is_reported(self, synth):
        assert self._names(synth, ["1 Dork", "1 Rock", "20 Swamp"]) == {"Dork", "Rock"}

    def test_a_land_is_not_reported(self, synth):
        """Lands are already in the count this disclosure qualifies."""
        assert "Swamp" not in self._names(synth, ["1 Dork", "20 Swamp"])

    def test_spend_restricted_mana_is_excluded(self, synth):
        """G-35 does not count spend-only mana for a LAND. Counting it here would make
        the disclosure contradict the rule it exists to complement."""
        assert self._names(synth, ["1 Narrow Dork", "20 Swamp"]) == set()

    def test_a_granted_ability_is_excluded(self, synth):
        """"Lands you control have '{T}: Add …'" upgrades lands that are already counted;
        it does not add a source."""
        assert self._names(synth, ["1 Grantor", "20 Swamp"]) == set()

    def test_a_ritual_is_excluded(self, synth):
        """A land's Add clause is repeatable by tapping; a sorcery's is one-shot."""
        assert self._names(synth, ["1 Ritual", "20 Swamp"]) == set()

    def test_an_extra_cost_source_is_reported_but_flagged(self, synth):
        d = synth(["1 Filter Rock", "1 Dork", "20 Swamp"])
        _m, cards = deck.parse_deck_file(d["path"])
        by_name = {n: cond for _q, n, _c, cond in deck.uncounted_mana_sources(cards, UNIVERSE)}
        assert by_name["Filter Rock"] is True     # labelled, as a land's would be
        assert by_name["Dork"] is False

    def test_board_dependent_and_creature_grants_are_disclosed_with_a_label(self, synth):
        """Bloom Tender / Enduring Vitality produced NOTHING here, so deck 21 printed no
        disclosure at all. Labelled, never counted (the 4th field is a label, so the
        extra-cost `is True` reading is untouched)."""
        d = synth(["1 Vivid Dork", "1 Dork Lord", "1 Grantor", "20 Swamp"])
        _m, cards = deck.parse_deck_file(d["path"])
        by_name = {n: cond for _q, n, _c, cond in deck.uncounted_mana_sources(cards, UNIVERSE)}
        assert by_name == {"Vivid Dork": "board", "Dork Lord": "granted"}   # land grant silent

    def test_firebending_is_disclosed_as_combat_only_mana(self, synth):
        d = synth(["1 Firebender", "20 Swamp"])
        _m, cards = deck.parse_deck_file(d["path"])
        assert deck.uncounted_mana_sources(cards, UNIVERSE) == [(1, "Firebender", "R", "combat")]

    def test_an_enters_trigger_is_one_shot_but_an_attack_trigger_recurs(self, synth):
        assert self._names(synth, ["1 Etb Burst", "1 Attack Battery", "20 Swamp"]) == {
            "Attack Battery"}

    def test_it_changes_no_source_count(self, synth):
        """REPORT-ONLY. The disclosure must not move a single figure — a rock is not a
        land drop, which is exactly why `deck_source_profile` excludes it."""
        by_key, by_name, _qty = deck.load_collection()
        plain = synth(["2 Zap", "20 Swamp"])
        withdork = synth(["2 Zap", "1 Dork", "20 Swamp"])
        _m1, c1 = deck.parse_deck_file(plain["path"])
        _m2, c2 = deck.parse_deck_file(withdork["path"])
        s1, l1, _t1, _n1 = deck.deck_source_profile(c1, by_key, by_name, UNIVERSE)
        s2, l2, _t2, _n2 = deck.deck_source_profile(c2, by_key, by_name, UNIVERSE)
        assert s1["B"] == s2["B"] and l1 == l2
        assert deck.uncounted_mana_sources(c2, UNIVERSE)      # …yet it IS disclosed


class TestCardMetaPoolFirstForFrontNamedRows:
    """BS11-41: the pool-first tag correction matched EXACT names only, so a library row
    stored under a DFC's FRONT name kept its stale library tags (10 owned cards)."""

    def test_a_front_named_library_row_takes_the_full_named_pool_tags(self, tmp_path,
                                                                      monkeypatch):
        lib_csv = tmp_path / "lib.csv"
        lib_csv.write_text("Card Name,Color(s),Synergies\n"
                           "Oko,G/U,removal; tokens\nLife,W,lifegain\n", encoding="utf-8")
        pool_csv = tmp_path / "pool.csv"
        pool_csv.write_text("Card Name,Color(s),Synergies\n"
                            "\"Oko // Scion\",G/U,tokens\n"
                            "\"Life // Death\",W/B,reanimator\nLife,W,lifegain; heal\n",
                            encoding="utf-8")
        monkeypatch.setattr(deck, "DEFAULT_CSV", str(lib_csv))
        monkeypatch.setattr(deck, "POOL_CSV", str(pool_csv))
        fn = getattr(deck.load_card_meta, "__wrapped__", deck.load_card_meta)
        meta = fn()
        assert meta["oko"]["synergies"] == ["tokens"]
        # Exact name wins: a distinct card named like another's front keeps its OWN row.
        assert meta["life"]["synergies"] == ["lifegain", "heal"]


class TestScan11Batch5RecommenderMaths:
    """BS11-16/31/61/67/68/69/70/71/72/74 — synthetic card data, so the pins hold whatever
    the roster does."""

    DOUBLER = ("If one or more tokens would be created under your control, twice that many "
               "of those tokens are created instead.")
    MAKER = "When this creature enters, create a 1/1 white Soldier creature token."

    def _cd(self, rows):
        return {n.lower(): {"name": n, "type": t, "text": x, "power": p}
                for n, t, x, p in rows}

    def test_overlay_clears_only_at_the_doubler_floor(self):
        floor = deck.doubler_calib("tokens")[0]
        cd = self._cd([("Maker", "Creature — Human", self.MAKER, "1")])
        below = [(floor - 1, "Maker", "", "")]
        at = [(floor, "Maker", "", "")]
        assert not deck.structural_overlay_hit(self.DOUBLER, below, cd)
        assert deck.structural_overlay_hit(self.DOUBLER, at, cd)

    def test_overlay_chosen_type_branch_is_no_longer_a_tautology(self):
        text = ("As this creature enters, choose a creature type. Creatures you control "
                "of the chosen type get +1/+1.")
        cd = self._cd([("Elfy", "Creature — Elf", "", "1")])
        few = [(deck._TYPE_SCALE_MIN_SOURCES - 1, "Elfy", "", "")]
        many = [(deck._TYPE_SCALE_MIN_SOURCES, "Elfy", "", "")]
        if deck.type_scale_payoff(text):
            assert not deck.structural_overlay_hit(text, few, cd)
            assert deck.structural_overlay_hit(text, many, cd)

    def test_hybrid_binding_is_the_rule_binding_pips_applies(self):
        assert deck.hybrid_binding(frozenset("BG"), {"B": 11, "G": 0}) == "B"
        assert deck.hybrid_binding(frozenset("BG"), {"B": 11, "G": 3}) is None
        assert deck.hybrid_binding(frozenset("BG"), {}) is None
        assert deck.hybrid_binding(frozenset("W"), {"W": 9}) is None

    def test_pip_depth_warning_does_not_depend_on_cost_order(self):
        src = {"W": 15, "U": 6}
        a = deck.pip_depth_warning("{W}{W}{U}{U}", src)
        b = deck.pip_depth_warning("{U}{U}{W}{W}", src)
        assert a == b and a is not None and a[0] == "U"

    def test_joint_plan_lifts_the_product_not_one_colour(self):
        N, turn, pips, tgt = 60, 2, {"G": 1, "U": 1}, 0.90
        src = {"G": 15, "U": 13}
        plan = deck.joint_source_plan(N, src, turn, pips, tgt)
        assert plan is not None
        assert deck.cast_probability(N, plan, turn, pips) >= tgt
        # one colour alone reduces to the Karsten number
        solo = deck.joint_source_plan(N, {"B": 5}, 3, {"B": 2}, tgt)
        assert solo == {"B": deck.min_sources_for(N, 3, 2, tgt)}
        assert deck.joint_source_plan(N, {"B": 5}, 2, {"B": 2}, tgt, cap=10) is None

    def test_card_advantage_split_reads_the_front_face(self):
        cd = {"relic": {"type": "Legendary Artifact // Legendary Artifact Land",
                        "text": "{T}: Draw a card."}}
        rep, one, _ = deck.card_advantage_split([(1, "Relic", "", "")], cd)
        tally = deck.role_tally([(1, "Relic", "", "")], cd)
        assert rep + one == tally["card_advantage"] == 1

    def test_target_counts_types_a_card_by_its_front_face(self):
        cd = {"reanimate": {"type": "Sorcery",
                            "text": "Return target creature card from your graveyard to "
                                    "the battlefield."},
              "flip saga": {"type": "Enchantment — Saga // Enchantment Creature — Spirit",
                            "text": "I — Draw a card."}}
        rows = deck.target_counts([(1, "Reanimate", "", ""), (2, "Flip Saga", "", "")],
                                  cd, {})
        creat = [r for r in rows if r[0] == "Reanimate" and "creature cards" in r[1]]
        assert creat and creat[0][2] == 0

    def test_x_cost_reads_the_front_face_only(self):
        cd = {"party // after": {"type": "Sorcery // Sorcery", "text": "x"},
              "fireball": {"type": "Sorcery", "text": "x"}}
        mana = {"party // after": ("{2}{G} // {X}{G}", 3), "fireball": ("{X}{R}", 1)}
        out = deck.x_cost_cards([(1, "Party // After", "", ""), (1, "Fireball", "", "")],
                                cd, mana)
        assert out == [("Fireball", "{X}{R}")]

    def test_clock_gives_no_curve_credit_without_cost_data(self):
        vec = {"avg_mv": 0.0, "avg_mv_n": 0, "early_drops": 0, "reach": 0}
        assert deck._clock_score(vec) == 0
        assert deck._clock_score(dict(vec, avg_mv_n=20)) == 3   # a measured 0.0 curve
        assert deck._clock_score({"avg_mv": 0.0}) == 3          # hand-built vector

    def test_consistency_refuses_an_empty_deck(self, tmp_path, capsys):
        f = tmp_path / "empty.txt"
        f.write_text("#: name: Empty\n#: format: Standard\n", encoding="utf-8")
        args = argparse.Namespace(id=str(f), target=None, on_draw=False)
        assert deck.cmd_consistency(args) == 1
        assert "60-card" not in capsys.readouterr().out


class TestScan11Batch6FormatDrift:
    """BS11-06/13/14/15/17/18 — format names read through the shared normalisers."""

    def test_standard_brawl_is_a_commander_class_deck(self):
        assert deck._deck_format_class({"meta": {"format": "Standard Brawl"}}) == "commander"
        assert deck._deck_format_class({"meta": {"format": "historic-brawl"}}) == "commander"

    def test_rotation_sweep_includes_the_standard_pool_brawl_decks(self, tmp_path, monkeypatch):
        # Synthetic: the repo keeps no 60-card Brawl deck (owner's rule, 2026-12-28), so relabel
        # a Standard deck the sweep already lists rather than reading the format off the roster.
        listed = deck.rotation_sweep("standard")[0][0]["id"]
        src = open(deck.find_deck(listed)["path"], encoding="utf-8").read()
        body = "\n".join(l for l in src.splitlines() if not l.startswith("#: format:"))
        rows = []
        for did, fmt in (("901", "Standard Brawl"), ("902", "Brawl")):
            f = tmp_path / f"{did}.txt"
            f.write_text(f"#: format: {fmt}\n{body}\n", encoding="utf-8")
            rows.append({**deck.find_deck(listed), "id": did, "path": str(f)})
        monkeypatch.setattr(deck, "roster_decks", lambda *a, **k: rows)
        assert {x["id"] for x in deck.rotation_sweep("standard")[0]} == {"901"}

    def test_lands_keep_the_decks_singleton_rule_and_rotation(self):
        d = deck.find_deck("78-brawl")
        res = deck.suggest_lands(d, limit=0, fmt="standard")
        assert not any((p.get("in_deck") or 0) for p in res["picks"])
        res = deck.suggest_lands(d, limit=0, any_format=True)
        assert not any(p.get("rot") for p in res["picks"])

    def test_role_gap_threshold_scales_for_a_100_card_deck(self):
        args = (["x"], {"x": 1, "y": 9}, "Destroy target creature.", 7, 10)
        assert deck.fit_strength(*args, scale=100 / 60) == "KEY"       # 7 < ceil(5*1.67)=9
        assert deck.fit_strength(*args, scale=1.0) != "KEY"            # 7 ≥ 5 at 60 cards
        assert deck._scale_count(5, 100 / 60) == 9

    def test_commander_identity_land_adds_only_the_commanders_colours(self):
        import lib
        t = "{T}: Add one mana of any color in your commander's color identity."
        assert lib.land_production(t, commander={"G", "W", "U"})["free"] == {"G", "W", "U"}
        assert lib.land_production(t, commander=set())["free"] == set()
        assert lib.land_production(t)["free"] == set("WUBRG")          # unknown: unchanged

    def test_identity_from_an_activation_cost_is_not_production(self):
        # Duskmantle, House of Shadow: identity U/B comes from its mill ability's cost.
        import lib
        dusk = "{T}: Add {C}.\n{U}{B}, {T}: Target player mills a card."
        assert lib.land_production(dusk, "U/B")["free"] == set()
        # A Kaldheim uncommon land: only its tap ability's colour, not the sac cost's.
        hall = ("This land enters tapped.\n{T}: Add {B}.\n{W}{W}{B}, {T}, Sacrifice this land "
                "and a creature you control: Create a 4/4 white Angel Warrior token.")
        assert lib.land_production(hall, "W/B")["free"] == {"B"}
        # A reminder-only dual still falls back to identity (its Add clause is reminder).
        crypt = "({T}: Add {B} or {R}.)\nAs this land enters, you may pay 2 life."
        assert lib.land_production(crypt, "B/R")["free"] == {"B", "R"}
        # A Thriving land's printed colour stays fixed, not choose-once.
        moor = ("This land enters tapped. As it enters, choose a color other than black.\n"
                "{T}: Add {B} or one mana of the chosen color.")
        lp = lib.land_production(moor, "B")
        assert "B" in lp["free"] and "B" not in lp["chosen"]

    def test_an_unplaceable_commander_says_the_lock_is_off(self, capsys):
        meta = {"format": "Standard Brawl", "commander": "Zzz Not A Card Batch Six"}
        assert deck.commander_identity_lock(meta, {}) is None
        assert "lock is OFF" in capsys.readouterr().err


class TestTappedInFirstDrops:
    """P(a tapland in your first three land drops) — hand-rolled six times on 2026-09-20."""

    def test_hypergeometric_values(self):
        assert deck.tapped_in_first_drops(24, 0) is None
        assert abs(deck.tapped_in_first_drops(24, 1) - 3 / 24) < 1e-9
        assert deck.tapped_in_first_drops(24, 24) == 1.0
        assert 0.6 < deck.tapped_in_first_drops(24, 7) < 0.7      # 1 - C(17,3)/C(24,3)


class TestTypedBasicFetches:
    """2026-10-23 (deck-89 tooling Batch 2): a TYPED basic fetch — a hideout's "basic
    Forest, Plains, or Island card", Maestros Theater, the Landscapes — was credited with
    every colour the deck runs a basic of. Deck 89 read Maestros Theater (Island / Swamp /
    Mountain) as a green source, and `suggest --lands 89` priced three hideouts as BRG
    tri-lands above every untapped dual."""

    HIDEOUT = ("When this land enters, sacrifice it. When you do, search your library for a "
               "basic Forest, Plains, or Island card, put it onto the battlefield tapped, then "
               "shuffle and you gain 1 life.")
    WILDS = ("{T}, Sacrifice this land: Search your library for a basic land card, put it "
             "onto the battlefield tapped, then shuffle.")

    def _cd(self):
        return {"brokers hideout": {"name": "Brokers Hideout", "type": "Land",
                                    "text": self.HIDEOUT, "colors": ""},
                "evolving wilds": {"name": "Evolving Wilds", "type": "Land",
                                   "text": self.WILDS, "colors": ""}}

    def test_land_production_names_the_types(self):
        import lib
        assert lib.land_production(self.HIDEOUT)["fetch_types"] == frozenset("GWU")
        assert lib.land_production(self.WILDS)["fetch_types"] is None
        mixed = ("Search your library for a basic land card or a basic Plains card, put it "
                 "onto the battlefield tapped, then shuffle.")
        assert lib.land_production(mixed)["fetch_types"] is None     # "land" = any basic

    def test_a_typed_fetch_counts_only_the_basics_it_can_find(self):
        cards = [(1, "Brokers Hideout", "", ""), (1, "Evolving Wilds", "", ""),
                 (5, "Swamp", "", ""), (5, "Mountain", "", ""), (5, "Forest", "", "")]
        src, _nl, _t, notes = deck.deck_source_profile(cards, {}, {}, self._cd())
        assert src["G"] == 5 + 2            # both fetches reach a Forest
        assert src["B"] == 5 + 1 and src["R"] == 5 + 1   # only the untyped one
        assert (1, "Brokers Hideout") in notes["fetch"]

    # 2026-12-27: a fetch for a land TYPE ("a Swamp or Forest card") matched no fetch pattern
    # and counted as ZERO sources, so `consistency` showed colours falling when one went in.
    CATACOMBS = ("{T}, Pay 1 life, Sacrifice this land: Search your library for a Swamp or "
                 "Forest card, put it onto the battlefield, then shuffle.")
    HORIZON = ("If you were the starting player, this land enters tapped.\n{T}, Sacrifice this "
               "land: Search your library for a land card with a basic land type, put it onto "
               "the battlefield, then shuffle.")

    def _tcd(self):
        return dict(self._cd(), **{
            "verdant catacombs": {"name": "Verdant Catacombs", "type": "Land",
                                  "text": self.CATACOMBS, "colors": ""},
            "potential horizon": {"name": "Potential Horizon", "type": "Land",
                                  "text": self.HORIZON, "colors": ""},
            "watery grave": {"name": "Watery Grave", "type": "Land — Island Swamp",
                             "text": "({T}: Add {U} or {B}.)\nAs this land enters, you may pay "
                                     "2 life. If you don't, it enters tapped.", "colors": "U/B"}})

    def test_typed_fetch_is_read_and_stays_apart_from_a_basic_fetch(self):
        import lib
        assert lib.typed_fetch(self.CATACOMBS) == (frozenset("BG"), False)
        assert lib.typed_fetch(self.HORIZON) == (frozenset("WUBRG"), False)
        assert lib.typed_fetch(self.HIDEOUT) is None and lib.typed_fetch(self.WILDS) is None
        p = lib.land_production(self.CATACOMBS)
        assert p["fetch_land"] == frozenset("BG") and not p["fetch"] and not p["free"]
        assert lib.land_production(self.WILDS)["fetch_land"] is None
        # A land that costs {3} to crack for ANY land is not a source on curve.
        assert lib.typed_fetch("{3}, {T}, Sacrifice this land: Search your library for a land "
                               "card, put it onto the battlefield tapped, then shuffle.") is None

    def test_a_typed_fetch_counts_the_basics_of_its_types(self):
        cards = [(1, "Verdant Catacombs", "", ""), (5, "Swamp", "", ""), (5, "Island", "", "")]
        src, _nl, _t, notes = deck.deck_source_profile(cards, {}, {}, self._tcd())
        assert (src["B"], src["U"], src["G"]) == (6, 5, 0)      # no Forest to find
        assert notes["fetch-type"] == [(1, "Verdant Catacombs")] and not notes["fetch"]

    def test_a_typed_dual_widens_it(self):
        cards = [(1, "Verdant Catacombs", "", ""), (1, "Watery Grave", "", ""),
                 (5, "Forest", "", "")]
        src = deck.deck_source_profile(cards, {}, {}, self._tcd())[0]
        assert (src["G"], src["B"], src["U"]) == (6, 2, 2)      # Grave is a Swamp: {U} too

    def test_a_typed_fetch_with_nothing_to_find_counts_as_nothing(self):
        cards = [(2, "Verdant Catacombs", "", ""), (5, "Mountain", "", "")]
        src = deck.deck_source_profile(cards, {}, {}, self._tcd())[0]
        assert src == {"W": 0, "U": 0, "B": 0, "R": 5, "G": 0}

    def test_reach_says_whether_the_found_land_can_enter_untapped(self):
        triome = (1, frozenset("BG"), {"free": {"B", "G", "U"}, "gated": {}}, "unconditional")
        swamp = (3, frozenset("B"), None, None)
        assert deck.typed_fetch_reach(frozenset("G"), [triome, swamp]) == (set("BGU"), 1, False)
        assert deck.typed_fetch_reach(frozenset("BG"), [triome, swamp]) == (set("BGU"), 4, True)
        assert deck.typed_fetch_reach(frozenset("R"), [triome, swamp]) == (set(), 0, False)

    def test_land_value_prices_a_typed_fetch_by_reach_and_arrival(self):
        import wishlist
        def val(text, **kw):
            return wishlist._land_value({"Card Text": text, "Color(s)": ""}, set("BGU"), **kw)
        full = val(self.CATACOMBS, fetch_reach=(set("BGU"), True))
        assert full == val("{T}, Pay 1 life, Sacrifice this land: Search your library for a basic "
                           "land card, put it onto the battlefield, then shuffle.")     # Vista
        assert full > val(self.CATACOMBS, fetch_reach=(set("BGU"), False))   # only a triome left
        assert full > val(self.CATACOMBS) > val("{T}: Add {C}.")     # deckless: its named types
        # Potential Horizon enters tapped when you go first: less than a clean fetch.
        assert val(self.HORIZON, fetch_reach=(set("BGU"), True)) < full

    def test_land_value_prices_the_hideout_as_one_colour_in_brg(self):
        import wishlist
        hide = wishlist._land_value({"Card Text": self.HIDEOUT, "Color(s)": ""}, set("BRG"))
        wilds = wishlist._land_value({"Card Text": self.WILDS, "Color(s)": ""}, set("BRG"))
        assert hide < wilds


class TestEntryTurnOnlyColour:
    """Mirrex makes any colour only the turn it enters; a deck count must not treat it as a
    five-colour source, and the notes must still say why it is missing (2026-11-06)."""

    MIRREX = ("{T}: Add {C}.\n{T}: Add one mana of any color. Activate only if this land "
              "entered this turn.\n{3}, {T}: Create a 1/1 colorless Phyrexian Mite artifact "
              "creature token with toxic 1.")

    def test_mirrex_is_labelled_and_not_counted(self):
        cd = {"mirrex": {"name": "Mirrex", "type": "Land", "text": self.MIRREX, "colors": ""}}
        cards = [(1, "Mirrex", "", ""), (5, "Plains", "", "")]
        src, nl, _t, notes = deck.deck_source_profile(cards, {}, {}, cd)
        assert nl == 6
        assert src["W"] == 5 and src["G"] == 0
        assert (1, "Mirrex") in notes["entry"] and not notes["any"]


class TestFetchPoolPressure:
    """A basic fetch is priced on its FIRST search; deck 89 ran 11 basic fetches against 10
    basics with a commander that replays them, and nothing said the basics run out."""

    WILDS = TestTypedBasicFetches.WILDS

    def _cd(self):
        return {"evolving wilds": {"name": "Evolving Wilds", "type": "Land",
                                   "text": self.WILDS, "colors": ""},
                "replayer": {"name": "Replayer", "type": "Creature",
                             "text": "You may play lands from your graveyard.", "colors": "G"}}

    def _notes(self, cards, cd):
        return deck.deck_source_profile(cards, {}, {}, cd)[3]

    def test_fires_when_fetches_reach_the_basic_count_and_names_a_replayer(self):
        cd = self._cd()
        cards = [(4, "Evolving Wilds", "", ""), (4, "Forest", "", ""), (1, "Replayer", "", "")]
        assert deck.fetch_pool_pressure(cards, self._notes(cards, cd), cd) == (
            4, 4, ["Replayer"])

    def test_silent_when_basics_outnumber_fetches_or_there_are_none(self):
        cd = self._cd()
        cards = [(3, "Evolving Wilds", "", ""), (8, "Forest", "", "")]
        assert deck.fetch_pool_pressure(cards, self._notes(cards, cd), cd) is None
        cards = [(8, "Forest", "", "")]
        assert deck.fetch_pool_pressure(cards, self._notes(cards, cd), cd) is None


class TestFetchTargetPressure:
    """A true fetch is priced on its FIRST search. Deck 84 (2026-12-27) ran three fetches
    over three findable lands, so the third could find nothing, and nothing said so."""

    CD = TestTypedBasicFetches()._tcd()

    def test_fires_when_the_fetches_reach_their_shared_targets(self):
        cards = [(2, "Verdant Catacombs", "", ""), (1, "Swamp", "", ""), (1, "Forest", "", ""),
                 (8, "Mountain", "", "")]
        assert deck.fetch_target_pressure(cards, self.CD) == [("Verdant Catacombs", 2, 2)]

    def test_silent_with_a_spare_target_or_no_fetch(self):
        cards = [(2, "Verdant Catacombs", "", ""), (2, "Swamp", "", ""), (1, "Forest", "", "")]
        assert deck.fetch_target_pressure(cards, self.CD) == []
        assert deck.fetch_target_pressure([(9, "Swamp", "", "")], self.CD) == []

    def test_a_target_two_fetches_share_is_counted_once(self):
        """Horizon and Catacombs both find the Grave: two fetches over it, not one each."""
        cards = [(1, "Verdant Catacombs", "", ""), (1, "Potential Horizon", "", ""),
                 (1, "Watery Grave", "", ""), (1, "Mountain", "", "")]
        assert deck.fetch_target_pressure(cards, self.CD) == [
            ("Verdant Catacombs", 1, 2), ("Potential Horizon", 2, 2)]

    def test_a_basic_fetch_is_not_a_true_fetch(self):
        cards = [(4, "Evolving Wilds", "", ""), (1, "Forest", "", "")]
        assert deck.fetch_target_pressure(cards, self.CD) == []

    def test_a_candidate_counts_itself(self):
        cards = [(1, "Verdant Catacombs", "", ""), (2, "Swamp", "", "")]
        assert deck.fetch_target_pressure(cards, self.CD) == []
        assert deck.fetch_target_pressure(
            cards, self.CD, candidate=("Bloodstained Mire", frozenset("BR"))) == [
                ("Verdant Catacombs", 2, 2), ("Bloodstained Mire", 2, 2)]


class TestBasicRebalanceHint:
    """No surface asked whether a deck's EXISTING basics sit in the right colours; deck 89's
    Forest-for-Mountain fix was found by hand-built scratch variants (2026-10-23)."""

    def _deck(self, mountains, forests):
        cards = [(1, f"Green {i}", "", "") for i in range(20)]
        cards += [(1, "Red One", "", ""), (mountains, "Mountain", "", ""),
                  (forests, "Forest", "", "")]
        mana = {f"green {i}": ("{1}{G}{G}", 3) for i in range(20)}
        mana["red one"] = ("{2}{R}", 3)
        sources = {"W": 0, "U": 0, "B": 0, "R": mountains, "G": forests}
        return cards, mana, sources

    def test_proposes_moving_a_basic_from_the_over_served_colour(self):
        cards, mana, src = self._deck(mountains=10, forests=7)
        hint = deck.basic_rebalance_hint(cards, mana, src, 60, {}, {})
        assert hint and hint[:2] == ("R", "G") and hint[2] > deck._REBALANCE_MIN_GAIN
        # the cost to the colour losing a basic is reported, not hidden
        assert any(n == "Red One" and after < before for n, before, after in hint[3])

    def test_silent_below_the_floor_and_never_moves_the_last_basic(self):
        cards, mana, src = self._deck(mountains=1, forests=16)
        assert deck.basic_rebalance_hint(cards, mana, src, 60, {}, {}) is None


class TestDeck89RolePatternHoles:
    """2026-10-23 (deck-89 tooling Batch 3): four cards that drive deck 89 scored no role
    (or no engine side), so `cuts` offered Dryad of the Ilysian Grove as the deck's #1 cut
    and `engines` read "counters: 15 enablers / 1 payoff". Printed text, per G-67."""

    AZUSA = "You may play two additional lands on each of your turns."
    DRYAD = ("You may play an additional land on each of your turns.\n"
             "Lands you control are every basic land type in addition to their other types.")
    SCALES = ("If one or more +1/+1 counters would be put on a creature you control, that "
              "many plus one +1/+1 counters are put on it instead.")
    SEASON = ("If an effect would create one or more tokens under your control, it creates "
              "twice that many of those tokens instead.\nIf an effect would put one or more "
              "counters on a permanent you control, it puts twice that many of those "
              "counters on that permanent instead.")
    LUKKA_M4 = ("−4: Lukka deals X damage divided as you choose among any number of target "
                "creatures and/or planeswalkers, where X is the greatest power among "
                "creatures you control as you activate this ability.")
    BUSHMASTER = ("Deathtouch\nEach other creature you control with a +1/+1 counter on it "
                  "has deathtouch.")
    HALVER = ("If an opponent would put one or more counters on a permanent or player, they "
              "put half that many of each of those kinds of counters on that permanent or "
              "player instead, rounded down.")

    def test_extra_land_drops_are_ramp(self):
        assert "Ramp / fixing" in deck.classify_roles(self.AZUSA)
        assert "Ramp / fixing" in deck.classify_roles(self.DRYAD)

    def test_replacement_multipliers_are_payoffs(self):
        assert "Payoff / engine" in deck.classify_roles(self.SCALES)
        assert "Payoff / engine" in deck.classify_roles(self.SEASON)

    def test_an_opponent_halving_clause_is_not_a_payoff(self):
        # NEGATIVE assertion (G-67's mass-bounce lesson): a pattern made broader by
        # accident passes every positive test.
        assert "Payoff / engine" not in deck.classify_roles(self.HALVER)

    def test_divided_x_damage_is_removal(self):
        assert "Removal (spot)" in deck.classify_roles(self.LUKKA_M4)

    def test_counters_engine_reads_creatures_with_counters_and_counter_doublers(self):
        assert "payoff" in deck.engine_roles(self.BUSHMASTER).get("counters", set())
        assert "payoff" in deck.engine_roles(self.SEASON).get("counters", set())


class TestHomesLanes:
    """suggest-homes resource / multiplier / needs lanes (2026-11-20). Synthetic card data,
    so the pins hold whatever the roster does."""

    def _cd(self, rows):
        return {n.lower(): {"name": n, "type": t, "text": x, "power": "1", "colors": c}
                for n, t, x, c in rows}

    # --- what a multiplier and a feeder are ---
    def test_plus_one_replacements_are_multipliers(self):
        assert deck.multiplier_axes("If one or more +1/+1 counters would be put on a "
                                    "creature you control, that many plus one +1/+1 "
                                    "counters are put on it instead.") == {"counters"}
        assert deck.multiplier_axes("If you would create one or more tokens, instead create "
                                    "those tokens plus an additional Food token.") == {"tokens"}
        assert deck.multiplier_axes("Draw a card.") == set()

    def test_enters_with_counters_is_a_feeder(self):
        assert "counters" in deck.feeder_axes(
            "Other creatures you control enter with an additional +1/+1 counter on them.")
        assert "tokens" in deck.feeder_axes(
            "{2}, {T}: Create a tapped token that's a copy of target token you control.")

    def test_artifact_payoff_reads_the_tagger_pattern(self):
        assert deck.artifact_payoff("Whenever a nontoken artifact you control enters, "
                                    "put a quest counter on this enchantment.")
        assert not deck.artifact_payoff("Destroy target creature.")

    # --- each lane clears only at its floor ---
    def test_artifact_count_lane_floor(self):
        floor = deck._LANE_CALIB["artifact count"][0]
        cd = self._cd([("Gear", "Artifact", "", "")])
        pay = "Artifact creatures you control get +1/+1."
        assert not deck.resource_lane_hits(pay, "Enchantment", [(floor - 1, "Gear", "", "")], cd)
        hits = deck.resource_lane_hits(pay, "Enchantment", [(floor, "Gear", "", "")], cd)
        assert [h[0] for h in hits] == ["artifact count"]

    def test_an_artifact_meets_the_artifact_payoff_lane(self):
        floor = deck._LANE_CALIB["artifact payoffs"][0]
        cd = self._cd([("Payer", "Creature", "Artifacts you control get +1/+0.", "")])
        land = "{T}: Add {U}."
        assert not deck.resource_lane_hits(land, "Artifact Land", [(floor - 1, "Payer", "", "")], cd)
        assert deck.resource_lane_hits(land, "Artifact Land", [(floor, "Payer", "", "")], cd)
        # …and a non-artifact with the same text does not
        assert not deck.resource_lane_hits(land, "Land", [(floor, "Payer", "", "")], cd)

    def test_a_feeder_meets_a_multiplier_deck(self):
        floor = deck._LANE_CALIB["counters multipliers"][0]
        cd = self._cd([("Scales", "Enchantment",
                        "If one or more +1/+1 counters would be put on a creature you "
                        "control, that many plus one +1/+1 counters are put on it instead.", "G")])
        feeder = "Put a +1/+1 counter on each other creature you control."
        assert not deck.resource_lane_hits(feeder, "Creature", [(floor - 1, "Scales", "", "")], cd)
        hits = deck.resource_lane_hits(feeder, "Creature", [(floor, "Scales", "", "")], cd)
        assert ("counters multipliers", floor) == hits[0][:2]

    def test_lanes_reach_the_shared_overlay(self):
        floor = deck._LANE_CALIB["artifact payoffs"][0]
        cd = self._cd([("Payer", "Creature", "Artifacts you control get +1/+0.", "")])
        cards = [(floor, "Payer", "", "")]
        assert deck.structural_overlay_hit("{T}: Add {U}.", cards, cd, card_type="Artifact Land")
        assert not deck.structural_overlay_hit("{T}: Add {U}.", cards, cd)   # type unknown

    def test_lane_boost_is_bounded(self):
        assert deck.lane_boost(("artifact count", 9, 10, 20)) == 0.0
        assert 0 < deck.lane_boost(("artifact count", 10, 10, 20)) <= deck._LANE_CAP
        assert deck.lane_boost(("artifact count", 999, 10, 20)) == deck._LANE_CAP

    # --- the needs lane ---
    def test_needs_axis(self):
        assert deck.needs_axis("Destroy target creature.", "Instant") == "interaction"
        # A land has no needs lane: `suggest-homes` measures it instead (2026-12-28).
        assert deck.needs_axis("{T}: Add {U} or {R}.", "Land") is None
        assert deck.needs_axis("Destroy target creature.", "Land") is None
        assert deck.needs_axis("Draw a card.", "Sorcery") is None

    def test_the_top_theme_branch_asks_the_overlay_for_a_generic_theme(self):
        # a SPECIFIC top theme still mints alone; a generic one (in the signature) needs it
        assert deck.fit_strength(["Cat"], {"Cat": 10}, "", 8, 8) == "KEY"
        assert deck.fit_strength(["tokens"], {"tokens": 10}, "", 8, 8,
                                 signature={"tokens"}) == "role-player"
        assert deck.fit_strength(["tokens"], {"tokens": 10}, "", 8, 8,
                                 signature={"tokens"}, overlay=lambda: True) == "KEY"

    def test_needs_lane_is_bounded_and_skips_saturated_decks(self, monkeypatch):
        # Interaction counts per fake deck; the A line at 60 cards is TIER_FLOOR_REQ['A'][0].
        aline = deck.TIER_FLOOR_REQ["A"][0]
        counts = {f"d{i}": aline - 3 + i for i in range(10)}   # aline-3 … aline+6
        monkeypatch.setattr(deck, "deck_role_counts", lambda cards, cd: (cards[0][0], 0))
        cands = [({"id": k, "path": k}, {"format": "Standard"}, [(v, "X", "", "")], {"B"}, [2, 3], None)
                 for k, v in counts.items()]
        rows = deck._needs_lane_rows("interaction", cands, {}, {"text": "", "colors": "B"})
        ids = [r[1]["id"] for r in rows]
        assert len(rows) <= deck._NEEDS_LANE_K
        assert ids[0] == "d0"                                 # fewest interaction first
        assert all(counts[i] - aline <= deck._NEEDS_INT_HEADROOM for i in ids)



class TestRemovalUpgradeAndBlinkLanes:
    """E1/E2 (2026-11-29): the needs lane's upgrade path and the blink enter-value lane."""

    @staticmethod
    def _cd(rows):
        return {n.lower(): {"name": n, "type": t, "text": x, "power": "", "colors": "B"}
                for n, t, x in rows}

    # --- E1: the four axes ---
    def test_traits_read_speed_scope_and_conditions(self):
        cd = self._cd([("Murder", "Instant", "Destroy target creature."),
                       ("Shock", "Instant", "Shock deals 2 damage to any target."),
                       ("Verse", "Instant", "Exile target monocolored permanent."),
                       ("Edict", "Sorcery", "Each opponent sacrifices a creature of their choice.")])
        assert deck.interaction_traits(cd["murder"], 3) == (3, 1, 0, 1)
        assert deck.interaction_traits(cd["shock"], 1) == (1, 1, 1, 0)    # damage is bounded
        assert deck.interaction_traits(cd["verse"], 2)[2:] == (1, 0)      # wide, colour-scoped
        assert deck.interaction_traits(cd["edict"], 2) == (2, 0, 0, 0)

    def test_only_spells_are_answers_to_replace(self):
        cd = self._cd([("Body", "Creature — Elf", "When this creature enters, destroy target creature."),
                       ("Wipe", "Sorcery", "Destroy all creatures.")])
        assert deck.interaction_traits(cd["body"], 3) is None      # removal riding on a body
        assert deck.interaction_traits(cd["wipe"], 4) is None      # a sweeper is another job

    def test_upgrade_axes_counts_strict_wins_only(self):
        assert deck.upgrade_axes((2, 1, 0, 0), (3, 0, 0, 1)) == ["MV", "speed"]
        assert deck.upgrade_axes((3, 0, 0, 1), (3, 0, 0, 1)) == []

    def test_weakest_interaction_is_fewest_virtues_then_highest_mv(self):
        cd = self._cd([("Murder", "Instant", "Destroy target creature."),
                       ("Slow", "Sorcery", "Destroy target creature with power 4 or greater."),
                       ("Slower", "Sorcery", "Destroy target creature with power 3 or less.")])
        mana = {"murder": ("{1}{B}{B}", 3), "slow": ("{B}", 1), "slower": ("{3}{B}", 4)}
        cards = [(1, "Murder", "", ""), (1, "Slow", "", ""), (1, "Slower", "", "")]
        assert deck.weakest_interaction(cards, cd, mana)[0] == "Slower"

    def test_upgrade_rows_reach_a_supplied_deck_and_are_bounded(self, monkeypatch):
        aline = deck.TIER_FLOOR_REQ["A"][0]
        monkeypatch.setattr(deck, "deck_role_counts", lambda cards, cd: (aline + 9, 0))
        cd = self._cd([("Slow", "Sorcery", "Destroy target creature with power 4 or greater.")])
        mana = {"slow": ("{3}{B}", 4)}
        cands = [({"id": f"d{i}", "path": ""}, {"format": "Standard"}, [(1, "Slow", "", "")],
                  {"B"}, [2], None) for i in range(4)]
        new = {"type": "Instant", "text": "Destroy target creature.", "colors": "B"}
        # without the mana table there is no upgrade path, and every deck is above headroom
        assert deck._needs_lane_rows("interaction", cands, cd, new) == []
        rows = deck._needs_lane_rows("interaction", cands, cd, new, mana=mana, card_mv=2)
        assert len(rows) == deck._UPGRADE_MAX_ROWS
        assert all(r[6] == "role-player" and "[upgrade: replaces Slow" in r[5] for r in rows)
        # one axis is not enough (owner's bar: two of four)
        assert deck._needs_lane_rows("interaction", cands, cd,
                                     {"type": "Sorcery", "text": "Destroy target creature.",
                                      "colors": "B"}, mana=mana, card_mv=5) == []

    # --- E2: the blink lane ---
    def test_blink_enter_value(self):
        assert deck.blink_enter_value("Troi", "Other creatures you control enter with an "
                                      "additional +1/+1 counter on them.", "Creature") == "others"
        assert deck.blink_enter_value("Elf Seer", "When Elf Seer enters, draw a card.",
                                      "Creature — Elf") == "own"
        assert deck.blink_enter_value("Ring", "When this permanent enters, draw a card.",
                                      "Artifact") is None          # not a creature to blink
        assert deck.blink_enter_value("Bear", "Trample", "Creature") is None

    def test_self_counters_are_reset_by_blink(self):
        assert deck.blink_resets_counters("Mikaeus", "Mikaeus enters with X +1/+1 counters on it.")
        assert deck.blink_enter_value("Mikaeus", "Mikaeus enters with X +1/+1 counters on it.",
                                      "Creature") is None
        assert not deck.blink_resets_counters("Troi", "Other creatures you control enter with "
                                              "an additional +1/+1 counter on them.")

    def test_blink_lane_floor_reads_text_not_tags(self):
        floor = deck._LANE_CALIB["blink effects"][0]
        blink = ("Exile target creature you control, then return that card to the "
                 "battlefield under its owner's control.")
        cd = self._cd([("Flicker", "Instant", blink)])
        etb = "When Seer enters, draw a card."
        below = [(floor - 1, "Flicker", "", "")]
        at = [(floor, "Flicker", "", "")]
        assert not deck.resource_lane_hits(etb, "Creature", at, cd)              # no name: off
        assert not deck.resource_lane_hits(etb, "Creature", below, cd, card_name="Seer")
        hits = deck.resource_lane_hits(etb, "Creature", at, cd, card_name="Seer")
        assert hits and hits[0][:2] == ("blink effects", floor)


class TestFixerActivationCost:
    """2026-11-20: the rainbow-fixer rate prices the ability that delivers the mana."""

    GASEOUS = ('{T}: Add {C}.\n{5}{U}, {T}, Sacrifice this land: Draw two cards. Create a '
               'tapped Planet land token named New Planet with "{T}: Add one mana of any color."')

    def test_planet_maker_land_is_priced_by_its_activation(self):
        assert deck._fixer_rate(self.GASEOUS, 0) == pytest.approx(2.0 / 6)

    def test_a_tap_for_any_colour_land_stays_full(self):
        assert deck._fixer_rate("{T}: Add one mana of any color.", 0) == 1.0

    def test_a_static_grant_has_no_cost_of_its_own(self):
        t = 'Lands you control have "{T}: Add one mana of any color."'
        assert deck._fixer_activation_mv(t, t.find("Add")) is None

    def test_card_mv_wins_when_higher(self):
        # a {1}-activated rainbow source on a 4-drop is still priced at 4
        assert deck._fixer_rate("{1}, {T}: Add one mana of any color.", 4) == 0.5


class TestDoublerTypeScope:
    """2026-11-20: G-33's known gap — a TYPE-scoped doubler counts only its tribe."""

    def test_reads_the_two_type_templatings(self):
        assert deck.doubler_type_scope(
            "If a triggered ability of a Shaman or another Wizard you control triggers, "
            "that ability triggers an additional time.") == ("Shaman", "Wizard")
        assert deck.doubler_type_scope(
            "If a triggered ability of a Ninja creature you control triggers, that ability "
            "triggers an additional time.") == ("Ninja",)
        assert deck.doubler_type_scope(
            "If a Wizard you control entering causes a triggered ability of a permanent you "
            "control to trigger, that ability triggers an additional time.") == ("Wizard",)

    def test_non_subtype_scope_stays_unrestricted(self):
        # Traveling Chocobo: "a land or Bird" — half-reading it would drop the landfall axis
        assert deck.doubler_type_scope(
            "If a land or Bird you control entering the battlefield causes a triggered "
            "ability of a permanent you control to trigger, that ability triggers an "
            "additional time.") is None
        assert deck.doubler_type_scope("twice that many of those tokens") is None

    def test_support_counts_only_the_scoped_tribe_and_changelings(self):
        trig = "Whenever this creature attacks, draw a card."
        cd = {
            "ninja a": {"type": "Creature — Human Ninja", "text": trig},
            "rogue b": {"type": "Creature — Human Rogue", "text": trig},
            "shifter c": {"type": "Creature — Shapeshifter", "text": "Changeling\n" + trig},
        }
        cards = [(1, "Ninja A", "X", "1"), (2, "Rogue B", "X", "2"), (1, "Shifter C", "X", "3")]
        assert deck.doubler_support("triggers", cards, cd) == 4
        assert deck.doubler_support("triggers", cards, cd, types=("Ninja",)) == 2


# --------------------------------------------------------------------------- #
# coverage — what no deck on the roster plays (2026-12-29)
# --------------------------------------------------------------------------- #
class TestCoverageStyles:
    """`coverage_styles` decides whether a style counts as played, so a shape that reads a
    near neighbour hides a real gap. Oracle text is copied from the cards named."""

    @pytest.mark.parametrize("name,tags,text,want", [
        ("Nadaar, Selfless Paladin", (), "Whenever Nadaar, Selfless Paladin enters or "
         "attacks, venture into the dungeon.", "dungeons"),
        ("Ghostly Prison", (), "Creatures can't attack you unless their controller pays {2} "
         "for each creature they control that's attacking you.", "fog and pillow fort"),
        ("Thalia, Guardian of Thraben", (), "First strike\nNoncreature spells cost {1} more "
         "to cast.", "taxes and locks"),
        ("Mill step", (), "Target player mills three cards.", "milling the opponent"),
        ("Energy by tag alone", ("energy",), "", "energy"),
        ("Duress", (), "Target opponent reveals their hand. You choose a noncreature, "
         "nonland card from it. That player discards that card.", "hand attack"),
        ("Wrath of God", (), "Destroy all creatures. They can't be regenerated.",
         "board wipes"),
        ("Bone Miser", (), "Whenever you discard a creature card, create a 2/2 black Zombie "
         "creature token.", "discarding your own cards"),
        ("Facet Reader", (), "{1}, {T}: Draw a card, then discard a card.",
         "discarding your own cards"),
    ])
    def test_a_card_reads_as_its_style(self, name, tags, text, want):
        assert want in deck.coverage_styles(tags, text)

    @pytest.mark.parametrize("name,text,never", [
        # A one-turn freeze is a tempo effect, not a lock (found on the first real run).
        ("a freeze", "Tap up to two target creatures. Those creatures don't untap during "
         "their next untap step.", "taxes and locks"),
        ("Pact of Negation", "Counter target spell.\nAt the beginning of your next upkeep, "
         "pay {3}{U}{U}. If you don't, you lose the game.", "alternate wins"),
        ("Storm's Wrath", "Storm's Wrath deals 4 damage to each creature and each "
         "planeswalker.", "storm"),
        ("a reminder", "Ward {2} (Whenever this creature becomes the target of a spell, "
         "that player ventures.) (To venture into the dungeon, enter it.)", "dungeons"),
        ("Ral Zarek, Guest Lecturer", "\u22121: Any number of target players each discard a "
         "card.", "discarding your own cards"),
        ("Duress", "Target opponent reveals their hand. You choose a noncreature, nonland "
         "card from it. That player discards that card.", "discarding your own cards"),
        ("Spectral Snatcher", "Ward\u2014Discard a card.", "discarding your own cards"),
        ("a cycling reminder", "Cycling {2} ({2}, Discard this card: Draw a card.)",
         "discarding your own cards"),
    ])
    def test_a_near_neighbour_does_not(self, name, text, never):
        assert never not in deck.coverage_styles((), text)

    def test_every_named_tag_is_a_live_pool_tag(self):
        """A misspelt tag would make its style read as having no cards, silently."""
        live = {t for m in deck.load_card_meta().values() for t in m["synergies"]}
        dead = {t for want in deck._COVERAGE_TAGS.values() for t in want} - live
        assert not dead

    @pytest.mark.parametrize("best,want", [(12, "played"), (11, "side"), (6, "side"),
                                           (5, "none"), (0, "none")])
    def test_levels(self, best, want):
        assert deck.coverage_level(best, 12) == want

    def test_the_deepest_pair_is_by_identity(self):
        sets = [{"U"}, {"B"}, {"U", "B"}, set(), {"R", "B"}, {"W", "U", "B"}]
        assert deck._deepest_pair(sets) == (4, "UB")


@pytest.fixture(scope="module")
def brawl_coverage():
    return deck.roster_coverage("brawl")


class TestRosterCoverage:
    """Contracts on the live roster, never its current gaps (those are meant to close)."""

    def test_the_bar_scales_with_deck_size(self, brawl_coverage):
        assert brawl_coverage["bar"] == 12          # 7 per 60, rounded up at 100 cards

    def test_every_deck_sits_in_exactly_one_colour_combination(self, brawl_coverage):
        rows = brawl_coverage["colors"]
        assert len({r["key"] for r in rows}) == len(rows) == 32
        assert sorted(i for r in rows for i in r["decks"]) == sorted(brawl_coverage["decks"])

    def test_a_brawl_deck_is_filed_under_its_commanders_identity(self, brawl_coverage):
        at = {i: r["key"] for r in brawl_coverage["colors"] for i in r["decks"]}
        for d in deck.roster_decks():
            if d["id"] in at:
                meta, _cards = deck.parse_deck_file(d["path"])
                assert at[d["id"]] == deck._color_key(deck.commander_identity_lock(meta))

    def test_a_tribe_needs_a_payoff_and_to_be_a_creature_type(self, brawl_coverage):
        names = {r["name"] for r in brawl_coverage["tribes"]}
        assert all(r["payoffs"] > 0 for r in brawl_coverage["tribes"])
        assert "Goblin" in names
        assert not names & {"Equipment", "Saga", "Food", "Treasure", "Aura"}

    def test_the_word_lookup_agrees_with_the_payoff_predicate(self, brawl_coverage):
        """The lookup only exists for speed; handing `tribe_payoff_refs` the types outright
        must give the same counts, irregular plurals included."""
        want = {"Mouse", "Elf", "Werewolf", "Fox", "Ally"}
        leg, got = deck.load_legalities(), dict.fromkeys(want, 0)
        for r in deck.load_pool_rows():
            if "brawl" in leg.get(r["Card Name"].lower(), ()):
                for t in deck.tribe_payoff_refs(r["Card Name"], r["Card Text"], want):
                    got[t] += 1
        rows = {r["name"]: r["payoffs"] for r in brawl_coverage["tribes"]}
        assert {t: rows.get(t, 0) for t in want} == got

    def test_commanders_whose_colours_hold_the_style_come_first_then_owned(self, brawl_coverage):
        """Emrakul, the World Anew led "stealing permanents" on the first run, with three
        stealing cards a colourless deck could play."""
        data, bar = deck.load_card_data(), brawl_coverage["bar"]
        for r in brawl_coverage["styles"] + brawl_coverage["tribes"]:
            order = [(x[3] < bar, not x[2]) for x in r["legends"]]
            assert order == sorted(order)
            for name, _ck, _own, depth in r["legends"][:3]:
                assert "Legendary" in data[name.lower()]["type"]
                assert 0 < depth <= r["pool"]

    def test_every_deck_has_exactly_one_plan_and_it_is_the_tier_floors(self, brawl_coverage):
        plans = brawl_coverage["plans"]
        assert set(plans) == {"aggro", "midrange", "control", "combo"}
        assert sorted(i for ids in plans.values() for i in ids) == \
            sorted(brawl_coverage["decks"])
        for p, ids in plans.items():
            for i in ids[:2]:
                assert deck.deck_quality_vector(deck.find_deck(i))["plan"] == p

    def test_a_deck_with_no_plan_header_is_disclosed(self, brawl_coverage):
        want = {d["id"] for d in deck.roster_decks() if d["id"] in brawl_coverage["decks"]
                and not (deck.parse_deck_file(d["path"])[0].get("plan") or "").strip()}
        assert set(brawl_coverage["plans_read"]) == want

    def test_common_themes_are_reported_and_only_there(self, brawl_coverage):
        common = {r["name"]: r for r in brawl_coverage["common"]}
        assert {"tokens", "counters", "lifegain", "sacrifice", "graveyard"} <= set(common)
        assert not set(common) & {r[0] for r in brawl_coverage["other"]}
        for r in common.values():
            assert (r["decks"] > 0) == (r["level"] == "played")
            assert r["decks"] <= len(brawl_coverage["decks"])

    def test_no_tagged_mechanic_drops_out_of_the_report(self, brawl_coverage):
        """Side-level tags outside the style table were filtered out with no word."""
        bar = brawl_coverage["bar"]
        named = {r[0] for r in brawl_coverage["other"]} | \
            {r["name"] for r in brawl_coverage["common"]} | \
            {t for want in deck._COVERAGE_TAGS.values() for t in want} | \
            deck._COVERAGE_ANSWERED
        for t in ("connive", "cycling", "scry", "amass"):
            assert t in named
        for _t, _n, best, level in brawl_coverage["other"]:
            assert level == deck.coverage_level(best[0], bar)
        assert not {r[0].lower() for r in brawl_coverage["other"]} & set(deck.BASICS)

    def test_the_view_prints_plans_side_mechanics_and_common_themes(self, capsys):
        assert deck.cmd_coverage(argparse.Namespace(fmt="brawl", limit=3)) == 0
        out = capsys.readouterr().out
        for head in ("Game plan", "other mechanics:", "Common themes", "some deck does play"):
            assert head in out
        assert "(deck )" not in out

    def test_an_unknown_format_is_refused(self, capsys):
        args = argparse.Namespace(fmt="brawll", limit=5)
        assert deck.cmd_coverage(args) == 1
        assert "unknown format" in capsys.readouterr().err

    def test_a_format_with_no_decks_says_so(self, monkeypatch, capsys):
        monkeypatch.setattr(deck, "roster_decks", lambda: [])
        assert deck.cmd_coverage(argparse.Namespace(fmt="standard", limit=5)) == 0
        assert "everything is uncovered" in capsys.readouterr().out
