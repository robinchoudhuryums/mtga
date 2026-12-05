# Slimefoot and Squee pile — analysis (TEMPORARY working doc)

**Status: IN PROGRESS.** Delete once the deck is drafted and the findings are folded into its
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

- (none yet)

## 3. Cross-batch observations

- Oil-counter cluster (Churning Reservoir, Kuldotha Cackler, Urabrask's Anointer, Evolving
  Adaptive, Incubation Sac, Cinderslash Ravager, Gyox): it needs ~8 oil sources to function;
  this deck will not have them. A variant signal only if it keeps recurring.

## 4. Running verdicts

Legend: ★★★ take · ★★ strong · ★ real · ◇ situational · △ marginal · ✗ out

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

(after the last batch)
