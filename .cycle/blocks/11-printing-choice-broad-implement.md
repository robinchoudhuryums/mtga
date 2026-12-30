---BROAD SCAN IMPLEMENTATION SUMMARY---
Findings implemented:
- P1: `card-printings.csv`, a stored list of every Arena printing, with its own builder
- P2: the integrity check, `resolve --check` / `--fix` and `wishlist --add` accept a real alternate printing and keep it
- P3: `deck.py printings` lists a card's printings; `deck.py set-printing` puts one in a deck
- P4: Builder "Use this art", carried by `builder.py apply` into the deck file
- P5: tests, CLAUDE.md G-65 / G-89, long-form docs, README, skills
Files modified: scripts/build_printings.py (new), card-printings.csv + card-printings.build (new),
scripts/deck.py, scripts/check_all.py, scripts/check_patterns.py, scripts/import_arena.py,
scripts/builder.py, scripts/builder_template.html, Makefile, tests/test_printings.py (new),
tests/test_builder.py, tests/test_builder_template.py, tests/test_ingest.py, tests/test_check_all.py,
tests/test_cli.py, tests/conftest.py, CLAUDE.md, README.md, docs/gotchas.md, docs/cycle-config.md,
docs/systems-map.md, .claude/commands/{apply-changes,pile-analysis,refresh}.md

CHANGES:
P1 | build_printings.py, Makefile, check_all.py | 21,565 printings of 16,466 cards; three date slices fetched side by side (72 s); reused for 30 days unless the pool holds a newer card; refuses an empty, half-size or wrong-schema write; the `make refresh` chain is 7 steps now. INV-03 checks its columns; an absent file only warns.
P2 | deck.py known_printings | reads the list as a third source and is memoized (it was re-read per deck). `--fix` is unchanged: it only touches a line that function rejects.
P3 | deck.py | two commands; the fields are copied from the list, never from what was typed; one bad choice writes none of the batch; `.bak`, total re-checked, no recommendations row.
P4 | builder.py, builder_template.html | `art: {deck key: "SET NUMBER"}` on a board record, pending until the deck line names it; plan / apply / hold / cleanup / log / Copy as text / Tell Claude all carry it. The deck-card pane in Compare gained the artwork list, which it never had.
P4 (ingest guard) | import_arena.py merge | touched because the feature would otherwise corrupt owned counts: importing a deck that names an alternate art added a second library row, so a card owned once read as 2. Such a line now adds only the copies the total is short of.

TEST RESULTS: check_all: all invariants hold (5 soft warnings, all there before). Full suite: exit code 0. New: 19 printing tests, 4 ingest, 2 Builder round trips, 2 board-page.
Regression scenarios: 2 (deck commands) PASS for the new commands; 3 (refresh) NOT RUN end to end, only the new step; 25 (Builder pages) walked by script on deck 129's board at 1300 and 390 px, choose / copy / undo, 0 page errors; the rest NOT APPLICABLE.
REGRESSION RISKS: the ingest guard can under-count a card genuinely opened in a second printing and imported from a deck list, which is the lower bound that route already promises (`import_collection.py` sets exact counts). A printing Scryfall stops listing stays accepted for up to 30 days.
INVARIANTS AT RISK: INV-03 and INV-04 widened on purpose; an unknown set code is still a hard failure.
NET SCORE: 1 − 1 = 0 (the ingest over-count was reachable before this; the new failure mode is the under-count above). The rest is a new capability, not a fix.

OPERATOR ACTIONS / DEPLOY:
- Import one deck with a chosen artwork into Arena and confirm the art shows | BLOCKS DEPLOY: N
Deploy: the Pages job rebuilds the dashboard and Builder pages on the next merge to main.

FOLLOW-ON ITEMS:
- `deck.py sync` keeps the stored line's printing, so art chosen in Arena and pasted back is not adopted.
- `reconcile_crafts.py` still adds a row per printing; right for a craft, wrong if it is fed a deck list.
- 13 owned cards are held under two or more printings and may already be over-counted; a collection export settles it.
- G-22's swap count has drifted (2826 in the rule, 3128 live); pre-existing.

DOCUMENTATION UPDATES NEEDED:
- None (done here)
---END BROAD SCAN IMPLEMENTATION SUMMARY---
