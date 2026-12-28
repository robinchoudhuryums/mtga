---BROAD SCAN IMPLEMENTATION SUMMARY---
Findings implemented:
- D1: `suggest-homes` for a land measures it in every deck and names a land as the cut
- D2: `deck.py lands --decks <range>` / `--all`, and `--craft N` for unowned lands
- D3: Command Tower makes the commander's colours in every remaining reader

Files modified: scripts/deck.py, scripts/wishlist.py, scripts/builder.py, .gitignore,
tests/test_land_roster.py (new), tests/test_deck.py, tests/test_deck_models.py, CLAUDE.md,
README.md, docs/gotchas.md, docs/systems-map.md, .claude/commands/ (ingest, add-cards,
add-wishlist, roster-review), .cycle/ records

CHANGES:
D1 | scripts/deck.py | `land_fit` swaps one land into a deck on the planner's own simulation;
   `suggest-homes` prints gain, colours made, how it enters and the land to cut. A land with an
   ability, or one that is an artifact or creature, keeps the theme rows with a land cut. The
   needs lane's "fixing" branch is removed (the measurement replaces it).
D1 | DEVIATION FROM THE PLAN: no fast ranking and no `--measure` flag. On 58 deck and land pairs
   the fast score's rank correlation with the measured gain was 0.04, 0.07 and 0.19, with the
   same cut in 19. It always measures: 13 seconds for a Brawl-only land, 35 for one legal
   everywhere.
D2 | scripts/deck.py | `run_land_jobs`: up to four worker processes, progress on stderr, each
   finished deck saved to `.cycle/.land-plans.json` (git-ignored), so a stopped run carries on.
   `--craft N` measures unowned lands as a set on top of each deck's best owned plan.
D3 | scripts/deck.py, wishlist.py, builder.py | `deck_color_sources(deck_meta=)`,
   `_land_value(commander=)`; a test fails a caller that leaves the header out.

TEST RESULTS: full suite and check_all green on the final tree (counts in the commit).
`lands` output byte-identical on decks 1, 105 and 56-brawl after the refactor.
Acceptance, on the lists from before the December round: every deck that round chose gains 0.3
points or more. Flooded Strand 75-brawl .48, 78-brawl .58, 95 .64, 98 .52, 100 1.21, 101 .93,
107 .41; Adarkar Wastes 78-brawl .58, 84 .47, 95 .58, 98 .57, 100 1.10, 101 .63, 107 .51;
Hengegate Pathway 78-brawl .60, 84 .30, 95 .61, 98 .61, 100 1.16, 107 .56.
Every suggested cut for a land is a land (tested, and read on six lands).
Roster diff for D3 (161 decks): source counts changed in 36, off-identity colours only; needs
headers 0; #1 land pick 0; Command Tower's own rank rose in decks 118 to 121.
`lands --decks 84-124 --craft 10`: 7 min 18 s; rerun instant.
REGRESSION RISKS: `suggest-homes` on a land now takes 3 to 35 seconds instead of about 3.
INVARIANTS AT RISK: None. Nothing here writes a deck or data file, and no new figure feeds
`tier_band`, `cuts` or `suggest`.
NET SCORE: 2 - 1 = 1 (production: a land's homes and cuts were wrong this month, and Brawl
source counts held invented colours; new documented failure mode: a land legal everywhere is
slow to place)

OPERATOR ACTIONS / DEPLOY:
- None
Deploy: `.github/workflows/pages.yml` rebuilds the dashboard on the next merge to main.

FOLLOW-ON ITEMS:
- A search that costs mana (Shire Terrace, Promising Vein, Demolition Field) is simulated as if
  the mana were free, so such a land reads a little high. Only deck 89 runs any today.
- `lands --all` over the full roster was not timed (41 Brawl decks with `--craft` took 7 minutes).
- Batch E: figure drift (8) and the due write-ups (9).

DOCUMENTATION UPDATES NEEDED:
- None (done in this change)
---END BROAD SCAN IMPLEMENTATION SUMMARY---
