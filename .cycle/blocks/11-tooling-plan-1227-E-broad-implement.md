---BROAD SCAN IMPLEMENTATION SUMMARY---
Findings implemented: tooling plan 2026-12-27, batch E (item 7)
- E1: finished write-ups folded into their decks' notes and deleted (nine, not eight: deck 119's came due meanwhile)
- E2: the eight drifted roster figures in CLAUDE.md updated, and given a drift tolerance
- E3: NEXT-SESSION.md, ROADMAP.md, STATE.md and docs/systems-map.md brought current
- E4: the plan and the land-planner prototype deleted
Files modified: decks/111 to 119 (`#:` header lines only), scripts/check_docs.py, tests/test_check_docs.py, CLAUDE.md, ROADMAP.md, docs/cycle-config.md, docs/systems-map.md, .cycle/NEXT-SESSION.md, .cycle/STATE.md, .cycle/HISTORY.md, dashboard.html (rebuilt). Deleted: nine .cycle/*-analysis.md, .cycle/tooling-plan-2026-12-27.md, .cycle/land-planner-prototype/ (all recoverable from git)

CHANGES:
E1 | decks/111-119/deck.txt | One dated "Lasting rules" note and one "Open:" note each. Every open swap was checked against the live list first, so questions a later round had answered were not carried over. Pointers to the deleted files removed. No card line changed (asserted by the script).
E1 | .cycle/*-analysis.md | Nine deleted; `cycle_docs.py --due` now lists none. Boards untouched. Two claims were dropped or corrected on reading the card text: Kari Zev's token does not conflict with Ragavan, and earthbent lands DO return from exile.
E2 | CLAUDE.md | A 113 / B 45 / C 3, top band 70%; board power median 63 and unknown-power creatures 98 of 161; nonland sources 125 of 161.
E2 | scripts/check_docs.py | `_DRIFT_TOLERANCE`: roster counts 10%, medians and shares 5%. New entry "G-86 unknown-power share %", so two counts drifting apart still warns. C band, pool counts and constants stay exact.
E2 | tests/test_check_docs.py | Four new tests; the pinned set of tolerant labels widened.
E3 | .cycle/NEXT-SESSION.md, HISTORY.md | New 2026-12-28 stamp (decks 120-124, Brawl names, land rounds, this plan, the owner's open calls). Stamps from 2026-11-29 to 12-01 moved verbatim to HISTORY.md.
E3 | ROADMAP.md, docs/systems-map.md | Header figures re-measured; December's closed items and this plan's output listed.
E4 | docs/cycle-config.md | C-01 records why the tolerance exists.

TEST RESULTS: passed. Full pytest suite, the editor tests, and check_all ("All invariants hold"). Soft warnings 12 to 3.
REGRESSION RISKS: `figure_drift` is read only by check_all's soft sweep and check_docs. A roster figure may now sit up to 10% (5% for shares) stale without a warning. `land_keep_reason` reads deck notes for "kept"/"keep"; the new notes were checked against its pattern and none match.
INVARIANTS AT RISK: None (INV-04 re-checked; deck card lines unchanged)
NET SCORE: 2 production fixes (both warnings fired every session) − 1 new failure mode (documented tolerance can hide small drift) = 1

OPERATOR ACTIONS / DEPLOY:
- Full collection export from a tracker app, for `import_collection.py` | BLOCKS DEPLOY: N
Deploy: Presentation: the Pages workflow publishes the rebuilt dashboard on merge to `main`

FOLLOW-ON ITEMS:
- `parse_matches.py --report` crashes with a ValueError in `_print_manual_axes` once a play or draw side has 20 games: a literal `%` inside an f-string that is then `%`-formatted. The per-deck and pooled tables print first. No test covers a side at or over the sample floor.
- Deck 34's `#: archetype:` line says changelings grow under Diligent Zookeeper; its own notes say it skips them.
- Carried from D: paid-search lands (deck 89) read slightly high in the land simulation; `lands --all` over the full roster is untimed.

DOCUMENTATION UPDATES NEEDED:
- None (the /sync-docs pass was part of this batch)
---END BROAD SCAN IMPLEMENTATION SUMMARY---
