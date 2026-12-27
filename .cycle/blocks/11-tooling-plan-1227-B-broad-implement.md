---BROAD SCAN IMPLEMENTATION SUMMARY---
Findings implemented:
- B1: a split card pasted as `Crime /// Punishment` became a second library row for a card already owned
- B2: fetch lands that can run out of lands to find were credited in full with no warning
- B3: the `backup` keyword was not mapped to a theme

Files modified: scripts/import_arena.py, scripts/import_collection.py, scripts/wishlist.py,
scripts/sheets_sync.py, scripts/app.py, scripts/validate.py, scripts/deck.py,
scripts/tag_synergies.py, scripts/keyword_baseline.txt, card-library.csv, card-mana.csv,
card-pool.csv, card-pool.build, gallery.html, dashboard.html, tests/test_ingest.py,
tests/test_validate.py, tests/test_wishlist.py, tests/test_sheets_sync.py,
tests/test_app_editor.py, tests/test_deck_models.py, CLAUDE.md, README.md, ROADMAP.md,
docs/gotchas.md

CHANGES:
B1 | import_arena, import_collection, wishlist, sheets_sync, app, validate | Names pass through
   `lib.normalize_card_name` where they enter; INV-01's duplicate key is built from the
   normalised name. The duplicate `Crime /// Punishment` (OTP) 39 row and its blank mana row
   were removed; `Crime` keeps quantity 1.
B2 | scripts/deck.py | `fetch_target_pressure`: a `consistency` line naming each fetch whose
   targets are no more than the fetches sharing them, and `⚠N fetches` on a crowded
   `suggest --lands` pick. No score or source count changes.
B3 | tag_synergies.py, keyword_baseline.txt | `backup` -> `counters`; pool and library re-derived.

TEST RESULTS: passed. Full suite green (1 skipped: the editor file, which needs Flask and passes
in a separate environment); check_all: all invariants hold.
Watched failing first: 13 new or extended tests (a 14th, `SP//dr`, is a control that passed
throughout), and INV-01 on the live
row (row 4449 a duplicate of row 2054). The editor test ran only after its fix (Flask lives in a
separate environment here); its file passes, 33 tests.
Roster diff for B3, 163 decks: 1 pool tag (Doomskar Warrior), 0 tier floors, 0 `cuts` outputs.
B2 fires on 5 of the 38 decks running a true fetch: 84, 98, 100, 107, 110.
REGRESSION RISKS: `verify_ingest`, `reconcile_crafts` and `deck.py sync` read through
`import_arena.parse` and now see two-slash names; each joins on the front name, so their matches
are unchanged. A bare `//` inside a name (SP//dr) is preserved and tested.
INVARIANTS AT RISK: INV-01 is stricter (it can now fail on a row it used to pass); INV-02 held.
NET SCORE: 1 - 0 = 1 (B1 had already fired; B2 is advice; B3 affects no deck today)

OPERATOR ACTIONS / DEPLOY:
- None
Deploy: `.github/workflows/pages.yml` rebuilds the dashboard on the next merge to main.

FOLLOW-ON ITEMS:
- Figure drift (8) and the 8 due write-ups remain batch E.

DOCUMENTATION UPDATES NEEDED:
- None (done in this change)
---END BROAD SCAN IMPLEMENTATION SUMMARY---
