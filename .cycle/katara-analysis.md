<!-- status: DRAFTED deck=120 since=2026-12-15 -->
# Katara (mono-blue Historic Brawl) pile — analysis (TEMPORARY working doc)

**Status: ALL BATCHES GRADED — recommended 100 in §5, awaiting the owner's picks.** Delete once the deck is drafted and the findings are folded into its
`#: notes:` block. A scratchpad, not a source of truth — decks/ are.

**Source:** the owner's 2026-12-15 paste — commander Katara, Waterbending Master, 40 Islands and
148 other cards (`/tmp/.../katara/pile.txt`; names in the Builder project `builds/katara`, seed
deck S). Every card resolves and is Historic Brawl legal. Decks share the collection, so cards
already in other decks are still candidates here — nothing was deduplicated. A 100-card deck is
the commander + 99: with ~36 lands that is ~63 spells chosen from 148.

Pile shape (measured): 21 instants + 41 flash permanents = **62 cards castable on an opponent's
turn**; 92 creatures; 40 Wizards.

## 1. The decision framework

**F1. Katara counts SPELLS CAST DURING AN OPPONENT'S TURN.** Each one is a permanent experience
counter — it stays with you if Katara dies, so a recast loses nothing. An instant or a flash
permanent is worth +1 experience every time it is cast; a sorcery-speed card is worth none
unless something grants it flash (Leyline of Anticipation, Teferi, Mage of Zhalfir, The Blue
Spirit). Grade every card first on "can I cast it on their turn".

**F2. The payoff is an ATTACK trigger: draw one card per experience counter, then discard one.**
It needs Katara (a 1/3) to attack every turn. The trigger resolves when attackers are declared,
before blocks, so the cards arrive even if she dies in combat — but a dead Katara is a {2}-taxed
recast. Cards that make her attacks safe (flying, unblockable, tapping or stunning blockers,
protection) are engine pieces, not filler.

**F3. Instant-speed interaction is worth double here** — the answer AND an experience counter.
Counterspells are the deck's natural removal. Single-target bounce is TEMPO (G-25), not
interaction, in the floor's count. The 100-card A floor needs interaction 12 and interaction +
card advantage 19.

**F4. Spells per opponent turn is the real rate, so CHEAP instant-speed cards beat expensive
ones.** Holding up {1}–{3} lets you cast two spells on one opponent turn. A 5–6-mana sorcery-speed
bomb taps you out on your own turn and gives no experience that cycle; it has to be worth that.

**F5. The draw-N-discard-1 engine makes card-draw payoffs live** — "whenever you draw", "third
card each turn", "three or more cards this turn" — and makes a discarded instant valuable only if
something casts it from the graveyard (Lier, flashback granters). No-maximum-hand-size matters
only once the hand overflows.

**F6. The pile carries a WIZARD sub-theme (40 Wizards) and a SPELLSLINGER sub-theme** (Talrand,
Archmage of Runes, Docent of Perfection). They are compatible with F1 only where the card is
itself instant-speed or rewards instants. Naban in the 99 doubles Wizard enter triggers — count
the Wizards with enter triggers before rating him.

**F7. Manabase:** mono-blue, ~36 lands at 100 cards (Brawl norm 36–40; a cheap curve sits at the
low end). The pile has only Islands; utility lands are a craft question for later.

**What the tools cannot see here:** the floor counts no "cast on opponent's turn" axis, no
experience, and no attack safety; `cuts`/`screen` read themes, so flash-as-value is invisible to
them. Grade from text.

## 2. Standing error list
- Rebound casts (Ojer Pakpatiq) happen in OUR upkeep — they double the spell, not the experience.
- Bounce, tap-down and freeze are TEMPO (G-25), not floor interaction, however good they are here.

