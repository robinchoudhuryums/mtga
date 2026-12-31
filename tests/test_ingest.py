"""Unit tests for the ingest/tagging pure functions: import_arena parsing and the
tag_synergies heuristics (the source of every synergy tag downstream code relies on)."""
import pytest

import import_arena
import import_collection as ic
import lib
import tag_synergies as ts


class TestImportArenaParse:
    def test_basic_line(self):
        entries, warnings = import_arena.parse("Deck\n2 Llanowar Elves (DOM) 168")
        assert entries == [(2, "Llanowar Elves", "DOM", "168")]
        assert warnings == []

    def test_section_headers_skipped(self):
        entries, _ = import_arena.parse("Deck\n1 Shock (M19) 156\nSideboard\n2 Negate (M19) 69")
        assert (1, "Shock", "M19", "156") in entries
        assert (2, "Negate", "M19", "69") in entries

    def test_deck_plus_sideboard_copies_SUM(self):
        """Deck and Sideboard copies draw from the collection simultaneously: a Bo3
        export with 2+2 Duress proves 4 owned — max() recorded 2 (batch 5)."""
        entries, _ = import_arena.parse(
            "Deck\n2 Duress (M21) 96\nSideboard\n2 Duress (M21) 96")
        assert entries == [(4, "Duress", "M21", "96")]

    def test_two_deck_blocks_take_the_MAX_not_the_sum(self):
        """Decks share one collection: 2 Duress in each of two decks proves 2, not 4."""
        entries, _ = import_arena.parse(
            "Deck\n2 Duress (M21) 96\n\nDeck\n2 Duress (M21) 96")
        assert entries == [(2, "Duress", "M21", "96")]

    def test_companion_line_does_not_double_its_sideboard_row(self):
        entries, _ = import_arena.parse(
            "Companion\n1 Yorion, Sky Nomad (IKO) 232\n"
            "Deck\n4 Shock (M19) 156\n"
            "Sideboard\n1 Yorion, Sky Nomad (IKO) 232")
        assert (1, "Yorion, Sky Nomad", "IKO", "232") in entries

    def test_name_without_set(self):
        entries, _ = import_arena.parse("3 Forest")
        assert entries == [(3, "Forest", "", "")]

    def test_skip_basics(self):
        entries, _ = import_arena.parse("2 Llanowar Elves (DOM) 168\n9 Forest", skip_basics=True)
        assert entries == [(2, "Llanowar Elves", "DOM", "168")]

    def test_comment_and_blank_ignored(self):
        entries, warnings = import_arena.parse("# a comment\n\n// another\n1 Shock (M19) 156")
        assert entries == [(1, "Shock", "M19", "156")]
        assert warnings == []

    def test_unparseable_line_warns_not_dropped_silently(self):
        entries, warnings = import_arena.parse("this is not a card line")
        assert entries == []
        assert len(warnings) == 1


class TestMergeQuantities:
    def test_max_by_default(self):
        rows = [{"Card Name": "Shock", "Set Code": "M19", "Collector #": "156",
                 "Quantity Owned": "4", "Type": "", "Card Text": "", "Color(s)": "",
                 "Synergies": ""}]
        added, updated, _ = import_arena.merge(rows, [(2, "Shock", "M19", "156")], sum_mode=False)
        assert rows[0]["Quantity Owned"] == "4"  # max(4, 2) — a lower-bound line can't drop a count
        assert added == 0

    def test_sum_mode(self):
        rows = [{"Card Name": "Shock", "Set Code": "M19", "Collector #": "156",
                 "Quantity Owned": "1", "Type": "", "Card Text": "", "Color(s)": "",
                 "Synergies": ""}]
        import_arena.merge(rows, [(2, "Shock", "M19", "156")], sum_mode=True)
        assert rows[0]["Quantity Owned"] == "3"

    def test_new_printing_added(self):
        rows = []
        added, _, _ = import_arena.merge(rows, [(1, "Shock", "M19", "156")], sum_mode=False)
        assert added == 1 and rows[0]["Card Name"] == "Shock"

    def test_front_name_line_bumps_a_full_name_stored_printing(self):
        """BS2-02: the library stores a handful of DFCs under the full `A // B`
        name (the DSK Rooms), and Arena exports name the FRONT face — an
        exact-name key appended a second row for the same physical printing,
        silently splitting the owned count across two spellings."""
        rows = [{"Card Name": "Bottomless Pool // Locker Room", "Set Code": "DSK",
                 "Collector #": "43", "Quantity Owned": "1", "Type": "",
                 "Card Text": "", "Color(s)": "", "Synergies": ""}]
        added, updated, _ = import_arena.merge(
            rows, [(2, "Bottomless Pool", "DSK", "43")], sum_mode=False)
        assert added == 0 and updated == 1
        assert len(rows) == 1 and rows[0]["Quantity Owned"] == "2"
        assert rows[0]["Card Name"] == "Bottomless Pool // Locker Room"


class TestArenaOnlySetCodes:
    """2026-12-21, deck 106: Arena spells some sets differently from Scryfall (DAR = DOM,
    Y24 = YLCI), and a printed line in an Arena-only code appended a SECOND printing of a
    card already owned under the Scryfall code — every consumer sums across printings, so a
    lower-bound line became an over-count (four cards read 2 against a real 1)."""

    @staticmethod
    def _row(name, s, cn, q):
        return {"Card Name": name, "Set Code": s, "Collector #": cn, "Quantity Owned": q,
                "Type": "", "Card Text": "", "Color(s)": "", "Synergies": ""}

    def _remap(self, rows):
        pool = [self._row("Shalai, Voice of Plenty", "DOM", "35", ""),
                self._row("Hamza, Might of the Yathan", "YTDM", "21", ""),
                self._row("Shock", "M19", "156", "")]
        return import_arena.pool_remap(pool, rows)

    def test_arena_only_code_matches_the_owned_printing_by_max(self):
        rows = [self._row("Shalai, Voice of Plenty", "DOM", "35", "1")]
        added, updated, notes = import_arena.merge(
            rows, [(1, "Shalai, Voice of Plenty", "DAR", "35")], False, remap=self._remap(rows))
        assert added == 0 and len(rows) == 1 and rows[0]["Quantity Owned"] == "1"
        assert any("not a Scryfall set code" in n for n in notes)

    def test_new_card_in_an_arena_only_code_is_stored_under_the_pool_printing(self):
        rows = []
        added, _, _ = import_arena.merge(
            rows, [(1, "Hamza, Might of the Yathan", "Y25", "22")], False, remap=self._remap(rows))
        assert added == 1 and (rows[0]["Set Code"], rows[0]["Collector #"]) == ("YTDM", "21")

    def test_a_known_set_and_a_card_the_pool_lacks_are_left_as_pasted(self):
        rows = [self._row("Shock", "M19", "156", "1")]
        remap = self._remap(rows)
        import_arena.merge(rows, [(2, "Shock", "M19", "156"), (1, "Not In Pool", "ZZZ", "9")],
                           False, remap=remap)
        assert rows[0]["Quantity Owned"] == "2"
        assert [(r["Set Code"], r["Collector #"]) for r in rows if r["Card Name"] == "Not In Pool"] == [("ZZZ", "9")]


