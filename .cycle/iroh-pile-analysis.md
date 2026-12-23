<!-- status: DRAFTED deck=124 since=2026-12-22 -->
# Iroh pile — analysis (TEMPORARY working doc)

**Status: DRAFTED as deck 124 (Iroh — Curriculum) on 2026-12-22, after a whole-pool search (§6); board at https://claude.ai/artifact/Hmz7MseBnDSEmrMJD345iz.** A pile-first board for a NEW Historic Brawl deck: commander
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

- **E1 — An X in a NON-Lesson card survives the Iroh recast; an X in a Lesson does not.** The
  non-Lesson flashback cost is the printed mana cost, X included (Roku's Mastery, Storm King's
  Thunder, Frantic Confrontation). A Lesson's flashback is a flat {1}, so X = 0 (Fractal
  Summoning's recast makes a dead 0/0). First drafted F1 as "X spells recast at X=0" for both.
- **E2 — Scotty's "beam me up" is instants and sorceries only, and costs returning another
  creature to hand.** First graded as recasting creatures too; corrected after reading the
  reminder text the batch pull had stripped. Lesson: the pull strips parentheticals, so read the
  reminder text of any keyword the deck leans on.
- **E3 — Paradigm cards exile themselves, so Iroh never recasts them** (Echocasting Symposium,
  Germination Practicum, Improvisation Capstone). Their free copy each turn is the payoff instead.
- **E4 — Cards that move your spells to EXILE fight the commander** (Goliath Daydreamer). An
  Adventure half also goes to exile, so Gleam of Death / Seek Thrills / Storm Reading are never
  Iroh targets; they are graded on the mill or draw they do once.

## 3. Cross-batch observations

- **The pile is creature-heavy and spell-light.** 80 creatures, 41 instants/sorceries (21
  Lessons). The ★★/★★★ cards hold only 22 instants/sorceries — under F5's ~35. The engine needs
  MORE spells than this pile carries.
- **The collection already holds the missing spells, in deck 54.** Deck 54 (same commander,
  60-card Standard) runs Accumulate Wisdom, Redirect Lightning, Clash of the Eikons, Ashling's
  Command, Inspiring Call, Elemental Teachings, Earthbending Lesson and Applied Geometry, none of
  them in this pile. They are the first outside adds to consider in /draft-deck (shared
  collection — running them in both decks costs nothing).
- **Three layers make the deck:** (1) ramp to six (Rattleclaw, Herbalist, Paradigm Shifter,
  Tempest Trapper, Cycle of Renewal, Shared Roots); (2) cost reducers that make Lesson recasts
  FREE (Bilbo, Doc Aurlock, Uncle Iroh, Case of the Ransacked Lab, Archmage of Runes, Haughty
  Djinn, Melek, Longshot); (3) per-spell payoffs that count flashback casts (Talrand, Geist of
  Regret, Nico Minoru, Ashling, Gandalf, Indris, Spider-Verse, Thousand-Year Storm, Longshot).
- **Iroh is the only engine (F4); Scotty is the only backup** that recasts instants and
  sorceries. Protection: Octopus Form, Origin of Metalbending, Temur Charm, It'll Quench Ya!.
