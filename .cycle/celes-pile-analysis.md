<!-- status: AWAITING-OWNER deck=109 since=2026-11-28 -->
# Celes pile — analysis (TEMPORARY working doc)

**APPLIED 2026-11-28 (round 3):** owner's 18 spells + Takenuma vs 21 cuts, plus Black Sun's Twilight, Eject the Warp Core, Liliana Dreadhorde General -> 100, floor A, interaction 13, card advantage 7, avg MV 3.69; then 3 Mountains -> Swamps (B pips 63, R 20). Alternatives: Kardur's Vicious Return for Liliana (int 13, CA 6); Midnight Reaper for Eject (int 12, CA 7).

**Live proposal 2026-11-28 (round 2):** owner kept Fiendish Panda, Rodolf, Ruthless Technomancer, Isareth, Terror; benched Bishop, Blighted Nightmare, Excava, Feed the Bog, Liliana DM, Rekindling Phoenix; cut Bonehoard too; wants better interaction than Grasp/Brutality. Marks = 18 nonland adds + Takenuma vs 21 cuts (97); suggested Black Sun's Twilight, Eject the Warp Core, Kardur's Vicious Return (alt Elspeth Conquers Death) -> 100, floor A, interaction 13, card advantage 6 (thin).

**Earlier proposal 2026-11-28:** owner's board package (25 adds / 20 cuts) trimmed to 100: drop Rodolf, Terror of Towashi, Ruthless Technomancer, Fiendish Panda, Blighted Nightmare, Isareth, Excava, Bishop of Rebirth; keep Infernal Grasp, Collective Brutality, Necrogoyf (marked as board suggestions). Lurrus cut confirmed (7 MV<=2 targets after).

**Status: 9 swaps APPLIED 2026-11-28 (plan rows 1-4, 7-10, and Sidisi for Spider-Gwen); Zek, Dalkovan Outrider and Necrogoyf kept by the owner. Open: cuts for Twilight Diviner, Smile at Death, Guardian Scalelord, Serra Paragon, Bishop of Rebirth, Osteomancer Adept, Gravebreaker Lamia.** Delete once the swaps land and the findings are folded into deck
109's `#: notes:` block. A scratchpad, not a source of truth — decks/ are.

