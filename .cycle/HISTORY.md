# Cycle history — narrative record

Completed-cycle narrative, split out of `.cycle/STATE.md` on 2026-09-08.

STATE.md is ROLLING: it carries the CURRENT cycle only, in exactly the seven
sections the workflow template defines, because `/cycle-status` and
`/cycle-resume` read the FIRST match of each heading. Left unchecked it
accumulates one section per session until the substrate a new session loads is
buried — it had reached **45 sections / 2,913 lines with 66 "Where I left off"
headings**, against the 24-section/347-line shape the template repo diagnosed as
a defect in its own copy (v1.29.0 F15). Everything below is that history,
verbatim and newest-first; nothing was dropped in the split.

**This file is a record, not instructions.** For what to DO next read
`.cycle/NEXT-SESSION.md`; for the current cycle's machine-readable state read
`.cycle/STATE.md`. Per-run implementation summaries live in `.cycle/blocks/`.
Read a section here to find out why something was decided, or before
re-proposing a fix that was already declined.

---

## NEXT-SESSION.md records, moved 2026-12-28

> **STATE STAMP, 2026-12-01.**
> **The `interaction_traits` follow-on is DONE** (it reads its scope from `answer_types`; the old
> noncreature cue list is deleted; record `.cycle/blocks/deck110-followon-interaction-traits-broad-implement.md`).
> **Deck 110 (Stone Fleet):** owner rounds 15-21 applied (each in its `#: notes:`), and the deck was
> ingested as fully crafted (`reconcile_crafts`, 26 cards; deck 102 became buildable too). Proud
> Pack-Rhino (for Elsha) and Cloudsculpt Armorer (for Starship Enterprise) are board SUGGESTIONS only.
> **Pool refreshed 2026-12-01 after the MBC fix:** Scryfall stopped listing MBC as an Arena printing,
> so Oracle of the Alpha was re-keyed to YDMU 4 (`enrich.py --repoint`) and deck 103's line fixed
> (`resolve --fix`). `build_pool` now warns when a refetch drops a printing the repo holds (G-79).
>
> **STATE STAMP, 2026-11-30.**
> **The six-batch deck-110 tooling plan is DONE (2026-12-01) and its doc deleted;** the record is
> `.cycle/blocks/deck110-batch12-`, `-batch3-`, `-batch4-`, `-batch5-` and `-batch6-broad-implement.md`.
> (Its open follow-on, `interaction_traits`, closed 2026-12-01.)
>
> **STATE STAMP, 2026-11-29.**
> **The six-batch tooling plan of 2026-11-29 is DONE** (blocks `11-tooling-plan-AB/CD/EF/F-*`; the
> plan doc is deleted): Builder publishing safety, board authoring incl. a "Tell Claude" button,
> spell-count state gates and a card-count warning, a reanimation curve disclosure, removal-upgrade
> and blink lanes in `suggest-homes`, and pile-first boards (`builder.py new --seed`, then
> `attach`). Decks 108 and 109 are settled; deck 110
> (Stone Fleet, Vraska) awaits owner picks on its board (`builds/vraska`, working doc
> `.cycle/vraska-pile-analysis.md`). New this session: a suggested swap's two halves settle
> together on the board, and swap-package names open the card image.

## 2026-12-27 - One Brawl category, and the unowned-land study

- **"Historic Brawl" is gone** (owner's call): 43 decks are `#: format: Brawl`, the four 60-card
  ones `Standard Brawl`; ids `NN-historic-brawl` -> `NN-brawl`, old 60-card `NN-brawl` ->
  `NN-standard-brawl`. Notes and commits before this day use the old, inverted names (G-08/G-09).
- **Unowned lands, crafted alone:** no single land is worth more than about a point of
  cast-on-curve in any Brawl deck; the six missing fetchlands lead at ~0.5 a deck.
- **Shared packages:** Scalding Tarn + Polluted Delta + Marsh Flats lifts 21 decks by 1 point or
  more, + Bloodstained Mire 24, all six fetchlands 26 (mean +1.6 over 36 decks).
- **Three lands cataloged, 56/75/78-brawl land swaps APPLIED (same day).** Adarkar Wastes, Hengegate Pathway and
  Flooded Strand are owned. Applied 1 / 9 / 10 swaps, which differ from the 17 below: 75 kept its graveyard lands (Foggy
  Bottom Swamp, Surveillance Room, Agna Qel'a) and took Flooded Strand; 78 took all three new lands. On curve, one land a
  turn: 56.3 -> 57.2, 43.3 -> 48.0, 46.7 -> 52.6. Homes for the three: applied in 107, 95, 98, 100, 101 and 84
  (+0.9 to +2.0 each, 16 swaps). Measured and left alone (0.8-0.9): 110, 91, 86, 85; Strand alone ~0.5: 106, 108, 96, 90, 88.
  Found: `consistency`'s source table counts a fetch for typed lands ("a Forest or Island card") as zero, so it shows
  sources FALLING after a fetch goes in; `--tempo` prices it correctly. FIXED the same day (`lib.typed_fetch`, G-35):
  38 of 163 decks' sources rose, none fell, 0 floors moved. The recommender half followed the same day (G-37): `suggest --lands` proposes them with `·finds N`.
- **Land review of 56, 75 and 78-brawl: first proposal, superseded by the entry above.** 56: Furycalm Snarl -> Mana
  Confluence. 75: Evolving Wilds -> Verdant Catacombs, Terramorphic Expanse -> Misty Rainforest,
  Opulent Palace -> Zagoth Triome, Temple of Mystery -> Yavimaya Coast, Gloomlake Verge ->
  Underground River, Agna Qel'a -> Mana Confluence, Foggy Bottom Swamp -> Darkbore Pathway,
  Surveillance Room -> Starting Town (+5.5). 78: Evolving Wilds -> Windswept Heath, Blossoming
  Sands -> Temple Garden, Thornwood Falls -> Mana Confluence, Kyoshi Village -> Branchloft Pathway,
  Meditation Pools -> Yavimaya Coast, Brokers Hideout -> Misty Rainforest, Tranquil Cove ->
  Prismatic Vista, North Pole Gates -> Spara's Headquarters (+4.9).

## 2026-12-27 - Builder boards closed: the marks left on them

The owner asked to clear the boards. Eighteen closed; `obeka` stays open (six adds and one cut unanswered).
Reopen with `python3 scripts/builder.py close <slug> --reopen`. The marks below were older than each deck's
final list, or never got a cut, and were not applied. Not declines: they may be offered again in a tune.

- iroh (deck 124) - marks: cut Farseek; cut Heroic Intervention.
- yuma (deck 123) - marks: cut Boros Charm; add Miles Morales; add Omnipresence; add Yasharn, Implacable Earth; add Zilortha, Strength Incarnate.
- horobi (deck 121) - marks: add Archpriest of Shadows; add Barbed Servitor; add Forum Necroscribe; add Sangromancer; add Sorin, Vampire Lord; add Torment of Hailfire.
- katara (deck 120) - marks: add Archmage's Newt; add Glamdring; add Mocking Sprite; add Scrawling Crawler; add Tezzeret's Gambit; add Ultimecia, Temporal Threat.
- bumi-earth (deck 119) - marks: cut Earth Rumble; add Ghalta, Stampede Tyrant; add Glowcap Lantern; add Jake Sisko, War Correspondent; add Jukai Liberator; cut Kenrith's Transformation; add Monstrous Vortex; add Part in Friendship; add Replicator; add Routeway Moose; add Springheart Nantuko; add Temporal Anomaly; add The Shire; add Tifa Lockhart; add Tireless Provisioner; add U.S.S. Discovery, at Black Alert; add Undergrowth Champion; add Weather Maker; add World War Hulk; add Yedora, Grave Gardener | suggestions of mine never answered: add Lumra, Bellow of the Woods; cut Tireless Tracker; cut Tribute to the World Tree; add Vivien, Arkbow Ranger; add Worldweave.
- omo (deck 115) - marks: add Ashaya, Soul of the Wild; add Avabruck Caretaker // Hollowhenge Huntmaster; add Bred for the Hunt; add Deepfathom Echo; add Deeproot Pilgrimage; add Eluge, the Shoreless Sea; add Howlpack Resurgence; add Leaf-Leap Guide; add Living Lies of Loki; add Mindspring Merfolk; add Namor, Scourge of the Seas; add Namor the Sub-Mariner; add Nissa, Steward of Elements; add Reservoir Kraken; add Sab-Sunen, Luxa Embodied; add Verdant Kraken | suggestions of mine never answered: cut Captain Kathryn Janeway; add Chitterspitter; add Howlpack Resurgence; add Namor the Sub-Mariner; add Nissa, Steward of Elements; add Pummeler for Hire; add Thranduil, Sindarin Liege // Silvan Rally.
- calix (deck 117) - suggestions of mine never answered: cut Danitha Capashen, Paragon; cut Lion Umbra.
- goro (deck 116) - suggestions of mine never answered: add Captain Lannery Storm.
- wolverine (deck 114) - marks: add Ashaya, Soul of the Wild; add Bilbo's Ring; add Cacophony Scamp; add Exponential Growth; add Ghalta, Primal Hunger; add Goldvein Hydra; add Grunn, the Lonely King; add Invasion of Ixalan // Belligerent Regisaur; add Kogla, the Titan Ape; add Targ Nar, Demon-Fang Gnoll; add Tifa Lockhart; add Two-Handed Axe // Sweeping Cleave; add Worldsoul's Rage; add Zopandrel, Hunger Dominus | suggestions of mine never answered: cut Darwin, Adaptive Mutant; cut Khenra Charioteer; add Kogla, the Titan Ape; add Michelangelo, Mutant BFF; cut Unnatural Growth; cut Wolverine, Fierce Fighter.
- ria (deck 113) - marks: add Athreos, Shroud-Veiled; cut Infernal Grasp.
- slimefoot (deck 112) - suggestions of mine never answered: add Assassin's Trophy; add Cankerbloom; cut Deathbonnet Sprout // Deathbonnet Hulk; cut Migloz, Maze Crusher.
- temur (deck 111) - marks: add Leaf-Leap Guide | suggestions of mine never answered: add Beast Within; add Bonders' Enclave; add Chandra, Torch of Defiance; add Decisive Denial; add Rishkar's Expertise; add Wistfulness.
- bear-wolf (deck 105) - held adds without a cut: Beorn's Hospitality, Ravening Warg.
- Land check (2026-12-27, the board cards re-priced on the lands before and after): decks 118-121 had no land
  swap. Elsewhere most marks move 0-3 points on curve. The ones that move more are the early double pips and
  two-colour two-drops: 111 Decisive Denial and Leaf-Leap Guide 51 -> 62%, 112 Assassin's Trophy 62 -> 68% (its
  suggested cut Migloz also 50 -> 58%), 122 Generous Plunderer 68 -> 77%. Uvilda, paired as the cut for
  Metalwork Colossus on the Obeka board, has already left deck 122, so Colossus needs a new cut.

## 2026-12-26 - pack ingest and decks 105/107 crafted: swaps the owner DECLINED

The owner skipped these after two rounds of grading; do not re-propose them unasked. Applied from the
same round: deck 109, Skyclave Apparition for Eject the Warp Core.
- 91: Skyclave Apparition for Outlaw Stitcher; Oversold Cemetery for Fallen Shinobi; Ace Flockbringer
  for Eternal of Harsh Truths.
- 120: Gadwick, the Wizened for Mind's Dilation. 113: Lord Skitter for Breach the Multiverse.
- 42a: Lord Skitter for Oltec Matterweaver. 104: Preacher of the Schism for Barbed Servitor.
- 69: Maelstrom Pulse for Moon-Vigil Adherents (Head of the Hunt was the wrong cut).
- 106: Mortality Spear for Multiply by Zero (withdrawn: Multiply by Zero is uncounted 2-mana removal).
- 107: Bramble Familiar for Irma, Hamza (Guardian of Arashin), Dr. M'Benga or Spara's Bodyguard. The
  combo is real if it is ever wanted: airbent or plotted, its 7-mana Adventure half is castable from
  exile for {2} or free, a Kellan trigger of mana value 7.
- 97: Tireless Tracker for West Wind Avatar (skipped "for now"; the fit is real - Peregrin Took and
  Tippy-Toe add a Food to each Clue - so it may be offered again if deck 97 is tuned).
- Bonehoard Dracosaur (owned since the deck 108 ingest): 49 for Draconautics Engineer (the deck's own
  flex line) and 111 for Goro-Goro, Disciple of Ryusei. Both passed on.
- Kindred Discovery (owned since the deck 115 ingest): 87 for Mysterio's Mirage. Passed on. Xenagos, God of Revels in 111
  for Kraven, Proud Predator was offered after the deck 114 ingest and not answered.

---
- 86: Proft's Eidetic Memory for Raph & Mikey, Troublemakers (also weighed: Venus, Torn Between Worlds;
  Raphael, the Nightwatcher; The Thing, Ben Grimm). Declined 2026-12-27.
- 75-historic-brawl: Six for Blooming Cactusfolk. Declined 2026-12-27.

## NEXT-SESSION.md records, moved 2026-12-14

Everything below this heading down to the next `## 2026-` section was `.cycle/NEXT-SESSION.md` from its
2026-11-02 state stamp to its end (§0-current's older stamps, §0-pre … §6), moved verbatim when that
file reached 1,238 lines. Section numbers refer to the old NEXT-SESSION layout.

> **STATE STAMP, 2026-11-02, late (formerly NEWEST — supersedes the stamps below where they disagree).**
> **The Builder picks workflow is done** — blocks `builder-batch0-verdicts`, `-batchA-cuts`,
> `-batchB`, `-batchC-broad-implement.md`; the plan doc is retired. New since the stamp below:
> per-deck verdict stars (`builder.py verdict`), the cut list with previews, the Compare inspect
> slot and swap package, per-deck Bench / Keep out with a Decision filter and bulk marks (one
> undo per gesture), pile-move requests, `deck.py flex <id> --add` (a bench → a `#~` line), pile
> labels and keys for one or 3+ decks. **Sultai:** the owner's synergy-first rule (deck 75's
> `#: notes:`; analysis §10) took nine Elf-only cards out of 75-historic-brawl; every reason and
> verdict was re-graded against the live lists (§11–12) and `builder.py check sultai` is clean;
> 60 cards moved to Fits neither. **Open:** the owner is still marking picks on the board
> (artifact v26) — when they say so, read the `picks` and `requests` collections, run
> `builder.py picks sultai -`, then `/apply-changes` (it runs the `flex --add` lines too).
> Ulamog, the Ceaseless Hunger grades ◇ in Glarb's own list — a cut to raise.
>
> **STATE STAMP, 2026-11-02 (superseded by the late stamp above where they disagree).**
> **The Builder is complete** (G-89; blocks `builder-batch1…4-broad-implement.md` and
> `builder-printings-broad-implement.md`): `scripts/builder.py` + `scripts/builder_template.html`
> keep a graded pile as `builds/<slug>/build.json` and render it as a claude.ai board
> (`render --target artifact`) or GitHub Pages pages (`site`, run by `pages.yml`). The one live
> project is `builds/sultai` (426 cards, decks 75-historic-brawl Thranduil and 96 Glarb), published
> at https://claude.ai/artifact/RfDuwKXX3WmTHYcUrLTgAR from `.cycle/board/`. **Open:** the owner's
> picks on that board have not been read back yet — read the artifact's `picks` collection (or ask
> for Copy as text), run `builder.py picks sultai -`, then `/apply-changes`. After any swap to
> either deck, re-render (`builder.py render sultai --target artifact --out .cycle/board`) and
> republish. `.cycle/sultai-pile-analysis.md` is still live until those swaps land.
>
> **STATE STAMP, 2026-10-09 (superseded by the 2026-11-02 stamp above where they disagree).**
> PR #204 merged: decks 12 / 18 / 22 / 32 / 34 / 40 tuned, plus two Card-advantage pattern
> fixes (typed cast-from-top, multi-chapter Saga draws — 14 decks +1/+2, 0 floors moved; block
> `2026-10-34-tune-tool-gaps-broad-implement.md`). **Deck 34 (Zoologist) owner decisions still
> open:** Kitnap vs Secret Invasion (an owned, cheaper steal-with-ward that fits the copy theme),
> plus Three Steps Ahead / Fresh Start — best cuts Undercover Skrull and Applied Geometry; keep
> Bite Down, the deck's ONLY planeswalker answer. Pending crafts: Celestial Reunion (wishlisted),
> and optionally 2 Breeding Pool + 1 Willowrush Verge (sources 14/13 → 15/14). **Unfiled tool
> gaps from this session** (STATE.md Open follow-on): Oko, Lorwyn Liege's "+1: -2/-0" scores
> Removal (a false positive like deck 22's Jace −3); `deck.py check` calls a HYBRID card an
> off-colour stray "(cost unknown)" while `mana` reads it correctly (Gangly Stompling); deck 33's
> Kitsa flex note says "if crafted" though it is owned. **Stalest card lists** (no card change
> since July–early August): 24b, 15, 3-brawl, 14, 44a, 24, 11, 52/52a/53, 33, 20a, 60a, 35a,
> 20, 48a, 10, 45a, 55b — the natural next `/tune-deck` or `/roster-review` targets.
>
> **STATE STAMP, 2026-10-08 (NEWEST — supersedes the 2026-10-03 stamp where they disagree).**
> Deck 32 (Mimicry) was rebuilt mono-blue over a long tune and is now **fully owned** (four
> crafts ingested 2026-10-08). The tune surfaced six tooling gaps, planned as four batches in
> STATE.md Pending: **A and B are DONE** (blocks `11-batchA-…` / `11-batchB-…`): G-22's ledger
> figures carry a ±10% drift tolerance; `wishlist.py --add --target` appends to a listed row
> (and a name-only re-add no longer duplicates); steal Auras score Removal, copy effects score
> Payoff, a report-only TEMPO line exists, and **single-target bounce left interaction** —
> 8 tier floors moved down (18 / 40a / 47 / 51 A→B; 22 / 22-brawl / 67 / 68 B→C). **Still
> open:** Batch C (legend-rule advisory for copy decks) and Batch D (`Suggested Why`); the
> owner's re-read of those eight letters (none is two bands over); whether mass bounce should
> follow single-target bounce to tempo. The stun-as-interaction idea was re-filed by mistake
> and is closed (BS10-02 still stands).
>
> **STATE STAMP, 2026-10-03 (NEWEST).** **Scan #11 is fully implemented**: all nine
> batches (BS11-01…79, minus the two deferred below) landed on
> `claude/epic-heisenberg-38ii7y`, each with a block in `.cycle/blocks/11-*` and a
> `/sync-docs` pass. Measured roster impact across the scan: 0 tier floors moved.
> **Deferred, deliberately:** BS11-80 and BS11-81. **Still the owner's, unchanged:** a
> one-word reason for the three losses named in the 2026-10-01 stamp; the tier letters for
> 55 / 60 / 78; whether Ajani / Liliana the Faultless / Ingris (deck 55) are owned. **New
> for a person at a browser:** regression scenarios 20–23 (JS colours in light mode, the
> nested ↗ link by keyboard, toast legibility, variant-row layout). Live pile doc:
> `78-brawl-pile-analysis.md` only.


> **STATE STAMP, 2026-10-01 (NEWEST — supersedes the stamps below where they disagree).**
> 47 commits since PR #197, on `claude/sync-commands-mmmsdb`. Four threads.
>
> **1. BRAWL TOOLING.** A 100-card Historic Brawl deck is graded per 60 (tier floor and
> the needs model's interaction minimum), every recommender holds to the commander's colour
> identity, `consistency` counts the free first mulligan, Historic Brawl does not rotate,
> and `deck.py arena` puts the commander under its own `Commander` heading (the paste
> splitters keep it on the way back in). CLAUDE.md's rubric section carries it.
>
> **2. THREE ROLE-CLASSIFIER HOLES CLOSED** (permanent tuck, "another/other target",
> remove-a-counter-then-draw); long form under `[G-67]`. The three holes the deck 30 tune
> documented were CLOSED later on 2026-10-01 (`/broad-implement`, block
> `2026-10-three-tool-gaps-broad-implement.md`): a doubler is priced on its best axis
> (`doubler_best`) and counter doublers carry the `counters` tag (G-33), `--needs` reads
> the shared source count (G-38), and a one-sided damage sweep scores Sweeper (K-12).
> 0 tier floors moved. **And the test suite was found reverting the real `card-library.csv`
> on every run** (an editor test's `/api/revert` without its fixture) — fixed 2026-10-01
> with a library sandbox plus a `tests/conftest.py` guard that FAILS a run which changed a
> data file, a deck file or a `.bak` beside one (G-88). Never edit data mid-suite.
>
> **3. DECKS TUNED:** 78-historic-brawl (pile doc live), 60 Redline (pile doc live), 55
> Mardu Waves (after a 1-4 start: haste via The Fire Crystal, instant-speed removal,
> protection, Hardened Tactician, Alesha), and deck 1's manabase. Tier letters the owner
> still has to call: 55 (A, PROVISIONAL), 60 and 78.
>
> **4. MATCHES:** 22 logged (213 recorded). The Mac re-install happened: the 2026-10-01
> paste arrived anonymised with game lines. **Three new losses still need a reason** from
> the owner (4061b76a deck 17, 06c655a7 and 99712739 deck 30) — never fill one in.
>
> **SCAN #11 (2026-10-01): 81 findings in nine batches; Batch 1 (ingest correctness, twelve
> fixes) DONE 2026-10-02**, docs synced. The batch list and what is next live in
> `.cycle/STATE.md` → Where I left off; the per-batch record is in `.cycle/blocks/11-*`.
> The pool fingerprint changed in Batch 1, so the next `make refresh` rebuilds the pool once.
>
> **OPERATOR ACTION — PARTLY DONE 2026-10-02.** Reality Fracture (FRA) is now in the pool
> (16,047 cards, from 15,761). **Deck 55's three FRA swaps are APPLIED** (Ajani Unrelenting,
> Liliana the Faultless, Ingris Stingerquill), plus two owner-chosen land swaps (2nd Godless
> Shrine → Shattered Sanctum, 2nd Sacred Foundry → Dedicated Commons); rationale audit
> current, floor A. **Deck 60's ten FRA swaps are APPLIED too** (pile doc folded into its
> notes and deleted); deck 60's floor now reads A against a claimed B — the owner's call.
> The 21 FRA cards the owner said they hold, plus Chandra, Torch of Defiance (FRA), are
> catalogued at 1 copy each (lower bounds). **STILL OPEN:** whether Ajani, Liliana the
> Faultless and Ingris (deck 55) are owned — they read as crafts until an export says so.
> **2026-10-03:** Liliana the Faultless is now OWNED (deck 80, Bloom Council, ingested as
> fully owned — 27 new library rows, all its FRA cards); Ajani Unrelenting and Ingris remain open.
> **TRAP found doing it:** Scryfall's search sits behind Cloudflare with `max-age=57600`
> (16h), so on a set's release day `make refresh REFETCH=1` re-read a CACHED pre-release
> response for the canonical `game:arena date<=now` URL (`cf-cache-status: HIT`, age 9.4h) and
> silently rebuilt the old 15,761-card pool. The pool was fetched with the equivalent query
> `date<=now game:arena` (a different URL, so a cache miss); `card-pool.build` records that
> query, so the next `make refresh` refetches once on the canonical URL — after the cache
> expires (~08:00 UTC 2026-10-02) that is harmless; before it, it would drop FRA again.
> Verify the pool count after any release-day refresh. A cache-busting fix in `build_pool`
> is not built.

> **STATE STAMP, 2026-09-27, LATER (NEWEST — supersedes both stamps below on matches).**
> **THE MATCH DIGEST IS BUILT; the 2026-09-25 stamp's "NOTHING IS BUILT" is history.**
> PR #196 shipped `scripts/mtga_extract.sh` (the Mac's `~/mtga-logs/extract.sh`, embedded
> in `/log-matches`) and the parser's `[MTGA-GAME]` join: On Play, mulligans, Turns and the
> opponent's colours and cards now fill from the play-by-play. The owner ran Step 0, the
> first real paste was ingested, and the seat read was confirmed on nine games.
> `.cycle/match-digest-plan.md` was deleted as its header asked; the one decision it held
> that was NOT built (a `Suggested Why` column) is under STATE.md Open follow-on.
> Six follow-ups from that first run then landed (block:
> `.cycle/blocks/2026-09-match-logging-followups-broad-implement.md`): the ingest asks for
> a one-word reason per new loss (`/log-matches` Stage 1d — never fill one in yourself),
> the paste is anonymised (`ME`/`OPP`), `mtga-matches` remembers its last copy's date,
> `--report --deck <id>` gives one deck's history, a match without details is named, and
> the newest of several same-named Arena decks wins the `#: arena:` header (deck 58 now
> points at its newest copy). **The Mac needs the function re-installed** for the
> anonymising and the date memory — the block is in `/log-matches` Stage 0.
>
> **STATE STAMP, 2026-09-27 (supersedes the 2026-09-25 stamp below).** Two
> threads since the last stamp (plus the tier re-grades closed at the end), both committed on `claude/sync-commands-mmmsdb`.
>
> **1. G-87 SHIPPED** — a Verge's second colour and the MSH basic-gated colours are priced
> by the chance the gate is met, not as full sources (`lib.gated_source_credit`). 42 decks'
> source counts moved, all down; 0 tier floors. Long form + residuals in `docs/gotchas.md`
> [G-87]; the recommender half (`suggest --lands`, `wishlist._land_value`) is still open.
>
> **2. DECKS 17 AND 30 TUNED, all from owned cards except one craft.** Deck 17: several
> passes plus an owned manabase (Oltec Matterweaver is the one craft; it also went into 21,
> 74a and 42a). Deck 30: fifteen swaps across six commits — among them Doubling Season,
> Bristly Bill, Berta, Warden of the Grove, Goldvein Hydra, Applied Geometry, Mikey & Leo,
> Loot and Terrasymbiosis — plus a rebuilt green manabase (G 12 → 15, cards under 90% on
> curve 33 → 21). Floor holds A; each commit message and the deck's `#: notes:` carry the why.
>
> **THREE TOOLING HOLES THE DECK 30 TUNE SURFACED — CLOSED 2026-10-01 (see the stamp above):**
> (a) `doubler_axis` returns ONE axis, so Doubling Season is priced as tokens-only and
> generic-"counters" doublers get no `counters` tag (G-33, KNOWN GAP 2); (b) `suggest
> --needs` prints a source count from colour IDENTITY that disagrees with `consistency`
> on decks 30/17/1 (G-38); (c) a one-sided sweeper worded "each opponent and each creature
> they control" scores ZERO roles (K-12). Each was measured roster-wide before landing.
>
> **TIER CALLS CLOSED (2026-09-27, the owner's call):** decks 17 (C → A), 42a (B → A) and
> 47 (B → A) now claim A, matching their floors; `tier` reads "consistent" on all three and
> each `--audit-rationale` is current. The rewrite also corrected facts the audit could not
> see: 42a and 47 are no longer unplayed (3-3 each, n=6) and 47 is fully owned; 42a's block
> still said "Hero's Downfall stays" (cut long ago) and quoted a 2.91 curve against a live
> 3.14. (The match-digest Step 0 the 2026-09-25 stamp below waits on was RUN and the digest
> BUILT — see the 2026-09-27 LATER stamp above. That stamp superseded this line.)
>
> **STATE STAMP, 2026-09-25.** One thing in flight: the **match digest** —
> recording play/draw, mulligans, land drops and the opponent's cards from Arena's full
> game-state log, so loss reasons stop depending on memory. The plan, the owner's three
> decisions and the Step 0 check are in **`.cycle/match-digest-plan.md`**. NOTHING IS
> BUILT, and nothing should be until the owner has run Step 0 on the Mac and pasted its
> output — it confirms the data still exists and supplies the real field layout the
> fixtures must follow. The same day also: 51 matches logged (186 recorded), 14 decks
> renamed to their Arena names, and the `--sync-names` warnings fixed (gloss, case, card
> names — measured in `docs/gotchas.md` G-73).
>
> **STATE STAMP, 2026-09-19 (supersedes every stamp below it).** Seventeen
> commits since the last stamp, across four threads. Nothing here is outstanding unless it
> says so.
>
> **1. DECK NAMES NOW CARRY A GLOSS.** 49 opaque names gained a one-line premise —
> `Moon Spirit` is `Moon Spirit (WU waterbend tempo)` — abbreviated house-style (`4c`,
> `sac`, `opp`, `self`). **Searching by name: strip the parenthetical first.** The tooling
> does this for you (`parse_matches._name_key` / `_name_gloss` / `_name_bare`,
> `deck.display_name`), and `--sync-names --apply` RE-APPENDS the gloss rather than letting
> Arena's bare name strip it. **A gloss is a suppression change for the rationale audit** —
> it fired live, flagging deck 44a because deck 1's bare "Black Sun" stopped masking;
> `_roster_deck_names` now registers both forms. G-27 carries the rule.
>
> **2. DECK 16 IS A DIFFERENT DECK.** Rebuilt as the roster's waterbend deck (15 Air
> Nomads owns airbend), then tuned nine swaps to the **A metrics floor** (interaction
> 6 → 7, untappers 2 → 5, protection 4 → 5), then one land swap (a Plains → Gleaming
> Bastion, U 17 → 18). Claimed A now MATCHES its floor rather than sitting above it.
> Craft targets: Unstoppable Plan, Kykar, Hydro-Man (3 rares, wishlisted). Its
> `#: notes:` carries the negative results so they are not re-derived — 23 lands is worse,
> a second dual measures better but every candidate enters tapped, Station Monitor was
> dropped because nothing in the deck cares about artifacts.
> **`prune-analysis.md`'s overlap numbers predated this — CLOSED 2026-09-21**, regenerated
> against the live 114-file roster. The 15×16 pair moved exactly as forecast, **19 shared
> cards → 11** against a predicted "around 12", and cross-family pairs fell 10 → 6 of
> 6,399. The keep/cut calls are still the user's and still outstanding; it is the
> EVIDENCE that is no longer stale.
>
> **3. TWO CLASSIFIER HOLES CLOSED, both measured at 0 roster impact on the tier floor.**
> Mass BOUNCE now scores as a Sweeper (the role family disagreed with itself across 22 pool
> cards; 0 of 114 floors moved) — its regression test had to be a NEGATIVE assertion,
> because truncating the pattern makes it BROADER and a positive test passes against the
> mutant. And **K-16**: `deck.py tribes` no longer reads a card's own NAME as a tribe
> (367 → 336 payoff rows, 17 cards, 0 newly admitted). The K-16 lesson is about REUSE, not
> tribes — `_upgrade_clauses` looked like the primitive to route through, but it lowercases
> and `_tribe_ref_re` is case-SENSITIVE, so wholesale reuse would have EMPTIED the payoff
> list while looking like the fix working. Share the primitive, not the pipeline.
>
> **4. OPEN, with its numbers already taken.** BS8-33 discards a whole clause, so a lord
> that references a type AND creates a token of it in one sentence is under-counted;
> excising only the create-span admits 17 more cards at **12 real / 5 false (71%)**. A
> different bug in the opposite direction from K-16, deliberately not folded in. Numbers
> are in `docs/gotchas.md` under `[K-16]` — do not re-derive them.
>
> **Also closed:** G-31 now documents the `structural_overlay_hit` fix rather than only the
> saturation warning (the item the stamp below left open for `/sync-docs`), the live
> analysis-doc list in CLAUDE.md is corrected to FOUR, and `56-tall-pile-analysis.md` was
> deleted — its own header had said "SWAPS LANDED" since 2026-09-06.

