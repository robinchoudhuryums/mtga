<!-- status: DRAFTED deck=119 since=2026-12-13 -->
# Bumi (mono-green earthbend) pile — analysis (TEMPORARY working doc)

**Status: DRAFTED as deck 119 (2026-12-13).** Board attached to deck 119; owner picks still open. Once settled, fold the bench into deck 119's `#: notes:` and delete this doc.

**Board:** https://claude.ai/artifact/CrjPeYwUJMV84jpLhTcGMa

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
**Batch 4 (cards 108–141).** The pile holds THIRTEEN counter multipliers (doublers: Branching Evolution, The Earth Crystal, Dr. M'Benga, Doubling Season, Vorinclex, Monstrous Raider, Shang-Chi, Loading Zone, Innkeeper's Talent L3; +1s: Hardened Scales, Solid Ground, Kami of Whispered Hopes, Doc Samson). Doublers stack multiplicatively, so the best eight are plenty. ★★★: Innkeeper's Talent, Branching Evolution, Dr. M'Benga, Ouroboroid, The Earth Crystal, Doubling Season, Germination Practicum, Vorinclex, Monstrous Raider.

**Hexdrinker** (not in pool, graded from Scryfall's text): level up {1}, 4/4 protection from instants at 3, 6/6 protection from everything at 8. A mana sink that counter doublers accelerate (level counters count), so ◇. **Baloth Prime** (not in pool): enters with six stun counters, and sacrificing a land makes a 4/4 and untaps it. Sacrificing earthbent lands returns them (rule 6), so ◇.

## 3. Cross-batch observations
- The pile has far more earthbend enablers and doublers than slots, and almost no INTERACTION: Earth Rumble and Vorinclex's saga fight are the only removal. The sweep fills that from outside (Beast Within, Ram Through, Tail Swipe, Primal Might, Pick Your Poison, Inscription of Abundance, Kogla, Thrashing Brontodon, Tranquil Frillback, Bite Down, Season of Gathering).
- Card advantage was the second gap. The first scratch 99 measured B: interaction 11, card advantage 4. Draw spells that read your BIGGEST power or creature COUNT (Return of the Wildspeaker, Rishkar's Expertise, Shamanic Revelation, Colossal Majesty) are where land creatures pay off twice.
- Overlap with deck 13 (Earth Kingdom, 4c Standard earthbend) is 11 shared cards; different format and colours, and Bumi's counter-doubling engine is new.

## 5. Consolidated plan (live) — 62 nonland + 37 lands

Measured on a scratch copy: floor **A** (interaction 12 against the scaled 12, card advantage 10, sum 22 against 19), protection 7, average mana value 3.73. 80% keepable seven, 96% with the free mulligan. Tapped lands cost 2.6 points a card (roster median 2.7).

**Earthbend / land creatures (20):** Toph, Earthbending Master · Solid Ground · Cracked Earth Technique · Earthbending Student · Rockalanche · Earthbender Ascension · Badgermole Cub · Ashaya · Awakening of Vitu-Ghazi · Nissa, Who Shakes the World · Toph, the Blind Bandit · Wildgrove Summoner · The Legend of Kyoshi · Awaken the Woods · Earth Kingdom General · The Boulder · Badgermole · Kodama of the West Tree · Earth Rumble · Druid Class.
**Counter multipliers (11):** Hardened Scales · Branching Evolution · Dr. Joseph M'Benga · Ouroboroid · The Earth Crystal · Doubling Season · Germination Practicum · Vorinclex, Monstrous Raider · Innkeeper's Talent · Evolution Sage · Bristly Bill.
**Lands engine (11):** Azusa · Burgeoning · Ancient Greenwarden · Traveling Chocobo · Mole Man · Undergrowth Recon · Loot · Captain Janeway · Wrenn and Seven · The Earth King · Greensleeves.
**Card advantage (8):** Tireless Tracker · The Great Henge · Return of the Wildspeaker · Rishkar's Expertise · Shamanic Revelation · Colossal Majesty · Season of Gathering · Garruk's Uprising.
**Interaction / protection (11):** Beast Within · Ram Through · Tail Swipe · Primal Might · Pick Your Poison · Inscription of Abundance · Thrashing Brontodon · Kogla · Tranquil Frillback · Bite Down · Heroic Intervention.
**Finisher (1):** Craterhoof Behemoth.
**Lands (37):** 29 Forest · Ba Sing Se · Lair of the Hydra · Castle Garenbrig · Roiling Canopy · Zanarkand · Argoth · Fabled Passage · Escape Tunnel.

**First out (★★/★ left on the bench):** Avatar Kyoshi, Verdant Kraken, Lumra, Overlord of the Hauntwoods, Kami of Whispered Hopes, Roaring Earth, Loading Zone, Shang-Chi, Doc Samson, Avabruck Caretaker, Mythweaver Poq, Mole Man/Ramunap (pick one recursion), Multani, The Great Henge alternatives.
**Protect (what `cuts` cannot see):** the doublers (their value is in the land creatures), Ashaya (makes every creature a land), Earthbending Student (vigilance), Badgermole Cub (creature mana doubling), Ancient Greenwarden and Traveling Chocobo (landfall doubling).
