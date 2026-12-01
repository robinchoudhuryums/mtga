---BROAD SCAN IMPLEMENTATION SUMMARY---
Findings implemented: F1 pile-first boards — option 1 (seed deck), chosen by the owner after the batch-F audit
Files modified: scripts/builder.py, scripts/builder_template.html, tests/test_builder.py, CLAUDE.md, docs/gotchas.md, README.md, .claude/commands/pile-analysis.md, .claude/commands/draft-deck.md, .cycle/STATE.md, .cycle/NEXT-SESSION.md, .cycle/tooling-plan-2026-11.md (deleted — plan complete)

CHANGES:
F1 | scripts/builder.py | `new --seed [--format --colors --commander --seed-key --seed-label]`: `write_seed` writes `builds/<slug>/seed.txt` (`#: status: placeholder`, the commander's line from `deck.py resolve`), stored as deck `{key S, id <repo-relative path>, seed: true}`; `--decks` is no longer required (a build with neither is refused). `deck_ref` resolves a repo-relative path. `attach <slug> <key> <id>` replaces a seed with a roster deck under the same key (refuses a non-seed key, a scratch path, a deck already in the build), deletes the seed file, leaves reasons' `graded_at` on the seed. `apply` and `picks` skip a seed deck with a message. The live deck record carries `seed`.
F1 | scripts/builder_template.html | a seed deck's panel says "Seed deck — a placeholder until the deck is drafted…", and hides the floor (summary line and stats row), the tier-gap line and the Arena import; interaction, card advantage, curve and "N to add" stay as the draft's running total.
F1 | tests/test_builder.py | `TestSeedDeck` (7 tests).
F1 | docs | G-89 rule (+1 sentence; two evidence clauses moved to the long form for the word cap), G-89 long form, README example, /pile-analysis Stage 0 (start on a seed), /draft-deck Stage 6 (attach).

Checked by hand: a throwaway seed build rendered for Pages and loaded headless with no page errors (screenshot read); attach then a second attach (refused); the throwaway build deleted.

TEST RESULTS: full pytest suite passed; check_all OK, 25 soft (unchanged); check_docs OK.
REGRESSION RISKS: `new` without `--decks` used to be an argparse error and is now a BuildError naming --seed. A seed build in builds/ is published by `builder.py site` like any other (intended).
INVARIANTS AT RISK: None — seed files live under builds/, not decks/, so INV-04 and roster views never see them; the status header excludes them as well.
NET SCORE: 1 production fix (fired this month: deck 110 had to exist before the Vraska board) − 0 new failure modes = 1

OPERATOR ACTIONS / DEPLOY:
- None | BLOCKS DEPLOY: N
Deploy: Presentation — the Pages job rebuilds the Builder pages on merge to main.

FOLLOW-ON ITEMS:
- Scenario 25 could gain a seed-board step (perceptual: the Seed deck panel in both themes).
- docs/systems-map.md §5c still lists only `new --decks`.

DOCUMENTATION UPDATES NEEDED:
- systems-map §5c row (minor).
---END BROAD SCAN IMPLEMENTATION SUMMARY---
