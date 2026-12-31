# Cycle State

> **Starting fresh? Read `.cycle/NEXT-SESSION.md` first.** It carries the current
> diagnosis, the agreed next task, the measurements not to re-derive, and the traps.
> This file is the ROLLING machine-readable state for the CURRENT cycle only;
> that one is what to do. Completed-cycle narrative is in `.cycle/HISTORY.md`.
> For "which command answers X, and why do two of them disagree", read
> **`docs/systems-map.md`** — a live reference, not a cycle artifact.
>
> **Keep this file to the seven sections below.** `/cycle-status` and
> `/cycle-resume` read the FIRST match of each heading, so a second
> `## Where I left off` silently shadows the real one. Narrative belongs in
**2026-10-28 (latest) — `consistency --tempo` implemented** (block `tempo-sim-broad-implement.md`): paired land-drop simulation, report-only; validated on 87/92/93. Suite + check_all green. **Next:** `/sync-docs` (G-36 + systems map), optional `swap --tempo`.

**2026-10-08 — Batch E implemented** (block `11-batchE-castability-sweep-broad-implement.md`): `castability_shortfalls` soft sweep + `audit` Crv column; {X} spells priced at X=2 in `consistency`. Suite + check_all green. **Next:** `/sync-docs` for E, then Batch F (targets gate families), then G.

- 2026-10-07: Batch B landed (steal Auras → removal, copy effects → payoff, report-only tempo line, single-target bounce moved out of interaction; 8 floors moved down, prose re-grounded in 15 decks). Next: Batch C (legend-rule advisory), then D (Suggested Why).
- 2026-10-07: Batch A of the deck-32 tooling plan landed (figure-drift tolerance for G-22's ledger counts; wishlist `--add --target` appends to listed rows + name-only re-add no longer duplicates). Next: Batch B (steal Auras + copy effects + tempo line + bounce out of interaction), then C, then D.
**2026-10-07 (latest) — the open follow-ons implemented** (block
`11-followons-broad-implement.md`). check_all green; full suite green on the final tree.
Open follow-on list pruned to what is still open. **Next:** the owner's calls (11 loss
reasons, tier letters 55/60/78/82, deck-55 FRA ownership), a collection export for
`import_collection.py`, browser scenarios, then a fresh `/broad-scan` or `/roadmap`.

> HISTORY.md; per-run summaries belong in `.cycle/blocks/`.

