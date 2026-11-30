---BROAD SCAN IMPLEMENTATION SUMMARY---
Findings implemented:
- B1.1 Builder stale check read a legend's shared short name ("Urza") as a mention of every card carrying it
- B1.2 Tempo line missed a one-turn steal (Grilka) and "can't block" (There and Back Again ch. I)
- B1.3 Interaction profile ignored granted flash (Gandalf the White)
- B2 Land recommender scored every basic fetch as tapped; fetches lost the `mana` synergy nudge and gained a self-sacrifice one

Files modified: scripts/builder.py, scripts/deck.py, scripts/lib.py, scripts/wishlist.py,
scripts/check_patterns.py, scripts/role_baseline.txt (postedit prune), dashboard.html (postedit),
tests/test_builder.py, tests/test_deck.py, tests/test_deck_models.py, tests/test_lib.py,
CLAUDE.md (G-24, G-25, G-37, G-89), docs/gotchas.md (G-24, G-25, G-37, G-89 long forms),
.cycle/deck110-tooling-plan.md, .cycle/STATE.md

CHANGES:
B1.1 | scripts/builder.py | `_name_forms(name, shared)` drops the head before the comma when `shared_heads` (cards + deck lists the build knows) says two different cards share it; `verdict_stale` and `reason_changes` pass `_build_shared_heads(build, current)`. Measured: 618 stale reasons across all boards before and after (no current flag rested on a shared head) — prevents the next false alarm.
B1.2 | scripts/deck.py | `_TEMPO_PATTERNS` gains `steal` ("gain control of target … until end of turn", 44 pool cards) and `can't block` (48); label text updated. Roster: 15 decks' tempo rose, 0 interaction / card advantage / floor changes.
B1.3 | scripts/deck.py, scripts/check_patterns.py | `_FLASH_GRANT_RE`, `_flash_grant_classes`, `_flash_class_covers`; `interaction_profile` returns `granted` and the stats line prints "(+N with <card> in play)"; the all-sorcery flag still fires and names the granter. Deck 110: "+12 with Gandalf the White". 10 decks show a grant.
B2 | scripts/lib.py, scripts/wishlist.py, scripts/deck.py, scripts/check_patterns.py | `lib.fetch_delivery` (untapped / partial = untap at N lands / tapped incl. Elven Passage's Elf gate / delayed = mana in the fetch cost; enters-trigger fetches handled); `_land_value` adds `_FETCH_DELIVERY_PREMIUM` (1.5 / 0.75 / 0 / −0.5, the owner's call); `suggest_lands` treats a fetch as making mana and drops its `sacrifice`/`ramp`/`pay life` self-tags from land synergy, and sorts an exact tie with a `partial` fetch after a turn-one-untapped land. Dropping `mana` from ALL land synergy was measured (96 of 147 #1 picks changed, `etb` outranking fixing) and rejected. Final: #1 pick changed in 18 of 147 decks (10 Prismatic Vista, 7 Fabled Passage, 1 Blooming Marsh over the delayed Demolition Field); best owned changed in 32 (Promising Vein lost all 5).

TEST RESULTS: full pytest suite passed (exit 0); check_all OK; check_patterns 465 patterns live; check_docs OK. One self-inflicted failure found and fixed before commit: a new `lib._MANA_SYMBOL_RE` shadowed the existing one used by `mana_value` (16 tests failed, `{3}` read as MV 1); renamed `_FETCH_MANA_COST_RE`, the land diff re-run with identical results.
REGRESSION RISKS: `interaction_profile` gains a `granted` key (only `cmd_stats` reads it). `tempo_effects` returns two new kinds (check_roles' zero-role list pruned 7 cards; `_tempo_note` prints them). `_land_value` changes only fetch scores; `wishlist --rank` holds one fetch (Sheltering Landscape, tapped: unchanged). Sort key adds a bool before the name (still a total order, G-54).
INVARIANTS AT RISK: None (no canonical data written; role_baseline pruned by `make postedit`).
NET SCORE: 4 − 1 = 3 (the new failure mode: a reason that says only "Urza" while meaning Urza, Lord Protector no longer goes stale; documented in `_name_forms`).

OPERATOR ACTIONS / DEPLOY:
- None
Deploy: Presentation — `.github/workflows/pages.yml` rebuilds and publishes the dashboard on the next push to `main` (dashboard.html was rebuilt by `make postedit`).

FOLLOW-ON ITEMS:
- Batch 3–6 of `.cycle/deck110-tooling-plan.md` (unchanged scope).
- Pre-existing figure drift in CLAUDE.md: G-35 (107 → 112 decks with an uncounted nonland source; 141 → 147 roster walked), G-22 (2238 → 2532 applied swaps with a rank).
- The land synergy nudge credits incidental tags like `etb` on taplands (gainlands, Temples) as a theme hit; measured as the reason the "drop `mana` for every land" variant failed, not changed here.

DOCUMENTATION UPDATES NEEDED:
- None beyond what this run made (G-24, G-25, G-37, G-89 in CLAUDE.md and docs/gotchas.md).
---END BROAD SCAN IMPLEMENTATION SUMMARY---
