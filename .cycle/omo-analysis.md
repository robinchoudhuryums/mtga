<!-- status: DRAFTED deck=115 since=2026-12-09 -->
# Omo, Queen of Vesuva — pile analysis (TEMPORARY working doc)

**Status: DRAFTED into deck 115 (2026-12-09); awaiting owner tuning** (board https://claude.ai/artifact/G1QAVu1PtBZELnnAmzNHzp, now graded against 115). Draft = the recommended 99 with Oko, Lorwyn Liege benched (Arcane Adaptation in its slot) and 37 lands (Mutant Town and Pym Technologies in, Spider-Ham and Howlpack Resurgence out). Delete once the deck is drafted and the findings are folded
into its `#: notes:` block. A scratchpad, not a source of truth — decks/ are.

**Source list:** the owner's pile (2026-12-09), built from deck 34 (Zoologist, Standard G/U
changelings) outward: 166 distinct nonbasic cards plus 10 Forest / 9 Island. Board project
`builds/omo`, a SEED (Historic Brawl, U/G, commander Omo) until `/draft-deck` writes the deck.
Not deduplicated against other decks: a new deck shares the collection, so a card another deck
runs is still a candidate. All 166 are Historic Brawl-legal; one is outside U/G identity
(Gangly Stompling, {2}{R/G} — a hybrid puts R in its identity, so it is illegal here).

**Commander text:** {2}{G/U}, 1/5 Shapeshifter Noble — "Whenever Omo enters or attacks, put an
everything counter on each of up to one target land and up to one target creature. Each land
with an everything counter on it is every land type in addition to its other types. Each
nonland creature with an everything counter on it is every creature type."

## 1. The decision framework

1. **The deciding number is how many ALL-TYPES creatures the deck fields.** Changelings,
   Omo's everything counters (one creature per enter or attack, permanent), Oko, Lorwyn Liege's
   +2, Stalactite Dagger and similar make a creature every type. Every tribal clause then reads
   it: lords of any tribe pump it, "for each Elf/Merfolk/Bird" counts it, "behold an Elf" and
   "affinity for Birds" accept it. A card is either an ENABLER (makes all-types creatures) or a
   PAYOFF (reads types); a payoff's value is the enabler count, so state it.
2. **Lords are the all-types payoff, and they stack.** Every lord of a different tribe pumps
   every all-types creature (an Elf lord + a Merfolk lord + a Bear lord = +3/+3 or more on each),
   and "for each Elf/Bird/Merfolk" counters count them. **Diligent Zookeeper does NOT pump them**
   ("each NON-HUMAN creature you control gets +1/+1 for each of its creature types"): an
   all-types creature has the Human type. Zookeeper pays off multi-typed non-Humans (an Elf
   Warrior +2/+2, a Plant Kraken +2/+2), so it is a modest anthem here, not the ceiling.
3. **Copies do not copy counters.** A token copy of a CHANGELING is a changeling; a copy of a
   creature that has an everything counter is not all types. Copy effects that grant changeling
   or all types themselves (Omni-Changeling) keep it. Copying a lord or Zookeeper doubles it.
4. **The land half is real but smaller.** A land with an everything counter is every land type,
   including Island and Forest (both already basics here) and every nonbasic land type. Payoffs
   that count Islands/Forests or land types gain; everything else ignores it.
5. **Omo is a 1/5 that has to ATTACK to keep adding counters.** Five toughness survives most
   blocks; vigilance, extra combats and trigger doublers (Mirror Room's Fractured Realm,
   Traveling Chocobo for Birds) multiply her. Protecting her matters less than for a voltron
   commander, but her recast tax slows the enabler engine.
6. **Singleton 100 (G-46):** targets ~10–12 ramp/fixing, ~8–10 interaction, a real card-advantage
   suite. U/G interaction is counterspells, bounce, fight/bite and a few artifact/enchantment
   answers; it has no sweepers to speak of, so count interaction and value cheap answers.
7. **Tokens of a type are not all types.** A lord's own tokens (Elf Warriors, Merfolk) get only
   that lord's pump; only changeling tokens (Stalactite Dagger's, Mutavault) are all types.
8. Ownership is information only (Player Profile).

## 2. Standing error list

- **A changeling is a Human** (every creature type includes Human). Diligent Zookeeper skips
  every changeling and every everything-counter creature. Deck 34's own `#: archetype:` claims
  Zookeeper "makes them enormous" — that is the misread (rule 2); flag it to the owner.

## 3. Cross-batch observations