## 3. Cross-batch observations
- **Batch 1:** the engine core is not the commander alone — Wizard's Staff (both Katara triggers twice) and Flux Channeler (proliferates experience) multiply it. Katara is NOT a Wizard, so Staff's equip is {3}.
- **Batch 2:** four FLASH GRANTERS (Teferi, Mage of Zhalfir; High Fae Trickster; Leyline of Anticipation; Valley Floodcaller) turn sorcery-speed cards into experience, so a card failing F1 is not dead — it is gated on a granter. Fae Flight is the attack-safety piece F2 asked for. Two MDFC lands (Umara Skyfalls, Hydroelectric Laboratory) fill land slots.
- **Batch 3:** Katara's protection package is real: Mithril Coat (indestructible), Fae Flight (flying + hexproof), Lost in the Maze (hexproof while tapped), Wesley (unblockable). The top end is flash too (Hullbreaker, Unagi, Thryx) — the 5+ slots can be instant-speed.
- **Batch 4:** the counterspell suite is deep (Glen Elendra's Answer, Katara's Reversal, Countersculpt, Mana Sculpt, Ertai's Scorn) — counters are the floor's interaction here. Graveyard recursion (Lier, Gearhulk) turns Katara's discard into value.
- **Batch 5:** the pile holds 11 Lessons (mostly sorceries); the 3-Lessons-in-graveyard payoffs (Gran-Gran, Serpent of the Pass, Accumulate Wisdom's upgrade) are a side theme the deck would not reach reliably — not built.

## 4. Running verdicts
Legend: ★★★ take · ★★ strong · ★ real · ◇ situational · △ marginal · ✗ out

### Batch 1 (cards 1–30)

| Card | Verdict | Group |
|---|---|---|
| Wizard Class | ★ | Card flow |
| Academy Loremaster | ★ | Card flow |
| Eaten by Piranhas | ★★★ | Interaction |
| Dress Down | ◇ | Interaction |
| Astrologian's Planisphere | △ | Off-plan |
| Baral, Chief of Compliance | ★★ | Engine |
| Kitsa, Otterball Elite | ★ | Card flow |
| Thassa's Oracle | △ | Off-plan |
| Triskaidekaphile | ★★ | Threats |
| Wizard's Staff | ★★★ | Engine |
| Flux Channeler | ★★★ | Engine |
| Glen Elendra Guardian | ★★ | Interaction |
| Mana Sculpt | ★★ | Interaction |
| Lyra, Tolarian Archangel | ★★ | Card flow |
| Pensive Professor | △ | Card flow |
| Robe of the Archmagi | △ | Off-plan |
| Variable Chaser // Arc of Fortune | △ | Off-plan |
| Eluge, the Shoreless Sea | ★★ | Threats |
| Naban, Dean of Iteration | ◇ | Wizards |
| Clinquant Skymage | △ | Card flow |
| Master of Waves | ★★ | Threats |
| Mu Yanling, Wind Rider | ◇ | Threats |
| Naru Meha, Master Wizard | ★★ | Interaction |
| Storm Sculptor | △ | Off-plan |
| Tanufel Rimespeaker | △ | Card flow |
| Talrand, Sky Summoner | ★★ | Threats |
| Venser, Shaper Savant | ★★★ | Interaction |
| Archmage of Runes | ★★ | Engine |
| Docent of Perfection // Final Iteration | ◇ | Wizards |
| Emeritus of Ideation | ★★ | Card flow |

### Batch 2 (cards 31–60)

| Card | Verdict | Group |
|---|---|---|
| Umara Wizard // Umara Skyfalls | ★ | Lands |
| Pol Jamaar, Illusionist | △ | Off-plan |
| Ruric Thar, Biomagus | ◇ | Threats |
| Cyclone Summoner | ◇ | Interaction |
| Surtland Elementalist | △ | Off-plan |
| Chakra Meditation | ★ | Card flow |
| Ojer Pakpatiq, Deepest Epoch | ★★ | Engine |
| Teferi, Mage of Zhalfir | ★★★ | Engine |
| Fae Flight | ★★★ | Engine |
| Faerie Mastermind | ★ | Card flow |
| Faerie Vandal | ◇ | Threats |
| Galathul Galecaller // Corvid Squall | △ | Off-plan |
| Harbinger of the Tides | ★★ | Interaction |
| Malcolm, Alluring Scoundrel | ★ | Card flow |
| Merfolk Trickster | ★★ | Interaction |
| Noggle the Mind | ★★★ | Interaction |
| The Wondrous Wasp | ★★ | Interaction |
| Brazen Borrower // Petty Theft | ★★★ | Interaction |
| Dragon Turtle | ◇ | Interaction |
| Futurist Spellthief | ★ | Card flow |
| Hydroelectric Specimen // Hydroelectric Laboratory | ★★ | Lands |
| Ty Lee, Chi Blocker | ★★ | Interaction |
| Valley Floodcaller | ★★★ | Engine |
| Enduring Curiosity | ★★ | Card flow |
| High Fae Trickster | ★★★ | Engine |
| Leyline of Anticipation | ★★★ | Engine |
| Nightclub Bouncer | ★ | Interaction |
| Stoic Sphinx | ★★ | Threats |
| Saiba Syphoner | ★ | Card flow |
| Sphinx of Forgotten Lore | ★★ | Threats |

### Batch 3 (cards 61–90)

| Card | Verdict | Group |
|---|---|---|
| Talion's Throneguard | ★★ | Interaction |
| The Blue Spirit | ★★ | Engine |
| Wesley Crusher, Starfleet Cadet | ★★ | Interaction |
| Sentinel of the Pearl Trident | ◇ | Interaction |
| Thryx, the Sudden Storm | ★★ | Threats |
| The Unagi of Kyoshi Island | ★★ | Threats |
| Cunning Azurescale | ★ | Card flow |
| Horned Loch-Whale // Lagoon Breach | ★★ | Interaction |
| Silver Surfer, Cosmic Voyager | ◇ | Threats |
| The Lord of the Eagles | ◇ | Threats |
| Jin-Gitaxias, Core Augur | △ | Off-plan |
| Serpent of the Pass | ◇ | Off-plan |
| Hullbreaker Horror | ★★ | Threats |
| Eddymurk Crab | ★★ | Interaction |
| Wan Shi Tong, Librarian | ★★ | Card flow |
| Lost in the Maze | ★★ | Engine |
| Sting, Bilbo's Sword | ◇ | Off-plan |
| Mithril Coat | ★★★ | Engine |
| The Black Arrow | △ | Off-plan |
| Timeline Inquiry | ★★ | Card flow |
| Precognition Field | ◇ | Card flow |
| Teferi, Master of Time | ★★ | Card flow |
| Bilbo, Thief in the Night | ◇ | Card flow |
| Samut, Tyrant of Naktamun | ◇ | Interaction |
| Curious Homunculus // Voracious Reader | ★ | Engine |
| Glamdring, Foe-hammer // Gleam of Death | ◇ | Off-plan |
| Ertai's Scorn | ★★ | Interaction |
| Case of the Ransacked Lab | ◇ | Card flow |
| Haughty Djinn | ★★ | Threats |
| Scotty, Miracle Worker | ◇ | Card flow |

### Batch 4 (cards 91–120)

| Card | Verdict | Group |
|---|---|---|
| Glen Elendra's Answer | ★★ | Interaction |
| Tempest Trapper | ★★ | Engine |
| Mocking Sprite | ◇ | Engine |
| Katara's Reversal | ★★ | Interaction |
| Mindbreak Trap | ◇ | Interaction |
| Mindsplice Apparatus | ◇ | Engine |
| Complete the Circuit | ◇ | Engine |
| Pteramander | ◇ | Threats |
| Archmage's Newt | ◇ | Card flow |
| Countersculpt | ★★ | Interaction |
| Geistchanneler | △ | Off-plan |
| Waterbender's Restoration | ◇ | Engine |
| Ephara's Dispersal | ◇ | Interaction |
| Geistlight Snare | ★ | Interaction |
| Omnispell Adept | ★★ | Engine |
| Lier, Disciple of the Drowned | ★★ | Engine |
| Stormwing Entity | ◇ | Threats |
| Victor Timely, Wily Tycoon | ◇ | Card flow |
| Discover the Formula | ★ | Card flow |
| Thranduil's Decree | ◇ | Interaction |
| Torrential Gearhulk | ★★ | Threats |
| Into the Story | ◇ | Card flow |
| Scholar of the Lost Trove | △ | Off-plan |
| The Magic Mirror | ◇ | Card flow |
| Glamdring | ◇ | Off-plan |
| The Dawning Archaic | ◇ | Off-plan |
| God-Eternal Kefnet | ◇ | Threats |
| Krang, the All-Powerful | ◇ | Card flow |
| Reed Richards, Smartest Man | ★★ | Card flow |
| H.M.S. Bounty, Unlikely Timeship | ◇ | Off-plan |

### Batch 5 (cards 121–148)

| Card | Verdict | Group |
|---|---|---|
| Ultimecia, Temporal Threat | ◇ | Threats |
| Boomerang Basics | △ | Interaction |
| Curious Inquiry | △ | Off-plan |
| Daring Sleuth // Bearer of Overwhelming Truths | △ | Off-plan |
| Deduce | ★ | Card flow |
| Forensic Gadgeteer | △ | Off-plan |
| Excogitator Sphinx | ◇ | Card flow |
| Confirm Suspicions | ★★ | Interaction |
| Magnifying Glass | △ | Off-plan |
| Tamiyo's Journal | △ | Off-plan |
| Out Cold | ★★ | Interaction |
| Choice of Fortunes | ◇ | Card flow |
| Vnwxt, Verbose Host | ◇ | Card flow |
| Ms. Marvel, Kamala Khan | ◇ | Card flow |
| Jin-Gitaxias | ★ | Card flow |
| Sea Gate Restoration // Sea Gate, Reborn | ★★ | Lands |
| The Ten Rings | △ | Off-plan |
| Proft's Eidetic Memory | ◇ | Card flow |
| Gran-Gran | ◇ | Card flow |
| Accumulate Wisdom | ★ | Card flow |
| Octopus Form | ★★ | Engine |
| It'll Quench Ya! | ★★ | Interaction |
| Water Whip | ◇ | Interaction |
| Teachings of the Archaics | △ | Card flow |
| Secret of Bloodbending | ◇ | Threats |
| Waterbending Lesson | ◇ | Card flow |
| Echocasting Symposium | ◇ | Off-plan |
| Whirlwind Technique | ◇ | Interaction |

## 5. Consolidated plan (live)

**Recommended 100 (measured on a scratch copy, `deck.py legal` clean for Historic Brawl):**
Katara + 65 spells + 34 Islands. Three of the spells are modal lands (Umara Wizard // Umara
Skyfalls, Hydroelectric Specimen // Laboratory, Sea Gate Restoration // Sea Gate, Reborn), so the
deck has 37 land drops.
- Floor **A**: interaction 16, card advantage 17 (the A bar at 100 cards is 12 and a sum of 19).
- Protection 11, tempo 6, average mana value 3.59.
- 15 of the 16 interaction pieces are instant-speed.
- Answer reach: creatures 5, counters 11, one sweeper (Hullbreaker Horror's bounce engine).
  Nothing removes an artifact, enchantment or planeswalker except by counterspell (counters
  stop them on the stack) or bounce.
- Mana: 94.6–95% keepable within Brawl's two free sevens. 34 Islands + 3 modal lands land the
  4th land by turn 4 about 50% of the time.

Adds by role (all ★★★ / ★★ unless noted):
- **Engine:** Wizard's Staff, Flux Channeler, Teferi, Mage of Zhalfir, High Fae Trickster, Leyline of Anticipation, Valley Floodcaller, Fae Flight, Mithril Coat, Octopus Form, Lost in the Maze, The Blue Spirit, Ojer Pakpatiq, Baral, Tempest Trapper, Omnispell Adept, Lier, Archmage of Runes.
- **Interaction:** Eaten by Piranhas, Noggle the Mind, Venser, Brazen Borrower, Mana Sculpt, Countersculpt, Ertai's Scorn, It'll Quench Ya!, Glen Elendra Guardian, Glen Elendra's Answer, Katara's Reversal, Confirm Suspicions, Naru Meha, Talion's Throneguard, Wesley Crusher, Harbinger of the Tides, Merfolk Trickster, The Wondrous Wasp, Ty Lee, Horned Loch-Whale, Eddymurk Crab, Out Cold.
- **Card flow:** Reed Richards, Lyra, Enduring Curiosity, Emeritus of Ideation, Wan Shi Tong (Librarian), Timeline Inquiry, Teferi, Master of Time, Wizard Class (★), Jin-Gitaxias (★), Deduce (★), Accumulate Wisdom (★), Malcolm (★).
- **Threats:** Triskaidekaphile (alt win), Eluge, Master of Waves, Talrand, Thryx, The Unagi, Stoic Sphinx, Sphinx of Forgotten Lore, Torrential Gearhulk, Hullbreaker Horror, Haughty Djinn.

**Left out of the S pile (15), weakest first:** Dress Down (◇), Dragon Turtle (◇), Naban (◇ — Katara is
not a Wizard, and only 6 of the 20 Wizards among the picks have enter triggers it doubles (Venser,
Naru Meha, Harbinger, Talion's Throneguard, Merfolk Trickster, Master of Waves)), Faerie Vandal (◇), Academy Loremaster, Kitsa, Faerie Mastermind, Saiba
Syphoner, Cunning Azurescale, Nightclub Bouncer, Futurist Spellthief, Discover the Formula,
Curious Homunculus, Geistlight Snare, Chakra Meditation (its draw is a loot without three Lessons).
Each is a fine card; they lost the last slots to cheaper instant-speed pieces (F4).

**Protect list — the ranking cannot see their value:** Wizard's Staff and Flux Channeler (they
multiply experience, which no tool reads), Fae Flight, Mithril Coat, Octopus Form and Lost in the
Maze (Katara's attack safety, F2), and the four flash granters (they turn sorcery-speed cards into
experience). `cuts` will rank all of these low.

**Spell-forward version (owner's intent, 2026-12-15): instants and sorceries matter, with cost
discounts and graveyard replays.** The recommended 100 above conflicts with that intent: it holds
about ten instant/sorcery payoffs (Baral, Archmage of Runes, Eluge, Talrand, Haughty Djinn, Eddymurk
Crab, Tempest Trapper, Omnispell Adept, Lier, Ojer Pakpatiq, Naru Meha) on only 13 instants and
sorceries, because most of its interaction is flash creatures. Katara is indifferent between the
two (any spell cast on their turn gives experience), so the payoffs decide it. Measured on a scratch
copy, 10 swaps (all ten adds are owned or in the pile):
- Cut: Stoic Sphinx, The Unagi of Kyoshi Island, Master of Waves, Malcolm, Thryx, The Blue Spirit,
  Wesley Crusher, Ty Lee, The Wondrous Wasp, Horned Loch-Whale.
- Add: Counterspell, Three Steps Ahead, Syncopate, Mindbreak Trap, Think Twice, Divergent Equation,
  Case of the Ransacked Lab, Mindsplice Apparatus, Saiba Syphoner, Kitsa.
- Result: legal; floor still A; interaction 16 (15 at instant speed), card advantage 17;
  instants+sorceries 13 → 19 (`targets` now reads every spell payoff as met); avg MV 3.59 → 3.36.
  Costs: protection 11 → 7, board power 117 → 88, keepable 93.9% within two sevens.
- **Revision 2 (owner re-raised Malcolm, The Blue Spirit and Horned Loch-Whale, and asked for draw
  payoffs).** All three come back. Lagoon Breach is a cheap instant answer plus a second opponent-turn
  cast from exile, and The Blue Spirit flashes in the 15 creatures without flash, most of them the
  payoffs; cutting both was an error. Malcolm (flash) replaces Kitsa (no flash). Draw payoffs were
  under-weighted: Katara draws on every attack, so "second draw each turn" and "whenever you draw"
  cards fire every turn. Six swaps on top of the version above:
  Syncopate → Horned Loch-Whale; Kitsa → Malcolm; Teferi, Master of Time → The Blue Spirit;
  Emeritus of Ideation → Ominous Seas; Tempest Trapper → Homunculus Horde;
  Mindsplice Apparatus → Faerie Vandal. Measured: legal, floor A, interaction 15, card advantage 17,
  18 instants and sorceries, avg MV 3.38, protection 6, board power 98, 93.9% keepable within two
  sevens. Draw payoffs now: Lyra, Reed Richards, Wizard Class level 3, Triskaidekaphile,
  Jin-Gitaxias, Ominous Seas, Homunculus Horde, Faerie Vandal. Bench: Teferi, Temporal Pilgrim and
  Mischievous Mystic (owned), Kitsa.
- Chakra Meditation and Curious Homunculus stay out even here: Chakra loots without three Lessons
  (the list runs one), and the Homunculus needs three instants/sorceries in the yard to flip.

**Craft cost (information only, ownership data is a lower bound):** 30 of the 66 nonbasic cards
are not in the library (7 mythic, 17 rare, 5 uncommon, 1 common), Katara included.

## 6. Tune proposals for deck 120 (2026-12-15, proposed — not applied)

Measured on a scratch copy (`deck.py tier/stats/targets` on the package below). All eight
swaps use owned cards. Result: legal, floor A, interaction 15 (16 real: Sudden Setback's
"puts it on their choice of the top or bottom" is not counted, nor is Mindbreak Trap),
card advantage 16, instants and sorceries 18 (unchanged), avg MV 3.39; answers now reach
artifacts and enchantments, with one permanent exile.
- Katara's Reversal → Sudden Setback (spell OR nonland permanent, instant).
- Ertai's Scorn → Cryptic Command (counter + bounce a permanent / tap their team / draw).
- Mana Sculpt → Zuko's Exile (colorless instant exile of an artifact, creature or
  enchantment; a third Lesson, so Accumulate Wisdom's gate is met).
- Omnispell Adept → Arcane Signet (ramp; the Adept is a 5-mana body that does nothing the
  turn it lands).
- Merfolk Trickster → Tishana's Tidebinder (counters an activated or triggered ability and
  the source loses its abilities: planeswalkers, artifacts).
- Wan Shi Tong, Librarian → Brineborn Cutthroat (grows on every spell cast on their turn —
  Katara's own trigger on a 2-drop; Flux Channeler proliferates it).
- Island → Otawara, Soaring City (channel bounces an artifact, creature, enchantment or
  planeswalker); Island → Agna Qel'a (untapped with a basic; {2}{U} loot is a draw on
  their turn for the second-draw payoffs).
Measured and REJECTED: a version that also cut Deduce, Out Cold and It'll Quench Ya! for
Bender's Waterskin and Shark Typhoon dropped instants+sorceries 18 → 14 and card advantage
17 → 14. Shark Typhoon's cycling is not a cast, so it gives no experience.
Craft and spice options are listed in the chat answer of the same date: Teferi's Ageless
Insight, Spectral Adversary, Snapcaster Mage, Memory Deluge, Sink into Stupor, Mystic
Sanctuary, Minamo, Psychic Corrosion, Alrund's Epiphany (owned), Laboratory Maniac (owned).

## 7. Krang question (2026-12-15)

Krang doubles only triggered abilities caused by drawing. In deck 120 that is four cards (Wizard
Class level 3, Faerie Vandal, Homunculus Horde, Ominous Seas) plus Krang's own counter. It does
NOT double Katara (cast trigger), Lyra (end-step check), Reed Richards or Teferi's Ageless Insight
(replacement effects), or the cast payoffs (Talrand, Archmage of Runes, Brineborn Cutthroat).
`deck.py screen` reports "35 feeders" because `doubler_restriction` does not parse "If a player
drawing a card causes a triggered ability…" — it counts every trigger in the deck. Tool gap, not
fixed here. Owner marks at this point: adds Sudden Setback, Cryptic Command, Zuko's Exile,
Tishana's Tidebinder, Brineborn Cutthroat (unpaired), Otawara, Agna Qel'a; cuts Katara's
Reversal, Ertai's Scorn, Mana Sculpt, Merfolk Trickster. Arcane Signet ↔ Omnispell Adept and the
Wan Shi Tong cut were dismissed.
Krang package scoped 2026-12-15 (suggested on the board, not applied). On top of the owner's
marks (Islands as the cuts for Otawara and Agna Qel'a): Out Cold → Brineborn Cutthroat; Haughty
Djinn → Krang; Eddymurk Crab → Psychosis Crawler; Jin-Gitaxias → Thopter Fabricator; Deduce →
Emrakul's Messenger. Measured: legal, floor A, interaction 14 (16 real), card advantage 14,
instants+sorceries 18 → 16, Accumulate Wisdom keeps three Lessons. Krang then doubles seven
cards. Rejected scopes: cutting It'll Quench Ya! (a Lesson — Accumulate Wisdom falls to two) and
adding Nadir Kraken for Timeline Inquiry (instants 15, card advantage 13).

## 8. Owner's board marks, round 2 (2026-12-15) — feedback, not applied

Marked: 31 adds, 12 cuts (Countersculpt, Deduce, Divergent Equation, Eddymurk Crab, Ertai's
Scorn, Harbinger of the Tides, Jin-Gitaxias, Katara's Reversal, Mana Sculpt, Merfolk Trickster,
Mindbreak Trap, Saiba Syphoner), 8 benched. As marked (two Islands for Agna Qel'a and Otawara)
the list is 117 cards: interaction 13, instants+sorceries 15, 54 creatures, and the share of
nonland cards castable on the opponent's turn falls from 42/66 (64%) to 39/83 (47%).
Proposed landing at 100: trim 17 of the new adds (Data, New Life; Kid Loki; Daughter of the
Deep; Chasm Skulker; Baxter; Blue Marvel; Excogitator Sphinx; Archmage's Newt; Bilbo, Thief in
the Night; Mocking Sprite; Mindsplice Apparatus; Teferi, Temporal Pilgrim; The Watcher in the
Water; Data, Exploring Humanity; Thryx; Ultimecia; Nadir Kraken). Measured: legal, floor A,
interaction 13 (one above the bar; Sudden Setback uncounted), card advantage 17,
instants+sorceries 15, Accumulate Wisdom keeps three Lessons. Replied on the board to the
Glamdring and Choice of Fortunes notes.

## 9. Recommended swap package for deck 120 (2026-12-15, proposed — not applied)

17 swaps, previewed with `deck.py swap 120 --package` (legal) and measured on a scratch copy:
floor A, interaction 15 (16 real — Sudden Setback uncounted), card advantage 17,
instants+sorceries 17 (Talrand and Lyra both "free"), avg MV 3.44, 92.0% keepable in two sevens,
land drops unchanged at 37 (30 Islands + Agna Qel'a + Otawara + five modal lands), opponent-turn
castable share 64% → 57% (the cost of the draw-payoff creatures; Teferi, Mage of Zhalfir and The
Blue Spirit recover it).
Answers: Katara's Reversal → Sudden Setback; Ertai's Scorn → Cryptic Command; Mana Sculpt →
Zuko's Exile; Merfolk Trickster → Tishana's Tidebinder; Island → Sink into Stupor (craft);
Island → Jwari Disruption. Krang package: Countersculpt → Krang; Eddymurk Crab → Psychosis
Crawler; Jin-Gitaxias → Thopter Fabricator; Deduce → Emrakul's Messenger; Mindbreak Trap →
Teferi's Ageless Insight. Engine/flash: Harbinger of the Tides → Brineborn Cutthroat; Haughty
Djinn → Thryx. Ramp/hand: Saiba Syphoner → Tempest Trapper; Divergent Equation → Choice of
Fortunes. Lands: Island → Otawara; Island → Agna Qel'a.
Owner-marked adds left out: Nadir Kraken, Ultimecia, Data (both), The Watcher in the Water,
Mindsplice Apparatus, Mocking Sprite, Teferi Temporal Pilgrim, Blue Marvel, Baxter, Kid Loki,
Daughter of the Deep, Chasm Skulker, Archmage's Newt, Bilbo, Excogitator Sphinx. Their add
marks must be cleared on the board when the package is applied, or `builder.py apply` reads
them as unpaired adds.

## 10. Applied 2026-12-16, and the next package (proposed)

Applied: the §9 package minus Haughty Djinn → Thryx (owner kept the Djinn). Board marks for the
applied cards moved to `done`; a `log` entry records the round.
Thryx alternate cuts, ranked: Out Cold (if package B below is not taken), Omnispell Adept,
Triskaidekaphile.
Package B — proliferate (experience counters are player counters, so each proliferate is one
more card per Katara attack) plus the owner's shortlist. Measured on deck 120 as applied:
Out Cold → Reject Imperfection; Omnispell Adept → Inexorable Tide; Enduring Curiosity →
Mindsplice Apparatus; Island → Karn's Bastion; Accumulate Wisdom → Kid Loki; Naru Meha → Data,
Exploring Humanity (craft); Timeline Inquiry → Teferi, Temporal Pilgrim. Optional: Triskaidekaphile
→ Tekuthal (proliferate twice). With Tekuthal: legal, floor A, interaction 16, card advantage 14,
instants+sorceries 15, protection 7, 92.0% keepable. All owned except Data.
Shortlist cards left out of B and why: Nadir Kraken and The Watcher in the Water (a Kraken pair;
Nadir's {1} per draw competes with counter mana; blink resets the Watcher to nine stun counters,
it does not shed them); Blue Marvel (a body, below Teferi, Temporal Pilgrim); Baxter (flying
needs Baxter to enter or attack that turn); Daughter of the Deep (unblockable only for Merfolk;
Katara is not one); Chasm Skulker (first alternative to Kid Loki); Excogitator Sphinx (seek is
not a draw, so no draw triggers; needs combat damage).

## 11. Owner's package B marks (2026-12-16) — feedback, not applied

Accepted pairs: Out Cold → Reject Imperfection; Enduring Curiosity → Mindsplice Apparatus;
Accumulate Wisdom → Kid Loki; Naru Meha → Data, Exploring Humanity; Timeline Inquiry →
Teferi, Temporal Pilgrim; Karn's Bastion (its Island cut still a suggestion). Kept Omnispell
Adept and Triskaidekaphile, so Inexorable Tide and Tekuthal lost their cuts; marked Sea Gate
Restoration as a new cut. Suggested on the board: Sea Gate → Inexorable Tide; Talion's
Throneguard → Tekuthal (measured better than It'll Quench Ya!: interaction 16 vs 15, 14
instants+sorceries vs 13). Measured with those: legal, floor A, interaction 16, card advantage
14, protection 7, instants+sorceries 14 (Talrand/Haughty Djinn fuel 17 → 14), land drops 37 → 36.
13 older add marks still stand (Archmage's Newt, Baxter, Bilbo, Blue Marvel, Chasm Skulker,
Data New Life, Daughter of the Deep, Excogitator Sphinx, Mocking Sprite, Nadir Kraken, The
Watcher in the Water, Thryx, Ultimecia) with no cuts: treated as the considering list, not
applied unless the owner pairs them.

## 12. Package B applied (2026-12-16); Omniscience and power-spell question

Applied the six accepted pairs plus Sea Gate → Inexorable Tide and Talion's Throneguard →
Tekuthal. Board marks settled to `done`, log written, reasons re-read. Mindsplice Apparatus and
Data, Exploring Humanity wishlisted (both unowned — Mindsplice had been called owned in chat by
mistake).
Omniscience: not recommended. 10 mana with one land drop a turn is turn 10 at best; nothing in
the deck cheats an enchantment; it is cast on your own turn (no experience); by then the deck
is already casting most of its hand on the opponent's turn.
Power instants/sorceries worth considering (owned first): Rhystic Study is owned (an
enchantment, not a spell, but its draws on their turn double with Teferi's Ageless Insight).
Crafts: Cyclonic Rift, Force of Negation, Mystic Confluence, Rewind, Memory Deluge, Disallow,
Commandeer, Rapid Hybridization / Pongify, Flusterstorm, Blue Sun's Zenith / Pull from Tomorrow.
Power-spell round on the board (2026-12-16), suggested not applied: It'll Quench Ya! → Cyclonic
Rift; Sphinx of Forgotten Lore → Rhystic Study (owned); Glen Elendra Guardian → Force of Negation;
Noggle the Mind → Rapid Hybridization; Think Twice → Memory Deluge. Measured: legal, floor A,
interaction 15 (Cyclonic Rift's overload not counted as a sweeper — a role-counter gap),
card advantage 15, instants+sorceries 16. Unpaired options on the board: Rewind, Mystic
Confluence, Disallow, Commandeer, Blue Sun's Zenith.
Owner marks after the power-spell round: accepted Rhystic Study (for Sphinx of Forgotten Lore)
and Rapid Hybridization (for Noggle the Mind); marked Disallow and Rewind as adds with no cut;
Cyclonic Rift, Force of Negation and Memory Deluge left as suggestions. Owner asked about The
Watcher in the Water for Think Twice. Measured (accepted pairs + Watcher for Think Twice + Rewind
for It'll Quench Ya! + Disallow for Glen Elendra Guardian): legal, floor A, interaction 16, card
advantage 15, instants+sorceries 15. With Rhystic Study in, the Watcher has a real opponent-turn
draw engine (Rhystic, doubled by Ageless Insight; Agna Qel'a; Clues; Cryptic / Three Steps
Ahead draw modes), and Krang doubles its Tentacle trigger.
Owner screenshot 2026-12-16 (Intruder Alarm, Mesmerizing Dose, Kitnap, Wan Shi Tong All-Knowing,
Planetarium of Wan Shi Tong): Wan Shi Tong, All-Knowing (owned) and Kitnap (owned) fit; measured
Eluge → Wan Shi Tong and Noggle the Mind → Kitnap: legal, floor A, interaction 15 → 16, answers
reach a planeswalker for the first time (creature 3 · artifact 2 · enchantment 2 · planeswalker 1).
Wan Shi Tong's token trigger fires off its own enter trigger, Sudden Setback, Lagoon Breach,
Choice of Fortunes and Data's discover (rest goes to the bottom). Planetarium (owned, 6) is a
once-per-turn free cast that also works on the opponent's turn — an option for Omnispell Adept's
role. Intruder Alarm (a symmetric untap lock in a 38-creature deck) and Mesmerizing Dose
(behind Kitnap and Rapid Hybridization) not recommended.

## 13. Full board re-grade against deck 120 (2026-12-16)

All 213 board cards re-recorded against the current list; 35 got new text. Findings:
- Lier, Disciple of the Drowned (in deck, on #: protect:) graded ◇: "Spells can't be countered"
  is symmetric, so it turns off the deck's counterspells. The old reason said ours still work —
  wrong. Cut candidate; the protect header should drop it (owner's call).
- Rhystic Study + Teferi's Ageless Insight make second-draw payoffs fire on the opponent's turn
  too: Homunculus Horde and Krang to ★★★; Mischievous Mystic and The Watcher in the Water to ★★;
  Daughter of the Deep, Blue Marvel, Baxter, Data New Life, Chasm Skulker up a step.
- Chakra Meditation to ★★ (each instant's draw is two with Ageless Insight, so the loot nets a card).
- Down: Stoic Sphinx and The Unagi to ◇ (hexproof and trigger almost never live here).
Out-of-deck ★★: The Watcher in the Water, Spectral Adversary, Snapcaster Mage, Rapid
Hybridization, Planetarium of Wan Shi Tong, Mystic Confluence, Mischievous Mystic, Memory Deluge,
Force of Negation, Chakra Meditation, Arcane Signet.
Lier replacements, measured 2026-12-16 (each a single swap for Lier; all keep floor A,
interaction 15, card advantage 15): Snapcaster Mage (craft) · Planetarium of Wan Shi Tong
(owned) · Mischievous Mystic (owned) · Arcane Signet (owned) · Nadir Kraken (owned).

## 14. Owner reports losing from behind (2026-12-16) — diagnosis and proposed fix (not applied)

No deck-120 games in matches.csv (likely phone games). Measured causes: 32 lands (+5 modal) so the
4th land by turn 4 is 40% counting lands; UU on turn 2 77%, UUU on turn 4 65%; 18 nonland cards
cost 5+; only 3 answers at 2 mana or less (Counterspell, Three Steps Ahead, Jwari), plus bounce;
early bodies are 1/x engine pieces, so Katara cannot attack into a board and the engine stalls.
Proposed: Omnispell Adept → Island; Teferi, Temporal Pilgrim → Island; Reed Richards → Arcane
Signet; Case of the Ransacked Lab → Aetherize; Data, Exploring Humanity → Tolarian Terror (all
adds owned). Measured: legal, floor A, interaction 16, card advantage 12, avg MV 3.44, 4th land by
turn 4 40% → 46% (Signet not counted), keepable 93.9%.
Revised (owner keeps Teferi Temporal Pilgrim, Reed Richards, Data): Omnispell Adept → Island;
Mindsplice Apparatus → Island; Torrential Gearhulk → Arcane Signet; Case of the Ransacked Lab →
Aetherize; Kid Loki → Tolarian Terror; Choice of Fortunes → Mischievous Mystic. Measured: legal,
floor A, interaction 16, card advantage 13, protection 7, 4th land by turn 4 46%, keepable 93.9%.
A variant cutting Confirm Suspicions and Glen Elendra's Answer instead dropped interaction to 13.
Ramp: Arcane Signet stays the best 2-mana option owned; Solemn Simulacrum (owned) is the best
land-fetch with a body; Bender's Waterskin (owned) gives mana on both turns; Mind Stone is a craft.
Applied 2026-12-16: Omnispell Adept → Island; Case of the Ransacked Lab → Aetherize; Kid Loki →
Tolarian Terror; Hydroelectric Specimen → Phantom Interference (interaction 17, card advantage 14).
Multi-purpose package suggested on the board (not applied): Mindsplice Apparatus → Floodpits
Drowner; Confirm Suspicions → Saruman's Trickery; Torrential Gearhulk → The Theorist, Jace
Beleren; Glen Elendra's Answer → Lazotep Plating. Measured: legal, floor A, interaction 17,
creature answers 4 → 5, protection 7 → 8, avg MV 3.55 → 3.43. Owned alternatives on the board:
Ooze Spill, Subcommander T'Pol, Strix Serenade, Essence Capture, Desculpting Blast, Solemn Simulacrum.
Full package proposed 2026-12-16 (on the board as suggestions, not applied): Mindsplice Apparatus →
Floodpits Drowner; Confirm Suspicions → Saruman's Trickery; Glen Elendra's Answer → Lazotep
Plating; Hullbreaker Horror → The Theorist, Jace Beleren (Gearhulk kept); Ojer Pakpatiq → Arcane
Signet; optional Tempest Trapper → Mischievous Mystic. Measured: legal, floor A, interaction 16,
card advantage 14, protection 8, avg MV 3.55 → 3.37, creature answers 4 → 5, cards costing 5+
18 → 16. Other Theorist cuts considered: Ojer Pakpatiq, Eluge, Tekuthal.
Cheat/discount question (2026-12-16): 18 cards cost 5+, 13 of them creatures, so the deck's
instant/sorcery discounts (Baral, Archmage, Eluge) do not touch them. Generic reducers do:
Sapphire Medallion (craft rare; 61 blue nonland spells), Mox Amber (craft mythic; 17 legendary
creatures/planeswalkers, Katara included), Jhoira's Familiar (owned; 26 historic spells, a 2/2
flyer), Thryx (craft; every 5+ spell, uncounterable). Show and Tell / Quicksilver Amulet put
creatures in without casting (no experience) and Show and Tell is symmetric — not recommended.
Measured with the full package plus Tempest Trapper → Sapphire Medallion: legal, floor A,
interaction 16, avg MV 3.37.
Eight-swap package with all three reducers (owner asked 2026-12-16; proposed, not applied): the six
above with Tempest Trapper → Sapphire Medallion, plus Choice of Fortunes → Jhoira's Familiar and
Psychosis Crawler → Thryx. Measured: legal, floor A, interaction 16, card advantage 13, protection
8, board power 98 → 93 (87 without the two creatures), avg MV 3.55 → 3.39, cards costing 5+ 18 → 16,
historic spells 27 (Jhoira's), blue spells 61 (Medallion). Jhoira's alternates measured (Thryx for
Crawler fixed): Ominous Seas keeps card advantage 14, as do Homunculus Horde and Brineborn
Cutthroat; Triskaidekaphile drops it to 13. Alternate cuts per row are in the chat table; the
interaction alternates (Rewind, Sudden Setback, Zuko's Exile) each cost 1 interaction.
Owner marks on the eight-swap board (2026-12-16; feedback, not applied). Adds: Sapphire Medallion,
Jhoira's Familiar, Saruman's Trickery, Lazotep Plating, The Theorist, Mischievous Mystic, Thryx.
Cuts: Confirm Suspicions, Glen Elendra's Answer, Baral, Brineborn Cutthroat, Lost in the Maze,
Sudden Setback, Umara Wizard, Valley Floodcaller. Dismissed: Ojer → Arcane Signet, Tempest Trapper
→ Medallion, Choice of Fortunes → Jhoira's, Hullbreaker → Theorist pairings. Pending: Mindsplice →
Floodpits, Crawler → Thryx. Benched: Blue Marvel, Data New Life, Daughter of the Deep.
As marked (+ Island for Umara): legal, floor A, interaction 16, card advantage 14, protection 7, 4th
land by turn 4 43.1% → 46.0%; but noncreature cards needing a flash grant 12 → 14 with Floodcaller
gone (only High Fae Trickster and Leyline left). Recommended: keep Valley Floodcaller, cut Psychosis
Crawler for Thryx (board power 99, avg MV 3.50); optionally keep Sudden Setback (an uncounted answer)
and cut Ominous Seas instead.
Follow-up (2026-12-16): owner drops Floodpits Drowner (Mindsplice suggestion cleared) and keeps
Ominous Seas. Flash grants not in the deck: no other card gives all noncreature spells flash; the
pool has only partial or one-turn versions (Gandalf, Friend of the Shire — sorceries only; Liberator
— artifacts/colorless only; Borne Upon a Wind and Emergence Zone — one turn), so Valley Floodcaller
has no real replacement. Pensive Professor (owned) re-graded △ → ★★: proliferate (Inexorable Tide,
Flux Channeler, Reject Imperfection, Karn's Bastion; Tekuthal doubles) puts a counter on it each time,
and each counter event draws. Measured for Mindsplice Apparatus: card advantage 14 → 15. Sphinxes:
"Cogitator Sphinx" read as Excogitator Sphinx (◇: seeks, needs combat damage). Best Sphinxes: Serum
Sovereign (craft rare; oil per noncreature spell, {U}: draw + scry 2 at instant speed — scry feeds
Planetarium) and Dream Eater (craft mythic; flash, surveil 4 + bounce). Measured for Thopter
Fabricator: Serum Sovereign card advantage 16, Dream Eater tempo 5; both board power 103, floor A.
Board (2026-12-16): suggested Mindsplice → Pensive Professor and Thopter Fabricator → Serum Sovereign; Dream Eater added to the board as the alternative Sphinx. Island for Umara cannot be a board suggestion (Island is already in the deck) — apply time.
Per-draw payoffs (every card drawn, not "second card each turn"; owner asked 2026-12-16). In the deck
already: Psychosis Crawler (proposed cut for Thryx — reconsider if per-draw payoffs are the goal),
Ominous Seas, Teferi Temporal Pilgrim, Wizard Class level 3. Krang doubles every one. Owned, not in
deck: Nadir Kraken ★★ (board), Data New Life ★ (benched), Baxter ★, Clinquant Skymage ◇, Ravenhill
Flock (new; same 4-mana grower as Skymage, 1/2), Scrawling Crawler (symmetric draw; ◇). Crafts:
Chasm Skulker ★ (board), Oneirophage (new; 4-mana 1/2 flyer grower), Stark's Ingenuity (new; X-draw
Aura that grows Katara per draw), Immortus (new mythic; taps for {U} per card drawn this turn,
noncreature only), Tolarian Kraken (new; 6 mana, {1} per draw taps a blocker), Psychic Corrosion /
Sphinx's / Teferi's Tutelage (mill per draw — a clock, not interaction).
Per-draw additions to the package (owner asked 2026-12-16; on the board as suggestions): Triskaidekaphile
→ Nadir Kraken; Faerie Vandal → Chasm Skulker; Emrakul's Messenger → Data, New Life; Ojer Pakpatiq →
Stark's Ingenuity; Eluge → Immortus. Alternates: Malcolm, Ojer (Nadir); Emrakul's Messenger, Malcolm
(Skulker); Malcolm, Wizard Class (Data); Hullbreaker Horror, Haughty Djinn (Stark's); Tempest Trapper,
Homunculus Horde (Immortus). Fifteen-swap package measured: legal, floor A, interaction 16, card
advantage 17, protection 7, board power 100 (the growers print small), avg MV 3.53, 4th land by turn 4
46.0%, keepable 93.9%. New on the board, ungraded higher than ◇: Ravenhill Flock, Oneirophage,
Scrawling Crawler, Tolarian Kraken.
Applied 2026-12-16: Confirm Suspicions → Saruman's Trickery; Glen Elendra's Answer → Lazotep Plating;
Baral → Sapphire Medallion; Brineborn Cutthroat → Mischievous Mystic; Lost in the Maze → Jhoira's
Familiar (dropped from #: protect:); Sudden Setback → The Theorist; Haughty Djinn → Thryx (Psychosis
Crawler kept). Live: legal, floor A, interaction 16, card advantage 14, avg MV 3.55, board power 103.
Board marks settled to `done`, log written, 25 reasons re-read. Still on the board as suggestions:
Pensive Professor, Serum Sovereign and the five per-draw swaps.
Owner marks after the seven-swap apply (2026-12-16; feedback, not applied). Adds: Pensive Professor,
Serum Sovereign, Chasm Skulker, Nadir Kraken, Floodpits Drowner (re-marked after dropping it). Cuts:
Mindsplice Apparatus, Thopter Fabricator, Faerie Vandal, Fae Flight (on #: protect:), Torrential
Gearhulk; Umara Wizard and Valley Floodcaller cut marks still standing. Dismissed: Stark's Ingenuity,
Immortus, Data New Life (benched) swaps. As marked: legal, floor A, interaction 17, card advantage 16,
protection 7 → 6, board power 106, avg MV 3.54. Gearhulk is the deck's only instant recast from the
graveyard (the owner's original replay goal); with Hullbreaker Horror cut for Floodpits instead:
interaction 16, card advantage 16, board power 104, avg MV 3.52.
Graveyard-recast survey (2026-12-16). Torrential Gearhulk (craft rare) is the only recast in the deck.
Better or cheaper: Mission Briefing (craft rare; {U}{U} instant — surveil 2, then cast an instant or
sorcery from the graveyard this turn; surveil triggers Planetarium, two spells on their turn); Snapcaster
Mage (craft mythic; 2-mana flash, flashback one spell at its cost); Mystic Sanctuary (craft common; an
Island that, untapped with three other Islands, puts an instant/sorcery from the graveyard on top — a
free swap for a basic); Daring Waverider (owned; 6 mana, free-casts an instant or sorcery of MV 4 or less,
needs a flash grant). Attack-gated and own-turn: Sphinx of Forgotten Lore, Bilbo, Archmage's Newt,
Demilich. Not recommended: Lier (symmetric), Scholar of the Lost Trove (7 mana). Immortus for Gearhulk is
a role change: mana after big draws, no replay. Measured on the owner's marks with Hullbreaker cut for
Floodpits: + Gearhulk → Immortus: interaction 16, card advantage 17, board power 101, avg MV 3.49;
+ Gearhulk → Mission Briefing and Island → Mystic Sanctuary: 16 / 16, board power 99, avg MV 3.46.
Board (2026-12-16): suggested Torrential Gearhulk → Mission Briefing, Island → Mystic Sanctuary, Hullbreaker Horror → Floodpits Drowner; Snapcaster Mage (★★) and Daring Waverider (◇) graded, unpaired.
Applied 2026-12-17: Mindsplice Apparatus → Pensive Professor; Thopter Fabricator → Serum Sovereign;
Faerie Vandal → Chasm Skulker; Fae Flight → Nadir Kraken (dropped from #: protect:). Live: legal, floor
A, interaction 16, card advantage 16, protection 6, board power 109, avg MV 3.60. Board marks settled,
log written, 17 reasons re-read; Ultimecia re-graded ◇ → ★ (flashed in at their end step, their
creatures stay tapped through your turn). Cut candidates asked for: Archmage's Newt — Emrakul's
Messenger, Triskaidekaphile, Torrential Gearhulk; Mystic Confluence — Ojer Pakpatiq, Rewind,
Hullbreaker Horror; Ultimecia — Eluge, Tolarian Terror, Hullbreaker Horror. First picks measured
together: interaction 17, card advantage 17, avg MV 3.64, floor A.
Owner screenshot batch (2026-12-17), graded against deck 120. ★★★ Wavebreak Hippocamp (craft rare; draw on
your first spell each opponent turn — two with Ageless Insight). ★★ Unwelcome Sprite (owned; surveil 2 per
opponent-turn spell, triggers Planetarium), Stinging Lionfish (craft uncommon; tap/untap a nonland
permanent on that first spell — untap a land or tap an attacker), All-Seeing Arbiter (craft mythic; loot 2
on enter/attack, every discard incl. Katara's shrinks a creature), Jin-Gitaxias, Progress Tyrant (owned;
copies your first instant each turn, counters theirs), Nezahal (craft rare; draws on their noncreature
spells), Nightclub Bouncer, Merfolk Trickster (owned). ★ Faerie Mastermind, Delightful Discovery, Super
Intelligence (owned), Jill, Jace Unraveler, Mind's Dilation, The Caretaker (owned; few modal spells).
◇ Thoughtsteal Sprites, Icewrought Sentry, Charix, Rikku, Imoen, Fblthp, Ponder, Preordain. ✗ Slither
Blade, Preponderant Pearl (Merfolk), Dark Depths reskin (proliferate adds ice counters).
Board (2026-12-17): the 23 screenshot cards added with grades (Dark Depths for The Boy in the Iceberg).
Pending package now on the board as suggestions: Torrential Gearhulk → Mission Briefing; Island →
Mystic Sanctuary; Emrakul's Messenger → Wavebreak Hippocamp; Triskaidekaphile → Unwelcome Sprite;
Ojer Pakpatiq → Stinging Lionfish; Eluge → Floodpits Drowner; Hullbreaker Horror → Mystic Confluence
(alternatives for that slot: All-Seeing Arbiter, Jin-Gitaxias, Progress Tyrant). Measured all seven:
legal, floor A, interaction 17, card advantage 16, protection 6, board power 109 → 98, avg MV 3.60 →
3.46. Dropped from the plan: Archmage's Newt (own-turn recast, superseded by Mission Briefing) and
Ultimecia (a 6-drop beside a lighter curve; still ★ on the board).
Owner marks (2026-12-17; feedback, not applied). 21 adds against 9 cuts. Accepted pairs: Emrakul's
Messenger → Wavebreak Hippocamp; Hullbreaker → Mystic Confluence. Dismissed: Unwelcome Sprite /
Triskaidekaphile, Lionfish's Ojer cut, Floodpits' Eluge cut. New cuts: Choice of Fortunes, Teferi Mage
of Zhalfir (protected), Tekuthal, Tolarian Terror. Thoughtsteal Sprites re-graded ◇ → ★ after reading
its spellbook (15 faerie cards, mostly flash; reply on the board). Reconciled package measured (Messenger
→ Hippocamp, Hullbreaker → Confluence, Gearhulk → Jin-Gitaxias Progress Tyrant, Umara → Mystic Sanctuary,
Choice → Lionfish, Tolarian Terror → Floodpits, Tekuthal → The Wondrous Wasp, Island → Minamo): legal,
floor A, interaction 19, card advantage 16, protection 4, board power 96, avg MV 3.45. Recommended
keeping Teferi (25 creatures lack flash without it) and Valley Floodcaller; cutting both too (for Ooze
Spill and Nightclub Bouncer) measured interaction 20, protection 4.
Applied 2026-12-17: Torrential Gearhulk → Jin-Gitaxias, Progress Tyrant; Umara Wizard → Mystic
Sanctuary; Choice of Fortunes → Stinging Lionfish; Tolarian Terror → Floodpits Drowner; Tekuthal → The
Wondrous Wasp; Island → Minamo. Teferi, Mage of Zhalfir and Valley Floodcaller kept. Board marks settled,
Mission Briefing / Island suggestions withdrawn, 20 reasons re-read. Not applied: Emrakul's Messenger →
Wavebreak Hippocamp and Hullbreaker → Mystic Confluence (swaps 1–2; marks still on the board).
Applied 2026-12-17: Hullbreaker Horror → Mind's Dilation; Valley Floodcaller → Wavebreak Hippocamp
(Floodcaller dropped from #: protect:). Live: legal, floor A, interaction 18, card advantage 16,
protection 4, board power 96, avg MV 3.47. Ranked package for the remaining adds (proposed): 1 Emrakul's
Messenger → Mystic Confluence; 2 Ojer Pakpatiq → Nightclub Bouncer; 3 Eluge → Immortus; 4 Tempest
Trapper → Ooze Spill; 5 Triskaidekaphile → Glamdring. All five: interaction 20, card advantage 16,
board power 91, avg MV 3.52, floor A. Not recommended: Nezahal and Ultimecia (a third 7-drop / another
6-drop), Baxter, Archmage's Newt, Excogitator Sphinx, Fblthp, Mocking Sprite, Proft's Eidetic Memory.
Teferi, Mage of Zhalfir's cut mark: keep it — with Floodcaller gone it is the only flash grant for creatures.
Revised ranked package (owner asked 2026-12-17; proposed). Mystic Confluence takes an interaction slot:
Aetherize (first), Rewind, Phantom Interference — each measured interaction 18 → 18 (Confluence
replaces one counted piece). Alternate cuts: Nightclub Bouncer — Jhoira's Familiar, Talrand; Immortus
— Psychosis Crawler, Jhoira's Familiar; Ooze Spill — Phantom Interference, Malcolm; Glamdring —
Emrakul's Messenger, Malcolm. Proft's Eidetic Memory (craft rare) added, re-graded ◇ → ★ (cantrip, no
maximum hand size now that Choice of Fortunes is out, counters at combat after turn draws); cuts:
Emrakul's Messenger, Malcolm, Triskaidekaphile. Six-swap version (Aetherize, Ojer, Eluge, Tempest
Trapper, Triskaidekaphile, Emrakul's Messenger out): legal, floor A, interaction 19, card advantage 16,
protection 4, board power 91, avg MV 3.48.
Owner's current cut marks (2026-12-17): Lazotep Plating and Phantom Interference (Emrakul's Messenger
and Teferi marks cleared). Proposed: Phantom Interference → Proft's Eidetic Memory, Lazotep Plating →
Nezahal. Measured: legal, floor A, interaction 18 → 17, card advantage 16 → 17, protection 4 → 3,
board power 96 → 103, avg MV 3.47 → 3.56; 7-drops become three (Mind's Dilation, Jin-Gitaxias,
Nezahal). The Water Crystal graded ◇ and added to the board (a slower second Medallion; its mill has
nothing to amplify).
Applied 2026-12-17: Phantom Interference → Proft's Eidetic Memory; Lazotep Plating → Nezahal. Live: legal,
floor A, interaction 17, card advantage 17, protection 3.
Full board re-grade (2026-12-17), judged on the deck's other engines, not Katara alone: Ageless Insight
doubles every draw outside the draw step (so draw spells and upkeep draws double, and per-draw payoffs fire
twice, four times with Krang); proliferate on every spell (counters, stun counters, loyalty, oil);
Wan Shi Tong, All-Knowing's library-put Spirits; Planetarium's scry/surveil; 20+ historic cards for
Jhoira's and Minamo. 44 reasons rewritten. Up: Trip Up, Out Cold, Subcommander T'Pol, Delightful
Discovery, Think Twice, Timeline Inquiry, Blue Sun's Zenith, Teferi Master of Time, Super Intelligence,
Kid Loki, Nightclub Bouncer, Immortus, Baxter, Data New Life, Stark's Ingenuity, Jhoira's Familiar to ★★;
Into the Story, Academy Loremaster, Scrawling Crawler, the three mill enchantments, Lord of the Eagles,
Sentinel, Clinquant Skymage, Ravenhill Flock, Oneirophage, Rikku to ★. Packages noted: mill (Psychic
Corrosion + The Water Crystal), protection (Kid Loki + Proft's), upkeep draws (Super Intelligence /
Academy Loremaster + Proft's + Lyra).
New-card search (2026-12-17), against the deck's engines. Top: Mr. Spock, Science Officer (owned
mythic; every draw becomes two, draw step included — with Ageless Insight an extra draw is four; decking
risk, Laboratory Maniac is the owned insurance); Arcanis the Omnipotent (owned; tap: draw three, six with
Ageless; Minamo untaps it); Matoya, Archon Elder (owned; draw on every scry/surveil — Planetarium, Serum
Sovereign, Omen of the Sea, Mystic Sanctuary's own surveil-free line); Omen of the Sea (common; flash
scry 2 + draw, sac for another scry); Eye of Vecna (rare; upkeep draw, doubled). Measured with Ojer, Eluge,
Emrakul's Messenger, Triskaidekaphile, Tempest Trapper out: legal, floor A, interaction 17, card advantage
19, board power 100, avg MV 3.59. Fits: Spellgyre, Dismiss, Experimental Augury, Serum Snare (proliferate),
Commit // Memory and Isolation at Orthanc (library tucks for Wan Shi Tong), Cavalier of Gales, Jace the
Mind Sculptor, Kumena's Awakening, Lulu, Quicksilver Servitor, Tezzeret's Gambit. Spice: Laboratory
Maniac, Psychic Corrosion + The Water Crystal, Echo of Eons, Ichormoon Gauntlet (owned).
Board (2026-12-17): 29 new finds added with grades (Spock, Arcanis, Matoya, Omen of the Sea, Eye of Vecna,
counters-that-draw, proliferate instants, library tucks, Jace TMS, Cavalier, and a mill/alt-win set:
Exhibition Tidecaller (owned), Drowned Secrets, Bruvac, Jace Wielder of Mysteries, Jace Memory Adept,
Maddening Cacophony, Thought Scour, Master's Councillors, Ruin Crab, Traumatize). Laboratory Maniac
graded over Fblthp, Impossibly Lost as the win piece (any draw, either turn, stays in play; Fblthp is
combat-gated and shuffles itself away). Suggested on the board: Ojer → Spock; Emrakul's Messenger →
Matoya; Triskaidekaphile → Laboratory Maniac; Tempest Trapper → Eye of Vecna; Malcolm → Omen of the Sea;
Eluge → The Water Crystal; Wizard Class → Psychic Corrosion; optional Rewind → Drowned Secrets. Measured
(first seven): legal, floor A, interaction 17, card advantage 17 (Spock and Matoya not counted), board
power 97, avg MV 3.61; with Drowned Secrets interaction 16.
Owner marks (2026-12-17; feedback, not applied). Accepted: Ojer → Spock, Wizard Class → Psychic
Corrosion. Added without cuts: Matoya, The Water Crystal, Super Intelligence, Cavalier of Gales, Teferi
Master of Time, Lulu, Tezzeret's Gambit, Futurist Spellthief, Ichormoon Gauntlet, Scrawling Crawler (plus
older Fblthp, Glamdring, Immortus, Mystic Confluence, Ultimecia, Archmage's Newt, Excogitator, Mocking
Sprite). New cuts: Floodpits Drowner, Saruman's Trickery, Teferi Mage of Zhalfir (again). Laboratory
Maniac / Triskaidekaphile and Malcolm / Omen dismissed; Omen, Drowned Secrets, Experimental Augury,
Delightful Discovery, Jace Wielder benched. Replied to the Mindsplice and Rikku notes. Reconciled package
measured (Ojer → Spock, Wizard Class → Psychic Corrosion, Saruman's → Teferi MoT, Floodpits → Lulu,
Emrakul's Messenger → Matoya, Eluge → Water Crystal, Triskaidekaphile → Super Intelligence, Malcolm →
Cavalier): legal, floor A, interaction 15, card advantage 19, protection 4, board power 102, avg MV 3.67.
Flagged: Spock without a draw-from-empty-library win (Fblthp is combat-gated); Teferi MoZ is the only
blanket creature flash (27 creatures lack flash).
Applied 2026-12-17: Ojer → Mr. Spock; Wizard Class → Psychic Corrosion; Saruman's Trickery → Teferi,
Master of Time; Floodpits Drowner → Lulu; Emrakul's Messenger → Matoya; Malcolm → Cavalier of Gales.
Live: legal, floor A, interaction 15, card advantage 19, protection 4, board power 103, avg MV 3.68.
Board settled, logged, 29 reasons re-read. Remaining cut candidates: The Water Crystal — Tempest Trapper,
Jhoira's Familiar, Talrand; Super Intelligence — Mind's Dilation, Aetherize, Rewind; Laboratory Maniac —
Triskaidekaphile, Eluge, Talrand. First picks together (Trapper, Aetherize, Triskaidekaphile): interaction
14, card advantage 19, floor A. Opponent-draw sub-theme (mono-blue/colorless is thin): payoffs Scrawling
Crawler (owned), Faerie Mastermind, Mind's Eye; enablers Dictate of Kruphix (flash), Howling Mine,
Kumena's Awakening, Folio of Fancies, Sphinx of Enlightenment; spice finisher Forced Fruition.
Board (2026-12-17): opponent-draw cards added — Dictate of Kruphix ★★, Scrawling Crawler ★★ (re-graded), Faerie Mastermind ★, Mind's Eye ★, Howling Mine ★, Folio of Fancies ★, Sphinx of Enlightenment ★, Forced Fruition ◇.
Updated package (proposed 2026-12-17). Core: Triskaidekaphile → Laboratory Maniac; Tempest Trapper → The
Water Crystal; Mind's Dilation → Super Intelligence; Rewind → Spellgyre; Aetherize → Mystic Confluence;
Eluge → Kid Loki. Measured: legal, floor A, interaction 15, card advantage 19 → 20, protection 4 → 5,
board power 103, avg MV 3.68 → 3.59. Optional opponent-draw pair: Talrand → Dictate of Kruphix,
Mischievous Mystic → Scrawling Crawler (card advantage 22). Owned adds: Lab Maniac, Super Intelligence,
Kid Loki, Scrawling Crawler; crafts: Water Crystal, Spellgyre, Mystic Confluence, Dictate.
Applied 2026-12-17: Tempest Trapper → The Water Crystal; Rewind → Spellgyre (quality guard: net
improvement; interaction 15, card advantage 20). Board settled; Eye of Vecna and Drowned Secrets
suggestions withdrawn; 14 reasons re-read. Alternates for the rest: Laboratory Maniac — Talrand, Jhoira's
Familiar, Homunculus Horde; Super Intelligence — Lulu, Aetherize, Jhoira's Familiar; Mystic Confluence —
Lulu, Tishana's Tidebinder, Disallow; Kid Loki — Mischievous Mystic, Homunculus Horde, Talrand.
Mind's Dilation ruling (2026-12-17): its free spell is cast, so on the opponent's turn it gives Katara
experience and triggers the first-spell-on-their-turn cards; Teferi, Mage of Zhalfir makes that every
time. Marked adds reviewed: take Super Intelligence, Mystic Confluence, Ichormoon Gauntlet (owned; three
planeswalkers, Master of Time proliferates on both turns) and optionally Futurist Spellthief, Immortus,
Scrawling Crawler; skip Tezzeret's Gambit, Fblthp (with Lab Maniac in), Glamdring, Ultimecia, Archmage's
Newt, Excogitator, Mocking Sprite. Package measured (Triskaidekaphile → Lab Maniac, Mind's Dilation →
Super Intelligence, Aetherize → Confluence, Eluge → Kid Loki, Lulu → Ichormoon Gauntlet): interaction 15,
card advantage 20, protection 5, avg MV 3.59; + Talrand → Futurist Spellthief avg MV 3.58.
Revised package (2026-12-17; Kid Loki dropped). 1 Triskaidekaphile → Laboratory Maniac; 2 Mind's Dilation →
Super Intelligence; 3 Aetherize → Mystic Confluence; 4 Lulu → Ichormoon Gauntlet; 5 Eluge → Immortus (alts
Jhoira's Familiar, Talrand); 6 Mischievous Mystic → Scrawling Crawler (alts Homunculus Horde, Jhoira's
Familiar); 7 Jhoira's Familiar → Fblthp (alts Lyra, Talrand); optional 8 Talrand → Futurist Spellthief.
Measured 1–7: legal, floor A, interaction 15, card advantage 20 → 23, protection 4, board power 102, avg MV
3.70 → 3.62; with 8, 3.61.
Owner marks (2026-12-18; feedback, not applied). New cuts: Inexorable Tide, Nezahal, Sapphire Medallion.
Benched: Excogitator, Emrakul's Messenger, Echo of Eons, Emeritus of Ideation, Mind's Eye, Sphinx of
Enlightenment, Vnwxt. Laboratory Maniac not marked; Fblthp marked. Recommended: keep Inexorable Tide (the
only every-spell player proliferate; Ichormoon Gauntlet's cast trigger cannot add experience, which sits on
the player) and Sapphire Medallion (the 2-mana discount; The Water Crystal is the 4-mana copy). Nezahal →
Laboratory Maniac. Recommended package (Triskaidekaphile → Fblthp, Mind's Dilation → Super Intelligence,
Aetherize → Mystic Confluence, Lulu → Ichormoon Gauntlet, Eluge → Immortus, Mischievous Mystic → Scrawling
Crawler, Talrand → Futurist Spellthief, Nezahal → Laboratory Maniac): legal, floor A, interaction 15, card
advantage 22, protection 4, board power 98, avg MV 3.56. With Tide → Glamdring and Medallion → Ultimecia as
well: card advantage 23, board power 102, avg MV 3.58.
Owner keeps Triskaidekaphile, Mind's Dilation, Aetherize, Lulu, Eluge and Mischievous Mystic; cuts Inexorable
Tide (to control experience, avoiding self-decking), Sapphire Medallion, Nezahal, Talrand (2026-12-18).
Note given: proliferate is "any number", so Tide never forces an experience counter, and Katara's attack
draw is a "may". Pairing: Nezahal → Laboratory Maniac, Talrand → Futurist Spellthief, Inexorable Tide →
Ichormoon Gauntlet, Sapphire Medallion → Super Intelligence. Other cuts: Mystic Confluence — Tishana's
Tidebinder, Kitnap, Disallow; Immortus — Pensive Professor (weaker without Tide), Jhoira's Familiar, Data,
Exploring Humanity; Scrawling Crawler — Reed Richards (redundant with Spock, adds decking risk), Homunculus
Horde, Lyra; Fblthp — Jhoira's Familiar, Lyra, Pensive Professor. Measured with first picks: legal, floor A,
interaction 15, card advantage 21, protection 4, board power 96, avg MV 3.55.
Applied 2026-12-18: Talrand → Futurist Spellthief; Inexorable Tide → Ichormoon Gauntlet; Sapphire Medallion →
Super Intelligence; Tishana's Tidebinder → Mystic Confluence; Jhoira's Familiar → Immortus; Nezahal → Fblthp.
Laboratory Maniac still out (re-graded ★★★, strongly recommended). Tutor survey: blue has no creature or
enchantment tutor, so the win pieces (Lab Maniac, Fblthp, Thassa's Oracle) need redundancy rather than a
search; artifact tutors reach the other win piece, Psychosis Crawler — Transit Mage (owned, MV 4–5: Crawler,
Krang, Data, Water Crystal), Whir of Invention (instant, onto the battlefield), Scour for Scrap; Mystical Tutor
for instants. Thassa's Oracle re-graded ★★ (wins on entry with devotion ≥ library). Board settled, 42
reasons re-read, tutors added.
Applied 2026-12-18: Sink into Stupor → Thassa's Oracle (owner: card advantage covers land drops). Live: legal, floor A, interaction 14, card advantage 22, land drops 35 with Jwari.
