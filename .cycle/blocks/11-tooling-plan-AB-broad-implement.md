---BROAD SCAN IMPLEMENTATION SUMMARY---
Findings implemented: Tooling plan 2026-11 (.cycle/tooling-plan-2026-11.md) batches A and B —
A1 publish-plan --mark <paths> records only the files sent; A2 the page and the sprite sheets it
indexes are marked together or not at all; A3 the thumbnail sprite is laid out in sorted order;
A4 publish-plan --batches N prints ready publish lists; B1 builder.py suggest writes both halves
of a suggested swap with `pair`; B2 a "✉ Tell Claude" board button (comments capability) that
names the cards involved; B3 builder.py reason --add [--pile].
Files modified: scripts/builder.py, scripts/builder_template.html, tests/test_builder.py,
tests/test_builder_template.py, .claude/commands/pile-analysis.md, docs/gotchas.md, CLAUDE.md
(scenario 25), .cycle/board-vraska/*, .cycle/board-zuko/* (re-rendered and republished)

CHANGES:
A1 | scripts/builder.py | publish_plan(out, mark, only=[paths]) records just those paths (a removed path records its removal); unknown paths raise and nothing is written; CLI `--mark [PATH …]` (bare = everything, unchanged).
A2 | scripts/builder.py | tied_group(): changed index.html + img/thumbs.jpg + img/arts-N.jpg; --mark refuses one side without the other; the plan prints "send and mark together". Caught a real split while recording this run's own publish.
A3 | scripts/builder.py | _sprite lays cells out by sorted slug (was arrival order) — same card set, same bytes. One-time sheet change per board on its next render.
A4 | scripts/builder.py | publish_batches() + `--batches N`: JSON array per publish, ≤N (cap 255), page and tied sheets first.
B1 | scripts/builder.py | db_versions(), suggest_ops(), _read_suggest_rows(), `suggest <slug> --db <dump> --swap ADD=CUT --why-add --why-cut [--cut] [--add] [--file tsv] [--key] [--out]` → <dump>/suggest.json: one ArtifactData batch; `update` of `sug` only (merged, with if_version) on an existing record, `set` on a new one; refuses an add already in the deck / not on the build and a cut the deck lacks.
B2 | scripts/builder_template.html | #tellbtn, tellSnapshot/tellText/paintTell/tellClaude: one comment via comments.sendToClaude naming each new mark by pick (adds with their cut), new notes and marks taken back since the last send (baseline in localStorage); ≤3900 bytes with an "…and N more" tail; hidden without the capability or when canSendToClaude is "off", disabled with the reason otherwise; error codes mapped to toasts. Boards now declare {db, user, comments}.
B3 | scripts/builder.py | reason --add [--pile K] adds the card before recording the reason; --pile without --add is refused.

TEST RESULTS: check_all OK (25 soft, unchanged); full pytest suite green (run once before the board re-render). New tests: TestPartialPublish (6), TestSpriteOrder, TestReasonAdd, TestSuggest (3), TestTellClaude (Node). Real-browser check: button hidden with no capability; with a simulated one it shows and sends a comment naming the card and note; no page errors. Both live boards republished with comments declared; the Vraska board's db read back.
REGRESSION RISKS: `--mark` is now nargs="*", so `publish-plan --mark <out>` (flag BEFORE the positional) would eat the directory as a path — every documented call puts the directory first. Every other board's sprite changes once on its next render (A3), so its next publish sends the sheet. The Tell Claude baseline is per browser: sending from a second device lists already-sent marks again (documented).
INVARIANTS AT RISK: None (no canonical CSV or deck file touched).
NET SCORE: 4 (A1, A2, A3, B3 each fired this month) − 1 (the nargs ordering trap) = 3

OPERATOR ACTIONS / DEPLOY:
- First press of ✉ Tell Claude on each board asks the owner's consent to comment | BLOCKS DEPLOY: N
Deploy: Presentation — .github/workflows/pages.yml on the next merge to main (Pages copies show no button: no comments capability there).

FOLLOW-ON ITEMS:
- Batches C–F of .cycle/tooling-plan-2026-11.md remain (owner decisions recorded there).
- The other live boards (sultai, rocco, vivi, dark-leo, brawl-crafts, bear-wolf, …) get the button only when next republished with `comments` declared.
- The owner has bench marks and notes on the Vraska board (2026-11-29) not yet read back.

DOCUMENTATION UPDATES NEEDED:
- None beyond those made (pile-analysis Stage 6 publish + suggestion steps, G-89 long form, scenario 25).
---END BROAD SCAN IMPLEMENTATION SUMMARY---
