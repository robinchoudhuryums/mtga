---BROAD SCAN IMPLEMENTATION SUMMARY---
Findings implemented: Batch C of `.cycle/tooling-plan-2026-12.md` (finding #3 — a stale pool that answers "not found")
- C1: `lib.pool_miss_notes` — one Scryfall /cards/collection call says WHY a name resolved to nothing
- C2: wired into `deck.py resolve`, `deck.py screen`, `deck.py suggest-homes`, `card.py`; `wishlist.py --add` names live-enriched cards the deck tools cannot see
- C3: `build_pool.py` reports the new/gone card delta and warns when a refetch returns exactly the previous pool (G-79's release-day cache)
Files modified: scripts/lib.py, scripts/deck.py, scripts/card.py, scripts/wishlist.py, scripts/build_pool.py, tests/conftest.py, tests/test_lib.py, tests/test_build_pool.py

CHANGES:
C1 | scripts/lib.py | `pool_built_date()`; `pool_miss_notes(names, max_names=40)` → per name: "on Arena but not in card-pool.csv (built DATE) — run `make refresh REFETCH=1`", "previewed for Arena, released DATE — the pool holds only released cards (G-79)", "on Scryfall but NOT on Arena", "not on Scryfall either — check the spelling", or "could not check Scryfall (…)". Through the shared client (G-14) with retries=2 / timeout=10 so an offline miss costs seconds, not the minute of backoff. DFCs match by full or front name. `MTGA_OFFLINE=1` short-circuits it.
C2 | scripts/deck.py, scripts/card.py, scripts/wishlist.py | `deck._pool_miss_notes` (never raises) feeds resolve's "⚠ not found", screen's "Not found", suggest-homes' refusal; `card.py` prints the note after "No card matching". `wishlist --add` already enriches a pool-absent card live from Scryfall, so it gets no network call — it prints which cards came from Scryfall and that the deck tools cannot see them until a refetch. Verified live: Baloth Prime-shaped case reads "on Arena … REFETCH=1", Black Lotus "NOT on Arena", a typo "check the spelling".
C3 | scripts/build_pool.py | "Wrote …: N cards (A new, G gone since the previous pool)."; `refetch_staleness_warning` fires when `--refetch` returns the identical card set with the same newest `Released` date — the 2026-10-02 Reality Fracture signature CLAUDE.md G-79 called "unfixed in the tooling". The existing >50% shrink refusal already covers a pool that FALLS; the plan's "did not fall" check was therefore re-aimed at the failure that actually happened (same pool, not a smaller one).
Tests | tests/conftest.py, tests/test_lib.py, tests/test_build_pool.py | conftest sets `MTGA_OFFLINE=1` at import so the suite and the CLIs it spawns never reach the network on a miss. `TestPoolMissNotes` (stubbed client: all five notes incl. a DFC front name; outage; offline never calls out). `TestRefetchStalenessWarning` (identical refetch warns; anything new, a reuse, or a first build is quiet).

TEST RESULTS: targeted tests pass (lib, build_pool, wishlist, card); check_patterns and check_all clean (3 soft). Full pytest suite passed.
REGRESSION RISKS: a miss now makes one network call (≤ ~20 s worst case offline with 2 tries × 10 s). Tests are protected by MTGA_OFFLINE; a user can set it too. `swap` previews still print the old "not found in library or pool" (not in the plan's list).
INVARIANTS AT RISK: None.
NET SCORE: 2 − 0 = 2 (C1/C2 fired this week on Baloth Prime; C3 would have caught the 2026-10-02 rebuild).

OPERATOR ACTIONS / DEPLOY:
- None
Deploy: N/A — no presentation change.

FOLLOW-ON ITEMS:
- `deck.py swap` / `swap --package` previews still say "not found in library or pool — check spelling"; same probe would apply.
- `wishlist --add`'s live-enrichment note has no unit test (that path has no Scryfall stub in test_wishlist).

DOCUMENTATION UPDATES NEEDED:
- CLAUDE.md G-79: the release-day cache warning is now in `build_pool` (it says "Unfixed in the tooling"); G-18: a miss names a stale pool.
---END BROAD SCAN IMPLEMENTATION SUMMARY---