class TestTagsFor:
    def test_impending_maps_to_tempo(self):
        tags = ts.tags_for({"Type": "Enchantment Creature", "Card Text": "Impending 4—{1}{G}{G}"}, ["Impending"])
        assert "tempo" in tags and "cost-reduction" in tags

    def test_flavor_keyword_denylisted(self):
        # A Marvel flavor name must NOT become a synergy tag.
        tags = ts.tags_for({"Type": "Creature", "Card Text": ""}, ["Animal May-Ham"])
        assert "animal may-ham" not in [t.lower() for t in tags]

    def test_removal_from_text(self):
        assert "removal" in ts.tags_for({"Type": "Instant", "Card Text": "Destroy target creature."}, [])

    def test_forage_maps_to_graveyard_and_food(self):
        # Forage is a COST: "exile three cards from your graveyard or sacrifice a Food",
        # so it consumes exactly those two resources. It matters ONLY on the cards whose
        # text omits the reminder — 7 of the 9 forage cards quote it and already earn
        # both tags from text, so a text-only model looked like it worked. Traverse
        # Valley's whole text is "Kicker—Forage." and it was tagged neither.
        tags = ts.tags_for({"Type": "Sorcery", "Card Text": "Kicker—Forage."}, ["Forage"])
        assert "graveyard" in tags and "food" in tags

    def test_forage_does_not_imply_sacrifice(self):
        # Deliberately narrower than the reminder text reads: the keyword only means the
        # card MAY pay with a Food. Traverse Valley is a kicked land fetch, not a
        # sacrifice card, and cards that really do sacrifice earn the tag from their
        # own text.
        tags = ts.tags_for({"Type": "Sorcery", "Card Text": "Kicker—Forage."}, ["Forage"])
        assert "sacrifice" not in tags

    def test_renew_maps_to_graveyard_and_counters(self):
        """`renew` is the same COST+EFFECT shape as forage and maps to the two resources
        it touches: activated FROM YOUR GRAVEYARD, and it puts COUNTERS on a creature.

        Like forage — only more so — the mapping changes no stored tag: all 14 pool cards
        state the template without reminder text ("Exile this card from your graveyard:
        Put a +1/+1 counter ..."), so the TEXT rules already earn both. The mapping's real
        job is to DECLARE it a known mechanic, which is what stops it warning on every
        check_all run and keeps `is_noise_keyword` from ever suppressing it."""
        tags = ts.tags_for({"Type": "Creature — Human", "Card Text": "Renew"}, ["Renew"])
        assert "graveyard" in tags and "counters" in tags

    def test_renew_is_not_sacrifice_or_recursion(self):
        """Nothing is sacrificed, and the card never comes BACK — it is exiled to pay for
        the counters. A renew card in the yard is a resource to spend, not a rebuy, so
        tagging it `recursion` would point reanimator decks at cards that do not recur."""
        tags = ts.tags_for({"Type": "Creature — Human", "Card Text": "Renew"}, ["Renew"])
        assert "sacrifice" not in tags and "recursion" not in tags

    def test_triple_is_baselined_not_themed(self):
        """`triple` is NOT a mechanic — Scryfall surfaces the ordinary word from "deals
        triple that damage" / "Triple target creature's power". Its sibling `double`, which
        appears on the very same card (Tifa's Limit Break), was already baselined, so this
        matches the precedent rather than inventing a theme for three unrelated cards."""
        import check_keywords
        baseline = {ln.strip().lower() for ln in open(check_keywords.BASELINE,
                                                      encoding="utf-8") if ln.strip()}
        assert "triple" not in {k.lower() for k in ts.KEYWORD_THEMES}
        assert "triple" in baseline
        assert "double" in baseline, "the precedent this follows must still hold"
        # And the radar must be quiet about it — that is the whole point of the triage.
        assert not [k for k in check_keywords.check() if k[1].lower() == "triple"]


class TestExileCastTheme:
    """`exile cast` = the card is cast FROM EXILE, or pays off casting outside your hand.

    Closes the gap that made Spider-Verse return no fits at all and pointed Virtue of
    Loyalty at counters decks instead of the cast-from-exile deck its Adventure half feeds.
    """

    def _t(self, type_line, text):
        return ts.is_exile_cast_text(type_line, text.lower())

    def test_warp_plot_foretell_are_enablers(self):
        assert self._t("Creature", "Warp {1}{W} (You may cast this card from your hand for "
                                   "its warp cost...)")
        assert self._t("Creature", "Plot {3}{R} (You may pay {3}{R} and exile this card...)")

    def test_adventure_is_an_enabler_from_the_type_line(self):
        # The Adventure half exiles the card; you then cast the other half FROM EXILE.
        assert self._t("Enchantment // Instant — Adventure", "Create a 2/2 Knight token.")

    def test_payoff_side_shares_the_tag(self):
        assert self._t("Planeswalker", "Whenever you cast a spell from exile, this deals 2 "
                                       "damage to each opponent.")
        assert self._t("Enchantment", "Whenever you cast a spell from anywhere other than "
                                      "your hand, you may copy it.")
        assert self._t("Creature", "Whenever a permanent you control enters from exile, put "
                                   "a +1/+1 counter on each creature you control.")

    def test_plain_cards_are_not_tagged(self):
        assert not self._t("Instant", "Shock deals 2 damage to any target.")
        assert not self._t("Creature — Elf Druid", "{T}: Add {G}.")

    def test_impulse_stays_a_separate_concept(self):
        # Exiling from YOUR library to play the exiled card is `impulse`; the card itself
        # is not being cast out of exile, so it must not pick up `exile cast`.
        assert not self._t("Sorcery", "Exile the top two cards of your library. Until the "
                                      "end of your next turn, you may play those cards.")

    def test_tag_reaches_tags_for(self):
        tags = ts.tags_for({"Type": "Creature — Angel", "Card Text":
                            "Flying, lifelink\nWarp {1}{W} (You may cast this card from your "
                            "hand for its warp cost.)"}, ["Warp"])
        assert "exile cast" in tags


class TestKeywordFrequencyCountsDistinctCards:
    def test_a_dfc_counts_once(self, tmp_path):
        """card-mana.csv keys a DFC twice (front name AND full name), so a row-tally read a
        card-UNIQUE keyword as frequency 2 and it escaped the noise filter — which is how
        'Goblin Formula' (Norman Osborn only) reached the unindexed-mechanic radar."""
        p = tmp_path / "mana.csv"
        p.write_text("Card Name,Mana Cost,Mana Value,Keywords\n"
                     "Norman Osborn,{1}{U},2,Goblin Formula\n"
                     "Norman Osborn // Green Goblin,{1}{U},2,Goblin Formula\n"
                     "Shock,{R},1,\n", encoding="utf-8")
        ts._freq_cache.pop(str(p), None)
        freq, n = ts.keyword_frequencies(str(p))
        assert freq["goblin formula"] == 1, "a DFC's two rows are ONE card"
        assert n == 2


