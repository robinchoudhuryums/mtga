<!-- status: DRAFTED deck=117 since=2026-12-12 -->
# Calix pile — analysis (TEMPORARY working doc)

**Status: DRAFTED as deck 117 (2026-12-12).** Delete once and the findings are folded into its `#: notes:`. A scratchpad, not a source of truth — decks/ are.

**Board:** https://claude.ai/artifact/6NAgUKejZDCsnJFEj8KCxV

**Source list:** the owner's 82-card pile (2026-12-11), commander Calix, Guided by Fate (G/W, Historic Brawl). 29 of the 82 already sit in other decks — irrelevant here, since copies are shared across decks. Board: `builds/calix` (seed S → deck 117 once drafted).

## 1. The decision framework

Commander text: *Constellation — whenever Calix or another enchantment you control enters, put a +1/+1 counter on target creature. Whenever Calix or an enchanted creature you control deals combat damage to a player, you may create a token that's a copy of a nonlegendary enchantment you control (once each turn).*

1. **The copy trigger is the engine, and it re-runs ENTERS triggers.** The copy is a token that enters the battlefield, so an enchantment whose value is on entry (an exile-until-leaves Aura or enchantment, a fight, a token, a pump) repeats once a turn. A token copy of an Aura is not cast, so it attaches to any legal object you choose without targeting. Sheltered by Ghosts, Seal from Existence, Buried in the Garden, Secure Detention and Pitiless Fists become a removal spell EVERY turn Calix connects. This is the number that decides a card: what does a second copy do?
2. **Only NONLEGENDARY enchantments can be copied.** Oath of Ajani, Flowering of the White Tree, Karametra and the legendary enchantment creatures add a constellation trigger but never copy. Yenna is the exception: her copies drop legendary status.
3. **Every enchantment entering is a +1/+1 counter** (constellation), copies included. Counter payoffs scale with enchantment count: Conclave Mentor and Caradora (+1 each time), Mikey & Leo (a card), Phlox (cards on damage), Botanical Brawler, Seismic Tutelage (doubles), Sovereign Okinec Ahau.
4. **Something enchanted has to CONNECT.** Evasion (Angelic Destiny's flying, Storm, trample from Unflinching Courage / Crystalline Armor / Super Strength), protection (Shalai, Sigarda, Privileged Position hexproof; Sheltered by Ghosts and Thran Power Suit ward; Jennifer Walters stops instant-speed answers on your turn) and double strike (Trostani) are what turn the engine on.
5. **An Aura is a two-for-one risk.** Prefer Auras that pay on entry (they keep their value if the creature dies), Auras that come back (Angelic Destiny returns to hand; Danitha, New Benalia's Light recasts from the graveyard; Yuna returns an enchantment each end step and re-runs its entry), and creatures that protect the target.
6. **Cost reducers are counted by AURA and ENCHANTMENT spells**: Jukai Naturalist, Transcendent Envoy, Danitha Capashen, Golden-Tail Trainer (by its power). Enchantress draw: Sythis, Satyr Enchanter.
7. **G/W removal here is mostly enchantments** — which is the best news in the pile, because rule 1 makes each of them repeatable.
8. **Format:** 100-card singleton; the scaled A floor is interaction 12 and a sum of 19.

## 2. Standing error list
- (none yet)

## 3. Cross-batch observations
- Three strands share the commander: exile-on-entry enchantments (removal that repeats), voltron Auras with protection, and +1/+1 counter payoffs fed by constellation. They overlap well; the deck is all three.
- Distinctness check needed against deck 29 (Naya Enchantress, Yuna) at draft time.

## 4. Running verdicts

### Pile verdicts (all 82, one pass)

| Grade | Cards |
|---|---|
| ★★★ | Calix, Destiny's Hand; Shalai, Voice of Plenty; Sythis, Harvest's Hand; Buried in the Garden; Sigarda, Font of Blessings; Yenna, Redtooth Regent; Sheltered by Ghosts; Angelic Destiny; Seal from Existence |
| ★★ | Jennifer Walters; Botanical Brawler; Conclave Mentor; Jukai Naturalist; Mikey & Leo, Chaos & Order; Danitha, New Benalia's Light; Golden-Tail Trainer; Satyr Enchanter; Strength of the Harvest // Haven of the Harvest; Trostani, Three Whispers; Unflinching Courage; Phlox, Unorthodox Doctor; Storm, Windrider; Sovereign Okinec Ahau; Privileged Position; Yuna, Hope of Spira; Ethereal Armor; Transcendent Envoy; Danitha Capashen, Paragon; Secure Detention; With Great Power . . .; Pitiless Fists; Seismic Tutelage; Siona, Captain of the Pyleas; Psemilla, Meletian Poet |
| ★ | Overgrown Farmland; Arwen, Mortal Queen; Aragorn, Company Leader; She-Hulk, Attorney-at-Law; Caradora, Heart of Alacria; Syr Armont, the Redeemer; The Inner Light; Aragorn and Arwen, Wed; Due Diligence; Ordeal of Nylea; Crystalline Armor; Super Strength; Colossification; Thran Power Suit; Dawn of a New Age; Flowering of the White Tree; Concerted Effort; Sundering Growth; Karametra, God of Harvests |
| ◇ | Appeal // Authority; Conclave Guildmage; Dina, Flesh Sower; Garnet, Princess of Alexandria; Katilda, Dawnhart Prime; Oath of Ajani; Emmara, Voice of the Conclave; Effie, Fast Learner; Serah Farron // Crystallized Serah; Torens, Fist of the Angels; Aerith, Last Ancient; Frondland Felidar; Lathiel, the Bounteous Dawn; Sigardian Paladin; Yasharn, Implacable Earth; Arming Gala; Kwia Vigorbloom; Light of Promise; Creeping Crystal Coating; Old-Growth Troll; Land Tax; Airbender Ascension; Blind Obedience; Griffin Aerie; Radiant Destiny |
| △ | Loxodon Smiter; Aang, A Lot to Learn; Pariah |
| ✗ | Quantum Entanglement |

### Outside fits (sweep of Historic Brawl G/W cards)
Searched for: exile-on-entry enchantments, umbra armor, enchantment-cast payoffs, constellation, Aura tutors and discounts, hexproof, and land-Aura ramp. 28 added to the board.
- ★★★ Chains of Custody, Faith Unbroken, Banishing Light (owned), Setessan Champion (owned), Eidolon of Blossoms.
- ★★ Kor Spiritdancer, Archon of Sun's Grace, Ossification, Cast Out, Stasis Snare (owned), Prayer of Binding (owned), Lion Umbra, Sage's Reverie, Enchantress's Presence, Sigil of the Empty Throne, Utopia Sprawl, Sanctum Weaver.
- ★ Dimensional Exile, Leyline Binding (owned), Light-Paws, Shardmage's Rescue, A Tale for the Ages, Hallowed Haunting, New Horizons (owned), Wolfwillow Haven, Generous Visitor, Swiftfoot Boots (owned). ◇ Greater Auramancy (its shroud also blocks your own Auras: the G-42 shape).

## 5. Consolidated plan (live) — for /draft-deck
About 62 nonland cards and 37 lands. The core, by job:
- **Repeatable removal (13, rule 1):** Calix, Destiny's Hand; Sheltered by Ghosts; Seal from Existence; Buried in the Garden; Chains of Custody; Faith Unbroken; Banishing Light; Ossification; Secure Detention; Pitiless Fists; Cast Out; Stasis Snare; Prayer of Binding. That is the interaction floor (12 at 100 cards) from enchantments alone, and every one is a nonlegendary copy target.
- **Protection and evasion (6):** Shalai, Sigarda, Privileged Position, Jennifer Walters, Lion Umbra, Storm.
- **Card flow (9):** Sythis, Eidolon of Blossoms, Setessan Champion, Satyr Enchanter, Enchantress's Presence, Mikey & Leo, Phlox, Yenna, Yuna.
- **Voltron Auras (7):** Angelic Destiny, Ethereal Armor, Unflinching Courage, Strength of the Harvest (also a land), With Great Power, Seismic Tutelage, Sage's Reverie.
- **Carriers and support (13):** Danitha, New Benalia's Light; Danitha Capashen; Kor Spiritdancer; Jukai Naturalist; Transcendent Envoy; Golden-Tail Trainer; Siona; Psemilla; Conclave Mentor; Botanical Brawler; Sovereign Okinec Ahau; Archon of Sun's Grace; Trostani.
- **Ramp (4):** Utopia Sprawl, Sanctum Weaver, Ordeal of Nylea or New Horizons, Arcane Signet.
- Remaining slots from the ★ tier: Caradora, Sigil of the Empty Throne, Syr Armont, The Inner Light, Crystalline Armor, Colossification, Thran Power Suit, Dawn of a New Age, Concerted Effort, Karametra, She-Hulk.

**Protect list (the ranking cannot see these):** Yenna (her value is copies of other cards), Sheltered by Ghosts / Seal from Existence / Chains of Custody (removal that reads as an Aura or a plain enchantment), Ethereal Armor (scales with enchantment count), Seismic Tutelage (scales with counters).
**Watch:** Light-Paws and Greater Auramancy each work against parts of the plan; Quantum Entanglement and Airbender Ascension blink off Auras.

### 2026-12-11 — second sweep: more fits, upgrades, spice (26 added to the board)
- **Spice ★★★: Doubling Season (owned).** Calix's copy is a token, so it doubles: two Sheltered by Ghosts copies exile two permanents a turn. Every constellation counter doubles too. Anointed Procession (★★) does the token half only.
- **Upgrades ★★:** Kenrith's Transformation (draws, and a copy neuters another creature, since a token Aura can attach to an opposing creature without targeting), Elspeth Conquers Death (owned; a nonlegendary Saga, so a copy restarts at the exile chapter), Cartouche of Strength (fight on each copy), Rancor and Gryff's Boon (evasion that comes back), All That Glitters and Ancestral Mask (scale with enchantments), Hardened Scales (owned), Starfield of Nyx (enchantment recursion each upkeep), Sram, Alseid of Life's Bounty, On Serra's Wings (owned; legendary, so never copied), Ajani, Mentor of Heroes.
- ★: Cartouche of Solidarity, History of Benalia, Gods Willing, Destiny Spinner, Boon Satyr, Heliod (owned), Brilliant Restoration, Felidar Retreat (owned), Boseiju, Eiganjo. ◇: Sterling Grove (its shroud blocks Yenna and Calix's walker).
- **Plan changes:** Doubling Season in, over Psemilla. Kenrith's Transformation, Elspeth Conquers Death and Cartouche of Strength join the removal block (16 pieces). Rancor and Gryff's Boon in over With Great Power and Sage's Reverie: cheaper, and they come back. Hardened Scales in beside Conclave Mentor. Sram is a slot candidate over Satyr Enchanter (one mana cheaper, Auras only).

### 2026-12-11 — drafted as deck 117 (Calix — Copied Fates)
From the plan: 16 removal pieces, 8 protection/evasion, 12 card flow, 9 voltron Auras, 13 carriers and counters (incl. Doubling Season, Hardened Scales), 4 ramp, 37 lands. Land pass: Temple of Plenty, Scattered Groves, Lush Portico, Stirring Wildwood → Mana Confluence, Reflecting Pool, 2 Plains (tapped lands 4.4 → 2.0 points a card; +1.5 as built). Measured: floor A (interaction 15, card advantage 12), avg MV 3.02, sources W 26 / G 25, fourth land by turn 4 54.5%, targets clean, preflight READY, 52 craft targets. Similar: closest by theme is 29a (4 shared cards), by cards deck 90 (6).
Tooling notes (Stage 4, not fixed): the enters-trigger removal line names Calix, Destiny's Hand, Starfield and Yuna as repeaters but not the commander's own copy, Yenna or Doubling Season; Secure Detention (a can't-attack/block lock) is unclassified.
Weaknesses for a later tune: no sweeper, 3 instant-speed answers, board power 56.

### 2026-12-11 — owner's added cards (78 new; 13 more were already graded from the outside sweeps)

| Grade | Cards |
|---|---|
| ★★★ | Halvar, God of Battle |
| ★★ | Katilda, Dawnhart Martyr // Katilda's Rising Dawn; Pearl-Ear, Imperial Advisor; Paladin Class; Sixth Sense; Stocking the Pantry; Alpha Authority; Innkeeper's Talent; Season of Growth; Weaver of Harmony; Branching Evolution; Dromoka's Command; Bronzehide Lion; Fall of the Impostor; Hydra's Growth |
| ★ | Sphere of Safety; Sky-Blessed Samurai; Force of Vigor; Reidane, God of the Worthy; Heliod, God of the Sun; God-Eternal Oketra; Raffine's Guidance; Radiant Grace // Radiant Restraints; Valor of the Worthy; Slumbering Keepguard; Cryptolith Rite; Kami of Transience; Origin of Metalbending; Song of Freyalise; Springheart Nantuko; Blanchwood Armor; Case of the Trampled Garden; Enduring Vitality; Fight Rigging; Garruk's Uprising; Master's Guidance; Sprouting Renewal; Tribute to the World Tree; Crystal Carapace; Dormant Grove // Gnarled Grovestrider; Elven Chorus; Inspire Awe; Leyline Immersion; Path of Discovery; Overlord of the Hauntwoods; World War Hulk; Primeval Bounty; Nyxborn Hydra; Steelbane Hydra; Leatherhead, Swamp Stalker; The Legend of Kyoshi; Clash of the Eikons |
| ◇ | Shambling Suit; Daxos, Blessed by the Sun; Godsend; Ojer Taq, Deepest Foundation; Crystal Fragments // Summon: Alexander; Fang of Shigeki; Hardened Bonds; Claim the Kingdom; Tale of Katara and Toph; Worldweave; Defense of the Heart; Leyline of Abundance; Nature's Will; Summoner's Grimoire; Part in Friendship; Primal Vigor; Omnipresence; Sandwurm Convergence; Sapling Nursery; Verdant Rejuvenation; Web of Life and Destiny; Satsuki, the Living Lore; Runaway Growth; Kogla, the Titan Ape; Nylea, Keen-Eyed; The World Spell |

Proposed for deck 117 (on the board as dashed pairs): +Halvar −Trostani; +Weaver of Harmony −Botanical Brawler; +Pearl-Ear −Transcendent Envoy; +Fall of the Impostor −Cartouche of Strength; +Dromoka's Command −Pitiless Fists; +Alpha Authority −Alseid; +Katilda, Dawnhart Martyr −Storm. Measured: floor A, interaction 15→14, card advantage 12→13, protection 9→10, avg MV 3.02 unchanged.
Next tier if more slots open: Sixth Sense, Hydra's Growth (owned), Innkeeper's Talent (owned), Branching Evolution (owned), Stocking the Pantry, Season of Growth (owned), Bronzehide Lion, Paladin Class.
Owner marks already on the board (not yet acted on): adds Crystalline Armor, Karametra, Psemilla, Sage's Reverie; cuts Alseid, Arcane Signet, Kenrith's Transformation; bench Aragorn, Company Leader.

### 2026-12-11 — owner marks round 1 on deck 117 (feedback, nothing applied)
Adds (16): Weaver of Harmony, Pearl-Ear, Fall of the Impostor, Dromoka's Command, Katilda, Hydra's Growth, Psemilla, Sage's Reverie, Crystalline Armor, Karametra, Steelbane Hydra, Aragorn and Arwen Wed, Brilliant Restoration, Sandwurm Convergence, The World Spell, Verdant Rejuvenation. Cuts (8): Alseid, Arcane Signet, Botanical Brawler, Cartouche of Strength, Kenrith's Transformation, Pitiless Fists, Storm, Transcendent Envoy. Bench: Aragorn Company Leader, Arming Gala, Generous Visitor, Loxodon Smiter, Omnipresence, Serah Farron, Worldweave. Out: Primal Vigor. Halvar/Trostani and Alpha Authority suggestions left open.
Feedback: the three top-end adds (Sandwurm Convergence 8, Verdant Rejuvenation 8, The World Spell 7) stack on Brilliant Restoration (7) and Aragorn and Arwen (6). Recommended dropping those three. That leaves 13 adds; suggested five more cuts: Starfield of Nyx, Ancestral Mask, Golden-Tail Trainer, Sovereign Okinec Ahau, Sram. The 13-pair package measures floor A, interaction 15→14, card advantage 12→13, avg MV 3.02→3.17. All 16 adds (with Privileged Position, Ajani and Stasis Snare also cut) measure interaction 13, protection 8, avg MV 3.33.
Notes answered: Emmara re-graded ◇→★ (convoke spellbook per the MTG Wiki; list not fetchable), Loxodon Smiter △→◇, Pariah △→◇ (needs Bronzehide Lion), Serah Farron ◇→★ (16 legends in deck 117).
Sandwurm Convergence re-graded ◇ → ★ (owner's point). A nonlegendary enchantment, so each Calix copy is another 5/5 Wurm every end step, and Doubling Season doubles both the copies and the Wurms. Yenna copies it once (her target can't share a name with another permanent, so not again after a copy exists). The cost drops with Pearl-Ear (−1 per Aura you control) and Jukai Naturalist, and Sanctum Weaver taps for one mana per enchantment. P(at least one of those three by turn 6) ≈ 37%, ≈ 54% counting Utopia Sprawl and New Horizons; otherwise it lands turn 7–8. Yuna can return it, but her end-step trigger means no Wurm that turn. Suggested in over Ajani, Mentor of Heroes (the cheapest cut: interaction 14 and protection 9 hold, card advantage 13→12, avg MV 3.22). The World Spell and Verdant Rejuvenation stay out.

### 2026-12-11 — Omniscience, and discounts/cheats for expensive enchantments
Omniscience: ✗. It is blue ({7}{U}{U}{U}), outside Calix's G/W identity, so it is illegal in this deck.
Ranked ways to get expensive enchantments down cheaply in G/W:
1. Copy instead of cast: Calix's copy each connection, Yenna ({2}, once per name), Weaver of Harmony (copies an enchantment trigger), Doubling Season (doubles the copies). These are the strongest "cheats" this deck has; they are already in the package.
2. Recursion: Yuna (an enchantment back each end step), Brilliant Restoration, Calix, Destiny's Hand −7.
3. Cost reduction: Pearl-Ear (−1 per Aura you control; in the package), Jukai Naturalist (in), Starfield Mystic ★★ (new: the second {1} reducer), Sky-Blessed Samurai (affinity).
4. Free casts: In Search of Greatness ★★ (spice: free permanents each upkeep, climbing the curve), Rishkar's Expertise ★★ (draws by power, then a free spell ≤5).
5. Mana: Sanctum Weaver (in), Karametra (package), Leyline Immersion ★ (5 mana on a legend), Nyx Lotus ★.
◇: Sram's Expertise, Collector's Cage, Rabble Rousing, Descendants' Path (their conditions don't fit voltron).
Suggested pairs (board): +Starfield Mystic −Utopia Sprawl; +In Search of Greatness −Hardened Scales. Added to the 14-swap package: floor A, interaction 14, card advantage 12, protection 9, avg MV 3.25; nothing measured drops.
Owner meant Omnipresence: re-graded ◇ → ★ (spice; it stays on the bench where the owner put it). 40 of deck 117's 63 nonland cards cost 3 or less and 57 cost 4 or less, so four creatures make almost the whole deck free. But it costs eight with {G}{G}{G}, and the hand is mostly spent by then; Starfield Mystic, Jukai and Pearl-Ear take {3}+ off. Owner accepted +Starfield Mystic −Utopia Sprawl and +In Search of Greatness −Hardened Scales into the package (now 16 swaps; Halvar/Trostani still optional).

### 2026-12-11 — ramp and weaknesses (measured on a scratch copy of deck 117 with the 16-swap package)
Ramp: `suggest --needs` reads acceleration want HIGH (avg MV 3.25) against 3–4 ramp pieces, and only two cost 3 or less (Sanctum Weaver, New Horizons). P(a ramp piece by turn 3) ≈ 35% with 4; ≈ 48% with 6; ≈ 63% counting the three enchantment reducers.
Suggested (board): +Birds of Paradise −Privileged Position (protection 9→8; Birds is also a flying Aura carrier); +Overlord of the Hauntwoods (owned) −Restless Prairie (the last always-tapped land; Overlord is a land token plus an enchantment, and each Calix copy makes another land). Measured: floor A, interaction 14, card advantage 12, avg MV 3.22, tapped lands 1.6→1.3. Lands 37→36; the fourth land by turn 4 drops 54.5→51.7%, since `consistency` does not count Overlord's land token.
Weaknesses: (1) light early ramp, as above; (2) Brilliant Restoration's {W}{W}{W}{W} is 31% on turn 5, effectively a turn-7+ card; (3) double pips: the WW three-drops (Katilda, Pearl-Ear, Seal from Existence, Stasis Snare) are 74% on turn 3, and the GG two-drops (In Search of Greatness, Lion Umbra) are 64% on turn 2; (4) no sweeper, only 4 of 14 answers at instant speed, and 11 of 14 are exile-until-leaves, so one enchantment removal or wipe undoes them; (5) everything rides on one carrier: edicts and sacrifice effects get around hexproof; (6) little against fliers besides Sandwurm's attack lock and Lion Umbra's reach.

### 2026-12-11 — Stable Wormhole, Selvala, and creature-mana options
Stable Wormhole (owned) ★★ replaces Birds of Paradise as the suggested ramp (pair: −Privileged Position). A land token every attack; a copyable enchantment that creature removal can't touch. Its lands arrive tapped.
Selvala, Heart of the Wilds (owned) ★★★: taps for the biggest creature's power, and a voltron carrier is 8–15, so it pays for Sandwurm, Omnipresence or Brilliant Restoration in one tap. Its card draw is symmetric. Suggested over Satyr Enchanter: card advantage holds at 12, since Enchantress's Presence does Satyr's job and is copyable.
Also: Faeburrow Elder and Bloom Tender (owned) ★★, each tapping for {G}{W}; Enduring Vitality (owned) ★★ makes tokens into mana; Dryad ★; Nissa, Who Shakes the World ★. ◇: Ashaya (creatures become Forests, five mana), Growing Rites (needs four creatures), Prismatic Omen.
Package with Wormhole, Overlord and Selvala (19 swaps): floor A, interaction 14, card advantage 12, protection 8, board power 67, avg MV 3.25, ramp 5 by the classifier (Wormhole and Selvala are counted; the reducers are not).

### 2026-12-11 — round 1 applied to deck 117
Applied (owner): −Alseid +Katilda; −Arcane Signet +Karametra; −Botanical Brawler +Weaver of Harmony; −Cartouche of Strength +Fall of the Impostor; −Kenrith's Transformation +Steelbane Hydra; −Pitiless Fists +Dromoka's Command; −Storm +Psemilla; −Transcendent Envoy +Pearl-Ear. Measured: floor A, interaction 15→14 (guard flag, an intentional trade), card advantage 13, protection 10, avg MV 3.06. Tier prose updated, preflight READY, six unowned adds wishlisted. Alpha Authority suggestion withdrawn (Alseid is gone).
Remaining 11 swaps with alternates (each alternate measured as a single swap; "—" = no measured change):
| Add | Primary cut | Alt 1 | Alt 2 |
| Brilliant Restoration | Starfield of Nyx — | Trostani — | Stasis Snare (int 14→13) |
| Crystalline Armor | Ancestral Mask — | All That Glitters — | Gryff's Boon — |
| Sage's Reverie | Golden-Tail Trainer (CA 13→14) | Kor Spiritdancer — | Seismic Tutelage (CA 13→14) |
| Aragorn and Arwen, Wed | Sovereign Okinec Ahau (prot 10→9) | Siona — | Conclave Mentor — |
| Hydra's Growth | Sram (CA 13→12) | Danitha Capashen — | Mikey & Leo (CA 13→12) |
| Sandwurm Convergence | Ajani (CA 13→12) | Golden-Tail Trainer — | Prayer of Binding (int 14→13) |
| Starfield Mystic | Utopia Sprawl — | Golden-Tail Trainer — | Kor Spiritdancer (CA 13→12) |
| In Search of Greatness | Hardened Scales — | Sram (CA 13→12) | Mikey & Leo (CA 13→12) |
| Stable Wormhole | Privileged Position (prot 10→9) | Trostani — | Enchantress's Presence (CA 13→12) |
| Overlord of the Hauntwoods | Restless Prairie — | Castle Ardenvale — | Stasis Snare (int 14→13) |
| Selvala | Satyr Enchanter — | Enchantress's Presence — | Siona (CA 13→14) |
| (optional) Halvar | Trostani — | Sovereign Okinec Ahau (prot 10→9) | Golden-Tail Trainer — |
All 11 primaries together: floor A, interaction 14, card advantage 12, protection 8, board power 67, avg MV 3.25.
Golden-Tail Trainer re-read (owner's point): base 1/3, and both halves scale with power. The discount caps early: the 18 Auras in deck 117 carry only 25 generic mana between them, and Pearl-Ear discounts the same Auras, so power past ~3 adds little. The attack pump does not cap: +X/+X to every other modified creature, and constellation counters are on most of them. Kept; no longer a suggested cut. Sage's Reverie now pairs with All That Glitters (overlaps Ethereal Armor, Crystalline Armor and Strength of the Harvest; card advantage 13→14, avg MV 3.06→3.10). In rows 6, 7 and the Halvar row, Golden-Tail was only an alternate; those alternates are withdrawn.

### 2026-12-11 — owner marks round 2 (feedback, nothing applied)
Adds (15): Aragorn and Arwen Wed, Brilliant Restoration, Crystalline Armor, Halvar, Hydra's Growth, In Search of Greatness, Omnipresence, Overlord, Sage's Reverie, Sandwurm, Selvala, Stable Wormhole, Starfield Mystic, The World Spell, Verdant Rejuvenation. Cuts (10): Ajani, Eidolon of Blossoms, Hardened Scales, New Horizons, Privileged Position, Satyr Enchanter, Sovereign Okinec Ahau, Sram, Trostani, Utopia Sprawl. Pending suggestions: Starfield of Nyx, Restless Prairie. Dismissed: All That Glitters, Ancestral Mask (kept).
Feedback: (1) Eidolon of Blossoms is the best draw engine here (draws on every enchantment entering, and a Calix copy is a second Eidolon); suggested Kor Spiritdancer as the cut instead, with card advantage unchanged. (2) Six cards at 6+ mana (Sandwurm 8, Omnipresence 8, Verdant Rejuvenation 8, The World Spell 7, Brilliant Restoration 7, Aragorn and Arwen 6) push avg MV 3.06→3.48; Selvala/Wormhole/Overlord by turn 7 is only ~37%. The World Spell earns its slot by reading ahead to chapter III and putting Sandwurm + Omnipresence in from hand. Verdant Rejuvenation is the weakest: X = biggest creature MV, mostly 2–4 here (6 only with Aragorn and Arwen out). Recommend dropping it. (3) The 3 cuts still needed (5 if the two pending suggestions are declined): Siona, Danitha Capashen, Conclave Mentor (the last only if Verdant stays). Full package (15 adds): floor A, interaction 14, card advantage 12, protection 8, avg MV 3.48; without World Spell and Verdant (13 adds): card advantage 11, avg MV 3.33.

### 2026-12-11 — round 2 applied to deck 117
Applied (owner): −Ajani +Aragorn and Arwen, Wed; −Eidolon of Blossoms +Crystalline Armor; −Trostani +Halvar; −Sram +Hydra's Growth; −Hardened Scales +In Search of Greatness; −New Horizons +Omnipresence; −Satyr Enchanter +Sage's Reverie; −Sovereign Okinec Ahau +Sandwurm Convergence; −Utopia Sprawl +Selvala; −Privileged Position +Stable Wormhole. Measured: floor A, interaction 14, card advantage 13→11 (guard flag: Eidolon and Satyr out), protection 8, avg MV 3.29, board power 58; preflight READY; tier/archetype prose updated; seven unowned adds wishlisted. Kor Spiritdancer suggestion withdrawn, since Eidolon is cut.
Still open (owner considering): Brilliant Restoration ⇄ Starfield of Nyx; Overlord ⇄ Restless Prairie; Starfield Mystic ⇄ Siona; The World Spell ⇄ Danitha Capashen; Verdant Rejuvenation ⇄ Conclave Mentor.
Alternates for the five open swaps (each measured as a single swap on the live deck; "—" = no change to interaction, card advantage or protection):
| Add | Suggested cut | Alt 1 | Alt 2 |
| Brilliant Restoration | Starfield of Nyx — | Unflinching Courage — | Seismic Tutelage — |
| Overlord of the Hauntwoods | Restless Prairie — | Castle Ardenvale — | Gryff's Boon — |
| Starfield Mystic | Siona — | Danitha, New Benalia's Light — | Kor Spiritdancer (CA 11→10) |
| The World Spell | Danitha Capashen — | All That Glitters — | Stasis Snare (int 14→13) |
| Verdant Rejuvenation | Conclave Mentor (CA 11→12) | Mikey & Leo — | Ancestral Mask (CA 11→12) |
Round 3 applied (owner): −Gryff's Boon +Overlord of the Hauntwoods; −Stasis Snare +The World Spell. Measured: floor A, interaction 14→13 (guard flag, an intentional trade; still above the 12 bar), card advantage 11, protection 8, avg MV 3.41, board power 64; lands 37 plus Overlord's land token. Prose updated; The World Spell wishlisted (Overlord is owned). Restless Prairie and Danitha Capashen suggestions withdrawn. Still open: Brilliant Restoration (Starfield of Nyx / Unflinching Courage / Seismic Tutelage), Starfield Mystic (Siona / Danitha NBL / Kor), Verdant Rejuvenation (Conclave Mentor / Mikey & Leo / Ancestral Mask).

### 2026-12-12 — six more cards from the owner (screenshot)
★★ Fleecemane Lion (owned; a two-drop carrier that makes itself hexproof and indestructible), Dimensional Exile (re-graded ★→★★: two-mana creature exile Calix can copy, the cheapest answer now that Stasis Snare is gone), Glyph Elemental (two-mana bestow Aura that grows on landfall: Wormhole, Overlord, Karametra). ★ Burgeoning (owned; early ramp only). ◇ Undergrowth Recon (owned; few lands reach the graveyard here), Land Tax (mostly early turns on the draw).
Suggested (board): +Dimensional Exile −Siona (interaction 13→14; Starfield Mystic's cut then falls to Danitha, New Benalia's Light); +Fleecemane Lion −Unflinching Courage (protection 8→9); +Glyph Elemental −All That Glitters (no measured change). Together: floor A, interaction 14, card advantage 11, protection 9, avg MV 3.38.

### 2026-12-12 — owner marks round 4 (feedback, nothing applied)
Adds (8): Brilliant Restoration, Colossification, Dimensional Exile, Fight Rigging, Fleecemane Lion, Glyph Elemental, Springheart Nantuko, Verdant Rejuvenation. Cuts (3): All That Glitters, Secure Detention, Siona. Pending: Conclave Mentor ⇄ Verdant. Declined: Unflinching Courage, Starfield of Nyx. Starfield Mystic's record is gone from the board, so it is treated as dropped.
Feedback: Dimensional Exile, Fleecemane Lion and Glyph Elemental agreed. Secure Detention's lock is replaced by Dimensional Exile's real exile: interaction 13→14, since the classifier never counted Secure Detention. Colossification works with Golden-Tail (its {5} generic falls toward {G}{G}) and Halvar (moves it at combat, dodging the tap). Fight Rigging: a counter each combat, and a free hideaway card once the carrier hits 7 power. Springheart Nantuko copies only a nonlegendary carrier (Fleecemane, Archon, Setessan Champion, Jukai) on landfall; otherwise it makes Insects. Concern: the top end is now seven cards at 6+ (Sandwurm, Omnipresence, Verdant 8; The World Spell, Brilliant Restoration, Colossification 7; Aragorn and Arwen 6), and avg MV goes to ~3.57. Verdant Rejuvenation is still the weakest of them (X = 6 only with Aragorn and Arwen out).
Suggested cuts for the five unpaired adds (board): Conclave Mentor (Verdant), Kor Spiritdancer (Colossification), Seismic Tutelage (Fight Rigging), Danitha Capashen (Springheart Nantuko), Danitha, New Benalia's Light (Brilliant Restoration). Full package: floor A, interaction 14, card advantage 11, protection 9, avg MV 3.57; without Verdant (and Conclave Mentor kept): avg MV ~3.46.
Owner: leave out Verdant Rejuvenation (add mark cleared on the board). Conclave Mentor moves to Colossification as the suggested cut (card advantage holds at 11; Kor Spiritdancer would drop it to 10). Alternates (single-swap measures):
| Add | Suggested cut | Alt 1 | Alt 2 |
| Colossification | Conclave Mentor — | Kor Spiritdancer (CA −1) | Lion Umbra — |
| Fight Rigging | Seismic Tutelage — | Rancor — | Mikey & Leo (CA −1) |
| Springheart Nantuko | Danitha Capashen — | Prayer of Binding (int −1, to the 12 bar) | Castle Ardenvale — (land 37→36) |
| Brilliant Restoration | Danitha, New Benalia's Light — | Archon of Sun's Grace — | Restless Prairie — (land 37→36) |
Owner-paired: +Glyph Elemental −All That Glitters; +Dimensional Exile −Secure Detention; +Fleecemane Lion −Siona. The 7-swap package: floor A, interaction 14, card advantage 11, protection 9, avg MV 3.48.

### 2026-12-12 — owner marks round 5 (feedback, nothing applied)
Adds (6): Brilliant Restoration, Colossification, Dimensional Exile, Fight Rigging, Fleecemane Lion, Glyph Elemental. Cuts (4): Conclave Mentor, Sage's Reverie, Secure Detention, Siona. Springheart Nantuko benched. Declined: Seismic Tutelage, Danitha NBL. The All That Glitters cut mark is gone.
Feedback: cutting Sage's Reverie costs a draw piece (card advantage 11→10, the deck's thinnest axis); suggested Rancor as the Glyph Elemental cut instead. Two cuts still needed: Danitha Capashen (Fight Rigging) and Lion Umbra (Brilliant Restoration). With Rancor instead of Sage's Reverie: floor A, interaction 14, card advantage 11, protection 9, avg MV 3.54 (Rancor is a one-drop, so cutting it raises the curve); with Sage's Reverie cut as marked, card advantage 10.

### 2026-12-12 — round 4 applied to deck 117
Applied (owner): −Conclave Mentor +Colossification; −Secure Detention +Dimensional Exile; −Siona +Fleecemane Lion; −Rancor +Glyph Elemental (Sage's Reverie kept; its cut mark cleared). Brilliant Restoration benched (board updated). Measured: floor A, interaction 13→14, card advantage 11, protection 8→9, avg MV 3.46, board power 65; quality guard clean; preflight READY; prose updated; Dimensional Exile and Glyph Elemental wishlisted (Colossification and Fleecemane owned).
Fight Rigging still needs a cut: Danitha Capashen — | Lion Umbra — | Archon of Sun's Grace — | Castle Ardenvale — (land 37→36). Kor Spiritdancer (CA −1) and Prayer of Binding (int −1) were measured and not suggested.

### 2026-12-12 — −Castle Ardenvale +Fight Rigging applied; land check
Applied (owner). Floor A, interaction 14, card advantage 11, protection 9, avg MV 3.45; quality guard clean.
Land check: 36 lands (W 25 / G 25), fourth land by turn 4 51.7%, keepable 78.4% (95.3% with the free mulligan), tapped lands 1.3 points a card (Restless Prairie is the only always-tapped one). Worst cast-on-curve rows: Omnipresence {G}{G}{G} 55% on turn 5; the GG two-drops (In Search of Greatness, Lion Umbra) 64%; the WW/GG three-drops (Katilda, Pearl-Ear, Seal from Existence, Selvala) 71%.
Measured options (summed shortfall below 90% on curve / as-built tempo): current 299 / 56.0; Restless Prairie→Plains 329 / 56.0 (worse: loses a G source); Forest→Plains 305 / 55.9; Plains→Forest 298 / 56.0 (flat); +Forest −Lion Umbra 248 / 58.9 and fourth land by turn 4 54.5%; +Plains −Lion Umbra 249 / 58.9; +Forest −Danitha Capashen 271 / 58.2. Recommendation: back to 37 lands with +1 Forest −Lion Umbra (alternative −Danitha Capashen). Proposed on the board, not applied.
