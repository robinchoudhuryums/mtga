<!-- status: AWAITING-OWNER deck=84 since=2026-12-27 -->
# Land review, decks 84 and up (TEMPORARY working doc)

**Status: proposals only, nothing applied.** Every added land is owned. The owner decides at the end of all batches; apply with
`deck.py swap <id> --package "CUT=ADD" ... --apply`, then update each deck's land notes and tier figures. Delete this doc once applied.

Method: `consistency --tempo`'s simulator (deck.tempo_cast_rows), means over priced cards, three seeds not used to pick the package.
Noise about 0.8 points. 'Choose a colour' taplands are over-credited by the simulator (any colour each turn), so none are proposed.
Decks 95 and 104 keep every land that gains 1 life on entering (13 and 10 lifegain payoffs). Deck 85 keeps its Mountains (Koth).
Deck 90 keeps White Lotus Hideout (any colour for Shrines). Deck 88/89/105/106 swap fetches only for other fetches (landfall, Szarel).
Decks 118-121 (one colour; 119 already runs the four fetches): no change. Deck 116 and 117 still list unowned rare lands.
Deck 99 (Standard): no change; every package measured inside the noise.

| Deck | Mean on curve | Commander | Swaps (cut = add) |
|---|---|---|---|
| 84 | 43.2 → 48.3 | 38.3 → 45.4 | Temple of Epiphany=Shivan Reef; Temple of Triumph=Battlefield Forge; Temple of Enlightenment=Mana Confluence; Stark Industries=Sulfur Falls; Asgardian Citadel=Inspiring Vantage; Evolving Wilds=Wooded Foothills; Gleaming Bastion=Misty Rainforest; Mountain=Needleverge Pathway; Mountain=Riverglide Pathway; Mountain=Windswept Heath |
| 85 | 53.6 → 56.9 | 78.6 → 82.4 | Stark Industries=Shivan Reef; Asgardian Citadel=Battlefield Forge; Avengers Hangar=Mana Confluence; Evolving Wilds=Wooded Foothills; Island=Misty Rainforest; Plains=Needleverge Pathway |
| 86 | 46.0 → 48.8 | 30.8 → 37.8 | Evolving Wilds=Wooded Foothills; Terramorphic Expanse=Windswept Heath; Frontier Bivouac=Misty Rainforest; Forest=Verdant Catacombs; Training Compound=Karplusan Forest |
| 87 | 49.6 → 52.0 | 40.4 → 45.4 | Temple of Epiphany=Shivan Reef; Dismal Backwater=Underground River; Razortrap Gorge=Haunted Ridge; Treno, Dark City=Mana Confluence; Soured Springs=Reflecting Pool; Swamp=Verdant Catacombs; Swamp=Xander's Lounge; Island=Misty Rainforest; Mountain=Wooded Foothills |
| 88 | 47.9 → 53.9 | 28.5 → 32.4 | Gathering Place=Temple Garden; Training Compound=Stomping Ground; Abraded Bluffs=Mana Confluence; Temple of Abandon=Cragcrown Pathway; Temple of Plenty=Branchloft Pathway; Bristling Backwoods=Needleverge Pathway; Evolving Wilds=Wooded Foothills; Terramorphic Expanse=Windswept Heath; Hobbit Hole=Prismatic Vista; Elven Passage=Verdant Catacombs; Plains=Jetmir's Garden |
| 89 | 48.5 → 51.7 | 29.7 → 31.8 | Riveteers Overlook=Verdant Catacombs; Maestros Theater=Wooded Foothills; Terramorphic Expanse=Misty Rainforest; Elven Passage=Windswept Heath |
| 90 | 38.2 → 42.5 | 48.4 → 51.0 | Evolving Wilds=Wooded Foothills; Theorix Annex=Misty Rainforest; Stingerquill Annex=Verdant Catacombs; Contaminated Landscape=Windswept Heath; Nomad Outpost=Mana Confluence |
| 91 | 49.7 → 52.3 | 41.4 → 48.7 | Dismal Backwater=Underground River; Temple of Silence=Caves of Koilos; Dalkovan Encampment=Isolated Chapel; Swamp=Concealed Courtyard; Swamp=Silent Clearing; Swamp=Verdant Catacombs; Island=Misty Rainforest; Swamp=Windswept Heath |
| 92 | 47.7 → 50.0 | 31.3 → 32.1 | Ominous Asylum=Command Tower; Thriving Moor=Blightstep Pathway; Thriving Bluff=Wooded Foothills; Evolving Wilds=Verdant Catacombs; Swamp=Reflecting Pool |
| 93 | 49.1 → 53.4 | 50.3 → 57.8 | Nomad Outpost=Reflecting Pool; Evolving Wilds=Wooded Foothills; Shattered Sanctum=Concealed Courtyard; Raucous Carnival=Needleverge Pathway; Swamp=Verdant Catacombs; Swamp=Caves of Koilos; Swamp=Isolated Chapel; Plains=Windswept Heath; Mountain=Battlefield Forge |
| 94 | 49.0 → 50.6 | 46.7 → 47.3 | Temple of Mystery=Misty Rainforest; Thornwood Falls=Hinterland Harbor; Evolving Wilds=Prismatic Vista; Forest=Reflecting Pool; Island=Mana Confluence |
| 95 | 49.2 → 50.1 | 35.3 → 34.8 | Gathering Place=Windswept Heath; Gleaming Bastion=Misty Rainforest; Plains=Verdant Catacombs; Island=Yavimaya Coast |
| 96 | 46.2 → 48.6 | 44.5 → 51.3 | Temple of Mystery=Misty Rainforest; Dismal Backwater=Underground River; Temple of Malady=Verdant Catacombs; Opulent Palace=Zagoth Triome; Island=Yavimaya Coast; Island=Hinterland Harbor; Island=Windswept Heath; Swamp=Darkbore Pathway |
| 97 | 53.3 → 55.8 | 45.5 → 50.5 | Cabaretti Courtyard=Windswept Heath; Evolving Wilds=Wooded Foothills; Overgrown Farmland=Verdant Catacombs; Training Compound=Karplusan Forest; Rockfall Vale=Copperline Gorge |
| 98 | 49.4 → 52.5 | 44.1 → 49.5 | Tranquil Cove=Misty Rainforest; Temple of Silence=Caves of Koilos; Scoured Barrens=Concealed Courtyard; Contaminated Landscape=Brightclimb Pathway; Swamp=Underground River; Swamp=Verdant Catacombs; Swamp=Isolated Chapel; Plains=Windswept Heath |
| 100 | 38.9 → 41.1 | 35.1 → 37.5 | Temple of Enlightenment=Misty Rainforest; Temple of Silence=Caves of Koilos; Plains=Windswept Heath; Swamp=Underground River; Swamp=Isolated Chapel |
| 101 | 45.2 → 48.3 | 60.1 → 67.2 | Fabled Passage=Wooded Foothills; Riverglide Pathway=Misty Rainforest; Cragcrown Pathway=Verdant Catacombs; Branchloft Pathway=Windswept Heath |
| 102 | 31.2 → 32.8 | 28.3 → 30.2 | Fabled Passage=Wooded Foothills; Riverglide Pathway=Misty Rainforest; Cragcrown Pathway=Verdant Catacombs; Branchloft Pathway=Windswept Heath |
| 103 | 44.3 → 45.5 | 57.3 → 58.5 | Frostboil Snarl=Reflecting Pool; Mountain=Misty Rainforest; Mountain=Wooded Foothills |
| 104 | 57.8 → 58.9 | 74.0 → 76.3 | Temple of Silence=Command Tower; Meticulous Commons=Reflecting Pool; Swamp=Mana Confluence |
| 105 | 49.2 → 49.8 | 58.8 → 62.0 | Evolving Wilds=Verdant Catacombs; Forest=Windswept Heath; Forest=Misty Rainforest; Forest=Wooded Foothills |
| 106 | 48.6 → 50.7 | 34.9 → 36.0 | Sandsteppe Citadel=Windswept Heath; Evolving Wilds=Verdant Catacombs; Deceptive Landscape=Misty Rainforest; Forest=Wooded Foothills |
| 107 | 47.1 → 48.3 | 44.4 → 49.1 | Urban Retreat=Misty Rainforest; Glacial Floodplain=Windswept Heath; Gleaming Bastion=Verdant Catacombs; Gathering Place=Wooded Foothills |
| 108 | 50.3 → 53.3 | 49.5 → 58.5 | Nomad Outpost=Reflecting Pool; Evolving Wilds=Wooded Foothills; Shattered Sanctum=Concealed Courtyard; Raucous Carnival=Needleverge Pathway; Mountain=Battlefield Forge; Mountain=Windswept Heath; Mountain=Caves of Koilos; Mountain=Isolated Chapel; Swamp=Verdant Catacombs |
| 109 | 46.2 → 48.2 | 39.4 → 45.3 | Nomad Outpost=Reflecting Pool; Evolving Wilds=Wooded Foothills; Shattered Sanctum=Concealed Courtyard; Raucous Carnival=Needleverge Pathway; Swamp=Verdant Catacombs; Swamp=Caves of Koilos; Swamp=Isolated Chapel |
| 110 | 46.4 → 49.2 | 44.1 → 50.4 | Gleaming Bastion=Misty Rainforest; Plains=Windswept Heath; Island=Mana Confluence; Mountain=Wooded Foothills; Mountain=Needleverge Pathway |
| 111 | 43.8 → 46.3 | 47.6 → 56.7 | Frontier Bivouac=Mana Confluence; Vineglimmer Snarl=Misty Rainforest; Fabled Passage=Wooded Foothills; Training Compound=Reflecting Pool; Dreamroot Cascade=Hinterland Harbor; Forest=Verdant Catacombs; Forest=Windswept Heath |
| 112 | 49.3 → 52.7 | 46.1 → 54.4 | Commercial District=Reflecting Pool; Riveteers Overlook=Verdant Catacombs; Evolving Wilds=Wooded Foothills; Training Compound=Misty Rainforest; Forest=Windswept Heath; Swamp=Haunted Ridge |
| 113 | 50.6 → 51.6 | 51.3 → 51.7 | Scoured Barrens=Silent Clearing; Swamp=Verdant Catacombs; Plains=Windswept Heath |
| 114 | 57.6 → 58.5 | 66.6 → 67.2 | Fabled Passage=Wooded Foothills; Mountain=Reflecting Pool |
| 115 | 51.5 → 53.1 | 0.0 → 0.0 | Temple of Mystery=Command Tower; Pym Technologies=Misty Rainforest; Forest=Reflecting Pool; Island=Mana Confluence |
| 116 | 55.2 → 57.4 | 55.1 → 62.0 | Fabled Passage=Wooded Foothills; Mountain=Verdant Catacombs; Mountain=Misty Rainforest; Mountain=Reflecting Pool |
| 117 | 55.9 → 57.0 | 65.1 → 65.8 | Fabled Passage=Windswept Heath; Forest=Wooded Foothills; Forest=Verdant Catacombs |
| 122 | 48.4 → 51.9 | 43.5 → 46.5 | Choked Estuary=Misty Rainforest; Fabled Passage=Verdant Catacombs; Seething Landscape=Wooded Foothills; Stormcarved Coast=Mana Confluence; Hidden Lair=Reflecting Pool |
| 123 | 52.7 → 53.4 | 38.8 → 39.4 | Elven Passage=Misty Rainforest |
| 124 | 54.2 → 55.4 | 31.4 → 32.5 | Frontier Bivouac=Reflecting Pool; Vineglimmer Snarl=Hinterland Harbor; Fabled Passage=Verdant Catacombs |

Deck 116 all-owned option (on top of its row; the six unowned rares out): Smoldering Marsh=Blazemire Verge; Drowned
Catacomb=Gloomlake Verge; Sulfurous Springs=Dark Fortress; Blackcleave Cliffs=Razortrap Gorge; Darkslick Shores=Hidden Lair;
Shipwreck Marsh=Undercity Sewers. Mean 56.3, commander 57.8 (current list with the rares 55.2 / 55.1; row above 57.4 / 62.0).
Deck 115's commander costs {2}{G/U}, payable with either colour, so the simulator prints no commander figure. Deck 123: the Deserts and Fabled Passage stay (landfall, Desert cards).
