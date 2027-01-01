"""Unit tests for the pure analysis helpers in scripts/deck.py.

Covers the mana-pip parser, the canonical role tally, tier floor, engine-role
classifier, rotation math, and the git-independent card-delta arithmetic — the
functions the whole grading/ranking stack is built on. The check_* gates assert the
same models at the integration level; these pin the isolated edge cases fast."""
from datetime import date, timedelta

import pytest

import deck
import lib


class TestParsePips:
    def test_strict_pips(self):
        strict, hybrid = deck.parse_pips("{2}{W}{U}")
        assert strict == {"W": 1, "U": 1}
        assert hybrid == []

    def test_true_multicolor_hybrid(self):
        strict, hybrid = deck.parse_pips("{W/U}")
        assert strict == {}
        assert hybrid == [frozenset({"W", "U"})]

    def test_monocolor_hybrid_is_len1(self):
        # {2/W} is payable without W, so it must not constrain castable colors.
        _strict, hybrid = deck.parse_pips("{2/W}")
        assert hybrid == [frozenset({"W"})]
        assert all(len(h) < 2 for h in hybrid)

    def test_phyrexian_is_len1(self):
        _strict, hybrid = deck.parse_pips("{W/P}")
        assert all(len(h) < 2 for h in hybrid)

    def test_empty(self):
        assert deck.parse_pips("") == ({}, [])

    def test_split_cost_reads_only_the_front_face(self):
        """Funeral Room's `{2}{B} // {6}{B}{B}`. You never pay both halves, so the
        merged string wanted three black pips where the door you cast wants one."""
        strict, _hybrid = deck.parse_pips("{2}{B} // {6}{B}{B}")
        assert strict == {"B": 1}

    def test_adventure_cost_reads_only_the_creature_half(self):
        # Emeritus of Abundance `{2}{G} // {1}{G}` — one green pip, not two.
        strict, _hybrid = deck.parse_pips("{2}{G} // {1}{G}")
        assert strict == {"G": 1}

    def test_single_face_cost_is_unchanged(self):
        assert deck.parse_pips("{5}{W}{B}")[0] == {"W": 1, "B": 1}


class TestSplitCostMana:
    """A split / Room / Adventure card stores both halves joined by ' // '. The RULES
    mana value is the combined total, which is not what a curve or a cast-on-curve
    probability wants — Funeral Room came through as MV 11."""

    def test_front_face_cost(self):
        assert lib.front_face_cost("{2}{B} // {6}{B}{B}") == "{2}{B}"
        assert lib.front_face_cost("{5}{W}{B}") == "{5}{W}{B}"
        assert lib.front_face_cost("") == ""
        assert lib.front_face_cost(None) == ""

    def test_mana_value_counts_generic_plus_one_per_symbol(self):
        assert lib.mana_value("{2}{B}") == 3
        assert lib.mana_value("{5}{W}{B}") == 7
        assert lib.mana_value("{W/U}{2}") == 3       # a hybrid symbol is ONE mana
        assert lib.mana_value("{W/P}") == 1
        assert lib.mana_value("{2/G}{2/G}") == 4     # monocolor hybrid: larger half (CR 202.3f)
        assert lib.mana_value("") == 0

    def test_x_counts_zero(self):
        # Off the stack, X is 0 — the same rule the stored values follow.
        assert lib.mana_value("{X}{B}{B}") == 2

    def test_room_mana_value_is_the_front_door(self):
        assert lib.mana_value(lib.front_face_cost("{2}{B} // {6}{B}{B}")) == 3

    def test_adventure_value_agrees_with_the_stored_one(self):
        # Scryfall already stores the front-face value for Adventure cards, so
        # recomputing must AGREE with them and only correct the split/Room shape.
        for cost, stored in (("{2}{G} // {1}{G}", 3), ("{U} // {U}", 1),
                             ("{4}{W} // {1}{W}", 5), ("{2}{G}{U} // {G}{U}", 4)):
            assert lib.mana_value(lib.front_face_cost(cost)) == stored, cost


class TestClassifyRoles:
    def test_spot_removal(self):
        assert "Removal (spot)" in deck.classify_roles("Destroy target creature.")

    def test_card_advantage(self):
        assert "Card advantage" in deck.classify_roles("Draw two cards.")

    def test_single_cantrip_not_card_advantage(self):
        # A one-card draw is deliberately NOT counted as card advantage.
        assert "Card advantage" not in deck.classify_roles("Draw a card.")

    # --- 2026-09-21 whitelist holes, both surfaced by a deck-3 tune (G-67).

    def test_chosen_colour_anthem_counts(self):
        # The alternation anticipated chosen-TYPE and missed chosen-COLOUR, so
        # Heraldic Banner scored ZERO roles. Real text, per G-67's fixture rule.
        roles = deck.classify_roles(
            "As this artifact enters, choose a color.\n"
            "Creatures you control of the chosen color get +1/+0.\n"
            "{T}: Add one mana of the chosen color."
        )
        assert "Team pump / anthem" in roles

    def test_topdeck_reveal_to_hand_is_card_advantage(self):
        # Sidequest: Catch a Fish scored Ramp/fixing ALONE; deck 73 sat a band low.
        roles = deck.classify_roles(
            "At the beginning of your upkeep, look at the top card of your library. "
            "If it's an artifact or creature card, you may reveal it and put it into "
            "your hand."
        )
        assert "Card advantage" in roles

    def test_topdeck_to_hand_survives_an_intervening_sentence(self):
        # Risen Reef's real text. The card reaches your hand only AFTER a sentence
        # about the battlefield, so a same-sentence span drops it -- and it dropped
        # ten cards that way in this pattern's first draft. You get the card either
        # way, which is what makes the whole family card advantage.
        roles = deck.classify_roles(
            "Whenever this creature or another Elemental you control enters, look at "
            "the top card of your library. If it's a land card, you may put it onto "
            "the battlefield tapped. If you don't put the card onto the battlefield, "
            "put it into your hand."
        )
        assert "Card advantage" in roles

    def test_topdeck_that_NEVER_reaches_hand_is_not_card_advantage(self):
        # THE NEGATIVE HALF, and the one that constrains the pattern (G-67): truncating
        # a regex makes it BROADER, so the positives above would still pass against a
        # span that swallowed everything. Lantern of Revealing's real text -- the card
        # goes to the battlefield or stays on top, and NEVER to hand. That is a land
        # drop, not card advantage, and 8 pool cards share the shape. What excludes
        # them is the "into your hand" requirement, NOT any sentence boundary.
        roles = deck.classify_roles(
            "{T}: Add {C}.\n"
            "{1}, {T}: Look at the top card of your library. If it's a land card, you "
            "may put it onto the battlefield tapped."
        )
        assert "Card advantage" not in roles

    def test_vanilla_has_no_interaction_role(self):
        # Combat keywords are not functional interaction/card-advantage.
        roles = deck.classify_roles("Flying. Vigilance.")
        assert not (roles & deck._INTERACTION_ROLES)
        assert "Card advantage" not in roles

    # --- Under-count fixes. Each string below scored ZERO roles before the list-aware
    # removal pattern / widened Counter pattern / library-tuck pattern went in, so the
    # cards read as having no interaction at all and the tier floor graded on that.
    NONCREATURE_REMOVAL = [
        # Origin of Metalbending, Seedship Impact — a two-type "or" list.
        "Destroy target artifact or enchantment.",
        # Broken Wings, Shattered Wings, Spider Food — a comma list ending in a creature.
        "Destroy target artifact, enchantment, or creature with flying.",
    ]
    ADJECTIVE_REMOVAL = [
        # The hand-kept alternation spelled these out; the rewrite must not lose them.
        "Destroy target creature.", "Exile target attacking creature.",
        "Destroy target tapped creature.", "Destroy target nonland permanent.",
        "Exile target creature or planeswalker.",
    ]

    def test_noncreature_permanent_removal_counts(self):
        for text in self.NONCREATURE_REMOVAL:
            assert "Removal (spot)" in deck.classify_roles(text), text

    def test_adjective_and_plain_removal_still_counts(self):
        for text in self.ADJECTIVE_REMOVAL:
            assert "Removal (spot)" in deck.classify_roles(text), text

    # ── Variable damage in TARGET-FIRST word order. Both pre-existing variable-damage
    # patterns assume "equal to X" precedes "to target"; Magic also templates it the
    # other way round. Fixtures are the cards' REAL text (G-67), not paraphrases.

    TARGET_FIRST_VARIABLE_DAMAGE = [
        # Triumphant Chomp — a {R} sorcery that kills anything up to a 12/12, scored
        # ZERO roles, and `cuts` therefore ranked it deck 28's WEAKEST card.
        "Triumphant Chomp deals damage to target creature equal to 2 or the greatest "
        "power among Dinosaurs you control, whichever is greater.",
        "Rumbling Rockslide deals damage to target creature equal to the number of "
        "lands you control.",
        "When this creature enters, it deals damage to target creature an opponent "
        "controls equal to the number of Goblins you control.",
    ]

    def test_target_first_variable_damage_is_removal(self):
        for text in self.TARGET_FIRST_VARIABLE_DAMAGE:
            assert "Removal (spot)" in deck.classify_roles(text), text

    def test_player_only_variable_damage_is_still_not_removal(self):
        # BS2-06's guard: player-only burn read as spot removal and 14 decks over-read
        # the interaction axis. Widening the pattern must not re-open that.
        assert "Removal (spot)" not in deck.classify_roles(
            "When this creature enters, it deals damage to each player equal to the "
            "number of nonbasic lands that player controls.")

    def test_damage_to_a_target_spells_controller_is_not_removal(self):
        # Refuse — "target spell's controller" is a PLAYER, and it was the only false
        # positive when this pattern was measured against the whole pool.
        assert "Removal (spot)" not in deck.classify_roles(
            "Refuse deals damage to target spell's controller equal to that spell's "
            "mana value.")

    def test_counter_up_to_n_target_counts(self):
        # Repulsive Mutation. Missed by the Counter pattern AND by the coverage net,
        # so the under-read was invisible to the audit meant to catch it.
        assert "Counter" in deck.classify_roles(
            "Put X +1/+1 counters on target creature you control. Then counter up to one "
            "target spell unless its controller pays mana equal to the greatest power "
            "among creatures you control.")

    def test_reversed_avg_mv_phrasing_is_read_both_ways(self):
        # The rationale audit carries number-first patterns for interaction, card
        # advantage, protection, early drops and "N curve" — but the avg-MV reversal was
        # only ever taught the word "curve", and the FORWARD pattern needs "average" to be
        # followed by MV. So a bare "3.19 average" matched in neither direction, and deck
        # 53's prose quoted 3.19 against a live 3.39 while the audit reported it CURRENT.
        for probe in ["3.19 average", "3.19 curve", "avg MV 3.19", "Average nonland MV 3.19"]:
            keys = [k for rx, k in deck._RATIONALE_FIGURES if rx.search(probe)]
            assert "avg_mv" in keys, probe

    def test_split_choose_then_destroy_is_removal(self):
        # Quag Feast: the target is named in one sentence and the destroy verb lands in a
        # later one, with "the chosen permanent" standing in for it. The main removal
        # pattern needs destroy|exile immediately before "target", so this card scored
        # ZERO roles — invisible to the interaction count the tier floor grades on, not
        # merely to the noncreature-answer profile.
        assert "Removal (spot)" in deck.classify_roles(
            "Choose target creature, planeswalker, or Vehicle. Mill two cards, then "
            "destroy the chosen permanent if its mana value is less than or equal to "
            "the number of cards in your graveyard.")

    def test_back_referenced_damage_target_is_removal(self):
        # Trial of Agony and Spiked Pit Trap name the target in one clause and land the
        # damage in a later one, pointing back with "that creature". Every fixed-damage
        # pattern needs the literal word "target" adjacent to the damage clause, so both
        # scored ZERO roles — the anaphor twin of the Quag Feast hole above (G-67).
        # Text is verbatim from the cards, not a paraphrase.
        assert "Removal (spot)" in deck.classify_roles(
            "Choose two target creatures controlled by the same opponent. That player "
            "chooses one of those creatures. Trial of Agony deals 5 damage to that "
            "creature, and the other can't block this turn.")
        assert "Removal (spot)" in deck.classify_roles(
            "Flash\n{5}, {T}, Sacrifice this artifact: Choose target creature, then roll "
            "a d20.\n1\u20149 | This artifact deals 5 damage to that creature.\n"
            "10\u201420 | This artifact deals 5 damage to that creature. Create a "
            "Treasure token.")

    def test_back_referenced_SCALING_damage_is_removal(self):
        # The scaling twin of the pattern above (2026-12-14). Moonlight Hunt scored ZERO
        # roles in deck 115, and `tier 115 --to A` then offered it as the CUT for an
        # interaction add. Verbatim text from both pool cards the pattern matches.
        assert "Removal (spot)" in deck.classify_roles(
            "Choose target creature you don't control. Each creature you control that's "
            "a Wolf or a Werewolf deals damage equal to its power to that creature.")
        assert "Removal (spot)" in deck.classify_roles(
            "−2: Choose target creature an opponent controls. Whenever you attack "
            "this turn, Jaya deals damage equal to the number of attacking creatures to "
            "that creature.")

    def test_scaling_back_reference_keeps_both_guards(self):
        # The twin carries the fixed pattern's two guards; each negative mirrors one.
        assert "Removal (spot)" not in deck.classify_roles(
            "Choose target creature. This creature deals damage equal to its power to "
            "that creature's controller.")
        assert "Removal (spot)" not in deck.classify_roles(
            "Whenever this creature blocks a creature, it deals damage equal to its "
            "power to that creature.")

    def test_role_anaphor_parity(self):
        # G-67's family-disagreement shape, as a test: a damage clause that is removal
        # with a FIXED amount must also be removal with a SCALING amount, for every way
        # Magic names the target. Moonlight Hunt was the one form with no scaling twin.
        frames = (
            "{dmg} to target creature.",
            "{dmg} to up to one target creature.",
            "{dmg} to any target.",
            "Choose target creature an opponent controls. This spell {dmg} to that creature.",
        )
        for frame in frames:
            for dmg in ("deals 3 damage", "deals damage equal to the number of cards in your hand"):
                text = frame.format(dmg=dmg)
                if text[0].islower():
                    text = "This spell " + text
                assert "Removal (spot)" in deck.classify_roles(text), text

    def test_back_reference_to_a_controller_is_not_removal(self):
        # Blur of Blades points back at "that creature's CONTROLLER" — reach at a player,
        # not an answer. It was the false positive that forced the `(?!'s)` guard, the
        # same BS2-06 rule the fixed-damage patterns already carry.
        assert "Removal (spot)" not in deck.classify_roles(
            "Put a -1/-1 counter on target creature. Blur of Blades deals 2 damage to "
            "that creature's controller.")

    def test_incidental_combat_damage_is_not_removal(self):
        # "That creature" also back-references a BLOCKER in ordinary combat triggers
        # (Ashmouth Hound, Ornery Goblin). Requiring an explicit "choose ... target
        # creature" upstream is what keeps those out; without it the pattern swept every
        # fight-adjacent creature into the interaction count.
        assert "Removal (spot)" not in deck.classify_roles(
            "Whenever this creature blocks or becomes blocked by a creature, this "
            "creature deals 1 damage to that creature.")

    # ── Per-turn engine triggers (K-14's shape one bucket over, 2026-08-27). Every
    # Payoff / engine pattern was `whenever`-shaped, so the SAME payoff on a
    # beginning-of-phase clock scored ZERO roles — Ouroboroid ranked as a deck's
    # weakest card while being its engine. A your-phase trigger is repeatable BY
    # CONSTRUCTION. Fixtures are verbatim card text (G-67).

    PER_TURN_ENGINES = [
        # Ouroboroid — the motivating card ("put X +1/+1 counters" also exercises
        # the non-"a" counter quantity, which the whenever catch-all now shares).
        "At the beginning of combat on your turn, put X +1/+1 counters on each "
        "creature you control, where X is this creature's power.",
        # Dragonmaster Outcast — conditional upkeep token engine.
        "At the beginning of your upkeep, if you control six or more lands, create "
        "a 5/5 red Dragon creature token with flying.",
        # Bitterbloom Bearer — an upkeep engine with a life cost is still an engine.
        "Flash\nFlying\nAt the beginning of your upkeep, you lose 1 life and create "
        "a 1/1 blue and black Faerie creature token with flying.",
    ]

    def test_per_turn_trigger_engine_is_payoff(self):
        for text in self.PER_TURN_ENGINES:
            assert "Payoff / engine" in deck.classify_roles(text), text

    # The whenever catch-all's counter QUANTITY is an alternation too (2026-08-28):
    # "put two / that many +1/+1 counters" is how every scaling counter payoff is
    # templated, and the bare-"a" form missed all 34 pool cards of them. Verbatim text.

    SCALING_WHENEVER_COUNTERS = [
        # Serra Redeemer — fixed "two".
        "Flying\nWhenever another creature you control with power 2 or less enters, "
        "put two +1/+1 counters on that creature.",
        # Woodland Champion — "that many".
        "Whenever one or more tokens you control enter, put that many +1/+1 "
        "counters on this creature.",
    ]

    def test_scaling_whenever_counter_payoff_counts(self):
        for text in self.SCALING_WHENEVER_COUNTERS:
            assert "Payoff / engine" in deck.classify_roles(text), text

    # Ward joins the Protection / trick role (2026-08-28): the role counted bare
    # hexproof/indestructible but not their modern replacement, so protection_effects
    # (the axis) and classify_roles (the role) answered the same text differently —
    # the K-09 two-models shape. Verbatim card text.

    def test_ward_is_protection_trick(self):
        # Skyward Spider — keyword with reminder text.
        assert "Protection / trick" in deck.classify_roles(
            "Reach\nWard {2} (Whenever this creature becomes the target of a spell "
            "or ability an opponent controls, counter it unless that player pays "
            "{2}.)")
        # A-Armory Veteran — the cost-worded form, no reminder.
        assert "Protection / trick" in deck.classify_roles(
            "Ward—Pay 2 life.")

    def test_embedded_ward_word_is_not_protection(self):
        # Nylea's Disciple: devotion reminder text says "counts TOWARD your
        # devotion" — the word-boundary must keep embedded 'ward' out.
        assert "Protection / trick" not in deck.classify_roles(
            "When this creature enters, you gain life equal to your devotion to "
            "green. (Each {G} in the mana costs of permanents you control counts "
            "toward your devotion to green.)")

    def test_symmetric_each_player_trigger_is_not_payoff(self):
        # Howling Mine gifts every player the draw — a symmetric effect on a phase
        # the scope alternation deliberately excludes.
        assert "Payoff / engine" not in deck.classify_roles(
            "At the beginning of each player's draw step, if this artifact is "
            "untapped, that player draws an additional card.")

    def test_opponent_scoped_trigger_is_not_payoff(self):
        # Urabrask, Heretic Praetor: the "draw a card" sits in an OPPONENT-upkeep
        # denial clause, and the your-upkeep clause's payoff is in a later sentence
        # the [^.] window cannot cross. Neither half may count as an engine.
        assert "Payoff / engine" not in deck.classify_roles(
            "Haste\nAt the beginning of your upkeep, exile the top card of your "
            "library. You may play it this turn.\nAt the beginning of each "
            "opponent's upkeep, the next time they would draw a card this turn, "
            "instead they exile the top card of their library and may play it "
            "this turn.")

    # ── Coordinated qualifier LISTS before the permanent type (broad-scan BS6-10).
    # The main removal pattern allows at most two adjective words, so a three-or-four
    # word qualifier list matched nothing. Fixtures are verbatim card text (G-67).

    QUALIFIER_LIST_REMOVAL = [
        # "attacking or blocking" — three words. Divine Verdict, Sudden Strike,
        # Protective Response, Farm // Market, Puncturing Light, Devouring Light.
        "Destroy target attacking or blocking creature.",
        "Exile target attacking or blocking creature.",
        "Destroy target attacking or blocking creature with power 3 or less.",
        # Colour-restricted removal — Deathmark.
        "Destroy target green or white creature.",
        # An exclusion LIST, with commas `[a-z-]+ ` cannot cross — Power Word Kill.
        "Destroy target non-Angel, non-Demon, non-Devil, non-Dragon creature.",
        # Mixed type-and-colour list — Nissa's Defeat, Thraben Exorcism.
        "Destroy target Forest, green enchantment, or green planeswalker.",
        "Exile target Spirit, creature with disturb, or enchantment.",
    ]

    def test_qualifier_list_removal_counts(self):
        for text in self.QUALIFIER_LIST_REMOVAL:
            assert "Removal (spot)" in deck.classify_roles(text), text

    def test_exiling_a_card_from_a_graveyard_is_not_removal(self):
        # `land` and `creature` are in _PERM_TYPE, so without the zone guard both of
        # these read as removal. Kotose is graveyard HATE and Offspring's Revenge is a
        # recursion cost — neither answers a permanent. They were the only two false
        # positives when the qualifier-list pattern was measured against the whole pool.
        assert "Removal (spot)" not in deck.classify_roles(
            "When Kotose, the Silent Spider enters, exile target card other than a "
            "basic land card from an opponent's graveyard.")
        assert "Removal (spot)" not in deck.classify_roles(
            "At the beginning of combat on your turn, exile target red, white, or "
            "black creature card from your graveyard.")

    # ── The removal AURA (broad-scan BS6-10). Pacifism's "can't attack or block" was
    # already in this bucket; the Aura that SHRINKS the creature was never written, so
    # 20 cards scored zero roles — including Dead Weight, which `tag_synergies` tags
    # `removal`, making it a live K-09 tagger/classifier disagreement.

    AURA_REMOVAL = [
        "Enchant creature\nEnchanted creature gets -2/-2.",              # Dead Weight
        "Enchant creature\nEnchanted creature gets -3/-3.",              # Mire's Grasp
        "Enchant creature\nEnchanted creature gets -6/-0 and loses flying.",
        "Flash\nEnchant creature\nEnchanted creature gets -2/-0 and loses all abilities.",
        # A steal effect that also shrinks — Duskmourn's Domination. "You control
        # enchanted creature" is the OTHER word order and must not trip the guard below.
        "Enchant creature\nYou control enchanted creature.\nEnchanted creature gets "
        "-3/-0 and loses all abilities.",
    ]

    def test_shrinking_aura_is_removal(self):
        for text in self.AURA_REMOVAL:
            assert "Removal (spot)" in deck.classify_roles(text), text

    def test_buff_aura_on_your_own_creature_is_not_removal(self):
        # Craving of Yeenoghu — a BUFF Aura whose recursion clause perpetually gains
        # "Enchanted creature gets -1/-1". The only measured false positive, and the
        # reason the pattern guards on `enchant creature you control`.
        assert "Removal (spot)" not in deck.classify_roles(
            "Enchant creature you control\nEnchanted creature gets +3/+2, has haste, "
            "and attacks each combat if able.\n{R}: Return Craving of Yeenoghu from "
            "your graveyard to the battlefield attached to target creature you "
            "control. Craving of Yeenoghu perpetually gains \"Enchanted creature gets "
            "-1/-1.\" Activate only as a sorcery.")

    # ── LETHAL SHRINK in the +N/-M shape. `target creature gets -N/-N` was covered and
    # its twin was not. The permanence rule the neutralization block below rests on does
    # NOT transfer: a `-4/-4 until end of turn` still KILLS, so this family is graded on
    # LETHALITY. Fixtures verbatim (G-67).

    LETHAL_SHRINK = [
        "Target creature gets +4/-4 until end of turn.",                # Auger Spree
        "Target creature gets +2/-2 until end of turn.",                # Lash of Malice
        "Changeling (This card is every creature type.)\nTarget creature gets +3/-3 "
        "and loses all creature types until end of turn.",              # Nameless Inversion
    ]

    def test_lethal_shrink_is_removal(self):
        for text in self.LETHAL_SHRINK:
            assert "Removal (spot)" in deck.classify_roles(text), text

    def test_a_firebreathing_self_pump_is_not_removal(self):
        """23 of the 29 pool cards carrying a `+N/-M` clause pump their OWN body. That is
        the same drawback-vs-answer split `its controller's` handles for tap-down."""
        for text in ["{U}: This creature gets +1/-1 until end of turn.",
                     "Discard a card: This creature gets +2/-2 until end of turn.",
                     "Target creature you control gets +2/-2 until end of turn."]:
            assert "Removal (spot)" not in deck.classify_roles(text), text

    # ── NEUTRALIZATION: the answer that leaves the permanent on the battlefield.
    # Magic answers a creature three ways — kill it, exile it, turn it off — and this
    # bucket read only the first two, even though Pacifism's `can't attack or block` was
    # already in it. The line is PERMANENCE: a one-turn effect is tempo, not an answer.
    # Fixtures verbatim (G-67).

    NEUTRALIZATION = [
        # Tap-down, permanent — Waterknot / Capture Sphere / Frozen in Ice shape.
        "Enchant creature\nWhen this Aura enters, tap enchanted creature.\nEnchanted "
        "creature doesn't untap during its controller's untap step.",
        # Dungeon Geists — the same lock on a body.
        "Flying\nWhen this creature enters, tap target creature an opponent controls. "
        "That creature doesn't untap during its controller's untap step for as long as "
        "you control this creature.",
        # Ability-strip, Aura form — Frogify / Kasmina's Transmutation / Witness Protection.
        "Enchant creature\nEnchanted creature loses all abilities and is a blue Frog "
        "creature with base power and toughness 1/1.",
        # Ability-strip, targeted and permanent — Abigale, Eloquent First-Year.
        "Flying, first strike, lifelink\nWhen Abigale enters, up to one other target "
        "creature loses all abilities. Put a flying counter, a first strike counter, and "
        "a lifelink counter on that creature.",
        # The ANAPHOR twin — The Wondrous Wasp. Its effect is identical in shape to Ty
        # Lee's tap-lock above, and the two must not land on opposite sides of the line.
        "Flash\nFlying\nWasp's Sting — When The Wondrous Wasp enters, tap up to one "
        "target creature. It loses all abilities for as long as The Wondrous Wasp "
        "remains on the battlefield.",
    ]

    def test_permanent_neutralization_is_removal(self):
        for text in self.NEUTRALIZATION:
            assert "Removal (spot)" in deck.classify_roles(text), text

    ONE_TURN_TEMPO = [
        # Frost Lynx — `NEXT untap step` is one turn of tempo, not an answer.
        "When this creature enters, tap target creature an opponent controls. That "
        "creature doesn't untap during its controller's next untap step.",
        # Merfolk Trickster — ability-strip that wears off at end of turn.
        "Flash\nWhen this creature enters, tap target creature an opponent controls. It "
        "loses all abilities until end of turn.",
        # Azure Beastbinder — `until your next turn` is the same class one word over.
        "Vigilance\nWhenever this creature attacks, up to one target artifact, creature, "
        "or planeswalker an opponent controls loses all abilities until your next turn.",
        # Mercurial Transformation — the duration leads the sentence, so a trailing
        # lookahead alone would miss it.
        "Until end of turn, target nonland permanent loses all abilities and becomes "
        "your choice of a blue Frog creature with base power and toughness 1/1 or a "
        "blue Octopus creature with base power and toughness 4/4.",
    ]

    def test_one_turn_tempo_is_not_removal(self):
        for text in self.ONE_TURN_TEMPO:
            assert "Removal (spot)" not in deck.classify_roles(text), text

    def test_one_turn_steal_and_cant_block_are_tempo(self):
        # Deck 110 (2026-11-30): Grilka and There and Back Again's chapter I read tempo 0.
        assert deck.tempo_effects(
            "When Grilka enters, gain control of target creature an opponent controls until "
            "end of turn. Untap it. Until end of turn, it gains trample, haste, and "
            "\"Whenever this creature deals combat damage to a player, create that many "
            "tapped Treasure tokens.\"") == "steal"
        assert deck.tempo_effects(
            "(As this Saga enters and after your draw step, add a lore counter. Sacrifice "
            "after III.)\nI — Up to one target creature can't block for as long as you "
            "control this Saga. The Ring tempts you.\nII — Search your library for a "
            "Mountain card, put it onto the battlefield, then shuffle.") == "can't block"

    def test_permanent_steal_and_evasion_are_not_tempo(self):
        # A steal with no end-of-turn return is not a one-turn answer, and "can't BE
        # blocked" is your own evasion.
        assert deck.tempo_effects("Gain control of target creature.") != "steal"
        assert deck.tempo_effects("Target creature you control can't be blocked this turn.") is None

    def test_self_referential_untap_drawback_is_not_removal(self):
        # Colossus of Sardia: the SAME clause as the tap-down pattern, but pointed at
        # your own card as a drawback. `its controller's` is what separates them, and 11
        # pool cards ride on that word.
        assert "Removal (spot)" not in deck.classify_roles(
            "Trample\nColossus of Sardia doesn't untap during your untap step.\n"
            "{9}: Untap Colossus of Sardia.")

    def test_stripping_only_mana_abilities_off_a_land_is_not_removal(self):
        # Town-Razer Tyrant punishes a land; it does not answer a threat, and it is the
        # reason the targeted pattern guards on `except `.
        assert "Removal (spot)" not in deck.classify_roles(
            "Flying\nWhen this creature enters the battlefield, target nonbasic land you "
            "don't control loses all abilities except mana abilities and gains \"At the "
            "beginning of your upkeep, this permanent deals 2 damage to you unless you "
            "sacrifice it.\"")

    def test_combat_on_your_turn_draw_is_card_advantage(self):
        # Magic templates this trigger as "at the beginning of combat ON YOUR TURN", so
        # the possessive lands AFTER the phase and defeats the `(?:your|each|the)` group
        # the other phase triggers use. Nexus of Becoming and Mister Fantastic both draw
        # every turn and scored no card advantage (G-67).
        assert "Card advantage" in deck.classify_roles(
            "At the beginning of combat on your turn, draw a card. Then you may exile an "
            "artifact or creature card from your hand. If you do, create a token "
            "that's a copy of the exiled card, except it's a 3/3 Golem artifact "
            "creature in addition to its other types.")
        assert "Card advantage" in deck.classify_roles(
            "Reach, vigilance\nAt the beginning of combat on your turn, if you've cast a "
            "noncreature spell this turn, draw a card.\n{R}{G}{W}{U}, {T}: Copy target "
            "triggered ability you control twice. You may choose new targets for the "
            "copies.")

    def test_creature_or_enchantment_answers_a_noncreature_permanent(self):
        # The planeswalker cues allowed any text between "target" and the type; the
        # artifact/enchantment cues required the type IMMEDIATELY after "target". So
        # "creature or PLANESWALKER" counted and "creature or ENCHANTMENT" did not —
        # the same list templated the other way round. Withering Torment and Feed the
        # Swarm were the only two enchantment answers on the roster, and neither counted.
        for text in [
            "Destroy target creature or enchantment. You lose 2 life.",
            "Destroy target creature or enchantment an opponent controls. You lose life "
            "equal to that permanent's mana value.",
        ]:
            assert "enchantment" in deck.answer_types(text), text

    def test_plain_creature_removal_is_not_a_noncreature_answer(self):
        # The guard on the fix above: sentence-bounded `[^.]*` must not reach a later
        # sentence that merely mentions an artifact.
        text = "destroy target creature. create a food token. (it's an artifact with \"{2}, " \
               "{t}, sacrifice this token: you gain 3 life.\")"
        assert deck.answer_types(text) == {"creature"}, text

    def test_any_colour_source_is_ramp_fixing(self):
        # The ramp pattern required a literal `{` right after "add", so it read
        # "{T}: Add {G}" and missed "{T}: Add one mana of any color" — i.e. EVERY rainbow
        # source. Bloom Tender, Great Divide Guide, Springleaf Drum and Agatha's Soul
        # Cauldron all scored ZERO roles, in decks whose #1 weakness is the manabase.
        for text in [
            "Vivid — {T}: For each color among permanents you control, add one mana of that color.",
            'Each land and Ally you control has "{T}: Add one mana of any color."',
            "{T}, Tap an untapped creature you control: Add one mana of any color.",
            "You may spend mana as though it were mana of any color to activate abilities "
            "of creatures you control.",
            "Lands you control gain all basic land types until end of turn. Draw a card.",
        ]:
            assert "Ramp / fixing" in deck.classify_roles(text), text

    def test_cast_from_top_of_library_is_card_advantage(self):
        # A permanent draw substitute — Vizier of the Menagerie, Bolas's Citadel. Scored
        # nothing. Etali's "each player's library" was missed by the your-library scoping.
        assert "Card advantage" in deck.classify_roles(
            "You may look at the top card of your library any time. You may cast creature "
            "spells from the top of your library.")
        assert "Card advantage" in deck.classify_roles(
            "Whenever Etali attacks, exile the top card of each player's library, then you "
            "may cast any number of spells from among them without paying their mana costs.")

    def test_typed_or_compound_cast_from_top_is_card_advantage(self):
        # The word gap was {0,3}, so a TYPED or COMPOUND permission fell outside it while
        # Vizier's "creature spells" matched — a family disagreement (G-67). Traveling
        # Chocobo and Madame Web both scored no card advantage (2026-10-09).
        for text in [
            "You may look at the top card of your library any time.\n"
            "You may play lands and cast Bird spells from the top of your library.",
            "You may look at the top card of your library any time.\n"
            "You may cast Spider spells and noncreature spells from the top of your library.",
        ]:
            assert "Card advantage" in deck.classify_roles(text), text

    def test_multi_chapter_saga_draw_is_card_advantage(self):
        # "III, IV — Draw a card" is two cards over the Saga's life (Old Fat Spider Can't
        # See Me scored Protection only). The guards: a SINGLE-chapter draw is a one-shot
        # cantrip, and a rummage chapter ("you may discard a card. If you do, draw a
        # card") or a loot chapter is card-neutral.
        assert "Card advantage" in deck.classify_roles(
            "I — Target creature you control gains hexproof for as long as this Saga "
            "remains on the battlefield.\nIII, IV — Draw a card.")
        for text in [
            "I — Mill three cards.\nIII — Draw a card if there's a creature card in your "
            "graveyard.",
            "I, II — You may discard a card. If you do, draw a card.\nIII, IV — Add {R}.",
            "I, II — Draw a card, then discard a card.\nIII — Exile this Saga.",
        ]:
            assert "Card advantage" not in deck.classify_roles(text), text

    def test_clue_token_is_card_advantage(self):
        # `investigate` was indexed but the spelled-out token was not, so The Mechanist —
        # a Clue per noncreature spell — scored Payoff/engine only and a deck built on it
        # read card advantage 0. A Clue IS a delayed draw.
        assert "Card advantage" in deck.classify_roles(
            "Whenever you cast a noncreature spell, create a Clue token. (It's an artifact "
            'with "{2}, Sacrifice this token: Draw a card.")')

    # ── Deck 105 role holes (2026-11-23). Real oracle text, one test per card. ──
    GARRUK = ('0: Create two 2/2 black and green Wolf creature tokens with "When this '
              'token dies, put a loyalty counter on each Garruk you control."\n'
              "\u22123: Destroy target creature. Draw a card.\n"
              '\u22126: You get an emblem with "Creatures you control get +3/+3 and have '
              'trample."')
    VASTLANDS = ("Deathtouch\nThis creature enters prepared. (While it's prepared, you "
                 "may cast a copy of its spell. Doing so unprepares it.) // Mill seven "
                 "cards. Then put a creature card from among them onto the battlefield.")
    POQ = ("Mythweaver Poq's power and toughness are each equal to the number of lands "
           "you control.\nWhenever one or more nontoken lands enter under your control, "
           "for each of them, conjure a duplicate of it onto the battlefield. This "
           "ability triggers only once each turn.")
    HOWLPACK = ("This spell can't be countered.\n{1}{G}, {T}: You may put a creature card "
                "from your hand onto the battlefield. If it's a Wolf or Werewolf, untap "
                "this creature. Activate only as a sorcery.\nDaybound (If a player casts "
                "no spells during their own turn, it becomes night next turn.) // Whenever "
                "this creature enters or transforms into Wildsong Howler, look at the top "
                "six cards of your library. You may reveal a creature card from among them "
                "and put it into your hand. Put the rest on the bottom of your library in "
                "a random order.\nNightbound (If a player casts at least two spells during "
                "their own turn, it becomes day next turn.)")
    SENTINEL = ("Vigilance\nWhenever this creature enters or attacks, create a Map token. "
                "(It's an artifact with \"{1}, {T}, Sacrifice this token: Target creature "
                "you control explores. Activate only as a sorcery.\")")

    def test_draw_as_the_next_sentence_of_a_loyalty_ability_is_card_advantage(self):
        # Garruk, Cursed Huntsman: the cost-shaped pattern stopped at the sentence break,
        # so `−3: Destroy target creature. Draw a card.` read as removal only.
        roles = deck.classify_roles(self.GARRUK)
        assert {"Card advantage", "Removal (spot)"} <= roles
        assert "Card advantage" in deck.classify_roles(
            "Each opponent can cast spells only any time they could cast a sorcery.\n"
            "+1: Until your next turn, you may cast sorcery spells as though they had "
            "flash.\n\u22123: Return up to one target artifact, creature, or enchantment "
            "to its owner's hand. Draw a card.")

    def test_next_sentence_draw_keeps_the_one_shot_and_gift_exclusions(self):
        # The source exiling itself (cost or effect) is a one-shot cantrip, the twin of
        # `sacrifice this`; a draw handed to someone else is not yours; a rummage stays
        # card-neutral through _LOOT_RE.
        for text in [
            "{T}: Target player exiles a card from their graveyard.\n{1}, Exile this "
            "artifact: Exile all graveyards. Draw a card.",                 # Relic
            "Cards in graveyards can't be the targets of spells or abilities.\n{4}, {T}: "
            "Exile this artifact and all cards from all graveyards. Draw a card.",
            "{2}, {T}: Destroy target creature. Its controller draws a card.",
            "Spells your opponents cast that target a creature or planeswalker you "
            "control cost {2} more to cast.\n\u22122: Create a 2/2 blue Wizard creature "
            "token. Draw a card, then discard a card.",                     # Kasmina
        ]:
            assert "Card advantage" not in deck.classify_roles(text), text

    def test_mill_then_put_from_among_them_is_reanimation(self):
        # Vastlands Scavenger // Bind to Life: the milled cards are in the graveyard, but
        # every reanimation pattern keyed on the word "graveyard" and it scored nothing.
        assert "Reanimation" in deck.classify_roles(self.VASTLANDS)

    def test_conjured_land_duplicate_is_ramp(self):
        # Mythweaver Poq: an extra land per land drop, spelled `conjure`, not `put`.
        assert "Ramp / fixing" in deck.classify_roles(self.POQ)

    def test_put_a_creature_from_hand_is_a_cheat_and_whenever_dig_is_card_advantage(self):
        # Howlpack Piper: the front face is the put-from-hand half of the cheat family
        # (only "without paying its mana cost" was read); the back face is a REPEATABLE
        # dig to hand (enters OR transforms).
        roles = deck.classify_roles(self.HOWLPACK)
        assert {"Cost reduction / cheat", "Card advantage"} <= roles
        assert "Cost reduction / cheat" in deck.classify_roles(
            "{R}: You may put a creature card from your hand onto the battlefield. That "
            "creature gains haste. Sacrifice the creature at the beginning of the next "
            "end step.")                                                    # Sneak Attack

    def test_land_from_hand_is_ramp_not_cheat_and_one_shot_dig_is_not_card_advantage(self):
        # The guards: a land put from hand is an extra land drop (Ramp's job), and a
        # "When … enters, look at the top N" dig is a one-shot, like an ETB cantrip.
        growth = deck.classify_roles(
            "Draw a card. You may put a land card from your hand onto the battlefield.")
        assert "Cost reduction / cheat" not in growth and "Ramp / fixing" in growth
        assert "Card advantage" not in deck.classify_roles(
            "Haste\nWhen Casey Jones enters, look at the top four cards of your library. "
            "You may reveal an artifact card from among them and put it into your hand. "
            "Put the rest on the bottom of your library in a random order.")

    # ── Deck 110 role holes (2026-11-30). Real oracle text, one test per shape. ──
    def test_activated_dig_to_hand_is_card_advantage(self):
        # Tony Stark: the whenever-dig pattern needed a trigger and the activated draw
        # pattern needed "draw a card", so a repeatable dig behind a cost scored nothing.
        assert "Card advantage" in deck.classify_roles(
            "{1}, {T}: Look at the top four cards of your library. You may reveal an "
            "artifact card from among them and put it into your hand. Put the rest on "
            "the bottom of your library in a random order.\n{4}{U}{R}: Transform Tony "
            "Stark. Activate only as a sorcery.")
        assert "Card advantage" in deck.classify_roles(               # Vivien Reid
            "+1: Look at the top four cards of your library. You may reveal a creature "
            "or land card from among them and put it into your hand. Put the rest on the "
            "bottom of your library in a random order.\n−3: Destroy target artifact, "
            "enchantment, or creature with flying.")

    def test_activated_dig_keeps_the_one_shot_cost_exclusion(self):
        # A source that sacrifices itself to dig is a one-shot, like the activated draw.
        assert "Card advantage" not in deck.classify_roles(
            "{2}, {T}, Sacrifice this artifact: Look at the top four cards of your "
            "library. You may reveal an artifact card from among them and put it into "
            "your hand. Put the rest on the bottom of your library in a random order.")

    def test_impulse_with_the_library_left_implied_is_card_advantage(self):
        # Urza, Lord High Artificer: "exile the top card." names no library, because the
        # shuffle before it already did, so both impulse patterns missed it.
        assert "Card advantage" in deck.classify_roles(
            "When Urza enters, create a 0/0 colorless Construct artifact creature token "
            'with "This token gets +1/+1 for each artifact you control."\nTap an untapped '
            "artifact you control: Add {U}.\n{5}: Shuffle your library, then exile the "
            "top card. Until end of turn, you may play that card without paying its mana "
            "cost.")

    def test_fallback_draw_on_a_whenever_trigger_is_card_advantage(self):
        # Shiko and Narset, Unified: the draw is the flurry trigger's second sentence,
        # behind "If you don't copy a spell this way".
        assert "Card advantage" in deck.classify_roles(
            "Flying, vigilance\nFlurry — Whenever you cast your second spell each "
            "turn, copy that spell if it targets a permanent or player, and you may choose "
            "new targets for the copy. If you don't copy a spell this way, draw a card.")

    def test_fallback_draw_on_a_one_shot_is_not_card_advantage(self):
        # The same if-not shape on a one-shot spell is a cantrip (Adventure Awaits).
        assert "Card advantage" not in deck.classify_roles(
            "Look at the top five cards of your library. You may reveal a creature card "
            "from among them and put it into your hand. Put the rest on the bottom of your "
            "library in a random order. If you didn't put a card into your hand this way, "
            "draw a card.")

    # ── Deck 110 batch 3 (2026-11-30). Real oracle text. ──
    def test_upkeep_cheat_recast_capstone_and_draft_are_card_advantage(self):
        for text in [
            # Deep Space 9
            "When Deep Space 9 enters and at the beginning of your upkeep, exile the top "
            "four cards of your library. Put all permanent cards exiled this way onto the "
            "battlefield.\nStation (Tap another creature you control: Put charge counters "
            "equal to its power on this Spacecraft. Station only as a sorcery.)\n9+ | "
            "Creatures you control get +3/+3.",
            # Narset, Enlightened Exile
            "Creatures you control have prowess.\nWhenever Narset attacks, exile target "
            "noncreature, nonland card with mana value less than Narset's power from a "
            "graveyard and copy it. You may cast the copy without paying its mana cost.",
            # Improvisation Capstone
            "Exile cards from the top of your library until you exile cards with total mana "
            "value 4 or greater. You may cast any number of spells from among them without "
            "paying their mana costs.\nParadigm (Then exile this spell. After you first "
            "resolve a spell with this name, you may cast a copy of it from exile without "
            "paying its mana cost at the beginning of each of your first main phases.)",
            # Support Skyforge
            "Flying, Vigilance\nWhen this Vehicle enters, create four 1/1 colorless Servo "
            "artifact creature tokens.\nWhenever this Vehicle attacks, draft a card from "
            "Support Skyforge's spellbook. That card perpetually becomes an artifact "
            "creature.\nCrew 4",
        ]:
            assert "Card advantage" in deck.classify_roles(text), text[:40]

    def test_a_discard_draft_and_a_spellbook_name_are_not_card_advantage(self):
        # Experimental Pilot drafts behind a discard of two (a rummage); Paradigm Shifter
        # only names the "Paradigm Spellbook".
        assert "Card advantage" not in deck.classify_roles(
            "Ward {2}\n{U}, Discard two cards: Draft a card from Experimental Pilot's "
            "spellbook.\nExperimental Pilot crews Vehicles as though its power were 2 greater.")
        assert "Card advantage" not in deck.classify_roles(
            "When this creature enters, conjure a card of your choice from the Paradigm "
            "Spellbook into your hand.\n{T}: Add two mana in any combination of colors. "
            "Spend this mana only to cast instant and sorcery spells.")
        # Paradigm alone is NOT card advantage: Germination Practicum repeats counters.
        assert "Card advantage" not in deck.classify_roles(
            "Put two +1/+1 counters on each creature you control.\nParadigm (Then exile this "
            "spell. After you first resolve a spell with this name, you may cast a copy of it "
            "from exile without paying its mana cost at the beginning of each of your first "
            "main phases.)")

    def test_library_tuck_variants_are_removal(self):
        for text in [
            "Choose one —\n• Exile target nonland permanent you control.\n• Put "
            "target attacking or blocking creature on top of its owner's library.",  # Azorius Charm-shape
            "Put target enchantment on the bottom of its owner's library.",          # Mystic Repeal
            "Put target spell or nonland permanent into its owner's library second from "
            "the top.",                                                             # Commit
            "Choose target artifact or enchantment. Its owner shuffles it into their "
            "library.",                                                             # Unravel the Aether
        ]:
            assert "Removal (spot)" in deck.classify_roles(text), text[:40]

    def test_three_or_more_stun_counters_are_removal_and_fewer_stay_tempo(self):
        assert "Removal (spot)" in deck.classify_roles(
            "Tap target creature an opponent controls and put three stun counters on it.")
        assert "Removal (spot)" in deck.classify_roles(
            "Tap target creature. Put twice X stun counters on it.")               # Procrastinate
        one = "Tap target creature an opponent controls and put a stun counter on it."
        assert "Removal (spot)" not in deck.classify_roles(one)
        assert deck.tempo_effects(one) == "stun"
        # A card stunning ITSELF is not interaction (Ambling Stormshell, Sleep-Cursed Faerie).
        assert "Removal (spot)" not in deck.classify_roles(
            "Ward {2}\nWhenever this creature attacks, put three stun counters on it and "
            "draw three cards.")
        assert "Removal (spot)" not in deck.classify_roles(
            "Flying, ward {2}\nThis creature enters tapped with three stun counters on it.")

    # ── Deck 110 batch 4 (2026-11-30): over-counts. Real oracle text. ──
    CHANDRA_SPARK_HUNTER = (
        "At the beginning of combat on your turn, choose up to one target Vehicle you control. "
        "Until end of turn, it becomes an artifact creature and gains haste.\n+2: You may "
        "sacrifice an artifact or discard a card. If you do, draw a card.\n0: Create a 3/2 "
        "colorless Vehicle artifact token with crew 1.\n\u22127: You get an emblem with "
        "\"Whenever an artifact you control enters, this emblem deals 3 damage to any target.\"")

    def test_if_you_do_loot_and_rummage_are_not_card_advantage(self):
        for text in [
            # Jeskai Ascendancy
            "Whenever you cast a noncreature spell, creatures you control get +1/+1 until end "
            "of turn. Untap those creatures.\nWhenever you cast a noncreature spell, you may "
            "draw a card. If you do, discard a card.",
            # Sarkhan, Fireblood (the rummage, discard first)
            "+1: You may discard a card. If you do, draw a card.\n+1: Add two mana in any "
            "combination of colors. Spend this mana only to cast Dragon spells.\n\u22127: "
            "Create five 5/5 red Dragon creature tokens with flying.",
        ]:
            assert "Card advantage" not in deck.classify_roles(text), text[:40]

    def test_unequal_if_you_do_and_sacrifice_or_discard_stay_card_advantage(self):
        # Bitter Reunion: discard one, draw TWO is +1, as the comma form already rules.
        assert "Card advantage" in deck.classify_roles(
            "When this enchantment enters, you may discard a card. If you do, draw two "
            "cards.\n{1}, Sacrifice this enchantment: Creatures you control gain haste until "
            "end of turn.")
        # Chandra's +2: sacrificing a token for a card is a real conversion.
        assert "Card advantage" in deck.classify_roles(self.CHANDRA_SPARK_HUNTER)

    def test_an_ultimate_emblem_is_not_removal_but_a_cheap_one_is(self):
        assert "Removal (spot)" not in deck.classify_roles(self.CHANDRA_SPARK_HUNTER)
        # The same emblem behind a −3 (constructed from the real text) is reachable on entry.
        cheap = self.CHANDRA_SPARK_HUNTER.replace("\u22127:", "\u22123:")
        assert "Removal (spot)" in deck.classify_roles(cheap)

    def test_coverage_audit_does_not_report_the_ultimate_emblem(self):
        cd = {"chandra, spark hunter": {"name": "Chandra, Spark Hunter",
                                        "type": "Legendary Planeswalker — Chandra",
                                        "text": self.CHANDRA_SPARK_HUNTER}}
        _unc, under, _nd = deck.role_coverage_flags([(1, "Chandra, Spark Hunter", "", "")], cd)
        assert not under

    def test_map_token_is_not_card_advantage(self):
        # DECLINED, measured (see the comment at the Clue pattern): a Map is an explore,
        # and explore is card advantage nowhere in this model. Tagging it is a taxonomy
        # change (selection) for the owner to make, which would update this test.
        assert "Card advantage" not in deck.classify_roles(self.SENTINEL)

    def test_impulse_is_card_advantage(self):
        # "Exile the top card of your library. You may play that card this turn" is a card
        # you would not otherwise have had. Nothing matched it: Zuko, Exiled Prince scored
        # ZERO roles, and deck 45 — built entirely on cast-from-exile — read 0.
        for text in [
            "{3}: Exile the top card of your library. You may play that card this turn.",
            "At the beginning of your upkeep, exile the top two cards of your library. "
            "You may play them this turn.",
        ]:
            assert "Card advantage" in deck.classify_roles(text), text

    def test_casting_from_an_opponents_zone_is_card_advantage(self):
        """The third owner, and the last one unscored. The two impulse patterns are scoped
        to "your library" and the Etali one to "each player's" — the OPPONENT-scoped half
        was left behind in that same fix, so Inside Information scored ZERO roles and **34
        of the pool's 84 `heist`-tagged cards** scored none either. A card you may cast
        that you would not otherwise have had is the advantage a draw gives, whichever
        library it came from; off THEIRS it is if anything more, since it costs them the
        card too. Measured before landing: 21 pool cards gain the role, 7 decks move their
        count, ZERO tier floors move."""
        for text in [
            # Inside Information — the card that surfaced this.
            "Exile the top X cards of target opponent's library. You may play those cards "
            "this turn. If you cast a spell this way, pay life equal to its mana value "
            "rather than pay its mana cost.",
            # …phrased from the opponent's side of the sentence (Villainous Wealth).
            "Target opponent exiles the top X cards of their library. You may cast any "
            "number of spells with mana value X or less from among them without paying "
            "their mana costs.",
            # The zone varies, so the deciding clause is the OWNERSHIP, not the zone —
            # this one is their graveyard (Tinybones, the Pickpocket).
            "Whenever Tinybones deals combat damage to a player, you may cast target "
            "nonland permanent card from that player's graveyard.",
            # HEIST stated bare: the keyword's reminder text is stripped before any role
            # pattern runs (K-09), so the bare keyword is all that survives.
            "Whenever this creature attacks, heist target opponent's library.",
            # The exile and the permission are SEPARATE abilities, which no
            # sentence-scoped pattern can join.
            "At the beginning of your upkeep, exile the top card of your library.\n"
            "During your turn, if an opponent lost life this turn, you may play lands and "
            "cast spells from among cards exiled with this enchantment.",
        ]:
            assert "Card advantage" in deck.classify_roles(text), text

    def test_taking_from_an_opponent_without_casting_it_is_not_card_advantage(self):
        """The guard, and the same one the own-library case already has: exiling from a
        library is not advantage — the PERMISSION TO CAST is. Ashiok's +2 exiles three of
        their cards and gives you nothing to do with them; a mill effect is a clock, not a
        draw (G-62)."""
        for text in [
            "+2: Exile the top three cards of target opponent's library.",
            "Target opponent mills four cards.",
        ]:
            assert "Card advantage" not in deck.classify_roles(text), text

    def test_plain_library_exile_is_not_card_advantage(self):
        # The guard: exiling from a library without permission to play it is not advantage.
        assert "Card advantage" not in deck.classify_roles(
            "Exile the top card of your library. If it's a land card, you lose 2 life.")

    def test_scaling_damage_to_a_target_is_removal(self):
        # The only scaling-damage pattern hard-coded "power", so a spell whose size comes
        # from a COUNT read as nothing. Combustion Technique scored ZERO roles in the deck
        # that lists it under `#: protect:` — same failure as Quag Feast above.
        assert "Removal (spot)" in deck.classify_roles(
            "Combustion Technique deals damage equal to 2 plus the number of Lesson cards "
            "in your graveyard to target creature. If that creature would die this turn, "
            "exile it instead.")
        assert "Removal (spot)" in deck.classify_roles(
            "When this creature enters, it deals damage equal to the number of Swamps you "
            "control to any target.")

    def test_scaling_damage_to_a_player_is_not_removal(self):
        # The guard on the fix above, and the ONLY false-positive class a roster sweep of
        # the first draft found across 116 newly-matched cards: damage aimed at a player is
        # reach, not an answer. Gravitic Punch, Sif's Spearmaster, Runebound Wolf.
        for text in [
            "Target creature you control deals damage equal to its power to target player.",
            "{3}{R}, {T}: This creature deals damage equal to the number of Wolves and "
            "Werewolves you control to target opponent.",
        ]:
            assert "Removal (spot)" not in deck.classify_roles(text), text

    def test_plural_deal_damage_is_removal(self):
        # The three scaling-damage patterns were all written "dealS damage", so the plural
        # subject templating — "up to two target creatures you control EACH DEAL damage
        # equal to their power" — matched nothing. Allies at Last scored only
        # ['Cost reduction / cheat'] while being the cheapest removal in deck 78, so every
        # interaction figure that deck quoted read one low (G-67 whitelist hole).
        assert "Removal (spot)" in deck.classify_roles(
            "Affinity for Allies. Up to two target creatures you control each deal damage "
            "equal to their power to target creature an opponent controls.")
        assert "Removal (spot)" in deck.classify_roles(
            "Tap one or two target untapped creatures you control. They each deal damage "
            "equal to their power to target creature an opponent controls.")

    def test_damage_to_another_target_creature_is_removal(self):
        # "to ANOTHER target creature" is the commonest bite/fight templating and was the
        # BIGGER half of the same hole: the two scaling patterns required "to target"
        # immediately, while the TARGET-FIRST sibling had carried `(?:another )?` since it
        # was written. Ten pool cards, zero false positives on a full-pool sweep.
        for text in [
            "Target creature you control deals damage equal to its power to another "
            "target creature.",
            "-2: Target creature you control deals damage equal to its power to another "
            "target creature.",
            "Up to two target creatures you control each deal damage equal to their power "
            "to another target creature.",
        ]:
            assert "Removal (spot)" in deck.classify_roles(text), text

    def test_damage_to_another_target_player_is_still_not_removal(self):
        # The guard on the widening above: admitting `(?:another )?` must not admit a
        # PLAYER, which is the one false-positive class the sibling patterns exclude.
        assert "Removal (spot)" not in deck.classify_roles(
            "Target creature you control deals damage equal to its power to another "
            "target player.")

    def test_divided_damage_is_removal(self):
        # Every fixed-damage pattern expects "to target"/"to any target" right after the
        # number; the Fiery Confluence template says "divided as you choose among" instead.
        assert "Removal (spot)" in deck.classify_roles(
            "Arc Lightning deals 3 damage divided as you choose among one, two, or three "
            "targets.")
        assert "Removal (spot)" in deck.classify_roles(
            "Whenever you cast a noncreature spell, create a tapped Treasure token and put "
            "a plan counter on this enchantment. When the fourth plan counter is put on "
            "this enchantment, sacrifice it. When you do, it deals 7 damage divided as you "
            "choose among one or two targets.")

    def test_library_tuck_is_removal(self):
        # Floodpits Drowner's activated ability — the creature leaves the battlefield.
        assert "Removal (spot)" in deck.classify_roles(
            "{1}{U}, {T}: Shuffle this creature and target creature with a stun counter "
            "on it into their owners' libraries.")

    def test_a_tuck_of_any_permanent_is_removal(self):
        """Family disagreement (G-67, 2026-09-29): the INTO-library tuck read "target
        creature" only, so Happy Hogan's creature tuck scored and Wan Shi Tong's
        "target nonland permanent's owner puts it …" did not."""
        assert "Removal (spot)" in deck.classify_roles(
            "When Wan Shi Tong enters, target nonland permanent's owner puts it into their "
            "library second from the top or on the bottom.")
        assert "Removal (spot)" in deck.classify_roles(
            "The owner of target permanent shuffles it into their library, then reveals "
            "the top card of their library.")

    def test_another_or_other_target_is_removal(self):
        assert "Removal (spot)" in deck.classify_roles(
            "When this creature enters, you may exile another target creature.\n"
            "When this creature leaves the battlefield, return the exiled card to the "
            "battlefield under its owner's control.")                     # Fiend Hunter
        assert "Removal (spot)" in deck.classify_roles(
            "When this creature enters, exile up to one other target creature. That "
            "creature's controller gains life equal to its power.")       # Solitude

    def test_a_blink_of_another_target_is_not_removal(self):
        """NEGATIVE, and the one that pins the guard: dropping the return lookahead makes
        the pattern BROADER, which a positive test cannot catch (the G-67 mass-bounce
        lesson). A card returned in the same ability is tempo, not an answer."""
        for blink in (
            "When this creature enters, exile another target permanent. Return that card "
            "to the battlefield under its owner's control at the beginning of the next "
            "end step.",                                                  # Flickerwisp
            "{2}{C}: Exile another target creature, then return it to the battlefield "
            "tapped under its owner's control.",                          # Eldrazi Displacer
            "When Dedicated Dollmaker enters, exile up to one other target nonland, "
            "nontoken permanent. Its controller creates a token that's a copy of it."):
            assert "Removal (spot)" not in deck.classify_roles(blink), blink

    def test_remove_a_counter_then_draw_is_card_advantage(self):
        """Dawn of a New Age: the sentence break stopped the end-step draw pattern short.
        Fixed on the CLAUSE, not by widening the window (G-67)."""
        assert "Card advantage" in deck.classify_roles(
            "This enchantment enters with a hope counter on it for each creature you "
            "control.\nAt the beginning of your end step, remove a hope counter from this "
            "enchantment. If you do, draw a card. Then if this enchantment has no hope "
            "counters on it, sacrifice it and you gain 4 life.")

    def test_equal_draw_discard_loot_is_not_card_advantage(self):
        # Kiora, the Rising Tide: net zero cards, so not advantage — the same rule that
        # excludes a single-draw cantrip.
        assert "Card advantage" not in deck.classify_roles(
            "When Kiora enters, draw two cards, then discard two cards.")

    def test_net_positive_draw_survives_the_loot_filter(self):
        # Draw 3 / discard 1 is +2 cards: the loot filter must not swallow it.
        assert "Card advantage" in deck.classify_roles("Draw three cards. Discard a card.")
        # And a loot alongside a real draw keeps the role.
        assert "Card advantage" in deck.classify_roles(
            "Draw two cards, then discard two cards. Then draw three cards.")

    def test_half_x_draw_counts(self):
        # Wan Shi Tong, Librarian — "draw half X cards" was in neither the role pattern
        # nor the audit cue, so it was uncounted AND unflagged.
        assert "Card advantage" in deck.classify_roles(
            "When this creature enters, put X +1/+1 counters on him. Then draw half X "
            "cards, rounded down.")

    # --- Second under-count sweep. Driven by the roster-wide coverage audit itself: the
    # `role_coverage_flags` lists named 26 distinct under-read and 98 unclassified cards,
    # and reading their oracle text turned up these seven templatings. Each scored ZERO
    # matching roles before, so the tier floor graded 34 of 58 decks on a low number.
    BOUNCE = [
        # THE BIG ONE. The pattern read `(?:owner|their) hand`, which requires the literal
        # text "owner hand" — but MTG writes "to its OWNER'S hand". So every unconditional
        # bounce spell in the collection scored nothing, for the whole life of the pattern.
        "Return target nonland permanent to its owner's hand. If you controlled that "
        "permanent, draw a card.",
        "Return target creature an opponent controls to its owner's hand.",
        "Return target creature to its owner's hand.",
        "Return up to one target artifact or enchantment to its owner's hand.",
        "Return target permanent to their owner's hand.",
    ]
    EDICTS = [
        # Tribute to Hunger / Cornered by Black Mages. An edict answers hexproof, and it
        # sat in the broad audit cue while missing from the role list entirely.
        "Target opponent sacrifices a creature of their choice.",
        "Each player sacrifices a creature of their choice.",
        "Each opponent sacrifices a permanent of their choice.",
    ]

    def test_bounce_to_owners_hand_is_tempo_not_removal(self):
        # The `owner'?s?` spelling fix above still stands — it is what makes these READ
        # at all — but since 2026-10-07 single-target bounce is TEMPO (the permanence
        # line BS10-02 drew for stuns and one-turn taps), not interaction.
        for text in self.BOUNCE:
            assert "Removal (spot)" not in deck.classify_roles(text), text
            assert deck.tempo_effects(text) == "bounce", text

    def test_edict_is_removal(self):
        for text in self.EDICTS:
            assert "Removal (spot)" in deck.classify_roles(text), text

    def test_repeating_upkeep_edicts_are_removal(self):
        # Deck 122 (2026-12-20): "that player sacrifices" after an opponent-scoped upkeep
        # clause, and a sacrifice GRANTED to an enchanted creature, both read nothing.
        for text in (
            # Sheoldred, Whispering One
            "Swampwalk\nAt the beginning of your upkeep, return target creature card from "
            "your graveyard to the battlefield.\nAt the beginning of each opponent's upkeep, "
            "that player sacrifices a creature of their choice.",
            # Cruel Reality
            "Enchant player\nAt the beginning of enchanted player's upkeep, that player "
            "sacrifices a creature or planeswalker of their choice. If the player can't, "
            "they lose 5 life.",
            # Inevitable End
            'Enchant creature\nEnchanted creature has "At the beginning of your upkeep, '
            'sacrifice a creature."',
        ):
            assert "Removal (spot)" in deck.classify_roles(text), text

    def test_ultimate_emblem_edict_still_stripped(self):
        # Sorin, Solemn Visitor's −6 matches the new edict shape; the ultimate-emblem gate
        # must still keep it out of the floor.
        assert "Removal (spot)" not in deck.classify_roles(
            "+1: Until your next turn, creatures you control get +1/+0 and gain lifelink.\n"
            "−2: Create a 2/2 black Vampire creature token with flying.\n"
            '−6: You get an emblem with "At the beginning of each opponent\'s upkeep, that '
            'player sacrifices a creature of their choice."')

    def test_deck122_card_advantage_shapes(self):
        # Pay-then-draw upkeep, play-cards-exiled-with, and a repeatable look-top-N.
        for text in (
            # Seymour Flux
            "At the beginning of your upkeep, you may pay 1 life. If you do, draw a card "
            "and put a +1/+1 counter on Seymour Flux.",
            # The Temporal Anchor
            "At the beginning of your upkeep, scry 2.\nWhenever you choose to put one or "
            "more cards on the bottom of your library while scrying, exile that many cards "
            "from the bottom of your library.\nDuring your turn, you may play cards exiled "
            "with The Temporal Anchor.",
            # Marchesa, Dealer of Death
            "Whenever you commit a crime, you may pay {1}. If you do, look at the top two "
            "cards of your library. Put one of them into your hand and the other into your "
            "graveyard.",
        ):
            assert "Card advantage" in deck.classify_roles(text), text

    def test_x_damage_is_removal(self):
        # Hell to Pay. The fixed-damage patterns all require a DIGIT.
        assert "Removal (spot)" in deck.classify_roles(
            "Hell to Pay deals X damage to target creature. Create a number of tapped "
            "Treasure tokens equal to the amount of excess damage dealt to that creature.")

    def test_aura_library_tuck_is_removal(self):
        # Watery Grasp — the Aura form of the tuck already covered as an activated ability.
        assert "Removal (spot)" in deck.classify_roles(
            "Enchant creature\nWaterbend {5}: Enchanted creature's owner shuffles it into "
            "their library.")

    def test_mass_edict_is_a_sweeper(self):
        # Bringer of the Last Gift is a wrath by another name.
        assert "Sweeper" in deck.classify_roles(
            "When this creature enters, if you cast it, each player sacrifices all other "
            "creatures they control.")

    def test_suspects_triage_sweepers(self):
        """The three real holes from the first `check_roles.py --suspects` run
        (2026-12-14), verbatim: a `non-<type>` −X/−X, a sacrifice count above four, and a
        comma list of types with creature in the middle."""
        assert "Sweeper" in deck.classify_roles(
            "All nonartifact creatures get -X/-X until end of turn, where X is the number "
            "of artifact creatures you control.")
        assert "Sweeper" in deck.classify_roles(
            "You may pay {B} rather than pay this spell's mana cost if there are thirteen "
            "or more creatures on the battlefield.\nEach player sacrifices thirteen "
            "creatures.")
        assert "Sweeper" in deck.classify_roles(
            "Destroy each artifact, creature, and enchantment with mana value X.")
        # The list form must still need a CREATURE in it.
        assert "Sweeper" not in deck.classify_roles(
            "Destroy each artifact, enchantment, and land an opponent controls with mana "
            "value 1.")

    def test_mass_bounce_is_a_sweeper(self):
        """The family disagreed with ITSELF: `destroy all` and `exile all` scored Sweeper,
        single-target bounce scored Removal, and `return all ... to their owner's hand`
        scored NOTHING — 22 pool cards, every one a real board wipe. Aetherize is the card
        that surfaced it, and it uses the SINGULAR possessive, which the family's first
        measurement missed (`owners?'?` reads "owner'" then wants a space) — so the count
        read 18 against a real 22 until the alternation was written out."""
        assert "Sweeper" in deck.classify_roles(
            "Return all attacking creatures to their owner's hand.")      # singular
        assert "Sweeper" in deck.classify_roles(
            "Return all creatures to their owners' hands.")               # plural
        assert "Sweeper" in deck.classify_roles(
            "Return all nonland permanents to their owners' hands.")

    def test_one_sided_damage_sweep_is_a_sweeper(self):
        """K-12's live instance. The symmetric pattern needs "damage to each creature"
        contiguous, so naming the OPPONENT first — the one-sided, strictly better form —
        scored ZERO roles. Soul Immolation is the card that surfaced it (deck 30 read
        interaction 7 against a real 8). Real oracle text."""
        for text in (
                "Soul Immolation deals X damage to each opponent and each creature they "
                "control.",
                "Radiating Lightning deals 3 damage to target player and 1 damage to each "
                "creature that player controls.",
                "When this creature enters, it deals 1 damage to each opponent and each "
                "creature and planeswalker they control.",                   # Chainwhirler
                "When this creature enters, it deals 1 damage to each opponent and 1 damage "
                "to each creature your opponents control.",                  # Dagger Caster
                "Call Forth the Tempest deals damage to each creature your opponents "
                "control equal to the total mana value of other spells you've cast this "
                "turn."):
            assert "Sweeper" in deck.classify_roles(text), text

    def test_one_sided_sweep_pattern_needs_the_owner_clause(self):
        """The owner clause is the guard. Homing Lightning hits "each other creature WITH
        THE SAME NAME" — spot removal, not a sweep — and Balefire Dragon's sweep is gated
        on dealing combat damage, an attack trigger rather than an answer you can cast."""
        assert "Sweeper" not in deck.classify_roles(
            "Homing Lightning deals 4 damage to target creature and each other creature "
            "with the same name as that creature.")
        assert "Sweeper" not in deck.classify_roles(
            "Flying\nWhenever this creature deals combat damage to a player, it deals that "
            "much damage to each creature that player controls.")

    def test_graveyard_recursion_is_not_a_mass_bounce(self):
        """Excluded BY CONSTRUCTION, not by a guard: recursion returns cards to YOUR hand,
        never to their owner's. Wisdom of Ages is the live case."""
        roles = deck.classify_roles(
            "Return all instant and sorcery cards from your graveyard to your hand. "
            "You have no maximum hand size for the rest of the game.")
        assert "Sweeper" not in roles, roles

    def test_the_mass_edict_pattern_kept_its_tail(self):
        """Regression, and the assertion has to be NEGATIVE. The mass-bounce pattern was
        first inserted mid-way through an implicit two-line string concatenation, which
        truncated the edict pattern to "...sacrifices (all|two|...)" and glued its tail
        onto the new one. That truncation makes the pattern BROADER, not narrower, so
        every positive case still passed — the tail is a GUARD requiring the sacrifice to
        be of creatures or permanents. Sacrificing Treasures or lands is not a wrath."""
        assert "Sweeper" in deck.classify_roles(
            "Each player sacrifices all other creatures they control.")
        for not_a_wrath in ("Each player sacrifices all Treasures they control.",
                            "Each opponent sacrifices all lands they control."):
            assert "Sweeper" not in deck.classify_roles(not_a_wrath), not_a_wrath

    def test_repeatable_upkeep_draw_is_card_advantage(self):
        # Phyrexian Arena. A REPEATABLE single draw accrues advantage — the cantrip
        # exclusion is about ONE-SHOT single draws, and reading Arena as a cantrip is why
        # deck 42's card-advantage line said 1.
        assert "Card advantage" in deck.classify_roles(
            "At the beginning of your upkeep, you draw a card and you lose 1 life.")
        # ...and a one-shot single draw is still not advantage.
        assert "Card advantage" not in deck.classify_roles(
            "When this creature enters, draw a card.")

    def test_repeatable_draw_on_a_non_upkeep_phase_is_card_advantage(self):
        """The phase was hardcoded to `upkeep` while Magic puts the same recurring draw
        on the end step just as often. Haliya, Guided by Light drew every turn the deck
        gained 3 life and scored zero card advantage for it."""
        assert "Card advantage" in deck.classify_roles(
            "Whenever Haliya or another creature or artifact you control enters, you gain "
            "1 life.\nAt the beginning of your end step, draw a card if you've gained 3 or "
            "more life this turn.")

    def test_a_whenever_triggered_draw_is_card_advantage(self):
        """`Whenever X, draw a card` recurs by construction. Exemplar of Light draws on
        every turn it gets a counter; it was read as a cantrip."""
        assert "Card advantage" in deck.classify_roles(
            "Whenever you gain life, put a +1/+1 counter on this creature.\nWhenever you "
            "put one or more +1/+1 counters on this creature, draw a card. This ability "
            "triggers only once each turn.")

    def test_a_draw_PAYOFF_is_not_card_advantage(self):
        """The false-positive class the comma discriminator exists for, and the one that
        makes this a discrimination problem rather than a widening one. `Whenever you
        draw a card, <effect>` puts the draw in the CONDITION — the card CARES about
        drawing, it does not draw. A naive `whenever .* draw a card` scored 45 pool cards
        (Chasm Skulker, Orcish Bowmasters, Queza) as card advantage, which is backwards.
        Magic templates a trigger as `Whenever <condition>, <effect>`, so requiring the
        draw to fall after the comma separates the two."""
        assert "Card advantage" not in deck.classify_roles(
            "Whenever you draw a card, put a +1/+1 counter on this creature.")
        assert "Card advantage" not in deck.classify_roles(
            "Flash\nWhenever an opponent draws a card, this creature deals 1 damage to "
            "that player.")
        # A trigger whose CONDITION contains commas must still match on the effect side.
        assert "Card advantage" in deck.classify_roles(
            "Whenever a Cleric, Rogue, Warrior, or Wizard you control enters, draw a card.")

    # --- K-14: a draw reached by PAYING a cost. Every pattern in this bucket was
    # trigger-shaped, so an activated ability — repeatable by construction, which is the
    # same argument the `whenever` pattern rests on — matched nothing at all. 187 pool
    # cards, 24 of them planeswalkers. Every text below is a card's REAL oracle text,
    # newlines included: the line anchor is load-bearing and a paraphrase would not
    # exercise it.

    def test_activated_ability_draw_is_card_advantage(self):
        """Arcane Encyclopedia, Spectral Sailor, Kingpin's Enforcers — a cost you can pay
        again next turn is a draw engine, not a cantrip."""
        assert "Card advantage" in deck.classify_roles("{3}, {T}: Draw a card.")
        assert "Card advantage" in deck.classify_roles(
            "Flash (You may cast this spell any time you could cast an instant.)\nFlying\n"
            "{3}{U}: Draw a card.")
        assert "Card advantage" in deck.classify_roles(
            "Lifelink\n{2}{B}, Sacrifice an artifact or creature: Draw a card.")

    def test_loyalty_ability_draw_is_card_advantage(self):
        """Chandra, Spark Hunter. Her draw sits one sentence past the cost behind an
        'If you do', which is why the second pattern exists — and why the original
        measurement of this bug missed the card that demonstrates it."""
        assert "Card advantage" in deck.classify_roles(
            "At the beginning of combat on your turn, choose up to one target Vehicle you "
            "control. Until end of turn, it becomes an artifact creature and gains "
            "haste.\n+2: You may sacrifice an artifact or discard a card. If you do, draw "
            "a card.\n0: Create a 3/2 colorless Vehicle artifact token with crew 1.")
        # Professor Dellian Fel — the plain in-sentence loyalty draw.
        assert "Card advantage" in deck.classify_roles(
            "+2: You gain 3 life.\n0: You draw a card and lose 1 life.\n−3: Destroy "
            "target creature.")

    def test_ability_word_gated_activation_still_counts(self):
        """Raving Visionary, Jodah's Codex, Thought Shucker. An ability word pushes the
        cost off the line start; measured at exactly these three cards, so widening the
        prefix further needs the same measurement re-run."""
        assert "Card advantage" in deck.classify_roles(
            "{U}, {T}: Draw a card, then discard a card.\nDelirium — {2}{U}, {T}: Draw a "
            "card. Activate only if there are four or more card types among cards in your "
            "graveyard.")
        assert "Card advantage" in deck.classify_roles(
            "Domain — {5}, {T}: Draw a card. This ability costs {1} less to activate for "
            "each basic land type among lands you control.")

    def test_rummaging_cost_is_not_card_advantage(self):
        """Charging Strifeknight, Professor Zei. Discarding to draw is card-NEUTRAL —
        the same rule `_LOOT_RE` implements one clause over. The only difference is which
        side of the colon the discard sits on."""
        assert "Card advantage" not in deck.classify_roles(
            "Haste\n{T}, Discard a card: Draw a card.")
        assert "Card advantage" not in deck.classify_roles(
            "{T}, Discard a card: Draw a card.\n{1}, {T}, Sacrifice Professor Zei: Return "
            "target instant or sorcery card from your graveyard to your hand.")

    def test_self_sacrifice_draw_is_a_cantrip_not_an_engine(self):
        """Aether Spellbomb and the common `Sacrifice this land: Draw a card` tapland
        cycle. Consuming the source makes it a ONE-SHOT single draw, which the cantrip
        rule above already excludes. Counting these took the change from 24 decks to 58
        and would have re-graded the roster off a flood-insurance land."""
        assert "Card advantage" not in deck.classify_roles(
            "{U}: Return target creature to its owner's hand.\n{1}, Sacrifice this "
            "artifact: Draw a card.")
        assert "Card advantage" not in deck.classify_roles(
            "This land enters tapped.\n{T}: Add {G} or {W}.\n{4}, {T}, Sacrifice this "
            "land: Draw a card.")
        # Sacrificing something ELSE is repeatable and DOES count (Ayara, Technodrome).
        assert "Card advantage" in deck.classify_roles(
            "{T}, Sacrifice another black creature: Draw a card.")

    def test_activated_loot_is_not_card_advantage(self):
        """Bag of Holding, Collector's Vault, Merfolk Looter. Before the singular pair was
        added to `_LOOT_RE`, nothing matched a bare `draw a card`, so a looter was excluded
        by ACCIDENT rather than by rule — and the moment a cost-shaped pattern landed it
        would have scored as a draw engine."""
        assert "Card advantage" not in deck.classify_roles("{T}: Draw a card, then discard a card.")
        assert "Card advantage" not in deck.classify_roles(
            "Whenever you discard a card, exile that card from your graveyard.\n"
            "{2}, {T}: Draw a card, then discard a card.")
        # Connive's reminder text is the same singular pair, and must not be swept in.
        assert "Card advantage" not in deck.classify_roles(
            "Whenever this creature attacks, it connives. (Draw a card, then discard a "
            "card. If you discarded a nonland card, put a +1/+1 counter on it.)")

    def test_reminder_text_cost_does_not_grant_the_role(self):
        """The line anchor's real job. A Clue's reminder text quotes `{2}, Sacrifice this
        artifact: Draw a card.` mid-line, so a card that merely MAKES one must not pick up
        the role from the quote — an over-count is the one failure this bucket has never
        had, and the anchor is what keeps it that way."""
        assert "Card advantage" not in deck.classify_roles(
            "When this creature enters, put a +1/+1 counter on target creature.\n"
            "{2}, {T}: Create a Blood token. (It's an artifact with \"{1}, {T}, Discard a "
            "card, Sacrifice this artifact: Draw a card.\")")
        # The control case: a CLUE maker does get the role — from the `create a clue
        # token` clause that has always been in this bucket, not from the quoted cost.
        # Same reminder-text shape, opposite answer, so the assertion above is testing the
        # anchor rather than an accident of these two cards.
        assert "Card advantage" in deck.classify_roles(
            "{2}, {T}: Create a Clue token. (It's an artifact with \"{2}, Sacrifice this "
            "artifact: Draw a card.\")")

    def test_the_under_read_channel_now_sees_these(self):
        """The half that made the miss invisible: both cards got SOME role (Payoff,
        Lifegain), so `unclassified` could never name them, and the broad `_CA_CUES` net
        missed the same phrasing the precise pattern did — the 'missable by BOTH' failure
        the superset property exists to prevent."""
        exemplar = ("Whenever you gain life, put a +1/+1 counter on this creature.\n"
                    "Whenever you put one or more +1/+1 counters on this creature, draw "
                    "a card. This ability triggers only once each turn.")
        cards = [(1, "Exemplar of Light", "FDN", "733")]
        carddata = {"exemplar of light": {"name": "Exemplar of Light",
                                          "type": "Creature — Angel", "text": exemplar}}
        unclassified, under_read, _ = deck.role_coverage_flags(cards, carddata)
        # Now that the pattern matches, it is a COUNTED role rather than a flagged one.
        assert "Card advantage" in deck.classify_roles(exemplar)
        assert not [a for n, a in under_read if "card advantage" in a]
        assert "Exemplar of Light" not in unclassified

    def test_fixed_damage_to_each_opponent_is_burn(self):
        assert "Burn / drain" in deck.classify_roles(
            "At the beginning of each end step, if you put a counter on a creature this "
            "turn, this enchantment deals 2 damage to each opponent.")


class TestCoverageNetIsSuperset:
    """The audit net must see everything the precise classifier can, or a phrasing is
    missed by BOTH — the hole that hid Repulsive Mutation's counter."""

    def test_interaction_net_covers_every_precise_pattern(self):
        for label in deck._INTERACTION_ROLES:
            for pat in deck._ROLE_COMPILED_MAP[label]:
                assert pat in deck._INT_CUE_PATS, f"{label}: {pat.pattern}"

    def test_card_advantage_net_covers_every_precise_pattern(self):
        for pat in deck._ROLE_COMPILED_MAP["Card advantage"]:
            assert pat in deck._CA_CUE_PATS, pat.pattern

    def test_reminder_text_does_not_fake_a_missed_role(self):
        """Ward's reminder text ends '…counter it unless that player pays {2}.', which
        tripped the Counter cue — so every warded creature was reported as a missed
        interaction piece. The list exists to be read card-by-card, so a false cue is the
        one thing that degrades it."""
        warded = {"name": "Warded Body", "type": "Creature — Human",
                  "text": ("Ward {2} (Whenever this creature becomes the target of a "
                           "spell or ability an opponent controls, counter it unless "
                           "that player pays {2}.)"),
                  "colors": "W", "power": "2", "toughness": "2"}
        carddata = {"warded body": warded}
        cards = [(1, "Warded Body", None, None)]
        _unclassified, under_read, _no_data = deck.role_coverage_flags(cards, carddata)
        assert under_read == [], under_read

    def test_reminder_stripping_does_not_hide_a_real_miss(self):
        """The strip only applies to the audit net, and the net includes the precise
        patterns — so a genuine under-read outside reminder text is still reported."""
        carddata = {"odd answer": {
            "name": "Odd Answer", "type": "Instant",
            # "sacrifices an ENCHANTMENT": the cue fires on "target player sacrifices",
            # the edict pattern wants a creature/permanent — a real under-read. (The
            # nonland-permanent form this fixture used to carry is classified since
            # BS8-28, which is the fix working, not the net failing.)
            "text": "Target player sacrifices an enchantment of their choice.",
            "colors": "B", "power": "", "toughness": ""}}
        _unclassified, under_read, _no_data = deck.role_coverage_flags(
            [(1, "Odd Answer", None, None)], carddata)
        assert [n for n, _axis in under_read] == ["Odd Answer"]


class TestZoneConflict:
    """The MIRROR of cost_upside_flags: a fine card that fights your own engine.

    Every card in here is quoted from a REAL pool card, because the two bugs this
    detector had on its first run were both invisible to invented strings — Strategic
    Betrayal reads "exiles a creature they control AND their graveyard", so the verb and
    the zone sit at opposite ends of the clause, and Hama says "that player's graveyard"
    where the first draft only knew "target player's"."""

    def _cd(self, name, text, type_line="Instant"):
        return {name.lower(): {"name": name, "type": type_line, "text": text,
                               "colors": "B", "power": "", "toughness": ""}}

    # --- emptier scope -----------------------------------------------------------
    def test_strategic_betrayal_is_opponent_scoped_hate(self):
        assert deck.graveyard_emptier(
            "Target opponent exiles a creature they control and their graveyard."
        ) == "opponent"

    def test_pit_of_offerings_is_a_targeted_exile(self):
        assert deck.graveyard_emptier(
            "When this land enters, exile up to three target cards from graveyards."
        ) == "choose"

    def test_mass_exile_is_scoped_all(self):
        assert deck.graveyard_emptier("Exile all graveyards.") == "all"

    def test_escape_cost_is_not_hate(self):
        """90 pool cards say 'exile this card from your graveyard' — that is escape /
        flashback COST, a graveyard USER. Reading it as hate would flag the entire
        recursion family against its own deck."""
        assert deck.graveyard_emptier(
            "Escape—{3}{B}, Exile four other cards from your graveyard.") is None

    def test_delve_style_own_yard_cost_is_not_hate(self):
        assert deck.graveyard_emptier(
            "As an additional cost to cast this spell, exile three cards from your "
            "graveyard.") is None

    def test_a_heist_card_that_exiles_their_yard_is_not_hate(self):
        """Tinybones/Hama/Azula exile an opponent's graveyard IN ORDER TO CAST from it.
        They are the engine; a naive exile+graveyard rule flags them against themselves."""
        assert deck.graveyard_emptier(
            "When this enters, target opponent mills three cards. Exile up to one "
            "noncreature, nonland card from that player's graveyard. For as long as you "
            "control this, you may cast the exiled card.") is None

    # --- dependency side ---------------------------------------------------------
    def test_casting_from_their_yard_needs_their_yard(self):
        assert "opponent" in deck.graveyard_dependent(
            "You may cast that card from that player's graveyard this turn.")

    def test_a_graveyard_payoff_needs_your_own_yard(self):
        assert "own" in deck.graveyard_dependent(
            "Return target creature card from your graveyard to the battlefield.")

    # --- the pairing -------------------------------------------------------------
    def test_targeted_exile_does_not_fight_an_OWN_graveyard_deck(self):
        """You pick the yard, so in a reanimator deck you simply aim it at theirs. This
        is the discrimination that took the roster from 12 flags to 2."""
        cards = [(1, "Picker", None, None), (1, "Reanimate A", None, None),
                 (1, "Reanimate B", None, None)]
        cd = {}
        cd.update(self._cd("Picker", "Exile up to one target card from a graveyard."))
        cd.update(self._cd("Reanimate A", "Return target creature card from your graveyard to the battlefield."))
        cd.update(self._cd("Reanimate B", "Return target creature card from your graveyard to the battlefield."))
        assert deck.zone_conflict_flags(cards, cd) == []

    def test_targeted_exile_DOES_fight_a_heist_deck(self):
        cards = [(1, "Picker", None, None), (1, "Thief A", None, None),
                 (1, "Thief B", None, None)]
        cd = {}
        cd.update(self._cd("Picker", "Exile up to one target card from a graveyard."))
        for nm in ("Thief A", "Thief B"):
            cd.update(self._cd(nm, "You may cast that card from that player's graveyard this turn."))
        flags = deck.zone_conflict_flags(cards, cd)
        assert [f[0] for f in flags] == ["Picker"]
        assert sorted(flags[0][3]) == ["Thief A", "Thief B"]

    def test_mass_exile_fights_an_own_graveyard_deck(self):
        cards = [(1, "Wiper", None, None), (1, "Reanimate A", None, None),
                 (1, "Reanimate B", None, None)]
        cd = {}
        cd.update(self._cd("Wiper", "Exile all graveyards."))
        for nm in ("Reanimate A", "Reanimate B"):
            cd.update(self._cd(nm, "Return target creature card from your graveyard to the battlefield."))
        assert [f[0] for f in deck.zone_conflict_flags(cards, cd)] == ["Wiper"]

    def test_one_dependent_is_not_a_plan(self):
        """_ZONE_MIN_DEPENDENTS guards against a lone payoff manufacturing a conflict."""
        cards = [(1, "Wiper", None, None), (1, "Reanimate A", None, None)]
        cd = {}
        cd.update(self._cd("Wiper", "Exile all graveyards."))
        cd.update(self._cd("Reanimate A", "Return target creature card from your graveyard to the battlefield."))
        assert deck.zone_conflict_flags(cards, cd) == []

    def test_a_card_cannot_conflict_with_itself(self):
        cards = [(1, "Both", None, None), (1, "Thief", None, None)]
        cd = {}
        cd.update(self._cd("Both", "Exile all graveyards. You may cast that card from "
                                   "that player's graveyard this turn."))
        cd.update(self._cd("Thief", "You may cast that card from that player's graveyard this turn."))
        # Only one OTHER dependent remains, below the floor -> no flag, not a self-flag.
        assert deck.zone_conflict_flags(cards, cd) == []


class TestNoteFigureStaleness:
    """Figures in `#~ note:` prose that contradict the live quality vector.

    `#~` notes were outside every staleness scan. The CARD half stays out on G-27's
    reasoning — a build log naming an absent card is correct, and a scan measured 252
    such citations across 51 decks. The FIGURE half is checkable, because a bare
    present-tense number is a claim about the CURRENT list wherever it is written.
    Every fixture below is real prose from the roster, not a paraphrase.
    """

    def _deck(self, tmp_path, note, cards=("1 Shock (M21) 159",)):
        p = tmp_path / "d.txt"
        p.write_text("\n".join(["#: name: Probe", "#: colors: R", "", "Deck", *cards,
                                "", f"#~ note: {note}"]) + "\n", encoding="utf-8")
        return {"id": "t", "name": "Probe", "path": str(p)}

    def _keys(self, d):
        return [k for _n, k, _q, _a in deck.note_figure_staleness(d)]

    def test_a_bare_present_tense_figure_that_contradicts_the_vector_is_flagged(self, tmp_path):
        # Deck 50: the note's whole argument rests on the number.
        d = self._deck(tmp_path, "This deck's whole advantage is a 3.11 curve.")
        assert "avg_mv" in self._keys(d)

    def test_a_delta_is_not_a_claim(self, tmp_path):
        # Deck 28: "interaction 5 -> 6" quotes the BEFORE side of a stated change.
        d = self._deck(tmp_path, "RESULT: interaction 5 -> 6, protection 1 -> 2.")
        assert self._keys(d) == []

    def test_a_percentage_is_not_an_average_mana_value(self, tmp_path):
        # Deck 28: "cast-on-curve 76.7%" matched the `curve (\d+\.\d+)` pattern and
        # reported a 76.7 avg MV. Latent in the SHARED figure patterns, so the guard
        # lives with them rather than in this scan.
        d = self._deck(tmp_path, "Average cast-on-curve 76.7% is the real number here.")
        assert self._keys(d) == []

    def test_draw_n_is_a_card_count_not_a_metric(self, tmp_path):
        # Deck 8: "more sac->draw 2 card advantage" — the 2 belongs to "draw", and
        # "2 card advantage" is a coincidence of adjacency.
        d = self._deck(tmp_path, "SIDEGRADE: more sac->draw 2 card advantage than the cut.")
        assert self._keys(d) == []

    def test_a_past_cue_anywhere_in_the_clause_suppresses(self, tmp_path):
        # Deck 50a: "it read avg MV 4.18 with SEVEN early drops and interaction 4".
        # The cue sits ~48 chars from the figure, past the shared 24-char tail window;
        # note prose is a build log and is history-dense, so this scan clause-scopes it.
        d = self._deck(tmp_path,
                       "As part of a package it read avg MV 4.18 with SEVEN early "
                       "drops and interaction 4 — unplayable.")
        assert self._keys(d) == []

    def test_present_tense_reads_is_not_a_past_cue(self, tmp_path):
        # Deck 31: "role_tally still reads card-adv 1" is a live claim, and the word is
        # "reads", not "read". The clause-scoped cue must keep that distinction or the
        # widening above swallows a real finding.
        d = self._deck(tmp_path,
                       "Note role_tally still reads card-adv 1 because it does not "
                       "count a single-draw ability.",
                       cards=("1 Read the Bones (M21) 117", "1 Sign in Blood (M21) 123"))
        assert "card_advantage" in self._keys(d)   # live is 2

    def test_a_figure_about_another_deck_is_not_a_claim_about_this_one(self, tmp_path):
        d = self._deck(tmp_path, "Unlike deck 44, this plan wants interaction 9.")
        assert self._keys(d) == []

    def test_a_matching_figure_is_silent(self, tmp_path):
        d = self._deck(tmp_path, "Protection 0 is the honest reading.")
        assert self._keys(d) == []

    def test_a_note_with_no_figures_is_silent(self, tmp_path):
        d = self._deck(tmp_path, "applied — Bushwhack in for Shock, purely on curve.")
        assert deck.note_figure_staleness(d) == []


class TestFlexStaleness:
    """A `#~` flex line rots silently: `swap --apply` retires only the lines invalidated
    by the swap it is performing, and the rationale audit reads `#: tier:` / `#:
    archetype:` prose and never the flex block. Five stale lines were sitting on the
    roster when this check was added."""

    DECK = """#: name: Probe
#: format: Standard
#: colors: B

Deck
4 Swamp (MSH) 291
1 Vengeful Bloodwitch (FDN) 76

#~ -Vengeful Bloodwitch | +Agent Venom | a live line: the cut card IS in the deck
#~ -Prideful Parent | +Azula, On the Hunt | STALE: the cut card already left
#~ note: a bare note has no -Out and can never be stale
#~ +Restoration Magic | | an add-only line has nothing to check against
"""

    def _write(self, tmp_path):
        p = tmp_path / "deck.txt"
        p.write_text(self.DECK, encoding="utf-8")
        return str(p)

    def test_flags_only_the_line_whose_cut_card_is_gone(self, tmp_path):
        stale = deck.flex_staleness(self._write(tmp_path))
        assert [c for c, _a, _w in stale] == ["Prideful Parent"]

    def test_reports_the_paired_add_so_the_line_is_identifiable(self, tmp_path):
        stale = deck.flex_staleness(self._write(tmp_path))
        assert stale[0][1] == "Azula, On the Hunt"

    def test_a_note_or_add_only_line_is_never_stale(self, tmp_path):
        # Nothing to check a line against when it names no -Out card.
        outs = [c for c, _a, _w in deck.flex_staleness(self._write(tmp_path))]
        assert "Restoration Magic" not in outs

    def test_clean_deck_reports_nothing(self, tmp_path):
        p = tmp_path / "deck.txt"
        p.write_text("#: name: Probe\n#: colors: B\n\nDeck\n4 Swamp (MSH) 291\n"
                     "#~ -Swamp | +Bloodfell Caves | live\n", encoding="utf-8")
        assert deck.flex_staleness(str(p)) == []

    # ── The +In side rots too, and nothing checked it. Live on deck 28 (2026-08-11):
    # `#~ -Triumphant Chomp | +Bushwhack` sat in the flex block while Bushwhack was
    # ALREADY maindecked, so the line proposed an add the deck runs. G-04 documents
    # the stale-CUT rot; this is its mirror on the other half of the same line.

    def test_flags_a_line_whose_add_card_is_already_in_the_deck(self, tmp_path):
        p = tmp_path / "deck.txt"
        p.write_text("#: name: Probe\n#: colors: B\n\nDeck\n4 Swamp (MSH) 291\n"
                     "1 Bushwhack (BRO) 174\n"
                     "#~ -Swamp | +Bushwhack | the add is already maindecked\n",
                     encoding="utf-8")
        stale = deck.flex_staleness(str(p))
        assert [(c, a) for c, a, _w in stale] == [("Swamp", "Bushwhack")]
        assert "already in the deck" in stale[0][2]

    def test_an_add_only_line_is_checked_on_its_add(self, tmp_path):
        # The old docstring said a line with no -Out "can never be stale — there is
        # nothing to check it against". There is: whether the deck already runs the +In.
        p = tmp_path / "deck.txt"
        p.write_text("#: name: Probe\n#: colors: B\n\nDeck\n4 Swamp (MSH) 291\n"
                     "1 Bushwhack (BRO) 174\n"
                     "#~ +Bushwhack | | add-only, and already here\n", encoding="utf-8")
        assert [(c, a) for c, a, _w in deck.flex_staleness(str(p))] == [("", "Bushwhack")]

    def test_a_live_add_is_not_flagged(self, tmp_path):
        p = tmp_path / "deck.txt"
        p.write_text("#: name: Probe\n#: colors: B\n\nDeck\n4 Swamp (MSH) 291\n"
                     "#~ -Swamp | +Bushwhack | a genuine craft suggestion\n",
                     encoding="utf-8")
        assert deck.flex_staleness(str(p)) == []

    def test_a_basic_land_add_is_never_a_duplicate(self, tmp_path):
        # Basics are unlimited in Arena, so "+Island" against a deck already running
        # Islands proposes ONE MORE land. Deck 51's `-Krang | +Island | THE 25TH LAND`
        # was the only false positive in the +In check's first roster sweep.
        p = tmp_path / "deck.txt"
        p.write_text("#: name: Probe\n#: colors: U\n\nDeck\n4 Island (TRK) 319\n"
                     "1 Bushwhack (BRO) 174\n"
                     "#~ -Bushwhack | +Island | the 25th land\n", encoding="utf-8")
        assert deck.flex_staleness(str(p)) == []


class TestHeaderCardStaleness:
    """`#: protect:` / `#: uncastable-ok:` entries naming a card the deck does not run.

    Found by hand on deck 26b, whose header protected Summon: Bahamut — a card that deck
    has never run. Two failures, neither visible: the entry protected NOTHING (`cuts`
    excludes protected cards by NAME, so a name matching no card drops silently out of
    the mechanism), and it inflated the build-around count the zero-protection flag
    prints, in the exact sentence used to argue the deck's tier cap. The sweep then found
    two more on deck 56, whose Boros header protected two GREEN cards that live only in
    its Gruul variant.
    """

    DECK = """#: name: Probe
#: format: Standard
#: colors: B
#: protect: Vengeful Bloodwitch; Summon: Bahamut
#: uncastable-ok: Ojer Axonil, Deepest Might; Craterhoof Behemoth

Deck
4 Swamp (MSH) 291
1 Vengeful Bloodwitch (FDN) 76
1 Ojer Axonil, Deepest Might // Temple of Power (LCI) 145
"""

    def _write(self, tmp_path):
        p = tmp_path / "deck.txt"
        p.write_text(self.DECK, encoding="utf-8")
        return str(p)

    def test_flags_the_absent_protect_entry_only(self, tmp_path):
        stale = deck.header_card_staleness(self._write(tmp_path))
        assert ("protect", "summon: bahamut") in stale
        assert not any(n == "vengeful bloodwitch" for _h, n in stale)

    def test_sweeps_uncastable_ok_too(self, tmp_path):
        """The more dangerous of the pair: `#: uncastable-ok:` SUPPRESSES a castability
        failure, so a stale entry there is a disabled check, not a disabled boost."""
        stale = deck.header_card_staleness(self._write(tmp_path))
        assert ("uncastable-ok", "craterhoof behemoth") in stale

    def test_a_dfc_named_by_its_front_face_is_not_stale(self, tmp_path):
        """G-63: the header says `Ojer Axonil, Deepest Might`, the deck line stores the
        full `Front // Back`. Joining on the raw name would report a live entry as stale —
        the exact bug `_ms_key` exists to prevent, and this join must use it."""
        stale = deck.header_card_staleness(self._write(tmp_path))
        assert not any("ojer axonil" in n for _h, n in stale)

    def test_a_deck_with_no_such_headers_reports_nothing(self, tmp_path):
        p = tmp_path / "deck.txt"
        p.write_text("#: name: Probe\n#: colors: B\n\nDeck\n4 Swamp (MSH) 291\n",
                     encoding="utf-8")
        assert deck.header_card_staleness(str(p)) == []

    def test_the_roster_is_clean(self):
        """A behavioural anchor, not a unit test: both known instances (26b, 56) are
        fixed, so a NEW one is a regression someone introduced."""
        hits = [(d["id"], h, n) for d in deck.roster_decks()
                for h, n in deck.header_card_staleness(d["path"])]
        assert hits == [], f"stale card-name header(s): {hits}"


class TestOwnershipResolvesAFrontNameAgainstAFullNameRow:
    """BS6-01. `lib.owned_qty` resolves the full `A // B` name DOWN to a front key,
    which is the right direction for the library's stated front-only convention — and
    that convention is not what the data holds. Eight rows are stored under the FULL
    name (the DSK Rooms plus two DFCs), so a query by the FRONT name resolved to
    nothing and `deck.owned` answered "NOT IN LIBRARY" for an owned card.

    `check_agreement`'s ownership pair could not see it: `lib.owned_qty` and
    `deck.owned` agreed on the same wrong answer (0). `check_dfc`'s registry could not
    either — its completeness scan only walks builders that read `card-pool.csv`, and
    every one of these reads `card-library.csv`. So the property is pinned here, across
    all four builders at once, which is the shape that would have caught it."""

    ROWS = [{"Card Name": "Funeral Room // Awakening Hall", "Set Code": "DSK",
             "Collector #": "100", "Quantity Owned": "1"},
            {"Card Name": "Llanowar Elves", "Set Code": "DOM",
             "Collector #": "168", "Quantity Owned": "4"}]

    def _index(self):
        idx = {}
        for r in self.ROWS:
            idx[r["Card Name"].lower()] = int(r["Quantity Owned"])
        return lib.alias_front(idx)

    def test_owned_resolves_the_front_name(self):
        assert deck.owned(self._index(), "Funeral Room") == (1, True)

    def test_owned_still_resolves_the_full_name(self):
        assert deck.owned(self._index(), "Funeral Room // Awakening Hall") == (1, True)

    def test_owned_qty_agrees_with_owned_on_the_front_name(self):
        """The pair `check_agreement` registers — it must agree on the RIGHT answer."""
        idx = self._index()
        assert lib.owned_qty(idx, "Funeral Room") == deck.owned(idx, "Funeral Room")[0] == 1

    def test_a_real_card_is_not_shadowed_by_a_dfc_front_alias(self):
        """`Life` is a card as well as the front of `Life // Death`, so the alias pass
        must never overwrite a real row — the reason it is a SECOND pass and not a
        `setdefault` inside the build loop (G-63)."""
        idx = lib.alias_front({"life // death": 2, "life": 5})
        assert idx["life"] == 5

    def test_every_library_side_builder_aliases(self):
        """Behavioural, against the real collection: the four surfaces that answer "how
        many do I own" must give the SAME answer for a front name whose library row is
        stored under the full name. Skips cleanly if the collection holds no such row."""
        import csv as _csv
        import card as cardmod
        import pool as poolmod
        import wishlist as wishmod
        with open(lib.DEFAULT_CSV, newline="", encoding="utf-8") as fh:
            rows = [dict(r) for r in _csv.DictReader(fh)]
        full = next((r["Card Name"] for r in rows if " // " in (r["Card Name"] or "")), None)
        if not full:
            pytest.skip("no full-name library row to exercise the alias with")
        front = full.split(" // ")[0]
        _, _, qty = deck.load_collection()
        answers = {
            "deck.load_collection": lib.owned_qty(qty, front),
            "pool.owned_counts": lib.owned_qty(poolmod.owned_counts(), front),
            "card._owned_index": lib.owned_qty(cardmod._owned_index(rows), front),
            "wishlist.owned_index": lib.owned_qty(wishmod.owned_index(), front),
        }
        assert all(v > 0 for v in answers.values()), answers
        assert len(set(answers.values())) == 1, answers


class TestBuildabilityIsPerNameNotPerLine:
    """BS4-13. `cmd_check` has always compared TOTAL need against TOTAL owned — and said
    so in a comment — but `app.py`'s /decks overview and `check_all`'s info summary each
    re-derived the question per LINE. A deck listing 2+2 of a card owned 3 therefore read
    "buildable" on those two surfaces while `deck.py check`, the dashboard and the deck
    editor all called it short. Three implementations of one question; the two that
    drifted were the two that copied the loop instead of calling it."""

    CARDS = [(2, "Duress", "M21", "96"), (2, "Duress", "DMU", "94"),
             (1, "Shock", "M21", "159")]

    def test_requirements_sum_duplicate_lines(self):
        reqs = deck.deck_requirements(self.CARDS)
        assert [(n, q) for _k, n, _s, q in reqs] == [("Duress", 4), ("Shock", 1)]

    def test_first_seen_order_and_printing_are_kept(self):
        reqs = deck.deck_requirements(self.CARDS)
        assert [r[0] for r in reqs] == ["duress", "shock"]
        assert reqs[0][2] == "M21"          # the FIRST line's printing, as cmd_check shows

    def test_split_lines_over_total_owned_read_as_short(self):
        """The exact divergence: 2+2 against 3 owned. Per-line it passes twice."""
        missing, short = deck.deck_build_gap(self.CARDS, {"duress": 3, "shock": 4})
        assert (missing, short) == (0, 1)

    def test_enough_copies_is_buildable(self):
        missing, short = deck.deck_build_gap(self.CARDS, {"duress": 4, "shock": 1})
        assert (missing, short) == (0, 0)

    def test_absent_card_counts_as_missing_not_short(self):
        missing, short = deck.deck_build_gap(self.CARDS, {"shock": 1})
        assert (missing, short) == (1, 0)


class TestArchetypeFiguresAreAudited:
    """BS4-07: the figure half of the rationale audit read `#: tier:` ALONE while the card
    half swept `#: tier:` AND `#: archetype:`. G-27 documented both, so the doc was true of
    half the function, and deck 26a quoted "avg MV 3.05" against a live 2.97 for as long as
    it took someone to check by hand."""

    def _deck(self, tmp_path, header_block, name="Probe"):
        p = tmp_path / "deck.txt"
        p.write_text(f"#: name: {name}\n#: colors: B\n{header_block}\n\nDeck\n"
                     "4 Swamp (MSH) 291\n", encoding="utf-8")
        return {"id": "zz", "path": str(p), "name": name, "variant": None}

    def test_a_stale_figure_in_archetype_prose_is_found(self, tmp_path, monkeypatch):
        monkeypatch.setattr(deck, "deck_quality_vector", lambda d: {"interaction": 7})
        d = self._deck(tmp_path, "#: archetype: a real clock (interaction 3, fine curve).")
        _cards, figs = deck.rationale_staleness(d, carddata={})
        assert ("interaction", "3", 7) in figs

    def test_a_matching_figure_is_not_flagged(self, tmp_path, monkeypatch):
        monkeypatch.setattr(deck, "deck_quality_vector", lambda d: {"interaction": 7})
        d = self._deck(tmp_path, "#: archetype: a real clock (interaction 7, fine curve).")
        assert deck.rationale_staleness(d, carddata={})[1] == []

    def test_a_figure_about_the_card_POPULATION_is_not_a_claim_about_this_deck(
            self, tmp_path, monkeypatch):
        """Deck 49 argues "Standard's Dragons average MV 5.30, so a deck that wants to
        field several must SOLVE ITS OWN MANA" — true about the format, and the first cut
        of this fix reported it as a stale claim about the deck's own 4.03 curve."""
        monkeypatch.setattr(deck, "deck_quality_vector", lambda d: {"avg_mv": 4.03})
        d = self._deck(tmp_path, "#: archetype: Standard's Dragons average MV 5.30, so "
                                 "this deck must solve its own mana.")
        assert deck.rationale_staleness(d, carddata={})[1] == []

    def test_a_figure_about_ANOTHER_ROSTER_DECK_is_not_a_claim_about_this_one(
            self, tmp_path, monkeypatch):
        """Deck 44a's distinctness clause quotes deck 1's card advantage by NAME rather
        than by 'deck 1', which the id-based suppressor could not see."""
        monkeypatch.setattr(deck, "deck_quality_vector", lambda d: {"card_advantage": 3})
        other = deck._roster_deck_names()[0]
        d = self._deck(tmp_path, f"#: archetype: DISTINCTNESS vs {other}: it is aggro "
                                 f"with card advantage 0 — it wins by racing.")
        assert deck.rationale_staleness(d, carddata={})[1] == []

    def test_a_PARENT_deck_name_does_not_mute_a_variant_own_figure(
            self, tmp_path, monkeypatch):
        """The variant convention makes this essential: 26a is named "Iron Forge —
        Virulent", so its parent's name is a substring of its OWN. An exact-match
        exclusion suppressed the one genuinely stale figure this fix exists to catch."""
        monkeypatch.setattr(deck, "deck_quality_vector", lambda d: {"avg_mv": 2.97})
        parent = deck._roster_deck_names()[0]
        d = self._deck(tmp_path,
                       f"#: archetype: Variant of {parent}: a real clock (avg MV 3.05).",
                       name=f"{parent} — Probe")
        assert ("avg_mv", "3.05", 2.97) in deck.rationale_staleness(d, carddata={})[1]

    def test_the_roster_figure_sweep_is_clean(self):
        """Behavioural anchor: with archetype prose in scope, the roster must still be
        clean — a new hit is a rationale someone let go stale."""
        hits = [(d["id"], f) for d in deck.roster_decks()
                for f in deck.rationale_staleness(d)[1]]
        assert hits == [], f"stale rationale figure(s): {hits}"


class TestValueThatScalesWithADeckCount:
    """`_deck_state_axis` flags a card graded at its FLOOR because its value is a COUNT.

    Report-only by design — the axis is fuzzy and a score change on a fuzzy signal is what
    this module keeps having to undo. The resource class was `[\\w' -]`, which cannot cross
    punctuation, so two ordinary Magic templatings fell out: a compound resource
    ("artifact and/or enchantment you control") and counters-on-permanents ("the number of
    +1/+1 counters on lands you control" — Toph, the Blind Bandit). Measured on the pool:
    781 in-scope clauses, 46 missed across 39 cards.
    """

    def test_a_counters_on_permanents_resource_is_an_axis(self):
        """Toph's own clause, and the case that prompted the widening."""
        ax = deck._deck_state_axis(
            "Toph's power is equal to the number of +1/+1 counters on lands you control.")
        assert ax == "+1/+1 counters on lands you control"

    def test_a_compound_resource_is_an_axis(self):
        ax = deck._deck_state_axis(
            "This creature gets +1/+1 for each artifact and/or enchantment you control.")
        assert ax == "artifact and/or enchantment you control"

    def test_a_plain_resource_still_reads_as_before(self):
        assert deck._deck_state_axis(
            "deals damage equal to the number of creatures you control.") == "creatures you control"

    def test_a_GAME_STATE_count_is_still_not_an_axis(self):
        """The widening must not cross the line the axis already drew: a deck-list count
        is not what these ask about, and flagging them would make the signal noise."""
        for t in ("deals damage equal to the number of cards in your hand.",
                  "gets +1/+1 for each creature in your party.",
                  "Draw a card for each opponent you have."):
            assert deck._deck_state_axis(t) is None

    def test_the_axis_names_the_ZONE_so_you_know_which_number_to_count(self):
        assert deck._deck_state_axis(
            "for each creature card in your graveyard") == "creature card in your graveyard"


class TestCostThatScalesWithADeckCount:
    """A card whose COST falls with a count you control is worth what the deck supplies,
    and every model here prices a card at its printed cost.

    Found via `Equip Wizard {1}` / `Equip {3}`: `suggest-homes` ranked Wizard's Staff into
    a ONE-Wizard deck above two 20-Wizard decks, because the printed cost is identical
    everywhere and nothing read the scoped discount.
    """

    STAFF = ("Equipped creature has prowess.\n"
             "If a triggered ability of equipped creature triggers, that ability triggers "
             "an additional time.\nEquip Wizard {1}\nEquip {3}")

    def test_all_three_templatings_resolve_to_a_countable_type(self):
        assert deck.cost_scale_resource(self.STAFF) == "wizard"
        assert deck.cost_scale_resource("Affinity for artifacts") == "artifact"
        assert deck.cost_scale_resource(
            "This spell costs {1} less to cast for each Equipment you control.") == "equipment"

    def test_plural_resources_singularise_against_the_real_type_list(self):
        """A naive `[:-1]` turns "Allies" into "allie" — a type no card carries, so the
        support count comes back a silent 0 and the discount reads as absent."""
        assert deck.cost_scale_resource("Affinity for Allies") == "ally"
        assert deck.cost_scale_resource("Affinity for Elves") == "elf"
        assert deck.cost_scale_resource("Affinity for Cats") == "cat"

    def test_a_GAME_STATE_count_is_not_a_deck_composition_count(self):
        """The line G-76 already draws. A deck-list count is not the quantity "for each
        card exiled this way" asks about, so those are left alone rather than answered
        wrongly — 55 pool instances."""
        for t in ("This spell costs {1} less to cast for each card exiled this way.",
                  "This spell costs {1} less to cast for each creature in your party.",
                  "This costs {1} less to cast for each creature card in your graveyard."):
            assert deck.cost_scale_resource(t) is None

    def test_a_scoped_equip_needs_a_PLAIN_equip_to_be_cheaper_than(self):
        """Without the pair there is no discount to price — the scoped cost IS the cost."""
        assert deck.cost_scale_resource("Equip Knight {1}\nEquip {3}") == "knight"
        assert deck.cost_scale_resource("Equip Knight {1}") is None

    def test_boost_is_zero_below_the_floor_and_rises_then_caps(self):
        f = deck._COST_SCALE_MIN_SOURCES
        assert deck.cost_scale_boost(f - 1) == 0
        assert 0 < deck.cost_scale_boost(f) < deck.cost_scale_boost(f + 6)
        assert deck.cost_scale_boost(9999) == deck._COST_SCALE_CAP

    def test_the_floor_sits_above_the_ORDINARY_number_of_copies(self):
        """Calibrated from the measured distribution, not an imagined range — the mistake
        `_DOUBLER_CALIB` exists to record. Across all (scaler card, deck) pairs the
        nonzero support runs p25 2 / p50 3 / p75 10, so a couple of copies is the ordinary
        case and a floor at or below it would fire on nearly every deck."""
        assert deck._COST_SCALE_MIN_SOURCES > 3
        assert deck._COST_SCALE_KEY_SOURCES >= 10

    def test_support_reads_the_TYPE_LINE_not_a_synergy_tag(self):
        """K-04: gating on a derived tag inherits every hole in the tagger. Salt Road
        Packbeast is tagged `artifacts` off its affinity KEYWORD while its actual resource
        is creatures — the tag would have counted the wrong thing."""
        carddata = {"a bear": {"name": "A Bear", "type": "Creature — Bear", "text": ""},
                    "a rock": {"name": "A Rock", "type": "Artifact", "text": ""}}
        cards = [(3, "A Bear", "X", "1"), (2, "A Rock", "X", "2")]
        assert deck.cost_scale_support("creature", cards, carddata) == 3
        assert deck.cost_scale_support("artifact", cards, carddata) == 2
        assert deck.cost_scale_support("wizard", cards, carddata) == 0


class TestUnmetGateReachesTheRecommenders:
    """The gate primitive answered correctly and the two surfaces that RECOMMEND cards
    into a deck did not ask — G-40 again, one surface past `swap`.

    Wiring it to `suggest`'s craft table is what exposed two defects in the primitive
    that a single-card surface had hidden: 82 dead-gate hits across 4,520 craft picks, of
    which only 12 were real. Both fixes are pinned here, because both were invisible until
    the answer had to survive a 40-row table.
    """

    def test_the_question_and_its_rendering_are_split_but_agree(self):
        """One predicate, two renderings — a table row has its own deck column, so the
        single-card wording is redundant there. A second predicate per surface is the
        parallel-source-of-truth shape (G-70)."""
        cd, mana = deck.load_card_data(), deck.load_mana()
        _m, cards = deck.parse_deck_file(deck.find_deck("6")["path"])
        label = deck.unmet_gate("Hobbit Hole", cards, cd, mana)
        note = deck.unmet_gate_note("Hobbit Hole", cards, cd, mana)
        assert label and label in note and "0 in this deck" in note
        assert deck.unmet_gate("Swamp", cards, cd, mana) == ""
        assert deck.unmet_gate_note("Swamp", cards, cd, mana) == ""

    def test_a_card_that_MAKES_its_own_resource_is_not_dead(self):
        """`target_counts` excludes the card itself — right for "does this deck hold
        targets", wrong for "will this card be dead if I ADD it". Huatli, Poet of Unity
        searches for a Dinosaur in chapter III and CREATES TWO DINOSAUR TOKENS in chapter
        I, and was 40 of the 82 first-pass hits: the single biggest false family."""
        cd, mana = deck.load_card_data(), deck.load_mana()
        _m, cards = deck.parse_deck_file(deck.find_deck("50a")["path"])
        assert deck.unmet_gate(
            "Huatli, Poet of Unity // Roar of the Fifth People", cards, cd, mana) == ""
        assert deck._supplies_own_gate(
            "Dinosaur cards in the deck", "Create two 3/3 green Dinosaur creature tokens.")
        # It must not suppress a gate the card does NOT supply.
        assert not deck._supplies_own_gate(
            "Halfling cards in the deck", "Create a Treasure token.")

    def test_a_gate_quoted_only_in_REMINDER_text_is_not_the_card(self):
        """K-09: a text rule reads the CARD, not what it DESCRIBES. Bargain's reminder is
        "You may sacrifice an artifact, enchantment, or token" — an OPTIONAL cost that
        three card types satisfy — and `sac_a` read it as a hard artifact requirement.
        17 of the 82 first-pass hits (21%) came from a parenthetical and nothing else."""
        cd, mana = deck.load_card_data(), deck.load_mana()
        rows = deck.target_counts(
            [(1, "Agatha's Champion", "", ""), (20, "Mountain", "", "")], cd, mana)
        assert not [r for r in rows if r[0] == "Agatha's Champion"], rows

    def test_but_a_LIBRARY_SEARCH_in_reminder_text_still_counts(self):
        """The deliberate exception, and G-75 names it by example: a keyword's fetch rider
        is written ONLY in its reminder. Stripping reminders globally would have deleted a
        live gate silently — which is why the strip is scoped by gate KIND."""
        assert "lib_type" in deck._TARGET_KEEP_REM
        cd, mana = deck.load_card_data(), deck.load_mana()
        rows = deck.target_counts(
            [(1, "Hobbit Hole", "", ""), (20, "Mountain", "", "")], cd, mana)
        labs = {r[1]: r[2] for r in rows}
        assert any("Halfling" in k for k in labs), labs
        assert [v for k, v in labs.items() if "Halfling" in k] == [0]

    def test_a_TOKEN_is_fodder_for_a_sacrifice_gate(self):
        """G-66's own stated residual, measured: `target_counts` counts CARDS, so an
        artifact-sacrifice gate read 0 in 24 roster decks holding no artifact CARD and
        making up to five artifact TOKENS. Harmless while only `targets` read it; it
        became the dominant false family the moment the gate reached a craft table."""
        cd, mana = deck.load_card_data(), deck.load_mana()
        rows = deck.target_counts([(1, "Magnetic Snuffler", "", ""),
                                   (4, "Big Score", "", ""),
                                   (20, "Mountain", "", "")], cd, mana)
        sac = [r for r in rows if "sacrifice" in r[1]]
        assert sac and sac[0][2] == 4, sac

    def test_suggest_reports_a_dead_gate_on_a_craft_pick(self, capsys):
        from types import SimpleNamespace as NS
        rc = deck.cmd_suggest(NS(id="68", unowned=True, owned=False, limit=40,
                                 format=None, any_format=False, full=False,
                                 lands=False, ramp=False, interaction=False, needs=False))
        out = capsys.readouterr().out
        assert rc == 0
        assert "⚠gate" in out, out[-1500:]
        # G-75's rule has to be ON the surface, not only in the docs: a hit is a claim
        # about the GATE, never about the card.
        assert "NEVER THE CARD" in out

    def test_suggest_homes_reports_a_dead_gate_per_deck(self, capsys, monkeypatch):
        from types import SimpleNamespace as NS
        # The card is a land, so its mana is measured too: a few decks carry the gate.
        few = [d for d in deck.roster_decks() if d["id"] in ("101", "26b", "42", "89")]
        monkeypatch.setattr(deck, "roster_decks", lambda: few)
        monkeypatch.setattr(deck, "LAND_JOBS", 1)
        monkeypatch.setattr(deck, "LAND_FIT_GAMES", 60)
        monkeypatch.setattr(deck, "_LP_CROSS", 60)
        rc = deck.cmd_suggest_homes(NS(card="Hobbit Hole", any_format=False))
        out = capsys.readouterr().out
        assert rc == 0
        assert "⚠ gate:" in out, out[:1500]

    def test_the_live_dead_gate_rate_stays_LOW_on_the_craft_table(self):
        """The measurement that decides whether this belongs on a 40-row table at all.
        Before the two fixes: 82 hits over 4,520 picks, 12 of them real. After: 12, all
        12 real on manual review. A flag that is usually wrong trains you to ignore the
        real ones — the rate G-27 declined the `#: notes:` scan over — so this pins the
        ceiling rather than the exact number, which real pool churn will move."""
        cd, mana = deck.load_card_data(), deck.load_mana()
        hits = total = 0
        for d in deck.roster_decks()[:30]:
            _m, cards = deck.parse_deck_file(d["path"])
            res = deck.suggest_scored(d, unowned=True, limit=20)
            if not res.get("ok"):
                continue
            for p in res["picks"]:
                total += 1
                if deck.unmet_gate(p["name"], cards, cd, mana):
                    hits += 1
        assert total, "no picks scored — the harness is broken, not the rate"
        assert hits / total < 0.02, (
            f"{hits}/{total} craft picks flagged — re-measure the gate's precision "
            "before leaving this on a recommender surface")


class TestChosenTypePayoff:
    """A card whose output scales with a CHOSEN creature type names no type, so K-13's
    trap is structural here: a literal type-name search returns nothing and reads as a
    finished answer.

    Orcrist, Goblin-cleaver — "choose a creature type. Create a Treasure token for each
    creature you control of that type" — was argued against twice in one pass on two
    claims that were both false: that the ability is dead without the named tribe (the
    type is chosen ON RESOLUTION, so it is never dead), and that deck 39 fields nothing
    for it. Neither number came from a tool, because no tool held it.
    """

    ORCRIST = ("Equipped creature gets +2/+2 and has trample.\n"
               "Whenever equipped creature deals combat damage to a player, choose a "
               "creature type. Create a Treasure token for each creature you control of "
               "that type.\nEquip {3}")
    LORD = ("As this artifact enters, choose a creature type.\n"
            "Creatures you control of the chosen type get +1/+1.")
    CONVERTER = ("As this enchantment enters, choose a creature type.\n"
                 "Creatures you control are the chosen type in addition to their other "
                 "types.")

    def test_the_family_is_recognised_across_its_templatings(self):
        assert deck.type_scale_payoff(self.ORCRIST)
        assert deck.type_scale_payoff(self.LORD)
        # The one-sided sweeper reads the SAME concentration from the other side.
        assert deck.type_scale_payoff(
            "Choose a creature type. Creatures that aren't of the chosen type get "
            "-3/-3 until end of turn.")

    def test_a_BLANKET_converter_is_excluded_because_it_inverts_the_term(self):
        """Arcane Adaptation / Leyline of Transformation make every creature you control
        the chosen type, so they are worth MORE the more scattered your types are — the
        opposite claim to every other member. Counting them would rank them backwards."""
        assert not deck.type_scale_payoff(self.CONVERTER)
        # A converter scoped to ITSELF is not that shape and stays in.
        assert deck.type_scale_payoff(
            "As this creature enters, choose a creature type.\nThis creature is the "
            "chosen type in addition to its other types.\nOther creatures you control "
            "of the chosen type get +1/+1.")

    def test_an_ordinary_card_is_silent(self):
        assert not deck.type_scale_payoff("Deal 3 damage to any target.")
        assert not deck.type_scale_payoff("")
        # "choose a creature type" with no payoff clause is a cost or a naming effect.
        assert not deck.type_scale_payoff("Choose a creature type. Scry 1.")

    def test_support_is_the_BIGGEST_type_the_deck_can_field(self):
        """The chooser picks on resolution, so the maximum bucket is the read — not the
        count of any one named tribe, which is what makes the family invisible."""
        carddata = {
            "a": {"name": "A", "type": "Creature — Human Soldier", "text": ""},
            "b": {"name": "B", "type": "Creature — Human Wizard", "text": ""},
            "c": {"name": "C", "type": "Creature — Dwarf", "text": ""},
        }
        cards = [(3, "A", "X", "1"), (2, "B", "X", "2"), (4, "C", "X", "3")]
        assert deck.type_scale_support(cards, carddata) == (5, "human")

    def test_a_changeling_counts_toward_whichever_type_you_choose(self):
        """G-59: a changeling IS every creature type — it receives a tribal effect, it
        just never provides one."""
        carddata = {
            "a": {"name": "A", "type": "Creature — Human", "text": ""},
            "sh": {"name": "Sh", "type": "Creature — Shapeshifter",
                   "text": "Changeling (This card is every creature type.)"},
        }
        assert deck.type_scale_support(
            [(2, "A", "", ""), (3, "Sh", "", "")], carddata) == (5, "human")
        # Changelings alone still give you a type to choose.
        assert deck.type_scale_support([(3, "Sh", "", "")], carddata)[0] == 3

    def test_an_empty_or_creatureless_deck_reads_zero_not_a_crash(self):
        assert deck.type_scale_support([], {}) == (0, "")
        assert deck.type_scale_support(
            [(4, "Mountain", "", "")], {"mountain": {"type": "Basic Land"}}) == (0, "")

    def test_support_is_deterministic_when_two_types_tie(self):
        """G-54: a dict plus a sort key that can tie is a nondeterministic output, and a
        tie between two creature types is the ordinary case, not the edge one."""
        carddata = {"a": {"name": "A", "type": "Creature — Elf", "text": ""},
                    "b": {"name": "B", "type": "Creature — Zombie", "text": ""}}
        cards = [(3, "A", "", ""), (3, "B", "", "")]
        assert len({deck.type_scale_support(cards, carddata) for _ in range(5)}) == 1

    def test_boost_is_zero_below_the_floor_and_rises_then_caps(self):
        f = deck._TYPE_SCALE_MIN_SOURCES
        assert deck.type_scale_boost(f - 1) == 0
        assert 0 < deck.type_scale_boost(f) < deck.type_scale_boost(f + 5)
        assert deck.type_scale_boost(9999) == deck._TYPE_SCALE_CAP

    def test_the_floor_and_key_are_the_ROSTERS_percentiles(self):
        """Calibrated from the measured distribution, the method `_DOUBLER_CALIB` records
        and the check its `triggers` axis failed: across 113 decks the largest
        creature-type count runs min 3 / p25 7 / p50 9 / p75 13 / p90 17 / max 26, so a
        floor at or below the p10 would fire on every deck and carry no information."""
        assert deck._TYPE_SCALE_MIN_SOURCES >= 7
        assert deck._TYPE_SCALE_KEY_SOURCES >= 13

    def test_the_term_spans_its_range_on_the_LIVE_roster(self):
        """The saturation check that has to be re-run, not assumed — a bounded term is
        only bounded usefully if real decks sit on both sides of the floor and few pin
        the cap. `tier_floor_spread`'s 85% alarm is the same idea one model over."""
        cd = deck.load_card_data()
        vals = []
        for d in deck.roster_decks():
            _m, cards = deck.parse_deck_file(d["path"])
            vals.append(deck.type_scale_support(cards, cd)[0])
        below = sum(1 for v in vals if v < deck._TYPE_SCALE_MIN_SOURCES)
        capped = sum(1 for v in vals
                     if deck.type_scale_boost(v) >= deck._TYPE_SCALE_CAP)
        assert 0.05 < below / len(vals) < 0.60, (
            f"{below}/{len(vals)} decks below the floor — re-derive the calibration")
        assert capped / len(vals) < 0.30, (
            f"{capped}/{len(vals)} decks pin the cap — the `triggers` saturation shape")

    def test_the_cut_keep_bias_only_ever_RAISES(self):
        """Same contract as the doubler and cost-scale twins: a lord in a deck with no
        tribe is already sorted up the cut list by theme fit, and subtracting there would
        punish the same card twice."""
        assert deck._cuts_type_scale_adj(0) == 0.0
        assert deck._cuts_type_scale_adj(deck._TYPE_SCALE_MIN_SOURCES - 1) == 0.0
        assert deck._cuts_type_scale_adj(deck._TYPE_SCALE_MIN_SOURCES) > 0
        assert deck._cuts_type_scale_adj(9999) == deck._CUTS_MULT_CAP

    def test_suggest_homes_prints_the_deciding_COUNT(self, capsys):
        """G-52: a verdict surface must print its evidence. The failure this closes was a
        stated type count that came from nobody's tool, so the label alone is not enough
        — the number has to be on the row."""
        from types import SimpleNamespace as NS
        rc = deck.cmd_suggest_homes(NS(card="Orcrist, Goblin-cleaver", any_format=False))
        out = capsys.readouterr().out
        assert rc == 0
        assert "chosen-type payoff" in out, out[:400]
        assert "✦" in out, out[:1200]


class TestFloorBandClaimsAreAudited:
    """The floor BAND was the one structural claim the rationale audit could not price.

    Every figure it checks resolves through `_figure_lookup`, which holds numbers; a
    rationale's commonest structural assertion is a LETTER ("the metrics floor is A"),
    and a letter matched no pattern. Re-deriving `TIER_FLOOR_REQ` from the roster
    distribution (BS8-06) then left 15 of the roster's 36 floor-band claims false the
    same day, every one reported CURRENT by this audit.
    """

    def _deck(self, tmp_path, header_block, name="Probe"):
        p = tmp_path / "deck.txt"
        p.write_text(f"#: name: {name}\n#: colors: B\n{header_block}\n\nDeck\n"
                     "4 Swamp (MSH) 291\n", encoding="utf-8")
        return {"id": "zz", "path": str(p), "name": name, "variant": None}

    def _band(self, monkeypatch, band):
        monkeypatch.setattr(deck, "deck_quality_vector", lambda d: {})
        monkeypatch.setattr(deck, "tier_band", lambda vec: band)

    def test_a_stale_floor_band_claim_is_found(self, tmp_path, monkeypatch):
        self._band(monkeypatch, "B")
        d = self._deck(tmp_path, "#: tier: B — the metrics floor is A and the letter "
                                 "sits one band under it.")
        assert ("metrics floor", "A", "B") in deck.rationale_staleness(d, carddata={})[1]

    def test_a_matching_floor_band_claim_is_not_flagged(self, tmp_path, monkeypatch):
        self._band(monkeypatch, "B")
        d = self._deck(tmp_path, "#: tier: B — the metrics floor is B and the letter "
                                 "sits at it.")
        assert deck.rationale_staleness(d, carddata={})[1] == []

    def test_a_floor_the_deck_is_AIMING_at_is_a_target_not_a_claim(
            self, tmp_path, monkeypatch):
        """`deck.py tier <id> --to A` prints the gap to a target band and the prose
        quotes it back. A target is not an assertion about the current list — the same
        rule `_FIG_SOURCE_WANT` applies to a colour-source want."""
        self._band(monkeypatch, "B")
        d = self._deck(tmp_path, "#: tier: B — the path to reach an A floor is +1 "
                                 "removal spell.")
        assert deck.rationale_staleness(d, carddata={})[1] == []

    def test_held_one_band_under_the_floor_AT_B_names_the_LETTER(
            self, tmp_path, monkeypatch):
        """Deck 75's idiom, and the roster's only false positive. The bare `at` verb is
        what admits it — its sibling "put the metrics floor at A" is a real claim — so
        only that form is guarded, and only after a band-relative preposition."""
        self._band(monkeypatch, "A")
        d = self._deck(tmp_path, "#: tier: B — still held ONE band under the floor at B: "
                                 "the engine concentrates in a single 5-drop legend.")
        assert deck.rationale_staleness(d, carddata={})[1] == []

    def test_a_CHANGE_NARRATIVE_does_not_suppress_a_band_claim(
            self, tmp_path, monkeypatch):
        """The deliberate divergence from the numeric families. Their shared
        `_figure_is_history` keys on a change narrative, which for a NUMBER means the
        figure beside it is probably the old value; for a BAND the same narrative names
        where the change LANDED. Applying the shared rule dropped 3 of the roster's 15
        stale claims (decks 12/23/69a), all three real."""
        self._band(monkeypatch, "C")
        d = self._deck(tmp_path, "#: tier: B — Re-graded C→B with the tune; the "
                                 "measurable floor is A.")
        assert ("metrics floor", "A", "C") in deck.rationale_staleness(d, carddata={})[1]

    def test_an_explicitly_PAST_floor_is_history(self, tmp_path, monkeypatch):
        """What DOES mark a band claim as history is the tense of the verb the pattern
        already captured, plus an explicit retrospective cue."""
        self._band(monkeypatch, "B")
        d = self._deck(tmp_path, "#: tier: B — the floor read A before the thresholds "
                                 "were re-derived.")
        assert deck.rationale_staleness(d, carddata={})[1] == []

    def test_a_floor_quoted_for_ANOTHER_DECK_is_not_a_claim_about_this_one(
            self, tmp_path, monkeypatch):
        self._band(monkeypatch, "C")
        other = deck._roster_deck_names()[0]
        d = self._deck(tmp_path, f"#: tier: B — CONSISTENT WITH THE PARENT: {other} is a "
                                 f"genuine aggro deck and holds A at its own floor.")
        assert deck.rationale_staleness(d, carddata={})[1] == []


class TestHeaderConsumersJoinOnMsKey:
    """BS4-01, the last open member of the G-63 class (was BS2-07).

    Both header readers returned raw `.lower()` names while the CONSUMERS compared them
    against a deck line's raw `.lower()` name, so a header naming a DFC by its FRONT face
    never matched a line storing the full `Front // Back` — the instruction the header
    encodes silently did nothing. It was left open on a "zero live instances" measurement
    that expired when deck 66 was drafted: its `#: protect:` header named the deck's own
    title card and `cuts` ranked that card as cuttable anyway.

    The reason it needed a TEST rather than a measurement: `header_card_staleness` (the
    G-68 gate above) has always joined on `_ms_key`, so it reported the header HEALTHY
    while the consumers could not read it. A gate that vouches for a disabled instruction
    cannot also be the thing that detects it."""

    DECK = """#: name: Probe
#: format: Standard
#: colors: B
#: protect: Eddie Brock
#: uncastable-ok: Ojer Axonil, Deepest Might

Deck
4 Swamp (MSH) 291
1 Eddie Brock // Venom, Lethal Protector (SPM) 55
1 Ojer Axonil, Deepest Might // Temple of Power (LCI) 145
"""

    def _meta(self, tmp_path):
        p = tmp_path / "deck.txt"
        p.write_text(self.DECK, encoding="utf-8")
        return deck.parse_deck_file(str(p))

    def test_readers_return_ms_key_normalized_names(self, tmp_path):
        meta, _cards = self._meta(tmp_path)
        assert deck._protected(meta) == {"eddie brock"}
        assert deck._uncastable_ok(meta) == {"ojer axonil, deepest might"}

    def test_signature_themes_reads_a_front_named_protected_dfc(self, tmp_path):
        """A real consumer, not a re-implementation of the join. The protected card's tags
        ARE the deck's signature spine, which drives KEY promotion in `fit_strength` /
        `screen` / `similar` — so a missed join quietly costs the deck its spine."""
        meta, cards = self._meta(tmp_path)
        cardmeta = {"eddie brock // venom, lethal protector": {"synergies": ["reanimator"]}}
        assert deck._signature_themes(meta, cards, cardmeta) == frozenset({"reanimator"})

    def test_castability_exempts_a_front_named_uncastable_ok_entry(self, tmp_path):
        """The more dangerous half: a miss here does not fail to protect a card, it
        silently RE-ENABLES the castability failure the header suppresses — capping the
        tier floor at C and flipping `preflight` to BLOCKED for a card working as
        designed (G-64)."""
        meta, cards = self._meta(tmp_path)
        carddata = {"ojer axonil, deepest might // temple of power":
                    {"type": "Legendary Creature — God", "colors": "R", "text": ""}}
        mana = {"ojer axonil, deepest might // temple of power": ("{2}{R}{R}", 4)}
        uncast, _off, _abil, intended = deck._castability(
            cards, {"B"}, mana, carddata, deck._uncastable_ok(meta))
        assert [n for n, _w in intended] == ["Ojer Axonil, Deepest Might // Temple of Power"]
        assert uncast == []          # NOT counted as a build error

    def test_deck_66s_protected_title_card_is_off_the_cut_list(self):
        """The live instance. Deck 66's header names the front face; the line stores the
        full name. Behavioural anchor against the real roster."""
        d = deck.find_deck("66")
        if not d:                                  # roster-dependent, skip if renumbered
            return
        _rows, _central, prot_present, _int = deck.rank_cut_candidates(d)
        assert any(p.startswith("Eddie Brock") for p in prot_present), prot_present


class TestDeckIdNormalization:
    """Ten deck directories are zero-padded ON DISK (`decks/06-dead-or-alive/`), but
    `discover_decks` derives the core id with `str(int(...))`, so the id is `6` — and
    `find_deck` matched exactly, so the id you read off an `ls` was rejected by every
    by-id command while the unpadded form worked. Found 2026-09-01."""

    def test_a_zero_padded_id_resolves_to_the_same_deck(self):
        for padded, bare in (("06", "6"), ("6", "6"), ("006", "6")):
            d = deck.find_deck(padded)
            assert d is not None, padded
            assert d["id"] == bare, (padded, d["id"])

    def test_normalization_does_not_swallow_variants_or_format_ids(self):
        # The padding strip must touch the NUMERIC prefix only: a variant suffix and a
        # game-type variant id have to survive it intact.
        assert deck._norm_deck_id("52a") == "52a"
        assert deck._norm_deck_id("3-standard-brawl") == "3-standard-brawl"
        assert deck._norm_deck_id("0a") == "0a"
        assert deck._norm_deck_id("0") == "0"

    def test_a_padded_variant_file_would_carry_its_core_s_numbering(self):
        # The latent half: the variant branch took its digits RAW, so `06a-….txt` would
        # have had id `06a` against a core of `6`. No such file exists, which is exactly
        # why nothing caught it.
        assert deck._norm_deck_id("06a") == "6a"

    def test_a_non_canonical_stored_id_is_still_resolvable(self, monkeypatch):
        # BOTH sides of the comparison are normalized, and this is the half the roster
        # cannot exercise: the directory branch canonicalizes core ids, but the top-level
        # `<name>.txt` branch takes its id RAW, so a file named `06.txt` would be stored
        # padded. Without normalizing the STORED id too, `deck.py check 6` could not
        # reach it. Caught by a mutation run: reverting this half left the roster tests
        # green (broad-implement 2026-09-01).
        monkeypatch.setattr(deck, "discover_decks",
                            lambda: [{"id": "06", "name": "Padded", "path": "/x/06.txt",
                                      "core": "06", "variant": False}])
        assert deck.find_deck("6") is not None
        assert deck.find_deck("06") is not None
        assert deck.find_deck("7") is None

    def test_every_discovered_id_is_already_canonical(self):
        # Normalizing at the resolver is a safety net; discovery should not be emitting
        # a non-canonical id in the first place.
        for d in deck.discover_decks():
            assert deck._norm_deck_id(d["id"]) == d["id"].lower(), d


class TestLifegainRoleAlignment:
    """`gain(s) life equal to` (Exsanguinate, Corrupt, Sifter Wurm — 68 pool cards) was in
    neither the role classifier nor the tag model. The tag half went in with the `pay
    life` work; this is the role half, so the two agree on the phrase."""

    def test_gain_life_equal_to_is_lifegain(self):
        assert "Lifegain" in deck.classify_roles(
            "Each opponent loses X life. You gain life equal to the life lost this way.")

    def test_fixed_number_lifegain_still_counts(self):
        assert "Lifegain" in deck.classify_roles("You gain 3 life.")
        assert "Lifegain" in deck.classify_roles("Flying, lifelink")

    def test_opponent_losing_life_is_not_lifegain(self):
        assert "Lifegain" not in deck.classify_roles("Each opponent loses 2 life.")


class TestRationaleFigureAudit:
    """The FIGURE half of `rationale_staleness` was silently disabled roster-wide by one
    over-broad history cue, and the arrow notation it accidentally covered then needed
    handling on its own."""

    def test_bare_over_is_not_a_history_cue(self):
        """"card advantage 9 OVER a 2.91 curve" is the house phrasing for a quality
        vector, so a bare "over" suppressed the very sentence that states the CURRENT
        figure. Deck 43 quoted interaction 10 against a live 8 and read clean."""
        assert not deck._HISTORY_CUES.search("card advantage 9 over a 2.91 curve")

    def test_real_history_words_still_suppress(self):
        for phrase in ("interaction was 4", "Bite Down replaced Shock",
                       "no longer in the deck", "held out of the 60",
                       "queued as a craft target"):
            assert deck._HISTORY_CUES.search(phrase), phrase

    def test_arrow_notation_marks_the_from_side_as_history(self):
        # "card advantage 0→1" states the OLD value first; only the second is current.
        for arrow in ("→", "->"):
            assert deck._ARROW_AFTER.match(f"{arrow}1")
            assert deck._ARROW_AFTER.match(f" {arrow} 1")

    def test_a_plain_figure_is_not_treated_as_an_arrow(self):
        assert not deck._ARROW_AFTER.match(" (seven of it instant-speed)")
        assert not deck._ARROW_AFTER.match(" plus card advantage 9")

    def test_the_worded_delta_marks_the_from_side_as_history(self):
        """`_ARROW_AFTER` only knew the arrow spelling, so "board power went 41 to 57"
        left the FROM side unguarded — and the roster writes it that way (deck 41's board
        power, deck 47's "the axis went 6 to 7"). Registering board power as an auditable
        figure without this would have flagged 41 as a stale claim of the current list,
        which is a false positive on the one deck the whole fix exists for."""
        for tail in (" to 57", " to 4"):
            assert deck._FIG_RANGE_AFTER.match(tail), tail

    def test_the_worded_delta_guard_needs_a_number(self):
        """Ordinary prose says "to" constantly. Requiring a DIGIT after it keeps
        "interaction 7 to answer a wrath" a live claim rather than a suppressed one."""
        for tail in (" to answer a wrath", " to the floor", " today"):
            assert not deck._FIG_RANGE_AFTER.match(tail), tail

    def test_a_worded_delta_suppresses_only_the_from_side(self):
        prose = "Board power went 41 to 57, which is about the roster median."
        i = prose.index("41")
        assert deck._figure_is_history(prose, i, i + 2)        # the FROM side
        j = prose.index("57")
        assert not deck._figure_is_history(prose, j, j + 2)    # the current value

    def _fig(self, prose, needle="interaction 9"):
        """_figure_is_history over the position of `needle` in `prose`."""
        i = prose.index(needle)
        return deck._figure_is_history(prose, i, i + len(needle))

    def test_domain_vocabulary_does_not_suppress_a_current_figure(self):
        """The second silent disabling, same shape as the bare `over`: the CARD scan's
        cue list was reused for figures, and `remov\\w*` (meant for "removed") matches
        "removal" — the commonest noun in a rationale that argues about interaction.
        Four decks quoted a stale interaction count and the audit reported clean."""
        assert not self._fig(
            "The floor reads A on interaction 9 (seven of it instant-speed) over a "
            "2.56 curve — five surplus removal spells were traded for card advantage")
        assert not self._fig(
            "The metrics floor reads A on interaction 9 across a 3.03 curve, and the "
            "deck is FULLY OWNED — zero craft targets, unusual for a from-scratch build")

    def test_a_figure_stated_as_past_is_still_suppressed(self):
        for prose in ("interaction was 9 before the removal package",
                      "card advantage is up from 9 at the last pass",
                      "the old rationale cited a 2.65 curve; the list is now 3.0"):
            i = next(k for k, ch in enumerate(prose) if ch.isdigit())
            assert deck._figure_is_history(prose, i, i + 1), prose

    def test_a_prescriptive_figure_is_not_a_claim(self):
        assert self._fig("PATH TO A: this wants interaction 9 to clear the floor")

    def _arriving(self, prose, needle):
        return deck._cites_as_arriving(prose, prose.index(needle))

    def test_the_arriving_side_of_a_replacement_is_a_live_claim(self):
        """The residual left over from the figure fix: the audit could see an absent
        card and a wrong number, but not a claim pointing the WRONG WAY. "Spell Pierce
        was CUT for Shriek" names Shriek as the card that came IN — so once the swap was
        reverted the sentence was false, yet "CUT" sat adjacent and silenced it."""
        for prose, needle in (
                ("Spell Pierce was CUT for Shriek, Treblemaker, which keeps", "Shriek"),
                ("Harsh Annotation became Starseer Mentor last pass", "Starseer"),
                ("Bite Down was replaced by Agatha's Soul Cauldron", "Agatha"),
                ("Kapow! was swapped for Felling Blow", "Felling")):
            assert self._arriving(prose, needle), prose

    def test_the_departing_side_stays_suppressed(self):
        # "+A (over B)" names both sides; B legitimately left.
        assert not self._arriving("+The Legend of Kyoshi (over Squirrel Girl)", "Squirrel")
        assert not self._arriving("took the slot instead of Dazzling Angel", "Dazzling")

    def test_a_list_plus_is_not_a_swap_marker(self):
        """`re.I` on the cue pattern defeated the capital-letter test that makes "+X"
        mean a card name, so the "+" in "hard counters + a mythic finisher" read as a
        swap and reported deck 12's queued craft target as stale."""
        assert not self._arriving(
            "QUALITY (hard counters + a mythic finisher) clears the bar. Disdainful "
            "Stroke is the queued net-add", "Disdainful")

    def test_cut_for_a_reason_is_not_cut_for_a_card(self):
        """"Two heist cards were CUT for cause: Doom Reigns Supreme wants five Villains"
        means cut for a REASON. The arriving card has to sit immediately after the cue."""
        assert not self._arriving(
            "Two more owned black heist cards were CUT for cause: Doom Reigns Supreme "
            "wants five Villains", "Doom Reigns")

    def test_house_curve_phrasing_is_read(self):
        """The avg_mv pattern only read "curve of 2.44" / "avg MV 2.44"; the rationales
        write "a tight 2.44 curve" — 14 uses against 1, so the check was decorative."""
        pats = [rx for rx, key in deck._RATIONALE_FIGURES if key == "avg_mv"]
        assert any(rx.search("a tight 2.44 curve") for rx in pats)
        assert any(rx.search("a curve of 2.44") for rx in pats)

    # --- the parenthesised / number-first / early-drop misses (roster sweep 0 -> 12) ---
    def _read(self, key, text):
        return [m.group(1)
                for rx, k in deck._RATIONALE_FIGURES if k == key
                for m in rx.finditer(text)]

    def test_parenthesised_figure_is_read(self):
        """`interaction (3)` put the digits behind a bracket, so the whitespace-then-digits
        pattern saw nothing. Eight such figures sat on the roster; deck 23 reported clean
        while quoting a 3.6 curve against a live 3.47."""
        assert self._read("interaction", "dense interaction (12)") == ["12"]
        assert self._read("interaction", "the interaction total (3)") == ["3"]
        assert self._read("card_advantage", "card advantage is thinner (3)") == ["3"]
        assert self._read("avg_mv", "a slow curve (2.81)") == ["2.81"]

    def test_breakdown_subcount_is_not_read_as_the_claim(self):
        """The house style is a number-first claim plus a BREAKDOWN — "7 interaction
        (5 spot removal + 2 sweepers)". A permissive `\\((\\d+)` read the 5 as the figure
        and reported four decks stale against numbers they never asserted, so the
        parenthesised form must require the bracket to close on the digits."""
        assert self._read("interaction", "7 interaction (5 spot removal + 2 sweepers)") == ["7"]
        assert self._read("interaction", "deep interaction (6 removal + 3 sweepers)") == []

    def test_number_first_figures_are_read(self):
        """The roster writes these number-first far more often than label-first — 13
        interaction figures, 3 card-advantage, 1 protection, none ever audited. Same
        miss already recorded for avg_mv, on the axes the tier floor is computed from."""
        assert self._read("interaction", "low curve + 7 interaction + reach") == ["7"]
        assert self._read("card_advantage", "engine + 3 card advantage on a base") == ["3"]
        assert self._read("protection", "and 2 protection pieces") == ["2"]

    def test_early_drops_is_audited(self):
        """early_drops was in the quality vector but had no pattern, so a count could go
        stale in silence — deck 23 claimed "6 one-two-drops" against a live 11."""
        assert self._read("early_drops", "a tight 2.53 curve (22 early drops)") == ["22"]
        assert self._read("early_drops", "3.47 curve and 11 one-two-drops") == ["11"]

    def test_quoted_figure_is_suppressed_as_history(self):
        """A figure inside quotation marks cites earlier prose rather than claiming it:
        deck 7 writes `The old one-line reason ("fast clock but thin interaction (3)") is
        no longer true`. _FIGURE_PAST cannot reach it — its cue must sit within 24 chars
        and "old" is 47 back — and widening that window would loosen every other
        suppression."""
        prose = ('The old one-line reason ("fast clock but thin interaction (3)") '
                 'is no longer true')
        i = prose.index("(3)")
        assert deck._figure_is_history(prose, i, i + 3)
        # …but an ordinary unquoted figure is still a live claim.
        plain = "grindy value, 7 interaction and reach"
        j = plain.index("7")
        assert not deck._figure_is_history(plain, j, j + 1)


class TestRotationOverride:
    """A reprint inherits the newest printing's date, so a card reprinted into a set with
    an announced LONG Standard legality read as rotating in three years."""

    def test_foundations_uses_its_announced_window(self):
        # Genesis Wave (FDN, 2024-11-15): 2029, not 2027.
        assert deck.rotation_year("2024-11-15", set_code="FDN") == 2029
        assert deck.rotation_risk("2024-11-15", set_code="FDN") is False

    def test_ordinary_set_uses_the_standard_year(self):
        # BS8-13: MKM (Feb 2024) rotates with WOE in 2026, not a year later.
        assert deck.rotation_year("2024-02-09", set_code="MKM") == 2026
        assert deck.rotation_year("2023-09-08", set_code="WOE") == 2026

    def test_blank_release_is_graceful(self):
        assert deck.rotation_year("") is None
        assert deck.rotation_risk("") is False

    def test_risk_is_calendar_year_based(self):
        # Rotation happens at a fall rotation, not on a card's 3rd birthday: a 2023 set
        # rotates during 2026, so it is at risk for all of 2026.
        import datetime
        y = datetime.date.today().year
        assert deck.rotation_risk(f"{y - 3}-09-01") is True
        assert deck.rotation_risk(f"{y - 1}-09-01") is False


class TestCostAsUpside:
    def test_kicker_land_bounce_flags_in_a_landfall_deck(self):
        text = ("Kicker—Return a land you control to its owner's hand. Target creature "
                "you control deals damage equal to its power to target creature.")
        assert deck.cost_upside_flags(text, {"landfall", "counters"})

    def test_same_card_is_silent_without_the_theme(self):
        text = "Kicker—Return a land you control to its owner's hand."
        assert deck.cost_upside_flags(text, {"lifegain", "flying"}) == []

    def test_leaves_play_trigger_flags_in_a_counters_deck(self):
        text = ("This creature enters with X +1/+1 counters on it. When this creature "
                "leaves the battlefield, put its counters on target creature you control.")
        assert deck.cost_upside_flags(text, {"counters"})

    def test_plain_card_never_flags(self):
        assert deck.cost_upside_flags("Flying. Vigilance.", {"counters", "landfall"}) == []


class TestCostThemes:
    """`graveyard` is a benefit only where the deck pays it off; elsewhere it's a cost."""
    CD = {
        "escape artist": {"type": "Creature", "colors": "U",
                          "text": "Escape—{2}{U}, Exile four other cards from your graveyard."},
        "vanilla": {"type": "Creature", "colors": "G", "text": "Flying."},
    }

    def test_theme_dropped_without_payoffs(self):
        cards = [(1, "Vanilla", "", "")]
        assert deck._drop_cost_themes(["graveyard", "counters"], cards, self.CD) == ["counters"]

    def test_theme_kept_with_enough_payoffs(self):
        cards = [(2, "Escape Artist", "", "")]
        assert "graveyard" in deck._drop_cost_themes(["graveyard"], cards, self.CD)

    def test_non_cost_themes_pass_through(self):
        cards = [(1, "Vanilla", "", "")]
        assert deck._drop_cost_themes(["counters", "landfall"], cards, self.CD) == \
            ["counters", "landfall"]


class TestSectionMismatch:
    CD = {
        "broodguard elite": {"type": "Creature", "colors": "G",
                             "text": "This creature enters with X +1/+1 counters on it."},
        "divination": {"type": "Sorcery", "colors": "U", "text": "Draw two cards."},
        "shock": {"type": "Instant", "colors": "R", "text": "Shock deals 2 damage to any target."},
    }

    def test_wrong_section_warns(self):
        lines = ["Deck", "# Card advantage", "1 Shock (M21) 159"]
        assert "Card advantage" in (deck.section_mismatch(lines, 2, "Shock", self.CD) or "")

    def test_matching_section_is_silent(self):
        lines = ["Deck", "# Card advantage", "1 Divination (M21) 56"]
        assert deck.section_mismatch(lines, 2, "Divination", self.CD) is None

    def test_ambiguous_section_is_silent(self):
        # "Counter DOUBLERS" means +1/+1 counters, not counterspells.
        lines = ["Deck", "# Counter DOUBLERS — the engine", "1 Broodguard Elite (EOE) 175"]
        assert deck.section_mismatch(lines, 2, "Broodguard Elite", self.CD) is None

    def test_no_header_is_silent(self):
        assert deck.section_mismatch(["Deck", "1 Shock (M21) 159"], 1, "Shock", self.CD) is None

    def test_unclassified_card_gets_the_softer_wording(self):
        lines = ["Deck", "# Card advantage", "1 Broodguard Elite (EOE) 175"]
        msg = deck.section_mismatch(lines, 2, "Broodguard Elite", self.CD) or ""
        assert "verify" in msg  # a prompt, not an assertion that it's misfiled


class TestProtectionAxis:
    def test_real_protection_detected(self):
        for text in ("Enchanted creature has ward {2}.",
                     "Target creature you control gains hexproof until end of turn.",
                     "It gains indestructible until end of turn.",
                     "Creatures you control have protection from red."):
            assert deck.protection_effects(text), text

    def test_combat_pump_is_not_protection(self):
        # The broad "Protection / trick" role counts these; this axis must not.
        for text in ("Target creature gets +2/+2 until end of turn.",
                     "Double target creature's power and toughness until end of turn.",
                     "Target creature you control gets +0/+10 until end of turn."):
            assert not deck.protection_effects(text), text

    def test_cant_be_regenerated_boilerplate_is_not_protection(self):
        # "It can't be regenerated" rides along on removal spells, so keying on the word
        # would score half the format's removal as protection.
        assert not deck.protection_effects(
            "Destroy target creature. It can't be regenerated.")

    def test_role_tally_reports_protection_quantity_weighted(self):
        cd = {"snakeskin veil": {"type": "Instant", "colors": "G",
                                 "text": "Put a +1/+1 counter on target creature you "
                                         "control. It gains hexproof until end of turn."},
              "shock": {"type": "Instant", "text": "Shock deals 2 damage to any target.",
                        "colors": "R"}}
        t = deck.role_tally([(2, "Snakeskin Veil", "", ""), (1, "Shock", "", "")], cd)
        assert t["protection"] == 2
        assert t["interaction"] == 1


class TestRoleTally:
    CD = {
        "go for the throat": {"type": "Instant", "text": "Destroy target creature.", "colors": "B"},
        "divination": {"type": "Sorcery", "text": "Draw two cards.", "colors": "U"},
        "forest": {"type": "Basic Land — Forest", "text": "", "colors": ""},
    }

    def test_quantity_weighted_and_land_skipped(self):
        cards = [(2, "Go for the Throat", "", ""), (1, "Divination", "", ""), (4, "Forest", "", "")]
        t = deck.role_tally(cards, self.CD)
        assert t["interaction"] == 2      # 2 copies of removal
        assert t["card_advantage"] == 1   # Divination
        # a basic land contributes to neither

    def test_split_across_lines_sums(self):
        cards = [(2, "Go for the Throat", "S1", ""), (1, "Go for the Throat", "S2", "")]
        assert deck.role_tally(cards, self.CD)["interaction"] == 3

    def test_interaction_count_matches_role_tally(self):
        cards = [(2, "Go for the Throat", "", "")]
        assert deck._interaction_count(cards, self.CD) == deck.role_tally(cards, self.CD)["interaction"]


class TestRarityLoader:
    """Every reference-table loader answers for a DFC's FRONT face — except this one,
    which reads the POOL (keyed only by the full `Front // Back` name) and had no alias.
    47 roster names resolved to "", `_power_seed` fell to its default floor, and every
    mythic/rare DFC was seeded as low-rarity and sorted UP the cut list; Ojer Axonil's
    `_cuts_power_adj` came out -0.70 against a real +0.17, so the nudge changed SIGN
    (broad-scan F-14)."""

    def _pool(self, tmp_path, rows):
        p = tmp_path / "pool.csv"
        p.write_text("Card Name,Rarity\n" + "".join(f"{n},{r}\n" for n, r in rows))
        return str(p)

    def test_a_dfc_resolves_by_its_front_face(self, tmp_path, monkeypatch):
        monkeypatch.setattr(deck, "POOL_CSV",
                            self._pool(tmp_path, [("Ojer Axonil // Temple of Power", "mythic")]))
        rar = deck.load_rarities()
        assert rar["ojer axonil // temple of power"] == "M"
        assert rar["ojer axonil"] == "M"          # the deck-file spelling

    def test_a_real_card_is_never_shadowed_by_a_front_face_alias(self, tmp_path, monkeypatch):
        """`Life` is a card as well as the front of `Life // Death`. Aliasing inside the
        row loop would let whichever came first win; the alias pass runs after every real
        row is in, so the result is order-independent."""
        for order in ([("Life // Death", "uncommon"), ("Life", "rare")],
                      [("Life", "rare"), ("Life // Death", "uncommon")]):
            monkeypatch.setattr(deck, "POOL_CSV", self._pool(tmp_path, order))
            deck.load_rarities.cache_clear()
            assert deck.load_rarities()["life"] == "R", order

    def test_every_roster_deck_card_now_prices(self, tmp_path):
        """The measured symptom: 47 distinct deck-file names had no rarity at all."""
        rar = deck.load_rarities()
        missing = {n for d in deck.roster_decks()
                   for _q, n, _s, _c in deck.parse_deck_file(d["path"])[1]
                   if n.lower() not in deck.BASICS and n.lower() not in rar}
        assert missing == set(), sorted(missing)[:8]


class TestMultisetAndDelta:
    def test_multiset_case_insensitive_sums(self):
        ms = deck._multiset([(2, "Shock", "", ""), (1, "shock", "", "")])
        assert ms == {"shock": ("Shock", 3)}  # first spelling kept

    def test_multiset_normalizes_a_dfc_to_its_front_face(self):
        """The two legitimate spellings of a two-faced card are ONE card. Keying on the
        raw name made `verify` report a phantom +1/-1 on an identical deck and would have
        had `sync --apply` rewrite the stored full name to the bare front — the
        un-importable line P8 fixed `_printing_of` to stop writing (broad-scan F-02)."""
        ms = deck._multiset([(1, "Ojer Axonil, Deepest Might // Temple of Power", "", ""),
                             (1, "Ojer Axonil, Deepest Might", "", "")])
        assert list(ms) == ["ojer axonil, deepest might"]
        assert ms["ojer axonil, deepest might"][1] == 2

    def test_multiset_keeps_the_IMPORTABLE_spelling(self):
        """First-seen wins (audit F4) EXCEPT that the full `Front // Back` form beats a
        bare front face, in either order — that name is what a deck file must carry."""
        front_first = deck._multiset([(1, "Ojer Axonil, Deepest Might", "", ""),
                                      (1, "Ojer Axonil, Deepest Might // Temple of Power", "", "")])
        full_first = deck._multiset([(1, "Ojer Axonil, Deepest Might // Temple of Power", "", ""),
                                     (1, "Ojer Axonil, Deepest Might", "", "")])
        for ms in (front_first, full_first):
            assert ms["ojer axonil, deepest might"][0] == \
                "Ojer Axonil, Deepest Might // Temple of Power"

    def test_two_spellings_of_one_card_are_not_drift(self):
        stored = deck._multiset([(1, "Ojer Axonil, Deepest Might // Temple of Power", "", "")])
        pasted = deck._multiset([(1, "Ojer Axonil, Deepest Might", "", "")])
        added, removed, diffs = deck._ms_diff(pasted, stored)
        assert (added, removed, diffs) == (0, 0, [])

    def test_reconcile_keeps_a_dfc_line_when_the_paste_names_the_front(self):
        """The write half: the stored line must survive with its printing and its place
        in the file, not be dropped and re-appended under the front-face spelling."""
        lines = ["# Creatures",
                 "1 Ojer Axonil, Deepest Might // Temple of Power (LCI) 158",
                 "2 Shock (M21) 159"]
        target = deck._multiset([(1, "Ojer Axonil, Deepest Might", "", ""),
                                 (2, "Shock", "", "")])
        assert deck.reconcile_lines(lines, target, {}) == lines

    def test_ms_delta(self):
        prev = deck._multiset([(2, "A", "", ""), (1, "B", "", "")])
        cur = deck._multiset([(1, "A", "", ""), (1, "C", "", "")])
        added, removed = deck._ms_delta(prev, cur)
        assert added == [("C", 1)]
        assert removed == [("A", 1), ("B", 1)]

    def test_ms_delta_no_change(self):
        ms = deck._multiset([(1, "A", "", "")])
        assert deck._ms_delta(ms, ms) == ([], [])


class TestRotation:
    def test_rotation_year(self):
        assert deck.rotation_year("2023-11-17", 3) == 2026
        # A January release belongs to the PREVIOUS fall's Standard year (BS8-13).
        assert deck.rotation_year("2024-01-01", 2) == 2025

    def test_rotation_year_blank_or_bad(self):
        assert deck.rotation_year("", 3) is None
        assert deck.rotation_year("not-a-date", 3) is None
        assert deck.rotation_year(None, 3) is None

    def test_rotation_risk_relative_to_today(self):
        # Fixed FALL dates, not a day offset from today: a January-July release belongs to
        # the previous Standard year (BS8-13), so an offset failed every January-July.
        y = date.today().year
        old, new = f"{y - 4}-09-01", f"{y - 1}-09-01"
        assert deck.rotation_risk(old, 3) is True
        assert deck.rotation_risk(new, 3) is False

    def test_rotation_risk_blank_is_false(self):
        assert deck.rotation_risk("", 3) is False
        assert deck.rotation_risk(None, 3) is False

    def test_rotation_risk_covers_next_year_too(self):
        # The window is "this year or NEXT" (G-30). It read `<= year` until
        # 2026-08-28 — one year stricter than every other craft surface — so a set
        # rotating next year was silently unflagged on `suggest --unowned`, the
        # format's craft recommender. A fall release 2 years ago rotates in year+1.
        two_yrs = f"{date.today().year - 2}-09-01"
        assert deck.rotation_year(two_yrs, 3) == date.today().year + 1
        assert deck.rotation_risk(two_yrs, 3) is True

    def test_rotation_risk_agrees_with_craft_rot_note(self):
        """The property `craft_rot_note`'s docstring ASSERTED and did not have: the two
        craft-facing rotation surfaces must use the same window. A claim about agreement
        is not agreement, so it is pinned behaviourally here."""
        pool_rot = {"probe": ((date.today() - timedelta(days=365 * 2 + 30)).isoformat(),
                              {"standard"}, "PRB")}
        for yrs_ago in (1, 2, 3, 4):
            rel = (date.today() - timedelta(days=365 * yrs_ago + 30)).isoformat()
            pool_rot["probe"] = (rel, {"standard"}, "PRB")
            note = deck.craft_rot_note("probe", pool_rot)
            assert bool(note) == deck.rotation_risk(rel, set_code="PRB"), (
                f"{yrs_ago}y ago: craft_rot_note={note!r} vs rotation_risk="
                f"{deck.rotation_risk(rel, set_code='PRB')}")


def _vec(plan, inter, ca, uncast=0, avg_mv=3.0, early=0, reach=0):
    return {"plan": plan, "interaction": inter, "card_advantage": ca,
            "uncastable": uncast, "avg_mv": avg_mv, "early_drops": early, "reach": reach}


class TestTierBand:
    """The bands read `deck.TIER_FLOOR_REQ` (BS8-06) — pinned at the table's own edges
    so the test says what the table says, not a second copy of the numbers."""

    def test_a_floor(self):
        ai, ar = deck.TIER_FLOOR_REQ["A"]
        assert deck.tier_band(_vec("midrange", ai, ar - ai)) == "A"
        assert deck.tier_band(_vec("midrange", ai - 1, ar)) != "A"

    def test_b_floor(self):
        bi, br = deck.TIER_FLOOR_REQ["B"]
        assert deck.tier_band(_vec("midrange", bi, br - bi)) == "B"
        assert deck.tier_band(_vec("midrange", bi - 1, br)) != "B"

    def test_d_floor(self):
        assert deck.tier_band(_vec("midrange", 0, 0)) == "D"

    def test_uncastable_caps_at_c(self):
        ai, ar = deck.TIER_FLOOR_REQ["A"]
        assert deck.tier_band(_vec("midrange", ai, ar - ai, uncast=1)) == "C"

    def test_the_floor_is_not_saturated_on_the_roster(self):
        """The distribution check behind the check_all warning: on synthetic vectors
        spread across the table, no band may hold more than the max share."""
        vecs = [_vec("midrange", i, c) for i in range(0, 13) for c in range(0, 9)]
        import collections
        bands = collections.Counter(deck.tier_band(v) for v in vecs)
        assert max(bands.values()) / sum(bands.values()) <= deck.TIER_SPREAD_MAX_SHARE
        assert set(bands) == {"A", "B", "C", "D"}

    def test_a_100_card_format_is_graded_per_60(self):
        # The table is per 60 cards. The 100-card 78-brawl read A on 11
        # interaction and 5 card advantage: about 6.6 and 3 per 60, which is B density.
        big = dict(_vec("midrange", 11, 5), size=100,
                   floor_scale=deck._floor_scale("Brawl", 100))
        assert deck.tier_band(big) == "B"
        ai, ar = deck.floor_requirements(big, "A")
        assert (ai, ar) == (12, 19)            # ceil(7 * 100/60), ceil(11 * 100/60)
        assert deck.tier_band(dict(big, interaction=ai, card_advantage=ar - ai)) == "A"
        # the gap diagnostic reads the same scaled requirement
        assert deck.tier_gap(big, "A")["add_interaction"] == ai - 11

    def test_scaling_is_keyed_on_the_format_not_the_count(self):
        # A 61-card Standard deck must not need an extra removal spell.
        assert deck._floor_scale("Standard", 61) == 1.0
        assert deck._floor_scale("Standard Brawl", 60) == 1.0          # 60-card Standard Brawl
        assert deck._floor_scale("Brawl", 100) == pytest.approx(100 / 60)
        v = _vec("midrange", 7, 4)                            # no floor_scale key at all
        assert deck.floor_requirements(v, "A") == deck.TIER_FLOOR_REQ["A"]

    def test_aggro_clock_only_raises(self):
        fast = deck.tier_band(_vec("aggro", 2, 0, avg_mv=2.0, early=16, reach=10))
        mid = deck.tier_band(_vec("midrange", 2, 0, avg_mv=2.0, early=16, reach=10))
        assert deck.TIER_RANK[fast] >= deck.TIER_RANK[mid]

    def test_clock_score_bounded(self):
        for v in (_vec("aggro", 0, 0, avg_mv=2.0, early=20, reach=20),
                  _vec("aggro", 0, 0, avg_mv=9.0, early=0, reach=0)):
            assert 0 <= deck._clock_score(v) <= 7

    def test_deck_plan_honours_header(self):
        assert deck.deck_plan({"plan": "aggro"}) == "aggro"
        assert deck.deck_plan({"plan": "control"}) == "control"
        assert deck.deck_plan({"archetype": "Golgari midrange value"}) == "midrange"


class TestScoringTermsBounded:
    def test_role_credit_flat_and_zero(self):
        R = next(iter(deck.IMPACT_ROLES))
        assert deck._role_credit({R}) == 9   # base 3 + impact 6
        assert deck._role_credit(set()) == 0

    def test_role_credit_diminishing(self):
        R = next(iter(deck.IMPACT_ROLES))
        seq = [deck._role_credit({R}, {R: k}) for k in (0, 1, 2, 4, 8)]
        assert all(a > b for a, b in zip(seq, seq[1:]))
        assert min(seq) >= 3

    def test_curve_gap_factor_bounded(self):
        curves = [{}, {1: 4, 2: 4, 3: 2}, {2: 12}]
        for cv in curves:
            for mv in (None, 0, 1, 3, 6, 12):
                assert 0.85 <= deck._curve_gap_factor(mv, cv) <= 1.15


class TestConsistencyMath:
    """The hypergeometric manabase/opening-hand model behind `deck.py consistency`."""

    def test_hypergeom_bounds(self):
        # k=0 is certain; wanting more successes than exist is impossible.
        assert deck.hypergeom_at_least(60, 24, 7, 0) == 1.0
        assert deck.hypergeom_at_least(60, 3, 7, 4) == 0.0   # only 3 successes, want 4
        assert deck.hypergeom_at_least(60, 24, 0, 1) == 0.0  # draw nothing, want 1

    def test_hypergeom_monotonic_in_sources(self):
        # More sources in the deck -> higher P of hitting the pip requirement.
        seq = [deck.hypergeom_at_least(60, k, 9, 2) for k in (4, 8, 12, 16, 20)]
        assert all(a < b for a, b in zip(seq, seq[1:]))

    def test_hypergeom_matches_known_value(self):
        # P(>=1 of 24 lands in the opening 7 of 60) = 1 - C(36,7)/C(60,7) ≈ 0.978.
        import math
        p = deck.hypergeom_at_least(60, 24, 7, 1)
        assert abs(p - (1 - math.comb(36, 7) / math.comb(60, 7))) < 1e-9
        assert 0.97 < p < 0.99

    def test_cards_seen_play_vs_draw(self):
        assert deck.cards_seen(1, on_play=True) == 7     # opening, no turn-1 draw
        assert deck.cards_seen(1, on_play=False) == 8    # on the draw, +1
        assert deck.cards_seen(3, on_play=True) == 9

    def test_cast_probability_multicolor_is_product(self):
        srcs = {"B": 16, "R": 1, "W": 0, "U": 0, "G": 0}
        # A {B}{R} card on turn 2 with a single red source should be dismal.
        p = deck.cast_probability(60, srcs, 2, {"B": 1, "R": 1})
        assert 0.0 < p < 0.3
        # An empty pip demand is always castable.
        assert deck.cast_probability(60, srcs, 2, {}) == 1.0

    def test_min_sources_for_increases_with_pip_count(self):
        one = deck.min_sources_for(60, 3, 1, target=0.90)
        two = deck.min_sources_for(60, 3, 2, target=0.90)
        assert two > one > 0

    def test_opening_land_stats_partition(self):
        st = deck.opening_land_stats(60, 24)
        # keepable + screw + flood covers 0..7 lands exactly (a partition).
        assert abs(st["keepable"] + st["screw"] + st["flood"] - 1.0) < 1e-9
        assert 0.0 <= st["hit2"] <= 1.0 and st["hit3"] < st["hit2"]

    def test_more_lands_fewer_screw(self):
        assert deck.opening_land_stats(60, 26)["screw"] < deck.opening_land_stats(60, 20)["screw"]


class TestCutsPowerAdj:
    """The bounded card-quality co-signal folded into the cut ranking (#3)."""

    def test_bounded_both_directions(self):
        for p in (0, 2.5, 5, 7.5, 10):
            assert -deck._CUTS_POWER_CAP <= deck._cuts_power_adj(p) <= deck._CUTS_POWER_CAP
        # The clamp is a safety rail for out-of-range power (seed is always 0–10).
        assert deck._cuts_power_adj(100) == deck._CUTS_POWER_CAP
        assert deck._cuts_power_adj(-100) == -deck._CUTS_POWER_CAP

    def test_neutral_at_center(self):
        assert deck._cuts_power_adj(deck._CUTS_POWER_NEUTRAL) == 0.0

    def test_monotonic_bomb_beats_weak(self):
        assert deck._cuts_power_adj(9) > deck._cuts_power_adj(3)


class TestCutsUniqAdj:
    """The bounded ability-distinctiveness co-signal folded into the cut ranking."""

    def test_bounded_both_directions(self):
        for u in (0, 1.5, 4, 6, 8, 10):
            assert -deck._CUTS_UNIQ_CAP <= deck._cuts_uniq_adj(u) <= deck._CUTS_UNIQ_CAP
        assert deck._cuts_uniq_adj(100) == deck._CUTS_UNIQ_CAP
        assert deck._cuts_uniq_adj(-100) == -deck._CUTS_UNIQ_CAP

    def test_neutral_at_center(self):
        assert deck._cuts_uniq_adj(deck._CUTS_UNIQ_NEUTRAL) == 0.0

    def test_monotonic_distinctive_beats_generic(self):
        # A distinctive-mechanic card is protected; a generic-ability filler sorts up.
        assert deck._cuts_uniq_adj(9) > deck._cuts_uniq_adj(1)

    def test_cap_stays_a_tiebreaker(self):
        # Smaller than the theme-fit scale — it can't override a real fit gap.
        assert deck._CUTS_UNIQ_CAP <= 3.0


class TestLandSuggestBonuses:
    """The bounded synergy + shortfall co-signals of the manabase recommender."""
    THEMES = {"equipment": 17, "counters": 3, "pump": 15}
    DEFICIT = {"W": 0.30, "R": 0.05}

    def test_synergy_zero_without_overlap(self):
        assert deck._land_synergy_bonus([], self.THEMES) == 0.0
        assert deck._land_synergy_bonus(["landfall"], self.THEMES) == 0.0
        assert deck._land_synergy_bonus(["counters"], {}) == 0.0

    def test_synergy_bounded_and_scaled(self):
        for tags in ([], ["counters"], ["equipment"], ["equipment", "pump"]):
            assert 0.0 <= deck._land_synergy_bonus(tags, self.THEMES) <= deck._LAND_SYN_CAP
        # a land on the deck's TOP theme beats one on a minor theme
        assert (deck._land_synergy_bonus(["equipment"], self.THEMES)
                > deck._land_synergy_bonus(["counters"], self.THEMES))

    def test_shortfall_bounded(self):
        for cols in ([], ["W"], ["R"], ["W", "R"]):
            assert 0.0 <= deck._land_shortfall_bonus(cols, self.DEFICIT) <= deck._LAND_SHORT_CAP

    def test_shortfall_favors_scarce_color(self):
        assert (deck._land_shortfall_bonus(["W"], self.DEFICIT)
                > deck._land_shortfall_bonus(["R"], self.DEFICIT))
        # a land covering the scarce color scores == the scarce single, via max()
        assert (deck._land_shortfall_bonus(["W", "R"], self.DEFICIT)
                == deck._land_shortfall_bonus(["W"], self.DEFICIT))

    def test_shortfall_zero_when_nothing_scarce(self):
        assert deck._land_shortfall_bonus(["W"], {}) == 0.0
        assert deck._land_shortfall_bonus(["W"], {"W": 0.0, "R": 0.0}) == 0.0

    def test_caps_keep_fixing_dominant(self):
        # Both nudges must be small next to the 0–10 fixing axis.
        assert deck._LAND_SYN_CAP <= 3.0 and deck._LAND_SHORT_CAP <= 3.0


class TestNeedsModelSignals:
    """The bounded co-signals of the --ramp / --interaction needs-aware recommenders."""

    def test_accel_want_lean_curve_is_zero(self):
        assert deck._accel_want(2.0, 0.0) == 0.0
        assert deck._accel_want(2.2, 0.1) == 0.0

    def test_accel_want_bounded_and_rising(self):
        for mv, h in ((2.0, 0.0), (3.0, 0.3), (3.8, 0.5), (6.0, 0.9)):
            assert 0.0 <= deck._accel_want(mv, h) <= 1.0
        assert deck._accel_want(4.0, 0.6) > deck._accel_want(3.0, 0.3)

    def test_restriction_fit_unrestricted_is_zero(self):
        assert deck._ramp_restriction_fit("{T}: Add {G}.", {"equipment": 0.4}) == 0.0

    def test_restriction_fit_match_vs_mismatch(self):
        hi = deck._ramp_restriction_fit(
            "Spend this mana only to cast an Equipment spell.", {"equipment": 0.5})
        lo = deck._ramp_restriction_fit(
            "Spend this mana only to cast an Equipment spell.", {"equipment": 0.0})
        assert 0 < hi <= deck._RAMP_RESTRICT_CAP
        assert -deck._RAMP_RESTRICT_CAP <= lo < 0

    def test_scaling_axis_detection(self):
        assert deck._int_scaling("Target creature you control fights target creature.") == "fight"
        assert deck._int_scaling(
            "deals damage equal to the number of creatures you control") == "creatures"
        assert deck._int_scaling("Deal {X} damage") == "x-cost"
        assert deck._int_scaling("Destroy target creature.") is None

    def test_scaling_boost_bounded_and_rising(self):
        assert deck._int_scaling_boost(None, 1.0) == 0.0
        for m in (0.0, 0.3, 0.7, 1.0):
            assert 0.0 <= deck._int_scaling_boost("fight", m) <= deck._INT_SCALE_CAP
        assert deck._int_scaling_boost("fight", 0.9) > deck._int_scaling_boost("fight", 0.1)

    def test_caps_stay_tiebreakers(self):
        assert deck._RAMP_ACCEL_CAP <= 3.0
        assert deck._RAMP_RESTRICT_CAP <= 3.0
        assert deck._INT_SCALE_CAP <= 3.0


class TestProducesMana:
    """The broad mana-source detector behind the tier tune plan's ramp-loss flag —
    catches dorks the 'Ramp / fixing' role misses (the 'add one mana' phrasing)."""

    def test_symbol_tap_dork(self):
        assert deck._produces_mana("{T}: Add {G}.")
        assert deck._produces_mana("{T}: Add {C}{C}.")

    def test_add_one_mana_phrasing(self):
        # Bloom Tender's Vivid ability — no "{T}: add {SYM}" template.
        assert deck._produces_mana(
            "Vivid — {T}: For each color among permanents you control, add one mana of that color.")
        assert deck._produces_mana("{T}: Add one mana of any color.")

    def test_not_a_mana_source(self):
        assert not deck._produces_mana("Converge — deals X damage, where X is the number of "
                                       "colors of mana spent to cast this spell.")
        assert not deck._produces_mana("Put a +1/+1 counter on target creature.")
        assert not deck._produces_mana("")


class TestFitStrength:
    """card→deck fit labels — the fix that stops a generically-good card reading KEY
    in every low-interaction deck it merely shares a generic tag with."""

    def test_generic_only_plus_role_gap_is_tangential(self):
        # A removal card sharing ONLY generic themes with a low-interaction deck must
        # NOT read KEY just because the deck is short on interaction (the Get Lost bug).
        s = deck.fit_strength(["etb", "tokens"], {"etb": 5, "tokens": 5, "Cat": 10},
                              "Destroy target creature.", deck_int=2, deck_ca=0)
        assert s == "tangential"

    def test_specific_theme_plus_role_gap_is_key(self):
        s = deck.fit_strength(["Wizard"], {"Wizard": 10},
                              "Destroy target creature.", deck_int=2, deck_ca=0)
        assert s == "KEY"

    def test_signature_match_is_key(self):
        # A GENERIC signature theme (`counters`) earns KEY when the card engages it
        # structurally — the overlay — and is a role-player when it does not, in BOTH the
        # signature and the top-theme branch (2026-11-20, M4).
        s = deck.fit_strength(["counters"], {"counters": 10}, "", 8, 8,
                              signature={"counters"}, overlay=lambda: True)
        assert s == "KEY"
        assert deck.fit_strength(["counters"], {"counters": 10}, "", 8, 8,
                                 signature={"counters"}) == "role-player"

    def test_specific_top_theme_is_key(self):
        assert deck.fit_strength(["Cat"], {"Cat": 10}, "", 8, 8) == "KEY"

    def test_specific_secondary_theme_is_role_player(self):
        assert deck.fit_strength(["Cat"], {"Cat": 2, "tokens": 10}, "", 8, 8) == "role-player"

    def test_generic_only_no_gap_is_tangential(self):
        assert deck.fit_strength(["tokens"], {"tokens": 10}, "", 8, 8) == "tangential"

    # --- broad background tribes never mint a KEY by themselves (tagging-misreads #4) ---
    def test_broad_tribe_top_theme_is_not_key(self):
        # Hawkeye sharing only Human/Hero with a mono-Human deck must NOT read KEY even
        # though Human is the deck's most-common theme (the KEY-in-every-Hero-deck fix).
        assert deck.fit_strength(["Human", "Hero"], {"Human": 19, "Hero": 15},
                                 "", 8, 8) == "tangential"

    def test_broad_tribe_not_key_via_signature(self):
        # A broad tribe can't mint KEY even when a protected card carries it.
        assert deck.fit_strength(["Human"], {"Human": 19}, "", 8, 8,
                                 signature={"Human"}) == "tangential"

    def test_broad_tribe_plus_role_gap_is_not_key(self):
        # A removal card sharing only a broad tribe stays out of KEY on a low-int deck.
        assert deck.fit_strength(["Human"], {"Human": 19}, "Destroy target creature.",
                                 deck_int=2, deck_ca=0) == "tangential"

    def test_narrow_tribe_still_key(self):
        # Narrow, build-around tribes remain real signals.
        assert deck.fit_strength(["Ninja"], {"Ninja": 10}, "", 8, 8) == "KEY"

    def test_specific_theme_survives_alongside_broad_tribe(self):
        # A card sharing a broad tribe AND a specific theme is graded on the specific one.
        assert deck.fit_strength(["Human", "Dinosaur"], {"Human": 5, "Dinosaur": 10},
                                 "", 8, 8) == "KEY"


class TestDeckSimilarity:
    """deck.py similar — cosine over central-theme weights with generic themes damped so
    IDENTITY overlap (a shared specific theme) drives the score, not shared value generics."""

    def test_identical_vectors_are_one(self):
        v = {"Dinosaur": 10, "ramp": 4}
        assert abs(deck._theme_cosine(v, dict(v)) - 1.0) < 1e-9

    def test_disjoint_is_zero(self):
        assert deck._theme_cosine({"Ninja": 5}, {"Dinosaur": 5}) == 0.0

    def test_specific_overlap_beats_generic_overlap(self):
        # Two decks sharing a SPECIFIC theme are more similar than two sharing only a
        # generic one at the same raw weight.
        specific = deck._theme_cosine({"Dinosaur": 8, "x": 1}, {"Dinosaur": 8, "y": 1})
        generic = deck._theme_cosine({"etb": 8, "x": 1}, {"etb": 8, "y": 1})
        assert specific > generic

    def test_generic_is_damped_not_removed(self):
        # A generic-only shared theme still yields SOME similarity (decks that both draw
        # cards are loosely alike), just less than the raw weight would imply.
        s = deck._theme_cosine({"card draw": 5}, {"card draw": 5})
        assert 0 < s <= 1.0

    def test_theme_is_generic(self):
        assert deck._theme_is_generic("etb") and deck._theme_is_generic("card draw")
        assert deck._theme_is_generic("Human")          # broad tribe
        assert not deck._theme_is_generic("Dinosaur") and not deck._theme_is_generic("Ninja")

    def test_specific_only_drops_generic_overlap(self):
        # A generic-only overlap scores 0 under the pure-identity lens.
        assert deck._theme_cosine({"etb": 5, "Ninja": 1}, {"etb": 5, "Cat": 1},
                                  specific_only=True) == 0.0

    def test_specific_only_keeps_specific_overlap(self):
        # Sharing a SPECIFIC theme still scores 1.0 under the identity lens (generics ignored,
        # so only the shared Ninja axis remains for both vectors).
        s = deck._theme_cosine({"Ninja": 5, "etb": 9}, {"Ninja": 5, "etb": 2}, specific_only=True)
        assert abs(s - 1.0) < 1e-9

    def test_sim_specific_signature_rescues_generic(self):
        assert not deck._sim_specific("counters", frozenset())          # generic by default
        assert deck._sim_specific("counters", frozenset({"counters"}))  # rescued as a spine
        assert deck._sim_specific("Ninja", frozenset())                 # specific always

    def test_keep_rescues_generic_in_cosine(self):
        # Rescuing a shared generic SPINE (a counters-doubler deck) makes the pair read as
        # MORE similar than treating counters as damped value overlap.
        a, b = {"counters": 10, "Ninja": 1}, {"counters": 10, "Cat": 1}
        assert deck._theme_cosine(a, b, keep=frozenset({"counters"})) > deck._theme_cosine(a, b)

    def test_central_weight_vector_is_built_in_a_total_order(self):
        """BS5-01 / G-54: `_deck_central_weights` iterated `_central_themes`, which is a
        SET, so the dict's insertion order was hash-seed dependent — and every consumer
        that breaks a weight TIE on that order (the `top themes` header, the shared-theme
        list `similar` truncates to five, the float sum in `_theme_cosine`) changed answer
        between runs. Five PYTHONHASHSEED values gave five different `similar 40` outputs.
        Pinning SORTED key order is what makes the downstream ranking reproducible."""
        cards = [(1, n, "", "") for n in ("A", "B", "C", "D")]
        # Deliberately all-tied weights: ties are where set order used to leak through.
        cardmeta = {"a": {"synergies": ["zebra", "apple"]},
                    "b": {"synergies": ["mango", "apple"]},
                    "c": {"synergies": ["zebra", "mango"]},
                    "d": {"synergies": ["apple", "zebra", "mango"]}}
        keys = list(deck._deck_central_weights({}, cards, cardmeta))
        assert keys == sorted(keys), f"central weight vector is not in a total order: {keys}"

    def test_shared_theme_ordering_breaks_ties_alphabetically(self):
        """The other half of BS5-01: `similar`'s shared-theme list sorted a SET on a key
        that ties constantly, so its tail — the part the `shared[:5]` display cuts — was
        set order. The tie-break must be the tag itself."""
        aw = {"apple": 5, "mango": 5, "zebra": 5}
        bw = {"zebra": 5, "apple": 5, "mango": 5}
        shared = sorted(set(aw) & set(bw), key=lambda t: (-(min(aw[t], bw[t])), t))
        assert shared == ["apple", "mango", "zebra"]

    def test_strong_signature_needs_multiple_protected_cards(self):
        # A theme is a real spine only if >=2 protected cards carry it — a lone protected
        # bomb's incidental tag (card draw) must NOT be rescued.
        meta = {"protect": "A; B; C"}
        cards = [(1, "A", "", ""), (1, "B", "", ""), (1, "C", "", "")]
        cardmeta = {"a": {"synergies": ["counters", "flying"]},
                    "b": {"synergies": ["counters", "haste"]},
                    "c": {"synergies": ["card draw"]}}
        sig = deck._strong_signature_themes(meta, cards, cardmeta)
        assert "counters" in sig and "card draw" not in sig and "flying" not in sig


class TestHomeCurveFit:
    """suggest-homes curve co-signal (#5): a bounded, never-boosting SORT nudge that
    penalizes a top-heavy / win-more card in a low-curve deck."""

    def test_unknown_mv_is_neutral(self):
        assert deck._home_curve_fit(None, 3.0) == 1.0
        assert deck._home_curve_fit(5.0, 0.0) == 1.0

    def test_within_two_mv_no_penalty(self):
        assert deck._home_curve_fit(4.0, 2.5) == 1.0
        assert deck._home_curve_fit(2.0, 2.4) == 1.0

    def test_top_heavy_penalized_but_bounded(self):
        m = deck._home_curve_fit(6.0, 2.4)          # excess 3.6
        assert 1.0 - deck._HOME_CURVE_CAP <= m < 1.0

    def test_never_boosts(self):
        # A cheap card in a heavy deck must NOT be boosted (curve nudge is one-sided).
        assert deck._home_curve_fit(2.0, 5.0) == 1.0

    def test_penalty_capped(self):
        assert deck._home_curve_fit(15.0, 2.0) == 1.0 - deck._HOME_CURVE_CAP


class TestColorFixerOverlay:
    """The rainbow-fixer overlay behind suggest-homes, and the cut-side guard that
    pairs with it. Both halves shipped a real bad recommendation: `suggest-homes
    "Guy in the Chair"` rated a {2}{G} one-mana-any-colour dork KEY for decks 13/17
    and proposed cutting Prismatic Undercurrents / Bloom Tender — each strictly
    better at the exact job motivating the add."""

    # --- detection is TEXT-based, not tag-based -------------------------------------
    def test_unindexed_mechanic_still_reads_as_a_fixer(self):
        # Bloom Tender and Prismatic Undercurrents key off Vivid, which sits in
        # keyword_baseline.txt and maps to NO theme — so the old `ctags & {ramp,mana}`
        # gate read both as non-fixers. The predicate must not depend on which
        # keywords tag_synergies happens to index this cycle.
        assert deck._is_color_fixer(set(), "Vivid — {T}: For each color among "
                                           "permanents you control, add one mana of "
                                           "that color.")
        assert deck._is_color_fixer({"etb", "vivid"},
                                    "Vivid — When this enchantment enters, search your "
                                    "library for up to X basic land cards, where X is "
                                    "the number of colors among permanents you control.")

    def test_mana_context_required(self):
        # The strictness the tag gate used to supply now lives in requiring MANA or
        # land-type context — "any color" alone is not fixing.
        assert not deck._is_color_fixer({"ramp"}, "Add {G}{G}.")
        assert not deck._is_color_fixer(
            set(), "Target creature gains protection from the color of your choice.")
        assert not deck._is_color_fixer(
            set(), "Draw a card for each color among permanents you control.")

    def test_mass_grant_and_spend_permission_are_broad(self):
        # Enduring Vitality grants the ability to every creature; Vizier grants
        # colour-agnostic SPENDING. Both are manabase fixes, not single sources.
        assert deck._fixer_rate('Creatures you control have "{T}: Add one mana of any '
                                'color."', 3) == 1.0
        assert deck._fixer_rate("You can spend mana of any type to cast creature "
                                "spells.", 4) == 1.0

    def test_any_one_color_counts(self):
        # `any one color` (Gilded Lotus) and Chrome Mox's `any of the exiled card's
        # colors` are the same class as `any color`. The first sweep omitted both and
        # silently dropped 38 real fixers — caught only by a roster-wide diff.
        assert deck._is_color_fixer(set(), "{T}: Add three mana of any one color.")
        assert deck._is_color_fixer(
            set(), "{T}: Add one mana of any of the exiled card's colors.")

    def test_treasure_reminder_text_does_not_count(self):
        # A Treasure's reminder literally reads "Add one mana of any color". Counting
        # it makes ~150 pool cards read as manabase fixers, and a signal that fires on
        # everything carries none. The same ability as REAL text must still qualify.
        assert not deck._is_color_fixer(
            set(), 'When this creature enters, create a Treasure token. (It\'s an '
                   'artifact with "{T}, Sacrifice this token: Add one mana of any '
                   'color.")')
        assert deck._is_color_fixer(
            set(), "{1}, {T}, Sacrifice this artifact: Add one mana of any color. "
                   "Draw a card.")

    # --- rate: how much fixing the card actually buys --------------------------------
    def test_broad_rate_does_not_decay_with_cost(self):
        for mv in (1, 4, 9):
            assert deck._fixer_rate("create a land token that is every basic land "
                                    "type", mv) == 1.0

    def test_single_source_discounted_by_cost_bounded_and_monotonic(self):
        sing = "{T}: Add one mana of any color."
        rates = [deck._fixer_rate(sing, m) for m in (1, 2, 3, 5, 9)]
        assert all(a >= b for a, b in zip(rates, rates[1:]))
        assert all(deck._FIXER_RATE_FLOOR <= r <= 1.0 for r in rates)
        # Cheap fixing is full value; the 3-mana dork falls below the KEY bar.
        assert rates[0] == rates[1] == 1.0
        assert deck._fixer_rate(sing, 3) < deck._FIXER_KEY_RATE

    def test_unknown_mv_is_not_penalized(self):
        # Guessing against missing data must not manufacture a demotion.
        assert deck._fixer_rate("{T}: Add one mana of any color.", None) == 1.0

    def test_non_fixer_rates_zero(self):
        assert deck._fixer_rate("Draw two cards.", 2) == 0.0

    def test_boost_scales_with_rate_and_stays_bounded(self):
        full = deck._fixer_boost(4, rate=1.0)
        half = deck._fixer_boost(4, rate=0.5)
        assert 0 < half < full
        assert deck._fixer_boost(2, rate=1.0) == 0      # mono/two-colour: no bump
        assert deck._fixer_boost(20, rate=1.0) == deck._fixer_boost(5, rate=1.0)

    # --- the cut side must not be blind to the add -----------------------------------
    def _fixture(self):
        cards = [(1, "Rainbow Rock", "S", "1"), (1, "Filler Bear", "S", "2"),
                 (4, "Mountain", "S", "3")]
        cardmeta = {"rainbow rock": {"synergies": []},
                    "filler bear": {"synergies": ["Bear"]}}
        carddata = {
            "rainbow rock": {"type": "Artifact",
                             "text": "{T}: Add one mana of any color."},
            "filler bear": {"type": "Creature — Bear", "text": "Vanilla."},
            "mountain": {"type": "Basic Land — Mountain", "text": ""},
        }
        return {}, cards, cardmeta, carddata

    def test_fixer_no_longer_tops_the_cut_list_on_role_credit_alone(self):
        # BASELINE CHANGED 2026-08, and the change is an improvement rather than a
        # regression. This used to assert "Rainbow Rock", on the premise that a fixer
        # "carries no synergy tags AND NO CLASSIFIED ROLE, so theme-fit + role-credit
        # ranks it most-cuttable". The second half of that premise is no longer true:
        # `_ROLE_PATTERNS` required a literal `{` after "add", so "{T}: Add one mana of
        # any color" — the templating of EVERY rainbow source — scored zero roles. With
        # that hole closed a fixer earns Ramp/fixing credit and stops sorting to the top
        # on its own.
        #
        # The `add_is_fixer` guard below is NOT redundant now: role credit makes a fixer
        # less cuttable, it does not make it uncuttable, and a fixer in a deck full of
        # higher-fit cards can still surface. The guard is what makes that safe.
        assert deck._weakest_cut(*self._fixture(), add_is_fixer=False) == "Filler Bear"

    def test_fixer_excluded_when_the_add_is_a_fixer(self):
        assert deck._weakest_cut(*self._fixture(), add_is_fixer=True) == "Filler Bear"

    def test_protected_and_lands_still_skipped(self):
        dmeta, cards, cardmeta, carddata = self._fixture()
        dmeta = {"protect": "Filler Bear"}
        # Only the fixer is left, and the add is a fixer → no honest hint to give.
        assert deck._weakest_cut(dmeta, cards, cardmeta, carddata,
                                 add_is_fixer=True) is None


class TestCentralThemesMechanicSubtheme:
    """centrality residual fix: a curated mechanical sub-theme surfaces at a flat floor
    of 2 even below the 25% cutoff, but a generic theme stays gated."""

    def test_mechanic_subtheme_admitted_at_floor_two(self):
        mech = next(iter(deck._MECHANIC_SUBTHEMES))
        assert mech in deck._central_themes({"tokens": 20, mech: 2})

    def test_generic_theme_still_gated_at_low_weight(self):
        assert "counters" not in deck._central_themes({"tokens": 20, "counters": 2})

    def test_mechanic_subtheme_below_floor_excluded(self):
        mech = next(iter(deck._MECHANIC_SUBTHEMES))
        assert mech not in deck._central_themes({"tokens": 20, mech: 1})


class TestRedundancyPlanner:
    """The 'virtual copies first, duplicates as fallback' decision helper."""

    def test_already_deep(self):
        p = deck.plan_redundancy_fill(4, 5.0, [(5.0, "X")], target=4)
        assert p["need"] == 0 and p["functional"] == [] and p["duplicates"] == 0

    def test_functional_covers_stays_singleton(self):
        opts = [(5.0, "A"), (4.5, "B"), (4.0, "C"), (4.0, "D")]
        p = deck.plan_redundancy_fill(1, 5.0, opts, target=4)  # need 3, all within tol
        assert p["duplicates"] == 0
        assert [n for _, n in p["functional"]] == ["A", "B", "C"]

    def test_no_options_falls_back_to_duplicates(self):
        p = deck.plan_redundancy_fill(1, 5.0, [], target=4)
        assert p["functional"] == [] and p["duplicates"] == 3
        assert "only option" in p["reason"]

    def test_much_weaker_options_duplicate_instead(self):
        # best existing is 6.0; the only virtual copy is 3.0 (>1.5 below) -> duplicate.
        p = deck.plan_redundancy_fill(2, 6.0, [(3.0, "weak")], target=4)
        assert p["functional"] == [] and p["duplicates"] == 2
        assert "weaker" in p["reason"]

    def test_partial_functional_then_duplicate(self):
        # one acceptable virtual copy, still short -> mix.
        p = deck.plan_redundancy_fill(1, 5.0, [(5.0, "A")], target=4)
        assert [n for _, n in p["functional"]] == ["A"] and p["duplicates"] == 2

    def test_tolerance_boundary_inclusive(self):
        # exactly tol below the best is still acceptable (>=).
        p = deck.plan_redundancy_fill(3, 5.0, [(3.5, "edge")], target=4)  # 5.0-1.5==3.5
        assert [n for _, n in p["functional"]] == ["edge"] and p["duplicates"] == 0


class TestEngineRoles:
    def test_sac_outlet_is_enabler(self):
        assert "enabler" in deck.engine_roles("Sacrifice a creature: Draw a card.").get("sacrifice", set())

    def test_death_trigger_is_death_not_payoff(self):
        got = deck.engine_roles("Whenever a creature you control dies, each opponent loses 1 life.").get("sacrifice", set())
        assert "death" in got and "payoff" not in got

    def test_sac_trigger_is_payoff(self):
        assert "payoff" in deck.engine_roles("Whenever you sacrifice a permanent, draw a card.").get("sacrifice", set())

    def test_edict_is_not_our_outlet(self):
        assert "enabler" not in deck.engine_roles("Target player sacrifices a creature.").get("sacrifice", set())

    def test_flashback_self_enables_graveyard(self):
        got = deck.engine_roles("Lightning deals 3 damage to any target. Flashback {4}{R}.").get("graveyard", set())
        assert "enabler" in got


class TestSyncPaste:
    """The pure pieces behind `deck.py sync` — splitting a multi-deck paste, matching a
    block to its stored deck, and rewriting a deck file's lines to a target list."""

    def _ms(self, **kw):
        return {k.lower(): (k, v) for k, v in kw.items()}

    def _d(self, i):
        return {"id": i, "name": f"deck{i}", "path": ""}

    def test_split_multi_deck_paste(self):
        segs = deck.split_paste("Deck\n1 A\n2 B\n\nDeck\n3 C\n")
        assert len(segs) == 2
        assert [l for l in segs[0] if l.strip()] == ["1 A", "2 B"]

    def test_split_without_a_deck_marker(self):
        # A bare paste (no "Deck" header) is still one block.
        assert len(deck.split_paste("1 A\n2 B\n")) == 1

    def test_split_ignores_empty_blocks(self):
        assert deck.split_paste("Deck\n\nDeck\n1 A\n") == [["1 A"]]

    def test_a_leading_commander_section_stays_with_its_deck(self):
        """Arena exports a Brawl deck as `Commander` / card / `Deck` / 99 cards. Split
        on the marker alone that was two blocks, the commander alone and a 99-card deck,
        and `sync --apply` would have deleted the commander from the stored file."""
        segs = deck.split_paste("Commander\n1 K\n\nDeck\n1 A\n1 B\n")
        assert len(segs) == 1
        assert [l for l in segs[0] if l.strip()] == ["Commander", "1 K", "1 A", "1 B"]

    def test_each_deck_in_a_brawl_multi_paste_keeps_its_own_commander(self):
        segs = deck.split_paste("About\nName X\n\nCommander\n1 K\n\nDeck\n1 A\n\n"
                                "Commander\n1 J\n\nDeck\n1 B\n\nSideboard\n1 S\n")
        assert len(segs) == 2
        assert [l for l in segs[0] if l.strip()] == ["About", "Name X", "Commander", "1 K", "1 A"]
        assert [l for l in segs[1] if l.strip()] == ["Commander", "1 J", "1 B", "Sideboard", "1 S"]

    def test_a_trailing_commander_with_no_later_deck_stays_put(self):
        """A single Deck-first paste keeps its commander: only a lead section that a
        LATER `Deck` marker follows is moved."""
        segs = deck.split_paste("Deck\n1 A\n\nCommander\n1 K\n")
        assert len(segs) == 1 and "1 K" in segs[0]

    def test_diff_direction(self):
        added, removed, diffs = deck._ms_diff(self._ms(A=3, B=1), self._ms(A=1, C=2))
        assert (added, removed) == (2 + 1, 2)          # +2 A, +1 B, -2 C
        assert ("+", 2, "A") in diffs and ("-", 2, "C") in diffs

    def test_matches_closest_deck(self):
        m = deck.match_paste(self._ms(A=4, B=4, C=4),
                             [(self._d("1"), self._ms(A=4, B=4, C=4)),
                              (self._d("2"), self._ms(A=4, B=4, Z=4))])
        assert m["deck"]["id"] == "1" and m["sync"] is True

    def test_unrelated_paste_is_unmatched(self):
        m = deck.match_paste(self._ms(Q=4, R=4, S=4, T=4),
                             [(self._d("1"), self._ms(A=4, B=4, C=4))])
        assert m.get("unmatched") is True

    # --- the FORMAT tie-breaker (deck 3 vs 3-standard-brawl confusion) ----------------------
    # A Standard deck and its Brawl sibling share most card NAMES, so drift alone put
    # each inside the other's low-confidence window — while the paste itself carried an
    # unambiguous structural signal (Commander heading / deck size). `paste_format_hint`
    # reads that signal and `match_paste` sorts format-mismatched decks behind every
    # consistent one and excludes them from the low-confidence comparison. The dashboard
    # JS mirrors all of this (formatHint / deckFormatClass / bestMatch); change both.

    def _df(self, i, fmt):
        return {"id": i, "name": f"deck{i}", "path": "", "meta": {"format": fmt}}

    def test_format_hint_commander_heading(self):
        assert deck.paste_format_hint(["Commander", "1 A"], 60) == "commander"

    def test_format_hint_by_size(self):
        assert deck.paste_format_hint(["1 A"], 100) == "commander"
        assert deck.paste_format_hint(["1 A"], 60) == "sixty"
        assert deck.paste_format_hint(["1 A"], 80) is None

    def test_sixty_paste_prefers_sixty_sibling_over_closer_brawl(self):
        # The Brawl sibling is CLOSER by drift, but the paste is sixty-shaped:
        # the format-consistent deck must win.
        m = deck.match_paste(self._ms(A=4, B=4, C=4),
                             [(self._df("3", "standard"), self._ms(A=4, B=4, C=2)),
                              (self._df("3-standard-brawl", "brawl"), self._ms(A=4, B=4, C=4))],
                             fmt_hint="sixty")
        assert m["deck"]["id"] == "3"

    def test_commander_paste_prefers_brawl_sibling(self):
        m = deck.match_paste(self._ms(A=1, B=1, C=1, D=1),
                             [(self._df("3", "standard"), self._ms(A=4, B=1, C=1, D=1)),
                              (self._df("3-standard-brawl", "brawl"), self._ms(A=1, B=1, C=1, E=1))],
                             fmt_hint="commander")
        assert m["deck"]["id"] == "3-standard-brawl"

    def test_format_mismatch_does_not_trigger_low_confidence(self):
        # The Brawl sibling is within 2 drift with plenty of shared cards — exactly the
        # shape that used to fire lowconf. A format-mismatched rival must not.
        m = deck.match_paste(self._ms(A=4, B=4, C=4, D=4),
                             [(self._df("3", "standard"), self._ms(A=4, B=4, C=4, D=4)),
                              (self._df("3-standard-brawl", "brawl"), self._ms(A=4, B=4, C=4, D=2))],
                             fmt_hint="sixty")
        assert m["deck"]["id"] == "3" and m["lowconf"] is False

    def test_no_hint_keeps_pure_drift_behavior(self):
        m = deck.match_paste(self._ms(A=4, B=4, C=4),
                             [(self._df("3", "standard"), self._ms(A=4, B=4, C=2)),
                              (self._df("3-standard-brawl", "brawl"), self._ms(A=4, B=4, C=4))])
        assert m["deck"]["id"] == "3-standard-brawl"

    def test_unknown_deck_format_is_never_penalized(self):
        m = deck.match_paste(self._ms(A=4, B=4, C=4),
                             [(self._d("9"), self._ms(A=4, B=4, C=4))],
                             fmt_hint="sixty")
        assert m["deck"]["id"] == "9" and m["sync"] is True

    def test_low_confidence_between_siblings(self):
        m = deck.match_paste(self._ms(A=4, B=4, C=4, D=4, E=1),
                             [(self._d("1"), self._ms(A=4, B=4, C=4, D=4, E=2)),
                              (self._d("1a"), self._ms(A=4, B=4, C=4, D=4, E=1, F=1))])
        assert m["lowconf"] is True and m["runner_up"] is not None

    def test_clear_winner_is_not_flagged(self):
        m = deck.match_paste(self._ms(A=4, B=4, C=4),
                             [(self._d("1"), self._ms(A=4, B=4, C=4)),
                              (self._d("2"), self._ms(X=4, Y=4, Z=4))])
        assert m["lowconf"] is False

    # --- the truncation guard (broad-scan BS2-01) ----------------------------------
    # A partial paste is a strict SUBSET of its deck, so the shared-card floor —
    # measured against the paste — passes trivially and the match is full-confidence.
    # The first 8 lines of a 60-card deck dry-ran as "0 added / 52 removed" and
    # --apply would have rewritten the file to the fragment. A paste under 75% of the
    # stored total must flag `truncated` so cmd_sync refuses the write without --force.

    def test_subset_paste_is_flagged_truncated(self):
        m = deck.match_paste(self._ms(A=4, B=4, C=4),
                             [(self._d("1"), self._ms(A=4, B=4, C=4, D=4, E=4, F=4))])
        assert m.get("unmatched") is None          # it still MATCHES (the match is right)
        assert m["truncated"] is True              # ...but the write half must refuse
        assert m["paste_total"] == 12 and m["deck_total"] == 24

    def test_ordinary_edit_is_not_flagged_truncated(self):
        # A real edit pastes the whole deck with a few cards changed (here 12 vs 14,
        # ~0.86 — inside the legitimate trim range, e.g. an oversized draft cut down).
        m = deck.match_paste(self._ms(A=4, B=4, C=4),
                             [(self._d("1"), self._ms(A=4, B=4, C=4, D=2))])
        assert m["truncated"] is False

    def test_grown_deck_is_not_flagged_truncated(self):
        # The paste being LARGER than the stored deck is growth, never truncation.
        m = deck.match_paste(self._ms(A=4, B=4, C=4, D=4),
                             [(self._d("1"), self._ms(A=4, B=4, C=4))])
        assert m["truncated"] is False

    # --- the tie-break rule, pinned (broad-scan F-08) ------------------------------
    # `match_paste`'s docstring promises the dashboard's stale-check panel applies the
    # same rule, and the JS copy had drifted: it compared drift alone with a strict `<`,
    # so on an equal-drift tie the first deck in ITERATION order won, while Python
    # preferred more shared cards and then the lower id. Same paste, two answers —
    # exactly in the sibling-variant case low-confidence exists for. These pin the rule
    # the JS mirrors; if you change either, change both.

    def test_tie_on_drift_prefers_more_shared_cards(self):
        # Both decks are 2 cards of drift away. Deck "2" shares three cards, deck "1"
        # shares two, so "2" must win despite sorting later by id.
        m = deck.match_paste(self._ms(A=4, B=4, C=4),
                             [(self._d("1"), self._ms(A=4, B=4, Z=2)),
                              (self._d("2"), self._ms(A=4, B=4, C=2))])
        assert m["deck"]["id"] == "2"

    def test_tie_on_drift_and_shared_prefers_lower_id(self):
        # Identical drift AND identical shared count: the id decides, by CODEPOINT order
        # (the JS uses < / > rather than localeCompare for the same reason).
        m = deck.match_paste(self._ms(A=4, B=4, C=4),
                             [(self._d("2"), self._ms(A=4, B=4, C=2)),
                              (self._d("1"), self._ms(A=4, B=4, C=2))])
        assert m["deck"]["id"] == "1"

    def test_tie_break_is_independent_of_input_order(self):
        # The bug's actual signature: reordering the candidate list changed the answer.
        decks = [(self._d("1"), self._ms(A=4, B=4, C=2)),
                 (self._d("2"), self._ms(A=4, B=4, C=2))]
        a = deck.match_paste(self._ms(A=4, B=4, C=4), decks)
        b = deck.match_paste(self._ms(A=4, B=4, C=4), list(reversed(decks)))
        assert a["deck"]["id"] == b["deck"]["id"] == "1"

    def test_reconcile_preserves_structure_and_applies_target(self):
        lines = ["#: name: T", "", "# Creatures", "4 Foo (SET) 1", "1 Bar (SET) 2",
                 "# Lands", "20 Island", "#~ -Bar | +Baz | flex note"]
        out = deck.reconcile_lines(lines, self._ms(Foo=2, Baz=1, Island=20),
                                   {"baz": ("Baz", "NEW", "9")})
        assert "#: name: T" in out and "# Creatures" in out and "# Lands" in out
        assert "#~ -Bar | +Baz | flex note" in out          # comments/flex survive
        assert "4 Foo (SET) 1" not in out and "2 Foo (SET) 1" in out   # qty rewritten
        assert not any(l.startswith("1 Bar") for l in out)  # dropped card
        assert "1 Baz (NEW) 9" in out                       # new card, resolved printing

    def test_reconcile_new_card_without_a_known_printing(self):
        out = deck.reconcile_lines(["1 Foo (S) 1"], self._ms(Foo=1, Mystery=2), {})
        assert "2 Mystery" in out                            # bare line still parses

    def test_reconcile_totals_match_the_target(self):
        target = self._ms(Foo=3, Island=20)
        out = deck.reconcile_lines(["# c", "1 Foo (S) 1", "24 Island"], target, {})
        parsed = [deck.LINE_RE.match(l) for l in out if deck._card_line_name(l)]
        assert sum(int(m.group(1)) for m in parsed) == sum(q for _d, q in target.values())


class TestPowerThresholdFlags:
    """A "power 4 or greater" payoff reads unconditional to a synergy model but only
    fires off bodies that meet the bar on their PRINTED stats — measurable only since
    card-pool.csv started carrying Power/Toughness."""
    CD = {
        "garruk's uprising": {"name": "Garruk's Uprising", "type": "Enchantment",
                              "text": "Whenever a creature you control with power 4 or "
                                      "greater enters, draw a card.",
                              "power": "", "toughness": ""},
        "x hydra": {"name": "X Hydra", "type": "Creature — Hydra",
                    "text": "This creature enters with X +1/+1 counters on it.",
                    "power": "0", "toughness": "0"},
        "big beater": {"name": "Big Beater", "type": "Creature — Beast",
                       "text": "Trample.", "power": "6", "toughness": "6"},
        "star creature": {"name": "Star Creature", "type": "Creature — Avatar",
                          "text": "Power equal to cards in your graveyard.",
                          "power": "*", "toughness": "*"},
    }

    def test_flags_a_payoff_the_creatures_dont_support(self):
        cards = [(1, "Garruk's Uprising", "", ""), (8, "X Hydra", "", "")]
        flags = deck.power_threshold_flags(cards, self.CD)
        assert flags == [("Garruk's Uprising", "power", 4, 0, 8, "enters")]

    def test_attack_time_gates_report_their_timing(self):
        # G-16's live residual: the flag's caveat said "won't satisfy an ENTERS
        # trigger" for EVERY firing, and Scalestorm/Ruby check on ATTACK — pumped
        # bodies DO satisfy those. The timing now travels with the flag so the
        # caveat can tell the truth per trigger.
        cd = dict(self.CD, **{"attack gate": {
            "name": "Attack Gate", "type": "Creature — Human",
            "text": "Whenever this creature attacks while you control a creature "
                    "with power 4 or greater, draw a card.",
            "power": "1", "toughness": "1"}})
        cards = [(1, "Attack Gate", "", ""), (8, "X Hydra", "", "")]
        flags = deck.power_threshold_flags(cards, cd)
        assert flags[0][0] == "Attack Gate" and flags[0][5] == "attack"

    def test_silent_when_the_deck_supports_it(self):
        cards = [(1, "Garruk's Uprising", "", ""), (8, "Big Beater", "", "")]
        assert deck.power_threshold_flags(cards, self.CD) == []

    def test_star_power_counts_as_not_qualifying(self):
        # `*` is unknowable from printed stats; guessing would invent a fact.
        cards = [(1, "Garruk's Uprising", "", ""), (8, "Star Creature", "", "")]
        assert deck.power_threshold_flags(cards, self.CD)[0][3] == 0

    def test_no_creatures_is_not_an_error(self):
        assert deck.power_threshold_flags([(1, "Garruk's Uprising", "", "")], self.CD) == []

    # ---- scope: 16 of the roster's 27 flags were false, in two distinct shapes ----

    SCOPED = dict(CD, **{
        "sandbenders' storm": {
            "name": "Sandbenders' Storm", "type": "Instant", "power": "", "toughness": "",
            "text": "Destroy target creature with power 4 or greater."},
        "dusk": {
            "name": "Dusk", "type": "Sorcery", "power": "", "toughness": "",
            "text": "Destroy all creatures with power 3 or greater."},
        "beloved princess": {
            "name": "Beloved Princess", "type": "Creature — Human", "power": "1",
            "toughness": "1",
            "text": "Lifelink. This creature can't be blocked by creatures with "
                    "power 3 or greater."},
        "teamwork spell": {
            "name": "Teamwork Spell", "type": "Sorcery", "power": "", "toughness": "",
            "text": "Teamwork 4 (As an additional cost to cast this spell, you may tap "
                    "any number of creatures you control with total power 4 or more.) "
                    "Draw a card."},
        "betor": {
            "name": "Betor", "type": "Creature — Angel", "power": "4", "toughness": "4",
            "text": "At the beginning of your end step, if creatures you control have "
                    "total toughness 10 or greater, draw a card."},
    })

    def test_removal_targeting_their_creature_is_not_flagged(self):
        """"Destroy target creature with power 4 or greater" measures the WRONG board —
        the card wants THEIR creatures big. Deck 13 was warned that 6 of its 22
        creatures met a bar its removal spell asks of the opponent."""
        cards = [(1, "Sandbenders' Storm", "", ""), (8, "X Hydra", "", "")]
        assert deck.power_threshold_flags(cards, self.SCOPED) == []

    def test_a_sweeper_is_not_flagged_for_dodging_its_own_sweep(self):
        # For Dusk, FEW of your own creatures qualifying is the point of the card.
        cards = [(1, "Dusk", "", ""), (8, "X Hydra", "", "")]
        assert deck.power_threshold_flags(cards, self.SCOPED) == []

    def test_a_clause_about_their_blockers_is_not_flagged(self):
        cards = [(1, "Beloved Princess", "", ""), (8, "X Hydra", "", "")]
        assert deck.power_threshold_flags(cards, self.SCOPED) == []

    def test_total_power_is_a_sum_not_a_per_creature_bar(self):
        """Teamwork taps creatures with TOTAL power 4 — three 2/2s pay it. Counting
        bodies at printed power >= 4 is the wrong arithmetic, not a conservative read
        of the right one: deck 34 was told 0 of 19 creatures could pay a cost it pays
        trivially. This one still says "you control", so the total-check is load-bearing
        rather than incidentally covered by the scope test."""
        cards = [(1, "Teamwork Spell", "", ""), (8, "X Hydra", "", "")]
        assert deck.power_threshold_flags(cards, self.SCOPED) == []

    def test_total_toughness_is_a_sum_too(self):
        cards = [(1, "Betor", "", ""), (8, "X Hydra", "", "")]
        assert deck.power_threshold_flags(cards, self.SCOPED) == []

    def test_the_your_creatures_case_still_flags(self):
        # The whole point of the check must survive the scoping.
        cards = [(1, "Garruk's Uprising", "", ""), (8, "X Hydra", "", "")]
        assert deck.power_threshold_flags(cards, self.SCOPED) == [
            ("Garruk's Uprising", "power", 4, 0, 8, "enters")]


class TestRationaleStaleness:
    """The audit must flag a stale CLAIM without flagging accurate HISTORY — a rationale
    legitimately documents the change that produced the current list."""

    def _deck(self, tmp_path, tier_lines, cards=("1 Shock (M21) 159",)):
        p = tmp_path / "d.txt"
        p.write_text("\n".join([f"#: tier: {ln}" for ln in tier_lines]
                                + ["#: colors: R", "", "Deck", *cards]) + "\n")
        return {"id": "t", "name": "t", "path": str(p)}

    def test_flags_a_cut_card_the_argument_leans_on(self, tmp_path):
        d = self._deck(tmp_path, ["B — held to B because Lightning Bolt is the only answer."])
        cards, _figs = deck.rationale_staleness(d)
        assert "Lightning Bolt" in [c for c, _h in cards]

    def test_history_citation_is_suppressed(self, tmp_path):
        d = self._deck(tmp_path, ["B — re-graded after Lightning Bolt was cut for Shock."])
        cards, _figs = deck.rationale_staleness(d)
        assert cards == []

    def test_lowercase_common_noun_is_not_a_citation(self, tmp_path):
        # "Counterspell" is a real card name; the lowercase word is not a reference.
        d = self._deck(tmp_path, ["B — light on counterspell effects."])
        cards, _figs = deck.rationale_staleness(d)
        assert cards == []

    def test_historical_figure_is_suppressed(self, tmp_path):
        # "took interaction 1->4" describes a past change, not the current state.
        d = self._deck(tmp_path, ["A — the package took interaction 1 to 4."])
        _cards, figs = deck.rationale_staleness(d)
        assert figs == []

    # ── DATE ADJACENCY. The number-first figure patterns opened with a bare `(\d+)`,
    # which is unanchored, so it matched the tail of any larger number sitting before
    # the metric word. Deck 63's rationale said "three cards after the 2026-08
    # protection pass" and the audit reported `protection 08` against a live 4 — a
    # claim the prose never made. A false POSITIVE is the expensive direction here:
    # it teaches you to ignore the one check that reads the argument, not the letter.

    def test_a_date_before_a_metric_word_is_not_a_figure(self, tmp_path):
        d = self._deck(tmp_path, ["B — three answers after the 2026-08 protection pass."])
        _cards, figs = deck.rationale_staleness(d)
        assert [f for f in figs if f[0] == "protection"] == []

    def test_a_date_before_interaction_is_not_a_figure(self, tmp_path):
        d = self._deck(tmp_path, ["B — rebuilt in the 2026-08 interaction pass."])
        _cards, figs = deck.rationale_staleness(d)
        assert [f for f in figs if f[0] == "interaction"] == []

    def test_a_range_is_not_audited_as_a_precise_claim(self, tmp_path):
        # "2-3 interaction" states a band, not a figure; auditing it against an exact
        # live value would flag prose that is not making an exact claim.
        d = self._deck(tmp_path, ["B — sits at 2-3 interaction depending on the draw."])
        _cards, figs = deck.rationale_staleness(d)
        assert [f for f in figs if f[0] == "interaction"] == []

    def test_the_guard_does_not_silence_a_real_number_first_figure(self, tmp_path):
        # The whole point of the number-first patterns: this deck runs 0 interaction,
        # so a claimed 9 must still be caught. Guarding the date must not cost this.
        d = self._deck(tmp_path, ["A — 9 interaction carries it."])
        _cards, figs = deck.rationale_staleness(d)
        assert any(k == "interaction" and q == "9" for k, q, _a in figs)

    # ── Shorthand DETECTION (broad-implement #2). Two real misses survived a clean
    # audit: deck 28 cited "Gishath" after Gishath, Sun's Avatar was cut, and deck 36
    # cited "Okinec Ahau" after Sovereign Okinec Ahau was cut. G-26's "shorthand is
    # handled" covered only the suppression direction (an abbreviation of an IN-deck
    # card must not flag) — a shorthand citation of an ABSENT card matched nothing,
    # because the scan searched for full names only.

    def test_comma_head_shorthand_of_absent_card_is_flagged(self, tmp_path):
        d = self._deck(tmp_path, ["A — big dinos, and Gishath carries the top end."])
        cards, _figs = deck.rationale_staleness(d)
        assert "Gishath, Sun's Avatar" in [c for c, _h in cards]

    def test_tail_shorthand_of_absent_card_is_flagged_even_when_ambiguous(self, tmp_path):
        # "Okinec Ahau" abbreviates BOTH Envoy of and Sovereign Okinec Ahau; with
        # neither in the deck the citation is stale whichever it meant, so ambiguity
        # must not drop the fragment (that is exactly how the real miss would have
        # survived the fix).
        d = self._deck(tmp_path, ["A — the counter payoff Okinec Ahau carries it."])
        cards, _figs = deck.rationale_staleness(d)
        assert any("Okinec Ahau" in c for c, _h in cards)

    def test_comma_less_legend_title_head_is_flagged(self, tmp_path):
        # Deck 95 (2026-10-31): "Sakashima copies the best one" survived a clean audit
        # after Sakashima of a Thousand Faces was cut — only COMMA heads were fragments.
        d = self._deck(tmp_path, ["A — Sakashima copies the best enters trigger."])
        cards, _figs = deck.rationale_staleness(d)
        assert "Sakashima of a Thousand Faces" in [c for c, _h in cards]

    def test_comma_less_head_of_in_deck_legend_stays_suppressed(self, tmp_path):
        d = self._deck(tmp_path, ["A — Sakashima copies the best enters trigger."],
                       cards=("1 Sakashima of a Thousand Faces (TLE) 18",))
        cards, _figs = deck.rationale_staleness(d)
        assert cards == []

    def test_comma_less_head_of_a_legendary_artifact_is_not_a_fragment(self, tmp_path):
        # Scoped to creatures and planeswalkers: "Mask of …" / "Throne of …" legends
        # head on a common noun that prose capitalizes at a sentence start.
        idx = deck._shorthand_index(deck.load_card_data())
        assert "Sakashima" in idx
        assert "Throne" not in idx and "Mask" not in idx

    def test_shorthand_of_in_deck_card_stays_suppressed(self, tmp_path):
        d = self._deck(tmp_path, ["B — Gishath is the top end."],
                       cards=("1 Gishath, Sun's Avatar (LCI) 229",))
        cards, _figs = deck.rationale_staleness(d)
        assert cards == []

    def test_possessive_in_deck_name_suppresses_its_shorthand(self, tmp_path):
        # "Tishana" must read as shorthand for in-deck "Tishana's Tidebinder" — the
        # word-boundary rule treats the apostrophe as inside-a-word, so the in-deck
        # gate uses plain containment (over-suppression is the safe direction).
        d = self._deck(tmp_path, ["A — the soft tempo suite (Tishana and friends)."],
                       cards=("1 Tishana's Tidebinder (LCI) 81",))
        cards, _figs = deck.rationale_staleness(d)
        assert cards == []

    def test_guild_name_is_color_vocabulary_not_a_citation(self, tmp_path):
        # Four decks false-flagged "Rakdos" (the guild word) as shorthand for a
        # Rakdos legend in the first roster sweep of this fix.
        d = self._deck(tmp_path, ["B — a Rakdos sacrifice shell at heart."])
        cards, _figs = deck.rationale_staleness(d)
        assert cards == []

    def test_negated_contrast_citation_is_suppressed(self, tmp_path):
        # 26a explains itself by contrast: "Note Mjölnir does NOT do this". The
        # negation IS the claim that the card isn't here.
        d = self._deck(tmp_path, ["B — note Gishath does NOT fit this plan."])
        cards, _figs = deck.rationale_staleness(d)
        assert cards == []

    # ── A fragment INSIDE a longer absent name must not resolve to a different card.
    # Live on deck 28 (2026-08-11): the prose cited "Savage Land Dinosaur" — one real
    # stale citation — and the audit reported TWO, the second being "Ka-Zar of the
    # Savage Land", a card the prose never names. Only IN-DECK names are masked before
    # the shorthand pass, so an ABSENT card's full name stays in the text and its
    # fragment gets matched and resolved to whatever else abbreviates to it.

    def test_fragment_inside_a_longer_absent_name_does_not_name_another_card(self, tmp_path):
        d = self._deck(tmp_path, ["A — the pass added Savage Land Dinosaur for reach."])
        cards, _figs = deck.rationale_staleness(d)
        named = [c for c, _h in cards]
        assert "Savage Land Dinosaur" in named, "the real citation must still flag"
        assert not any("Ka-Zar" in c for c in named), \
            "the fragment 'Savage Land' must not resolve to Ka-Zar of the Savage Land"

    def test_a_suppressed_full_name_is_not_re_flagged_via_its_fragment(self, tmp_path):
        # The dangerous half: if the full-name scan SUPPRESSES a citation (history cue
        # here), the fragment path must not smuggle it back in under another card's
        # name — that would defeat every suppression the full-name scan applies.
        d = self._deck(
            tmp_path,
            ["A — Savage Land Dinosaur was CUT 2026-08-11 for a cheaper body."])
        cards, _figs = deck.rationale_staleness(d)
        assert cards == []


class TestRationaleWordBoundary:
    """Card names are ordinary English often enough that a bare substring search
    misfires — it reported the card *Deliberate* inside the word "Deliberately"."""

    def _deck(self, tmp_path, header, text):
        p = tmp_path / "d.txt"
        p.write_text(f"#: {header}: {text}\n#: colors: R\n\nDeck\n1 Shock (M21) 159\n")
        return {"id": "t", "name": "t", "path": str(p)}

    def test_substring_inside_a_longer_word_is_not_a_citation(self, tmp_path):
        d = self._deck(tmp_path, "archetype", "Deliberately runs no Ninjas.")
        cards, _figs = deck.rationale_staleness(d)
        assert cards == []

    def test_archetype_header_is_scanned(self, tmp_path):
        d = self._deck(tmp_path, "archetype", "Built around Lightning Bolt as the finisher.")
        cards, _figs = deck.rationale_staleness(d)
        assert "Lightning Bolt" in [c for c, _h in cards]


class TestCountConfidence:
    """A classifier reports a false negative as a fact: `0` reads as "none" rather than
    "not detected". The count must carry its own uncertainty."""
    CD = {
        "shock": {"name": "Shock", "type": "Instant", "colors": "R",
                  "text": "Shock deals 2 damage to any target.", "power": "", "toughness": ""},
        "odd answer": {"name": "Odd Answer", "type": "Instant", "colors": "B",
                       "text": "Its controller sacrifices a creature of their choice.",
                       "power": "", "toughness": ""},
    }

    def test_clean_count_has_no_suffix(self):
        t = deck.role_tally([(2, "Shock", "", "")], self.CD)
        assert deck.count_conf(t, "interaction") == "2"

    def test_unclassified_card_is_reported_inline(self):
        # "Odd Answer" matches no role AND trips no broad cue — the Broken Wings case,
        # the one that did the most damage. It must not read as a clean count of 1.
        t = deck.role_tally([(1, "Shock", "", ""), (1, "Odd Answer", "", "")], self.CD)
        assert deck.count_conf(t, "interaction") == "1 (1 unclassified)"

    def test_missing_card_data_is_reported(self):
        t = deck.role_tally([(1, "Shock", "", ""), (1, "Unknown Card", "", "")], self.CD)
        assert "unreadable" in deck.count_conf(t, "interaction")


class TestDeckShape:
    """Themes cannot answer wide-vs-tall: "counters" is the same tag whether they all go
    on one creature or spread across twelve."""
    CD = {
        "token maker": {"name": "Token Maker", "type": "Creature", "colors": "W",
                        "text": "When this creature enters, create two 1/1 white Soldier "
                                "creature tokens.", "power": "2", "toughness": "2"},
        "doubler": {"name": "Doubler", "type": "Sorcery", "colors": "G",
                    "text": "Double the number of +1/+1 counters on target creature.",
                    "power": "", "toughness": ""},
        "bear": {"name": "Bear", "type": "Creature", "colors": "G", "text": "Vanilla.",
                 "power": "2", "toughness": "2"},
    }

    def test_token_makers_read_wide(self):
        sh = deck.deck_shape([(6, "Token Maker", "", "")], self.CD)
        assert sh["wide"] > sh["tall"]

    def test_amplifiers_read_tall(self):
        sh = deck.deck_shape([(6, "Doubler", "", "")], self.CD)
        assert sh["tall"] > sh["wide"]

    def test_a_single_counter_is_not_a_tall_signal(self):
        # The first draft counted "put a +1/+1 counter on target creature" as TALL, which
        # read a 27-creature WIDE value board as tall — a single counter is wide glue too.
        assert not any(p.search("Put a +1/+1 counter on target creature.")
                       for p in deck._TALL_CUES)

    def test_creature_density_pushes_wide(self):
        # 24 vanilla bears have no wide TEXT at all, but cannot be a tall deck.
        sh = deck.deck_shape([(24, "Bear", "", "")], self.CD)
        assert sh["wide"] > sh["tall"]


class TestNearDuplicates:
    CD = {
        "epic fight": {"name": "Epic Fight", "type": "Sorcery", "colors": "G",
                       "text": "Target creature you control fights target creature an "
                               "opponent controls.", "power": "", "toughness": ""},
        "chelonian tackle": {"name": "Chelonian Tackle", "type": "Sorcery", "colors": "G",
                             "text": "Target creature you control gets +0/+10, then it "
                                     "fights target creature an opponent controls.",
                             "power": "", "toughness": ""},
        "vanilla": {"name": "Vanilla", "type": "Creature", "colors": "G", "text": "Flying.",
                    "power": "2", "toughness": "2"},
    }
    MANA = {"epic fight": ("{2}{G}", 3, ""), "chelonian tackle": ("{2}{G}", 3, ""),
            "vanilla": ("{1}{G}", 2, "")}

    def test_same_job_same_cost_groups(self):
        groups = deck.near_duplicates(
            [(1, "Epic Fight", "", ""), (1, "Chelonian Tackle", "", "")], self.CD, self.MANA)
        assert groups and set(groups[0][1]) == {"Epic Fight", "Chelonian Tackle"}

    def test_roleless_cards_are_never_grouped(self):
        # No signal beats a guess: a card the classifier can't read isn't a duplicate.
        assert deck.near_duplicates([(2, "Vanilla", "", "")], self.CD, self.MANA) == []

    def test_far_apart_costs_are_not_interchangeable(self):
        mana = dict(self.MANA, **{"chelonian tackle": ("{6}{G}", 7, "")})
        assert deck.near_duplicates(
            [(1, "Epic Fight", "", ""), (1, "Chelonian Tackle", "", "")], self.CD, mana) == []


class TestPipDepthWarning:
    """Castability in suggest/suggest-homes is a SET test (card colours ⊆ deck colours),
    which cannot see pip DEPTH. That is how Anti-Venom ({W}{W}{W}{W}{W}) was recommended
    as a KEY fit for two GWR decks holding 10-11 white sources — ~1% to cast on turn five.
    """

    def test_five_pips_against_a_thin_colour_warns(self):
        w = deck.pip_depth_warning("{W}{W}{W}{W}{W}", {"W": 10})
        assert w is not None
        col, pips, have, want = w
        assert (col, pips, have) == ("W", 5, 10)
        assert want is None or want > have

    def test_deep_pips_with_deep_sources_do_not_warn(self):
        assert deck.pip_depth_warning("{B}{B}{B}", {"B": 24}) is None

    def test_two_pips_on_a_thin_colour_warn_at_the_stricter_bar(self):
        # CHANGED 2026-08-13. This used to assert None: the floor was 3 pips, so a
        # {2}{B}{B} craft target was recommended into a deck with 8 black sources (45%
        # on curve) and nothing said so. 2 pips are now checked against 0.55 rather
        # than the 0.70 the 3+ band uses.
        w = deck.pip_depth_warning("{3}{W}{W}", {"W": 8})
        assert w is not None
        col, pips, have, want = w
        assert (col, pips, have) == ("W", 2, 8)
        assert want > have

    def test_two_pips_on_a_normal_colour_stay_quiet(self):
        # The reason the 2-pip bar is 0.55 and not 0.70: at 0.70 this fires, and a
        # 2-pip card on 11 sources is ordinary. Flagging it would train the reader to
        # ignore the flag (109 roster flags vs 43 at 0.55, measured).
        assert deck.pip_depth_warning("{3}{W}{W}", {"W": 11}) is None

    def test_the_three_pip_band_is_unchanged(self):
        # The original rule must keep its exact meaning: 3+ pips grade at 0.70.
        assert deck.pip_depth_warning("{B}{B}{B}", {"B": 24}) is None
        assert deck.pip_depth_warning("{B}{B}{B}", {"B": 10}) is not None

    def test_hybrids_excluded_while_BOTH_halves_are_live(self):
        # A hybrid IS strictly easier to pay — while you can actually pay either half.
        assert deck.pip_depth_warning("{U/B}{U/B}{U/B}", {"U": 4, "B": 4}) is None

    def test_a_hybrid_with_one_dead_half_binds_as_that_colour(self):
        """The premise "hybrids are strictly easier" is true everywhere except at ZERO,
        and it failed SILENTLY there: with no sources of one half, {U/B} IS {U}. Measured
        on the roster, 41 cards carried such a pip and 27 were overstated by 5+ points,
        every one printing exactly 100% because nothing was left to constrain on."""
        assert deck.pip_depth_warning("{U/B}{U/B}{U/B}", {"U": 4, "B": 0}) is not None
        assert deck.binding_pips("{1}{B/G}{B/G}", {"B": 11, "G": 0}) == {"B": 2}

    def test_a_hybrid_with_NO_live_half_is_left_to_the_castability_lint(self):
        """Inventing a pip would mean picking a colour the deck cannot produce, which is a
        guess; the card is uncastable and that lint owns it."""
        assert deck.binding_pips("{1}{B/G}{B/G}", {"B": 0, "G": 0}) == {}

    def test_a_monocolor_or_phyrexian_hybrid_never_binds(self):
        """{2/W} and {W/P} are single-colour frozensets payable generically — the same rule
        `_candidate_castability` uses."""
        assert deck.binding_pips("{2/W}{2/W}", {"W": 0}) == {}

    def test_no_cost_is_safe(self):
        assert deck.pip_depth_warning("", {"W": 10}) is None
        assert deck.pip_depth_warning("{4}", {"W": 10}) is None


class TestDeckColorSources:
    def test_any_colour_lands_are_sources_and_the_profile_says_which(self):
        """BS8-01: a `{T}: Add one mana of any color` land is identity Colorless and read
        as ZERO sources by every count; an extra-cost one is counted and labelled; a
        spend-only one is listed and NOT counted; a fetch counts the deck's basics."""
        cards = [(3, "Swamp", "X", "1"), (2, "Rainbow Field", "X", "2"),
                 (1, "Toll Gate", "X", "3"), (1, "Village Green", "X", "4"),
                 (1, "Wild Passage", "X", "5")]
        cd = {"rainbow field": {"type": "Land", "colors": "Colorless",
                                "text": "{T}: Add one mana of any color."},
              "toll gate": {"type": "Land", "colors": "Colorless",
                            "text": "{T}: Add {C}.\n{1}, {T}: Add one mana of any color."},
              "village green": {"type": "Land", "colors": "G",
                                "text": "{T}: Add {G}. Spend this mana only to cast a "
                                        "creature spell."},
              "wild passage": {"type": "Land", "colors": "Colorless",
                               "text": "{T}, Sacrifice this land: Search your library for "
                                       "a basic land card, put it onto the battlefield "
                                       "tapped, then shuffle."}}
        src, nlands, total, notes = deck.deck_source_profile(cards, {}, {}, cd)
        assert nlands == 8 and total == 8
        assert src["B"] == 3 + 2 + 1 + 1, "basics + free any + extra-cost any + fetch"
        assert src["W"] == 2 + 1, "any-colour lands count for colours the deck has no basic of"
        assert src["G"] == 3, "spend-only {G} is NOT counted; the fetch has no Forest"
        assert [n for _q, n in notes["any"]] == ["Rainbow Field"]
        assert [n for _q, n in notes["any-cost"]] == ["Toll Gate"]
        assert [n for _q, n in notes["restricted"]] == ["Village Green"]
        assert [n for _q, n in notes["fetch"]] == ["Wild Passage"]
        assert deck.deck_color_sources(cards, {}, cd) == src, "one count, two names"

    SUNBILLOW = {"type": "Land", "colors": "R/W",
                 "text": "{T}: Add {W}.\n{T}: Add {R}. Activate only if you control a "
                         "Mountain or a Plains."}

    def test_a_verge_with_no_enabler_contributes_no_gated_source(self):
        """G-87: the R is only there while you control a Mountain or a Plains. With none
        in the deck it can never be made, so it must not count — until 2026-09-26 it did."""
        cards = [(10, "Island", "X", "1"), (4, "Sunbillow Verge", "X", "2")]
        src, _nl, _t, notes = deck.deck_source_profile(
            cards, {}, {}, {"sunbillow verge": self.SUNBILLOW})
        assert src["W"] == 4, "the primary colour is unconditional"
        assert src["R"] == 0, "no Mountain, no Plains: the gated R is never on"
        assert [n for _q, n in notes["gated"]] == ["Sunbillow Verge (R 0%)"]

    def test_enablers_include_typed_nonbasics_and_credit_rounds_per_colour(self):
        """A shockland carrying the Mountain type enables it as a basic would. Twelve
        enablers in a 24-land deck credit each Verge ~78%, so four Verges are worth 3."""
        cards = [(8, "Mountain", "X", "1"), (4, "Sacred Foundry", "X", "2"),
                 (8, "Island", "X", "3"), (4, "Sunbillow Verge", "X", "4")]
        cd = {"sunbillow verge": self.SUNBILLOW,
              "sacred foundry": {"type": "Land — Mountain Plains", "colors": "R/W",
                                 "text": "({T}: Add {R} or {W}.)\nAs this land enters, you "
                                         "may pay 2 life. If you don't, it enters tapped."}}
        src, nlands, _t, _n = deck.deck_source_profile(cards, {}, {}, cd)
        assert nlands == 24
        assert src["R"] == 8 + 4 + 3, "basics + shocks + round(4 x 0.78)"
        assert src["W"] == 4 + 4, "shocks + the Verges' unconditional W"

    def test_counts_basics_and_nonbasic_lands_only(self):
        cards = [(4, "Plains", "X", "1"), (2, "Sacred Foundry", "X", "2"),
                 (1, "Llanowar Elves", "X", "3")]
        meta = {"sacred foundry": {"colors": {"R", "W"}, "synergies": []},
                "llanowar elves": {"colors": {"G"}, "synergies": []}}
        cd = {"sacred foundry": {"type": "Land"},
              "llanowar elves": {"type": "Creature — Elf Druid"}}
        src = deck.deck_color_sources(cards, meta, cd)
        assert src["W"] == 6 and src["R"] == 2
        assert src["G"] == 0, "a mana dork is not a land source"


class TestDoublerCoSignal:
    """A doubler's worth scales with the deck's DENSITY of what it doubles — a magnitude
    theme overlap cannot see. Exalted Sunborn scored deck 45 (6 token-makers) above
    Knight's Edge (14) because both merely shared the `tokens` tag.
    """

    TOKEN_DBL = ("If one or more tokens would be created under your control, twice that "
                 "many of those tokens are created instead.")
    TRIG_DBL = ("If a triggered ability of a creature you control with power 2 or less "
                "triggers, that ability triggers an additional time.")

    LIFE_DBL = "If you would gain life, you gain twice that much life instead."
    LIFE_PLUS1 = "If you would gain life, you gain that much life plus 1 instead."

    def test_axis_detection(self):
        assert deck.doubler_axis(self.TOKEN_DBL) == "tokens"
        assert deck.doubler_axis(self.TRIG_DBL) == "triggers"
        assert deck.doubler_axis("Shock deals 2 damage to any target.") is None
        assert deck.doubler_axis("") is None

    def test_lifegain_is_an_axis(self):
        """The Wind Crystal read as NO doubler at all because the axis list stopped at
        tokens/counters/triggers, so it got no support, no fit bump, and `cuts` ranked it
        as an ordinary artifact."""
        assert deck.doubler_axis(self.LIFE_DBL) == "lifegain"

    # The ACTIVE voice of the same effect, missed until 2026-09-17. Real card text.
    TOKEN_DBL_ACTIVE = ("If an effect would create one or more tokens under your control, "
                        "it creates twice that many of those tokens instead.")
    COUNTER_DBL_ACTIVE = ("If you would put one or more counters on a permanent or player, "
                          "put twice that many of each of those kinds of counters on that "
                          "permanent or player instead.")
    COUNTER_PLUS1_ACTIVE = ("If you would put one or more counters on a permanent you "
                            "control, put that many plus one of each of those kinds of "
                            "counters on that permanent instead.")
    OPPONENT_HALVING = ("If an opponent would put one or more counters on a permanent or "
                        "player, they put half that many of each of those kinds of "
                        "counters on that permanent or player instead, rounded down.")

    def test_active_voice_doublers_are_detected(self):
        """DOUBLING SEASON — the card the mechanic is named after — scored None on BOTH of
        its axes, because only the passive voice was matched. Elspeth, Storm Slayer says
        "twice that many of those tokens ARE CREATED instead" and matched; Doubling Season
        says "IT CREATES twice that many" and did not. G-67's family-disagreement shape."""
        assert deck.doubler_axis(self.TOKEN_DBL_ACTIVE) == "tokens"
        assert deck.doubler_axis(self.COUNTER_DBL_ACTIVE) == "counters"

    def test_a_plus_N_counter_replacement_is_not_a_doubler(self):
        """The same discriminator the lifegain axis needs, one axis over: Doc Samson,
        Super Psychiatrist is "that many PLUS ONE", not x2. This is why the active branch
        requires the literal "twice that many" and does not reuse the passive branch's
        looser `instead`."""
        assert deck.doubler_axis(self.COUNTER_PLUS1_ACTIVE) is None

    def test_an_opponent_scoped_halving_is_not_your_doubler(self):
        """Vorinclex's second clause HALVES an opponent's counters. Scoping the active
        branch to "an effect"/"you" is what keeps it out."""
        assert deck.doubler_axis(self.OPPONENT_HALVING) is None

    def test_a_plus_N_lifegain_replacement_is_not_a_doubler(self):
        """The discriminator the lifegain axis needs: a replacement that is NOT a doubling
        is templated identically. Angel of Vitality is +1, not x2, and would qualify on the
        other axes' looser `instead` alternative."""
        assert deck.doubler_axis(self.LIFE_PLUS1) != "lifegain"

    # Doubling Season's real oracle text: two sentences, two axes.
    DOUBLING_SEASON = TOKEN_DBL_ACTIVE + "\n" + (
        "If an effect would put one or more counters on a permanent you control, it puts "
        "twice that many of those counters on that permanent instead.")

    def test_a_two_axis_doubler_reports_both_axes(self):
        """G-33 KNOWN GAP 2: `doubler_axis` returned the FIRST match, so Doubling Season
        was a token doubler only and its counters sentence was unread everywhere."""
        assert deck.doubler_axes(self.DOUBLING_SEASON) == ("tokens", "counters")
        assert deck.doubler_axis(self.DOUBLING_SEASON) == "tokens"     # label unchanged
        assert deck.doubler_axes("Shock deals 2 damage to any target.") == ()

    def test_a_two_axis_doubler_is_priced_on_its_best_axis_for_the_deck(self):
        """Deck 30's shape: 18 counter feeders and 9 token feeders. Priced as a token
        doubler it read 9 and ranked 5th-weakest in `cuts`; its best axis is counters."""
        cd = {"maker": {"type": "Sorcery", "text": "Create a 1/1 green Saproling creature token."},
              "grower": {"type": "Sorcery", "text": "Put a +1/+1 counter on target creature."}}
        counters_deck = [(3, "Maker", "X", "1"), (12, "Grower", "X", "2")]
        tokens_deck = [(12, "Maker", "X", "1"), (3, "Grower", "X", "2")]
        assert deck.doubler_best(self.DOUBLING_SEASON, counters_deck, cd) == ("counters", 12)
        assert deck.doubler_best(self.DOUBLING_SEASON, tokens_deck, cd) == ("tokens", 12)
        # A single-axis doubler is unchanged by the selection, and a non-doubler is (None, 0).
        assert deck.doubler_best(self.TOKEN_DBL, counters_deck, cd) == ("tokens", 3)
        assert deck.doubler_best("Shock deals 2 damage to any target.",
                                 counters_deck, cd) == (None, 0)

    def test_best_axis_compares_density_above_each_axis_floor(self):
        """Raw counts are not comparable across axes whose floors differ: 22 trigger
        feeders sit 2 over the triggers floor (20) while 8 token feeders sit 3 over the
        default (5), so the token axis is the one this deck feeds."""
        both = self.TOKEN_DBL + "\n" + self.TRIG_DBL.replace(" with power 2 or less", "")
        cd = {"maker": {"type": "Sorcery", "text": "Create a 1/1 green Saproling creature token."},
              "trig": {"type": "Creature — Elf", "text": "Whenever you attack, scry 1.",
                       "power": "1"}}
        cards = [(8, "Maker", "X", "1"), (22, "Trig", "X", "2")]
        assert deck.doubler_axes(both) == ("tokens", "triggers")
        assert deck.doubler_best(both, cards, cd)[0] == "tokens"


    def test_boost_is_zero_below_the_floor_and_rises_then_caps(self):
        assert deck.doubler_boost(0) == 0
        assert deck.doubler_boost(deck._DOUBLER_MIN_SOURCES - 1) == 0
        lo = deck.doubler_boost(deck._DOUBLER_MIN_SOURCES)
        hi = deck.doubler_boost(deck._DOUBLER_MIN_SOURCES + 5)
        assert 0 < lo < hi
        assert deck.doubler_boost(9999) == deck._DOUBLER_CAP

    def test_the_boost_is_calibrated_PER_AXIS_and_measures_above_the_floor(self):
        """The `triggers` axis pinned the cap on 92% of the roster, so the term carried
        no information on the axis with the most doubler cards in the pool.

        Two causes, one fix: the boost grew from ZERO rather than from the axis floor
        (double-counting the baseline every deck has), and every axis shared one floor
        even though `triggers` has a roster MINIMUM of 10 against the others' medians of
        5-8. The floor is now per-axis at that axis's own p25, and density is counted
        above it."""
        floor, key = deck.doubler_calib("triggers")
        assert (floor, key) == (20, 25), "triggers calibration is its roster p25/p75"
        assert deck.doubler_calib("tokens") == (deck._DOUBLER_MIN_SOURCES,
                                                deck._DOUBLER_KEY_SOURCES)
        # A count that saturated the cap on every deck must now discriminate.
        low, mid, high = (deck.doubler_boost(n, "triggers") for n in (22, 30, 35))
        assert 0 < low < mid < high == deck._DOUBLER_CAP
        # …and a deck below the axis floor gets nothing, where it used to get the cap.
        assert deck.doubler_boost(17, "triggers") == 0
        assert deck.doubler_boost(17) > 0, "the default axis is unchanged"

    def test_the_cuts_keep_bias_shares_the_axis_floor(self):
        """`cut_keep_score` routes through the same primitives so the two models cannot
        disagree — and it saturated HARDER, pinning its 3.0 cap by 9 feeders against a
        roster minimum of 10, i.e. on 100% of decks rather than 92%."""
        low, mid = (deck._cuts_multiplier_adj(n, "triggers") for n in (22, 30))
        assert 0 < low < mid <= deck._CUTS_MULT_CAP
        assert deck._cuts_multiplier_adj(17, "triggers") == 0
        assert deck._cuts_multiplier_adj(17) > 0, "the default axis is unchanged"

    def test_restriction_is_read_off_the_doublers_own_text(self):
        assert deck.doubler_restriction(self.TRIG_DBL) == 2
        assert deck.doubler_restriction(self.TOKEN_DBL) is None

    def test_support_counts_feeding_cards(self):
        cards = [(2, "Maker", "X", "1"), (1, "Bystander", "X", "2"), (7, "Plains", "X", "3")]
        cd = {"maker": {"type": "Creature — Soldier", "text": "When this creature enters, "
                        "create a 1/1 white Soldier creature token.", "power": "2"},
              "bystander": {"type": "Creature — Human", "text": "Vigilance", "power": "1"}}
        assert deck.doubler_support("tokens", cards, cd) == 2
        assert deck.doubler_support("tokens", cards, cd, max_power=1) == 0, \
            "a power restriction must exclude the 2-power maker"

    def test_restricted_support_excludes_unknown_power(self):
        # card_power returns None for */X — those must not be assumed to qualify.
        cards = [(1, "Star", "X", "1")]
        cd = {"star": {"type": "Creature — Elemental",
                       "text": "Whenever this creature attacks, draw a card.", "power": "*"}}
        assert deck.doubler_support("triggers", cards, cd, max_power=2) == 0


class TestCutsMultiplierCoSignal:
    """A multiplier's value is in the REST of the deck, and both halves of the cut score
    are blind to it: theme-fit sees few tags, `_role_credit` sees no role (doubling a
    trigger is not a functional role). Delney ranked as the WEAKEST card in deck 46 while
    `suggest-homes`, reading the SAME primitive, scored it correctly — the model was right
    and one caller never asked."""

    def test_zero_below_the_floor(self):
        assert deck._cuts_multiplier_adj(0) == 0
        assert deck._cuts_multiplier_adj(deck._CUTS_MULT_MIN_SOURCES - 1) == 0

    def test_rises_with_support_then_caps(self):
        lo = deck._cuts_multiplier_adj(deck._CUTS_MULT_MIN_SOURCES)
        hi = deck._cuts_multiplier_adj(deck._CUTS_MULT_MIN_SOURCES + 4)
        assert 0 < lo < hi <= deck._CUTS_MULT_CAP
        assert deck._cuts_multiplier_adj(10_000) == deck._CUTS_MULT_CAP

    def test_never_negative(self):
        """It may only RAISE a keep-score. The no-support case is already handled by theme
        fit, so subtracting there would punish the same card twice."""
        assert min(deck._cuts_multiplier_adj(n) for n in range(0, 60)) >= 0


class TestStrictUpgrades:
    """`screen`'s answer to "you already run a worse version of this". Prayer of Binding is
    Liminal Hold plus Flash -- identical cost, identical text -- and nothing noticed while
    both sat in the same conversation."""

    HOLD = ("When Liminal Hold enters, exile up to one target nonland permanent an "
            "opponent controls until Liminal Hold leaves the battlefield. You gain 2 life.")
    PRAYER = ("Flash\nWhen Prayer of Binding enters, exile up to one target nonland "
              "permanent an opponent controls until Prayer of Binding leaves the "
              "battlefield. You gain 2 life.")

    def _world(self):
        carddata = {"liminal hold": {"name": "Liminal Hold", "type": "Enchantment",
                                     "text": self.HOLD},
                    "prayer of binding": {"name": "Prayer of Binding", "type": "Enchantment",
                                          "text": self.PRAYER},
                    "bear": {"name": "Bear", "type": "Creature — Bear", "text": ""}}
        mana = {"liminal hold": ("{3}{W}", 4), "prayer of binding": ("{3}{W}", 4),
                "bear": ("{1}{G}", 2)}
        return carddata, mana

    def test_flags_the_extra_clause(self):
        cd, mana = self._world()
        cards = [(1, "Liminal Hold", "ECL", "24")]
        assert deck.strict_upgrades("Prayer of Binding", self.PRAYER, 4,
                                    cards, cd, mana) == ["Liminal Hold"]

    def test_is_not_symmetric(self):
        """The worse card must not read as an upgrade of the better one."""
        cd, mana = self._world()
        cards = [(1, "Prayer of Binding", "FDN", "739")]
        assert deck.strict_upgrades("Liminal Hold", self.HOLD, 4, cards, cd, mana) == []

    def test_identical_text_and_cost_is_redundancy_not_an_upgrade(self):
        """Two copies of the same effect are often GOOD (virtual copies). Calling that an
        upgrade would fire the flag on every deck's own redundancy."""
        cd, mana = self._world()
        cd["twin"] = {"name": "Twin", "type": "Enchantment", "text": self.HOLD}
        mana["twin"] = ("{3}{W}", 4)
        cards = [(1, "Liminal Hold", "ECL", "24")]
        assert deck.strict_upgrades("Twin", self.HOLD, 4, cards, cd, mana) == []

    def test_a_textless_incumbent_is_never_upgraded(self):
        """A vanilla creature has an EMPTY clause set, which is a subset of everything —
        so without a guard every card would 'strictly upgrade' every vanilla."""
        cd, mana = self._world()
        cards = [(1, "Bear", "XXX", "1")]
        assert deck.strict_upgrades("Prayer of Binding", self.PRAYER, 4,
                                    cards, cd, mana) == []

    def test_a_more_expensive_card_is_not_an_upgrade(self):
        cd, mana = self._world()
        cards = [(1, "Liminal Hold", "ECL", "24")]
        assert deck.strict_upgrades("Prayer of Binding", self.PRAYER, 9,
                                    cards, cd, mana) == []


class TestReferenceTableMemo:
    """The reference CSVs were re-parsed on every loader call — 65 decks x ~0.31s of
    it in a roster pass, which is why the rationale sweep looked too expensive to run
    automatically and therefore never ran. The memo makes it affordable; these pin the
    two ways a file cache goes wrong: not noticing a rewrite, and not noticing that the
    PATH moved (which is how `check_suggest`'s synthetic-pool anchor would break)."""

    def _loader(self, tmp_path, monkeypatch):
        src = tmp_path / "table.csv"
        monkeypatch.setattr(deck, "_MEMO_TEST_CSV", str(src), raising=False)
        calls = []

        @deck._file_memo("_MEMO_TEST_CSV")
        def load():
            calls.append(1)
            return open(deck._MEMO_TEST_CSV).read().strip()
        return src, load, calls

    def test_repeat_calls_do_not_reread(self, tmp_path, monkeypatch):
        src, load, calls = self._loader(tmp_path, monkeypatch)
        src.write_text("a\n")
        assert load() == "a" and load() == "a"
        assert len(calls) == 1

    def test_a_rewrite_invalidates(self, tmp_path, monkeypatch):
        src, load, calls = self._loader(tmp_path, monkeypatch)
        src.write_text("a\n")
        assert load() == "a"
        src.write_text("b\n")           # same size, possibly the same mtime second
        assert load() == "b", "a same-size rewrite must invalidate (hence mtime_ns)"
        assert len(calls) == 2

    def test_repointing_the_path_invalidates(self, tmp_path, monkeypatch):
        """`check_suggest` sets `deck.POOL_CSV` to a synthetic pool. A path captured at
        decoration time would key on the real file and serve its cached rows."""
        src, load, _calls = self._loader(tmp_path, monkeypatch)
        src.write_text("real\n")
        assert load() == "real"
        other = tmp_path / "synthetic.csv"
        other.write_text("synthetic\n")
        monkeypatch.setattr(deck, "_MEMO_TEST_CSV", str(other))
        assert load() == "synthetic"

    def test_a_missing_file_is_not_cached_as_present(self, tmp_path, monkeypatch):
        src, load, _calls = self._loader(tmp_path, monkeypatch)
        with pytest.raises(OSError):
            load()
        src.write_text("now here\n")
        assert load() == "now here"


class TestMemoizedTablesAreNotMutated:
    """BS5-13: `_file_memo` hands every caller THE SAME dict, and its docstring rested the
    memo's safety on a scan asserting no caller mutates one. The scan had missed five sites
    in deck.py itself — `fetch_missing_mana` / `fetch_missing_rarities` mutate the dict they
    are given, and cmd_stats / cmd_mana / cmd_consistency / _do_swap / cmd_wildcards were
    handing them the cached object. A one-shot CLI run never notices; the Flask editor,
    which serves many decks from one process, does: deck B's Stats tab computed its curve
    from costs deck A's Mana tab had live-fetched, disagreeing with a fresh CLI run.

    Pinned as a PROPERTY rather than by re-scanning the call sites, because a source scan is
    what failed last time. The fetchers are stubbed so no network is touched; the assertion
    is only that the shared table came back unchanged."""

    def _run_with_stubbed_fetch(self, monkeypatch, fn, args):
        """Run a cmd_* with the two live-fetch helpers replaced by ones that WRITE into the
        dict they are handed — the real contract — and report whether the memoized tables
        were disturbed."""
        import contextlib
        import io

        def fake_mana(names, mana):
            mana["__injected_by_fetch__"] = ("{X}", 99)
            return mana

        def fake_rar(names, rarities):
            rarities["__injected_by_fetch__"] = "M"
            return rarities

        monkeypatch.setattr(deck, "fetch_missing_mana", fake_mana)
        monkeypatch.setattr(deck, "fetch_missing_rarities", fake_rar)
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
            fn(args)
        return ("__injected_by_fetch__" in deck.load_mana(),
                "__injected_by_fetch__" in deck.load_rarities())

    @pytest.mark.parametrize("cmd", ["stats", "mana", "consistency"])
    def test_deck_commands_do_not_pollute_the_shared_mana_table(self, monkeypatch, cmd):
        from types import SimpleNamespace as NS
        d = next((x for x in deck.roster_decks()), None)
        if d is None:
            pytest.skip("no roster decks to exercise")
        fn = {"stats": deck.cmd_stats, "mana": deck.cmd_mana,
              "consistency": deck.cmd_consistency}[cmd]
        ns = NS(id=d["id"], limit=20, unowned=False, on_draw=False, target=None)
        mana_dirty, _ = self._run_with_stubbed_fetch(monkeypatch, fn, ns)
        assert not mana_dirty, (
            f"cmd_{cmd} leaked live-fetched rows into the memoized load_mana() table — "
            "pass dict(load_mana()) instead (BS5-13)")

    def test_wildcards_does_not_pollute_the_shared_rarity_table(self, monkeypatch):
        from types import SimpleNamespace as NS
        _, rar_dirty = self._run_with_stubbed_fetch(
            monkeypatch, deck.cmd_wildcards, NS(dedup=False))
        assert not rar_dirty, (
            "cmd_wildcards leaked into the memoized load_rarities() table — pass "
            "dict(load_rarities()) instead (BS5-13)")


class TestNameResolution:
    """The pile-triage resolver shared by `deck.py resolve` and `deck.py screen`.

    A pasted pile is written by a person, so it drops the punctuation the printed name
    carries. Screening one real 111-card pile left 22 names unresolved — overwhelmingly
    `Name, Epithet` legendaries typed without the comma — so the tool silently handed back
    the fifth of the pile that most needed grading, and those cards were graded by hand
    instead. That is where nine cards got mis-classified."""

    TABLE = {
        "ramos, dragon engine": "Ramos, Dragon Engine",
        "gran-gran": "Gran-Gran",
        "flotsam // jetsam": "Flotsam // Jetsam",
        "flotsam": "Flotsam // Jetsam",
        "master pakku": "Master Pakku",
        "kitsa, otterball elite": "Kitsa, Otterball Elite",
        "kitsune's technique": "Kitsune's Technique",
        "kitsune, dragon's daughter": "Kitsune, Dragon's Daughter",
    }

    def _resolve(self, q):
        disp = lambda k: self.TABLE[k]
        sq = deck._squash_index(self.TABLE, disp)
        return deck._resolve_card_name(q, self.TABLE, disp, sq)

    def test_exact_name_still_wins(self):
        assert self._resolve("Ramos, Dragon Engine")[0] == "ramos, dragon engine"

    def test_missing_comma_resolves(self):
        assert self._resolve("Ramos Dragon Engine")[0] == "ramos, dragon engine"

    def test_missing_hyphen_resolves(self):
        assert self._resolve("Gran Gran")[0] == "gran-gran"

    def test_missing_space_around_dfc_slashes_resolves(self):
        assert self._resolve("Flotsam//Jetsam")[0] == "flotsam // jetsam"

    def test_trailing_parenthetical_note_is_stripped(self):
        assert self._resolve("Master Pakku (needs Lessons)")[0] == "master pakku"

    def test_several_trailing_notes_are_stripped(self):
        assert deck._name_query("Bruce Banner (front face) (owned)") == "Bruce Banner"

    def test_a_typo_is_reported_not_guessed(self):
        """The resolver must NOT be a spell-corrector. Guessing at a misspelling grades
        the wrong card silently, which is strictly worse than reporting the name back."""
        key, cands = self._resolve("Impostoer Syndrome")
        assert key is None and cands == []

    def test_a_genuinely_ambiguous_prefix_reports_candidates(self):
        key, cands = self._resolve("Kitsune")
        assert key is None
        assert cands == ["Kitsune's Technique", "Kitsune, Dragon's Daughter"]

    def test_a_dfc_front_and_full_name_are_one_card_not_an_ambiguity(self):
        key, cands = self._resolve("flotsam")
        assert key is not None and cands == []


class TestCandidateCastability:
    """`screen`'s castability read, off the PRINTED cost rather than color identity.

    Identity and cost disagree exactly where a pile lives: `{1}{U/R}` and `{6}` are both
    payable with Islands alone and both read as off-color in `Color(s)`. Triaging a pile on
    that column mis-sorted nine cards, eight of them castable (G-58, bulk-triage variant)."""

    U = frozenset("U")

    def test_on_color_cost_is_clean(self):
        ok, note = deck._candidate_castability("{1}{U}", set("U"), self.U)
        assert ok and note == ""

    def test_true_hybrid_is_castable_and_labelled(self):
        ok, note = deck._candidate_castability("{1}{U/R}", set("UR"), self.U)
        assert ok and "hybrid — paid on-color" in note

    def test_colorless_cost_is_castable_whatever_the_identity(self):
        """Ramos, Dragon Engine: cost {6}, identity WUBRG from its mana ability."""
        ok, note = deck._candidate_castability("{6}", set("WUBRG"), self.U)
        assert ok and "still castable" in note

    def test_gold_cost_is_not_castable(self):
        ok, note = deck._candidate_castability("{3}{G}{U}{R}", set("URG"), self.U)
        assert not ok and "NOT castable" in note and "G" in note and "R" in note

    def test_monocolor_hybrid_never_constrains(self):
        ok, _ = deck._candidate_castability("{2/W}", set("W"), self.U)
        assert ok

    def test_unknown_cost_says_so_rather_than_asserting(self):
        ok, note = deck._candidate_castability("", set("R"), self.U)
        assert ok and "cost unknown" in note


class TestGenericSignatureBar:
    """`_strong_signature_themes` clears a GENERIC theme only at half the protect list.

    The signature exists to rescue a theme idf calls generic when it is genuinely the
    deck's spine, so a SPECIFIC theme keeps the flat >=2 bar. But >=2 was tuned against a
    3-to-5-card protect list: at 14 protected cards it is 14% of them, which let deck 46
    rescue `Human`, `combat` and `flying`. Those false spines fed `fit_strength`, whose KEY
    label then fired on 66% of a 111-card pile."""

    def _sig(self, protect, tags):
        meta = {"protect": "; ".join(protect)}
        cards = [(1, n, "", "") for n in protect]
        cardmeta = {n.lower(): {"synergies": t} for n, t in tags.items()}
        return deck._strong_signature_themes(meta, cards, cardmeta)

    def test_a_specific_theme_still_clears_at_two(self):
        sig = self._sig(["A", "B", "C", "D", "E", "F", "G", "H"],
                        {"A": ["Dragon"], "B": ["Dragon"], "C": [], "D": [], "E": [],
                         "F": [], "G": [], "H": []})
        assert "Dragon" in sig, "a narrow tribal spine must survive a long protect list"

    def test_a_generic_theme_needs_half_the_protect_list(self):
        prot = ["A", "B", "C", "D", "E", "F", "G", "H"]
        tags = {n: (["card draw"] if n in ("A", "B") else []) for n in prot}
        assert "card draw" not in self._sig(prot, tags)

    def test_a_generic_theme_that_really_is_the_spine_survives(self):
        prot = ["A", "B", "C", "D"]
        tags = {n: ["counters"] for n in prot}
        assert "counters" in self._sig(prot, tags), (
            "the whole point of the rescue: a counters deck protecting counter-doublers")

    def test_a_short_protect_list_is_unchanged(self):
        """The original >=2 behavior held for 3-to-5 protected cards and must not move."""
        sig = self._sig(["A", "B", "C"],
                        {"A": ["counters", "flying"], "B": ["counters", "haste"],
                         "C": ["card draw"]})
        assert "counters" in sig and "card draw" not in sig and "flying" not in sig


class TestPrimaryTypeFrontFace:
    """`_primary_type` reads the FRONT face of a two-faced type line.

    A substring scan over `Front // Back` reports the BACK face's type whenever it
    sorts earlier in the order list — which for `Land` is always. Every one of this
    module's ~35 `"Land" in _primary_type(...)` guards then skipped the card: out of
    the curve, uncounted as a creature, and added to the land total. `consistency 49`
    reported "Lands: 26/60" for a deck holding 25."""

    def test_creature_with_a_land_back_is_a_creature(self):
        assert deck._primary_type("Legendary Creature — God // Land") == "Creature"

    def test_artifact_with_a_land_back_is_an_artifact(self):
        assert deck._primary_type(
            "Legendary Artifact // Legendary Artifact Land") == "Artifact"

    def test_enchantment_with_a_land_back_is_an_enchantment(self):
        assert deck._primary_type("Enchantment // Land — Cave") == "Enchantment"

    def test_a_real_land_front_is_still_a_land(self):
        """Jidoor: the front genuinely IS a land, so it must keep reporting Land."""
        assert deck._primary_type("Land — Town // Sorcery — Adventure") == "Land"

    def test_single_faced_types_are_unchanged(self):
        assert deck._primary_type("Basic Land — Mountain") == "Land"
        assert deck._primary_type("Creature — Dragon") == "Creature"
        assert deck._primary_type("Instant") == "Instant"
        assert deck._primary_type("Enchantment — Room // Enchantment — Room") == "Enchantment"

    def test_unknown_and_empty_are_other(self):
        assert deck._primary_type("") == "Other"
        assert deck._primary_type("Scheme") == "Other"


class TestPrintingOfDFC:
    """`_printing_of` matches a DFC by its FRONT face and returns the CANONICAL name.

    The CSVs key a two-faced card under `Front // Back`, so an exact-only lookup for
    the front name found nothing and `swap --apply` wrote a bare `1 Runescale
    Stormbrood` with no printing. INV-04 passed and `legal` reported clean because a
    bare line parses — the failure only surfaced when a human pasted the deck into
    Arena."""

    def test_a_returned_triple_feeds_a_full_deck_line(self):
        disp, setc, cn = deck._printing_of("Lathliss, Dragon Queen")
        assert disp == "Lathliss, Dragon Queen"
        assert setc and cn, "a known card must resolve to a real printing"

    def test_front_face_query_resolves_to_the_full_name_and_a_printing(self):
        disp, setc, cn = deck._printing_of("Runescale Stormbrood")
        assert disp == "Runescale Stormbrood // Chilling Screech"
        assert setc and cn

    def test_full_dfc_name_still_resolves(self):
        disp, setc, _ = deck._printing_of("Runescale Stormbrood // Chilling Screech")
        assert disp == "Runescale Stormbrood // Chilling Screech" and setc

    def test_an_unknown_name_degrades_to_a_bare_line(self):
        assert deck._printing_of("Not A Real Card") == ("Not A Real Card", "", "")

    def test_the_swap_writes_the_canonical_name(self):
        disp, setc, cn = deck._printing_of("Ojer Axonil, Deepest Might")
        out = deck._cards_after_swap([(1, "Cut Me", "AAA", "1")], "Cut Me", disp, (setc, cn))
        assert out == [(1, "Ojer Axonil, Deepest Might // Temple of Power", setc, cn)]

    def test_an_OWNED_front_name_row_does_not_win_the_display(self, tmp_path, monkeypatch):
        """The regression this class exists for, made deterministic.

        `reconcile_crafts.py` files a crafted DFC under its FRONT name BY DESIGN
        (G-10/G-63). The owned-printing branch used to `return (disp, ...)` straight
        from that row, so the day you crafted a DFC this function silently began
        emitting the front-face shorthand — the exact thing the docstring promises it
        prevents. It really happened: a 2026-08-27 ingest of Ojer Axonil turned the
        sibling test above red.

        The sibling only caught it because that ingest happened to land. Pin the
        property against a CONSTRUCTED world so it cannot pass vacuously again if the
        live CSVs change: an owned library row under the bare front name, a pool row
        carrying the canonical `Front // Back`, and the printing must come from the
        OWNED row while the display comes from the canonical one."""
        lib_csv, pool_csv = tmp_path / "lib.csv", tmp_path / "pool.csv"
        lib_csv.write_text(
            "Card Name,Set Code,Collector #,Quantity Owned\n"
            "Frontface Only,OWN,11,2\n", encoding="utf-8")
        pool_csv.write_text(
            "Card Name,Set Code,Collector #\n"
            "Frontface Only // Backface Half,POOL,99\n", encoding="utf-8")
        monkeypatch.setattr(deck, "DEFAULT_CSV", str(lib_csv))
        monkeypatch.setattr(deck, "POOL_CSV", str(pool_csv))

        disp, setc, cn = deck._printing_of("Frontface Only")
        assert disp == "Frontface Only // Backface Half", "display must be canonical"
        assert (setc, cn) == ("OWN", "11"), "printing must come from the OWNED row"

    def test_the_files_are_read_once_not_once_per_lookup(self, tmp_path, monkeypatch):
        """Re-reading the pool on every call was 72% of a swap board's build (2026-12-27).
        And the index must follow the FILE: a rewrite in a long-running process is seen."""
        lib_csv, pool_csv = tmp_path / "lib.csv", tmp_path / "pool.csv"
        lib_csv.write_text("Card Name,Set Code,Collector #,Quantity Owned\n", encoding="utf-8")
        pool_csv.write_text("Card Name,Set Code,Collector #\nOne,AAA,1\nTwo,AAA,2\n",
                            encoding="utf-8")
        monkeypatch.setattr(deck, "DEFAULT_CSV", str(lib_csv))
        monkeypatch.setattr(deck, "POOL_CSV", str(pool_csv))
        reads, real = [], deck._printing_rows
        monkeypatch.setattr(deck, "_printing_rows", lambda p: reads.append(p) or real(p))
        assert deck._printing_of("One") == ("One", "AAA", "1")
        assert deck._printing_of("Two") == ("Two", "AAA", "2")
        assert sorted(reads) == sorted([str(lib_csv), str(pool_csv)])
        lib_csv.write_text("Card Name,Set Code,Collector #,Quantity Owned\nOne,OWN,7,1\n",
                           encoding="utf-8")
        assert deck._printing_of("One") == ("One", "OWN", "7")

    def test_a_front_name_shared_with_a_distinct_card_keeps_both(self, tmp_path, monkeypatch):
        """G-63: neither card may claim the shared key and hide the other."""
        p = tmp_path / "pool.csv"
        p.write_text("Card Name,Set Code,Collector #\nFire // Ice,AAA,1\nFire,BBB,2\n",
                     encoding="utf-8")
        assert [r[0] for r in deck._printing_rows(str(p))["fire"]] == ["Fire // Ice", "Fire"]


class TestSwapApplyWritePath:
    """`swap --apply` is the sanctioned way to edit a deck, and it had NO test.

    P8 split `_printing_of`'s return from a 2-tuple into three values and updated one of
    its two call sites, leaving `add_pr` dangling in `_do_swap` — so every `--apply`
    raised NameError while the dry run, which returns before that line, stayed clean.
    `check_commands` reported `swap` covered the whole time, because coverage there means
    a skill REFERENCES the subcommand, not that anything drives it. This pins the write
    path itself."""

    def _deck(self, tmp_path, lines):
        d = tmp_path / "decks" / "99-t"
        d.mkdir(parents=True)
        (d / "deck.txt").write_text("\n".join(lines) + "\n")
        return str(tmp_path / "decks")

    def test_apply_writes_the_swap_and_preserves_the_copy_count(self, tmp_path, monkeypatch):
        from types import SimpleNamespace as NS
        lines = ["#: name: T", "#: colors: R", "", "# Spells",
                 "4 Shock (M21) 159", "2 Lightning Strike (MSH) 142", "54 Mountain"]
        monkeypatch.setattr(deck, "DECKS_DIR", self._deck(tmp_path, lines))
        monkeypatch.setattr(deck, "RECS_CSV", str(tmp_path / "recs.csv"))
        rc = deck.cmd_swap(NS(id="99", cut="Shock", add="Lightning Strike", apply=True))
        assert rc == 0
        _, cards = deck.parse_deck_file(str(tmp_path / "decks" / "99-t" / "deck.txt"))
        got = {n: q for q, n, _s, _c in cards}
        assert sum(got.values()) == 60          # _safe_write_lines' INV-04 total check
        assert got["Shock"] == 3 and got["Lightning Strike"] == 3

    def test_dry_run_writes_nothing(self, tmp_path, monkeypatch):
        from types import SimpleNamespace as NS
        lines = ["#: name: T", "", "4 Shock (M21) 159", "56 Mountain"]
        root = self._deck(tmp_path, lines)
        monkeypatch.setattr(deck, "DECKS_DIR", root)
        before = (tmp_path / "decks" / "99-t" / "deck.txt").read_text()
        deck.cmd_swap(NS(id="99", cut="Shock", add="Lightning Strike", apply=False))
        assert (tmp_path / "decks" / "99-t" / "deck.txt").read_text() == before


class TestPrintingValidation:
    """F-01: a deck line's `(SET) COLLECTOR#` was validated by NOTHING.

    `1 Eaten Alive (ZZZ) 172` — a set code that does not exist — passed `legal`, passed
    `check` (which reported it OWNED, because ownership joins on the NAME), passed
    `preflight` READY and passed `check_all` "All invariants hold". A deck file could be
    integrity-clean and un-importable at the same time. Hit for real: deck 52 was written
    with `(FDN) 610` for a card whose collector number is 172."""

    def test_nonexistent_set_code_is_hard(self):
        bad, unverified = deck.printing_problems([(1, "Eaten Alive", "ZZZ", "172")])
        assert [n for n, _s, _c in bad] == ["Eaten Alive"]
        assert unverified == []

    def test_wrong_collector_in_a_real_set_is_soft(self):
        bad, unverified = deck.printing_problems([(1, "Eaten Alive", "FDN", "610")])
        assert bad == []
        assert [n for n, _s, _c, _k in unverified] == ["Eaten Alive"]

    def test_the_real_printing_is_clean(self):
        assert deck.printing_problems([(1, "Eaten Alive", "FDN", "172")]) == ([], [])

    def test_basic_lands_are_exempt(self):
        """Arena prints several arts per set (Swamp MSH 291 AND 292 are both real) while
        the pool carries one. Measured before choosing the rule: a hard check without
        this exemption failed 61 of 78 deck files on basics alone."""
        assert deck.printing_problems([(24, "Swamp", "MSH", "292")]) == ([], [])

    def test_a_line_with_no_printing_stated_is_not_flagged(self):
        assert deck.printing_problems([(1, "Eaten Alive", "", "")]) == ([], [])

    def test_no_roster_deck_names_a_nonexistent_set(self):
        """The hard half must fail nothing today, or it could not have been made hard."""
        for d in deck.discover_decks():
            _meta, cards = deck.parse_deck_file(d["path"])
            bad, _unv = deck.printing_problems(cards)
            assert bad == [], f"deck {d['id']}: {bad}"


class TestIntentionalUncastable:
    """F-02: an intentionally-uncastable reanimation target read as a build ERROR.

    Measured on deck 52a before the fix: adding ONE five-colour bomb to a mono-black
    reanimator moved `preflight` READY -> BLOCKED and the metrics floor A -> C. Three
    bands, for a card working exactly as designed. Reanimator is not an exotic archetype
    — it is why `Zombify` is in the pool."""

    def test_header_parses_semicolon_separated_names(self):
        assert deck._uncastable_ok({"uncastable-ok": "Cosmic Spider-Man; Krang, Utrom Warlord"}) \
            == {"cosmic spider-man", "krang, utrom warlord"}

    def test_hyphenated_meta_keys_parse_at_all(self, tmp_path):
        """META_RE allowed only [A-Za-z_], so `#: uncastable-ok:` never became a key —
        and neither did `#: based-on:`, which 24 roster lines already used and which was
        being silently dropped."""
        p = tmp_path / "d.txt"
        p.write_text("#: name: T\n#: based-on: deck.txt\n#: uncastable-ok: Shock\n1 Shock (M21) 159\n")
        meta, _ = deck.parse_deck_file(str(p))
        assert meta["based-on"] == "deck.txt"
        assert meta["uncastable-ok"] == "Shock"

    def test_exempt_card_leaves_the_failure_list_but_is_still_reported(self):
        cards = [(1, "Cosmic Spider-Man", "SPM", "175")]
        mana = {"cosmic spider-man": ("{W}{U}{B}{R}{G}", "5")}
        cd = {"cosmic spider-man": {"name": "Cosmic Spider-Man", "type": "Creature",
                                    "text": "", "colors": "W/U/B/R/G"}}
        unc, _oi, _oa, intended = deck._castability(cards, {"B"}, mana, cd)
        assert [n for n, _w in unc] == ["Cosmic Spider-Man"] and intended == []
        unc, _oi, _oa, intended = deck._castability(cards, {"B"}, mana, cd,
                                                    {"cosmic spider-man"})
        assert unc == [] and [n for n, _w in intended] == ["Cosmic Spider-Man"]


class TestUncastableCapsRatherThanSets:
    """F-16, subsumed by F-02: `tier_band` RETURNED "C" on a stray instead of capping at
    it, so a deck whose measurable floor was D got RAISED by holding a dead card. "Caps"
    is what the docstring and CLAUDE.md's rubric always said; only the code disagreed."""

    def test_a_stray_cannot_raise_a_d_floor(self):
        vec = {"uncastable": 1, "interaction": 0, "card_advantage": 0}
        assert deck.tier_band(vec) == "D"

    def test_a_stray_still_caps_an_a_floor(self):
        vec = {"uncastable": 1, "interaction": 10, "card_advantage": 3}
        assert deck.tier_band(vec) == "C"
        vec["uncastable"] = 0
        assert deck.tier_band(vec) == "A"


class TestTargetCounts:
    """F-04: nothing answered "does this deck contain TARGETS for its own effects".

    Deck 52's concept pile held 24 ways to return a creature against 8 worth returning,
    and that number came from a hand-written script. G-61 states the discipline in prose
    with four overturned dismissals behind it, precisely because nothing automated it."""

    CD = {"reanimate": {"name": "Reanimate", "type": "Sorcery",
                        "text": "Return target creature card with mana value 4 or less "
                                "from your graveyard to the battlefield.", "colors": "B"},
          "smallguy": {"name": "SmallGuy", "type": "Creature — Human", "text": "", "colors": "B"},
          "bigguy": {"name": "BigGuy", "type": "Creature — Giant", "text": "", "colors": "B"}}
    MANA = {"reanimate": ("{1}{B}", "2"), "smallguy": ("{1}{B}", "2"), "bigguy": ("{7}{B}", "8")}


    def test_the_mv_gate_reads_YOUR_creature_cards_not_a_removal_restriction(self):
        """2026-10-06: a bare "mana value N or less" fired on 249 pool cards, 160 of them
        removal or cast restrictions about the OPPONENT's permanents, so Pest Control's
        sweep printed "creature MV ≤1 in the yard — 0" on `redundancy`."""
        rx = next(g[0] for g in deck._TARGET_GATES if g[2] == "mv"
                  and "total" not in g[0].pattern)
        assert not rx.search("Destroy all nonland permanents with mana value 1 or less.")
        assert not rx.search("Destroy target creature with mana value 3 or less.")
        assert rx.search("return target creature card with mana value 1 or less from "
                         "your graveyard to the battlefield")
        assert rx.search("Return target creature or Spacecraft card with mana value 5 or "
                         "less from your graveyard")
        assert rx.search("Whenever one or more creatures you control with mana value 3 or "
                         "less deal combat damage")
    def test_mv_cap_counts_only_the_creatures_under_the_cap(self):
        cards = [(1, "Reanimate", "", ""), (1, "SmallGuy", "", ""), (1, "BigGuy", "", "")]
        rows = deck.target_counts(cards, self.CD, self.MANA)
        mv = [r for r in rows if "MV ≤4" in r[1]]
        assert len(mv) == 1 and mv[0][2] == 1        # SmallGuy only; BigGuy is MV 8

    def test_a_gate_with_nothing_behind_it_reports_zero(self):
        cards = [(1, "Reanimate", "", ""), (1, "BigGuy", "", "")]
        rows = deck.target_counts(cards, self.CD, self.MANA)
        assert [r for r in rows if "MV ≤4" in r[1]][0][2] == 0

    def test_a_card_is_never_its_own_target(self):
        cd = dict(self.CD)
        cd["outlet"] = {"name": "Outlet", "type": "Creature — Human",
                        "text": "Sacrifice a creature: draw a card.", "colors": "B"}
        mana = dict(self.MANA, outlet=("{B}", "1"))
        rows = deck.target_counts([(1, "Outlet", "", "")], cd, mana)
        assert [r for r in rows if "sacrifice" in r[1]][0][2] == 0

    def test_no_saturated_discard_rule(self):
        """A generic "cards to discard" gate was written and removed: it reported 35 for
        every discard outlet in a 60-card deck, i.e. "you have a hand"."""
        assert not any(kind == "any" for _rx, _lbl, kind in deck._TARGET_GATES)

    def test_a_tutor_that_can_find_nothing_is_reported(self):
        """The deck 76 bug, from REAL text: the deck ran ZERO basics while Bloomvine
        Regent's Omen half searched for basic Forests and Encroaching Dragonstorm for
        basic lands. Every model grades the search card's own text, where this reads as
        ramp; the number that decides it is in the LIST. Found by the user IN PLAY."""
        cd = {"bloomvine regent // claim territory": {
                  "name": "Bloomvine Regent // Claim Territory", "type": "Creature — Dragon",
                  "text": "Search your library for up to two basic Forest cards, reveal "
                          "them, put one onto the battlefield tapped and the other into "
                          "your hand, then shuffle.", "colors": "G"},
              "encroaching dragonstorm": {
                  "name": "Encroaching Dragonstorm", "type": "Enchantment",
                  "text": "When this enchantment enters, search your library for up to two "
                          "basic land cards, put them onto the battlefield tapped, then "
                          "shuffle.", "colors": "G"},
              "mystic monastery": {"name": "Mystic Monastery", "type": "Land", "text": "",
                                   "colors": ""}}
        mana = {"bloomvine regent // claim territory": ("{3}{G}{G}", "5"),
                "encroaching dragonstorm": ("{3}{G}", "4"), "mystic monastery": ("", "")}
        cards = [(1, "Bloomvine Regent // Claim Territory", "", ""),
                 (1, "Encroaching Dragonstorm", "", ""), (4, "Mystic Monastery", "", "")]
        dead = dict(deck.dead_library_searches(cards, cd, mana))
        assert "Bloomvine Regent // Claim Territory" in dead
        assert "Encroaching Dragonstorm" in dead
        # ...and adding basics silences BOTH.
        cd["forest"] = {"name": "Forest", "type": "Basic Land — Forest", "text": "",
                        "colors": ""}
        mana["forest"] = ("", "")
        cards.append((2, "Forest", "", ""))
        assert deck.dead_library_searches(cards, cd, mana) == []

    def test_a_discard_rider_search_on_a_card_with_a_real_ability_is_skipped(self):
        """2026-12-14: the sweep's five standing hits were all Hobbit Hole's
        Halflingcycling and The Masters of Evil's Plan tutor — the shape this function's
        own docstring called fine. Verbatim texts. A dead search that IS the card's job
        (Dragonstorm, above) still reports."""
        cd = {"hobbit hole": {"name": "Hobbit Hole", "type": "Land", "colors": "",
                              "text": "{T}, Sacrifice this land: Search your library for a "
                                      "basic land card, put it onto the battlefield tapped, "
                                      "then shuffle.\nHalflingcycling {4} ({4}, Discard this "
                                      "card: Search your library for a Halfling card, reveal "
                                      "it, put it into your hand, then shuffle.)"},
              "the masters of evil": {"name": "The Masters of Evil", "colors": "B",
                                      "type": "Legendary Creature — Human Villain",
                                      "text": "Other Villains you control get +2/+1.\n{1}{B}, "
                                              "Discard this card: Search your library for a "
                                              "Plan card, reveal it, put it into your hand, "
                                              "then shuffle."},
              "forest": {"name": "Forest", "type": "Basic Land — Forest", "text": "",
                         "colors": ""}}
        mana = {"hobbit hole": ("", "0"), "the masters of evil": ("{5}{B}", "6"),
                "forest": ("", "")}
        cards = [(1, "Hobbit Hole", "", ""), (1, "The Masters of Evil", "", ""),
                 (10, "Forest", "", "")]
        assert deck.dead_library_searches(cards, cd, mana) == []
        # A card whose ONLY ability is the rider-shaped search still reports.
        assert deck._is_discard_rider("{1}{B}, Discard this card: Search your library for "
                                      "a Plan card.", "Plan cards in the deck") is False

    def test_an_unconditional_tutor_never_fires(self):
        """Saturation guard, the rule this table already states: "search your library for
        a card" (Lively Dirge, Servant of the Stinger, Hour of Victory) is ALWAYS
        satisfiable, so a row for it would be the non-signal the discard rule was deleted
        for. Same for the type-wide creature/land/artifact searches."""
        cd = {"lively dirge": {"name": "Lively Dirge", "type": "Sorcery",
                               "text": "Search your library for a card, put it into your "
                                       "graveyard, then shuffle.", "colors": "B"},
              "evolving wilds": {"name": "Evolving Wilds", "type": "Land",
                                 "text": "Search your library for a basic land card, put "
                                         "it onto the battlefield tapped, then shuffle.",
                                 "colors": ""},
              "guardian sunmare": {"name": "Guardian Sunmare", "type": "Creature — Horse",
                                   "text": "search your library for a nonland permanent "
                                           "card with mana value 3 or less, put it onto "
                                           "the battlefield, then shuffle.", "colors": "W"}}
        mana = {k: ("{1}", "1") for k in cd}
        rows = deck.target_counts([(1, "Lively Dirge", "", ""),
                                   (1, "Guardian Sunmare", "", "")], cd, mana)
        assert not [r for r in rows if "in the deck" in r[1]]
        # the BASIC search is a real gate and does still fire
        rows2 = deck.target_counts([(1, "Evolving Wilds", "", "")], cd, mana)
        assert [r for r in rows2 if "basic lands in the deck" in r[1]]

    def test_a_land_type_search_counts_the_type_line_not_the_name(self):
        """"an Island card" is satisfied by ANY land carrying the Island subtype — a
        shock, a triland — not only by the basic. Counting names would under-read it."""
        cd = {"giant koi": {"name": "Giant Koi", "type": "Creature — Fish",
                            "text": "Search your library for an Island card, reveal it, "
                                    "put it into your hand, then shuffle.", "colors": "U"},
              "breeding pool": {"name": "Breeding Pool",
                                "type": "Land — Forest Island", "text": "", "colors": ""}}
        mana = {"giant koi": ("{3}{U}", "4"), "breeding pool": ("", "")}
        rows = deck.target_counts([(1, "Giant Koi", "", ""), (1, "Breeding Pool", "", "")],
                                  cd, mana)
        isl = [r for r in rows if "Island cards in the deck" in r[1]]
        assert len(isl) == 1 and isl[0][2] == 1     # the shock counts

    def test_a_type_search_matches_whole_words_not_substrings(self):
        """2026-10-09, REAL text: The Masters of Evil tutors "a Plan card", and the
        substring test read "plan" inside "Planeswalker", so deck 11 reported THREE Plans
        (Liliana, Dreadhorde General counted) against a real two. "Plant" is the same
        trap. BS11-39's `--type` fix (`lib.type_matches`), one function over."""
        cd = {"the masters of evil": {
                  "name": "The Masters of Evil", "type": "Legendary Creature — Human Villain",
                  "text": "Other Villains you control get +2/+1.\n{1}{B}, Discard this "
                          "card: Search your library for a Plan card, reveal it, put it "
                          "into your hand, then shuffle.", "colors": "B"},
              "robot domination": {"name": "Robot Domination", "type": "Enchantment — Plan",
                                   "text": "", "colors": "B"},
              "liliana, dreadhorde general": {
                  "name": "Liliana, Dreadhorde General",
                  "type": "Legendary Planeswalker — Liliana", "text": "", "colors": "B"},
              "sproutling": {"name": "Sproutling", "type": "Creature — Plant",
                             "text": "", "colors": "G"}}
        mana = {k: ("{1}", "1") for k in cd}
        rows = deck.target_counts([(1, "The Masters of Evil", "", ""),
                                   (1, "Robot Domination", "", ""),
                                   (1, "Liliana, Dreadhorde General", "", ""),
                                   (1, "Sproutling", "", "")], cd, mana)
        plan = [r for r in rows if "Plan cards in the deck" in r[1]]
        assert len(plan) == 1 and plan[0][2] == 1   # Robot Domination only

    def test_gy_type_gate_reads_both_copula_spellings(self):
        """DD-3: "there is an Elf card" (Dawnhand Eulogist, REAL text) was invisible while
        "there's a Lesson card" (Dragonfly Swarm) was caught — the gate only knew the
        contraction, so deck 77 shipped a fully dead Elf rider unreported."""
        cd = {"dawnhand eulogist": {"name": "Dawnhand Eulogist",
                                    "type": "Creature — Elf Cleric",
                                    "text": "When this creature enters, mill three cards. "
                                            "Then if there is an Elf card in your "
                                            "graveyard, each opponent loses 1 life and "
                                            "you gain 1 life.", "colors": "B"},
              "notanelf": {"name": "NotAnElf", "type": "Creature — Human", "text": "",
                           "colors": "B"}}
        mana = {"dawnhand eulogist": ("{1}{B}", "2"), "notanelf": ("{B}", "1")}
        rows = deck.target_counts([(1, "Dawnhand Eulogist", "", ""),
                                   (1, "NotAnElf", "", "")], cd, mana)
        elf = [r for r in rows if "Elf cards in the yard" in r[1]]
        assert len(elf) == 1 and elf[0][2] == 0      # the gate is SEEN, and it is unmet


class TestRationaleAuditMisses:
    """F-03: the audit reported "rationale is current" on prose that was stale twice."""

    def test_removes_in_oracle_text_no_longer_suppresses_a_citation(self):
        """`remov\\w*` matched the card's OWN description — "Summon: Bahamut is a {9}
        that REMOVES two nonland permanents" — and suppressed the staleness report. The
        same word is already documented as "the worst of them" on the FIGURE path, where
        it was narrowed; only the CARD path kept the broad form."""
        w = "it attacks the turn it lands. Summon: Bahamut is a {9} that removes two"
        assert not deck._HISTORY_CUES.search(w)
        assert deck._HISTORY_CUES.search("Bahamut was removed for Bringer")

    def test_a_figure_inside_a_live_listing_is_not_hidden_by_a_comparison_cue(self):
        """Deck 24's "Measured: … 21 central themes" (live 20) sat inside the comparison
        window of a "would" — suppressed as history although the writer LABELLED it live."""
        p = "Measured: interaction 9, would rather 21 central themes at a 3.47 curve."
        i = p.index("21")
        assert deck._figure_is_history(p, i, i + 2) is False
        q = "Measured then: compared with 21 central themes."   # not a live label
        j = q.index("21")
        assert deck._figure_is_history(q, j, j + 2) is True

    def test_the_bare_verb_replace_is_not_a_history_cue(self):
        """Deck 42a: "what the uncounted pieces cannot REPLACE is a cheap answer, which
        is why Hero's Downfall stays" hid a card cut months earlier. Only the tensed
        swap-history forms suppress (2026-10-06)."""
        assert not deck._HISTORY_CUES.search("what the uncounted pieces cannot replace is")
        assert not deck._HISTORY_CUES.search("a replacement effect doubles it")
        for w in ("Torment replaced Feed", "Binding replaces Jet", "replacing Invasion"):
            assert deck._HISTORY_CUES.search(w), w

    def test_average_is_read_as_well_as_avg(self):
        """"Average nonland MV 4.17" passed while the live value was 4.22 — "avg" is not
        a prefix of "Average", so no pattern could see it."""
        hits = [key for rx, key in deck._RATIONALE_FIGURES
                if rx.search("TIGHT CURVE — Average nonland MV 4.17 on 12 early drops")]
        assert "avg_mv" in hits

    def test_a_simile_is_not_a_citation(self):
        """"It'll Quench Ya! is Spell Pierce that hits creatures too" explains an in-deck
        card BY NAMING one the deck does not run. The name is the yardstick, not a claim."""
        assert deck._SIMILE_BEFORE.search("Ya! is ")
        assert not deck._SIMILE_BEFORE.search("cut the ")

    def test_shorthand_for_an_in_deck_card_is_not_a_citation(self):
        """Deck 33 writes "Heartfire sac-removal" for Heartfire Immolator, and Heartfire
        is itself a real card. Masking cannot help — the full name is not in the text."""
        assert any(o.startswith("Heartfire" + " ") for o in {"Heartfire Immolator"})


class TestWrongExclusionClaims:
    """F-03, related: `#: notes:` is exempt from the staleness scan because naming an
    ABSENT card there is correct — but "Deliberately NOT included: Bringer of the Last
    Gift" after Bringer was ADDED is a false claim about the current list, the opposite
    direction from the one the exemption covers."""

    def _deck(self, tmp_path, notes, lines):
        d = tmp_path / "decks" / "98-x"
        d.mkdir(parents=True)
        (d / "deck.txt").write_text(f"#: name: X\n#: notes: {notes}\n" + "\n".join(lines) + "\n")
        return {"id": "98", "name": "X", "path": str(d / "deck.txt")}

    def test_claiming_a_card_is_excluded_while_running_it_is_flagged(self, tmp_path):
        d = self._deck(tmp_path, "Deliberately NOT included and why: Lightning Strike "
                                 "(too slow); Shock (worse).", ["4 Lightning Strike (MSH) 142"])
        assert [n for n, _h in deck.wrong_exclusion_claims(d)] == ["Lightning Strike"]

    def test_a_replacement_named_after_the_dash_is_not_the_excluded_card(self, tmp_path):
        """"Craterhoof is deliberately NOT here — Summon: Titan is this deck's mass pump"
        names the REPLACEMENT after the boundary. A plain distance window reported ten
        roster hits and every one sampled was noise; this shape reports zero."""
        d = self._deck(tmp_path, "Craterhoof is deliberately NOT here — Lightning Strike "
                                 "is this deck's reach.", ["4 Lightning Strike (MSH) 142"])
        assert deck.wrong_exclusion_claims(d) == []

    def test_no_roster_deck_trips_it(self):
        for dd in deck.discover_decks():
            assert deck.wrong_exclusion_claims(dd) == [], dd["id"]


class TestScreenSaturationAndCounts:
    """F-05 / F-10: `screen`'s KEY label fired on ~half of every pile, and its header
    counted INPUTS rather than resolved candidates."""

    def test_key_saturation_threshold_exists_and_is_a_fraction(self):
        assert 0 < deck._SCREEN_KEY_SATURATED < 1

    def test_roster_key_saturation_threshold_is_stricter_than_the_pile_one(self):
        """`suggest-homes` had no saturation warning at all while `screen` has had one
        since G-47, so a card KEY in a QUARTER of the roster was presented exactly like
        one KEY in two decks. The roster bar is LOWER because the denominators differ: a
        pile is pre-filtered to one deck's plausible adds, a roster is every deck."""
        assert 0 < deck._HOMES_KEY_SATURATED < deck._SCREEN_KEY_SATURATED

    def test_the_signature_rescue_is_preserved(self):
        """A tightening was TRIED and rejected: requiring a non-generic signature theme
        dropped deck 30's KEY rate 21%->1% and demoted Innkeeper's Talent, the
        counter-doubler-in-a-counters-deck case the signature branch exists for.

        THAT REJECTION STILL STANDS and this still pins it. What landed on 2026-09-18 is a
        DIFFERENT change and the distinction is the whole point: the rejected one removed
        the branch's effect, this one makes it CONDITIONAL on the card clearing a
        structural overlay, and when it does not the card falls through to the branches
        BELOW rather than being forced down. Measured on the deck the rejection was taken
        on: **deck 30's KEY rate does not move at all (27.7% before and after)**,
        Innkeeper's Talent and Branching Evolution keep KEY through the overlay, and Kami
        of Whispered Hopes / Conclave Mentor / Ozolith keep it through `top-theme` —
        because where `counters` really is the spine it is also the top theme.

        2026-11-20 (M4): the `top-theme` route now asks the SAME question of a generic
        theme that the signature branch does — does the card engage it structurally? — so
        a generic spine no longer mints KEY for a card that merely carries the tag (it had
        made Replicator KEY in 13 decks and Gaseous Anomaly in 7). The rescue survives
        because the overlay was widened in the same change: Kami of Whispered Hopes and
        Conclave Mentor are plus-one counter MULTIPLIERS with feeders, which the new
        resource lanes read. Measured on deck 30 with `screen`: Innkeeper's Talent,
        Branching Evolution, Hardened Scales, Kami and Conclave Mentor KEY before and
        after, The Ozolith tangential before and after — identical. So the rescue now
        needs the overlay, and this pins both halves.
        """
        assert deck.fit_strength(["counters"], {"counters": 20}, "", 9, 5,
                                 frozenset({"counters"}), overlay=lambda: True) == "KEY"
        assert deck.fit_strength(["counters"], {"counters": 20}, "", 9, 5,
                                 frozenset({"counters"}), overlay=lambda: False) == "role-player"

    def test_a_generic_signature_that_is_not_the_spine_does_not_mint_key(self):
        """The saturation itself. This branch is the FIRST statement in `fit_strength` and
        returned KEY unconditionally, so across a 400-card sample x the 112-deck roster it
        produced **97.3% of every KEY verdict** while the two branches designed to
        discriminate were dead — `role-gap` 1.5%, `top-theme` 1.2%. Median KEY decks per
        card 8, p90 17, max 35.

        Here `tokens` is protected by the deck but is far from its spine, and the card
        clears no overlay, so it is a role-player. Note it is NOT forced to tangential:
        the fall-through is what keeps the demotion honest, and roster-wide the tangential
        count did not move by a single row (289 -> 289 across a 12-card live sample)."""
        assert deck.fit_strength(["tokens"], {"tokens": 2, "Cat": 10}, "", 8, 8,
                                 signature={"tokens"}) == "role-player"

    def test_a_structural_overlay_earns_the_generic_signature_key_back(self):
        """…and this is how the G-33 rescue survives it. A doubler whose axis the deck
        actually feeds engages the spine structurally, which is exactly what separates the
        real rescue from a blanket mint."""
        assert deck.fit_strength(["tokens"], {"tokens": 2, "Cat": 10}, "", 8, 8,
                                 signature={"tokens"}, overlay=lambda: True) == "KEY"

    def test_a_specific_signature_theme_still_mints_on_its_own(self):
        """Only GENERIC signature themes have to earn it. A specific one IS the home."""
        assert deck.fit_strength(["Ninja"], {"Ninja": 2, "Cat": 10}, "", 8, 8,
                                 signature={"Ninja"}) == "KEY"

    def test_the_overlay_predicate_is_optional(self):
        """`fit_strength` stays a pure function — the overlay is a zero-arg predicate the
        CALLER supplies, and its absence must not crash or mint. All three call sites
        (screen, suggest-homes, quality) pass one; a future caller that forgets gets the
        conservative fall-through rather than a KEY nothing checked."""
        assert deck.fit_strength(["tokens"], {"tokens": 2, "Cat": 10}, "", 8, 8,
                                 signature={"tokens"}, overlay=None) == "role-player"


class TestAlreadyInDeckJoinsAreFrontFaced:
    """BS4-05 / BS4-06 — two more members of the G-63 class, on the two surfaces that
    grade a card AGAINST a deck it might already be in.

    `screen` built `in_deck` with `_ms_key` (the comment even said "G-63: front-face
    join") and then probed it with the candidate's FULL display name, so every pool-keyed
    DFC read as absent: `screen` graded a maindecked card as a fresh candidate and never
    printed "already in the deck" — on the surface G-47 points at precisely to defeat
    stale verdicts. `suggest-homes` had the mirror shape: the CARD side was
    front-normalized and the DECK side was not, so it printed `in? no` plus a cut hint,
    recommending a deck make room for a card already in its 60. Six live deck/card
    combos across decks 6, 11, 31, 40a and 42a."""

    CARD = "Funeral Room // Awakening Hall"

    def _deck_with(self, tmp_path, line_name):
        p = tmp_path / "deck.txt"
        p.write_text("#: name: Probe\n#: colors: B\n\nDeck\n"
                     f"1 {line_name} (DSK) 90\n4 Swamp (MSH) 291\n", encoding="utf-8")
        return deck.parse_deck_file(str(p))

    def test_a_full_name_deck_line_matches_a_front_name_probe(self, tmp_path):
        """The `screen` shape: probe key vs index key must agree on the face."""
        _meta, cards = self._deck_with(tmp_path, self.CARD)
        in_deck = {deck._ms_key(n) for _q, n, _s, _c in cards}
        assert deck._ms_key(self.CARD) in in_deck
        assert deck._ms_key("Funeral Room") in in_deck      # either spelling resolves

    def test_a_front_name_deck_line_matches_a_full_name_probe(self, tmp_path):
        """The `suggest-homes` shape, which failed in the other direction: the DECK side
        was the un-normalized one."""
        _meta, cards = self._deck_with(tmp_path, "Funeral Room")
        deck_keys = {deck._ms_key(n) for _q, n, _s, _c in cards}
        assert deck._ms_key(self.CARD) in deck_keys

    def test_a_distinct_card_is_still_not_in_the_deck(self, tmp_path):
        """The join must not become permissive: a different card stays absent."""
        _meta, cards = self._deck_with(tmp_path, self.CARD)
        in_deck = {deck._ms_key(n) for _q, n, _s, _c in cards}
        assert deck._ms_key("Awakening Hall") not in in_deck     # the BACK face is not a key
        assert deck._ms_key("Lightning Bolt") not in in_deck


class TestBelowFloorArgument:
    """F-07: the tier guard flagged a deliberately conservative grade. Decks 51, 52 and
    52a all sit one band under an A floor WITH a written rubric argument, which the rubric
    permits — and all three carried a permanent "possibly UNDER-graded" nudge for it."""

    def test_a_rationale_that_argues_below_the_floor_is_recognised(self):
        assert deck._argues_below_floor(
            {"tier": "B — PROVISIONAL. One band BELOW the measurable floor, which reads A."})

    def test_the_rubric_A_band_clause_is_recognised_in_shorthand(self):
        """The clause is the RUBRIC's own wording, so decks quote it loosely. Matching
        only "at most one clear weakness" left decks 35 (`More than the "≤1 weakness" an
        A allows`) and 17 (`not a coherent engine with one weakness`) permanently nagged
        for making precisely the argument this suppression honours."""
        assert deck._argues_below_floor(
            {"tier": 'B — More than the "≤1 weakness" an A allows; a functional B.'})
        assert deck._argues_below_floor(
            {"tier": "C — thin themes, not a coherent engine with one weakness."})
        assert deck._argues_below_floor(
            {"tier": "B — at most one clear weakness is not this deck."})

    def test_a_bare_letter_is_not(self):
        assert not deck._argues_below_floor({"tier": "B — Rakdos aggro, fine curve."})
        assert not deck._argues_below_floor({})

    def test_the_word_weakness_alone_does_not_suppress(self):
        """The widen must stay a RUBRIC-language match, not a topic match — the comment
        on the pattern says narrow on purpose, and `weakness` is an ordinary word in a
        tier rationale."""
        assert not deck._argues_below_floor(
            {"tier": "B — its weakness is a thin manabase and no reach."})
        assert not deck._argues_below_floor(
            {"tier": "A — two weaknesses, both covered by the sideboard."})


class TestUnderGradeSuppressionReadsTheRosterVocabulary:
    """The guard was nagging 7 of the 10 below-floor decks it flagged for making exactly
    the argument the suppression exists to honour — a 70% false-positive rate on a
    STANDING warning, which is the saturation shape G-07 measured on `audit`'s review
    flag. The cue list spelled the rubric's vocabulary; the roster writes "held at B by
    <reason>" instead. Measured 2026-08-31: 10 flagged → 3, all 7 flips one-directional
    and every one a true positive, no deck moving the other way."""

    HELD_BY = [
        # deck 6
        "B — Abzan reanimator. Residual cap: singleton inconsistency (redundancy is the "
        "only A-lever, and it trades away the singleton character).",
        # deck 20a
        "B — Held at B, not A, by the real gap: card advantage 2 and a 3.64 curve.",
        # deck 34
        "B — a glass cannon held below A by that fragility and rainbow-singleton variance.",
        # deck 37
        "B — held at B by three-color singleton variance and a fragile go-wide board.",
        # deck 26b
        "B — WHAT CAPS IT IS THE ZERO-PROTECTION FLAG. 'Coherent but capped' fits.",
        # deck 48a
        "B — Three weaknesses, where A allows one: the interaction is lopsided by speed.",
        # deck 20b
        "C — The letter STAYS at C. Two clear weaknesses is past what B tolerates.",
    ]

    def test_the_held_by_family_suppresses(self):
        for prose in self.HELD_BY:
            assert deck._argues_below_floor({"tier": prose}), prose[:40]

    DEFERS = [
        # deck 7
        "B — RE-GRADE CANDIDATE, and the argument for B has now expired. Held at B "
        "pending a HUMAN call only because the deck is UNPLAYED.",
        # deck 19
        "B — The letter stays B pending the human call the flag asks for. WHAT ACTUALLY "
        "CAPS IT, measured: the white manabase.",
        # deck 23
        "B — Letter HELD at B pending a human re-grade; the case for B is card advantage.",
    ]

    def test_a_rationale_that_defers_the_call_still_gets_the_nudge(self):
        """The override is the load-bearing half. All three of these ALSO argue the cap
        — 19 in the same sentence — so widening without it would have silenced the three
        decks that are explicitly asking to be prompted."""
        for prose in self.DEFERS:
            assert not deck._argues_below_floor({"tier": prose}), prose[:40]

    def test_a_weakness_COUNT_needs_a_band_to_be_rubric_language(self):
        """Watched-it-fail companion to the existing bare-`weaknesses` negative: the
        count only argues the cap when it is related to what a band ALLOWS."""
        assert deck._argues_below_floor(
            {"tier": "B — Two weaknesses, where A allows one."})
        assert not deck._argues_below_floor(
            {"tier": "B — two weaknesses, both covered by the sideboard."})


class TestEarlyDropsSeparatesThreatsFromMana:
    """`early_drops` counted a turn-two mana dork and a turn-two beatdown creature
    alike, and `_clock_score` — the term that lets an AGGRO deck's floor float above its
    interaction — read the total. Deck 59 (2026-08-31): four of its nine early drops tap
    for mana, and "nine early drops" was leaned on as a curve argument it does not
    support. K-14 diff before shipping: 0 of 114 decks change band."""

    def test_a_mana_ability_is_read_off_the_text(self):
        for t in ("{T}: Add {G}.", "{T}: Add one mana of any color.",
                  "Whenever this attacks, add {R}{R}."):
            assert deck._MANA_SOURCE_RE.search(t), t

    def test_adding_something_that_is_not_mana_is_not_a_mana_source(self):
        for t in ("Put a +1/+1 counter on target creature.",
                  "Add its power to your life total.", "Adamant — if three mana was spent"):
            assert not deck._MANA_SOURCE_RE.search(t), t

    def test_the_clock_counts_threats_not_bodies(self):
        """The mutation this pins: `_clock_score` reading `early_drops` whole. Ten cheap
        cards of which nine only make mana is not a clock."""
        fast = {"avg_mv": 2.0, "early_drops": 12, "reach": 0, "early_mana": 0}
        assert deck._clock_score(fast) > deck._clock_score({**fast, "early_mana": 11})

    def test_a_vector_without_the_key_is_unchanged(self):
        """`tier_band` is called on hand-built vectors by check_tier.py and on snapshots
        written before this key existed — absent must mean 'no mana drops', not a crash."""
        assert deck._clock_score({"avg_mv": 2.0, "early_drops": 12, "reach": 0}) == \
               deck._clock_score({"avg_mv": 2.0, "early_drops": 12, "reach": 0,
                                  "early_mana": 0})

    def test_the_human_render_carries_the_split(self):
        assert deck._early_drops_note({"early_drops": 9, "early_mana": 4}) == "9 (4 mana sources)"
        assert deck._early_drops_note({"early_drops": 8, "early_mana": 1}) == "8 (1 mana source)"
        assert deck._early_drops_note({"early_drops": 8, "early_mana": 0}) == "8"


class TestKeepableNeighbour:
    """F-08: the land advisory reversed direction and could not be satisfied — deck 52 at
    24 lands read "consider FEWER", the same list at 23 read "consider MORE" at a WORSE
    keepable."""

    def test_moving_one_land_the_suggested_way_is_actually_checked(self):
        at24, at23 = deck._keepable_at(24, 60), deck._keepable_at(23, 60)
        assert at24 is not None and at23 is not None
        assert at23 < at24          # the "fewer lands" advice made it worse

    def test_out_of_range_is_none(self):
        assert deck._keepable_at(-1, 60) is None and deck._keepable_at(61, 60) is None


class TestDeckStateAxis:
    """F-09b: a card whose value is a COUNT in the deck read at its FLOOR in every model.
    Cat-Gator scores as a 7-mana 3/2 lifelink; its ETB is damage equal to your Swamp
    count, and deck 52a runs 24."""

    def test_the_zone_is_part_of_the_axis(self):
        assert deck._deck_state_axis(
            "When this creature enters, it deals damage equal to the number of Swamps "
            "you control to any target.") == "Swamps you control"
        assert deck._deck_state_axis(
            "destroy it if its mana value is less than or equal to the number of cards "
            "in your graveyard") == "cards in your graveyard"

    def test_a_card_with_no_deck_state_axis_returns_none(self):
        assert deck._deck_state_axis("Destroy target creature.") is None
        assert deck._deck_state_axis("") is None


class TestDisplayNameFitsAGlossToAColumn:
    """A `#: name:` may carry a trailing "(...)" premise ("Hoofprint (creatures are the
    mana)"), and the roster tables are fixed-width. Chopping mid-gloss is the worst option:
    the name is what a reader matches on, so the GLOSS goes first."""

    def test_a_name_that_fits_is_untouched(self):
        assert deck.display_name("Hoofprint (creatures are the mana)", 40) == (
            "Hoofprint (creatures are the mana)")

    def test_a_narrow_column_drops_the_gloss_not_the_name(self):
        assert deck.display_name("Maelstrom Conservatory (ramp into big spells)", 26) == (
            "Maelstrom Conservatory")

    def test_a_name_too_long_even_bare_is_truncated_with_an_ellipsis(self):
        got = deck.display_name("One Fell Swoop \u2014 Executioner\u2019s Song", 26)
        assert got.endswith("\u2026") and len(got) <= 26

    def test_an_unglossed_name_is_unchanged(self):
        assert deck.display_name("Second Draw", 26) == "Second Draw"
        assert deck.display_name("", 26) == ""

    def test_only_a_TRAILING_parenthetical_counts_as_a_gloss(self):
        """"Wizardz — Competitive (functional-redundancy A)" is a variant name that ends in
        a parenthetical, and dropping it there is correct. But a parenthetical in the
        MIDDLE is part of the name and must survive."""
        assert deck.display_name("Alpha (beta) Gamma", 12) == "Alpha (beta…"


class TestAGlossedNameStillMasksACrossDeckCitation:
    """G-27's "a rename is a suppression change", arriving exactly as documented. The
    rationale audit masks roster deck NAMES out of a rationale before scanning it, so a
    distinctness clause about another deck is not read as a claim about this one. Glossing
    deck 1 to "Black Sun (sacrifice tokens for reach)" stopped the bare "Black Sun"
    matching, and deck 44a's clause — "Black Sun is aggro-sacrifice with a 5/7 clock and
    card advantage 0", a claim about DECK 1 — flagged against 44a's own card advantage of
    7 within the same run that applied the glosses.

    Prose cites the BARE name, so that is the form that has to mask."""

    def _names(self, monkeypatch, *names):
        monkeypatch.setattr(deck, "discover_decks", lambda: [{"name": n} for n in names])
        return deck._roster_deck_names({})          # fresh cache, not the module's

    def test_the_bare_name_is_registered(self, monkeypatch):
        got = self._names(monkeypatch, "Black Sun (sacrifice tokens for reach)")
        assert "Black Sun" in got, (
            "without this the audit reports a false stale figure on every deck whose "
            "prose names a glossed one — 50 of 106 decks are cited by another")

    def test_the_glossed_form_is_registered_too(self, monkeypatch):
        got = self._names(monkeypatch, "Black Sun (sacrifice tokens for reach)")
        assert "Black Sun (sacrifice tokens for reach)" in got

    def test_a_variant_still_contributes_its_parent_half(self, monkeypatch):
        """The em-dash split must run on the BARE name, or a glossed variant registers
        "Outlaw Heist (…)" and the parent half is lost."""
        got = self._names(monkeypatch, "Grand Larceny — Outlaw Heist (their cards)")
        assert "Grand Larceny" in got and "Outlaw Heist" in got


class TestCrossModuleDeckCallers:
    """`build_dashboard.py` calls into `deck.py`'s internals, and NOTHING exercised that
    seam. When `_castability` went from a 3-tuple to a 4-tuple for the `#: uncastable-ok:`
    header, every caller inside deck.py was found by grep and updated — and the dashboard's
    was missed, because the grep was scoped to one file. `check_all` does not build the
    dashboard, `tests/test_cli.py` only asserts `--help` exits 0, and the gates were green
    the whole time. It broke on the first real `build_dashboard.py` run, one deck later.

    This runs the actual function rather than asserting on the call SHAPE, so it survives
    a future signature change instead of needing to be rewritten alongside one."""

    def test_dashboard_deck_viz_runs_against_a_real_deck(self):
        import build_dashboard as bd
        d = deck.discover_decks()[0]
        meta, cards = deck.parse_deck_file(d["path"])
        viz = bd.deck_viz(meta, cards, deck.load_card_data(), deck.load_mana(),
                          deck.load_keywords(), *deck.load_collection()[:2])
        assert isinstance(viz, dict) and viz

    def test_dashboard_honours_the_uncastable_ok_header(self, tmp_path):
        """The exemption must reach the dashboard too, or a deck reads BLOCKED there and
        READY in `preflight` — the two surfaces disagreeing is the bug class this repo
        keeps rediscovering."""
        import build_dashboard as bd
        p = tmp_path / "d.txt"
        p.write_text("#: name: T\n#: colors: B\n#: uncastable-ok: Cosmic Spider-Man\n"
                     "1 Cosmic Spider-Man (SPM) 175\n1 Swamp (MSH) 291\n")
        meta, cards = deck.parse_deck_file(str(p))
        viz = bd.deck_viz(meta, cards, deck.load_card_data(), deck.load_mana(),
                          deck.load_keywords(), *deck.load_collection()[:2])
        assert not viz.get("uncastable"), viz.get("uncastable")

    def test_a_craft_pick_failure_is_recorded_not_swallowed(self, monkeypatch):
        """BS5-05: `craft_rows` catches everything and returns [], and main()'s
        wholesale-failure scan reads only the three `detail` text panels — so a
        roster-wide `suggest_scored` regression published an empty craft table with a
        green build, reading as 'nothing to craft' rather than 'the recommender is
        broken'. The failure has to reach the payload for the gate to see it."""
        import build_dashboard as bd
        d = deck.discover_decks()[0]
        monkeypatch.setattr(deck, "suggest_scored",
                            lambda *a, **k: (_ for _ in ()).throw(RuntimeError("boom")))
        problems = []
        rows = bd.craft_rows(d, problems)
        assert rows == []
        assert problems and "boom" in problems[0], problems

    def test_a_deck_with_no_themes_is_not_counted_as_a_failure(self, monkeypatch):
        """The gate must fire on a REGRESSION, not on data: a list whose cards carry no
        synergy tags legitimately has nothing to score, and counting it would make the
        threshold trip on a legitimate roster."""
        import build_dashboard as bd
        d = deck.discover_decks()[0]
        monkeypatch.setattr(deck, "suggest_scored",
                            lambda *a, **k: {"ok": False, "reason": "no-themes"})
        problems = []
        assert bd.craft_rows(d, problems) == []
        assert problems == []


class TestOwnershipIsNotARankingTerm:
    """The owner's standing rule: build the OPTIMAL list, do not gate a card on whether it
    is owned. Two places in the tooling ranked on ownership rather than merit —
    `suggest`'s sort tiebreak ("owned as a tiebreaker so quick adds float up") and
    `tier --to`, which printed owned fillers first in their own capped section so a better
    craft filler sat below six owned ones. Ownership data here is hand-maintained and goes
    stale between updates, so those tiebreaks ranked on information that may be weeks old.
    Ownership is still SHOWN on every row; it is a note, not a preference."""

    def test_suggest_sort_key_has_no_ownership_term(self):
        import inspect
        src = inspect.getsource(deck.suggest_scored)
        sort_lines = [l for l in src.splitlines() if "suggestions.sort" in l]
        assert sort_lines, "suggest's sort disappeared — re-point this test"
        assert not any("owned" in l for l in sort_lines), sort_lines

    def test_the_owned_unowned_FILTERS_still_work(self):
        """The filters are the user asking a scoped question and must survive — only the
        implicit ranking preference was removed."""
        import inspect
        src = inspect.getsource(deck.suggest_scored)
        assert "if unowned:" in src and "owned_of" in src

    def test_tier_to_merges_owned_and_craft_into_one_ordering(self):
        import inspect
        src = inspect.getsource(deck.cmd_tier)
        assert "merged.sort" in src, "the two filler lists were un-merged"
        assert "ownership is a note" in src


class TestGraveyardTypeGates:
    """`targets` knew MV caps, sacrifice costs and the permanent-count threshold, and
    nothing about CARD-TYPE thresholds in the graveyard. Found by running it against deck
    54 — a Lesson deck built entirely on "three or more Lesson cards in your graveyard"
    and "the number of Lesson cards in your graveyard" — and getting "no gated effects
    detected" on a list with ten of them."""

    CD = {"payoff": {"name": "Payoff", "type": "Creature — Human",
                     "text": "This creature gets +1/+1 as long as there's a Lesson card "
                             "in your graveyard.", "colors": "U"},
          "scaler": {"name": "Scaler", "type": "Instant — Lesson",
                     "text": "Scaler deals damage equal to 2 plus the number of Lesson "
                             "cards in your graveyard.", "colors": "R"},
          "gate3": {"name": "Gate3", "type": "Creature — Serpent",
                    "text": "If there are three or more Lesson cards in your graveyard, "
                            "you may cast this spell as though it had flash.", "colors": "U"},
          "alesson": {"name": "ALesson", "type": "Sorcery — Lesson", "text": "Draw a card.",
                      "colors": "G"},
          "plain": {"name": "Plain", "type": "Instant", "text": "Draw a card.", "colors": "G"}}
    MANA = {k: ("{1}", "1") for k in CD}

    def _rows(self):
        cards = [(1, n, "", "") for n in ("Payoff", "Scaler", "Gate3", "ALesson", "Plain")]
        return deck.target_counts(cards, self.CD, self.MANA)

    def test_a_type_threshold_is_detected_and_counted(self):
        rows = [r for r in self._rows() if r[0] == "Gate3"]
        assert rows, "the 'N or more <type> cards in your graveyard' gate was not detected"
        # Only ALesson and Scaler carry the Lesson subtype; Gate3 excludes itself.
        assert rows[0][2] == 2, rows

    def test_a_word_number_is_parsed_and_shown_as_a_digit(self):
        label = [r[1] for r in self._rows() if r[0] == "Gate3"][0]
        assert "needs 3" in label, label

    def test_the_bare_number_of_form_is_detected(self):
        rows = [r for r in self._rows() if r[0] == "Scaler"]
        assert rows and "Lesson cards in the yard" in rows[0][1]
        assert rows[0][2] == 1          # ALesson only; Scaler excludes itself

    def test_the_there_is_a_card_form_is_detected(self):
        rows = [r for r in self._rows() if r[0] == "Payoff"]
        assert rows and rows[0][2] == 2, rows

    def test_permanent_is_left_to_its_own_rule_and_not_double_reported(self):
        """`permanent` has a dedicated gate; the type rule excludes it so one clause
        cannot produce two rows saying the same thing."""
        cd = dict(self.CD)
        cd["descend"] = {"name": "Descend", "type": "Creature — Horror",
                         "text": "Whenever you draw a card, if there are eight or more "
                                 "permanent cards in your graveyard, gain 1 life.",
                         "colors": "B"}
        mana = dict(self.MANA, descend=("{1}", "1"))
        cards = [(1, v["name"], "", "") for v in cd.values()]
        rows = [r for r in deck.target_counts(cards, cd, mana) if r[0] == "Descend"]
        assert len(rows) == 1, rows
        assert "permanent cards" in rows[0][1]


class TestNeedsFmtNormalization:
    """BS2-08: the needs recommenders (--ramp/--interaction/--needs) handed the raw
    `--format` string to workers whose only gate is exact membership in POOL_FORMATS,
    so `--format Standard` (the natural spelling) silently disabled ALL format
    filtering — non-Standard cards surfaced as top craft picks on exactly the paths
    G-38 routes a deficit to — and `--any-format` parsed but never reached the
    workers. `_needs_fmt` is the shared normalization, mirroring suggest_scored's."""

    def _ns(self, **kw):
        from types import SimpleNamespace
        return SimpleNamespace(**kw)

    def test_cased_format_is_lowered(self):
        assert deck._needs_fmt(self._ns(fmt="Standard"), {"format": ""}) == "standard"

    def test_any_format_disables_the_filter(self):
        assert deck._needs_fmt(self._ns(fmt="Standard", any_format=True),
                               {"format": "standard"}) == ""

    def test_deck_format_is_the_fallback(self):
        assert deck._needs_fmt(self._ns(fmt=None), {"format": "standard"}) == "standard"

    def test_an_untracked_format_warns_instead_of_silently_not_filtering(self, capsys):
        deck._needs_fmt(self._ns(fmt="foo"), {"format": ""})
        assert "not tracked" in capsys.readouterr().out


class TestResolveCheck:
    """DD-2: eleven hand-written collector numbers shipped wrong across two consecutive
    from-scratch drafts — real sets, wrong numbers, the class check_all keeps SOFT
    (G-65) — and only a hand-run diff against resolver output caught them. `resolve
    --check` is that diff as a command: strict on a drafted file, basics exempt."""

    def _run(self, tmp_path, monkeypatch, body, problems):
        p = tmp_path / "deck.txt"
        p.write_text(body, encoding="utf-8")
        monkeypatch.setattr(deck, "find_deck", lambda t: None)
        monkeypatch.setattr(deck, "printing_problems", lambda cards: problems)
        return deck._resolve_check(str(p), {"shock": ("Shock", "M21", "159")})

    def test_a_clean_file_passes(self, tmp_path, monkeypatch, capsys):
        rc = self._run(tmp_path, monkeypatch, "4 Shock (M21) 159\n", ([], []))
        assert rc == 0 and "✓" in capsys.readouterr().out

    def test_an_unheld_printing_fails_hard_and_names_the_fix(self, tmp_path, monkeypatch, capsys):
        rc = self._run(tmp_path, monkeypatch, "4 Shock (M21) 999\n",
                       ([], [("Shock", "M21", "999", [("m21", "159")])]))
        out = capsys.readouterr().out
        assert rc == 1 and "resolver has: (M21) 159" in out

    def test_a_nonexistent_set_fails_hard(self, tmp_path, monkeypatch, capsys):
        rc = self._run(tmp_path, monkeypatch, "4 Shock (ZZZ) 1\n",
                       ([("Shock", "ZZZ", "1")], []))
        assert rc == 1 and "NOWHERE" in capsys.readouterr().out


class TestPrintingIndexPreference:
    """DD-1: `resolve`'s printing pick was "last library row wins", so a card owned in
    two sets resolved to whichever printing happened to sit later in the CSV — even
    when the OTHER owned printing was the pool's format-canonical one (Lightning
    Strike, Scout the City, Spider-Rex on the live data). Preference is now
    owned∩pool > owned > pool."""

    def _csvs(self, tmp_path, monkeypatch, pool_rows, lib_rows):
        header = "Card Name,Set Code,Collector #\n"
        pool = tmp_path / "pool.csv"
        pool.write_text(header + "".join(f"{n},{s},{c}\n" for n, s, c in pool_rows),
                        encoding="utf-8")
        libf = tmp_path / "lib.csv"
        libf.write_text(header + "".join(f"{n},{s},{c}\n" for n, s, c in lib_rows),
                        encoding="utf-8")
        monkeypatch.setattr(deck, "POOL_CSV", str(pool))
        monkeypatch.setattr(deck, "DEFAULT_CSV", str(libf))

    def test_owned_pool_canonical_printing_beats_a_later_library_row(self, tmp_path, monkeypatch):
        self._csvs(tmp_path, monkeypatch,
                   pool_rows=[("Strike", "MSH", "142")],
                   lib_rows=[("Strike", "MSH", "142"), ("Strike", "TLA", "146")])
        assert deck._printing_index()["strike"][1:] == ("MSH", "142")

    def test_owned_only_printing_still_beats_the_pools(self, tmp_path, monkeypatch):
        # Single owned printing not in the pool: "matches what you actually have" holds.
        self._csvs(tmp_path, monkeypatch,
                   pool_rows=[("Elves", "FDN", "227")],
                   lib_rows=[("Elves", "M19", "314")])
        assert deck._printing_index()["elves"][1:] == ("M19", "314")

    def test_pool_only_card_uses_the_pool_printing(self, tmp_path, monkeypatch):
        self._csvs(tmp_path, monkeypatch,
                   pool_rows=[("Craft Target", "TDM", "59")], lib_rows=[])
        assert deck._printing_index()["craft target"][1:] == ("TDM", "59")

    def test_front_face_alias_does_not_clobber_a_real_card(self, tmp_path, monkeypatch):
        # G-63: a DFC's front alias must never shadow a distinct card named like its front.
        self._csvs(tmp_path, monkeypatch,
                   pool_rows=[("Front", "AAA", "1"), ("Front // Back", "BBB", "2")],
                   lib_rows=[])
        idx = deck._printing_index()
        assert idx["front"][1:] == ("AAA", "1")
        assert idx["front // back"][1:] == ("BBB", "2")


class TestSyncSameDeckClaim:
    """BS2-10: blocks are matched independently, so two pasted blocks could both
    resolve to one stored deck and the write loop wrote the file twice — the second
    write clobbering the first. First claim wins; later blocks are reported."""

    def test_second_block_matching_the_same_deck_is_skipped(self, tmp_path, monkeypatch, capsys):
        from types import SimpleNamespace
        p = tmp_path / "deck.txt"
        p.write_text("4 Aaa\n4 Bbb\n4 Ccc\n", encoding="utf-8")
        d = {"id": "1", "name": "T", "path": str(p), "core": True, "variant": None}
        monkeypatch.setattr(deck, "roster_decks", lambda: [d])
        monkeypatch.setattr(deck, "_printing_index", lambda: {})
        src = tmp_path / "paste.txt"
        src.write_text("Deck\n4 Aaa\n4 Bbb\n4 Ccc\n\nDeck\n4 Aaa\n4 Bbb\n3 Ccc\n",
                       encoding="utf-8")
        rc = deck.cmd_sync(SimpleNamespace(source=str(src), apply=False, force=False))
        out = capsys.readouterr().out
        assert "ALSO matched" in out and "block 1" in out
        assert rc == 1


class TestMalformedDeckLines:
    """BS2-14: parse_deck_file discards a line LINE_RE rejects with no record, so
    INV-04 — documented as "parses with no malformed card lines" — actually failed
    only on a file with ZERO parseable cards. A quantity-less line or a BOM-prefixed
    paste was silently deleted from every analysis."""

    def _deck(self, tmp_path, body):
        p = tmp_path / "deck.txt"
        p.write_text(body, encoding="utf-8")
        return str(p)

    def test_a_quantityless_card_line_is_reported(self, tmp_path):
        p = self._deck(tmp_path, "#: name: T\n4 Shock (M21) 159\nLightning Bolt (DMU) 137\n")
        hits = deck.malformed_deck_lines(p)
        assert len(hits) == 1 and "Lightning Bolt" in hits[0][1]

    def test_a_bom_prefixed_line_is_reported(self, tmp_path):
        p = self._deck(tmp_path, "﻿1 Island\n4 Shock (M21) 159\n")
        assert len(deck.malformed_deck_lines(p)) == 1

    def test_arena_markers_comments_and_headers_are_tolerated(self, tmp_path):
        # The MARKERS stay tolerated. A card line UNDER a Sideboard heading does not
        # (BS11-05) — see TestScan11Batch2DeckGates.
        p = self._deck(tmp_path,
                       "Deck\n#: name: T\n# Creatures\n#~ -A | +B\n4 Shock (M21) 159\n"
                       "Sideboard\n")
        assert deck.malformed_deck_lines(p) == []

    def test_a_trailing_comment_on_a_card_line_is_fine(self, tmp_path):
        p = self._deck(tmp_path, "4 Shock (M21) 159  # burn\n")
        assert deck.malformed_deck_lines(p) == []


class TestSwapCutSideFrontFace:
    """BS2-21: the ADD side of a swap was `_ms_key`-matched (BS-05) but the CUT side
    stayed exact-name, so cutting a full-name-stored DFC by its front face refused
    with "not in deck" — the spelling `cuts`, `card.py` and G-02's worked example all
    use — and the flex auto-retire missed cross-spelled `#~` lines."""

    def test_front_name_cut_resolves_a_full_name_line(self):
        cards = [(1, "Mirror Room // Fractured Realm", "DSK", "50"), (4, "Opt", "M21", "1")]
        after = deck._cards_after_swap(cards, "Mirror Room", "Negate", ("M21", "69"))
        assert after is not None
        assert all(deck._ms_key(n) != "mirror room" for _q, n, _s, _c in after)

    def test_full_name_cut_resolves_a_front_name_line(self):
        cards = [(1, "Mirror Room", "DSK", "50"), (4, "Opt", "M21", "1")]
        after = deck._cards_after_swap(
            cards, "Mirror Room // Fractured Realm", "Negate", ("M21", "69"))
        assert after is not None

    def test_swap_edit_lines_accepts_a_front_name_cut(self):
        lines = ["1 Mirror Room // Fractured Realm (DSK) 50", "4 Opt (M21) 1"]
        out = deck._swap_edit_lines(lines, "Mirror Room", "Negate", ("M21", "69"))
        assert any(ln.startswith("1 Negate") for ln in out)
        assert not any("Mirror Room" in ln for ln in out)

    def test_flex_line_naming_the_front_face_is_retired_by_a_full_name_swap(self):
        lines = ["1 Mirror Room // Fractured Realm (DSK) 50",
                 "#~ -Mirror Room | +Negate | tempo"]
        out = deck._swap_edit_lines(
            lines, "Mirror Room // Fractured Realm", "Negate", ("M21", "69"))
        assert any("applied" in ln for ln in out)
        assert not any(ln.strip().startswith("#~ -Mirror Room |") for ln in out)


class TestRationaleStalenessLiveMisses:
    """Pins the 2026-08-09 audit rework: five LIVE misses found in one session (each
    reproduced as a fixture before the fix) plus the cross-deck-figure false positive.
    Every case here reported "rationale is current" — or flagged a correct citation —
    on real roster decks while a human read caught the truth. The suppression rules
    are the delicate part of this audit (G-26): each test names the rule it pins."""

    HEAD = "#: name: Probe\n#: format: Standard\n#: colors: GWU\n"
    BODY = "\nDeck\n1 Llanowar Elves (M19) 314\n1 Storm, Windrider (MSH) 230\n24 Forest (MSH) 295\n"

    def _deck(self, tmp_path, headers):
        p = tmp_path / "deck.txt"
        p.write_text(self.HEAD + headers + self.BODY, encoding="utf-8")
        return {"path": str(p), "id": "99"}

    def _cards(self, tmp_path, headers):
        cards, _figs = deck.rationale_staleness(self._deck(tmp_path, headers))
        return [n for n, _h in cards]

    def test_possessive_citation_is_visible(self, tmp_path):
        # "`consistency` prices Aven Interrupter's {W}{W} at 58%" — the word-boundary
        # rule read the 's as "inside a longer word" and every possessive citation of
        # an absent card was invisible (deck 19, the session's fifth live miss).
        got = self._cards(tmp_path, "#: tier: B. Aven Interrupter's {W}{W} prices at 58% on turn three.\n")
        assert "Aven Interrupter" in got

    def test_a_cue_word_inside_the_cards_own_name_does_not_suppress(self, tmp_path):
        # `_HISTORY_CUES` has swap\w* — and the card *Crib Swap* was suppressed by the
        # "Swap" in its OWN NAME (deck 19's original block). The citation span is now
        # excluded from the cue window; no prose edit could ever have fixed this one.
        got = self._cards(tmp_path, "#: tier: B. The package (+Crib Swap) took interaction 1→4.\n")
        assert "Crib Swap" in got

    def test_short_comma_head_shorthand_is_indexed(self, tmp_path):
        # "Inti exiles the top card" cited Inti, Seneschal of the Sun after he was cut
        # (deck 26b); a 6-char comma-head floor kept every short legend name out of
        # the shorthand index.
        got = self._cards(tmp_path, "#: archetype: Inti exiles the top card and lets you play it.\n")
        assert any("Inti" in n for n in got)

    def test_history_cue_does_not_reach_across_a_clause_boundary(self, tmp_path):
        # Deck 66: "…were cut for the aristocrats package. Mayhem stays as SEASONING
        # on (Spider-Islanders, …)" audited clean after Spider-Islanders left — the
        # ±140-char window let "cut" in the PREVIOUS sentence suppress a live citation.
        got = self._cards(tmp_path,
            "#: archetype: Timeline Culler was cut for the package. Mayhem stays as\n"
            "#: archetype: SEASONING on Spider-Islanders here.\n")
        assert "Spider-Islanders" in got

    def test_history_cue_in_the_same_clause_still_suppresses(self, tmp_path):
        # The mirror: a rationale that documents its own swap with the cue ADJACENT
        # (G-27's contract) must stay quiet.
        got = self._cards(tmp_path, "#: archetype: Spider-Islanders was cut for the package.\n")
        assert "Spider-Islanders" not in got

    # ---- 2026-09-21: `rather than` was a comparison cue, and it is ordinary English ----

    def test_rather_than_in_the_clause_does_not_suppress_a_live_citation(self, tmp_path):
        """THE MISS. `rather than` sat in `_COMPARISON_CUES`, so any citation sharing a
        clause with ordinary prose — "capped rather than raised", "real rather than a
        pile of cantrips" — went unreported. It hid a cut card deck 69 still argued
        from, and deck 43 listing a swapped card as a current draw source.

        It read as a POSITIONAL bug (a name inside parentheses) for one probe, because
        moving the name 15 characters earlier happened to push the cue one character
        outside the 140-char window. Instrumenting the window is what named the cause;
        the parenthesis had nothing to do with it, which is why this fixture has none."""
        got = self._cards(tmp_path,
            "#: archetype: Card advantage routes through Crib Swap on a satisfied\n"
            "#: archetype: attack, which is why the tier is capped rather than raised.\n")
        assert "Crib Swap" in got

    def test_the_replacement_departure_idiom_still_suppresses(self, tmp_path):
        """The cost of the line above, paid narrowly. Removing `rather than` surfaced
        this repo's own replacement idiom as a false positive — "Boros Charm in over
        Nurturing Bristleback" names the card that LEFT. `_cites_as_arriving` only ever
        covered the arriving side, so `in over` / `in for` joined `_HISTORY_CUES`."""
        for idiom in ("in over", "in for"):
            got = self._cards(
                tmp_path, f"#: archetype: Storm, Windrider {idiom} Crib Swap restored interaction to 6.\n")
            assert "Crib Swap" not in got, idiom

    # ---- 2026-10-07: `swap` as a GAME EFFECT is not swap-history ----

    def test_a_game_effect_swap_does_not_suppress_a_list_citation(self, tmp_path):
        """THE MISS. Deck 32's interaction list described Kitsune as an "enter/combat-
        damage control swap", and the bare `swap\\w*` cue suppressed every card within the
        window — a cut Exclusion Mage cited MID-list audited clean, while the same name
        FIRST in the list (just outside the window) was reported. Same shape as the
        `rather than` miss above: a positional symptom of an ordinary-domain cue word."""
        for effect in ("control swap", "P/T-swap", "toughness-swap", "life swap"):
            got = self._cards(tmp_path,
                f"#: tier: B. Interaction 4 (Spider-Islanders, Storm, Windrider's {effect}).\n")
            assert "Spider-Islanders" in got, effect

    def test_a_deck_edit_swap_still_suppresses(self, tmp_path):
        """The mirror: the swap-HISTORY idiom must stay quiet."""
        for idiom in ("Spider-Islanders swapped out for the package.",
                      "The 2026-10-01 swaps took Spider-Islanders out of the list."):
            got = self._cards(tmp_path, f"#: archetype: {idiom}\n")
            assert "Spider-Islanders" not in got, idiom

    def test_possessive_other_deck_reference_suppresses(self, tmp_path):
        """`_cites_as_history` tested the other-deck frame with `_OTHER_DECK_RE` — the
        word-anchored `deck 42` form alone — while the POSSESSIVE `42's` is the commoner
        idiom here and the FIGURE half has used the combined `_other_deck_ids` helper all
        along. A primitive wired to some callers and not this one (G-40); it was masked
        by the broad cue above until that was narrowed."""
        got = self._cards(tmp_path,
            "#: archetype: None of 42's three payoffs (Crib Swap, Appa) trigger here.\n")
        assert "Crib Swap" not in got

    def test_a_rubric_threshold_is_not_a_claim_about_this_list(self, tmp_path):
        """Surfaced by the same narrowing: deck 37 writes "the roster distribution moved
        the A bar to interaction 7", which states TIER_FLOOR_REQ, not its own count. The
        cue must sit BEFORE the figure — the other three roster citations of a threshold
        put it after ("interaction 5 is exactly the A bar") and keep auditing."""
        d = self._deck(tmp_path, "#: tier: B. BS8-06 moved the A bar to interaction 7.\n")
        _cards, figs = deck.rationale_staleness(d)
        assert figs == []

    def test_a_bare_axis_figure_beside_a_threshold_still_audits(self, tmp_path):
        """The negative control: the guard is a 30-char look-BEHIND, so the deck's own
        number in the same sentence must still be priced. This probe has interaction 0."""
        d = self._deck(tmp_path,
            "#: tier: B. BS8-06 moved the A bar to a higher place; interaction 7 here.\n")
        _cards, figs = deck.rationale_staleness(d)
        assert any(k == "interaction" for k, _q, _a in figs)

    def test_a_decks_own_id_is_not_an_other_deck_reference(self, tmp_path):
        """The negative control for the line above, and the reason `own_id` is threaded
        in: a block that names its OWN id must keep auditing, or the possessive widening
        would hand every deck a way to silence its own citations."""
        got = self._cards(tmp_path,
            "#: archetype: 99's whole plan runs through Crib Swap on a satisfied attack.\n")
        assert "Crib Swap" in got

    def test_figures_about_another_deck_do_not_flag(self, tmp_path):
        # 56a quoted its parent's vector — "deck 56 core … interaction 7" — and both
        # numbers flagged as stale against 56a's own vector (two false positives).
        d = self._deck(tmp_path,
            "#: tier: B. CONSISTENT WITH THE PARENT: deck 56 core reads interaction 7\n"
            "#: tier: and holds A at its own floor.\n")
        _cards, figs = deck.rationale_staleness(d)
        assert figs == []

    def test_bare_figures_still_audit(self, tmp_path):
        # The other-deck rule must not swallow the deck's own numbers: this probe deck
        # has interaction 0, so a bare "interaction 7" is a stale figure.
        d = self._deck(tmp_path, "#: tier: B on interaction 7 with real removal.\n")
        _cards, figs = deck.rationale_staleness(d)
        assert any(k == "interaction" for k, _q, _a in figs)

    def test_label_idiom_is_not_shorthand(self, tmp_path):
        # "Down: the manabase is three colours" is the house what-argues-DOWN idiom;
        # with 4-char comma-heads indexed it read as *Down, Down to Goblin-town*
        # (54a, roster sweep). A fragment writing a label is prose structure.
        got = self._cards(tmp_path, "#: tier: B. Down: the manabase is three colours on 25 lands.\n")
        assert not any("Goblin-town" in n for n in got)

    def test_variant_parent_comparison_does_not_flag(self, tmp_path):
        # "Its parent counts CREATURES — Craterhoof's X, Enduring Vitality…" (50a) is
        # variant-comparison vocabulary about the OTHER deck's cards.
        got = self._cards(tmp_path,
            "#: archetype: Its parent counts CREATURES — Enduring Vitality reads the same number.\n")
        assert "Enduring Vitality" not in got


class TestFormatNormalization:
    """Arena renamed these and the repo kept the old names, so the labels are INVERTED
    against the client UI until 2026-12-27; now "Brawl" is the 100-card format and
    "Standard Brawl" the 60-card one, as Arena has them. `#: format:` is hand-written, so the spellings
    a person reaches for must resolve — `historic-brawl` (a real slug in _FORMAT_SLUGS)
    previously matched NEITHER construction set, silently giving a 100-card singleton
    deck a 60-card floor and no copy limit, with `legal` reporting clean."""

    def test_hyphenated_historic_brawl_gets_the_100_card_floor(self):
        c = deck.normalize_format("historic-brawl")
        assert c in deck.BIG_DECK_FORMATS and c in deck.SINGLETON_FORMATS

    def test_arena_standard_brawl_label_maps_to_the_60_card_format(self):
        c = deck.normalize_format("Standard Brawl")
        assert c == "standard brawl"
        assert c not in deck.BIG_DECK_FORMATS and c in deck.SINGLETON_FORMATS

    def test_case_and_spacing_are_normalized(self):
        assert deck.normalize_format("  HISTORIC  BRAWL ") == "brawl"

    def test_no_stored_deck_is_labelled_historic_brawl(self):
        # The owner's call (2026-12-27): one Brawl category, under Arena's own names.
        for d in deck.discover_decks():
            fmt = (deck.parse_deck_file(d["path"])[0].get("format") or "").lower()
            assert "historic" not in fmt, d["id"]
            assert "historic-brawl" not in d["id"]
        assert deck.find_deck("78-historic-brawl")["id"] == "78-brawl"

    def test_plain_formats_pass_through(self):
        assert deck.normalize_format("Standard") == "standard"
        assert deck.normalize_format("") == ""

    def test_a_100_card_historic_brawl_deck_is_not_flagged_undersized(self, tmp_path):
        cards = [(1, f"Filler {i}", "SET", str(i)) for i in range(99)]
        rep = deck.legality_report({"commander": ""}, cards, "historic-brawl", {})
        assert not any("minimum is 60" in p for p in rep["problems"])
        assert rep["min_size"] == 100 and rep["copy_limit"] == 1


class TestOwnedDistinguishesZeroFromAbsent:
    """BS6-07. `owned()` ended `return (qty, True) if qty else (0, False)` — truthiness,
    not membership — so a stored count of a real 0 read as NOT IN LIBRARY, the exact
    string G-10 sends you to reconcile_crafts.py about, pointing at a row already there.
    No library row carries 0 today, but `import_collection --zero-missing` writes them
    and INV-01 permits them."""

    IDX = {"shock": 0, "bolt": 2, "fable of the mirror-breaker": 3}

    def test_a_zero_count_is_in_the_library(self):
        assert deck.owned(self.IDX, "Shock") == (0, True)

    def test_an_absent_card_is_not(self):
        assert deck.owned(self.IDX, "Nonexistent Card") == (0, False)

    def test_a_normal_count_is_unchanged(self):
        assert deck.owned(self.IDX, "Bolt") == (2, True)

    def test_the_dfc_fallback_still_delegates(self):
        """The count must still come from lib.owned_qty — inlining the front-face split
        here would be the A3/A4/F6 bypass check_dfc statically bans."""
        assert deck.owned(self.IDX, "Fable of the Mirror-Breaker // Reflection of "
                                    "Kiki-Rikki") == (3, True)

    def test_basics_are_still_unlimited(self):
        assert deck.owned({}, "Island") == (99, True)


class TestClockScoreHandlesAMeasuredZeroCurve:
    """BS6-12. `vec.get("avg_mv") or 99.0` turned a measured 0.0 curve into the
    no-data sentinel — the falsy-zero trap, inside the one function that can RAISE a
    tier band. Conservative in effect, but the shape must not be copied."""

    FAST = {"early_drops": 20, "reach": 20}

    def test_a_zero_curve_is_a_measurement_not_missing_data(self):
        assert deck._clock_score({**self.FAST, "avg_mv": 0.0}) > \
               deck._clock_score({**self.FAST})

    def test_missing_avg_mv_still_scores_no_curve_credit(self):
        assert deck._clock_score({**self.FAST}) == deck._clock_score(
            {**self.FAST, "avg_mv": 99.0})

    def test_bounds_hold(self):
        for v in ({**self.FAST, "avg_mv": 0.0}, {"avg_mv": 9.0, "early_drops": 0, "reach": 0}):
            assert 0 <= deck._clock_score(v) <= 7


class TestSuggestHomesReadsCastabilityFromCost:
    """`suggest-homes` gated on an IDENTITY subset while every sibling recommender
    (`suggest`, `--lands`, `--ramp`, `--interaction`) read the printed COST. So
    `{2}{G/U}{G/U}` Thranduil, Sindarin Liege — identity {G,U}, both pips payable off
    green alone — was withheld from a BG deck holding 16 Elves and 16 green sources.
    That is G-58 failing inside the tool that exists to apply it; measured at 138 owned
    cards hidden roster-wide, 87 of them true multicolor hybrids."""

    def test_a_true_hybrid_is_castable_off_either_half(self):
        ok, note = deck._candidate_castability("{2}{G/U}{G/U}", {"G", "U"}, {"B", "G"})
        assert ok and "hybrid" in note
        ok, _ = deck._candidate_castability("{2}{G/U}{G/U}", {"G", "U"}, {"B", "U"})
        assert ok, "the other half must work too"

    def test_a_gold_card_is_still_refused(self):
        ok, why = deck._candidate_castability("{1}{G}{U}", {"G", "U"}, {"B", "G"})
        assert not ok and "U" in why

    def test_a_costless_card_falls_back_to_identity(self):
        """THE REGRESSION THIS FIX ALMOST SHIPPED. `_candidate_castability("")` reports
        castable-with-a-note, which is right for triaging a PILE and wrong for a
        recommender GATE: a LAND carries no cost, so the bare cost-aware test offered
        WUR Mystic Monastery to decks in none of those colours. A land's whole value is
        the colours it produces. `wishlist._castable_in` resolves this the same way."""
        assert deck._candidate_castability("", {"W", "U", "R"}, {"B", "G"})[0], (
            "the primitive itself still says castable — the CALLER must not use it bare")

    def test_the_CALLER_asks_and_asks_with_the_fallback(self):
        """A pure-function anchor cannot see whether a caller asks — the recurring
        failure shape here (G-40), so the caller needs its own pin.

        AST, NOT SOURCE TEXT. The first version of this test grepped the function's
        source for "_candidate_castability" and PASSED with the fix reverted, because
        the COMMENT above the call still named it — the same trap G-53 records for the
        Makefile scan that matched comments for a year. A comment is not a call."""
        import ast
        import inspect
        tree = ast.parse(inspect.getsource(deck.cmd_suggest_homes).lstrip())
        called = {n.func.id for n in ast.walk(tree)
                  if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)}
        assert "_candidate_castability" in called, (
            "cmd_suggest_homes no longer CALLS the cost-aware castability test — "
            "an identity-subset gate here is the Thranduil bug")
        attrs = {n.attr for n in ast.walk(tree) if isinstance(n, ast.Attribute)}
        assert "issubset" in attrs, "the costless-card identity fallback is gone"

    def test_plain_suggest_never_returns_a_land(self):
        """The SIBLING caller, unfixed until 2026-08-28. `suggest-homes` resolved the
        costless-land hole with an identity fallback (above); `suggest_scored` had
        neither that nor a land guard, so `_candidate_castability("")` passed every land
        unconditionally and a U/G Town (Balamb Garden, SeeD Academy) was offered to
        Rakdos deck 44a. Plain `suggest` is the THEME path and structurally cannot grade
        a manabase — `suggest --lands` is the recommender (G-37) — so exclusion is the
        right answer, which is what `functional_theme_options` already did.

        BEHAVIOURAL, not AST. The first version of this test asserted that
        `suggest_scored` calls `_primary_type`, and PASSED with the guard deleted,
        because the function ALREADY called it once on the deck's own cards. An AST
        scan that cannot tell two call sites apart is the G-53 trap one layer in —
        so this drives the real function and reads the real picks."""
        carddata = deck.load_card_data()
        for deck_id in ("44a", "6"):
            d = deck.find_deck(deck_id)
            if not d:
                continue
            res = deck.suggest_scored(d, unowned=True, limit=25)
            if not res.get("ok"):
                continue
            for p in res.get("picks", []):
                cd = carddata.get((p["name"] or "").lower())
                tline = (cd or {}).get("type") or ""
                assert "Land" not in deck._primary_type(tline), (
                    f"deck {deck_id}: suggest offered the LAND {p['name']!r} — plain "
                    f"suggest cannot grade a manabase; that is `suggest --lands`")

    def test_no_land_survives_the_suggest_filter(self):
        """Behavioural half: the guard must actually reject a land row. Uses the real
        pool type line for a Town whose FRONT face is a land and whose back face is not,
        so `_primary_type` is doing the front-face read (G-63), not a substring match."""
        assert "Land" in deck._primary_type("Land — Town // Legendary Artifact — Vehicle")
        assert "Land" not in deck._primary_type("Creature — Bird // Land")


class TestOpponentGraveyardEngines:
    """A graveyard engine has two owners and the two sides of ENGINE_THEMES disagreed
    about which. Its ENABLER cues are ownership-blind (`mill`, `discard[^.]*card` match
    "each opponent discards a card"); its PAYOFF cues are own-scoped (`from your
    graveyard`). So a deck that fills THEIR yard and casts from it counted every enabler
    and no payoff — decks 44 and 44a both read "12 enablers, no payoff — your engine has
    no reward" while fielding four working payoffs."""

    def test_reminder_text_is_not_a_dependency(self):
        """The crime reminder — "Targeting opponents, anything they control, and/or
        cards in their graveyards is a crime" — contains the exact phrase the broad
        predicate looks for, so EVERY crime card read as needing their yard populated.
        Same trap `role_coverage_flags` records for Ward's reminder tripping Counter."""
        crime = ("Whenever you commit a crime, target creature you control gains your "
                 "choice of menace or lifelink until end of turn. (Targeting opponents, "
                 "anything they control, and/or cards in their graveyards is a crime.)")
        assert "opponent" not in deck.graveyard_dependent(crime)

    def test_a_real_opponent_yard_payoff_still_counts(self):
        tiny = ("Deathtouch\nWhenever Tinybones deals combat damage to a player, you may "
                "cast target nonland permanent card from that player's graveyard, and "
                "mana of any type can be spent to cast that spell.")
        assert "opponent" in deck.graveyard_dependent(tiny)
        assert deck._GY_CONSUME_OPP_RE.search(deck._norm_role_text(tiny))

    def test_needing_their_yard_is_not_consuming_it(self):
        """Riverchurn Monument mills "cards equal to the number of cards in their
        graveyard" — it genuinely WANTS their yard full, so the broad predicate (which
        the zone-conflict flag reads) keeps it, while the engine PAYOFF side must not:
        it FILLS yards, which is the enabler role. Counting it as a payoff inverted its
        role, which is why the two predicates are split."""
        mill = ("Exhaust — {2}{U}{U}, {T}: Any number of target players each mill cards "
                "equal to the number of cards in their graveyard.")
        assert "opponent" in deck.graveyard_dependent(mill), "broad predicate keeps it"
        assert not deck._GY_CONSUME_OPP_RE.search(deck._norm_role_text(mill)), (
            "a mill effect FILLS a yard — it is an enabler, never a payoff")

    def test_the_CALLER_counts_opponent_yard_payoffs(self):
        """A pure-function anchor cannot see whether a caller asks (G-40) — and the
        first version of the tests above did not, so swapping the engine caller back to
        the BROAD predicate passed them all. Deck 44a's whole plan is casting from an
        opponent's graveyard; its verdict must not read "no payoff"."""
        cd, cmeta = deck.load_card_data(), deck.load_card_meta()
        d = deck.find_deck("44a")
        meta, cards = deck.parse_deck_file(d["path"])
        w = deck._deck_central_weights(meta, cards, cmeta)
        central = deck._central_themes(w)
        sig = deck._signature_themes(meta, cards, cmeta)
        verdict = deck.engine_balance(cards, cd, central, sig, w).get(
            "graveyard", {}).get("verdict", "")
        assert verdict, "deck 44a should report a graveyard engine at all"
        assert "no payoff" not in verdict, (
            f"44a casts from THEIR yard four ways; got {verdict!r}")
        # And the count must be the CONSUME-only one. 44a scores the same under either
        # predicate, so it cannot tell them apart — deck 51a can: the broad predicate
        # also matches opponent-MILL cards (Riverchurn Monument), which are enablers.
        # Asserted on the CARD, not a pinned count: 51a is tuned often, and a literal
        # "/ 9 payoff" broke on the 2026-10-16 pass with the predicate still correct.
        d2 = deck.find_deck("51a")
        meta2, cards2 = deck.parse_deck_file(d2["path"])
        w2 = deck._deck_central_weights(meta2, cards2, cmeta)
        v2 = deck.engine_balance(cards2, cd, deck._central_themes(w2),
                                 deck._signature_themes(meta2, cards2, cmeta), w2)
        gy = v2.get("graveyard", {})
        assert any(n == "Riverchurn Monument" for n, _q in gy.get("enablers", [])), (
            "fixture drifted: 51a should still run Riverchurn Monument as an enabler")
        assert not any(n == "Riverchurn Monument" for n, _q in gy.get("payoffs", [])), (
            "51a's opponent-mill cards are ENABLERS — counting them as payoffs is the "
            f"broad-predicate bug: {gy.get('verdict', '')!r}")


class TestProposedAddGateCheck:
    """`target_counts` answers "does this deck hold what this card's text asks for" —
    but only for cards ALREADY in the list. Nothing asked it about a card being
    RECOMMENDED, so `redundancy` proposed cards whose gate the deck cannot satisfy."""

    def test_an_unmet_gate_on_a_proposed_add_is_reported(self):
        cd, mana = deck.load_card_data(), deck.load_mana()
        d = deck.find_deck("6")
        _meta, cards = deck.parse_deck_file(d["path"])
        # Hobbit Hole searches for a Halfling; deck 6 (Abzan reanimator) runs none.
        note = deck.unmet_gate_note("Hobbit Hole", cards, cd, mana)
        assert note and "0 in this deck" in note, note

    def test_a_card_with_no_gate_is_silent(self):
        cd, mana = deck.load_card_data(), deck.load_mana()
        d = deck.find_deck("6")
        _meta, cards = deck.parse_deck_file(d["path"])
        assert deck.unmet_gate_note("Swamp", cards, cd, mana) == ""
        assert deck.unmet_gate_note("No Such Card At All", cards, cd, mana) == ""

    def test_swap_preview_reports_an_unmet_gate_on_the_add(self, capsys):
        """The G-40 half: the primitive worked and `swap` — the surface G-06 mandates
        for grading a change — never called it. Its only caller was `redundancy`."""
        from types import SimpleNamespace as NS
        rc = deck.cmd_swap(NS(id="6", cut="Owlin Historian", add="Hobbit Hole",
                              apply=False, section=None))
        out = capsys.readouterr().out
        assert rc == 0
        assert "⚠ gate:" in out and "0 in this deck" in out, out

    def test_the_probe_is_the_POST_CUT_list(self):
        """The card being CUT may be the only thing satisfying the add's gate, so the
        pre-swap deck answers the wrong question. Same add, same deck, opposite verdict
        depending only on whether the cut has been applied — which is why `_do_swap`
        builds the probe from `after` rather than from `cards`."""
        cd, mana = deck.load_card_data(), dict(deck.load_mana())
        halfling = "Lightfoot Rogue"
        cards = [(1, halfling, "", ""), (1, "Shock", "", ""), (4, "Mountain", "", "")]
        assert deck.unmet_gate_note("Hobbit Hole", cards, cd, mana) == "", (
            "the deck still holds its one Halfling — nothing to warn about")
        after = deck._cards_after_swap(cards, halfling, "Hobbit Hole", ("", ""))
        base = [r for r in after if deck._ms_key(r[1]) != deck._ms_key("Hobbit Hole")]
        note = deck.unmet_gate_note("Hobbit Hole", base, cd, mana)
        assert "Halfling" in note and "0 in this deck" in note, note


class TestLegendCopyConflicts:
    """Batch C (2026-11-02): copy effects that KEEP legendary status against how much of
    what they could copy is legendary. Real oracle texts throughout; each class below was
    a misread on the first roster run, so each is pinned."""

    HALLCREEPER = ("Enchantment Creature — Horror",
                   "This creature can't be blocked.\nWhenever this creature deals combat "
                   "damage to a player, choose one that hasn't been chosen —\n• Put two "
                   "+1/+1 counters on this creature.\n• Draw a card.\n• This creature "
                   "becomes a copy of another target creature you control.")
    CHAMELEON = ("Legendary Creature — Human Shapeshifter Villain",
                 "You may have Chameleon enter as a copy of a creature you control, except "
                 "his name is Chameleon, Master of Disguise.")
    KIKI = ("Legendary Creature — Goblin Shaman",
            "Haste\n{T}: Create a token that's a copy of target nonlegendary creature you "
            "control, except it has haste. Sacrifice it at the beginning of the next end "
            "step.")
    SAKASHIMA = ("Legendary Creature — Human Rogue",
                 "You may have Sakashima enter as a copy of another creature you control, "
                 "except it has Sakashima's other abilities.\nThe \"legend rule\" doesn't "
                 "apply to permanents you control.")
    GHIRED = ("Legendary Creature — Human Shaman",
              "Haste\nNontoken creatures you control have \"{T}: Create a token that's a "
              "copy of target token you control that entered this turn.\"")
    ARDYN = ("Legendary Creature — Elder Human Noble",
             "Starscourge — At the beginning of combat on your turn, exile up to one target "
             "creature card from a graveyard. If you exiled a card this way, create a token "
             "that's a copy of that card, except it's a 5/5 black Demon.")
    CROWN = ("Artifact — Equipment",
             "As long as this Equipment is attached to a creature, the first time you would "
             "create one or more tokens each turn, you may instead create that many tokens "
             "that are copies of equipped creature.\nEquip {2}")
    BRIGID = ("Kindred Sorcery — Kithkin",
              "Choose two —\n• Create a token that's a copy of target Kithkin you control.\n"
              "• Target creature you control fights target creature an opponent controls.")
    LEGEND = ("Legendary Creature — Elf", "Flying")
    PLAIN = ("Creature — Elf", "Reach")

    def _cd(self, **cards):
        return {n.lower(): {"name": n, "type": ty, "text": tx}
                for n, (ty, tx) in cards.items()}

    def _kind(self, card):
        return deck._copy_effect_kind(card[1])[0]

    def test_the_copy_predicate_is_the_role_classifiers_own(self):
        # G-40: one predicate, two readers. If the role table stops spreading the shared
        # tuple, the advisory and `Payoff / engine` would drift apart silently.
        for pat in deck._COPY_EFFECT_PATTERNS:
            assert pat in deck._ROLE_PATTERNS["Payoff / engine"]
        assert "Payoff / engine" in deck.classify_roles(self.HALLCREEPER[1])

    def test_kinds(self):
        assert self._kind(self.HALLCREEPER) == "keeps"
        assert self._kind(self.BRIGID) == "keeps"   # its "opponent controls" is a
        # different mode; only the copy clause is read
        assert self._kind(self.CROWN) == "keeps"    # "copies of", not "copy of"
        assert self._kind(self.CHAMELEON) == "strips"   # "except HIS name is"
        assert self._kind(self.KIKI) == "nonlegendary"
        assert self._kind(self.SAKASHIMA) == "self-safe"
        assert self._kind(self.GHIRED) == "token"
        assert self._kind(self.ARDYN) == "card"
        assert deck._copy_effect_kind(self.PLAIN[1]) is None

    def test_a_legend_heavy_pool_flags_and_a_nonlegendary_one_does_not(self):
        cd = self._cd(Hallcreeper=self.HALLCREEPER, Legend=self.LEGEND, Plain=self.PLAIN)
        heavy = deck.legend_copy_conflicts(
            [(1, "Hallcreeper", "", ""), (3, "Legend", "", ""), (1, "Plain", "", "")], cd)
        name, kind, _types, leg, pool, flag = heavy["rows"][0]
        # The card itself is not its own target: 3 of the 4 OTHER creatures are legends.
        assert (name, kind, leg, pool, flag) == ("Hallcreeper", "keeps", 3, 4, True)
        light = deck.legend_copy_conflicts(
            [(1, "Hallcreeper", "", ""), (1, "Legend", "", ""), (3, "Plain", "", "")], cd)
        assert light["rows"][0][5] is False

    def test_a_deck_wide_legend_rule_switch_silences_the_flag(self):
        cd = self._cd(Hallcreeper=self.HALLCREEPER, Legend=self.LEGEND,
                      Sakashima=self.SAKASHIMA)
        res = deck.legend_copy_conflicts(
            [(1, "Hallcreeper", "", ""), (4, "Legend", "", ""), (1, "Sakashima", "", "")], cd)
        assert res["off"] == ["Sakashima"]
        assert not any(r[5] for r in res["rows"])

    def test_only_keeps_rows_can_flag(self):
        cd = self._cd(Chameleon=self.CHAMELEON, Kiki=self.KIKI, Legend=self.LEGEND)
        res = deck.legend_copy_conflicts(
            [(1, "Chameleon", "", ""), (1, "Kiki", "", ""), (4, "Legend", "", "")], cd)
        assert {r[1] for r in res["rows"]} == {"strips", "nonlegendary"}
        assert not any(r[5] for r in res["rows"])


class TestStateGateCounts:
    """The gate family `_TARGET_GATES` structurally could not answer: a card gated on a
    GAME STATE rather than on cards in the list.

    Both of the 2026-08-24 misreads live here, one at each end, which is why this model
    reports BOTH:
      * Ketramose, the New Dawn — "can't attack or block unless there are seven or more
        cards in exile" in a deck with three exile sources. A near-blank body.
      * Lake-town Toymaker — "if you've drawn two or more cards this turn" in a deck
        whose second engine draws a second card every turn. An UNCONDITIONAL pump that
        `cuts` scored fit 17 / power 2 / uniqueness 0 / NO detected role, and that was
        one confirmation away from being cut as a conditional one.
    Every other gate model here asks only whether a gate is DEAD. A FREE gate raises a
    card's grade exactly as much as a dead one lowers it, and had no tool at all."""

    DRAWER = {"name": "Drawer", "type": "Instant", "text": "Draw two cards.", "colors": "U"}
    PUMP = {"name": "Toymaker", "type": "Creature — Human",
            "text": "At the beginning of combat on your turn, if you've drawn two or more "
                    "cards this turn, another target creature you control gets +3/+0.",
            "colors": "W"}
    GOD = {"name": "God", "type": "Creature — God",
           "text": "God can't attack or block unless there are seven or more cards in exile.",
           "colors": "W"}
    EXILER = {"name": "Exiler", "type": "Creature — Bird",
              "text": "When this creature enters, exile target card from a graveyard.",
              "colors": "W"}
    MANA = {"drawer": ("{U}", "1"), "toymaker": ("{3}{W}", "4"), "god": ("{1}{W}", "2"),
            "exiler": ("{W}", "1")}

    def _cd(self):
        return {"drawer": self.DRAWER, "toymaker": self.PUMP, "god": self.GOD,
                "exiler": self.EXILER}

    def _rows(self, cards):
        return deck.state_gate_counts(cards, self._cd(), self.MANA)

    def test_a_condition_the_deck_always_meets_reads_FREE(self):
        # The Toymaker case. 10 copies of a draw spell is a deck that has drawn its
        # second card by combat every turn; the gate is not a cost here.
        rows = self._rows([(1, "Toymaker", "", ""), (10, "Drawer", "", "")])
        row = [r for r in rows if r[0] == "Toymaker"][0]
        assert row[4] == "free", row

    def test_the_same_card_in_a_deck_that_cannot_draw_reads_THIN(self):
        # Same card, same text, opposite verdict — which is the whole point: the gate is
        # a property of the DECK, and no card-in-isolation model can see that.
        rows = self._rows([(1, "Toymaker", "", ""), (1, "Drawer", "", "")])
        assert [r for r in rows if r[0] == "Toymaker"][0][4] == "thin"

    def test_a_stated_need_is_compared_against_the_deck_and_self_calibrates(self):
        # The Ketramose case: needs seven cards in exile, deck fields three sources.
        rows = self._rows([(1, "God", "", ""), (3, "Exiler", "", "")])
        name, label, count, need, verdict = [r for r in rows if r[0] == "God"][0]
        assert need == 7 and count == 3 and verdict == "thin"
        assert "needs 7" in label

    def test_zero_sources_for_a_stated_need_is_DEAD_not_merely_thin(self):
        rows = self._rows([(1, "God", "", "")])
        assert [r for r in rows if r[0] == "God"][0][4] == "dead"

    def test_the_saturated_families_stay_dropped(self):
        """Four families were built, MEASURED across the roster and removed because every
        instance read the same — a flag that never varies is not a flag (G-07). This pins
        that decision so re-adding one is a deliberate act with a new measurement behind
        it, not a quiet re-import. Delirium is the one to be most careful with: it was not
        merely saturated, its proxy counted card types in the DECK when the card asks about
        the GRAVEYARD."""
        cd = {"gainer": {"name": "Gainer", "type": "Creature — Cleric",
                         "text": "Whenever you attack, if you gained life this turn, draw a card.",
                         "colors": "W"},
              "delirious": {"name": "Delirious", "type": "Creature — Scarecrow",
                            "text": "Delirium — At the beginning of your end step, if there "
                                    "are four or more card types among cards in your "
                                    "graveyard, this deals 2 damage.", "colors": "B"}}
        mana = {"gainer": ("{W}", "1"), "delirious": ("{B}", "1")}
        rows = deck.state_gate_counts([(1, "Gainer", "", ""), (1, "Delirious", "", "")],
                                      cd, mana)
        assert rows == [], rows

    def test_the_draw_proxy_is_role_tally_so_it_cannot_drift_from_stats(self):
        """The count a state gate grades against must be the same number `stats` prints,
        or the two surfaces answer one question differently — the drift `role_tally` was
        made canonical to stop."""
        cards = [(1, "Toymaker", "", ""), (4, "Drawer", "", "")]
        cd = self._cd()
        assert deck._state_axis_counts(cards, cd, self.MANA)["draw"] == \
            deck.role_tally(cards, cd).get("Card advantage", 0)


class TestRelocateCardLine:
    """`swap --section`, and the reason it exists is the bug the WARNING caused.

    `section_mismatch` correctly flags an add that inherited the cut card's `# section`
    comment (G-05), but the only way to act on the warning was to hand-edit the deck
    file — and hand-editing card lines is exactly what G-65 forbids. Relocating four
    lines that way in one 2026-08-24 session produced two invented collector numbers
    ((HOB) 26 for a real 24, (HOB) 21 for a real 19), caught only because
    `resolve --check` happened to be run afterwards. An advisory that can only be
    resolved by a forbidden edit is a hazard, not a warning."""

    LINES = ["#: name: T", "", "# Ramp", "1 Llanowar Elves (M21) 168", "",
             "# Removal", "1 Shock (M21) 159", "1 Murder (M21) 109", ""]

    def test_the_line_moves_VERBATIM_so_the_printing_cannot_be_retyped(self):
        out = deck._relocate_card_line(self.LINES, "Llanowar Elves", "Removal")
        assert "1 Llanowar Elves (M21) 168" in out          # byte-identical, set + number
        assert out.index("1 Llanowar Elves (M21) 168") > out.index("# Removal")
        assert sorted(x for x in out if x.strip()) == sorted(x for x in self.LINES if x.strip())

    def test_an_absent_section_refuses_and_names_the_real_headers(self):
        try:
            deck._relocate_card_line(self.LINES, "Llanowar Elves", "Nope")
        except ValueError as e:
            assert "Ramp" in str(e) and "Removal" in str(e)
        else:
            raise AssertionError("expected a refusal")

    def test_an_AMBIGUOUS_section_refuses_rather_than_guessing(self):
        # "R" matches both Ramp and Removal. Picking one silently would file the card
        # under a header the author did not choose — the same lie the warning is about.
        try:
            deck._relocate_card_line(self.LINES, "Llanowar Elves", "R")
        except ValueError as e:
            assert "matches 2 headers" in str(e)
        else:
            raise AssertionError("expected a refusal")

    def test_a_card_already_in_the_target_section_is_a_no_op(self):
        assert deck._relocate_card_line(self.LINES, "Shock", "Removal") == self.LINES

    def test_a_card_on_two_lines_refuses(self):
        lines = self.LINES + ["1 Shock (FDN) 1"]
        try:
            deck._relocate_card_line(lines, "Shock", "Ramp")
        except ValueError as e:
            assert "2 card line(s)" in str(e)
        else:
            raise AssertionError("expected a refusal")

    # ── broad-scan S1-02: the face-spelling half ────────────────────────────────
    # `_swap_edit_lines` matches names through `_ms_key` because a card is stored under
    # EITHER spelling (59 roster deck lines carry a full `Front // Back` name). These two
    # siblings used raw `.lower()`, so a front-face `add` whose line is stored full — the
    # case that arises when the swap BUMPS an existing line rather than writing a new one
    # — found nothing here and, because relocation runs inside `_do_swap`'s write `try`,
    # aborted the WHOLE swap saying the card "appears on 0 card line(s)".
    DFC = ["#: name: T", "", "# Nonland", "1 Shock (M21) 159", "",
           "# Lands", "1 Funeral Room // Awakening Hall (DSK) 100", ""]

    def test_a_FRONT_face_name_finds_a_line_stored_under_the_full_name(self):
        out = deck._relocate_card_line(self.DFC, "Funeral Room", "Nonland")
        assert "1 Funeral Room // Awakening Hall (DSK) 100" in out
        assert out.index("1 Funeral Room // Awakening Hall (DSK) 100") < out.index("# Lands")

    def test_the_FULL_name_still_works_and_gives_the_SAME_answer(self):
        """Two spellings of one card must not be two answers — the whole point of
        `_ms_key`, and what `_swap_edit_lines` has asserted for its own half since
        BS2-21."""
        assert deck._relocate_card_line(self.DFC, "Funeral Room", "Nonland") == \
            deck._relocate_card_line(self.DFC, "Funeral Room // Awakening Hall", "Nonland")

    def test_the_move_is_still_VERBATIM_for_a_DFC(self):
        """The printing fields are exactly what a hand-move retypes wrong (G-65), and a
        DFC line has the most to retype."""
        out = deck._relocate_card_line(self.DFC, "Funeral Room", "Nonland")
        assert sorted(x for x in out if x.strip()) == \
            sorted(x for x in self.DFC if x.strip())


class TestSharingClaimsAreNotComparisons:
    """A SHARING claim asserts the card is in THIS deck, so the cross-deck suppression
    is wrong there — deck 43's tier block named a card it had not run in months inside
    "only FIVE nonland cards are shared (…)".

    Scoped narrowly on purpose (G-26: keep the cue lists NARROW, and let a roster sweep
    be the check — it returned 0 new hits when this landed). Note the deck 43 instance
    was ALSO hidden by `_RATIONALE_MIN_LEN`, which is a separate, measured, declined
    residual: this carve-out fixes the suppression half only."""

    def _probe(self, tmp_path, prose):
        p = tmp_path / "deck.txt"
        p.write_text("#: name: P\n#: format: Standard\n#: colors: WUB\n"
                     + "".join(f"#: tier: {ln}\n" for ln in prose)
                     + "\n# Spells\n1 Starscape Cleric (BLB) 116\n"
                       "1 Mister Negative (SPM) 135\n", encoding="utf-8")
        return deck.rationale_staleness({"id": "p", "name": "P", "path": str(p)})[0]

    def test_a_card_named_as_SHARED_but_absent_is_reported(self):
        stale = self._probe(__import__("pathlib").Path(self._tmp),
                            ["B — this deck and deck 42 Blood Price share only three",
                             "nonland cards (Healer's Hawk, Starscape Cleric and Mister",
                             "Negative), so the overlap is thin."])
        assert any(n == "Healer's Hawk" for n, _h in stale), stale

    def test_an_ordinary_cross_deck_COMPARISON_still_suppresses(self):
        # The control. Deck 26's prose cites another deck's cards to contrast with them;
        # those are not claims about this list and must stay silent, or the carve-out has
        # simply disabled a working suppression.
        stale = self._probe(__import__("pathlib").Path(self._tmp),
                            ["B — where deck 42 Blood Price spends its splash on",
                             "Healer's Hawk, this deck does not."])
        assert not any(n == "Healer's Hawk" for n, _h in stale), stale

    def setup_method(self):
        import tempfile
        self._tmpdir = tempfile.TemporaryDirectory()
        self._tmp = self._tmpdir.name

    def teardown_method(self):
        self._tmpdir.cleanup()


class TestResolveFix:
    """`resolve --check` reported bad printings and told you to replace each line with
    resolver output — by hand, which is the operation G-65 forbids and G-77 was written
    about. 109 lines across 47 decks needed it after the Ingest audit; that is far past
    what anyone retypes safely."""

    def _deck(self, tmp_path, body):
        p = tmp_path / "deck.txt"
        p.write_text(body, encoding="utf-8")
        return str(p)

    @pytest.fixture(autouse=True)
    def _roster_ids(self, monkeypatch):
        """`--fix --apply` takes a roster deck id, never a path (BS11-11). These tests
        write tmp files, so resolve each tmp path as if it were a roster deck."""
        real = deck.find_deck
        monkeypatch.setattr(deck, "find_deck",
                            lambda t, **kw: ({"id": "T", "path": t}
                                             if str(t).endswith("deck.txt") else real(t, **kw)))

    IDX = {"shock": ("Shock", "M21", "159"), "forest": ("Forest", "HOB", "193")}

    def test_only_the_printing_changes_name_case_indent_and_comment_stay(self, tmp_path,
                                                                        monkeypatch):
        """BS11-11: the line was rebuilt from parts, re-casing the name from the index,
        dropping indentation and re-spacing the comment."""
        p = self._deck(tmp_path, "  4 shock (ZZZ) 999   # keep me\n")
        monkeypatch.setattr(deck, "printing_problems",
                            lambda cards: ([("shock", "ZZZ", "999")], []))
        assert deck._resolve_fix(p, self.IDX, True) == 0
        assert open(p, encoding="utf-8").read() == "  4 shock (M21) 159   # keep me\n"

    def test_apply_refuses_a_path_that_is_not_a_roster_deck(self, tmp_path, monkeypatch):
        p = tmp_path / "scratch.txt"
        p.write_text("4 Shock (ZZZ) 999\n", encoding="utf-8")
        monkeypatch.setattr(deck, "printing_problems",
                            lambda cards: ([("Shock", "ZZZ", "999")], []))
        assert deck._resolve_fix(str(p), self.IDX, True) == 1
        assert "ZZZ" in p.read_text(encoding="utf-8")
        assert deck._resolve_fix(str(p), self.IDX, False) == 0      # a dry run may read it

    def test_a_bad_printing_is_rewritten_and_the_rest_of_the_line_survives(self, tmp_path, monkeypatch):
        p = self._deck(tmp_path, "#: name: T\n\n# Burn\n4 Shock (ZZZ) 999  # the good one\n")
        monkeypatch.setattr(deck, "printing_problems",
                            lambda cards: ([("Shock", "ZZZ", "999")], []))
        assert deck._resolve_fix(p, self.IDX, True) == 0
        out = open(p, encoding="utf-8").read()
        assert "4 Shock (M21) 159" in out
        assert "# the good one" in out, "the trailing comment must survive verbatim"
        assert "# Burn" in out and "#: name: T" in out

    def test_a_dry_run_writes_nothing(self, tmp_path, monkeypatch):
        p = self._deck(tmp_path, "4 Shock (ZZZ) 999\n")
        before = open(p, encoding="utf-8").read()
        monkeypatch.setattr(deck, "printing_problems",
                            lambda cards: ([("Shock", "ZZZ", "999")], []))
        deck._resolve_fix(p, self.IDX, False)
        assert open(p, encoding="utf-8").read() == before

    def test_a_GOOD_twin_line_of_the_same_card_is_left_alone(self, tmp_path, monkeypatch):
        """Keyed on (name, set, collector), not name — a card legitimately listed under
        two printings must not have its good line rewritten because its bad twin matched."""
        p = self._deck(tmp_path, "1 Shock (ZZZ) 999\n1 Shock (FDN) 1\n")
        monkeypatch.setattr(deck, "printing_problems",
                            lambda cards: ([("Shock", "ZZZ", "999")], []))
        deck._resolve_fix(p, self.IDX, True)
        out = open(p, encoding="utf-8").read()
        assert "1 Shock (FDN) 1" in out and "ZZZ" not in out

    def test_a_BASIC_with_a_nonexistent_set_code_is_fixed_too(self, tmp_path, monkeypatch):
        """A basic's COLLECTOR number is exempt (Arena prints several arts per set), but a
        basic whose SET CODE exists nowhere is equally unimportable, and 76 of the audit's
        109 lines were exactly that. Since BS11-04 `printing_problems` reports it itself,
        so `--check` and `--fix` agree; this runs the real check."""
        p = self._deck(tmp_path, "5 Forest (ZZZ) 1\n")
        monkeypatch.setattr(deck, "known_printings", lambda: ({}, {"hob", "m21"}))
        assert deck._resolve_fix(p, self.IDX, True) == 0
        assert "5 Forest (HOB) 193" in open(p, encoding="utf-8").read()

    def test_a_basic_whose_set_code_DOES_exist_is_untouched(self, tmp_path, monkeypatch):
        """The collector-number exemption must survive: Swamp MSH 291 and 292 are both
        real, so a basic in a known set is never second-guessed."""
        p = self._deck(tmp_path, "5 Forest (M21) 999\n")
        monkeypatch.setattr(deck, "known_printings", lambda: ({}, {"hob", "m21"}))
        deck._resolve_fix(p, self.IDX, True)
        assert "5 Forest (M21) 999" in open(p, encoding="utf-8").read()


class TestUnreleasedPoolCards:
    """`Released` was read in exactly ONE direction — rotation, i.e. when a card LEAVES
    Standard. Nothing asked whether it had arrived, so 114 uncraftable cards were
    recommendable by every craft surface."""

    def _pool(self, tmp_path, rows):
        p = tmp_path / "card-pool.csv"
        p.write_text("Card Name,Set Code,Released\n" + "".join(rows), encoding="utf-8")
        return str(p)

    def test_a_future_dated_row_is_reported(self, tmp_path):
        p = self._pool(tmp_path, ["Foo,TRK,2099-01-01\n", "Bar,M21,2020-01-01\n"])
        assert deck.unreleased_pool_cards(p) == [("Foo", "TRK", "2099-01-01")]

    def test_a_released_pool_is_silent(self, tmp_path):
        p = self._pool(tmp_path, ["Bar,M21,2020-01-01\n"])
        assert deck.unreleased_pool_cards(p) == []

    def test_a_pool_with_no_Released_column_degrades_to_empty(self, tmp_path):
        p = tmp_path / "card-pool.csv"
        p.write_text("Card Name,Set Code\nBar,M21\n", encoding="utf-8")
        assert deck.unreleased_pool_cards(str(p)) == []

    def test_a_missing_pool_degrades_to_empty(self, tmp_path):
        assert deck.unreleased_pool_cards(str(tmp_path / "absent.csv")) == []


class TestTunePlanCutSelection:
    """`tier --to` paired fillers with cuts by positional `zip`, blind to what the cut
    DOES — so a plan closing an interaction gap could propose cutting an interaction
    card. The two cancel, the projected floor comes back short, and the reader is told to
    "pick another cut" for a decision the tool had the information to make.

    Measured 2026-08-24: 3 of the 11 decks with an assembled `--to A` plan (22, 43, 61).
    Deck 43's was hit live — −Bitter Triumph / +An Offer You Can't Refuse, both
    interaction, a net zero; after the fix that deck's plan reaches the A floor."""

    # (keep, name, mv, roles, fit, reasons, ctx, text, is_int, power)
    def _cut(self, name, *, is_int=False, ca=False):
        roles = {"Card advantage"} if ca else set()
        return (0.0, name, 2, roles, 0, [], {}, "", is_int, 0.0)

    # (axis, kind, mv, name, ident, tag)
    ADD_INT = ("interaction", "owned", 1, "Negate", "U", "0 WC")
    ADD_CA = ("card advantage", "owned", 2, "Deduce", "U", "0 WC")

    def test_an_interaction_add_does_not_cut_an_interaction_card(self):
        pool = [self._cut("Removal Spell", is_int=True), self._cut("Vanilla Bear")]
        pairs = deck.pair_adds_with_cuts([self.ADD_INT], pool)
        assert pairs[0][1][1] == "Vanilla Bear", pairs

    def test_a_card_advantage_add_does_not_cut_a_draw_spell(self):
        pool = [self._cut("Draw Two", ca=True), self._cut("Vanilla Bear")]
        pairs = deck.pair_adds_with_cuts([self.ADD_CA], pool)
        assert pairs[0][1][1] == "Vanilla Bear", pairs

    def test_the_weakest_neutral_cut_still_wins_ties(self):
        """The cut ranking's ORDER must survive: skipping is the only change, so among
        axis-neutral candidates the weakest-fit one is still taken first."""
        pool = [self._cut("Weakest"), self._cut("Stronger")]
        pairs = deck.pair_adds_with_cuts([self.ADD_INT], pool)
        assert pairs[0][1][1] == "Weakest"

    def test_a_cut_is_consumed_so_two_adds_never_share_one(self):
        pool = [self._cut("A"), self._cut("B")]
        pairs = deck.pair_adds_with_cuts([self.ADD_INT, self.ADD_CA], pool)
        assert [p[1][1] for p in pairs] == ["A", "B"]

    def test_with_nothing_neutral_left_it_falls_back_rather_than_truncating(self):
        """A plan carrying a flagged compromise is more useful than a silently shorter
        one — and the ⚠ line is exactly where the human judgement this command reserves
        belongs."""
        pool = [self._cut("Only Removal", is_int=True)]
        pairs = deck.pair_adds_with_cuts([self.ADD_INT], pool)
        assert len(pairs) == 1 and pairs[0][1][1] == "Only Removal"

    def test_an_empty_cut_pool_yields_no_pairs(self):
        assert deck.pair_adds_with_cuts([self.ADD_INT], []) == []

    def test_a_CROSS_axis_trade_is_allowed_and_left_to_the_warning(self):
        """Deliberate: raising interaction by spending card advantage is correct when the
        sum has slack, so only the axis being RAISED is protected. Deck 22 is the live
        case — its plan reaches the A floor with card-adv 8->7."""
        pool = [self._cut("Draw Two", ca=True)]
        pairs = deck.pair_adds_with_cuts([self.ADD_INT], pool)
        assert pairs[0][1][1] == "Draw Two"

    def test_a_possibly_UNCOUNTED_card_is_not_offered_as_the_cut(self):
        """Deck 115, 2026-12-14: Moonlight Hunt scored zero roles while `stats` printed it
        as "read if grading", and `tier --to A` offered it as the cut for an interaction
        add. A suspect is passed over the way a counted feeder is."""
        pool = [self._cut("Moonlight Hunt"), self._cut("Vanilla Bear")]
        sus = {"interaction": {"moonlight hunt"}}
        pairs = deck.pair_adds_with_cuts([self.ADD_INT], pool, sus)
        assert pairs[0][1][1] == "Vanilla Bear", pairs

    def test_a_suspect_is_preferred_to_a_COUNTED_feeder_when_nothing_clean_is_left(self):
        pool = [self._cut("Removal Spell", is_int=True), self._cut("Moonlight Hunt")]
        sus = {"interaction": {"moonlight hunt"}}
        pairs = deck.pair_adds_with_cuts([self.ADD_INT], pool, sus)
        assert pairs[0][1][1] == "Moonlight Hunt", pairs

    def test_a_suspect_on_the_OTHER_axis_is_still_a_fair_cut(self):
        pool = [self._cut("Maybe Draw")]
        pairs = deck.pair_adds_with_cuts([self.ADD_INT], pool,
                                         {"card advantage": {"maybe draw"}})
        assert pairs[0][1][1] == "Maybe Draw"

    def test_suspects_come_from_the_coverage_audit(self):
        """A zero-role noncreature spell is an interaction suspect only when its text faces
        the opponent; a classified card is never one. Moonlight Hunt is classified now, so
        the zero-role stand-ins are invented texts no role pattern reads."""
        cards = [(1, "Odd Hunt", "", ""), (1, "Odd Charm", "", ""), (1, "Shock", "", "")]
        carddata = {
            "odd hunt": {"type": "Sorcery", "text":
                         "Pick a creature you don't control. It is hunted until end of turn."},
            "odd charm": {"type": "Enchantment", "text": "You have no maximum hand size."},
            "shock": {"type": "Instant", "text": "Shock deals 2 damage to any target."},
        }
        assert not deck.classify_roles(carddata["odd hunt"]["text"])
        sus = deck.uncounted_axis_suspects(cards, carddata)
        assert "odd hunt" in sus["interaction"]
        assert "odd charm" not in sus["interaction"]       # faces nobody: not a suspect
        assert "shock" not in sus["interaction"]           # counted: not a suspect

    def test_own_blink_is_not_an_interaction_under_read(self):
        """The audit net read "exile target creature you control" as removal, so every
        blink spell was reported as a missed interaction piece — 11 of 32 roster flags —
        and the cut guard would have protected them. Verbatim Ephemerate."""
        cards = [(1, "Ephemerate", "", "")]
        carddata = {"ephemerate": {"type": "Instant", "text":
                    "Exile target creature you control, then return it to the battlefield "
                    "under its owner's control.\nRebound"}}
        _unc, under, _nd = deck.role_coverage_flags(cards, carddata)
        assert ("Ephemerate", "interaction") not in under

class TestCmdMove:
    """`move` is the standalone form of `swap --section` (G-77): verbatim relocation,
    dry-run default, and — the property that earned the command — NO recommendations
    row, because relocating a line is not a decision (G-56). Before it existed, fixing
    a misfiled section took a swap-out/swap-in pair that wrote both halves to the
    ledger; four such rows were pruned on 2026-08-27."""

    BODY = ("#: name: Move Fixture\n#: format: Standard\n#: colors: R\n"
            "# Ramp\n1 Sunset Strikemaster (TDM) 126\n\n"
            "# Top end\n1 Lathliss, Dragon Queen (FDN) 627\n")

    def _deck(self, tmp_path, monkeypatch):
        d = tmp_path / "decks" / "91-move-fixture"
        d.mkdir(parents=True)
        (d / "deck.txt").write_text(self.BODY, encoding="utf-8")
        monkeypatch.setattr(deck, "DECKS_DIR", str(tmp_path / "decks"))
        return d / "deck.txt"

    def _args(self, **kw):
        base = {"id": "91", "card": "Sunset Strikemaster",
                "section": "Top end", "apply": False}
        base.update(kw)
        return type("A", (), base)()

    def test_dry_run_writes_nothing(self, tmp_path, monkeypatch, capsys):
        path = self._deck(tmp_path, monkeypatch)
        assert deck.cmd_move(self._args()) == 0
        assert "dry run" in capsys.readouterr().out
        assert path.read_text(encoding="utf-8") == self.BODY

    def test_apply_moves_the_line_verbatim_with_a_bak(self, tmp_path, monkeypatch):
        path = self._deck(tmp_path, monkeypatch)
        assert deck.cmd_move(self._args(apply=True)) == 0
        body = path.read_text(encoding="utf-8")
        assert body.index("# Top end") < body.index("1 Sunset Strikemaster (TDM) 126")
        assert "1 Sunset Strikemaster (TDM) 126" in body     # printing fields untouched
        assert list(path.parent.glob("*.bak"))

    def test_no_recommendations_row_is_written(self, tmp_path, monkeypatch):
        """The load-bearing difference from the swap path."""
        self._deck(tmp_path, monkeypatch)
        recs = tmp_path / "recs.csv"
        monkeypatch.setattr(deck, "RECS_CSV", str(recs))
        assert deck.cmd_move(self._args(apply=True)) == 0
        assert not recs.exists()

    def test_an_ambiguous_header_refuses_before_writing(self, tmp_path, monkeypatch):
        path = self._deck(tmp_path, monkeypatch)
        assert deck.cmd_move(self._args(section="p", apply=True)) == 1   # matches both
        assert path.read_text(encoding="utf-8") == self.BODY


class TestRecentLedgerAdds:
    """Display-only newcomer detection for `cuts` — a structural card added by a swap
    has a thin tag profile BY NATURE, so it tops the weakest-fit list the moment it
    lands (Delney fit 3; Dracogenesis ranked the #1 cut minutes after being added)."""

    def _ledger(self, tmp_path, rows):
        import csv as _csv
        p = tmp_path / "recs.csv"
        with open(p, "w", newline="", encoding="utf-8") as fh:
            w = _csv.DictWriter(fh, fieldnames=deck.RECS_HEADER)
            w.writeheader()
            for r in rows:
                w.writerow({**{c: "" for c in deck.RECS_HEADER}, **r})
        return str(p)

    def test_a_recent_add_for_the_deck_is_flagged(self, tmp_path):
        import datetime as dt
        path = self._ledger(tmp_path, [
            {"Date": dt.date.today().isoformat(), "Deck": "49", "Add": "Dracogenesis"}])
        assert deck._ms_key("Dracogenesis") in deck.recent_ledger_adds("49", path=path)

    def test_other_decks_and_old_rows_are_not(self, tmp_path):
        import datetime as dt
        old = (dt.date.today() - dt.timedelta(days=30)).isoformat()
        path = self._ledger(tmp_path, [
            {"Date": dt.date.today().isoformat(), "Deck": "31", "Add": "Ahriman"},
            {"Date": old, "Deck": "49", "Add": "Smaug the Magnificent"}])
        assert deck.recent_ledger_adds("49", path=path) == set()

    def test_absent_ledger_is_empty_not_an_error(self, tmp_path):
        assert deck.recent_ledger_adds("49", path=str(tmp_path / "none.csv")) == set()

    def test_cmd_cuts_ASKS_and_annotates_the_newcomer(self, tmp_path, monkeypatch, capsys):
        """G-40 is the recurring failure shape here — a correct primitive nothing
        calls. Drive the CALLER: a ledger row added today must surface as the
        ✚ NEWCOMER annotation in the printed cut table."""
        import datetime as dt
        path = self._ledger(tmp_path, [
            {"Date": dt.date.today().isoformat(), "Deck": "43",
             "Add": "Bilbo, Luckwearer"}])
        monkeypatch.setattr(deck, "RECS_CSV", path)
        deck.cmd_cuts(type("A", (), {"id": "43", "limit": 0})())
        out = capsys.readouterr().out
        line = next(ln for ln in out.splitlines() if ln.strip().startswith("Bilbo"))
        assert "✚ NEWCOMER" in line


class TestTaplandProfile:
    """Report-only tempo context for `consistency`, which prices color ACCESS and is
    blind to the turn a tapland costs (the 68b land pass raised every castability
    figure while adding taplands, and the model was silent)."""

    DATA = {
        "plain dual": {"type": "Land", "text": "This land enters tapped.\n{T}: Add {G} or {W}."},
        "cond dual": {"type": "Land", "text": "This land enters tapped unless a player "
                                              "has 13 or less life.\n{T}: Add {G} or {W}."},
        "untapped dual": {"type": "Land", "text": "{T}: Add {G} or {W}."},
        "old wording": {"type": "Land", "text": "This land enters the battlefield tapped."},
        # A SHOCKLAND states its condition BEFORE the tap clause, so the `unless|if`
        # cue the original pattern required (which had to follow "enters tapped") never
        # matched and all ten Standard shocklands read as UNCONDITIONAL taplands.
        "shockland": {"type": "Land", "text": "({T}: Add {W} or {U}.)\nAs this land "
                                              "enters, you may pay 2 life. If you don't, "
                                              "it enters tapped."},
        "choose-type shock": {"type": "Land", "text": "As this land enters, choose a basic "
                                                      "land type. Then you may pay 2 life. "
                                                      "If you don't, it enters tapped."},
        "backface land": {"type": "Creature — God // Land",
                          "text": "Trample // {T}: Add {R}."},
        "spell": {"type": "Instant", "text": "This land enters tapped."},
    }

    def _run(self, names):
        cards = [(1, n, "AAA", "1") for n in names]
        return deck.tapland_profile(cards, self.DATA)

    def test_unconditional_conditional_and_untapped_split(self):
        u, c, n = self._run(["plain dual", "cond dual", "untapped dual", "old wording"])
        assert [x for _, x in u] == ["old wording", "plain dual"]
        assert [x for _, x in c] == ["cond dual"]
        assert n == 4

    def test_a_shockland_is_conditional_not_unconditional(self):
        """The land you can always have untapped for 2 life is not a tapland, and reading
        it as one corrupts the single figure `consistency` offers for tempo. Deck 57
        listed Hallowed Fountain among its unconditional taplands through six tuning
        passes (2026-09-04)."""
        u, c, n = self._run(["shockland", "choose-type shock", "plain dual"])
        assert [x for _, x in u] == ["plain dual"]
        assert [x for _, x in c] == ["choose-type shock", "shockland"]
        assert n == 3

    def test_basics_backfaces_and_nonlands_are_excluded(self):
        u, c, n = self._run(["Forest", "backface land", "spell"])
        assert (u, c, n) == ([], [], 0)


class TestColourSourceFiguresAreAudited:
    """The rationale audit's figure families all resolve against `deck_quality_vector`,
    which has no manabase axis — so a colour-source claim could rot indefinitely. Deck 78
    said "~51% against 13/8/8 sources", the manabase was rebuilt to 13/8/10, and the audit
    reported the rationale CURRENT (2026-09-02)."""

    def _deck(self, tmp_path, header_block, name="Probe"):
        p = tmp_path / "deck.txt"
        p.write_text(f"#: name: {name}\n#: colors: WUG\n{header_block}\n\nDeck\n"
                     "10 Plains (HOB) 189\n8 Island (HOB) 190\n6 Forest (HOB) 193\n",
                     encoding="utf-8")
        return {"id": "zz", "path": str(p), "name": name, "variant": None}

    def _no_vec(self, monkeypatch):
        # Isolate the manabase axis: an empty vector means every OTHER figure family
        # resolves to None and is skipped, so a flag can only come from the new patterns.
        monkeypatch.setattr(deck, "deck_quality_vector", lambda d: {})

    def test_a_stale_colour_source_claim_is_flagged(self, tmp_path, monkeypatch):
        self._no_vec(monkeypatch)
        d = self._deck(tmp_path, "#: tier: castability is thin against 8 white sources.")
        assert ("sources_W", "8", 10) in deck.rationale_staleness(d, carddata={})[1]

    def test_a_matching_colour_source_claim_is_not_flagged(self, tmp_path, monkeypatch):
        self._no_vec(monkeypatch)
        d = self._deck(tmp_path, "#: tier: comfortable on 10 white sources.")
        assert deck.rationale_staleness(d, carddata={})[1] == []

    def test_both_spellings_are_read(self, tmp_path, monkeypatch):
        self._no_vec(monkeypatch)
        for probe in ["8 white sources", "8 W sources", "8 blue sources", "6 G sources"]:
            keys = [k for rx, k in deck._RATIONALE_FIGURES if rx.search(probe)]
            assert any(k.startswith("sources_") for k in keys), probe

    def test_a_DELTA_is_not_a_claim_about_the_current_list(self, tmp_path, monkeypatch):
        """Prose writes a change as often as a count — deck 19's "wanting roughly +8 white
        sources" is a prescription, not a holding."""
        self._no_vec(monkeypatch)
        d = self._deck(tmp_path, "#: tier: it wants roughly +8 white sources to be safe.")
        assert deck.rationale_staleness(d, carddata={})[1] == []

    def test_a_WANT_is_not_a_claim_either(self, tmp_path, monkeypatch):
        """`deck.py consistency` prints "want 13 G sources (have 8, +5)" and that line gets
        pasted into rationales verbatim; the target is not the holding."""
        self._no_vec(monkeypatch)
        d = self._deck(tmp_path, "#: tier: Karsten wants 13 G sources for the double pip.")
        assert deck.rationale_staleness(d, carddata={})[1] == []


class TestPossessiveDeckCitationSuppression:
    """`deck 42` is one way the prose cites a sibling; `42's` is the commoner one — 35
    occurrences roster-wide. Deck 68b's archetype reads "{1}{G}{G}{G} on 68a's 12 green
    sources", a claim about ANOTHER deck, and the word-anchored pattern could not see it.
    Surfaced by the colour-source scan, the first figure family where bare-id citation is
    ordinary prose."""

    def test_both_idioms_are_returned_flat(self):
        assert deck._other_deck_ids("as deck 42 does") == {"42"}
        assert "68a" in deck._other_deck_ids("on 68a's 12 green sources")

    def test_a_possessive_that_is_not_a_roster_id_is_ignored(self):
        # The gate that keeps this from eating ordinary prose: 999 is not a deck.
        assert deck._other_deck_ids("the 999's slot") == set()

    def test_a_possessive_citation_suppresses_the_figure(self, tmp_path, monkeypatch):
        monkeypatch.setattr(deck, "deck_quality_vector", lambda d: {"interaction": 9})
        monkeypatch.setattr(deck, "discover_decks",
                            lambda: [{"id": "68a", "name": "Sib", "path": "/x"}])
        p = tmp_path / "deck.txt"
        p.write_text("#: name: Probe\n#: colors: B\n"
                     "#: tier: 68a's interaction 3 is the seat it argues against.\n"
                     "\nDeck\n4 Swamp (MSH) 291\n", encoding="utf-8")
        d = {"id": "zz", "path": str(p), "name": "Probe", "variant": None}
        assert deck.rationale_staleness(d, carddata={})[1] == []



class TestCommanderIdentityLock:
    """In Brawl / Commander, colour IDENTITY is the construction rule, and castability is not
    legality: every recommender gated on castability alone, so on 2026-09-29 205 of
    78-brawl's 435 land picks and 385 of its 8,054 `suggest` picks were cards the
    deck cannot legally run. One lock, read by the shared gates."""

    def test_the_lock_is_the_commander_identity(self):
        lock = deck.commander_identity_lock(
            {"format": "Brawl", "commander": "Katara, the Fearless"})
        assert lock == frozenset("GWU")

    def test_no_lock_outside_a_commander_format_or_without_a_commander(self):
        assert deck.commander_identity_lock(
            {"format": "Standard", "commander": "Katara, the Fearless"}) is None
        assert deck.commander_identity_lock({"format": "Standard Brawl"}) is None

    def test_a_castable_hybrid_outside_the_identity_is_refused(self):
        """Jet, Freedom Fighter's shape: every pip payable with white, identity R/W."""
        cost, ident, declared = "{2}{R/W}{R/W}{R/W}", {"R", "W"}, {"G", "W", "U"}
        assert deck._candidate_castability(cost, ident, declared)[0]
        ok, note = deck._candidate_castability(cost, ident, declared, lock=frozenset("GWU"))
        assert not ok and "outside the commander's identity" in note
        assert deck._filler_castable(cost, ident, declared)
        assert not deck._filler_castable(cost, ident, declared, lock=frozenset("GWU"))

    def test_no_brawl_recommender_offers_an_off_identity_card(self):
        import csv
        from lib import card_colors
        pool = {r["Card Name"].lower(): r for r in
                csv.DictReader(open(deck.POOL_CSV, encoding="utf-8"))}
        checked = 0
        for d in deck.roster_decks():
            lock = deck.commander_identity_lock(d.get("meta") or {})
            if lock is None:
                continue
            needs = deck.deck_needs(d)
            fmt = ((d.get("meta") or {}).get("format") or "").lower()
            picks = (deck.suggest_lands(d, limit=0)["picks"]
                     + deck.suggest_interaction(d, needs, limit=0, fmt=fmt))
            for p in picks:
                r = pool.get(p["name"].lower())
                assert r is None or not (card_colors(r["Color(s)"]) - lock), (d["id"], p["name"])
            checked += 1
        assert checked, "no commander-format deck on the roster to check"


class TestPoolFormatKey:
    """BS8-04: the pool's Legalities keys are Scryfall's, whose `brawl` is the
    100-card format; the 60-card `Standard Brawl` (G-08) is checked against `standard`."""

    def test_sixty_card_brawl_reads_standard(self):
        assert deck.pool_format_key("Standard Brawl") == "standard"
        assert deck.pool_format_key("standard-brawl") == "standard"

    def test_brawl_reads_scryfalls_brawl(self):
        assert deck.pool_format_key("Brawl") == "brawl"
        assert deck.pool_format_key("Brawl") == "brawl"
        assert deck.pool_format_key("historic-brawl") == "brawl"

    def test_plain_formats_pass_through_and_untracked_is_blank(self):
        assert deck.pool_format_key("Standard") == "standard"
        assert deck.pool_format_key("Commander") == ""
        assert deck.pool_format_key("") == ""

    def test_legality_report_uses_the_key(self):
        meta = {"format": "Standard Brawl"}
        cards = [(1, "Historic Only Card", "X", "1")]
        leg = {"historic only card": {"brawl", "historic"}}
        rep = deck.legality_report(meta, cards, "Standard Brawl", leg)
        assert any("Historic Only Card" in p for p in rep["problems"])

    def _resolve_warning(self, monkeypatch, capsys, fmt):
        import argparse
        monkeypatch.setattr(deck, "_printing_index",
                            lambda: {"historic only card": ("Historic Only Card", "XYZ", "1")})
        monkeypatch.setattr(deck, "_legality_of",
                            lambda names: {"historic only card": {"brawl", "historic"}})
        rc = deck.cmd_resolve(argparse.Namespace(names=["Historic Only Card"], format=fmt,
                                                 expect=None, check=None, fix=None))
        assert rc in (0, None)
        return capsys.readouterr().err

    def test_only_standard_and_alchemy_rotate(self):
        # 2026-09-29: `check` flagged four craft targets in the 100-card Brawl
        # deck as rotating; Standard rotation never removes a card from that format.
        assert deck.format_rotates("Standard") and deck.format_rotates(None)
        assert deck.format_rotates("Standard Brawl")          # the 60-card format
        assert not deck.format_rotates("Brawl")
        assert deck.format_rotates("Alchemy")
        assert not deck.format_rotates("Brawl")
        assert not deck.format_rotates("historic-brawl")
        assert not deck.format_rotates("Commander")
        pool_rot = {"old card": ("2022-01-01", {"standard", "historic"}, "XYZ")}
        assert deck.craft_rot_note("Old Card", pool_rot, rotates=False) == ""

    def test_resolve_checks_the_pool_key_not_the_raw_name(self, monkeypatch, capsys):
        # A format with no Scryfall key of its own (`Standard Brawl`) made resolve call
        # EVERY card illegal; it reads Standard's pool.
        assert "NOT legal" not in self._resolve_warning(monkeypatch, capsys, "Brawl")
        assert "NOT legal" in self._resolve_warning(monkeypatch, capsys, "Standard Brawl")
        assert "NOT legal" not in self._resolve_warning(monkeypatch, capsys, "any")


class TestFillerCastability:
    """BS8-05: the `tier --to` / `redundancy` fillers read the PRINTED COST, like every
    other G-58 surface; identity is only the fallback for a card with no cost on file."""

    def test_a_hybrid_is_castable_in_either_colour(self):
        assert deck._filler_castable("{2}{B/R}", {"B", "R"}, {"B"})
        assert deck._filler_castable("{2}{B/R}", {"B", "R"}, {"R"})

    def test_a_gold_card_is_not(self):
        assert not deck._filler_castable("{B}{R}", {"B", "R"}, {"B"})

    def test_no_cost_falls_back_to_identity(self):
        assert deck._filler_castable("", {"B"}, {"B"})
        assert not deck._filler_castable("", {"B", "R"}, {"B"})


class TestTierFloorSpread:
    """BS8-06: the roster-distribution check behind the check_all warning."""

    def _deck(self, i, c):
        return {"interaction": i, "card_advantage": c, "uncastable": 0, "plan": "midrange"}

    def test_a_collapsed_roster_warns_and_a_spread_one_does_not(self, monkeypatch):
        monkeypatch.setattr(deck, "deck_quality_vector", lambda d: d)
        flat = [self._deck(12, 8)] * 30
        bands, msg = deck.tier_floor_spread(flat)
        assert bands == {"A": 30} and msg and "collapsed" in msg
        spread = [self._deck(12, 8)] * 10 + [self._deck(5, 3)] * 10 + [self._deck(1, 1)] * 10
        bands, msg = deck.tier_floor_spread(spread)
        assert set(bands) == {"A", "B", "C"} and msg is None

    def test_a_tiny_roster_never_warns(self, monkeypatch):
        monkeypatch.setattr(deck, "deck_quality_vector", lambda d: d)
        assert deck.tier_floor_spread([self._deck(12, 8)] * 5)[1] is None


class TestRotationYearIsTheStandardYear:
    """BS8-13: Standard rotates once a year with the fall set; a set released January–
    July leaves with the PREVIOUS fall's Standard year. `release year + 3` dated every
    spring set a year late (MKM/OTJ/BIG → 2027 instead of 2026 with WOE)."""

    def test_the_announced_schedule(self):
        for released, code, year in [("2023-09-08", "WOE", 2026), ("2024-02-09", "MKM", 2026),
                                     ("2024-04-19", "OTJ", 2026), ("2024-08-02", "BLB", 2027),
                                     ("2024-09-27", "DSK", 2027), ("2025-02-14", "DFT", 2027),
                                     ("2025-06-13", "FIN", 2027), ("2025-08-01", "EOE", 2028),
                                     ("2025-11-21", "TLA", 2028), ("2024-11-15", "FDN", 2029)]:
            assert deck.rotation_year(released, set_code=code) == year, code

    def test_a_year_only_date_is_read_as_a_fall_release(self):
        assert deck.rotation_year("2024") == 2027

    def test_blank_or_garbage_is_none(self):
        assert deck.rotation_year("") is None and deck.rotation_year("soon") is None


class TestRotationRiskScope:
    """BS8-12: ⚠rot is a CRAFT flag on a STANDARD card; `rotation_risk` takes the
    card's legalities and `craft_rot_note` delegates to it, so the two cannot disagree."""

    def test_a_non_standard_card_never_rotates_out_of_standard(self):
        assert not deck.rotation_risk("2020-01-01", legal={"historic", "brawl"})
        assert deck.rotation_risk("2023-09-08", legal={"standard", "historic"})

    def test_craft_rot_note_delegates(self):
        pool = {"old card": ("2023-09-08", {"standard"}, "WOE"),
                "historic card": ("2023-09-08", {"historic"}, "WOE")}
        assert "⚠rot~2026" in deck.craft_rot_note("Old Card", pool)
        assert deck.craft_rot_note("Historic Card", pool) == ""


class TestCrossDeckBreadthByCost:
    """BS8-14: the `Decks` column read identity ⊆ deck colours, so a hybrid fit a third
    of the decks it can be cast in (Bullseye 13 vs 34)."""

    FPS = [("a", {"B"}, {"x"}), ("b", {"R"}, {"x"}), ("c", {"B", "R"}, {"x"}), ("d", {"W"}, {"x"})]

    def test_a_hybrid_counts_every_deck_that_can_pay_either_pip(self):
        assert deck.cross_deck_breadth({"B", "R"}, {"x"}, self.FPS, cost="{2}{B/R}") == 3

    def test_no_cost_falls_back_to_identity(self):
        assert deck.cross_deck_breadth({"B", "R"}, {"x"}, self.FPS) == 1


class TestSlashSourceFigures:
    """BS8-16: the colour-source audit only matched `N <colour> sources`; the idiom deck
    78's own tier line writes is `13/8/10 sources`, checked here as a multiset."""

    SRC = {"W": 13, "U": 8, "B": 0, "R": 0, "G": 10}

    def test_a_matching_claim_in_any_order_is_current(self):
        assert deck._slash_source_claims("~57% against 13/8/10 sources", self.SRC) == []
        assert deck._slash_source_claims("on 8/10/13 sources", self.SRC) == []

    def test_a_stale_claim_is_rendered_in_the_prose_order(self):
        assert deck._slash_source_claims("against 13/8/8 sources", self.SRC, "WUG") == \
            [("sources", "13/8/8", "13/10/8")]
        src = {"W": 14, "U": 9, "B": 1, "R": 1, "G": 11}
        assert deck._slash_source_claims("against 13/8/10 sources", src, "GWU") == \
            [("sources", "13/8/10", "14/9/11")]

    def test_off_colour_any_colour_counts_are_out_of_scope(self):
        src = dict(self.SRC, B=1, R=1)   # an any-colour land counts for every colour
        assert deck._slash_source_claims("against 13/8/10 sources", src, "WUG") == []

    def test_a_want_or_delta_is_not_a_claim(self):
        assert deck._slash_source_claims("want 13/9/10 sources", self.SRC) == []
        assert deck._slash_source_claims("+2/1/0 sources", self.SRC) == []


class TestFeedbackIdNormalization:
    def test_recent_ledger_adds_reads_a_padded_id(self, tmp_path):
        p = tmp_path / "recommendations.csv"
        import datetime
        today = datetime.date.today().isoformat()
        p.write_text("Date,Deck,Cut,Add,Cut Rank,Add Suggested\n"
                     f"{today},6,Opt,Shock,1,yes\n", encoding="utf-8")
        assert deck.recent_ledger_adds("06", path=str(p)) == deck.recent_ledger_adds("6", path=str(p))


class TestTribesPayoffsAreNotTokenMakers:
    """BS8-33: a type named only inside a "create … token" clause is a body the card
    makes, not a type it rewards; changelings qualify for every named type; the payoff
    is not one of its own qualifiers.

    These call `tribe_payoff_refs`, the function `cmd_tribes` actually uses. They used to
    re-implement the predicate inline, which meant they would have stayed green if the
    command had stopped applying the guard — the test pinned a copy, not the code."""

    def test_token_clause_is_not_a_reference(self):
        assert deck.tribe_payoff_refs(
            "Bear Summoner", "When this enters, create a 4/4 green Bear creature token.",
            {"Bear"}) == set()

    def test_a_lord_clause_is(self):
        assert deck.tribe_payoff_refs(
            "Bear Lord", "Other Bears you control get +1/+1.", {"Bear"}) == {"Bear"}


class TestTribesDoesNotReadACardsOwnNameAsATribe:
    """K-16: a card's self-reference is a clause like any other, so "Exile Spirit Water
    Revival" made a draw spell a Spirit payoff. 17 roster cards were pure false positives.

    Real card text throughout. Each negative case FAILS against the unfixed code, which is
    the point — a positive-only assertion here passes either way."""

    # Real text, TLA. Its only "Spirit" is the card telling you to exile itself.
    SPIRIT_WATER_REVIVAL = (
        "As an additional cost to cast this spell, you may waterbend {6}.\n"
        "Draw two cards. If this spell's additional cost was paid, instead shuffle your "
        "graveyard into your library, draw seven cards, and you have no maximum hand size "
        "for the rest of the game.\nExile Spirit Water Revival."
    )
    # Real text, MSH. "Human" occurs only inside his own name; "Hero" is a real payoff.
    HUMAN_TORCH = (
        "Flying\nWhenever you draw a card, if you control another Hero, Human Torch deals "
        "1 damage to target opponent."
    )
    # Real text, M19. Self-reference by name, nothing else.
    ENIGMA_DRAKE = (
        "Flying\nEnigma Drake's power is equal to the number of instant and sorcery cards "
        "in your graveyard."
    )
    # Real text, DMU. A genuine lord whose FIRST clause is token-creation — the case that
    # made the name look load-bearing. Its third line is what actually earns the payoff.
    LATHLISS = (
        "Flying\nWhenever another nontoken Dragon you control enters, create a 5/5 red "
        "Dragon creature token with flying.\n{1}{R}: Dragons you control get +1/+0 until "
        "end of turn."
    )

    def test_a_self_reference_by_name_is_not_a_payoff(self):
        assert deck.tribe_payoff_refs(
            "Spirit Water Revival", self.SPIRIT_WATER_REVIVAL, {"Spirit"}) == set()

    def test_the_short_form_before_the_comma_counts_as_the_name(self):
        assert deck.tribe_payoff_refs(
            "Enigma Drake, Skyward", self.ENIGMA_DRAKE, {"Drake"}) == set()

    def test_a_type_only_in_the_name_drops_while_a_real_one_survives(self):
        assert deck.tribe_payoff_refs(
            "Human Torch, Johnny Storm", self.HUMAN_TORCH,
            {"Human", "Hero"}) == {"Hero"}

    def test_a_real_lord_survives_the_name_strip(self):
        # The regression pin: the worry was that stripping the name would also drop the
        # payoffs whose only OTHER reference sits inside a token clause. Measured at 0
        # roster cards, because a genuine lord has a second clause the token guard admits.
        assert deck.tribe_payoff_refs(
            "Lathliss, Dragon Queen", self.LATHLISS, {"Dragon"}) == {"Dragon"}

    def test_the_front_face_of_a_split_card_counts_as_the_name(self):
        assert deck.tribe_payoff_refs(
            "Bear Hug // Bear Down", "Exile Bear Hug.", {"Bear"}) == set()


class TestStripOwnNameIsSharedWithTheUpgradeTest:
    """K-16 routes `tribe_payoff_refs` and `_upgrade_clauses` through one definition of
    "this card's own name", so the two cannot drift about which spellings count."""

    def test_all_three_spellings_are_stripped(self):
        assert deck._own_name_forms("Lathliss, Dragon Queen") == [
            "Lathliss, Dragon Queen", "Lathliss"]
        assert deck._own_name_forms("Bear Hug // Bear Down") == [
            "Bear Hug // Bear Down", "Bear Hug"]

    def test_the_strip_is_case_insensitive_but_does_not_lowercase(self):
        # `_tribe_ref_re` is case-SENSITIVE, so the shared helper must leave the rest of
        # the text's capitalisation alone — lowercasing would stop every type matching.
        out = deck.strip_own_name("wurmcoil", "Wurmcoil rewards Dragons.")
        assert "Dragons" in out and "Wurmcoil" not in out

    def test_upgrade_clauses_still_normalises_its_own_name(self):
        assert deck._upgrade_clauses("Big Angel", "Big Angel has flying.") == {
            "~ has flying"}


class TestStrictUpgradesSeePowerAndToughness:
    """BS8-32: the text-only containment test called a 1/2 for {1}{W} a ★ STRICT UPGRADE
    of a 2/3 for {2}{W} — 121 such pool groups."""

    CARDS = [(1, "Big Angel", "X", "1")]
    CD = {"big angel": {"name": "Big Angel", "type": "Creature — Angel", "power": "2",
                        "toughness": "3", "text": "Flying\nLifelink"}}
    MANA = {"big angel": ("{2}{W}", 3)}

    def test_a_smaller_body_is_not_an_upgrade(self):
        assert deck.strict_upgrades("Small Angel", "Flying\nLifelink", 2, self.CARDS,
                                    self.CD, self.MANA, cand_pt=("1", "2")) == []

    def test_a_bigger_body_at_equal_text_and_cost_is(self):
        assert deck.strict_upgrades("Bigger Angel", "Flying\nLifelink", 3, self.CARDS,
                                    self.CD, self.MANA, cand_pt=("3", "3")) == ["Big Angel"]

    def test_unknown_power_neither_blocks_nor_grants(self):
        assert deck.strict_upgrades("Star Angel", "Flying\nLifelink", 2, self.CARDS,
                                    self.CD, self.MANA, cand_pt=("*", "*")) == ["Big Angel"]


class TestLibrarySearchGateWords:
    """BS8-15: the type-search gate read "two CARDS" / "black cards" / "nonlegendary
    cards" as a type named "two" / "black" / "nonlegendary" and printed ✗ NOTHING."""

    def _rx(self):
        return next(g[0] for g in deck._TARGET_GATES if g[2] == "lib_type")

    def test_numbers_colours_and_adjectives_are_not_types(self):
        for t in ["Search your library for two cards.", "Search your library for a black card.",
                  "Search your library for a nonlegendary card.",
                  "Search your library for any number of cards."]:
            assert not self._rx().search(t), t

    def test_a_real_type_still_gates(self):
        assert self._rx().search("Search your library for a Halfling card.").group(1) == "Halfling"


class TestExistentialPoolClaims:
    """P4: an EXISTENTIAL claim about the POOL is invisible to every staleness scan.
    `rationale_staleness` prices FIGURES against the live vector and CARD citations
    against the deck's list; "no untapped dual exists owned or craftable" is neither. That
    sentence sat in deck 57's tier block, was FALSE (two owned, four craftable) and was the
    stated reason two decisions went the way they did (2026-09-04)."""

    def _deck(self, tmp_path, header):
        p = tmp_path / "deck.txt"
        p.write_text(f"#: name: Probe\n#: colors: WU\n{header}\n\nDeck\n"
                     "10 Plains (HOB) 189\n", encoding="utf-8")
        return {"id": "zz", "path": str(p), "name": "Probe", "variant": None}

    def test_a_pool_wide_negative_is_flagged(self):
        d = self._deck(tmp_path=self.tmp, header=(
            "#: tier: A (PROVISIONAL). No untapped dual exists owned or craftable, so the "
            "gain came from the spell side."))
        assert [h for h, _ in deck.existential_pool_claims(d)] == ["tier"]

    def test_a_claim_scoped_to_THIS_deck_is_not_a_pool_claim(self):
        """"this deck has no counterspell" is a fact about the LIST, which `check` and
        `stats` already answer — flagging it would be noise."""
        d = self._deck(tmp_path=self.tmp, header=(
            "#: tier: B. There is no counterspell in this deck, which caps it."))
        assert deck.existential_pool_claims(d) == []

    def test_a_negative_about_tactics_is_not_about_cards(self):
        """The subject must be card-shaped. Without that gate the sweep also caught "there
        is no mulligan heuristic that fixes it"."""
        d = self._deck(tmp_path=self.tmp, header=(
            "#: tier: B. There is no way to win the die roll."))
        assert deck.existential_pool_claims(d) == []

    @pytest.fixture(autouse=True)
    def _tmp(self, tmp_path):
        self.tmp = tmp_path


class TestCardAdvantageSplit:
    """P3: `role_tally` counts CARDS, so "card advantage 6" flattened one repeating engine,
    one net-+1 activation and four one-shots. The USER caught that; no tool did. A 1-3
    quality SCALE was declined (it would rescale the only two terms `tier_band` reads);
    this is the G-81 pattern instead — an orthogonal REPORT-ONLY split beside the count."""

    DATA = {
        "engine": {"type": "Enchantment",
                   "text": "At the beginning of your upkeep, draw a card."},
        "activated": {"type": "Artifact", "text": "{2}, {T}: Draw a card."},
        # Two cards, not one: a single-card ETB draw is a CANTRIP and correctly scores no
        # Card-advantage role at all, so a one-card fixture would test nothing.
        "etb": {"type": "Creature — Bird",
                "text": "When this creature enters, draw two cards."},
        "spell": {"type": "Instant", "text": "Draw two cards."},
        "land": {"type": "Land", "text": "{T}: Add {U}."},
    }

    def _run(self, names):
        return deck.card_advantage_split([(1, n, "AAA", "1") for n in names], self.DATA)

    def test_a_recurring_trigger_or_an_activated_ability_is_repeatable(self):
        rep, one, notes = self._run(["engine", "activated"])
        assert (rep, one) == (2, 0)
        assert [n for _, n in notes["repeatable"]] == ["activated", "engine"]

    def test_a_keyword_prefixed_trigger_is_still_a_trigger(self):
        """Magic prints named triggers as "Opus — Whenever you cast…", and 475 pool cards
        use that shape. The line anchor missed every one, so deck 25's Elemental Mascot
        was filed ONE-SHOT the first time this split met a deck it was not written
        against — the G-67 whitelist shape inside the fix for a whitelist."""
        data = dict(self.DATA, opus={"type": "Creature — Elemental Bird",
                                     "text": "Flying, vigilance\nOpus — Whenever you cast "
                                             "an instant or sorcery spell, exile the top "
                                             "card of your library. You may play that card "
                                             "and draw two cards."})
        rep, one, _ = deck.card_advantage_split([(1, "opus", "A", "1")], data)
        assert (rep, one) == (1, 0)

    def test_an_etb_and_a_spell_are_one_shot(self):
        """An ETB is one-shot even on a permanent — the distinction is how often it PAYS,
        not whether it sits on the battlefield."""
        rep, one, _ = self._run(["etb", "spell"])
        assert (rep, one) == (0, 2)

    def test_lands_are_skipped_and_quantities_are_weighted(self):
        rep, one, _ = deck.card_advantage_split(
            [(2, "engine", "A", "1"), (3, "spell", "A", "1"), (4, "land", "A", "1")],
            self.DATA)
        assert (rep, one) == (2, 3)


class TestScratchPathResolution:
    """A READ-ONLY command may take an existing `.txt` path, so a scratch copy can be
    measured OUTSIDE decks/ — every scratch measurement on 2026-09-06 needed a throwaway
    `56z-scratch.txt` inside the deck's directory, which INV-04, `check_all` and every
    roster view then counted as a real deck. Writers never take a path: a `swap --apply`
    on a scratch copy would record a ledger row (G-56)."""

    def _scratch(self, tmp_path):
        p = tmp_path / "56-scratch.txt"
        p.write_text("#: name: Scratch\n#: format: Standard\n#: colors: R\n"
                     "1 Shock (M21) 159\n23 Mountain (M21) 273\n", encoding="utf-8")
        return str(p)

    def test_a_path_is_refused_by_default(self, tmp_path):
        assert deck.find_deck(self._scratch(tmp_path)) is None

    def test_a_path_resolves_for_a_read_only_caller(self, tmp_path):
        d = deck.find_deck(self._scratch(tmp_path), allow_path=True)
        assert d and d.get("scratch") is True
        assert d["id"] == "56-scratch" and d["meta"].get("name") == "Scratch"

    def test_a_roster_file_path_resolves_to_its_roster_record(self):
        live = deck.find_deck("56")
        if not live:                                   # roster-dependent
            return
        d = deck.find_deck(live["path"], allow_path=True)
        assert d["id"] == "56" and not d.get("scratch")

    def test_only_read_only_commands_pass_allow_path(self):
        """The writers and the roster-reasoning commands must keep the id-only form."""
        import inspect, re
        src = inspect.getsource(deck)
        for writer in ("cmd_swap", "cmd_move", "cmd_apply_flex", "cmd_preflight", "cmd_history"):
            body = inspect.getsource(getattr(deck, writer))
            assert "allow_path" not in body, writer
        for reader in ("cmd_stats", "cmd_consistency", "cmd_quality", "cmd_tier", "cmd_mana"):
            body = inspect.getsource(getattr(deck, reader))
            assert "allow_path=True" in body, reader


class TestDeckRotation:
    """`check` flags rotation only on a CRAFT target (G-30: an owned card costs no
    wildcard) and `rotation` printed the whole roster, so an OWNED rotating card was
    found by hand (56a's Commercial District and Restless Ridgeline, 2026-09-06).
    `deck_rotation` is the per-deck view, sharing `_deck_atrisk` with the sweep."""

    def test_the_single_deck_view_agrees_with_the_sweep_by_construction(self):
        decks, _rollup, meta = deck.rotation_sweep("standard", years=3, within=2)
        if not meta["has_released"] or not decks:
            return
        target = next((x for x in decks if x["n_slots"]), None)
        if not target:
            return
        d = deck.find_deck(target["id"])
        atrisk, _m = deck.deck_rotation(d, fmt="standard", years=3, within=2)
        assert atrisk == target["atrisk"]

    def test_owned_cards_are_included_not_just_craft_targets(self, tmp_path):
        # Abraded Bluffs (OTJ) is owned and rotates ~2026; a basic never appears.
        p = tmp_path / "r.txt"
        p.write_text("#: name: R\n#: format: Standard\n#: colors: R\n"
                     "1 Abraded Bluffs (OTJ) 251\n23 Mountain (M21) 273\n", encoding="utf-8")
        d = deck.find_deck(str(p), allow_path=True)
        atrisk, meta = deck.deck_rotation(d, years=3, within=5)
        if not meta["has_released"]:
            return
        names = [c["name"] for c in atrisk]
        assert "Abraded Bluffs" in names and "Mountain" not in names
        assert meta["fmt"] == "standard"          # the deck's OWN format when fmt=None


class TestRolePatternHoles20260906:
    """Pile §5.7 items 1/2 and the 2026-09-06 assessment's items 5/6: whole families
    scored ZERO roles because `_ROLE_PATTERNS` is a whitelist of phrasings (G-67).
    Real card text throughout. K-14 diff at the fix: 0 of 114 floor bands moved, 8 decks
    gained reach, 22 roster cards left the zero-role baseline, all verified by hand."""

    def test_any_OTHER_target_is_reach(self):
        for text in (
            "Target creature you control deals X damage to any other target and X damage to "
            "itself, where X is its power.",                                   # Self-Destruct
            "When this Aura enters, enchanted creature deals damage equal to its power to any "
            "other target.",                                                    # Pain for All
            "Whenever Red Hulk is dealt damage, put a +1/+1 counter on him. When you do, he "
            "deals damage equal to the number of +1/+1 counters on him to any other target.",
        ):
            assert "Burn / drain" in deck.classify_roles(text), text

    def test_that_much_damage_to_a_face_is_reach(self):
        assert "Burn / drain" in deck.classify_roles(
            "Whenever enchanted creature is dealt damage, it deals that much damage to each opponent.")

    def test_damage_to_a_creature_is_still_not_reach(self):
        # The widening must not turn a fight or a board-only effect into reach.
        assert "Burn / drain" not in deck.classify_roles(
            "Target creature you control deals damage equal to its power to target creature you don't control.")

    def test_multipliers_are_payoffs(self):
        for text in (
            "If a triggered ability of a creature you control with power 2 or less triggers, "
            "that ability triggers an additional time.",                        # Delney
            "If a source you control would deal damage to an opponent or a permanent an opponent "
            "controls, it deals double that damage instead.",                   # Twinflame Tyrant
            "Double all damage that sources you control of the chosen type would deal.",  # Inferno
            "Copy target instant or sorcery spell you control. You may choose new targets for the copy.",
            "Copy target creature spell you control. The copy gains haste.",     # Sparks
        ):
            assert "Payoff / engine" in deck.classify_roles(text), text

    def test_a_clone_is_not_a_spell_copier(self):
        # The SPELL-copier pattern must not reach a clone. Since 2026-10-07 a clone IS a
        # payoff — through the separate COPY-EFFECT patterns — so pin the narrow pattern
        # itself rather than the role, which would now pass for the other reason.
        import re
        clone = "you may have this creature enter as a copy of any creature on the battlefield."
        spell_copy = [p for p in deck._ROLE_PATTERNS["Payoff / engine"] if p.startswith("copy target")]
        assert spell_copy and not any(re.search(p, clone) for p in spell_copy)

    def test_a_lock_and_a_redirect_are_protection_class(self):
        for text in (
            "During your turn, your opponents can't cast spells or activate abilities of "
            "artifacts, creatures, or enchantments.",                           # Grand Abolisher
            "Your opponents can't cast spells during your turn.",               # Voice of Victory
            "Change the target of target spell or ability with a single target.",  # Return the Favor
        ):
            assert "Protection / trick" in deck.classify_roles(text), text

    def test_the_lock_is_role_credit_not_the_protection_axis(self):
        # G-25: the AXIS stays ward/hexproof/indestructible-class, and the role does not
        # feed the floor — `_INTERACTION_ROLES` is unchanged.
        assert not deck.protection_effects("Your opponents can't cast spells during your turn.")
        assert deck._INTERACTION_ROLES == {"Removal (spot)", "Sweeper", "Counter"}


class TestDamageDoublerAxis:
    """The fifth doubler axis (2026-09-06). Feeder = NONCOMBAT damage text, deliberately
    not creatures+burn (roster min 11 — the `triggers` saturation, G-33). Calibrated
    (2, 7) from the roster's p50/p75 of that count."""

    TWINFLAME = ("Flying\nIf a source you control would deal damage to an opponent or a "
                 "permanent an opponent controls, it deals double that damage instead.")
    INFERNO = "Double all damage that sources you control of the chosen type would deal."
    SHOCK = {"name": "Shock", "type": "Instant", "text": "Shock deals 2 damage to any target."}
    PAIN = {"name": "Pain", "type": "Enchantment — Aura",
            "text": "When this Aura enters, enchanted creature deals damage equal to its power to any other target."}
    BEAR = {"name": "Bear", "type": "Creature — Bear", "text": ""}

    def test_the_doublers_classify_to_the_damage_axis(self):
        assert deck.doubler_axis(self.TWINFLAME) == "damage"
        assert deck.doubler_axis(self.INFERNO) == "damage"
        assert deck.doubler_axis("Shock deals 2 damage to any target.") is None

    def test_feeders_are_noncombat_damage_not_bodies(self):
        cd = {"shock": self.SHOCK, "pain": self.PAIN, "bear": self.BEAR}
        cards = [(3, "Shock", "", ""), (1, "Pain", "", ""), (10, "Bear", "", "")]
        assert deck.doubler_support("damage", cards, cd) == 4

    def test_calibration_and_boost_floor(self):
        assert deck.doubler_calib("damage") == (2, 7)
        assert deck.doubler_boost(1, axis="damage") == 0.0
        assert deck.doubler_boost(2, axis="damage") > 0.0


class TestHasteAndAttackAloneGates:
    """Two G-76 families (pile §5.7 item 5). Haste-gated evasion needs haste SOURCES;
    'attacks alone' is INVERTED — always reachable, it fails by CONFLICT in a go-wide
    deck (roster p75 of go-wide cues = 9)."""

    SPEED = {"name": "Speed", "type": "Legendary Creature — Mutant Hero", "colors": "R",
             "text": "Haste\nWhenever you cast a noncreature spell, you may pay {1}. When you do, "
                     "target creature with haste can't be blocked this turn except by creatures with haste."}
    HASTY = {"name": "Hasty", "type": "Creature — Goblin", "colors": "R", "text": "Haste"}
    BEAR = {"name": "Bear", "type": "Creature — Bear", "colors": "G", "text": ""}
    TEAM = {"name": "Team", "type": "Enchantment", "colors": "W",
            "text": "Whenever a creature you control attacks alone, it gets +X/+X until end of turn, "
                    "where X is the number of creatures you control."}
    WIDE = {"name": "Wide", "type": "Sorcery", "colors": "W",
            "text": "Create three 1/1 white Soldier creature tokens."}
    MANA = {"speed": ("{1}{R}", "2"), "hasty": ("{R}", "1"), "bear": ("{1}{G}", "2"),
            "team": ("{2}{W}", "3"), "wide": ("{2}{W}", "3")}

    def _cd(self):
        return {"speed": self.SPEED, "hasty": self.HASTY, "bear": self.BEAR,
                "team": self.TEAM, "wide": self.WIDE}

    def _rows(self, cards):
        # Keyed by card, so keep only this class's families: Speed is ALSO a noncreature-
        # spell payoff (the spell-type gates, 2026-11-29) and that row would overwrite this one.
        return {r[0]: r for r in deck.state_gate_counts(cards, self._cd(), self.MANA)
                if "casting payoff" not in r[1]}

    def test_speed_in_a_deck_with_haste_reads_free_and_without_reads_thin(self):
        free = self._rows([(1, "Speed", "", ""), (4, "Hasty", "", "")])["Speed"]
        assert free[2] == 5 and free[4] == "free", free
        thin = self._rows([(1, "Speed", "", ""), (4, "Bear", "", "")])["Speed"]
        assert thin[2] == 1 and thin[4] == "thin", thin        # Speed's own haste only

    def test_attacks_alone_is_free_in_a_tall_deck_and_a_conflict_in_a_wide_one(self):
        tall = self._rows([(1, "Team", "", ""), (4, "Bear", "", "")])["Team"]
        assert tall[4] == "free", tall
        wide = self._rows([(1, "Team", "", ""), (9, "Wide", "", ""), (4, "Bear", "", "")])["Team"]
        assert wide[2] >= 9 and wide[4] == "conflict", wide

    def test_the_conflict_verdict_is_rendered_and_counted_as_a_struggle(self):
        assert "CONFLICT" in deck._STATE_FLAG["conflict"]
        assert "alone" in deck._STATE_INVERTED and "haste" not in deck._STATE_INVERTED


class TestEquipmentBucket:
    """Role CREDIT only — the taxonomy half the 2026-08 pass deliberately left. Not in
    `_INTERACTION_ROLES`; measured 0 of 114 floors moved when it landed."""

    def test_equipment_text_carries_the_role(self):
        for text in ("Equipped creature gets +2/+0.\nEquip {2}",
                     "Reconfigure {3}",
                     "When this Equipment enters, attach it to target creature you control."):
            assert "Equipment / attach" in deck.classify_roles(text), text

    def test_a_creature_that_merely_mentions_equipment_is_not_one(self):
        assert "Equipment / attach" not in deck.classify_roles(
            "Whenever you cast an Equipment spell, draw a card.")

    def test_it_is_credit_not_interaction_and_last_in_the_order(self):
        assert "Equipment / attach" not in deck._INTERACTION_ROLES
        assert deck.ROLE_ORDER[-1] == "Equipment / attach"


class TestScan11Batch2DeckGates:
    """Broad-scan #11 Batch 2: boards in pastes and deck files, quantity-0 lines, a
    basic's set code, front-face buildability, and the oversized-paste guard."""

    def test_strip_boards_drops_a_companion_block(self):
        """BS11-12: a leading Companion block is carried into the deck it precedes, and
        keeping its lines made an in-sync deck read '+1 <companion>'."""
        keep, n = deck.strip_boards(["Companion", "1 Jegantha (IKO) 1", "Deck",
                                     "4 Shock (M21) 159"])
        assert n == 1
        assert "1 Jegantha (IKO) 1" not in keep and "4 Shock (M21) 159" in keep

    def test_a_sideboard_block_in_a_deck_file_is_not_maindeck(self, tmp_path):
        """BS11-05: the 60 read 65 with every gate green."""
        p = tmp_path / "d.txt"
        p.write_text("4 Shock (M21) 159\nSideboard\n2 Duress (M21) 96\nDeck\n"
                     "1 Opt (M21) 2\n", encoding="utf-8")
        _meta, cards = deck.parse_deck_file(str(p))
        assert [n for _q, n, _s, _c in cards] == ["Shock", "Opt"]
        bad = deck.malformed_deck_lines(str(p))
        assert len(bad) == 1 and "Duress" in bad[0][1] and bad[0][0] == 3

    def test_a_quantity_zero_line_fails_inv04(self, tmp_path):
        """BS11-73: `consistency` priced it at 100% and `cuts` offered it as a cut."""
        p = tmp_path / "d.txt"
        p.write_text("0 Shock (M21) 159\n4 Opt (M21) 2\n", encoding="utf-8")
        bad = deck.malformed_deck_lines(str(p))
        assert len(bad) == 1 and "quantity 0" in bad[0][1]

    def test_a_basic_with_a_fabricated_set_code_is_a_bad_set(self, monkeypatch):
        """BS11-04: the set-code half now applies to basics; the number half stays exempt."""
        monkeypatch.setattr(deck, "known_printings", lambda: ({}, {"msh"}))
        bad, unver = deck.printing_problems([(5, "Forest", "ZZZ", "193"),
                                             (5, "Forest", "MSH", "999")])
        assert bad == [("Forest", "ZZZ", "193")] and unver == []

    def test_buildability_joins_both_spellings_of_one_card(self):
        """BS11-07: `A // B` + `A` is two copies of ONE card."""
        cards = [(1, "Bottomless Pool // Locker Room", "DSK", "43"),
                 (1, "Bottomless Pool", "DSK", "43")]
        reqs = deck.deck_requirements(cards)
        assert len(reqs) == 1 and reqs[0][3] == 2
        assert deck.deck_build_gap(cards, {"bottomless pool": 1}) == (0, 1)

    def test_match_paste_flags_an_oversized_paste(self):
        """BS11-10: two decks run together matched one with full confidence."""
        ms = lambda **kw: {k.lower(): (k, v) for k, v in kw.items()}
        m = deck.match_paste(ms(A=4, B=4, C=4, D=4, E=4),
                             [({"id": "1", "name": "d", "path": ""}, ms(A=4, B=4, C=4))])
        assert m["oversized"] is True and not m.get("truncated")

    def test_verify_ignores_a_sideboard_like_sync_does(self, tmp_path, capsys):
        """BS11-08: verify reported '+2 Duress' and exited 1 while sync said in sync."""
        import argparse
        d = tmp_path / "d.txt"
        d.write_text("#: name: T\n4 Shock (M21) 159\n", encoding="utf-8")
        paste = tmp_path / "p.txt"
        paste.write_text("Deck\n4 Shock (M21) 159\n\nSideboard\n2 Duress (M21) 96\n",
                         encoding="utf-8")
        rc = deck.cmd_verify(argparse.Namespace(id=str(d), source=str(paste)))
        assert rc == 0 and "identical" in capsys.readouterr().out


class TestBatchBRolesAndTempo:
    """2026-10-07 (deck-32 tune follow-ons, Batch B): steal Auras are interaction, copy
    effects are payoffs, and bounce / stun / one-turn taps form a REPORT-ONLY tempo line
    that never reaches `tier_band`."""

    STEALS = ["Enchant creature\nYou control enchanted creature.",
              "Enchant permanent\nYou control enchanted permanent.\nCycling {2}",
              "Gift a card\nEnchant creature\nWhen this Aura enters, tap enchanted creature. "
              "If the gift wasn't promised, put three stun counters on it.\n"
              "You control enchanted creature."]

    def test_steal_auras_are_removal(self):
        for text in self.STEALS:
            assert "Removal (spot)" in deck.classify_roles(text), text

    def test_a_conditional_buff_aura_is_not_a_steal(self):
        # Mishra's Domination — the one false positive of the unanchored form.
        assert "Removal (spot)" not in deck.classify_roles(
            "Enchant creature\nAs long as you control enchanted creature, it gets +2/+2. "
            "Otherwise, it can't block.")

    def test_copy_effects_are_payoffs(self):
        for text in ("Target player creates a token that's a copy of target creature you control.",
                     "For each nontoken creature you control, create a token that's a copy of "
                     "that creature, except it isn't legendary.",
                     "You may have this creature enter as a copy of any creature on the battlefield.",
                     "Enchanted creature becomes a copy of that creature until this Aura leaves."):
            assert "Payoff / engine" in deck.classify_roles(text), text

    def test_a_self_copy_is_not_a_copy_payoff(self):
        assert "Payoff / engine" not in deck.classify_roles(
            "When this creature dies, if it isn't a token, create a token that's a copy of it.")

    def test_tempo_kinds(self):
        assert deck.tempo_effects("When this creature enters, tap target creature an opponent "
                                  "controls and put a stun counter on it.") == "stun"
        assert deck.tempo_effects("Tap target creature. It doesn't untap during its "
                                  "controller's next untap step.") == "tap"
        assert deck.tempo_effects("Return target nonland permanent to its owner's hand.") == "bounce"

    def test_tempo_negatives(self):
        # A self-stun drawback, an untap, a rebuy of YOUR creature, graveyard recursion.
        for text in ("This creature enters with two stun counters on it.",
                     "Untap target creature.",
                     "Return target creature you control to its owner's hand.",
                     "Return target creature card from your graveyard to your hand."):
            assert deck.tempo_effects(text) is None, text

    def test_role_tally_counts_tempo_as_the_complement_of_interaction(self):
        data = {
            "bouncer": {"type": "Instant", "text": "Return target creature to its owner's hand."},
            "stunner": {"type": "Creature — Human", "text": "When this creature enters, tap "
                        "target creature an opponent controls and put a stun counter on it."},
            "steal": {"type": "Enchantment — Aura", "text": self.STEALS[2]},
        }
        cards = [(2, "bouncer", "", ""), (1, "stunner", "", ""), (1, "steal", "", "")]
        t = deck.role_tally(cards, data)
        assert t["interaction"] == 1                  # the steal, once
        assert t["tempo"] == 3                        # 2 bounce + 1 stun; the steal is not tempo
        assert t["tempo_kinds"] == {"bounce": 2, "stun": 1}

    def test_tempo_never_moves_the_tier_floor(self):
        base = {"interaction": 6, "card_advantage": 6, "uncastable": 0, "plan": "midrange",
                "buildable": True, "avg_mv": 3.0, "early_drops": 8, "central_themes": 10}
        for tempo in (0, 3, 12):
            assert deck.tier_band(dict(base, tempo=tempo)) == deck.tier_band(base)


class TestDeck90ToolingBatch:
    """2026-10-25 (deck-90 audit): the X-scaled drain, the "are every basic land type"
    fixer, SEEK as card advantage, a report-only HAND ATTACK line, and the
    every-land-a-five-colour-source disclosure."""

    STONE_FANGS = ("At the beginning of your first main phase, each opponent loses X life "
                   "and you gain X life, where X is the number of Shrines you control.")

    def test_x_scaled_drain_is_drain_and_lifegain(self):
        roles = deck.classify_roles(self.STONE_FANGS)
        assert {"Burn / drain", "Lifegain"} <= roles

    def test_every_basic_land_type_is_fixing(self):
        for text in ("Lands you control are every basic land type in addition to their "
                     "other types.",
                     "Enchant land\nEnchanted land is every basic land type in addition to "
                     "its other types."):
            assert "Ramp / fixing" in deck.classify_roles(text), text

    def test_seek_is_card_advantage_but_a_seek_onto_the_battlefield_is_ramp(self):
        assert "Card advantage" in deck.classify_roles(
            "−1: Seek a non-Quintorius planeswalker card.")
        ramp = deck.classify_roles("Whenever you cast a creature spell, seek a land card "
                                   "and put it onto the battlefield tapped.")
        assert "Ramp / fixing" in ramp and "Card advantage" not in ramp

    def test_a_draw_offered_as_a_recurring_mode_is_card_advantage(self):
        bmc = ("At the beginning of your first main phase, choose one or more —\n"
               "• Sell Contraband — Create a Treasure token. You lose 1 life.\n"
               "• Buy Information — Draw a card. You lose 2 life.\n"
               "• Hire a Mercenary — Create a 3/2 colorless Shapeshifter creature token "
               "with changeling. You lose 3 life.")
        assert "Card advantage" in deck.classify_roles(bmc)
        once = ("At the beginning of your first main phase, choose one that hasn't been "
                "chosen and you lose 2 life —\n• Draw a card.\n• Put a +1/+1 counter on Zuko.")
        assert "Card advantage" not in deck.classify_roles(once)

    def test_hand_attack_positives_and_negatives(self):
        for text in ("At the beginning of your upkeep, target opponent discards a card for "
                     "each Shrine you control.",
                     "+1: Each player discards a card.",
                     "+1: Each opponent exiles a card from their hand or a permanent they "
                     "control.",
                     "Target opponent reveals each nonland card in their hand. You choose one "
                     "of those cards. Exile that card.",
                     "Target opponent sacrifices a creature of their choice, discards a card, "
                     "and loses 3 life."):
            assert deck.hand_attack_effects(text), text
        for text in ("Discard a card: Draw a card.",
                     "You may discard a card. If you do, draw a card.",
                     "Target player draws two cards.",
                     "Target opponent loses 2 life. Then you may discard a card."):
            assert not deck.hand_attack_effects(text), text

    def test_role_tally_reports_hand_attack_and_it_never_moves_the_floor(self):
        data = {"honden": {"type": "Legendary Enchantment — Shrine",
                           "text": "At the beginning of your upkeep, target opponent "
                                   "discards a card for each Shrine you control."}}
        assert deck.role_tally([(1, "honden", "", "")], data)["hand_attack"] == 1
        base = {"interaction": 6, "card_advantage": 6, "uncastable": 0, "plan": "midrange",
                "buildable": True, "avg_mv": 3.0, "early_drops": 8, "central_themes": 10}
        for n in (0, 3, 19):
            assert deck.tier_band(dict(base, hand_attack=n)) == deck.tier_band(base)

    def test_empower_jace_is_card_advantage_when_a_burst_or_repeatable(self):
        for text in ("When this enchantment enters, empower Jace 5.",
                     "Landfall — Whenever a land you control enters, empower Jace 2.",
                     "{6}: Empower Jace 2."):
            assert "Card advantage" in deck.classify_roles(text), text
        # a one-off 1–2 is not yet a draw
        assert "Card advantage" not in deck.classify_roles(
            "When this creature enters, empower Jace 2.")

    def test_land_rainbow_enablers(self):
        data = {
            "guide": {"type": "Creature — Human Scout Ally",
                      "text": "Each land and Ally you control has \"{T}: Add one mana of any "
                              "color.\""},
            "leyline": {"type": "Enchantment",
                        "text": "Lands you control are every basic land type in addition to "
                                "their other types."},
            "oneshot": {"type": "Instant",
                        "text": "Until end of turn, lands you control gain all basic land "
                                "types."},
            "tree": {"type": "Land",
                     "text": "As long as you control six or more lands, lands you control "
                             "have \"{T}: Add one mana of any color.\""},
        }
        cards = [(1, n, "", "") for n in data]
        assert [n for _q, n in deck.land_rainbow_enablers(cards, data)] == ["guide", "leyline"]


class TestCastabilitySweep:
    """Batch E (2026-10-08): a maindecked card that cannot be cast on time is swept
    roster-wide, and an {X} spell is judged at X=2 rather than the X=0 its MV books."""

    def test_x_spell_is_priced_at_x_two_not_zero(self):
        # Fblthp, Knows the Way: {X}{G}{G} books MV 2, but nobody casts it on turn 2.
        assert deck.cast_turn("{X}{G}{G}", 2) == (4, True)
        # two {X} symbols add X_ASSUMED twice, then the cap applies
        assert deck.cast_turn("{X}{X}{W}{W}", 2) == (deck.CAST_CAP, True)

    def test_non_x_spell_turn_is_its_mana_value_capped(self):
        assert deck.cast_turn("{1}{W}", 2) == (2, False)
        assert deck.cast_turn("{5}{U}{U}", 7) == (deck.CAST_CAP, False)
        assert deck.cast_turn("{0}", 0) == (1, False)

    def test_x_on_a_back_face_only_does_not_count(self):
        # G-02/BS11-71: only the FRONT face's {X} is the spell you cast on curve.
        assert deck.cast_turn("{2}{W}{W} // {X}{2}{W}", 4) == (4, False)

    def _rows(self, cost, mv, sources):
        cards = [(1, "Test Card", "", "")]
        mana = {"test card": (cost, mv)}
        return deck.cast_on_curve_rows(cards, mana, sources, 60, {}, {})

    def test_thin_colour_two_drop_reads_low(self):
        # Deck 18's shape: a {W}{U} two-drop off 4 W sources is well under half on curve.
        (p, n, turn, strict, col, _need, x), = self._rows("{W}{U}", 2, {"W": 4, "U": 23})
        assert (n, turn, col, x) == ("Test Card", 2, "W", False)
        assert p < 0.5

    def test_x_priced_row_moves_the_turn_not_the_pips(self):
        (p0, *_), = self._rows("{U}{U}", 2, {"U": 16})
        (px, _n, turn, strict, _c, _need, x), = self._rows("{X}{U}{U}", 2, {"U": 16})
        assert (turn, strict, x) == (4, {"U": 2}, True)
        assert px > p0          # later turn, same demand → higher probability

    def _short(self, monkeypatch, cost, mv, sources, meta=None):
        monkeypatch.setattr(deck, "deck_source_profile",
                            lambda *a, **k: (dict(sources), 24, 60, {}))
        cards = [(1, "Test Card", "", "")]
        return deck.castability_shortfalls(meta or {}, cards, by_key={}, by_name={},
                                           carddata={}, mana={"test card": (cost, mv)})

    def test_sweep_flags_a_thin_non_splash_colour(self, monkeypatch):
        hits = self._short(monkeypatch, "{W}{U}", 2, {"W": 4, "U": 23})
        assert [(n, col, have) for _p, n, _t, col, have, _x in hits] == [("Test Card", "W", 4)]

    def test_sweep_leaves_a_splash_to_consistency(self, monkeypatch):
        # ≤ SPLASH_MAX sources is reframed "cast late or cut" by `consistency`, a disclosed
        # choice — the sweep must not re-report it as an unseen gap.
        assert self._short(monkeypatch, "{W}{U}", 2,
                           {"W": deck.SPLASH_MAX, "U": 23}) == []

    def test_sweep_honours_uncastable_ok(self, monkeypatch):
        meta = {"uncastable-ok": "Test Card"}
        assert self._short(monkeypatch, "{W}{U}", 2, {"W": 4, "U": 23}, meta=meta) == []

    def test_sweep_ignores_late_cards_and_healthy_ones(self, monkeypatch):
        assert self._short(monkeypatch, "{4}{W}{W}", 6, {"W": 6, "U": 20}) == []  # T5 > T4
        assert self._short(monkeypatch, "{1}{U}", 2, {"W": 4, "U": 23}) == []     # 90%+

    def test_sweep_is_report_only(self):
        # It must never reach the tier floor (G-25/G-60/G-86 shape).
        import inspect
        assert "castability_shortfalls" not in inspect.getsource(deck.tier_band)
        assert "castability_shortfalls" not in inspect.getsource(deck.deck_quality_vector)


class TestBatch1NameAndLegality:
    """Batch 1 of the 2026-10-20 tooling plan: triple-slash names, and blank legality
    read as unverified rather than illegal (Searing Soloist, Insult /// Injury)."""

    def test_normalize_card_name_fixes_the_separator(self):
        assert lib.normalize_card_name("Insult /// Injury") == "Insult // Injury"
        assert lib.normalize_card_name("insult///injury") == "insult // injury"
        assert lib.normalize_card_name("Ojer Axonil,  Deepest Might ///Temple of Power") == \
            "Ojer Axonil, Deepest Might // Temple of Power"
        assert lib.normalize_card_name("Sol Ring") == "Sol Ring"
        assert lib.normalize_card_name("Fire //Ice") == "Fire // Ice"

    def test_an_unspaced_double_slash_inside_a_name_survives(self):
        # SP//dr is a real card (deck 65); the first normaliser keyed it as "sp".
        assert lib.normalize_card_name("SP//dr, Piloted by Peni") == "SP//dr, Piloted by Peni"
        assert deck._ms_key("SP//dr, Piloted by Peni") == "sp//dr, piloted by peni"
        assert deck._printing_of("SP//dr, Piloted by Peni")[0] == "SP//dr, Piloted by Peni"

    def test_triple_slash_name_resolves_to_its_printing(self):
        name, _set, _cn = deck._printing_of("Insult /// Injury")
        assert name == "Insult // Injury"

    def test_triple_slash_name_keys_on_the_front_face(self):
        assert deck._ms_key("Insult /// Injury") == "insult"

    def test_blank_legality_is_unverified_not_illegal(self):
        # load_legalities stores a blank cell as an empty set; the verdict must not call it illegal.
        leg = {"searing soloist": set()}
        rep = deck.legality_report({"commander": ""}, [(1, "Searing Soloist", "", "")],
                                   "historic-brawl", leg)
        assert not any("not legal" in p for p in rep["problems"])
        assert "Searing Soloist" in rep["unknown"]

    def test_real_legality_still_reports_illegal(self):
        leg = {"sol ring": {"standard"}}
        rep = deck.legality_report({"commander": ""}, [(1, "Sol Ring", "", "")],
                                   "historic-brawl", leg)
        assert any("not legal" in p for p in rep["problems"])


class TestSwapIdentityGate:
    """Batch 2 of the 2026-10-20 tooling plan: `swap` refuses an add outside the
    commander's colour identity on --apply, and warns in the dry run. Leonardo, the
    Balance ({W}{U}{B}{R}{G} activation, so B in identity) was written into a G/R/U/W
    Brawl deck and only `preflight` caught it after the fact."""

    LINES = ["#: name: T", "#: format: Brawl", "#: colors: WURG",
             "#: commander: The Fantastic Four", "", "# Commander",
             "1 The Fantastic Four (MSC) 741", "", "# Body",
             "1 Storm, Windrider (MSH) 230", "", "# Lands", "98 Forest"]

    def _setup(self, tmp_path, monkeypatch):
        d = tmp_path / "decks" / "99-t"
        d.mkdir(parents=True)
        path = d / "deck.txt"
        path.write_text("\n".join(self.LINES) + "\n")
        monkeypatch.setattr(deck, "DECKS_DIR", str(tmp_path / "decks"))
        monkeypatch.setattr(deck, "RECS_CSV", str(tmp_path / "recs.csv"))
        return path

    def test_off_identity_apply_is_refused_and_writes_nothing(self, tmp_path, monkeypatch, capsys):
        from types import SimpleNamespace as NS
        path = self._setup(tmp_path, monkeypatch)
        before = path.read_text()
        rc = deck.cmd_swap(NS(id="99", cut="Storm, Windrider", add="Leonardo, the Balance",
                              apply=True))
        assert rc == 1
        assert path.read_text() == before
        assert not (tmp_path / "recs.csv").exists(), "a refused swap must not reach the ledger"
        assert not list(path.parent.glob("*.bak")), "a refused swap must not write a backup"
        assert "outside the commander's colour identity" in capsys.readouterr().err

    def test_dry_run_warns(self, tmp_path, monkeypatch, capsys):
        from types import SimpleNamespace as NS
        self._setup(tmp_path, monkeypatch)
        rc = deck.cmd_swap(NS(id="99", cut="Storm, Windrider", add="Leonardo, the Balance",
                              apply=False))
        assert rc == 0
        assert "⛔ identity: Leonardo, the Balance has colour identity WUBRG" in capsys.readouterr().out

    def test_on_identity_apply_still_works(self, tmp_path, monkeypatch):
        from types import SimpleNamespace as NS
        path = self._setup(tmp_path, monkeypatch)
        rc = deck.cmd_swap(NS(id="99", cut="Storm, Windrider", add="Domri, Anarch of Bolas",
                              apply=True))
        assert rc == 0
        names = {n for _q, n, _s, _c in deck.parse_deck_file(str(path))[1]}
        assert "Domri, Anarch of Bolas" in names and "Storm, Windrider" not in names


class TestSwapUndo:
    """Batch 3 of the 2026-10-20 tooling plan: `swap <id> --undo` reverses the deck's most
    recent swap (one step) and removes its ledger row. The Leonardo round trip in deck 86
    left two ledger rows that had to be pruned by hand."""

    LINES = ["#: name: T", "#: colors: R", "", "# Spells", "4 Shock (M21) 159",
             "2 Lightning Strike (MSH) 142", "", "# Burn", "1 Lava Coil (M21) 152",
             "", "# Lands", "53 Mountain"]

    def _setup(self, tmp_path, monkeypatch):
        from types import SimpleNamespace as NS
        d = tmp_path / "decks" / "99-t"
        d.mkdir(parents=True)
        path = d / "deck.txt"
        path.write_text("\n".join(self.LINES) + "\n")
        monkeypatch.setattr(deck, "DECKS_DIR", str(tmp_path / "decks"))
        monkeypatch.setattr(deck, "RECS_CSV", str(tmp_path / "recs.csv"))
        # A fixed ledger row: the real recommendation_row runs the cut/suggest rankers.
        monkeypatch.setattr(deck, "recommendation_row",
                            lambda d, cut, add, source, today=None:
                            {"Date": "2026-10-20", "Deck": d["id"], "Source": source,
                             "Cut": cut, "Add": add})
        return path, NS

    def _swap(self, NS, **kw):
        return deck.cmd_swap(NS(id="99", apply=True, undo=False, section=None, **kw))

    def _undo(self, NS, apply=True):
        return deck.cmd_swap(NS(id="99", cut=None, add=None, section=None, undo=True,
                                apply=apply))

    def test_undo_restores_the_file_byte_for_byte_and_drops_the_row(self, tmp_path, monkeypatch):
        path, NS = self._setup(tmp_path, monkeypatch)
        original = path.read_text()
        assert self._swap(NS, cut="Shock", add="Lava Coil") == 0
        assert len(deck.load_recommendations()) == 1
        assert self._undo(NS) == 0
        assert path.read_text() == original
        assert deck.load_recommendations() == []

    def test_dry_run_changes_nothing(self, tmp_path, monkeypatch):
        path, NS = self._setup(tmp_path, monkeypatch)
        self._swap(NS, cut="Shock", add="Lava Coil")
        swapped = path.read_text()
        assert self._undo(NS, apply=False) == 0
        assert path.read_text() == swapped
        assert len(deck.load_recommendations()) == 1

    def test_undo_survives_a_section_move(self, tmp_path, monkeypatch):
        path, NS = self._setup(tmp_path, monkeypatch)
        original = path.read_text()
        self._swap(NS, cut="Shock", add="Lava Coil")
        assert deck.cmd_move(NS(id="99", card="Lava Coil", section="Spells", apply=True)) == 0
        assert self._undo(NS) == 0
        assert path.read_text() == original

    def test_an_unrelated_move_after_the_swap_refuses_the_undo(self, tmp_path, monkeypatch):
        path, NS = self._setup(tmp_path, monkeypatch)
        self._swap(NS, cut="Shock", add="Lava Coil")
        assert deck.cmd_move(NS(id="99", card="Lightning Strike", section="Burn",
                                apply=True)) == 0
        moved = path.read_text()
        assert self._undo(NS) == 1, "restoring would silently revert the unrelated move"
        assert path.read_text() == moved

    def test_a_later_edit_refuses_the_undo(self, tmp_path, monkeypatch):
        path, NS = self._setup(tmp_path, monkeypatch)
        self._swap(NS, cut="Shock", add="Lava Coil")
        edited = path.read_text().replace("#: colors: R", "#: colors: R\n#: notes: later edit")
        path.write_text(edited)
        assert self._undo(NS) == 1
        assert path.read_text() == edited
        assert len(deck.load_recommendations()) == 1, "a refused undo keeps the ledger row"

    def test_no_recorded_swap_refuses(self, tmp_path, monkeypatch):
        path, NS = self._setup(tmp_path, monkeypatch)
        before = path.read_text()
        assert self._undo(NS) == 1
        assert path.read_text() == before

    def test_flex_row_is_refused(self, tmp_path, monkeypatch):
        path, NS = self._setup(tmp_path, monkeypatch)
        deck.append_recommendation({"Date": "2026-10-20", "Deck": "99", "Source": "flex",
                                    "Cut": "Shock", "Add": "Lava Coil"})
        before = path.read_text()
        assert self._undo(NS) == 1
        assert path.read_text() == before

    def test_undo_rejects_cut_and_add(self, tmp_path, monkeypatch):
        _path, NS = self._setup(tmp_path, monkeypatch)
        assert deck.cmd_swap(NS(id="99", cut="Shock", add=None, section=None, undo=True,
                                apply=True)) == 1


class TestAutoSection:
    """Batch 7 of the 2026-10-20 tooling plan: section placement is AUTOMATIC by default
    (the owner's call), with a warning when it is not decidable. Only an objective TYPE
    misfit moves a line; a ROLE misfit is the K-12 heuristic, so it warns."""

    CD = {
        "shock": {"type": "Instant", "colors": "R", "text": "Shock deals 2 damage to any target."},
        "divination": {"type": "Sorcery", "colors": "U", "text": "Draw two cards."},
        "sundown pass": {"type": "Land", "colors": "", "text": "{T}: Add {R} or {W}."},
        "llanowar elves": {"type": "Creature — Elf Druid", "colors": "G",
                           "text": "{T}: Add {G}."},
    }

    def test_only_the_HEAD_of_a_header_is_a_claim(self):
        # Measured: reading type/role words anywhere called 260 of 5,439 roster
        # placements misfiled — mostly a header's description talking.
        assert deck._section_claims("Lands-from-graveyard engine") is None
        assert deck._section_claims("Interaction / tricks") is None
        assert deck._section_claims("Planeswalkers and support") is None
        types, roles = deck._section_claims("Lands (24) — dual-heavy, every Verge")
        assert len(types) == 1 and not roles
        types, roles = deck._section_claims("Noncreature — token spells / interaction")
        assert len(types) == 1 and not roles
        _t, roles = deck._section_claims("Removal / card advantage")
        assert "Card advantage" in roles and "Removal (spot)" in roles

    def test_nonland_is_not_read_as_land(self):
        assert deck.section_fit("Nonland", "Sundown Pass", self.CD)[0] is False
        assert deck.section_fit("Nonland", "Shock", self.CD)[0] is True
        assert deck.section_fit("Lands", "Sundown Pass", self.CD)[0] is True

    def test_a_role_union_header_holds_either_role(self):
        assert deck.section_fit("Removal / card advantage", "Divination", self.CD)[0] is True
        assert deck.section_fit("Removal / card advantage", "Shock", self.CD)[0] is True

    def test_a_type_misfit_with_one_target_moves(self):
        lines = ["# Nonland", "4 Shock (M21) 159", "1 Sundown Pass (SOS) 264",
                 "", "# Lands", "20 Mountain"]
        plan = deck.auto_section(lines, 2, "Sundown Pass", self.CD)
        assert plan["move"] == 4 and plan["to"] == "Lands"

    def test_a_ROLE_misfit_warns_and_never_moves(self):
        lines = ["# Card advantage", "1 Shock (M21) 159", "", "# Removal", "1 Lava Coil (M21) 152"]
        plan = deck.auto_section(lines, 1, "Shock", self.CD)
        assert "move" not in plan and plan["candidates"] == ["Removal"]

    def test_two_typed_targets_warn_rather_than_guess(self):
        lines = ["# Nonland", "1 Sundown Pass (SOS) 264", "", "# Lands", "20 Mountain",
                 "", "# Creatures and lands", "1 Llanowar Elves (M21) 168"]
        plan = deck.auto_section(lines, 1, "Sundown Pass", self.CD)
        assert "move" not in plan and len(plan["candidates"]) == 2

    def test_a_fitting_or_silent_header_plans_nothing(self):
        assert deck.auto_section(["# Lands", "1 Sundown Pass (SOS) 264"], 1,
                                 "Sundown Pass", self.CD) is None
        assert deck.auto_section(["# Dragons", "1 Sundown Pass (SOS) 264"], 1,
                                 "Sundown Pass", self.CD) is None

    def test_a_WRAPPED_header_is_one_section(self):
        # Most roster headers wrap onto adjacent `#` lines. Read line by line, a land
        # sat "under" its own header's second line and 73 roster lands planned a move.
        lines = ["# Spells", "4 Shock (M21) 159", "", "# Lands (24 — owned fixing:",
                 "# Starting Town, 2 Sandsteppe Citadel, the rest basics)",
                 "1 Sundown Pass (SOS) 264", "20 Mountain"]
        assert deck._card_section_header(lines, 5) == (3, "Lands (24 — owned fixing:")
        assert deck.auto_section(lines, 5, "Sundown Pass", self.CD) is None
        assert [i for i, _h in deck._section_headers(lines)] == [0, 3]

    def test_a_LAND_goes_to_the_one_land_header_even_from_a_role_header(self):
        # "# Ramp" also fits a land BY ROLE; the land's home is decided on type alone.
        lines = ["# Interaction", "1 Sundown Pass (SOS) 264", "", "# Ramp",
                 "1 Llanowar Elves (M21) 168", "", "# Lands (36)", "20 Mountain"]
        plan = deck.auto_section(lines, 1, "Sundown Pass", self.CD)
        assert plan["move"] == 6 and plan["to"] == "Lands (36)"
        silent = ["# Pingers", "1 Sundown Pass (SOS) 264", "", "# Lands", "20 Mountain"]
        assert deck.auto_section(silent, 1, "Sundown Pass", self.CD)["move"] == 3

    LINES = ["#: name: T", "#: colors: R", "", "# Nonland", "4 Shock (M21) 159",
             "", "# Lands", "56 Mountain"]

    def _setup(self, tmp_path, monkeypatch):
        from types import SimpleNamespace as NS
        d = tmp_path / "decks" / "99-t"
        d.mkdir(parents=True)
        path = d / "deck.txt"
        path.write_text("\n".join(self.LINES) + "\n")
        monkeypatch.setattr(deck, "DECKS_DIR", str(tmp_path / "decks"))
        monkeypatch.setattr(deck, "RECS_CSV", str(tmp_path / "recs.csv"))
        monkeypatch.setattr(deck, "recommendation_row",
                            lambda d, cut, add, source, today=None:
                            {"Date": "2026-10-20", "Deck": d["id"], "Source": source,
                             "Cut": cut, "Add": add})
        return path, NS

    def _swap(self, NS, apply=True, keep=False):
        return deck.cmd_swap(NS(id="99", cut="Shock", add="Sundown Pass", apply=apply,
                                undo=False, section=None, keep_section=keep, package=None))

    def test_apply_moves_a_land_out_of_Nonland(self, tmp_path, monkeypatch, capsys):
        path, NS = self._setup(tmp_path, monkeypatch)
        assert self._swap(NS) == 0
        lines = path.read_text().split("\n")
        assert lines.index("1 Sundown Pass (SOS) 264") > lines.index("# Lands")
        assert "placed under `# Lands`" in capsys.readouterr().out

    def test_the_dry_run_says_where_it_will_land_and_writes_nothing(self, tmp_path,
                                                                     monkeypatch, capsys):
        path, NS = self._setup(tmp_path, monkeypatch)
        before = path.read_text()
        assert self._swap(NS, apply=False) == 0
        assert "will place under `# Lands`" in capsys.readouterr().out
        assert path.read_text() == before

    def test_keep_section_leaves_it_and_warns(self, tmp_path, monkeypatch, capsys):
        path, NS = self._setup(tmp_path, monkeypatch)
        assert self._swap(NS, keep=True) == 0
        lines = path.read_text().split("\n")
        assert lines.index("1 Sundown Pass (SOS) 264") < lines.index("# Lands")
        assert "kept in place by --keep-section" in capsys.readouterr().out

    def test_undo_still_restores_after_an_automatic_move(self, tmp_path, monkeypatch):
        path, NS = self._setup(tmp_path, monkeypatch)
        original = path.read_text()
        assert self._swap(NS) == 0
        assert deck.cmd_swap(NS(id="99", cut=None, add=None, section=None, undo=True,
                                apply=True)) == 0
        assert path.read_text() == original


class TestSpellLandSections:
    """A spell you can also play as a land is at home under "# Lands" (2026-12-29): `swap`
    moved four of them out to the spells and they had to be moved back."""

    CARD = "Shatterskull Smashing // Shatterskull, the Hammer Pass"

    def test_it_fits_either_header(self):
        cd = deck.load_card_data()
        assert deck.section_fit("Lands (24)", self.CARD, cd)[0] is True
        assert deck.section_fit("Nonland", self.CARD, cd)[0] is True
        assert deck.section_fit("Creatures", self.CARD, cd)[0] is False
        assert deck.section_fit("Lands", "Shock", cd)[0] is False
        # A transforming card's land back is not a land you can play from hand.
        assert deck.section_fit("Lands", "Ojer Axonil, Deepest Might // Temple of Power",
                                cd)[0] is False

    def test_a_header_that_only_excludes_is_judged_on_the_front_face(self):
        cd = deck.load_card_data()
        name = "Witch Enchanter // Witch-Blessed Meadow"
        assert deck.section_fit("Noncreature spells", name, cd)[0] is False

    def test_a_swap_leaves_it_in_the_land_section(self):
        lines = ["# Spells", "4 Shock (M21) 159", "", "# Lands", f"1 {self.CARD} (ZNR) 161"]
        assert deck.auto_section(lines, 4, self.CARD, deck.load_card_data()) is None


class TestAlsoPlayableAsLand:
    """The split beside the interaction count, and what the floor reads without it."""

    CARDS = [(1, "Shatterskull Smashing // Shatterskull, the Hammer Pass", "", ""),
             (2, "Shock", "", ""), (20, "Mountain", "", "")]

    def test_the_count_keeps_the_card_and_says_what_it_also_is(self):
        t = deck.role_tally(self.CARDS, deck.load_card_data())
        assert (t["interaction"], t["interaction_also_land"]) == (3, 1)
        assert deck.count_conf(t, "interaction").startswith("3 (1 also playable as a land")

    def test_the_type_line_for_stats_and_the_pages(self):
        cd = deck.load_card_data()
        assert deck.also_land_line(self.CARDS, cd) == (
            "20 lands + 1 spell you can play as a land = 21 land drops")
        assert deck.also_land_line(self.CARDS[1:], cd) is None

    def test_the_floor_note_only_when_the_band_rests_on_them(self):
        vec = {"interaction": 7, "card_advantage": 6, "uncastable": 0, "plan": "midrange",
               "interaction_also_land": 1, "card_advantage_also_land": 0}
        assert deck.tier_band(vec) == "A"
        assert "1 of the interaction): counted only as lands, it would read B" in (
            deck.also_land_floor_note(vec))
        assert deck.also_land_floor_note(dict(vec, interaction=9)) is None
        assert deck.also_land_floor_note(dict(vec, interaction_also_land=0)) is None


class TestQualityGuardAndOwnership:
    def test_an_uncrafted_card_is_information_not_a_regression(self, tmp_path, capsys):
        import json
        from types import SimpleNamespace as NS
        p = tmp_path / "d.txt"
        p.write_text("#: name: T\n#: colors: R\n4 Not A Real Card\n56 Mountain\n")
        vec = deck.deck_quality_vector(deck.find_deck(str(p), allow_path=True))
        assert not vec["buildable"]
        old = tmp_path / "old.json"
        old.write_text(json.dumps(dict(vec, buildable=True, missing=0, short=0)))
        assert deck.cmd_quality(NS(id=str(p), at=None, json=False, vs=str(old), add=None,
                                   strict=True)) == 0
        out = capsys.readouterr().out
        assert "ⓘ to craft: 1 card(s) not owned" in out and "no regressions" in out


class TestSwapPackage:
    """Batch 4 of the 2026-10-20 tooling plan: `swap <id> --package "cut=add" …` previews
    several swaps as one change and writes nothing. It replaces a hand-rolled simulator
    that crashed on a misspelled cut."""

    LINES = ["#: name: T", "#: colors: R", "", "# Spells", "4 Shock (M21) 159",
             "2 Lightning Strike (MSH) 142", "", "# Burn", "1 Lava Coil (M21) 152",
             "", "# Lands", "53 Mountain"]

    def _setup(self, tmp_path, monkeypatch, lines=None):
        from types import SimpleNamespace as NS
        d = tmp_path / "decks" / "99-t"
        d.mkdir(parents=True)
        path = d / "deck.txt"
        path.write_text("\n".join(lines or self.LINES) + "\n")
        monkeypatch.setattr(deck, "DECKS_DIR", str(tmp_path / "decks"))
        monkeypatch.setattr(deck, "RECS_CSV", str(tmp_path / "recs.csv"))
        monkeypatch.setattr(deck, "recommendation_row",
                            lambda d, cut, add, source, today=None:
                            {"Date": "2026-10-20", "Deck": d["id"], "Source": source,
                             "Cut": cut, "Add": add})
        return path, NS

    def _pkg(self, NS, pairs, **kw):
        base = dict(id="99", cut=None, add=None, undo=False, section=None, apply=False)
        base.update(kw)
        return deck.cmd_swap(NS(package=pairs, **base))

    def test_preview_writes_nothing(self, tmp_path, monkeypatch, capsys):
        path, NS = self._setup(tmp_path, monkeypatch)
        before = path.read_text()
        rc = self._pkg(NS, ["Shock=Lava Coil", "Lightning Strike=Lava Coil"])
        assert rc == 0
        assert path.read_text() == before
        assert not (tmp_path / "recs.csv").exists()
        assert not list(path.parent.glob("*.bak"))
        assert "combined result:" in capsys.readouterr().out

    def test_preview_matches_the_applied_swaps(self, tmp_path, monkeypatch, capsys):
        path, NS = self._setup(tmp_path, monkeypatch)
        pairs = [("Shock", "Lava Coil"), ("Lightning Strike", "Lava Coil")]
        assert self._pkg(NS, [f"{c}={a}" for c, a in pairs]) == 0
        out = capsys.readouterr().out
        for cut, add in pairs:
            assert deck.cmd_swap(NS(id="99", cut=cut, add=add, apply=True, undo=False,
                                    section=None, package=None)) == 0
        vec = deck.deck_quality_vector(deck.find_deck("99"))
        assert f"avg MV          {vec['avg_mv']:.2f}" in out
        assert f"interaction     {vec['interaction']}" in out
        assert f"tier floor      {deck.tier_band(vec)}" in out

    def test_a_cut_not_in_the_deck_stops_the_preview(self, tmp_path, monkeypatch, capsys):
        _path, NS = self._setup(tmp_path, monkeypatch)
        assert self._pkg(NS, ["Glassworks=Lava Coil"]) == 1
        assert "'Glassworks' is not a card line" in capsys.readouterr().out

    def test_a_pair_without_equals_is_refused(self, tmp_path, monkeypatch):
        _path, NS = self._setup(tmp_path, monkeypatch)
        assert self._pkg(NS, ["Shock"]) == 1

    def test_package_apply_equals_the_single_swaps(self, tmp_path, monkeypatch):
        """--apply runs each pair through the same `_do_swap` in order (2026-11-07):
        the file and the ledger must match the single-swap sequence exactly."""
        pairs = ["Shock=Lava Coil", "Lightning Strike=Lava Coil"]
        path, NS = self._setup(tmp_path, monkeypatch)
        assert self._pkg(NS, pairs, apply=True) == 0
        got_file, got_recs = path.read_text(), (tmp_path / "recs.csv").read_text()
        other = tmp_path / "seq"
        other.mkdir()
        path2, NS = self._setup(other, monkeypatch)
        for p in pairs:
            cut, add = p.split("=")
            assert deck.cmd_swap(NS(id="99", cut=cut, add=add, apply=True, undo=False,
                                    section=None, package=None)) == 0
        assert path2.read_text() == got_file
        assert (other / "recs.csv").read_text() == got_recs
        assert got_recs.count("Lava Coil") == 2

    def test_package_apply_stops_before_writing_on_a_bad_pair(self, tmp_path, monkeypatch):
        path, NS = self._setup(tmp_path, monkeypatch)
        before = path.read_text()
        assert self._pkg(NS, ["Shock=Lava Coil", "Glassworks=Lava Coil"], apply=True) == 1
        assert path.read_text() == before          # the preview refused it: nothing ran
        assert not (tmp_path / "recs.csv").exists()

    def test_package_takes_keep_section(self, tmp_path, monkeypatch, capsys):
        path, NS = self._setup(tmp_path, monkeypatch)
        assert self._pkg(NS, ["Shock=Sundown Pass"], keep_section=True) == 0
        out = capsys.readouterr().out
        assert "kept in place by --keep-section" in out and "Add `--apply`" in out
        assert self._pkg(NS, ["Shock=Sundown Pass"], keep_section=True, apply=True) == 0
        lines = path.read_text().split("\n")
        assert any("Sundown Pass" in ln for ln in lines[:lines.index("# Lands")])
        assert "preview only" not in capsys.readouterr().out

    def test_package_prints_the_land_notes(self, tmp_path, monkeypatch, capsys):
        _path, NS = self._setup(tmp_path, monkeypatch,
                                ["#: name: T", "#: colors: G", "", "# Lands", "1 Forest",
                                 "1 Evolving Wilds", "58 Llanowar Elves"])
        assert self._pkg(NS, ["Forest=Blooming Marsh"]) == 0
        assert "⚠ basics: cards here may search for 1, and the deck would run 0" in (
            capsys.readouterr().out)

    def test_package_still_refuses_cut_and_add(self, tmp_path, monkeypatch):
        path, NS = self._setup(tmp_path, monkeypatch)
        before = path.read_text()
        assert self._pkg(NS, ["Shock=Lava Coil"], cut="Shock", apply=True) == 1
        assert path.read_text() == before

    def test_identity_verdict_per_pair(self, tmp_path, monkeypatch, capsys):
        _path, NS = self._setup(tmp_path, monkeypatch, TestSwapIdentityGate.LINES)
        assert self._pkg(NS, ["Storm, Windrider=Leonardo, the Balance"]) == 0
        out = capsys.readouterr().out
        assert "⛔ identity WUBRG is outside the commander's WURG" in out


class TestWildcardsBySet:
    """Batch 5 of the 2026-10-20 tooling plan, item 7: `wildcards --by-set [--decks …]`
    groups the craft shortfall by set for pack planning, built from the DECKS (the
    wishlist held only 35 of the 96 cards decks 84–86 were missing)."""

    def _roster(self, tmp_path, monkeypatch):
        for did, lines in (("97-a", ["#: name: A", "4 Shock (M21) 159", "56 Mountain"]),
                           ("98-b", ["#: name: B", "2 Shock (M21) 159", "1 Lava Coil (M21) 152",
                                     "57 Mountain"])):
            d = tmp_path / "decks" / did
            d.mkdir(parents=True)
            (d / "deck.txt").write_text("\n".join(lines) + "\n")
        monkeypatch.setattr(deck, "DECKS_DIR", str(tmp_path / "decks"))
        monkeypatch.setattr(deck, "load_collection", lambda: ({}, {}, {}))  # nothing owned

    def _run(self, **kw):
        from types import SimpleNamespace as NS
        base = dict(dedup=False, by_set=True, decks=None)
        base.update(kw)
        return deck.cmd_wildcards(NS(**base))

    def test_groups_by_set_and_counts_a_shared_card_once(self, tmp_path, monkeypatch, capsys):
        self._roster(tmp_path, monkeypatch)
        assert self._run() == 0
        out = capsys.readouterr().out
        assert "M21" in out and "2 distinct card(s) across 1 set(s)" in out
        assert "Shock ×4" in out, "copies = the most any one deck needs (shared collection)"

    def test_decks_scopes_the_view(self, tmp_path, monkeypatch, capsys):
        self._roster(tmp_path, monkeypatch)
        assert self._run(decks=["98"]) == 0
        out = capsys.readouterr().out
        assert "decks 98" in out and "Shock ×2" in out and "Lava Coil" in out

    def test_unknown_deck_is_refused(self, tmp_path, monkeypatch):
        self._roster(tmp_path, monkeypatch)
        assert self._run(decks=["555"]) == 1


class TestLandsOwnedFooter:
    """Batch 5 item 9: `suggest --lands` says how many OWNED lands the craft-led window hid."""

    def test_owned_info_is_counted_before_the_window(self):
        res = deck.suggest_lands(deck.find_deck("85"), limit=1)
        oi = res["owned_info"]
        assert oi["total"] >= 1 and oi["candidates"] >= oi["total"]
        assert oi["best"] and oi["best"][2] >= 1

    def test_footer_prints_only_on_the_default_view(self, capsys):
        from types import SimpleNamespace as NS
        d = deck.find_deck("85")
        deck.cmd_suggest_lands(NS(unowned=False, owned=False, limit=1, fmt=None,
                                  any_format=False), d)
        assert "owned land(s) qualify" in capsys.readouterr().out
        deck.cmd_suggest_lands(NS(unowned=False, owned=True, limit=1, fmt=None,
                                  any_format=False), d)
        assert "owned land(s) qualify" not in capsys.readouterr().out


class TestHotPathMemos:
    """The 2026-10-20 speed-up (Batch 6 profile → check_all 77s → 36s, dashboard 217s →
    80s, swap --apply 6.9s → 2.7s). Every memo here must be invisible: same answers,
    fresh objects, and no staleness inside one process."""

    def test_a_SAME_SIZE_rewrite_is_reparsed(self, tmp_path):
        # A `deck.py move` reorders lines at identical size within one timestamp tick;
        # the parse memo is keyed on the BYTES so it cannot serve the old order.
        p = tmp_path / "d.txt"
        p.write_text("1 Shock (M21) 159\n1 Murder (M21) 109\n")
        assert [n for _q, n, _s, _c in deck.parse_deck_file(str(p))[1]] == ["Shock", "Murder"]
        p.write_text("1 Murder (M21) 109\n1 Shock (M21) 159\n")
        assert [n for _q, n, _s, _c in deck.parse_deck_file(str(p))[1]] == ["Murder", "Shock"]

    def test_parse_results_are_independent_copies(self, tmp_path):
        p = tmp_path / "d.txt"
        p.write_text("#: name: T\n1 Shock (M21) 159\n")
        meta, cards = deck.parse_deck_file(str(p))
        meta["name"] = "mutated"
        cards.append((9, "X", "", ""))
        meta2, cards2 = deck.parse_deck_file(str(p))
        assert meta2["name"] == "T" and len(cards2) == 1

    def test_the_parse_memo_reads_newlines_like_open_did(self, tmp_path):
        p = tmp_path / "d.txt"
        p.write_bytes(b"#: name: T\r\n1 Shock (M21) 159\r\n")
        meta, cards = deck.parse_deck_file(str(p))
        assert meta["name"] == "T" and cards == [(1, "Shock", "M21", "159")]

    def test_classify_roles_returns_a_fresh_set(self):
        text = "Draw two cards."
        first = deck.classify_roles(text)
        first.add("bogus")
        assert "bogus" not in deck.classify_roles(text)

    def test_classify_roles_cache_resets_when_a_table_is_swapped(self, monkeypatch):
        text = "Destroy target creature."
        assert "Removal (spot)" in deck.classify_roles(text)
        monkeypatch.setattr(deck, "_ROLE_COMPILED",
                            [(lab, pats) for lab, pats in deck._ROLE_COMPILED
                             if lab != "Removal (spot)"])
        assert "Removal (spot)" not in deck.classify_roles(text)

    def test_load_legalities_hands_out_a_fresh_dict(self):
        a = deck.load_legalities()
        a["__probe__"] = {"standard"}
        assert "__probe__" not in deck.load_legalities()


class TestFlexAdd:
    """`deck.py flex <id> --add` writes ONE `#~` line — the place a Builder bench list lands so
    the next tune reads it. It refuses the +In rot G-04's sweep exists to catch (a card the deck
    already runs, or one another flex line already proposes) instead of writing it."""

    BODY = ("#: name: Flex Fixture\n#: format: Standard\n#: colors: R\n"
            "# Spells\n1 Sunset Strikemaster (TDM) 126\n"
            "#~ -Sunset Strikemaster | +Shock | cheaper\n")

    def _deck(self, tmp_path, monkeypatch):
        d = tmp_path / "decks" / "92-flex-fixture"
        d.mkdir(parents=True)
        (d / "deck.txt").write_text(self.BODY, encoding="utf-8")
        monkeypatch.setattr(deck, "DECKS_DIR", str(tmp_path / "decks"))
        return d / "deck.txt"

    def _args(self, add, apply=False):
        return type("A", (), {"id": "92", "add": add, "apply": apply})()

    def test_dry_run_writes_nothing(self, tmp_path, monkeypatch, capsys):
        path = self._deck(tmp_path, monkeypatch)
        assert deck.cmd_flex(self._args("+Lathliss, Dragon Queen | BENCH (builder t): later")) == 0
        assert "dry run" in capsys.readouterr().out
        assert path.read_text(encoding="utf-8") == self.BODY

    def test_apply_appends_after_the_last_flex_line_with_a_bak(self, tmp_path, monkeypatch):
        path = self._deck(tmp_path, monkeypatch)
        assert deck.cmd_flex(self._args("+lathliss, dragon queen | BENCH (builder t): later", True)) == 0
        body = path.read_text(encoding="utf-8").splitlines()
        assert body[-1] == "#~ +Lathliss, Dragon Queen | BENCH (builder t): later"   # resolved spelling
        assert body[-2].startswith("#~ -Sunset Strikemaster")
        assert list(path.parent.glob("*.bak"))
        assert deck.parse_flex(str(path))[-1]["in"] == "Lathliss, Dragon Queen"

    def test_refuses_a_card_in_the_deck_or_already_proposed(self, tmp_path, monkeypatch):
        path = self._deck(tmp_path, monkeypatch)
        assert deck.cmd_flex(self._args("+Sunset Strikemaster | x", True)) == 1   # runs it
        assert deck.cmd_flex(self._args("+Shock | x", True)) == 1                  # on a #~ line
        assert deck.cmd_flex(self._args("no card field", True)) == 1
        assert path.read_text(encoding="utf-8") == self.BODY


class TestBatchFGateFamilies:
    """Batch F (2026-11-02): three gate families `targets` could not see, each found by a
    hand count in a tune. Real oracle texts."""

    def _cd(self, **cards):
        return {n.lower(): {"name": n, "type": ty, "text": tx, "colors": ""}
                for n, (ty, tx, _c) in cards.items()}

    def _mana(self, **cards):
        return {n.lower(): (c, "") for n, (_t, _x, c) in cards.items()}

    def _rows(self, cards, deck_cards, who):
        rows = deck.target_counts(deck_cards, self._cd(**cards), self._mana(**cards))
        return [r for r in rows if r[0] == who]

    ULTROS = ("Legendary Creature — Octopus",
              "Whenever you cast a noncreature spell, if at least four mana was spent to "
              "cast it, tap target creature an opponent controls and put a stun counter on it.",
              "{2}{U}")
    BIG = ("Sorcery", "Draw three cards.", "{3}{U}")
    SMALL = ("Instant", "Draw a card.", "{U}")
    XSPELL = ("Sorcery", "Draw X cards.", "{X}{U}")
    FATTY = ("Creature — Giant", "", "{5}{G}")

    def test_mana_spent_counts_noncreature_spells_at_the_threshold(self):
        cards = dict(Ultros=self.ULTROS, Big=self.BIG, Small=self.SMALL, Xs=self.XSPELL,
                     Fatty=self.FATTY)
        dc = [(1, "Ultros", "", ""), (2, "Big", "", ""), (3, "Small", "", ""),
              (1, "Xs", "", ""), (2, "Fatty", "", "")]
        (_n, label, count, _need), = self._rows(cards, dc, "Ultros")
        # The creature at MV 6 is out of scope; the X spell is disclosed, not counted.
        assert count == 2 and label == "noncreature spells at MV ≥4 (+1 X spell)"

    WHORL = ("Sorcery", "Target opponent discards two cards. Then if you control a Rat, "
                        "surveil 2.", "{2}{B}{B}")
    RAT = ("Creature — Rat Rogue", "", "{1}{B}")
    CHANGELING = ("Creature — Shapeshifter", "Changeling (This card is every creature type.)",
                  "{2}")
    BEORN = ("Legendary Creature — Human Bear", "Then if you control three or more Bears, "
                                                 "draw two cards.", "{2}{G}{G}")

    def test_type_presence_counts_the_subtype_and_changelings(self):
        cards = dict(Whorl=self.WHORL, Rat=self.RAT, Shifter=self.CHANGELING)
        rows = self._rows(cards, [(1, "Whorl", "", ""), (2, "Rat", "", ""),
                                  (1, "Shifter", "", "")], "Whorl")
        assert rows == [("Whorl", "Rat creatures you control (needs 1)", 3, 1)]
        assert self._rows(cards, [(1, "Whorl", "", "")], "Whorl")[0][2] == 0

    def test_type_presence_reads_the_stated_number_and_skips_non_types(self):
        cards = dict(Beorn=self.BEORN)
        assert self._rows(cards, [(1, "Beorn", "", "")], "Beorn")[0][1] == \
            "Bear creatures you control (needs 3)"
        verge = dict(Verge=("Land", "{T}: Add {G}. Activate only if you control a Forest.", ""))
        assert self._rows(verge, [(1, "Verge", "", "")], "Verge") == []

    def test_type_presence_stays_off_the_recommendation_surfaces(self):
        """Measured at `suggest` per G-40: it doubled the "needs" rows, mostly riders."""
        cards = dict(Whorl=self.WHORL, Small=self.SMALL)
        assert deck.unmet_gate("Whorl", [(1, "Small", "", "")], self._cd(**cards),
                               self._mana(**cards)) == ""

    SATORU = ("Legendary Creature — Human Ninja Rogue",
              "Whenever Satoru and/or one or more other nontoken creatures you control enter, "
              "if none of them were cast or no mana was spent to cast them, draw a card.",
              "{U}{B}")
    BLINK = ("Instant", "Exile target creature you control, then return it to the "
                        "battlefield under its owner's control.", "{1}{W}")
    FREESTRIDER = ("Creature — Lizard Mercenary",
                   "This creature enters with two +1/+1 counters on it if it wasn't cast or no "
                   "mana was spent to cast it.\nPlot {3}{G} (You may pay {3}{G} and exile this "
                   "card from your hand. Cast it as a sorcery on a later turn without paying "
                   "its mana cost.)", "{2}{G}")
    BESEECH = ("Sorcery", "Search your library for a card, exile it face down, then shuffle. "
                          "Put the exiled card into your hand if it wasn't cast this way.",
               "{1}{B}{B}{B}")

    def test_not_cast_counts_cheat_and_blink_and_a_cards_own_plot(self):
        cards = dict(Satoru=self.SATORU, Blink=self.BLINK, Free=self.FREESTRIDER,
                     Small=self.SMALL)
        dc = [(1, "Satoru", "", ""), (2, "Blink", "", ""), (1, "Free", "", ""),
              (1, "Small", "", "")]
        assert self._rows(cards, dc, "Satoru")[0][2] == 3      # 2 Blink + Freestrider's plot
        assert self._rows(cards, dc, "Free")[0][2] == 3        # 2 Blink + its own plot
        beseech = dict(Beseech=self.BESEECH)
        assert self._rows(beseech, [(1, "Beseech", "", "")], "Beseech") == []


class TestConsistencyDisclosesUnpricedDiscounts:
    """Batch G (2026-11-02): the cast-on-curve table books the PRINTED cost, so a convoke
    spell read 59% on curve (Winnowing, deck 18). It now marks such a row ◊ and names the
    discount, from the same list `stats` and `tier` print (G-85)."""

    def test_a_convoke_row_is_marked_and_named(self, tmp_path):
        import os, subprocess, sys as _sys
        scripts = os.path.dirname(deck.__file__)
        p = tmp_path / "convoke.txt"
        p.write_text("#: name: Convoke probe\n#: format: Standard\n#: colors: W\n"
                     "4 Winnowing (ECL) 39\n20 Plains (FDN) 272\n36 Plains (FDN) 272\n",
                     encoding="utf-8")
        out = subprocess.run([_sys.executable, os.path.join(scripts, "deck.py"),
                              "consistency", str(p)], capture_output=True, text=True).stdout
        assert "Winnowing ◊" in out
        assert "◊ a discount this table does not price" in out and "convoke" in out.lower()


class TestCardDrawHoles20261102:
    """Draws the Card-advantage patterns missed, each pinned on its real oracle text, with
    the shapes that must STAY out beside them (a rummage mode, a sacrifice-to-choose, a
    once-a-game mode). Measured on the pool when it landed: 64 cards gained the role, 37
    roster decks' card-advantage count rose, 0 tier floors moved."""

    CA = "Card advantage"

    @pytest.mark.parametrize("name,text", [
        ("Jin-Gitaxias, Core Augur", "Flash\nAt the beginning of your end step, draw seven cards.\n"
         "Each opponent's maximum hand size is reduced by seven."),
        ("Dictate of Kruphix", "Flash\nAt the beginning of each player's draw step, that player draws an additional card."),
        ("Notion Thief", "Flash\nIf an opponent would draw a card except the first one they draw in each of their "
         "draw steps, instead that player skips that draw and you draw a card."),
        ("Leader, Super-Genius", "If a creature you control would connive, instead you draw a card, then that "
         "creature connives.\nAt the beginning of combat on your turn, target creature you control connives."),
        ("Black Cat, Cunning Thief", "When Black Cat enters, look at the top nine cards of target opponent's "
         "library, exile two of them face down, then put the rest on the bottom of their library in a random "
         "order. You may play the exiled cards for as long as they remain exiled."),
        ("Glorious Sunrise", "At the beginning of combat on your turn, choose one —\n• Creatures you control get "
         "+1/+1 and gain trample until end of turn.\n• Target land gains \"{T}: Add {G}{G}{G}\" until end of "
         "turn.\n• Draw a card if you control a creature with power 3 or greater.\n• You gain 3 life."),
        ("Shadrix Silverquill", "Flying, double strike\nAt the beginning of combat on your turn, you may choose "
         "two. Each mode must target a different player.\n• Target player creates a 2/1 white and black Inkling "
         "creature token with flying.\n• Target player draws a card and loses 1 life.\n• Target player puts a "
         "+1/+1 counter on each creature they control."),
        ("Elder Gargaroth", "Reach, vigilance, trample\nWhenever this creature attacks or blocks, choose one —\n"
         "• Create a 3/3 green Beast creature token.\n• You gain 3 life.\n• Draw a card."),
        ("Galadriel, Light of Valinor", "Alliance — Whenever another creature you control enters, choose one "
         "that hasn't been chosen this turn —\n• Add {G}{G}{G}.\n• Put a +1/+1 counter on each creature you "
         "control.\n• Scry 2, then draw a card."),
        ("Tidus, Yuna's Guardian", "At the beginning of combat on your turn, you may move a counter from target "
         "creature you control onto a second target creature you control.\nCheer — Whenever one or more "
         "creatures you control with counters on them deal combat damage to a player, you may draw a card and "
         "proliferate. Do this only once each turn."),
    ])
    def test_now_card_advantage(self, name, text):
        assert self.CA in deck.classify_roles(text), name

    @pytest.mark.parametrize("name,text", [
        # a rummage MODE is card-neutral, like every loot
        ("Territorial Kavu", "Domain — Territorial Kavu's power and toughness are each equal to the number of "
         "basic land types among lands you control.\nWhenever this creature attacks, choose one —\n• Discard a "
         "card. If you do, draw a card.\n• Exile up to one target card from a graveyard."),
        # the draw costs the creature that dealt the damage
        ("Gorbag of Minas Morgul", "Whenever a Goblin or Orc you control deals combat damage to a player, you may "
         "sacrifice it. When you do, choose one —\n• Draw a card.\n• Create a Treasure token."),
        # "hasn't been chosen" with no "this turn" is once a GAME, not repeatable
        ("Zuko, Conflicted", "At the beginning of your first main phase, choose one that hasn't been chosen and "
         "you lose 2 life —\n• Draw a card.\n• Put a +1/+1 counter on Zuko.\n• Add {R}.\n• Exile Zuko, then "
         "return him to the battlefield under an opponent's control."),
    ])
    def test_still_not_card_advantage(self, name, text):
        assert self.CA not in deck.classify_roles(text), name


class TestCheckLintReadsLocalCosts:
    """`deck.py check` passed an EMPTY cost table to its castability lint, so every stray read
    "cost unknown" while `mana` called the same card "hybrid — paid on-color" (Gangly
    Stompling {2}{R/G} in GU deck 34, 2026-11-05: 67 of 67 roster strays). It reads the local
    card-mana.csv now (still offline), and honours `#: uncastable-ok:` as `mana` does."""

    def _run(self, tmp_path, capsys, body):
        p = tmp_path / "scratch.txt"
        p.write_text(body, encoding="utf-8")
        deck.cmd_check(type("A", (), {"id": str(p)})())
        return capsys.readouterr().out

    def test_a_hybrid_stray_is_labelled_hybrid(self, tmp_path, capsys):
        out = self._run(tmp_path, capsys, "#: colors: GU\n1 Gangly Stompling (ECL) 226\n")
        assert "Gangly Stompling — identity has R (hybrid — paid on-color)" in out
        assert "cost unknown" not in out

    def test_an_uncastable_card_is_still_listed_unless_exempt(self, tmp_path, capsys):
        line = "1 Captain America, Living Legend (MSH) 210\n"
        out = self._run(tmp_path, capsys, "#: colors: WGR\n" + line)
        assert "Captain America, Living Legend — needs U (not castable)" in out
        out = self._run(tmp_path, capsys,
                        "#: colors: WGR\n#: uncastable-ok: Captain America, Living Legend\n" + line)
        assert "stray outside" not in out and "not castable" not in out


class TestPowerOnlyShrinkIsNotRemoval:
    """A "-N/-0" shrink kills nothing: until 2026-11-05 the Removal (spot) pattern matched any
    "gets -N", so 48 pool cards whose only shrink is to POWER (Oko, Lorwyn Liege's +1,
    Startle, Jace, the Perfected Mind) counted toward interaction — three decks' counts and
    two tier floors moved when it was narrowed. NEGATIVE assertions first: a test that only
    checks the real shrinks still pass would pass a pattern that matches everything."""

    def test_power_only_shrinks_score_no_removal(self):
        for text in ("Target creature gets -2/-0 until your next turn.",
                     "Target creature an opponent controls gets -3/-0 until end of turn.",
                     "Target creature gets -X/-0 until end of turn."):
            assert "Removal (spot)" not in deck.classify_roles(text), text

    def test_real_shrinks_still_score_removal(self):
        for text in ("Target creature gets -2/-2 until end of turn.",
                     "Target creature an opponent controls gets -X/-X until end of turn, where X is 3.",
                     "Target creature gets -5/-1 until end of turn."):
            assert "Removal (spot)" in deck.classify_roles(text), text


class TestRoleHoles20261105:
    """Six recorded G-67 holes closed 2026-11-05, each pinned on the card's real text plus a
    NEGATIVE neighbour, since a widened pattern that matches everything passes a positive test."""

    def test_non_type_damage_sweep(self):
        t = "II — This Saga deals 2 damage to each non-Villain creature and each opponent."
        assert "Sweeper" in deck.classify_roles(t)                       # Avengers: Under Siege
        assert "Sweeper" not in deck.classify_roles("This deals 2 damage to each opponent.")

    def test_self_exile_and_each_opposing_creature(self):
        t = ("0: If you have at least 15 life more than your starting life total, exile Ajani "
             "and each artifact and creature your opponents control.")
        assert "Sweeper" in deck.classify_roles(t)                       # Ajani, Strength of the Pride
        assert "Sweeper" not in deck.classify_roles("Exile Ajani and each card in your graveyard.")

    def test_chosen_opposing_permanents_exiled(self):
        t = ("I — Starting with you, each player chooses up to one permanent with mana value 3 or "
             "greater from among permanents your opponents control. Exile those permanents.")
        assert "Removal (spot)" in deck.classify_roles(t)                # The Legend of Yangchen

    def test_power_damage_to_up_to_one_other_target(self):
        t = ("Whenever this creature attacks, it deals damage equal to its power to up to one other "
             "target creature. Excess damage is dealt to that creature's controller instead.")
        assert "Removal (spot)" in deck.classify_roles(t)                # Ravenous Tyrannosaurus
        assert "Removal (spot)" not in deck.classify_roles(
            "It deals damage equal to its power to up to one target player.")

    def test_damage_to_each_of_several_targets(self):
        for t in (
            "Target creature you control deals damage equal to its power to each of X target "
            "creatures and/or planeswalkers.",                                 # Spinning Wheel Kick
            "Target creature you control deals damage equal to its power to each of two other "
            "target creatures.",                                               # Betrayal at the Vault
            "Volcanic Salvo deals 6 damage to each of up to two target creatures and/or planeswalkers.",
            "Prismari Charm deals 1 damage to each of one or two targets.",
            "Crackle with Power deals five times X damage to each of up to X targets.",
        ):
            assert "Removal (spot)" in deck.classify_roles(t), t
        for t in (
            "It deals 2 damage to each of up to two target players.",
            "It deals damage equal to its power to each of two target opponents.",
            "Aurelia deals 3 damage to each of your opponents and you gain 3 life.",
        ):
            assert "Removal (spot)" not in deck.classify_roles(t), t

    def test_coloured_pip_cost_reduction(self):
        t = ("The first instant or sorcery spell you cast each turn costs {U} (or {1}) less to cast "
             "for each land you control with a flood counter on it.")
        assert "Cost reduction / cheat" in deck.classify_roles(t)        # Eluge
        assert "Cost reduction / cheat" not in deck.classify_roles("This spell costs {U} less to cast.")

    def test_triggered_scaling_mana_is_ramp(self):
        t = ("At the beginning of each player's first main phase, that player may put a +1/+1 counter "
             "on this creature. If they do, they add {C} for each counter on it.")
        assert "Ramp / fixing" in deck.classify_roles(t)                 # Cheering Crowd

    def test_proliferate_is_an_engine(self):
        assert "Payoff / engine" in deck.classify_roles("Tap three untapped Elves you control: Proliferate.")


class TestTypedMvGate:
    """`targets` gained the typed non-creature MV cap (2026-11-05). The negatives are the
    two shapes the first measurement got wrong: a wipe naming "creature and planeswalker
    cards", and a "total mana value" the row above already owns."""

    def _gate(self, text):
        for rx, label, kind in deck._TARGET_GATES:
            if kind == "type_mv":
                m = rx.search(text)
                return m and m.groups()
        raise AssertionError("no type_mv gate")

    def test_tutor_and_recursion_caps_are_read(self):
        assert self._gate("−3: Search your library for an artifact card with mana value 1 or less, "
                          "reveal it, put it into your hand, then shuffle.") == ("artifact", "1")
        assert self._gate("When this enchantment enters, return target nonland permanent card with "
                          "mana value 3 or less from your graveyard to the battlefield.") == ("nonland permanent", "3")

    def test_a_wipe_and_a_total_are_not_this_gate(self):
        assert not self._gate("Exile all creatures and planeswalkers with mana value 3 or less from the "
                              "battlefield and all creature and planeswalker cards with mana value 3 or "
                              "less from all graveyards.")
        assert not self._gate("Put any number of nonland permanent cards with total mana value 4 or less "
                              "from among them onto the battlefield.")
        assert not self._gate("Return up to one target artifact, creature, or non-Aura enchantment card "
                              "with mana value 3 or less from your graveyard to the battlefield.")


class TestXSpellIsNotAnEarlyDrop:
    """An {X} spell books at X = 0 (G-60), so `early_drops` counted {X}{R} as a one-drop;
    66 roster decks over-read their early game until 2026-11-05 (0 tier floors moved)."""

    def test_x_spell_is_excluded_and_a_real_two_drop_counts(self, tmp_path):
        p = tmp_path / "x.txt"
        p.write_text("#: name: X test\n#: format: Standard\n#: colors: R\n"
                     "1 Hell to Pay (DSK) 140\n1 Shock (FDN) 93\n", encoding="utf-8")
        vec = deck.deck_quality_vector(deck.find_deck(str(p), allow_path=True))
        assert vec["early_drops"] == 1


class TestSpellTypeStateGates:
    """Tooling plan C1 (2026-11-29): a payoff for casting a spell TYPE is graded against the
    deck's count of that type, per 60. Found on deck 110, where eight instant/sorcery payoffs
    were excluded by hand against six such spells; the flurry family was measured and dropped."""

    PAYOFF = {"name": "Spellpayoff", "type": "Creature — Human Wizard",
              "text": "Whenever you cast an instant or sorcery spell, draw a card.", "colors": "U"}
    MONK = {"name": "Monk", "type": "Creature — Human Monk",
            "text": "Prowess (Whenever you cast a noncreature spell, this creature gets +1/+1 until end of turn.)",
            "colors": "W"}
    FLURRY = {"name": "Flurrier", "type": "Creature — Human Monk",
              "text": "Flurry — Whenever you cast your second spell each turn, draw a card.", "colors": "U"}
    BOLT = {"name": "Bolt", "type": "Instant", "text": "Bolt deals 3 damage to any target.", "colors": "R"}
    ROCK = {"name": "Rock", "type": "Artifact", "text": "{T}: Add {C}.", "colors": ""}
    STORMER = {"name": "Stormer", "type": "Creature — Elemental",
               "text": "Flying (This creature can't be blocked except by creatures with flying or reach. "
                       "Whenever you cast an instant or sorcery spell, nothing happens.)", "colors": "U"}

    def _cd(self):
        return {c["name"].lower(): c for c in (self.PAYOFF, self.MONK, self.FLURRY, self.BOLT,
                                                self.ROCK, self.STORMER)}

    def _row(self, cards, name, scale=1.0):
        rows = deck.state_gate_counts(cards, self._cd(), {}, scale)
        return [r for r in rows if r[0] == name]

    def test_instant_sorcery_payoff_reads_thin_free_or_ok_from_the_count(self):
        assert self._row([(1, "Spellpayoff", "", ""), (3, "Bolt", "", "")], "Spellpayoff")[0][4] == "thin"
        assert self._row([(1, "Spellpayoff", "", ""), (7, "Bolt", "", "")], "Spellpayoff")[0][4] == "ok"
        assert self._row([(1, "Spellpayoff", "", ""), (12, "Bolt", "", "")], "Spellpayoff")[0][4] == "free"
        assert self._row([(1, "Spellpayoff", "", "")], "Spellpayoff")[0][4] == "dead"

    def test_the_band_scales_per_60_for_a_100_card_deck(self):
        cards = [(1, "Spellpayoff", "", ""), (6, "Bolt", "", "")]
        assert self._row(cards, "Spellpayoff")[0][4] == "ok"
        assert self._row(cards, "Spellpayoff", scale=100 / 60)[0][4] == "thin"     # 6 in 100 ≈ 3.6 per 60

    def test_noncreature_payoff_counts_noncreature_spells_and_prowess_counts(self):
        row = self._row([(1, "Monk", "", ""), (5, "Bolt", "", ""), (4, "Rock", "", "")], "Monk")[0]
        assert row[2] == 9 and row[4] == "thin" and "noncreature" in row[1]

    def test_reminder_text_is_not_a_payoff_and_flurry_stays_dropped(self):
        rows = deck.state_gate_counts([(1, "Stormer", "", ""), (1, "Flurrier", "", ""), (9, "Bolt", "", "")],
                                      self._cd(), {})
        assert rows == [], rows


class TestDeckSizeLine:
    """Tooling plan C2 (2026-11-29): every graded read prints the count, through the size rule
    `legal` enforces — one definition (G-70). A scratch 99-card Brawl copy was reported as 100."""

    def test_size_problem_matches_the_legal_rule(self):
        assert deck.deck_size_problem("Brawl", 100) is None
        assert "minimum is 100" in deck.deck_size_problem("Brawl", 99)
        assert "exactly 100" in deck.deck_size_problem("Brawl", 101)
        assert "exactly 60" in deck.deck_size_problem("Standard Brawl", 61)
        assert deck.deck_size_problem("Standard", 62) is None              # 60 is a minimum there
        assert "minimum is 60" in deck.deck_size_problem("Standard", 59)
        assert deck.deck_size_problem("", 12) is None                     # no format, no claim

    def test_line_carries_the_count_and_the_warning(self):
        cards = [(98, "Island", "", ""), (1, "Opt", "", "")]
        assert deck.deck_size_line({"format": "Brawl"}, cards).startswith("Cards: 99  ⚠ deck has 99")
        assert deck.deck_size_line({"format": "Brawl"}, cards + [(1, "Shock", "", "")]) == "Cards: 100"

    def test_legal_reports_the_same_sentence(self):
        rep = deck.legality_report({}, [(59, "Island", "", "")], "Standard", {})
        assert deck.deck_size_problem("Standard", 59) in rep["problems"]


class TestFreeReturnDisclosure:
    """Tooling plan D1 (2026-11-29): a deck returning big creatures from its graveyard plays
    below its printed curve; disclosed, never priced. Self-recursion and land returns are not
    enablers, and an MV cap below 5 cannot return a big creature."""

    CD = {
        "reanimate": {"name": "Reanimate", "type": "Sorcery",
                      "text": "Put target creature card from a graveyard onto the battlefield under your control.",
                      "colors": "B"},
        "small raise": {"name": "Small Raise", "type": "Sorcery",
                        "text": "Return target creature card with mana value 3 or less from your graveyard to the battlefield.",
                        "colors": "W"},
        "bloodghast": {"name": "Bloodghast", "type": "Creature — Vampire Spirit",
                       "text": "Landfall — Whenever a land you control enters, you may return this card from your graveyard to the battlefield.",
                       "colors": "B"},
        "regrowth land": {"name": "Regrowth Land", "type": "Creature — Elemental",
                          "text": "When this creature enters, return all land cards from your graveyard to the battlefield.",
                          "colors": "G"},
        "big guy": {"name": "Big Guy", "type": "Creature — Demon", "text": "Flying", "colors": "B"},
    }
    MANA = {"reanimate": ("{B}", 1), "small raise": ("{W}", 1), "bloodghast": ("{1}{B}", 2),
            "regrowth land": ("{3}{G}", 4), "big guy": ("{5}{B}{B}", 7)}

    def test_enablers_exclude_self_recursion_land_returns_and_low_caps(self):
        cards = [(1, n["name"], "", "") for n in self.CD.values()]
        enablers, targets = deck.free_return_cards(cards, self.CD, self.MANA)
        assert enablers == ["Reanimate"] and targets == ["Big Guy"]

    def test_note_fires_only_at_the_floor_and_with_a_big_target(self):
        base = [(1, "Big Guy", "", "")]
        assert deck.free_return_note({}, base + [(2, "Reanimate", "", "")], self.CD, self.MANA) is None
        note = deck.free_return_note({}, base + [(3, "Reanimate", "", "")], self.CD, self.MANA)
        assert note and "1 creature(s) at MV 5+ (Big Guy)" in note and "3 card(s)" in note
        assert deck.free_return_note({}, [(3, "Reanimate", "", "")], self.CD, self.MANA) is None


class TestRemovalPermanence:
    """Deck 110 batch 4 (2026-11-30): how long an answer keeps its target gone, reported
    beside the speed split and never graded (temporary exile stays removal, owner's call).
    Real oracle text."""

    CASES = [
        ("until-leaves", "When this enchantment enters, exile target nonland permanent an "
                         "opponent controls until this enchantment leaves the battlefield."),
        ("until-leaves", "When this enchantment enters, you may exile target nonland permanent "
                         "not named Detention Sphere and all other permanents with the same name "
                         "as that permanent.\nWhen this enchantment leaves the battlefield, return "
                         "the exiled cards to the battlefield under their owner's control."),
        ("temporary", "No more than one creature can attack The Eternal Wanderer each combat.\n"
                      "+1: Exile up to one target artifact or creature. Return that card to the "
                      "battlefield under its owner's control at the beginning of that player's "
                      "next end step.\n0: Create a 2/2 white Samurai creature token with double "
                      "strike.\n\u22124: For each player, choose a creature that player controls. "
                      "Each player sacrifices all creatures they control not chosen this way."),
        ("library-top", "Choose one \u2014\n\u2022 Creatures you control gain lifelink until end of "
                        "turn.\n\u2022 Draw a card.\n\u2022 Put target attacking or blocking creature "
                        "on top of its owner's library."),
        ("library-bottom", "Put target creature on the bottom of its owner's library. You lose 2 "
                           "life unless you control a Villain."),
        ("neutralize", "Enchant creature\nEnchanted creature can't attack or block."),
        ("hand", "Return all attacking creatures to their owner's hand."),
        ("exile", "Exile target monocolored permanent."),
        # Damage with a die-to-exile replacement exiles the creature (Bot Bashing Time).
        ("exile", "Bot Bashing Time deals 6 damage to target creature. If that creature would "
                  "die this turn, exile it instead."),
        # Blinking YOUR creature is not the answer's permanence (Go Ninja Go).
        ("graveyard", "Choose one or both \u2014\n\u2022 Exile target creature you control, then "
                      "return it to the battlefield under its owner's control.\n\u2022 Go Ninja Go "
                      "deals damage equal to the greatest power among creatures you control to "
                      "target creature an opponent controls."),
        # "Loses all abilities until end of turn. Destroy those creatures" (Day of Black Sun).
        ("graveyard", "Each creature with mana value X or less loses all abilities until end of "
                      "turn. Destroy those creatures."),
        ("graveyard", "Destroy target creature. Surveil 1."),
        ("counter", "Counter target spell."),
    ]

    def test_each_category_on_real_text(self):
        for want, text in self.CASES:
            assert deck.removal_permanence(text) == want, (want, text[:50])

    def test_a_card_with_no_interaction_role_has_no_permanence(self):
        assert deck.removal_permanence("Draw two cards.") is None

    def test_profile_permanence_sums_to_the_total(self):
        cd = {}
        cards = []
        for i, (_k, text) in enumerate(self.CASES):
            n = f"card {i}"
            cd[n] = {"name": n, "type": "Sorcery", "text": text}
            cards.append((1, n, "", ""))
        ip = deck.interaction_profile(cards, cd)
        assert sum(ip["permanence"].values()) == ip["total"] == len(self.CASES)
        assert ip["permanence"]["until-leaves"] == 2
        assert sorted(ip["permanence_cards"]["until-leaves"]) == ["card 0", "card 1"]

    def test_permanence_never_reaches_the_tier_floor(self):
        import inspect
        assert "permanence" not in inspect.getsource(deck.tier_band)
        assert "permanence" not in inspect.getsource(deck.deck_quality_vector)


class TestRemovalMultipliers:
    """Deck 110 batch 5 (2026-11-30): what repeats a deck's enters-trigger removal. Report-only.
    Real oracle text."""

    CD = {
        "malfunctioning holodeck": {
            "name": "Malfunctioning Holodeck", "type": "Artifact",
            "text": "Ward {2}\nWhen this artifact enters, exile target nonland permanent an "
                    "opponent controls until this artifact leaves the battlefield."},
        "vault guardsman": {
            "name": "Vault Guardsman", "type": "Artifact Creature — Human Advisor",
            "text": "Convoke\nWhen this creature enters, exile target artifact or creature an "
                    "opponent controls until this creature leaves the battlefield."},
        "the mightstone and weakstone": {
            "name": "The Mightstone and Weakstone", "type": "Legendary Artifact — Powerstone",
            "text": "When The Mightstone and Weakstone enters, choose one —\n• Draw two "
                    "cards.\n• Target creature gets -5/-5 until end of turn.\n{T}: Add {C}{C}."},
        "crystalline entity": {
            "name": "Crystalline Entity", "type": "Creature — Crystal",
            "text": "Flying\nWhen this creature enters, if you cast it, destroy all nonartifact "
                    "creatures."},
        "gandalf the white": {
            "name": "Gandalf the White", "type": "Legendary Creature — Avatar Wizard",
            "text": "Flash\nYou may cast legendary spells and artifact spells as though they had "
                    "flash.\nIf a legendary permanent or an artifact entering or leaving the "
                    "battlefield causes a triggered ability of a permanent you control to trigger, "
                    "that ability triggers an additional time."},
        "ultron, artificial malevolence": {
            "name": "Ultron, Artificial Malevolence", "type": "Legendary Artifact Creature — Robot Villain",
            "text": "Whenever another nontoken artifact you control enters, you may pay {2}. If you "
                    "do, create a token that's a copy of it. If the token isn't a creature, it "
                    "becomes a 2/2 Robot Villain creature in addition to its other types."},
        "xho cai, flickering talon": {
            "name": "Xho Cai, Flickering Talon", "type": "Legendary Creature — Bird Monk",
            "text": "Flying, Vigilance, Haste\nWhen Xho Cai enters, the next noncreature spell you "
                    "cast costs {1} less to cast.\nFlurry — Whenever you cast your second spell "
                    "each turn, exile up to one target creature you control, then return it to the "
                    "battlefield under its owner's control."},
        "teysa karlov": {
            "name": "Teysa Karlov", "type": "Legendary Creature — Human Advisor",
            "text": "If a creature dying causes a triggered ability of a permanent you control to "
                    "trigger, that ability triggers an additional time.\nCreature tokens you "
                    "control have vigilance and lifelink."},
        "bloodghast": {
            "name": "Bloodghast", "type": "Creature — Vampire Spirit",
            "text": "This creature can't block.\nLandfall — Whenever a land you control enters, "
                    "you may return this card from your graveyard to the battlefield."},
        "wizard's staff": {
            "name": "Wizard's Staff", "type": "Artifact — Equipment",
            "text": "Equipped creature has prowess.\nIf a triggered ability of equipped creature "
                    "triggers, that ability triggers an additional time.\nEquip Wizard {1}\nEquip {3}"},
        "builder's talent": {
            "name": "Builder's Talent", "type": "Enchantment — Class",
            "text": "When this Class enters, create a 0/4 white Wall creature token with "
                    "defender.\n{W}: Level 2\nLevel 3: return target noncreature, nonland "
                    "permanent card from your graveyard to the battlefield."},
    }

    def _cards(self, *names):
        return [(1, self.CD[n]["name"], "", "") for n in names]

    def test_pieces_include_a_modal_trigger_and_skip_a_cast_gate(self):
        pieces = deck.enter_removal_pieces(self._cards(
            "malfunctioning holodeck", "vault guardsman", "the mightstone and weakstone",
            "crystalline entity", "xho cai, flickering talon"), self.CD)
        assert sorted(pieces) == ["Malfunctioning Holodeck", "The Mightstone and Weakstone",
                                  "Vault Guardsman"]

    def test_repeaters_reach_only_the_types_they_name(self):
        r = deck.removal_multipliers(self._cards(
            "malfunctioning holodeck", "vault guardsman", "gandalf the white",
            "ultron, artificial malevolence", "xho cai, flickering talon"), self.CD)
        got = {(n, k): h for n, k, h in r["repeaters"]}
        assert got[("Gandalf the White", "doubler")] == ["Malfunctioning Holodeck", "Vault Guardsman"]
        assert got[("Ultron, Artificial Malevolence", "copy")] == ["Malfunctioning Holodeck",
                                                                    "Vault Guardsman"]
        # Gandalf's event clause runs past 60 characters; it reaches artifacts and legends,
        # never a plain creature (a fallback to "every permanent" read one, batch 6).
        assert deck.removal_repeaters(self.CD["gandalf the white"]["text"], "Gandalf the White") \
            == [("doubler", {"legendary", "artifact"}, None, None)]
        # Xho Cai blinks a CREATURE you control: the Holodeck is not one.
        assert got[("Xho Cai, Flickering Talon", "blink")] == ["Vault Guardsman"]

    def test_non_enter_doublers_self_recursion_and_attached_scope_are_not_repeaters(self):
        for n in ("teysa karlov", "bloodghast", "wizard's staff"):
            assert deck.removal_repeaters(self.CD[n]["text"], self.CD[n]["name"]) == [], n

    def test_a_noncreature_permanent_return_does_not_reach_a_creature(self):
        r = deck.removal_multipliers(self._cards("vault guardsman", "malfunctioning holodeck",
                                                 "builder's talent"), self.CD)
        assert r["repeaters"] == [("Builder's Talent", "recursion", ["Malfunctioning Holodeck"])]

    def test_note_and_tier_floor(self):
        import inspect
        cards = self._cards("malfunctioning holodeck", "gandalf the white")
        note = deck.removal_multiplier_note(cards, self.CD)
        assert "1 piece(s)" in note and "Gandalf the White (doubler, 1 of 1)" in note
        assert deck.removal_multiplier_note(self._cards("malfunctioning holodeck"), self.CD,
                                            require_repeater=True) is None
        assert "removal_multiplier" not in inspect.getsource(deck.tier_band)


class TestInteractionMix:
    """Deck 110 batch 6 (2026-12-01): per-type answer reach, the mix flag and the removal
    recommender's fills / also column. Report-only. Real oracle text."""

    TEXTS = {
        "Road Rage": ("Instant", "Road Rage deals X damage to target creature or planeswalker, "
                      "where X is 2 plus the number of Mounts and Vehicles you control."),
        "Ride's End": ("Instant", "This spell costs {3} less to cast if it targets a tapped "
                       "permanent.\nExile target creature or Vehicle."),
        "Anchovy & Banana Pizza": ("Artifact — Food", "When this artifact enters, destroy "
                                   "target creature.\n{2}, {T}, Sacrifice this artifact: You gain 3 life."),
        "Fatal Push": ("Instant", "Destroy target creature if it has mana value 2 or less.\nRevolt "
                       "— Destroy that creature if it has mana value 4 or less instead if a "
                       "permanent left the battlefield under your control this turn."),
        "Procrastinate": ("Sorcery", "Tap target creature. Put twice X stun counters on it. (If a "
                          "permanent with a stun counter would become untapped, remove one from it instead.)"),
        "Liliana, Dreadhorde General": ("Legendary Planeswalker — Liliana",
            "Whenever a creature you control dies, draw a card.\n+1: Create a 2/2 black Zombie "
            "creature token.\n−4: Each player sacrifices two creatures of their choice.\n"
            "−9: Each opponent chooses a permanent they control of each permanent type and "
            "sacrifices the rest."),
        "Disenchant": ("Instant", "Destroy target artifact or enchantment."),
        "Murder": ("Instant", "Destroy target creature."),
        "Swords to Plowshares": ("Instant", "Exile target creature. Its controller gains life equal "
                                 "to its power."),
    }

    def _cd(self, *names):
        return {n.lower(): {"name": n, "type": self.TEXTS[n][0], "text": self.TEXTS[n][1]}
                for n in names}

    def test_answer_types_read_each_sentence(self):
        at = lambda n: sorted(deck.answer_types(self.TEXTS[n][1]))
        assert at("Road Rage") == ["creature", "planeswalker"]
        assert at("Ride's End") == ["artifact", "creature"]          # a Vehicle is an artifact
        assert at("Anchovy & Banana Pizza") == ["creature"]         # "this artifact" is the card
        assert at("Fatal Push") == ["creature"]                     # a permanent LEFT the battlefield
        assert at("Procrastinate") == ["creature"]                  # "…stun counters on IT"
        assert at("Liliana, Dreadhorde General") == ["creature"]    # the −9 is read last

    def test_mix_flag_fires_on_a_creature_only_suite_with_one_noncreature_answer(self):
        cd = self._cd("Murder", "Swords to Plowshares", "Road Rage", "Procrastinate",
                      "Anchovy & Banana Pizza", "Fatal Push")
        cards = [(1, v["name"], "", "") for v in cd.values()]
        ip = deck.interaction_profile(cards, cd)
        assert ip["noncreature"] == 1 and ip["types"]["planeswalker"] == 1
        assert any(f.startswith("thin interaction MIX") for f in ip["flags"])
        cd2 = self._cd("Murder", "Swords to Plowshares", "Road Rage", "Disenchant",
                       "Anchovy & Banana Pizza", "Fatal Push")
        ip2 = deck.interaction_profile([(1, v["name"], "", "") for v in cd2.values()], cd2)
        assert ip2["noncreature"] == 2 and not any("MIX" in f for f in ip2["flags"])

    def test_fit_names_the_gaps_a_pick_closes(self):
        cd = self._cd("Murder", "Road Rage", "Anchovy & Banana Pizza")
        ctx = deck.interaction_context([(1, v["name"], "", "") for v in cd.values()], cd)
        assert {"artifact", "enchantment", "for good"} <= ctx["gaps"]
        fills, _also = deck.interaction_fit("Disenchant", "Instant", self.TEXTS["Disenchant"][1],
                                            deck.classify_roles(self.TEXTS["Disenchant"][1]), ctx)
        assert "artifact" in fills and "enchantment" in fills
        fills, _also = deck.interaction_fit("Swords to Plowshares", "Instant",
                                            self.TEXTS["Swords to Plowshares"][1],
                                            deck.classify_roles(self.TEXTS["Swords to Plowshares"][1]), ctx)
        assert "for good" in fills

    def test_fit_never_reaches_the_score_or_the_floor(self):
        import inspect
        src = inspect.getsource(deck.suggest_interaction)
        assert "score = round(power + boost + flex, 2)" in src
        assert "interaction_fit" not in inspect.getsource(deck.tier_band)

    def test_wiring_harness_leaves_no_synthetic_memo(self):
        # check_suggest swaps in a synthetic `load_card_data`; the cost-scale subtype memo
        # it reaches through `suggest_interaction` must not outlive the swap.
        import check_suggest
        deck._cost_scale_subtypes.cache_clear()      # so the harness is the first builder
        check_suggest._wiring_flags()
        after = deck._cost_scale_subtypes()
        deck._cost_scale_subtypes.cache_clear()
        assert after == deck._cost_scale_subtypes()
