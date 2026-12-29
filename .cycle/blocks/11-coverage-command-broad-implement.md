---BROAD SCAN IMPLEMENTATION SUMMARY---
Findings implemented: Gap 6 — a roster coverage command: the colour combinations, play styles and tribes no deck plays
Files modified: scripts/deck.py, scripts/check_patterns.py, tests/test_deck_models.py, tests/test_cli.py, tests/test_determinism.py, .claude/commands/draft-deck.md, .claude/commands/roster-review.md, CLAUDE.md, README.md, docs/gotchas.md, docs/systems-map.md, dashboard.html (rebuilt), .cycle/ (this block, STATE.md, NEXT-SESSION.md)

CHANGES:
G6 | scripts/deck.py | `deck.py coverage [--format brawl|standard] [--limit N]`: `roster_coverage` (model) and `cmd_coverage` (view). "Plays" = 7 cards per 60, 12 at 100 cards, the measured 25th percentile of a deck's largest specific theme in both formats. Colours read `commander_identity_lock`; tribes read `tribe_payoff_refs` and rank by payoffs; hand attack and board wipes call the existing primitives; 25 text shapes cover effects no tag carries; uncovered tags outside the style table still print
G6 | scripts/deck.py | `_tribe_forms` split out of `_tribe_ref_re` (same spellings, one definition), so the coverage pass can look a card's words up instead of running 300 patterns per card
G6 | scripts/check_patterns.py | the 25 shapes are registered, so a dead one fails the build
G6 | tests | 26 new cases: styles on real card text, near neighbours that must not match, every named tag live, colour filing against each deck's commander, the word lookup against the payoff predicate, commander order, refusals; plus the CLI and determinism lists
G6 | skills and docs | `/draft-deck` Stage 0 (no concept yet), `/roster-review` 4b, rule G-91 and its long form, README, systems map

TEST RESULTS: passed — full pytest suite rc 0; check_all "integrity: OK" (3 soft warnings, none new); output byte-identical across two hash seeds
REGRESSION RISKS: `_tribe_ref_re` was refactored; the existing tribe tests pass and a comparison over a quarter of all creature types matched exactly. Everything else is additive. Report-only: no score, floor or recommender reads it
INVARIANTS AT RISK: None. No deck or card data changed; 0 tier floors moved
NET SCORE: 1 − 0 = 1 (new capability: the owner asked this question on 2026-12-28 and it was answered with a throwaway script)

OPERATOR ACTIONS / DEPLOY:
- None
Deploy: Presentation reaches GitHub Pages through .github/workflows/pages.yml on the next push to main (after a PR merge). The command itself has no deploy step.

FOLLOW-ON ITEMS:
- A style that wins with a few cards (extra turns, alternate wins) reads uncovered in a deck that runs two of them
- Chosen-type payoffs (G-84) serve every tribe and are counted for none
- `tribe_payoff_refs` skips a sentence that both counts and makes a tribe (Krenko, Mob Boss), so a tribe's payoff count is a floor (K-16's residual)

DOCUMENTATION UPDATES NEEDED:
- None (done in the same change)
---END BROAD SCAN IMPLEMENTATION SUMMARY---
