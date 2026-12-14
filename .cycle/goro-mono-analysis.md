<!-- status: DRAFTED deck=118 since=2026-12-12 -->
# Goro-Goro (mono-red) pile — analysis (TEMPORARY working doc)

**Status: DRAFTED as deck 118 (2026-12-12).** The board is attached to deck 118; owner picks are still open. Once settled, fold the bench into deck 118's `#: notes:` and delete this doc.

**Board:** https://claude.ai/artifact/FZSMohfwX8m3pQRJW2687c

**Source list:** the owner's 100-card pile plus 37 Mountains (2026-12-12), commander Goro-Goro, Disciple of Ryusei (mono-red, Historic Brawl). Board: `builds/goro-mono` (seed S). Distinct from deck 116, which runs this card as a partner piece under Goro-Goro and Satoru.

## 1. The decision framework

Commander text: *{R}: creatures you control gain haste until end of turn. {3}{R}{R}: create a 5/5 red Dragon Spirit with flying — activate only if you control an attacking MODIFIED creature (Equipment, Auras, counters).*

1. **The Dragon ability is an instant-speed mana sink that only works in combat.** So mana that exists DURING combat is worth more here than anywhere else. Firebending (mana until end of combat), Avatar Roku (six {R} whenever a player attacks), Fire Nation Palace (firebending 4), Brazen Collector, Birgi, Photon, Neheb, Raphael, Ninja Destroyer, The Last Agni Kai, Electro and Seething Song all pay for Dragons. Grade a mana card by how much it adds in combat.
2. **Something attacking has to be modified.** Equipment that brings its own body (Samurai's Katana, Hexgold Halberd, Dáin's Axe) is modified on turn one. So are counters on attack (Iroh, Dragon of the West's mentor, Thundering Raiju, Casey Jones, Inti, Laelia), backup (Voldaren Thrillseeker, Fearless Skald) and Auras/Roles (Monstrous Rage, Demonic Ruckus).
3. **{R} gives the whole team haste,** so creatures and token makers attack the turn they land. Summoning sickness is mostly off the table.
4. **Goro is a Goblin Samurai.** Godo untaps Samurai, Gilgamesh and Katana care about Samurai, and General Kreat makes Goblins when Goblins attack.
5. **Every Dragon Spirit is a 5/5 flier entering.** Damage-per-entering effects (General Kreat), power-scaling (Arni, Renowned Champion) and Dragon counts (Dragonkin Berserker's boast discount) all read it.
6. **Mono-red interaction is burn and fights.** A big modified attacker makes fights (Giantfall, The Last Agni Kai, Thorin) into removal. Damage amplifiers (Torbran, Fated Firepower, Raphael, the Muscle, Mjölnir) raise both the clock and the burn.
7. **Format:** 100-card singleton; the scaled A floor is interaction 12 and a sum of 19. The pile brings 37 Mountains plus Fire Nation Palace, The Lonely Mountain and Dwarven Mine.

## 2. Standing error list
- (none yet)

## 3. Cross-batch observations
- Three strands: combat mana feeding Dragons (Roku, firebending, Birgi), Equipment voltron (Katana, Jitte, Embercleave, Godo, Gilgamesh, Raubahn, Firion, Dáin), and counters (Raiju, Iroh, Casey Jones, All Will Be One). They feed each other through the "modified" condition.

## 4. Running verdicts
All 100 pile cards are graded, and the reasons and stars live on the board (`builds/goro-mono`), not here. Tally: ★★★ 15 · ★★ 27 · ★ 16 · ◇ 24 · △ 16 · ✗ 2. Every card is castable in mono-red and legal in Historic Brawl. The two ✗ are Doublecast (too few spells to copy) and Last Light of Durin's Day (finds a Dragon CARD; the pile has none, since the Dragons are tokens).

Outside-the-pile sweep (15 cards on the board, verdicts pre-draft): Sword of Feast and Famine (untaps lands in the damage step = Dragon mana), Chandra, Torch of Defiance (owned), Lizard Blades, Genji Glove (owned, extra combat), Swiftfoot Boots (owned), Combat Celebrant, Abrade (owned), Fable of the Mirror-Breaker, Fury, and Burst Lightning (owned) made the plan.

## 5. Consolidated plan (live) — 62 nonland + 37 lands

Measured on a scratch copy (`deck.py tier` on a path): floor **A** (interaction 17, card advantage 7, both against the scaled 12 / 19), protection 5, average mana value 3.08, board power 90 over 34 creatures. 79.9% keepable seven, 95.9% within two sevens with the free mulligan. Torbran / Roku / Fated Firepower are {R}{R}{R} and only short of 90% because of land count, not colour. Closest decks: 39 (89% theme similarity, 9 shared cards) and 116 (7 shared cards, the partner build of the same commander). Identity is distinct: mono-red, with combat mana feeding Dragons.

**Engine (14):** Avatar Roku · Iroh, Dragon of the West · Samurai's Katana · Hexgold Halberd · Embercleave · Mjölnir · Godo · Gilgamesh · Raubahn · Thorin · Thundering Raiju · Great Train Heist · Torbran · Dáin Ironfoot.
**Strong (25):** Blazing Firesinger · Brazen Collector · Firebending Student · Neheb · Hard-Won Jitte · Two-Handed Axe · Diamond Pick-Axe · Toralf · Chainsaw · Firion · Rebel Salvo · Upriser Renegade · Casey Jones · All Will Be One · Inti · Laelia · Voldaren Thrillseeker · Dragonkin Berserker · General Kreat · Iroh's Demonstration · Giantfall · The Last Agni Kai · Screaming Nemesis · Monstrous Rage · Fated Firepower.
**Outside (10):** Sword of Feast and Famine · Chandra, Torch of Defiance · Lizard Blades · Genji Glove · Swiftfoot Boots · Combat Celebrant · Abrade · Fable of the Mirror-Breaker · Fury · Burst Lightning.
**Fill (13 of the 16 ★):** Birgi · Bearded Axe · Daredevil's Billy Club · Valduk · Judgment Bolt · Raphael, the Muscle · Heartfire Hero · Fearless Skald · The Vision and Scarlet Witch · Origin of Thor · Trial of Agony · Demonic Ruckus · Thor, God of Thunder.
**★ left out (first in if a slot opens):** Fearless Liberator, Magda, Brazen Outlaw (about 10 Dwarves — a real but secondary axis), Iroh, Firebending Instructor.
**Lands (37):** 34 Mountain · Fire Nation Palace · The Lonely Mountain · Dwarven Mine. All three are conditional taplands that are untapped in practice in mono-red.

**Protect (what `cuts` cannot see):** Avatar Roku and Brazen Collector / Firebending Student / Blazing Firesinger (combat mana; their value is the Dragon activation, which no role pattern reads); Raubahn and Firion (they move or copy Equipment, and are roleless to the classifier); Sword of Feast and Famine (untaps lands; read as a pump).

**Open questions for the owner:** the Dwarf sub-theme (Magda + Bearded Axe + Fearless Liberator) is in or out as a package; and whether card advantage (7) wants Buster Sword or Jack of Hearts over a fill card.
