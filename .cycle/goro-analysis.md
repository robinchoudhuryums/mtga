<!-- status: DRAFTED deck=116 since=2026-12-11 -->
# Goro-Goro and Satoru pile — analysis (TEMPORARY working doc)

**Status: DRAFTED into deck 116 (decks/116-goro-goro); board https://claude.ai/artifact/Kbra8caMe4zF74oha9Azsd attached to it. Awaiting owner tuning.** Delete once the deck is drafted and the findings are folded into its
`#: notes:` block. A scratchpad, not a source of truth — decks/ are.

**Source list:** `/tmp/claude-0/s/267464313961/scratchpad/goro-pile.txt` (156 cards plus the
commander; all resolve, all are Historic Brawl legal and inside U/B/R identity). Board:
`builds/goro` (seed deck, key S). No cards were removed for being in other decks: this is a
NEW deck, and decks share the collection.

**Neighbour:** deck 87 (Loki's Legion, the owner's other Grixis brawl deck — a Villains
deck). This build must be distinct: haste, cast-and-attack, Dragon tokens.

## 1. The decision framework

The commander, read in full:

> Whenever one or more creatures you control that entered this turn deal combat damage to a
> player, create a 5/5 red Dragon Spirit creature token with flying.
> {1}{R}: Creatures you control gain haste until end of turn.

1. **The number that decides a creature is "can it connect the turn it arrives?"** A creature
   that entered this turn must deal combat damage to a PLAYER. So the axes are: evasion
   (flying, menace, can't be blocked, trample), haste (its own, or the commander's {1}{R}),
   and arriving ATTACKING ("tapped and attacking" tokens, hasty copies). A big ground
   creature with no evasion is graded on its own merits, not as an engine piece.
2. **One trigger per combat-damage step, not per creature.** Double strike and first strike make TWO damage steps, so a double striker that entered this turn can make two Dragons (Spider-Man, Web-Spinner). "One or more" means a second
   creature connecting in the same step makes no second Dragon. More Dragons come from more
   combat-damage steps (first strike / double strike makes two steps), extra combats, or a
   second Goro-type effect. Grade "two attackers that entered" as redundancy, not as two
   Dragons.
3. **Arriving ATTACKING, or as a hasty copy, is the best enabler.** Tokens created "tapped and attacking" (Maestros Diabolist's Devil, Kari Zev's Ragavan, Olivia's returned creature, Calamity's copies) entered this turn and are already attacking, so only blockers stand between them and a Dragon. Hasty copy-makers (Orthion, Splinter Twin, Chandra, Flameshaper +1, Cursed Mirror, Gray and Adira) make a copy of your best FLIER enter each turn. The pile holds no ninjutsu card (see error 1).
4. **Haste is the commander's job at {1}{R}; a card's own haste saves that mana.** Haste
   granters for the team are redundancy, not new effects — rate them below evasion.
5. **Cheap creatures matter more than big ones.** The trigger wants a creature cast that turn;
   two-drops and three-drops let you cast one AND pay {1}{R}. Track the creature count and
   curve.
6. **Planeswalkers are a separate axis.** The pile is walker-heavy. A walker that makes
   evasive creature tokens (an unblockable Ninja, a flier) feeds rule 1 every turn and is an
   engine; a walker that does neither is graded as card advantage / removal only. A
   superfriends variant may be signalled — note it in §3, decide at the end.