class TestHeistTheme:
    """`heist` = you cast a card out of an OPPONENT's zone.

    Distinct from the pre-existing `theft` tag, which means "gain control of" — stealing
    a permanent already on the battlefield. Two different mechanics; a deck built on one
    is not automatically helped by the other, so they stay separate tags.

    The scoping is the whole difficulty: the huge self-exile families (impulse draw,
    foretell, adventure) use nearly identical wording, and the cast clause usually sits
    in a DIFFERENT SENTENCE from the zone it came out of.
    """

    def _t(self, text):
        return ts.is_heist_text(text.lower())

    def test_same_sentence_form(self):
        assert self._t("Target opponent exiles the top four cards of their library. "
                       "You may cast those cards for as long as they remain exiled.")

    def test_cross_sentence_form(self):
        # The common templating: the exile and the permission are separate sentences,
        # which a single same-sentence regex structurally cannot connect.
        assert self._t("Whenever this creature deals combat damage to a player, exile "
                       "the top card of their library. You may play it this turn.")

    def test_cast_straight_from_their_graveyard(self):
        assert self._t("Cast target nonland card from an opponent's graveyard without "
                       "paying its mana cost.")
        assert self._t("Each opponent mills three cards, then you may cast a spell from "
                       "each opponent's graveyard without paying its mana cost.")

    def test_reanimating_their_creature_is_heist(self):
        assert self._t("Whenever this creature deals combat damage to a player, you may "
                       "put target creature card from that player's graveyard onto the "
                       "battlefield under your control.")

    def test_impulse_draw_is_not_heist(self):
        # Exiling from YOUR OWN library and playing it is the single biggest false-positive
        # family; the opponent-zone half of the match is what excludes it.
        assert not self._t("Exile the top two cards of your library. Until the end of your "
                           "next turn, you may play those cards.")

    def test_graveyard_hate_is_not_heist(self):
        # Regression: `(?:cast|play)` without \b matches the `play` inside "each PLAYer",
        # which tagged 13 graveyard-hate cards as heists.
        assert not self._t("Each player exiles a card from their graveyard.")
        assert not self._t("Each player shuffles up to three target cards from their "
                           "graveyard into their library.")

    def test_each_opponent_phrasing_matches(self):
        # Regression: the alternation `(?:an?|each|that )?` carried a trailing space on
        # `that ` but not on `each`, so "from EACH opponent's graveyard" never matched.
        assert self._t("You may cast a spell from each opponent's graveyard.")
        assert self._t("You may cast a spell from an opponent's graveyard.")
        assert self._t("You may cast a spell from that player's graveyard.")

    def test_from_among_those_cards(self):
        # Laughing Jasper Flint — a REPEATABLE heist engine that read as `Lizard; Rogue`
        # only, because the permission is "cast spells from among those cards" rather than
        # the "cast it/that" the first draft keyed on.
        assert self._t("At the beginning of your upkeep, exile the top X cards of target "
                       "opponent's library, where X is the number of outlaws you control. "
                       "Until end of turn, you may cast spells from among those cards.")

    def test_top_of_their_library_word_order(self):
        # Rakdos, the Muscle — "cards … from THE TOP OF target player's library" inverts
        # the "top X CARDS OF … library" order the zone pattern assumed, and says "target
        # player's" where the pattern only listed "that player's".
        assert self._t("Whenever you sacrifice another creature, exile cards equal to its "
                       "mana value from the top of target player's library. Until your "
                       "next end step, you may play those cards.")

    def test_opponent_must_own_the_exiled_zone(self):
        # Fireglass Mentor: the opponent appears only in a CONDITION, and the exile is from
        # YOUR library. A gap that crossed the comma read this as a heist.
        assert not self._t("At the beginning of your second main phase, if an opponent lost "
                           "life this turn, exile the top two cards of your library. Choose "
                           "one of them. Until end of turn, you may play that card.")
        # …while the opponent as the actual SUBJECT of the exile still matches.
        assert self._t("Each opponent chooses a creature they control and exiles it. Then "
                       "put a creature card exiled with it onto the battlefield under your "
                       "control.")

    def test_tag_reaches_tags_for(self):
        tags = ts.tags_for({"Type": "Sorcery", "Card Text":
                            "Target opponent exiles the top X cards of their library face "
                            "down. You may look at and play those cards for as long as "
                            "they remain exiled."}, [])
        assert "heist" in tags

    def test_does_not_collide_with_gain_control_theft(self):
        # `theft` (gain control of a permanent) and `heist` (cast their card) must stay
        # separate: a naming collision silently merged 93 gain-control cards into the
        # new theme, doubling its size and destroying its specificity.
        gain = ts.tags_for({"Type": "Sorcery", "Card Text":
                            "Gain control of target creature until end of turn."}, [])
        assert "theft" in gain and "heist" not in gain

    def test_food_theme(self):
        assert "food" in ts.tags_for({"Type": "Artifact — Food", "Card Text": "Create a Food token."}, [])

    def test_subtype_tribal_tag(self):
        tags = ts.tags_for({"Type": "Creature — Merfolk Wizard", "Card Text": ""}, [])
        assert "Merfolk" in tags and "Wizard" in tags

    def test_keyword_expands_to_theme(self):
        # Surveil (a Scryfall keyword) implies the graveyard theme.
        tags = ts.tags_for({"Type": "Creature", "Card Text": ""}, ["Surveil"])
        assert "graveyard" in tags

    # --- Mechanical-synergy PAYOFF tags (tagging-misreads #3) ---
    def test_toughness_matters_tag(self):
        # Doran-style payoff — shares a theme with a toughness-swap deck.
        tags = ts.tags_for({"Type": "Artifact — Equipment", "Card Text":
            "As long as equipped creature's toughness is greater than its power, it "
            "assigns combat damage equal to its toughness rather than its power."}, [])
        assert "toughness matters" in tags

    def test_noncombat_damage_tag_amplifier(self):
        tags = ts.tags_for({"Type": "Creature", "Card Text":
            "If a source you control would deal noncombat damage to an opponent, "
            "instead it deals that much damage plus 2."}, [])
        assert "noncombat damage" in tags

    def test_noncombat_damage_tag_repeatable_pinger(self):
        # A pinger PERMANENT (deals ability damage to opponents) reaches the theme.
        tags = ts.tags_for({"Type": "Creature — Human Wizard", "Card Text":
            "Whenever you cast a noncreature spell, this creature deals 1 damage "
            "to each opponent."}, [])
        assert "noncombat damage" in tags

    def test_noncombat_damage_excludes_burn_spell(self):
        # A one-shot burn SPELL must NOT get the theme (else 2 burn spells fake a
        # ping deck); it's already covered by the "burn" tag.
        tags = ts.tags_for({"Type": "Instant", "Card Text":
            "Lightning Strike deals 3 damage to any target."}, [])
        assert "noncombat damage" not in tags

    def test_noncombat_damage_excludes_combat_trigger(self):
        tags = ts.tags_for({"Type": "Creature — Beast", "Card Text":
            "Whenever this creature deals combat damage to a player, draw a card."}, [])
        assert "noncombat damage" not in tags

    def test_spell_copy_tag(self):
        tags = ts.tags_for({"Type": "Artifact", "Card Text":
            "{T}: Add {R}. When that mana is spent to cast a red instant or sorcery "
            "spell, copy that spell and you may choose new targets for the copy."}, [])
        assert "spell copy" in tags

    def test_tribal_payoff_captures_referenced_tribe(self):
        # A lord/tutor gets the tribe it REWARDS even if it isn't that tribe itself.
        tags = ts.tags_for({"Type": "Legendary Creature — Human Warrior", "Card Text":
            "Search your library for a Dinosaur card. Dinosaurs you control gain "
            "double strike."}, [])
        assert "Dinosaur" in tags

    def test_tribal_payoff_ignores_generic_nouns(self):
        # 'Creatures/Lands you control' must NOT mint a bogus tribe tag.
        tags = ts.tags_for({"Type": "Enchantment", "Card Text":
            "Creatures you control get +1/+1. Lands you control have vigilance."}, [])
        assert "Creature" not in tags and "Land" not in tags


class TestFlavorKeywordHeuristic:
    """The card-uniqueness rule that replaces hand-maintaining FLAVOR_KEYWORDS: a
    keyword on exactly one card in a pool-sized corpus is a flavor name; a mechanic
    recurs. Guards matter more than the rule — suppressing a real mechanic is the
    expensive mistake (that is how `harmonize` went missing for a cycle)."""

    BIG = 15000
    FREQ = {"trick arrows": 1, "harmonize": 11, "jump": 13, "flashback": 111,
            "newflavor": 1, "newmechanic": 9}

    def _f(self, kw, corpus=None):
        return ts.is_noise_keyword(kw, self.FREQ, self.BIG if corpus is None else corpus)

    def test_card_unique_name_is_flavor(self):
        assert self._f("trick arrows")

    def test_new_flavor_name_needs_no_code_change(self):
        assert self._f("newflavor")

    def test_recurring_keyword_is_kept(self):
        assert not self._f("newmechanic")
        assert not self._f("jump")

    def test_mapped_theme_is_never_suppressed(self):
        assert not self._f("flashback")

    def test_engine_mechanic_is_never_suppressed(self):
        # deck.ENGINE_THEMES names harmonize as a graveyard enabler.
        assert not self._f("harmonize")

    def test_small_corpus_disables_the_heuristic(self):
        # A library-only card-mana.csv can't distinguish "rare" from "card-unique".
        assert not self._f("newflavor", corpus=1695)

    def test_explicit_denylist_wins_regardless_of_corpus(self):
        assert ts.is_noise_keyword("firaga", {}, 10)

    def test_unknown_keyword_is_not_flavor_when_absent_from_the_corpus(self):
        assert not self._f("nevermentioned")


class TestCollectionColumnDetection:
    """Every tracker spells its columns differently, so they are matched by ALIAS. The
    one thing this must never do is GUESS: a mis-identified quantity column would rewrite
    every count in the inventory, and unlike import_arena this tool can lower them."""

    def test_detects_the_common_spellings(self):
        got = ic.detect_columns(["Card Name", "Set Code", "Collector Number", "Quantity"])
        assert got["name"] == "Card Name" and got["qty"] == "Quantity"
        assert got["set"] == "Set Code" and got["collector"] == "Collector Number"

    def test_detection_ignores_case_and_punctuation(self):
        got = ic.detect_columns(["  card_name ", "HAVE", "edition"])
        assert got["name"] == "  card_name " and got["qty"] == "HAVE"
        assert got["set"] == "edition"

    def test_name_and_qty_are_required(self):
        with pytest.raises(ValueError) as e:
            ic.detect_columns(["thing", "howmany"])
        # The message must show what it actually saw, or the operator can't fix it.
        assert "thing" in str(e.value) and "--map" in str(e.value)

    def test_map_override_wins(self):
        got = ic.detect_columns(["thing", "howmany"],
                                {"name": "thing", "qty": "howmany"})
        assert got["name"] == "thing" and got["qty"] == "howmany"

    def test_map_rejects_a_column_that_does_not_exist(self):
        with pytest.raises(ValueError):
            ic.detect_columns(["a", "b"], {"name": "nope", "qty": "b"})

    def test_set_and_collector_are_optional(self):
        got = ic.detect_columns(["Name", "Count"])
        assert got["name"] == "Name" and "set" not in got


