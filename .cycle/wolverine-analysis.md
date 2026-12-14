<!-- status: DRAFTED deck=114 since=2026-12-08 -->
# Wolverine, Best There Is — pile analysis (TEMPORARY working doc)

**Status: DRAFTED into deck 114 (2026-12-08); awaiting owner picks for tuning** (board https://claude.ai/artifact/5G3gYxop8AX1ocJ4PU9uay — the recommended 64 are posted as dashed add suggestions). Delete once the deck is drafted and the findings are folded into its
`#: notes:` block. A scratchpad, not a source of truth — decks/ are.

**Source list:** the owner's 179-card pile (2026-12-08). Board project `builds/wolverine`, a
SEED (Historic Brawl, R/G, commander Wolverine, Best There Is) until `/draft-deck` writes the
deck. Not deduplicated against other decks: this is a NEW deck and the collection is shared, so
a card another deck runs is still a candidate here. All 179 are Historic Brawl-legal and inside
R/G identity (checked 2026-12-08).

**Commander text:** {1}{R}{G} 2/2 — "Unrivaled Lethality — Double all damage Wolverine would
deal. At the beginning of each end step, if Wolverine dealt damage to another creature this
turn, put a +1/+1 counter on him. {1}{G}: Regenerate Wolverine."

## 1. The decision framework

1. **The deciding number is whether a card makes WOLVERINE deal damage to a creature.** His
   damage is doubled, so a fight or bite aimed through him is removal at twice his power, and it
   triggers his end-step +1/+1 counter, so every one also grows him. A fight/bite that lets you
   pick the creature is an engine card; one that only reads "a creature you control with the
   greatest power" works when he is the biggest.
2. **Damage doublers multiply with Unrivaled Lethality** (2× → 4×). Read each one's SCOPE:
   "sources you control" and "creatures you control" both reach him; "to opponents" reaches only
   his attacks, not fights; a type-scoped one (Giants, Dinosaurs) reaches him only if he has the
   type (he is a Mutant Berserker Hero).
3. **Regenerate covers destroy and lethal damage only.** It does nothing against exile,
   -X/-X, bounce, sacrifice/edicts or "can't be regenerated". Protection that covers those
   (hexproof, protection, ward, phasing) is worth more than indestructible, which regenerate
   mostly duplicates.
4. **Brawl has no commander damage**: the kill is 25 life. Doubled damage makes Wolverine a
   fast clock IF he connects, so trample/evasion grants and pump count double (+N power is +2N
   damage). Extra combats multiply it again.
5. **Singleton 100: redundancy is virtual copies (G-46).** Targets for the draft: ~10–14
   fight/bite effects, ~10 ramp/fixing, a protection suite of ~5–7, and real card advantage
   (R/G's weak axis — count it).
6. **A fight/bite card needs a creature.** If Wolverine is dead or answered, other high-power
   creatures substitute, so body count and power matter; a generic "creature you control"
   effect beats a Wolverine-only one when the commander is off the table.
7. **R/G's structural holes:** answers to noncreature permanents (artifact/enchantment hate is
   the colours' one route), flying blockers (reach), and card advantage. Value cards that cover
   these above their raw power.
8. **He starts as a 2/2.** Early, a one-sided BITE (he deals damage, takes none) beats a FIGHT
   (he takes damage back and needs {1}{G} to regenerate). Pump and +1/+1 counters before a fight
   are what make him both survive and scale; each counter is +2 damage on every future hit.
9. Ownership is information only (Player Profile).

## 2. Standing error list

- **A spell or a planeswalker is the damage SOURCE, not Wolverine.** Fling, Kazuul's Fury,
  Worldsoul's Rage and Minsc & Boo's −2 deal their own damage, so Unrivaled Lethality does not
  double them. Only "target creature you control deals damage" (bite), fight, and his own combat
  damage are doubled.
- **Scope of a doubler decides whether it reaches fights** (rule 2). Fiendish Duo and Goblin
  Goliath double damage to OPPONENTS only (attacks, not fights); Calamity Bearer is Giants only.
- **Wolverine, Fierce Fighter and Wolverine, Claws Out are different cards**: Unrivaled Lethality
  doubles the commander's damage only; their own damage is undoubled.

## 3. Cross-batch observations

- **Two multipliers stack:** POWER doublers (Xenagos, Unnatural Growth, Bulk Up, Epic Fight)
  and DAMAGE doublers (Gratuitous Violence, Absorbing Man and Titania, Twinflame Tyrant,
  Mjölnir, Collective Inferno naming Mutant, Raphael the Muscle). With his own doubling, one of
  each turns a 4-power Wolverine into a 32-damage fight. Six damage doublers is plenty;
  more is redundant against a 25-life opponent.
- **Fight/bite depth is the pile's strength:** 22 at ★+, 17 at ★★★. One-sided bites (Ram
  Through, Bionic Blow, Stump Stomp, Signature Slam, Tandem Takedown, Hunter's Talent, Pain for
  All, Garruk −2) beat fights early (rule 8).
- **The Mutant sub-theme is real but shallow**: Collective Inferno and Wolverine, Claws Out key
  on Mutants; Wolverine himself is one, so both work even with no other Mutant. ~8 Mutants in
  the plan.
- **R/G holes are covered from the pile itself**: fliers (Konstrari Charm, Twinflame Tyrant,
  Cactusfolk Sureshot's reach), artifacts/enchantments (Collective Resistance, Hull Breach,
  Origin of Metalbending), card advantage (Neyith, Return of the Wildspeaker, Bitter Work,
  Nylea, Domri Rade, Cosmic Cube, Hunter's Talent level 3).
- **No variant signal**: the Werewolf cluster (Rahilda, Tovolar, Kessig Naturalist) is three
  cards; the TMNT go-wide cards are too few to carry a second deck.
- **No lands in the pile** beyond two modal spell/lands (Stump Stomp, Kazuul's Fury): the
  manabase is `/draft-deck`'s job (`suggest --lands` on the drafted deck).

## 4. Running verdicts

Legend: ★★★ take · ★★ strong · ★ real · ◇ situational · △ marginal · ✗ out

### Batch 1 (cards 1–30)

| Card | Verdict | Group |
|---|---|---|
| Wolverine, Claws Out | ★★ | Mutant support |
| Wolverine, Fierce Fighter | ★★ | Fight / bite |
| Bulk Up | ★★ | Power doubling |
| Tifa's Limit Break | ★★ | Power doubling |
| Devilish Valet | △ | Off-plan |
| Temur Battle Rage | ★★ | Finisher |
| Tifa Lockhart | ◇ | Bodies |
| Epic Fight | ★★★ | Fight / bite |
| Mightform Harmonizer | ★★ | Power doubling |
| Reckless Amplimancer | △ | Bodies |
| God-Eternal Rhonas | ★ | Bodies |
| Unnatural Growth | ★★★ | Power doubling |
| World War Hulk | ★★ | Power doubling |
| Neyith of the Dire Hunt | ★★★ | Card advantage |
| The Skullspore Nexus | ★ | Power doubling |
| Exponential Growth | ★★ | Finisher |
| Zopandrel, Hunger Dominus | ★ | Power doubling |
| Grunn, the Lonely King | △ | Bodies |
| Targ Nar, Demon-Fang Gnoll | △ | Bodies |
| Rahilda, Wanted Cutthroat | △ | Off-plan |
| Markov Blademaster | △ | Bodies |
| Mjölnir, Hammer of Thor | ★★★ | Damage doubling |
| Efreet Flamepainter | ◇ | Card advantage |
| Calamity Bearer | ✗ | Damage doubling |
| Seifer Almasy | ★★ | Finisher |
| Charging Tuskodon | △ | Bodies |
| Collective Inferno | ★★ | Damage doubling |
| Raphael, the Muscle | ★★ | Damage doubling |
| Gratuitous Violence | ★★★ | Damage doubling |
| Twinflame Tyrant | ★★★ | Damage doubling |

### Batch 2 (cards 31–60)

| Card | Verdict | Group |
|---|---|---|
| Fiendish Duo | ★ | Damage doubling |
| Goblin Goliath | ◇ | Damage doubling |
| Absorbing Man and Titania | ★★★ | Damage doubling |
| Artillery Enthusiast | ★ | Evasion |
| Cacophony Scamp | △ | Off-plan |
| Convenient Target | ◇ | Evasion |
| Garruk, Savage Herald | ★★★ | Fight / bite |
| Thorn Elemental | △ | Bodies |
| Invasion of Ikoria | ★★ | Ramp / tutor |
| Proud Wildbonder | ◇ | Evasion |
| Gornog, the Red Reaper | △ | Off-plan |
| Michelangelo, Mutant BFF | ★ | Mutant support |
| Questing Beast | ★★ | Bodies |
| Full Steam Ahead | ◇ | Finisher |
| Flopsie, Bumi's Buddy | ◇ | Evasion |
| Sunder Shaman | ★ | Interaction |
| Casey Jones, Back Alley Brute | ◇ | Bodies |
| Red Hulk | ◇ | Bodies |
| X-23, Deadly Weapon | ◇ | Mutant support |
| Hulk, Brutal Brawler | ★ | Bodies |
| Heiko Yamazaki, the General | △ | Off-plan |
| Sigil of Valor | ◇ | Evasion |
| Bilbo's Ring | ★★ | Protection |
| Demonic Ruckus | ★ | Evasion |
| Ferocious Tigorilla | △ | Bodies |
| Wilson, Bear Comrade | ◇ | Bodies |
| Mutable Pupa | △ | Off-plan |
| Lukamina, Moon Druid | △ | Ramp / tutor |
| Eater of Virtue | △ | Off-plan |
| Crystalline Giant | △ | Bodies |

### Batch 3 (cards 61–90)

| Card | Verdict | Group |
|---|---|---|
| Fiendlash | ★★ | Fight / bite |
| Fling | △ | Off-plan |
| Raubahn, Bull of Ala Mhigo | ◇ | Equipment |
| Iron Fist, Living Weapon | ◇ | Bodies |
| Jack of Hearts, Volatile Hero | ◇ | Bodies |
| Kazuul's Fury | ★ | Ramp / tutor |
| Origin of Thor | ★★ | Finisher |
| Pain for All | ★★★ | Fight / bite |
| Voldaren Thrillseeker | ◇ | Bodies |
| Sif's Spearmaster | ◇ | Bodies |
| Nibelheim Aflame | ★★ | Interaction |
| Thorin, Mountain-king | ★ | Equipment |
| Combustion Man | ◇ | Interaction |
| Chandra's Ignition | ★★★ | Interaction |
| Lukka, Coppercoat Outcast | ◇ | Card advantage |
| Surtland Flinger | △ | Off-plan |
| Terror of the Peaks | ★★ | Bodies |
| Bionic Blow | ★★★ | Fight / bite |
| Galuf's Final Act | ◇ | Protection |
| Hunter's Talent | ★★★ | Fight / bite |
| Ram Through | ★★★ | Fight / bite |
| Marwyn, the Nurturer | △ | Ramp / tutor |
| Signature Slam | ★★★ | Fight / bite |
| Tandem Takedown | ★★★ | Fight / bite |
| Topiary Lecturer | ◇ | Ramp / tutor |
| Exuberant Wolfbear | ✗ | Off-plan |
| Galion, Elvenking's Butler | ◇ | Bodies |
| Momentous Fall | ◇ | Card advantage |
| Renata, Called to the Hunt | ◇ | Bodies |
| Ashaya, Soul of the Wild | ◇ | Ramp / tutor |

### Batch 4 (cards 91–120)

| Card | Verdict | Group |
|---|---|---|
| Greensleeves, Maro-Sorcerer | ◇ | Bodies |
| Return of the Wildspeaker | ★★★ | Card advantage |
| Goldvein Hydra | ★ | Bodies |
| Arni Slays the Troll | ★★★ | Fight / bite |
| Stump Stomp | ★★★ | Fight / bite |
| Ravenous Tyrannosaurus | ★ | Bodies |
| Cosmic Cube | ★★ | Card advantage |
| Song of Freyalise | ◇ | Ramp / tutor |
| Thunderous Velocipede | ★ | Bodies |
| Cheering Crowd | △ | Ramp / tutor |
| The Last Agni Kai | ★★★ | Fight / bite |
| Smellerbee, Rebel Fighter | ◇ | Card advantage |
| Algorithmic Ferocity | ★★★ | Fight / bite |
| Meltstrider's Resolve | ★★★ | Fight / bite |
| Inscription of Abundance | ★★★ | Fight / bite |
| Fight Rigging | ★★ | Power doubling |
| Pitiless Fists | ★★ | Fight / bite |
| Outmuscle | ★★ | Fight / bite |
| Troll Negotiations | ★★ | Fight / bite |
| Vorinclex | ★★ | Ramp / tutor |
| Primal Might | ★★★ | Fight / bite |
| Domri, Anarch of Bolas | ★★★ | Fight / bite |
| Domri Rade | ★★ | Card advantage |
| Ulrich of the Krallenhorde | ◇ | Bodies |
| Colossal Growth | ★ | Power doubling |
| Yavimaya Iconoclast | △ | Bodies |
| Bonded Herdbeast | △ | Bodies |
| Goblin Anarchomancer | ★ | Ramp / tutor |
| Hajar, Loyal Bodyguard | ◇ | Protection |
| Hull Breach | ★★ | Interaction |

### Batch 5 (cards 121–150)

| Card | Verdict | Group |
|---|---|---|
| Kessig Naturalist | ◇ | Ramp / tutor |
| Konstrari Charm | ★★★ | Interaction |
| Redshift, Rocketeer Chief | ◇ | Ramp / tutor |
| Ruby, Daring Tracker | ★ | Ramp / tutor |
| Spider Manifestation | ★ | Ramp / tutor |
| Bitter Work | ★★ | Card advantage |
| Cabaretti Revels | ★ | Card advantage |
| Gangly Stompling | ◇ | Mutant support |
| Hit It! | ★ | Ramp / tutor |
| Khenra Charioteer | ★★ | Evasion |
| Kraven, Proud Predator | ◇ | Bodies |
| Jolene, Plundering Pugilist | ◇ | Ramp / tutor |
| Radha, Heart of Keld | ★ | Card advantage |
| Rhythm of the Wild | ◇ | Evasion |
| Rubblebelt Rioters | ◇ | Bodies |
| Samut, Vizier of Naktamun | ◇ | Card advantage |
| Tovolar, Dire Overlord | △ | Off-plan |
| Ashroot Animist | ★★ | Power doubling |
| Cactusfolk Sureshot | ★★ | Evasion |
| Domri, Chaos Bringer | ★★ | Card advantage |
| Halana and Alena, Partners | ★★★ | Power doubling |
| Grand Warlord Radha | ★ | Ramp / tutor |
| Minsc & Boo, Timeless Heroes | ★★ | Power doubling |
| Radha, Coalition Warlord | ◇ | Power doubling |
| Raggadragga, Goreguts Boss | ◇ | Bodies |
| Rubblebelt Raiders | △ | Bodies |
| Quartzwood Crasher | ★ | Bodies |
| Zilortha, Strength Incarnate | ◇ | Protection |
| Xenagos, God of Revels | ★★★ | Power doubling |
| Pyrewood Gearhulk | ★ | Bodies |

### Batch 6 (cards 151–179)

| Card | Verdict | Group |
|---|---|---|
| Phylath, World Sculptor | △ | Bodies |
| Rhino, Barreling Brute | ◇ | Bodies |
| Worldsoul's Rage | ★ | Interaction |
| Colossus, Steel Stalwart | ★ | Mutant support |
| Colossification | ★★ | Finisher |
| Raph & Mikey, Troublemakers | ◇ | Bodies |
| Dal R'El, Augment Orphan | ◇ | Ramp / tutor |
| Whirlwind, Killer Cyclone | ◇ | Evasion |
| Raphael, the Nightwatcher | ★★★ | Finisher |
| Black Tom Cassidy | ★ | Ramp / tutor |
| Darwin, Adaptive Mutant | ◇ | Mutant support |
| Mona Lisa, Science Geek | ★ | Ramp / tutor |
| Michelangelo, Improviser | ◇ | Card advantage |
| Rampaging Ursaguana | ◇ | Bodies |
| Big Bertha | ◇ | Bodies |
| Smuggler's Surprise | ★★ | Protection |
| Heroic Intervention | ★★★ | Protection |
| Overprotect | ★★★ | Protection |
| Collective Resistance | ★★★ | Interaction |
| Gaea's Gift | ★★ | Protection |
| Tyvar's Stand | ★★ | Protection |
| Yuan-Ti Scaleshield | ★ | Protection |
| Purphoros, Bronze-Blooded | ◇ | Bodies |
| Origin of Metalbending | ★★ | Interaction |
| Invasion of Ixalan | ★ | Card advantage |
| Strength of Will | ★★★ | Fight / bite |
| Efflorescence | ★ | Power doubling |
| Tyvar, the Pummeler | ★★ | Power doubling |
| Nylea, Keen-Eyed | ★★ | Card advantage |

## 5. Consolidated plan (live)

**Recommended 64 nonland** (35 lands to add at draft; the two modal lands sit in the 64), avg MV
3.08, 21 creatures, pips R 40 / G 56 — a green-leaning split. 34 of 64 owned.

- **Fight / bite (19):** Algorithmic Ferocity, Arni Slays the Troll, Bionic Blow, Domri Anarch
  of Bolas, Epic Fight, Garruk Savage Herald, Hunter's Talent, Inscription of Abundance,
  Meltstrider's Resolve, Pain for All, Primal Might, Ram Through, Signature Slam, Strength of
  Will, Stump Stomp, Tandem Takedown, The Last Agni Kai, Troll Negotiations, Wolverine Fierce
  Fighter. Plus Fiendlash (fights become face damage).
- **Damage doubling (6):** Absorbing Man and Titania, Gratuitous Violence, Mjölnir, Twinflame
  Tyrant, Collective Inferno, Raphael the Muscle.
- **Power growth (7):** Halana and Alena, Unnatural Growth, Xenagos, Ashroot Animist, Bulk Up,
  Tifa's Limit Break, Mightform Harmonizer.
- **Finishers (2):** Raphael the Nightwatcher, Temur Battle Rage.
- **Card advantage (6):** Neyith, Return of the Wildspeaker, Bitter Work, Domri Rade, Nylea,
  Cosmic Cube.
- **Protection (5):** Heroic Intervention, Overprotect, Smuggler's Surprise, Tyvar's Stand,
  Gaea's Gift.
- **Interaction beyond fights (6):** Collective Resistance, Konstrari Charm, Hull Breach, Origin
  of Metalbending, Chandra's Ignition, Nibelheim Aflame.
- **Ramp (7):** Black Tom Cassidy, Ruby, Spider Manifestation, Goblin Anarchomancer, Invasion of
  Ikoria, Vorinclex, Kazuul's Fury.
- **Bodies / evasion (5):** Questing Beast, Terror of the Peaks, Khenra Charioteer, Wolverine
  Claws Out, Cactusfolk Sureshot.

**Draft changes vs the 64 (deck 114):** OUT for lands and ramp — Collective Inferno (6th doubler),
Gaea's Gift and Tyvar's Stand (5th/6th protection), Cactusfolk Sureshot, Goblin Anarchomancer,
Mightform Harmonizer. IN from outside the pile (owned) — The Great Henge, Herd Heirloom, Fanatic of
Rhonas, Arcane Signet; 37 lands (4th land by turn 4: 54.5%, plus four rocks/dorks).

**Bench (next in, ★★):** Seifer Almasy, Colossification, Exponential Growth, Origin of Thor,
World War Hulk, Fight Rigging, Tyvar the Pummeler, Minsc & Boo, Bilbo's Ring, Outmuscle,
Pitiless Fists, Domri Chaos Bringer.

**Protect list (the ranking cannot see their value):** Neyith (draws on every fight), Xenagos
and Nylea (gods read as non-creatures), Unnatural Growth, Mjölnir (Equipment reads roleless),
Pain for All, Strength of Will, Fiendlash.

**Open questions for the draft:** (a) {R}{R}{R} Gratuitous Violence beside {G}{G}{G}{G} Unnatural
Growth — check sources; (b) outside-the-pile ramp and lands (Arcane Signet, R/G duals, fetches)
are not in the pile; (c) 21 creatures is enough with the commander always available, but rule 6
says count high-power bodies after the draft.

## 6. Outside the pile (2026-12-08, on the board as group "Outside the pile")

Searched the pool by effect shape (R/G, Historic Brawl). Upgrades: Embercleave (for Temur Battle
Rage), Garruk's Uprising (owned, for Khenra Charioteer; card advantage +1), Dr. Joseph M'Benga (for
Smuggler's Surprise; permanent hexproof for Wolverine once he has a counter). Strong: Hard-Won
Jitte, Chocobo Kick, Colossal Majesty, Rishkar's Expertise, Solphim, Kogla, Llanowar Elves,
Blossoming Defense. Spice: Legolas's Quick Reflexes, Branching Evolution, The Earth Crystal,
Two-Handed Axe, Ghalta. 60+ extra bite/fight commons exist; none beat what is in.

## 7. Re-grade against deck 114 after rounds 1-2 (2026-12-08)

The deck now runs Dr. Joseph M'Benga (doubles counters), 10 Mutants with Collective Inferno, and
four Equipment. Up: Michelangelo Mutant BFF, Hulk Brutal Brawler, Casey Jones, Goldvein Hydra,
Thorin (★★); World War Hulk, Troll Negotiations (★★★); Big Bertha, Renata, Voldaren Thrillseeker,
Raubahn (★); Lukamina (★★), Cacophony Scamp, Redshift, Two-Handed Axe, Ashaya (★) from the owner's
notes. Proposed package (on the board): WWH/Ashroot, Kogla/Khenra, Lukamina/Invasion of Ikoria,
Michelangelo/Fierce Fighter, Hulk/Terror, Casey/Questing Beast, Seifer/Origin of Metalbending,
Sunder/Vorinclex (owner's). Measured: interaction 22, card advantage 9, avg MV 3.41, 26 creatures,
10 Mutants, floor A.