> **STATE STAMP, 2026-09-17 (second — supersedes the one below it).** Deck 41 Darkforce
> Inversion was tuned and its manabase rebuilt (PR #181, merged): six swaps took the
> metrics floor **C → A** (interaction 3 → 7, card advantage 8 → 10), then three land
> swaps took colour sources W 15/B 14 → **W 16/B 15** and cards under 90% on curve
> **15 → 8**. Its tier LETTER is still **B against an A floor** — a THIRD open human
> call, alongside decks 45 and 47. Deck 41 is now WIP (2 common craft targets, both
> wishlisted): Fisk Tower and Foot Headquarters.
>
> **CLOSED 2026-09-18 — the fix landed; the measurements below are kept because they are
> the evidence, not because the work is outstanding.** A GENERIC signature theme now has to
> EARN its KEY by the card clearing a structural overlay for that deck (`fit_strength`
> gained an `overlay` predicate, wired at all THREE callers); a SPECIFIC signature theme
> still mints on its own, and a generic one that does not earn it FALLS THROUGH to the
> branches below rather than being forced down. Result: KEY 18.6% → 10.2%, KEY decks per
> card p50 **8 → 4**, p90 17 → 10, and the two dead branches came alive — `top-theme`
> 1.2% → **63.8%**, `role-gap` 1.5% → **8.8%**. Live at the callers: `suggest-homes` KEY
> 93 → 73 over 12 cards with **tangential unchanged at 289**, `screen` moved on 5 of 8
> decks where the path bites (42 of 112 decks carry a generic signature theme that is not
> their top theme), `quality --add` unchanged because its warning fires on tangential.
> **The earlier REJECTED tightening is not what landed** — deck 30's KEY rate did not move
> at all (27.7% before and after) against that one's 21% → 1%, and Innkeeper's Talent
> survives. Block: `.cycle/blocks/2026-09-key-saturation-earned-signature-broad-implement.md`.
> **Still open from this finding: the RELATIONAL gap at the end, which is untouched.**
>
> ~~**OPEN FINDING — `suggest-homes` KEY saturation is a CONTROL-FLOW defect, not a data
> gap. Measured 2026-09-17; do not re-derive, and do not "fix" it with more card
> categories.**~~ Prompted by the user asking whether more granular card data would make
> fits more discriminating. It would not, at the bottleneck.
>
> METHOD (reproducible, the script was deliberately NOT committed — the
> `lib.full_card_text()` dead-code lesson, and `check_commands` flags an unreachable
> script): sample 400 Standard-legal `card-pool.csv` rows × the 112 roster decks, through
> the SAME filters `cmd_suggest_homes` applies (`pool_format_key` legality, then
> `_candidate_castability` against `_deck_castable_colors`), and mirror `fit_strength`'s
> control flow to record WHICH test returns each verdict. Seed 11. **The first pass was
> wrong by ~2× because it omitted the castability filter** (p50 17 rather than 8) — mirror
> validated against the live tool on three cards afterwards: 5/5, 2/2, 18 vs 19, the
> one-off being the fixer overlay the mirror does not replicate.
>
> RESULT. KEY decks per card: 9% zero, **p50 8**, p75 12, p90 17, max 36 of 112 — so the
> saturation is real. But **72.7% of all pairings already return `tangential`**: the CARD
> side discriminates correctly. **97.2% of KEY verdicts come from the `signature`
> branch**, against `role-gap` 1.6% and `top-theme` 1.1% — the two branches designed to
> discriminate are effectively dead. CAUSE: `fit_strength`'s FIRST statement returns KEY
> before the `specific` filter runs, and it excludes `_GENERIC_TRIBES` but NOT
> `GENERIC_THEMES` — so any theme carried by ≥2 of a deck's `#: protect:` cards mints KEY
> for every card sharing it, `tokens`/`counters`/`graveyard` included. Themes carrying
> KEY, with roster centrality: graveyard 592 rows (central in 64/112), tokens 575
> (90/112), counters 531 (92/112), card draw 392 (81/112), evasion 270 (93/112), etb 107
> (103/112) — six themes, ~75% of all KEY.
>
> **DO NOT fix by deleting the branch**: it exists for a real rescue (G-33's counter-doubler
> in a counters deck must read KEY). Candidate fix is to make a signature theme EARN it —
> an idf floor on the theme, or requiring the card to also clear a structural overlay for
> that deck. Directly testable: re-run the distribution and check whether `role-gap` and
> `top-theme` come alive.
>
> **WHY MORE GRANULAR CARD DATA IS NOT THE FIX, measured rather than assumed:** the four
> structural overlays already built are each exactly "more granular data", and each moved
> only its own family — G-33 doubler (17 of 64 scalers re-ordered, 5 changed top pick),
> G-83 cost-scale, G-84 type-scale (16 of 44 changed top-5, 5 changed #1), K-15
> artifact-matters (pool tags 158 → 415, **0 of 112 tier floors moved**). None moved the
> median. Granularity belongs AFTER the control-flow fix: today both halves of a split
> `tokens` would just be signature themes.
>
> **A SEPARATE GAP, RELATIONAL RATHER THAN GRANULAR:** G-22's median add rank of 424 is
> caused by card×card relations no per-card category encodes — Seek the Heart ranked
> **645** for deck 41 because "tutors a legendary creature" plus "this deck's payoff IS a
> legendary creature" is a relation between two cards, not a property of either.
> `deck.py targets` is already the primitive for that shape. G-40's warning governs any
> wiring of it into a ranking: a primitive correct at one caller measured **85% wrong** at
> a ranking caller, so re-measure AT the new surface before trusting it.
>
> **STATE STAMP, 2026-09-17 (supersedes everything below).** Branch
> `claude/sync-commands-mmmsdb`, restarted from `main` after PR #178 merged. Four things
> landed since scan #10, none of them a scan: **(1)** 18 matches ingested (matches.csv now
> **131 rows, 128 attributed across 39 decks**, pooled 67-64) and three `#: arena:` headers
> refreshed — deck 45's Arena DeckId changed because it was rebuilt after its tune, and
> deck 79's Arena name is "Gambit's Draw" against the repo's "Second Draw" (the G-73
> flavour-name case; the rename was NOT adopted, and adopting it would strand citations in
> decks 12, 26b, 43 and 47). **(2)** A roster-wide ownership RECONCILE: every deck with a
> logged match is now fully owned, library **2710 → 2785 printings**, wishlist 166 → 142.
> The 11 decks still short are all decks with NO logged match, deliberately left as real
> craft targets. **(3) BS11-01/02/03** — `doubler_axis` missed the ACTIVE voice, so
> **Doubling Season scored None on both its axes**; `suggest-homes` gained a roster
> KEY-saturation warning; `/ingest` Stage 3c now splits new-to-the-LIBRARY from
> new-to-the-ROSTER. **(4) BS12-01/02** — four overlong rules trimmed (−896 words), the
> CLAUDE.md bullet cap switched from LINES to **300 WORDS** (a line cap is evaded by not
> wrapping — two of the four sat on one line), and `figure_drift` grew 14 → 21 registered
> figures, of which **five were already stale** and were re-grounded.
> Live gates: **1810 pytest passed / 0 skipped**, `check_all` all invariants hold with the
> SAME one soft warning (the three accepted dead tutors), `check_docs` zero figure drift.
> Blocks: `.cycle/blocks/2026-09-doubler-active-voice-*` and `2026-09-prose-budget-*`.
> **Open, and needing a human:** deck 47's tier letter (still claimed B against an A floor,
> carried over from scan #10) and deck 45's (claimed B against an A floor, with one leg of
> its own argument known false). **Open follow-on:** G-43's "102 of the pool's 308" could
> not be registered in `figure_drift` — measured live it reads 63 of 213, because the two
> numbers count different populations in one sentence, and it needs the original derivation
> before it can be gated.
>
> **STATE STAMP, 2026-09-14 (third — SCAN #10 IS COMPLETE, supersedes both below).**
> All four batches and every follow-on are implemented. Batch 4 closed **BS10-01**:
> permanent steal / exchange (`gain control of target …`, `exchange control of …`) scored no
> interaction role on **91 of 98** pool cards; the pattern was added with the 48 THREATENS
> ("until end of turn … untap it … gains haste") deliberately excluded on the permanence
> line. **1 of 112 tier floors moved** — deck 47 B → A, on Trade the Helm, the exact card
> that deck's own tier block had been arguing was uncounted.
> **BS10-02 was REFUTED, not fixed, and this is the thing to carry:** the one-turn tap-down
> exclusion is DELIBERATE and its reasoning sits four lines above the pattern (a one-turn
> effect is TEMPO, not an answer; widening it adds 36 cards to the axis `tier_band` grades —
> the BS2-06 failure). The two findings arrived looking identical. **A measurement counts the
> EFFECT and cannot see the DECISION — read the comment at the exclusion before widening a
> role bucket.** Do not re-file it.
> **ONE HUMAN DECISION IS OPEN: deck 47's tier letter.** It claims B against a now-A floor.
> The rubric permits one band under when the prose argues it, and the block names three risks
> (unbuilt with 10 craft targets, thin protection, the curve climbed) — but `deck.py tier 47`
> prints the possibly-under-graded nudge. Never auto-written; it is the user's call.
> **AND A GATE HID A REAL STALE FIGURE.** After the change deck 47's prose said "interaction
> 6" against a live 7, and BOTH `tier --audit-rationale` and the pytest roster sweep reported
> CURRENT — "rather than", written into that block a cycle earlier, sat 46 chars before the
> number and tripped `_figure_is_history`'s comparison-cue window, silencing all five of its
> live-vector figures. Reworded and watched-it-fail; the general defect is logged in
> STATE.md's follow-ons. **The K-12 promise that "the suite names every stale deck" is only
> as good as the prose's wording.**
>
> **STATE STAMP, 2026-09-14 (second).** **Batch 3 and every
> follow-on are now ALSO done** — block `10-batch3-followons-artifacts-tagger-*`. BS10-04 is
> closed: the tagger had **no `artifacts` rule at all**, so an artifact deck's own payoffs
> were invisible to every theme ranking. New `_ARTIFACT_MATTERS_RE` (273 pool cards, 1.71%;
> pool tag 158 → 415); **0 of 112 tier floors moved**; re-ranking the 15 cards actually added
> to deck 47 against the pre-swap list gives **median rank 310 → 144, best 120 → 20**. Also
> landed: the dashboard craft table now renders the back-half flag and a "top 15 of N" window
> hint, the four reminder-regex copies are one `lib.REMINDER_RE`, and two figures are
> registered in `figure_drift`. New anchors **K-15** and **G-85**.
> **THE ONE THING LEFT FROM SCAN #10 IS BS10-01 / BS10-02** — the interaction-taxonomy holes
> (exchange/gain control 79 of 84 missed, tap+stun 33 of 34). **They are NOT a repeat of
> BS10-04**: tags feed `cuts`/`suggest` while `tier_band` reads TEXT (G-80), which is why the
> artifacts fix moved zero floors — but these feed `role_tally`, which IS what the floor
> grades on, so that batch re-scores the roster and needs K-14's floor diff plus a roster
> `#: tier:` prose sweep. Deck 47's own tier block argues from the 79-of-84 figure.
>
> **STATE STAMP, 2026-09-14.** Branch `claude/sync-commands-mmmsdb`. **Broad scan #10 ran
> today and Batches 1 & 2 are implemented** (block
> `.cycle/blocks/10-batch1-2-ranking-visibility-broad-implement.md`; 1796 pytest pass,
> `check_all` exit 0). The scan came out of the deck 47 tune, from the user's question:
> *why do the tooling's suggestions and the cards I pick keep diverging?* **The measured
> answer is that it is RANKING, not reach** — over 783 applied swaps that recorded a rank
> for the card ADDED, the median rank is **407** of ~950 candidates and only **10%** fell
> inside `suggest`'s default top-20 window. Every one of the user's deck-47 picks WAS in
> the ranking (ranks 63–404); none was near the top. **Batches 1 & 2 fixed the disclosure
> of this, not the cause.** Landed: BS10-03 (a card-advantage pattern hole, 4 pool cards,
> 0 tier floors moved), BS10-05 (`suggest` now names the window it truncates; `feedback`
> reports the rank distribution), BS10-06 (`pool.py --regex` — K-13 demanded an
> effect-shape search and no tool performed one), BS10-07 ("effective avg MV" discloses
> the affinity/improvise discounts it does NOT price), BS10-08 (a split/Adventure card's
> BACK half needing a colour the deck lacks). **STILL OPEN and the highest-leverage item
> in the repo: BS10-04** — `tags_for` misses **112 of 150** artifact-count cards (74%), so
> theme-fit-driven ranking sinks mechanically perfect picks. That is the CAUSE of the 407.
> Also open: BS10-01 / BS10-02, interaction-taxonomy holes (exchange/gain control 79 of 84
> missed; tap+stun 33 of 34 missed against bounce's 1 of 31). Batches 3 & 4 were not
> selected by the user, not blocked. BS10-04 is a TAGGER change — G-67's triage line makes
> it a TAXONOMY widening that re-scores the roster, so it needs K-10's BOTH-store rebuild and
> K-12's before/after diff plus the `#: tier:` prose sweep. Deck 71's open list below is
> untouched by this work and still stands.


> **STATE STAMP, 2026-09-08.** Merged as PR #169 (deck work), #170 (the CI fix — see G-69) and
> a third PR carrying the cross-deck pass (Outlaw Stitcher → 47, School Daze → 43) and this
> doc sync; `main` is the place to branch from. Remaining genuine homes from that pass, NOT
> applied: Whirlwing Stormbrood → 67, Death to Our Enemies → 72, Gandalf → 55a, Swallowed by
> Leviathan → 62, Pensive Professor → 37/37a (craft), Eject → 43 for Lake-town Toymaker. Two days of DECK work, no tooling: (1) 38a was RETIRED into 38 — Sheltered by
> Ghosts / Thunder Lasso / Shrike Force folded in, file deleted, prune-analysis row marked
> CUT, roster 116 → 115; (2) deck 71 was rebuilt across seventeen swaps for the ~2026
> rotation and the early-defense concern the user raised — Ashling's Command, Artistic
> Process, Glen Elendra Guardian, Loch Mare, Ovika, Kitnap, Amazing Acrobatics, Goliath
> Daydreamer, Eluge, The Wondrous Wasp, Smaug, Bilbo, Resonating Lute, Fog Bank and Yue
> in; basics shifted 9/9 → 10 Island / 8 Mountain on the U 34 / R 20 pip demand. Its
> dated `#: notes:` lines carry every measurement. **OPEN on deck 71, in order:** Melek
> rotates ~2026 and is a protected engine piece — the replacement is Yue's shape (a free
> cast), and The Dawning Archaic / Weftwalking are the owned alternatives already graded;
> Season of Weaving (mythic craft) rotates ~2027; Rapturous Moment is the craft to DROP
> from the plan now that the Lute is in (not yet done — user's call); the spell count is
> 15 against 16 creatures, so the next swap must not trade a spell for a body (the free-cast
> engines feed on instants/sorceries); River's Rebuke is parked on the flex block against
> Time Stop; Bilbo and Daydreamer pull opposite ways on the graveyard (G-42) — watch which
> one does the work in play. Also pending from earlier in the day: the proposed swaps in
> other decks that were never applied (55 −Team Avatar +Fire Crystal, 39 −Barret +Doc Ock's
> Tentacles, 75 −Mirkwood Pathmaker +Moon-Vigil Adherents, 46 −Diamond Mare +Ajani, 55b
> −Snow Villiers +Stingerback Terror, 13 −Seismic Sense +Torgal, 37a Rollercrusher Ride, 69
> Trash the Town, 77 Riverchurn Monument, 31 Horrid Vigor, 42a Meathook Massacre II, 38
> Thunder Lasso's three flex lines), and the unresolved card name "Fear of Immortality"
> (DSK has Fear of Immobility / Fear of Infinity). Mabel, Heir to Cragflame is owned but
> absent from card-pool.csv — a pool gap to close on the next `make refresh REFETCH=1`.
> **Two role-pattern holes surfaced by the deck-71 swaps (baselined, not fixed — Kitnap's half CLOSED 2026-10-07, Batch B):** Kitnap's
> Aura-steal wording ("You control enchanted creature") scores no Removal role, and Eluge's
> "costs {U} (or {1}) less" scores no Cost-reduction role. Both are G-67 pattern holes, not
> roleless cards — fix each with a K-14 roster floor diff, then prune them from
> `role_baseline.txt`. Fog Bank is genuinely roleless in the taxonomy (a Defender wall).
>
> **STATE STAMP, 2026-09-03.** Broad scan #8 is MERGED as PR #163 — eight commits: seven
> implementation batches, a deck re-grade pass and two doc syncs. `main` is the place to
> branch from. Live gates: `check_all` all invariants hold with the SAME one soft warning
> described below (the four accepted dead tutors); **1658 pytest passed / 0 skipped**.
> What changed, in one line each: colour sources are read from land TEXT through one
> primitive (any-colour lands were zero sources); the role classifier no longer counts
> blink as removal or reads reminder text; the tier floor's thresholds were re-derived
> from the roster (they had saturated at A for 104 of 117 decks) and a spread sweep
> watches for it happening again; 60-card Brawl resolves to Standard's legality key;
> rotation uses the Standard year; the editor's save gates equal `check_all`'s and the
> CSV save carries a staleness token; INV-01b rejects a library printing that exists
> nowhere; hand-logged matches no longer advance the ingest watermark; and
> `check_commands` covers Makefile targets. Full detail per batch in `.cycle/blocks/`
> (five new blocks, newest `2026-09-broad-scan-8-batch6-7-*`). Open residuals worth
> knowing before you start: the LIBRARY still carries stale `sacrifice`/`ramp` tags
> because `--merge` cannot remove one (the pool is corrected); five Low interface items
> P-09..P-13; and Regression Scenarios 12–18 are written but unwalked.
>
> **STATE STAMP, 2026-09-02.** Everything through 2026-09-02 is MERGED to `main` as PR
> #162 — deck 78's craft ingest, Niko into deck 27, both tooling batches, the ten logged
> matches, deck 40a's rename and the doc sync. `main` is the place to branch from. (This
> paragraph spent part of the day warning that eight commits sat unmerged with no PR; it
> is kept in this shape as the reminder that the branch state is the first thing a
> resuming session cannot see and the first thing this file has to tell it.)
>
> The rules and reasoning in this section are all still current; only its FIGURES had
> aged. Live gates: `check_all` all invariants hold with the SAME one soft warning
> described just below; **1572 pytest passed / 0 skipped**. Five cycles have run since
> this section was written — the granted-keyword tagger fix, the match-ingest watermark,
> the skill-layer sweep, the `--sync-names` dry-run fix, and (2026-09-01/02) the
> role-verb / wishlist-target / deck-id batch and the granted-non-evergreen /
> manabase-figure batch — each with its own verbatim block in `.cycle/blocks/` (newest:
> `2026-09-granted-keywords-and-manabase-figures-broad-implement.md`). Read those for what
> changed; read this section for why the rules below exist. The figures in the paragraph
> that follows are the 2026-08-24 snapshot and are kept as a dated record.

Gates: `check_all` all invariants hold with **ONE soft warning** (see below — it is
expected, not a regression); **1423 pytest passed / 1 skipped**. Merged as PR #150 and
#151. §0-latest's "ZERO soft warnings / 1333 tests" is the 2026-08-19 state.

**The one soft warning is the G-75 sweep reporting four ACCEPTED dead tutors** — The
Masters of Evil in decks 20a/20b (needs Plan cards, deck holds 0) and Hobbit Hole in
50a/69a (its Halflingcycling rider finds nothing). Both cards are still worth their slot;
the SEARCH is dead, not the card. Do not "fix" these by editing decks — the flag is doing
its job. A FIFTH hit would be new and worth reading.

### Four rules landed, and one of them came from a real game

- **G-75 dead library searches.** Deck 76 ran ZERO basics while TWO cards searched for
  them; the user found it IN PLAY, no gate could see it, and the second card had been
  added the day before *on the fetched basics as its stated rationale*. `deck.py targets`
  counts library searches now and `check_all` sweeps the zero case.
- **G-76 state gates — report the FREE end, not just the dead one.** All 13
  `_TARGET_GATES` count cards in the LIST, so a card gated on a GAME STATE was invisible
  both ways. Ketramose needs 7 cards in exile against 3 sources; Lake-town Toymaker needs
  "drawn two or more cards this turn" in the deck that draws two every turn, so its pump
  is UNCONDITIONAL — and it scored fit 17 / power 2 / uniqueness 0 / **no detected role**
  and was three proposals from being cut. **Only 2 of 6 families shipped**; four were
  measured across the roster and deleted as saturated, delirium because its proxy counted
  types in the DECK when the card asks about the GRAVEYARD.
- **G-77 `swap --section`.** G-05's advisory could only be acted on by hand-editing a deck
  line, which G-65 forbids — and doing it four times in one session invented two collector
  numbers. Pass `--section "<header>"` in the same swap; never hand-move a card line.
- **G-78 sharing claims + a MEASURED residual.** A "cards shared with deck N" clause
  asserts the card is in THIS deck, so the cross-deck suppression was wrong there.
  **The residual is bigger than the fix and is settled, do not re-litigate it without new
  measurements:** `_RATIONALE_MIN_LEN = 9` hides every single-word card name shorter than
  nine characters, which is what actually hid the bug. Lowering to 7 gives 3 real / 2
  false roster-wide, to 5 gives 3 real / 4 false; both would put permanent false warnings
  in `check_all`. The floor STAYS at 9. Three real citations were found and fixed on the
  way (43 Wolfbat, 42a Ahriman ×2).

### CLOSED, and it was still open in this file for a week: the TRK printing question

**This section used to read "UNRESOLVED AND RECORDED NOWHERE ELSE" and tell you to go
paste-test a deck in Arena. Do not. The work landed in this same cycle** — commit
`e269b5e`, "Ingest: keep UNRELEASED printings out of the pool, and repair the 109 lines
(G-79)" — which went in AFTER `00a6975` wrote this handoff, and nobody came back to the
handoff. Verified 2026-08-24 (broad-scan S1-01):

    (TRK) lines under decks/      : 0        (was 109 across 47 files)
    TRK rows in card-library.csv  : 0        (was 2 — Watery Grave, Overgrown Tomb)
    future-dated card-pool.csv rows: 0       (was 114)

The cause is worth keeping, because the RESIDUAL is real: Scryfall indexes spoiled cards
immediately and `unique=cards` returns the NEWEST printing, so a reprint in an unreleased
set becomes the only printing the pool holds — and `deck.py resolve`, the mandated source
of deck-line printings (G-65), then emits it. `build_pool`'s defaults now carry the
literal token `date<=now` (load-bearing as the token, not a formatted date, or the
freshness reuse refetches daily), `resolve --fix <deck> --apply` is the repair half, and a
`check_all` soft sweep watches the pool. **A custom `--query` is NOT rewritten**, so a
hand-built pool can re-open this. That is G-79; read it there, not here.

**THE TRANSFERABLE LESSON, which is why this section is being kept rather than deleted.**
This file is the one CLAUDE.md orders a fresh session to read FIRST and declares
authoritative ("supersedes anything under it where they disagree"). So a stale open item
here does not merely fail to help — it actively spends the next session's first hour on
finished work, with the full authority of the handoff behind it. The project already
knows that *a handoff nobody is told to read is invisible*; the mirror is that **a handoff
that IS read and is wrong is worse than one that is not read.** When work closes an item
named in §0-current, close it HERE in the same commit. `docs/verify-commit-tail.md` is the
shared tail every writing skill ends with, and it now says so.

**That last sentence was itself the wrong-handoff shape, corrected 2026-08-26.** It was
true of the DOCUMENT and false of the SKILLS: the tail said so, and only 5 of 12 skills
cited it. `/ingest` and `/refresh` rewrite `card-library.csv` and every derived file and
had no commit step at all, so neither ever reached step 4 — the step this very paragraph
argues for. `/add-deck` carried its own one-line commit instruction. All three cite the
tail now, and its header carries the enumerated list of writers plus the rule that a new
writing skill must be added there AND cite the file from itself in the same change.
Nothing enforces that mechanically: `check_commands.py` proves a command is REACHED, not
that the skill reaching it is right. The lesson generalizes past this file — **a
"standardized" ending is standard only over the callers that say they use it**, and
"and any future data-editing skill" was doing no work at all.

### Deck work this session (all merged)

- **Deck 43 Overdraft — ten swaps**, the HOB pass plus two correctives. Final: interaction
  4, card advantage 15, avg MV 3.17, floor **B = claimed B**, preflight READY. Two
  uncommon crafts owed (Bard the Bowman, Lake-town Toymaker), both wishlisted.
- **The mechanic worth not re-deriving:** Doctor Octopus and The Ten Rings each SET a
  maximum hand size (8 / 10). A set is a FLOOR as well as a ceiling — the end step
  precedes cleanup, so the trigger draws you UP and cleanup discards you DOWN, leaving the
  hand at exactly N every turn. Under Marina Vendrell's Grimoire hand size IS life, so
  that is a per-turn life reset. **Both cards were cut on the opposite reading and
  restored the same day.** Costs: burst beats a fixed 8, and Ms. Marvel's clock is capped.
  Two setters do NOT stack — land The Ten Rings after Doc Ock to keep the 10.
- **Deck 43's path to the A floor is ONE CARD**, measured: `+1 interaction (4→5)`, card
  advantage already 15. Adding Makeshift Binding / Erode / Negate over a non-interaction
  cut each lands the floor on A (tested, then reverted). The user chose to leave it as is
  for now. Note `tier --to`'s own plan proposes cutting Bitter Triumph, which IS
  interaction, and flags that itself — read its add list as "cheap", not "good".

### Where the session left off

**REWRITTEN 2026-09-02 — the paragraph this replaces said "Nothing in flight. Working tree
clean, HEAD == origin/main", which stopped being true and is exactly the failure the
commit tail's §4 warns about: a handoff that IS read and is wrong is worse than one that
is not read.**

**Working tree clean, everything merged to `main`.** PR #162 carried the day's eight
commits: deck 78's craft ingest, Niko into deck 27, the granted-non-evergreen-keywords +
manabase-figure-axis batch (block in `.cycle/blocks/`), ten Arena matches, deck 40a's
rename and file rename, this handoff, and the doc sync. PRs #160 and #161 (deck 78's
tuning and its doubler/manabase pass) landed earlier the same day. Nothing is in flight.

**Deck 78 "Team Avatar" is the live deck.** Built and tuned from scratch 2026-08-31 →
09-02, fully buildable, preflight READY, **claimed B and now AT a B floor** — the "floor A"
this paragraph used to state stopped being true when `TIER_FLOOR_REQ` was re-derived on
2026-09-02, which is the exact staleness class the 2026-09-03 session then built a gate
for. The re-grade remains a pending HUMAN call (never auto-write a tier letter). Evidence
so far: **5-2 across its first seven games**, n=7 against the 20-match floor — one win
above the 54% pooled baseline, so encouraging and not yet a reading. Two swaps were
measured and offered and have no decision: `−Sheriff of Safe Passage / +Ojer Taq` and
`−Kyoshi Warriors / +Byrke`.

**THE RUBRIC WAS INVESTIGATED 2026-09-03 (deck 78 playing above its letter) AND IS NOT
CHANGING — do not re-derive this.** What the floor grades: `tier_band` reads TWO of the
eleven terms in `deck_quality_vector`. 21 of deck 78's 36 nonland cards contribute nothing
to it, including its whole trigger-doubling thesis; the roster's MEDIAN deck is 71%
invisible to the floor and 78 is 75%, rank 42 of 115, so it is not an outlier. A
payoff-density term was SIMULATED and DECLINED: it moved 16 decks, cut the C band 9→1,
pushed A to 62% (re-starting the BS8-06 saturation) and **left deck 78 at B anyway**. The
record cannot arbitrate either — 79 matches, int+ca correlates with winning at **r =
−0.03**, nothing near the ±0.22 noise band. Spread is healthy (A 63 / B 43 / C 9). The
remedy the rubric already provides is the human letter, which may sit ONE band above the
floor. Full measurements in `docs/gotchas.md` under G-27 and in the tiering section of
CLAUDE.md.

**A gate came out of it, and 14 deck files were re-grounded.** The rationale audit priced
only NUMBERS, so the commonest structural claim a `#: tier:` block makes — a floor BAND
letter — was unverifiable by construction, and re-deriving the thresholds had left **15 of
the roster's 36 floor-band claims false**, all reported CURRENT. `_FIG_FLOOR_BAND` closes
it; all fifteen were re-grounded and **no tier letter was touched**.

**One find from 2026-09-02 worth not re-deriving.** Deck 78's `#: notes:` claimed Starfield
Vocalist saw four noncreature permanents while naming two lands (Birnin Zana Plaza, Temple
of Enlightenment) that the same day's manabase rebuild had already removed — and their
replacements (Gathering Place, Urban Retreat) have no triggered ability at all, so the
real count is TWO. Corrected in the deck file with the reasoning. The general shape:
**a manabase swap can quietly cut a doubler's fodder, and no gate sees it** — G-27 keeps
`#: notes:` out of the staleness scan on purpose, because a build log may legitimately
name an absent card.

`.cycle/team-avatar-pile-analysis.md` was DELETED 2026-09-02, its contract satisfied — the
swaps landed and its findings are folded into deck 78's 57 `#: notes:` lines. The other
three working docs (prune, wylie-tap, hob-followup) were DELETED 2026-09-23 at the owner's
instruction with their proposals unapplied (CLAUDE.md → Session state; `git log
--diff-filter=D -- .cycle/` recovers them) — the line that called them live predates that. Standing items the user has explicitly deferred: the Endstone shell, Wylie
Variant B, the Army/amass deck, 26a near-mono-blue rebuild, deck 76 second-wave crafts, and
the unexamined fit-pass leads (Innocuous Rat → 62, Graveshifter → 77, Carrot Cake → 42a,
Fanatic of the Harrowing → 70, six deck 31 suitors). Deck 8 still carries a pre-existing
pip-intensive flag (16 B / 1 R / 3 G against thin R–G splashes) — noted, never actioned.

**Two open design calls carried forward from the 2026-09 blocks, neither a defect:**
`--audit-targets` checks wishlist→deck and nothing checks deck→wishlist (272 deck craft
targets are outside the 186-row wishlist, which is CURATED — whether that view should
exist is the user's call); and the colour-source computation exists three times
(`cmd_mana`, `cmd_consistency`, `deck_color_sources`) and agrees today with nothing
checking that it keeps agreeing.

---

## 0-pre. TWELVE DECKS WERE RENAMED on 2026-08-14 — read this before searching by name

The repo adopted MTG Arena's own deck names via `parse_matches.py --sync-names`. **Older
notes in this file, in `.cycle/STATE.md` and in `.cycle/blocks/` still use the OLD names**
— those are dated records and were deliberately left alone. Match on the deck NUMBER, not
the name, when following an older note.

| # | was | now |  | # | was | now |
|---|---|---|---|---|---|---|
| 19 | Bird Brain | Bird Brain — Bant | | 51 | Unlock | Unlocked |
| 26b | Iron Forge — Scrapyard Tithe | Iron Forge — Ancient Decay | | 52a | Void Demons — Dark Realms | Void Demons — Void Realm |
| 28 | Dino Stampede | Triceraton | | 56a | One Fell Swoop — Overgrowth | One Fell Swoop — Executioner's Song |
| 45 | Exile Dividend | The Exiles | | 57 | Jeskai Tempest | Tempest |
| 48 | Doombot Array | Doombots | | 58 | Gold Standard | Treasure Planet |
| 49 | Scaleforge | Big Draco | | 59 | Stampede Engine | Stampede |

Four variants were then renamed BY HAND to keep the `<parent> — <variant>` convention
(28a, 45a, 48a, 51a); the tool flags those but cannot compose the new name. Three prose
citations in other decks were repointed. **The divergence regrows** — it comes from how
decks are named in the client — so re-run `--sync-names` (it is opt-in and reports without
the flag) rather than assuming the two sides still agree.

**EIGHT DIRECTORY SLUGS MOVED WITH THEM**, so an older note's PATH will 404 even when its
deck number is right. Deck ids come from the leading number, so nothing broke:

    28-dinosaurs -> 28-triceraton          51-unlock          -> 51-unlocked
    45-exile-dividend -> 45-the-exiles     57-jeskai-tempest  -> 57-tempest
    48-doombot-array -> 48-doombots        58-gold-standard   -> 58-treasure-planet
    49-scaleforge -> 49-big-draco          59-stampede-engine -> 59-stampede

Plus three variant FILES: `26b-scrapyard-tithe` → `26b-ancient-decay`, `52a-dark-realms`
→ `52a-void-realm`, `56a-gruul` → `56a-executioners-song`. Resolve any path through
`deck.py`/`discover_decks`, never by typing a slug from an old note.

---

## 0-latest. BROAD SCAN #6 — the top 5 landed 2026-08-19 (superseded by §0-current)

**Supersedes §0-newest below where they disagree.** Gates: all invariants hold with **ZERO
soft warnings**; **1333 pytest passed / 1 skipped**. Full block:
`.cycle/blocks/2026-08-broad-scan6-top5-broad-implement.md`.

### Landed
- **Four removal templatings now score interaction** (they scored ZERO): the removal AURA
  (`enchanted creature gets -N/-N` — Dead Weight, Debilitating Injury, Mire's Grasp, 20 cards)
  and three coordinated-qualifier shapes the two-adjective run could not reach (11 cards).
  **K-14 roster diff: 0 decks moved, 0 tier floors moved** — no deck runs one of the 29, so the
  value is entirely in the recommender's candidate set.
- **Ownership now resolves a FRONT name against a FULL-name library row.** `lib.owned_qty` only
  ever went full → front; 8 rows are stored under the full `A // B` name, so `deck.owned` said
  "NOT IN LIBRARY" for an owned card. Aliased in all four library-side builders
  (`deck.load_collection`, `pool.owned_counts`, `card._owned_index`; `wishlist.owned_index`
  already had it) via `lib.alias_front`.
- **CLAUDE.md's "the library stores the front only" is corrected** — it is false for those 8
  rows, and README had it right the whole time.
- Dashboard mana tokens got **light-mode values** (they were pastel-on-near-white in the deck
  detail's colour bars); `attachHover` takes an explicit **focus host**, so the card preview
  follows focus on all three surfaces instead of one; **deck 73's six hand-written collector
  numbers** were replaced with resolved ones.

### The open item this created, and it is a real decision
**The TAXONOMY half of the classifier hole was deliberately not taken.** 128 pool cards
neutralize rather than destroy — 83 "doesn't untap during its controller's untap step"
(tap-down), 45 "loses all abilities" — and carry no interaction role. **Six decks under-count
interaction today**: 15 by 2; 16, 27, 32, 38a, 38 by 1. None crosses a band right now, but
**deck 38 sits at interaction 3, exactly the B floor**, so one more cut on that axis grades it
wrong in the other direction. This is the same shape as the Equipment-bucket question already
on the list (§0-newest item 5): adding a bucket re-scores every deck running the type, so take
it deliberately with a K-14 diff, not as a pattern slip-in.

> **CORRECTION 2026-09-06:** the neutralize half above was CLOSED on 2026-08-19 — tap-down and
> ability-strip live in the Removal bucket behind a permanence line (docs/gotchas.md, "The
> neutralization bucket, closed"). The Equipment bucket was taken on 2026-09-06 as role credit
> only (0 of 114 floors moved). Neither is open; the remaining bucket-shaped families are extra
> combat, taxing and hand attack.

### Two gate gaps worth closing before they produce the next instance
- `check_dfc`'s registry-completeness scan only walks builders that read **card-pool.csv**.
  Every ownership index reads card-library.csv, which is why BS6-01 was invisible to it.
- `check_agreement`'s ownership pair compares `lib.owned_qty` against `deck.owned` — which
  agreed on the same WRONG answer. A pair whose two sides share a primitive can only catch
  divergence, never a shared blind spot; that is worth remembering when registering the next one.

### Two operator checks are outstanding (a file cannot prove either)
- **Scenario 5, extended:** dashboard in light mode → a deck's Stats "Color identity" bars and
  Mana "Strict color requirements" bars must be visible against their track.
- **Scenario 7, extended:** Tab to a card name in the roster CRAFT-PLAN table and in the IMPACT
  grid — the card image must appear on focus, as it already does for a wishlist name. Re-check
  the craft table after clicking a sort header.

---

## 0-newest. THE 2026-08-16 → 2026-08-19 SESSIONS (superseded by §0-current)

**Everything below this section predates 2026-08-16.** §0-now's "Library 2254 → 2275
printings" is four days stale: the roster is now **2362 cards / 113 decks** (the
session-start hook prints the live figures — trust it, not any number written here).

### What landed

- **Two ingests** (36 cards, then 24) plus a run of one-off ownership corrections the
  user supplied as they were noticed: Watery Grave, Hobbit Hole, Explosive Derailment ×2,
  Great Train Heist, Nexus of Becoming, Racers' Scoreboard ×2, Krang & Shredder.
- **The 37 Wizard family (37 / 37a / 37b) was tuned hard** off a user observation that
  turned out to be the right diagnosis: the payoffs split into "noncreature spell"
  triggers (17 feeders) and "instant or sorcery" triggers (only 10), and the latter was
  the starved half. Roughly a dozen swaps followed, the manabases went 9 → 6/7 tapped
  lands, and **37a was re-graded B → A at the user's call** (never auto-write a letter).
- **Eagle package** placed into 19 / 19b / 67; **landfall / land-puller** work across
  19, 19b, 40a, 50a (sac-fetch lands, Bonny Pall, Seedship Agrarian, Loot).
- **Artifact family** 26 / 26a / 26b / 48: Simulacrum Synthesizer placement, Lady Octopus
  top-end for 26b, manabase audits (26a 23 → 24 lands, 48 Mountain → Island).
- **`reconcile_crafts.py` write bug FIXED** — it reported before writing, so
  `--apply | head -6` died on BrokenPipeError having printed a success summary and
  written nothing. Two real batches were lost that way, each found only because the user
  re-grepped the library, and `check_all` could not see it. Writes now precede the
  report; pinned by a test that fails against the unfixed source. Rule is G-10.
- **A `/sync-docs` pass**, then **four `_ROLE_PATTERNS` whitelist holes closed** — see
  the G-67 section of `docs/gotchas.md` for the measurements. The big one: the anthem
  pattern hard-coded the noun `creatures`, so every tribal lord (146 cards) scored no
  anthem role, invisible because anthem is not an axis `tier_band` grades.

### State you should verify rather than assume

- **PRs #136 and #137 are merged. Commit `b6ff446` (the role-pattern work) is pushed to
  `claude/magic-deck-swaps-b1h3no` but NOT merged** — no PR was opened for it, because
  the user asks for PRs explicitly and had not for that one. Check `git log
  origin/main..HEAD` before assuming the branch is clean, and per CLAUDE.md restart the
  branch from `origin/main` if its PR turns out to have been squash-merged.
- `check_all` is green with **one** soft warning (6 unverified printings, all deck 73).
  It was three earlier in the cycle; do not read the drop as a regression in the gate.

### Open items, in the order they are worth picking up

0. **F-CUTS-01 (plan-aware `cuts`) was BUILT, MEASURED and DECLINED 2026-09-22 — read
   `.cycle/HISTORY.md` before re-proposing it.** The finding file is deleted; its numbers
   live there. Short version: 40 hits over 205 cards in the only 8 decks it could fire on,
   **25 clearly false (precision <= 37.5%)**, it flags aggro FINISHERS as off-plan
   (Aurelia in two decks), it re-opens G-60/G-83 on cost-reduced cards, `_MANA_SOURCE_RE`
   misfires on a fight spell, and it **could not fire on deck 1, the case that produced
   it**. TWO LIVE RESIDUALS SURVIVE THE DECLINE, both zero-code:
   **(a)** `#: protect:` is the existing mechanism for "stop offering my signature card"
   and several decks do not use it — deck 1 had none, which is why its namesake ranked #1
   cut; **(b) CLOSED 2026-09-22.** All seven got an explicit `#: plan: midrange` —
   `shape` read four as SLOW and three as MIDRANGE, none as fast, all on 24-25 lands.
   Four floors dropped A→B (20, 35, 36a, 39) and no letter became indefensible: 35 now
   MATCHES its floor and the other three sit one band above, which the rubric allows.
   The hand read found THREE falsified floor claims the rationale audit could not price,
   on top of the one it caught — all four corrected. Roster spread A 71/B 41 → A 67/B 45,
   top band 63% → 60%. **The remaining 47 were then swept and are SAFE.** Only ONE resolved to
   `aggro`, the one plan that changes the floor — deck 33, whose inference is CORRECT
   (avg MV 2.53 = 3rd percentile of the roster, 21 early drops with ZERO mana sources,
   nothing above MV 5, clock 6/7) and which now carries an explicit `#: plan: aggro`.
   Of the other 46, **32 share the identical interaction floor whatever they are
   labelled**, so a wrong label costs nothing there; 14 would GAIN a band if relabelled
   aggro (the conservative direction) and 13 of those are plainly not aggro.
   **ONE OPEN JUDGEMENT CALL: 38-armory.** Deck 33's curve twin (avg MV 2.51, 20 early
   drops, 0 mana, one card above MV 4) but TALL equipment-voltron where 33 is WIDE, and
   its own prose says "Equipment midrange". Calling it aggro raises its floor B→A and
   puts its claimed B BELOW the floor — a re-grade, not a header fix, so it was left
   alone. **60 of 114 decks now carry an explicit header.**
   **AUDIT GAP, not fixed:** `tier --audit-rationale` prices none of the
   qualifier-wrapped figure idiom — not deck 33's "(measured 1" against a live 6, nor
   the three falsified floor claims hand-caught above. 21 files use it, 14 state a
   `metrics floor X` letter, all 14 read correct today — but four only because they
   were hand-corrected, not because anything checks them. Widening those patterns needs
   the roster sweep G-26 mandates.
1. **The prune question is CLOSED WITHOUT AN ANSWER — `prune-analysis.md` was deleted
   2026-09-23 at the owner's instruction, unapplied.** Its own headline was that there is
   probably no cap pressure at all: the cap counts decks in the CLIENT and only **48 of
   114** repo files carry an `#: arena:` header, so the whole document was conditional on
   a count nobody has taken. If the prune question returns, take that count first
   (`parse_matches.py --apply` harvests the headers) and recover the analysis with
   `git show` — do not re-derive it by hand. The one cheap action it named WAS taken
   before deletion: deck 15's archetype header no longer claims deck 16's waterbend axis.
2. **Ownership drift — the two KNOWN cards are cleared, the CLASS is not.** Cool but Rude
   and Captain Howler, Sea Scourge were reconciled on 2026-08-19 and 26b now checks
   fully buildable. But every one of the ~10 corrections this stretch was found the same
   way — **the user noticed**, not a gate — so the honest read is that the library is
   still drifted in places nobody has looked. `import_collection.py` against a tracker
   export is the only tool that sets counts EXACTLY (including DOWN, which
   `import_arena.py` cannot by construction) and would settle the whole class at once.
   Worth doing before any wildcard-spending pass, since ownership is the premise most
   likely to be false (G-10).
3. **Craft options named but not taken** (information, not a budget — per the Player
   Profile, never gate a card on ownership): Undergrowth Recon (best home is now 50a),
   Steam Vents (serves 26 / 26a / 26b / 48), Icetill Explorer, Forensic Gadgeteer,
   Mystical Teachings, Fabled Passage.
4. **Parked cards, with the condition that would un-park them recorded** — Thranduil
   needs a BGU Elf shell; Double Down needs NONLEGENDARY outlaws in blue (the legend rule
   kills the copies, which is why 44/44a were rejected); a second Simulacrum Synthesizer
   is not needed because copies are fungible across decks.
5. **A taxonomy question the role-pattern pass deliberately did not answer.** 11 of the
   26 remaining zero-role cards are **Equipment** (attach / equip / hone counters), a
   class `_ROLE_PATTERNS` has no bucket for; tap-down, extra-combat, taxing and hand
   attack are in the same position. Adding a bucket re-scores every deck running the
   type, so it is a decision to take deliberately, not a pattern fix to slip in.
6. **Wylie Variant B** (mono-W tap-down control) was specced-but-undrafted in
   `.cycle/wylie-tap-analysis.md`, which was deleted 2026-09-23 with the spec unbuilt.
   `git show` it if the build is ever wanted; Variant C was already parked.
7. Noted in passing: **26a's own file flags that a near-mono-blue rebuild would eliminate
   its mana problems** — a real option nobody has priced.

### Traps this stretch re-confirmed

- **A stale `#: tier:` figure is created BY a successful tune.** Moving a graded axis
  makes the prose citing it wrong; `tier <id> --audit-rationale` catches it and the
  roster sweep in `check_all` is the backstop. Two figures went stale on 2026-08-19 from
  a pattern change alone — the deck files were not even edited.
- **Write a test fixture from the card's REAL text.** A paraphrased Blur of Blades
  fixture passed a pattern that the real card refutes — G-67's stated trap, hit live.
- The user corrects card assessments and is usually right (Lasting Tarfire, Super
  Intelligence, Cornered by Black Mages, Mona Lisa were all defended successfully).
  Re-derive from oracle text before holding a position.

---

## 0-now. THE 2026-08-15 SESSION (superseded by §0-newest above)

**Landed:** a 17-card HOB ingest, four swaps applied, five flex lines added, and the
match-log tooling batch (findings 1–4) that preceded them. Library 2254 → 2275 printings.

- **Ingest (17, all new).** Routed crafted/opened → `reconcile_crafts.py`, 1 copy each.
  Two names had to be corrected before the paste would parse and BOTH are the shape that
  silently loses a card: "Misty mountain raider" is **Misty MountainS Raider** (plural),
  and "Down, down to goblin-" was truncated mid-name. `deck.py resolve` reported the
  first as not-found rather than guessing — trust that refusal.
- **Swaps applied:** 39 −The Last Agni Kai +Chainsaw · 29a −Bombard +The Mountain-king's
  Return · 54a −Loki Laufeyson +Bilbo, Thief in the Night · 19 −Dazzling Denial +Bard,
  King of Dale. All four preflight READY, all four rationales re-grounded.
- **DECK 19'S OPEN RE-GRADE IS CLOSED, and not the way it was leaning.** It had been
  flagged possibly UNDER-graded since 2026-08-09 (floor A, letter held at B pending a
  human call). The swap moved interaction 5 → 4 and card advantage 2 → 3, so the floor is
  now B and matches the letter. Do not re-open it as an under-grade. **Watch interaction
  4** — one more cut on that axis and the floor drops BELOW the claimed B.
- **Open, parked in the decks' own flex blocks** (so they cannot be lost): Bolg of the
  North → 55, Down Down to Goblin-town → 42a, Gandalf Goblins' Bane → 37 / 37a / 37b.
  Each line names its cut and the reasoning. Gandalf goes in ALL THREE — copies are
  fungible, it is not a choice.
- **Owned but with no home yet:** Gleaming Splendor, Key to the Side-Door, Elrond
  Moon-Reader, Misty Mountains Raider, Great Ugly-Looking Goblin, Old Fat Spider Can't
  See Me. The two amass cards want an Army deck the roster does not have — that is a
  build-a-deck idea, not a fit problem.

---

## 0. Repo position — CURRENT (2026-08-12, broad-scan-4)

- Working branch **`claude/broad-scan-xju0r1`**, one commit ahead of `origin/main`
  (`3b8e9bd`, the broad-scan-4 top-5 implementation), **pushed, no PR opened**. PR #120
  merged 2026-08-11, so the branch was restarted from `main` at the start of this cycle.
  **Check `git log origin/main..HEAD` before your first commit** — if it is empty, the last
  PR merged and you must restart from `main`
  (`git fetch origin main && git checkout -B <branch> origin/main`).
- Gates green: `check_all` all invariants hold with **ZERO soft warnings**; **1,266 tests
  in 29 files + conftest**, full suite green. The 7 blank-Card-Text `validate` warnings are
  K-11 vanilla creatures, expected, not a data gap. (The 7 stale flex lines §1 used to name
  were retired in `253cd13`.)
- Collection **2,186 library rows / 2,182 distinct names**; roster **103 deck files, 101
  of them roster-counted**, numbered through **68**; 34 `deck.py` subcommands; 13
  model-sanity gates + `check_all`. **40-brawl** is the roster's third Brawl conversion.
- **`dashboard.html` and `gallery.html` were both rebuilt this cycle** and are current — no
  `make dashboard` outstanding.
- **`ROADMAP.md` was regenerated 2026-08-11**; its strategic bet is match volume.
- **TWO OPERATOR VISUAL CHECKS ARE OUTSTANDING** and are the only part of broad-scan-4 a
  file cannot prove: the gallery in LIGHT mode (Regression Scenario 5's new leg — that
  palette has still never been rendered by a person) and a keyboard walk of the two
  repaired dashboard controls (Scenario 7). Neither blocks anything.

## 1. Repo position (broad-scan-3, 2026-08-09 — superseded by §0)

- Working branch **`claude/broad-scan-3fw71t`** (broad-scan-3, 2026-08-09) — **merged as
  PR #120 on 2026-08-11.** Earlier: PRs #110/#111/#112 all merged 2026-08-09.
- Gates at the time: `check_all` all invariants hold, with **one soft warning** — the 7
  stale flex lines the 2026-08-11 `+In` check surfaced (decks 8, 14, 26, 26a ×3, 50), since
  retired. **1,262 tests in 29 files.**
- Collection **2,186 library rows**; roster **103 deck files**, numbered through **68**.
  (Decks 67 Warpwright and the 68 Frog Sage family — 68 Sultai blink, 68a Bant
  wide-counters, 68b Selesnya burrow — were drafted 2026-08-10/11.)
- **PRs #116/#117/#118 merged 2026-08-11.**

## 2. What the broad-scan-3 cycle did (2026-08-09)

One `/broad-scan` (three stages, five parallel subsystem deep-reads) producing findings
**BS4-01…BS4-45**, then six implementation passes. Every block is in
`.cycle/blocks/2026-08-broad-scan3-*.md` — read those, not this summary, for detail.
Gates ended green with **ZERO soft warnings** and **1,188 tests**.

The changes most likely to affect your daily work:

1. **`suggest --lands` no longer offers back-face lands.** It filtered on a whole type
   line, so any card with `// Land` on its BACK qualified — **81 pool cards**, and three
   of deck 52's four top picks were unplayable as lands. This is the one that would have
   cost you a real deck slot.
2. **Every craft surface now flags rotation.** `suggest --lands/--ramp/--interaction` and
   `tier --to`'s craft fillers were the last silent ones, and they are the surfaces whose
   whole purpose is spending wildcards.
3. **`#: protect:` / `#: uncastable-ok:` finally work on DFCs.** Deck 66's header named
   its own title card and `cuts` ranked it as cuttable anyway.
4. **The rationale audit now checks `#: archetype:` figures**, which G-27 had claimed for
   a year while the figure loop read `#: tier:` alone.
5. **Ownership no longer ranks recommendations.** Three needs recommenders sorted owned
   cards above unowned at equal score; the goal is the best LIST, and owned data goes
   stale (see §5's ownership trap).

## 3. What the cycle decided rather than built

- **`check_commands`' executable-shape rule was measured and REJECTED for subcommands.**
  Requiring `python3 scripts/deck.py <name>` — the rule the SCRIPT half uses — would have
  failed **27 of 34 live subcommands**, because the skills write 30 of their references
  bare and only 3 sit in fenced code blocks. A caution CLAUSE is suppressed instead, which
  measured as costing zero coverage. **Measure before tightening a passing gate.**
- **Widening a scan needs its suppressions in the same change.** Extending the rationale
  audit to archetype figures returned **3 hits of which 2 were FALSE** (one quoting
  another deck by NAME, one quoting *Standard's* Dragons), and the suppressions written
  for those then **muted the 1 real one** until the parent-name case was handled — deck
  26a is "Iron Forge — Virulent", so its PARENT's name is a substring of its own.
- **The gate tests were mutation-tested against VACUOUS gates.** Making each hard gate's
  `check()` return `[]` is DETECTED in all five cases, so `tests/test_gates_fire.py`
  catches a dead gate, not merely a broken model. That is the difference between a
  "watched it fail" layer and a passing test.

## 3b. The 2026-08-09 session: a duplicate-craft sweep, and a data problem

**Read this before recommending any wildcard spend.**

A pass over all eleven decks whose craft plans contained a rare/mythic DUPLICATE (own 1,
deck wants 2) swapped eight of them out for distinct cards, nearly all already owned —
55b (five), 57 (three), 50, 56a, 58, 48 — freeing roughly ten rare-equivalents for the
cost of one common. Six duplicates were KEPT on their merits, each with the reason written
into its deck file: 2nd Appa, 2nd Sokka, 2nd Craterhoof, 2nd Ashroot, 2nd Gas Guzzler,
2nd Vnwxt. **The pattern that held across all eleven: a LEGEND's second copy almost never
survived scrutiny (it cannot share a battlefield with the first), while the duplicates
worth keeping were non-legends doing engine work, or cards with no functional cousin in
the format.** The Last Agni Kai is the priority craft — 56 and 56a are each short their
SECOND copy, and since copies are fungible one more rare completes both. (It was three
decks until 2026-08-31, when deck 59's crafts were ingested; 59 wants one copy and now
owns it.)

**But the ownership data was wrong four times during that pass** — see `[G-10]`. Two decks
were graded against counts that turned out false, and one recommendation used a craft cost
as a *reason*. Nothing in the toolchain can detect this. **Run `import_collection.py`
against a full tracker export before acting on any craft plan**; it is the only tool here
that sets counts exactly, including downward.

## 3c. The 2026-08-09 evening session

**Decks.** 55b/57/66 crafted and now FULLY OWNED (27 cards ingested, verify 27/27) —
55b and 57 were the two the dedup pass reworked most. Deck 19 gained Elspeth, Storm
Slayer (−Dazzling Angel), taking interaction 4→5 and the **metrics floor B→A**; the
LETTER is still B and wants a human call. Deck 26b replaced both ~2026 pending crafts
(−Inti/+Captain Howler, −Captain Storm/+Scrounging Skyray) and parked Vision of Love in
flex. **40-brawl** is a Standard Brawl conversion of deck 40 led by Ignis Scientia — The
Goose Mother was the better card and was rejected because a COMMANDER that rotates in
months is the deck's identity expiring.

**Two swaps were applied and then REVERTED on the user's challenge**, both worth reading
before re-proposing: Marauding Mako into 26b (the deck holds 16 artifact-creators against
17 discard cards — trigger frequency was a tie, and the cut card had trample in a deck
with almost no evasion), and Owlin Historian into 19 (the user wants Aven Interrupter
kept; the `{W}{W}` fix should come from LANDS).

**Tooling.** The rationale audit was **reworked against fixtures from five live misses**
— see `[G-26]`. Its first clean sweep found **six real stale rationales** (decks 30, 37b,
44, 48a, 51a, 58) that a scan run ~20 times that day had passed. `[G-16]`'s ENTERS-caveat
residual is fixed. `normalize_format` closes a latent trap where `#: format: historic-brawl`
disabled both the size floor and the copy limit (`[G-09]`).

## 4. Standing items, owner-paced — unchanged and still the biggest gaps

- **`matches.csv` EXISTS NOW — 9 matches, 8 attributed to decks 7 / 19 / 45.** The gap it
  used to name is only dented: n=2, n=2, n=4 per deck, and `--report` refuses a percentage
  under 20, so 34 decks still carry a PROVISIONAL tier graded against internal consistency
  alone. What changed is that the pipeline has now run end to end against real data, and
  running it again is cheap. **Two things the first real log settled, both the hard way.**
  `courseId` is the AVATAR cosmetic, not the deck — the nine rows were recorded against it,
  and a `#: arena: <courseId>` mapping was documented in the parser, the README and the
  skill, before anyone read the values. The real deck is in `EventSetDeckV3`, so the
  extraction grep is WIDER than the one every doc used to print; use the current one. And
  the 7/27 match is permanently unattributable — its log had rotated — which is what the
  12-hour bound protects: it stays blank rather than borrowing 8/07's deck. Decks 7, 19 and
  45 now carry `#: arena:` headers with both the Arena name and the stable `DeckId` GUID;
  add one to each deck as it gets played. See `[G-57]`. Still owner-paced: it needs games.
- **Deck 49 Big Draco (renamed from "Scaleforge" 2026-08-14) rotation-proofing — Route A,
  measured and NOT applied.** The user
  said "I will hold off on these changes for now," so it is queued, not rejected. Do NOT
  re-derive it: −Gishath/+Etali, Primal Storm · −Palani's Hatcher/+Savage Land Dinosaur ·
  −Decadent Dragon/+Nova Hellkite · −Realm-Scorcher Hellkite/+Steel Hellkite (craft R) ·
  −Flick a Coin/+Molten Exhale (craft C). Craft plan 18 → 15; the only rotating cards left
  would be the 2027 trio (Dragonhawk, Terror of the Peaks, Three Tree City), which is the
  user's call — a year of Standard for premium cards.
- **Deck 21a wants a HUMAN tier re-grade.** The K-14 fix took its card advantage 3 → 5,
  removing one of the two weaknesses its below-floor letter rested on; a one-source blue
  splash is now the only thing holding it down. Letters are never auto-written.
- **The Google Sheets round-trip needs its one-time operator setup.** The dev half is done;
  run `python3 scripts/sheets_sync.py check` — it names every missing part (packages, key
  file, sheet id, and whether the sheet is shared with the service account) and writes
  nothing.
- **The match-log rolling archive needs its one-time operator setup, and it is the one
  setup item with a DEADLINE ATTACHED.** `Player.log` is overwritten on every Arena
  launch, so until the launchd job in `.claude/commands/log-matches.md` Stage 0 is
  installed, every unextracted session is lost permanently — the 2026-07-27 match already
  is, and no tooling can recover its deck. The block was written but NOT executed here
  (this container is Linux; `launchctl` is untestable from it), so **it is unverified on
  the user's machine**: the verification step is `~/mtga-logs/snapshot.sh && wc -l
  ~/mtga-logs/arena.log`, and a zero count most likely means macOS is withholding Full
  Disk Access from `/bin/sh`. Ask about this before asking for a log paste.
- **The perceptual halves of Regression Scenarios 5–8 need a person at a browser**, and
  Scenario 9 needs a person with a real `Player.log`. The markup contracts are pinned by
  `tests/test_templates.py` and the match parser by `tests/test_parse_matches.py`, but
  contrast, focus rings, phone-width reflow, and a real Arena client's naming and rotation
  behaviour are none of them code-checkable.
- **October rotation pass is pre-loaded**: deck 28's flex block names successors for its
  six owned rotating cards; deck 28a has never had the pass; deck 36 loses Kutzil with no
  safe replacement for his "opponents can't cast spells during your turn" half.

## 4a-bis. WHAT THE 2026-08-11 SESSION CHANGED, in one place

Read this before §4b — several of its items moved.

- **Three PRs merged** (#117 ban replacements + deck 28 rebuild, #118 the deck 68 Frog
  Sage family, #119 the tooling/doc pass). Roster is **103 deck files through 68**;
  library **2,186 printings**; **1,262 tests**.
- **Two cards were BANNED out of Standard** (Badgermole Cub, Gran-Gran) and replaced
  across ten decks. The pool's `Legalities` is a build-time snapshot, so nothing in the
  repo flagged it — the ten decks were quietly illegal until a human noticed. **There is
  no gate for this and there cannot easily be one**; treat a ban announcement as an
  event that needs a `grep -rl` over `decks/` and a replacement pass.
- **Two staleness scans gained their missing half** (G-04 `+In`, G-26 prefix collision)
  and a role-pattern hole closed (G-67 target-first variable damage). The roadmap files
  the meta-gate for that whole bug class as Tier 2.1.
- **ROADMAP.md was regenerated** (it had been a 2026-07-31 snapshot through two cycles)
  and its strategic bet is Tier 2.2, match volume — which is §4's first standing item,
  now with a working pipeline behind it.
- **All staleness sweeps are at ZERO** as of this session: rationale, flex (both halves),
  header card-names, and the new `#~ note:` figures. `check_all` reports no soft
  warnings. If a fresh session sees one, it appeared after 2026-08-11.

## 4b. WHERE TO PICK UP — the shortlist for a fresh session

In priority order, with the reason. **Items 1 and 2 are unchanged and still first.**

1. **Run `import_collection.py` against a full tracker export.** FIVE ownership counts
   were wrong on 2026-08-09 (Cosmogrand, Halana, Ruby, Castle Doom, plus Cool but Rude's
   craft status), every one caught only because the user said "I actually have N". One
   was load-bearing in a recommendation. Nothing in the toolchain can detect this, and it
   should precede any wildcard spending.
2. **Deck 19's tier letter.** Its metrics floor is now A and the letter is B; `tier 19`
   reports it as possibly under-graded. The file records both sides. Letters are never
   auto-written — this needs a person.
3. **The three remaining Brawl conversions** the user planned: decks **46 Lightwing**
   (Delney), **4 Quantum Realm** (Ant-Man) and **11 Villainous** (Bullseye — note his
   identity is BR against a mono-B deck; a mono-B legend would be tighter). 40-brawl is
   the worked example; the pattern is one `#: commander:` line plus `#: format: Brawl`.
4. **The 100-card Historic Brawl build** the user asked about: seed **35a** (already
   60-card singleton, interaction 6 / card advantage 7) with **Terra, Magical Adept** as
   commander — her identity is 5-colour but she CASTS for `{1}{R}{G}`, so she unlocks all
   2,124 owned Historic-legal cards while asking the manabase for two. Avatar Aang was
   measured and rejected: he needs all four bends in one turn and airbend is owned 11
   against 22-24 for the others. (BS4-23 widened `wishlist._theme_model`'s deck-size
   window to accept 95–105 cards, so a 100-card deck will now be VISIBLE to
   `--suggest-targets` / `--rank` instead of silently dropped. That trap is pre-cleared.)
5. **Deck 19 Route B** — the white manabase. Aven Interrupter is 58% on turn three and
   Storm 61% on turn four; the fix is white DUALS, not cutting cards (the user said so
   explicitly after a swap was tried and reverted).

**Left open by broad-scan-3, in the order I would take them:**

- ~~G-37's two remaining scoring misses~~ — **DONE 2026-08-09, and only ONE was real.**
  Restricted mana ("spend this only to cast a creature spell") had ranked #1 for deck 52
  and is now discounted + marked `·restricted`. The conditionally-tapped miss **did not
  exist**: the 5.8-vs-4.6 gap the note cited was mono-colour vs DUAL, not tap handling —
  both tapped shapes score identically. The real limitation is the opposite and
  conservative (a conditional land never gets the untapped premium even when the deck
  meets the condition), so it prints `·tapped?` rather than guessing. **The lesson is in
  `docs/gotchas.md` [G-37]: re-measure a scoring claim against a control that differs in
  only the axis being blamed.**
- **`make dashboard`** — the committed snapshot is one rebuild behind BS4-42's KPI data
  path. The deployed Pages copy builds from source and is fine.
- **The six operator visual checks** in
  `.cycle/blocks/2026-08-broad-scan3-batch5-broad-implement.md`, above all the gallery's
  light palette: Batch 5 gave it a colour scheme that has **never been rendered**, and
  correctness there is the half a file cannot prove.
- **`/roadmap`** — ROADMAP.md is a 2026-07-31 snapshot and a whole scan cycle has landed
  since.

## 5. Traps re-confirmed this cycle

- **A grace clause added so a fix costs nothing is a place the fix can cost nothing.**
  BS2-23 made a tag edit defeat the pool's freshness reuse via a content fingerprint, and
  gave pre-existing stamps a pass: unknown → don't rebuild. But the reuse path returns
  BEFORE writing a stamp, so unknown was an ABSORBING state and the check could never arm.
  Found only because Batch H's seven keyword mappings produced a byte-identical
  `card-pool.csv` while step 2/6 announced itself and `check_all` stayed green. **Verify
  the artifact changed; do not trust the step that says it ran.**
- **A registry a human maintains cannot see what nobody added to it.** `check_dfc`'s alias
  registry checked the loaders someone listed, and every bug in that class was a loader on
  no list. The fix was to find them in the AST instead — and it found one immediately.
  This is the `check_commands` lesson again: a capability nothing reaches is invisible.
- **A check never watched failing is not a check.** The writer — the path every canonical
  file in the repo goes through — had thorough tests of what it DOES and nothing proving
  those tests would fail if it stopped. The mutation layer added in Batch H caught a wrong
  expectation of mine on its first run.
- **Before editing a module, scan for its test DOUBLES.** Three broke this cycle by
  encoding old behaviour, twice in Batch H alone (a two-line pool stamp written by
  default; a pinned copy of a warning string whose claim had just been refuted).
- **A swap's prose goes stale BY CONSTRUCTION.** Run `tier <id> --audit-rationale` after
  every apply and fix it in the SAME commit. A roster-wide tag change does this too: the
  H-6 retag moved two central-theme counts and both `#: tier:` figures needed re-grounding.
- **Copies are fungible.** "Already used elsewhere" is never a reason to exclude a card —
  one owned copy plays in every deck simultaneously.
- **A theme miss is not a colour-identity gap.** `suggest-homes` returning zero rows means
  no shared CENTRAL THEME, not that no deck of those colours exists. CLAUDE.md `[G-31]`.
- **Never hand-write `(SET) COLLECTOR#`** — use `deck.py resolve`, and pass `--expect 60`,
  which caught three 59-card drafts.

## 5b. Traps added 2026-08-09

- **A `#: plan:` header is a GRADING INPUT, not a label.** Deck 56a carried `aggro` while
  its own archetype prose said "slower, bigger"; the aggro path substitutes a clock score
  for interaction, which floated its floor to A. Corrected to `midrange`, the floor read B
  and the letter followed. Nothing flags this — the guard compares the letter to the floor,
  and the floor is what the wrong plan moved.
- **`stats`' power-N flag appended an ENTERS-trigger caveat regardless of timing —
  FIXED later the same day** (`[G-16]`): the flag now reads the trigger's own line and
  says "printed count is a FLOOR" for attack-time gates.
- **The rationale audit missed five live cases in one day and was REWORKED against
  fixtures** (`[G-26]`): possessives, self-name cues, short comma-heads, cross-sentence
  suppression and cross-deck figures are fixed; six real stale rationales surfaced on
  the first clean sweep and were corrected. The still-live residuals are in G-26.
- **Craft cost is REPORTED, never REASONED FROM** (`[G-10]`). Four ownership counts were
  wrong in one session and one of them was load-bearing in a recommendation.

## 6. The one open item from the cycle's own findings — NOW CLOSED

**BS2-07's header-consumer sweep is CLOSED (2026-08-09, as BS4-01), and the way it was
deferred is worth carrying forward.** It was left open on a measurement — zero live
instances, all 14 DFC-bearing headers using the full spelling — taken 2026-08-07. **Deck
66 was drafted 2026-08-08 with `#: protect: Eddie Brock` against a line storing `Eddie
Brock // Venom, Lethal Protector`, so the count was wrong the next day**: the deck's own
title card sat in its cut ranking while `header_card_staleness` reported the roster clean,
because that gate joins on `_ms_key` and the consumers did not. A gate vouching for the
thing it exists to detect is worse than no gate.

`deck._header_card_keys` is now the one home both headers share; every consumer keys its
side. Roster A/B against a pre-fix tree: exactly one deck changed (66), **zero tier floors
moved, zero uncastable counts changed**. Full evidence in `docs/gotchas.md` [G-63].

**The transferable lesson, now written into G-63: defer on the MECHANISM, never on the
census.** A zero-instances count is a fact about a moment; whether a join can ever be
wrong is the property that actually decides.

---

## 2026-09-23 — the four live pile-analysis docs were CLEARED, unapplied

At the owner's instruction, and worth recording precisely because it is NOT the ending
the `/pile-analysis` contract describes. That contract is: fold the durable findings into
the deck files' `#: notes:`, THEN delete. Here the four docs were deleted with their
consolidated plans still proposed-not-applied. **This was a deliberate abandonment, not a
completion.** Nothing was folded first, so the analyses live only in git —
`git log --diff-filter=D -- .cycle/` finds the deleting commit, `git show <sha>^:<path>`
recovers a file.

What went, 1,407 lines in total:

- **`prune-analysis.md`** (176 lines, regenerated 2026-09-21). The roster-wide prune
  shortlist for Arena's 100-deck cap. **Its own headline was that there is probably no
  cap pressure at all**: the cap counts decks in the CLIENT and only 48 of 114 repo files
  carry an `#: arena:` header, so every number in it was conditional on a count nobody has
  taken. Its decision 1 said as much — "if the answer is near 48, close this doc". The
  15 × 16 pair, once the one real candidate at 19 shared spells, had already decayed to 11
  of 36 (cosine 80%) after deck 16's rebuild.
- **`uw-equipment-analysis.md`** (608 lines). The 94-card UW equipment pile. Its deciding
  finding, O2: the roster ALREADY holds four equipment decks (38 Armory WB, 39 Starforge
  WR, 74 Iron Hills Forge WR, 26 Iron Forge UR), so a UW build would be the fourth W-based
  one, and `suggest-homes` puts 38/39/74 first for almost every equipment in the pile.
  O3 is the half worth remembering: **11 equipment are homeless for exactly one reason —
  they are BLUE**, and no equipment deck on the roster is W+U, so a `{U}` equipment has
  nowhere to go by construction.
- **`hob-followup-analysis.md`** (341 lines). A 27-card mono-green pile against decks
  69 / 69a / 69b, with a ranked consolidated plan and per-add cut candidates. All
  proposed, none applied.
- **`wylie-tap-analysis.md`** (282 lines). Core drafted as deck 73 and Variant A as 73a;
  **Variant B (mono-W tap-down control) was specced and never drafted**, and it goes
  unbuilt. Variant C was already parked on a G-59 payoff count.

**ONE THING WAS SALVAGED BEFORE THE DELETE**, because it was a one-line edit the prune doc
itself called "the cheapest remaining action in this document": deck 15's `#: archetype:`
still read *"airbend + waterbend tempo"* and so still claimed the axis deck 16 was split
off to own. Measured before rewriting rather than taken from the doc: deck 15 runs **8
airbend cards against deck 16's ZERO, and 5 waterbend against its 14**, and its own
`#: notes:` already explains the five as cost fuel rather than a theme. Header rewritten to
say that, with the rationale audit re-run on BOTH decks per G-27 since the new prose cites
deck 16 by number.

**The transferable point.** CLAUDE.md's session-state list existed to stop a live doc going
unlisted; it now has to carry the opposite fact, that the slot is empty and the last
occupants were abandoned rather than finished. A reader who finds no `*-analysis.md` and no
note would reasonably conclude the work landed. It did not.

## 2026-09-23 — the checkland gate read the basic COUNT, never the basic TYPE

`lib._TAPLAND_CHECK_RE` matches two spellings in one alternation: the GENERIC "enters
tapped unless you control a basic land", where any basic satisfies it, and the TYPE-NAMED
cycle, "unless you control a Plains or an Island". Both returned kind `check`, and the
only thing any consumer knew was the deck's TOTAL basic count against
`_CHECKLAND_BASIC_FLOOR = 12`. A deck's basic count says nothing about whether it runs the
type the gate NAMES, so a land that can never be untapped in a deck took the untapped
premium there anyway.

**Found from the other end.** Nobody audited the predicate. A manabase pass on deck 2
(mono-red, 23 Mountain) had `suggest 2 --lands` rank Cori Mountain Monastery at #2, scored
7.2, labelled `·check` — tied with Fire Nation Palace, which genuinely is untapped there.
Its gate is a Plains or an Island. Reading a tool's output as a user is what surfaced a
bug 54 decks wide.

**Measured before the fix**, over on-colour candidates only: **81 (deck, land) pairs
across 54 of 114 decks**. Verified by hand — deck 11 (Swamp only) offered Great Arashin
City, gated on a Forest or a Plains; deck 50 (Forest only) offered Kishla Village, gated
on an Island or a Swamp.

**The fix went in the predicate, not the callers**, because G-35's whole point is that
there is ONE of it. `tapland_check_types` reads the gate's basics off NAMED CAPTURE GROUPS
added to the existing pattern — a second regex for "which types" is the parallel-source
shape this project keeps paying for. `tapland_kind(text, basic_types=None)` returns
`unconditional` for an unmeetable named gate, which is the literal truth and keeps it out
of `TAPLAND_CONDITIONAL_KINDS`. Omitting the argument reproduces every pre-fix answer, so
`wishlist --rank` (deckless) is untouched. Three callers opted in: the premium, the
`·check` RIDER (which was making the same wrong claim to the reader), and
`tapland_profile`'s tempo line.

**Roster diff**, measured by running `suggest_lands` over all 112 decks twice with the
predicate monkeypatched back: **79 scores moved, 91 rider labels corrected, 63 decks
changed a row, 6 decks' #1 pick changed** — every one off a land it can never untap.

**The second finding is the G-53 shape one layer up.** `/tune-deck` gated `suggest
--lands` on "if the scorecard says the deficit is … mana", which is right for `--ramp`
and `--interaction` and became wrong for `--lands` on 2026-09-20, when G-37 made a land
already in the deck a pick: the recommender's commonest output became advice for a
manabase that is NOT deficient. Deck 2 is the worked case — R 24, every card casting on
curve at >= 90%, no scorecard would have opened the list, and a free second Fire Nation
Palace was sitting in it. Step 5c runs it every time now, and says to read the TEMPO line
rather than the colour counts, because an unconditional tapland swapped for an untapped
dual of the same colours moves no probability figure at all.

**DECLINED, so it is not re-proposed:** feeding the tempo delta into a score. G-35 keeps
`tapland_profile` report-only for the G-25/G-60 reason, and nothing here changed that.

Full detail: `.cycle/blocks/2026-09-checkland-types-and-tune-deck-land-gate-broad-implement.md`,
plus two new dated sections in `docs/gotchas.md` under G-35 and G-37.

## 2026-09-22 — F-CUTS-01 (plan-aware `cuts`) BUILT, MEASURED and DECLINED

Third member of the family G-41 and G-42 already belong to: a `cuts` flag that was
proposed, prototyped, measured against the live roster and then NOT shipped. The numbers
are here so nobody re-derives them.

**What was proposed.** A display-only `⚠ off-plan` rider on the `cuts` table, gated on an
EXPLICIT `#: plan:` header, flagging (a) a nonland card at MV >= 5 and (b) an early drop
that only makes mana, reusing `_MANA_SOURCE_RE` (G-81). It came out of the deck-1 tune,
where `cuts` ranked **-Fire Nation Raider 33/33** — its single strongest KEEP — for a
4-mana 4/2 whose only text is a conditional Clue, plus -Kav Landseeker 28/33,
-Diamond Pick-Axe 18/33 and -Prickly Pair 14/33.

**Why it was declined — three independent reasons, in increasing order of force.**

**1. Coverage. It could not fire on its own motivating case.** Constraint 2 restricted it
to explicit `#: plan:` headers, because 54 of 114 decks have none and SEVEN read inferred
`aggro` at avg MV >= 2.9. Only **8 of 114 decks (7%)** carry an explicit `#: plan: aggro`,
and **deck 1 is not one of them** — its plan is inferred from the word "aggro" in its
`#: archetype:` prose. The finding's own safety constraint excluded the deck that produced
the finding.

**2. Precision. 40 hits over 205 nonland cards in those 8 decks; 25 are clearly FALSE
(62.5%), so precision is at best 37.5%** — G-41 measured 22% and G-42 <= 14%, and both were
declined. The failures are structural, not tunable:

- **The MV>=5 branch flags aggro FINISHERS**, which is backwards — an aggro deck's top end
  IS its plan. Aurelia, the Warleader (*"whenever Aurelia attacks for the first time each
  turn, untap all creatures you control. After this phase, there is an additional combat
  phase"*) was flagged in TWO of the eight decks. So were Full Throttle (two extra combats),
  Sozin's Comet, Twinflame Tyrant, Nova Hellkite, Streaking Oilgorger, Thor Odinson, Samut,
  Combustion Man and Spinerock Tyrant.
- **It re-opens G-60 and G-83.** Printed MV lies on exactly the cards it flags hardest:
  The Dawning Archaic (MV 10, *"costs {1} less for each instant and sorcery card in your
  graveyard"*), Valkyrie Aerial Unit (MV 7, Affinity for artifacts), Savage Ventmaw (MV 6,
  *"whenever this creature attacks, add {R}{R}{R}{G}{G}{G}"*), and Fate of the Sun-Cryst
  (MV 5, *"costs {2} less if it targets a tapped creature"* — in deck 73a, the TAP deck).
- **The mana branch fires BACKWARDS on the deck whose thesis it is.** Deck 73a is the
  tap-for-value build; Springleaf Drum, Dragonbroods' Relic, Hardbristle Bandit and Spider
  Manifestation are its ENGINE and all four were flagged. G-42's signature.
- **`_MANA_SOURCE_RE` misfires at this caller, exactly as its own docstring already
  warned.** The Last Agni Kai — a `{1}{R}` FIGHT spell — matched on *"add that much {R}"* in
  its excess-damage rider. Mardu Devotee was called "mana-only" while reading *"when this
  creature enters, scry 2"*. `deck.py` L6681-6686 already records this primitive measuring
  "much worse precision" when it reached a second caller (89 decks against a hand-rolled
  40); G-40's rule fired again, as written.

**3. The survivors are redundant.** Strip the 25 false positives and the ~15 left all say
"this card is expensive" — which the `cuts` table's **MV column already prints beside every
row**. A flag that restates an adjacent column is noise with extra steps.

**What is NOT declined, and is the real finding.** `cut_keep_score` genuinely reads no mana
value and no plan — that part of F-CUTS-01 is confirmed and unchanged. The two things worth
doing are both cheaper than the flag:

- **`#: protect:` already exists and deck 1 was not using it.** It hard-excludes by name,
  and its absence is why the deck's namesake ranked #1 cut. Zero code.
- **The 7 decks whose INFERRED plan is wrong are a live defect in `tier`, not just in
  `cuts`** — the plan is a grading input (the deck-56a lesson). 39-starforge (3.40),
  35-hack-n-slash (3.36), 20-honor-among-thieves (3.33), 36-panthera (3.31),
  02-thundergod (3.28), 37-wizardz (3.11), 01-black-sun (3.03). That backfill is editorial
  work on the deck files and needs no code at all.

**Do not re-propose the flag without new evidence.** The MV-branch problem is not a
threshold that can be tuned: "expensive" and "finisher" are the same cards in an aggro
deck, separated only by the deck's PLAN — which is the thing no text model here holds, word
for word the reason G-42 was declined.

## 2026-09-20 — deck 16/79 manabases, then the three tooling fixes they surfaced

(Moved verbatim from STATE.md's "Where I left off" on 2026-09-23, when that rolling
section was replaced. STATE.md is the CURRENT cycle only; narrative belongs here, and
this entry had never been carried across.)

**2026-09-20 — deck 16/79 manabases, then the three tooling fixes they surfaced.**
PR #187 merged (four deck-79 swaps, the library reconcile, both manabases rebuilt, the
dashboard). Then `/broad-implement 1-3` on branch `claude/sync-commands-mmmsdb`, restarted
from `main` after the merge. `check_all` green, `check_docs` 114 rules, `check_commands`
OK, both `--help` levels OK.

**THE THREE FIXES ARE IN THE BLOCK FILE** — read it rather than re-deriving:
`.cycle/blocks/2026-09-manabase-recommender-tapland-taxonomy-broad-implement.md`.

**Two of the three findings were not what I filed, and the corrections matter more than
the fixes.** Finding 2 was filed as "checkland vs board-state" and MEASURED as four
families with opposite early-game timing (fast / check / slowland / board state) — the
measurement widened the fix. Finding 3 claimed `collection_stamp_note` could not tell
"never" from "30 days ago"; it ALREADY could, and the only real gap was that `check_all`
never called it. State a finding from the code, not from the symptom that surfaced it.

**A PROCESS FAILURE TO NOT REPEAT:** a background full-suite run reported five failures
that were artifacts of my own concurrent edits to scripts/ while it was reading them. All
five passed on the settled tree. The clean re-run is now guarded by a before/after md5 of
scripts/ — never edit source while a suite is running, and never report such a run red.

**2026-09-19 — deck work, two classifier holes, and the handoff caught up.** Working tree
clean, full pytest exit 0, `make postedit` green, `check_docs` resolves 114 rules. Branch
`claude/sync-commands-mmmsdb`; PRs #183/#184/#185 merged.

**Deck 16 is a different deck** — rebuilt as the roster's waterbend deck, tuned nine swaps
to the A metrics floor, then one land (Plains → Gleaming Bastion). Its `#: notes:` carries
the negative results so they are not re-derived. **`prune-analysis.md`'s overlap numbers
predate it.**

**Two classifier holes closed, both 0 tier floors moved:** mass bounce now scores as a
Sweeper, and **K-16** — `tribes` no longer reads a card's own NAME as a tribe (367 → 336
payoff rows, 0 newly admitted). K-16's lesson is about REUSE: `_upgrade_clauses` lowercases
and `_tribe_ref_re` is case-SENSITIVE, so the obvious routing would have emptied the payoff
list while looking like a fix.

**CLOSED from the entry below:** G-31 now documents `structural_overlay_hit`, not just the
saturation warning. **Also closed:** the live analysis-doc list in CLAUDE.md said THREE and
named the wrong set (`uw-equipment-analysis.md` was live and unlisted); corrected to FOUR,
and `56-tall-pile-analysis.md` deleted — finished since 2026-09-06.

**Open, numbers already taken (do not re-derive):** BS8-33 discards a whole clause, so a
lord that references a type AND creates a token of it in one sentence is under-counted;
the create-span fix admits 17 more at 12 real / 5 false. See `docs/gotchas.md` `[K-16]`.

**Still open from before:** G-22's RELATIONAL gap (card × card, the bigger half of the
median-rank finding) remains the obvious next batch — untouched by any of the above.

Earlier in the same cycle:

**KEY saturation fixed (2026-09-18).** Full pytest exit 0, `check_all` exit 0 with soft warnings identical to baseline, `check_suggest` OK, anchor 11c watched-it-fail against a regressed implementation, output deterministic across three hash seeds. Block: `.cycle/blocks/2026-09-key-saturation-earned-signature-broad-implement.md`. NET SCORE 1 − 0 = 1. The finding in `.cycle/NEXT-SESSION.md` is marked CLOSED with its result.

**THE REJECTED TIGHTENING STILL STANDS — do not confuse the two.** `tests/test_deck.py::test_the_signature_rescue_is_preserved` pins it and its docstring now spells out the difference: the rejected fix REMOVED the branch's effect (deck 30 21% → 1%, Innkeeper's Talent demoted); this one makes it CONDITIONAL and lets an unearned generic signature fall through to branches that can still return KEY (deck 30 27.7% → 27.7%, Innkeeper's Talent kept).

**Docs outstanding — `/sync-docs` next:** G-31 still describes the saturation WARNING as the remedy and should record that a generic signature now has to earn its KEY; the NEXT-SESSION closure is written but CLAUDE.md is not; any figure cited in a rule needs a `figure_drift` entry.

**The bigger half of G-22's median-424 is UNTOUCHED and is the obvious next batch:** the RELATIONAL gap. Card × card relations that no per-card category encodes — Seek the Heart ranked 645 for deck 41 because "tutors a legendary creature" plus "this deck's payoff IS a legendary creature" is a relation between two cards, not a property of either. `deck.py targets` is already the primitive for that shape; G-40 governs wiring it into a ranking, and this batch is a worked example of why (the first `screen` measurement was vacuous until the population was checked).

Earlier in the same cycle:

**F2 implemented and F4 declined (2026-09-18).** Full pytest exit 0, `check_all` exit 0 with soft warnings identical to baseline, Scenario 2 PASS, determinism byte-identical. Block: `.cycle/blocks/2026-09-nonland-sources-and-paylife-decline-broad-implement.md`. NET SCORE 1 − 0 = 1 — **F4 is deliberately NOT counted as a fix**; a measured decline is the defensive bucket, and counting a decision as a fix is the self-report inflation cycle 9's `/reflect` had to correct.

**DO NOT RE-PROPOSE THE PAY-LIFE ⚡ RULE.** The full measurement lives at `_COST_UPSIDE` in `scripts/deck.py`, in the shape G-42 uses. The one-line reason: the flag asserts "this cost FEEDS something", and paying life feeds nothing unless the deck holds a lose-life payoff — 1 of 112 decks does, and it is not deck 41. What deck 41 needed was the weaker claim "this cost is CHEAP here", which no model holds and which its own `#: notes:` now carries.

**Docs are DONE for both batches (`/sync-docs`, 2026-09-18).** New rule **G-86** (board-presence axis) with its `docs/gotchas.md` long form; **G-35** records the nonland disclosure and **G-41** the pay-life decline, both with long forms; **G-27** records board power as an audited family. All four bullets are under `WORD_CAP` (289 / 269 / 201 / 265). README gained the board-power and nonland-source paragraphs. **Three figures registered in `check_docs.figure_drift`** — the roster median board power, the unknown-power deck count and the nonland-source deck count — from ONE shared cached roster walk, routed through `board_power` and `uncounted_mana_sources` themselves rather than a second copy of either predicate. **Watched-it-fail**: corrupting all three in place made the sweep report all three with the correct live values (54 / 70 / 75), so the patterns are live rather than silently dead. `check_docs` reports 113 rules linked; test files 32 and gates 13 still match C-07/C-01.

**New follow-ons:** `_GRANTED_ABILITY_RE` does not phrase-match "Enchanted land has …", so one land-upgrading aura reads as a nonland source (a `lib` fix, which the land count would inherit). Deck 23's `#: notes:` workaround is now superseded by the tool and could be retired — a deck edit, out of scope. `_MANA_SOURCE_RE` remains correct for its one `early_mana` caller and measurably wrong for any second.

Earlier in the same cycle:

**F1 + F3 implemented (2026-09-18).** Full pytest suite exit 0, `check_all` exit 0 with soft warnings IDENTICAL to the pre-change baseline, Regression Scenarios 2 and 19 PASS, determinism byte-identical across three hash seeds. Block: `.cycle/blocks/2026-09-board-power-axis-and-figure-disclosure-broad-implement.md`. NET SCORE 2 − 1 = 1.

**FOUR documentation items are outstanding and they are the next step** — `/sync-docs`: a CLAUDE.md Common Gotchas rule for the board-power axis (every sibling report-only metric has one: G-25, G-60, G-85 — without it a future session neither knows the axis exists nor that report-only is deliberate); the `docs/gotchas.md` long form with the measurements; `check_docs.figure_drift` registration for whichever figures land in CLAUDE.md; and G-27 recording board power as an audited family plus the new disclosure line.

**Two findings from the same triage are NOT implemented and are the obvious next batch.** F2: `consistency` reads LAND text only (G-35) so it cannot price a rock or a dork, while `suggest --ramp` recommends them and prints "acceleration want: HIGH" — **40 of 112 decks run at least one invisible nonland source**, 6 run three or more, and TWO decks (41 and 23) have independently hand-written the workaround into their `#: notes:`, which by this project's own rule means the RULE is what is wrong. The fix is a disclosure line on `consistency`, NOT widening `deck_source_profile` — a rock is not a land drop and that count sits behind six surfaces. F4: `_COST_UPSIDE` has no pay-life rule, which is why three cards were graded down for costing life in a deck whose thesis is spending life for cards; **do the G-42-style precision measurement BEFORE writing any rule** — that flag was built, measured at ≤14% precision with 23 of 44 hits backwards, and declined.

**New follow-on found while reading prose for F3:** the `keepable` figure patterns require a `%` sign, so deck 41's "keepable 84.4 to 86.0" is registered-but-unreachable.

Earlier in the same cycle:

**BS14 + the doc sync are implemented and committed (2026-09-17).** 1813 tests pass, `check_all` exit 0, `check_docs` zero drift, `make postedit` exit 0. Block: `.cycle/blocks/2026-09-hybrid-surfaces-keepable-figure-and-doc-sync-broad-implement.md`. NET SCORE 2 − 0 = 2. **No documentation items are outstanding** — the three BS13 raised are done.

**The WORD_CAP caught its own author for the second cycle running**: writing the G-26 update pushed that rule to 347 words and the gate refused it, which is the mechanism working rather than a defect.

**Still open:** `deck.py mana`'s `△ Pip-intensive` lint is the last reader of the raw strict/hybrid split inside `cmd_mana`, so a binding hybrid does not raise it; G-43's 102/308-vs-63/213 population mismatch; `doubler_axis`'s single-axis return; `cmd_suggest_homes`' positional tuple indexing. **Human calls: deck 27 (new RE-GRADE CANDIDATE), 45 and 47 tier letters.**

Earlier in the same cycle:

**BS13-01/02 implemented and committed (2026-09-17).** 1813 tests pass, `check_all` exit 0 with the rationale sweep now CLEAN where five decks had been silently arguing from wrong numbers, `make postedit` exit 0. Block: `.cycle/blocks/2026-09-hybrid-binding-pips-and-copula-figures-broad-implement.md`. NET SCORE 2 − 0 = 2.

**Three doc updates are outstanding** (all named in that block): G-32 and G-36 plus the `cast_probability` docstring still state "hybrids excluded (strictly easier)", now true only while BOTH halves are live; and G-26 should record the copula residual as closed for the three axes while the word-spelled and PERCENTAGE residuals remain open. **`deck.py mana` and `build_dashboard.py` still treat a zero-source hybrid as unconstrained** — deliberately out of BS13's scope (neither is a probability surface), but they are now the only surfaces that disagree with the model. **Open human calls: deck 27 (new), 45 and 47 tier letters.**

Earlier in the same cycle:

**BS12-01/02 are implemented and committed (2026-09-17).** 1810 tests pass, `check_all` exit 0, `check_docs` reports ZERO drift across 21 registered figures. Block: `.cycle/blocks/2026-09-prose-budget-and-figure-registry-broad-implement.md`. NET SCORE 2 − 0 = 2.

**Two doc updates are STILL outstanding** and were deliberately left out of BS12 to respect its scope: G-33 should record the doubler active-voice branch and G-31 should name the `suggest-homes` KEY-saturation warning (both from the BS11 block). `/sync-docs` is the way in. **One follow-on needs a decision**: G-43's "102 of the pool's 308" could not be registered because 308 and 213 count two different populations in one sentence — it needs the original derivation before it can be gated.

Earlier in the same cycle:

**BS11-01/02/03 are implemented and committed (2026-09-17), on top of a match ingest and a roster-wide ownership reconcile.** 1809 tests pass, `check_all` exit 0 with the same single pre-existing soft warning. Block: `.cycle/blocks/2026-09-doubler-active-voice-and-fit-saturation-broad-implement.md`. NET SCORE 2 − 0 = 2. **Two CLAUDE.md doc updates are outstanding and named in that block** (G-33 should record the active-voice branch; G-31 should name the new saturation warning) — `/sync-docs` is the way in.

Earlier in the same cycle:

**Broad scan #10 is COMPLETE** — four batches, every follow-on, three implementation
blocks in `.cycle/blocks/10-*`. **1796 tests pass, `check_all` exit 0, `make postedit`
exit 0, Regression Scenario 2 walked 29/29. Batch 4 NET SCORE 1 − 0 = 1.**

**One decision is waiting for the user: deck 47's tier letter.** BS10-01 gave Trade the Helm
— the exact card that deck's own tier block had been arguing was uncounted — a removal role,
so interaction went 6 → 7 and the metrics floor B → A. The claimed letter is still B. The
rubric allows one band under when the prose argues it, and the block names three risks (the
deck is unbuilt with 10 craft targets, protection is thin, the curve climbed), but the tier
command prints the possibly-under-graded nudge and the letter is a human judgment.

**The lesson from this batch is that a measured gap is not a mandate.** Two findings arrived
looking identical — same measurement shape, same disjoint-templating signature. One was a
real hole; the other was a decision with its reasoning written four lines above the pattern,
and I had drafted the fix before reading it. A measurement counts the EFFECT and cannot see
the DECISION.

**And the audit that K-12 depends on hid a real stale figure.** After the change deck 47's
prose said interaction 6 against a live 7, and both the CLI audit and the pytest roster sweep
said CURRENT — because "rather than", a phrase I wrote into that block last cycle, sat 46
characters before the number and tripped the comparison-cue suppression, silencing all five
of its live-vector figures. Found by hand, fixed by rewording, and then watched-it-fail to
prove the sweep can see it now. The general defect is logged under Open follow-on items.

## Cycle 9 — closed 2026-09-09 (broad; the first `/reflect` this project ran)

Moved here from STATE.md's `Where I left off` on 2026-09-14 when cycle 10 opened,
per the split's rule that narrative lives in this file and nothing is dropped.

**Cycle 9 is reflected and closed** — `.cycle/blocks/09-a-reflect.md`, `metrics.csv` row
`2026-09-09,9,broad,reflect,2,3,1,…,13`. Six implement blocks graded action by action:
**3 production fixes (1 Critical), 1 new capability, 13 defensive, 1 new failure mode (Low),
net 2.**

**The number worth carrying is `defensive_count = 13`** — the first time this project has
ever measured that bucket, and it says 13 of 17 actions this cycle fixed nothing that was
firing. That is not a criticism of the cycle (two of the 13 paid off inside it), but it is
the shape the metric was adopted to expose, and cycles 2–8's backfilled rows cannot show it.

One self-report was CORRECTED here: block `09-followons-and-syncdocs` claimed 2 production
fixes; the honest count is 1. See the metrics `notes` field, which the verification pack
surfaces automatically.

**The cycle's central lesson has no gate** (logged as INV-11): a primitive must be
re-measured AT each new caller. It was learned by shipping a gate to `swap` that measured
0 of 805, then finding the same primitive 85% wrong the next day on a 40-row craft table.

Next: nothing is outstanding from cycle 9. Either start a fresh `/broad-scan` (which
increments to cycle 10), run the Seams & Invariants audit the counter now shows as 1 cycle
overdue, or do the DECK work in Pending — the only thing here a player would notice.

---

## Session — four craft-surface holes, found by USING the tools (2026-08-28, latest)

Gates green; full suite passes (+9 tests). Block:
`.cycle/blocks/2026-08-craft-surface-holes-broad-implement.md`.

Different provenance from the recent blocks: these were not found by a scan, they were
found by running `/tune-deck` on 6, 53 and 44a and noticing the tools disagreeing with
the cards. Three of four are one shape — **a correct primitive one caller does not
reach** (G-40).

**Shipped.** (1) `rotation_risk` read `<= year` while every sibling read `<= year + 1`,
with a docstring asserting they agree; `suggest --unowned` was its last caller, so the
craft recommender under-flagged by a full rotation (Valgavoth, ~2027, offered clean).
Pool flag rate 11% → 34%, which is just the true share. (4) Plain `suggest` excluded no
LANDS, and a land has no cost so the printed-cost castability gate passes an off-colour
one — a U/G Town reached Rakdos 44a. (2) `engines` read an opponent-graveyard engine as
payoff-less (decks 44/44a: "12 enablers, no payoff" against four real payoffs); fixed at
the caller, not in ENGINE_THEMES, whose value is hashed into the pool stamp. (3)
`unmet_gate_note` runs `targets` against a PROPOSED add — partial, and the residual is
recorded rather than papered over.

**The two corrections inside (2) are the interesting part**, both caught by measuring the
first version instead of shipping it: the crime REMINDER TEXT was matching ("cards in
their graveyards is a crime"), so every crime card read as yard-dependent; and "needs
their yard" ≠ "consumes their yard" — an opponent-MILL card wants their yard full while
being an ENABLER, so counting it as a payoff inverted its role.

Decided AGAINST: a teamwork gate family (n=1 in the whole pool); touching ENGINE_THEMES
(pool refetch cost); the tier-suppression cue widening (spurious-nag direction, measure
first).

**Where I left off:** all green; committed on `claude/peaceful-pascal-66lvxw`. Two
test-authoring traps worth remembering, both caught by mutation and written into the
block: an AST test that passed with its guard deleted, and a caller test on a deck that
scored identically under both predicates.

## Session — role-backlog triage: two pattern holes closed, the rest sorted (2026-08-28, latest)

Gates green; full suite passes (+5 fixtures). Block:
`.cycle/blocks/2026-08-role-backlog-triage-broad-implement.md`.

The per-turn block's two follow-ons. **Item 1 shipped:** the whenever catch-all's
counter quantity widened from the literal "a" to the same alternation the per-turn
pattern carries (X / two / that many …) — 34 pool cards, 25 decks' Payoff counts up,
axes/floors 0/0. **Item 2 became a family triage** of the 463-entry zero-role baseline,
grouped by effect shape (K-13) instead of read card by card. It surfaced ONE pattern
hole, which shipped: **ward joins Protection / trick** — the role counted hexproof/
indestructible but not their modern replacement while the G-25 axis always counted ward
(K-09's two-models shape); 259 pool cards, 131 otherwise zero-role, 58 decks' counts up,
axes/floors/axis-protection all unchanged. Everything else in the backlog sorted into
TAXONOMY questions (Equipment 38, selection 28, sac outlets 15, hand attack 15 — no
bucket exists; adding one re-scores the roster, a design decision) or CORRECT ZEROS
(one-shot ETB tokens 29, tap-downs 7 by the permanence line, blind mill 6 by G-62,
treasure one-shots 5). That pattern-vs-taxonomy line is now in the CLAUDE.md G-67
bullet as the triage rule. Baseline 463 → 445; tag baseline untouched at 138.

**Where I left off:** all green; work committed on `claude/peaceful-pascal-66lvxw`.
The residual backlog is mostly taxonomy by count — per-card triage is low-yield now.

## Session — per-turn engines: the G-67 family the A–E block pointed at (2026-08-27)

Gates green; full suite passes (+4 fixtures). Block:
`.cycle/blocks/2026-08-per-turn-engines-broad-implement.md`.

The A–E refutation said the real path for the zero-role structural cards was G-67
per-family classifier work with its own K-14 diff — this is that work. **Family A
shipped:** every `Payoff / engine` pattern was `whenever`-shaped (K-14's exact failure
one bucket over), so Ouroboroid's "at the beginning of combat on your turn, put X +1/+1
counters on each creature" scored ZERO roles. One pattern added, scoped to YOUR phases,
measured before shipping: +187 pool cards (14-card sample all genuine), 47 roster cards
(19 previously zero-role), 60 of 114 decks' Payoff counts up — and interaction /
card-advantage / tier floors moved 0 / 0 / 0; the only vector changes were 15 decks'
"unclassified" lists shrinking. 21 role_baseline entries pruned; tag baseline (138)
untouched. Fixtures from verbatim text incl. two negatives (Howling Mine symmetric,
Urabrask opponent-scoped).

**Family B (evasion grants, the Delney half) measured and DECLINED:** the 47 zero-role
unblockable/menace roster cards are mostly native-evasion bodies; reach already counts
them via _EVASION_TAGS, granted keywords feed fit since G-80, and Delney's own mis-rank
was fixed by the G-40 multiplier. A new role bucket is a taxonomy change that
double-counts reach — recorded under [G-67] next to the Equipment precedent.

Decided AGAINST: widening the whenever catch-all's counter quantities in the same
change (unmeasured; noted as follow-on). CLAUDE.md's G-67 bullet hit the 15-line cap
twice while updating — evidence moved to gotchas.md, as designed.

**Where I left off:** all green; work committed on `claude/peaceful-pascal-66lvxw`.

## Session — suggestions A–E: measure first, then decline or ship (2026-08-27, later)

Gates green; **1523 tests** (+4). Block:
`.cycle/blocks/2026-08-suggestions-a-e-broad-implement.md`.

The headline is a REFUTATION: the proposed cuts-model change ("let roles feed the fit
term") died on inspection — `cut_keep_score` already carries saturation-aware role
credit, and the measured reweighting fixed 0 of 7 named mis-ranks while churning 28 of
116 decks' top-3 sets, because the worst offenders score ZERO roles and a weight cannot
multiply zero. Now the THIRD entry in G-09's pre-registered-and-refuted list. The real
lever stays G-67 (per-family classifier work, measured), plus the shipped ✚ NEWCOMER
display.

Shipped: `feedback` gains the surfaced-rate aggregate (63/599 = 11%, trend not level)
and the most-tuned/least-played play queue (31 decks with ≥5 swaps and 0 recorded
matches — swap_outcomes' floor unreachable exactly where tuning investment is highest).
The SessionStart hook now skips the full pytest run when scripts/tests are unchanged
since the last green (sig in gitignored .cycle/.tests-green-sig; dirty tree always
reruns) — the DFC-regression tripwire stays armed, the ~3 min per resume on an unchanged
tree goes away.

DECIDED AGAINST, on the owner's direction: any wildcard-balance recording. Current
balances are out of scope for tuning entirely, factored in only when Robin raises them
— now codified in the Player Profile itself.

**Where I left off:** all green.

## Session — verdict surfaces + the tuning retrospective (2026-08-27)

Gates green; **1519 tests** (+18). Block:
`.cycle/blocks/2026-08-verdict-surfaces-broad-implement.md`.

Seven findings from the deck-68b/49 tuning arc. The theme that ties them: **evidence on a
verdict surface must be opt-OUT, never opt-in.** `screen`'s oracle text existed the whole
time behind a `--full` flag nothing passed (G-40 shape on a G-52 surface) — now default-on.
`card.py` gained a closing `━━ end` bar because the partial-text reads were coming from the
INSIDE (the grader's own `sed` pipe). `deck.py move` is the standalone G-77 relocation and
writes no ledger row; the four mechanical rows it should have prevented were pruned.
`cuts` flags ✚ NEWCOMER on recent ledger adds (display-only — the scoring scan is
untouched). A collection-freshness stamp makes G-10's premise visible: until
import_collection runs, every craft surface says owned counts are lower bounds.

Two findings closed as negative results, deliberately recorded: token engines are
taxonomy-consistent zero-roles (token creation is a tag, not a role — measured against
Lathliss/Sally Pride, who score for their triggers, not their tokens), and the five
standard-but-not-historic pool rows are real Historic bans, verified against Scryfall live.

**Where I left off:** all green. Open: the #3 model change (roles feeding cuts' fit term)
awaits a K-14 diff; the operator seed of the freshness stamp awaits a tracker export.

## Session — `--sync-names` dry run + the skill-sweep follow-ons (2026-08-26)

Gates green; **1500 tests** (+7). Block:
`.cycle/blocks/2026-08-sync-names-dry-run-broad-implement.md`.

**SK-1, the one tool bug the skill sweep turned up.** `parse_matches.py --sync-names`
wrote with no dry run: `main()` passed `apply=args.sync_names` on the paste path — the
only writer in the file ignoring `--apply` — and a hardcoded `apply=True` on the
sourceless path, so the invocation whose entire purpose is the rename could not be
previewed at all. It adopted ten `#: name:` headers earlier this cycle when two had been
shown to the user. Now `--sync-names` SELECTS and `--apply` WRITES, matching every other
writer here; the conjunction also stops a routine `session.log --apply` ingest renaming a
deck as a side effect of recording a match.

**The shape is why the tests live where they do.** The helper `sync_deck_names(text,
apply=…)` had taken the parameter since it was written and had tests on BOTH sides of it.
Nothing was wrong with the primitive — the CALLER never asked. That is G-40 one layer up,
so all five regression tests drive `main()`. Mutation-tested both ways: reverting the code
fails exactly the two dry-run tests; writing the conjunction as `or` fails the
routine-ingest test. Nothing in the class is vacuous.

**The deck-35 follow-on resolved as a TOOL fix, not a re-grade.** Its `#: tier:` already
argues the below-floor B in the rubric's own language — `More than the "≤1 weakness" an A
allows` — but `_BELOW_FLOOR_ARGUMENT` matched only the long form "at most one clear
weakness", so deck 35 and deck 17 carried a permanent "possibly UNDER-graded" nudge for
being honest. That is precisely the failure the pattern's own comment says it exists to
prevent, live on two decks. Widened after MEASURING (K-14): of 62 below-floor decks, 12
were flagged, the widen suppresses exactly 2, both true positives by hand, 10 still
flagged — plus a negative control that bare "weakness" does not suppress. **Deck 35's
LETTER was not touched** (never auto-write a tier letter).

**`check_docs` failed once mid-session and was right to.** The G-73 bullet hit 16 lines
against its 15-line cap because I had written the incident narrative into CLAUDE.md
instead of `docs/gotchas.md`. Evidence moved, rule trimmed. That cap is doing real work.

**Recorded because it was my mistake, not the tool's:** cleaning up after the Scenario 9
walk, `rm -f decks/16-water-spirit/*.bak` deleted a pre-existing backup from this
morning's rename run alongside my test one. Content recoverable from `4e94a2b^`
(verified); the other 14 `.bak` files are untouched. A glob delete in a directory I had
not inventoried first.

**Where I left off:** all green, 1500 tests. The two `check_docs` figure drifts (K-09
371→342, C-02 62→66) are still open and belong to `/sync-docs`, deliberately not
spot-fixed here.

## Session — the SKILL layer (2026-08-26)

Gates green; **1493 tests** (unchanged — Markdown only). Block:
`.cycle/blocks/2026-08-skill-layer-broad-implement.md`.

First sweep of `.claude/commands/` itself. The user asked whether 22 files / 2,400 lines
was too large for one pass; it is not, but only because the layers separate cleanly. The
**mechanical** layer — every `scripts/<x>.py`, all 34 `deck.py` subcommands, every
`--flag` against live `--help`, every `make` target, every `[G-nn]`/`[K-nn]`/`[C-nn]`
anchor — sweeps in seconds and came back **entirely clean**, `check_commands.py` included.
Every finding was in the **semantic** layer: the skill still names a real command and
prescribes the wrong procedure with it. That layer does not scale as a 2,400-line read;
what scales is "diff what the tooling gained recently, then check only the skill that owns
that step", which is a handful of files.

Three implemented (SK-2/3/4), all the same shape — **the tooling moved and the skill that
prescribes it did not come along**:

- **SK-2:** `/draft-deck` still told you to hand-fix a failed `resolve --check` by pasting
  the printing. That is the edit G-65 forbids and G-77 was written about, and it is how
  decks 76/77 shipped eleven wrong collector numbers. `resolve --fix … --apply` landed
  this cycle as literally that remedy and **no skill referenced it**.
- **SK-3:** `/ingest` and `/refresh` rewrite `card-library.csv` and every derived file and
  had **no commit step at all** — `/ingest` ended at its report. `/add-deck` had its own
  one-line instruction and so inherited none of the tail's four rules. CLAUDE.md said
  "All end with the shared verify+commit tail … edit that one file to change the commit
  discipline for all" while it covered **5 of 12**, and named `/add-cards`, which writes
  nothing. That last part is what made the gap invisible: the sentence read as coverage.
- **SK-4:** `/roster-review`'s craft-plan step ran `wildcards` without `--dedup`, so a card
  three decks are short of printed three times with nothing saying it is ONE craft — the
  exact fungibility misread CLAUDE.md calls a recurring failure. Also carried "across 63
  decks" against 116; replaced with "the whole roster" rather than bumped, since a bare
  present-tense figure in prose is what G-04/G-26 gate for in deck files and nothing gates
  in skills.

**Decided against / deferred:** SK-1 is a real *tool* bug and was left for the user —
`parse_matches.py --sync-names` writes with no dry run (`:1654` hardcodes `apply=True`
while the function's `apply=` defaults to False and nothing reaches it). It adopted 10
renames unannounced earlier in this session. Fixing it changes the meaning of a flag the
user already uses, so it is their call, not a silent correction.

Two absences were checked and judged NOT gaps, recorded so they are not re-raised:
`/roster-review` running no per-deck `tier` (the mismatch sweep is soft in `check_all`,
and `audit --by-tier` covers the sort), and no skill naming the G-75/G-79 sweeps (they run
inside `check_all`, which the skills do invoke).

**Where I left off:** all green. The skill layer now has one documented gate on it —
`docs/verify-commit-tail.md`'s header is the list, and it requires a new writing skill to
be added there AND to cite the file from itself in the same change. Nothing enforces that
mechanically; `check_commands.py` proves a command is REACHED, not that the skill reaching
it is right.

## Session — match-ingest watermark (2026-08-25)

Gates green; **1493 tests** (+9). Block:
`.cycle/blocks/2026-08-match-ingest-watermark-broad-implement.md`.

**A transport bug, not a data bug — and naming that correctly is what picked the fix.**
The user noticed `mtga-matches` re-emitting matches going back to 08/07 in a 280-line
clipboard block, most of it long since ingested. Nothing was WRONG: dedup is on Arena's
`matchId` (G-57), so re-pasting is idempotent and always was. The cost is that the lines
get carried into a session, read, and discarded — burying the handful that are new.

**The obvious fix was rejected: the extractor must NOT consume Player.log / arena.log.**
That archive is what makes re-ingest possible and what `--annotate` joins against by
matchId *after* the fact, so consuming it would permanently lose any match whose `--apply`
failed or was never run. The waste is in the pipe, so the fix is in the pipe.

Added `--since`, `--since-last`, `--watermark` to `parse_matches.py`, plus an optional
date argument to the `mtga-matches` shell function.

**Three design rules, each earned by what breaks otherwise:**
- **The watermark comes from `matches.csv`, never a sidecar stamp.** The CSV already holds
  Date and Match ID; a second file recording the same fact is a second thing that can
  drift.
- **Hand rows cannot advance it.** A `--add` row (a phone game the desktop log never saw)
  has no matchId and a user-supplied date; letting one set the mark would silently filter
  LOG matches that were never ingested out of every future paste.
- **The boundary day is inclusive.** A day routinely holds both ingested and un-ingested
  matches — this session's paste did — so `> cutoff` would drop a real match whose
  neighbours happened to be recorded first.

**Order is preserved and never sorted**, because `resolve_matches` pairs each result with
the most recent `Match to` header — the only place the local seat appears.

**Two implementations, verified not to disagree.** The Arena machine has no repo checkout,
so the clipboard filter has to live in awk while the repo filter lives in Python. Both were
run on the same real 24-line paste and produced byte-identical output (16 kept, 8 dropped).
The skill says to change them together. POSIX awk only — macOS ships BWK awk, so no
gawk three-arg `match()`.

Also ingested this session: **4 new matches** (66 total, pooled 33-33) from a real drop,
seat reads hand-verified including the one match where our seat is teamId 2. Three decks
gained `#: arena:` headers; deck 69a is the G-73 case (Arena "Bear-Wolf: Ursa Major" vs
repo "Warg and Woodland — Beorn" — the names disagree and that is expected).

### Where I left off

Committed and pushed. **Operator action outstanding, non-blocking:** the `mtga-matches`
function in `~/.zshrc` on the Arena machine needs the new version from
`.claude/commands/log-matches.md` — until then `--since-last` works repo-side but the
clipboard stays full-size, which is the half that is actually felt. Two Arena deck renames
offered and unadopted (43, 74a). **Deck 31's two swaps are still unapplied** pending the
user's cut choice between Sporogenic Infection and Topiary Lecturer.

## Session — the granted-keyword tag gap (2026-08-25)

Gates green: all invariants, one expected soft warning; **1484 tests** (+7). K-14 roster
diff: **0 decks moved, 0 tier floors moved, 0 role counts moved.** Block:
`.cycle/blocks/2026-08-tagger-granted-keywords-broad-implement.md`.

**Found by the user, mid-conversation, and no gate could have found it.** Asked whether
to cut Venom Connoisseur from deck 31, the user said it should not even be a suggested
cut. It grants deathtouch to the whole board in a Fynn deathtouch-poison deck — and it
tagged `Human; Druid; alliance; aggro; value` with NO deathtouch, scoring `cuts` fit 17.
Maximum Overdrive ("gains deathtouch and indestructible") tagged `counters` alone, fit 4.
**The two lowest-fit cards in that deck were two of its engine pieces**, and both had been
put to the user as cuts.

**The cause: the tagger reads what a card HAS, never what it GIVES.** The only route to a
keyword tag was `KEYWORD_THEMES` reading Scryfall's `keywords` field. Measured across the
pool: **2,269 cards grant one of twelve evergreen keywords and carried no tag for it.** For
`indestructible` (223 of 229) and `hexproof` (155 of 156) the granted case is the COMMON
one — the tag was tracking the exception. This is **K-04 one layer over**: that rule says
never gate a predicate on a derived tag because it inherits the tagger's holes, and
`cuts`' fit score is exactly such a predicate.

Fixed with a grant pass in `tags_for` that adds the keyword AND its implied themes through
the SAME `KEYWORD_THEMES` table, so the two paths cannot drift. Scoped three ways, each
earned: reminder text stripped (it quotes the keyword it explains), opponent-facing grants
rejected ("creatures your opponents control gain haste" is a drawback), negations rejected.

**Scope triaged PER KEYWORD (K-01), not in bulk.** Theme frequencies after: evasion
15.4%→19.2%, combat 6.8%→9.9%, aggro 3.8%→6.4%, everything else under 6% — nothing near
G-28's saturation band, so all twelve are in. Re-measure before adding a thirteenth.

**`check_patterns` earned its keep:** it caught all 14 new patterns unregistered on the
first run. The 12 grant regexes live nested in a dict, invisible to the completeness scan
— the same shape that let `_TARGET_GATES` ship a gate matching nothing. Registered per
keyword, because the scan appends on first match, so a dead entry looks exactly like a
keyword nobody grants.

**Verification worth not re-deriving.** The K-14 diff is 0/0/0 and the REASON matters:
tags feed `cuts`/`suggest`/`similar`/centrality, while `tier_band` grades on `role_tally`,
which reads TEXT. A tag change cannot move a tier floor by construction. And per K-10 the
pool was verified rather than trusted — stamp hash `e331f936` → `617ae317`, per-keyword
counts matching the pre-change prediction card for card.

Deck 31's ranking corrected: **Venom Connoisseur fit 17 → 68, Maximum Overdrive 4 → 57.**
The tool now agrees with the from-text grading done before the fix.

### The one consequence that needed judgment

Adding tags raises the dominant theme's copy count and with it the 25% centrality floor,
which can push OTHER themes below it. Four decks quoted a central-theme figure the live
vector no longer supported. Three were arithmetic (17: 22→23, 20a: 11→13, 23: 23→24).
**Deck 35 was not: 20 → 13, and its prose argues the B grade FROM that number** ("a
scattered plan (20 central themes, no redundant threat)"). The figure was corrected and
the weakened argument recorded in place rather than silently swapped. **The letter was not
touched — deck 35 may want a re-grade, and that is a human call.**

### Where I left off

Working tree carries the change plus the regenerated data; nothing committed yet at the
time of writing. **Deck 31's two swaps are still unapplied** — −Derelict Attic
+Bloodthirsty Conqueror is confirmed by the user, and Ahriman is agreed as a good add but
its slot is undecided (the from-text grading offers Sporogenic Infection, whose "destroy
when damaged" is redundant with the deck's own 14 deathtouchers, or Topiary Lecturer,
which costs an Elf). A match-log drop is queued for `/log-matches`, plus a user question
about `mtga-matches` re-emitting already-ingested matches.

## Session — broad scan #7, top 5 (2026-08-24)

Gates green: all invariants hold, **one soft warning** (the four ACCEPTED dead tutors —
unchanged, not a regression); **1477 tests, 0 skipped** (+15 instances). Regression
Scenario 2 walked by hand, 30 invocations, 0 tracebacks. Block:
`.cycle/blocks/2026-08-broad-scan7-top5-broad-implement.md`.

**The one that was live for users: three CSS custom properties no theme defines.** The
"Log a match" panel read `--acc` / `--dim` / `--fg` against the design system's
`--accent` / `--ink2` / `--ink`. Both themes define all 27 real tokens, so this was never
a light/dark gap — the three names existed in neither. Nothing errored, because an
undefined custom property is invalid at computed-value time rather than a parse error, and
each failed differently: `.segbtn.on` fed `--acc` to `color-mix()`, which made the whole
`background` an invalid VALUE, so the SELECTED W/L/D button shipped with no fill; four
`outline:2px solid` rules fell back to `currentColor` and, being MORE SPECIFIC than the
page's global `:focus-visible`, overrode a working rule with a broken one. It reached the
deployed page — pages.yml checks byte size and the `#data` island, neither of which a token
gap touches, and `tests/test_templates.py` pinned `templates/` (which has zero undefined
tokens) and could not see the generated page at all.

**The gate that catches it is worth distinguishing from the one G-72 refused.** G-72
measured a static a11y gate as unbuildable — three designs, every flag false — and that
verdict is about BEHAVIOUR ("is this node really a control"), which a file cannot answer.
"Does this page define the variable it reads" is REFERENTIAL and has no legitimate negative
form, so it cannot false-positive. Do not read G-72 as closing this one too. Caveat found
while writing it: the scan reads raw source, so PROSE quoting `var(--undefined)` trips it —
the incident comment therefore names tokens bare, and says why.

**A handoff that IS read and is wrong is worse than one that is not read.**
`.cycle/NEXT-SESSION.md` §0-current still carried "UNRESOLVED AND RECORDED NOWHERE ELSE:
the TRK printing question" with a manual next action ("paste one affected deck into
Arena"), a week after commit `e269b5e` closed it in the same cycle. Measured: 0 `(TRK)`
lines under decks/ (was 109 across 47 files), 0 TRK library rows, 0 future-dated pool rows.
CLAUDE.md orders a fresh session to read that file FIRST and declares it authoritative, so
a stale open item there spends the next session's first hour on finished work *with the
handoff's authority behind it*. Fixed the section and added **step 4 to
`docs/verify-commit-tail.md`** — close what you closed in §0-current, in the same commit —
because that tail is what every writing skill already runs and nothing gates a doc CLAIM
(`check_docs` proves anchors resolve, not that a statement is true).

**G-69 was still the counter-example to its own rule.** `make postedit` ran
`--update-baseline` FIRST. `check_roles.check()` is "zero-role cards NOT in the baseline",
so rewriting the baseline first made it return 0 by construction: 490 zero-role, 490
baselined, sweep silent. The BS4-02 fix (name every card, refuse a jump over MAXNEW) closed
the bulk case and left the ordinary one open. Reordered to dashboard → check_all →
acknowledge. **The old order's rationale was real and is preserved in the comment** —
consuming the warning is what the step is for — what changed is that the gate now runs
before the rewrite. Side benefit: a failing check_all aborts before the baseline is touched.

Also: `_relocate_card_line` and `_do_swap`'s advisory lookup routed through `_ms_key`
(G-63). `_swap_edit_lines` has matched that way since BS2-21 precisely because 59 roster
lines carry a full `Front // Back` name; its two siblings in the same code path did not, so
a front-face `add` whose line is stored full raised "appears on 0 card line(s)" and —
because relocation runs inside the write `try` — **aborted the whole swap**. Reproduced
against deck 53. 0 `_ms_key` clashes across 116 decks, so the stricter refusal costs
nothing.

### The decision that was NOT taken, and the numbers for taking it

S1-04 said 26% of the roster's distinct nonland cards (491 of 1873) score no functional
role, and `role_tally`'s bare integers feed `tier_band`. **Only the report-only half was
taken** — `check_roles` now prints the LEVEL beside the delta, kept out of `tier_band` on
the same rule as the protection axis (G-25) and the X-cost advisory (G-60). The taxonomy
half is a human call and CLAUDE.md says so; here is the K-14 diff it needs:

- The 491 are **not one bucket**. 400 are a long tail (291 creature / 109 noncreature).
  Named blocks: Equipment 31, hand-attack 31, Aura 9, tap-down 8, ability-strip 6,
  extra-combat 5, vanilla 1.
- **Neutralization is already closed** — decks that would gain interaction from a
  "doesn't untap / loses all abilities" bucket: **zero**. §0-latest's open item ("six decks
  under-count interaction: 15 by 2; 16, 27, 32, 38a, 38 by 1") looks stale; confirm and
  close it. Same shape as the TRK item, one file over.
- **Hand-attack is the risky one**: bucketed as interaction it re-scores 27 decks and moves
  **3 tier floors** — 22 (4→5, B→A), 22-brawl (4→5, B→A), 73 (5→6, B→A). That is a
  re-grade, not a pattern fix.
- **Equipment maps to neither graded axis**, so it moves no floor — the lowest-risk bucket
  if one is wanted.

### Where I left off

All five findings done; working tree has 10 modified files, nothing staged or committed —
the user has not asked for a commit. No CSV and no deck file was written (the role baseline
was rewritten once as a verified byte-identical no-op). Two operator actions outstanding,
neither blocking: walk the new Regression Scenario 10 (the S2-01 palette has never been
rendered by a person with the tokens correct), and decide the S1-04 taxonomy question.
Doc drift the block enumerates — CLAUDE.md G-69 and README ~1305 still describe the old
postedit order, and the two new scenarios plus the token gate are unregistered — is
`/sync-docs` work, deliberately not done here.

## Session — broad scan #6, Batch 4 + follow-ons + ROADMAP (2026-08-19)

Gates green: all invariants, ZERO soft warnings; 1362 tests (+13). Block:
`.cycle/blocks/2026-08-broad-scan6-batch4-broad-implement.md`.

Seven small fixes and a roadmap regeneration. The one with real content is the `+N/-M`
LETHAL-SHRINK hole, found while measuring the previous batch: `target creature gets -N/-N`
was covered and `gets +N/-N` was not. **The permanence rule from the neutralization batch
does not transfer, which is why it is a separate pattern** — a `-4/-4 until end of turn`
still KILLS, and a dead creature does not come back at cleanup, so the temporary version
does permanent work. Auger Spree is removal in a way Merfolk Trickster is not, despite both
saying "until end of turn". Graded on LETHALITY, scoped to the targeted spell (23 of the 29
`+N/-M` cards are firebreathing self-pumps). K-14: 0 decks, 0 floors.

The rest are shape fixes rather than live bugs, taken because these are shapes the repo has
been burned by repeatedly: a memo that never invalidated (BS6-08 — and its silent case is
the bad one, an empty model pinned for the process lifetime), a falsy-zero inside the one
function that can raise a tier band (BS6-12), truthiness standing in for membership so an
owned-0 card read "NOT IN LIBRARY" (BS6-07), two in-pass `setdefault` aliases routed
through the shared helper and registered (BS6-09), the last hand-rolled copy of the alias
loop (wishlist), and `card.py:_find` deleted.

**Worth recording because it nearly landed:** my first BS6-07 fix inlined the front-face
split, which re-implements `lib.owned_qty` and is exactly the A3/A4/F6 bypass `check_dfc`
statically bans. Caught before commit. The correct shape keeps the COUNT coming from the
shared helper and computes only the membership flag locally.

**ROADMAP.md regenerated** — it was measured against 2,186 printings / 103 decks / 1,253
tests / 9 matches against a live 2,368 / 111 / 1,362 / 15. Two honest non-outcomes recorded:
`import_collection.py` has been top of the handoff for FOUR cycles, and the launchd archive
still carries the only real deadline. Tier 3.4 is marked advanced **by a route the file did
not predict** — it budgeted L/1–2mo for a structural classifier fix, and what actually
worked was reading corpora and adding a disagreement gate. The strategic bet is unchanged
but sharpened: matches went 9 → 15 while PROVISIONAL decks went 41 → 51, so play volume is
LOSING GROUND, which is why coarser outcome aggregation now sits beside the bet rather than
behind it.

**Where I left off:** one bullet of doc drift — G-67 names `+N/-N` as the open residual and
it is now closed (the AURA form and the 143-entry worklist are what remain). Everything
else is carried in the regenerated ROADMAP. Tier 1.1 (one `import_collection.py` run) is
still the highest-value item and still blocked on an export only you can produce.

## Session — broad scan #6, Batch 1 + the neutralization bucket (2026-08-19)

Gates green: all invariants hold with **ZERO soft warnings**; full pytest suite green
(+22 tests). Block: `.cycle/blocks/2026-08-broad-scan6-batch1-broad-implement.md`.

**The taxonomy question is answered, and the answer was already in the code.** Magic
answers a creature three ways — kill it, exile it, turn it off — and `_ROLE_PATTERNS` read
only the first two, while Pacifism's `can't attack or block` had been sitting in the
Removal bucket the whole time. So the repo had already decided a neutralizing effect IS
spot removal; only half the templatings were ever written. Four patterns close it: tap-down
(37 cards), ability-strip as an Aura (19), targeted (6), and one anaphor case that exists
purely to stop two cards with the same effect landing on opposite sides of the line.
**The line is PERMANENCE** — `NEXT untap step` and `until end of turn` are tempo, not
answers, and stay out. K-14: **6 decks moved interaction, 0 tier floors, 0 letters to
re-grade**, exactly the six predicted. Deck 38 moved off the B floor it sat exactly on.

**The real payoff is upstream.** Blue's removal is mostly neutralization, so it was
invisible to the recommender: `suggest 47 --interaction` now surfaces Sleep Magic, Charmed
Sleep and Witness Protection — and the last one is already OWNED.

**I did not build the gate I proposed in the scan, and measuring is why.** Stage 3 said
"baseline the role classifier against the POOL"; `check_roles` explicitly refuses that and
is right — 5,368 pool cards score no role, 33% of the pool, unreadable. The DISAGREEMENT
set is 143. So the sweep asks the narrow question instead: where does `tag_synergies` call
a card `removal` from its TEXT while `classify_roles` scores no interaction role? Scoped by
CONSTRUCTION — it reads the tagger's own `MECHANIC_RULES` rather than a copy, and the
deathtouch keyword path is excluded because it lives in a different table, which is 250 of
the 388 raw hits that an allowlist would otherwise have had to enumerate.

**Widening `check_dfc` found a live bug within minutes, which is the argument for it.**
The builder scan was pool-scoped while every ownership index reads card-library.csv — the
reason a gate built for BS6-01's bug class missed four instances of it. Widened, it flagged
`verify_ingest.library_index` as the 4th, still unaliased: a paste naming a Room card by its
front face verified as ABSENT, from the tool whose only job is confirming an ingest landed.
Two second-order fixes were needed to make the widening honest — a tuple-key discriminator
(3 of the first 8 hits were printing indexes, and a scan with that false-positive rate stops
being read) and a LIBRARY probe, because the pool probe made every new registration pass
**vacuously**.

Also: the committed dashboard has a freshness contract now (BS6-04). It watches DATA and
not code, deliberately — hashing deck.py wholesale is what made the pool read stale every
cycle in BS4-37, and a signal that cries wolf is one you wave through. It compares CONTENT
HASHES stored in the page's own data island, **not mtime**: the first version compared
mtimes against the `generated` stamp and so read every fresh clone as permanently stale,
failing CI on its own PR. F-04's "content, not mtime" is not a rule about backups — it is
a rule about mtime, and it was re-broken one directory over from where it is written down.

**Found and deliberately NOT fixed:** Nameless Inversion scores zero roles — a
toughness-reducing PUMP (`+N/-N`) is removal and the covered shape needs a leading minus.
Different family, out of scope, and it is sitting in the new disagreement baseline rather
than being lost.

**Where I left off:** docs need a `/sync-docs` pass — G-67's live residual now describes
work that is done, K-09 and G-63 have both moved, and the two new soft sweeps plus
`tag_role_baseline.txt` are not in the Cycle Workflow Config inventory. Batch 2.2 (one
`import_collection.py` run against a tracker export) is still the highest-value item and
is still blocked on you.

## Session — broad scan #6, top 5 (2026-08-19) — IMPLEMENTED

Sixth broad scan; the top 5 findings by production impact were implemented in one pass.
Gates green: all invariants hold with **ZERO soft warnings** (the deck-73 unverified-printing
warning is cleared), 1333 pytest passed / 1 skipped (+9 new). Block:
`.cycle/blocks/2026-08-broad-scan6-top5-broad-implement.md`.

**The headline finding was a classifier hole, not a code bug.** Four removal templatings scored
ZERO interaction — the axis `tier_band` grades: the removal AURA (`enchanted creature gets
-N/-N`, 20 cards incl. Dead Weight), and three coordinated-qualifier shapes the two-adjective
run could not reach ("attacking or blocking", "green or white", "non-A, non-B, non-C", 11 cards).
Both were found by reading the zero-role backlog corpus-wide rather than waiting for a card to
surface one. The Aura half is also a live **K-09** violation and that is how it was caught:
`tag_synergies` tags Dead Weight `removal` while `classify_roles` returned nothing, so the two
models disagreed about the same text. The K-14 roster diff moved **0 decks and 0 tier floors** —
no deck runs one of the 29 — so the whole value is in the recommender's candidate set:
`suggest 38 --interaction` says "SHORT (3 < 5)" and now offers a 1-mana common instead of only
mythics.

**BS6-01 is the more instructive one.** `lib.owned_qty` resolves full → front, and nothing
resolved front → full — while EIGHT library rows are stored under the full `A // B` name. So
`deck.owned` answered "NOT IN LIBRARY" for an owned card, the exact string G-10 sends you to
`reconcile_crafts.py` about. **Both gates were structurally blind**: `check_agreement`'s
ownership pair compared two implementations that agreed on the same wrong 0, and `check_dfc`'s
completeness scan only walks card-pool.csv builders while every ownership index reads
card-library.csv. Fixed in all four library-side builders via `lib.alias_front`. CLAUDE.md had
asserted the front-only convention as fact; README had it right. **When two writers
(`reconcile_crafts`, `import_collection`) each work around a documented rule locally, the rule
is what is wrong** — that is the transferable lesson, and the reason the doc fix shipped with
the code fix.

Also landed: the dashboard's mana tokens got light-mode values (BS5-10 one file over — the
gallery fixed the identical pastel-on-white bug and wrote the rule down; the sibling was never
brought along); `attachHover` now takes an explicit focus host, because `focus` does not fire on
a bare span and the S-7 keyboard-preview fix had therefore reached only ONE of its three call
sites — and Scenario 7 walks exactly that one, so the check passed over an inert feature; and
deck 73's six hand-written collector numbers were replaced with resolved ones (its own variant
73a already had them right, which is what confirmed the G-65 diagnosis).

**Deliberately NOT taken:** the taxonomy half of the classifier hole — 128 pool cards that
neutralize rather than destroy (83 tap-down, 45 "loses all abilities"). Six decks under-count
interaction today because of it (15 by 2; 16/27/32/38a/38 by 1); none crosses a band right now,
but deck 38 sits at interaction 3, exactly the B floor. Adding a bucket re-scores every deck
running the type, so it stays a deliberate decision, alongside the Equipment question already on
the handoff.

## Session — broad scan #4, Batch E (2026-08-12) — SCAN CLOSED

Fourth and final implementation pass. Gates green: all invariants hold, ZERO soft warnings,
docs/commands/agreement gates OK. Block:
`.cycle/blocks/2026-08-broad-scan4-batchE-broad-implement.md`.

**Batch E was mostly not mine to do, and saying so is the outcome.** E1 (match volume) is
owner-paced, E3 (Sheets) needs credentials, E4 is taste, E5 is a design constraint —
CLAUDE.md says a `#: tier:` letter is NEVER auto-written. One item was real engineering.

**E2 built the outcome join.** `swap_outcomes` + an Outcomes section in `deck.py feedback`
connect `recommendations.csv` (what the models said, what the human decided) to
`matches.csv` (what happened). Split per DECK at its first recorded swap — deliberately
coarse, because a per-swap before/after with overlapping windows is a story, not a
measurement. **It refuses to read**: 365 swaps, 9 matches, 8 attributed, 3 decks with both,
largest post-swap sample n=4 against a threshold of 20. That refusal IS the current answer;
the reason to build now is that the analysis is in place when volume arrives. Made
report-only structurally — the existing seven-function scan now bans `swap_outcomes`,
`MATCHES_CSV` and `load_match_counts` too, because an outcome is the most tempting thing
here to feed back into a ranking and would both break `check_suggest`'s bounded property
and make the models chase an 8-match sample.

**E4's estimate was wrong in the useful direction.** All three planned Brawl conversions
(4, 46, 11) are at **distance 0** on `deck.py brawl` — already singleton and on-identity —
so each is a header plus a commander card, not a ~20-card rebuild. **Not built**, because
what remains is exactly the taste: the tool picks Aerith for 46 where §4b records the user
wanting Delney, the user has already flagged Bullseye's BR identity against mono-B 11, and
each needs one cut to make room. Re-estimate as S each once the commanders are chosen.

**E5, checked rather than assumed:** deck 19 is genuinely flagged (claimed B, floor A,
"possibly UNDER-graded"). Deck 21a is **not** — `tier` reports "deliberately conservative
— B sits below the A floor and the rationale argues why", so the K-14 card-advantage move
NEXT-SESSION cites as the reason to re-grade has already been absorbed by the written
rationale. Only one of the two is owed a decision.

**Where I left off:** the broad-scan-4 cycle is CLOSED — all 13 findings are implemented,
retracted or recorded as not-implementable, across four blocks. What remains is entirely
owner work: play games (E1, now the top item and unblocked by A1), run
`import_collection.py` (A2), the two visual checks (A3), Sheets credentials (E3), three
commander decisions (E4), deck 19's letter (E5) — plus one expected pool rebuild on the
next `make refresh`. A `/sync-docs` pass follows this entry.

## Session — broad scan #4, Batch C & D (2026-08-12)

Third implementation pass. Gates green: `check_all` all invariants hold with **ZERO soft
warnings**, **1278 tests**, docs and commands gates OK. Block:
`.cycle/blocks/2026-08-broad-scan4-batchCD-broad-implement.md`. **A1 is DONE** (the user
installed the launchd archive); A2 and A3 remain.

**The project now checks that it gives the same answer twice.** `tests/test_determinism.py`
runs seven read-only commands under two `PYTHONHASHSEED` values and asserts byte-identical
output. Fourteen gates verify each model is correct and one verifies two models agree; none
could see BS5-01, because they all evaluate the code once inside one interpreter where set
order is fixed. It lives in pytest rather than check_all for the reason G-55 gives about
the argparse tree — it needs separate interpreters, which an in-process gate cannot arrange
— and costs 7.3s. Watched failing against the real pre-fix `deck.py` (checked out at
d017353, then restored byte-exact).

**C2 was NOT built, and the measurement is the point.** An a11y scan over the generated
pages was prototyped three ways: a click-binding scan (14 flags, all false), a refined one
with declaration lookup (13, all false — four different `tb`/`x`/`p`/`s` in different JS
scopes, unresolvable by regex over a Python string holding JS), and markup-level rules
(flags the two sites that ARE fixed, because they are a11y'd at RUNTIME, plus a comment and
two iteration selectors). The blocker is structural and needs a JS parser, which breaks the
zero-dependency constraint. **Do not re-attempt from scratch** — the only design that
survived scrutiny is a baselined delta-scan, which inherits G-69's acknowledge-before-warn
muting risk. The real coverage is Regression Scenario 7's keyboard walk, which is now the
only coverage for that class and is correspondingly more valuable.

**D2 is the one with an operator consequence.** The pool's tag fingerprint hashed all of
deck.py, so it read stale after essentially every cycle — it was stale on 2026-08-12 purely
because unrelated `similar` and buildability edits had landed, forcing a ~4-min refetch of
15.9k cards for a reason that was almost never real. It now hashes the VALUE the tagger
consumes (`ENGINE_THEMES`, canonicalised with `sort_keys` so the change-detector cannot
itself become order-dependent). **Expect ONE full pool rebuild on the next `make refresh`**
— the algorithm changed, so every existing stamp mismatches. That is designed behaviour,
not the bug returning.

**Also closed:** G-02's residual 2 — `card.py` showed Mirror Room at MV 10 where every
analysis surface said 3; it says 3 now, with a line naming which half. `check_colors`'
exemption was a substring test a COMMENT satisfied (the very shape that file exists to
catch); it is an AST comparison now. `parse_matches --report` composes with a source on all
three success paths — the first attempt fixed only the last return and still dropped it on
the summaries-only path, caught by running all three rather than the obvious one.
`docs/tooling-improvement-plan.md` is deleted; a "do not follow" header was not enough,
because the file still read like a plan to anything that grepped it.

**Where I left off:** Batch E (strategic) and A2/A3 are all that remain from the scan. Four
doc updates are queued in the block for `/sync-docs` — G-54's enforcement pointer, G-72's
C2 measurement, G-18/K-10's fingerprint description, and striking G-02's residual 2.

## Session — broad scan #4, Batch A & B (2026-08-12)

Second implementation pass of the broad-scan-4 cycle, after `/sync-docs`. Gates green:
`check_all` all invariants hold with **ZERO soft warnings**, **1270 tests**, and
`check_agreement` now reports **7 questions** instead of 6. Block:
`.cycle/blocks/2026-08-broad-scan4-batchAB-broad-implement.md`.

**Batch A was not implementable and that is the honest outcome.** A1 (install the launchd
rolling archive), A2 (run `import_collection.py` against a real tracker export) and A3 (the
two visual checks) are all human-only — they need `launchctl` on the Mac running Arena, an
export file only the owner has, and a person at a browser. Instead of skipping A1, its
install block was VERIFIED end to end here: the Stage 0 snapshot script ran against a
synthetic `Player.log` tree and behaved correctly across the case that matters (a relaunch
that wipes `Player.log` leaves the archive intact and appends the new match), the plist
parses, and the resulting archive feeds `parse_matches.py` cleanly. **The block is correct
as written — it just needs running.** A1 remains the most time-sensitive item in the repo:
every Arena launch destroys an unextracted session.

**BS5-04 closed the gap G-70 claimed was already closed.** Buildability had three MORE
re-derivations past the two BS4-13 consolidated (`cmd_list`, `deck_quality_vector`,
`build_dashboard.collect`), and two of them keyed the per-name aggregation on the raw
DISPLAY name where `deck_requirements` keys lowercase — so they agreed only because no
roster deck spells one card two ways. All three route through the helper now, and the
question finally has an agreement pair. A visible side-effect: `deck.py list` used to fold
missing and short into one "N short" label, so deck 44 read "12 short" where `check` said
"12 not in library"; it reads "12 missing" now.

**BS5-12 WAS A FALSE FINDING and the way it was wrong is the useful part.**
`collection.html` already joins its row key with `'\x01'`, a control character that cannot
appear in a CSV cell. I read it as `join('')` because the Read tool renders a raw 0x01 byte
invisibly — and then "confirmed" it with a Python collision check that reproduced my
MISREADING rather than the code. The measurement looked like verification and was a second
copy of the assumption. Worse, the fix I proposed (join on a space) would have introduced
the exact ambiguity I claimed to be removing, since a space CAN appear in a card name.
**Read the bytes when a finding is about a delimiter.**

**Also worth keeping:** the rebuilt `dashboard.html` differs from the committed one by 300
bytes, and I checked why rather than assuming — it is `delta_windows` only, because the
7-day git base slid overnight. Every buildability field is identical across all 101 decks,
which is what makes the refactor provably behaviour-preserving.

**Where I left off:** Batches A (owner), C (determinism gate, a11y scan, BS5-07), D (BS5-06,
BS5-08, BS5-09, retire the historical plan doc) and E (strategic) are untouched and remain
prioritised as listed. Two doc updates are queued in the block for the next `/sync-docs`.

## Session — broad scan #4, top-5 implementation (2026-08-12)

A full three-stage `/broad-scan` producing findings **BS5-01…BS5-13**, then one
implementation pass over the top five. Gates green: `check_all` all invariants hold with
**ZERO soft warnings**, full suite green at **1266 tests** (+10 this session; the honest
pre-change baseline was 1,256 — Stage 1 of the scan quoted "1,264" read off dot output
rather than a summary line). The verbatim block is
`.cycle/blocks/2026-08-broad-scan4-top5-broad-implement.md`; read that, not this summary.

**The headline finding is the one this project already has a rule for.** `deck.py similar`
returned a **different answer on every run** — five PYTHONHASHSEED values, five outputs.
`_deck_central_weights` built its weight vector by iterating `_central_themes()`, which is
a SET, and `cmd_similar` then sorted that set on a key that ties constantly. G-54 states
exactly this shape ("a SET plus a sort key that can TIE is a nondeterministic output") and
nothing enforced it. Because the display truncates to `shared[:5]` and the ⚠ line names
three specific themes, WHICH themes the reader was shown changed run to run — deck 40 read
`✦Druid` against 40a on one run and `removal` on the next, on the surface G-47 tells you to
grade identity overlap from. Fixed by making the ORDER total in three places; the return
type of `_central_themes` stays a set, because two callers do `ctags & _central_themes(...)`.

**A stated safety premise turned out to be false.** `_file_memo`'s docstring rested the
whole memoization on "every caller treats these tables as READ-ONLY — verified by scanning
all of scripts/". Five call sites in the same file were mutating them: `fetch_missing_mana`
and `fetch_missing_rarities` write into the dict they are handed, and cmd_stats / cmd_mana /
cmd_consistency / _do_swap / cmd_wildcards were handing them the cached object. Benign on a
one-shot CLI run; in the Flask editor — one process, many decks — deck B's Stats tab computed
its curve from costs deck A's Mana tab had fetched. The five now copy, and the property is
pinned behaviourally rather than by another source scan, because a source scan is what failed.

**Two more mouse-only controls, in the generated pages.** The roster-triage table's Deck cell
is an `<a>` with no href and the card finder's chips are bare `<span>`s. This is the third and
fourth instance of the defect the collection pips (I-01) and the deck-editor tabs (S-2) each
had, and it survived those passes because they fixed `templates/` while these are built by JS
in `build_dashboard.py`, where the only pins were on NAMED controls. Same lesson for BS5-10:
`gallery.html`'s light palette — the one `.cycle/NEXT-SESSION.md` already flags as never
rendered — painted a hardcoded `#0f1115` bar track on a near-white panel. **The generated
pages are where all three lived.**

**Decided rather than built.** Four findings were left as follow-ons deliberately, all
measured at zero live instances and all worth fixing on the MECHANISM per G-63: BS5-04
(three more buildability re-derivations past G-70's "one definition"), BS5-11 (build_mana's
alias merge can overwrite a distinct card's cost), BS5-12 (a delimiter-free row key in the
collection editor), BS5-06 (the pool fingerprint hashes all of deck.py, so the pool reads
stale after any deck.py edit — including this session's).

**Also asked and answered:** whether the project would be better served as an Apps Script
web app. No — the value is `deck.py`'s models plus the gate/test layer, git is load-bearing
for `history` / `quality --at` / the Recently-edited panel, and Apps Script's 6-minute
execution cap collides with the ~2-min dashboard and ~4-min pool builds. The real need
underneath (phone access) is already served by finishing `sheets_sync.py`'s one-time setup.

**Where I left off:** the five fixes are committed and pushed; no PR opened (not asked for).
Two non-blocking OPERATOR VISUAL CHECKS are outstanding and are the only part a file cannot
prove — the gallery in light mode, and a keyboard walk of the two repaired dashboard
controls. `/sync-docs` has four queued CLAUDE.md updates listed at the end of the block.

## Session — first real match data, and the deck-attribution arc (2026-08-10)

Not a scan. The user asked how to populate match data, pasted a real `Player.log`, and
the subsystem that had never seen a game turned out to be **wrong about what it was
recording**. Gates green; **1,233 tests**.

**`courseId` is the AVATAR, not the deck.** It sits on each seat next to `eventId`, its
name reads like a deck identifier, and the parser docstring, the README and the
`/log-matches` skill all documented `#: arena: <courseId>` as the way to attribute a
match. Nine real matches were recorded that way, every one with a blank `Deck`. Then
someone read the values: all eleven distinct ones carried the literal `Avatar_` prefix.
It is a global cosmetic, changed independently of the deck — on 8/07 it happened to
change when the deck did, which is what made it look right; on 8/09 one value covered a
different deck entirely. Columns are `My Avatar` / `Opponent Avatar` now.

**The real source is `EventSetDeckV3`**, written 2-20 seconds before each match with the
deck NAME, a stable `DeckId` GUID and a `LastPlayed` timestamp. Matches join to it on
TIME, not log order (the paste people actually produce runs the two greps separately, so
order hands one deck to a whole session); a selection more than 12h old is refused as a
rotated log rather than borrowed. 8 of 9 matches attributed — decks 7 (0-2), 19 (1-1),
45 (2-2). The 2026-07-27 row is permanently blank: its log had already rotated.

**Then the same class of error twice more, in my own work.**
1. `--map-decks` was documented to read `DeckGetDeckSummariesV3` — I put it in the grep,
   the docstring and a test docstring on the strength of the NAME. Measured against the
   real paste: 0 decks from 5 calls (Arena logs a bare ack), against 21 from
   `DeckUpsertDeckV3`. The courseId trap, one message over, committed by the person who
   had just documented the courseId trap.
2. Folding header-sync into the normal ingest, I put it AFTER the no-matches bailout, so
   a summaries-only paste died with "check that Detailed Logs is enabled" — an error
   blaming a setting that was fine. Found by running the real file through the real
   command, not by inspection.

**Carry forward:** every field-name-as-claim in this subsystem has been wrong at least
once. Read the values. And the standing risk is now OPERATOR-side: `Player.log` is
overwritten on every launch, the launchd archive that fixes it is written but
**unverified on the user's machine** (this container is Linux), and until it runs, every
unextracted session is lost the way 7/27 was.

## Session — broad scan #3, follow-ons + unbatched Lows (2026-08-09) — SCAN CLOSED

Ten findings. Block:
`.cycle/blocks/2026-08-broad-scan3-followon-lows-broad-implement.md`.
Gates green, zero soft warnings; **1,188 tests**.

**The headline is the G-37 residual, and it was the real defect all along.**
`suggest --lands` filtered with `"land" in type_line.lower()` — a whole-type-line
substring scan — so any card with `// Land` on its BACK qualified. **81 pool cards were
wrongly admitted**, and three of them were the top picks for deck 52. They are reached by
transforming, never by a land drop, so maindecking one leaves the deck a land short with
INV-04 seeing nothing wrong. The fix is `_primary_type(...) == "Land"` — **the exact test
`wishlist._is_land` was fixed to use in BS2-11**, which the manabase RECOMMENDER never
got. Same rule, one place and not the other, for a year.

Also: BS4-44 validate accepted Unicode digits its own consumers reject · BS4-27 INV-03's
gallery leg now checks CONTENT not existence · BS4-42 the wildcard KPI reads structured
data instead of re-parsing `_wc_str`'s display output · BS4-38 reconcile_crafts errors
cleanly and stops rewriting an unchanged library · BS4-40 app.py's post-write prune is
guarded and a collector-# -without-set is refused instead of silently dropped · BS4-21/23
wishlist comment + the 100-card window · the `Cut Rank` `_ms_key` join · `BASICS` now has
one definition in `lib.py`.

**Two things worth carrying forward.**

1. **I found two test doubles by RUNNING, not by scanning.** `test_check_all.py`'s INV-03
   fixture wrote a 13-byte `<html></html>` gallery, encoding the existence-only rule
   BS4-27 replaced. The standing instruction is to scan for doubles BEFORE editing a
   module; I edited first and the suite caught it. It cost nothing here because the tests
   were honest — but that is luck, not method.
2. **BS4-40's collector-without-set fix introduces a REFUSAL.** A save that used to
   succeed (while silently discarding the field) now blocks with an error. Better than a
   toast that lied, but it is a behaviour change a user will meet.

**Where I left off — the scan is fully closed.** Every finding is implemented or
explicitly deferred. What remains:

1. **G-37's two REMAINING scoring residuals**, still live and still documented: a "spend
   this mana only to cast a creature spell" land scores top, and a conditionally-tapped
   land scores as sometimes-untapped on a condition mono-black cannot meet. Only the
   not-a-playable-land half was in scope.
2. `dashboard.html` is one `make dashboard` behind (BS4-42 changed a KPI data path).
3. A `/sync-docs` pass — **G-37's rule text now describes the fixed half in the present
   tense, which is the most misleading stale text in CLAUDE.md.**
4. The six operator visual checks, incl. the gallery's never-rendered light palette.
5. Still owner-paced: **`matches.csv` is empty**, so 34 provisional tier letters rest on
   internal consistency alone. This has been the largest gap for three cycles.

## Session — broad scan #3, Batch 5 (2026-08-09) — the scan's batches are DONE

Seven interface findings, the STRUCTURAL half only. Block:
`.cycle/blocks/2026-08-broad-scan3-batch5-broad-implement.md`.
Gates green, zero soft warnings; **1,186 tests** (was 1,180).

BS4-43 set-dropdown escaping in both grid pages · S-1 deck-editor tab strip arrow keys ·
S-2 five dashboard input labels · S-3 gallery light palette + 620px breakpoint · S-4
gallery select labels · S-5 dashboard follows the OS scheme on a first visit · S-6
collection save button exposes its disabled state.

**Honest framing: six of the seven are accessibility and theming defects a sighted mouse
user would never encounter.** That is exactly why they survived five interface passes —
and it is also why the one with real uncertainty is S-3: the gallery now has a whole
colour scheme that has never been rendered, and correctness there is the half a file
cannot prove. **It needs eyes before it is trusted** (see the block's OPERATOR VISUAL
CHECKS — five concrete walks).

**Both artifacts were regenerated**, so `dashboard.html` finally carries the BS4-41 loader
fix as well as this batch's labels, and the repo copy agrees with what Pages will build.
Gallery parity re-verified: 2,133 cards == 2,133 library rows.

**Where I left off — the scan's five batches are complete.** What remains:

1. **G-37's live residual, and it is the most concrete open defect in the repo.**
   `suggest --lands` offers cards whose LAND is on the BACK face — Tarrian's Journal,
   Grasping Shadows, Aclazotz for deck 52. Reached by transforming, never by a land drop,
   so maindecking one leaves the deck a land short with INV-04 seeing nothing wrong. It
   fell outside every batch because it is a G-37 residual rather than a BS4 finding.
   **Pick it up explicitly.**
2. The unbatched Lows: BS4-21/23/27/38/40/42/44/45.
3. The six operator visual checks + Regression Scenarios 5-8's perceptual halves.
4. Two doc items: Regression Scenarios 5 and 6 should now include the gallery, which has
   a light mode and a breakpoint to check for the first time.
5. Still owner-paced and still the largest gap in the project: **`matches.csv` is empty**,
   so all 34 provisional tier letters rest on internal consistency alone.

## Session — broad scan #3, Batch 4 (2026-08-09)

Eleven structural/latent findings. Block:
`.cycle/blocks/2026-08-broad-scan3-batch4-broad-implement.md`.
Gates green, zero soft warnings; **1,180 tests** (was 1,170).

BS4-11 rotation flags on all five craft surfaces · BS4-12 needs-model colours from COSTS
not identity · BS4-18/20 in-pass DFC aliasing closed in enrich/build_mana/deck/wishlist ·
BS4-19 `owned_qty` no longer reads an explicit 0 as absent · BS4-32 the banned
`card_power(...) or -1` · BS4-33 creatureless decks no longer read TALL · BS4-34
front-face creature counts · BS4-35 `_GENERIC_TRIBES` in redundancy · BS4-36 ownership
dropped from three sort keys · BS4-37 fingerprint covers deck.py.

**Two things to know before the next session.**

1. **The next `make refresh` will do ONE full pool rebuild (~5 min, needs Scryfall).**
   BS4-37 changed what the fingerprint hashes, so the stored stamp no longer matches.
   Expected and one-time — not a bug.
2. **BS4-36 is a deliberate behaviour change, not a bug fix.** The three needs
   recommenders no longer float an owned card above an unowned one at equal score,
   matching the decision `suggest_scored` already recorded. If the LANDS view specifically
   should keep owned-first, that is a one-line revert and a judgment call.

**The most concrete defect I saw and did NOT fix** (out of scope — it is G-37's
documented residual, not a BS4 finding): `suggest --lands` still offers cards whose LAND
is on the BACK face — Tarrian's Journal, Grasping Shadows, Aclazotz for deck 52. They are
reached by transforming, never by a land drop, so maindecking one leaves the deck a land
short with INV-04 seeing nothing wrong. The new rotation flags now print right next to
them.

**Where I left off:** Batch 5 (interface polish) and the six operator visual checks. A
`/sync-docs` pass is owed — G-30, G-37, G-18/K-10, G-63 and G-16 all have text this batch
made stale.

## Session — broad scan #3, Batch 3 (2026-08-09)

Eight gate-layer findings. Block:
`.cycle/blocks/2026-08-broad-scan3-batch3-broad-implement.md`.
Gates green, zero soft warnings; **1,170 tests** (was 1,146), **30 test files**.

BS4-09 caution-mentions no longer grant subcommand coverage · BS4-10 keyword baseline
gains the delta + `--max-new` · BS4-25 Makefile comments no longer count · BS4-26
ENGINE_THEMES rename is loud · BS4-28 `_agree_owned` warns instead of skipping · BS4-29
theme radar reports the TOTAL, not its 40-row cap · **BS4-30 the seven gates that had no
watched-it-fail layer now have one** (`tests/test_gates_fire.py`, 24 tests) · BS4-31
`check_commands.main()` degrades cleanly.

**Two things worth carrying forward.**

1. **The obvious fix for BS4-09 was measured and rejected.** Requiring the executable
   shape `python3 scripts/deck.py <name>` — the rule the SCRIPT half already uses — would
   have failed **27 of 34 live subcommands**, because the skills write 30 of their
   references in the bare `deck.py <name>` form and only 3 subcommands appear in fenced
   code blocks. Suppressing the caution CLAUSE instead costs zero coverage today. Measure
   before tightening a passing gate.
2. **The new gate tests were themselves mutation-tested.** Making each hard gate's
   `check()` return `[]` unconditionally is DETECTED in all five cases — so they catch a
   DEAD GATE, not merely a broken model. That is the whole point of BS4-30 and the reason
   a "watched it fail" layer is not the same as a passing test.

**Read the net score honestly: this batch fixed almost nothing actively misbehaving
today** (six of eight had zero live instances). It is insurance on the layer everything
else is trusted through, which is why it ranked third rather than first.

**Where I left off:** Batches 4 and 5 remain (structural/latent DFC; interface polish),
plus the six operator visual checks. A `/sync-docs` pass is owed — G-53's "both paths"
claim is now true of all three, G-69's "still sits under check_keywords" sentence is
stale, and the Testing subsystem inventory says 29 files against a real 30.

## Session — broad scan #3, Batches 1 & 2 (2026-08-09, after the top-5 + sync-docs)

Eleven findings, all verified. Block:
`.cycle/blocks/2026-08-broad-scan3-batch1-2-broad-implement.md` — read that for detail.
Gates: `check_all` green, ZERO soft warnings; **1,146 tests** (was 1,105).

**Batch 1 (live wrong output):** BS4-07 archetype figures now audited · BS4-13
buildability per NAME not per LINE (one definition now: `deck_requirements` /
`deck_build_gap`) · BS4-14 flex panel through `ownedOf` · BS4-08 wishlist target audit
raises instead of reporting clean · BS4-41 dashboard loader guarded + freshness-compared.
**Batch 2 (ingest edges):** BS4-15 intra-paste match dedupe · BS4-39 CSV diagnostic kept ·
BS4-17 `Retry-After` HTTP-date · BS4-16 sheets push writes-then-trims · BS4-22 wishlist
`--add` robustness · BS4-24 unreadable Result reported.

**The one worth reading before touching the rationale audit.** BS4-07 looked like a
one-line scope widening and was not. Its first roster sweep produced **3 hits of which
only 1 was genuine** — deck 44a quotes another deck's figure BY NAME (the id-based
suppressor can't see that) and deck 49 quotes *Standard's* Dragons' average MV (a claim
about the format). Two narrow clause-scoped suppressions were added for those. Then the
deck-name suppression **muted the one genuine hit**, because the variant convention makes
26a "Iron Forge — Virulent" — its PARENT's name is a substring of its OWN. Exclusion is
now "a name that is part of this deck's own name is not another deck." Final: 1 genuine
hit, corrected (26a avg MV 3.05 → 2.97), anchored by a roster-sweep test. **G-26's rule —
keep the cue lists narrow and let the roster sweep be the check — is what caught all of
this; it earned its place again.**

**Also:** `check_dfc._payload_flags` now scans every CONSUMER of the serialized OWNED
index, not just the `ownedOf` helper — its own docstring had stated that residual while
`renderFlex` was already violating it. Mutation-tested.

**Where I left off:** Batches 3–5 of the scan remain (gate credibility, structural/latent
DFC, interface polish) plus the six operator visual checks. A `/sync-docs` pass is owed —
G-27, G-26 and G-63 all have text that this session made stale, and there is a new gotcha
candidate ("buildability is per NAME, not per LINE"). The committed `dashboard.html`
snapshot still carries the pre-BS4-41 loader; `make dashboard` regenerates it.

## Session — broad scan #3 + top-5 fixes (2026-08-09)

A full `/broad-scan` (three stages, five parallel subsystem deep-reads) followed by
`/broad-implement top 5`. New finding IDs **BS4-01…BS4-45** (BS-nn, BS2-nn and BS3-nn
are taken). The scan's block and its verification live in
`.cycle/blocks/2026-08-broad-scan3-top5-broad-implement.md` — read that, not this
summary, for the detail.

**Implemented (6 findings, +18 tests → 1,105 passing, check_all green with ZERO soft
warnings):**

- **BS4-01 closed the last open member of the G-63 class** (was BS2-07, and it was no
  longer theoretical). Deck 66's `#: protect:` header names `Eddie Brock` while its
  line stores `Eddie Brock // Venom, Lethal Protector`, so the deck's own title card
  sat in the cut ranking. Both header readers now return `_ms_key` keys from one shared
  `_header_card_keys`, and all six consumers key their side. **The reason it hid: the
  G-68 staleness gate has always joined on `_ms_key`, so it certified the header
  HEALTHY while the consumers could not read it** — a gate vouching for a disabled
  instruction.
- **BS4-02** `make postedit` ran `check_roles --update-baseline` unconditionally before
  `check_all`, so the radar's warning was eaten by the command meant to surface it.
  It now NAMES every card it acknowledges and REFUSES a jump over `MAXNEW` (default 8).
- **BS4-03** `reconcile_crafts` had no basics guard — a full deck paste wrote basic
  lands into the inventory. Hard-skipped and reported.
- **BS4-04** `import_arena` appended a phantom printing for a `(SET)`-but-no-collector
  line (a real 4 read as 8, and enrich could later turn it into an INV-01 break far
  from its cause). The name-level-claim guard now keys on the collector alone.
- **BS4-05/06** `screen`'s `present` probe and `suggest-homes`' `already` join both
  missed pool-keyed DFCs — `screen` graded a maindecked card as a fresh candidate and
  `suggest-homes` advised making room for a card already in the 60 (six live combos).

**The measurement worth keeping:** the whole 97-deck roster was A/B'd against a pre-fix
copy of `scripts/`. **Exactly one deck changed (66), zero tier floors moved (87 A /
10 B unchanged), zero uncastable counts changed.** The `uncastable-ok` half of BS4-01
is the one that can RAISE a floor by exempting a card, and it had no live instance — so
nothing silently re-graded. Do not re-derive this; it is in the block.

**Left open deliberately:** `recommendation_row`'s `Cut Rank` raw-name join (telemetry
only, next to the line that was fixed), and `BASICS` now living in four modules.
Findings BS4-07…BS4-45 are unimplemented — the two Mediums with live output impact are
**BS4-07** (`#: archetype:` figures are never audited despite G-27 claiming they are;
deck 26a quotes avg MV 3.05 against a live 2.97) and **BS4-13** (`/decks` and
`check_all`'s info summary compute buildability per LINE, not per summed name, so they
disagree with `deck.py check` on any deck listing a card twice).

**Docs now stale and NOT yet updated** (a `/sync-docs` pass is owed): `docs/gotchas.md`
G-63 (~line 3080) and `.cycle/NEXT-SESSION.md` §6 both still describe BS2-07 as open
"at zero live instances". It is closed, and the measurement expired because deck 66 was
drafted after it was taken — that is the lesson worth writing down: **a zero-instances
measurement is a fact about a moment, not a property of the code.**

## Session — broad scan #2 + top-5 fixes (2026-08-07)

A full `/broad-scan` (three stages, six parallel deep-read passes, every Critical/High
finding hand-verified by reproduction) followed by `/broad-implement top 5 from scan`.
The scan used fresh IDs **BS2-01…BS2-40** (the 2026-08-04 scan owns BS-01…19). Scan
report lives in the session; the implemented slice and its verification are in
`.cycle/blocks/2026-08-broad-scan2-top5-broad-implement.md`.

**Implemented (all reproduced before/after, 14 new tests, 965 passing, zero soft
warnings):** BS2-01 sync --apply truncation guard (a partial paste can no longer
rewrite a deck file; --force overrides). BS2-03/04 import_collection: an unreadable
quantity cell can never be zeroed by --zero-missing, and a no-printing-column export
SUMS repeated names instead of max-collapsing (each loudly warned). BS2-06 the
fixed-damage removal pattern no longer counts player-only burn as interaction — 14
decks re-measured, ZERO tier floors moved, 2 cards baselined, 9 stale `#: tier:`
figures re-grounded in the same commit. BS2-02/25 the ingest DFC loop: front-face
joins in reconcile_crafts/import_arena (no more duplicate front-name rows for the 8
full-name-stored printings) and front→full resolution in verify_ingest (owned Rooms
no longer report "NOT in library"). BS2-08 the needs recommenders normalize --format,
honour --any-format, and warn instead of silently dropping the filter.

**Decisions:** BS2-10 (sync same-deck double-claim) was deliberately left OUT of the
top-5 scope despite being adjacent to BS2-01 — same write loop, queued as the next
sync fix. The no-printing-column SUM trades a warned over-count for a silent
under-count; the per-printing-export premise justifies it.

**For the next session:** the scan's unimplemented findings are queued in the block's
FOLLOW-ON ITEMS (highest value next: BS2-10, BS2-05 verify-for-collection-CSVs,
BS2-11/12 wishlist land mis-rank + card.py deck join, BS2-16/17 a11y + gallery XSS,
BS2-13/14 gate holes, BS2-18 interaction_profile divergence). Doc updates for
/sync-docs are listed in the block (G-67 incident, README import_collection semantics,
G-63 write-side membership, K-12's still-contradicted claim).

**Second pass, same session:** `/sync-docs` applied (G-63/G-67/G-08 + README ingest/sync
semantics, K-12 left un-annotated on purpose), then `/broad-implement` of ALL TEN follow-on
items — BS2-05, 10, 11, 12, 13, 14, 16, 17, 18, 24. Block:
`.cycle/blocks/2026-08-broad-scan2-followon-broad-implement.md`. 983 tests (18 more new),
zero soft warnings, dashboard.html + gallery.html rebuilt. K-12's canonical-counter claim
is TRUE again (BS2-18); check_patterns now sees 247 patterns at any nesting depth and the
dead engine pattern is gone; INV-04 gained the malformed-line channel.

**Third pass, same session — Batch A** (verdict-surface joins & determinism): BS2-19, 20,
21, 22, 35, 36 all implemented. Block:
`.cycle/blocks/2026-08-broad-scan2-batchA-broad-implement.md`. 992 tests (9 more new).
Deliberately NOT done: BS2-07's full header-consumer sweep (only the swap-side protect
guard was in Batch A's scope) — it is the named follow-on.

**Fourth pass, same session — Batch B** (wishlist & recommender honesty): BS2-37, 38, 39,
40 + the grouped power-model fixes (conditional-power mana join, front-face seed) all
implemented; 8 stale seed-provenance Power cells re-seeded in the same commit. Block:
`.cycle/blocks/2026-08-broad-scan2-batchB-broad-implement.md`. 998 tests (6 more new).
The five BS2-39 rows verified rescued live (Splash Portal → blink et al.).

**Fifth pass, same session — Batch C** (gate hardening): BS2-29..34 + five small gate
leaks all implemented. tests/test_check_all.py is NEW (the runner's first mutation
layer — 11 tests, including the one that would have caught BS2-14). The tightened
check_commands immediately caught query.py riding on prose mentions (exempted with an
honest reason). Block: `.cycle/blocks/2026-08-broad-scan2-batchC-broad-implement.md`.
1012 tests (14 more new).

**Sixth pass, same session — Batch D** (editor write-safety): BS2-26 (deck-save
staleness 409 via content-hash token), BS2-27 (atomic rollback), BS2-28 (metadata-key
validation) + the html-shadow minor. ONE RETRACTION: the dirty-key join('') "collision"
is a non-finding — the file already delimits with an invisible \x01 that the scan's
reader (and a verifying grep) rendered as empty; no change made. Block:
`.cycle/blocks/2026-08-broad-scan2-batchD-broad-implement.md`. 1018 tests (6 more new,
in the new importorskip'd tests/test_app_editor.py).

**Seventh pass, same session — Batch E + sync-docs** (interface access): S-2 tablist
completer (both dashboard strips, arrow keys, live aria-selected), S-4 collection toast
live region, S-5 <main> landmark + test scope, S-6 focus restoration on remove, S-7
keyboard/focus preview parity, S-10 disclosure state + per-card remove names, S-11
/decks empty state. dashboard.html rebuilt; the accumulated doc notes from Batches A–D
applied (README ×3, CLAUDE.md C-07 + Scenario 4, gotchas G-08/G-63) and check_docs green.
Block: `.cycle/blocks/2026-08-broad-scan2-batchE-broad-implement.md`. 1022 tests.

**Eighth pass, same session — Batch F** (editor theming + phone width, the last
interface batch): S-9 dashboard status fills/borders via color-mix (completing I-03's
half-done fix), S-8 one --ok/--warn/--bad vocabulary + a light palette across all three
templates + five hardcoded hexes tokenized (with --on-solid flipping per theme and
--pip-ink/--scrim held invariant on purpose), S-3 a phone breakpoint per template.
Light-mode contrast measured: every pair clears WCAG AA. Deliberate decision recorded:
NO in-page theme toggle (the dashboard's is a different origin; three copies would rot).
Block: `.cycle/blocks/2026-08-broad-scan2-batchF-broad-implement.md`. 1029 tests (7 new,
verified non-vacuous after a lowercase-only regex was found skipping the pip tokens).
Batches E+F close every STRUCTURAL Stage-3 interface finding.

**Ninth pass — /sync-docs** after Batch F. Eight drift points found and applied across
the four checks: Regression Scenarios 5 (S-9 moved fills+borders onto the tokens, so the
"hardcoded until I-03" note was false), 6 (extended dashboard-only → dashboard AND
editor, absorbing what the scan proposed as a new Scenario 9) and 7 (arrow-key tablists,
focus-follows-preview, focus-after-remove, and a leg in each OS colour scheme); C-01's
gate enumeration, which omitted three soft roster sweeps check_all really runs; G-53
(both coverage paths now enforce the real-call rule); **G-56's overstated "structurally
forbids"** — the test is one call level deep and does not cover `cut_keep_score`, now
stated as a live residual rather than fixed (that is Batch G); integrity.yml's rotted
"31 subparsers" comment (real: 34) replaced with a no-count floor; C-10's browser
baseline (color-mix ⇒ 2023+); and README's two operator-visible editor behaviours (the
save-refused-on-concurrent-change toast, and following the OS colour scheme with the
different-origin reason there is no toggle). C-11's Scenario 7 long form extended to match.

**Tenth pass — Batch G** (refresh, resilience, CLI polish — the scan's whole Low tail):
BS2-23 pool re-tag staleness via a tag-CONTENT fingerprint in the build stamp (not mtime:
a fresh clone would otherwise force a 5-min rebuild every time), scryfall's two missing
body-read exceptions, sheets_sync's file mode, the F-02 MIRROR guards on `--out` (plus a
direction-neutral rewrite of csv_schema_error's message, which read backwards for the new
direction), import_arena/import_collection polish, nine deck.py CLI seams, card.py's
legality token test, query.py's --csv guard, two model fixes, and the G-56 depth close.
1031 tests. TWO self-inflicted breaks caught by the gates and fixed pre-commit — an
indentation loss that made card.py unparseable (check_all's AST scans caught it) and four
read_stamp test doubles I should have scanned for first.
Block: `.cycle/blocks/2026-08-broad-scan2-batchG-broad-implement.md`.

**Eleventh pass — /sync-docs** after Batch G. Two claims were now FALSE in the other
direction (the fixes outran the docs): G-56's "one call level deep" residual, which I had
documented one pass earlier and Batch G then CLOSED, and K-10's stale-tags warning, which
is now enforced rather than advisory. Three were incomplete: G-18 (the freshness reuse
now has a tag-content escape), the F-02 Key Design Decision (the MIRROR direction is
guarded too), and G-14 (naming the two exceptions that were escaping `_TRANSIENT`).
README gained the third stamp line, the `--out` schema guard, and `--csv`'s refusal.
docs/gotchas.md gained the BS2-23 incident WITH the content-not-mtime design decision
(an mtime test would have forced a 5-minute rebuild after every fresh clone), and G-63's
long form now records both the Batch G closures and the ONE member left deliberately
open — the `#: protect:` consumers vs the G-68 gate, at zero measured live instances.

**Where I left off:** top-5 + docs + follow-ons + Batches A–G implemented, tested, committed and
pushed on `claude/broad-scan-v74wau`; no PR opened (not requested). The remaining scan
items are batched/prioritized in the session's closing report (batches A–H: verdict-surface
joins, wishlist honesty, gate hardening, editor safety, interface access, editor theming,
CLI polish, strategic).

## Session — broad scan + top-5 fixes (2026-08-04)

A full `/broad-scan` (three stages, seven parallel deep-read passes, top findings
hand-verified) followed by `/broad-implement BS-01, BS-02, BS-05 - BS-07`. The scan's
full report lives in the session; the implemented slice and its verification are in
`.cycle/blocks/2026-08-broad-scan-top5-broad-implement.md`.

**Implemented (scripts/deck.py, scripts/card.py):** BS-01 the needs recommenders
(`suggest --ramp/--interaction`) now filter by PRINTED COST via `_candidate_castability`
like `suggest_scored` — the G-58 bug had been re-introduced on the exact path G-38
routes deficits to (34 interaction cards + 25 mana sources were hidden from mono-color
decks). BS-02 `card.py` exactness now outranks source (`card.py "Mimic"` no longer
shows Gogo) — including a second shadow inside field resolution. BS-05/BS-06 the
swap bump-match, self-swap guard, and `legality_report` copy/commander counting all
key on `_ms_key` (front face), closing the seam where a DFC swap could split a card
across two spellings and the copy limit couldn't sum them. BS-07 `sync` now strips
Sideboard/Maybeboard per pasted block (with a visible note) instead of writing board
cards into the maindeck.

**Verification:** check_all green (same 2 pre-existing soft warnings), 861/861 pytest,
Scenario 2 walked on the modified surfaces. Net score +3 − 0.

**Decisions / for the next session:** the scan's unimplemented findings are queued in
the block's FOLLOW-ON ITEMS (highest value next: BS-10 `--color` substring filter,
BS-09 XSS one-liner, BS-08 deck-editor JS front-face buildability, BS-03 sheets_sync
shrink guard, BS-04 check_patterns perimeter). The scan DISCONFIRMED the pool-DFC
Power/Toughness suspicion (NEXT-SESSION §5.4 / ROADMAP Tier 2.1 shrinks: 0 of 698 DFC
rows merged). The /broad-implement scope string ended in a truncated "BS-" — if a
sixth finding was meant, it was not implemented.

**Where I left off:** all five findings implemented, tested, and committed on
`claude/broad-scan-hekdj0`; docs updates (G-38/G-58/G-63 long forms) flagged for
/sync-docs, not yet written.

## Session — broad-implement Batches 1 & 2 (2026-08-04, same session, second pass)

Eleven more scan findings landed on `claude/broad-scan-hekdj0`. Block:
`.cycle/blocks/2026-08-batch1-2-broad-implement.md`.

**Batch 1 (trust the surfaces):** BS-10+18 — `--color` now set-matches via new
`lib.color_matches` in query/pool/wishlist (546→442 on `--color R`; the 104 Colorless
under `--color colorless`), and check_colors gained a membership-scan that was watched
to fail on the old shape, plus behavioral anchors and 5 unit tests. BS-11 — tribes
payoff scan sees plurals (deck 49/48 payoff lists now show their lords). BS-12 —
`load_keywords` front-face aliased (Cecil's keywords back). BS-13 — live-fetched
split costs book front-face MV. BS-14 — suggest-homes/similar/sync scope to
`roster_decks()`. BS-09 — 404 XSS escaped.

**Batch 2 (data safety):** BS-03 — `sheets_sync pull` is dry-run by default with
`--apply` + a 50% shrink guard (fake-worksheet tested: header-only and tiny sheets
refused). BS-15 — `import_collection` is finish-aware (foil+non-foil SUM; same-finish
repeats still MAX; 3 new tests). BS-16 — `reconcile_crafts` pool index front-face
aliased, dead fallback deleted (front-name paste of a DFC now reconciles). BS-17 —
outage-era wishlist Power seeds recompute on re-enrich (2.0→6.5 in the verified case;
hand grades untouched). Rider — `build_mana`'s front-face loop propagates outages to
the clean-abort path instead of writing blanks over ~700 good rows under --refetch.

**Verification:** check_all green (same 2 pre-existing soft warnings), 869/869 pytest
(8 new), scenario walks clean. Net +4 − 0.

**Where I left off:** Batches 1–2 committed and pushed. Remaining backlog: Batch 3
(interface parity), Batch 4 (gate hardening — the sibling-filter diff gate and
lib.alias_front are the two that prevent recurrence), Batch 5 (low tail), Batch 6
(tests for the 7 uncovered scripts). /sync-docs still owed for BOTH blocks' doc items
(--color semantics, sheets_sync contract, G-38/G-58/G-63 long forms).

## Session — /sync-docs + Batches 3 & 5 (2026-08-04, same session, third pass)

**Docs are synced** (README --color set semantics + sheets_sync pull contract +
import_collection finish column; CLAUDE.md check_colors both-scans bullet, G-38
needs-model note, G-63 rewritten with the five 2026-08 members; gotchas.md addenda
under G-58/G-63/G-38/G-59/G-17; app.py's mtime docstring corrected; test_cli's
stale counts made count-free). check_docs green, 91 anchors linked.

**Batch 3 (interface parity)** and **Batch 5 (correctness tail)** are implemented —
21 items; block: `.cycle/blocks/2026-08-batch3-5-broad-implement.md`. Headlines:
the deck editor's JS ownership lookup now mirrors lib.owned_qty (BS-08, the last
open G-63 member); gallery + dashboard keyboard access completed; `make dashboard`
target (deliberately outside refresh — measured 1m44s vs 13s) with the /refresh doc
claim corrected; consistency's → note targets the BINDING color; import_arena sums
Deck+Sideboard within a block and maxes across blocks; wishlist rank/budget is
name-unique (live dups Drakuseth/Sally Pride collapsed); atomic_write is actually
durable and permission-preserving; snow basics exempt from the copy limit (rules
side only — they stay real collection cards).

**Verification:** check_all green (same 2 pre-existing soft warnings), 872/872
pytest (4 new), scenario walks clean, wishlist --rank diffed against pre-change
code via git stash.

**New follow-ons found:** Pensive Professor / Riverchurn Monument carry Power cells
of 78.0 / 74.0 (pre-existing data typos, scale is 0–10 — reproduced on old code);
a Power>10 range flag in _rank_scores would catch the class. Committed
dashboard.html/gallery.html still carry pre-batch markup until `make dashboard` /
`make refresh` regenerate them (pages.yml covers the deployed dashboard).

**Where I left off:** everything above committed and pushed on
`claude/broad-scan-hekdj0`. Remaining scan backlog: Batch 4 (gate hardening: the
sibling-filter diff gate, lib.alias_front + check_dfc index/payload scan, BS-04
check_patterns perimeter, BS-19 role_baseline pruning, gate tail) and Batch 6
(behavioral tests for the 7 uncovered scripts, + the F20 re-seed path).

## Session — Batch 4, gate hardening (2026-08-04, same session, fourth pass)

The recurrence-prevention batch. Block: `.cycle/blocks/2026-08-batch4-broad-implement.md`.
Every new guard was WATCHED TO FAIL on its target regression before being trusted.

- **check_suggest anchor 13d** — sibling-castability parity: four synthetic cards whose
  identity and printed cost DISAGREE run through suggest_scored/suggest_mana/
  suggest_interaction end-to-end; a revert to an identity filter in any sibling fails
  the build. This is the gate BS-01 lacked.
- **lib.alias_front** — G-63's index rule in one home (six loader copies unified;
  known_printings keeps its provenance-aware variant), plus check_dfc's new
  index-alias REGISTRY (seven loaders behaviorally verified against a live DFC) and a
  payload pin on deck.html's `ownedOf` (the JS channel no Python scan reaches).
- **BS-04** — check_patterns scans wishlist (175 patterns live); **BS-19** —
  role_baseline has its pruning half, wired into check_all.
- **Gate tail** — flavor_overreach reports its skip; check_docs survives G-100;
  crash-skipped radars promoted with a "N RADAR(S) DID NOT RUN" count; the
  printings warning names cards.
- **Perf**: the batch-1 check_colors membership scan was costing +28s of check_all
  (unconditional ast.get_source_segment); a subtree pre-filter restored 67s → 42s
  (~39s baseline + ~3s of new gates).

**Verification:** 872/872 pytest, check_all green, every touched gate green
standalone. Net score 0 − 0 by "fired this month" — deliberately: this batch buys
recurrence-prevention, not live fixes.

**Where I left off:** Batch 4 committed and pushed. Only Batch 6 remains from the
scan backlog (tests for the 7 uncovered scripts, F20 re-seed path, Power>10 range
flag) plus the owner data-hygiene items (27 printings, 4 stale rationales,
Pensive Professor/Riverchurn Power-cell typos) and the strategic items
(matches.csv, deck lifecycle).

## Session — Batch 6, the coverage batch (2026-08-04, same session, fifth pass)

**The 2026-08 broad-scan backlog is CLOSED** — top-5 + Batches 1–6 all implemented
in one session. Block: `.cycle/blocks/2026-08-batch6-broad-implement.md`.

Six new test files (50 tests → **922 total in 24 files**) cover the previously
untested scripts, writers first: reconcile_crafts (tmp four-CSV world; the BS-16
DFC pin), sheets_sync (fake worksheet; the BS-03 header-only/shrink/dry-run
contract), validate (INV-01's letter + a characterization pin on the zero-row
pass), query+pool (the BS-10 color-set pins), scryfall (scripted urlopen; the
404/400/429/timeout classification incl. batch-5's no-retry-on-400), enrich (the
F-02 schema guard, F-11 vanilla rule, clean outage abort). The F20 outage→
re-enrich→re-seed path is tested end to end with a hand-grade-survives control.

**The Power range flag found a real mess:** 15 wishlist Power cells carry
0–100-style grades ('84','78','74','66','60','52'…) and were silently LEADING the
craft ranking — Pensive Professor sat at #1 with combined 42.3 on a 0–10 scale.
They now flag pow! and score 0.0 (loud under-rank replacing silent over-rank).
**Owner action: re-grade those 15 cells** (`wishlist.py --rank` names them); they
are hand-grade data per G-17 and were deliberately not auto-rewritten.

**Verification:** 922/922 pytest, check_all green.

**Where I left off:** everything committed and pushed on `claude/broad-scan-hekdj0`.
Nothing from the scan remains unimplemented. Open items are owner-paced: the 15
Power cells, 27 unverified printings, 4 stale tier rationales; then the strategic
bets (log the first matches — matches.csv is still empty — deck lifecycle,
rotation planning, keyword theming). Doc touch-ups queued for /sync-docs: the
[C-07] test count (18→24), G-19's range-enforcement note, Batch 4's carry-overs.
## Session — data-hygiene sweep (2026-08-04, sixth pass, post-#100)

The three standing warnings are CLEARED (commit `1899be3`, branch restarted from
the merged main): the 15 mis-scaled Power cells rescaled ÷10 (one batch graded
0–100; relative judgment and `hand` provenance preserved), all 27 unverified
printings repointed to held printings via `_printing_of` + `_safe_write_lines`,
and the four stale rationale claims rewritten from the current lists with every
new citation verified against oracle text (decks 40, 49, 51a — all three audit
"rationale is current"). **check_all is fully quiet: zero soft warnings**, for
the first time. 922/922 pytest. Remaining open items are purely strategic:
log the first matches, deck lifecycle, rotation planning, keyword theming.

**Update, same day: that /sync-docs pass has RUN** (commit `354b4ed`) — all of the
above landed (C-07 24 files + the six new layers described in cycle-config, G-19
range enforcement in bullet + long form, G-63's enforcer clause, C-01's Batch-4
addendum). Nothing from the 2026-08 broad scan remains queued, in code or in docs.

## Session — systems map + agreement gate (2026-07-29)

The task-first systems map landed (`docs/systems-map.md`), the agreement gate landed
(`scripts/check_agreement.py`, the twelfth hard gate), and the map's top finding was
fixed: `_weakest_cut` and `rank_cut_candidates` both answered "this deck's most-cuttable
card" and **disagreed on 36 of 64 decks**. Both now score through one `cut_keep_score`.
Subcommand count held flat at 33 — a duplicate model was removed, not added.
Block: `.cycle/blocks/2026-07-systems-map-agreement-gate.md`.

Also: `load_rarities` was the one reference-table loader never memoized, and it was
**85% of `deck.py cuts`' runtime**. Found by profiling the new gate, not by reading.

## Where I left off (previous session)
Feedback segmentation is implemented, mutation-tested, gated and committed on
`claude/add-cards-ingested-batch-cy2tdb`. Nothing is half-done. Block:
`.cycle/blocks/2026-07-feedback-segmentation-broad-implement.md`. Docs for it are
NOT yet written — see DOCUMENTATION UPDATES NEEDED in that block; run /sync-docs.

Earlier in the cycle: the three card-misread findings, and the 42a / 46 / 20
ingests (PR #85, merged). Prior block:
`.cycle/blocks/2026-07-card-misread-causes-broad-implement.md`.

## Completed this session
- Finding 1 — `cuts` multiplier co-signal (`✱`) + a `lifegain` doubler axis.
  Root cause was a CALLER, not a model: `doubler_axis`/`doubler_support` already
  scored Delney correctly for `suggest-homes`; `cuts` never asked.
- Finding 2 — `deck.py screen <id> <names…>`, re-scoring a candidate pile against
  the deck as it currently stands. Wired into /draft-deck and /tune-deck.
- Finding 3 — `strict_upgrades`, surfaced by `screen` as `★ STRICT UPGRADE`.
- Deck 46 (Radiant Ascension) was built and refined across this session and is at
  tier A, floor A, 60 cards, 16 craft targets.

## Decisions made
- The multiplier term only ever RAISES a keep-score. The no-support case is already
  handled by theme-fit; subtracting would punish the same card twice.
- `strict_upgrades` is text-containment with colour identity deliberately EXCLUDED,
  so a containment result never depends on the deck's colours. Conservative by
  design; its silence is explicitly not a verdict.
- The lifegain axis requires the literal "twice that much" — a plus-N replacement
  (Angel of Vitality) is templated identically and must not qualify.
- Anchor 16's WIRING half lives in tests/test_deck_models.py, since a pure-function
  anchor structurally cannot see whether a caller invokes the function.

## Session — creature cut-ranking hypothesis (2026-07-29, later)

Tested the standing P/T hypothesis and **rejected it**. Pre-registered, one evaluation,
scored on git-reconstructed pre-swap snapshots across all 31 creature cuts. A bounded
±3 body term changed nothing (predicted: `fit` median 44 vs a ±3 term); scaled to the fit
IQR it made agreement slightly worse; and cut creatures are indistinguishable from kept
creatures on body quality (17/31, p=0.72). Nothing shipped from the hypothesis.

What did ship: `segment_concentration` + a per-deck breakdown in `deck.py feedback`,
because the test found the creature rate running 0%–100% per deck — the 45% is largely a
statement about which decks were edited. Block:
`.cycle/blocks/2026-07-creature-cut-hypothesis-test.md`.

## Session — CLAUDE.md split (2026-07-29, later still)

**CLAUDE.md 2,219 → 956 lines, nothing deleted.** Each operative rule (plus any live
residual) stays in the auto-loaded file with an anchor; the incident, measurement and
reasoning moved VERBATIM to `docs/gotchas.md`. Gated by `scripts/check_docs.py`
(anchor round-trip both ways, vendored section names, per-bullet line cap).
Conservation proved 69/69 byte-identical and mutation-tested. Cycle Workflow Config
deliberately deferred to a follow-up pass, agreed with the user.
Block: `.cycle/blocks/2026-07-claude-md-split.md`.

## Session — Cycle Workflow Config, phase 2 of the split (2026-07-29, last)

**CLAUDE.md 956 → 757 lines** (2,219 at the start of the day). The user supplied
`setup-cycle.md`, the command that WRITES that section, which turned the work into
restoring a specified format: Test Command is a single line (ours was 208), a Subsystem is
a comma-separated file list (ours held 13.6k chars of prose), a Regression Scenario is
Steps + Expected. Eleven `[C-nn]` blocks moved verbatim, 11/11 conserved.

Two real findings: my compressed scenario 7 dropped a LIVE caveat (the editor's success
toast is cut short by the `location.reload()` after it) — caught by a shingle check over
the retyped half, and recovered as its own block; and Regression Scenario 3 carried the
rebuild chain in the WRONG order, invisible because `_restates_chain` scanned
`scripts/*.py` and `.claude/commands/*.md` but never CLAUDE.md. Both fixed and
mutation-tested. Block: `.cycle/blocks/2026-07-cycle-config-split.md`.

## Session — incremental `make refresh` (/broad-implement)

`build_mana.py` was the only non-incremental step of the rebuild and re-priced all ~15.9k
pool cards every run. It now reuses already-resolved rows and fetches only new/unresolved
names; `make refresh REFETCH=1` forces the full re-price, as a FLAG on the one target
rather than a second recipe. Live `make refresh`: **3m40s vs ~10 min**, the mana step
**1.2s**, and the run modified 0 existing rows / lost 0 Mana Values while adding 94 real
new cards. Fixed a latent write bug on the way: Mana Value arrives as a float when fetched
and a string when reused, and the old `isinstance` check would have blanked every reused
row — the whole file on the first incremental run.
Block: `.cycle/blocks/2026-07-incremental-refresh-broad-implement.md`.

**Where I left off:** committed and pushed; nothing half-done. The one loose end is
DELIBERATE — the live refresh produced real derived-data drift (card-pool.csv +389 lines,
card-mana.csv +94 rows) which I reverted to keep the commit scoped. Run `/refresh` and
commit it deliberately; it will need deck 43's tier rationale re-grounded
(`card_advantage 11 vs live 12`, `avg_mv 2.91 vs live 3.0`).

## Session — pool freshness skip + cuts signature de-saturation (/broad-implement)

Two findings. **`build_pool.py --all` was 99% of `make refresh`** (222.5s of 224.3s, 91
paginated pages at ~2.4s each, vs 1.8s to derive every row — measured, not assumed). It now
reuses a pool built within 7 days FOR THE SAME QUERY; the sidecar records the query on a
second line, with the date still on line 1 because `deck.pool_staleness_days` reads
`stamp[:10]`. Skipping is correct, not just fast: the pool is the whole Arena pool and is
independent of what you own, so an ingest cannot change it. `REFETCH=1` now propagates to
both build steps. No-change refresh: **12.7s** (≈11s of it `check_all`) vs 5m3s full.

**`cut_scoring_context` now reads the STRICT `#: protect:` spine.** The loose union fired
the +2 keep-boost on 87% of nonland cards across the 22 protect-declaring decks (100% in
decks 20 and 46) — a constant, not a signal. Strict fires on 66%. Roster diff: 14/64 decks
re-scored, 4 top-cut candidates moved, deck 30's motivating case intact (`{counters}`).
Block: `.cycle/blocks/2026-07-pool-skip-signature-broad-implement.md`.

**Where I left off:** committed and pushed, nothing half-done. The derived-data drift is
now CLEARED (see follow-on 5). One standing hazard to know: a stale `__pycache__` can
silently defeat a same-size mutation test — `rm -rf scripts/__pycache__` between runs.

**Notable from the refresh:** 7 cards the decks play were previously absent from
card-pool.csv altogether (Grimoire, Moonshaker Cavalry, Moonstone, Vampire Nighthawk,
Vampire Gourmand, Tragedy Feaster, Hakoda), so those decks' metrics were computed with
them partly invisible. Only deck 43 cited an affected figure in prose, and it is fixed;
other decks' numbers moved without any written claim depending on them.

## Open follow-ons
See FOLLOW-ON ITEMS in each block. Highest value now:
1. ~~**`_signature_themes` saturates in `cuts`**~~ — DONE this session (87% → 66%).
   Superseded item, kept for the record: **`_signature_themes`** — the +2 keep-boost fires on 86% of
   nonland cards across the 22 `#: protect:` decks (100% in decks 20 and 46), because
   `cuts` reads the LOOSE signature set while all three `fit_strength` callers read the
   STRICT one. Switching would unify them and de-saturate to 66%; the motivating case
   (deck 30's counter-doublers) survives. Needs a roster-wide before/after diff first.
   Measured in `docs/systems-map.md` §7.
2. `tier --audit-rationale` false negative — a `_HISTORY_CUES` cue about one card
   suppresses a citation of ANOTHER card in the same window, even when that
   clause says the card STAYS. Deck 42a asserted "Erode stay[s]" after Erode was
   cut and the audit reported clean. Fix is the mirror of `_cites_as_arriving`;
   needs a roster sweep before landing.
3. ~~An incremental `make refresh`~~ — DONE: `build_mana.py` reuses already-resolved rows,
   so a no-change refresh is ~1s and offline. `make refresh REFETCH=1` forces a re-price.
4. The reverse `screen` flag (a candidate strictly WORSE than an incumbent).
5. ~~**Commit the derived-data drift**~~ — DONE via `/refresh`: pool 15,796 → 15,899
   unique names (103 added, 0 removed), card-mana +94 rows, 0 legality changes, nothing a
   deck plays left the pool. Deck 43's rationale re-grounded (card advantage 11 → 12,
   curve 2.91 → 3.0) — both figures were understated because **Marina Vendrell's
   Grimoire**, the deck's named engine, had been missing from card-pool.csv entirely and
   so counted as free in the curve with no `card draw` role.
6. ~~`build_pool.py --all` incremental~~ — DONE this session (freshness skip + `--refetch`).
7. The 7-day pool window is a guess, not a measurement — no data informs the exact number.

## Decided AGAINST (2026-07-29, the split)
- Reorganising CLAUDE.md by topic. The vendored workflow commands name its sections
  verbatim and cannot be edited here, so a rename breaks a command with no local fix.
- Deduping the gotchas against README (26 of 57 are about a subcommand README already
  documents). That needs a second judgement per rule and a wrong call loses information
  silently; one destination, one judgement.
- Rewriting the evidence while moving it. Verbatim movement is what makes the
  conservation check an exact-equality proof instead of a fuzzy overlap.

## Session 2026-07-31 — pile-triage fixes (P1–P5)

Five fixes to the candidate-pile path, all found by finally running
`deck.py screen 51 <the 111-card pile>` AFTER a hand-triage had already mis-classified
nine cards. Full block: `.cycle/blocks/2026-07-pile-triage-broad-implement.md`.

- **P1** `_resolve_card_name` — one shared resolver for `resolve` and `screen`, matching
  across dropped punctuation and stripping a trailing `(note)`. Unresolved on the real
  pile 22 -> 2. Still refuses to correct typos.
- **P2** `_candidate_castability` — `screen` reads castability from the PRINTED COST, not
  from `Color(s)`. False off-colour flags 5 -> 1 (the one is genuinely gold).
- **P3** `_strong_signature_themes` — a GENERIC theme now needs HALF the `#: protect:`
  list; SPECIFIC keeps `>=2`. **This closes the deferral recorded below on 2026-07-29**
  ("Fixing the `_signature_themes` saturation in the same session it was measured…
  needs a roster-wide diff first"). The diff was run: 4,440 (deck, card) judgements,
  KEY 13% -> 8%, 223 labels changed, ALL of them KEY -> weaker. Nothing gained a KEY.
- **P4** `/add-cards` Stage 0b now REQUIRES `screen` for a pile over ~10 cards.
- **P5** G-58 gained its BULK-TRIAGE variant, with the nine-card table.

744 tests pass (+19). `check_all` green.

**Where I left off.** Two things are open and neither is started:
1. **A `card-mana.csv` data gap, found by checking a rules question against Scryfall.**
   Modal DFCs store only the FRONT cost — Bruce Banner reads `{U}`, but its layout is
   `modal_dfc` and BOTH faces have a real `mana_cost`, so either is castable from hand.
   Rooms/splits correctly store two. 432 two-faced rows hold one cost and need splitting
   into transform (correct) vs modal (data loss). `build_mana.py` is the fix site. This
   caused a WRONG ANSWER in chat, so it is not cosmetic.
2. **Deck work agreed but NOT applied**, pending the owner picking cuts: deck 51's
   engine/top-end group (Lady Octopus, Walls of Ba Sing Se, Ramos, Kitsa, Norman Osborn,
   Ghostly Keybearer ← Into the Flood Maw, 2nd Tolarian Terror freed), deck 51a's mill
   group (Kitsune's Technique, Jidoor ← an Island, Tale of Tamiyo, Cephalid Inkmage), and
   a NEW third variant for the ~20-card unblockable-tempo overflow. Measurements are in
   chat; nothing was written. The owner has asked twice for no changes without approval.

## Session 2026-07-31 — front-face-vs-metadata fixes (P6–P8)

Three fixes, all the SAME SHAPE and all found by deck work rather than by a scan: a
two-faced card's FRONT face and the metadata row disagree. Full block:
`.cycle/blocks/2026-07-front-face-metadata-broad-implement.md`.

- **P6 (COLOR)** `suggest_scored` scoped candidates by `Color(s)` — color IDENTITY — while
  the surrounding code derived the DECK's colours from printed COSTS. So `suggest` could
  never surface a hybrid or a colorless-cost card. 55 Standard red-pool cards were hidden
  from a mono-red deck. Now reads `_candidate_castability` (shared with `_castability_lint`).
  Verified live: `suggest 49 --unowned` now shows Decadent Dragon and Ramos, Dragon Engine.
- **P7 (TYPE)** `_primary_type` substring-scanned the whole `Front // Back` type line, so
  ANY DFC with a land back read as a Land — out of the curve, uncounted as a creature, and
  added to the land total. ~35 call sites inherited it. Land counts corrected: deck 49
  26→25, deck 51 25→24, deck 51a 25→24.
- **P8 (NAME)** `_printing_of` matched names exactly, so `swap --apply` wrote a DFC add as
  a bare `1 Runescale Stormbrood` — parses, passes INV-04, passes `legal`, fails an Arena
  import. It now matches a DFC front and returns the CANONICAL display name.

**755 tests pass** (+11). `check_all` green; the soft stale-rationale warning P7 raised is
clear on all five affected decks.

The class has four members — COST (G-02), COLOUR (G-58), TYPE and NAME — and it is now
written up as **G-63**, with the four incidents and their measurements in
`docs/gotchas.md`. Done in the same cycle by `/sync-docs`; nothing outstanding here.

**Deck work completed this session** (closing the P1–P5 block's open item 2): deck 51
tuned to tier **B** across four passes; deck **51a Overdue** built from scratch and graded
**B**; deck 49 (Scaleforge) refined across four passes. PR #91 created and squash-merged.
G-62 (blind mill is a CLOCK, not interaction) was added with its permutation proof.

**Where I left off.** Committed and pushed; nothing half-done. Open, all needing an owner
decision rather than work:
1. The `card-mana.csv` modal-DFC gap is STILL unfixed (carried from the P1–P5 block): 432
   two-faced rows hold one cost and need splitting into transform (correct) vs modal (data
   loss). `build_mana.py` is the fix site. It caused a wrong answer in chat.
2. `build_gallery.py` has its own `_primary_type` at line 217 with the identical P7 bug.
   Gallery type-breakdown only; no analysis path reads it.
3. Decks 51 / 51a read keepable **84.4%** on 24 lands, which `consistency` flags low. A
   25th land is a real open question in both — re-opened BY this fix, since the reading
   that closed it was the P7 artifact.
4. Whether to add Ramos, Dragon Engine to deck 49. Recommendation: skip — every available
   cut worsens the curve. If taken, cut Spinerock Tyrant or Rapacious Dragon.
5. Whether to build the third unblockable-tempo deck from deck 51's ~20-card overflow.
   Recommended as its own number **52**, not `51b`.

## Session 2026-07-31 — the two code follow-ons (FO-1, FO-2)

Both open code follow-ons from the P6–P8 block are now closed. Full block:
`.cycle/blocks/2026-07-follow-ons-broad-implement.md`.

- **FO-1** `card-mana.csv` kept only the FRONT cost of a MODAL double-faced card.
  `build_mana._castable_cost` now keeps every face you may cast, in Scryfall's own
  `A // B` convention — the shape of the faces decides, not a layout string, so a
  TRANSFORM DFC still keeps one cost. Re-priced with `--refetch`: **49 rows changed, all
  the same class**, 0 added/removed, no Mana Value or Keyword moved. Nothing downstream
  changed except `card.py`, which now prints `{U} // {2}{R}{R}{G}{G} (MV 1)`.
- **FO-1b** The front-face retry is now BATCHED (one `/cards/collection` call per 75
  names, resolving a DFC by its front name). Per-card it tripped Scryfall's rate limiter —
  432 lookups did not finish in ten minutes; batched, the same set is nine requests. This
  is what made the migration affordable.
- **FO-2** `_primary_type` now lives in `lib.primary_type`; `build_gallery.py`'s private
  copy carried the identical back-face bug and is deleted. The committed gallery's type
  breakdown was wrong: Creature 1071→1063, Enchantment 137→146, Land 108→106. The
  Enchantment shift is the transforming Sagas, which the whole-string scan called
  creatures.

**767 tests pass** (+12). `check_all` green, all ten gates OK. Regression scenarios 2 and
3 walked and PASS.

## Session 2026-07-31 — ownership counting + name keys (/broad-implement)

Five findings from a `/broad-scan`, implemented and gated. Full block:
`.cycle/blocks/2026-07-ownership-and-name-keys-broad-implement.md`.

One theme, and it is G-63's, one layer down: **the front-face rule is applied per call
site, so every new index that keys off a pool-shaped file re-introduces it.** Three of
the five were that shape.

- **F-14** `load_rarities` was the ONLY reference-table loader without a DFC front-face
  alias (the other five have it), because it reads the pool, which keys only the full
  `Front // Back` name. 47 roster names resolved to `""`, `_power_seed` fell to its
  default floor, and every mythic/rare DFC sorted UP the cut list — Ojer Axonil's
  `_cuts_power_adj` went −0.70 where the real mythic gives +0.17, so the nudge changed
  SIGN. Aliased in a second pass so a real card named `Front` can never be shadowed.
- **F-02** `_multiset` was not front-face aware, so `verify` reported phantom drift on an
  identical deck and `sync --apply` would have rewritten a stored `Front // Back` name to
  the bare front — P8's un-importable line, re-introduced from the other side, past a
  green INV-04 check. New `_ms_key` / `_ms_display`; `reconcile_lines` and the dashboard's
  client-side `parseLine` repointed at the same key.
- **F-03** `card.py` read owned quantity off ONE printing — on the surface G-01 makes the
  mandated pre-grading read. Rugged Highlands showed 1 against a real 3.
- **F-01** `import_collection.plan()` assigned rather than accumulated, so several export
  printings of one card collapsed onto one row and the last one won, order-dependently.
  Its verifier (`verify_ingest --exact`) had the mirror bug and now sums per card. Both
  halves had to move or the authoritative route has no working check.
- **F-04** `revert` picked the newest `.bak` by mtime, but `copy2` copies the SOURCE's
  mtime — so after one revert the ordering inverts and the next revert restored the state
  already discarded. `lib.latest_backup` selects on the creation stamp in the name.

**802 tests pass** (+35), `check_all` green, all twelve gates OK. Regression scenarios 1,
2 and 4 walked and PASS (4 headless via Flask's test client — it is F-04's acceptance
path); 3 not applicable, 5–8 are the browser/perceptual checks.

**Where I left off.** Committed and pushed; nothing half-done. Open:
1. **F-05 is confirmed live and was left out of scope** — `import_arena`'s `max()` is
   per-PRINTING while ownership sums across printings, so re-importing the same physical
   playset under a different printing inflates the count. Reproduced while walking
   Scenario 1. Its docstring promises the opposite.
2. Documentation updates the block lists — the tests file count (16 → 17), G-63 gaining
   its fifth and sixth members, `card.py` joining the fungibility rule's enforcement list,
   and the README's `import_collection` / `verify_ingest` semantics. Run `/sync-docs`.
3. The committed `dashboard.html` still carries the OLD client-side key; Pages rebuilds it
   on push to `main`. Not regenerated here to keep the diff free of ~1.2 MB of data churn.
4. Everything else from the scan (F-06…F-13, F-15…F-23) is unimplemented by scope. The
   highest-value remaining are F-15 (a dead no-op fallback in `reconcile_crafts`) and
   F-23 (the ledger has reached the pre-registered n=100 re-test threshold and four docs
   still quote the n=52 figures).

## Decided AGAINST (2026-07-31)
- Adding a `Layout` column to `card-mana.csv` to mark modal-vs-transform. It would have
  let `load_existing` re-fetch exactly the stale rows, but the 4-column header is
  hardcoded in four writers plus INV-03, and the same correction was reachable with a
  one-time `--refetch` that the tool itself produces. No bespoke migration script either
  (G-53: a capability nothing reaches).
- Applying FO-3 (a 25th land in decks 51 / 51a). Measured — keepable 82.5/84.4/86.0/87.4%
  at 23/24/25/26 lands, so the 25th buys +1.6pp keepable and −2.1pp screw for +0.4pp
  flood; take it in 51 (avg MV 4.03), leave 51a at 24 (avg MV 3.14). A deck edit is the
  owner's call under the standing "propose, don't apply until confirmed" rule.

## Decided AGAINST (2026-07-29, later)
- Shipping any body-quality term in the cut ranking. It failed its pre-registered test;
  a term that fails and ships anyway is worse than no term.
- Tuning the concentration report's share threshold until deck 46 appeared. The first
  draft used >20% and deck 46 sits at 19.4%; the threshold was REMOVED rather than
  lowered, because a cutoff tuned until the expected finding shows up is that finding
  smuggled into a constant.
- Recording BUILD-vs-TUNE context at `swap --apply`. It would separate the populations
  properly, but it needs every skill to pass it — another hand-kept thing that rots — and
  the split has not survived a large enough sample to earn that.

## Decided AGAINST (2026-07-29)
- Vendoring the Tier-3 `systems-map` command. It produces a MODULE map, and the module
  structure was never the friction — the map that was needed is task-first and
  hand-written. CLAUDE.md's Command-provenance paragraph now records this.
- Fixing the `_signature_themes` saturation in the same session it was measured. It
  changes the cut ranking, and the standing rule is that a scoring change needs a
  roster-wide diff first. Recorded with numbers instead of landed blind.
- Moving `check_suggest` #13 and the `test_verify_ingest` rebuild-order check into the
  new agreement gate. That would trade one registry for two.

## Decided AGAINST (previous session)
- Re-weighting `cuts` to normalize its fit sum. Simulated across all 64 decks:
  top-3 themes moves correlation(tag count, keep-rank) +0.73 -> +0.72 and changes
  1% of top-5 shortlist slots; mean-of-hits reaches +0.60 and over-rewards narrow
  cards. The effect is not double-counting within a card — tag count proxies for
  "described by the tag vocabulary at all". Reporting the split is the fix.
- Promoting decks 41 or 42a to tier A. Both sit one band below an A floor by a
  written, still-true argument; the guard permits that and does not nag.

## 2026-08 — deck-build tooling scan + implement (session: Void Demons)

Built decks **52 Void Demons** (mono-black Void aristocrats) and **52a Void Demons —
Dark Realms** (mono-black true reanimator) from a ~116-card concept pile, then used what
the build exposed as a scan.

**Findings recorded**: `.cycle/blocks/2026-08-deck-build-tooling-scan.md` — 10 findings,
each with a repro command. Provenance matters: none were caught by a gate. check_all was
green, preflight said READY and 804 tests passed through all ten.

**Implemented** (block: `2026-08-deck-build-tooling-broad-implement.md`): F-01 (deck-line
set/collector validated for the first time — `(ZZZ) 172` used to pass every gate), F-02
(`#: uncastable-ok:` header, so a reanimator's intentionally-uncastable bomb stops reading
as a build error), F-16 (an uncastable stray now CAPS the tier floor instead of SETTING
it), F-04 (new `deck.py targets` — does the deck contain targets for its own gated
effects), F-03 (three separate rationale-audit misses).

**Decided AGAINST / corrected in flight:**
- A generic "cards to discard" gate in `targets` — written, measured at 35-for-everything,
  removed. Same saturation class as `suggest`'s Decks column. Pinned by a test.
- A distance-window `wrong_exclusion_claims` — 10 roster false positives at ±400 chars,
  37 when split on `;`. Rewritten around clause SHAPE; now 0.
- Over-weighting `similar`. The user's standing position, recorded in F-06: **some card
  overlap between decks is acceptable.** Two good cards (Bringer of the Last Gift, Forum
  Necroscribe) were cut from 52a purely to lower a similarity number and were reinstated
  on merits. `similar` is a shortlist for "is this a new deck", not a constraint.

**All ten findings are now implemented** (second block:
`2026-08-deck-build-tooling-remaining-broad-implement.md` covers F-05…F-10). One fix was
designed, measured and REJECTED: tightening `fit_strength`'s signature branch fixed
`screen`'s KEY saturation on deck 52a (51%→11%) but broke deck 30's documented
counter-doubler rescue (21%→1%), so the saturation is REPORTED instead and the real fix
is left open as a follow-on.

**Still open**: 27 unverified printings and 4 stale
rationale citations are now VISIBLE on the roster and unfixed — both were invisible before
this session. The user plans 1–2 gold bombs in 52a, which is what F-02 unblocks.

**Where I left off**: all four findings implemented, 826 tests green, check_all clean with
2 new (intended) soft warnings. Documentation updates are listed at the end of the
implement block and NOT yet applied — run `/sync-docs`.

---

## Session 2026-08 (later) — role-coverage gate + batched classifier fixes

**Context.** A long deck-building session on the Grand Lotus family (decks 54 / 54a / 54b)
kept turning up holes in `deck._ROLE_PATTERNS` — eight of them, every single one found by a
human reading a card rather than by any gate. `/broad-implement` was run on the two
recommendations that came out of asking what the common thread was.

**The thread, which is the finding worth remembering:** `_ROLE_PATTERNS` is a WHITELIST of
phrasings, and Magic templates the same effect several ways. A card templated a way no
pattern anticipates scores ZERO roles, and the tier floor, the `cuts` ranking, the quality
guard and check_all's own reporting all inherit that as fact. The failure is never an
error and never an over-count — always a silent under-count.

**Completed:**
- **REC-1** — `scripts/check_roles.py` + `scripts/role_baseline.txt`, on the
  `keyword_baseline.txt` design. Soft, non-gating warning in check_all. Baseline is 367.
- **REC-2** — three classifier holes fixed in ONE pass (deliberately batched: each fix
  costs a roster-wide prose sweep, and three were already done this session):
  any-colour ramp, Etali-style impulse, casting off the top of the library.

**The ramp hole was the biggest single one found all session.** The pattern required a
literal `{` after "add", so `{T}: Add one mana of any color` — the templating of EVERY
rainbow source — matched nothing. Bloom Tender, Great Divide Guide, Springleaf Drum and
Agatha's Soul Cauldron all read as having no functional role, in three decks whose #1
graded weakness is the manabase.

**Decisions made:**
- check_roles is DECK-scoped, not pool-scoped. A pool-wide scan of ~30k cards is noise; a
  card in a deck is one some model has already been asked about.
- The gate is SOFT. A genuinely roleless card (a vanilla body, a pure combat trick) is a
  legitimate zero and breaks no invariant.
- The baseline is read as a DELTA, not a target. 367 is not a backlog to drive to zero.
- The Treasure-reminder-text over-fire on the ramp patterns was left in, documented in
  place, because Ramp / fixing does not feed `deck_quality_vector`.

**Corrected in flight:** the first draft of the ramp pattern used a paraphrase where Bloom
Tender's real text is the Vivid form ("add one mana of THAT color"). The test written from
the card's ACTUAL text caught it — paraphrasing a card into a fixture is how a pattern gets
written for a card that does not exist.

**Test double found and updated, not reactively:** `check_suggest.py` anchor 15 and its
pytest twin asserted a rainbow fixer ranks most-cuttable on the premise that it has "no
classified role". The ramp fix falsifies that premise; both were re-premised rather than
deleted, keeping the `add_is_fixer` guard assertion.

**Where I left off**: 861 tests green, all fourteen gates green, check_all clean with the
4 pre-existing stale rationales unchanged. CLAUDE.md gate count and subsystem inventory
updated. One documentation judgement left for `/sync-docs`: whether the whitelist-failure
lesson deserves its own `[G-nn]` anchor — it currently lives only in check_roles.py's
docstring, and K-12 covers "counts under-count" but not "the pattern set is a whitelist".
Also still open and unrelated: the queued swap plans for decks 54 / 54a / 54b in
`.cycle/54-pile-reanalysis.md` §5 and §5b.

---

## Session 2026-08-04 (continued): the three Mardu decks drafted, pile doc closed out

**Completed:** /draft-deck for all three decks the 131-card pile analysis produced —
55 Mardu Waves (Mobilize pulse; A PROVISIONAL at the floor), 55a Mardu Spellstorm
(cast-cadence; A PROVISIONAL), 55b Mardu Airbender (exile-cast; B PROVISIONAL, argued
under the A floor). Full draft-deck pipeline each: text read, legal, preflight READY,
mana + consistency (manabases rebalanced from the cast-on-curve table: 55 traded 2
Swamps to Plains for the WW three-drops, 55a traded 4, 55b dropped Swamps entirely for
its 2-pip B splash), targets, similar, screen of the rejected/parked pile, cuts,
tier + audit-rationale, dashboard rebuild, verify-commit tail. Commits a6f6caa /
2b6774f / 7d43477 on claude/broad-scan-hekdj0.

**Decisions made:**
- 55b graded UNDER its metrics floor (B vs A) — payoff concentration + protection 2 +
  card-adv 0; the rubric permits it and the header argues it.
- Quintorius Kand swapped in over Stand Up for Yourself in 55b after screening KEY —
  Discover fills the measured zero card-advantage axis; same copy sits in 45/24/24b
  (decks share the collection).
- Six roleless cards baselined rather than pattern-edited (Delney precedent; a role
  pattern edit needs a roster-wide diff per K-12 and is cycle work, not draft work).
- The pile doc's "flashback pairs with Zuko/Appa" claim was WRONG (they trigger on
  exile-casts only; flashback casts from the graveyard) — corrected in 55b's notes.
- Deck 45 overlap surfaced by `similar` and stated honestly in 55b's archetype rather
  than pivoting the build: different enabler suite (own-board exile vs library
  impulse/heist), different win-con (wide vs drain), 3 shared nonland cards.

**Decided against:** churning the three 60s toward the screen's KEY bench (Cruel
Administrator, Shock Brigade, Reigning Victor…) — the consolidated plan already ranked
them below the ★★★ picks and nothing expired; they are recorded as the bench in 55's
notes. Also against hand-writing rotation years — deck.py rotation is the source.

**Where this leaves off:** `.cycle/55-mardu-analysis.md` deleted (findings folded into
the three deck headers). check_all clean, zero soft warnings, 922 tests green. Open:
the 54-family swap plans in `.cycle/54-pile-reanalysis.md` (§5/§5b) remain unapplied;
no PR open for the current branch (user has not asked).

## Session — the Mardu pile family: seven decks, an addendum, and the follow-on tunes (2026-08-04/05)

The 131-card Mardu pile (five batches, analyzed prior session) was drafted into decks
55 / 55a / 55b; the user then extended the pile with a 59-card addendum carrying three
new concepts, of which two survived contact with the counts: T (ultra-tall) became deck
56 + variant 56a after a full drafted A/B (white beat green on every measured axis;
green revived as 56a WITH the protection suite the A/B never tested), and J (Jeskai)
became deck 57 (prowess tempo; the pile holds zero mono-U spells — recorded as the
first tuning axis). Concept G (RGB) was rejected BY COUNT (zero G/B cards; deck 8
already owns BRG sacrifice) — then resurrected on the user's sharper idea (Treasure
economy) once a whole-pool payoff sweep (108 payoffs / 75 producers) showed the token
economy identity unclaimed: deck 58 Gold Standard, around Roxanne's token-mana
doubling. Follow-on tunes landed via screened + quality-guarded swaps (55a ×2, 55 ×2,
58 ×1, 55b flex line); a ten-card revival pass produced seven pending placements the
user is still weighing (list + cut candidates in NEXT-SESSION §3.2), and a
craft-priority read (Castle Doom/Electro/Appa/Cosmogrand as direct crafts; FDN > TDM >
OTJ packs; avoid rotating LCI/WOE). Decided AGAINST: a generic RGB goodstuff deck (no
identity left), Voja (0 Elves), Charging Strifeknight to 55a (outlet recount: Pursue
already covers it), Speedball (its rider theme was cut from 55a's final), Taii into 55
initially — reversed later by the user reading the amplifier correctly (every
noncombat-damage instance that turn). Doc residuals G-66 (token false-thin) and K-03
(type-keying tag invisibility, Gilgamesh/deck 39) recorded in CLAUDE.md + gotchas.

## 2026-08-05 (later) — /broad-implement #1-8 (session tooling findings)

Implemented all eight findings from the post-work tooling assessment (summary block:
`.cycle/blocks/2026-08-tooling-followup-broad-implement.md`):
rot flags on `check`/`wildcards` (#1), shorthand-citation DETECTION in the rationale
audit with roster-sweep-verified FP fixes (#2 — found one true positive, deck 21's
archetype header, fixed), vanilla-vs-gap messaging (#3), `resolve` totals + `--expect`
(#4), `wildcards --dedup` (#5), counters-payoff patterns from Wundagore/Kutzil printed
text (#6 — 10 decks gained payoffs, 0 lost), matches.csv noted as process debt (#7),
`make postedit` (#8). 936 tests green, check_all green.

Decided AGAINST: encoding vanilla-ness in the pool CSV (message-level fix suffices;
a data-format change would touch every reader for marginal gain).

Where I left off: /sync-docs is owed (G-26/G-30 claims, draft-deck skill line, new
command mentions). NEW actionable from #1: deck 49 has five ⚠rot~2026 craft targets —
wants the deck-28-style rotation-proofing pass before any wildcard goes there.
October rotation pass (28 flex block, 28a, 36 Kutzil successor) still pending.

## 2026-08-06 — decks 59-63, tooling batch, ingests, doc sync

Completed: decks 59/60/60a/61/62/63 (four built entirely from owned cards); the
eight-finding tooling batch (rot-flagged craft views, shorthand staleness DETECTION,
`wildcards --dedup`, `resolve --expect`, vanilla messaging, counters-payoff patterns,
`make postedit`); three ingests (14 crafted + 2 crafted + 16-card TDM pack) with all
placement swaps applied; rotation-proofing of decks 28 and 36; tunes of 9, 29, 36, 37b,
25 (reported, not applied); a plural-passive counters-payoff pattern fix; and a
date-adjacency FALSE POSITIVE fix in the rationale figure matcher.

Decided AGAINST (do not re-propose without new information):
- **Blink in deck 63.** Measured 7/35 ETB density, and blink ERASES +1/+1 counters, so
  it fights the engine (now recorded under G-42). Daydream is benched as PROTECTION only.
- **A new Abzan deck was NOT needed for Armament Dragon** — four WBG decks already exist
  (6, 13, 21, 20b). What was missing was the counters ANGLE, which became deck 63.
- **Deck 49 Route A** — proposed, measured, and deferred by the user ("hold off for now").
  Queued, not rejected; see NEXT-SESSION §3.

Where I left off: doc sync applied (CLAUDE.md stale `.cycle/54-pile-reanalysis.md`
pointer removed — the file was deleted when its swaps landed; test count 24→25; G-42
extended with the blink/counters finding), then PR opened and merged.

## Session — six ingest batches, ~35 placements, and Chandra into five decks (2026-08-07)

**No code changed.** Every commit after `0c47ab4` is data, decks or docs; `scripts/` is
untouched apart from `role_baseline.txt` moving with the roster. So a resuming session can
trust the 08-05/06 notes above as a description of current tooling behaviour.

**Ingests (six batches, ~97 cards, plus Chandra).** Batches 8–13, each run through
`/ingest` and confirmed by `verify_ingest` rather than by `check_all` alone — check_all
proves the library is self-consistent, not that it contains what was pasted. Three things
worth carrying forward: batch 9 needed comma restoration on five names (Arena export
strips them); batches 11–13 contained cards that are **not Standard-legal**, called out in
their commits instead of quietly kept; and batch 11's Progenitus lands plus batch 12's
speed/Mount cards closed most of decks 60/60a/61's gap. Deck 35a is now **one card
(Omniscience) from buildable**.

**Placements (~35 swaps).** Applied through the standard chain — `quality --json` before,
`swap --apply`, `quality --vs`, `preflight`, `tier --audit-rationale`, stale prose fixed in
the SAME commit. The audit earned its keep repeatedly: seven stale figures and one
cut-card citation in a single batch, three more figures and two prose claims in the Chandra
pass. G-05 section-comment relocations were needed on roughly ten swaps, which is close to
every swap that crossed a section boundary — the warning is doing its job and the fix
stays manual by design.

### Chandra, Spark Hunter — the placement pass worth not re-deriving

Crafted mid-session, then placed in **26b, 48, 58, 10 and 45a**, with **48a** already
maindecking her as a craft target (she simply became owned, so that deck's plan dropped by
one). One owned copy plays in all six simultaneously.

The selection is the cleanest worked example of G-61 so far. `suggest-homes` rated her KEY
in **14 of 42** decks, nearly all on the generic red trio `burn, card draw, noncombat
damage`; nine of those fourteen run zero artifacts, where she is a four-mana looter. The
five real homes were found by hand-counting the resources her text names — artifact cards,
token producers, Vehicles, Mayhem cards — and two of the five break the obvious pattern:
deck 58 holds **zero artifact CARDS** and is among the best homes (its resource is tokens,
the G-66 residual its own notes already flag), while 45a holds two and is a good home for a
reason unrelated to artifacts (five Mayhem cards want a free repeating discard). **The
table is in `docs/gotchas.md` under `[G-31]`; do not re-measure it.**

### Two findings recorded as rules

- **`[K-14]` — a draw clause behind an ACTIVATION cost is invisible to `role_tally`.** All
  Card-advantage patterns are trigger-shaped, so `+1: Draw a card` / `{2}{U},{T}: Draw a
  card` / `{1}, Sacrifice this artifact: Draw a card` all score zero. Measured: 187 pool
  cards (24 planeswalkers), ≥12 on the roster. It surfaced because deck 58's quality guard
  reported `card advantage 4→3` on a swap that RAISED real card advantage — Elvish
  Archivist's draw keys off enchantments entering and the deck runs two, while Chandra
  draws every turn from a loyalty ability nothing parses. The mirror image rode along:
  interaction read 8→9 (58) and 14→15 (10) because her `−7` emblem parses as removal.
  **This is the highest-value small pattern job available** — the measurement is done.
- **`[G-31]` gained two residuals.** A zero-row `suggest-homes` result is a THEME miss, not
  a colour-identity fact — that misread was written up this cycle as "you have no Abzan
  deck" against four existing WBG decks, and it is K-13's shape one layer up: the sweep did
  not fail, it answered a narrower question than the one reported. And KEY scores theme
  overlap alone, which is why the count-first habit above was needed at all.

**Also found, unfixed and cheap to check elsewhere:** deck 26b's `#: protect:` header named
**Summon: Bahamut**, a card the deck has never run (it went to 48a in the pivot its own
notes record). A protect entry for an absent card shields nothing and inflates the
build-around count the zero-protection flag is read against, and **no gate catches it**.
Worth a roster-wide sweep next time someone is in the tooling.

Where I left off: five Chandra placements committed and pushed, `/sync-docs` applied
(K-14 added, G-31 extended, NEXT-SESSION and STATE refreshed). No PR opened yet for the
work after `0c47ab4`.

### Tail of the same day: K-14 fixed, then the two cheap tooling jobs

**K-14 shipped** (PR #107). The role tally now counts a draw reached by PAYING a cost. The
part worth keeping is the METHOD, not the patterns: the first draft counted
`Sacrifice this land: Draw a card`, which would have swept in a whole common tapland cycle
and taken the change from 24 decks to 58. Measuring the roster BEFORE landing it caught
that, and what shipped moved 18 decks up, 12 down, interaction unchanged, and **zero tier
floors**. Sixteen decks were left with a stale `#: tier:` figure and were re-grounded in
the same commit; deck 21a's 3 → 5 is flagged in-file for a HUMAN re-grade.

**Then the two jobs this file had been listing as cheap and un-owned:**

1. `Rogue's Passage (FDN) 264` → `(HOC) 212` in decks 26a and 50, from `deck.py resolve`
   rather than by hand (G-65). Oldest standing soft warning, now gone.
2. **G-68**, and it is the more interesting of the two. `#: protect:` and
   `#: uncastable-ok:` are card-name lists the tooling reads as INSTRUCTIONS, and nothing
   validated that a name matches a card in the deck. A stale `protect` entry protects
   nothing (`cuts` excludes by name) AND inflates the build-around count the
   zero-protection flag prints — deck 26b reported five against a real four inside the
   sentence arguing its own tier cap. `deck.header_card_staleness` now sweeps the roster
   in `check_all`, joined on `_ms_key` so a front-face DFC name does not read as stale.
   **It found two more on its first run**: deck 56's Boros header protected Ashroot Animist
   and Halana and Alena — both R/G, both living only in variant 56a. A variant split left
   the parent's header behind, which is presumably how 26b's happened too.

**`check_all` now reports ZERO soft warnings**, the first time this cycle. 951 tests.

The pattern across both fixes, worth stating once: "no gate checks this" was true twice in
one day, on the same shape — a role bucket nothing exercised, and a header nothing
validated. Both had been live for months behind fully green gates, and both were cheap to
fix once someone said the sentence out loud.

## Twelfth pass — Batch H (strategic), 2026-08-07

The last batch of the broad-scan-2 priority report. Five of its seven items were code;
two are the user's to decide and were left alone (H-1 needs games played, H-5 the user
said to hold off on). Full block: `.cycle/blocks/2026-08-broad-scan2-batchH-broad-implement.md`.

**The batch found two bugs by doing its own work, and both are the same shape.**

1. **BS3-02 — the BS2-23 fingerprint could never arm itself.** H-6 mapped seven keywords,
   `make refresh` ran, step 2/6 announced `build_pool.py`, `check_all` went green, and
   `card-pool.csv` came back BYTE-IDENTICAL. The freshness reuse returns before writing a
   stamp, so a pre-BS2-23 two-line stamp never acquired a fingerprint, and the grace
   clause ("unknown → don't force a rebuild", added so the upgrade would cost nothing)
   made unknown an absorbing state. G-18's long form asserted "the upgrade costs exactly
   one pool build, once" — describing behaviour the code did not implement. Unknown now
   rebuilds once. **A grace clause added so a fix costs nothing is a place the fix can
   cost nothing.**
2. **H-4's whole premise, confirmed on its first run.** The alias registry checks the
   loaders someone listed; every G-63 index bug was a loader on no list. The new AST scan
   found `deck._legality_of` immediately — a fourth private copy of the alias loop that
   nothing verified.

**H-2 is decided, and the answer was worth having.** Pre-registered, one evaluation. The
mechanism the tool's OWN warning asserted — that `fit` sums theme weights unnormalized
and creatures carry ~2× the tags — is real as an observation (5.31 vs 3.15 tags, so 1.7×)
and REFUTED as a diagnosis. Normalizing lifts creature agreement 53→68% and collapses
noncreature 83→**51%**. The unnormalized sum is carrying real signal for the segment that
works; the two segments want different treatments, which is a statement about a
single-number model, not a bug in one term. **The tool was telling its reader to go fix
something that would have made it worse**, and that prose is now corrected. M2
(de-duplicating creature-subtype tags already paid for by `min(tribal,6)`) is recorded as
UNDERPOWERED rather than rejected — the harness resolved 38 of 103 creature rows, and no
third run was made to chase a better n, because re-running after seeing the numbers is
exactly what the stopping rule exists to prevent. The harness defect is written down so a
re-test starts ahead: the snapshot selector matches a card name in a `#:` COMMENT.

**Do not re-derive a third creature-cut fix from the tag-count asymmetry.** It is real,
it is visible, and it is misleading. Two hypotheses have now been pre-registered and
refuted (body quality 2026-07, normalization 2026-08). The remaining lever is still more
ledger data.

**The two keyword non-decisions are the useful half of H-6.** `jump` reports 13 cards, of
which 11 are `Jump-start` cards Scryfall also labels "Jump" — mapping it would have put
`evasion` on 11 graveyard spells for the sake of 2. A keyword's reported COUNT is not its
population. `tiered` is a cost SHAPE, not a resource, and its six cards' effects already
tag correctly from text; a single theme would be wrong for five of them.

1078 tests (was 1031). `check_all` green with ZERO soft warnings — the two stale tier
figures the retag produced (decks 17, 40) were re-grounded in the same commit that moved
them, per G-27.

Where I left off: Batch H committed and pushed; the broad-scan-2 priority report is now
fully worked. Outstanding and NOT code: log ten real matches (`matches.csv` still absent,
34 provisional tiers unfalsifiable), deck 49 Route A, the Sheets operator setup (now
verifiable with `sheets_sync.py check`), and the perceptual halves of Regression
Scenarios 5–8. BS2-07's header-consumer sweep is still the one open G-63 member.

## 2026-08-09 — post-merge deck session (branch restarted from main)

**Completed.** PR #110 merged the broad-scan-2 cycle (PR #109 had been closed unmerged).
Branch restarted from `main`. Then, on the fresh branch:

- **Duplicate-craft sweep across all 11 decks** whose craft plans held a rare/mythic
  duplicate. Eight swapped out for distinct cards (55b ×5, 57 ×3, 50, 56a, 58, 48), six
  kept on their merits with the reason written into each deck file. ~10 rare-equivalents
  freed for one common craft. Detail in `.cycle/NEXT-SESSION.md` §3b.
- **Deck 56a re-graded A → B** after `#: plan:` was corrected aggro → midrange (the header
  is a grading input; see §5b).
- **Four ownership corrections** — Cosmogrand, Halana, Ruby, Castle Doom. See `[G-10]`.
- **Ingested 5 crafted DFT cards** (Thunderous Velocipede, Ancient Vendetta, Midnight
  Mangler, Maximum Overdrive, Spikeshell Harrier); `verify_ingest` 5/5.
- **Docs synced**: `[G-10]`, `[G-16]`, `[G-26]` extended; the tiering rubric gained the
  plan-header warning; handoff doc's repo position corrected.

**Decided AGAINST** (do not re-propose without new information):
- Reverting deck 48's Castle Doom swap — re-tested after the ownership correction and it
  stands on the manabase argument alone.
- Cutting 2nd Ruby for Tiger-Dillo or Raucous Audience — both Rubys are owned, so the
  swap is marginal and not worth churning the list.
- Ancient Vendetta and Spikeshell Harrier into any deck — owned, no home yet.

**Where I left off.** All work committed and pushed; `check_all` clean, 1,078 tests green.
The open operator item is `import_collection.py` against a full tracker export, which
should precede any wildcard spending.

## 2026-08-09 evening — Brawl conversion, deck tunes, and the audit rework

**Completed.** PR #111 merged, branch restarted. Then: ingested 5 crafted DFT cards and
the 27 cards completing 55b/57/66 (all three now fully owned); deck 26b rotation pass;
deck 19 Elspeth tune + first `#: protect:` header; deck 40-brawl (Standard Brawl); and
the rationale-audit rework with `normalize_format`.

**Decided AGAINST** (do not re-propose without new information):
- Marauding Mako in deck 26b — applied, then reverted on the user's challenge. 16
  artifact-creators vs 17 discard cards is a tie, and Machinesmith has trample.
- Owlin Historian in deck 19 — applied, then reverted. The user keeps Aven Interrupter;
  the {W}{W} problem is a LANDS problem.
- Ancient Vendetta / Spikeshell Harrier into any deck — owned, no home.
- Crafting Inti or Captain Storm for 26b — both rotate ~2026.

**Where I left off.** All work committed and pushed; PR #112 merged to main. check_all
clean, 1,094 tests green, roster rationale sweep 0 flags. Pick-up shortlist is
`.cycle/NEXT-SESSION.md` §4b.

## 2026-08-11 — broad-implement: three staleness/whitelist fixes, one measured and declined

**Completed.** PRs #116/#117/#118 merged earlier the same day (deck 29 second pass; the
Badgermole Cub / Gran-Gran ban replacements across ten decks plus a full deck-28 rebuild;
the new deck-68 Frog Sage family). Then a `/broad-implement` pass on four tooling findings
that came out of that deck work rather than from a scan:

1. **Rationale audit prefix collision** — a fragment inside a longer ABSENT card name
   resolved to a different card ("Savage Land Dinosaur" → a false report of *Ka-Zar of the
   Savage Land*). The shorthand pass now scans with every OCCURRING full name blanked,
   suppressed ones included.
2. **`flex_staleness` checked only the `-Out` half.** The `+In` half now flags a line
   proposing an add the deck already runs; basics exempt. First roster sweep: 7 real, 1
   false positive (deck 51's `+Island`, fixed before landing).
3. **`_ROLE_PATTERNS` target-first variable-damage hole** — Triumphant Chomp scored zero
   roles, so `cuts` called a {R} kill-anything deck 28's weakest card. Roster impact: 2
   decks, ZERO tier floors.
4. **`#~ note:` staleness — MEASURED AND NOT BUILT.** See the block for the numbers; the
   short version is that every implementable form is noisy (252 card citations / 51 decks,
   or 47 figures of which 28 are deltas), and none would have caught the failure that
   motivated it ("the deck has FOUR cyclers" is neither a card name nor a vector key).

**Decided AGAINST** (do not re-propose without new information):
- Building Fix 4 as a card-name or figure scan over `#~` notes — measured, above.
- Editing the 7 stale flex lines the new check found: G-04 makes a flex line a human
  editorial note, and this pass was scoped to tooling.

**Where I left off.** All work committed and pushed; `check_all` all invariants hold with
one soft warning (the 7 flex lines, which is the new check working). 1253 tests green.
Docs updates for G-04 / G-26 / G-67 are listed in the block and are the natural next step —
`/sync-docs`. ROADMAP.md regeneration was requested next.

## 2026-08-11 (late) — flex-line cleanup, and the cycle closed clean

**Completed.** Retired the 7 stale flex lines the new `+In` check surfaced (decks 8, 14,
26, 26a ×3, 50), converting each to a `#~ note:` record rather than deleting it. Three
distinct cases, all now labelled in the files: the add landed from a DIFFERENT slot
(8/14/50, so both cards are in the 60); a genuine DUPLICATE line pair (26a, Invasion
Submersible, written twice and invisible until the +In half was checked); and one that
REVERSED rather than went stale (26a Fin Fang Foom — the line argued for excluding it and
PASS 3 added it anyway).

**check_all now reports ZERO soft warnings** — every staleness sweep is at zero:
rationale, flex (both halves), header card-names, and the new `#~ note:` figures.

**Decided AGAINST** (do not re-propose without new information):
- Deleting the retired flex lines outright. The measured reasoning in them is the
  valuable part; a `#~ note:` keeps it without proposing a change.

**Trap re-confirmed.** `parse_flex` splits on `|`, so a `#~ note:` containing a pipe is
re-read as -Out/+In fields. This bit the deck 28 note earlier the same day and was
avoided deliberately here.

**Where I left off.** All work committed and pushed; branch is 1 commit ahead of main
(PR #119 merged). See `.cycle/NEXT-SESSION.md` §4a-bis for what this session changed and
§4b for the pick-up shortlist — items 1 (tracker export) and 2 (deck 19's letter) are
unchanged and still first.

## 2026-08-14 — match-log ergonomics (broad-implement 1–4)

**Context.** Two `Player.log` ingests this session (13 → 15 matches) surfaced four
workflow problems, all found by DOING the ingest rather than by reading the code. The
review that produced them is in the chat; the block is
`.cycle/blocks/2026-08-match-log-ergonomics-broad-implement.md`.

**Completed.** All four, plus one enabling fix:
1. `parse_matches.py` prints the W/L evidence (`[my team 1 · winner 1]`) and `by
   concede` / `by game` per new match. G-52 — the surface deciding W/L now shows what it
   decided from, which is how the first 15 matches were checked (by hand, one at a time).
2. New `Ended By` column carrying Game/Concede. `Reason` (`matchCompletedReason`) read
   `Success` on all 15 rows — a column carrying zero bits — while the field that varies
   was discarded. matches.csv migrated + 6 rows backfilled from retained logs.
2b. `_is_own_earlier_schema` generalized. It hard-coded ONE remembered header, so the
   next added column would have made the guard refuse its own migration write.
3. Name-prefix attribution now DISCLOSES the repo deck's name instead of gating on it.
4. Both extraction recipes (+ C-12's copy) gained a `sed` stage dropping the card arrays.

**Decided AGAINST** (do not re-propose without new information):
- **A name-AGREEMENT gate on the prefix route.** This was finding 3 as specified, and it
  is refuted by measurement: of the 22 `#: arena:` headers on the roster — every one a
  CORRECT mapping — 8 DISAGREE with the repo name. "49 Big Draco" is Scaleforge, "58
  Treasure Planet" is Gold Standard, "45 The Exiles" is Exile Dividend. The Arena names
  are flavour names. A gate would block a correct attribution 36% of the time (the G-07
  saturation shape). Disclosure was shipped instead.
- **Cross-checking Arena's `Format` attribute against `#: format:`.** Deck 15 reports
  Alchemy in Arena against Standard in the repo, which looks like drift and is not:
  `deck.py legal 15` passes clean, the deck sits in the client's Alchemy slot, and
  Standard is a subset. The check fires on every such deck.
- **Slimming inside `snapshot.sh`.** It would put two forms of the same line in the
  rolling archive and defeat its own `awk '!seen[$0]++'` dedupe. Slim at PASTE time.

**Worth knowing.** Deck 15's 2–0 is two opponent CONCEDES — visible only because of
fix 2, and the kind of thing that would otherwise read as a deck performing well.

**Where I left off.** 1299 tests green (+14), `check_all` all invariants hold, zero soft
warnings, `check_docs` OK, `check_commands` OK. Regression Scenario 9 walked against the
real log (rename leg NOT APPLICABLE — needs the Arena client). Remaining doc drift:
CLAUDE.md G-57 / docs/gotchas.md [G-57] still describe the old column set — that is the
`/sync-docs` follow-up. The record is at 15 matches; no per-deck row is near the n=20
floor, and at 106 decks it will not get there — an AGGREGATE read is the open idea.

## 2026-08-15 — HOB ingest, four swaps, five flex lines

**Completed.** 17 opened cards ingested (crafted/opened route, 1 each, all new — library
2254 → 2275). Four swaps applied and committed: 39 −The Last Agni Kai +Chainsaw · 29a
−Bombard +The Mountain-king's Return · 54a −Loki Laufeyson +Bilbo, Thief in the Night ·
19 −Dazzling Denial +Bard, King of Dale. Five flex lines parked the remaining graded fits
(55, 42a, 37, 37a, 37b).

**Deck 19's re-grade closed.** Open since 2026-08-09 as "possibly under-graded, floor A
vs letter B". The swap moved interaction 5 → 4 and card advantage 2 → 3; floor is now B
and matches. Recorded in the deck's own `#: tier:` prose with the caveat that interaction
4 is the number to watch.

**Two names needed correcting before the ingest would parse**, both worth remembering
because the failure is silent: "Misty mountain raider" → Misty Mountain**s** Raider
(plural), and "Down, down to goblin-" was truncated. `deck.py resolve` refused the first
rather than guessing, which is the behaviour to trust.

**Decided AGAINST** (do not re-propose without new information):
- **Bolg of the North into deck 58** despite it scoring 86 there against 53 in deck 55.
  Bolg wants CREATURE sacrifice fodder; 58's 27 token-makers are mostly Treasures, while
  55 mints 16 sources of attacking creature tokens. Went to 55's flex.
- **Cutting The Ten Rings from deck 43** for Bard. `cuts` ranks it 4th and is wrong — 43's
  own `#: archetype:` names it as one of three no-max-hand-size pieces, and it combos with
  Bard directly (refills to ten each end step, Bard doubles each draw).
- **Cutting Deadly Precision (42a) or Shadow of the Goblin (54a)** — both carry the
  `⚡cost-as-upside HERE` flag, which is the engine, not a drawback.
- **Cutting Super-Soldier Serum (39) or Team Avatar (55)** — both `⌁scales w/` and graded
  at their FLOOR, so their printed numbers understate them in those decks.

**Where I left off.** All work committed and pushed. `check_all` all invariants hold (7
warnings, all K-11 vanilla-creature blanks — the expected baseline). Dashboard rebuilt.
PR #127 merged; the ingest/swap/flex work is a NEW change on the same branch and needs
its own PR.


## 2026-08-22 — tooling findings from drafting decks 76 (Spirit Call) and 77 (Bottomless)

**ALL SIX IMPLEMENTED 2026-08-22** via /broad-implement — see
`.cycle/blocks/2026-08-draft-tooling-dd1-6-broad-implement.md` for the full summary.
DD-1's Llanowar premise was OVERTURNED under measurement (the FDN printing was never
owned; the real flaw was last-library-row arbitrariness, fixed as owned∩pool > owned >
pool). Follow-ons recorded in the block: --within for query/wishlist, a --prefer-pool
resolve mode, and the variant-directory rule's coupling to the current convention.
Original findings, kept for the record:

- **DD-1 `resolve` printing choice ignores the library and Standard.** Llanowar
  Elves resolved to (M19) 314 while the owned, Standard printing (FDN) 227 sits in
  the library (deck 31 uses it). Preference order should be: owned printing >
  format-legal printing > anything.
- **DD-2 No gate verifies a deck file's printings against `resolve`.** Eleven
  hand-written land printings across the two drafts were wrong (7 in 76, 4 in 77) —
  real sets, wrong collector numbers, i.e. exactly G-65's SOFT-warning class that
  ships silently. Caught only by a manual `diff` against resolver output. A
  `resolve --check <deckfile>` mode (or piping resolver output into the file as
  the skill intends) would close it.
- **DD-3 `targets` gate-pattern hole, G-66/G-67 shape.** Dawnhand Eulogist's "if
  there is an Elf card in your graveyard" gate is INVISIBLE to `deck.py targets 77`
  (0 Elves in deck — a dead rider, reported by nothing), while the same shape on
  Dragonfly Swarm ("Lesson card in your graveyard") WAS caught in deck 76. The
  card-type-in-yard pattern coverage is inconsistent.
- **DD-4 `pool.py --color` cannot ask the draft question.** `color_matches` is
  documented SUPERSET semantics (identity CONTAINS the filter), so `--color WRG`
  returns 5-color cards and there is no way to ask "castable within Naya"
  (identity SUBSET). Both drafts needed raw-Python subset loops for the survey the
  /draft-deck skill's Stage 1 prescribes. A `--within` flag is the fix; the
  existing semantics are correct for their own question and should stay.
- **DD-5 `similar`'s ⚠-closest headline picked 51a (93%, 2 shared cards) over the
  true neighbour 64 (88%, 9 shared cards)** for deck 77 — the documented G-47
  theme-vs-cards divergence; the shared-cards column did surface 64. Not a bug;
  noted because the headline steers the distinctiveness read.
- **DD-6 duplicate deck-id silence** (from the adjacent 73a incident): two files
  can claim one deck id — `find_deck` picks one silently and no gate objects. A
  hard INV-04-class duplicate-id check would have stopped the near-duplicate 73a.

## 2026-08-24 — /sync-docs pass (docs only; DD-1..DD-6 + G-75 already implemented)

Four drift checks run against the tree. **Confirmed accurate, no edit:** 14
`check_*.py` files = 13 gates + `check_all.py`; 30 test files + conftest; matches.csv
at 58 rows / 55 attributed / 23 decks; three live `.cycle/*-analysis.md` working docs.

**Stale, fixed:**
- CLAUDE.md `[C-01]` said **SIX** further soft roster sweeps — the G-75
  dead-library-search sweep added this cycle made it seven, and an undercount in the
  gate inventory is the shape that lets a sweep exist unreached (G-53).
- CLAUDE.md **INV-04** described only malformed lines + `(SET)` existence; DD-6 added
  two HARD error classes (duplicate deck id, variant-shaped top-level `decks/` dir)
  that the invariant text did not mention. An invariant nobody can read from the
  library is enforced by accident.
- README documented neither `pool.py --within` (DD-4) nor `deck.py resolve --check`
  (DD-2) — the two new flags a from-scratch draft is now supposed to route through,
  so /draft-deck mandated a step the user docs did not describe. `--within` gets the
  superset-vs-subset explanation, because reaching for `--color` on a multicolour
  survey is the actual failure mode.
- README's soft-warning inventory and printing-validation paragraph gained the
  dead-library-search sweep and the duplicate-id/variant-dir rules.
- `docs/systems-map.md` draft table gained steps 1b (`pool.py --within`) and 3b
  (`resolve --check`).
- decks/31-pox: two `#~` prose figures quoted **card-adv 2** against a live 5 (one
  flagged by the G-04 sweep, one not — the unflagged twin sat in a `#~ note:` line
  that reads present-tense). Both re-dated as history rather than deleted.

Dashboard rebuilt (the deck-31 edit staled the committed snapshot).

**Where I left off:** docs in sync; check_all green (soft: 4 accepted dead searches).

## 2026-08-24 — session-hole broad-implement (H-1, H-2; H-3 declined)

Three tooling holes surfaced during the deck 43 work; two fixed, one declined.

- **H-1 `swap --section`.** G-05's section-mismatch advisory could only be acted on by
  hand-editing a deck line, which G-65 forbids — and doing it four times in one session
  invented two collector numbers. The flag moves the line verbatim inside the same
  write and refuses an absent/ambiguous header before writing. G-77.
- **H-2 sharing-claim carve-out.** The citation audit suppressed "only FIVE nonland
  cards are shared (…)" as a cross-deck comparison, when a sharing claim asserts the
  card is in THIS deck. G-78. **It did not catch the case that started it** — that was
  `_RATIONALE_MIN_LEN = 9`, measured and declined (see the block).
- **Three REAL stale citations found and fixed** along the way: deck 43 still listed
  Wolfbat as a live cluster member after cutting it, and deck 42a cited Ahriman twice
  as an active engine piece without running it.
- **H-3 declined:** the G-27 same-clause requirement cost three rewrites this session,
  but that is the rule working as designed. Loosening it trades a visible cost for a
  silent one (G-26).

Preceding commit in the same session added G-76 (state gates: report the FREE end, not
just the dead one) after the Lake-town Toymaker misread.

**Where I left off:** all green — 1423 tests, check_all clean. /sync-docs next, then PR.

## 2026-08-24 — /targeted-audit + /targeted-implement: Ingest & Enrich (A1–A5)

The TRK question from the handoff turned out to be a real, currently-firing bug with a
three-step blast radius, all fixed:

- **Root (A1):** Scryfall indexes spoiled cards immediately and `unique=cards` returns the
  NEWEST printing, so an unreleased set's reprint became the only printing the pool held.
  `build_pool`'s defaults now carry `date<=now` — the literal token, because a formatted
  date would defeat the `stamp_query == query` freshness reuse and refetch daily.
  Rebuilt 16,067 → 15,973.
- **Laundered into ownership (A2):** two library rows recorded TRK because a deck line
  round-tripped through an Arena export. They outlived the pool fix, since
  `_printing_index` prefers an owned printing. Corrected via `lib.write_rows`.
- **Repair (A3):** new `resolve --fix <deck> --apply`. `--check` reported these and its
  only remedy was a hand edit — G-77's exact hazard, at 109 lines. 64 card lines rewritten
  across 28 decks; 0 TRK references remain; all 116 decks pass strict `resolve --check`.
- **Backstop (A4):** a POOL-level `check_all` soft sweep, not a flag threaded through five
  recommenders — the exposure is a property of the file, and report-only means no
  re-ranking and no K-12 diff.

Recorded as **G-79**. Residual: `Released` is still read only for rotation elsewhere, so a
custom-`--query` pool re-opens it; the sweep is what tells you.

**The one thing the repo still cannot answer:** whether Arena accepts the repaired lines.
Paste-test deck 76.

**Where I left off:** all green, 1436 tests. Next in the recommended audit sequence is
Analysis, then Presentation (which holds the biggest untested surface: app.py's Flask
tests skip here, and build_dashboard.py has no dedicated test file).

## 2026-08-24 — /targeted-audit + /targeted-implement: Analysis (B1–B4)

Analysis is the most hardened subsystem in the repo — a 1,740-combination crash sweep (15
commands × 116 decks) found zero exceptions, and the mechanical scans for this project's
own documented bug shapes (falsy-zero `or`, blanket excepts, tier_band purity, G-70's
single definition, G-01 keys, G-63 DFC fronts, G-71 memo copies) all came back clean.
Three findings, all now fixed:

- **B1 — `tier --to` proposed a cut that undid its own gap.** Fillers were paired with
  cuts by positional `zip`, blind to what the cut does. 3 of 11 plans were self-defeating;
  deck 43's was hit live. Now skips a cut feeding the add's own axis. Plans reaching the A
  floor: 8 → 10 of 11. The 2 remaining ⚠ are CROSS-axis trades and correct.
- **B3 — `check_all` calls no `cmd_*` at all**, which CLAUDE.md and cycle-config both
  claimed for a year. The untested surface is the whole command layer, not just argparse
  — and B1's bug lived exactly there.
- **B2 — CLAUDE.md's measured figures drift with nothing checking them.** 6 of 10 sampled
  claims were stale. New SOFT `figure_drift` check in check_docs (a dead regex is itself
  reported), and the six corrected.

**Where I left off:** all green, 1443 tests. Presentation is the last unaudited subsystem
and holds the biggest untested surface.

## 2026-08-24 — /broad-implement: the cmd_* command layer

The Analysis audit's follow-on. `check_all` reaches ZERO `cmd_*` (F3), and `test_cli.py`
only proved entry points START — so everything the command functions do at RENDER time
was ungated, which is exactly where B1's self-cancelling tune plan lived.

Added a command-output layer to `tests/test_cli.py`: every subcommand run for real,
asserting no traceback, a clean exit and OUTPUT. Plus a tune-plan output contract that
catches B1 at the CLI level. `_ARGS` is exhaustive — a new subcommand with no invocation
FAILS rather than being skipped (G-53's discipline).

Two things the new layer found immediately, both my test data rather than code: `diff`
was given a variant (`1a`) that does not exist, and `sync` an empty pipe. Both commands
were behaving correctly. `sync` now gets a real `arena` export via stdin, so it exercises
matching instead of its empty-input guard.

Also corrected test_cli.py's own docstring, which repeated the stale "calls cmd_*
directly" claim — a test double encoding the old understanding of the gap it covers.

**Where I left off:** all green, 1449 tests. Presentation is the last unaudited subsystem.

## 2026-08-24 — /targeted-audit + /targeted-implement: Presentation & Interface (C1–C5)

The subsystem's CODE was in better shape than its COVERAGE — no security defect and no
live logic bug in app.py (loopback default, rebinding guard, CSRF origin check, escaped
reflection, serialized mutations, atomic writes), pages.yml correct, build_dashboard
reusing deck.py primitives rather than re-deriving. Four findings, all coverage-shaped:

- **C1 (High, live):** `test_app_editor.py` importorskips Flask, and CI installed only
  `requirements-dev.txt` — so the editor's SIX write-safety pins on the 1,035 lines that
  write card-library.csv skipped on every push and PR. Verified they pass with Flask
  first, then made CI install it, then closed the CLASS: `PYTEST_NO_SKIPS=1` turns any
  skip into a failure in CI only. Suite now 1462 passed / ZERO skipped.
- **C2/C3:** INV-03's exists-but-gutted check covered gallery.html and not dashboard.html
  — the fix was already written generically and the second file was never added.
- **C4:** the Pages deploy never looked at the page it published. **My first version of
  that check would have failed every deploy** (backslash in an f-string expression,
  SyntaxError pre-3.12) — caught only because I extracted the step and ran it.
- **C5:** the dashboard reimplements deck matching in JS; "change both or neither" was a
  comment, and it had already broken once (F-08). Now executed under Node against
  `match_paste`. Skips without Node, which C1's guard makes a CI failure.

**Where I left off:** all green, 1462 tests, zero skips. All seven subsystems now audited
this cycle except Data and Outcomes, both judged low-yield in the audit-order analysis.

## 2026-08-31 — /broad-implement: the tier under-grade guard, and mana in the early curve

Two of the three tooling holes the deck-59 session left open. Block:
`.cycle/blocks/2026-08-tier-guard-and-early-drops-broad-implement.md`.

- **The under-grade suppression was nagging 7 of the 10 decks it flagged.**
  `_BELOW_FLOOR_ARGUMENT` spelled the RUBRIC's vocabulary while the roster writes its own
  held-by idiom ("Held at B, not A, by…", "Residual cap:", "WHAT CAPS IT IS…", a weakness
  count against what a band allows). 70% false positives on a standing warning is the
  G-07 saturation shape. Widened — and the OVERRIDE is what makes it safe: decks 7, 19
  and 23 argue the cap AND defer the call in the same block, so a rationale that says
  "pending a human re-grade" still gets the nudge. 10 → 3, every flip one-directional.
- **`early_drops` counted a mana dork as a cheap threat.** It misled ME, in chat, on deck
  59 ("nine early drops" — four tap for mana), and one layer down `_clock_score` read the
  count whole, so a ramp deck on `#: plan: aggro` would have collected full clock credit
  for a board that does nothing. Split off the card TEXT; K-14 diff **0 of 114 bands**.
  Six decks read mana-dense — deck 17 is 12 early drops of which SIX are mana.
- **`#: notes:` staleness: BUILT, MEASURED, REVERTED.** 81 roster hits at ~45% precision,
  and neither variant catches the motivating case — deck 59's pre-fix clause named the
  cut card ~45 chars from a change-cue about a DIFFERENT card. The suppressions that make
  the tier/archetype scan trustworthy are what blind it in a build log. Numbers in [G-27];
  do not re-derive them, and treat them as the bar for a future attempt.

**Decided AGAINST (do not re-propose without new evidence):** scanning `#: notes:` for
stale card citations. **Left open for a HUMAN, not a tool:** decks 7, 19 and 23 are still
flagged possibly under-graded because their own rationales ask to be — each needs the
tiering call it defers.

**Where I left off:** all green — full pytest exit 0, `check_all` all invariants hold (the
two pre-existing soft warnings: stale committed dashboard, four known dead searches),
check_patterns 288 live, check_docs OK.

## 2026-08-31 — Deck 59 crafts ingested; deck 28a takes two of the power-4 package

- **Ingest.** `reconcile_crafts.py` against an export built from deck 59's own
  resolver-verified lines (G-65 — no retyped printings). 12 names / 14 copies added,
  Savage Ventmaw and Ghalta pruned from the wishlist, no mana rows needed.
  `verify_ingest` 12/12. **Deck 59 preflight READY — fully owned.** None of the eight
  other decks referencing a reconciled card flipped to buildable.
- **The cross-deck finding.** The gate on these cards is "power 4 or greater", which
  `_TARGET_GATES` does not model (G-66's residual — it counts cards, not board states),
  so it had to be counted by hand. Deck 59 is 20 of 29 creatures; **deck 28a is 15 of 35
  and nothing else on the roster is above 8.** That killed the fit-115
  Outcaster Trailblazer → deck 67 row, which is theme overlap scoring a card whose value
  is a count (G-31).
- **Applied to 28a (2 of 4 proposed):** −Terrian, World Tyrant / +Roxanne, Starfall
  Savant and −Nurturing Bristleback / +Vaultborn Tyrant. Interaction 4→5, card advantage
  3→4, curve unchanged at 3.86, quality guard net improvement, preflight READY.
  **The metrics floor moved B→A**; the letter is held at B and the rewritten `#: tier:`
  block now defers the call, so the guard correctly nudges rather than suppressing.
- **NOT taken:** Super-Soldier Serum→Outcaster Trailblazer and Ragamuffin
  Raptor→Jolene. Still on the table; both would add card advantage. Also still true:
  Super-Soldier Serum's "attach any number of target Equipment" clause is DEAD — 28a
  runs zero Equipment, and no gate sees it (G-75 covers library searches, not attach).
- **Measured cost of the Terrian cut:** he was the deck's largest Dinosaur at power 9,
  so Triumphant Chomp's ceiling drops 9→7. Small, because that ceiling only applied on
  the turns a 38%-on-curve `{2}{G}{G}{G}` had actually resolved.

**Where I left off:** all green — `check_all` all invariants hold, `resolve --check` clean,
role baseline pruned 445→444 (G-69's acknowledge-last order).

## 2026-08-31 — /draft-deck 78 "Team Avatar" (Bant Ally tribal around Katara, the Fearless)

Answered "do I have an Ally deck" with NO, then built one. The finding that justified
it: **52 decks run Ally-typed creatures and none is an Ally deck** — the type is what
nearly every Avatar character is (127 in the pool), so a body count carries no
information. Deck 15 has 18 Ally bodies against ONE payoff; deck 16 is 15/2. Every one
of the roster's Ally payoffs was being played for a non-Ally reason (Great Divide Guide
as a rainbow fixer, Hakoda as a top-of-library caster), and FIVE owned payoffs sat in no
deck at all. G-59's inversion, exactly.

- **Built fully owned — zero craft targets, preflight READY.** 60 cards, 24 lands,
  interaction 8, card advantage 4, avg MV 3.03, early drops 14 (1 mana source).
  Metrics floor **A**; letter set to **B (PROVISIONAL)** with the argument stated.
- **The engine is a trigger DOUBLER, not an anthem pile.** Katara doubles triggered
  abilities of Allies only — South Pole Voyager draws on the second resolution, so with
  her out every Ally that enters draws a card. Earth Kingdom Jailer exiles two, The
  Earth King makes two 4/4 Bears, Toph earthbends 4 (which makes a 4/4 land creature,
  which then turns on The Earth King's attack trigger).
- **The manabase is the real cap and does not fix by shuffling sources.** Katara is
  {G}{W}{U} at ~51% on turn three; four configurations were measured (W/U/G at
  14/8/8, 13/9/8, 13/7/9, 13/8/8) and she moved 50.5–54.2% across all of them. 28 W
  pips against 10 G and 5 U in three colours is the structural cost, not the land mix.
- **`screen` on the 16-card rejected pile saturated at 100% KEY** and the tool said so.
  Grading from text instead: four candidates (First-Time Flyer, Guru Pathik, Master
  Pakku, Walltop Sentries) are gated on **Lesson cards**, of which this deck runs ZERO;
  Diligent Zookeeper scales with NON-Human creatures in a deck of Human Allies. None
  earned a slot. Katara, Water Tribe's Hope is the one real loss — {2}{W}{U}{U} on 8
  blue sources would have been the worst castability row in the deck.
- **Distinctness: 81% against deck 15, 15 shared nonland cards** — the shared half is
  the generically-good white Avatar Allies; all ten engine pieces are unique to 78.
  Copies are fungible so the overlap costs nothing, but it is the honest caveat.
- Three cards baselined as zero-role (Katara herself, Kyoshi Warriors, Jeong Jeong's
  Deserters). A trigger-doubler has no role bucket — that is a TAXONOMY hole per G-67,
  not a pattern hole, so it was acknowledged rather than patched.

**Where I left off:** all green — `check_all` all invariants hold, `resolve --check` 49
lines clean, dashboard rebuilt.

---

## 2026-09-01 — broad-implement: three tooling flaws found while tuning deck 78

Three flaws surfaced during a long deck-78 tuning session and were fixed together.
Block: `.cycle/blocks/2026-09-role-verb-wishlist-target-deck-id-broad-implement.md`.

- **T-01 `_ROLE_PATTERNS` verb + templating hole (G-67).** `Allies at Last` says "each
  DEAL damage", the three damage-equal-to patterns all said "dealS damage" — zero
  interaction. Measuring the verb fix surfaced the bigger half: `to ANOTHER target
  creature`, which the TARGET-FIRST sibling pattern three lines below had always handled.
  5 cards → **15**, zero false positives across the pool. K-12 diff: 4 decks moved
  interaction (28a 5→6, 28 7→8, 72 7→8, 78 8→9), **0 tier floors**.
- **T-02 `wishlist.py --add` dropped `--target`/`--note` (new G-82).** Silent no-op —
  reported success, wrote blanks. `/add-wishlist`'s own Stage 2 named setting the Target
  as a step no flag performed. Now stamped on the rows that run adds only, with an
  unknown deck id refused before any Scryfall work.
- **T-03 zero-padded deck ids rejected (new G-82).** `deck.py stats 06` failed for
  `decks/06-dead-or-alive/`. `_norm_deck_id` on both sides of `find_deck`; the variant
  branch normalized too (latent: `06a-….txt` would have carried id `06a`); **INV-04's
  duplicate-id gate re-keyed to the same normalization** so it can still see the
  collision.

**Decisions worth not re-litigating:**
- The `#: tier:` prose of deck 78 ARGUED the T-01 hole as its reason for under-reading.
  Closing the hole made that sentence false; it was rewritten as history with the fix
  date. A model change stales a rationale exactly as a swap does — run
  `tier --audit-rationale` after a pattern edit, not just after a deck edit.
- `suggest-homes` rating 14 decks KEY for Pinnacle Starcage was NOT treated as a bug —
  it is G-31's documented saturation for a structurally-valued card. Narrowing it is a
  scoring change that re-ranks every card; declined.
- One mutant survived the first pass (the stored-id half of `find_deck`), because
  `discover_decks` already canonicalizes core ids. Covered with a monkeypatched-discovery
  test rather than dropped. **A test written against the live roster only covers the
  paths the roster happens to use.**

**Deck 78 (Team Avatar) state:** interaction 9, card advantage 3, protection 4, avg MV
3.28, floor A, claimed B (PROVISIONAL), preflight READY, 5 craft targets. Flex block holds
Katara Water Tribe's Hope (parked on castability — 43% on curve at 8 blue sources), Mister
Fantastic and Orcrist. **Open with the user:** `−Sheriff of Safe Passage / +Ojer Taq` and
`−Kyoshi Warriors / +Byrke` were measured and offered; no decision yet.

**Where I left off:** all green — `check_all` all invariants hold, full pytest suite
passes, `check_docs`/`check_patterns`/`check_commands` OK, dashboard rebuilt.

---

## 2026-09-02 — broad-implement: granted keywords + the manabase figure axis

Two holes found while tuning decks 78 and 27. Block:
`.cycle/blocks/2026-09-granted-keywords-and-manabase-figures-broad-implement.md`.

- **H1 `granted_keywords` was evergreen-only (G-80).** A card that HAS convoke was tagged,
  one that GIVES it was not. Five keywords added on two measured tests — already a live
  pool tag, and real granted instances. **`cascade` passed the first, failed the second,
  and was deliberately left out**; do not re-add it without granting cards to point at.
  55 pool cards newly tagged, **0 role counts and 0 tier floors moved**.
- **H2 `--audit-rationale` had no manabase axis (G-27).** Fixed by widening the LOOKUP
  (`_figure_lookup`) rather than adding a parallel scan, so every existing suppression is
  reused. It exposed a bigger hole: `_OTHER_DECK_RE` needs the word *deck*, but the
  prose's commoner idiom is the POSSESSIVE (`68a's 12 green sources`, 35 roster
  occurrences). `_other_deck_ids` reads both. Roster 4 flags → 3, all three real and
  re-grounded (decks 26, 40a, 68b).

**Decisions worth not re-litigating:**
- H3 was MEASURED and declined: 272 deck craft targets are absent from the 186-row
  wishlist, but the wishlist is curated and deck files include aspirational builds. The
  only real finding is the missing deck→wishlist direction of `--audit-targets`, which is
  a design call for the user, not a defect.
- The three-way duplication of the colour-source computation (`cmd_mana`,
  `cmd_consistency`, `deck_color_sources`) was noted and left alone — they agree today.

**Two process failures, both caught before shipping and both worth remembering:**
1. H1's first mutation run SURVIVED — the existing grant tests are shape/order tests that
   pass with the old list. **A green suite is not evidence a new behaviour is covered.**
2. Inserting test classes mid-file re-parented 16 methods of `TestClassifyRoles` into the
   new class. **Insert at a class boundary, never before an arbitrary method.**
3. Related, from the scan that produced these findings: TWO first-pass measurements were
   confidently wrong from broken joins (card-pool.csv has no Mana Cost column;
   `deck_color_sources` wants `load_card_meta()`, not the deck's `#:` header meta). Both
   read as findings, not bugs. **Sanity-check a sweep against a value you already know.**

**Where I left off:** all green — full pytest suite passes, `check_all` all invariants
hold, `check_patterns`/`check_commands`/`check_docs`/`check_roles` OK, dashboard rebuilt.


---

## 2026-09-02 (later) — first matches logged, deck 40a renamed, pile doc closed

Three small pieces of housekeeping, one of which turned up a real find.

**Ten Arena matches ingested** (`parse_matches.py --apply`), 72 -> 82 rows. **Deck 78 went
5-2 in its first seven games ever** — the deck was built and tuned in the same two days, so
this is the outcome loop closing on work that had none. Deck 59 went 2-1. Per G-57 no
per-deck rate is readable (best row n=8 against the 20-match floor); pooled is 44-38, 54%,
95% CI 43-64%. The run also wrote deck 78's first `#: arena:` header — attribution had been
resolving through the leading-number `name prefix` guess, and the GUID now pins it.

**Deck 40a adopted Arena's name**, `Exponential Drive` -> `Paradox Drive — ParadoXponential`,
with deck 40's `#: archetype:` citation re-pointed and the file renamed
`40a-exponential-drive.txt` -> `40a-paradoxponential.txt` (the `19b-gw-chocobo.txt` /
`51-unlocked` convention). One consequence CHECKED rather than assumed: the rationale audit
masks a roster deck name only when it is not a substring of THIS deck's own name (G-27's
26a case), so 40a's name now containing "Paradox Drive" means that name stops masking inside
40a's prose — a TIGHTENING. Audits clean on 40 and 40a before and after, roster sweep gained
no flag. Also learned in passing: `_other_deck_ids` returns empty for a bare `40a` with no
literal word *deck*, so it was the roster-NAME mask carrying that citation all along, in
both versions.

**THE FIND — a manabase swap can quietly cut a doubler's fodder.** Checking the pile doc's
deletion condition surfaced deck 78's `#: notes:` claiming Starfield Vocalist saw four
noncreature permanents, while naming two lands (Birnin Zana Plaza, Temple of Enlightenment)
that the SAME DAY's manabase rebuild had already removed. Worse than a name swap: both had
real enters triggers (gain 1 life; scry 1) and their replacements Gathering Place and Urban
Retreat have no triggered ability at all — only mana and activated ones — so the true count
is TWO (Sheltered by Ghosts, and Overlord of the Mistmoors while impending). The trade was
still right (two cantrip-scale doubled triggers against G 8 -> 10 and hard taplands 4 -> 1)
but it was made without seeing the cost. **No gate catches this and that is deliberate**:
G-27 keeps `#: notes:` out of the staleness scan because a build log may legitimately name
an absent card. Corrected in the deck file with the reasoning kept.

**`.cycle/team-avatar-pile-analysis.md` deleted**, its contract satisfied — the swaps landed
and its findings are in deck 78's 57 `#: notes:` lines.

**Where I left off:** all green, and the day's eight commits merged to `main` as PR #162
(a `/sync-docs` pass went in with them: G-42 gained the manabase instance, G-27 the
rename-is-a-suppression-change note, G-80 the four-becomes-five margin, and three README
figures were corrected against live data).


## 2026-09-02 — broad-scan #8, batch 1 (BS8-01..06) — broad-implement

Completed: BS8-01 (text-derived colour sources, one implementation `deck_source_profile`
behind mana/consistency/deck_color_sources/pip flags/rationale figures), BS8-02
(`suggest --lands` + `_land_value` on the same reader), BS8-03 (watermark excludes
`manual-` rows), BS8-04 (`pool_format_key`: Brawl→standard, Historic Brawl→brawl on every
legality/recommender site), BS8-05 (fillers read printed cost via `_filler_castable`),
BS8-06 (`TIER_FLOOR_REQ` re-derived to A (7,11) / B (4,7); `tier_band` and
`check_tier` read the one table; `tier_floor_spread` soft warning in check_all).
Block: `.cycle/blocks/2026-09-broad-scan-8-bs8-01-06-broad-implement.md`.

Decisions: an EXTRA-COST any-colour land ("{1},{T}: Add one mana of any color") COUNTS
as a source and is labelled; spend-only mana does NOT count and is listed. The scan's
"seven unconditional in 21a" was wrong (one free, six extra-cost, two restricted).
Thresholds chosen at the roster median (A) and 10th percentile (B): floor spread
64 A / 43 B / 8 C, zero ≥2-band mismatches.

Not finished from the scan: everything BS8-07 onward (prioritised batch plan given in
chat at the end of this session; the full report is the scan's attachment).

Where I left off: batch 1 committed and pushed on `claude/broad-scan-6kxevb`; gates green
(one expected G-75 soft warning); full pytest green. Next: the user picks batch 2.

## 2026-09-02 — broad-scan #8, batch 2 (role classifier) — broad-implement

Completed: BS8-27/30/10/11/29/28/13 — reminder text stripped in `_norm_role_text`, blink
and graveyard-hate guards on targeted removal, scoped Sweeper, strict Reanimation,
self-discount and self-pump exclusions, ~150 verified interaction/counter/CA misses, loot
shapes at equal counts. 45 decks change a count; floor spread 63 A / 43 B / 9 C, zero
≥2-band mismatches. 35 prose figures in 22 deck files re-numbered mechanically — the
ARGUMENTS around them need a human read (block lists it). Baselines acknowledged as a
deliberate bulk pass (119 new zero-role cards, sampled). Block:
`.cycle/blocks/2026-09-broad-scan-8-batch2-roles-broad-implement.md`.

Where I left off: batch 2 committed; batch 3 (green-when-red / red-when-green) next.

## 2026-09-02 — broad-scan #8, batch 3 (green-when-red / red-when-green) — broad-implement

Completed: BS8-08/09/19/18/34/35/42/07 — verify_ingest exit gate + stored-spelling key +
Arena About block; /add-deck runs `make refresh`; editor deck save runs the gate's two
INV-04 checks; CSV save carries a `lib_token`; INV-01b (library set codes exist in the
pool) hard in check_all; same-run phantom row; copymode on three app write paths;
collection-time skip hook. Block: `.cycle/blocks/2026-09-broad-scan-8-batch3-gates-broad-implement.md`.

Where I left off: batches 1–3 committed and pushed on `claude/broad-scan-6kxevb`; gates
green; docs synced for batches 1 and 3 (batch 2's G-67/K-09/K-12 long-form notes and the
README items in the batch-2/3 blocks are still owed to `/sync-docs`). Next: the user
picks from batches 4–7 (rotation + recommender scope, tag model, interface, outcomes/
gates/docs hygiene) — plan in chat and in the scan report attachment.

## 2026-09-02 — broad-scan #8, re-grade pass + batches 4 and 5 — broad-implement

Re-grade: 41/42a/55b/70 held at B with corrected arguments (41 now argues from a C floor;
54/54a sit at a B floor; seven rationales cite the re-derived 7/11 thresholds).
Batch 4 (rotation + recommender scope): Standard-year rotation rule, one ⚠rot predicate
scoped to unowned Standard cards, cost-aware `Decks` breadth and wishlist castability,
slash-form colour-source figures, normalized ids everywhere, wishlist state/STRONG fixes.
Batch 5 (tag model): reminder/quote-stripped `sacrifice`/`removal`, strict `reanimator`,
`ramp` off landfall/convoke, `spellslinger` noncreature; tribes token-clause rule;
strict-upgrade P/T; lib_type gate words. Pool re-derived (network), library merged.
Blocks: `.cycle/blocks/2026-09-broad-scan-8-batch4-*.md`, `…-batch5-*.md`.

Where I left off: all of broad-scan #8 batches 1–5 on `claude/broad-scan-6kxevb`, gates
green. Remaining from the scan: batch 6 (interface), batch 7 (outcomes/gates/docs
hygiene), the completeness gaps, and the library tag-prune follow-on.

## 2026-09-03 — broad-scan #8, batches 6 and 7 — broad-implement

Batch 6 (interface): shortcuts no longer fire in a `<select>`; the dashboard's JS matcher
carries the TRUNCATED flag and labels a draw `D`; a first-paint theme stamp plus a
build-time `prefers-color-scheme` fallback copied from the template's own light blocks;
syncLive stores before it claims success; palette options live in a listbox and both
overlays are named; the section collapse control is a real button inside the heading; the
deck editor guards unsaved changes.

Batch 7 (outcomes/gates/docs): `--deck` validated; `figure_drift` wired into check_all as a
soft warning and its baseline figure measures entries; test_cli derives its deck, cards and
section from the live roster; check_commands now gates Makefile TARGETS (it fired on
`make postedit`, which the shared commit tail now runs); the ingest/add-cards loop, the
pile-analysis identity-castability trap and roster-review's missing commit step fixed;
the gate count is thirteen everywhere and is now radar-held; systems-map re-measured.

Block: `.cycle/blocks/2026-09-broad-scan-8-batch6-7-interface-gates-broad-implement.md`.

Where I left off: broad-scan #8 batches 1–7 all landed on `claude/broad-scan-6kxevb`;
gates green (full suite, check_all with the one expected G-75 warning). Remaining: the
five Low interface items (P-09..P-13), the batch-5 tag-prune follow-on, the operator
visual checks (Scenarios 5, 7, 12–18), and the completeness gaps (tracker export through
import_collection, a play-next surface, `standardbrawl` in the pool).

## 2026-09-04 — deck 57 tune, then P1/P2 of the holes it surfaced

**Deck 57 (Tempest)** took six tuning passes and 20 card changes plus a rebuilt manabase.
The tune itself is recorded in the deck's own `#: tier:` block; what matters here is that
it surfaced six tooling holes, written up in
`.cycle/blocks/2026-09-04-deck-57-tune-findings.md`.

**Implemented this session (P1, P2)** — see
`.cycle/blocks/2026-09-04-land-breadth-tapland-broad-implement.md` for the verbatim block.
- P1: `wishlist._land_value` now credits colour breadth above two
  (`_LAND_BREADTH_PER_COLOR` 0.75, cap 1.5). Re-ranks the #1 land pick in 22 of 115 decks,
  measured; the constant is the dial if that reads wrong in use.
- P2: `_TAPLAND_COND_RE` now catches shocklands, and `suggest_lands`' duplicate
  `cond_tapped` test was routed through it so the two surfaces cannot disagree.

**Decided AGAINST, with reasons — do not re-propose without new evidence.**
A 1-3 "limited / versatile" scale for the role-count buckets (interaction, card advantage,
…) was proposed by the user and declined. It changes the UNITS of the only two terms
`tier_band` reads; `TIER_FLOOR_REQ` would need re-deriving again (it already was, BS8-06),
and **110 of 117 deck files cite interaction/card-advantage figures in `#: tier:` prose**,
so every one goes stale in a single commit. The classifier is also the weak link, not the
granularity — **560 of 1882 roster cards (30%) score ZERO roles**. The agreed alternative
is the G-81 pattern: an orthogonal REPORT-ONLY split
(`card advantage 6 (1 repeatable, 5 one-shot)`) with the bare int still feeding
`tier_band`. That is P3 and is NOT built.

**Still open:** P3 (the split above), P4 (the rationale audit cannot see an existential
prose claim about the POOL — "no untapped dual exists" was false and load-bearing), P5
(`#~` swap-line rationale sits outside `note_figure_staleness`), plus the `match`-term
follow-on in the implementation block.

**Docs synced 2026-09-04** — G-35/G-37 current, deck 57's tapland note re-grounded (it was
ONE note, not the three I had claimed). See
`.cycle/blocks/2026-09-04-followon-and-docs-broad-implement.md`.

**`lib.land_production`'s `free` set is FIXED (2026-09-04)** — it had meant four things:
choose-ONCE-on-entry (7 lands, now the `chosen` key: counted for ACCESS, denied BREADTH),
transform-gated, GRANTED to other permanents (Forgotten Monument, found during the fix) and
an extra non-mana TAP cost. Ten lands read as five-colour sources. #1 land pick moves in
8 of 115 decks; colour source counts unchanged because no roster deck runs any of the ten.
See `.cycle/blocks/2026-09-04-land-production-primitive-broad-implement.md`.

**THE `match` FOLLOW-ON IS STILL BLOCKED and stays reverted** — re-tested on the corrected
primitive, still **88 of 115** decks change their #1 pick. New cause, identified: the model
cannot see an ENTRY CONDITION, so Command Bridge ("sacrifice it unless you tap an untapped
permanent") reads as a clean untapped any-colour land. Solve that first.

**SHOCKLAND RESIDUAL FIXED** — `lib.tapland_kind` is now the ONE tapping predicate, with
all three consumers routed through it (the regexes moved from deck.py to lib.py because
wishlist cannot import deck). "shock" is separated from "conditional": payable AT WILL
earns the untapped premium, board-state stays conservative.

**P3 and P4 DONE (report-only).** `card_advantage_split` renders
`card advantage 6 (4 repeatable, 2 one-shot)` in `stats`; `existential_pool_claims` shows
in `tier --audit-rationale`. **P4 is deliberately NOT in check_all** — 4 real of 5 roster
hits, and a standing warning at that precision is the G-07 shape. The 1-3 quality SCALE
was DECLINED with reasons recorded in docs/gotchas.md under K-12.

**Where I left off.** All committed on `claude/broad-scan-6kxevb`. Still open: the `match`
follow-on (blocked on the entry-condition gap — Command Bridge) and P5.


## 2026-09-06 — tooling batch T-1..T-4 (per-deck rotation, cheat-cost advisory, land rider tie-break, scratch-by-path)
See `.cycle/blocks/2026-09-06-tooling-batch-rotation-cheatcost-lands-path-broad-implement.md`.
All four are report-only or read-only: no score term, no writer, no tier floor moved (pinned by
tests). The check_patterns completeness gate caught both new pattern sets unregistered — the
gate working as designed. Decided AGAINST: an additive rider nudge in `suggest --lands` (the
smallest fixing step is 0.1, any nudge crosses it — it is a sort-key tie-break instead) and an
"effective MV" term for cheat-cost bodies (would re-grade the roster; G-60 discipline).

**Where I left off.** Committed on `claude/broad-scan-6kxevb`. Still open from the same day:
pile §5.7 items 1/2/5 (role-pattern holes, damage-doubler axis, state gates — need a K-14 floor
diff), the taxonomy decisions (Equipment / tap-down / copy), 56's tier letter (A vs B, user's
call), the 56c decision, and deleting `.cycle/56-tall-pile-analysis.md` once those settle.


## 2026-09-06 (later) — role-pattern holes A-5/A-6 + cheat-cost follow-ons F-1..F-3
See `.cycle/blocks/2026-09-06-role-holes-cheatcost-followons-broad-implement.md`.
K-14 measured: 0 of 114 floor bands moved, 8 decks gained reach, 22 cards left the zero-role
baseline (every unnamed one read and confirmed). Decided AGAINST, again: an effective-MV TERM
in the vector (the advisory prints what the clock WOULD read instead), and a damage-doubler
AXIS (these cards now carry a role; the axis is the taxonomy decision still parked).

**Where I left off.** Committed on `claude/broad-scan-6kxevb`. Open: the taxonomy decisions
(Equipment / tap-down / copy-as-multiplier axis / damage-doubler axis), state gates (§5.7 item
5), 56's tier letter (user), 56c, deleting `.cycle/56-tall-pile-analysis.md` once settled, and
`/sync-docs` for G-30 / G-37 / G-56 / G-60 / G-67 (two batches' worth).


## 2026-09-06 (third batch) — damage-doubler axis, haste/attack-alone gates, granted costs, Equipment bucket
See `.cycle/blocks/2026-09-06-damage-axis-state-gates-equipment-broad-implement.md`.
0 of 114 floors moved (every batch today measured). The tap-down / neutralize "taxonomy
item" carried in the last two blocks was STALE — it was closed on 2026-08-19 inside the
Removal bucket with a permanence line (docs/gotchas.md); only Equipment was actually open,
and it is taken now as role credit. Decided: the damage axis feeds on NONCOMBAT damage text
(creatures+burn has a roster minimum of 11 and would saturate like `triggers`).

**Where I left off.** Committed on `claude/broad-scan-6kxevb`; `/sync-docs` next for the
three batches' CLAUDE.md updates, then PR + merge. Open after that: 56's tier letter (user),
56c, deleting `.cycle/56-tall-pile-analysis.md`, the copy-as-multiplier axis, the haste gate's
n=1 band.


## 2026-09-08 — 38a retired into 38
The user kept 38 over 38a. Three 38a-only cards earned slots in 38 (Sheltered by Ghosts for
Aettir and Priwen, Thunder Lasso for Trusty Boomerang, Shrike Force for Miner's Guidewing);
interaction 4→5 lifted 38's metrics floor C→B with the letter unchanged. Fireshrieker /
Dragonfire Blade / Quill-Blade Laureate / Dual-Sun Adepts / Momo stayed out (reasons in 38's
dated `#: notes:` line). `decks/38-armory/38a-armory-cloud.txt` deleted; 39's prose and the
Leyline Axe wishlist row re-pointed at 38; the prune-analysis row marked CUT. Roster 116 → 115.
Decided AGAINST cutting Weapons Vendor for Lasso — it is one of the deck's two counted
card-advantage cards, so Boomerang (the same tap effect, paid for) was the cut.

## 2026-09-08 (later) — deck 71 rebuilt for rotation and early defense
Seventeen swaps on deck 71 (see its dated `#: notes:` lines), the 38a retirement, and
the basic shift; every swap measured on a scratch copy before applying, audit current
after each. Decided AGAINST: a mana rock in Homesickness's slot (the deck's problem is
colour, which the land split fixes at no slot cost); Splatter Technique as a rare craft
once Artistic Process (owned) covered the sweep; Weapons Vendor as the Lasso cut in 38
(one of two counted card-advantage cards); Waterbender Ascension (needs four combat
connections in a deck whose creatures sit back). Open items are in NEXT-SESSION.md's
2026-09-08 stamp.

## 2026-09-08 (evening) — CI fix, cross-deck fit pass, sync-docs
PR #169 merged red (Tests): three unacknowledged zero-role cards from the deck-71 swaps;
PR #170 ran the postedit tail. Cross-deck pass on the 27 cards graded for deck 71: nine had a
genuine home; applied Outlaw Stitcher → 47 (for Guidelight Matrix) and School Daze → 43 (for
Chart a Course). A scripted `#: notes:` insert anchored on the first "#: protect:" substring
split a `#: tier:` sentence in both files; repaired, and G-68 now says to anchor on the real
header line. Docs synced: G-19 (CRLF wishlist), G-67 (Kitnap / Eluge holes), G-68, G-69.