class TestCollectionParse:
    def test_reads_a_plain_csv(self):
        entries, warn, unread = ic.parse_export(
            "Card Name,Set Code,Collector Number,Quantity\nShock,M21,159,4\n")
        assert entries == [(4, "Shock", "M21", "159")] and warn == [] and unread == []

    def test_sniffs_a_tab_separated_export(self):
        entries, _, _ = ic.parse_export("Name\tEdition\tHave\nShock\tM21\t3\n")
        assert entries == [(3, "Shock", "M21", "")]

    def test_a_non_numeric_quantity_is_reported_not_zeroed(self):
        """Silently reading a bad cell as 0 would DELETE that card's copies."""
        entries, warn, unread = ic.parse_export("Name,Count\nShock,\nBolt,two\n")
        assert entries == []
        assert len(warn) == 2 and "Shock" in warn[0]
        # BS2-03: the unreadable rows are named, so plan() can protect them from
        # the --zero-missing pass — "couldn't read the cell" must never become 0.
        assert unread == ["Shock", "Bolt"]

    def test_foil_and_nonfoil_rows_of_one_printing_SUM(self):
        """Trackers export foil and non-foil as separate rows sharing (name, set,
        collector), told apart only by a finish column. 2 foil + 2 non-foil is 4
        Arena copies; the finish-blind path collapsed them on max to 2 — and this
        is the one tool that can LOWER a count (broad-scan BS-15)."""
        entries, _, _ = ic.parse_export(
            "Name,Set,Number,Quantity,Finish\n"
            "Shock,M21,159,2,normal\nShock,M21,159,2,foil\n")
        assert entries == [(4, "Shock", "M21", "159")]

    def test_a_repeated_row_with_the_SAME_finish_still_takes_max(self):
        """One holding stated twice is not two holdings — max within a finish."""
        entries, _, _ = ic.parse_export(
            "Name,Set,Number,Quantity,Finish\n"
            "Shock,M21,159,2,foil\nShock,M21,159,2,foil\n")
        assert entries == [(2, "Shock", "M21", "159")]

    def test_no_finish_column_keeps_the_old_max_semantics(self):
        entries, _, _ = ic.parse_export(
            "Name,Set,Number,Quantity\nShock,M21,159,2\nShock,M21,159,3\n")
        assert entries == [(3, "Shock", "M21", "159")]

    def test_basics_are_skipped(self):
        entries, _, _ = ic.parse_export("Name,Count\nForest,40\nShock,4\n")
        assert [e[1] for e in entries] == ["Shock"]

    def test_no_printing_columns_SUMS_repeated_names(self):
        """BS2-04: with no set/collector column every row of a card shares the
        degenerate ("name","","") key, so two genuinely distinct printings
        (2 + 1 = 3 owned) collapsed to max = 2 — a silent LOWERING on the one
        tool that can lower a count. A tracker exports one row per printing, so
        repeated names here are distinct printings: SUM, and warn."""
        entries, warn, _ = ic.parse_export(
            "Name,Count\nLlanowar Elves,2\nLlanowar Elves,1\n")
        assert entries == [(3, "Llanowar Elves", "", "")]
        assert any("SUMMED" in w and "Llanowar Elves" in w for w in warn)

    def test_printing_columns_keep_max_on_a_true_repeat(self):
        """The max-on-repeat reading stays where the printing key is REAL —
        the same (name, set, collector) twice is one holding stated twice."""
        entries, _, _ = ic.parse_export(
            "Name,Set,Number,Quantity\nShock,M21,159,2\nShock,M21,159,2\n")
        assert entries == [(2, "Shock", "M21", "159")]

    def test_a_zero_count_is_kept(self):
        """0 is a real, meaningful value here — it is how the export says 'disenchanted'."""
        entries, _, _ = ic.parse_export("Name,Count\nShock,0\n")
        assert entries == [(0, "Shock", "", "")]


class TestCollectionPlan:
    """`plan` is pure: it decides the changes without touching a file."""

    def _row(self, name, setc="M21", coll="1", qty="4"):
        return {"Card Name": name, "Type": "", "Card Text": "", "Color(s)": "",
                "Synergies": "", "Set Code": setc, "Collector #": coll,
                "Quantity Owned": qty}

    def test_sets_a_quantity_DOWN(self):
        """The whole reason this tool exists — import_arena takes max() and can never
        learn that you own fewer."""
        rows = [self._row("Shock", qty="4")]
        r = ic.plan(rows, [(1, "Shock", "M21", "1")])
        assert r["updated"] == [("Shock", "4", "1")]
        assert rows[0]["Quantity Owned"] == "1"

    def test_an_unknown_card_is_added(self):
        r = ic.plan([], [(2, "Brand New", "XXX", "9")])
        assert r["added"] == [("Brand New", "XXX", "9", 2)]

    def test_a_new_dfc_is_stored_under_its_front_name(self):
        r = ic.plan([], [(1, "Front // Back", "XXX", "1")])
        assert r["added"][0][0] == "Front"

    def test_a_row_stored_under_the_FULL_name_still_matches(self):
        """The six DSK Room cards are stored as 'Bottomless Pool // Locker Room', not
        under the front face — front-truncating every export name reported all six as
        brand-new on the first real run."""
        rows = [self._row("Bottomless Pool // Locker Room", "DSK", "43", "1")]
        r = ic.plan(rows, [(2, "Bottomless Pool // Locker Room", "DSK", "43")])
        assert r["added"] == [] and r["updated"] == [
            ("Bottomless Pool // Locker Room", "1", "2")]

    def test_an_export_naming_only_the_front_face_also_matches(self):
        rows = [self._row("Bottomless Pool // Locker Room", "DSK", "43", "1")]
        r = ic.plan(rows, [(2, "Bottomless Pool", "DSK", "43")])
        assert r["added"] == [] and len(r["updated"]) == 1

    def test_name_only_row_with_several_printings_is_ambiguous_not_guessed(self):
        """The export says how many you own in total but not which printing to put them
        on; picking one would silently zero the other."""
        rows = [self._row("Shock", "M21", "159", "2"), self._row("Shock", "DAR", "12", "2")]
        r = ic.plan(rows, [(3, "Shock", "", "")])
        assert r["updated"] == [] and len(r["ambiguous"]) == 1
        assert r["ambiguous"][0][0] == "Shock"

    def test_a_printed_entry_for_an_unheld_printing_is_folded_not_dropped(self):
        """BS11-19: with the card held in TWO printings, an export row naming a THIRD
        printing (set + collector) was filed as a name-only ambiguity and its copies
        were dropped — a planned total of 2 against a real 4. The total must be right."""
        rows = [self._row("Foo", "AAA", "1", "1"), self._row("Foo", "BBB", "2", "1")]
        r = ic.plan(rows, [(1, "Foo", "AAA", "1"), (1, "Foo", "BBB", "2"),
                           (2, "Foo", "CCC", "3")])
        assert r["ambiguous"] == [] and r["added"] == []
        assert sum(int(x["Quantity Owned"]) for x in rows) == 4

    def test_the_fold_prefers_a_row_from_the_same_set(self):
        rows = [self._row("Foo", "AAA", "1", "1"), self._row("Foo", "BBB", "2", "1")]
        ic.plan(rows, [(1, "Foo", "AAA", "1"), (1, "Foo", "BBB", "2"),
                       (2, "Foo", "BBB", "9")])
        assert [x["Quantity Owned"] for x in rows] == ["1", "3"]

    def test_ambiguous_names_are_reported_once(self):
        rows = [self._row("Shock", "M21", "159", "2"), self._row("Shock", "DAR", "12", "2")]
        r = ic.plan(rows, [(3, "Shock", "", ""), (3, "Shock", "", "")])
        assert len(r["ambiguous"]) == 1

    def test_absent_cards_are_left_alone_by_default(self):
        """A filtered export must not be able to wipe the collection."""
        rows = [self._row("Shock", qty="4")]
        r = ic.plan(rows, [(1, "Other", "M21", "2")])
        assert r["zeroed"] == [("Shock", "4")]
        assert rows[0]["Quantity Owned"] == "4"      # untouched

    def test_zero_missing_opts_in_to_zeroing_them(self):
        rows = [self._row("Shock", qty="4")]
        ic.plan(rows, [(1, "Other", "M21", "2")], zero_missing=True)
        assert rows[0]["Quantity Owned"] == "0"

    def test_an_unreadable_quantity_is_never_zeroed(self):
        """BS2-03: a row whose quantity cell couldn't be read was dropped from
        `entries`, and the zero pass then read "not in entries" as "absent from
        the export" — so a mis-read cell ("1,024") became 0 by a different route
        than the one the strict read guards. The export MENTIONED the card, so
        it is not absent; `unreadable` marks it seen."""
        rows = [self._row("Llanowar Elves", qty="4")]
        r = ic.plan(rows, [(1, "Other", "M21", "2")], zero_missing=True,
                    unreadable=["Llanowar Elves"])
        assert r["zeroed"] == []
        assert rows[0]["Quantity Owned"] == "4"      # untouched

    def test_unreadable_protects_via_the_front_face_too(self):
        rows = [self._row("Bottomless Pool // Locker Room", "DSK", "43", "2")]
        r = ic.plan(rows, [(1, "Other", "M21", "2")], zero_missing=True,
                    unreadable=["Bottomless Pool"])
        assert r["zeroed"] == [] and rows[0]["Quantity Owned"] == "2"

    def test_an_ambiguous_card_is_not_also_reported_as_missing(self):
        rows = [self._row("Shock", "M21", "159", "2"), self._row("Shock", "DAR", "12", "2")]
        r = ic.plan(rows, [(3, "Shock", "", "")])
        assert r["zeroed"] == []

    def test_several_export_printings_SUM_onto_one_library_row(self):
        """A tracker exports one row per PRINTING while the library may hold fewer of
        them, so both entries resolve to the same row. Assigning each in turn made the
        LAST one win and silently drop the rest — an undercount from the one tool that
        may lower a count, and the report looked clean (broad-scan F-01)."""
        rows = [self._row("Llanowar Elves", "DOM", "168", "1")]
        r = ic.plan(rows, [(2, "Llanowar Elves", "M19", "314"),
                           (1, "Llanowar Elves", "DOM", "168")])
        assert rows[0]["Quantity Owned"] == "3"
        assert r["updated"] == [("Llanowar Elves", "1", "3")]   # one NET line, not a pair

    def test_the_sum_does_not_depend_on_export_order(self):
        for entries in ([(2, "Llanowar Elves", "M19", "314"), (1, "Llanowar Elves", "DOM", "168")],
                        [(1, "Llanowar Elves", "DOM", "168"), (2, "Llanowar Elves", "M19", "314")]):
            rows = [self._row("Llanowar Elves", "DOM", "168", "1")]
            ic.plan(rows, entries)
            assert rows[0]["Quantity Owned"] == "3", entries

    def test_summing_does_not_break_a_genuine_DECREASE(self):
        """The whole point of the tool still has to work: one entry, one row, count down."""
        rows = [self._row("Shock", qty="4")]
        ic.plan(rows, [(1, "Shock", "M21", "1")])
        assert rows[0]["Quantity Owned"] == "1"

    def test_a_REPEATED_printing_is_not_summed(self):
        """Summing is right for DISTINCT printings and wrong for a repeated one: a
        tracker emitting the same (name, set, collector) twice is stating one holding
        twice, not two holdings. Identical export keys collapse on max first — the
        reading `import_arena` applies to a repeated line — so the accumulation fix
        can't over-count where the old last-wins was correct."""
        rows = [self._row("Llanowar Elves", "DOM", "168", "1")]
        ic.plan(rows, [(2, "Llanowar Elves", "DOM", "168"),
                       (2, "Llanowar Elves", "DOM", "168")])
        assert rows[0]["Quantity Owned"] == "2"

    def test_two_lines_for_one_NEW_printing_do_not_append_two_rows(self):
        """Two rows with the same (Card Name, Set Code, Collector #) is a duplicate
        printing — an INV-01 break, written by the importer itself."""
        r = ic.plan([], [(1, "Brand New", "XXX", "9"), (2, "Brand New", "XXX", "9")])
        assert r["added"] == [("Brand New", "XXX", "9", 2)]

    def test_distinct_new_printings_stay_distinct(self):
        r = ic.plan([], [(1, "Brand New", "XXX", "9"), (2, "Brand New", "YYY", "4")])
        assert r["added"] == [("Brand New", "XXX", "9", 1), ("Brand New", "YYY", "4", 2)]

    def test_a_row_that_received_a_summed_total_is_not_also_zeroed(self):
        rows = [self._row("Shock", "M21", "1", "4")]
        r = ic.plan(rows, [(2, "Shock", "M21", "1"), (1, "Shock", "M20", "5")])
        assert r["zeroed"] == [] and rows[0]["Quantity Owned"] == "3"


