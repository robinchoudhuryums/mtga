# Tooling plan: the eight items surfaced 2026-12-27 (TEMPORARY)

**Status: batches A and B DONE 2026-12-27, C and D DONE 2026-12-28** (blocks
`.cycle/blocks/11-tooling-plan-1227-A-broad-implement.md`, `…-B-…`, `…-C-…` and `…-D-…`); E not started. D departs from the text below: land homes are always measured, with no fast ranking and no `--measure` flag (G-90 long form). Delete this file and `.cycle/land-planner-prototype/`
when batch E lands. The record is then `.cycle/blocks/`, one block per batch.

Each batch is one `/broad-implement` run: its own block, tests, `check_all`, commit and push.
Order: **A, B, C, D, E**. Item 8 needs the owner and can happen at any point.

| Batch | Items | Size | Needs |
|---|---|---|---|
| A. Faster checks | 6 | S/M | nothing |
| B. Small data and scoring fixes | 3, 4, 5 | M | nothing |
| C. Land swap planner, one deck | 1 | L | A (it adds simulation tests) |
| D. Planner across decks, and land placement | 1 (rest), 2 | M/L | C |
| E. Notes and write-ups | 7 | M | last, so it records A to D once |
| Owner step. Full collection export | 8 | S | the owner's export file |

Before A: the true-fetch fix to `suggest --lands` went to main as PR 234.

---

## Batch A. Faster checks (item 6)

**Measured 2026-12-27.** Full suite about 9 min here one test at a time; the last two GitHub
runs took 10.5 and 13.4 min. With four workers it took **4 min 14 s**, everything passing. One
test is 189 s of that: `test_repo_swap_board_renders_offline[brawl-crafts]`. The next two are
70 s (`test_no_brawl_recommender_offers_an_off_identity_card`) and 32 s (the `packs` board).

**Cause of the slowest one.** In a 60 s profile, 43 s went to `deck._printing_of`, of which
39 s was `_pool_rows_for` re-reading all of `card-pool.csv` on every call (350 calls). It is
production code: `swap`, the preview for a package and the Builder all pay it.

1. Index the pool once, keyed on full name and front face, through the existing `_file_memo`.
   Return copies or read-only rows (G-71). Make `_printing_of` use the same index for its own
   library and pool reads.
2. Run the suite in parallel: `pytest-xdist` in `requirements-dev.txt`; `make test-units`,
   `session_check.sh` and `tests.yml` pass `-n auto`. Keep one-process running possible, and
   fall back to it when the plugin is absent.
3. Check `tests/conftest.py`'s repo-data guard (G-88) under workers: it fingerprints per
   process, so prove a deliberate write is still caught from a worker, and that two workers
   cannot blame each other.
4. Look at the 70 s test for repeated work. Do not reduce which decks or cards it covers.

**Done when:** same number of tests collected and passed as one-process; `_printing_of`
returns identical results for every library and pool name before and after; the guard is
watched failing under workers; times recorded. **Target:** under 3 min here.

---

## Batch B. Small data and scoring fixes (items 3, 4, 5)

**B1. Three-slash names (item 3).** The library holds `Crime` and `Crime /// Punishment`, both
(OTP) 39, quantity 1. Owned still reads 1, so nothing is overcounted today. Cause:
`import_arena.parse` keeps Arena's `///`, and `reconcile_crafts` and `verify_ingest` both read
through it. `validate.py`'s duplicate key splits on ` // ` only, so it cannot see the pair.
- Normalise in `import_arena.parse` with `lib.normalize_card_name`; check `import_collection`,
  `wishlist --add`, `sheets_sync` and the editor's Add for the same gap.
- `validate.py` builds its duplicate key from the normalised name. **Watch it fail on the live
  row first**, then remove that library row and its blank `card-mana.csv` twin through the
  normal writers. The surviving `Crime` row keeps quantity 1.

**B2. Fetch lands running out of targets (item 4).** `·finds 3` scores the same as
`·finds 14`. Five decks hold a fetch with about as few targets as the deck has fetches: 84
(3 fetches, 3 targets), 98 (4, 3), 100 (3, 3), 107 (5, 4), 110 (3, 3).
- Report only: `consistency` and `suggest --lands` print a warning when a fetch's targets are
  no more than the deck's fetches that share them. Count targets shared between fetches once.
- No score change. The simulator already removes each fetched land from the library, so the
  planner in batch C prices this properly.

**B3. The `backup` keyword (item 5).** Smaller than the roadmap said: **20 of the 21 cards
already carry `counters`** from their text. Only Doomskar Warrior is missed and no deck runs
it. Map `backup` to `counters`, take it off the baseline, rebuild the pool tags (K-10), run
the K-14 roster diff, and close ROADMAP Tier 1 item 8. Skip it if the diff moves anything else.

**Done when:** each fix has a test that failed first; 0 tier floors moved.

