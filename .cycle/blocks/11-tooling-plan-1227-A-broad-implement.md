---BROAD SCAN IMPLEMENTATION SUMMARY---
Findings implemented:
- A1: `deck._printing_of` re-read the whole card pool on every lookup
- A2: the test suite ran one test at a time
- A3: the repo-data guard (G-88) was written for one process
- A4: the second-slowest test repeated the same work for every deck

Files modified: scripts/deck.py, tests/conftest.py, tests/test_deck.py,
tests/test_conftest_data_guard.py (new), requirements-dev.txt, Makefile,
scripts/session_check.sh, .github/workflows/tests.yml, CLAUDE.md, README.md,
docs/cycle-config.md, docs/gotchas.md

CHANGES:
A1 | scripts/deck.py | One memoized name index per file (`_library_printings`, `_pool_printings`),
   keyed on the full name and the front face, keeping every row; `_pool_rows_for` is gone.
   `role_coverage_flags`' text matching is memoized per text (`_text_cues`).
A2 | requirements-dev.txt, Makefile, tests.yml, session_check.sh | pytest-xdist,
   `-n auto --dist loadfile`; the hook runs in sequence when the plugin is absent.
A3 | tests/conftest.py, tests/test_conftest_data_guard.py | Only the controller fingerprints.
A4 | scripts/deck.py | `_pool_rotation_index` memoized (legality sets frozen); `multiplier_axes`
   and `artifact_payoff` memoized per text.

TEST RESULTS: passed. 2548 passed, 1 skipped (the same skip as before) in 86 s; check_all: all
invariants hold. Full suite, 4 cores: about 9 min -> 4 min 14 s with workers alone -> 77-86 s.
Evidence that behaviour is unchanged: `_printing_of` identical on 4,939 names (every two-faced
card and every card owned in more than one printing, plus 3,500 others); 21 command outputs
byte-identical before and after (suggest --interaction / --lands and stats on five decks,
suggest-homes on three cards, rotation, audit, swap --package). The guard test fails with the
controller check removed.
REGRESSION RISKS: a new caller that mutates `_pool_rotation_index()`'s dict would now change it
for everyone (G-71); its sets are frozen and no current caller does. Tests that share a file on
disk outside tmp_path could now collide; none does today.
INVARIANTS AT RISK: None
NET SCORE: 1 - 0 = 1 (A1 slowed every swap, package preview and swap-board build; A2 to A4 are
developer speed)

OPERATOR ACTIONS / DEPLOY:
- None
Deploy: N/A for the page (no presentation file changed); Pages rebuilds on merge as usual.

FOLLOW-ON ITEMS:
- The three slowest tests left are roster-wide sweeps (43 s, 20 s, 19 s under load).
- Figure drift and the eight due write-ups are batch E.

DOCUMENTATION UPDATES NEEDED:
- None (done in this change)
---END BROAD SCAN IMPLEMENTATION SUMMARY---