7. **Dragon Spirit tokens are 5/5 fliers** — Dragon payoffs (Dragon lords, "Dragons you
   control") pay off the commander's output, so count them as engine pieces.
8. **Interaction in Grixis brawl:** the 100-card A floor needs interaction 12 and a sum of 19
   with card advantage. Track both from the first draft.
9. **Ownership and craft cost are information only** (Player Profile). Rotation does not apply
   (Historic Brawl does not rotate).

## 2. Standing error list

1. **No ninjutsu in the pile.** Satoru, the Infiltrator draws when creatures enter without being cast; Goro-Goro, Disciple of Ryusei is haste for {R} and a Dragon maker. Framework rule 3 was rewritten around enter-attacking tokens and hasty copies.
2. **Stealing a creature is not "entering".** Angrath's −3, Worf, Grilka, The Shattered States Era and Loki gain control of a creature; it did not enter this turn, so it does not satisfy the commander.

## 3. Cross-batch observations

## 4. Running verdicts

Legend: ★★★ take · ★★ strong · ★ real · ◇ situational · △ marginal · ✗ out

## 5. Consolidated plan (live)

### Batch 1 (cards 1–30)
★★★ Kaito Shizuki, Kaito, Cunning Infiltrator (unblockable Ninja / unblockable new creature). ★★ Ashiok, Nightmare Muse; Nicol Bolas, Dragon-God; Nicol Bolas, the Ravager; The Theorist; Ajani Unrelenting; Ugin, Eye of the Storms; Kaza; L'Rell; Dragonlord Kolaghan; Lightning Stormkin; Sprite Dragon; Malcolm; Frostcliff Siege. ★ Ob Nixilis; Bolas God-Pharaoh; Angrath; Teferi, Master of Time; Jace, Arcane Strategist; Darklight Phoenix; Frostbite Pyromental. ◇ Ashiok, Nightmare Weaver; Tasha; Teferi, Temporal Pilgrim; Sanctum Lurker; Ayara; Stormcatch Mentor. △ Karn, the Great Creator; Sala.

### Batch 2 (cards 31–60)
★★★ Storm Fleet Sprinter (haste + unblockable), Brudiclad (turns every token into a 5/5 flying Dragon Spirit). ★★ Saheeli, Jewel of Avishkar; Iron Man; The Locust God; Stingerquill Charm; Ingris Stingerquill; Olivia; Zagras; Maestros Diabolist. ★ Gray and Adira; Rootha; Banescale Serpent; Dreadhorde Butcher; Duras Sisters; Choreographed Sparks; Cunning Coyote; D-7 Battle Cruiser; Draconautics Engineer. ◇/△ the rest (haste granters redundant with the commander, rule 4).

### Batch 3 (cards 61–90)
★★★ Whirlwind, Killer Cyclone (entered-this-turn attackers make a blocker unable to block). ★★ Goro-Goro, Disciple of Ryusei; Hazoret, Godseeker; Cursed Mirror; Screaming Nemesis; Samurai's Katana; Enduring Courage. ★ Resilient Roadrunner; Samut; Captain Lannery Storm; Chandra, Acolyte of Flame; Howlsquad Heavy; Laelia. ◇/△ the rest.

### Batch 4 (cards 91–120)
★★★ Spider-Man, Web-Spinner (double strike = two Dragons), Glorybringer, Goldspan Dragon, Nova Hellkite (warp recasts). ★★ Kari Zev; Manaform Hellkite; Orthion; Rekindling Phoenix; Smaug; Tannuk; The Fire Crystal; Cosmic Sovereign; Dragonwing Glider. ★ Iroh; Jaxis; Ogre Battledriver; Smellerbee; Sneak Attack; Splinter Twin; Thundering Raiju; Zariel; Purphoros. ◇/△ the rest.

### Batch 5 (cards 121–156)
★★ Sarkhan, the Dragonspeaker; Chandra, Flameshaper; Shivan Devastator; Rogue Class; The Infamous Cruelclaw. ★ There and Back Again; Urabrask; Dracosaur Auxiliary; Spider-Punk; Satoru; Invasion of Azgol; Dazzling Flameweaver. ◇/△ the rest.

## 3. Cross-batch observations (filled after batch 5)

- **The pile is red with a blue/black rim.** Almost every creature is red; blue and black arrive as walkers and gold cards. The mana should be red-heavy with a smaller blue/black share, which the draft's land pass has to measure.
- **Haste is oversupplied** (20+ granters). Rule 4 put most at ◇/★: the commander already gives haste. The scarce resource is a way for a NEW creature to connect: fliers with haste, unblockable makers (Kaito ×2, Storm Fleet Sprinter, Hazoret), blocker removal on attack (Whirlwind, Spider-Man), and tokens that arrive attacking.
- **Flying haste Dragons are the spine**: Goldspan, Glorybringer, Nova Hellkite, Smaug, Shivan Devastator, Cosmic Sovereign, Kolaghan, Sprite Dragon, Manaform Hellkite, plus the commander's own Dragon Spirits. Brudiclad can turn every token into a Dragon Spirit copy.
- **Interaction in the pile is about 10 pieces at ★★ or better** (Glorybringer, Nova Hellkite, Stingerquill Charm, Bolas Dragon-God, Sarkhan, Chandra Flameshaper, Ugin, Ajani's sweeper, Bolas the Ravager's flip side) plus Invasion of Azgol. The A floor needs 12 per 100, so the draft should add cheap instant removal from outside the pile.
- **Variant signal: Grixis superfriends.** Seventeen walkers sit in the pile (three Bolases, two Ashioks, two Teferis, two Jaces, Tasha, Karn, Ugin, Ob Nixilis, Angrath, plus Sanctum Lurker). Most do nothing for this commander; together they are a different deck. Not built here — noted for the owner.
- **Distinct from deck 87** (Loki villains): this list wins with hasty evasive creatures and Dragon tokens, not villain synergies.

## 5. Consolidated plan (live)

**Core (★★★, 9):** Kaito Shizuki, Kaito, Cunning Infiltrator, Storm Fleet Sprinter, Whirlwind, Spider-Man, Web-Spinner, Glorybringer, Goldspan Dragon, Nova Hellkite, Brudiclad.

**Strong (★★, 41)**, by role:
- Evasive hasty threats: Kaza, Lightning Stormkin, Sprite Dragon, Malcolm, Iron Man, Ingris, Olivia, Zagras, Kolaghan, Rekindling Phoenix, Smaug, Cosmic Sovereign, Shivan Devastator, Nicol Bolas the Ravager, Hazoret, Screaming Nemesis.
- Tokens that enter and connect: L'Rell, Maestros Diabolist, Kari Zev, Saheeli, The Locust God, Manaform Hellkite, Samurai's Katana, Dragonwing Glider.
- Copies: Cursed Mirror, Orthion, Chandra, Flameshaper.
- Haste/cost engines: Goro-Goro, Disciple; Tannuk; The Fire Crystal; Enduring Courage; Frostcliff Siege.
- Walkers and interaction: Ashiok, Nightmare Muse; Nicol Bolas, Dragon-God; The Theorist; Ajani Unrelenting; Ugin; Sarkhan; Stingerquill Charm.
- Card advantage: Rogue Class, The Infamous Cruelclaw.

That is 50 cards. A 100-card list is about 36 lands + 63 spells, so the core and strong tiers fill most of it; the rest comes from ★ picks (Invasion of Azgol for interaction, Samut or Urabrask for haste, Satoru, Laelia) and outside interaction.

**Gaps for the draft:** cheap instant-speed removal (target 12 interaction), a Grixis manabase, and card advantage (the pile has Theorist, Rogue Class, Cruelclaw, Locust God, Kaito Shizuki).

**Protect (when drafted):** the commander's enablers the ranking cannot see — Whirlwind (its text only reads "entered this turn" attackers), Brudiclad (a token copier), Kaito, Cunning Infiltrator.


### 2026-12-10 — drafted as deck 116
From the pile: 49 cards from the ★★★/★★ tiers plus Laelia. From outside: Lightning Bolt, Fatal Push, Infernal Grasp, Heartless Act, Go for the Throat, Terminate, Kolaghan's Command, Fiery Confluence, Bonecrusher Giant; Arcane Signet, Talisman of Indulgence, Talisman of Creativity; 37 lands. Left out of the ★★ tier: Nicol Bolas, Dragon-God ({B}{B}{B} in a red-heavy base). Changed in drafting: Bedevil (swapped for Terminate, {B}{B}{R} read 48% on turn 3) and Satoru (swapped for a 37th land). Measured: floor A (interaction 19, card advantage 8), avg MV 3.54, fourth land by turn 4 54.5%, sources U 20 / B 19 / R 27, tapped lands cost 2.1 points a card. Plan header set to midrange, not aggro: the curve runs to six-drops.

### 2026-12-10 — outside fits for deck 116 (proposed, nothing applied)
Sweep of G-less Grixis Historic Brawl cards for ninjutsu, extra combats, double strike, Dragon payoffs, tapped-and-attacking tokens and cheap flying haste. Key rules insight: every extra combat or double-strike damage step is another Dragon, because creatures that entered this turn still qualify, and the first Dragon Spirit (entered this turn) attacks in the second combat. Ninjutsu puts a creature in attacking and unblocked: a guaranteed trigger.
★★★: Satoru Umezawa, Combat Celebrant, Embercleave, Raphael, the Nightwatcher (owned). ★★: Aggravated Assault, Savage Beating, Fury, Thousand-Faced Shadow (owned), Scourge of Valkas (owned), Lathliss (owned), Pick Up the Pace. Spice ★: Goddric, Rivaz, Hanweir Garrison, Rankle, Olivia Mobilized for War, Slickshot Show-Off, Stormchaser Mage, Spider-Man 2099, Kaito Bane of Nightmares, Moraug, Relentless Assault.
Suggested package (8, on the board): Laelia→Satoru Umezawa; Fire Crystal→Combat Celebrant; Tannuk→Raphael; Iron Man→Scourge of Valkas; Cosmic Sovereign→Lathliss; Enduring Courage→Embercleave; Saheeli→Thousand-Faced Shadow; Zagras→Pick Up the Pace. Measured: floor A, interaction 20, card advantage 7 (Satoru's dig and Pick Up the Pace are uncounted), early drops 19, avg MV 3.46.

### 2026-12-10 — owner marks + mobilize/sneak/dash pass (nothing applied)
Owner marks: adds Satoru Umezawa, Embercleave, Raphael, Scourge of Valkas, Thousand-Faced Shadow, Pick Up the Pace; cuts Laelia, Enduring Courage, Ugin, Talisman of Creativity, Talisman of Indulgence; benched Aggravated Assault; Combat Celebrant/Fire Crystal pair left open; asked whether Kolaghan's −10 clause triggers in Brawl (it practically never does in singleton; answered on the board). Concern: both Talismans out drops ramp from 6 to 4 cards while Satoru's ninjutsu ({2}{U}{B}) and Embercleave want mana; recommended keeping Talisman of Indulgence.
Pass over mobilize, sneak (the TMNT "return an unblocked attacker" keyword: enters attacking unblocked, a guaranteed trigger), dash and blitz (re-enter every turn), warp, unearth: ★★★ Elektra (owned; sneak + removal), Ragavan (dash re-enters every turn). ★★ Splinter, Oroku Saki (both owned sneak), Goblin Heelcutter, Death-Greeter's Champion, Stadium Headliner, Highway Reaver. Mobilize tokens enter attacking but are ground 1/1s: ★ at best except Stadium Headliner (removal).

### 2026-12-10 — round 1 applied to deck 116
Applied (owner): −Laelia +Satoru Umezawa; −Enduring Courage +Embercleave; −Ugin +Raphael; −Talisman of Creativity +Scourge of Valkas; −Dragonlord Kolaghan +Elektra; −The Fire Crystal +Ragavan. Talisman of Indulgence kept. Floor A (interaction 20, card advantage 6), avg MV 3.49. Pending: Thousand-Faced Shadow and Pick Up the Pace need cuts; suggested Tannuk and Zagras (alternatives Cosmic Sovereign, Iron Man). Note: Ragavan switches off Kari Zev's Ragavan conjure while he is out. Wishlist +Satoru Umezawa, Ragavan (Embercleave already listed).

### 2026-12-11 — owner marks round 2 (feedback, nothing applied)
Adds marked: Thousand-Faced Shadow, Pick Up the Pace (both pending cuts), Highway Reaver, Iroh, Rootha, Spider-Punk, Thundering Raiju, D-7 Battle Cruiser; no new cuts; ten cards benched. Answered: Iroh's firebending mana lasts only until end of combat (pays Embercleave and ninjutsu/sneak generic costs, not main-phase spells or the commander's haste), so it is not a rock replacement. Tempestra re-graded ★ (copies legends, about 11 artifact sources). Suggested pairs: Thousand-Faced Shadow←Tannuk, Pick Up the Pace←Zagras, Highway Reaver←Cosmic Sovereign (together: floor A, interaction 20, card advantage 6, avg MV 3.37). Iroh, Rootha, Spider-Punk, Thundering Raiju and D-7 grade ★/◇, below the in-deck cards they would replace.

### 2026-12-11 — owner marks round 3 (feedback, nothing applied)
New: adds Devilish Valet, Magda; cuts Fatal Push, Infernal Grasp, Talisman of Indulgence; benched Big Spender, Sethron, Valduk, Tilonalli's Summoner. That makes 10 adds against 3 marked cuts plus 3 suggested (Tannuk, Zagras, Cosmic Sovereign). Four more cuts suggested on the board: Ashiok→Iroh, Chandra Flameshaper→Rootha, Lightning Stormkin→Spider-Punk, Dragonwing Glider→Thundering Raiju (alternates: Iron Man, Cursed Mirror, Hazoret). Full 10-pair package measured: legal, floor A, interaction 20→17, card advantage 6, board power 109→117, early drops 17→18, avg MV 3.49→3.32.
Answered on the board: Big Spender's spellbook is antique artifacts (partial list only; Scryfall carries no spellbook) and its Treasure needs a BLOCK — benched. Minotaurs: 47 legal bodies but three payoffs, mostly ground vanilla — no; Moraug, Fury of Akoum stands alone (a land drop in a main phase = an extra combat = another Goro trigger). Valduk: three Equipment, two of which attach to their own tokens — benched. Magda: about 7 crime spells; three Treasures make a hasty flying 4/4 that enters precombat.
Moraug, Fury of Akoum re-graded spice ★ → ★★ (owner asked). Main-phase landfall means an extra combat and an untap, so another Goro trigger; a fetch gives two. Its limit is the land drop: at 37 lands, the chance of having one to play is 54% on turn 6 and 39% on turn 10 (simulated). That ceiling keeps it below Combat Celebrant's ★★★.

### 2026-12-11 — owner marks round 4 (feedback, nothing applied)
Owner accepted cuts Chandra Flameshaper, Dragonwing Glider, Lightning Stormkin, Tannuk; dismissed the Zagras and Cosmic Sovereign suggestions; added Combat Celebrant (★★★) and cut Bonecrusher Giant; benched Enduring Courage. That makes 11 adds against 8 cuts, with Ashiok→Iroh still suggested. Two more suggested: Rogue Class→Highway Reaver (Pick Up the Pace duplicates its engine for one card) and Saheeli, Jewel of Avishkar→Pick Up the Pace. The Theorist was the alternative to Saheeli; measured, it costs a point of card advantage (6→5). Full 11-pair package: legal, floor A, interaction 20→16, card advantage 6, board power 109→122, avg MV 3.49→3.40. Cheap removal left (MV 2 or less): Bolt, Heartless Act, Go for the Throat, Terminate, Stingerquill Charm.

### 2026-12-11 — round 2 applied; Highway Reaver cuts; fixing pass
Applied (owner): −Saheeli, Jewel of Avishkar +Pick Up the Pace (filed under Card advantage; wishlisted). Quality guard clean, rationale current, preflight READY.
Highway Reaver cut alternatives (Rogue Class suggestion withdrawn): Iron Man (same flying role at five mana; first choice), The Theorist (Illusions have no haste; costs a point of card advantage), Hazoret (attacks only at max speed).
Fixing pass, for rock slots that also do something: ★★★ Dragon's Hoard (any colour, and every Dragon entering, Goro's Dragon Spirits included, is a card later) for Arcane Signet. ★★ Captain Lannery Storm (owned; haste + a Treasure every attack) for Cursed Mirror; a close call, since Mirror's hasty copy also triggers Goro. ★★ Professional Face-Breaker (owned; Treasure on the same event as Goro's trigger), Prosperous Thief (ninjutsu {1}{U}), Fable of the Mirror-Breaker. ★ Dragonstorm Globe (owned). ◇ Relic of Legends. Both swaps measured: interaction 20, card advantage 6→7, avg MV 3.46→3.48. Talisman of Indulgence is already marked for D-7.

