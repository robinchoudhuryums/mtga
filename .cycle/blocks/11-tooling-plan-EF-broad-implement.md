---BROAD SCAN IMPLEMENTATION SUMMARY---
Findings implemented: E1 removal upgrade path in the needs lane; E2 blink enter-value lane (+ the G-42 counter-reset warning); F1 STOPPED after its audit (scope larger than a batch — reported, owner decision needed)
Files modified: scripts/deck.py, scripts/check_patterns.py, tests/test_deck_models.py, CLAUDE.md, docs/gotchas.md, .cycle/tooling-plan-2026-11.md, .cycle/STATE.md

CHANGES:
E1 | scripts/deck.py | `interaction_traits` (mv, fast, wide, unconditional; speed/scope read as `interaction_profile` reads them, conditions from new `_INT_CONDITIONAL_RE` + `_int_scaling`), `weakest_interaction`, `upgrade_axes`; `_needs_lane_rows(…, mana=, card_mv=)` admits up to `_UPGRADE_MAX_ROWS`=2 decks the need ranking left out when the card strictly beats the deck's weakest answer on ≥ `_UPGRADE_MIN_AXES`=2 of four axes (owner's bar), labelled `[upgrade: replaces X — MV, speed]`, role-player, the cut hint naming X; the seats come from the END of the need ranking so the lane stays at 5 rows. Only INSTANT/SORCERY spot removal or counters are replaced or replacements (creatures, planeswalkers, engines and sweepers were measured as wrong "weakest answers" first).
E1 | scripts/deck.py | `_NONCREATURE_ANSWER_CUES` +2: colour-scoped permanent ("exile target monocolored permanent") and an edict naming a noncreature type. 14 pool interaction cards newly wide (all real reach); 4 roster decks' noncreature count rose (100, 101, 37, 37a); 0 profile flags changed; 0 tier floors (report-only profile).
E2 | scripts/deck.py | `blink_enter_value` ('own' creature ETB / 'others' enter payoff), `blink_resets_counters`, `own_blink_count` (the tagger's `_blink` run on card TEXT, K-04); `_LANE_CALIB["blink effects"] = (6, 9)` from the roster (147 decks, 44 nonzero, p75 2 / p90 6 / max 11); `resource_lane_hits(…, card_name=)` and a blink overlay in `cmd_suggest_homes` (tangential → role-player; KEY only for an 'others' payoff at the key). A card entering with counters on itself in a blink deck prints `[⚠ N blink effects reset its counters]` instead (G-42 inverse; Mikaeus).
E1/E2 | scripts/check_patterns.py | registered `_INT_CONDITIONAL_RE`, `_BLINK_OWN_ETB_RE`, `_BLINK_OTHERS_RE`, `_BLINK_SELF_COUNTERS_RE`.
E1/E2 | tests/test_deck_models.py | `TestRemovalUpgradeAndBlinkLanes` (8 tests).
E1/E2 | CLAUDE.md, docs/gotchas.md | G-31 residuals marked closed; long form carries the measurements.
F1 | — | Audit only. builder_template.html: 13 single-deck-key (K1) uses, 41 single-deck (ONE) branches, 54 `DECKS[...]` lookups, 41 `DK.` iterations, 9 `CMP.deck` reads, 10 `LIVE[` reads; builder.py ~25 deck-dependent sites and `new_build` raises "a build needs at least one deck". Every pick is keyed per deck, so a deckless board could hold no marks at all. Stopped per the rule; options reported.

Measured on G-31's 101-card test set (scratchpad harness): new-home rows 1772 → 1773, KEY 168 → 170, role-player 648 → 659, cards KEY-saturated 0 → 0, known homes 8 → 9 of 16 (Deanna Troi → 95 now KEY; Mikaeus → 95 stays out, correctly — a blinked Mikaeus has X = 0). Sheoldred's Edict's upgrade seats: 104 (over Karai's Technique) and 109 (over Come Back Wrong), three axes each; 87/92 qualify on two axes and are outranked; 98's weakest (Ojutai's Command) is beaten on MV only.

TEST RESULTS: full pytest suite passed; check_all OK, 25 soft (unchanged). Two hard failures during the run were this batch's own and fixed (dead-pattern on the self-counters regex, which accepted only `~`; the G-31 bullet at 316 words).
REGRESSION RISKS: suggest-homes output changes for removal and ETB/enter-payoff cards (new rows, new labels); `interaction_profile`'s noncreature figure rose in 4 decks (report-only; the dashboard shows it after the next rebuild). The upgrade path counts a 2-up/2-down sidegrade as qualifying, literally per the owner's bar — the label names the axes won.
INVARIANTS AT RISK: None (no data or deck file written).
NET SCORE: 2 production fixes (E1, E2 — both fired this month: Sheoldred's Edict and Deanna Troi homes were hand-found) + 1 (the scope cue hole, fired on Vanishing Verse) − 0 new failure modes = 3

OPERATOR ACTIONS / DEPLOY:
- Owner decision on F1 (pile-first boards) before any build | BLOCKS DEPLOY: N
Deploy: Presentation — the Pages job rebuilds the dashboard on merge to main (no template change this batch).

FOLLOW-ON ITEMS:
- F1 options: (a) a seed-deck board — `builder.py new <slug>` with a `builds/<slug>/seed.txt` deck (deck_ref already accepts a path), the cheapest route; (b) a true deckless mode — every pick is per deck, so the mark model needs a deck-less key, ~180 template sites; (c) leave as is.
- The upgrade path reads only instants/sorceries; an O-Ring-style enchantment answer is neither replaced nor a replacement (conservative by construction).
- Pre-existing figure drift (G-86/G-35 roster 141 → 147, G-35 107 → 112, G-22 2238 → 2488) — /sync-docs.

DOCUMENTATION UPDATES NEEDED:
- None beyond the G-31 edits made here; figure drift above is pre-existing.
---END BROAD SCAN IMPLEMENTATION SUMMARY---