- **The pile is payoff-heavy and enabler-light — the G-59 shape reversed.** Lords and type
  payoffs: ~25 good ones (Elf, Merfolk, Bear, Illusion, Ooze, Saproling, Wolf, Squirrel, Human…).
  Cards that MAKE all-types creatures: about 8 in the pile (Oko, Lorwyn Liege; Omni-Changeling;
  Mutable Explorer; Chomping Changeling; Stalactite Dagger; The Bears of Littjara; Orvar;
  Undercover Skrull) plus Omo. Every payoff's value is that count, so the plan pulls seven more
  from the collection (Maskwood Nexus, Realmwalker, Three Tree Mascot, Changeling Wayfinder,
  Masked Vandal, Mistwalker, Mutavault) and caps the lords at the strongest ~14.
- **Merfolk is the deepest tribe in the pile** (Attuma, Kumena, Svyelun, Master of the Pearl
  Trident, Vodalian Hexcatcher, Namor ×2, Seafloor Oracle, Tatyova, Kiora) and Elves second
  (Imperious Perfect, Elvish Archdruid, Priest of Titania, Dwynen, Champions). Every all-types
  creature is both, so the two tribes' mana and draw engines (Priest, Archdruid, Kumena, Attuma,
  Svyelun) are the best payoffs, not just the anthems.
- **Two one-sided "sweepers" come from types:** Summon: Leviathan bounces everything that is not
  a Kraken/Leviathan/Merfolk/Octopus/Serpent (all-types creatures stay) and Moonlight Hunt has
  every Wolf (all-types creatures) hit one creature. U/G has no other sweepers.
- **Blink and copies erase everything counters** (rule 3): Lilysplash Mentor, Mirror Room and
  Progenitor Mimic's tokens copy only printed changeling, so aim copies at changelings and lords.
- **Deck 34's headline is a rules misread** (error list): Diligent Zookeeper skips every
  changeling. Worth fixing there too; tell the owner.
