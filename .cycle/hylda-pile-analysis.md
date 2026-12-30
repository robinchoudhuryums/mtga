<!-- status: AWAITING-OWNER deck=126 since=2026-12-30 -->
# Hylda pile — analysis (TEMPORARY working doc)

**Status: AWAITING-OWNER.** All seven recommended swaps and the 15 snow basics are APPLIED (2026-12-30). The owner keeps
Kiora, so Virtue of Loyalty replaced Quiet Contemplation instead. Five of the owner's board picks are APPLIED too: Cyclonic
Rift, Faramir, Gold-Forged Thopteryx, Namor and Lavinia, for Swords to Plowshares, Dreamshackle Geist, Swiftfoot Boots, Master of
Waves and Ornithopter of Paradise. The board was then re-graded (195 cards) and the five swaps in §6 were APPLIED too.
Nothing is open except the owner's remaining board marks. Delete once the findings are folded into deck 126's `#: notes:`.

**Source list:** `.cycle/hylda-pile.txt` (147 names: 15 already in deck 126, 5 already on its bench, 127 graded).
Per-card reasons and verdicts live in `builds/cold-shoulder` (key H), not here.

## 1. The decision framework
1. **The number is mana per Hylda trigger**, tap cost plus {1}. Free taps, {1} taps and taps that draw a card are the
   good ones. A stun counter without a tap is worth nothing extra.
2. **Untap effects count double**: a tapper that works on both turns is two triggers. The deck ran one (Unstoppable Plan)
   plus Captain America.
3. **Artifacts and instants work at once; a creature tapper waits a turn.**
4. **"Enters tapped" effects clash**: the creature was never untapped, so Hylda does not trigger.
5. **Every body that enters is worth something**: Zhalfirin Decoy, Kapsho Kitefins, Junk Winder, Intruder Alarm.
6. **Interaction is already deep** (22, the A line is 12), so removal that leaves nothing to tap is not a gain.
7. **Counts at grading:** 37 noncreature spells, 14 instants and sorceries, 16 legends besides Hylda, 10 enchantments,
   6 fliers, 5 Soldiers, 0 Birds, 5 planeswalkers.
8. **Snow:** 15 snow basics plus 4 fetch lands give a snow source by turn three 89% of the time, three by turn five 42%.
   One-snow costs work, three-snow costs do not.

## 2. Standing error list
- Blinking a tapper does not help: the returned creature has to wait a turn. Only artifacts and enters triggers gain.
- Kitnap taps the creature after you control it, so Hylda does not trigger.
- Rapier Wit stuns only on your own turn.
- Tokens returned by The Eagles Are Coming! do go to hand first, so they still make a 4/4.

## 3. Cross-batch observations
- **About 35 cards are a white-blue fliers and Birds deck** (Kastral, Watcher of the Spheres, Thunderclap Wyvern, the
  Eagles, both Wan Shi Tongs, Kykar, Inniaz). That is the Birds idea already on hold, with Kastral as commander.
- The snow cluster (16 cards) is too thin in white-blue on its own; Icebind Pillar is the part that fits here.
- Prop Room and Virtue of Loyalty untap your side outside your untap step, so Intruder Alarm becomes a one-sided lock.

## 4. Consolidated plan
**Recommended (7 swaps plus the basics), measured together:** legal; floor A; interaction 22 to 19, card advantage 11 to 9,
protection 6 to 5, average mana value 3.02 to 2.97; the mana does not change beyond sampling noise.
| add | cut |
|---|---|
| Dazzling Theater // Prop Room | Time of Ice |
| Virtue of Loyalty | Kiora Bests the Sea God |
| Icebind Pillar | Arashin Sunshield |
| Rapier Wit | Teferi, Hero of Dominaria |
| Consider the Prime Directive | Three Steps Ahead |
| The Eagles Are Coming! | Slip Out the Back |
| The Mind Stone | Mind Stone |
| 8 Snow-Covered Island, 7 Snow-Covered Plains | 8 Island, 7 Plains |

**Optional:** both applied 2026-12-30 (Faramir, Gold-Forged Thopteryx).
**Protect (the ranking cannot see why):** Intruder Alarm, Zhalfirin Decoy, Palladium Myr, Unstoppable Plan, Narcolepsy.