class TestSetlessLines:
    """BS2-24: a set-less line ('4 Llanowar Elves', a website list) keyed on
    ("name","","") which matches no real row, so merge APPENDED a phantom blank-set
    printing — and since every consumer SUMS across printings, a real 4 read as 5:
    the one over-count path in a subsystem that otherwise only undercounts."""

    def _rows(self):
        return [{"Card Name": "Llanowar Elves", "Set Code": "M19", "Collector #": "314",
                 "Quantity Owned": "4", "Type": "", "Card Text": "", "Color(s)": "",
                 "Synergies": ""}]

    def test_a_setless_line_BEFORE_the_printed_line_does_not_phantom(self):
        """BS11-23: BS8-35 handled printed-then-set-less in one paste; the reverse order
        still appended a blank-set phantom, so `3 Foo` + `2 Foo (AA1) 5` read owned 5."""
        for order in ([(3, "Foo Bar", "", ""), (2, "Foo Bar", "AA1", "5")],
                      [(2, "Foo Bar", "AA1", "5"), (3, "Foo Bar", "", "")]):
            rows = []
            import_arena.merge(rows, order, sum_mode=False)
            assert len(rows) == 1, order
            assert sum(int(r["Quantity Owned"]) for r in rows) == 3, order

    def test_covered_setless_line_changes_nothing(self):
        rows = self._rows()
        added, updated, notes = import_arena.merge(rows, [(4, "Llanowar Elves", "", "")],
                                                   sum_mode=False)
        assert added == 0 and updated == 0 and len(rows) == 1
        assert rows[0]["Quantity Owned"] == "4"
        assert any("already covered" in n for n in notes)

    def test_setless_line_above_the_summed_total_tops_up_not_appends(self):
        rows = self._rows()
        added, updated, notes = import_arena.merge(rows, [(6, "Llanowar Elves", "", "")],
                                                   sum_mode=False)
        assert added == 0 and len(rows) == 1        # NO phantom blank-set row
        assert rows[0]["Quantity Owned"] == "6"      # topped up to the claimed total
        assert any("topped up" in n for n in notes)

    def test_setless_line_for_an_unknown_card_is_added_loudly(self):
        rows = []
        added, _, notes = import_arena.merge(rows, [(2, "New Card", "", "")],
                                             sum_mode=False)
        assert added == 1 and rows[0]["Set Code"] == ""
        assert any("BLANK set code" in n for n in notes)


class TestSetStampedLinesWithoutACollector:
    """BS4-04: `LINE_RE` makes the collector number OPTIONAL, so `4 Llanowar Elves (DOM)`
    parsed to ("llanowar elves","dom","") — which matches no real row, because every real
    row carries a collector number. BS2-24 routed only FULLY set-less lines through the
    summed-total comparison, so this shape still APPENDED a phantom printing beside the
    owned one, and since every consumer sums across printings a real 4 read as 8.

    It also passed INV-01 (the collector differs), and if `enrich` later backfilled the
    blank collector from the set-scoped lookup the row became an exact-duplicate printing
    — breaking INV-01 long after, and far from, the import that caused it."""

    def _rows(self):
        return [{"Card Name": "Llanowar Elves", "Set Code": "DOM", "Collector #": "168",
                 "Quantity Owned": "4", "Type": "", "Card Text": "", "Color(s)": "",
                 "Synergies": ""}]

    def test_covered_claim_appends_nothing(self):
        rows = self._rows()
        added, updated, notes = import_arena.merge(
            rows, [(4, "Llanowar Elves", "DOM", "")], sum_mode=False)
        assert added == 0 and len(rows) == 1        # NO phantom (DOM)/blank printing
        assert rows[0]["Quantity Owned"] == "4"
        assert any("already covered" in n for n in notes)

    def test_claim_above_the_total_tops_up_the_real_printing(self):
        rows = self._rows()
        added, _u, notes = import_arena.merge(
            rows, [(6, "Llanowar Elves", "DOM", "")], sum_mode=False)
        assert added == 0 and len(rows) == 1
        assert rows[0]["Quantity Owned"] == "6"
        assert any("topped up" in n for n in notes)

    def test_a_blank_collector_row_is_topped_up_not_duplicated(self):
        """G-11: `enrich` leaves Collector # blank rather than guessing an unconfirmed
        printing, so blank-collector rows are legitimate and must join, not duplicate."""
        rows = [{"Card Name": "Llanowar Elves", "Set Code": "DOM", "Collector #": "",
                 "Quantity Owned": "2", "Type": "", "Card Text": "", "Color(s)": "",
                 "Synergies": ""}]
        added, _u, _n = import_arena.merge(
            rows, [(3, "Llanowar Elves", "DOM", "")], sum_mode=False)
        assert added == 0 and len(rows) == 1
        assert rows[0]["Quantity Owned"] == "3"

    def test_unknown_card_is_still_added_and_says_what_is_missing(self):
        rows = []
        added, _u, notes = import_arena.merge(
            rows, [(2, "New Card", "DOM", "")], sum_mode=False)
        assert added == 1 and rows[0]["Set Code"] == "DOM"
        assert any("BLANK collector #" in n for n in notes)

    def test_a_fully_printed_line_still_takes_the_normal_path(self):
        """The guard must not swallow ordinary Arena exports — those carry a collector."""
        rows = self._rows()
        added, updated, _n = import_arena.merge(
            rows, [(4, "Llanowar Elves", "DOM", "168")], sum_mode=False)
        assert added == 0 and len(rows) == 1 and updated == 0


