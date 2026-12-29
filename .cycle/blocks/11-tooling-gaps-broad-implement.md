---BROAD SCAN IMPLEMENTATION SUMMARY---
Findings implemented:
- TG-1 (count split): interaction and card-advantage figures did not say which of their cards are spells you can also play as lands.
- TG-2 (swap checks): `swap` and `swap --package` printed none of the land planner's checks, so a land swap typed by hand skipped them.
- TG-3 (sections): `swap` moved a spell you can play as a land out of the land section; `--keep-section` was ignored with `--package`; the preview footer named the wrong command.
- TG-4 (craft cost): `quality --vs` called a card you have not crafted a regression.
- TG-5 (names): the Builder stored one two-faced card under two names, so it could sit on a board twice.
- L-1: a fetch land replayed from the graveyard counted as one search.
- L-2: a search that costs mana (Shire Terrace, Promising Vein) was simulated as free.
- L-3: `stats`, the dashboard and the Builder showed land counts without the spells you can play as lands.
Files modified: scripts/deck.py, scripts/lib.py, scripts/builder.py, scripts/builder_template.html, scripts/build_dashboard.py, dashboard.html, builds/feather/build.json, builds/zuko/build.json, tests/test_deck.py, tests/test_builder.py, tests/test_land_planner.py, tests/test_tempo_sim.py, tests/test_land_roster.py, CLAUDE.md (G-05, G-06, G-34, G-89, G-90), docs/gotchas.md (G-34, G-89, G-90), README.md, .claude/commands/apply-changes.md

CHANGES:
TG-1 | scripts/deck.py | `role_tally` carries `*_also_land`; `count_conf`, `stats`, `tier` and `quality` print it; `also_land_floor_note` says when the floor rests on it. `tier_band` does not read it
TG-2 | scripts/deck.py | `land_change_notes`, printed by both previews; warns, never refuses
TG-3 | scripts/deck.py | `section_fit` accepts such a card under a land header; `--keep-section` reaches `--package`
TG-4 | scripts/deck.py | the ownership line prints as `ⓘ to craft` and no longer fails `--strict`
TG-5 | scripts/builder.py, two closed builds | `resolve_name` returns the full pool name; records are found by key; `check` reports `duplicate`; two older duplicate records removed
L-1 | scripts/deck.py | `replay_more` (4 further searches for a commander, 2 for a drawn card) in the basics and true-fetch checks
L-2 | scripts/lib.py, scripts/deck.py | `fetch_mana_cost`; `_sim_play` cracks a paid search only when another untapped land can pay
L-3 | scripts/deck.py, build_dashboard.py, builder.py + template | `also_land_line` / `also_land_cards`

TEST RESULTS: passed — full pytest suite rc 0; check_all "integrity: OK" (3 soft warnings, none new). One test was changed because it assumed deck 88 can take Flooded Strand; one because it encoded a free Shire Terrace search
REGRESSION RISKS: land plans change for decks that replay lands (19b, 88, 89, 123 compared: package gains 7.2 → 6.0, 1.7 → 1.5, 1.3 → 0.4, 2.0 → 1.4 points), which is the intent; deck 88 no longer takes Flooded Strand, a cautious refusal of a swap measured at +0.9
INVARIANTS AT RISK: None. 0 tier floors moved
NET SCORE: 7 − 0 = 7 (L-2 touches one deck by 0.3 points, so it is not counted as a production fix)

OPERATOR ACTIONS / DEPLOY:
- None
Deploy: Presentation reaches GitHub Pages through .github/workflows/pages.yml on the next push to main (after a PR merge).

FOLLOW-ON ITEMS:
- Owner decision: should a spell you can also play as a land count in full toward the tier floor? Decks 91, 94, 96, 110 and 124 hold their A floor on them
- Gap 6: a roster coverage command (which colour pairs and themes no deck plays) is not built
- The mana a paid search spends is not charged to the spell it delays
- claude.ai boards show the new land and floor lines only after their next re-render

DOCUMENTATION UPDATES NEEDED:
- None (done in the same change)
---END BROAD SCAN IMPLEMENTATION SUMMARY---
