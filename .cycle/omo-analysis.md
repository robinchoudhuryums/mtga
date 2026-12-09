# Omo, Queen of Vesuva — pile analysis (TEMPORARY working doc)

**Status: IN PROGRESS (grading).** Delete once the deck is drafted and the findings are folded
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

## 5. Consolidated plan (live)