class TestBuildersAliasFrontFacesInASecondPass:
    """BS4-18: `enrich.index_card`, `build_mana._store` and `deck.fetch_missing_rarities`
    all aliased the DFC front IN-PASS with `setdefault` — the order-dependent shadowing
    `lib.alias_front`'s contract forbids. A `Front // Back` card seen early claims the
    bare `Front` key, and a genuinely distinct card of that name arriving later can never
    claim its own ("Life" is a card as well as the front of "Life // Death").

    Latent today — zero front-name collisions exist in the current Arena pool — but one
    printing away from writing another card's cost or text over a real one, silently.
    `check_dfc`'s builder scan cannot see these: it scans functions reading the POOL, and
    these index Scryfall RESPONSES."""

    def test_index_card_does_not_claim_the_front_key_in_pass(self):
        import enrich
        by_name = {}
        enrich.index_card(by_name, {"name": "Life // Death"})
        # In-pass the DFC owns only its own full name.
        assert set(by_name) == {"life // death"}

    def test_a_real_card_owning_the_front_name_is_never_shadowed(self):
        import enrich
        by_name = {}
        enrich.index_card(by_name, {"name": "Life // Death"})   # seen FIRST
        enrich.index_card(by_name, {"name": "Life", "id": "real"})
        lib.alias_front(by_name)
        # The distinct real card keeps its own name; the DFC does not shadow it.
        assert by_name["life"].get("id") == "real"

    def test_the_front_alias_is_still_added_when_nothing_claims_it(self):
        import enrich
        by_name = {}
        enrich.index_card(by_name, {"name": "Life // Death", "id": "dfc"})
        lib.alias_front(by_name)
        assert by_name["life"].get("id") == "dfc"

    def test_store_indexes_only_the_real_name_in_pass(self):
        import build_mana
        out = {}
        build_mana._store(out, {"name": "Life // Death", "cmc": 2, "mana_cost": "{B}"})
        assert set(out) == {"life // death"}
        lib.alias_front(out)
        assert "life" in out


class TestGrantedKeywordsAreTagged:
    """A card that GRANTS a keyword is a card ABOUT that keyword, and until now none of
    them were tagged for it.

    The keyword tags come from Scryfall's `keywords` field, which lists what a card HAS.
    So the theme model could not see the cards a keyword deck is built to FIND. Measured
    on the 15,973-row pool: 2,269 cards grant one of the twelve evergreen keywords and
    carried no tag for it — indestructible 223 of 229, hexproof 155 of 156, i.e. those
    keywords are almost always granted rather than native, so the tag was tracking the
    rare case.

    The live consequence, and why the fixtures below are the real cards: deck 31 is a
    Fynn deathtouch-poison deck, and Venom Connoisseur ("all creatures you control gain
    deathtouch") tagged Human/Druid/alliance/aggro/value with NO deathtouch — `cuts` fit
    17. Maximum Overdrive tagged `counters` alone — fit 4. The two lowest-fit cards in
    the deck were two of its engine pieces, and both were proposed as cuts. K-04 one
    layer over: `cuts`' fit is a predicate gated on a derived tag."""

    def _t(self, type_line, text, keywords=None):
        return ts.tags_for({"Type": type_line, "Card Text": text}, keywords or [])

    def test_the_card_that_produced_the_bug(self):
        """REAL text, per G-67's trap: a paraphrased fixture passed a pattern the real
        card refutes."""
        tags = self._t("Creature — Human Druid",
                       "Alliance — Whenever another creature you control enters, this "
                       "creature gains deathtouch until end of turn. If this is the "
                       "second time this ability has resolved this turn, all creatures "
                       "you control gain deathtouch until end of turn.", ["Alliance"])
        assert "deathtouch" in tags

    def test_a_grant_implies_the_same_themes_as_a_native_keyword(self):
        """Same tag AND same implied themes, through the same KEYWORD_THEMES table — the
        drift this fix exists to close."""
        tags = self._t("Instant", "Put a +1/+1 counter on target creature. It gains "
                                  "deathtouch and indestructible until end of turn.")
        assert {"deathtouch", "indestructible"} <= set(tags)
        assert set(ts.KEYWORD_THEMES["deathtouch"]) <= set(tags)      # combat, removal
        assert set(ts.KEYWORD_THEMES["indestructible"]) <= set(tags)  # resilience

    def test_reminder_text_does_not_count_as_a_grant(self):
        """Reminder text is parenthetical and QUOTES the keyword it explains, so a scan
        over raw text would tag every card whose reminder names one."""
        assert "flying" not in ts.granted_keywords(
            "Whenever this creature attacks, scry 1. (Look at the top card of your "
            "library. Creatures with flying can block it.)")

    def test_an_opponent_facing_grant_is_the_opposite_card(self):
        """"Creatures your opponents control gain haste" is a DRAWBACK, not a haste
        payoff."""
        assert "haste" not in ts.granted_keywords(
            "Creatures your opponents control gain haste until end of turn.")

    def test_a_negation_is_not_a_grant(self):
        assert "flying" not in ts.granted_keywords(
            "Target creature loses flying until end of turn.")

    def test_the_order_is_total_so_two_runs_cannot_disagree(self):
        """G-54: the scan iterates a TUPLE, not a set, so the tag order is stable."""
        text = ("Creatures you control have trample and haste. They also gain "
                "deathtouch until end of turn.")
        assert ts.granted_keywords(text) == [
            k for k in ts._GRANTED_KEYWORDS if k in ts.granted_keywords(text)]

    def test_a_granted_NON_evergreen_keyword_is_read_too(self):
        """The list shipped as the twelve evergreens, so a card that GRANTED any other
        keyword was invisible while a card that HAD it was tagged — G-80's own asymmetry,
        one keyword over. Found 2026-09-02: `check_themes` flagged Dazzling Theater
        ("Creature spells you cast have convoke") and `tags_for` returned only ['Room']."""
        assert "convoke" in ts.granted_keywords(
            "Creature spells you cast have convoke.")
        assert "ward" in ts.granted_keywords(
            "Each other Human you control gets +1/+0 and has ward {1}.")
        assert "affinity" in ts.granted_keywords(
            "Spells you cast have affinity for artifacts.")
        assert "prowess" in ts.granted_keywords("Creatures you control have prowess.")

    def test_the_added_keywords_are_ones_the_project_already_tags(self):
        """The widening introduces no new THEME: every added keyword already resolves
        through `KEYWORD_THEMES`, which is what makes a granted one tag exactly like a
        native one. A keyword with no theme mapping would tag a bare string nothing reads."""
        for kw in ("ward", "convoke", "affinity", "prowess", "flash"):
            assert kw in ts._GRANTED_KEYWORDS
            assert ts.KEYWORD_THEMES.get(kw), kw

    def test_cascade_was_considered_and_left_out(self):
        """Zero pool cards grant it, and an unexercised whitelist entry is one nobody can
        check. Recorded as a decision so it is not silently re-added."""
        assert "cascade" not in ts._GRANTED_KEYWORDS

    def test_the_new_keywords_keep_the_opponent_and_negation_guards(self):
        assert "ward" not in ts.granted_keywords(
            "Creatures your opponents control have ward {2}.")
        assert "convoke" not in ts.granted_keywords(
            "Creature spells you cast lose convoke.")

    def test_a_card_that_grants_nothing_is_untouched(self):
        assert ts.granted_keywords("Draw a card.") == []



class TestArenaAboutBlockAndSameRunPhantom:
    def test_the_name_line_under_about_is_not_a_parse_failure(self):
        """BS8-08: every modern Arena export carries `About / Name <deck>` above `Deck`;
        the Name line raised "could not parse" (and "never ingested by ANY tool")."""
        entries, warnings = import_arena.parse("About\nName 49 Big Draco\nDeck\n1 Opt (M21) 59\n")
        assert [e[1] for e in entries] == ["Opt"]
        assert warnings == []

    def test_a_name_only_line_after_a_printed_line_in_one_paste_does_not_phantom(self):
        """BS8-35: `by_front` was built once before the merge loop, so a name-only line
        for a card whose printed line was appended in the SAME paste created a blank-set
        phantom row — 2 (AA1) + 3 name-only read as owned 5 against a lower bound of 3."""
        rows = []
        entries = [(2, "Champion's Helm", "AA1", "3"), (3, "Champion's Helm", "", "")]
        import_arena.merge(rows, entries, sum_mode=False)
        assert len(rows) == 1, rows
        assert rows[0]["Set Code"] == "AA1" and rows[0]["Quantity Owned"] == "3"


