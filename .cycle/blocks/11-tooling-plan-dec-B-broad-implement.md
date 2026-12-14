---BROAD SCAN IMPLEMENTATION SUMMARY---
Findings implemented: Batch B of `.cycle/tooling-plan-2026-12.md` (findings #4 and #6)
- B1: board writes carry versions the real dump format can supply; unversioned updates are refused offline
- B2a: Builder boards gain a closed status; the stale-reason sweep is one line for all open boards
- B2b: the dead-library-search sweep skips discard-from-hand riders on cards with another ability
- B2c: Builder project backups are pruned to the newest 20
(Preceded in the same session by the follow-on to batch A: three mass-removal `_ROLE_PATTERNS` holes, commit fdce761.)
Files modified: scripts/builder.py, scripts/check_all.py, scripts/deck.py, scripts/lib.py, scripts/check_patterns.py, tests/test_builder.py, tests/test_deck.py, tests/test_lib.py

CHANGES:
B1 | scripts/builder.py | Measured first: ArtifactData `list` + `out_dir` writes BARE records and prints each document's version only in the tool result ('- "<id>"  N bytes  version V'). `db_versions` now also parses `<dump>/versions.txt` (that result, pasted). New `require_versions(ids, versions, dump)` raises a BuildError naming the file to save. `suggest_ops(…, dump=)` refuses an `update` for an existing record with no version (library callers without `dump` keep the old behaviour). `apply --db --apply` checks the records its cleanup would touch BEFORE any deck write, and `cleanup.json` entries now carry `if_version`.
B2a | scripts/builder.py, scripts/check_all.py | `builder.py close <slug> [--reopen]` sets `status: closed` + `closed_at`; `check` prints CLOSED. `stale_counts` / `roster_stale_lines`: closed boards are skipped; stale reasons across open boards become ONE soft line (total, board count, three largest) plus one line per board with unresolved names. Live: 16 lines → 1 ("649 reason(s) on 16 open board(s) … largest: sultai 394, bear-wolf 66, bumi-earth 36"). No board was closed — which ones are finished is the owner's call.
B2b | scripts/deck.py, scripts/check_patterns.py | `dead_library_searches` skips a search whose every line is a typecycling / "Discard this card: Search" rider on a card with another non-rider line (`_is_discard_rider`, `_RIDER_RE`, registered raw in check_patterns). Roster: 5 → 0 (Hobbit Hole ×4, The Masters of Evil — the shapes G-75 already called fine). A rider-shaped search that is the card's only ability still reports; the deck-76 regression test (Dragonstorm, Bloomvine) still passes.
B2c | scripts/lib.py, scripts/builder.py | `lib.prune_backups(target, keep)` deletes all but the newest `keep` stamped backups (stamp-ordered like `latest_backup`; unstamped names untouched). Called only from `save_build` with `BUILD_BACKUPS_KEPT = 20`; canonical CSVs and deck files keep every backup.

TEST RESULTS: full pytest suite passed after the commit; check_all: all invariants hold, 3 soft (was 19 before batch B's sweep changes). check_patterns registered `_RIDER_RE`.
REGRESSION RISKS: `suggest` / `apply --apply` now refuse where they used to emit unpinned writes — correct, but a session that forgets versions.txt hits a refusal (with the fix in the message). Pruning deletes old build.json backups on the first save of each board (2,179 → ≤20 per board); they were gitignored and the projects are in git.
INVARIANTS AT RISK: None (no canonical data file touched; backups of canonical files are never pruned).
NET SCORE: 4 − 0 = 4 (B1 fired twice this week; B2a's 16-line sweep and B2b's 5 standing hits printed every session; B2c: 2,079 backups pruned on first run, 100 left).

OPERATOR ACTIONS / DEPLOY:
- Owner: say which boards are finished, then `python3 scripts/builder.py close <slug>` for each | BLOCKS DEPLOY: N
Deploy: Presentation — Pages republishes on merge to main (no page change in this batch).

FOLLOW-ON ITEMS:
- `/pile-analysis` Stage 6 and `/apply-changes` Stage 0 should tell the session to save the `list` result as `versions.txt` (skill text, a doc change).

DOCUMENTATION UPDATES NEEDED:
- CLAUDE.md G-89 (Builder): `close`, the one-line sweep, versions.txt; G-75: the rider skip.
- `.claude/commands/pile-analysis.md` / `apply-changes.md`: the versions.txt step.
---END BROAD SCAN IMPLEMENTATION SUMMARY---