---

## Batch C. Land swap planner for one deck (item 1)

`python3 scripts/deck.py lands <id>`: proposes a package of land swaps, names each cut, and
measures the package. It prints; it never writes. Applying stays `swap --package --apply`.

**Why.** `suggest --lands` ranks adds alone. The December rounds (184 swaps in 35 decks) ran
on throwaway scripts; the working versions are kept in `.cycle/land-planner-prototype/`
(`opt.py` is the search, `sim.py` the scoring and cut rules) as reference, not to import.

**Method, from the prototypes.**
- Score: average on-curve chance from `simulate_tempo`; the commander's own figure beside it.
- Search: add the best land, find the best cut for it, repeat until the gain is under 0.3
  points. Then retest the package on different seeds with more games, and drop any swap that
  does not hold. A single land usually moves a deck by 0.5 points or less.
- Candidates: format-legal, inside the commander's identity, not already in the deck. `--owned`
  and `--unowned`; the default considers both and labels each.
- Speed: 1,000 simulated games take 0.26 s, so the target is about a minute per deck.

**Never cut without being told to:** a land with an ability beyond making mana; a
`#: protect:` land; the last basic a fetch or a gated land needs; a "gain 1 life" or similar
enters trigger in a deck that rewards or doubles it (G-42). Each is listed as `kept: <reason>`.
Print any `#: notes:` line that names a land beside it, since owner decisions live there.

**Output:** each swap with both lands' text (G-52), its gain, the package gain with its margin
of error, colour sources before and after, and a ready `swap --package` line.

**Done when:** on decks 56, 75 and 78 rolled back to their pre-swap lists in a scratch copy,
the planner finds a package at least as good, within noise, as the one applied by hand; a rerun
gives the same answer; the simulator models Urborg and Yavimaya (the prototype patched them
in); CLAUDE.md and `/tune-deck` step 5c name the command (G-53).

---

## Batch D. Across decks, and "which decks want this land?" (items 1 and 2)

**D1. Land placement (item 2).** `suggest-homes` ranks a land by theme tags. For Flooded
Strand it listed decks for sharing "pay life" and "sacrifice", with spells as the cut.
- When the card is a land, use a separate path: castable and legal decks, the colours it adds
  that the deck needs, whether it enters untapped there, and **a land as the suggested cut**.
- Fast by default through `_land_value`. `--measure` prices the top decks with batch C's search.
- Lands with a real non-mana ability keep the theme path as a second section.
- `/ingest` Stage 3c and `/add-cards` pick this up with no wording change beyond the flag.

**D2. Roster view.** `deck.py lands --decks 84-124` or `--all`, in parallel, sorted by gain,
and `--craft N` for the unowned lands that help the most decks (the question asked on
2026-12-27). Long runs print progress and can be resumed.

**D3. Command Tower.** `suggest --lands` and the wishlist still value it as five colours in
every deck (39 decks run a land like it). D1 and D2 would repeat that error roster-wide, so
fix it here: pass the commander's colours to `_land_value`, `deck_color_sources` and
`pip_depth_warning`.

**Done when:** Flooded Strand, Adarkar Wastes and Hengegate Pathway list the decks the
measured round chose; every suggested cut for a land is a land; roster diff recorded.

---

## Batch E. Notes and write-ups (item 7)

- **Eight finished write-ups** (decks 111 to 118, 1,524 lines): move each one's lasting
  findings into its deck's `#: notes:`, then delete it. Several say the owner's board picks are
  still open. Carry every open question over as an `Open:` line, and leave the boards alone.
- **Eight drifted figures** in CLAUDE.md. Update them, then stop the repeat: they are counts
  over a growing roster, and `check_docs` already has a tolerance table for that kind. Add
  these with a tolerance tight enough that a change in meaning still warns.
- **`.cycle/NEXT-SESSION.md`**: newest entry is 2026-12-14. Add decks 120 to 124, the Brawl
  renaming, the land rounds and batches A to D.
- **`ROADMAP.md`**: refresh the header figures and mark what this plan closed.
- Run `/sync-docs`, then delete this plan and the prototype folder.

---

## Owner step. Full collection export (item 8)

Owned counts came from deck lists, so each is a minimum. `import_collection.py` sets exact
counts from any tracker's CSV with a name column and a quantity column.

1. **Owner:** export the full collection from a tracker app and send the file.
2. Dry run first. It is the one tool that can lower a count, so show every count that drops
   and every card missing from the export before anything is written.
3. Apply on approval, `make refresh`, `verify_ingest.py --exact`, and list decks that became
   buildable.

Best before D's roster run, because `--owned` results depend on it. Nothing waits for it.

---

## Not in this plan

Seen in the same review, outside the eight items: the per-card on-curve percentages quoted in
eight decks' tier notes are not checked by anything, and Scryfall's cached search can hide a
new set on its release day (G-79).