class TestTagRulesReadTheCardNotItsReminder:
    """BS8-31: the `sacrifice`, `removal`, `reanimator`, `ramp` and `spellslinger` tags."""

    def _tags(self, text, keywords=None):
        return ts.tags_for({"Type": "Creature", "Card Text": text}, keywords)

    def test_a_saga_reminder_is_not_a_sacrifice_theme(self):
        assert "sacrifice" not in self._tags(
            "(As this Saga enters and after your draw step, add a lore counter. Sacrifice after III.)\nI — Draw a card.")
        assert "sacrifice" in self._tags("Sacrifice a creature: Draw a card.")

    def test_a_treasure_reminder_and_a_quoted_ability_do_not_count(self):
        assert "sacrifice" not in self._tags(
            'Create a Treasure token. (It\'s an artifact with "{T}, Sacrifice this artifact: Add one mana of any color.")')

    def test_removal_excludes_graveyard_hate_and_self_blink(self):
        assert "removal" not in self._tags("Exile target card from a graveyard.")
        assert "removal" not in self._tags("Exile target creature you control, then return it to the battlefield.")
        assert "removal" in self._tags("Destroy target creature.")
        assert "removal" not in self._tags("Target creature gets -2/-0 until end of turn.")

    def test_reanimator_needs_a_graveyard_clause_and_sees_keyword_forms(self):
        assert "reanimator" not in self._tags("Return target creature you control to its owner's hand. Put a +1/+1 counter on a creature.")
        assert "reanimator" in self._tags("{1}{B}: Return this card from your graveyard to the battlefield tapped.")
        assert "reanimator" in self._tags("Return target creature card from your graveyard to the battlefield.")

    def test_landfall_and_convoke_are_not_ramp(self):
        assert "ramp" not in self._tags("Landfall — Whenever a land enters under your control, you gain 2 life.", ["landfall"])
        assert "ramp" not in self._tags("Convoke", ["convoke"])

    def test_noncreature_spell_triggers_are_spellslinger(self):
        assert "spellslinger" in self._tags("Whenever you cast a noncreature spell, put a +1/+1 counter on this creature.")


class TestScan11TaggerFixes:
    """BS11-75…79 — invented tribes, blink / graveyard / burn false positives, and the
    case-duplicate tags. Real oracle text from card-pool.csv."""

    def _tags(self, type_line, text, keywords=None):
        return ts.tags_for({"Type": type_line, "Card Text": text}, keywords)

    def test_plural_tribes_resolve_to_the_real_type(self):
        tags = self._tags("Legendary Planeswalker — Tyvar",
                          'Elves you control have "{T}: Add {B}."\n+1: Put a +1/+1 counter '
                          'on up to one target Elf.')
        assert "Elf" in tags and "Elve" not in tags
        tags = self._tags("Enchantment", "When this enchantment enters, create a 1/1 white "
                          "Ally creature token.\nAllies you control get +1/+1.")
        assert "Ally" in tags and "Allie" not in tags
        for word, real in (("Werewolves", "Werewolf"), ("Heroes", "Hero"),
                           ("Dwarves", "Dwarf"), ("Sphinxes", "Sphinx"),
                           ("Humans", "Human"), ("Plains", "Plains"), ("Merfolk", "Merfolk")):
            assert ts._resolve_tribe(word) == real, word

    def test_a_capitalised_word_that_is_no_type_mints_nothing(self):
        for junk in ("Equipped", "Nontoken", "Then", "Jace", "Multicolored", "Green"):
            assert ts._resolve_tribe(junk) is None, junk
        tags = self._tags("Creature — Human", "Other Nontoken creatures you control get +1/+1.")
        assert "Nontoken" not in tags

    def test_a_transform_return_and_an_earthbend_reminder_are_not_blink(self):
        assert "blink" not in self._tags(
            "Enchantment — Saga", "III — Exile this Saga, then return it to the battlefield "
            "transformed under your control.")
        assert "blink" not in self._tags(
            "Creature — Badger Mole", "When this creature enters, earthbend 2. (Target land you "
            "control becomes a 0/0 creature with haste that's still a land. Put two +1/+1 "
            "counters on it. When it dies or is exiled, return it to the battlefield tapped.)")
        # …and a real blink whose FLASHBACK reminder says "graveyard" now counts.
        assert "blink" in self._tags(
            "Instant", "Exile target creature you control, then return it to the battlefield "
            "under its owner's control.\nFlashback {3}{U} (You may cast this card from your "
            "graveyard for its flashback cost. Then exile it.)")

    def test_incidental_reminders_do_not_mint_graveyard(self):
        assert "graveyard" not in self._tags(
            "Creature — Nightmare Dog", "Discard a card: This creature gets +1/+1 until end of "
            "turn.\nMadness {2}{B} (If you discard this card, discard it into exile. When you "
            "do, cast it for its madness cost or put it into your graveyard.)")
        assert "graveyard" not in self._tags(
            "Creature", "Whenever you commit a crime, draw a card. (Targeting opponents, "
            "anything they control, and/or cards in their graveyards is a crime.)")
        assert "graveyard" not in self._tags(
            "Sorcery", "Create a Wicked Role token attached to target creature you control. "
            "(If you control another Role on it, put that one into the graveyard. Enchanted "
            "creature gets +1/+1.)")
        # A reminder that describes a REAL graveyard mechanic still counts.
        assert "graveyard" in self._tags(
            "Creature", "Whenever this creature attacks, if you descended this turn, draw a "
            "card. (You descended if a permanent card was put into your graveyard from "
            "anywhere.)")

    def test_damage_to_yourself_is_not_burn(self):
        assert "burn" not in self._tags(
            "Artifact", "{T}: Add {C}.\n{T}: Add {U} or {B}. This artifact deals 1 damage to you.")
        assert "burn" not in self._tags("Land", "{T}: Add {C}{C}. This land deals 2 damage to you.")
        # Inside QUOTES "you" is the opponent who received the ability.
        assert "burn" in self._tags(
            "Creature — Goblin Rogue", 'Whenever this creature deals combat damage to a '
            'player, that player creates a 0/1 token with "At the beginning of your upkeep, '
            'this token deals 1 damage to you."')
        assert "burn" in self._tags("Instant", "Shock deals 2 damage to any target.")

    def test_one_spelling_per_theme(self):
        tags = self._tags("Artifact — Equipment", "Equipped creature gets +1/+1.\nEquip {1}",
                          ["Equip"])
        assert "equipment" in tags and "Equipment" not in tags
        assert ts.canonical_tags(["Aura", "aura", "Saga", "Elf", "Food"]) == \
            ["aura", "saga", "Elf", "food"]

    def test_merge_canonicalises_the_kept_library_tags(self, tmp_path, monkeypatch):
        import sys
        lib_csv = tmp_path / "card-library.csv"
        lib_csv.write_text(",".join(lib.HEADER) + "\n" +
                           'Bonesplitter,Artifact — Equipment,"Equipped creature gets +2/+0.\n'
                           'Equip {1}",,Equipment; my-hand-tag,M21,1,1\n', encoding="utf-8")
        monkeypatch.setattr(ts, "MANA_CSV", str(tmp_path / "absent.csv"))
        monkeypatch.setattr(sys, "argv", ["tag_synergies.py", str(lib_csv), "--merge"])
        assert ts.main() == 0
        _, rows = lib.load_rows(str(lib_csv))
        tags = [t.strip() for t in rows[0]["Synergies"].split(";")]
        assert "equipment" in tags and "Equipment" not in tags
        assert "my-hand-tag" in tags


class TestScan11TaggerFollowOns:
    """Batch 4 follow-ons: irregular-plural tribes, and the radar that notices a new
    subtype the embedded vocabulary does not hold."""

    def test_invariant_and_irregular_plurals_reach_the_resolver(self):
        def tags(text):
            return ts.tags_for({"Type": "Enchantment", "Card Text": text})
        assert "Merfolk" in tags("Merfolk you control get +1/+1.")
        assert "Kithkin" in tags("Kithkin you control have flying.")
        assert "Mouse" in tags("Mice you control get +1/+0.")
        assert ts._resolve_tribe("Oxen") == "Ox"
        # A singular-only type is NOT admitted through the invariant set.
        assert "Ninja" not in ts._INVARIANT_PLURAL_TRIBES

    def test_unknown_subtype_radar_fires_on_a_type_the_vocab_lacks(self, tmp_path,
                                                                     monkeypatch):
        import check_keywords as ck
        pool = tmp_path / "card-pool.csv"
        pool.write_text(
            "Card Name,Type,Card Text\n"
            "Real Elf,Creature — Elf Druid,x\n"
            "New Thing,Creature — Glorbnak Warrior,x\n"
            "Some Walker,Legendary Planeswalker — Zzyzx,x\n", encoding="utf-8")
        monkeypatch.setattr(ck, "POOL_CSV", str(pool))
        # The planeswalker subtype is not tribal vocabulary and is not asked about.
        assert ck.unknown_subtypes() == [("Glorbnak", "New Thing")]