- **Batch 1:** the engine reads as Oko, Lorwyn Liege + Omo (everything) + changelings + lords; Zookeeper (deck 34's headline) does not touch all-types creatures. Copies (Echocasting Symposium, Omni-Changeling) multiply lords.

## 4. Running verdicts

Legend: ★★★ take · ★★ strong · ★ real · ◇ situational · △ marginal · ✗ out.


### Batch 1 (cards 1–30)

| Card | S |
|---|---|
| Diligent Zookeeper | ◇ |
| Vizier of the Menagerie | ★★ |
| Viv Vision, Teen Synthezoid | △ |
| Oko, Lorwyn Liege | ★★★ |
| Omni-Changeling | ★★ |
| Mutable Explorer | ★★ |
| Beorn's Hospitality | △ |
| Thranduil's Company | ★ |
| Mirror Room | ★ |
| Undercover Skrull | ★ |
| Beorn the Fierce | ★★ |
| Traveling Chocobo | ★★ |
| Ray Fillet, Man Ray | ◇ |
| Gangly Stompling | ✗ |
| Jackal, Genius Geneticist | ◇ |
| Absorbing Man | ◇ |
| Chomping Changeling | ★★ |
| Attuma, Atlantean Warlord | ★★ |
| Oko, the Ringleader | ★ |
| Echocasting Symposium | ★★ |
| Imperious Perfect | ★★ |
| Verdant Kraken | △ |
| Applied Geometry | ★ |
| Summoner's Grimoire | ◇ |
| Stalactite Dagger | ★★ |
| Transdimensional Bovine | ★ |
| The Legend of Kyoshi | ★ |
| Champions of the Perfect | ★★ |
| Spider-Ham, Peter Porker | ★ |
| Bartz and Boko | ★★ |

### Batch 2 (cards 31–60)

| Card | S |
|---|---|
| Genghis Frog | ★ |
| Bite Down | ★★ |
| Unforgiving Aim | ★ |
| Old Fat Spider Can't See Me | ★ |
| Quandrix Charm | ★★ |
| Origin of Metalbending | ★ |
| Hall of Echoes | ◇ |
| Dreamroot Cascade | ★★ |
| Willowrush Verge | ★★ |
| Breeding Pool | ★★★ |
| Temple of Mystery | ★ |
| Augmenter Pugilist | ★★ |
| Warp Speed | △ |
| Ambassador of Evendo | ◇ |
| Biomancer's Familiar | △ |
| Prime Speaker Vannifar | ◇ |
| Mikey & Don, Party Planners | ★★ |
| Lilysplash Mentor | ◇ |
| Jolrael, Voice of Zhalfir | ◇ |
| All Good Things... | ★ |
| Glister Bairn | △ |
| Imoti, Celebrant of Bounty | △ |
| Kiora, Sovereign of the Deep | ★ |
| Sab-Sunen, Luxa Embodied | ★ |
| Tatyova, Benthic Druid | ★ |
| Bonny Pall, Clearcutter | ★ |
| Oko, the Trickster | ◇ |
| Progenitor Mimic | ★★ |
| Koma, Cosmos Serpent | ★★ |
| Omega, Heartless Evolution | ◇ |

### Batch 3 (cards 61–90)

| Card | S |
|---|---|
| Doppelgang | ★ |
| Expansive Reapplication | ★ |
| Nissa, Steward of Elements | ◇ |
| Ornate Imitations | ◇ |
| Daughter of the Deep | ★ |
| Goldberry, River-Daughter | ◇ |
| Namor, Scourge of the Seas | ★ |
| Krovikan Mist | ◇ |
| Living Lies of Loki | ◇ |
| Geralf, the Fleshwright | △ |
| Jadzi, Steward of Fate | ★ |
| Kira, Great Glass-Spinner | ★ |
| Moonlit Meditation | ◇ |
| Paradox Haze | ◇ |
| Whirlwind Denial | ★ |
| Eluge, the Shoreless Sea | ★ |
| Glen Elendra's Answer | ★★ |
| Homunculus Horde | ◇ |
| Mindsplice Apparatus | △ |
| Minas Tirith Garrison | ★ |
| Mysterio, Master of Illusion | ★ |
| Reservoir Kraken | ◇ |
| The Blue Spirit | ◇ |
| The Theorist, Jace Beleren | ★★ |
| Flow of Knowledge | ★ |
| Jace, Reality Sculptor | ◇ |
| Krang, the All-Powerful | ◇ |
| Pol Jamaar, Illusionist | ★★ |
| Summon: Leviathan | ★★ |
| Astute Terraformer | △ |

### Batch 4 (cards 91–120)

| Card | S |
|---|---|
| Bloom Tender | ★ |
| Great Divide Guide | ★★ |
| Innkeeper's Talent | ★★ |
| Mayor of Avabruck | ★ |
| Moonlight Hunt | ★★ |
| Priest of Titania | ★★ |
| Rofellos, Llanowar Emissary | ★★ |
| Skyreaping | ◇ |
| Sporecrown Thallid | ★ |
| Torgal, A Fine Hound | ★ |
| Arachnogenesis | ◇ |
| Chitterspitter | ★ |
| Elvish Archdruid | ★★ |
| Hamlet Vanguard | ★ |
| Honored Dreyleader | ◇ |
| Howlpack Resurgence | ★ |
| Squirrel Mob | ★ |
| Tale of Katara and Toph | ◇ |
| Captain Kathryn Janeway | ★★ |
| Dionus, Elvish Archdruid | ★ |
| Dwynen, Gilt-Leaf Daen | ★ |
| Elven Ambush | ◇ |
| Hulk, Strongest There Is | ★ |
| Ashaya, Soul of the Wild | ★ |
| Biogenic Ooze | ★★ |
| Greensleeves, Maro-Sorcerer | ★ |
| Pummeler for Hire | ◇ |
| Part in Friendship | ◇ |
| Sage of Ancient Lore | ◇ |
| The Notary Hobbits | ◇ |

### Batch 5 (cards 121–150)

| Card | S |
|---|---|
| Tendershoot Dryad | ★★ |
| Unnatural Growth | ★ |
| Veteran Adventurer | ◇ |
| Ferrafor, Young Yew | ◇ |
| Oakhollow Village | ★ |
| Sita Varma, Masked Racer | ◇ |
| Ant-Man, Colony Commander | ◇ |
| Biomathematician | ★ |
| Kumena, Tyrant of Orazca | ★★ |
| The Bears of Littjara | ★★ |
| Rashmi, Eternities Crafter | ★ |
| Mindspring Merfolk | ★ |
| Wizard Class | ★ |
| Absorb Identity | ★ |
| Deeproot Pilgrimage | ◇ |
| Lord of the Unreal | ★★ |
| Marit Lage's Slumber | ✗ |
| Master of the Pearl Trident | ★ |
| Spell Stutter | ★ |
| Vodalian Hexcatcher | ★ |
| Waterbending Scroll | ◇ |
| Arcane Adaptation | ◇ |
| Geralf, Visionary Stitcher | ◇ |
| Irma, Part-Time Mutant | ★ |
| Lookout's Dispersal | ★ |
| Mana Sculpt | ★ |
| Namor the Sub-Mariner | ★ |
| Prosperous Thief | ◇ |
| Rikku, Resourceful Guardian | ★ |
| Rimewall Protector | ◇ |

### Batch 6 (cards 151–166)

| Card | S |
|---|---|
| Skystrike Officer | ★ |
| Svyelun of Sea and Sky | ★★ |
| Valley Floodcaller | ◇ |
| Enduring Curiosity | ★★ |
| Herald of Secret Streams | ★ |
| Master of Waves | ★ |
| Orvar, the All-Form | ★ |
| Sakashima of a Thousand Faces | ★ |
| Seafloor Oracle | ★ |
| Skatewing Spy | ◇ |
| Sure-Footed Infiltrator | ◇ |
| Docent of Perfection | ◇ |
| Mesmerizing Benthid | ◇ |
| Teferi, Temporal Pilgrim | ★ |
| The Watcher in the Water | ◇ |
| Hall of Storm Giants | ◇ |

### Outside-the-pile finds (owned unless marked a craft)

| Card | S |
|---|---|
| Maskwood Nexus | ★★★ |
| Realmwalker | ★★ |
| Three Tree Mascot | ★★ |
| Changeling Wayfinder | ★ |
| Masked Vandal | ★ |
| Mistwalker | ★ |
| Firdoch Core | ◇ |
| Mutavault | ★ |
| Yavimaya Coast | ★★ |
| Thornwood Falls | ★ |
| Otawara, Soaring City | ★★ |
| Eclipsed Realms | ★ |
| Evendo, Waking Haven | ★ |

## 5. Consolidated plan (live)

**Recommended 99** (64 spells + 35 lands; ★ crafts marked `craft`). Posted on the board as
dashed add suggestions.

- **Enablers (15):** Oko, Lorwyn Liege · Maskwood Nexus `craft` · Omni-Changeling · Mutable
  Explorer · Chomping Changeling · Stalactite Dagger · The Bears of Littjara `craft` · Orvar, the All-Form
  `craft` · Undercover Skrull · Realmwalker · Three Tree Mascot · Changeling Wayfinder · Masked
  Vandal `craft` · Mistwalker `craft` · Augmenter Pugilist // Echoing Equation `craft`
- **Lords and type payoffs (14):** Beorn the Fierce · Attuma · Imperious Perfect · Kumena ·
  Svyelun · Lord of the Unreal `craft` · Biogenic Ooze `craft` · Tendershoot Dryad `craft` ·
  Innkeeper's Talent · Master of the Pearl Trident `craft` · Vodalian Hexcatcher `craft` ·
  Spider-Ham · Howlpack Resurgence `craft` · Bartz and Boko
- **Ramp (8):** Great Divide Guide · Priest of Titania · Elvish Archdruid · Rofellos `craft` ·
  Bloom Tender · Captain Kathryn Janeway · Transdimensional Bovine · Thranduil's Company
- **Card advantage (9):** Vizier of the Menagerie · Traveling Chocobo · Mikey & Don ·
  Champions of the Perfect · Pol Jamaar `craft` · The Theorist, Jace Beleren · Enduring
  Curiosity · Minas Tirith Garrison `craft` · Oko, the Ringleader
- **Interaction (11):** Bite Down · Moonlight Hunt `craft` · Quandrix Charm · Glen Elendra's
  Answer · Summon: Leviathan · Unforgiving Aim · Origin of Metalbending · Mana Sculpt · Spell
  Stutter `craft` · Absorb Identity `craft` · Expansive Reapplication
- **Copies, protection, bombs (7):** Echocasting Symposium · Progenitor Mimic `craft` · Sakashima
  `craft` · Kira `craft` · Old Fat Spider Can't See Me · Mysterio · Koma `craft`
- **Lands (35):** Breeding Pool · Yavimaya Coast · Dreamroot Cascade · Willowrush Verge · Temple
  of Mystery · Thornwood Falls · Otawara · Oakhollow Village · Eclipsed Realms · Evendo · Mutavault
  `craft` · 14 Forest · 10 Island

**Close calls left out:** Diligent Zookeeper (rule 2 — owner's signature in deck 34), Kiora,
Sovereign of the Deep, Namor the Sub-Mariner, Dwynen, Mayor of Avabruck, Sporecrown Thallid,
Hulk, Strongest There Is, Daughter of the Deep, Rikku, Seafloor Oracle, Tatyova, Teferi, Doppelgang,
Mirror Room, Arcane Adaptation, Ashaya.

**Protect list:** Oko, Lorwyn Liege and Maskwood Nexus (the enablers every payoff counts on;
`cuts` sees them as low-power), Lord of the Unreal (hexproof for the all-types board is
unindexed), Summon: Leviathan (its one-sidedness depends on types, invisible to the tools).

## 6. Round 1 on deck 115 (2026-12-09) — owner marks and outside finds

**Rule added to the framework (from the owner's notes): Omo can mark an OPPONENT'S land and
creature** — her trigger says "up to one target land and up to one target creature", with no
"you control". An opposing land with an everything counter is an Island, so islandwalk
(Master of the Pearl Trident, Lord of Atlantis) makes all-types creatures unblockable; an
opposing creature with one is a Wizard (Greensleeves' protection) but also a Merfolk/Kraken/
Serpent, so Summon: Leviathan stops bouncing it. A basic land stays basic (supertype, not
type), so Omega's nonbasic count does not change.

**Re-grades:** Docent of Perfection ◇→★★ (back face: Wizards +2/+1 and flying = every
all-types creature flies), Master of the Pearl Trident ★→★★, Geralf, Visionary Stitcher ◇→★
(Zombies fly), Greensleeves ★, Hamlet Vanguard ★ (8 printed Humans plus every all-types
creature).

**Proposed package (posted as dashed pairs; floor stays A, interaction 13→12, card advantage
13→12, board power 102→111):** Oko, Lorwyn Liege for Bite Down · Docent for Mistwalker ·
Hamlet Vanguard for Absorb Identity · Kiora for Oko, the Ringleader · Seafloor Oracle for Old
Fat Spider · Rikku for Thranduil's Company · Torgal for Bloom Tender · Mayor of Avabruck for
Mysterio. Keeping Spell Stutter (cutting it with Bite Down drops the floor to B).

**Outside finds (on the board):** Roaming Throne ★★★ (name Shapeshifter: Omo triggers twice),
Reflections of Littjara ★★★, Kindred Discovery ★★★, Thrumming Hivepool ★★ (all-types are
Slivers: double strike + haste), Chronicle of Victory ★★ (owned), Urza's Incubator ★★ (owned),
Three Tree City ★★ (owned), Descendants' Path ★★, Lord of Atlantis ★★, Raise the Palisade ★★,
Devil Dinosaur ★★ (Dinosaurs hexproof), Thranduil, Sindarin Liege ★ (owned), Manaweft Sliver ★,
Vanquisher's Banner ★, Cavern of Souls ★, Stormtide Leviathan ◇.
**Trap:** the Star Trek "Federation" cards (Captain Jonathan Archer, Hoshi Sato, Starfleet
Academy) count creature types among NON-BORG creatures — an all-types creature is a Borg, so
they ignore the whole engine.
**Classifier hole (G-67), not fixed:** Moonlight Hunt and Self-Destruct-style "each creature
you control that's a Wolf deals damage" read as no role.

**Type-reference sweep (2026-12-09):** every one of the tagger's 366 creature types was searched
in U/G Brawl-legal oracle text for a payoff shape ("for each X", "Xs you control", "if you control
an X", "X spells", "another/target X", "Xs get/have"), token-creation clauses excluded; 107 types
had at least one hit. Added to the board: Necroduality ★★★, Ayula ★★, Gargos ★★, Kopala ★★,
Serpent of Yawning Depths ★★, April O'Neil ★★, Unesh ★★ (owned), Earthshaker Dreadmaw ★★ (owned),
Wizard's Retort ★★ (owned), Thing Swing ★★, Savage Stomp ★★, Tawnos ★, Nebelgast Herald ★,
Sludge Monster ★, Marwyn ★ (owned), Turtle Lair ★ (owned), Invasion Tactics ★ (owned).
**Trap: "non-Human" payoffs** (Keeper of Fables, Return of the Wildspeaker, Sage of the Falls,
Mistford River Turtle, Wildborn Preserver, Wingspan Mentor, Hornbash Mentor) skip every all-types
creature, since it is a Human — the Zookeeper error again.

**Round 2 marks (2026-12-09):** owner added most outside finds and noted four cards. Re-grades
from the notes: The Notary Hobbits ◇→★★ (all-types creatures are Halflings, so each Hobbit taps
for {C} per Halfling — the first grade missed it), Goldberry ◇→★ (moves an everything counter,
e.g. a land's onto a creature), Waterbending Scroll ◇→★ (Islands include marked lands). Glister
Bairn stays △: land types give no colour. Second package posted as pairs (both packages together:
floor A, interaction 13, card advantage 13, avg MV 3.51): Wizard's Retort/Spell Stutter, Savage
Stomp/Expansive Reapplication, Thing Swing/Echocasting Symposium, Roaming Throne/Transdimensional
Bovine, Reflections of Littjara/Augmenter Pugilist, Chronicle of Victory/Innkeeper's Talent, Urza's
Incubator/Changeling Wayfinder, Notary Hobbits/Tendershoot Dryad, Ayula/Vodalian Hexcatcher.

**Round 1 applied to deck 115 (2026-12-09):** 12 swaps from the owner's marks (6 accepted pairs,
Bite Down→Oko LL, Mistwalker→Docent, and the owner's own cuts Masked Vandal, Omni-Changeling,
Realmwalker, Undercover Skrull paired with Savage Stomp, Hamlet Vanguard, Rikku, Mayor). Masked
Vandal went to Savage Stomp, not Chronicle, to keep interaction at 12 (A floor). 17 benches
written as #~ lines. Watch: changeling creatures are down to 4 (Mutable Explorer, Chomping
Changeling, Orvar, Three Tree Mascot) and ramp to 9.

**Round 2 cuts proposed (2026-12-09, not applied):** owner cut Arcane Adaptation, Champions of the
Perfect, Echocasting Symposium, Unforgiving Aim, Vodalian Hexcatcher (Thing Swing and Ayula pairs
accepted). Package: Thing Swing/Echocasting, Ayula/Hexcatcher, Raise the Palisade/Unforgiving Aim,
Chronicle of Victory/Arcane Adaptation, Kindred Discovery/Champions — floor A, interaction 13, card
advantage 13. Hexcatcher and Unforgiving Aim both count as interaction: replacing both with
non-interaction cards (Serpent of Yawning Depths + Devil Dinosaur) drops the floor to B.

**Land-type sweep (2026-12-09):** searched the 5 basic land types plus Desert, Gate, Lair, Locus,
Mine, Power-Plant, Tower, Cave, Sphere, Town, Planet and Cloud, and "domain / basic land types".
Key rule: a land with an everything counter has ALL FIVE basic land types, so one Omo trigger on
your own land maxes DOMAIN (Territorial Maro 10/10, Herd Migration five Beasts, Jodah's Codex free
draw, Sphinx of Clear Skies reveal 5, Nishoba Brawler 5 power). It is also every nonbasic land type,
but only ever one or two lands, so Gate/Desert/Cave count payoffs stay weak. Marked lands are not
BASIC, so "basic Island" counts (Tempest Djinn) ignore them. Added to the board: Hinterland Harbor ★★,
Yavimaya, Cradle of Growth ★★, Nissa, Who Shakes the World ★★, Territorial Maro ★★, Sphinx of Clear
Skies ★, Herd Migration ★, Jodah's Codex ★, Nishoba Brawler ★, Castle Vantress ★, Castle Garenbrig ★,
Sapling Nursery ★ (owned), Loading Zone ★ (owned), Tempest Djinn ◇, Carpet of Flowers ◇.

**Round 2 applied (2026-12-09):** Reflections/Echocasting, Kopala/Hexcatcher, Ayula/Unforgiving Aim, Chronicle/Arcane Adaptation, Notary Hobbits/Champions. Measured floor A→B (interaction 11: Hexcatcher and Unforgiving Aim counted, Kopala and Ayula don't); A kept one band above, see the tier text.

**Full re-grade against deck 115 after round 2 (2026-12-09):** all 228 board cards re-stamped.
Drivers: only four changeling creatures remain, interaction sits at 11 (floor B), and Unforgiving
Aim / Masked Vandal left, so noncreature answers are Chomping Changeling, Quandrix Charm and Origin of
Metalbending only. Up: Chomping Changeling ★★★, Origin of Metalbending ★★, Hamlet Vanguard ★★, Masked
Vandal ★★ (changeling + answer). Down: Traveling Chocobo and Mikey & Don ★ (cast-from-top finds few
changelings until Maskwood), Kopala ★, Echocasting Symposium ★, Champions ★, Arcane Adaptation ◇.
Owner keeps Tendershoot Dryad (agreed: +2/+2 Saproling anthem reaches all-types) and Augmenter
Pugilist. Best floor-restoring swap: Masked Vandal for Mysterio (interaction 12, +1 early drop).

### 2026-12-10 — weakness pass added to the board (34 cards)
Three chat passes (interaction with a second job; cards hitting two or more of the six weaknesses — lord enablers, wipe recovery, interaction, double pips, fliers, counter payoffs; counter movers) put 34 new cards on the board with reasons and grades. Top owned: Dreamdew Entrancer and Weather Maker (each restores the A floor alone), Glen Elendra Guardian, Heroic Intervention, Haven of the Spirit Dragon and Nesting Grounds (land slots). Top crafts: The Ozolith (everything counters survive a wipe), Spectral Adversary (four weaknesses; phasing is not counted, floor stays B). Nothing applied; awaiting owner marks.

### 2026-12-10 — a cut for each of the owner's 35 add marks (board suggestions)
Each add got one distinct cut, written to the board as a dashed suggested swap (`sug`). Tiers: the first ten (Thing Swing, Glen Elendra Guardian, Kindred Discovery, Earthshaker Dreadmaw, Devil Dinosaur, Serpent of Yawning Depths, Territorial Maro, Descendants' Path, Three Tree City, Goldberry) measure interaction 12, floor A, avg MV 3.60. Through the first 24: card advantage 11, early drops 12. All 35: floor B, card advantage 8 — the last eleven adds (◇/△) land on real cards, and the recommendation is to unmark those adds instead. Nothing applied.

### 2026-12-10 — round 3 applied (owner)
−Expansive Reapplication +Glen Elendra Guardian; −Pol Jamaar +Earthshaker Dreadmaw; −Mikey & Don +Territorial Maro (moved to the bombs section); −Traveling Chocobo +Descendants' Path; −Forest +Three Tree City; −Island +Turtle Lair. Interaction 11 (floor B), card advantage 12→11 (Descendants' Path reads as a cheat), avg MV 3.52, early drops 15. Territorial Maro and Descendants' Path wishlisted (Target 115). Board: marks settled into done, suggestions on the twelve cards cleared, reasons re-read, v12 published.

### 2026-12-10 — owner marks round 4 (feedback, nothing applied)
Owner accepted seven suggested pairs (Devil Dinosaur/Imperious Perfect, Goldberry/Kopala, Herald/Seafloor Oracle, Irma/Sakashima, Kindred Discovery/Minas Tirith Garrison, Rashmi/Enduring Curiosity, Squirrel Mob/Great Divide Guide), cut Territorial Maro and The Bears of Littjara, added Ashaya, Dionus, Kellan, Reservoir Kraken, Sab-Sunen, Skystrike Officer and The Watcher in the Water. Findings: Ashaya turns nontoken creatures into lands, and Omo only types NONLAND creatures, so it switches off Omo's half of the engine (◇). Sab-Sunen never draws with Innkeeper's Talent level 3 (its counter doubles to two). The Bears of Littjara is the only planeswalker answer and a changeling source: pushed back on the cut. Great Divide Guide cut conflicts with Ashaya's mana half. Dionus up to ★★ (all-types creatures are Elves), Rashmi ★★ (first spell each turn is always a card), Watcher ★ (all-types creatures are Tentacles). Nine notes answered on the board. Count: 31 adds against 9 cuts.

### 2026-12-10 — party pass + best-deck package v1 (proposed, nothing applied)
Party sweep (G/U, Historic Brawl): only Nimble Trapfinder is worth a slot (all-types creatures fill every party role; full party = every creature draws on combat damage). Concerted Defense / Skyclave Plunder ◇, the rest △/✗; all seven added to the board.
Package (14 swaps): −Mysterio +Thing Swing; −Mana Sculpt +Kellan; −Absorb Identity +Heroic Intervention; the owner's seven accepted pairs (Kindred Discovery, Devil Dinosaur, Herald, Goldberry, Irma, Rashmi); −Mayor of Avabruck +Dionus; −Thranduil's Company +Skystrike Officer; −Torgal +Nimble Trapfinder; −Master of the Pearl Trident +Serpent of Yawning Depths; −Territorial Maro +The Watcher in the Water. Measured: floor A, interaction 12, card advantage 12 (+Rashmi uncounted), protection 12, board power 125, early drops 14, avg MV 3.62. Declined: Squirrel Mob for Great Divide Guide, the Bears of Littjara cut, Ashaya.

### 2026-12-10 — round 4 applied; alternate cuts proposed
Applied (owner): −Minas Tirith Garrison +Kindred Discovery; −Seafloor Oracle +Herald; −Kopala +Goldberry; −Sakashima +Irma; −Enduring Curiosity +Rashmi; −Mayor of Avabruck +Dionus; −Territorial Maro +The Watcher in the Water. Owner keeps Mysterio, Absorb Identity, Imperious Perfect, Thranduil's Company, Torgal, Mana Sculpt, Master of the Pearl Trident. Live: interaction 11 (floor B), card advantage 10, avg MV 3.54. Wishlist: +Kindred Discovery, Goldberry, Irma, Rashmi; Territorial Maro removed.
Quina, Qu Gourmet (owned) graded ★★: a Frog on every token event, and the list has about ten token makers.
Alternate cuts proposed (7): Thing Swing←Urza's Incubator; Kellan←Kiora; Heroic Intervention←Thornwood Falls (36 lands); Devil Dinosaur←Chronicle of Victory; Serpent←Progenitor Mimic; Quina←Hamlet Vanguard; Nimble Trapfinder←Glen Elendra's Answer. Measured together: floor A, interaction 12, card advantage 11, early drops 17, avg MV 3.45. Skystrike Officer left out (★, no ★ cut left).

### 2026-12-10 — round 5 package (proposed, nothing applied)
Owner's seven cuts: Urza's Incubator, Kiora, Progenitor Mimic, Imperious Perfect, Priest of Titania, Rofellos, The Bears of Littjara. Owner's eleven adds: Thing Swing, Kellan, Serpent of Yawning Depths, Devil Dinosaur, Thranduil Sindarin Liege, Daughter of the Deep, Krovikan Mist, Quina, Hulk, Greensleeves, Prosperous Thief. Four extra cuts proposed: Hamlet Vanguard (Quina), Chronicle of Victory (Hulk), Glen Elendra's Answer (Greensleeves), Thornwood Falls (Prosperous Thief; alternative Koma to stay at 37 lands). Measured: floor A, interaction 12, card advantage 10, board power 135, early drops 15, avg MV 3.55; ramp 10→9 and two fewer mana creatures; 36 lands, fourth land by turn 4 54.5%→51.7%. Pairs on the board as suggestions.

### 2026-12-10 — round 5 applied
Applied (owner): −Urza's Incubator +Thing Swing; −Kiora +Kellan; −Progenitor Mimic +Serpent of Yawning Depths; −Rofellos +Daughter of the Deep; −Glen Elendra's Answer +Greensleeves; −Thornwood Falls +Prosperous Thief (36 lands); −The Bears of Littjara +Krovikan Mist; −Priest of Titania +Quina. Floor A (interaction 12, card advantage 11), avg MV 3.55, 3 creature mana sources. Wishlist +Thing Swing, Kellan, Serpent, Krovikan Mist, Prosperous Thief (Daughter of the Deep is owned). Proposed next: Hulk←Koma (alt Vizier), Devil Dinosaur←Hamlet Vanguard (alt Svyelun); both keep floor A.

### 2026-12-10 — owner's 18-card screenshot batch (graded, nothing applied)
★★★ Clement (owned; every all-types creature and Quina Frog is a Frog, so they all tap for {G}/{U} for creature spells), Bred for the Hunt (Dionus counter on each attacker + Herald unblockable = a card per attacker). ★★ Leaf-Leap Guide, Adrix and Nev (owned), Ezuri (owned), Sharktocrab, Tanazir Quandrix, Xolatoyac (owned), Vodalian Tide Mage, Deepfathom Echo, Restless Vinestalk (land upgrade on Pym Technologies). ★ Ferrafor, Fractal Tender, Arixmethes. ◇ Nael, Body of Research, Kruphix, Wastescape Battlemage (needs {C}; five sources). Measured: Koma→Clement and Koma→Bred keep floor A; Clement + Bred + Vinestalk together: card advantage 12, avg MV 3.48.

### 2026-12-10 — round 6 proposal (nothing applied)
Owner's six cuts: Koma, Bartz and Boko, Great Divide Guide, Reflections of Littjara, Stalactite Dagger, Vizier of the Menagerie. Adds: Adrix and Nev, Clement, Hulk, Devil Dinosaur, Sharktocrab, Spectral Adversary, Xolatoyac. Seventh cut proposed: Hamlet Vanguard. Measured: floor B (interaction 12→11, because Bartz and Boko is counted removal), card advantage 10, protection 11, board power 137, early drops 14, avg MV 3.53. Variant keeping Bartz and Boko and cutting Chronicle of Victory instead: floor A, interaction 12, card advantage 9.

### 2026-12-10 — round 6 applied + land check
Applied (owner): −Koma +Clement; −Bartz and Boko +Sharktocrab; −Great Divide Guide +Spectral Adversary; −Reflections of Littjara +Adrix and Nev; −Stalactite Dagger +Devil Dinosaur; −Vizier of the Menagerie +Xolatoyac; −The Watcher in the Water +Hulk. Floor B (interaction 11, card advantage 10); letter A kept, one band above. Wishlist: +Sharktocrab, Spectral Adversary, Hulk, Devil Dinosaur, Greensleeves (Greensleeves is NOT owned; an earlier reply said it was).
Land check (proposed): sources 20/20 with five colourless or spend-restricted lands; 52 cards under 90% on curve. Option A −Turtle Lair +Prismatic Vista (owned), −Eclipsed Realms +Hinterland Harbor: sources 22/22, 40 cards under 90%, colour access 77.6%→81.6%. Option B adds −Mutant Town +Botanical Sanctum, −Pym Technologies +Waterlogged Grove: tapped-land cost 1.1→0.6 points a card. Manaweft Sliver (craft) is the creature-side fixing replacement for Great Divide Guide.

### 2026-12-10 — lands applied (Option A)
−Turtle Lair +Prismatic Vista; −Eclipsed Realms +Hinterland Harbor. Sources 22/22, 40 cards under 90%.
