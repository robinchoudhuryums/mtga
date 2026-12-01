---BROAD SCAN IMPLEMENTATION SUMMARY---
Findings implemented:
- B5 Nothing reported what repeats a deck's enters-trigger removal (deck-110 plan batch 5, report-only)

Files modified: scripts/deck.py, scripts/check_patterns.py, tests/test_deck.py, CLAUDE.md (G-24),
docs/gotchas.md (G-24 long form), dashboard.html (postedit), .cycle/deck110-tooling-plan.md, .cycle/STATE.md

CHANGES:
B5 | scripts/deck.py | `enter_removal_pieces` (an own `When(ever) this … enters` line, plus a modal trigger's `•` lines, that alone carries an interaction role through `classify_roles`; cast-gated triggers excluded via `_CAST_GATED_RE`). `removal_repeaters` reads six shapes: an entering-scoped or unscoped trigger doubler (through `doubler_axes`' `triggers` pattern, with `doubler_restriction` / `doubler_type_scope`; event-scoped and equipped/attached-scoped doublers excluded via `_DOUBLER_EVENT_RE` / `_DOUBLER_OF_RE`), a token copy on entering, a permanent-spell copier, enter-as-a-copy, recursion of another card, an own blink (`_MULT_PATTERNS`). `_mult_covers` / `_mult_reaches` match the types each names against a piece's front type line ("legendary permanent" covers legendary; "noncreature" excludes creatures). `removal_multipliers` + `removal_multiplier_note`; `stats` prints the line under the permanence split whenever the deck has a piece, `tier` only when something repeats one.
B5 | scripts/check_patterns.py | registered the eight new pattern objects (491 live).

MEASURED (149 decks): 111 hold a piece (116 distinct), 53 hold a repeater (68 distinct). Pieces read in full: 2 wrong before the cast gate (Crystalline Entity, Bringer of the Last Gift) plus Vibrance, all excluded. Repeaters: the first pass read 27 wrong (event-scoped doublers, self and land recursion, Wizard's Staff, Shiko and Narset), fixed before landing; of the 68 left, Roaming Throne is over-broad (chosen type unknowable). Deck 110: 7 pieces; Gandalf, Ultron, Iron Man (Bleeding Edge), Mendicant Core, Dominion Saboteur and Salvation Engine reach all 7, Xho Cai's blink the 1 creature.

TEST RESULTS: full pytest suite passed (exit 0); check_all OK, 24 soft (25 before; not traced, no deck or data file changed); check_patterns 491 live; check_docs OK. 5 new tests (modal piece + cast gate, type coverage, non-repeaters, noncreature scope, note + never in tier_band).
REGRESSION RISKS: additive only — new functions and one printed line in `stats` and `tier`; no existing function's return changed; no score or floor reads it.
INVARIANTS AT RISK: None.
NET SCORE: 1 − 1 = 0 (new failure mode: coverage reads a repeater's printed type words, so a chosen-type scope like Roaming Throne over-reaches; documented in G-24's long form).

OPERATOR ACTIONS / DEPLOY:
- None
Deploy: Presentation — `.github/workflows/pages.yml` rebuilds and publishes the dashboard on the next push to `main`.

FOLLOW-ON ITEMS:
- Batch 6 (the `Also` / "fills a gap" column in `suggest --interaction` and the interaction-mix flag) reads these primitives.
- Morlun's "deals X damage to target opponent" is classified as an interaction piece by the role model (pre-existing; a copy or blink enters with X = 0).

DOCUMENTATION UPDATES NEEDED:
- None beyond what this run made.
---END BROAD SCAN IMPLEMENTATION SUMMARY---