**Source list:** the owner's 2026-11-28 paste appended to deck 109's list (114 cards);
3 were already on the `builds/zuko` board (Astelli Reclaimer, Tinybones Bauble Burglar,
Rakdos Joins Up), so **111 to evaluate**. Graded on the shared board
(claude.ai board deleted 2026-12-03 at the owner's request; re-render from builds/ to republish) (project `builds/zuko`, key C = deck 109).

## 1. The decision framework

Live vector of deck 109 at the start (2026-11-28, after the round-6 swaps and the Plains →
Swamp fix): interaction 19, card advantage 8, protection 4, hand attack 7, board power
137, avg MV 3.43, shape WIDE (43 creature copies, 17 evasive), tier floor A (100-card
thresholds A = interaction 12 / sum 19). Sources W 17 / B 23 / R 22; pips B 51, R 35, W 14.
`targets`: 18 gated effects, 0 thin — 23 creatures MV ≤3, 42 creature cards in all.

1. **Celes is the engine**: whenever one or more OTHER creatures enter FROM A GRAVEYARD or
   are CAST FROM a graveyard, a +1/+1 counter on EVERY creature you control (once per
   batch, so mass reanimation = one trigger). Reanimation, unearth, escape, mayhem,
   flashback-cast creatures, "cast from your graveyard" all count. Returning to HAND does
   not (it is a later hand cast). Blink / exile-return does NOT count (that is Zuko).
2. **A repeatable return beats a one-shot.** Every-turn / every-attack / every-death returns
   (Ayara flipped, Squee, Bloodghast, Phoenixes, Chainer, Lurrus) are the core; a one-shot
   reanimation spell needs a big target or a second mode to earn a slot.
3. **Self-returning creatures are both fodder and payoff.** A creature that comes back by
   itself (Bloodghast, Phoenix, Squee) fuels sacrifice outlets (Ayara, Woe Strider) and
   re-triggers Celes. Grade a sacrifice outlet by how many such creatures it can loop.
4. **Discard is the input; Celes herself discards on entering.** Our discard fills the yard
   (Necrogoyf, Archfiend, Spider-Man, Solphim pay off). Opponent discard is NOT our discard
   (the hand-attack line is 7 already, report-only).
5. **Card advantage is the thin axis (8).** A card that draws, or that turns the graveyard
   into cards, is worth more than another removal spell. Interaction (19 vs a 12 floor) is
   not short: an answer must be a better answer or also an engine piece.
6. **Graveyard hate on our own yard is the G-42 trap.** Exile-from-your-graveyard costs
   (escape, Kroxa and Kunoros's five) are paid deliberately; random self-exile is a cost.
7. **Colour:** B is the main colour (51 pips on 23 sources), R second, W light (17 sources,
   14 pips). A {W}{W} or {R}{R}{R} card is a real castability cost; read `consistency`.
8. **Board breadth:** 43 creature copies already; a new creature should replace a creature
   unless it is an engine. The deck is WIDE, so team effects (Celes counters, anthems) scale.
9. **Discard-then-cheat lowers the EFFECTIVE cost of big creatures only** (2026-11-28, owner's point): Celes, Necrogoyf and the loots bin a 6-7 drop that an UNCAPPED returner brings back for free. Only ~9 returners are uncapped (Sheoldred WO, Forum Necroscribe, Liliana Death's Majesty, Kroxa and Kunoros, Olivia, Ayara flipped, Soul Stone, Eldest Reborn, Scythe); 14 are capped at MV 3 / power 2. Engines that are not creatures (Smile, Liliana, Serra) and turns 1-3 still pay printed cost, and graveyard CASTS (Chainer, Lurrus, Valgavoth, Osteomancer, mayhem, escape) still pay mana. So: count big creatures as half-cost targets, never the engines.
10. **Structurally invisible:** Celes's counters, "cast from graveyard" and mayhem are not
   roles, so `cuts` under-reads recursive creatures. Grade those by hand.

## 2. Standing error list

- **Return to HAND is not a Celes trigger** (Liliana the Necromancer's −1, Zuko's Conviction unkicked, Doctor Jane Foster without lifegain). Grade the battlefield mode only.
- **'Exile it if it would leave' breaks the loop** (Isareth's corpse counter, finality counters): never point those at Bloodghast, Phoenix or Squee.

## 3. Cross-batch observations

- **Repeatable graveyard-cast engines are plentiful** (Serra Paragon, Osteomancer, Teshar, Valgavoth, Ninja Teen, Mischievous Lookout): the pile's best cards are engines, not one-shot spells.
- **White engines cost {W}{W}** (Serra Paragon, Bishop, Smile at Death, Archangel Elspeth): several together would push white past 17 sources (rule 7) — a manabase question at the end.
- **Lifegain line:** Valgavoth and Breathless Knight turn the deck's 14 incidental lifegain cards into a payoff for the first time.

## 4. Running verdicts

### Batch 1 (cards 1–30)

| Card | Celes | Note |
|---|---|---|
| Teshar, Ancestor's Apostle | ★★★ | 38 historic spells; returns MV ≤3 creature each |
| Twilight Diviner | ★★★ | token copy of each graveyard entry, once a turn |
| Serra Paragon | ★★ | a MV ≤3 permanent from the yard every turn; {W}{W} |
| Desperate Plea | ★★ | sac a recursive body: reanimate + destroy |
| Osteomancer Adept | ★★ | 2-drop, repeatable graveyard casts by foraging |
| Gravebreaker Lamia | ★★ | tutor to yard, yard casts {1} cheaper |
| Underworld Breach, Valgavoth, Elspeth Conquers Death, Ninja Teen, Scrounge for Eternity, Forum Necroscribe, Alex Wilder, Breathless Knight, Mischievous Lookout, Generous Revival, Call a Surprise Witness, Mila // Lukka | ★ | |
| Case of the Uneaten Feast, Leonardo, Bruna, Tinybones Pickpocket, Bringer of the Last Gift, Cauldron of Eternity, Cleric Class | ◇ | Cauldron bottoms our dying creatures (rule 6) |
| Norika, Lae'zel, Anti-Venom (WWWWW), Karlach, Archaeomancer's Spade | ✗ | |


### Batch 2 (cards 31–60)

| Card | Celes | Note |
|---|---|---|
| Smile at Death | ★★★ | every upkeep: two power ≤2 creatures back (12 qualify) |
| Bishop of Rebirth, Guardian Scalelord | ★★ | attack-trigger returns every combat |
| Bloodsoaked Champion, Haunt of the Dead Marshes | ★★ | 1-drop self-returning fodder |
| Feed the Bog | ★★ | replicate = one Celes trigger per copy |
| Scout for Survivors, Archangel Elspeth, Leonardo's Technique, Season of the Burrow, Slumbering Walker, Starfall Invocation, Tale of Tinúviel, Forsaken Miner, Scavenger's Talent, Purple Pentapus, Valgavoth's Faithful, Zuko's Conviction, Altar of Bhaal, Bonecaller Cleric, Nullpriest, Persist | ★ | |
| One Last Job, Doctor Jane Foster, Ascend from Avernus (WWW), Vat of Rebirth, Razorlash | ◇ | |
| Teyo, Invoke Justice (WWWW), Starfield of Nyx | ✗ | |

### Batch 3 (cards 61–90)

| Card | Celes | Note |
|---|---|---|
| Forgefire Automaton | ★★★ | {2}{B} prototype returns a power ≤2 creature every upkeep |
| Sidisi Regent, Xu-Ifit, Unforgiving One, Isareth | ★★ | repeatable cheap reanimators (Isareth exiles on leave) |
| Come Back Wrong | ★★ | removal + steal = Celes trigger + sac fodder |
| Grim Reaper's Scythe | ★★ | Zombie per graveyard exit |
| U.S.S. Reliant, Liliana Death's Majesty, Behold the Sinister Six!, Sheoldred Whispering One, Funeral Room // Awakening Hall | ★★ | |
| Blighted Nightmare, Too Evil to Stay Dead, Soulcoil Viper, Darklight Phoenix, Ruthless Technomancer, Terror of Towashi, Archpriest, Drana, Prison Break, Sheoldred (MOM), Rodolf | ★ | |
| Rat King, Resistance Is Futile, Evil Reawakened, Liliana the Necromancer (to hand), Rescue from the Underworld, Haunting Voyage, Rise of Sozin | ◇ | |

### Batch 4 (cards 91–111)

| Card | Celes | Note |
|---|---|---|
| Agadeem's Awakening | ★★ | modal land: costs a Swamp, not a spell slot |
| Flamewake Phoenix, Rekindling Phoenix | ★★ | return every turn (Celes counters meet ferocious) |
| Alesha, Who Laughs at Fate, Excava | ★★ | attack/end-step returns; Alesha's cap grows with counters |
| Black Sun's Twilight, Finale of Eternity, Phoenix Chick, Forgeborn, Lightning, Tomakul Phoenix, Necropanther, Fiendish Panda, Rite of the Moth, Grim Repriser, Venerable Warsinger | ★ | |
| Bloodfeather, Managorger, Everquill, Retriever Phoenix, Ascent of the Worthy | ◇ | |

## 5. Consolidated plan (live)

**Proposed package (12 swaps), previewed as one change:** interaction 19 → 15 (A floor 12), card
advantage 8, protection 4 → 3, board power 137 → 148, avg MV 3.43 → 3.44, legal.

| # | Out | In | Why |
|---|---|---|---|
| 1 | Terminal Agony | Desperate Plea | removal for removal, plus a reanimation |
| 2 | Electro's Bolt | Come Back Wrong | removal that steals = a Celes trigger + sac fodder |
| 3 | Sadistic Slash | Forgefire Automaton | a power ≤2 return every upkeep for {2}{B} |
| 4 | Lightning Axe | Bloodsoaked Champion | 1-drop for 1-drop; self-returning fodder |
| 5 | Spider-Gwen | Xu-Ifit | rummage → reanimate any creature each turn |
| 6 | Grand Nagus Zek | Sidisi, Regent of the Mire | Treasures thinned; Sidisi chains a return every turn |
| 7 | Lorehold | Teshar | 38 historic spells each return a MV ≤3 creature |
| 8 | Bitter Triumph | Unforgiving One | every attack returns MV ≤ modified creatures |
| 9 | 1 Swamp | Agadeem's Awakening | land that is a late mass return |
| 10 | Boros Charm | Alesha, Who Laughs at Fate | end-step return, cap grows with counters |
| 11 | Dalkovan Outrider | Twilight Diviner | token copy of every graveyard entry |
| 12 | Necrogoyf | Smile at Death | two power ≤2 returns every upkeep |

**Tier 2 (bench / alternatives):** Serra Paragon, Bishop of Rebirth, Guardian Scalelord,
Osteomancer Adept, Gravebreaker Lamia, Grim Reaper's Scythe, Rekindling Phoenix, Flamewake
Phoenix, Excava, Feed the Bog, U.S.S. Reliant, Behold the Sinister Six!, Liliana Death's
Majesty, Sheoldred Whispering One, Funeral Room, Isareth, Haunt of the Dead Marshes, Valgavoth.

**Protect (the ranking cannot see their value):** Ayara, Ral Zarek, Solphim, Orcus (owner's
round 6); Chainer, Lurrus, Alesha Who Smiles (header); Bloodghast, Squee, Phoenix of Ash, Woe
Strider, Kroxa (recursive fodder, rule 3); Spider-Verse (copies graveyard casts); The Soul Stone.

**Open:** card advantage stays 8 — the pile is engines, not draw. White adds (Teshar, Smile at
Death) are offset by cutting Boros Charm and three red burn spells; re-run `consistency` after.
