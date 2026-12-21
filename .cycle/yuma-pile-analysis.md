<!-- status: DRAFTED deck=123 since=2026-12-21 -->
# Yuma pile — analysis (TEMPORARY working doc)

**Status: DRAFTED as deck 123 (`decks/123-yuma/`) 2026-12-21 — the revised 99 in §5 plus three draft swaps: −Invasion of Ixalan +Gathering Place, −Needletooth Raptor +Training Compound, −Itzquinth +Run Over (39 lands; fourth land by turn 4 54.5% → 59.9%; one instant answer). Board seed S now reads deck 123; board at https://claude.ai/artifact/4TAKRcSn4PKJ185xdHcDhA.** A pile-first board for a NEW Historic Brawl deck: commander **Yuma,
Proud Protector** (Naya, R/G/W), inspired by deck 28 (Standard Naya Dinosaurs). Delete once
the deck is drafted and these findings are folded into its `#: notes:`. A scratchpad, not a
source of truth.

**Source list:** the owner's 2026-12-21 paste — 187 distinct cards (56 lands, 16 Deserts,
56 Dinosaurs; 102 owned; 48 also in deck 28). Builder project `yuma` (seed key `S`).
For a NEW deck nothing is deduplicated against other decks: copies are fungible, so a card
deck 28 already runs is as available here as anywhere.

## 1. The decision framework

Yuma: *costs {1} less per land card in your graveyard* ({5}{R}{G}{W}, MV 8) · *whenever she
enters or attacks, you may sacrifice a land; if you do, draw a card* · *whenever a Desert card
is put into your graveyard from anywhere, create a 4/2 green Plant Warrior with reach.*
**Yuma is a LANDS commander, not a Dinosaur one** — nothing in her text cares about creature
types. The pile carries two engines, and the framework grades both.

- **F1 — Yuma's price is 8 minus the land cards in your graveyard.** Every card that puts a
  land into the graveyard (fetch lands, a sacrificed Desert, a cycled Desert, a milled land,
  a discarded land) is a commander DISCOUNT. Count them; with ~6 by turn five she costs 2–4.
  A fetch land is not a mediocre dual here — it is a discount plus two landfall triggers.
- **F2 — A Desert reaching the graveyard is a 4/2 reach body.** "From anywhere": cycled from
  hand, sacrificed, milled, or fetched-and-sacrificed all count. So a Desert is graded on how
  easily IT goes to the graveyard (cycling, a self-sacrifice ability), not on its mana alone.
- **F3 — Land recursion multiplies F1, F2 and landfall.** A land returned from the graveyard
  re-triggers landfall and can be sacrificed again (another Plant, another Yuma draw). A
  recursion engine is worth what it loops, so it scores with the deck's land-to-graveyard count.
