# Celes pile — analysis (TEMPORARY working doc)

**Status: IN PROGRESS.** Delete once the swaps land and the findings are folded into deck
109's `#: notes:` block. A scratchpad, not a source of truth — decks/ are.

**Source list:** the owner's 2026-11-28 paste appended to deck 109's list (114 cards);
3 were already on the `builds/zuko` board (Astelli Reclaimer, Tinybones Bauble Burglar,
Rakdos Joins Up), so **111 to evaluate**. Graded on the shared board
https://claude.ai/artifact/LqgRVwYXwUiHyvSA5cGTCa (project `builds/zuko`, key C = deck 109).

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
9. **Structurally invisible:** Celes's counters, "cast from graveyard" and mayhem are not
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

## 5. Consolidated plan (live)

(after the last batch)
