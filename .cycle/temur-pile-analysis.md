<!-- status: DRAFTED deck=111 since=2026-12-03 -->
# Temur Dragons pile — analysis (TEMPORARY working doc)

**Status: DRAFTED as deck 111 (Temur's Roar, 2026-12-03); board attached (key E -> 111).** Delete once the
deck is drafted and the findings are folded into its `#: notes:`. A scratchpad, not a source of
truth — decks/ are. Board: `builds/temur` (seed deck, key E: Eshki, Temur's Roar), published at
https://claude.ai/artifact/BZuPNeFfvPf3rmPcg5fpp2 (republished 2026-12-04: Arixmethes swapped in for Arcane Signet; 11 more candidates added, cheap high-power creature casts plus four spice picks, each with a dashed cut suggestion) (all card images uploaded, large ones included).

**Source list:** the owner's 86-card paste (commander + 85), all Historic Brawl legal; 46 unowned
(ownership is information only). 37 of the cards already sit in other decks, which is no reason to
drop them here: copies are shared across decks.

## 1. The decision framework

1. **Eshki's number is the creature SPELL'S printed power, and only a CAST counts.** Each creature
   spell puts a counter on Eshki; power 4+ also draws, power 6+ also deals Eshki's power to each
   opponent. A cheat that PUTS a creature onto the battlefield (Ureni of the Unwritten's dig,
   Sarkhan's -8/-9, Dragonstorm, Genesis Ultimatum, Illuna's mutate dig, Magda) gives Eshki
   nothing; a free CAST (Dracogenesis, Breaching Dragonstorm, Korlessa's top-of-library, Quandrix's
   cascade) does. An X creature (Goldvein Hydra) is cast at power 0. Pile: 35 creatures at power
   4+, 15 at power 6+.
2. **Printed MV over-reads the Dragons; the pile pays less.** Average nonland MV 4.84 (46 cards at
   5+), so a card that makes the next one cheaper is worth more than its body: Sarkhan, Soul
   Aflame and Fearsome Whelp (Dragons), Temur Battlecrier (per power-4 creature), Dragonstorm Globe,
   Dragonweave Tapestry and Maelstrom (Dragon mana), Desolation of Smaug (four Dragon mana),
   Earthquake Dragon (its own discount), Dracogenesis (free). Target: 37 lands plus ~10 ramp pieces.
3. **The second number is the DRAGON count** (32 in the pile): Miirym, Lathliss, Scourge of
   Valkas, Lozhan, Sarkhan, Dragon Ascendant, Korlessa, the Dragonstorm enchantments' return
   clause, Ureni's Counsel's discount, Earthquake Dragon's discount all read it. Keep 25+.
4. **Brawl is 1v1 at 25 life.** Eshki's burn (his power, growing by one per creature cast) ends a
   game in three or four big casts. The opponent's commander comes back, so cheap PERMANENT answers
   and instant speed matter; the tier floor wants interaction 12+ at 100 cards.
5. **Cards that fight the plan (G-42):** Draconic Visitor turns every Treasure into a 5/5 Dragon,
   which spends the Treasure ramp; Stonehide Ancient bounces every NON-Dragon creature, Eshki
   included; Dragonback Assault and Desolation of Smaug deal 3 to non-Dragons, which kills an
   ungrown Eshki. Each is still playable — the cost is named on its reason.
6. **Off-plan clusters, not grading noise:** spells (Storm, Iroh, Grand Lotus, Spinerock's copy,
   Quandrix's grant, Galazeth, Riku, Song of Creation), enchantments (Dathon), landfall (Omnath),
   Adventures (Beluna), cascade (Averna), Dwarves (Magda, Brazen Outlaw). None is deep enough to be
   a second deck in this pile.

## 2. Standing error list
- Omens (Stonehide Ancient, Whirlwing Stormbrood, Cunning Azurescale) are NOT Adventures:
  Beluna's discount and Seek Thrills miss them.
- North Wind Avatar's "card from outside the game" finds nothing: Brawl has no sideboard.
- Korlessa's colour identity is G/U: she cannot be the commander of a red deck, but plays in it.

## 3. Cross-batch observations — the commander question
| Commander | Cost | What it reads | For | Against |
|---|---|---|---|---|
| **Eshki, Temur's Roar** | {G}{U}{R} | creature casts (power 4 / 6) | Cheap to cast and recast; 35 draw triggers and 15 burn triggers in the pile; a real clock at 25 life | A 2/2 that must grow; reads casts only (Rule 1) |
| Miirym, Sentinel Wyrm | {3}{G}{U}{R} | nontoken Dragons entering | Doubles every Dragon's enters trigger (Scourge, Atarka, Ureni) | Six mana, every recast +{2}; a value engine, not a draw engine |
| Ureni of the Unwritten | {4}{G}{U}{R} | Dragons on top 8 | Free Dragons on enter and attack | Seven mana; nothing below 7 |

**Recommendation: keep Eshki.** He is the only one of the three that is online on turn 3, draws
from the deck's core number, and is cheap to recast after removal; Miirym is better in the 99,
where its copies also trigger Scourge and Lathliss.

## 4. Running verdicts
All 85 graded on the board (`builds/temur`), each with its reason: ★★★ 11 · ★★ 17 · ★ 27 · ◇ 17 ·
△ 7 · ✗ 6. Eshki's pile 65 (3 lands), doesn't-fit 20.

## 5. Consolidated plan (live)
**Measured core** — the 52 nonland ★ or better cards plus three lands, on a scratch list with 34
basics: floor A on interaction 12 (+3 unread) and card advantage 8, board power 157, average MV
4.89. Gaps: **no answer to an artifact or enchantment, nothing removed for good**, and 2
instant-speed answers.

**Adds from outside the pile (~10 slots):**
- Interaction (owned first): Chaos Warp (any permanent, instant), Seedship Impact ({1}{G} instant,
  artifact/enchantment, ramp token), Pick Your Poison ({G}: artifact, enchantment or FLIER edict),
  Damage Control Crew (exile artifact/enchantment, or return a 4+ MV card — a Dragon). Crafts:
  Beast Within (any permanent), Krosan Grip.
- Ramp: Herd Heirloom (owned: creature mana, and power-4 creatures draw on hits), Arcane Signet
  (owned), Wrenn and Realmbreaker (owned).
- Lands: 37 total; the pile brings Ketria Triome, Frontier Bivouac and Maelstrom. Choose the rest
  in the draft (`suggest --lands`, `consistency --tempo`).

**Protect list** (the cut ranking cannot see their value): Temur Ascendancy and Temur Battlecrier
(they read the power-4 count), Sarkhan, Soul Aflame and Dragonstorm Globe (cost and counters),
Breaching Dragonstorm and Dracogenesis (free CASTS feed Eshki, Rule 1), Lathliss and Miirym.

**Next step:** the owner picks the commander and marks the board; `/draft-deck` then builds the
100 and `builder.py attach temur E <id>` swaps the real deck in under the same key.

## 6. Cheap high-power casts (2026-12-04)
Eshki reads the creature SPELL'S power on the stack, so a big creature cast for little mana gets the draw
and the burn. It does NOT trigger on a Vehicle or Spacecraft (an artifact spell until crewed or stationed),
nor on anything put onto the battlefield (unearth, reanimation, discover's own put-into-hand). On the board:
- Alternative costs: Overlord of the Hauntwoods / Floodpits (impending: the not-a-creature clause works only
  on the battlefield), Bygone Colossus and Anticausal Vestige (warp), Uro (escape, in the deck).
- Static "not a creature" on the battlefield only: Thassa, Deep-Dwelling (Gods), Arixmethes (in the deck).
- Power counted on the stack: Sandman, Mythweaver Poq, Lumra (lands), Kraven, Proud Predator (greatest MV).
- Cost reduced by power: Ghalta, Primal Hunger, Mitotic Ultimus.
- Perpetual power in hand (Alchemy; perpetual changes ride onto the stack): Grow Old Together, Hardened
  Bonds, Rothga (order its boon above Eshki's trigger).
- Free casts: Trumpeting Carnosaur's discover (the found spell is cast).
Considered and left off: Keranos, Nylea, Purphoros, Xenagos (more Gods), Zendikar Incarnate, Mirkwood
Pathmaker, Veteran Charger, Garruk, Wrath of the Wilds, U.S.S. Discovery (a Spacecraft: no trigger itself,
though its discover casts can).

## 7. Whole-deck regrade (2026-12-04)
All 78 off-deck board cards regraded against the current list, on what each does for the whole deck, not only
Eshki. Top tier: Garruk's Uprising and Monstrous Vortex (both owned). Draconic Visitor changed several grades:
every artifact token becomes a 5/5 flying Dragon, so Treasure and Food makers (Tireless Provisioner, The Misty
Mountains Cold, Jolene, Old Gnawbone) now make Dragons. Cut pool, owner keeps aside: Herd Heirloom, Genesis
Ultimatum, Earthquake Dragon, Trap Essence, Dragonback Assault (3 to each creature, yours too).

