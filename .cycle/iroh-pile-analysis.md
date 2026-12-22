<!-- status: OPEN deck=S since=2026-12-22 -->
# Iroh pile — analysis (TEMPORARY working doc)

**Status: IN PROGRESS.** A pile-first board for a NEW Historic Brawl deck: commander
**Iroh, Grand Lotus** ({3}{G}{U}{R}, Temur). Delete once the deck is drafted and the findings
are folded into its `#: notes:` block. A scratchpad, not a source of truth — decks/ are.

**Source list:** the owner's 151-card paste (scratchpad `iroh/pile.txt`), every name resolved,
all inside Iroh's U/R/G identity and Historic Brawl legal. 61 are not in the library (lower
bound, G-10; information only). **Not deduplicated against other decks**: the deck is new and
the collection is shared, so a card another deck runs is still a full candidate here.

**Board:** Builder project `iroh`, seed key `S` (commander only), piles `S` and `N`.

**Not deck 54.** Deck 54 / 54b use the same commander as a 60-card STANDARD deck. This is a
100-card singleton Historic Brawl list with Iroh in the command zone, so it is always
available, and the pool is Historic.

## 1. The decision framework

Commander text: *Firebending 2. During your turn, each non-Lesson instant and sorcery card in
your graveyard has flashback (cost = its mana cost). During your turn, each Lesson card in your
graveyard has flashback {1}.*

- **F1 — Every instant and sorcery is a card you cast TWICE, and a Lesson is a card you cast
  the second time for {1}.** With Iroh out, a Lesson in the graveyard is a repeatable-once {1}
  spell. Grade an instant/sorcery on BOTH casts; grade a Lesson mostly on its {1} recast.
  Flashback exiles, so each card gets one extra cast, not infinite.
- **F2 — Flashback only works on YOUR turn.** A counterspell or instant trick recast from the
  graveyard can only protect your own turn. Instant speed still matters for the first cast.
- **F3 — Spell-count payoffs are doubled.** "Whenever you cast an instant or sorcery" (prowess,
  magecraft, Talrand-type token makers, spell-copy, storm counts) triggers on the flashback
  casts too. Count them against the instant/sorcery total, per 60 (G-76).
- **F4 — Iroh costs 6 and is the only flashback source.** The deck must (a) reach six mana by
  turn 4–5 (ramp/fixing matter more than usual), (b) function before Iroh arrives, and
  (c) get its spells INTO the graveyard: casting them does that, and looting/discard/self-mill
  does it faster. Protection for Iroh is worth more than in most decks (one-card engine, the
  deck 54 tier note's warning).
- **F5 — The spell count is the engine's fuel.** The pile holds 41 instants/sorceries (21 of
  them Lessons) against 80 creatures, so the pile itself is creature-heavy; the finished 99
  should be spell-dense (target ~35+ instants/sorceries) and creatures should earn slots by
  paying off spells or protecting Iroh.
- **F6 — Firebending 2 gives {R}{R} in combat** when Iroh attacks; useful for instant-speed red
  spells and firebending payoffs, but Iroh is a 6-mana creature you may not want to attack with.
- **F7 — Mana spent on a flashback is mana spent.** Cards that pay off "mana spent" or copy
  spells work with flashback; cards that care about casting "from your hand" do NOT.
- **F8 — Brawl constraints.** Singleton, exactly 100 with Iroh, U/R/G identity, Historic Brawl,
  25 life, 1v1, free first mulligan. Lands: 36–40 norm.

## 2. Standing error list

(empty — add each misread as it is found)

## 3. Cross-batch observations

(to fill)

## 4. Running verdicts

Legend: ★★★ take · ★★ strong · ★ real · ◇ situational · △ marginal · ✗ out. Per-card reasons
live in the Builder project, not here.

## 5. Consolidated plan (live)

(to fill after grading)
