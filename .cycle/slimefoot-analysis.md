<!-- status: DRAFTED deck=112 since=2026-12-05 -->
# Slimefoot and Squee pile — analysis (TEMPORARY working doc)

**Status: DRAFTED into deck 112 (2026-12-05); awaiting the owner's picks on the board.** Delete once the deck is drafted and the findings are folded into its
`#: notes:` block. A scratchpad, not a source of truth — decks/ are.

**Source list:** the owner's 153-card pile (2026-12-05), commander Slimefoot and Squee (MOC),
New 100-card Historic Brawl deck, colours B/R/G. Board: `builds/slimefoot` (seed deck S).

**Dedup deviation:** the skill dedups a pile against existing decks. That is right for a pile
aimed at an existing deck and WRONG for a new one: decks share the collection, so the 52 pile
cards already in other decks are still candidates here. Nothing was removed.

## 1. The decision framework

The commander's text decides everything:

> Whenever Slimefoot and Squee enters or attacks, create a 1/1 green Saproling creature token.
> {1}{B}{R}{G}, Sacrifice a Saproling: Return this card and up to one other target creature
> card from your graveyard to the battlefield. Activate only as a sorcery.

1. **The second ability works from the GRAVEYARD.** In Brawl the commander may go to the
   graveyard instead of the command zone, and then for four mana it comes back WITH any creature
   card — no mana-value cap. So the deck is a reanimator whose engine is its own commander.
2. **It needs a Saproling on the battlefield while the commander is dead.** The commander's own
   Saprolings come from entering and attacking, but the deck must also run other Saproling makers
   so the loop survives a wrath. Pile count: 10 Saproling makers (Shroofus, Ferrafor, Nemata,
   The Mycotyrant, Verdeloth, Tendershoot Dryad, Saurian Symbiote, Verdant Embrace, Slimefoot the
   Stowaway, The Skullspore Nexus). This is the scarcest resource — grade every maker high.
3. **Printed cost of a big creature barely matters.** A 6-7 power creature is a reanimation
   target first and a hard cast second. Grade a fatty on what it does when it arrives free on
   turn 5-6, not on whether {5}{R}{R} is castable. Pile has 13 creatures of power 6+.
4. **The yard must fill.** A reanimation target in hand is dead; it needs self-mill, discard,
   or sacrifice to reach the graveyard. Pile has 18 mill/discard cards. Count these.
