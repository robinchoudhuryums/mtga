---BROAD SCAN IMPLEMENTATION SUMMARY---
Findings implemented: Batch D of `.cycle/tooling-plan-2026-12.md` (finding #5 — working docs with no terminal step)
- D1: a machine-readable first line on every working doc; all 34 migrated
- D2: `scripts/cycle_docs.py` (list by state/age/deck, `--due`) + a soft `check_all` sweep
- D3: CLAUDE.md's hand-kept doc list replaced by the command; NEXT-SESSION.md split (1,238 → ~70 lines) with a soft size check
Files modified: scripts/cycle_docs.py (new), scripts/check_all.py, CLAUDE.md, .claude/commands/pile-analysis.md, .cycle/*-analysis.md (34, first line added; calix's prose status corrected), .cycle/NEXT-SESSION.md, .cycle/HISTORY.md, tests/test_cycle_docs.py (new)

CHANGES:
D1 | .cycle/*-analysis.md, .claude/commands/pile-analysis.md | First line `<!-- status: OPEN|AWAITING-OWNER|DRAFTED|DONE deck=<ids> since=<date> -->` (an HTML comment, so the rendered doc is unchanged). States assigned from each doc's prose Status line, git date and the owner's board closures: 5 OPEN, 6 AWAITING-OWNER, 13 DRAFTED, 10 DONE (the ten whose boards the owner closed today: abzan-toughness/hamza, dark-leo, feather, graha, isshin, jodah, kellan, rocco, sultai, vivi). calix's prose said IN PROGRESS for deck 117 — corrected to DRAFTED. The pile-analysis skeleton starts with the line, and Stage 6.3 says to keep it current.
D2 | scripts/cycle_docs.py, scripts/check_all.py | `rows` / `is_due` / `sweep`. Due = DONE (any age) or DRAFTED older than 14 days. `check_all.cycle_docs_soft()` adds up to three soft lines: docs due (now 14), docs with no readable status (now 0), NEXT-SESSION.md over 400 lines. Reached by check_all (module) and `/pile-analysis` (a real `python3 scripts/cycle_docs.py --due` call), so check_commands passes.
D3 | CLAUDE.md, .cycle/NEXT-SESSION.md, .cycle/HISTORY.md | The `.cycle/*-analysis.md` bullet now points at `cycle_docs.py` and keeps the 2026-09-23 abandonment note in one sentence (its list of 25 docs and the per-doc deletion log are gone; git holds the deletions). NEXT-SESSION.md keeps its header and the three newest state stamps plus a new 2026-12-14 stamp; everything from the 2026-11-02 stamp to the end moved VERBATIM to HISTORY.md under "NEXT-SESSION.md records, moved 2026-12-14" (newest-first, above the 2026-09-23 section). The §0-plan pointer folded into the new stamp.
Tests | tests/test_cycle_docs.py | parsing with/without decks; unknown state and prose-only first lines are unreadable; DONE due at once, DRAFTED after 14 days, OPEN never; the NEXT-SESSION size line; a clean folder is quiet; and every LIVE doc in the repo carries a readable status (hard, in pytest).

TEST RESULTS: targeted tests pass; check_commands OK; check_docs OK; check_all: all invariants hold, 5 soft (2 new: 14 docs due; the castability and builder lines unchanged). Full pytest suite passed.
REGRESSION RISKS: NEXT-SESSION.md's old §0-pre (the 2026-08-14 deck renames) and §4/§5 standing items and traps now live only in HISTORY.md; they were all dated 2026-08 and superseded, but a reader looking for the rename table must open HISTORY.md.
INVARIANTS AT RISK: None.
NET SCORE: 2 − 0 = 2 (the stale list and the 1,238-line handoff were read this week; the doc pile is the finding itself).

OPERATOR ACTIONS / DEPLOY:
- Fold the 14 due docs (`python3 scripts/cycle_docs.py --due`) into their decks' `#: notes:` and delete them — editorial, one commit per deck | BLOCKS DEPLOY: N
Deploy: N/A — no presentation change.

FOLLOW-ON ITEMS:
- The fold itself (the plan's "fold the finished ones now") is NOT done in this batch: each doc is hundreds of lines and folding is an editorial condensation per deck. Proposed as its own pass.

DOCUMENTATION UPDATES NEEDED:
- None beyond the CLAUDE.md edit made here.
---END BROAD SCAN IMPLEMENTATION SUMMARY---
