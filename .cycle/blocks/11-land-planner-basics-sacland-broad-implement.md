---BROAD SCAN IMPLEMENTATION SUMMARY---
Findings implemented:
- LP-1 (basics): the land planner counted a card that searches for basics as one search however often it can search, skipped the check in a deck with no fetch land, let an added basic fetch outnumber the basics, and never mentioned cards that need a basic in play.
- LP-2 (sac-lands): the planner swapped self-sacrificing lands for ordinary ones in decks built on landfall or on lands in the graveyard.
Files modified: scripts/deck.py, scripts/check_patterns.py, tests/test_land_planner.py, CLAUDE.md (G-90), docs/gotchas.md (G-90), .claude/commands/tune-deck.md

CHANGES:
LP-1 | scripts/deck.py | `basic_search_count` (printed number; 3 for "up to X"; 5 for a card that can search repeatedly), `basic_shortage`, a "counts basic lands" keep reason (Phylath), a `Basics:` line in the plan
LP-2 | scripts/deck.py | `sac_why` in `land_keep_context` (three payoffs, or the commander), `_LP_LAND_YARD_RE`, `_weak_slots`; such a land is swapped only for another
Both | scripts/deck.py | `land_swap_refused`, one pair-level rule read by the plan search, `land_fit`, `land_single_gains` and `spell_land_groups`

TEST RESULTS: passed — full pytest suite rc 0; check_all "integrity: OK" (soft warnings only, none new)
REGRESSION RISKS: plans for landfall and graveyard-land decks gain fewer points on paper (15 decks replanned: 119 +3.9 → +0.5, 89 +3.5 → +1.3, 105 +1.3 → none, 123 +3.6 → +2.0, 88 +2.1 → +1.3); that is the intent, and `--allow-cut` lifts the rule per land
INVARIANTS AT RISK: None (the planner writes nothing; no scoring function or tier floor reads it)
NET SCORE: 2 − 0 = 2

OPERATOR ACTIONS / DEPLOY:
- None
Deploy: N/A for the planner. The deck swaps made in the same session reach the dashboard through pages.yml on the next push to main.

FOLLOW-ON ITEMS:
- A fetch land REPLAYED from the graveyard counts as one search; a search for one basic type (Koth's Mountain) is met by any basic
- `swap --package` prints no basics or sac-land note, so a hand-made package still skips these checks

DOCUMENTATION UPDATES NEEDED:
- None (done in the same change)
---END BROAD SCAN IMPLEMENTATION SUMMARY---
