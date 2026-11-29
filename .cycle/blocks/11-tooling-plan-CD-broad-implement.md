---BROAD SCAN IMPLEMENTATION SUMMARY---
Findings implemented: Tooling plan 2026-11 (.cycle/tooling-plan-2026-11.md) batches C and D —
C1 spell-type state gates in `deck.py targets` (instant/sorcery and noncreature-spell payoffs,
per 60; flurry measured and dropped); C2 the card count on every graded read through `legal`'s
own size rule; D1 the reanimation curve disclosure (`free_return_cards` / `free_return_note`).
Files modified: scripts/deck.py, scripts/check_patterns.py, tests/test_deck.py, CLAUDE.md
(G-34, G-60, G-76), docs/gotchas.md

CHANGES:
C1 | scripts/deck.py | Two `_STATE_GATES` rows ("spells_is", "spells_nc") matched on reminder-stripped text (`_STATE_STRIPPED`) with per-60 bands (`_STATE_SCALED`, `_scale_count` of the deck's floor scale): instants+sorceries thin ≤4 / free ≥10, noncreature thin ≤10 / free ≥18. `_state_axis_counts` counts both from the FRONT face's type line. `state_gate_counts(..., scale=1.0)`; `_print_state_gates(cards, meta)`. Measured first: IS 47 decks p25 5 / p75 10 per 60, NC 67 decks p25 13 / p75 18; flurry (28 decks, proxy min 5.4) dropped and recorded in the comment block. Roster: IS thin on 9 deck files, NC thin on 9.
C2 | scripts/deck.py | `deck_size_problem(fmt, total)` extracted from `legality_report` (one definition); `deck_size_line(meta, cards)`; `quality`/`tier` print `Cards: N` (+⚠), `stats`/`consistency` print the ⚠ only (their headers carry the count). A 99-card scratch copy of deck 110 now warns on all four.
D1 | scripts/deck.py, scripts/check_patterns.py | `free_return_cards` (Reanimation role patterns minus self-recursion, each matched CLAUSE read with its preceding words, land-only clauses rejected, `targets`' MV cap < 5 excluded) and `free_return_note` (floor 3 enablers per 60 + ≥1 MV 5+ creature) printed in `stats`, `tier`, `consistency`. Fires on 13 of 149 deck files; deck 109 = 24 enablers / 13 targets. `_SELF_RECUR_RE` and `_LAND_ONLY_RE` registered in check_patterns.

TEST RESULTS: check_all OK (25 soft, unchanged); full pytest suite green. New: TestSpellTypeStateGates (4), TestDeckSizeLine (3), TestFreeReturnDisclosure (2). One existing test double updated: TestHasteAndAttackAloneGates' `_rows` keyed state rows by card name, and Speed is now ALSO a noncreature-spell payoff, so its new row overwrote the haste row — the helper now keeps only its own families.
REGRESSION RISKS: A card can now carry two state-gate rows (a haste or exile gate plus a spell-type payoff); any future caller keying rows by card name collapses them (the one existing such caller, a test, is fixed). The first D1 measurement counted self-recursion and land returns and set the floor at 4; the corrected sweep says 3 — the comment records both.
INVARIANTS AT RISK: None (no data or deck file touched).
NET SCORE: 3 (C1: deck 110's payoffs were excluded by hand this month; C2: the 99-card slip happened this month; D1: the deck 109 curve question was asked this month) − 0 = 3

OPERATOR ACTIONS / DEPLOY:
None
Deploy: Presentation — N/A (no page or template change).

FOLLOW-ON ITEMS:
- The four existing state families keep unscaled bands; a 100-card deck reads them against 60-card numbers (not changed here — it would move existing verdicts).
- The `Reanimation` role's broad graveyard pattern also matches land returns and self-recursion; the role COUNT (which feeds `cuts`/`redundancy`, not the floor) is unchanged — D1 reads the clause, the role does not. A measured pass of its own.
- Batches E and F of the plan remain.

DOCUMENTATION UPDATES NEEDED:
- None beyond those made (G-34, G-60, G-76 rule lines; long form appended).
---END BROAD SCAN IMPLEMENTATION SUMMARY---
