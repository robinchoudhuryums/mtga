<!-- status: AWAITING-OWNER deck=127 since=2026-12-31 -->
# Goatnapper pile — analysis (TEMPORARY working doc)

**Status: AWAITING-OWNER.** Graded 2026-12-31; nothing applied. Delete once the swaps land and the findings are in deck 127's
`#: notes:`. Per-card grades and reasons live on the board (`builds/kid-napping`), not here.

**Source list:** 61 cards pasted by the owner: 2 already in the deck (Zada, Birgi), 5 already on the board (Captivating Crew,
Discordant Piper, The Fire Crystal, Urabrask the Hidden, Kindred Charge), 54 new.

## 1. The decision framework
1. **Price = coloured pips.** Each Goat takes {1} off the generic part, so {3}{R} is {R} at three Goats and {2}{R}{R}{R} never drops
   under {R}{R}{R}. ABILITIES are never discounted.
2. **The loop is short of BODIES, not untaps.** Goatnap on the commander untaps her; each round needs a new non-Goat creature. In
   the goldfish test another steal spell moved Goats and loop rate by about nothing; a body maker did.
3. **A Goblin token is not a Goat, so it is fuel.** Changelings and the commander are Goblins, so "for each Goblin" text counts them.
4. **Steal effects need an outlet.** Repeating ones: Woe Strider, Goblin Bombardment, Yawgmoth, Warren Soultrader, Rakdos (once a
   turn), Phyrexian Tower. The commander already conjures one steal a turn, so a steal card must bring something else.
5. **Copy effects: does the copy stay legendary?** Only a nonlegendary copy (Tempestra) can copy the commander; the copy also
   repeats "Spells you cast have affinity for Goats", and each instance of affinity counts.
6. **Do not grade on Kiki-Jiki, Paradox Engine, Stalactite Dagger or Chaos Warp**: the owner marked all four as cuts.

## 2. Measurements (goldfish, 40,000 games each, no opposing removal; differences under 0.2 Goats are noise)
| list | Goats T9 | endless loop by T9 |
|---|---|---|
| as built | 11.6 | 9% |
| one steal spell for Chaos Warp (six tried) | 11.5–11.6 | 9% |
| Krenko, Mob Boss for Chaos Warp | 12.5 | 9% |
| Paradox Engine cut for a card that does nothing here | 9.4 | 9% |
| six of the owner's marks in (Vision, Iron Man, Great Work, Rite, Guttersnipe, Howlsquad) | 12.6 | 22% |
| the same plus Krenko and General Kreat | 13.5 | 22% |
| the same without Paradox Engine | 10.9 | 22% |

Not modelled: Kiki-Jiki, Tempestra, opposing removal, the cards Clues and Treasures would add.

## 3. Cross-batch observations
- The pile has a second deck in it (steal and sacrifice: 11 steal spells). Not proposed: the commander does that job alone.
- `classify_roles` finds no role on Krenko, Mob Boss ("{T}: Create X ... tokens"). Possible hole, not fixed here.

## 4. Consolidated plan (live)
Suggested on the board (six swaps, all legal, floor stays A, interaction stays 13, card advantage 9 → 8 with the owner's six):
| add | cut | why the cut |
|---|---|---|
| Krenko, Mob Boss | Taurean Mauler | grows only when the opponent casts spells |
| Grub's Command | Bedevil | same removal; loses instant speed and the planeswalker answer |
| Munitions Expert | Nameless Inversion | both scale small; the Expert leaves a body |
| Tempestra, Dame of Games | Metallic Mimic | +1/+1 counters do nothing for the loop |
| General Kreat, the Boltbringer | Sizzling Changeling | a plain body with a small death bonus |
| Song-Mad Treachery | one Mountain | a red source that enters tapped, or a steal |

The owner's marks and their cuts: Vision/Chaos Warp, Rite/Insurrection, Iron Man/Kiki-Jiki, Great Work/Zealous Conscripts (it loses its
combo if Kiki-Jiki goes), Guttersnipe/Stalactite Dagger, Howlsquad/Changeling Outcast. **Argue for keeping Paradox Engine.** Marked
but weaker than this pile's best: Bloodline Pretender, Bloodline Bidding, Dominion Infiltration, Torment of Hailfire.

**PROTECT (cuts ranks them low, or the owner's marks touch them):** Paradox Engine (measured above); Jeska's Will; Diabolic Intent.