class TestImportCollectionLibraryOverride:
    """BS11-20: `--library <path>` redirected only the library write — the blank mana
    rows and the collection-freshness stamp still went to the REPO's files, so a scratch
    `--apply` certified the real collection as exactly reconciled."""

    HEADER = ("Card Name,Type,Card Text,Color(s),Synergies,Set Code,Collector #,"
              "Quantity Owned\n")

    def test_stamp_and_mana_rows_land_beside_the_library(self, tmp_path, monkeypatch):
        import sys
        lib_csv = tmp_path / "card-library.csv"
        lib_csv.write_text(self.HEADER + "Shock,Instant,x,R,,M21,159,4\n", encoding="utf-8")
        (tmp_path / "card-mana.csv").write_text(
            "Card Name,Mana Cost,Mana Value,Keywords\nShock,{R},1,\n", encoding="utf-8")
        export = tmp_path / "export.csv"
        export.write_text("Name,Set,Number,Quantity\nShock,M21,159,2\nBrand New,M21,9,1\n",
                          encoding="utf-8")
        monkeypatch.setattr(sys, "argv", ["import_collection.py", str(export),
                                          "--library", str(lib_csv), "--apply",
                                          "--allow-shrink"])
        assert ic.main() == 0
        assert (tmp_path / "collection-stamp.json").exists()
        assert "Brand New" in (tmp_path / "card-mana.csv").read_text(encoding="utf-8")

    def test_the_default_library_keeps_the_repo_paths(self):
        mana, stamp = ic._sibling_paths(ic.DEFAULT_CSV)
        assert mana == ic.MANA_CSV
        assert stamp == lib.COLLECTION_STAMP


class TestImportArenaSkipsBasicsByDefault:
    """BS11-28: lib.BASICS says every ingest writer skips basics, and the other two
    writers do — but `import_arena` imported them unless --skip-basics was passed."""

    def _run(self, tmp_path, monkeypatch, *flags):
        import sys
        lib_csv = tmp_path / "card-library.csv"
        lib_csv.write_text(",".join(lib.HEADER) + "\n", encoding="utf-8")
        src = tmp_path / "deck.txt"
        src.write_text("Deck\n2 Llanowar Elves (DOM) 168\n9 Forest (DOM) 266\n",
                       encoding="utf-8")
        monkeypatch.setattr(sys, "argv", ["import_arena.py", str(src),
                                          "--library", str(lib_csv), *flags])
        assert import_arena.main() == 0
        _, rows = lib.load_rows(str(lib_csv))
        return {r["Card Name"] for r in rows}

    def test_a_plain_run_skips_basics(self, tmp_path, monkeypatch):
        assert self._run(tmp_path, monkeypatch) == {"Llanowar Elves"}

    def test_include_basics_opts_in(self, tmp_path, monkeypatch):
        assert "Forest" in self._run(tmp_path, monkeypatch, "--include-basics")

    def test_the_documented_flag_is_still_accepted(self, tmp_path, monkeypatch):
        assert self._run(tmp_path, monkeypatch, "--skip-basics") == {"Llanowar Elves"}


class TestTagSynergiesNoOpWritesNothing:
    """BS11-29: a --merge pass that changed 0 rows still rewrote the library and left
    a timestamped .bak of byte-identical content."""

    def test_a_second_merge_writes_no_backup(self, tmp_path, monkeypatch):
        import glob
        import sys
        p = tmp_path / "card-library.csv"
        p.write_text(",".join(lib.HEADER) + "\n"
                     "Shock,Instant,Shock deals 2 damage to any target.,R,,M21,159,1\n",
                     encoding="utf-8")
        monkeypatch.setattr(ts, "MANA_CSV", str(tmp_path / "absent-mana.csv"))
        monkeypatch.setattr(sys, "argv", ["tag_synergies.py", str(p), "--merge"])
        assert ts.main() == 0                     # first pass tags the row
        baks = glob.glob(str(p) + ".*bak*")
        assert ts.main() == 0                     # second pass changes nothing
        assert glob.glob(str(p) + ".*bak*") == baks


class TestEnchantmentsThemeAndKeywordTriage:
    """2026-11-02: an enchantments theme read from text (the artifacts rule one type over),
    and three keywords taken off the K-01 baseline onto themes they already mean."""

    def test_enchantress_cards_carry_the_theme(self):
        for text in ["Constellation — Whenever this creature or another enchantment you control enters, draw a card.",
                     "Enchantment spells you cast cost {1} less to cast.",
                     "{T}: Add X mana of any one color, where X is the number of enchantments you control."]:
            assert "enchantments" in ts.tags_for({"Type": "Creature", "Card Text": text}, []), text

    def test_hate_and_this_enchantment_stay_out(self):
        # removal aimed at enchantments is not an enchantments card (the G-42 shape), and a
        # count clause must not run across a comma into "this enchantment" (Volatile Orbit)
        for text in ["Destroy target artifact or enchantment.",
                     "When this enchantment enters, if you control a Planet, this enchantment deals 4 damage "
                     "to any target."]:
            assert "enchantments" not in ts.tags_for({"Type": "Enchantment", "Card Text": text}, []), text

    def test_keywords_map_to_their_themes(self):
        assert ts.KEYWORD_THEMES["constellation"] == ["enchantments", "payoff"]
        assert ts.KEYWORD_THEMES["battalion"] == ["go-wide", "aggro"]
        assert ts.KEYWORD_THEMES["seek"] == ["card draw"]
        # backup's counters live in REMINDER text, which the pool can print bare
        # (Doomskar Warrior, "Backup 1"), so only the keyword map can tag them
        assert "counters" in ts.tags_for({"Type": "Creature", "Card Text": "Backup 1\nTrample"}, ["Backup"])
        tags = ts.tags_for({"Type": "Creature", "Card Text": "Battalion — Whenever this creature and at least "
                            "two other creatures attack, this creature gets +2/+2 until end of turn."}, ["Battalion"])
        assert {"go-wide", "aggro"} <= set(tags)

    def test_the_triaged_keywords_left_the_baseline(self):
        import os
        # one entry per line: entries can be multi-word ("seek out"), so a whitespace split
        # would read its first word as a separate keyword
        lines = open(os.path.join(os.path.dirname(ts.__file__), "keyword_baseline.txt"), encoding="utf-8")
        base = [l.strip() for l in lines if l.strip() and not l.startswith("#")]
        assert not {"constellation", "battalion", "seek", "backup"} & set(base)
        assert {"ascend", "conjure", "partner"} <= set(base)     # still deliberately unthemed


class TestThreeSlashNames:
    """Arena exports a split card as `Crime /// Punishment`; every file here spells it
    `Crime // Punishment`. The paste parser kept the three slashes, so an ingest of a card
    already owned appended a second row for the same printing (2026-12-27)."""

    LINE = "1 Crime /// Punishment (OTP) 39\n"

    def test_the_paste_parser_normalises_it(self):
        entries, warnings = import_arena.parse(self.LINE)
        assert entries == [(1, "Crime // Punishment", "OTP", "39")] and not warnings

    def test_an_owned_front_name_row_is_matched_not_duplicated(self):
        rows = [{"Card Name": "Crime", "Set Code": "OTP", "Collector #": "39", "Quantity Owned": "1",
                 "Type": "", "Card Text": "", "Color(s)": "", "Synergies": ""}]
        added, _u, _n = import_arena.merge(rows, import_arena.parse(self.LINE)[0], sum_mode=False)
        assert added == 0 and len(rows) == 1 and rows[0]["Quantity Owned"] == "1"

    def test_a_bare_two_slash_name_survives(self):
        entries, _w = import_arena.parse("1 SP//dr, Piloted by Peni (SPM) 1\n")
        assert entries[0][1] == "SP//dr, Piloted by Peni"

    def test_the_tracker_export_reader_normalises_it(self):
        entries, _w, _u = ic.parse_export("Name,Set,Number,Count\nCrime /// Punishment,OTP,39,2\n")
        assert entries == [(2, "Crime // Punishment", "OTP", "39")]


class TestAnotherPrintingOfAnOwnedCard:
    """A deck line may name an ARTWORK the owner chose, and an owned copy plays under any of its
    printings, so such a line proves only that the card's total reaches the paste's total."""

    @staticmethod
    def _total(rows):
        return sum(int(r["Quantity Owned"]) for r in rows)

    def _rows(self, n):
        return [{"Card Name": "Shock", "Set Code": "M19", "Collector #": "156", "Quantity Owned": str(n)}]

    def test_an_owned_card_in_other_art_adds_no_copy(self):
        rows = self._rows(1)
        added, updated, notes = import_arena.merge(rows, [(1, "Shock", "STX", "9")], sum_mode=False)
        assert (added, updated, len(rows), self._total(rows)) == (0, 0, 1, 1)
        assert "another printing of a card you own 1 of" in notes[0]

    def test_only_the_shortfall_is_added(self):
        rows = self._rows(1)
        import_arena.merge(rows, [(3, "Shock", "STX", "9")], sum_mode=False)
        assert self._total(rows) == 3

    def test_a_paste_split_across_two_arts_counts_its_total(self):
        for order in ([(2, "Shock", "M19", "156"), (2, "Shock", "STX", "9")],
                      [(2, "Shock", "STX", "9"), (2, "Shock", "M19", "156")]):
            rows = self._rows(2)
            import_arena.merge(rows, order, sum_mode=False)
            assert self._total(rows) == 4, order

    def test_sum_mode_still_adds(self):
        rows = self._rows(1)
        import_arena.merge(rows, [(1, "Shock", "STX", "9")], sum_mode=True)
        assert self._total(rows) == 2
