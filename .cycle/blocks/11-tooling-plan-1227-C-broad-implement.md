---BROAD SCAN IMPLEMENTATION SUMMARY---
Findings implemented:
- Batch C (plan item 1, one deck): `deck.py lands <id>`, a measured package of land swaps

Files modified: scripts/deck.py, scripts/check_patterns.py, tests/test_land_planner.py (new),
tests/test_cli.py, tests/test_determinism.py, CLAUDE.md, README.md, docs/gotchas.md,
docs/systems-map.md, .claude/commands/tune-deck.md, .cycle/ records

CHANGES:
C | scripts/deck.py | `cmd_lands` / `plan_lands`: searches for land swaps, names each cut, retests
   the package on 8,000 fresh shuffles and drops what does not hold. Prints both lands' text,
   gain and error, colour sources before and after, deck notes naming a land, a `kept:` reason
   for every land it will not cut, and a ready `swap --package` line. Never writes. Flags:
   --owned, --unowned, --keep, --allow-cut, --max.
C | scripts/deck.py | `simulate_tempo`'s play rule split out as `_sim_play`, shared by both
   readers. `consistency --tempo` output byte-identical on five decks.
C | scripts/deck.py | Urborg and Yavimaya modelled (`grants`).
C | scripts/check_patterns.py | the planner's text patterns registered against the live pool.

TEST RESULTS: see the commit: full suite and check_all green on the final tree.
Acceptance (owned lands, 12,000 separate shuffles, percent of cards castable on their turn):
56-brawl 56.8 before, 57.7 by hand, 58.2 planner; 75-brawl 43.8, 48.4, 49.5; 78-brawl 46.9,
53.0, 52.1, and 53.0 once the lands the owner gave up by hand are allowed as cuts.
Runs on all 163 deck files without an error (few games). Same output under two hash seeds.
The fast comparison matched a full replay on 75 of 75 random swaps.
Found by reading the plans and fixed before landing: artifact lands cut from an artifact deck;
Elven Passage cut from an Elf deck; "Mount" matching "Mountain"; dies and attack doublers read
as doubling a land; fetches stacked past the lands they can find.
REGRESSION RISKS: `consistency --tempo` changes only for a deck holding Urborg or Yavimaya; no
deck does today.
INVARIANTS AT RISK: None. The command writes nothing, and nothing it computes feeds `tier_band`,
`cuts` or `suggest`.
NET SCORE: 1 - 1 = 0 (it replaces throwaway scripts used in 35 decks this month; new documented
failure mode: life paid for mana is free to it, so it over-likes fetches and painlands)

OPERATOR ACTIONS / DEPLOY:
- None
Deploy: `.github/workflows/pages.yml` rebuilds the dashboard on the next merge to main.

FOLLOW-ON ITEMS:
- `consistency`'s access table and `suggest --lands` still count nothing for Urborg / Yavimaya.
- A choose-a-colour land and a Pathway are priced as true duals by the simulator.
- Batch D: the planner across decks, land placement in `suggest-homes`, Command Tower pricing.
- Batch E: figure drift (8) and the due write-ups (9).

DOCUMENTATION UPDATES NEEDED:
- None (done in this change)
---END BROAD SCAN IMPLEMENTATION SUMMARY---
