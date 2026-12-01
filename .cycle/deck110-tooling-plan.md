# Deck 110 tooling plan (TEMPORARY working doc)

**Status: batches 1–5 DONE (2026-11-30, blocks `deck110-batch12-`, `-batch3-`, `-batch4-` and `-batch5-broad-implement.md`); batch 6 next.** Delete this file once the last batch
lands; the per-batch record goes to `.cycle/blocks/deck110-batch*.md`, as deck 89's did.

Seven holes surfaced while tuning deck 110 (Stone Fleet, Vraska) on 2026-11-30. Three
card-advantage patterns were already fixed in that session (commit e9b9a50: a dig to hand
behind a cost, Urza's implied-library impulse, Shiko and Narset's fallback draw).

Every batch follows the same tail: real-text tests, a roster before/after diff
(interaction, card advantage, floor band; plus `suggest --lands` #1 picks for batch 2),
a `#: tier:` prose sweep for decks whose quoted figures moved, CLAUDE.md rule + the
`docs/gotchas.md` long form, `check_all`, the full pytest suite, `make postedit`, commit.

## Sequence

### Batch 1 — three small report-only fixes (no score or floor can move)

1. **Builder stale check matches a legend's short name across different cards.**
   `scripts/builder.py` `_name_forms` adds the head before the comma ("Urza"), so a reason
   about Urza, Lord High Artificer was flagged stale when Urza, Lord Protector entered
   (6 false alarms in one round). Fix: drop the head form when another name the build
   knows (its cards plus its decks' cards) shares that head. Test with the three Urzas.
2. **The tempo line misses a one-turn steal and "can't block".** `deck._TEMPO_PATTERNS`
   has bounce, stun and tap. Add `steal` ("gain control of target creature … until end of
   turn") and `can't block` ("target creature can't block"). Grilka and There and Back
   Again's chapter I read tempo 0. Tempo counts only cards with no interaction role, so a
   permanent steal stays interaction. Measure the roster's tempo deltas; report-only.
3. **The instant-speed count ignores granted flash.** `deck.interaction_profile` counts an
   Instant, Flash or a Counter. Add a disclosure: when the deck runs a card granting flash
   to a class ("cast artifact spells as though they had flash": Gandalf the White,
   Vedalken Orrery-shape), print how many sorcery-speed pieces it reaches, e.g.
   "1 instant-speed (+6 with Gandalf the White in play)". Never folded into the count.

### Batch 2 — land recommender: how fast a fetch delivers (ranking change, roster-wide)

`wishlist._land_value` treats every fetch as "never untapped", so Prismatic Vista (basic
arrives untapped) and Terramorphic Expanse (tapped) both score 10.3 in deck 110, and
colourless lands that fetch a TAPPED basic for {1} later (Promising Vein, Shire Terrace)
score above Fiery Islet. Classify delivery from the search clause: untapped (Vista;
Fabled Passage's "untap if you control four or more lands" as partial), tapped now
(Evolving Wilds), delayed ({1} + sacrifice + tapped basic). Untapped earns the premium,
delayed takes a small discount. Measure first: how many decks' #1 land pick changes, and
read every changed #1 before landing. Report the counts in the G-37 rule.

### Batch 3 — card-advantage under-counts (counts go UP)

Four shapes, each measured on the pool before landing: Deep Space 9's upkeep "put all
permanent cards exiled this way onto the battlefield"; Narset, Enlightened Exile's cast
of a copy from a graveyard; Improvisation Capstone's Paradigm recast; Support Skyforge's
"draft a card" on attack (a spellbook card to hand; exclude a draft behind a discard
cost, as Experimental Pilot's is). Expect floors to move only upward.

**Two interaction holes (owner, 2026-11-30), counts go UP, so they ride this batch:**
- **Putting an opponent's permanent into their library is interaction.** Measured on the
  pool: 21 of 31 opponent-targeted tuck texts already count; the misses are a family
  disagreement (G-67), not a policy gap: "put target spell or nonland permanent INTO its
  owner's library" (Commit // Memory, Lost to Legend), "its owner shuffles it into their
  library" (Unravel the Aether), "put target attacking or blocking creature on top of its
  owner's library" (Azorius Charm, Warrant // Warden), "on the bottom" for an enchantment
  (Mystic Repeal). Exclude a graveyard CARD tucked (Keeper of the Cadence) and a card
  tucking ITSELF (Living Library, Lembas, Inferno Hellion's self-shuffle).
- **Stun counters graded by how many.** One stun counter stops one untap step, so N
  counters keep a tapped creature down for N of its turns. Pool distribution: 1 counter
  60 cards, 2 counters 8, 3 counters 6, X 3. Proposal: 3+ (and X, which scales) counts as
  interaction; 1–2 stays tempo. A three-turn lockdown in a 25-life one-on-one game is
  most of the midgame, close to a temporary exile, which stays removal. Measure the
  roster move before landing; Freeze in Place, Stall Out, Impede Momentum and
  Procrastinate are the expected movers.

### Batch 4 — over-counts, plus a removal-permanence split (owner sign-off if any floor moves)

Over-counts (counts go DOWN): Jeskai Ascendancy's "you may draw a card. If you do,
discard a card" counted as card advantage (a loot; check why `_LOOT_RE` misses the
if-you-do form), and removal reachable only through a planeswalker's ultimate emblem
(Chandra, Spark Hunter's −7). Measure each; any tier floor moving DOWN goes to the owner
before it lands, as the 2026-10-07 bounce move did (G-25).

**Temporary exile STAYS removal (owner's call, 2026-11-30).** The Eternal Wanderer's +1
returns the card at the next end step, but whether any removal sticks depends on the
opponent's answers: a destroyed creature can be reanimated, an exile-until-leaves comes
back when its source is removed. So the nuance is reported, not re-graded: add a
PERMANENCE split to `interaction_profile` (report-only, beside speed and noncreature
answers): permanent exile · into the library (bottom or shuffled: as good as exile; on TOP: back on
their next draw, the weakest) · destroy/damage/sacrifice (to the graveyard, so recursion can
undo it) · exile until a permanent leaves (undone by removing that permanent) · temporary
(returns on a set turn). Deck 110 is the worked case: most of its removal is
until-leaves, which is why Inspirit's hexproof and indestructible matter. Never a
`tier_band` term. Measure the split's precision on the roster before landing.

### Batch 5 — removal-multiplier disclosure (report-only)

Nothing reports what multiplies a deck's enters-trigger removal. Add a line beside the
interaction count in `stats` / `tier`: the interaction pieces with an enters trigger, and
the cards that repeat it (artifact-entering trigger doublers like Gandalf; token copies on
entering like Ultron; artifact-spell copiers like Iron Man, Bleeding Edge and Mendicant
Core; enter-as-a-copy like Dominion Saboteur; artifact recursion like Salvation Engine).
Reuse the doubler primitives (`doubler_best`) rather than a new pattern set. Never a
`tier_band` term. After batch 4, so the interaction set it reads is settled.

### Batch 6 — "does two jobs" and "fills a gap" in the removal recommender

`suggest --interaction` ranks removal without asking whether it also feeds the deck's
engine. Add an `Also` column naming what else a pick does here (noncreature spell for a
cast-trigger deck, artifact or Vehicle type, an enters trigger the deck can multiply,
from batch 5's primitives). Column first; an opt-in sort only if the column proves useful.
Not a score change in the default ranking.

**Interaction MIX, folded in (owner, 2026-12-01).** The profile warns only at the extremes
(zero instant-speed, zero noncreature answers), and `suggest --interaction` never reads it,
so a creature-only suite is recommended more creature removal. Two parts, both report-only:
- **Mix flag in `stats`:** widen the noncreature warning from "zero" to "80%+ creature-only
  OR at most one noncreature answer" (measured 2026-12-01: 10 and 9 of the 139 decks with 5+
  pieces), and print artifact / enchantment / planeswalker answer counts SEPARATELY, so
  artifact-only coverage stops reading as covered. Sweepers, counters and "removes for good"
  stay COUNTS, never warnings: as flags they fire on 70, 94 and 89 of 139 (the G-07 shape),
  and whether a deck wants them is its plan's call.
- **Gap-aware recommender:** the same column names which of THIS deck's gaps a pick fills
  ("fills: noncreature · instant · exile"), read from the deck's own profile; an opt-in
  `--sort gap`. Re-measure the flag's precision at this caller (G-40) before landing.

## Decisions (owner, 2026-11-30)

- Batch 2: the full untapped premium for a fetch whose basic arrives untapped
  (Prismatic Vista), HALF for one untapped only with four or more lands (Fabled Passage),
  none for one whose basic arrives tapped, and a small discount for a delayed fetch.
- Batch 4: temporary exile stays removal; the permanence split reports the nuance. Deck 48's
  floor moving A→B (Chandra, Spark Hunter's emblem) approved before it landed.
- Batch 3: library tuck is interaction; 3+ stun counters (and X) are interaction, 1–2 stay
  tempo; single-target bounce stays tempo.