5. **The commander must reach the graveyard on demand.** A free sacrifice outlet (Korvold,
   Ziatora's end step, Evereth, Ayara, Nemata, Thallid Soothsayer, Grafted Butcher, Fiend Artisan)
   lets you kill your own Slimefoot at sorcery speed and loop it. Outlets are an engine piece,
   not filler.
6. **Saprolings dying is value, not loss.** Sacrifice payoffs (Korvold draws, Slimefoot the
   Stowaway drains, Vat of Rebirth oil) turn the token stream into cards and damage.
7. **G-42 in reverse:** graveyard hate (Ghost Vacuum) and symmetrical exile fight this deck.
   Living End sacrifices our own board too. Read those against the plan.
8. **Off-plan clusters are expected** — the pile includes an oil-counter cluster (ONE) and a
   land-sacrifice cluster (Szarel / Hearthhull). Judge them on whether they serve the plan above,
   never on category alone.

## 2. Standing error list

- Nemata exiles opposing creatures that would die, so Tergrid (steals sacrificed permanents) gets
  nothing while Nemata is out. Run one, not both; Nemata won (it is a Saproling source).
- The pile holds no lands. The manabase is drawn from owned B/R/G lands (`suggest --lands --owned`).
- Deck 109 (returners) reads 97% theme-similar (graveyard + reanimator) but shares 8 cards and is
  a different commander and colour pair; similarity there is themes, not cards (G-47).

## 3. Cross-batch observations

- Oil-counter cluster (Churning Reservoir, Kuldotha Cackler, Urabrask's Anointer, Evolving
  Adaptive, Incubation Sac, Cinderslash Ravager, Gyox): it needs ~8 oil sources to function;
  this deck will not have them. A variant signal only if it keeps recurring.

## 4. Running verdicts

Legend: ★★★ take · ★★ strong · ★ real · ◇ situational · △ marginal · ✗ out

### Batches 2-5

Graded on the board (`builds/slimefoot`, one reason and one verdict per card). Headline takes:
Tendershoot Dryad, Slimefoot the Stowaway, Sheoldred (both), Grim Reaper's Scythe, Insidious Roots,
Reanimate, Fiend Artisan, Grist and Virtue of Persistence at ★★★; the oil, land-sacrifice and
Lhurgoyf clusters out.

### Batch 1 (cards 1-30)

| Card | Verdict | Note |
|---|---|---|
| Korvold, Fae-Cursed King | ★★★ | sac outlet on enter/attack (can sacrifice the commander), draws on every sacrifice |
| Etali, Primal Conqueror | ★★★ | 7/7 reanimation target that casts free spells on arrival |
| Ziatora, the Incinerator | ★★ | end-step sac outlet: damage plus three Treasures |
| Soulcoil Viper | ★★ | 3-mana reanimator, sacrifices itself |
| Vat of Rebirth | ★★ | every Saproling death is an oil counter; four reanimates |
| Glissa Sunslayer | ★★ | removal on a body; draws |
| Eddie Brock | ★ | returns an MV-1-or-less creature; Venom sacrifices for cards |
| Riveteers Ascendancy | ★ | needs a real (non-token) sacrifice to return a lesser-MV creature |
| Urabrask's Forge | ★ | a hasty token every turn that dies at end step (sacrifice fodder) |
| Coram, the Undertaker | ★ | mills each attack, casts from what was milled |
| Darigaaz, Shivan Champion | ★ | 5/5 flier with delayed free permanents |
| Migloz, Maze Crusher | ★ | 4/4 for 3 with artifact/enchantment removal |
| Darigaaz Reincarnated | ◇ | 7/7 target that returns from exile |
| Living End | ◇ | mass reanimation, but suspend 3 and it sacrifices our board |
| Winter, Misanthropic Guide | ◇ | symmetrical draw two |
| The Reaper, King No More | ◇ | steals dying creatures with -1/-1 counters |
| Ziatora's Envoy | ◇ | free spells off combat damage |
| Gyox, Brutal Carnivora | ◇ | oil duplicates of dying creatures |
| Cinderslash Ravager | ◇ | 1 damage to each opposing creature (anti-token) |
| Szarel, Genesis Shepherd | △ | land-sacrifice payoff; a different deck (89) |
| Hearthhull, the Worldseed | △ | land-sacrifice Spacecraft |
| Soul of Windgrace | △ | land-discard value |
| Mr. Orfeo, the Boulder | △ | doubles a creature's power on attack |
| Ognis, the Dragon's Lash | △ | haste Treasures |
| Disa the Restless | △ | Lhurgoyf package |
| Kuldotha Cackler, Churning Reservoir, Urabrask's Anointer, Evolving Adaptive, Incubation Sac | ✗ | oil cluster, no oil support |

## 5. Consolidated plan (live)

Applied as deck 112 with two changes made while drafting: −Seer of Stolen Sight +Liliana, Dreadhorde
General (a draw per creature death) and −Eddie Brock +Wrenn and Realmbreaker (any-colour lands, mill three).


Draft 100 (scratch, measured): commander + 62 nonland + 37 lands. Floor A (interaction 15,
card advantage 8, per-60 scaled), ramp 5, avg MV 3.86, sources B22 R19 G21, mean on-curve 50%.
Three cards from outside the pile: Fang is in the pile; Arcane Signet and Herd Heirloom are owned ramp.

**Nonland (62):** Fang, Fearless l'Cie; Arcane Signet; Herd Heirloom; Korvold, Fae-Cursed King; Etali, Primal Conqueror // Etali, Primal Sickness; Ziatora, the Incinerator; Soulcoil Viper; Glissa Sunslayer; Tendershoot Dryad; Slimefoot, the Stowaway; Evereth, Viceroy of Plunder; Ayara, Widow of the Realm // Ayara, Furnace Queen; Sporecrown Thallid; Nemata, Primeval Warden; The Mycotyrant; Verdeloth the Ancient; Thallid Soothsayer; Sheoldred // The True Scriptures; Sheoldred, Whispering One; Syr Konrad, the Grim; Vash, Freelance Archaeologist; Verdant Kraken; Vorinclex // The Grand Evolution; Vorinclex, Voice of Hunger; Urabrask the Hidden; Ruthless Technomancer; Fiend Artisan; Ancient Brass Dragon; Jet Collector; Alesha, Who Laughs at Fate; Orcus, Prince of Undeath; Seedship Broodtender; Saurian Symbiote; Shroofus Sproutsire; Deathbonnet Sprout // Deathbonnet Hulk; Eddie Brock // Venom, Lethal Protector; Migloz, Maze Crusher; Coram, the Undertaker; Seer of Stolen Sight; Vat of Rebirth; The Skullspore Nexus; Grim Reaper's Scythe; Insidious Roots; Blighted Nightmare; Ninja Teen; Soul Enervation; Reanimate; Desperate Plea; The Soul Stone; Too Evil to Stay Dead; Rescue from the Underworld; The Rise of Sozin // Fire Lord Sozin; Grist, the Hunger Tide; Virtue of Persistence // Locthwain Scorn; Invasion of Ikoria // Zilortha, Apex of Ikoria; Rakdos Joins Up; Rise of the Witch-king; Diregraf Rebirth; Back for More; Verdant Embrace; Dredger's Insight; The Long Reach of Night // Animus of Night's Reach.

**Lands (37):** Blazemire Verge; Blightstep Pathway; Blood Crypt; Command Tower; Commercial District; Cragcrown Pathway // Timbercrown Pathway; Dark Fortress; Darkbore Pathway // Slitherbore Pathway; Dragonskull Summit; Fabled Passage; Mana Confluence; Overgrown Tomb; Prismatic Vista; Riveteers Overlook; Stomping Ground; Training Compound; Twisted Landscape; Wastewood Verge; Woodland Cemetery; Ziatora's Proving Ground; 7 Swamp (TRK) 321, 6 Forest (TRK) 325, 4 Mountain (TRK) 323.

**Protect (the ranking cannot see these):** Tendershoot Dryad, Slimefoot the Stowaway, Insidious Roots
(Saproling supply and mana for the commander's activation), Korvold, Fiend Artisan (outlets that
put the commander in the graveyard).

**Benched, next in line:** Tergrid (if Nemata goes), Fang's siblings Gix and Chalk Outline (card draw),
Living End, Bringer of the Last Gift, Darklight Phoenix, Haunt of the Dead Marshes, Mister Immortal.

### Outside the pile (2026-12-06)

27 cards added to the board (owned and craft), graded against deck 112. Core package, written to the
board as suggested swaps and measured (interaction 16 -> 18, avg MV 3.90 -> 3.67, ramp 5 -> 7):
Ignoble Hierarch for Herd Heirloom, Pitiless Plunderer for Coram, Fanatic of Rhonas for Verdant Embrace,
Assassin's Trophy for Migloz, Infernal Grasp for Rescue from the Underworld, Goblin Bombardment for Too
Evil to Stay Dead, Deadly Dispute for Diregraf Rebirth, Priest of Forgotten Gods for Urabrask the Hidden.
Reanimation is the over-supplied axis (about 20 effects), so three of the cuts come from it.
Second tier: Molt Tender, Six, Moldervine Reclamation, Doubling Season, Sheoldred the Apocalypse, Minsc &
Boo. Culling Ritual is out (it destroys our own Saprolings).