## 6. Suggested after the re-grade (2026-12-30, all five APPLIED)
| Out | In | Why |
|---|---|---|
| Ultimecia, Temporal Threat | Roaming Throne | names Human, so every Hylda trigger happens twice |
| Ob Nixilis, the Ascended | Spark Double | a second Hylda without the legend rule |
| Floodpits Drowner (owner's cut mark) | Thousand-Year Elixir | tappers work the turn they land; a second use each turn |
| Halo Fountain | The One Ring | strongest card draw; Unstoppable Plan untaps it |
| Niblis of Frost | Ojutai Exemplars (owner's add mark) | 37 noncreature spells against 15 instants and sorceries |

Package preview: floor A, interaction 20 to 18, card advantage 9 to 8, protection 5 to 7, board power 63 to 58, avg MV 3.05 to 3.00.
The first three came from searching the pool for trigger copies, legend-rule copies and haste for abilities, which the pile did not
cover. Next in line: Kykar, then Mother of Runes if Hylda keeps dying. Keep Talisman of Progress (owner marked it as a cut).
`deck.py lands 126` finds no land swap worth making.

## 7. The owner's remaining add marks, re-checked (2026-12-30)
APPLIED: Ace Flockbringer for Raft Security Officer (the owner chose the cut).
APPLIED: Frost Titan for Suppression Ray (costs the half-land; a fourth land by turn four falls 57.2% to 54.5%).
Icewrought Sentry stays (it grows +2/+1 per creature tapped, attacks into the board those taps cleared, and blocks after).

## 8. Mana rocks against mana creatures (2026-12-30, NOT applied)
Seven effects here untap a mana creature (Unstoppable Plan, Teferi, Captain America, Virtue of Loyalty, Prop Room, Intruder Alarm,
Thousand-Year Elixir); two untap a rock. Every mana creature is also a piece of the Alarm combo: with one, all pieces are among 30
cards seen 7.4% of the time, with two 11.6%. Suggested:
- **Ornithopter of Paradise for Azorius Signet** (Talisman makes mana by itself and pays Hylda's {1}; the Signet needs {1} first).
- **Search for Glory for Ring of the Lucii** (the deck has 13 four-drops, and the two-mana rocks stay).
  The cost: the Ring is also a repeatable tapper, at {2} plus the two mana it did not make.
- Optional: Geist of Saint Thalia for No More Lies (31 of 37 noncreature spells cost {1} less).
Do not cut a two-mana rock for a card that makes no mana: an accelerant by turn two falls from 29% to 22.5%.
Other mana creatures read: Urza Lord High Artificer, Bronze Walrus, Alloy Myr, Page, Omen Hawker (mana for abilities only).

## 9. Every add and bench card re-read in full (2026-12-30, 17 adds + 26 bench, NOT applied)
Supersedes the cuts in §8. Suggested, best first:
1. **Urza, Lord High Artificer for Ring of the Lucii** (same four mana; card advantage 8 to 9).
2. **Ornithopter of Paradise for Azorius Signet** (unchanged from §8).
3. **North Pole Patrol for No More Lies** (untaps a land, a tapper or The One Ring for free; interaction 19 to 18).
4. **Search for Glory for Faramir** (closer).
5. Spice: **Paradox Engine for Virtue of Loyalty** (14 nonland tap abilities; two or more seen by turn six 58%).
The first three give four mana creatures: all Intruder Alarm combo pieces among 30 cards 17.5%, from 7.4%.
Next in line: Burden of Guilt (a combo tapper with Palladium Myr), Seasoned Cryomancer, Cavalier of Dawn, Esper Sentinel, Halo Fountain.
Correction: the deck has SIX counterspells, not eight; the tool also counts Frost Titan, T'Pol and Lavinia as counter effects.

## 10. Third round (2026-12-30)
APPLIED by the owner: North Pole Patrol for No More Lies, Urza for Azorius Signet (not for Ring of the Lucii as suggested).
Suggested next: **Kykar, Zephyr Awakener for Faramir** (a second Namor on 35 noncreature spells) and **Ornithopter of Paradise for
Ring of the Lucii** (the Signet cut left three two-mana accelerants: one by turn two on the play 22.5%, back to 29.0% with it).
Search for Glory drops behind both. Optional spice is still Paradox Engine for Virtue of Loyalty.

## 11. Fourth round and the lands (2026-12-30)
APPLIED by the owner: Kykar for Rapid Hybridization, Esper Sentinel for Rapier Wit, Ornithopter of Paradise for Ring of the Lucii.
Interaction 18 to 17, card advantage 9 to 10, avg MV 3.08.
Lands: nothing needs fixing (tapped lands cost 2.0 points a card, roster median 2.7). Suggested, NOT applied:
- **Sink into Stupor for one Snow-Covered Plains** (mana +0.1, interaction 17 to 18; W sources 26 to 25, U 28 to 29).
- Optional: Windswept Heath for one Snow-Covered Island (+0.3).

Fair trades but not upgrades: Cavalier of Dawn for Stroke of Midnight. The other marked adds stay out.