### 2026-12-11 — package with the fixing adds (proposed, nothing applied)
Owner wants Dragon's Hoard, Professional Face-Breaker and Prosperous Thief. Full 13-pair package: −Fatal Push +Devilish Valet; −Infernal Grasp +Magda; −Talisman of Indulgence +D-7 Battle Cruiser; −Tannuk +Thousand-Faced Shadow; −Chandra Flameshaper +Rootha; −Lightning Stormkin +Spider-Punk; −Dragonwing Glider +Thundering Raiju; −Bonecrusher Giant +Combat Celebrant; −Ashiok +Iroh; −Iron Man +Highway Reaver; −Arcane Signet +Dragon's Hoard; −Cursed Mirror +Professional Face-Breaker; −Hazoret +Prosperous Thief. Measured: legal, floor A, interaction 20→16, card advantage 6→8, protection 3→2, board power 107→118, early drops 18→16, avg MV 3.46→3.38. Alternative: The Theorist instead of Hazoret for Prosperous Thief (keeps protection 3, card advantage 7).

### 2026-12-11 — round 3 applied to deck 116
Applied (owner): −Fatal Push +Devilish Valet; −Infernal Grasp +Magda; −Talisman of Indulgence +D-7 Battle Cruiser; −Tannuk +Thousand-Faced Shadow; −Chandra Flameshaper +Rootha; −Lightning Stormkin +Spider-Punk; −Dragonwing Glider +Thundering Raiju; −Bonecrusher Giant +Combat Celebrant; −Iron Man +Highway Reaver; −Arcane Signet +Dragon's Hoard; −Cursed Mirror +Professional Face-Breaker. Five lines moved to their sections (Valet → Evasive threats; Magda, D-7, Rootha, Celebrant → Enablers). Measured: floor A, interaction 20→16 (quality guard flagged it as an intentional trade), card advantage 6→8, preflight READY, rationale updated (the weakness is now interaction). Wishlisted: Valet, D-7, Combat Celebrant, Highway Reaver, Raiju, Dragon's Hoard. Iroh benched (owner).
Pending: Prosperous Thief. Cut options: Ashiok (first choice, costs nothing measured), The Theorist (card advantage 8→7), Rogue Class (early drops 17→16), Hazoret (protection 3→2).
Then −Sprite Dragon +Prosperous Thief (owner's pick over the suggested Ashiok). Land check: 37 lands, sources U 20 / B 19 / R 27, fourth land by turn 4 54.5%, tapped lands cost 2.0 points a card (roster median 2.7); the tool gives no land-count advice. Moving a Mountain to a Swamp or an Island raised the summed cast-on-curve shortfall (459 → 474 / 478), because red has the most demand. Xander's Lounge → Reflecting Pool (owned) measured +0.4 points as built, inside the ±0.8 noise; the Verges lose a source. No land change.
Dragonkin Berserker (owner asked; from a pack): ★★. Once it has attacked, boast makes a 5/5 flying Dragon once a turn, and each Dragon you control takes {1} off the cost (it costs {R} with Goro's Dragon Spirits out). Each new Dragon feeds Scourge and Dragon's Hoard. The token arrives after attacks, so it attacks the next turn or in Combat Celebrant's extra combat. Suggested cut: Rogue Class (costs nothing measured). Alternatives: Hazoret (protection 3→2), Malcolm or The Theorist (card advantage 8→7).
Applied (owner): −Malcolm, the Eyes +Dragonkin Berserker (card advantage 8→7, Malcolm's investigate; the quality guard flagged it as an intentional trade; tier prose updated). Malcolm, Alluring Scoundrel graded ★: a flash flier with no haste, so it triggers Goro only if cast on your turn with the {1}{R}. Its loot is selection, not card advantage. Its real use is as a cheap unblocked attacker to return for ninjutsu.
