---BROAD SCAN IMPLEMENTATION SUMMARY---
Findings implemented:
- B4.1 An "if you do" loot ("you may draw a card. If you do, discard a card"; the rummage "discard a card. If you do, draw a card") scored as card advantage
- B4.2 A planeswalker ultimate's emblem (loyalty −6 or more) counted toward interaction and card advantage
- B4.3 Removal PERMANENCE split added to the interaction profile (report-only, owner's call that temporary exile stays removal)

Files modified: scripts/deck.py, scripts/check_patterns.py, tests/test_deck.py, CLAUDE.md (G-24, K-12),
docs/gotchas.md (G-24, K-12 long forms), dashboard.html (postedit), decks/10, 26b, 45a (tier + #~ note),
47, 48, 48a, 75-historic-brawl, 81, 82, 95 (tier prose re-grounded), .cycle/deck110-tooling-plan.md,
.cycle/STATE.md

CHANGES:
B4.1 | scripts/deck.py | `_LOOT_RE` gains the if-you-do pair, equal counts only: "draw a card. if you do, discard a card" and "(?<!or )discard a card. if you do, draw a card". Pool: 31 draw-first and the discard-first rummages read; "discard a card. If you do, draw TWO" (Bitter Reunion) stays advantage, and Chandra, Spark Hunter's "sacrifice an artifact OR discard a card" +2 stays advantage (a token converted to a card). Roster: Jeskai Ascendancy, Rook Turret lost card advantage.
B4.2 | scripts/deck.py | `_ULTIMATE_EMBLEM_RE` (a −6+ line granting an emblem); `_classify_roles_uncached` re-tests the floor roles (`_EMBLEM_GATED_ROLES` = interaction + card advantage) without the quoted emblem and drops what nothing else carries; added to the memo's table identity. `role_coverage_flags` strips the same text so the emblem does not return as a "possible under-count". Pool: Chandra, Spark Hunter and Karn, Living Legacy lost removal, Jace, Unraveler lost its counter, seven emblems lost card advantage; Gideon, Ally of Zendikar's −4 stays.
B4.3 | scripts/deck.py, scripts/check_patterns.py | `removal_permanence(text)` → temporary / until-leaves / hand / library-top / library-bottom / neutralize / exile / graveyard / counter / unread, first match in `_PERMANENCE_ORDER`; `_PERMANENCE_SKIP_RE` drops a graveyard-CARD target sentence and an own-creature blink. `interaction_profile` returns `permanence` and `permanence_cards`; `stats` prints the split and names the undoable pieces with what undoes them. Precision measured on the roster's 566 interaction cards: every non-graveyard row, every graveyard row without a destroy/damage cue and a random 45 of the rest read (325 cards), 5 misreads, all multi-mode cards; 9 first-draft misreads fixed before landing. Deck 110: 8 graveyard / 3 until-leaves / 1 temporary — the plan's "most is until-leaves" was wrong.

ROSTER DIFF (147 decks): 16 decks changed; interaction down in 11 (Chandra, Spark Hunter each time), card advantage down in 7; ONE tier floor moved: deck 48 A→B (claimed B; owner approved before landing). Deck 110 interaction 12 / card advantage 18, still A at 100 cards. Ten decks' quoted figures re-grounded; deck 48's prose rewritten (its floor now meets its letter).

TEST RESULTS: full pytest suite passed (exit 0); check_all OK, 25 soft (unchanged); check_patterns 482 live; check_docs OK. 8 new tests (loot shapes, cheap vs ultimate emblem, coverage audit, every permanence category on real text, profile sums, never in tier_band/quality vector).
REGRESSION RISKS: `interaction_profile` gains two keys (only `cmd_stats` reads them). `classify_roles` memo key now includes `_ULTIMATE_EMBLEM_RE`. Role counts go down for 16 decks; the zero-role baseline did not change (Karn, Living Legacy is in no deck).
INVARIANTS AT RISK: None (no canonical CSV written; deck files edited only in `#:`/`#~` prose).
NET SCORE: 3 − 1 = 2 (new failure mode: a multi-mode card's permanence follows the first matching shape, not its main mode — 5 of 325 measured, documented in G-24's long form).

OPERATOR ACTIONS / DEPLOY:
- None
Deploy: Presentation — `.github/workflows/pages.yml` rebuilds and publishes the dashboard on the next push to `main` (dashboard.html was rebuilt by `make postedit`).

FOLLOW-ON ITEMS:
- School Daze's "Fight Crime" mode NAME reads as a fight, so it carries Removal beside its Counter (no count change; a role-pattern false positive).
- Deck 95's tier prose says cutting an interaction piece drops its floor to B; at interaction 13 against a scaled line of 12 that was already false before this batch.
- Batches 5 (removal-multiplier disclosure) and 6 (`Also` column) of the plan; the four redundant hidden marks on the vraska board; G-35 / G-22 figure drift.

DOCUMENTATION UPDATES NEEDED:
- None beyond what this run made (G-24, K-12 in CLAUDE.md and docs/gotchas.md).
---END BROAD SCAN IMPLEMENTATION SUMMARY---
