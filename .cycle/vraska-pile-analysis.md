<!-- status: DRAFTED deck=110 since=2026-11-29 -->
# Vraska pile — analysis (TEMPORARY working doc)

**Status: DRAFTED 2026-11-29 as deck 110 (Stone Fleet); board builds/vraska. Rounds 1-21 of the owner's picks applied by 2026-12-01 and the deck ingested as fully crafted the same day (each round is in the deck's `#: notes:`). Open: Proud Pack-Rhino (for Elsha) and Cloudsculpt Armorer (for Starship Enterprise) sit on the board as suggestions; the owner's older unpaired add marks and 76 bench marks remain.** New Historic Brawl deck (will be deck 110) around Vraska, Soul of Stone
(URW). Delete once the deck is drafted and the findings are folded into its `#: notes:` block.

**Source list:** `.cycle/vraska-pile.txt` (249 distinct cards, all resolved; the owner's
2026-11-29 paste). Cards already in other decks are graded too: the collection is shared.
Verdicts are kept in `.cycle/vraska-verdicts.tsv` until the deck file exists and the Builder
board can be created (a board needs a deck).

## 1. The decision framework

Commander: **Vraska, Soul of Stone** {U}{R}{W} — "Artifact creatures you control have vigilance.
Whenever you cast a noncreature spell, create a 1/1 colorless Sculpture Treasure artifact
creature token with '{T}, Sacrifice this token: Add one mana of any color.'"

1. **Every noncreature spell is worth a body, an artifact and a mana.** Vraska's token is an
   artifact CREATURE (crew 1, chump, sacrifice fodder, artifact count) and a Treasure (ramp,
   fixing). So noncreature spells double-dip; creature spells do not. Count noncreature spells.
2. **Vehicles, artifacts, enchantments, planeswalkers and equipment are noncreature spells when
   cast.** A vehicle is a Vraska trigger, and Vraska's tokens crew it. Crewed vehicles are
   artifact creatures, so they attack with vigilance (no tap-down cost to a crewed attack).
3. **Monks / prowess / magecraft / "whenever you cast a noncreature spell" all fire on the same
   trigger as Vraska** (Monastery Mentor, Narset, Jeskai Ascendancy, Shiko). They stack with
   rule 1 rather than competing with it.
4. **Artifact-count payoffs** (improvise, affinity, metalcraft, "for each artifact") read the
   tokens too. Sacrifice-an-artifact payoffs eat the tokens AFTER they have been used (the
   token's own mana ability sacrifices it, so it does both if the payoff reads Treasures).
5. **Tokens are 1/1 creatures**, so they die to sweepers and pump with anthems. A one-sided
   anthem for artifact creatures (or all creatures) multiplies the board.
6. **Colours URW; crew, cast triggers and artifact counts are not tags the tools score well**
   (G-67): grade crew enablers and noncreature-cast payoffs by hand.
7. **Brawl basics:** 100 cards, ~36-37 lands, interaction around 12+ (A floor at 100 cards),
   card advantage around 10.

## 2. Standing error list

- **Treasure-lock cards break Vraska**: Quark ('you can't sacrifice Treasure tokens') turns the Sculpture tokens into vanilla 1/1s. Graded out.
- **Draconic Visitor trades the tokens' mana for 5/5 fliers** — a real choice, not a free upgrade.

## 3. Cross-batch observations

- **The pile is three engines on one trigger**: Vehicles/Spacecraft (cast = token, tokens crew/station), Monk spellslinger (Mentor, Lam, Narset, Ascendancy) and artifact-count payoffs (Urza, Alibou, Unimatrix Adjunct, Fateful Discovery). All three key off noncreature spells, so they combine rather than compete.
- **Instant/sorcery payoffs are a poor fit** (Gandalf the Grey, Prismari, Storm-Kiln, Kylox, Galazeth): the deck's noncreature spells are mostly permanents.
- **Interaction is thin in the pile**: about a dozen real answers (Hovership, Limousine, Holodeck, Snare, Vault Guardsman, Mjölnir, Road Rage, Stone by Sunlight, Chandra Chill, Teferi, Turbocharged Escape, Otawara); all are in the draft.

## 4. Running verdicts

## 5. Consolidated plan (live)

Draft written as `decks/110-stone-fleet/deck.txt`: 62 spells + Vraska + 37 lands, floor A (interaction 12 +6 unclassified, card advantage 17), avg MV 3.62, sources W 20 / U 18 / R 16 after one Island -> Plains. 29 craft targets.
Bench (★★ or better, not in the draft): Cayth, Xho Cai, Shiko and Narset, Narset of the Ancient Way, Elsha, Lita, Alacrian Armory, Jaya, Monk Class, Ojutai Exemplars, Mendicant Core, Malcator, Cid, Cephalopod Sentry, Anim Pakal, Sami, Iron Man Master of Machines, Iron Man Titan of Innovation, Windcrag Siege, Halo Fountain, Dollmaker's Shop, Unctus, Iron Man Bleeding Edge, Mm'menon the Right Hand.
