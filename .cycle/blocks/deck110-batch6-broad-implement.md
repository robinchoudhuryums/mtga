---BROAD SCAN IMPLEMENTATION SUMMARY---
Findings implemented:
- B6.1 Interaction reach by TYPE and a MIX flag in `stats` (the noncreature figure only warned at zero, and its cue list missed "creature or planeswalker" damage and Vehicle answers)
- B6.2 `suggest --interaction` prints what else a pick does here (`also:`) and which of the deck's gaps it closes (`fills:`), with an opt-in `--sort gap`

Files modified: scripts/deck.py, scripts/check_patterns.py, scripts/check_suggest.py, tests/test_deck.py,
CLAUDE.md (G-24, G-38), docs/gotchas.md (G-24, G-38 long forms), dashboard.html (postedit),
decks/48-doombots/deck.txt and 48a-motor-pool.txt (noncreature figure re-grounded),
.cycle/STATE.md, .cycle/NEXT-SESSION.md, .cycle/deck110-tooling-plan.md (deleted: last batch landed)

CHANGES:
B6.1 | scripts/deck.py | `answer_types` reads each sentence carrying a removal verb (`_ANSWER_VERB_RE`) and collects the type words it names (`_ANSWER_WORD_RE`: skips "this <type>", "<type> card", "you control", "left the battlefield" / "destroyed this way"; "it" after a tap takes the previous sentence's target; "any target" / a bare "targets" reach creatures and planeswalkers); a loyalty −6+ line (`_ULTIMATE_LINE_RE`) is read only when nothing else answers. `interaction_profile` takes its noncreature figure from that parser (one definition; changed in 78 of 149 decks) and returns `types`, `creature_only`, `sweepers`, `counters`, `for_good`; a MIX flag fires when a deck with 5+ pieces is 80%+ creature-only or holds at most one noncreature answer (7 of 139: 06, 10, 14, 39, 56a, 62, 87; the 3 deck-20 lists stay on the zero flag). `stats` prints "Answers by type" with counters, sweepers and removes-for-good as counts.
B6.2 | scripts/deck.py | `interaction_context` (profile, gaps: instant < 25% / a type with zero answers / thin noncreature mix / no for-good answer, spell-type payoff counts via `_STATE_GATES`, enter repeaters) and `interaction_fit` (`fills` + `also`: a cast payoff fed at 3+, `resource_lane_hits` lanes, batch 5's repeaters). `suggest_interaction` carries both per pick; the score is unchanged and pinned; `--sort gap` (new `suggest --sort score|gap`). Measured at the caller (every fifth deck, top 20, 440 rows): 94 rows carry a `fills`; `also` noncreature-spell 60, enters-again 15, counters multipliers 10.
B6 (found while measuring) | scripts/deck.py | batch 5's `_DOUBLER_EVENT_RE` window 60 → 100 (Gandalf fell back to "every permanent"); a "legendary creature" scope now needs both words (Annie Joins Up).
B6 (found by check_all) | scripts/check_suggest.py | the wiring harness clears `deck._cost_scale_subtypes` on exit: the new `also:` lanes reach `cost_scale_resource`, whose `lru_cache` was built from the harness's synthetic loader and outlived the restore (G-83's figure read 39 against 64). Pinned by a test that fails without it.

TEST RESULTS: full pytest suite passed (exit 0); check_all OK, 24 soft; check_patterns 494 live; check_docs OK. 6 new tests (answer types on real text, mix flag on and off, fills names the gaps, score untouched, harness memo) plus the Gandalf scope pin.
REGRESSION RISKS: `interaction_profile`'s `noncreature` value changed for 78 decks (only `stats` reads it; two deck proses re-grounded). `suggest_interaction` gained a `sort` keyword (default unchanged) and two keys per pick. `removal_repeaters` coverage narrowed for entering-event doublers with long clauses and legendary-creature scopes.
INVARIANTS AT RISK: None.
NET SCORE: 3 − 1 = 2 (production fixes: the noncreature under-count, the Gandalf scope, the harness memo; new failure mode: a multi-mode card's type reach follows every removal sentence it holds, so a walker's minor mode can widen it).

OPERATOR ACTIONS / DEPLOY:
- None
Deploy: Presentation — `.github/workflows/pages.yml` rebuilds and publishes the dashboard on the next push to `main`.

FOLLOW-ON ITEMS:
- `interaction_traits` (G-31's removal-upgrade lane) still reads `_NONCREATURE_ANSWER_CUES` for its "wide" axis; moving it onto `answer_types` would re-rank that lane and needs its own measurement.
- Morlun / Electro / Armor Wars are classified as interaction for player damage (pre-existing role reads).
- G-35 / G-22 figure drift in CLAUDE.md (pre-existing).

DOCUMENTATION UPDATES NEEDED:
- None beyond what this run made.
---END BROAD SCAN IMPLEMENTATION SUMMARY---
