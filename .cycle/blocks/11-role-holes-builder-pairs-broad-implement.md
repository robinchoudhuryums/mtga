---BROAD SCAN IMPLEMENTATION SUMMARY---
Findings implemented: ROADMAP T1-6 (role-classifier holes surfaced by deck 122);
ROADMAP T1-7 (Builder board pair handling: accepted swap loses its pair, cleared pairs come
back, no partial apply, dismiss deletes the record)
Files modified: scripts/deck.py, tests/test_deck.py, scripts/role_baseline.txt,
decks/112-slimefoot-and-squee/deck.txt, decks/116-goro-goro/deck.txt, decks/122-obeka/deck.txt,
decks/52-void-demons/52a-void-realm.txt, scripts/builder.py, scripts/builder_template.html,
tests/test_builder.py, tests/test_builder_template.py, .claude/commands/pile-analysis.md,
.claude/commands/apply-changes.md, CLAUDE.md, docs/gotchas.md, ROADMAP.md

CHANGES:
T1-6 | scripts/deck.py | Removal (spot): repeating opponent-upkeep edict (Sheoldred, Cruel Reality; Sorin's −6 emblem still stripped) and a granted upkeep edict (Inevitable End). Card advantage: pay-to-draw triggers (Seymour Flux, Shessra…), "you may play cards exiled with" (Temporal Anchor, Rogue Class…), repeating look-at-top-N-keep-one (Marchesa, Satoru…). 20 pool hits hand-read.
T1-6 | tests/test_deck.py, role_baseline.txt | 3 real-text tests; baseline 634 entries, 0 newly acknowledged, 2 pruned.
T1-6 | 4 deck files | K-12 roster diff: 5 decks change (109, 112, 122 interaction +1; 116 CA 7→10; 52a CA 2→3), 0 tier floors. Quoted figures in 112/116/122/52a tier prose updated; --audit-rationale clean on all four.
T1-7 | scripts/builder.py | ROOT CAUSE MEASURED: the board DB's `update` deep-merges nested maps, so `pair: {}` cleared nothing (scratch-doc probe). cleanup_ops emits each record's exact `update` body with a cleared pair key as `{"__delete__": true}`; cleanup_batches writes ready ≤50-write ArtifactData batches into cleanup.json; `apply --hold CARD` (repeatable, short name matches, either half holds a swap).
T1-7 | scripts/builder_template.html | persist writes a cleared pair key as null (both readers treat non-string as unpaired) and compares pairs nulls-dropped; a snapshot no longer replaces a record with a write in flight (the lost pair on an accepted swap: two queued writes, snapshot landed between); a record whose server copy holds a reply or done history is updated, never deleted.
T1-7 | tests/test_builder*.py | Deep-merge persist harness under Node; cleanup sentinel + batches; hold; static snapshot-guard pin.
T1-7 | skills, CLAUDE.md G-89, docs/gotchas.md, ROADMAP | Send cleanup `batches`; never clear a map key with a smaller map; --hold. G-89 trimmed under the 300-word cap (two layout details moved to the long form).

TEST RESULTS: check_all OK (10 soft, unchanged); full pytest suite passed (exit 0, -x).
REGRESSION RISKS: (1) cleanup.json gains `data`/`batches` keys — additive; the `picks` list keeps its shape. (2) The snapshot guard keeps a local record while a write is in flight, so a Claude-side write landing in that window is seen on the NEXT snapshot rather than this one — a delay, not a loss (SERVER is still refreshed, so the diff is computed against it). (3) Records holding only a reply/done now persist as near-empty docs instead of being deleted — bounded by board size (25k cap; obeka uses ~100).
INVARIANTS AT RISK: None (INV-04 re-checked by the deck prose edits; check_all green).
NET SCORE: 2 production fixes (both fired this month on deck 122's board/figures) − 0 new failure modes = 2

OPERATOR ACTIONS / DEPLOY:
- Re-render and republish each claude.ai board (obeka first) so its page carries the fixed persist/snapshot code; an unrepublished board still has the old page | BLOCKS DEPLOY: N
Deploy: Presentation — `.github/workflows/pages.yml` on merge to main (Builder Pages copies rebuild there).

FOLLOW-ON ITEMS:
- Four stale string pairs remain on the obeka board (Does Machines, Fateful Discovery, Krang, Metalwork Colossus) — harmless (apply skips them as applied); clear with a `__delete__` update when next touching the board.
- Whirler Rogue / evasion: a taxonomy question, not a pattern hole.
- CLAUDE.md figure drift (check_docs): tier spread A 107→110, G-85 35→36 / 78→79, G-86 95→97 / 156→159.
- Due working docs (temur deck 111, slimefoot deck 112); 173 stale reasons on 8 older boards.

DOCUMENTATION UPDATES NEEDED:
- None beyond those made (G-89 + long form, two skills, ROADMAP).
---END BROAD SCAN IMPLEMENTATION SUMMARY---