## Current
Cycle: 11 — `/broad-scan` #11 ran 2026-10-01 (81 findings, BS11-01…BS11-81, nine batches).
Phase: implement — **Batches 1 (ingest), 2 (deck legality + parse gates) and 3 (search filters) DONE 2026-10-02**; Batches 4–9 not started.
Scope: broad
Test Command: `python3 scripts/check_all.py`
Subsystem cycles since last Seams audit: 3 (counter adopted 2026-09-08; no Seams audit has run)
Updated: 2026-12-30 (choosing a deck's printings — block 11-printing-choice-broad-implement.md)

## In progress (facts to carry forward — NOT judgments)
- **Broad scan #10 is fully implemented — nothing outstanding from the scan.** Four
  blocks: `10-batch1-2-ranking-visibility`, `10-batch3-followons-artifacts-tagger`,
  `10-batch4-interaction-taxonomy`.
- **One finding was REFUTED rather than fixed: BS10-02.** The one-turn tap-down exclusion is
  deliberate and documented; widening it would have added 36 cards to the axis `tier_band`
  grades. Recorded at the exclusion itself so a re-file lands on it.
- **Deck 47's tier letter is CLOSED** — re-graded B → A on 2026-09-27 at the owner's call,
  with decks 17 (C → A) and 42a (B → A); all three now match their A floors.
- The cycle's number was `suggest`'s rank median **407**; batch 2 disclosed it and batch 3
  fixed its largest cause (deck 47's own picks: median 310 → 144).

## Completed this cycle

- **2026-12-30 — choosing a card's Arena printing** (block `11-printing-choice-broad-implement.md`, rule G-65): `card-printings.csv`, `deck.py printings` / `set-printing`, "Use this art" on Builder boards, and an ingest guard so an alternate art is not counted as a second copy. 2026-12-31: `printings` lists each artwork once.
- **2026-12-29 — `deck.py coverage`** (block `11-coverage-command-broad-implement.md`, rule G-91): the colour combinations, play styles and tribes no deck plays, with pool depth, owned counts and possible commanders. Report-only. Same day: it also prints decks per game plan, the generic themes by deck count, side-level mechanics and the styles some deck does play; "discarding your own cards" is a text-read style.
- **2026-12-29 — tooling gaps 1–5 and three small limits** (block `11-tooling-gaps-broad-implement.md`): counts say which cards can also be played as lands; `swap` prints the land planner's checks; spell lands stay in the land section; `quality --vs` treats craft cost as information; one name per card on a Builder board; replayed and paid basic searches modelled. 0 tier floors moved.
- **2026-12-29 — land planner basics and sac-land rules** (block `11-land-planner-basics-sacland-broad-implement.md`): `land_swap_refused` judges the pair, repeated basic searches count, a `Basics:` line; 17 spell-land swaps applied in 12 Brawl decks.
- **2026-12-28 — tooling plan (12-27) batch E, plan COMPLETE** (block `11-tooling-plan-1227-E-broad-implement.md`): nine write-ups folded into decks 111–119's notes with `Open:` lines and deleted; roster figures in CLAUDE.md re-measured and given a drift tolerance (counts 10%, medians and shares 5%); NEXT-SESSION, ROADMAP and systems-map brought current; the plan and the land-planner prototype deleted. Soft warnings 12 → 3.
- **2026-12-28 — tooling plan (12-27) batch D** (block `11-tooling-plan-1227-D-broad-implement.md`): `lands --decks/--all/--craft`, saved per deck; `suggest-homes` measures a land in every deck and names a land to cut; Command Tower makes the commander's colours in every remaining reader. Decided AGAINST a fast land ranking: 0.04–0.19 rank correlation with the measured gain.
- **2026-12-28 — tooling plan (12-27) batch C** (block `11-tooling-plan-1227-C-broad-implement.md`): `deck.py lands <id>`, a measured package of land swaps with its cuts and a `kept:` list (G-90); `_sim_play` is the one play rule behind it and `consistency --tempo`; Urborg and Yavimaya modelled. Matches or beats the hand packages on decks 56, 75 and 78 (78 with the lands the owner waived).
- **2026-12-27 — tooling plan (12-27) batch B** (block `11-tooling-plan-1227-B-broad-implement.md`): Arena's three-slash split names normalised in five readers and INV-01's key, one duplicate `Crime` row removed; `fetch_target_pressure` warns on 5 of 38 true-fetch decks; `backup` → `counters` (1 pool tag).
- **2026-12-27 — tooling plan (12-27) batch A** (block `11-tooling-plan-1227-A-broad-implement.md`): full test suite about 9 min → about 80 s (pool index instead of a re-read per lookup, pytest-xdist, two memoized recommender helpers); the G-88 guard runs in the xdist controller only.
- **2026-12-14 — 14 working docs folded into their decks' notes and deleted; Batch E measured and DECLINED** (block `11-tooling-plan-dec-E-declined.md`, G-42 long form). The 2026-12 tooling plan is complete; its doc is deleted.
- **2026-12-14 — tooling plan (Dec) batch D** (block `11-tooling-plan-dec-D-broad-implement.md`): working docs carry a machine-readable status line (34 migrated); `scripts/cycle_docs.py` + a soft check_all sweep (14 due); CLAUDE.md's hand list replaced; NEXT-SESSION.md split to ~70 lines (records moved verbatim to HISTORY.md).
- **2026-12-14 — tooling plan (Dec) batch C** (block `11-tooling-plan-dec-C-broad-implement.md`): a name that resolves to nothing says why (on Arena but pool stale / not on Arena / typo / Scryfall unreachable) in resolve, screen, suggest-homes, card.py; wishlist --add names live-enriched cards; build_pool prints the new/gone delta and warns on an identical refetch (G-79). Also closed 13 finished Builder boards (owner).
- **2026-12-14 — tooling plan (Dec) batch B** (block `11-tooling-plan-dec-B-broad-implement.md`): board writes read versions from `<dump>/versions.txt` and refuse unpinned updates offline; `builder.py close`; the stale-reason sweep is one line (16 → 1); dead-search sweep skips discard riders (5 → 0); build.json backups pruned to 20. Plus the batch-A follow-on: three mass-removal holes (decks 100/106/53 int +1, 0 floors).
- **2026-12-14 — tooling plan (Dec) batch A** (block `11-tooling-plan-dec-A-broad-implement.md`; plan `.cycle/tooling-plan-2026-12.md`): scaling anaphor removal pattern (Moonlight Hunt; deck 115 int 12→13, 0 floors), anaphor parity test, `tier --to` uncounted-cut guard, own-blink out of the audit net (32→21 under-reads), `check_roles.py --suspects` + postedit step 4. Suite and check_all green.
- **2026-11-20 — suggest-homes matching fixes M1–M4** (block `11-homes-matching-broad-implement.md`): needs lane, artifact lanes, multiplier-feeder lane, generic top theme earns KEY through the overlay. KEY 218 → 158, known homes 4 → 11 of 16 on the 101-card ingest set; deck 30/86 rescue verdicts identical. Suite 2395 passed, check_all OK.
- **2026-11-02 — Builder alternate printings** (block `builder-printings-broad-implement.md`): view-only Arena
  artworks per card (`unique:art`, cached in builds/<slug>/printings.json; art sheets on the artifact). Builder plan
  complete; `.cycle/builder-scope.md` deleted. Board republished (v19).
- **2026-11-02 — Builder batch 4** (block `builder-batch4-broad-implement.md`): /pile-analysis, /draft-deck and
  /apply-changes wired to Builder projects (incl. request processing); `builder.py add-deck`; CLAUDE.md G-89.
- **2026-11-02 — Builder batch 3** (block `builder-batch3-broad-implement.md`): `builder.py site` (Pages, offline):
  builder.html picker + builds/<slug>.html; dashboard ⚒ link + Builder section; pages.yml build + verify;
  scenario 25, README, systems-map §5c.
- **2026-11-01 — Builder batch 2b** (block `builder-batch2b-broad-implement.md`): Compare view with ⇄ pairing and
  mana curve now/after; hidden-role markers (`builder.py hidden`); ownership tag + "I own exactly" queue → /ingest
  block; applied state; conflict warnings; undo (`u`); next-band hint. Board republished.
- **2026-11-01 — Builder batch 2 + 2a** (block `builder-batch2a-broad-implement.md`): generic `scripts/builder_template.html`;
  `builder.py render --target pages|artifact`; theme toggle, 2×2 row picks, inline note row, collapsible pane + hover
  preview, Protect/Unprotect requests, 672 px images with a thumbnail sprite (artifact versions cap at 511 files);
  Sultai board republished (v14–17) from `builds/sultai`; `.cycle/board/src/` retired.
- **2026-11-01 — Builder batch 1** (block `builder-batch1-broad-implement.md`): `scripts/builder.py` (new/add/place/
  reason/check/picks/derive) with `builds/<slug>/build.json` holding only hand-made content; derivation moved out of the
  Sultai board's refresh.py; `builds/sultai/` migrated (426 cards, 292 reasons, graded_at hashes); 14 tests + CLI help
  test; `check_all` soft sweep for reasons written against an older deck list; `/pile-analysis` Stage 6 keeps a pile as
  a build. Font pairing 1 recorded in `.cycle/builder-scope.md`.
- **2026-10-31 — deck-95 session tooling fixes 1–3** (block `deck95-tooling-broad-implement.md`): `tier --to` now
  runs on untiered and ≥2-band-mismatch decks (exit code held, not returned); the rationale audit's shorthand index
  derives the head of a comma-less legendary creature/planeswalker title (Sakashima, Emiel), front-face typed —
  roster diff 0; 78-brawl's three unheld printings repaired via `resolve --fix`. Net 3 − 0.
- **2026-10-23 — deck-89 tooling plan, Batch 4 — PLAN COMPLETE** (block `deck89-batch4-broad-implement.md`):
  token-vs-nontoken sacrifice flag measured and DECLINED (~5% precision; recorded in G-42's long form); deck 89's
  "4× worse" add ranks were pool size — `feedback` now prints the percentile. Plan doc deleted. Net 1 − 0.
- **2026-10-23 — deck-89 tooling plan, Batch 3** (block `deck89-batch3-broad-implement.md`):
  extra land drops → Ramp, replacement multipliers → Payoff, X-divided damage → Removal, engines counters
  payoffs. 0 tier floors; interaction +1 in decks 76/89; cuts #1 changed in deck 89 only. Net 4 − 0.
- **2026-10-23 — deck-89 tooling plan, Batch 2** (block `deck89-batch2-broad-implement.md`):
  typed basic fetches count only the basics they name; `consistency` discloses fetch pressure and
  proposes a basic rebalance (p75-calibrated, 17 of 124). Roster: 1 source count, 1 #1 land pick. Net 3 − 0.
- **2026-10-23 — deck-89 tooling plan, Batch 1** (block `deck89-batch1-broad-implement.md`):
  `wishlist --add` corrects an unheld printing to the pool's + a soft check_all sweep (1 live row);
  `pool.py --legal brawl` names the 60/100-card split. Net 3 − 1.
- **2026-10-20 — speed-up batch + roster refiles** (block `tooling-speedup-broad-implement.md`):
  four memos/rewrites from the Batch 6 profile, with every compared output byte-identical. check_all
  77→36s, dashboard 217→80s, swap --apply 6.9→2.7s, postedit ~305→118s, pytest 345→181s. Also
  35a/37a's four type misfiles were refiled with `deck.py move`. Net 0 − 0.
- **2026-10-20 — Brawl tooling plan, Batch 7** (block `tooling-batch7-broad-implement.md`): swap
  section placement is AUTOMATIC on an objective TYPE misfit, and a land always goes to the one land
  header. Role misfits warn. `--keep-section` opts out. Header claims are read from the HEAD only
  (260 → 57 flagged roster placements), and wrapped headers are one section. The first replay
  would have moved 73 lands. The final replay moves 4 of 4 real misfiles. Net 2 − 0.
- **2026-10-20 — Brawl tooling plan, Batch 6** (block `tooling-batch6-broad-implement.md`): PROFILE
  only, no code. The per-swap cost is not `swap`. `swap --apply` takes 6.9s; the tail around it
  does not: preflight (check_all) takes about 80s and `make postedit` about 305s, of which the dashboard is 227s. Hot
  spots: `classify_roles` re-run about 39× per pool card (151s of the dashboard), and
  `rationale_staleness`' shorthand genexpr (143s profiled of check_all). `load_legalities` and
  `discover_decks` are not memoized. Four ranked fix candidates are in the block. Net 0 − 0.
- **2026-10-20 — Brawl tooling plan, Batch 5** (block `tooling-batch5-broad-implement.md`):
  `wildcards --by-set [--decks …]` (from the DECKS, not the wishlist — it held 35 of 96 missing cards)
  and the `suggest --lands` owned-options footer; also fixed Batch 1's normaliser regression (SP//dr
  keyed as "sp"). Net 3 − 0; Batch 1 amended to 2 − 1.
- **2026-10-20 — Brawl tooling plan, Batch 4** (block `tooling-batch4-broad-implement.md`):
  `swap <id> --package "cut=add" …` — a no-write preview of several swaps (combined vector, tier
  floor, one legality check; per-pair identity ⛔ and section advisory). Net 1 − 0.
- **2026-10-20 — Brawl tooling plan, Batch 3** (block `tooling-batch3-broad-implement.md`): one-step
  `swap <id> --undo` — restores the swap's own backup (verified by re-applying the ledger swap to it)
  and drops its ledger row; refuses after any other edit or an unrelated `move`. Net 1 − 0.
- **2026-10-20 — Brawl tooling plan, Batches 1–2** (blocks `tooling-batch1-broad-implement.md`,
  `tooling-batch2-broad-implement.md`): (1) `///` names normalised through `lib.normalize_card_name`;
  a blank pool Legalities cell is UNVERIFIED, not illegal (Searing Soloist), pool rebuilt (31 blank
  rows filled), soft `check_all` count of blank rows; (2) `swap` warns on and REFUSES an add outside
  the commander's colour identity (Leonardo into deck 86). Net 2 − 0 and 1 − 0.
- **2026-10-09 — deck-34-tune tool gaps #2/#4/#5** (block `2026-10-34-tune-tool-gaps-broad-implement.md`):
  Card-advantage patterns (typed cast-from-top, multi-chapter Saga draw) — 14 decks CA +1/+2, 0 floors
  moved, 10 tier figures re-grounded; Zookeeper protected in deck 34; G-26 `no longer` residual logged. Net 2 − 0 = 2.
- **2026-10-07 — the STATE.md open follow-ons** (block `11-followons-broad-implement.md`):
  eleven items, net 7 − 0 = 7. Disclosure covers Vivid / creature-granted mana, land
  recommender prices gated colours (57 decks' #1 land pick moved), MV-cap target gate no
  longer reads removal, rationale audit `replace` cue + live-listing fix, arena header
  never moves to an older copy, P(tapland in first three drops), spread memo.

- **2026-10-03 — scan #11 Batch 9: docs + housekeeping** (BS11-55–60, 62–66). Block
  `11-batch9-docs-broad-implement.md`. Net 1 − 0 = 1. **Scan #11 complete** (BS11-80/81
  deferred).
- **2026-10-02 — scan #11 Batch 8: editor + dashboard** (BS11-42–53). Block
  `11-batch8-editor-dashboard-broad-implement.md`. Net 2 − 0 = 2.
- **2026-10-02 — scan #11 Batch 7: match record** (BS11-32/33/35/36/37/38). Block
  `11-batch7-matches-broad-implement.md`. Net 1 − 0 = 1.
- **2026-10-02 — scan #11 Batch 6: format drift** (BS11-06/13/14/15/17/18/40). Block
  `11-batch6-format-drift-broad-implement.md`. Net 7 − 0 = 7.
- **2026-10-02 — scan #11 Batch 5: recommender maths** (BS11-16/31/61/67–72/74). Block
  `11-batch5-recommender-maths-broad-implement.md`. Net 9 − 0 = 9.
- **2026-10-02 — Batch 4 follow-ons** (irregular plurals, subtype radar, K-09 figure; merge
  removal declined). Block `11-batch4-follow-ons-broad-implement.md`. Net 2 − 0 = 2.
- **2026-10-02 — scan #11 Batch 4: tagger accuracy** (BS11-75–79). Block
  `11-batch4-tagger-accuracy-broad-implement.md`. Net 5 − 0 = 5 | scripts/tag_synergies.py,
  scripts/check_patterns.py, pool rebuild, tests.
- **2026-10-01 — the test suite no longer reverts the real card library (G-88).** An editor
  test POSTed `/api/revert` without its fixture, so every pytest run (including the
  SessionStart hook's) restored the newest `.bak` over `card-library.csv`. Fixed the test,
  added an autouse library sandbox to `test_app_editor.py`, and a `tests/conftest.py`
  session guard over the data files, deck files and `.bak` names (watched it fail on the
  old test). Commit 10e273f.
- **2026-10-01 — three tool gaps from the deck 30 tune closed** (`/broad-implement`).
  G-33 gap 2: `doubler_best` prices a two-axis doubler (Doubling Season) on the axis the
  deck feeds most, and the tagger's `counters` rule reads "one or more counters" (12 pool
  cards). G-38: `deck_needs` reads `deck_color_sources` — 53 of 114 `--needs` headers
  changed, 0 now disagree with `consistency`. K-12: one-sided damage sweeps score Sweeper
  (15 pool cards; decks 30 and 56a +1 interaction). 0 tier floors moved. Block:
  `2026-10-three-tool-gaps-broad-implement.md`. Net 3 − 0 = 3 | scripts/deck.py,
  scripts/tag_synergies.py, pool rebuild, tests, G-33/G-38/K-12
- **2026-09-27 — six match-logging follow-ups from the first real play-by-play run.**
  The ingest now asks for a one-word reason per NEW loss and prints a ready `--annotate`
  line with the game details (0 of 191 rows had any hand column); `mtga-matches`
  anonymises the paste to `ME`/`OPP` and remembers its last copy's date (`all` copies
  everything); `--report --deck <id>` prints one deck's history, shown by `/tune-deck` 2e
  as context only; a new match with no play-by-play is named; and the newest of several
  same-named Arena decks wins the `#: arena:` header instead of warning every run (deck 58
  moved to its newest copy). Block: `2026-09-match-logging-followups-broad-implement.md`.
  Net 5 − 2 = 3 | scripts/parse_matches.py, tests, `/log-matches`, `/tune-deck`, G-74
- **2026-09-27 — the match digest (PR #196).** `scripts/mtga_extract.sh` reduces each
  game's play-by-play to one `[MTGA-GAME]` line; the parser fills On Play (blank cells
  only), mulligans, Turns and opponent colours/cards, naming cards via Scryfall's Arena-id
  lookup cached in `arena-cards.csv`. Seat read confirmed by the owner on nine real games.
  `.cycle/match-digest-plan.md` deleted as its header asked.
- **2026-09-27 — decks 17, 42a and 47 re-graded to A at the owner's call.** Each `#: tier:`
  block rewritten to argue the A (the old blocks argued a cap below the floor) and to carry
  the real risks as caveats; `tier` reads "consistent" and `--audit-rationale` is current on
  all three. Stale facts corrected in the same pass: 42a and 47 were called unplayed (3-3
  each, n=6), 47 "unbuilt with ten craft targets" (fully owned), 42a cited Hero's Downfall
  as staying (cut) and a 2.91 curve (live 3.14) | decks/17, decks/42a, decks/47
- **2026-09-26/27 — decks 17 and 30 tuned; three tooling holes documented.** Deck 17's
  manabase rebuilt from owned fixing plus several swaps (Oltec Matterweaver the one craft,
  also slotted into 21, 74a, 42a). Deck 30: fifteen owned swaps across six commits, green
  sources 12 → 15, cards under 90% on curve 33 → 21, floor held A at interaction 7 / card
  advantage 7. The tune surfaced three holes, written up under G-33, G-38 and K-12 by the
  `/sync-docs` pass rather than fixed — see Open follow-on.

- **2026-09-26 — G-87: a colour gated on a land TYPE was counted as a full source.**
  The Verge cycle ("Activate only if you control a Mountain or a Plains") and the MSH
  basic cycle ("…or if you control a basic land") read as FREE in `lib.land_production`,
  so `mana` / `consistency` / `pip_depth_warning` / the rationale audit all treated them as
  always on. Now `land_production` reports `gated` (subset of `free`), and
  `deck_source_profile` credits each by `lib.gated_source_credit` (P one of the two other
  lands on turn three carries a named type — the `_CHECKLAND_BASIC_FLOOR` framing), rounded
  per colour. Validated against a gate-honouring Monte Carlo on nine decks: tool Δ tracks
  sim Δ within ~1.1 points mean, against a 4.6-point bias removed. Roster: 93/114 decks
  run a gated land, 42 changed source counts (all down), **0 tier floors moved**. Three
  stale source figures re-grounded (decks 78, 68a) and deck 17's tier block rewritten.
  `_LAND_GATE_RE` registered in `check_patterns`; tests watched to fail with the pattern
  dead. Residuals (recommender half, `tapland_kind` basics-only twin, Leyline of the
  Guildpact, unaudited per-card %) are in the G-87 long form and under Open follow-on.

- **2026-09-23 — F-LAND-01/02/03: the checkland gate read the basic COUNT, never the
  basic TYPE, and `/tune-deck` was not running the land recommender at all.** Both
  shipped. `_TAPLAND_CHECK_RE` matches the generic "a basic land" AND the type-named
  cycle ("a Plains or an Island"); both collapsed to kind `check`, so a land gated on
  basics the deck does not run took the untapped premium — **81 (deck, land) pairs across
  54 of 114 decks**. New `lib.tapland_check_types`; `tapland_kind` takes `basic_types` and
  returns `unconditional` for an unmeetable gate. Roster diff: **79 scores moved, 91 rider
  labels corrected, 63 decks changed a row, 6 decks' #1 pick changed**, every one off a
  land it can never untap. `/tune-deck` step 5c now runs `suggest --lands` EVERY run.
  Three land swaps applied (deck 2 +2nd Fire Nation Palace; deck 1 +2nd Blazemire Verge
  and +2nd Blood Crypt for its two unconditional taplands). Block at
  `.cycle/blocks/2026-09-checkland-types-and-tune-deck-land-gate-broad-implement.md`.

- **2026-09-22 — F-CUTS-01 (plan-aware `cuts`) BUILT, MEASURED and DECLINED.** No
  production code changed. 40 hits over 205 cards in the only **8 of 114 decks (7%)** it
  could fire on; **25 clearly false, precision <= 37.5%**, against G-41's 22% and G-42's
  <=14%, both declined. It flags aggro FINISHERS as off-plan (Aurelia in two decks),
  re-opens G-60/G-83 on cost-reduced cards, fires backwards on deck 73a's own tap engine,
  and `_MANA_SOURCE_RE` matched a FIGHT spell. Decisive: it **could not fire on deck 1**,
  the case that produced it. Numbers in `.cycle/HISTORY.md`; block at
  `.cycle/blocks/2026-09-f-cuts-01-plan-aware-cuts-broad-implement.md`. Two zero-code
  residuals survive and are NEXT-SESSION item 0.
- **2026-09-22 — deck 1 tuned (six applied swaps).** Manabase rebuilt from 4 owned-but-
  unplayed Dark Fortress + Blood Crypt (B 13->17, cards below 90% on curve **15 -> 7**,
  Massacre Wurm 44.3% -> 66.4%), then Sawblade Skinripper, June, Slash, Rat King, Gisa and
  Doctor Doom in for Tome Blast, Diamond Pick-Axe, Kav Landseeker, Prickly Pair, Wick's
  Patrol and Fire Nation Raider. Protection **1 -> 3**, card advantage 6 -> 7, floor holds
  A. Two rare crafts outstanding (Slash, Rat King).

- **2026-09-21 — two role-pattern whitelist holes, surfaced by a deck-3 tune.**
  `Team pump / anthem` matched "of the chosen TYPE" and not "of the chosen COLOUR"
  (Heraldic Banner, Caged Sun scored zero roles; 0 decks run either — defensive).
  Card advantage had no topdeck-to-hand pattern, so Sidequest: Catch a Fish scored
  Ramp/fixing alone and **deck 73 sat a tier band low** — a live mis-grade, now
  C→B with its claimed B matching the floor. Roster diff 3 deck files / 1 band.
  Block: `.cycle/blocks/2026-09-topdeck-to-hand-and-chosen-colour-anthem-broad-implement.md`.
  **The first draft of the card-advantage pattern was wrong and the discipline caught
  it**: it used a same-sentence span on the theory that the sentence boundary
  separates card advantage from ramp. It does not — Risen Reef and three others put
  the card in hand only AFTER a battlefield sentence, and a tight span drops ten such
  cards. The discriminator is "reaches your hand at all". A test pinning the wrong
  theory had already been written and was rewritten before landing.
- **2026-09-20 — three tooling fixes surfaced by the deck 16/79 manabase work**
  (`.cycle/blocks/2026-09-manabase-recommender-tapland-taxonomy-broad-implement.md`).
  (1) `suggest_lands` had inherited `suggest` proper's skip-what-you-run filter, so it
  could not propose a SECOND copy of a land — the fix for most manabases. Now only the
  copy limit and basics exclude; an `In` column labels duplicates. **58 of 112 decks' #1
  land pick is now another copy.** (2) `tapland_kind`'s `conditional` bucket held FOUR
  families with opposite timing; `fast` and `check` now earn the untapped premium, `check`
  only when the caller passes a basic count over 12 (roster p25). 35 of 676 pool land rows
  move. (3) `check_all` now reports collection freshness (`collection_freshness_soft`).
  17 new tests, each mutant-verified.
- **KEY saturation in `fit_strength` — the earned generic signature (post-scan, user-requested)** | The filed control-flow defect: the signature branch is the function's FIRST statement and excluded `_GENERIC_TRIBES` but not `GENERIC_THEMES`, so it minted **97.3% of every KEY verdict** roster-wide while `role-gap` (1.5%) and `top-theme` (1.2%) were dead. A generic signature theme must now EARN its KEY via `structural_overlay_hit`; a specific one still mints alone; an unearned generic one FALLS THROUGH rather than being forced down. KEY 18.6% → 10.2%, p50 KEY decks per card **8 → 4**, and `top-theme` → **63.8%** / `role-gap` → **8.8%**. **A REJECTION was pinned in the tests and had to be cleared first** — an earlier tightening dropped deck 30 21% → 1% and demoted Innkeeper's Talent; that rejection stands and this is a different change, evidenced on the same deck: **deck 30's KEY rate does not move at all (27.7% → 27.7%)** and Innkeeper's Talent survives via the overlay. Measured LIVE at all THREE callers per G-40, with `tangential` invariant at every one — the first `screen` sample showed zero change and would have been a VACUOUS pass, so the population was measured (42 of 112 decks) and re-run where the path bites (5 of 8 moved) | scripts/deck.py, scripts/check_suggest.py, tests/test_deck.py
- **F2/F4 — the nonland mana-source disclosure, and a MEASURED DECLINE of the pay-life flag (post-scan, user-requested)** | F2: `consistency` prices every figure off the LAND count (G-35) while `suggest --ramp` recommends the nonland sources it cannot see — two surfaces disagreeing by construction, neither saying so, and **decks 23 and 41 had each independently hand-written the workaround into their own `#: notes:`**, which by this repo's rule means the RULE was wrong. New `uncounted_mana_sources`, printed by `consistency`, REPORT-ONLY (no figure moves — a rock is not a land drop, and that exclusion was never the bug; its SILENCE was). Rules reused from `lib.land_production` so the disclosure and the land count cannot drift, which buys the spend-only / granted-ability exclusions free. **75 of 112 decks, 76 cards, hand-checked 74/76.** The first two measurements were WRONG — a hand-rolled regex said 40 decks, and `_MANA_SOURCE_RE` (the existing primitive, one caller) said 89 at far worse precision: G-40 fired exactly as written. F4: **DECLINED after measurement, not built.** Bar pre-registered at ~50%; the broad form scores **22%** (46% shocklands/equip costs, 26% cheap-not-upside, **6% BACKWARDS** — "ward—pay 5 life" is the OPPONENT's cost, G-42's own signature), and the narrow form fires on **1 of 112 decks** off 7 pool cards — **not deck 41**, the deck that motivated it. The shape was wrong: every `_COST_UPSIDE` rule encodes a cost that FEEDS something, and paying life feeds nothing | scripts/deck.py, tests/test_deck_models.py
- **F1/F3 — the board-presence axis and the rationale audit's self-disclosure (post-scan, user-requested)** | Came out of the deck 41 tune: the deck read WEAK while clearing an A floor, and **no tool measured board presence at all** — `grep board_power scripts/` returned nothing and the sum was hand-rolled six-plus times in one session. New `board_power` (quantity-weighted printed power over FRONT-face creatures), report-only in `stats` and `tier`, never in `tier_band` — pinned by a test that two decks differing only in creature SIZE land in the same band. It is a SEPARATE axis, measured: **r = −0.147 against a ±0.188 noise band at n=112**, distribution min 23 / p10 37 / p50 54 / p90 73 / max 120. Three limits disclosed rather than guessed: unknown `*`/X power (**70 of 112 decks**, 124 copies — a bare sum would under-report on 62% of the roster), tokens (read ZERO), and Vehicles (counted apart, 10 decks). `deck_quality_vector` had a SECOND in-loop creature tally beside it — removed, 0 diffs across 112 decks. F3's half: deck 41's board-power figure **went stale twice in one session while `--audit-rationale` reported it CURRENT**, because an unregistered figure is unauditable; registered now, with `_FIG_RANGE_AFTER` (the WORDED form of `_ARROW_AFTER` — the roster writes "went 41 to 57") so the delta's FROM side is not flagged, and `audited_figure_keys()` derived from the pattern table so the audit PRINTS what it can price | scripts/deck.py, scripts/check_patterns.py, tests/test_deck_models.py, tests/test_deck.py
- **BS14-01/02/03 + doc sync — the hybrid blind spot's remaining surfaces (post-scan, user-requested)** | BS13 fixed the probability model; `deck.py mana` and the DASHBOARD still repeated the blanket "castable with any of their colors", which is the sentence that made deck 14 look fine. Both are source-aware now via the same `binding_pips`, printing `⚠ BINDS as {X}` — **34 hybrid entries flagged roster-wide**; `cmd_mana` had been computing its source profile AFTER the report it needed to inform. KEEPABLE joined `_figure_lookup` (11 roster claims, 0 wrong, but it drifts on every manabase change), with its own past-tense guard because the shared history cue reaches neither a cue INSIDE the match nor one AFTER it. **The WORD-SPELLED figure was measured and DECLINED** — ~10–20% precision, since "one" and "two" are ordinary prose (the G-78 bar). Doc sync closed all three BS13 items: the "hybrids are strictly easier" premise was stated in FOUR places | scripts/deck.py, scripts/build_dashboard.py, CLAUDE.md, docs/gotchas.md
- **BS13-01/02 — the hybrid zero-source blind spot and copula figures (post-scan, user-requested)** | **A hybrid pip with ZERO sources of one half was priced as NO constraint**: every probability surface dropped the hybrid half on the premise that a hybrid is strictly easier, which is true everywhere except at zero, where `{B/G}` IS `{B}`. **41 cards across 24 decks**, all of them SKIPPED ENTIRELY by the cast-on-curve table rather than shown wrong; 27 overstated by 5+ points; worst deck 14's Long Feng at **100% against a true 52.5%**, invisible while its strictly easier `{B}{B}` twin off the same 11 sources was flagged at 65.1%. New `binding_pips` wired into both probability surfaces; **0 of 111 tier floors moved** (verified against a stashed baseline). And the audit's figure patterns require the number ADJACENT, so a copula was invisible — G-26 had recorded that residual for a year unmeasured: **23 roster claims, 6 wrong**, all five live ones corrected (deck 27's cap rested on a false figure and is now a RE-GRADE CANDIDATE with the letter untouched). One exclusion earned by the sweep: a number re-qualified by a SPEED word is a profile sub-count, not the axis total | scripts/deck.py, tests/test_deck.py, 5 deck files
- **BS12-01/02 — the prose budget and the figure registry (post-scan, user-requested)** | Asked whether the project carries too much text. Measured: the always-on budget is CLAUDE.md's 24k words, not the 177k total — `docs/gotchas.md` is opt-in and `HISTORY.md`/blocks are read by workflow commands — and of ~1,179 numeric tokens only **~40 are LIVE claims**; the rest are dated history that cannot rot. Four rules trimmed (G-27 648→266, G-84 551→276, G-33 384→226, G-09 367→286, **−896 words**), narrative MOVED to gotchas.md (**+1229**), so the project gained prose while the session budget shrank. **The 15-LINE cap that should have prevented this measured the FORMATTING**: two of the four sat on a SINGLE line and all four passed it, and wrapping a trimmed rule turned a passing 1-line bullet into a failing 21-line one. Now `WORD_CAP = 300`, derived from p90 (224). `figure_drift` 14 → 21 registered figures, each through the real predicate; **five of the seven were already stale**, plus a sixth in the same sentence — all re-grounded | CLAUDE.md, docs/gotchas.md, scripts/check_docs.py, tests/test_check_docs.py
- **BS11-01/02/03 — the doubler active voice and fit-pass saturation (post-scan, user-requested)** | `doubler_axis` matched only the PASSIVE voice of the global replacement, so **Doubling Season — the card the mechanic is named after — scored None on BOTH its axes** and `cuts` ranked it deck 78's 2nd-weakest card while that deck's rubric entry names it as the thesis. Active branch added to the tokens and counters patterns, requiring the literal "twice that many" so Doc Samson's plus-N stays out and scoped away from Vorinclex's opponent-halving clause. Pool 71 → 76 doublers, **0 lost**; roster diff **0 of 111 tier floors, 1 of 111 cuts top-3** (deck 78, Doubling Season moving DOWN — the intended direction). `suggest-homes` gained a roster-wide KEY-saturation warning (`_HOMES_KEY_SATURATED = 0.15`, derived from p75 of a measured 75-card distribution), the twin of `screen`'s pile-wide 0.40. `/ingest` Stage 3c now splits new-to-the-LIBRARY from new-to-the-ROSTER. **check_suggest's doubler probe tested only the passive form and so could not have caught this** — extended, watched-it-fail | scripts/deck.py, scripts/check_suggest.py, tests/test_deck.py, .claude/commands/ingest.md
- **G-02 recompute fix (post-scan, user-requested)** | `effective_avg_mv` and `cheat_cost_cards` recomputed mana value from the RAW `A // B` cost instead of `load_mana`'s front-faced `entry[1]`; the printed avg MV `stats`/`tier` render disagreed with the vector's on **27 of 112 decks, up to +0.45** (0 after). `cheat_cost_cards` was latent (0 of 616 `//` rows carry an alt cost). Report-only, so **no floor moved and nothing flagged** — gated now by `check_agreement`'s ninth pair `_agree_avg_mv` (roster sweep + synthetic split-cost control, watched-it-fail both halves) | scripts/deck.py, scripts/check_agreement.py, tests/test_deck_models.py, CLAUDE.md, docs/gotchas.md
- Template sync v1.23.0 → v1.33.0 | `.claude/commands/broad-scan.md`, CLAUDE.md, docs/cycle-config.md
- Tier-3 re-evaluation; state-and-measurement half adopted | `.cycle/`, `.claude/commands/`, CLAUDE.md
- Skill-discoverability fixes | tune-deck Stage 8 handoff, systems-map promoted to intent
  router, three skill descriptions de-truncated
- Broad scan #9 (audit only, no writes) | 8 findings, 4 batches
- **Batch 1** | F1 pool-first synergies + F4/F8 stale figures | scripts/deck.py, CLAUDE.md,
  ROADMAP.md, decks/15, decks/40
- **Batch 2 + follow-ons** | F1b model-vs-store agreement pair (mutation-proven), F3 four
  roster-shape figures, K-09/G-30 amended, ROADMAP PROVISIONAL 51→55 | check_agreement.py,
  check_docs.py, test_gates_fire.py, CLAUDE.md, docs/gotchas.md, ROADMAP.md
- **Batches 3 + 4** | F2 sub-majority dashboard warning + Scenario 19, F5 four wishlist
  roster loops, F6 twelve editor guard/endpoint tests (mutation-proven), F7 absent-token
  bypass retired | build_dashboard.py, wishlist.py, app.py, test_app_editor.py, CLAUDE.md
- **Post-mortem fixes 1-3** | `swap` now reports an unmet gate on the ADD (probe built
  POST-CUT, so a cut that removes the gate's only enabler shows); a CHOSEN-TYPE payoff
  overlay (`type_scale_*`, floor 7 / key 13 / cap 12 calibrated from the roster's
  p25/p75/p90) wired into `suggest-homes` and `cut_keep_score`; the self-consuming-resource
  flag measured and DECLINED | scripts/deck.py, scripts/check_patterns.py, tests/test_deck.py
- **Follow-ons + /sync-docs** | `unmet_gate` wired into BOTH recommenders, which exposed and
  fixed three defects in the primitive (self-supply, reminder text, G-66's token residual):
  82 dead-gate hits over 4,520 craft picks -> 12, all 12 genuine. Three other follow-ons
  measured and declined. New anchor G-84; G-66/G-06/G-40/K-09/G-42/K-13 updated; G-84's pool
  count registered in `figure_drift` | scripts/deck.py, scripts/check_docs.py,
  scripts/check_patterns.py, tests/test_deck.py, CLAUDE.md, docs/gotchas.md
- **Scan #10 Batches 1 + 2** | BS10-03 card-advantage hole ("put the rest into your hand",
  4 pool cards wholly missed; 0 tier floors moved, deck 67 prose re-grounded 4->5), BS10-05
  `suggest`'s ranking window + `feedback`'s rank distribution (median 407), BS10-06
  `pool.py --regex` (K-13's effect-shape search, which had a rule and no tool), BS10-07 the
  ◊ discounts `effective_avg_mv` does not price (14 of 43 decks), BS10-08 a split card's
  BACK half needing a colour the deck lacks (0.46% roster-wide, transform DFCs correctly
  excluded) | scripts/deck.py, scripts/pool.py, CLAUDE.md, decks/67-warpwright/deck.txt
- **Scan #10 Batch 3 + follow-ons** | BS10-04 the `artifacts` tagger hole (273 pool cards,
  1.71%; pool tag 158 -> 415; 0 tier floors, `cuts` top-3 on 5 decks, `suggest` top-20 on 27;
  deck 47/51 `#: tier:` figures re-grounded per K-12), the dashboard craft table wired for
  `back_off` + `craftTotal` (re-measured at that caller: 0.42%), the four reminder-regex
  copies consolidated into one `lib.REMINDER_RE` (0 disagreements across 15,977 texts), and
  two `figure_drift` registrations (K-15's 273, G-85's 14-of-43) | scripts/tag_synergies.py,
  scripts/check_patterns.py, scripts/lib.py, scripts/deck.py, scripts/build_dashboard.py,
  scripts/check_docs.py, CLAUDE.md (new K-15 + G-85), docs/gotchas.md, decks/47, decks/51

- **Scan #10 Batch 4** | BS10-01 permanent steal/exchange added to `Removal (spot)` (91 of
  98 pool cards had scored nothing; 48 Threatens deliberately excluded on the permanence
  line; 20-of-20 hand validation) — **1 of 112 tier floors moved**, deck 47 B → A. BS10-02
  REFUTED and its exclusion re-affirmed in place. K-12 consequences: deck 47's tier block
  rewritten, deck 43's `#~ note:` re-grounded 5 → 6, CLAUDE.md's tier-floor spread
  67/41/60% → 68/40/61% | scripts/deck.py, decks/47, decks/43, CLAUDE.md, docs/gotchas.md

## Pending / not yet done
- **PLANNED 2026-10-20 — Brawl tooling plan (9 items from the decks 84–86 builds), 7 batches:**
  Batches 1–7 DONE and docs SYNCED (plan complete). Plus Batch 1's open half: suggest/screen/cuts still exclude
  a blank-Legalities row silently.
- **PLANNED 2026-10-07 — deck-32 tooling follow-ons, four `/broad-implement` batches, in order:**
  - **Batch A — DONE 2026-10-07** (block `11-batchA-tune32-followons-broad-implement.md`; also fixed the name-only re-add DUPLICATE row it exposed): G-22 `figure_drift` — refresh the two ledger figures in CLAUDE.md and give ledger-count entries a relative tolerance (~10%) so a tune stops re-firing the warning; and `wishlist.py --add` APPENDS a `--target` token to an already-listed row (never replaces it, never touches Note; validates the id) instead of skipping it — G-82/G-19 text updated.
  - **Batch B — DONE 2026-10-07** (block `11-batchB-tune32-followons-broad-implement.md`; 8 tier floors moved down — owner to re-read 18/40a/47/51 and 22/22-standard-brawl/67/68): classifier — steal Auras (`you control enchanted creature|permanent`, 9 pool cards) into `Removal (spot)`; token-copy / clone effects (≈95 zero-role cards) into `Payoff / engine`, excluding self-copies ("a copy of it"); a report-only **TEMPO** line beside interaction in `stats`/`tier`/`quality` (stuns, one-turn taps, BOUNCE) that never feeds `tier_band` (G-25's shape); and **BOUNCE MOVES OUT of interaction into tempo** (owner, 2026-10-07 — the permanence line applied consistently; 167 of 194 pool bounce cards scored `Removal (spot)`; simulated: 6 of 119 decks' tier floors drop, 13 decks run bounce-only interaction). Roster before/after diff that ASSERTS zero errors; re-ground every `#: tier:` figure the sweep names and report the floor moves (letters are the owner's call); `role_baseline` + `check_roles --tags` (K-09) + tests; CLAUDE.md rubric/G-24/G-25/K-12 text.
  - **Batch C — DONE 2026-11-02** (block `11-batchC-legend-copy-broad-implement.md`; flags 8 of 37 copy decks at 0.67; docs synced): legend-rule advisory in `deck.py targets` — copy effects that KEEP legendary status vs the deck's legendary creatures, reusing B's copy predicate; report-only, calibrated on the roster so it does not saturate (G-07).
  - **Batch D — DONE 2026-11-02** (block `11-batchD-suggested-why-broad-implement.md`; extractor extended for screw/flood — owner re-installs extract.sh on the Mac; docs synced): `Suggested Why` (match-digest decision 2) — new matches.csv column through the existing `_is_own_earlier_schema` migration; pre-registered rules keep / screw / flood from the `[MTGA-GAME]` facts, printed with evidence in `_print_loss_prompt`; `--review` and an accept step that writes confirmed reasons through the `--annotate` writer; agreement measured after 20 confirmed losses. G-74, `/log-matches`, README.
  - **Tuning-pass holes (decks 12/18/40, 2026-10-08) — three more batches:**
  - **Batch E — DONE 2026-10-08** (block `11-batchE-castability-sweep-broad-implement.md`; floor 50% by T4 → 30 cards / 19 of 117 decks; docs pending /sync-docs): maindeck castability sweep + X-spell on-curve pricing. (1) A soft `check_all` roster sweep and an `audit` column for a MAINDECKED card casting on curve below ~50% by T4 with ≥4 sources of its colour (thin-colour shape: deck 18's two W lords at 44% on 4 W sources, deck 08's {B}{R} 2-drops at 43–48% on 4 R) — `pip_depth_warning`/`consistency` already compute it but only recommendation surfaces ask (G-40 shape). Measured 2026-10-08: 22 decks have a T1–4 card under 50%, 7 of them X-spells. (2) `consistency` books an X-spell's turn at X=0 (Fblthp 65% "T2", Wan Shi Tong, Day of Black Sun, Triceraton Commander) — price it at a minimum useful X or list it apart, so the sweep does not inherit those false alarms. Calibrate the floor on the roster (G-07); report-only, never `tier_band`.
  - **Batch F — DONE 2026-11-02** (block `11-batchF-target-gate-families-broad-implement.md`; type presence kept off the recommenders after measuring at `suggest`; docs synced): `targets` gate families it misses. "if at least N mana was spent to cast it" (Ultros, Sahagin, The Prima Vista — 19 pool cards; deck 18 had 1–2 qualifying spells, found by hand), type-presence clauses "if you control a <type>" (Mana Sculpt's Wizard clause with 2 Wizards in deck 40; ~49 pool cards by a rough regex, measure precision first), and "enters … if none of them were cast" (Satoru in deck 12, 2 enablers). Report-only, G-66/G-76 shape; roster diff.
  - **Batch G — DONE 2026-11-02** (block `11-batchG-fetch-taplands-convoke-broad-implement.md`; also fixed `unpriced_discount_cards` missing every keyword discount; docs synced): lands + convoke disclosure. (1) `lib.tapland_kind` treats "sacrifice: search for a basic land, put it onto the battlefield tapped" (Hobbit Hole) as a TAPPED land — today `suggest --lands` scores it as an untapped dual (11.5, no `·tapped`). (2) `consistency`'s cast-on-curve table discloses convoke/board-paid discounts it does not price (Winnowing read 59% in deck 18), reusing `unpriced_discount_cards` (G-85) so the surfaces cannot disagree.

- The unapplied cross-deck homes and earlier proposed swaps — NEXT-SESSION.md §0-current.
- Two G-67 role-pattern holes, baselined not fixed: Eluge and Cheering Crowd (Kitnap closed by Batch B 2026-10-07)
  (conditional mana) — K-12's long form has the probe. (Soul Immolation closed 2026-10-01.)

## Open follow-on items
- **2026-12-29 — with the owner:** whether a spell you can also play as a land counts in full toward the tier floor (decks 91, 94, 96, 110, 124 would read B without them).
- **2026-12-28 — `parse_matches.py --report` crash FIXED:** the same format bug sat in four places (play/draw, opponent archetype, the log tables, and `--report --deck`); every rate now goes through `_read_of`, pinned at the 20-game floor by `TestEveryRateTableSurvivesTheReadFloor`.
- **2026-12-28 (batch E) — deck 34's `#: archetype:` line says changelings grow under Diligent Zookeeper;** its own notes (2026-10-09) say it skips them. A header wording fix, with the owner.
- **2026-12-28 (batch D) — paid-search lands (Shire Terrace, Demolition Field) read slightly high in the land simulation;** `TestOwnManaFetch` pins it as deliberate and only deck 89 runs any. `lands --all` over the full roster is untimed.
- **2026-11-20 (block `11-homes-followons-broad-implement.md`) — CLOSED:** the rainbow-fixer overlay priced Planet-token makers (Gaseous Anomaly and five more) as if the land tapped for any colour; type-scoped doublers (Harmonic Prodigy, Splinter, Katara, Twinflame Travelers, Naban, Bifur, Sanctum of All) were counted against the whole deck (G-33's known gap); 21 Star Trek subtypes were missing from the tagger's vocabulary.
- **Still open from the 2026-11-20 homes work (needs an owner call before building):** the needs lane ranks by NEED only, so a premium answer that upgrades a deck's weakest removal is never offered (Sheoldred's Edict → 98/87/92); and no lane reads what a blink deck gains from an enters-the-battlefield feeder (Deanna Troi / Mikaeus → deck 95). Also: type-scoped doublers now read 12–19 scoped triggers against the `triggers` floor of 20, which was calibrated on unscoped counts — they still show ✱ in `cuts`, but `suggest-homes` KEY for them now rests on theme, not the doubler lane.
- **CLOSED 2026-11-02 (block `11-carddraw-keywords-broad-implement.md`) — Classifier holes surfaced by deck 96's draft (2026-11-01), acknowledged in role_baseline.txt by postedit:** Jin-Gitaxias, Core Augur ("draw seven cards" at end step) and Dictate of Kruphix ("draws an additional card") score NO card-advantage role — both are pattern holes (G-67). Notion Thief (draw replacement) likewise. The mill cards (Archive Trap, Glimpse, Maddening Cacophony, Fraying Sanity, Sphinx Mindbreaker, Ashiok Nightmare Weaver) score zero because opponent mill is a clock with no role by design (G-62) — not holes. Measure before widening (K-14: diff the floors).
- **REST CLOSED 2026-11-05 (block `11-pending-groups1-3-broad-implement.md`): Ajani's 0, Yangchen ch. I, proliferate built; pack availability, `--from-deck` and the check_all runtime measured and left (38 s fresh; reasons in the block). — TRIAGED 2026-11-02 (constellation → enchantments·payoff via a new text-read enchantments theme, battalion → go-wide·aggro, seek → card draw; ascend/conjure/partner stay baselined; the conditional/modal draws below are closed except Ajani, not in the pool) — 2026-11-01 — the six keywords from the 2026-10-31 ingests are BASELINED, not themed** (ascend, battalion,
  conjure, constellation, partner, seek) so CI could go green for the PR. Baselining is the reversible half of K-01;
  the per-keyword THEME call is still open (constellation → enchantments and battalion → go-wide/attack look like
  real synergies; partner is deckbuilding-only; seek is already read as card advantage by the role classifier).
  Re-run `check_keywords.py --all` and triage one at a time, with a pool rebuild + roster diff per K-10.
  Also from that session (record, measure first): conditional/modal card draw unread
  (Galadriel's mode, Glorious Sunrise, Elder Gargaroth, Tidus, Ajani Unyielding +2); Ajani, Strength of the Pride's 0
  not a Sweeper; Yangchen's chapter-I exile; proliferate has no role; no pack-availability signal for
  `wildcards --by-set`; no `reconcile_crafts --from-deck`; check_all now 2–5 min.
- **PARTLY CLOSED 2026-11-05 (block `11-pending-groups1-3-broad-implement.md`): Ravenous Tyrannosaurus's attack trigger now scores; the rest stand. — Surfaced by the 2026-10-21/22 deck-88 (Samut) pile analysis (record only, G-67):** no role for Ravenous Tyrannosaurus's attack trigger (its power to a creature), Emperor Apatzec Intli IV's "seek a creature card", Earth's Mightiest Heroes' creatures-onto-the-battlefield, Inspiring Call's "draw a card for each creature with a +1/+1 counter", or Black Panther, Wakandan King's {3} move-counters-and-draw; Red Hulk's enrage ping reads Burn, not removal. And nothing models Start-your-engines speed or Samut's +X/+0, so `stats` warns Tifa, Martial Artist's power-7 gate is "conditional" off printed power. The working doc `.cycle/88-samut-pile-analysis.md` was deleted on owner sign-off; `git show` it for the batch verdicts.
- **CLOSED: Avengers: Under Siege 2026-11-05 (block `11-pending-groups1-3-broad-implement.md`); Duskmantle's activation cost no longer reads as U/B production (G-35). — Surfaced by the 2026-10-21 deck-87 (Loki) pile analysis (record only, G-67):** Leader, Super-Genius and Black Cat, Cunning Thief score NO role though both are card advantage (CLOSED 2026-11-02 — both count now) (connive engines read only as `Payoff / engine`); Avengers: Under Siege scores no interaction though chapter II is a one-sided sweep (2 damage to each non-Villain creature and each opponent); and `suggest --lands` lists Duskmantle, House of Shadow as a U/B producer while it makes only {C} (the `{U}{B}, {T}: mill` cost read as production — a `land_production` bug). The working doc `.cycle/87-loki-villains-pile-analysis.md` was deleted on owner sign-off; `git show` it for the rest.
- **CLOSED 2026-11-05 (block `11-pending-groups1-3-broad-implement.md`) except the Kitsa note: Oko's −2/−0 and the Gangly Stompling hybrid label. — Also from 2026-10-09 (small, unfiled):** Oko, Lorwyn Liege's "+1: -2/-0" scores `Removal (spot)` — a false positive (measure roster-wide before narrowing); `deck.py check` labels a hybrid (Gangly Stompling `{2}{R/G}`) an off-colour stray "(cost unknown)" while `mana` reads it as hybrid; deck 33's Kitsa flex note says "if crafted" though Kitsa is owned.
- **2026-11-05 (block `11-pending-groups1-3-broad-implement.md`): (3) early_drops excludes X spells — CLOSED; (1) changeling named-type payoffs measured and left unbuilt (34 pool changelings, 2 deck files; G-84). — Surfaced by the 2026-10-09 deck-34 tune:** (1) named-type payoffs satisfied by changelings are invisible to `suggest`/`screen` (G-84's NAMED half — measure first); (3) `early_drops` counts X spells at X=0 (96 cards / 62 decks; `consistency` prices X=2) — needs a tier-floor diff.
- **CLOSED 2026-10-06 (`/broad-implement` of these follow-ons, block `11-followons-broad-implement.md`):** the KEY-saturation misattribution, the arena-header-moves-back case, the nonland disclosure's Vivid/granted silence (plus three any-colour spellings), the 42a `replace` cue, the comparison-cue blind spot inside a `Measured:` listing, the G-87 recommender half and the checkland type gate, P(tapland in the first three drops), the G-02 loader sweep (no live instance), the `unmet_gate`-at-`redundancy` re-measure (it found the MV-gate bug below), and the `tier_floor_spread` memo. Found already closed: the overlay power restriction (BS11-16), `doubler_axis` and `deck_needs` (2026-10-01). Re-measured, still nothing to build: the BS10-01 Threaten residual (0 live) and wishlist checklands (0 rows).
- **Surfaced by the 2026-10-07 deck-32 tune (not yet built):**
  - **CLOSED 2026-10-07 (Batch B) — Steal Auras score ZERO interaction** — "You control enchanted creature" (Kitnap, Control Magic, Confiscate, Lay Claim, In Bolas's Clutches… 9 pool cards). A PATTERN hole (G-67): permanent removal-equivalent, Tractor Beam only scores via its "doesn't untap" clause. Fix + roster before/after diff.
  - **Stun-counter effects score no interaction — ALREADY DECIDED, do not build.** 61 pool cards. BS10-02 (2026-09-14) refuted this exact filing: a stun is a ONE-TURN tempo effect, and the `Removal (spot)` neutralization block draws the line at PERMANENCE ("The exclusion stands. Do not re-file it." — deck.py, NEUTRALIZATION comment). Re-filed 2026-10-07 by mistake; closed.
  - **CLOSED 2026-10-07 (Batch B) — Copy effects have no role at all** — 95 pool cards (Echocasting Symposium, Multiversal Incursion, Ember Island Production, Mockingbird…) read "role not auto-detected", so `cuts` ranks a copy deck's ENGINES as its weakest cards (Relm's Sketching 1/36, Multiversal Incursion top). Extravagant Replication alone scores Payoff/engine. Family disagreement (G-67).
  - **CLOSED 2026-11-02 (Batch C) — No legend-rule check for copy decks** — deck 32 ran 17 legendary creatures of 24 against five copy effects that keep legendary status; nothing reports "copy effects that preserve legendary vs legendary targets". A `targets`/`engines` advisory, report-only.
  - **CLOSED 2026-10-07 (Batch A) — `wishlist.py --add` cannot add a second Target to an existing row** (G-82 deliberately leaves existing rows alone) — making Uthros Psionicist target `82; 32` took a scripted CSV edit. G-77's shape: the tool owes the mechanical form (`--add-target`?).
  - **CLOSED 2026-10-07 (Batch A) — G-22's two `figure_drift` entries drift on EVERY swap** — `applied swaps with a rank` (1112 → 1135) and `median add rank` (375 → 387) are counts over a ledger every `swap --apply` appends to, so the soft warning re-fires after any tune. Re-measure and update, and consider a tolerance or dropping the count.
- **CLOSED 2026-11-05 (block `11-pending-groups1-3-broad-implement.md`) (G-66). — A typed non-creature card MV gate was unbuilt (G-66 residual, 2026-10-06).** "Return target nonland permanent card with mana value 3 or less" (Primary Research, Season of the Burrow), "instant or sorcery card with mana value N or less" (Daring Waverider, Seifer), "artifact card with mana value 1 or less" (Tezzeret) — the old bare gate counted CREATURES for these; the narrowed one reports nothing. A gate that counts the named type is the fix; measure precision at `redundancy` and `suggest` per G-40.
- **`wishlist --rank` could pass its Target deck's basics and lands to `_land_value`** (checklands and now gated colours). Re-measured 2026-10-06: still 0 checkland rows in the wishlist, so unmeasurable — revisit when one is wishlisted.
- **CLOSED 2026-11-02 (Batch D) — The match digest plan's decision 2 was unbuilt: a `Suggested Why` column** the owner
  confirms in one reply (owner, 2026-09-25). What shipped asks for the word with the game
  details beside it and suggests nothing. Build it only if the owner still wants a
  suggestion; it would slot into `parse_matches._print_loss_prompt`.
- **Best-of-three play-by-play is unverified** — `mtga_extract.sh` assumes game N is the
  Nth `MatchScope_Game` result; no Bo3 log has been read.
- `_central_themes`' relative cutoff moved deck 79's reported count 11 → 8 with no deck
  change (two new tagged lands raised the top weight). Report-only; documented in the
  deck's notes rather than filed as a defect.
- The `or creature` guard in `_ARTIFACT_MATTERS_RE` costs the genuine either-type cards an
  artifact deck would copy or sacrifice (Three Steps Ahead is the measured instance). It is
  holding back 236 cards — do not relax it without re-measuring BOTH sides.
- A roster before/after harness must ASSERT zero errors. Mine called `tier_band(vec, cards=…)`,
  which takes only `vec`, so 112 decks errored identically on both sides and the diff reported
  the answer I expected from a probe that ran nothing (G-63's vacuous shape). The `cuts` half
  compared a set's repr, whose order is nondeterministic (G-54).
- G-84's DFC front-face question is closed as "all-faces is the better approximation", NOT as
  correct. A per-face availability read (transform vs modal vs saga-back) would settle it;
  G-63's column list still does not name TYPE on this path.
- `figure_drift` now covers 13 of CLAUDE.md's ~1,100 numeric claims (K-15 and G-85 joined
  2026-09-14). The rule for what earns an entry is written down; the registry is still
  hand-kept and its misses still invisible.
- `synergies` LIST ORDER now comes from the pool (258 pure re-orderings). Nothing measured
  moved; any surface showing "the first N themes" shows the pool's order.
- Regression scenarios 5–8 and 10–19 need a person at a browser; several never walked.

## Decisions made (so the next session doesn't re-litigate)
- **Brawl tooling plan (owner, 2026-10-20):** an off-identity add is REFUSED on `swap --apply` and
  warned in the dry run (no --force); section placement becomes AUTOMATIC by default, warning when
  it cannot place the card; undo is ONE step, not a history.
- **Same-named Arena decks: the NEWEST wins (owner, 2026-09-27).** An edited deck is
  re-imported as a new Arena deck and the old one deleted, so copies are expected and the
  latest `LastUpdated` is correct. Two DIFFERENTLY named claimants are still a conflict,
  and the comparison is typography-only — never `_name_key`, whose gloss strip reads
  "X (old)" as a copy of "X".
- **Never fill a loss reason in yourself.** `/log-matches` Stage 1d asks the owner; the
  game details say what happened, not what decided it.
- **BS10-02 IS REFUTED, NOT DEFERRED. Do not re-file it.** The one-turn tap-down family
  (39 cards, disjoint from the 37 permanent ones) is excluded because a one-turn effect is
  TEMPO, not an answer — widening it adds 36 cards to the axis the tier floor grades on,
  which is the BS2-06 failure. The same permanence line makes BS10-01 exclude Threatens, so
  the two decisions agree rather than merely coexist.
- **Before widening a role bucket, read the comment AT the exclusion.** A measured gap is
  evidence that a pattern does not match something; it is not evidence that it should.

- **`artifacts` is NOT an `_TYPE_MATTERS` entry, deliberately.** That table's first pattern
  matches 427 pool cards for artifacts — every "destroy target artifact", i.e. artifact HATE
  tagged as synergy. The mechanism is right for Equipment and wrong for Artifact.
- **BEING an artifact is deliberately untagged** (~19% of the pool would destroy the theme).
  G-83's `cost_scale_resource` already answers "how many artifacts does this deck field" from
  the TYPE LINE.
- **`lib.REMINDER_RE` takes the stricter `[^()]` form** for all five call sites. Measured
  identical on 15,977 texts; the four original NAMES stay as aliases because
  `check_patterns`' registry is keyed by (module, attribute name).

- **BS10-08 DECLINES the ambiguous middle rather than guessing.** There is no `layout`
  column, so a transform DFC and a modal one are indistinguishable by cost alone — and
  Norman Osborn / Bruce Banner are the two cards G-58 already cites as this exact mis-bin.
  Only an Adventure/Room back or instant-or-sorcery-on-both-faces qualifies (213 of 308);
  the 157 creature/land-faced DFCs stay unflagged. A modal DFC with a creature back is a
  KNOWN, ACCEPTED false negative — G-76's scope line, report nothing over reporting a guess.
- **BS10-07 and BS10-08 are DISCLOSURE, pinned out of every score** (G-25 / G-60's rule:
  a score change on a fuzzy signal is what this file keeps having to undo). Do not
  "finish" either by feeding it into `tier_band`.
- **`_UNPRICED_DISCLOSE_FLOOR` is p75 of its own axis, not 1.** At >=1 the note fires on
  83% of the decks that can see it — the G-07 saturation shape. 32% at the chosen floor.
- **BS10-06 does not add a fifth reminder-regex copy.** `pool.strip_reminder` lazily proxies
  `deck._REMINDER_RE` for the same reason `pool.classify_roles` proxies its model: `--regex`
  must answer the same question about a card that `classify_roles` does (K-09).

- `load_card_meta` is POOL-first for Synergies and LIBRARY-first for colours. Colours were
  deliberately left alone — the finding was about tags, and re-sourcing identity is a
  separate, wider change.
- A BLANK pool cell never overrides a library tag set (0 such cards today; the guard is for
  the next pool rebuild).
- The two tags the override drops (`fear` on Wraith, `undying` on Shadow of the Goblin) are
  Scryfall ability-NAME artefacts, the K-01 shape — dropping them is a correction.
- Tier-3 `/audit`, `/plan`, `/implement`, `/systems-map`, `/setup-cycle` stay UNVENDORED.
- PROJECT_HEALTH.md deliberately NOT created (no vendored writer for it).
- **The self-consuming-resource flag (G-42's mirror) is DECLINED, measured.** 44 (card, deck)
  pairs fire on the roster and **23 read BACKWARDS** — 12 fetchlands (they REPLACE what they
  sacrifice) and 11 sacrifice outlets in decks whose plan is sacrificing, which is G-41's
  cost-as-upside saying the opposite thing. At best 3-6 of the rest are real: <=14% precision,
  against the ~45% at which G-27 declined the `#: notes:` scan. The narrow non-optional form
  has **0 live instances**. Structural reason: a sacrifice is a CHOICE, and the same text is
  upside in one deck and conflict in another - separated by the deck's PLAN, which no text
  model here holds.
- The BLANKET converters (Arcane Adaptation, Leyline of Transformation) are EXCLUDED from the
  chosen-type family rather than counted: they INVERT the term. The pattern is ANCHORED at the
  clause start — unanchored it also swallowed Lifecraft Engine, a genuine member.
- **FRONT-ONLY subtype counting is DECLINED, measured**: of 35 roster DFCs whose faces differ,
  25 are creature->creature transforms (all-faces over-counts) but 10 have a NON-creature
  front where front-only counts a hard ZERO. It trades 25 over-counts for 10 silent zeroes.
- **The NAMED-type overlay half is DECLINED, measured**: 124 pool cards, but `tribal` already
  serves the 92 where the card IS that type, and the noun extraction misfires on the rest.
- **Caching `type_scale_support` is DECLINED**: 1.3% of `suggest-homes`, and a cache keyed on
  an unhashable list is the G-71 hazard.
- Gate patterns read reminder-STRIPPED text EXCEPT the library-search family — a fetch rider
  lives only in its reminder, and a global strip deletes G-75's worked example silently.
- The full history of what was decided against lives in `.cycle/HISTORY.md`.

## Where I left off
**2026-12-30 (latest) — printing choice built** (block `11-printing-choice-broad-implement.md`); decks 126–129 drafted and tuned. Not in a pull request yet. **Next:** the owner tries one chosen artwork in Arena's import; four swap suggestions wait on boards 127–129.

**2026-12-29 — `deck.py coverage` built** (block `11-coverage-command-broad-implement.md`); all six tooling gaps are closed; PR 241 merged. Then coverage gained game plans, common themes and side mechanics (not in a pull request yet). **Next:** the owner leans to white-blue Birds (Kastral) as the next Brawl draft, perhaps as an aggro fliers deck, and still has the call on spell lands and the tier floor.

**2026-12-29 — tooling gaps 1–5 and three small limits done** (block `11-tooling-gaps-broad-implement.md`). **Next:** the owner's call on spell lands and the tier floor; a pull request for `56718ab` onward, not asked for.

**2026-12-29 — land planner basics and sac-land rules done, 17 spell-land swaps applied** (block `11-land-planner-basics-sacland-broad-implement.md`). **Next:** the owner's choice on the 26 other spell-land swaps (NEXT-SESSION.md), and a pull request for `56718ab` onward, not asked for.

**2026-12-28 — tooling plan (12-27) batch E done; the plan is complete and deleted** (block `11-tooling-plan-1227-E-broad-implement.md`). **Next:** the owner's calls listed in NEXT-SESSION.md, and a pull request for batches A to E, which has not been asked for.

**2026-12-28 — tooling plan (12-27) batch D done** (block `11-tooling-plan-1227-D-broad-implement.md`). **Next:** batch E (notes, due write-ups, figure tolerances). A pull request for A to D has not been asked for.

**2026-12-28 — tooling plan (12-27) batch C done** (block `11-tooling-plan-1227-C-broad-implement.md`): `deck.py lands`. **Next:** batch D (planner across decks, land placement in `suggest-homes`, Command Tower pricing), then E. A pull request for A, B and C has not been asked for.

**2026-12-27 — tooling plan (12-27) batch B done** (block `11-tooling-plan-1227-B-broad-implement.md`): three-slash names normalised at every ingest door and in INV-01's key, a report-only warning for fetch lands that outnumber their targets, `backup` themed. **Next:** batch C (land swap planner, one deck), on the owner's go-ahead.

**2026-12-27 — tooling plan (12-27) batch A done** (plan doc deleted with batch E). **Next:** batch B (three-slash names, a fetch-target warning, the `backup` keyword), then C (land swap planner).

**2026-12-20 (latest) — role holes + Builder pairs done** (block `11-role-holes-builder-pairs-broad-implement.md`; ROADMAP T1-6/T1-7). Root cause of the pair bugs was the board DB deep-merging maps. **Next:** republish the obeka board with the fixed page; the figure-drift and due-doc follow-ons.

**2026-12-14 (latest) — the 2026-12 tooling plan is COMPLETE** (A–D landed, E declined, plan doc deleted); 14 due working docs folded. **Next:** owner's call — the "Open:" notes in decks 81/93/94/97/103/104/110.

**2026-12-14 (latest) — tooling plan (Dec) batch D done** (block `11-tooling-plan-dec-D-broad-implement.md`). **Next:** fold the 14 due working docs (`python3 scripts/cycle_docs.py --due`), then batch E (measure first).

**2026-12-14 (latest) — tooling plan (Dec) batch C done** (block `11-tooling-plan-dec-C-broad-implement.md`). **Next:** batch D (working-doc lifecycle), then E (measure first).

**2026-12-14 (latest) — tooling plan (Dec) batch B done** (block `11-tooling-plan-dec-B-broad-implement.md`). **Next:** owner names the finished boards to `close`; batches C (stale-pool "not found"), D (working-doc lifecycle), E (measure-first engine-conflict flag).

**2026-12-14 (latest) — tooling plan (Dec) batch A done** (block `11-tooling-plan-dec-A-broad-implement.md`). Moonlight Hunt reads as removal; `tier --to` holds back a possibly-uncounted interaction cut; `check_roles.py --suspects` lists 9 (3 real mass-removal holes: Battle of Wolf 359, Blasphemous Edict, Crime // Punishment). **Next:** owner's call — the 3 holes (follow-on), or batches B–E.

**2026-12-01 (latest) — follow-on done** (block `deck110-followon-interaction-traits-broad-implement.md`): the removal-upgrade lane reads `answer_types`, `_NONCREATURE_ANSWER_CUES` is retired; 74 of 1,379 candidates' visible upgrade rows changed. Suite and check_all green. **Open:** a return-from-exile repeater (Mechtitan Core) is unread by `removal_repeaters`.

**2026-12-01 (latest) — deck-110 tooling plan batch 6 done; the plan is COMPLETE and its doc deleted** (block `deck110-batch6-broad-implement.md`; earlier batches in `deck110-batch12-` / `-batch3-` / `-batch4-` / `-batch5-`). `stats` splits interaction reach by type and flags a thin mix (7 decks); `suggest --interaction` prints `fills:` / `also:` and takes `--sort gap`; the check_suggest harness no longer leaves a synthetic cost-scale memo behind. Suite and check_all green. **Next:** owner's call; open follow-on is moving `interaction_traits` onto `answer_types` (measure first).

**2026-11-30 (latest) — deck-110 tooling plan batch 5 done** (block `deck110-batch5-broad-implement.md`). `stats` and `tier` now name a deck's enters-trigger removal and the cards that repeat it (entering-scoped doublers, copies, spell copiers, enter-as-a-copy, recursion, blink), each reaching only the types it names. 111 decks hold a piece, 53 a repeater. Report-only. Suite and check_all green. **Next:** batch 6 (the removal recommender's Also / fills-a-gap column and the interaction-mix flag).

**2026-11-30 (latest) — deck-110 tooling plan batch 4 done** (block `deck110-batch4-broad-implement.md`). An "if you do" loot is not card advantage; a −6+ ultimate's emblem no longer counts toward interaction or card advantage; `stats` prints a report-only removal PERMANENCE split (5 misreads in 325 roster cards read). 16 decks changed; deck 48's floor A→B (claimed B, owner approved). Ten decks' prose re-grounded. Suite and check_all green. **Next:** batch 5 (removal-multiplier disclosure), then 6.

**2026-11-30 (latest) — deck-110 tooling plan batch 3 done** (block `deck110-batch3-broad-implement.md`). Card advantage now reads Deep Space 9's upkeep cheat, a repeating graveyard recast, Improvisation Capstone's exile-until-you-cast and a DRAFT; library tuck variants and 3+ stun counters score as removal (owner's calls; 1–2 stun stay tempo). Paradigm alone measured and rejected. 16 decks changed, 0 floors; nine decks' tier prose re-grounded. Suite and check_all green. **Next:** batch 4 (over-counts + removal-permanence split); clear the four now-redundant hidden marks on the vraska board.

**2026-11-30 (latest) — deck-110 tooling plan batches 1 and 2 done** (block `deck110-batch12-broad-implement.md`; plan `.cycle/deck110-tooling-plan.md`). Batch 1: the Builder stale check no longer reads a shared legend short name ("Urza") as a mention; the tempo line reads a one-turn steal and "can't block" (15 decks' tempo rose, 0 floors); the interaction profile discloses a flash grant ("+12 with Gandalf the White in play", 10 decks). Batch 2: `lib.fetch_delivery` scores a fetch by how its basic arrives (owner's premiums), a fetch reads as making mana for land synergy and its self-sacrifice does not count, and an exact tie puts the turn-one-untapped land first; #1 land pick changed in 18 of 147 decks. Suite and check_all green. **Next:** batch 3 (card-advantage under-counts plus library tuck and 3+ stun counters as interaction).

**2026-11-29 (latest) — tooling plan batch F done (option 1, seed decks); the plan is complete and its doc deleted** (block `11-tooling-plan-F-broad-implement.md`). `builder.py new <slug> --seed [--format --colors --commander]` boards a pile on a placeholder deck at `builds/<slug>/seed.txt`; the page shows "Seed deck" and hides floor / tier gap / Arena import; `apply` and `picks` skip a seed; `attach <slug> <key> <id>` swaps the drafted deck in under the same key so marks carry over. **Next:** the owner's Vraska board marks.

**2026-11-29 (latest) — tooling plan batch E done, F stopped after its audit** (block `11-tooling-plan-EF-broad-implement.md`). `suggest-homes`: removal UPGRADE rows (≤2 of the lane's 5, beat the deck's weakest instant/sorcery answer on two of four axes); a BLINK lane (own-blink text, floor 6 / key 9) with a counter-reset warning; two scope cues (monocolored permanent, noncreature edict). Test set KEY 168 → 170, known homes 8 → 9 of 16. F (deckless boards) is ~180 template sites — **Next:** the owner picks an F option (seed-deck board / true deckless / leave it); the owner's Vraska board marks.

**2026-11-29 (latest) — tooling plan batches C and D done** (block `11-tooling-plan-CD-broad-implement.md`). `targets` grades instant/sorcery and noncreature-spell payoffs against those counts per 60 (flurry measured and dropped); `quality`/`tier`/`stats`/`consistency` print the card count against `legal`'s size rule; a reanimation note (`free_return_note`) discloses MV 5+ creatures a deck returns free (13 of 149 files, deck 109 the worked case). **Next:** batches E (homes lanes: removal upgrade at two-of-four, blink ETB) and F (pile-first boards).

**2026-11-29 (latest) — tooling plan batches A and B done** (block `11-tooling-plan-AB-broad-implement.md`; plan `.cycle/tooling-plan-2026-11.md`). Builder publishing: `publish-plan --mark <paths>`, the page/sheet tie guard, a sorted sprite, `--batches N`. Authoring: `builder.py suggest` (both swap halves with `pair`), the ✉ Tell Claude board button (comments capability, names the cards), `reason --add`. Vraska and Zuko boards republished with `{db, user, comments}`. **Next:** batches C–F (owner decisions recorded in the plan); the owner's Vraska board marks.

**2026-11-20 (latest) — suggest-homes matching fixes done** (block `11-homes-matching-broad-implement.md`). Follow-ons: fixer overlay reads Gaseous Anomaly's token; Harmonic Prodigy's type-scoped doubling (G-33 gap); figure drift. **Next:** owner's calls on the scoped cuts (decks 84, 86, 95, 78-brawl, 23), then /sync-docs for the drift.

**2026-11-07 (latest) — apply-changes speed fixes done** (block `11-apply-speed-broad-implement.md`). `check_all.py --cached` replays the last green run over an unchanged tree (41 s → 0.15 s; preflight and `make postedit` use it, and /apply-changes runs postedit before preflight); the dashboard reads the pool once, caches pip parsing and filler castability, and fetches git history on a thread pool (97.6 s → 45.5 s, byte-identical); `swap --package … --apply` applies pairs in one process (5 pairs 23.1 s → 8.9 s, identical deck and ledger). Suite and check_all green. Also this day: deck 97 rounds 2–3 (Never Alone for Contagion Engine, −Mountain +Forest, −Mirrex +Reflecting Pool) and the Mirrex `entry` source fix. **Open follow-ons:** `--before=<date>` time-of-day nondeterminism in the dashboard's 7-day window; `builder.py apply` could use `--package --apply`; the session hook could use `--cached`.

**2026-11-05 (latest) — pending Groups 1–3 done** (block `11-pending-groups1-3-broad-implement.md`). Builder: render writes `.cycle/board/.manifest.json`, publish-plan lists unused published files as removals and checks the 511-file cap (the board sits AT it; 8 pile cards are settled out of both decks and are the owner's prune call); 255 stale Sultai reasons re-read (210 corrected, 45 unchanged); builder tests use `tests/fixtures/builder-glarb.txt`. Small fixes: `check` labels hybrids from local costs; power-only shrinks leave Removal (34, 96 A→B floors); G-85 + tier-spread figures. Classifier: six role holes (non-X damage sweeps, self-exile wipes, Yangchen, Tyrannosaurus, coloured-pip cost reduction, triggered scaling mana — 34 pool cards, 9 decks interaction +1, 0 floors) and proliferate → Payoff/engine (31 roleless cards); `targets` reads the typed non-creature MV gate (36 pool cards); `early_drops` excludes X spells (66 decks, 0 floors). 16 `#: tier:` figures re-grounded. Measured and NOT built: blank Legalities (0 rows), changeling named-type half (2 decks; G-84 declines it), `reconcile_crafts --from-deck` (a deck path already works), check_all runtime (38 s), Bo3 and pack availability (need data). Suite 2397 green, check_all OK. Board v51. **Next:** owner decisions — the 8 prunable pile cards, the Sultai verdict stars (Thranduil 108 / Glarb 129 stale), Glarb adds; three pre-existing `#~ note:` figures (decks 24, 28, 50).

**2026-11-04 (latest) — Builder open items closed** (block `11-builder-open-items-broad-implement.md`): verdict staleness uses the reason rule (Sultai verdicts 426 → 51 / 180); `apply` records unpaired adds/cuts in recommendations.csv (`Source` builder); the board page saves only the fields the owner changed and never `reply`/`replyTo` (the reply race), and the skills write board records with `update`; `builder.py publish-plan` lists the page and images to republish (24 missing images sent, board v45); docs synced (G-89 + long form, README, systems map §5c, scenario 25). **Open:** the owner's "unprotect Teferi's Tutelage" mark; a PR if wanted.

**2026-11-04 (latest) — Builder items 4–8 done** (block `11-builder-items4-8-broad-implement.md`): settled marks keep a `done` history and each apply writes a `log` entry; reasons go stale only when a card they concern moves (Sultai 426 → 231, all real); note replies and Claude's suggested cuts live on the board; the deck panel counts cuts to go. The Sultai board's database was cleaned first (71 settled marks cleared, 11 bench marks added; the owner's "unprotect Teferi's Tutelage" mark is awaiting their call). **Open:** republish the board; /sync-docs for G-89 / README / systems map / scenario 25; verdict staleness still uses the old rule.

**2026-11-03 (latest) — Builder items 1–3 done** (block `11-builder-apply-broad-implement.md`): `builder.py apply <slug> --db <dump>` (or a copied block) plans and, with `--apply`, writes the board's picks through deck.py's own writers, then prints a `cleanup.json` to write back to the board so applied marks cannot return; bench reconcile retires builder lines for cards now in the deck and lists the rest (`--retire-bench`). Owner chose options 1+3 after the dry run found 25 stale add marks and 9 bench lines the Pages copy held. **Open:** one-time clearing of the Sultai board's stale add marks (owner to confirm); /sync-docs for G-89, README, systems map §5c. Deck 96 (Glarb) trimmed to 100 and tuned this session.

**2026-11-02 (latest) — card-draw holes + keyword themes done** (block `11-carddraw-keywords-broad-implement.md`). Seven card-advantage shapes (64 pool cards, 37 decks up, 0 tier floors); an enchantments theme read from text (101 pool cards) so constellation could be themed; battalion and seek themed; 18 decks' `#: tier:` card-advantage figures re-grounded. PR #216 merged; branch restarted from main. Suite + check_all green (5 soft). **Next:** a PR if the owner wants one.

**2026-11-02 (latest) — Builder one-deck item 5 done** (block `11-builder-verdict-sections-broad-implement.md`): on a one-deck build, Compare's candidate column is grouped by verdict, best first, with ✗ collapsed and remembered; the Sort menu drops Verdict. All five single-deck items are done. Suite + check_all green. **Next:** /sync-docs for items 1–5 (G-89, README, systems map §5c, scenario 25), then a PR.

**2026-11-02 (latest) — Builder one-deck items 1–4 done** (block `11-builder-one-deck-broad-implement.md`). A one-deck build opens on Compare, with the piles as a toolbar filter, a live curve in the deck panel, and no deck letters or per-deck filter options; two-deck pages unchanged. PR #215 (batches C/D/F/G + back faces) merged; the branch restarted from main. Suite + check_all green. **Next:** item 5 (group the pile by verdict), then /sync-docs (G-89, README, systems map §5c, scenario 25).

**2026-11-02 (latest) — tooling Batch G done; all planned tooling batches (A–G) are complete** (block `11-batchG-fetch-taplands-convoke-broad-implement.md`). Fetches with no own mana read tapped; consistency marks unpriced discounts ◊; `unpriced_discount_cards` now reads keywords (31 decks' counts rose, G-85 figures re-measured). Suite + check_all green. Docs synced (G-35, G-85 + long forms, README). **Next:** a PR for Batches C/D/F/G + back faces, not opened yet.

**2026-11-02 — tooling Batch F done** (block `11-batchF-target-gate-families-broad-implement.md`): `targets` reads mana-spent, type-presence and not-cast gates; type presence stays off `unmet_gate` (it doubled suggest's 'needs' rows with riders). Suite + check_all green. Docs synced (G-66 + long form, README). **Next:** Batch G.

**2026-11-02 — tooling Batch D done** (block `11-batchD-suggested-why-broad-implement.md`): `Suggested Why` + `--review` / `--accept`, extractor counts lands per turn by zone. Suite + check_all green. **Operator:** re-install extract.sh on the Mac (Stage 0), check one suggestion on the first paste. Docs synced (G-74 + long form, README, systems map §5b, scenario 9 / C-12). **Next:** Batch F/G.

**2026-11-02 — tooling Batch C done** (block `11-batchC-legend-copy-broad-implement.md`): `deck.py targets` prints a legend-rule advisory for copy effects that keep legendary status (flags 8 of 37 copy decks at a 0.67 legendary share). Suite + check_all green; PR #214 had merged first and the branch was restarted from main. Docs synced (G-66, README, tune-deck 2c-bis, systems map, gotchas long form). **Next:** Batch D/F/G.

**2026-11-02 — Builder Batch C done; the picks-workflow plan is complete** (blocks `builder-batch0-verdicts`, `-batchA-cuts`, `-batchB`, `-batchC`; plan doc deleted). **Open:** new_build's deck key "B" can collide with the shared pile; sync-docs for scenario 25 and G-04 (flex --add).

**2026-11-02 (latest) — Builder Batch B done** (block `builder-batchB-broad-implement.md`): undecided filter, bulk marks, one-undo gestures, move requests, `deck.py flex --add`. **Next:** Batch C (multi-deck polish).

**2026-11-02 (latest) — Builder Batch A done (choosing cuts)** (block `builder-batchA-cuts-broad-implement.md`); Option 2 pile moves (60 → Fits neither) and in-text mana symbols landed just before. **Next:** Batch B, then C.

**2026-11-02 (latest) — Sultai board fully re-graded**: 259 stale reasons + 467 pre-draft verdicts (325 cards) refreshed against the live lists (analysis doc §12); `builder.py check sultai` clean. 104 pile moves suggested by the new grades, NOT made — awaiting the owner. **Next:** owner's pile-move call, then plan Batch A.

**2026-11-02 (latest) — Builder Batch 0 done (verdict stars)** (block `builder-batch0-verdicts-broad-implement.md`); 75-brawl got the owner's synergy-first package (9 swaps, commit 3218c87). Plan doc since deleted (all batches landed).
**Next:** plan Batch A (cut picker with previews, Compare inspect slot, package view, "needs a cut"), then B, then C.

**2026-11-02 (latest) — Builder complete** (all four batches + alternate printings). Next: /sync-docs for two G-35 figures.

**2026-11-02 (latest) — Builder batch 4 done** (block `builder-batch4-broad-implement.md`). Suite green, check_all OK.
**Next:** the last approved Builder item — view-only alternate Arena printings; /sync-docs for two G-35 figures.

**2026-11-02 (latest) — Builder batch 3 done** (block `builder-batch3-broad-implement.md`). Publishes on the next merge to main.
**Next:** Builder batch 4 (skills wiring, request processing, CLAUDE.md entry), then alternate printings.

**2026-11-01 (latest) — Builder batch 2b done** (block `builder-batch2b-broad-implement.md`). check_all OK.
**Next:** Builder batch 3 (Pages integration: builder.html, dashboard link/section, deploy check, scenario 25).

**2026-11-01 (latest) — Builder batch 2 + 2a done** (block `builder-batch2a-broad-implement.md`). check_all OK, suite green.
Re-render the board with `python3 scripts/builder.py render sultai --target artifact --out .cycle/board` after any deck swap.
**Next:** Builder batch 2b (compare view, hidden roles, ownership queue, applied state, conflicts, undo, floor, curve).

**2026-11-01 (latest) — Builder batch 1 done** (block `builder-batch1-broad-implement.md`). check_all OK, suite green.
**Next:** Builder batch 2 (generic template + `builder.py render`), per `.cycle/builder-scope.md`.

**2026-10-31 (latest) — deck-95 session tooling fixes 1–3 done** (block `deck95-tooling-broad-implement.md`).
check_all OK; pytest 1 FAILED, pre-existing (the six unindexed keywords from today's ingests — see Open follow-on).
**Next:** the keyword triage to turn CI green, then /sync-docs (G-26, `tier --to`).

**2026-10-25 (latest) — Ozai-pile tooling fixes done** (block `ozai-tooling-broad-implement.md`): identity-as-production fallback (Duskmantle), compound hand-attack clause, modal-bullet card advantage (Black Market Connections), firebending as a combat-only nonland disclosure. Suite green, check_all OK, 0 tier floors moved; G-35/K-12 + long forms updated. Ozai deck then DRAFTED as deck 92 (Phoenix King), pile doc deleted. **Next:** owner answers deck 92's four open questions and sets its tier.

**2026-10-25 (latest) — deck-90 follow-on batch done** (block `deck90-followon-broad-implement.md`): empower-Jace card advantage, energy/counter/Gate-bounded lands, card.py broken pipe, deck 89's Izoni/Zopandrel note, CLAUDE.md figure drift. Hand attack as interaction MEASURED (9 decks, 0 floors) and left report-only for the owner. Suite 2222 passed, check_all OK. **Next:** /sync-docs for both deck-90 batches.

**2026-10-25 (latest) — deck-90 tooling batch done** (block `deck90-tooling-broad-implement.md`): X-drain and every-basic-type fixer pattern holes, seek as card advantage (battlefield seeks are ramp), a report-only HAND ATTACK line, and the every-land-a-five-colour-source disclosure. Suite 2217 passed, check_all OK, 0 tier floors moved. **Next:** /sync-docs (K-12, G-25, G-35, G-67, figure drift from deck 90's addition). Deck 90 (Spirit World) is mid-tune with the owner; its notes carry the bench.

**2026-10-23 (latest) — deck-89 tooling plan COMPLETE** (blocks `deck89-batch1..4-broad-implement.md`).
Suite 2211 passed, check_all OK. Docs SYNCED 2026-10-23 (G-42, G-22 + long forms, README feedback). **Open for
the owner:** deck 89's notes wrongly call Izoni and Zopandrel token-only sacrificers.

**2026-10-23 (latest) — deck-89 tooling plan, Batch 3 done** (block `deck89-batch3-broad-implement.md`).
Suite 2210 passed, check_all OK. Docs SYNCED 2026-10-23 (K-12, G-23 + long forms). **Next:** Batch 4 (measure-first:
nontoken sacrifice; central-theme count vs chosen-add rank).

**2026-10-23 (latest) — deck-89 tooling plan, Batch 2 done** (block `deck89-batch2-broad-implement.md`).
Suite 2205 passed, check_all OK. Docs SYNCED 2026-10-23 (G-35/G-36/G-37 + long forms, README consistency). **Next:** Batch 3 (role + engine
patterns), then Batch 4 (measure-first).

**2026-10-23 (latest) — deck-89 tooling plan (`.cycle/deck89-tooling-plan.md`), Batch 1 done**
(block `deck89-batch1-broad-implement.md`). Suite + check_all green. Docs SYNCED 2026-10-23 (G-19, G-08,
C-01, README, gotchas G-19; CLAUDE.md's live-analysis list corrected from one to seven). **Next:** Batch 2 (typed basic-fetch colours, basics-vs-fetchers disclosure, basic-rebalance hint).

**2026-10-20 (latest) — Brawl tooling plan, Batch 7 done; THE 9-ITEM PLAN IS COMPLETE**
(block `tooling-batch7-broad-implement.md`). Suite 2186 passed, check_all OK. Docs SYNCED 2026-10-20 (G-05/G-77, README,
/apply-changes, systems-map, gotchas G-05). The speed-up batch and the 35a/37a refiles are DONE too
(block `tooling-speedup-broad-implement.md`). **Next:** the PR for the branch; then the remaining
follow-ons (blank-Legalities exclusion in suggest/screen/cuts, apply-flex undo, systems-map timings).

**2026-10-20 (latest) — Brawl tooling plan, Batch 6 done** (profile only; block
`tooling-batch6-broad-implement.md`). **Next:** Batch 7 (automatic section placement). Then optionally
a speed-up batch from the block's ranked candidates (classify_roles memo, rationale_staleness guard,
load_legalities/discover_decks memo, `_power_seed` hoist), each needing a byte-identical diff.

**2026-10-20 (latest) — Brawl tooling plan, Batch 5 done** (`wildcards --by-set`, lands owned
footer, SP//dr normaliser regression; block `tooling-batch5-broad-implement.md`). Suite + check_all
green. **Next:** Batch 6 (profile only), then 7 (auto section placement). Docs for Batches 4–5 SYNCED
2026-10-20 (G-06, G-19, G-37, G-63, README, /tune-deck, /apply-changes; 0 drift). Docs for batches 1–3 SYNCED
2026-10-20 (G-06/G-09/G-56/G-63, C-01, README, /apply-changes; 12 stale figures refreshed, 0 drift).

**2026-10-09 (latest) — deck 34 (Zoologist) tuned across ten waves, then tool gaps #2/#4/#5
implemented** (block `2026-10-34-tune-tool-gaps-broad-implement.md`). Suite + check_all green.
**Next:** follow-ons #1 and #3 above (each needs a roster measurement), then the owner's open calls.

**2026-10-03 (latest) — scan #11 Batch 9 implemented; SCAN #11 IS COMPLETE** (block
`11-batch9-docs-broad-implement.md`): hook surfaces a check_all crash, gates/validate answer
`--help`, `/refresh` corrected per G-18, ROADMAP currency pass, figure_drift denominators
registered (CLAUDE.md now 72/77 of 114), INV-06 → `make refresh` (+ the recipe detector now
catches a partial chain — it found one live in verify_ingest), NEXT-SESSION §0 retitled with
a 2026-10-03 stamp. Suite + check_all green. **Next:** the owner's open calls (three loss
reasons, tier letters 55/60/78, deck-55 FRA ownership), browser scenarios 20–23, then a
fresh `/broad-scan` or `/roadmap` when the next cycle starts. Deferred: BS11-80/81.

**2026-10-02 (latest) — scan #11 Batch 8 implemented** (block
`11-batch8-editor-dashboard-broad-implement.md`): BS11-42–53. Editor Add aliases + validates
the set (INV-01b), Revert carries `lib_token` and re-adds pruned mana rows (INV-02), bare-list
save refused; dashboard toast is a live region, copy fallback honest, JS colours on tokens,
MV-0 curve bucket, roster-panel failures shown + WARNed, Pages annotates WARNs. Suite +
check_all green; dashboard rebuilt. **Docs for Batch 8 synced** (G-15, scenarios 4/17/19 +
new 20–23, C-10, README, gotchas.md G-15/G-72). **Next:** Batch 9 (docs: BS11-55–60, 62–66). Deferred: BS11-80/81.

**2026-10-02 (latest) — scan #11 Batch 7 implemented** (block
`11-batch7-matches-broad-implement.md`): BS11-32/33/35/36/37/38. Voids record and restore the
prior result (`void (was L): …`); padded deck ids are stored canonical; VOID is excluded from
report rows, the loss tally and swap_outcomes; `--sync-names` sees Arena parenthetical renames
and no longer splits "Dino"/"Dinosaur". Suite + check_all green. **Docs for Batches 6 + 7
synced** (G-08/G-30/G-73/G-82, the per-60 Brawl bullet, gotchas.md long forms, README,
/log-matches). **Next:** Batch 8 (editor/dashboard: BS11-42–53), then Batch 9 (docs).

**2026-10-02 (latest) — scan #11 Batch 6 implemented** (block
`11-batch6-format-drift-broad-implement.md`): BS11-06/13/14/15/17/18/40. Format names now go
through `normalize_format` / `pool_format_key` on the rotation, lands, pool --legal and resolve
paths; 100-card scaling reaches cuts/fit_strength/audit/mana; Command Tower reads the commander's
colours. 0 tier floors / cuts rankings moved. Suite + check_all green. **Next:** `/sync-docs` for
Batch 6, then Batch 7 (matches: BS11-32/33/35/36/37/38).

**2026-10-02 (latest) — scan #11 Batch 5 implemented** (block
`11-batch5-recommender-maths-broad-implement.md`): BS11-16/31/61/67/68/69/70/71/72/74. The
structural-overlay gate now honours each floor (305 KEY verdicts → role-player); consistency's
source advice is a JOINT plan; front-face fixes in target_counts / x_cost_cards /
card_advantage_split. 0 tier floors, 0 cuts rankings moved. Suite + check_all green.
**Next:** `/sync-docs` for Batch 5, then Batch 6 (format drift: BS11-06/13/14/15/17/18/40).

**2026-10-02 (latest) — Batch 4 follow-ons implemented** (block
`11-batch4-follow-ons-broad-implement.md`): irregular-plural tribes (5 cards gain their tribe),
a soft `unknown subtype` radar for the embedded type list, K-09 figure 350. The `--merge`
stale-tag removal was DECLINED (design: it cannot tell auto from hand tags). Suite + check_all
green. **Next:** `/sync-docs` for Batch 4 + follow-ons, then Batch 5 (BS11-16/31/61/67–72/74).

**2026-10-02 (latest) — scan #11 Batch 4 implemented** (block
`11-batch4-tagger-accuracy-broad-implement.md`): BS11-75/76/77/78/79. Tribal tags resolve
against the real type list; blink/graveyard/burn false positives closed; one spelling per
theme. Pool rebuilt with the stamped query (16,047 rows); 0 tier floors moved, cuts top-3
changed in 10 of 114 decks. Full suite and `check_all` green. **Next:** `/sync-docs` for
Batch 4 (K-09 figure 348→350 is the one soft drift), then Batch 5 (recommender maths:
BS11-16/31/61/67–72/74).

**2026-10-02 (latest) — scan #11 Batch 3 implemented** (block
`11-batch3-search-filter-semantics-broad-implement.md`): BS11-39/34/41/54. The new card.py
agreement pair found load_card_meta's pool-first tag correction missing front-named DFC rows;
fixed in the same batch (10 cards, 8 decks). Full suite and `check_all` green; gallery and
dashboard rebuilt. **Next:** `/sync-docs` for Batch 3, then Batch 4 (tagger: BS11-75–79 —
needs `make refresh` (network) and a roster diff).

**2026-10-02 (latest) — scan #11 Batch 2 implemented** (block
`11-batch2-deck-legality-parse-gates-broad-implement.md`): BS11-01/02/03/04/05/07/08/09/10/11/12/73.
Full suite and `check_all` green; dashboard rebuilt (its paste matcher gained the OVERSIZED flag).
**Next:** Batch 3 (search filters: BS11-39/34/41/54), then 4–9 as listed below. Docs for Batch 2
need a `/sync-docs` pass (the block lists them). Also today: deck 23 swapped Origin of the
Avengers for Captain America's Shield (owner's swap).

**2026-10-02 (latest) — scan #11 Batch 1 implemented** (block
`11-batch1-ingest-correctness-broad-implement.md`): BS11-19/20/21/22/23/24/25/26/27/28/29/30.
Full suite and `check_all` green. The pool fingerprint value changed, so the next `make refresh`
rebuilds the pool once. **Next:** Batch 2 (deck legality + parse gates: BS11-01/02/03/04/05/07/
08/09/10/11/12/73). The scan's batch plan is in the 2026-10-01 chat only — Batches 2–9 list:
2 legality/parse, 3 search filters (BS11-39/34/41/54), 4 tagger (75–79, needs network + roster
diff), 5 recommender math (16/31/61/67–72/74), 6 format drift (06/13/14/15/17/18/40), 7 matches
(32/33/35–38), 8 editor/dashboard (42–53), 9 docs (55–60, 62–66). Deferred: BS11-80, BS11-81.
Same day, earlier: Reality Fracture refreshed into the pool; decks 55 and 60 FRA swaps applied.

**2026-10-01 (latest) — G-88 fixed, docs synced, PR opened.** The revert-test leak is closed
(10e273f) and `/sync-docs` landed G-88, the README doubler/`--needs` lines, the systems-map
inventory rows and the cycle-config C-07 note. **Trap for every later session: never edit a
data or deck file while a suite runs — the new conftest guard fails the run.**

**2026-10-01 (later) — deck 55 shocklands, then the three tool gaps.** Deck 55 swapped
Scoured Barrens and Sun-Blessed Peak for second copies of Godless Shrine and Sacred Foundry
(commit fde63e2). Then `/broad-implement` closed G-33 gap 2, G-38 and K-12 (block
`2026-10-three-tool-gaps-broad-implement.md`); full suite and `check_all` green. The pool
rebuild also pulled 9 Reality Fracture reprints into Standard legality. **Next:** unchanged
— after 2026-10-02, `make refresh REFETCH=1` and apply the 13 queued FRA swaps; loss
reasons for three losses and tier letters for 55/60/78 are with the owner.

**2026-10-01 — `/sync-docs` over the 47 commits since PR #197**, then a PR. README now
describes the play-by-play columns, `void=`, `--report --deck`, the Brawl commander export
and per-60 Brawl grading; CLAUDE.md lists the two live pile docs and G-79 carries the
early-release inverse (Reality Fracture). **Next:** after 2026-10-02, `make refresh
REFETCH=1` and apply the 13 queued FRA swaps (decks 55 and 60) — NEXT-SESSION.md has the
list. Loss reasons for three new losses are still with the owner.

**2026-09-27 — six match-logging follow-ups implemented** (`/broad-implement 1-6`) on
`claude/sync-commands-mmmsdb`, restarted from main after PR #196 (the match digest)
merged. Full suite and `check_all` green. Deck 58's `#: arena:` header now names its
newest copy (e96eca40). **The owner still has to re-install `mtga-matches` on the Mac** —
the anonymising and the date memory live only in that function; the first run after the
re-install has no stamp and copies everything, once.

**Still open from earlier today:** the three tooling holes the deck 30 tune documented
(G-33 KNOWN GAP 2, the G-38 `--needs` holdout, the K-12 sweeper) — each needs its roster
measurement first (G-40, G-67).

**THE 2026-09-20 PROCESS RULE STILL HOLDS:** never edit source while a suite is running,
and never report such a run red.
