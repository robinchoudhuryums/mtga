<!-- status: DRAFTED deck=122 since=2026-12-19 -->
# Obeka (Grixis Historic Brawl) pile — analysis (TEMPORARY working doc)

**Status: DRAFTED as deck 122 (the §5 list). Fold into its `#: notes:` and delete once the owner's picks land.** Delete once the deck is drafted and the findings are folded into its
`#: notes:` block. A scratchpad, not a source of truth — decks/ are.

**Board:** https://claude.ai/artifact/25rc1jXrc6uZQutoBHTyeU (the recommended 63 spells are dashed add suggestions).

**Source:** the owner's 2026-12-19 paste — commander Obeka, Splitter of Seconds (OTJ) and 170
other cards (`/tmp/.../obeka/pile.txt`; names in the Builder project `builds/obeka`, seed deck O).
Every card resolves, is Historic Brawl legal and is castable in U/B/R. Decks share the collection,
so cards already in other decks are still candidates — nothing was deduplicated. A 100-card deck
is the commander + 99: with ~36 lands that is ~63 spells from 170.

Pile shape (measured): **57 cards carry a "your / each upkeep" trigger**; 7 more trigger on an
OPPONENT's upkeep. Roughly the second half of the paste (~70 cards, Wan Shi Tong onward) is a
Grixis ARTIFACT engine with no upkeep text at all.

**Obeka:** `{1}{U}{B}{R}` 2/5 Menace. "Whenever Obeka deals combat damage to a player, you get that
many additional upkeep steps after this phase."

## 1. The decision framework

