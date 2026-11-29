# Vraska pile — analysis (TEMPORARY working doc)

**Status: IN PROGRESS.** New Historic Brawl deck (will be deck 110) around Vraska, Soul of Stone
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

(none yet)

## 3. Cross-batch observations

(none yet)

## 4. Running verdicts

## 5. Consolidated plan (live)