- **No variant signal strong enough to split.** The firebending/combat cluster (Avatar Roku,
  Radha, Savage Ventmaw, Sozin's Comet, Zuko) was rejected for one reason — it wants creatures
  attacking — and deck 54b already explores that axis in Standard.

## 4. Running verdicts

Legend: ★★★ take · ★★ strong · ★ real · ◇ situational · △ marginal · ✗ out. Per-card reasons
live in the Builder project, not here.

## 5. Consolidated plan (live)

**Candidate list: 62 nonland from the pile + 37 lands (manabase built in /draft-deck from
owned Temur lands; White Lotus Hideout, The Mystical Archive and Fire Nation Palace from the
pile).** Spells count is the weak point: 25 instants/sorceries here, so /draft-deck should swap
in deck 54's spells (§3) for the weakest creatures below.

- **Lessons (14):** Combustion Technique, Firebending Lesson, Iroh's Demonstration, Overwhelming
  Victory, Whirlwind Technique, Zuko's Exile, Boomerang Basics, Cycle of Renewal, Energybending,
  Improvisation Capstone, Octopus Form, Origin of Metalbending, Shared Roots, Teachings of the
  Archaics.
- **Other instants/sorceries (11):** Mystical Tutor, Mythos of Illuna, Roku's Mastery, Storm
  King's Thunder, Temur Charm, Violent Outburst, Volcanic Torrent, Genesis Ultimatum, It'll Quench
  Ya!, Seismic Sense, True Ancestry. (Chatterstorm is the next one in.)
- **Engines (11):** Case of the Ransacked Lab, Chakra Meditation, Song of Creation, Spider-Verse,
  Thousand-Year Storm, Ral, Crackling Wit, Jace Reawakened, Pyromancer's Goggles, Stormchaser's
  Talent, Keranos, God of Storms.
- **Ramp creatures (4):** Rattleclaw Mystic, Hermitic Herbalist, Paradigm Shifter, Tempest
  Trapper.
- **Cost reducers (7):** Bilbo, Thief in the Night; Doc Aurlock; Uncle Iroh; Haughty Djinn;
  Melek; Longshot; Archmage of Runes.
- **Payoffs (8):** Talrand, Geist of Regret, Nico Minoru, Ashling, Gandalf the Grey, Indris,
  Spider-Man 2099, Rootha.
- **Card flow (7):** Bruce Banner, Guru Pathik, Loot, Sokka, Toph, Scotty, Ojer Pakpatiq. Ojer's
  back face is a land, so it doubles as the 38th land.

**First trims if outside spells come in:** Ojer Pakpatiq, Guru Pathik, Loot, Rootha, Seismic
Sense, Genesis Ultimatum (GGUUURR), Pyromancer's Goggles.

**Benched ★★ (cut for curve):** Prismari, Zaffai, Quandrix (6–7 mana), Storm of Saruman (a
fifth copy engine), Storm Skreelix, Glamdring Foe-hammer, Gran-Gran (needs to tap).

**Protect list (the ranking can't see these):** Case of the Ransacked Lab, Bilbo, Doc Aurlock,
Uncle Iroh (each makes Lesson recasts free — a cost reducer reads as a do-nothing body);
Spider-Verse, Geist of Regret, Nico Minoru (their value is the Iroh flashback, which no tool
models); Scotty (the only backup engine).

## 6. Outside search and draft (2026-12-22)

Deck 124 took 29 nonland cards that were not in the pile; each one, and the benched finds, has
a reason on the board. What the search changed against §5:

- **Spell count** went from 25 to 33 instants/sorceries, mostly high-MV Lessons (F1) and
  looting that bins them.
- **Lier** replaced Scotty as the backup engine. Lier makes spells uncounterable, so the
  counterspells came out.
- **Payoffs that count graveyard casts** (Kishla Skimmer, Neerdiv, Birgi, Storm-Kiln Artist)
  replaced most of the card-flow creatures. Birgi reads as "tangential" in `screen`: no tag
  carries "whenever you cast a spell".
- **Rite of the Dragoncaller** is the finisher; Melek and Gandalf the Grey are the first two out.

## 7. Owner's marks, round 1 (2026-12-23)

4 adds, 4 cuts and 29 benched. Re-read against the drafted list: 6 up, 7 down, 20 hold (each
reason on the board says which). APPLIED 2026-12-23, Imoti included: Mountain → Fire Nation Palace,
Jeska's Will → Mizzix's Mastery, Past in Flames → Archmage Emeritus, Splatter Technique →
Mythos of Illuna, Ral → Rootha; optional Delighted Halfling → Imoti.

- **Paradigm Shifter and Tempest Trapper cannot pay for Iroh** (spells-only mana), so the
  ramp that can is only seven cheap pieces. Simulated P(Iroh by turn 5): 37% now, 25% if Birds,
  Halfling and Signet all go for the marked adds, 37% with the proposed five swaps, 33% with Imoti too.
- **Groups that raise a grade:** big-Lesson payoffs (Rootha, Imoti: MV ignores the {1} paid);
  Mastery + early discard; Mythos + nonlegendary engines; red combat mana (Palace, Roku, Ashling).
