# Bumi (mono-green earthbend) pile — analysis (TEMPORARY working doc)

**Status: IN PROGRESS.** Delete once the deck is drafted and the findings are folded into its `#: notes:`. A scratchpad, not a source of truth — decks/ are.

**Source list:** the owner's 143-card pile (2026-12-13), commander Bumi, Eclectic Earthbender (mono-green, Historic Brawl). Board: `builds/bumi-earth` (seed S), 141 cards. **Two pile cards are missing from card-pool.csv** (Hexdrinker MH1, Baloth Prime EOC): both are on Arena and legal in Brawl per Scryfall, but the pool doesn't hold them, so the builder and `resolve` refuse them. They are graded here only. Getting them in needs a `make refresh REFETCH=1`.

## 1. The decision framework

Commander text: *ETB earthbend 1 (a land becomes a 0/0 haste creature land with a +1/+1 counter; it returns tapped when it dies or is exiled). Whenever Bumi attacks, put two +1/+1 counters on EACH land creature you control.*

1. **The deciding number is LAND CREATURES on the board when Bumi attacks.** Earthbend (Toph, Avatar Kyoshi, Earthbending Student, Badgermole, the Lessons), land animation (Nissa, Who Shakes the World, Sandman, Wrenn and Seven?, Kodama), and manlands (Treetop Village) all feed it. Grade an enabler by how many land creatures it makes and whether they PERSIST. Earthbend persists, and earthbent lands come back when they die. A one-turn animation is worth much less.
2. **Bumi's attack pays in COUNTERS, so counter multipliers scale it.** Hardened Scales, Doubling Season, Vorinclex, Monstrous Raider, Branching Evolution, Ouroboroid and Innkeeper's Talent turn +2 per land creature into +3 or +4. A multiplier is worth (land creatures × attacks).
3. **Lands are the deck's creatures, so LAND COUNT and LANDFALL both matter.** Extra land drops (Azusa, Burgeoning) are threat deployment here, not just ramp. Land recursion (Ramunap Excavator, Ancient Greenwarden, Ashaya) makes a dead land creature come back. Landfall payoffs fire off the extra drops.
4. **Earthbent lands are 0/0 plus counters, so a wipe that kills them returns them TAPPED** (earthbend text). The deck is resilient to damage wipes, but exposed to exile and bounce. A mass-pump finisher (Craterhoof-style, Ghalta, Overrun effects) multiplies a wide land board.
5. **Mono-green interaction is fights, bites, artifact/enchantment hate and Tectonic Split-style land tricks.** A big land creature makes fights into removal. 100-card A floor: interaction 12, sum 19.
6. **G-42 check:** sacrificing lands (Baloth Prime, Last March?) costs creatures here. Read every land-sacrifice clause against rule 1.
7. **Format:** 100-card singleton, roughly 38–40 lands (more than usual: lands are threats), mono-green so every land can be a utility land.

## 2. Standing error list
- (none yet)

## 3. Cross-batch observations

## 4. Running verdicts
**Batch 1 (cards 1–36), recorded on the board.** ★★★: Toph, Earthbending Master; Solid Ground; Ba Sing Se; Earthbending Student; Badgermole Cub; Ashaya; Nissa, Who Shakes the World; Hardened Scales; Azusa; Ancient Greenwarden; Evolution Sage. The pile is rich in earthbend enablers (rule 1) and counter multipliers (rule 2). Land-sacrifice cards (Tectonic Split, Planar Engineering, Genesis Device) are rated by rule 6: earthbent lands return when sacrificed, but without their counters.
**Batch 2 (cards 37–72).** ★★★: Wildgrove Summoner (every Forest becomes a land creature, rule 1). ★★: Greensleeves, Kodama of the West Tree, Wrenn and Seven, The Great Henge, Lumra, Loot. One ✗: Gilt-Leaf Alchemist (Elf gate). Galactus / Silver Surfer are off-plan spice.
**Batch 3 (cards 73–107).** ★★★: Traveling Chocobo (doubles landfall), The Legend of Kyoshi, Awaken the Woods (X land creature tokens), Bristly Bill (doubles all creature counters). ★★: Undergrowth Recon, Druid Class, The Earth King, Overlord of the Hauntwoods, Verdant Kraken, Captain Janeway.