- **F4 — Dinosaurs are the FINISHER layer, and the commander pays none of them.** Grade a
  Dinosaur on raw impact per mana in a ramp deck, plus anything it gets from the LAND engine
  (enrage from Plant blocks, landfall, Ghalta's power discount). A Dinosaur-only payoff
  (Gishath, Pantlaza, Regisaur Alpha) earns a slot only if the final list fields enough
  Dinosaurs for it — state the count when grading one (G-59).
- **F5 — 100-card Brawl floor (per-60 scaling).** A needs interaction 12 and a sum of 19
  (B: 7 / 12). Naya interaction is mostly damage, fight, exile-a-creature and artifact /
  enchantment answers; count each kind.
- **F6 — The G-42 shape:** a card that empties our graveyard of lands (graveyard hate that
  hits us), or destroys our own lands without returning them, fights F1–F3. Read for it.
- **F7 — Ownership is information only.** Optimal list first; craft cost reported at the end.
- **F8 — Dinosaurs are a CO-THEME (owner's call, 2026-12-21), not only finishers.** The
  candidate list already held 21 Dinosaur cards plus three Dinosaur-token makers — past G-59's
  payoff bar — so the Dinosaur payoffs are graded against a ~26-Dinosaur list: Pantlaza (discover
  per Dinosaur), Devil Dinosaur (hexproof for the Ghaltas/Etalis), Regal Imperiosaur, Regisaur
  Alpha (haste) and Earthshaker Dreadmaw (cards) earn slots. Still out: anything that kills Yuma
  or the Plants (Wakening Sun's Avatar).

**Variant signal to watch (Stage 2, rule 7):** if the Dinosaur cluster keeps grading as
"strong card, no help from Yuma", that is a Dinosaur commander (Gishath / Pantlaza / Etali /
Ghalta) asking to be its own deck — decide at the end, not mid-batch.

## 2. Standing error list
- Do not grade a Desert on its mana alone (F2): a tapped colourless Desert with a cycling or
  self-sacrifice line is worth more here than an untapped dual.
- "Exile cards from a graveyard" is F6 when it can only target OURS (Mines of Moria); a card
  that can choose a player (Tranquil Frillback, Intrepid Paleontologist) is fine — point it at them.
- Yuma is a Human: Invasion of Ikoria's "non-Human" tutor cannot fetch her, and Wakening Sun's
  Avatar's non-Dinosaur wrath kills her and every Plant.

## 3. Cross-batch observations
- **The land engine is deeper than the Dinosaur engine.** Of the 30 ★★★ cards, 21 are land
  pieces (fetches, cycling Deserts, sacrifice outlets, recursion: Icetill Explorer, Mole Man,
  Splendid Reclamation, World Shaper, Six, Aftermath Analyst, Will Riker). The Dinosaurs that
  earn ★★★ do so through the LAND engine: the Ghaltas are paid for by 4-power Plants, Vaultborn
  Tyrant draws per Plant, Railway Brawler makes each Plant an 8/6.
- **Variant signal (rule 7), confirmed:** the Dinosaur-only payoffs graded ◇ every time for the
  same reason — Gishath, Pantlaza, Devil Dinosaur, Earthshaker Dreadmaw, Forerunner, Kaheera,
  Wakening Sun's Avatar. With the pile's 56 Dinosaurs they are a SECOND deck: a Gishath or
  Pantlaza Historic Brawl deck. Not built here; offered to the owner.
- **Mana is the draft's main risk.** ~8 engine lands make colourless or pay life for colour;
  the candidate 99 runs 21 G / 19 R / 19 W land sources plus six dorks and ramp creatures that
  the source counts do not include.

## 4. Running verdicts
Legend: ★★★ take · ★★ strong · ★ real · ◇ situational · △ marginal · ✗ out

All 187 graded in six batches (lands ×2, Dinosaurs ×2, the rest ×2); per-card reasons and stars
live on the Builder board (project `yuma`), not here. Tally: ★★★ 30 (9 lands) · ★★ 47 (17
lands) · ★ 47 (16 lands) · ◇ 21 · △ 21 · ✗ 21.

## 5. Consolidated plan (live)
**Candidate 99, revised for the Dinosaur co-theme (F8).** The first candidate (every ★★★/★★ card
+ 11 ★ picks) with six swaps: +Pantlaza −Sabotender, +Devil Dinosaur −Nissa, +Regal Imperiosaur
−Deeproot Wayfinder, +Regisaur Alpha −Tenured Tethermage, +Earthshaker Dreadmaw −Clash of the
Eikons, +Drover of the Mighty −Goobbue Gardener. 26 Dinosaur cards + Dinosaur-token makers;
the land engine is untouched. Measured on a scratch copy: legal at 100; floor A (interaction 14,
card advantage 6 — Earthshaker's draws and Pantlaza's discover are not scored, so it under-reads);
protection 8; board power 214; avg MV 4.27; 95.9% keepable within Brawl's free mulligan.
Optional spice: Gishath (★, eight mana). Not yet drafted into decks/ — /draft-deck once the
owner has marked the board.

**Protect list (what the ranking cannot see):** the cycling Deserts and Lotus Field (their
value is the graveyard, not the mana); Annie Joins Up (doubles Yuma's triggers); Vaultborn
Tyrant and Railway Brawler (priced by the Plant tokens); the recursion engines; Devil Dinosaur
(the Dinosaurs' only protection).

```
#: name: Yuma draft (scratch)
#: format: Historic Brawl
#: colors: RGW
#: commander: Yuma, Proud Protector
#: plan: midrange

# Commander
1 Yuma, Proud Protector (OTC) 4

# Deck
1 Pantlaza, Sun-Favored (LCC) 4
1 Devil Dinosaur (MSC) 719
1 Regal Imperiosaur (DFT) 177
1 Regisaur Alpha (XLN) 227
1 Earthshaker Dreadmaw (LCI) 183
1 Drover of the Mighty (J25) 650
1 Aftermath Analyst (MKM) 148
1 Agonasaur Rex (DFT) 151
1 Annie Joins Up (OTJ) 191
1 Bristly Bill, Spine Sower (OTJ) 157
1 Brood Astronomer (YEOE) 18
1 Elemental Teachings (TLA) 178
1 Elvish Reclaimer (M20) 169
1 Etali, Primal Conqueror // Etali, Primal Sickness (MOM) 137
1 Ghalta the Unstoppable (FRA) 260
1 Ghalta, Primal Hunger (FDN) 222
1 Hour of Promise (AKR) 197
1 Icetill Explorer (EOE) 192
1 Mole Man, Moloid Master (MSH) 177
1 Mythweaver Poq (YLCI) 19
1 Planar Engineering (SOS) 158
1 Railway Brawler (OTJ) 175
1 Six (MH3) 169
1 Splendid Reclamation (VOW) 221
1 Vaultborn Tyrant (BIG) 20
1 Will Riker, First in the Field (TRK) 179
1 World Shaper (RIX) 151
1 Ancient Imperiosaur (MOM) 174
1 Boros Charm (FDN) 721
1 Bushwhack (BRO) 174
1 Cactusfolk Sureshot (OTJ) 199
1 Colossal Rattlewurm (OTJ) 159
1 Dal R'El, Augment Orphan (TRK) 231
1 Dance of the Tumbleweeds (OTJ) 160
1 Earth Kingdom Jailer (TLA) 16
1 Etali, Primal Garden (YFRA) 15
1 Etali, Primal Storm (FDN) 194
1 Ghalta and Mavren (MOM) 225
1 Huatli, Poet of Unity // Roar of the Fifth People (LCI) 189
1 Huatli, Warrior Poet (XLN) 224
1 Hulking Raptor (LCI) 191
1 Invasion of Ikoria // Zilortha, Apex of Ikoria (MOM) 190
1 Map the Frontier (OTJ) 170
1 Outcaster Greenblade (OTJ) 172
1 Phylath, World Sculptor (ZNR) 234
1 Ravenous Tyrannosaurus (MAR) 93
1 Rocco, Cabaretti Caterer (SNC) 218
1 Sand Strangler (AKR) 173
1 She-Hulk, Jennifer Walters (MSC) 554
1 The Skullspore Nexus (LCI) 212
1 Thendar, the Overminer (YEOE) 17
1 Thrashing Brontodon (FDN) 560
1 Topiary Stomper (J25) 730
1 Tranquil Frillback (MAT) 24
1 Triumphant Chomp (LCI) 170
1 Trumpeting Carnosaur (LCI) 171
1 Wayward Swordtooth (RIX) 150
1 Needletooth Raptor (RIX) 107
1 Itzquinth, Firstborn of Gishath (LCI) 230
1 Intrepid Paleontologist (LCI) 193
1 Titanoth Rex (IKO) 174
1 Invasion of Ixalan // Belligerent Regisaur (MOM) 191
1 Desert of the Fervent (J25) 764
1 Desert of the Indomitable (AKR) 289
1 Desert of the True (AKR) 291
1 Lotus Field (M20) 249
1 Fabled Passage (BLB) 252
1 Wooded Foothills (MH3) 236
1 Windswept Heath (MH3) 235
1 Prismatic Vista (SPG) 38
1 Ramunap Ruins (AKR) 326
1 Hashep Oasis (AKR) 301
1 Evolving Wilds (ECL) 264
1 Elven Passage (HOB) 181
1 Endless Sands (EOS) 15
1 Conduit Pylons (OTJ) 254
1 Hushwood Verge (DSK) 261
1 Verdant Catacombs (MH2) 260
1 Sheltering Landscape (MH3) 227
1 Shefet Dunes (AKR) 329
1 Spatial Anomaly (TRK) 296
1 Temporal Anomaly (TRK) 302
1 Sunbaked Canyon (TLE) 58
1 Sunbillow Verge (DFT) 264
1 Thornspire Verge (DSK) 270
1 Abraded Bluffs (OTJ) 251
1 Bristling Backwoods (OTJ) 253
1 Creosote Heath (OTJ) 255
1 Mirage Mesa (OTJ) 262
1 Desert Cenote (YTDM) 30
5 Forest (TRK) 325
2 Mountain (TRK) 323
2 Plains (TRK) 317
```