**F1. An upkeep trigger is worth (1 + Obeka's combat damage) per turn — but only YOUR upkeep.**
"At the beginning of your upkeep" and "at the beginning of each upkeep" fire in every extra step.
"At the beginning of enchanted player's / each opponent's upkeep" fires on THEIR turn and does not
scale (Torment of Scarabs, Cruel Reality, Stab Wound, Infectious Curse, Prickle Faeries,
Sheoldred's edict half). An Aura that GRANTS "at the beginning of your upkeep" to an opponent's
creature means that creature's controller's upkeep (Withercrown, Morgul-Knife Wound, Inevitable
End) — no scaling. Strangling Grasp's "your upkeep" is the Aura controller's, so it DOES scale.

**F2. Obeka's power IS the multiplier.** Base 2 → two extra upkeeps per hit. Each +1 power is +1
upkeep. **Wizard's Staff makes the trigger fire twice** (equip {3}; Obeka is a Warlock, not a
Wizard), doubling the extra steps. Robe of the Archmagi equips a Warlock for {1}.

**F3. Obeka has to CONNECT.** Menace is the only evasion she has; in 1v1 Brawl two chump
blockers stop her. Unblockable (Thassa's {1}{U}), flying + haste (Dalakos for an equipped
creature), and removing or tapping blockers are engine pieces, not filler. She is a 5-toughness
body with no protection; a dead Obeka is a {2}-taxed recast.

**F4. The extra steps come AFTER combat and BEFORE main phase 2.** Nothing untaps (a {T}
ability does not reset), and there is no draw step — only the triggers. "You may play it this
turn" impulse cards (Visions of Phyrexia, Charred Foyer, Theater of Horrors, Xanathar, Nassari,
Laughing Jasper Flint, Grenzo's heist) are fully live: main 2 follows. "First upkeep each turn"
(Paradox Haze) and "first upkeep" reveals do not scale with Obeka — Haze is a flat +1 step every
turn, Obeka or not.

**F5. Grade each card at 1× AND at 3×.** Obeka will not connect every turn. A card good at 1×
and great at 3× is a take; one that is bad at 1× and good only at 3× is ◇ (it needs Obeka alive
and unblocked, which is the deck's least reliable step).

**F6. Four win engines live in the pile:**
(a) **Mechanized Production** on a Treasure or Clue — eight same-name artifacts wins, and the
treasure/clue makers (Quark, Smaug the Magnificent, Generous Plunderer, Tamiyo's Journal) already
make the same name; (b) **Revel in Riches** + Quark (who also stops Treasures being sacrificed);
(c) a **drain stack** (Honden of Infinite Rage, Quakebringer, Consuming Sepulcher, The Scarab God,
Twilight Prophet, Strangling Grasp); (d) **The Magic Mirror** card overflow (watch decking: 1+2+3
draws in one turn).

**F7. REVISED 2026-12-20 — the owner wants an ARTIFACT HYBRID.** The first pass graded the
artifact half against an upkeep-only plan and filed 50 cards as a separate "Artifact build"
variant; that was the wrong frame. The upkeep engine already makes an artifact every upkeep
(Quark, Smaug, Bonehoard Treasures; Tamiyo's Journal Clues; Mechanized Production copies), and
the list holds ~16 nonland artifacts (mostly Obeka's equipment). So artifact cards are now graded
on three hooks: (a) artifact-ENTERS payoffs scale with Obeka's upkeeps (Fateful Discovery,
Golbez, Donatello); (b) artifact-COUNT payoffs, tapping the Treasures Quark will not let you
sacrifice (Urza, Shimmer Dragon, Tezzeret, Krang, Metalwork Colossus); (c) OBEKA AS AN ARTIFACT
(Mycosynth, Unctus) switches on artifact lords and Padeem's hexproof. Cards that SACRIFICE
artifacts fight Quark and stay out. 19 of the 53 re-graded cards moved into Obeka's pile.

**F8. The floor at 100 cards needs interaction 12 and interaction + card advantage 19 for A.**
The pile's interaction is thin (a few edicts, Galvanic Blast, Indomitable Creativity, Bolas,
curses). The consolidated plan will draw Grixis removal from `suggest --interaction`.

**F9. Manabase:** Grixis, ~36 lands. Basic-type checks need Islands/Swamps/Mountains.

**What the tools cannot see here:** no model counts upkeep triggers or multiplies by a commander's
damage; `cuts`/`screen` read themes, so an upkeep payoff looks like generic value. Grade from text.

## 2. Standing error list
- Opponent-upkeep cards do not scale (F1). Check whose upkeep a granted trigger reads.
- Wizard's Staff doubles triggered abilities OF THE EQUIPPED CREATURE: Obeka's own trigger, and
  the abilities Thief's Knife / Ninja's Blades GRANT her. Robe of the Archmagi's draw is the
  Equipment's own trigger, so Staff does not double it.
- Quark forbids sacrificing ANY Treasure you control, so Smaug's and Revel's Treasures stop being
  mana too. The deck's ramp is rocks; the Treasures are a win-condition count.

## 3. Cross-batch observations
- **The pile is two decks.** Cards 1–60 are upkeep payoffs; most of 61–170 is a Grixis artifact
  engine (Urza, both Tezzerets, Emry, Krang, Encroaching Mycosynth, Arcum, Shuri, Lady Octopus,
  Daretti, Radiant Lotus, Metalwork Colossus…). 56 cards are filed "Artifact build" or "Off-plan".
  The artifact cluster is coherent and keeps failing for the same reason (no upkeep hook), so it
  is a VARIANT signal (skill rule 7) — a second Grixis artifact deck, not filler here.
- **Obeka's connect problem has a real answer set:** Thassa (unblockable), Dalakos (flying + haste
  for an equipped Obeka), Chandra and Invasion of Kamigawa (stun a blocker), cheap instant removal.
  Protection is thin: Spaceshift, Saw It Coming, Counterspell.
- **Four win lines (F6) all present**, and two share fuel: Quark's Treasures feed both Mechanized
  Production (8 of a name) and Revel in Riches (10). Tamiyo's Journal's Clues are the backup name.
- **Impulse-from-exile density is high** (Visions, Charred Foyer, Theater, Nassari, Xanathar,
  Jasper, Grenzo, Bolas +2), which makes Bilbo's {1} discount and Triumphant Getaway's drain real.
- **Scry/surveil density** (Azcanta, Thassa, Sphinx, Temporal Anchor, Chandra, surveil lands) makes
  Planetarium of Wan Shi Tong fire every turn.

## 4. Running verdicts
Legend: ★★★ take · ★★ strong · ★ real · ◇ situational · △ marginal · ✗ out

Per-card verdicts and reasons live on the Builder project (`builds/obeka`, deck key O) — one
home each, per the skill. Tally over the 170 pile cards: ★★★ 13 · ★★ 22 · ★ 35 · ◇ 75 · △ 25.
In-plan (pile O): 73. Filed "Doesn't fit" (pile N): 97, of which 41 are tagged "Artifact build".
Twelve outside cards (four rocks, eight answers) were added to the board for the recommended 100.

## 5. Consolidated plan (live)

**Recommended 100** (scratch copy measured: `deck.py legal` clean for Historic Brawl):
Obeka + 63 spells + 36 lands.
- Floor **A**: interaction 19, card advantage 13 (A at 100 cards needs 12 and a sum of 19).
  Card advantage under-reads: the impulse-from-exile engines count once per card, not per upkeep.
- Interaction profile: 9 instant-speed, 14 can answer a noncreature permanent; one sweeper.
  Protection 2 (thin), hand attack 4. Average mana value 3.42.
- Mana: 95.3% keepable within Brawl's two sevens; U 24 / B 21 / R 22 sources plus 7 rocks.
  Colour-hungry rows: Temporal Anchor (UUU) 52% on turn 5, Counterspell 62% on turn 2.

Spells by role:
- **Engine core (17):** Paradox Haze, Thassa, Wizard's Staff, Dalakos, Robe of the Archmagi,
  Mechanized Production, Quark, Smaug the Magnificent, Visions of Phyrexia, Charred Foyer, Theater
  of Horrors, Quakebringer, Honden of Infinite Rage, Virtue of Persistence, Dragonmaster Outcast,
  As Foretold, Bilbo.
- **Upkeep card flow (16):** Search for Azcanta, Tamiyo's Journal, Uvilda // Nassari, Kumena's
  Awakening, Extravagant Replication, The Temporal Anchor, Twilight Prophet, Seymour Flux,
  Xanathar, Laughing Jasper Flint, Grenzo, Planetarium of Wan Shi Tong, Arms Scavenger, Kefka,
  Sphinx of Foresight, Marchesa.
- **Wins and recursion (3):** Revel in Riches, Sheoldred, Whispering One, Triumphant Getaway.
- **Pile interaction (11):** Nicol Bolas, God-Pharaoh, Chandra, Chill of Compliance, Tithing
  Blade, Honden of Night's Reach, Torment of Scarabs, Inevitable End, Vengeful Strangler,
  Galvanic Blast, Spaceshift, Wan Shi Tong, All-Knowing, Invasion of Kamigawa.
- **Outside interaction (8):** Infernal Grasp, Go for the Throat, Terminate, Feed the Swarm,
  Lightning Bolt, Kolaghan's Command, Counterspell, Saw It Coming.
- **Ramp (6):** Midnight Clock, The Soul Stone, Arcane Signet, Talisman of Dominance / Creativity
  / Indulgence.
- **Obeka's power (2):** Gwyndala, Ninja's Blades.

Lands (36): Command Tower, Xander's Lounge, Oscorp Industries, Fabled Passage, Prismatic Vista,
Steam Vents, Watery Grave, Blood Crypt, Sulfurous Springs, Shivan Reef, Underground River,
Spirebluff Canal, Darkslick Shores, Blackcleave Cliffs, Sulfur Falls, Drowned Catacomb,
Dragonskull Summit, Riverglide Pathway, Clearwater Pathway, Blightstep Pathway, Gloomlake Verge,
Riverpyre Verge, Fiery Islet, Undercity Sewers, Thundering Falls, Raucous Theater (the three
surveil lands feed Planetarium), Seat of the Synod, 3 Island, 3 Swamp, 3 Mountain.

**In-plan but left out (21), strongest first:** Estrid's Invocation, Golbez, Saruman, Generous
Plunderer, Storm the Vault, The Scarab God, Forgefire Automaton, Unctus, Thief's Knife, The Key to
the Vault, Origin of Iron Man, Inventive Iteration, Grave Researcher, Cemetery Tampering, The
Everflowing Well, Ingenious Prodigy, The Legend of Kuruk, Wan Shi Tong, Librarian, The Magic
Mirror (◇), Sphere of Annihilation (◇), Pia (◇). Each is a real card; they lost the last slots
to removal (F8) and the higher-rate upkeep payoffs.

**Protect list — the ranking cannot see their value:** Paradox Haze, Wizard's Staff, Thassa,
Dalakos, Robe of the Archmagi (they multiply or enable Obeka's extra upkeeps, which no tool reads),
Mechanized Production and Revel in Riches (win conditions), Quark (fuel for both), Bilbo (pays for
the exile engine). `cuts` will read most of these as low-fit.

**2026-12-20 hybrid pass (applied to deck 122).** 20 swaps from the board (multipliers,
protection, artifact layer); the deck now runs 20 artifacts. Re-graded all 202 board cards
against the applied list (38 verdicts changed). Held on the board: Does Machines, Fateful
Discovery, Metalwork Colossus and Krang, with suggested cuts Ninja's Blades, The Temporal
Anchor, Extravagant Replication and Wan Shi Tong, All-Knowing (measured: floor A, interaction
15, card advantage 16). Manabase option not yet taken: Vault of Whispers / Great Furnace for a
Swamp / Mountain add two artifacts at no colour cost.
