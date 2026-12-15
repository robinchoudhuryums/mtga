---BROAD SCAN IMPLEMENTATION SUMMARY---
Findings implemented: Batch A of `.cycle/tooling-plan-2026-12.md` (finding #1 — classifier hole, and a cut planner that trusted it)
- A1: scaling anaphor removal pattern ("choose target creature … deals damage equal to … to that creature")
- A2: anaphor parity test (fixed and scaling damage covered for every target form)
- A3: `tier --to` no longer offers a possibly-uncounted interaction card as the cut for an interaction add; the audit net stops reading own-blink as interaction
- A4: `check_roles.py --suspects` (+ `--count` as `make postedit` step 4/4); first list triaged
Files modified: scripts/deck.py, scripts/check_roles.py, scripts/check_patterns.py, Makefile, scripts/role_baseline.txt, tests/test_deck.py, tests/test_check_roles.py, decks/115-omo/deck.txt, dashboard.html

CHANGES:
A1 | scripts/deck.py | New `_ROLE_PATTERNS` Removal entry beside the fixed-damage anaphor (same two guards). Whole pool: 2 matches (Moonlight Hunt; Jaya, Fiery Negotiator −2), both true. Roster: 1 of 156 decks changed — deck 115 interaction 12→13, 0 tier floors moved. Moonlight Hunt pruned from role_baseline.txt by postedit. Deck 115's `#: tier:` prose re-grounded (it also wrongly said Ayula's fights were uncounted).
A1b | scripts/deck.py | `_INT_CUES` (the coverage audit's net) gains the scaling "deals damage equal to … to <target>" cue it never had; pool: 1 newly flagged under-read (Mila // Lukka).
A2 | tests/test_deck.py | `test_back_referenced_SCALING_damage_is_removal` (verbatim Moonlight Hunt + Jaya), `test_scaling_back_reference_keeps_both_guards`, `test_role_anaphor_parity` (4 target forms × fixed/scaling). Both positives watched failing with the pattern removed.
A3 | scripts/deck.py | `uncounted_axis_suspects()` (under-read cards per axis + zero-role noncreature spells whose text faces the opponent via `_OPP_FACING_RE`); `pair_adds_with_cuts(…, suspects=None)` passes a suspect over like a counted feeder, falls back to it before a counted feeder; `cmd_tier --to` passes suspects and warns "⚠ cut may be UNCOUNTED <axis>". Measured on the 49 decks short of A: taking every zero-role spell held back cuts in 10 decks (13 of 14 cards blink/anthem/cheat noise); with the opponent-facing cue and the blink fix, 2 decks (106 Crime // Punishment — a real uncounted sweep; 27 Morningtide's Light — a mass flicker, false).
A3b | scripts/deck.py | `_INT_CUES` destroy/exile cue gains `(?!s? you control)`: own-blink was 11 of the roster's 32 interaction under-reads (Ephemerate, Daydream, Personify, Y'shtola Rhul …), now 21. Airbender Ascension also left the list (airbend is tempo by policy).
A4 | scripts/check_roles.py, Makefile, scripts/check_patterns.py | `suspects()` lists zero-role roster cards whose reminder-stripped text hits the interaction/card-advantage cue nets, baselined cards INCLUDED. `--suspects` lists, `--count` prints one line; postedit is now 4 steps. `_OPP_FACING_RE` registered in check_patterns (the gate refused an unregistered pattern). Not using `_OPP_FACING_RE` for the roster scan was measured: its bare "damage" read every combat-damage creature (79 hits vs 9).

FIRST --suspects TRIAGE (9 cards):
- Real `_ROLE_PATTERNS` holes (3, all mass removal): Battle of Wolf 359 ("All nonartifact creatures get -X/-X"), Blasphemous Edict ("Each player sacrifices thirteen creatures"), Crime // Punishment ("Destroy each artifact, creature, and enchantment with mana value X").
- Cue misreads (6): Identity Echo and Teleportation Circle (own exile/blink, "X or creature you control" escapes the new lookahead), Sinister Cryologist (−3/−0 for a turn), Song of Stupefaction (−X/−0 aura), Stingerback Terror (self −1/−1), Zagras (combat-only planeswalker destroy).

TEST RESULTS: full pytest suite passed (after registering `_OPP_FACING_RE` with check_patterns — that gate caught it, as designed); check_all: all invariants hold, 19 soft; `make postedit` green (suspects 9).
REGRESSION RISKS: `pair_adds_with_cuts` signature gained an optional arg (default keeps old behaviour; only caller updated). The cut guard can hold back a card that is not interaction (Morningtide's Light) — it falls back gracefully and warns, never drops a pair. The audit-net narrowing hides own-exile from under-read, which is intended; an exile-YOUR-creature REMOVAL card does not exist.
INVARIANTS AT RISK: None (no data file schema touched; INV-04 deck edit is prose-only and re-verified).
NET SCORE: 4 − 0 = 4 (A1 fired on deck 115 this week; A3 fired the same day; A3b noise was in every `stats` under-count list; A4 would have listed Moonlight Hunt).

OPERATOR ACTIONS / DEPLOY:
- None
Deploy: Presentation — dashboard.html rebuilt by postedit; Pages republishes on merge to main.

FOLLOW-ON ITEMS:
- Three mass-removal `_ROLE_PATTERNS` holes from the triage (Battle of Wolf 359, Blasphemous Edict, Crime // Punishment): a pattern change with its own roster diff (K-12), likely moves interaction in decks 106 and the Borg deck.
- Audit-net residual: "artifact or creature you control" / "creature or planeswalker you control" still reads as interaction (Teleportation Circle, Identity Echo).
- `−X/−0` and `−N/−0` "gets" shrinks read by the cue net as interaction (Sinister Cryologist, Song of Stupefaction): the `gets? -\d+/-[0-9x]+` cue admits a −0 toughness.

DOCUMENTATION UPDATES NEEDED:
- CLAUDE.md G-45 (`tier --to`): one sentence on the uncounted-cut guard; G-67: `check_roles.py --suspects` re-reads the baseline; G-69: postedit is four steps.
---END BROAD SCAN IMPLEMENTATION SUMMARY---
