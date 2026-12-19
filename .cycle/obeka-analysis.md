<!-- status: OPEN deck=new since=2026-12-19 -->
# Obeka (Grixis Historic Brawl) pile — analysis (TEMPORARY working doc)

**Status: IN PROGRESS.** Delete once the deck is drafted and the findings are folded into its
`#: notes:` block. A scratchpad, not a source of truth — decks/ are.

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

**F7. The artifact half is graded against Obeka, not against an artifact deck.** It earns a slot
only where it feeds F2/F3 (equipment, Unctus/Iron Man lords once Obeka is an artifact), F6
(Treasure/Clue makers), or is mana/removal/draw at a good rate. A coherent artifact cluster
rejected for the same reason is a VARIANT signal (§3), decided at the end.

**F8. The floor at 100 cards needs interaction 12 and interaction + card advantage 19 for A.**
The pile's interaction is thin (a few edicts, Galvanic Blast, Indomitable Creativity, Bolas,
curses). The consolidated plan will draw Grixis removal from `suggest --interaction`.

**F9. Manabase:** Grixis, ~36 lands. Basic-type checks need Islands/Swamps/Mountains.

**What the tools cannot see here:** no model counts upkeep triggers or multiplies by a commander's
damage; `cuts`/`screen` read themes, so an upkeep payoff looks like generic value. Grade from text.

## 2. Standing error list
- Opponent-upkeep cards do not scale (F1). Check whose upkeep a granted trigger reads.

## 3. Cross-batch observations

## 4. Running verdicts
Legend: ★★★ take · ★★ strong · ★ real · ◇ situational · △ marginal · ✗ out

## 5. Consolidated plan (live)
