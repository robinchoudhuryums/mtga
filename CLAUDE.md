# CLAUDE.md — MTG Arena Card Library

A structured record of Robin's MTG Arena collection plus Python tooling to
enrich, search, analyze, and build decks against it. See `README.md` for user
docs. This file is the source of truth for the workflow commands in
`.claude/commands/`.

## Player Profile

- **Deck-building style: creative-leaning.** Robin values inventive / entertaining
  / flavorful play over squeezing out the last few points of win-rate — happy to
  run a functional-but-spicy card over a "correct" staple. `/tune-deck` reads this
  by default (protect signature/spice cards, reserve a fun budget, keep flavorful
  picks unless the power gap is large); override per run with `competitive` /
  `balanced` in the args. Still always report the by-the-numbers pick — the
  preference shifts recommendations, not honesty.
- **BUILD THE OPTIMAL LIST. Do NOT gate a card on whether it is owned, and do not
  budget the build against the wildcards on hand.** Wildcard balances change constantly
  and the owned/unowned data in this repo is often stale, so "you only have 10 rares" is
  a fact about last week, not about the deck. A card that is objectively better belongs in
  the list whether or not you own it. This was a REAL failure mode, not a hypothetical:
  deck 53 was reported as "over budget — 12 rares against 10 held" as though that were a
  design verdict, and cheaper OWNED removal was picked over better unowned removal in all
  three of decks 52/52a/53. **What stays:** report the craft cost as INFORMATION at the
  end (it is useful for sequencing), keep decks WIP/aspirational so `check` tracks the
  gap, and keep flagging ROTATION — a card leaving Standard is a legality fact about the
  deck's future, not a resource constraint, and those are different questions. **And the
  2026-08-27 sharpening: current WILDCARD BALANCES are out of scope for tuning entirely —
  never ask about them, never weigh them, never build a stamp for them; factor them in
  ONLY when Robin raises them in that conversation.** (A balance-stamp tool was proposed
  and declined for exactly this reason: any recorded balance invites the gating this
  paragraph exists to prevent.)

## Key Design Decisions

- **`Color(s)` is color IDENTITY, not mana cost.** For anything mana-related
  (castability, hybrids, pip counts) use `card-mana.csv` / `deck.py mana`
  (hybrid-aware). Never infer mana requirements from `Color(s)`.
- **Parse a `Color(s)` cell with `lib.card_colors()`, never inline.** The naive
  `{ch for ch in s.upper() if ch in "WUBRG"}` reads the literal string `"Colorless"`
  as `{R}` (the word contains an R), so a colorless card was mis-routed as red by
  `suggest`/`suggest-homes`/fingerprints; a `.replace(" ", "")` variant kept the `/`
  and broke gold cards (audit F1/F2). `card_colors()` handles both — route every new
  color-parse site through it, and a `--color`-style FILTER through
  `lib.color_matches()` (set semantics both sides): a substring test is the same trap
  as a filter — `"r" in "colorless"`, so `--color R` matched every Colorless card in
  query/pool/wishlist at once (BS-10). `scripts/check_colors.py` (a hard `check_all`
  gate, like `check_rankings`) locks both in: a colorless card must not read as
  colored, a static AST scan fails the build if any script re-implements the naive
  `{x for x in … if x in "WUBRG"}` idiom — the gap that once let the bug regress into
  `wishlist.py`/`app.py` undetected — and a second scan fails any `in` test whose
  container is a raw `Color(s)` cell, the substring shape the first scan could not see.
  **The `--type` filter is the same trap one column over** (BS11-39): `"elf" in "Shapeshifter"`,
  so pool/query/wishlist routed every `--type` through `lib.type_matches()` (whole word).
- **Write canonical files through `lib.atomic_write()` (+ `lib.backup_path()`).**
  Every mutation of `card-library.csv` / `card-mana.csv` / `card-pool.csv` /
  `card-wishlist.csv` goes temp-file → timestamped `.bak` → atomic `os.replace`, so
  an interrupted or empty-result write can't truncate the source of truth (audit
  F3/F5). `.bak` names come from one collision-free, sort-safe helper so "newest"
  is unambiguous (audit F22); readers that need the latest (e.g. `app.py revert`)
  **must use `lib.latest_backup()`, which selects on the CREATION stamp in the name —
  never on mtime.** Backups are made with `shutil.copy2`, which copies the SOURCE's
  mtime, so a `.bak`'s mtime is when its *contents* were written, not when the backup
  was taken; the two orders diverge as soon as anything restores an old file, and a
  revert→save→revert then restored the state the first revert had discarded
  (broad-scan F-04). Pass `backup=False` only when writing a scratch temp the caller
  promotes itself.
- **`card-library.csv` is the owned inventory** and stays compatible with the
  companion Google Sheet (fixed 8-column header). Derived/reference data lives
  in separate files (`card-mana.csv`, `card-pool.csv`) so the CSV isn't polluted.
- **NEVER point a library writer at a derived CSV.** `lib.write_rows` emits exactly
  the canonical 8 LIBRARY columns, so running `tag_synergies.py` or `enrich.py`
  against `card-pool.csv` (both take a `path` argument, and this file used to tell
  you to re-tag the pool that way) silently rewrote it with the library header —
  destroying `Rarity` / `Legalities` / `Released` and breaking every format filter,
  rotation flag and wildcard price, with `check_all` still green because INV-03 only
  checked that the file EXISTED (audit F-02). Both CLIs now refuse a non-library
  target up front via `lib.csv_schema_error()`, `write_rows` raises `lib.WrongSchema`
  as the backstop, and INV-03 verifies each derived file still carries its own
  columns. **The MIRROR is guarded too**: `build_pool.py` / `build_mana.py` /
  `parse_matches.py` refuse an `--out` that already holds a different schema, before any
  network work — `build_pool.py --out card-library.csv` would otherwise overwrite the
  inventory with the pool header, and the shrink guard reads 15.9k-rows-over-2k as
  GROWTH. `query.py --csv` refuses a derived path for the same reason on the READ side.
  **To refresh a derived file, use its own builder** — `build_pool.py --all`
  re-derives pool `Synergies` through the same `tags_for()`; `build_mana.py` rebuilds
  costs/keywords. A new writer for a differently-shaped CSV needs its own
  `atomic_write` + `DictWriter` on that file's real fieldnames (see
  `reconcile_crafts._bak_write`), never `write_rows`.
- **Deck-dump imports undercount quantities** (each line is a lower bound). True
  up owned counts by reconciling from a built deck: `import_arena.py <deck>
  --skip-basics`. **The authoritative fix is `import_collection.py`** — a tracker's
  full-collection CSV IS the truth, so it sets counts EXACTLY, including DOWN, which no
  other tool here can do (`import_arena` takes `max()` by construction and can never
  learn you own fewer). Five tools write owned-card data and they disagree about what a
  quantity MEANS — lower bound vs authoritative — so route through **`/ingest`** rather
  than picking one by hand; choosing wrong either undercounts the collection or
  overwrites it.
- **Basic lands are not in the collection** (unlimited in Arena). `deck.py`
  treats them as unlimited; every ingest writer skips them — `import_arena` by DEFAULT
  since BS11-28 (`--include-basics` opts in; `--skip-basics` is still accepted).
- **Owned copies are fungible across printings.** For buildability, `deck.py`
  and `pool.py` both sum a card's `Quantity Owned` across every printing (a card
  owned 1× in two sets counts as 2) — never count a single printing in isolation.
  The pool-facing ownership joins (`pool.py`, `deck.py suggest`) fall back to a
  DFC's **front** face, since the pool keys the full `Front // Back` name but the
  library MOSTLY stores the front — else an owned DFC would read as `craft` (audit F6).
  Route every such join through `lib.owned_qty` (front-face aware); `check_dfc.py`
  hard-gates this (behavioral anchor + a static scan for raw lookups that bypass it).
  **"MOSTLY" is load-bearing — the library holds BOTH spellings, and this file claimed
  otherwise (BS6-01).** Eight rows are stored under the full name (the DSK Rooms + two
  DFCs), so the fallback only ran one way: `owned_qty` resolves full → front, nothing
  resolved front → full, and `deck.owned` answered **"NOT IN LIBRARY" for an owned
  card** — the exact string G-10 sends you to `reconcile_crafts.py` about. Both gates
  were blind: `check_agreement`'s ownership pair got the same wrong 0 from both sides,
  and `check_dfc`'s completeness scan walks only **card-pool.csv** builders while every
  ownership index reads card-library.csv. **All four library-side builders now alias
  through `lib.alias_front`** (`deck.load_collection`, `pool.owned_counts`,
  `card._owned_index`, `wishlist.owned_index`). `reconcile_crafts` and
  `import_collection` had each worked around this locally for years: when two writers
  route around a documented rule, the RULE is the thing that is wrong.
  **`card.py` belongs in that list too, and was the violation**: it read `Quantity Owned`
  off the FIRST matching row, so every card owned in two sets under-reported (Rugged
  Highlands showed 1 against a real 3) — on the surface G-01 makes the mandated
  pre-grading read. The gate could not see it: its scan looks for a lookup on an
  ownership INDEX, and this was a per-row column read, which is a different shape.
- **Decks share the collection — a card is NOT consumed by a deck.** In MTG Arena
  the whole collection is available to every deck at once, so one owned copy can
  sit in any number of decks *simultaneously*; owning N copies lets each deck run
  up to N (and up to the format limit) with no competition between decks. The
  buildability check already models this correctly — it compares *each* deck's
  required quantity against total owned, independently, so a card in 5 decks
  never needs 5× copies. When recommending swaps, therefore, never frame decks as
  competing for a card, tell the user to "pick" one home, or "split" copies across
  decks: the same copy can go everywhere it fits. (Recurring misread in past
  sessions — the only real question per deck is "do I want it here," not "can I
  spare a copy.") Turn this into a *proactive* habit: when a crafted card earns a
  slot in more than one deck, offer to slot it into **all** of them (Elspeth in
  both Knight's Edge and Avengers; Wan Shi Tong in both Bloodbending and Drawn
  Conclusions) rather than asking the user to choose a single home.

## Competitive Tiering (the rubric)

The `#: tier:` letter drives a lot of downstream judgment (audit sort, dashboard
pills, which decks get tuned, how I weigh a swap), so it must be **defensible, not
vibes**. Grade against this rubric — bands over the *measurable* quality vector
(`deck.py quality` / `deck_quality_vector`: interaction · card-advantage ·
castability · curve · central-theme density), with the intangibles moving a deck
*within* a band.

- **Tier rates the LIST's competitive power, not whether you own it.** Build-state
  is tracked separately (`check`/`audit`); an aspirational unbuilt list is graded
  on its merits **provided it's legal and a real 60** (that's a purpose of variant
  decks — a fully-owned playable version plus an aspirational variant, each tiered
  on its own list; an incomplete/illegal pile isn't gradeable). **Never auto-write a
  tier letter** — it's a human competitive judgment (design constraint).
- **The measurable FLOOR** (`deck.py tier <id>` → "metrics floor", via
  `tier_band`): interaction + card-advantage = the resilience axis. Roughly:
  **A-floor** interaction ≥7 and (interaction+card-adv) ≥11; **B-floor** interaction
  ≥4 and sum ≥7; **C-floor** sum ≥2; **D** below that; any uncastable stray caps at
  C. **The numbers live in ONE table, `deck.TIER_FLOOR_REQ`, and were RE-DERIVED from
  the roster distribution on 2026-09-02 (BS8-06)**: the original (5, 7)/(3, 4) had been
  outgrown as the role patterns widened — with a median interaction of 8 the floor read
  A for 104 of 117 decks and C/D for none, so the ≥2-band guard could only fire on an S
  claim, the under-grade nudge fired on every claimed B, `tier --to A` answered "already
  meets" for 90% of the roster, and every "0 tier floors moved" measurement in the
  pattern-widening commits was guaranteed by the saturation, not by conservatism. A ≈
  the roster median on both axes, B ≈ its 10th percentile. `check_all` now warns when
  one band holds more than 85% of the roster (`tier_floor_spread`) — that warning is a
  reason to re-derive the table, never a deck defect; `check_tier` pins the SHAPE and
  reads the same table. The floor is blind to raw card power / bombs / meta (an idf+role
  model can't see those), so it **under-rates by design.** An uncastable stray CAPS the floor at C
  rather than SETTING it, so a dead card can no longer RAISE a D-floor deck, and a card
  the deck's `#: uncastable-ok:` header declares intentional is not counted at all.
- **A GOOD DECK CAN SIT AT A LOW FLOOR, AND THAT IS THE MODEL WORKING (investigated 2026-09-03, prompted by deck 78 playing above its B).** The floor reads TWO of the eleven terms `deck_quality_vector` produces; **21 of deck 78's 36 nonland cards contribute nothing to it** — 11 payoff/engine plus 10 with no role at all, Doubling Season / Starfield Vocalist / Katara among them, i.e. the entire trigger-doubling thesis. That is not deck-78-specific: the roster's MEDIAN deck has 71% of its nonland cards invisible to the floor (78 is 75%, rank 42 of 115). **A payoff-density term was simulated and DECLINED**: +1 per 4 payoff cards capped at +3 moved 16 decks, cut the C band 9→1 and pushed A to 62% — re-starting the saturation BS8-06 had just fixed — **and left deck 78 at B anyway.** So the answer to "does a well-playing deck mean the rubric is wrong" is no on both halves: the intended remedy is the human letter, which the rubric already lets sit ONE band above the floor. Three things say leave the table alone: the spread is healthy (A 114 / B 44 / C 2, re-measured 2026-12-28; the C band, empty since deck 73 left it, refilled on 2026-10-07 when single-target bounce moved from interaction to the report-only tempo line and took decks 22, 22-standard-brawl, 67 and 68 there — top band 71% against the 85% alarm, after the 2026-11-05 power-only-shrink fix took decks 34 and 96 to B; the 2026-09-22 plan-header pass moved four decks A→B and widened it further, and the 2026-09-29 per-60 scaling moved one more, the 100-card 78-brawl, which a removal add took back to A on 2026-09-30, and deck 55, whose 2026-10-01 swaps raised its curve and moved it A→B until a card-advantage add and a 25th land took it back to A the same day), the record cannot arbitrate (**79 matches, and int+ca correlates with winning at r = −0.03**; nothing clears the ±0.22 noise band, so this is not evidence the floor is wrong, it is evidence the sample sees nothing), and deck 78's 5-2 is one win above the 54% pooled baseline at n=7 against a 20-match floor. **Re-derive the table when `tier_floor_spread` says so; do not re-derive it because a deck outperformed its letter.**
- **The floor is ARCHETYPE-aware** (#4): an aggro deck closes on a fast clock, not an
  interaction suite, so for an **aggro** plan a bounded `_clock_score` (low curve +
  cheap threats + reach, 0–7) SUBSTITUTES for the interaction the resilience floor
  demands — a fast burn deck isn't floored at C for light removal. Every other plan
  (midrange / control / combo) keeps the exact interaction+card-advantage floor
  (clock 0), so nothing else regrades. The plan comes from an explicit **`#: plan:
  aggro|control|combo|midrange`** header, else keywords in `#: archetype:`, else a
  strict metric inference (default midrange). `deck.py tier` prints the plan + clock.
  **`#: plan:` IS A GRADING INPUT, NOT A LABEL, so a wrong one silently BUYS a band.**
  Deck 56a carried `aggro` while its own `#: archetype:` prose called it "slower, bigger,
  board-independent"; the aggro path substituted a clock score (4/7) for the interaction
  it lacked and floated the floor to A. Corrected to `midrange` 2026-08-09 the floor read
  B and the letter followed it down. Nothing flags this — the guard compares the letter
  to the floor, and the floor is what the wrong plan moved. **When the plan header and
  the archetype prose disagree, the prose is usually the honest one**; check them against
  each other whenever a deck's letter looks generous, and re-check after a pivot, since
  a draft-time change of plan does not rewrite the header.
- **A 100-CARD BRAWL DECK IS GRADED PER 60 (2026-09-29).** Interaction and card advantage
  are COUNTS and `TIER_FLOOR_REQ` was derived from 60-card decks, so an unscaled 100-card
  list clears A on size alone: 78-brawl read A on interaction 11, about 6.6 per 60.
  For a `BIG_DECK_FORMATS` deck over 60 cards, `floor_requirements` scales the table by
  size / 60 and rounds UP (A at 100 cards needs 12 and a sum of 19). It is the one reader
  of the table for both `tier_band` and `tier_gap`, so `tier --to` aims at the scaled gap.
  The same scale (`deck_floor_scale` → `_scale_count`) reaches `fit_strength`, `cuts`' short-axis
  and interaction notes, `audit`'s thin check and `mana`'s pip-source check (BS11-15).
  `tier` prints the scale and the per-60 density. **Keyed on the FORMAT, not the count** —
  a 61-card Standard deck and a 60-card Standard Brawl deck are unscaled. The bounded 0–7
  aggro clock is NOT scaled (it is a score, not a count). Roster diff: 1 of 116 decks moved,
  78-brawl A→B. **The needs model's interaction minimum scales the same way**
  (`deck_needs`, through the shared `_scale_count`: 5 per 60, 9 at 100 cards). It is a
  MINIMUM, not the A floor, so `suggest --interaction` printing "adequate (11 ≥ 9)" beside a
  `tier --to A` gap on the same axis is two different bars, not a contradiction; 0 decks
  flipped SHORT/adequate. **Castability is not legality in Brawl**: a card outside the
  commander's colour identity is illegal however payable it is (`{2}{R/W}{R/W}{R/W}` under a
  G/W/U commander), and every RECOMMENDER gated on castability alone — measured 2026-09-29,
  205 of 78-brawl's 435 `--lands` picks and 385 of its 8,054 `suggest` picks were
  illegal there. A "commander's color identity" land (Command Tower) produces the COMMANDER's colours in
  `mana`, `consistency` and the dashboard (`land_production(commander=)`, BS11-17), and since
  2026-12-28 in `deck_color_sources`, `_land_value` and so every pip warning and recommender.
  `commander_identity_lock` is now read by the shared gates
  (`_candidate_castability`'s `lock=`, `_filler_castable`, `suggest_lands`), so `suggest`,
  `--ramp/--interaction/--lands`, `screen`, `suggest-homes` and the `tier --to` fillers agree
  with `legal`; residual: `cross_deck_breadth`'s Decks count (variants collapse to their
  parent, so it barely moves). Two more Brawl facts the tools read now: Arena's Brawl queues give
  a FREE first mulligan, so `consistency` prints a within-two-sevens keepable figure and
  bases its land advice on it (with a 36–40 land norm at 100 cards); and **100-card Brawl
  does not rotate** (`format_rotates`), so every ⚠rot flag, `check`'s owned-rotation footer
  and `rotation <id>` are off for it — Standard Brawl still rotates with Standard. What
  stays a human read in a Brawl tune: the commander is a card you always have (taxed {2}
  per recast), singleton means redundancy is VIRTUAL copies only (G-46), and a game is 1v1
  at 25 life, a slightly longer clock than 20.
- **The bands (what the letter means):**
  - **S** — measurably A-floor AND a human call that it's top-meta capable: real
    bombs, a protection/interaction suite, proven to close fast. Rare.
  - **A** — A-floor (strong interaction + card advantage), coherent engine, tight
    curve, at most one clear weakness.
  - **B** — B-floor (moderate interaction) OR a single real gap (e.g. thin card
    advantage / reach), coherent but capped.
  - **C** — a hard cap: near-zero interaction, heavy singleton variance, or thin
    themes / castability strays.
  - **D** — incoherent, illegal, or no theme spine.
  A human letter **one band above the floor is fine** — that band credits the
  intangibles the metrics can't see. **Two-or-more bands above is indefensible or
  stale**, and that's the only thing the guard flags.
- **The guard** — `deck.py tier <id>` shows claimed-vs-floor and flags a mismatch
  (≥2 bands over) or a possibly-under-graded deck (claimed *below* the under-rating
  floor) — **unless the `#: tier:` prose argues for grading under it**, which the rubric
  permits. **That suppression spelled the RUBRIC's vocabulary while the roster writes its own**: on 2026-08-31 SEVEN of the ten decks still nagged argued the cap in the held-by idiom ("held at B by", "Residual cap:", "WHAT CAPS IT IS", a weakness COUNT against what a band allows) — a 70% false-positive rate on a standing warning, the G-07 saturation shape. Widened, and the **OVERRIDE is the load-bearing half**: the other three (7/19/23) argue the cap *and* defer the call ("RE-GRADE CANDIDATE", "pending the human call the flag asks for"), so a rationale that defers still gets the nudge. 10 flagged → 3, all seven flips one-directional, none the other way. A roster pass is a **soft, non-gating** `check_all` warning, so an
  inflated/stale letter can't hide. It never assigns — it says "re-grade this, or
  justify the bombs/meta in the `#: tier:` rationale." **Run it after any deck edit**
  (the `/apply-changes` skill does) so a tune that moves the metrics re-grounds the
  letter. The floor makes the *floor* bulletproof; S-vs-A still needs your judgment.
- **Climbing a tier** — `deck.py tier <id> --to A` prints the exact measurable gap
  to a target band's floor ("+3 interaction"), then the owned (0-wildcard) on-color
  cards **and** the unowned craft targets that fill the short axis, so it doubles as
  a wildcard-spend planner. `/tune-deck` runs it so a tune aims at a concrete tier
  target. The tool does the arithmetic; the card *selection* stays a human call
  (protect signature/spice). Compare a deck's past versions with `deck.py history
  <id>` (its git changelog) + `deck.py quality <id> --at <ref>` (re-scores a past
  list's vector against now) — change history lives in git, not an in-file log.

## Common Gotchas

Each rule below carries an anchor like `[G-nn]`. **The reasoning, the measurements and
the incident that produced it live in `docs/gotchas.md` under that anchor** — nothing was
deleted in the split, and the history is why these rules are trusted. Read the long form
before you decide a rule looks arbitrary and simplify it away, or when you are working
directly on the subsystem it governs. `scripts/check_docs.py` gates the link in both
directions.

**A rule here has a budget: 300 WORDS, enforced by `check_docs.WORD_CAP`.** Over that and
the evidence has moved back in — keep the rule and any live residual here, put the incident
and the measurements in the `docs/gotchas.md` section. The cap counts WORDS because it
counted LINES until 2026-09-17, which is a property of the FORMATTING that a bullet evades
simply by not wrapping: the four longest rules in this file all passed a 15-line cap and two
of them sat on a SINGLE line. 300 sits above p90 of the rule distribution, so it targets
outliers rather than churning ordinary rules. **This file is loaded EVERY session and
`docs/gotchas.md` is opt-in** — that asymmetry, not the total word count, is what the budget
is protecting.

- **Inspect one card with `card.py <name>`, never a truncated slice.** It prints the
  complete oracle text plus mana cost, **format legality**, owned quantity and which
  decks run it. Run it before grading or recommending ANY card in chat — "it's in the
  pool" is NOT "it's Standard-legal". **In code, never slice a card's text to grade,
  classify or rank it**; `load_card_data()` is the ONE name→card accessor, and it
  resolves library-first, so a library row with BLANK text would shadow a populated pool
  row. **Its key convention differs from every CSV reader here and fails SILENTLY:
  keys are LOWERCASED and the oracle field is `text`, not `Card Text`.** A sweep written
  as `load_card_data().get(name)["Card Text"]` matches nothing and returns a clean zero
  for every deck — which reads as a finding, not a bug. Cost a wrong "0 scry/surveil
  sources" answer for three decks in one pass. **Piping `card.py` through `head`/`sed`
  re-creates the partial read from the inside** — it happened while grading (2026-08);
  the closing `━━ end · <name> ━━` bar is the tell that you saw the whole card. [G-01]
- **A split / Room / Adventure card's stored cost covers BOTH halves — read the FRONT
  face.** **`lib.mana_value()` does NOT do this for you** — it sums whatever it is handed,
  and its docstring says to pass ONE face — so the call is `mana_value(front_face_cost(c))`.
  Better still, do not recompute at all: `load_mana` front-faces once, so **`entry[1]` is
  the answer and `entry[0]` is raw input**. A recompute from `entry[0]` has produced this
  bug THREE times — `card.py`'s combined MV (closed 2026-08-12), then `effective_avg_mv`
  and `cheat_cost_cards` (both closed 2026-09-15; the first printed a wrong avg MV beside
  the right one on **27 of 112 decks**, and because both figures are report-only no floor
  moved, no invariant broke and nothing flagged). `check_agreement`'s ninth pair,
  `_agree_avg_mv`, now holds the two figures together. A **MODAL DFC** is stored the same
  way — either face is castable from hand — but its Mana Value is the FRONT face's; a
  TRANSFORM DFC keeps one cost, since its back is reached by transforming, not by paying.
  **The one live residual: a deck that plays a split card mainly for its BACK half reads
  cheaper than it plays** — grade that one from the printed card. [G-02]
- **Don't judge a card by printed mana value or a single subtype.** Read the card TEXT
  (it is in the CSV): `stats` flags ◊/△ cost flexibility and functional roles, `tribes`
  reads oracle text for cross-type synergies. [G-03]
- **A `#~` flex line rots SILENTLY, and BOTH HALVES of it rot.** `swap --apply` retires
  only the lines its own swap invalidates and `--audit-rationale` never reads the flex
  block. **The `+In` half was unchecked until 2026-08-11** — deck 28 proposed adding a
  card it already ran, and `flex_staleness`' own docstring had encoded that gap as a rule.
  First sweep: **7 real, 1 false** — BASICS are exempt, being unlimited in Arena, so
  `+Island` proposes a 25th land rather than a duplicate. **FIGURES in `#~ note:` prose
  are swept too** (`note_figure_staleness`), and ONLY figures: a card name in a build log
  is legitimate (252 citations across 51 decks), while a bare present-tense number is a
  claim about the CURRENT list — deck 50 argued from "a 3.11 curve with 21 early drops"
  against a live 3.31/16. `deck.py flex <id>` and two soft `check_all` warnings surface
  all of it; sometimes the fix is to RETIRE the line, not retarget it. Advisory — a flex
  line is a human note, so nothing EDITS one; **`deck.py flex <id> --add "+Card | note"`
  WRITES a new one** (dry run without `--apply`, `.bak`; refuses a card the deck runs or one
  another `#~` line names — the `+In` rot, never written). A Builder bench lands there. [G-04]
- **A swap inherits the cut card's `# section` comment**, so the file then lies to the
  next reader. **Since 2026-10-20 placement is AUTOMATIC on an objective TYPE misfit**
  (owner's call): a land under `# Nonland` / `# Interaction`, a spell under `# Lands`
  (one you can also play as a land is at home there),
  moves verbatim to the ONE header that fits, and a land always goes to the deck's one land
  header; dry run and `--package` preview it. A ROLE misfit (K-12 heuristic) or an
  ambiguous target only WARNS, naming candidates. `--keep-section` opts out (with `--package` too); `--section
  "<header>"` overrides. Header claims are read from the HEAD only (before a dash or
  paren, every piece a known label), and a wrapped multi-line header is ONE section —
  read line by line, the first replay would have moved 73 lands out of their own section.
  Never hand-move a card line: it retypes the printing fields G-65 governs. [G-05]
- **Preview every swap with `deck.py swap <id> --cut A --add B`** — it prints the FULL
  oracle text of BOTH cards plus the deltas. **Always grade a cut from that text, never
  from a role or fit label, and grade it against THIS deck's engine**: a cost that reads
  as a drawback in isolation is often an upside in the matching deck (a sacrifice cost
  feeds your payoffs, a kicker unlocks a hidden mode, a symmetric wipe is a reset your
  reanimator rebuilds from). `--apply` writes a `.bak`, re-checks INV-04, bumps an
  existing line rather than duplicating it, and auto-retires flex lines the swap made
  stale. **It also reports an UNMET GATE on the add** (G-66/G-76) — `⚠ gate: <label> — 0 in
  this deck` — and the probe is built from the POST-CUT list, because the card being cut may
  be the only thing satisfying the add's gate; asking the pre-swap deck answers the wrong
  question. Measured DEFENSIVE when it landed (0 of 805 past adds). **A land swap prints the
  planner's checks** (`land_change_notes`, G-90): a basic search left short, a
  self-sacrificing land the deck rewards, an ability lost. **Two more since 2026-10-20:** in a Brawl/Commander deck an add outside the commander's colour
  identity is WARNED in the preview and REFUSED on `--apply` (the same lock and test as
  `legal`, before any write or ledger row); and **`swap <id> --undo`** reverses the deck's
  LAST swap — restores that swap's own backup, drops its ledger row — and refuses if
  anything else changed since. **`swap <id> --package "A=B" "C=D"`** previews a whole
  set as one change (combined vector, floor, legality, per-pair identity) and writes nothing;
  with `--apply` it then applies the pairs IN ORDER through the same single-swap code
  (2026-11-07). [G-06]
- **Triage the roster with `deck.py audit` before full-tuning it** — the cheap, offline
  funnel for "which decks actually need a tune", labelled ★ TUNE / craft / review / ok
  and sortable by `Tier`. It is a SHORTLIST SIGNAL: a flag says "look here", and a
  review/ok label is not a verdict on the deck. `review` counts only an off-color
  ABILITY, never a hybrid you pay on-color — counting every identity stray had saturated
  the flag to a measured 0% actionable rate. A stale `#: colors:` header inflates the
  `Cast` column. **`Pld` (matches played, from matches.csv) is REPORT-ONLY and stays so** —
  a COUNT, never a win rate, answering only "which decks are still untested"; it never
  reaches the verdict, and an all-`·` column says whether the RECORD is empty rather than
  letting that read as 99 untested decks. [G-07]
- **Stored decks drift from the real Arena decks** — the repo only updates when someone
  writes the file. `deck.py verify <id>` diffs a pasted export; **`deck.py sync` is the
  WRITE half**, matching one or many `Deck` blocks to their closest stored decks and
  rewriting the drifted ones. Dry-run by default; a block matching two variants nearly
  equally is reported LOW CONFIDENCE and skipped, and a paste under 75% of the stored
  deck's total is flagged **TRUNCATED** and skipped too — a partial paste is a strict
  SUBSET, so the shared-card floor alone read it as a full-confidence match and
  `--apply` would have rewritten the 60 down to the fragment (`--force` overrides,
  for a deliberate cut); an OVERSIZED paste (>125%) is skipped the same way, and a
  `Companion` block is a board like `Sideboard` (BS11-10/12). **The pool's `Legalities` keys are SCRYFALL's, and Scryfall's
  `brawl` is the 100-card format, ours too — so every legality/recommender surface reads
  the deck's format through `deck.pool_format_key` (60-card `Standard Brawl` → `standard`),
  never the raw string: until BS8-04 a Historic-only card
  passed `legal` in 3-standard-brawl and `suggest` on it returned 2,238 non-Standard picks.** `pool.py
  --legal` and the rotation views read it too since BS11-06/40, so `--legal brawl` is the
  100-card format, `--legal "standard brawl"` the 60-card one, and an unknown name is refused. [G-08]
- **`check` answers "do I own this deck"; `legal <id>` answers "is it a LEGAL deck"** —
  size, copy limit and each nonbasic's legality in the deck's `#: format:`, format-aware
  for Alchemy and Brawl (a Brawl deck also validates `#: commander:`, every card's colour
  identity, basics too, and its EXACT size); a card's own copy-limit text wins.
  **THE BRAWL NAMES ARE ARENA'S since 2026-12-27** (older notes read
  inverted): 100 cards = `#: format: Brawl`, id `<core>-brawl`; 60 = `Standard Brawl`,
  `<core>-standard-brawl`. **The owner keeps only Standard and 100-card Brawl decks.** Never write "Historic Brawl" (now only an alias). A pool-absent card, or a BLANK legality cell (`check_all` counts
  them), is *unverified*, not illegal. `deck.py brawl` is
  the roster-wide counterpart. **`deck.py cuts <id>` ranks weakest-fit cards and is a
  SHORTLIST, not a GRADE** — it cannot see raw power or spice, and on a creature-heavy deck
  it is close to a coin flip. **Three fixes were pre-registered and REFUTED** (long form) —
  don't derive a fourth. Read the oracle text, preview with `swap`,
  and hard-protect signature cards via `#: protect:`. `cuts` prints the axis the deck is
  SHORT on and flags `⌁scales w/ <axis>`. REPORT-only. **A CARD WHOSE POWER OR EFFECT IS A
  COUNT is graded at its FLOOR by every model here, and `_deck_state_axis` is the flag that
  says so** (`_int_scaling` is its removal-only sibling). **The scope line is G-76's** —
  cards in your HAND, creatures in your PARTY, opponents, modes chosen and mana spent stay
  unflagged, since a deck-list count is not what those ask. Residual: one card (Lunar
  Insight, "different mana values AMONG …"). Stays REPORT-ONLY for the reason its
  `⚠ scales w/` sibling does: the axis is fuzzy, and a score change on a fuzzy signal is
  what this file keeps having to undo. [G-09]
- **"Not in library" for a card you own is the deck-dump undercount symptom.** Fastest
  fix: `reconcile_crafts.py <arena-export>` — it adds the library row, adds a blank
  `card-mana.csv` row so INV-02 always holds, drops the card from the wishlist, and
  stores a DFC under its FRONT name. Dry-run by default. **NEVER USE A CRAFT COST AS A
  REASON IN A CARD-QUALITY ARGUMENT.** Four counts were wrong in ONE 2026-08-09 session
  (Cosmogrand 1→2, Halana 1→2, Ruby absent→2, Castle Doom 2→3), each found only because
  the user noticed, and one of them ("the 3rd Castle Doom is a pending rare craft") had
  been load-bearing in a swap recommendation — the advice survived re-testing on merits,
  but it need not have. Report craft cost as INFORMATION at the end, per the Player
  Profile; when a decision leans on ownership, say so, because that is the premise most
  likely to be false. `import_collection.py` against a tracker export is the only tool
  that sets counts EXACTLY (including down) — run it before a wildcard-spending pass.
  **`check_all` reports that freshness since 2026-09-20** (`collection_freshness_soft`):
  `collection_stamp_note` had three states and three consumers, and the gate that runs
  EVERY session was not one — so five stale land counts made two decks read as needing NINE
  rare wildcards against a real ZERO, caught only because the user said so.
  **A script that WRITES and NARRATES must write first**: reporting before writing let
  `--apply | head -6` die on BrokenPipeError having printed success and written nothing
  (two batches lost 2026-08-18, invisible to `check_all`). Fixed and pinned. [G-10]
- **MTG Arena set codes can differ from Scryfall** (`DAR` = `DOM`). `enrich.py` maps the
  known ones in `SET_ALIASES` and leaves Collector # blank rather than writing one from
  an unconfirmed printing. **The two ingest writers re-key an Arena-only code** (DAR, Y24,
  Y25 — any code no pool or library row carries) onto the pool's printing through
  `import_arena.pool_remap`, so it lands on the row already owned (max, not a second row). [G-11]
- **WIP decks legitimately show "missing" cards** in `check_all.py` — craft targets not
  yet owned. Not a failure. [G-12]
- **Regenerate derived data with `make refresh` — never by hand.** The order is a real
  dependency graph and the Makefile is the ONE executable definition; it had been written
  out in eleven places, of which only one was right. Use `--merge`, never `--force`
  (which clobbers hand-curated tags). Getting it wrong is QUIET — a new set's pool cards
  rank with no cost and no keyword tags, and no invariant notices.
  `tests/test_verify_ingest.py` fails the build on a new prose copy of the recipe. [G-13]
- **All Scryfall access goes through `scripts/scryfall.py`**, a shared resilient client:
  an outage maps to `ScryfallUnavailable` so the interactive tools DEGRADE instead of
  crashing, and the rebuild scripts fail cleanly rather than writing a partial-blank file
  over good data. A new call that bypasses it will hit the same class of bug — a read
  TIMEOUT is not a `URLError`, `http.client.IncompleteRead` is not a `JSONDecodeError`,
  and `ssl.SSLError` subclasses `OSError` rather than `ConnectionError` (all three now in
  `_TRANSIENT`; the last two were escaping as tracebacks), and since BS11-25 so are
  `UnicodeDecodeError` (a non-UTF-8 proxy page) and any `http.client.HTTPException`.
  Needs `api.scryfall.com` +
  `*.scryfall.io` reachable.
  [G-14]
- **The optional editor (`scripts/app.py`) mutates `card-library.csv`** via validated
  writes plus a timestamped `.bak`, appends a `card-mana.csv` row when you add a card
  (INV-02), and edits deck files gated on the WHOLE of INV-04 — parse fidelity plus
  `printing_problems` and `malformed_deck_lines`, the two checks `check_all` runs; until
  BS8-19 only fidelity was checked, so an unknown `(SET)` saved green and the gate went
  red. The CSV save carries a content-hash `lib_token` like the deck save (BS8-18): a stale
  tab is refused with a 409, not silently written. Revert carries the same token (BS11-43:
  the newest `.bak` is whoever wrote last, so a stale page reverted a CLI import) and re-adds
  the mana rows a Remove pruned (BS11-44); Add stores Scryfall's set code and refuses one no
  pool printing carries (BS11-42, INV-01b); the token-less bare-list save is refused.
  Run `/refresh` after an app session so derived data catches up. [G-15]
- **`card-pool.csv` carries printed `Power`/`Toughness` — parse them with
  `lib.card_power()`**, which returns `None` for the `*`/`X` printings instead of
  inventing a number; note `card_power(0)` is a real 0, so neither the helper NOR ITS
  CALLERS can use `or` — `power_threshold_flags` carried `card_power(...) or -1` for a
  year inside the very function this rule documents, until BS4-32 (every X-creature is
  printed 0/0, so `or` silently unknowns the commonest real zero there is).
  `deck.py stats` flags a "power N+" payoff few of the deck's creatures meet, **scoped by
  `_POWER_SCOPE_MINE_RE` to clauses about creatures YOU control**: removal measures the
  opponent's board and "TOTAL power N" is a SUM, and counting your own bodies was wrong
  in 16 of 27 roster flags. The flag reads the gating trigger's TIMING from its own
  ability line: an ENTERS gate keeps the "a body that GROWS after it enters won't satisfy
  it" caveat, while an ATTACK-time gate says the printed count is a FLOOR, since pumped
  bodies DO satisfy those. The one-size caveat had been copied into a `#: tier:` block as
  a fabricated weakness and retracted the same day. Printed
  stats still under-state any gate a growing deck loosens — read the timing. [G-16]
- **`card-wishlist.csv` records Power PROVENANCE** in a `Power Source` column
  (`seed` / `hand` / `unknown`). `wishlist.power_is_seeded()` treats seed, unknown and
  blank as untrusted; set `hand` when you grade one. [G-17]
- **`build_pool.py --all` and `build_mana.py --pool` are the FULL-coverage scopes.** Both
  DEFAULT to something smaller, so a plain rebuild silently shrinks coverage back; both
  now refuse a >50% shrink (`--allow-shrink` to force). `build_mana.py` is also
  INCREMENTAL — it reuses already-resolved rows — and `build_pool.py` REUSES a pool built
  within the last week for the same query (99% of the old refresh cost was its 91
  paginated pages). Skipping it is correct, not just fast: the pool is independent of what
  you OWN, so an ingest cannot change it; what goes stale is `Legalities` and a new set. **But a TAG-PATTERN edit also stales it**, which the reuse could not see: the
  stamp records a content hash of what `tags_for` depends on — `tag_synergies.py`'s BYTES
  plus the VALUE of `deck.ENGINE_THEMES` (BS2-23; BS4-37 hashed all of deck.py, BS5-06
  narrowed it back because that staled the pool every cycle) — and a mismatch defeats it. An ABSENT hash means UNKNOWN and rebuilds ONCE (the
  reuse path returned before writing a stamp, so "unknown = reuse" could never arm —
  BS3-02); a BLANK hash is unknown too, and the hash also covers `lib.REMINDER_RE` and
  `POOL_FORMATS` (BS11-26). **The card-mana.csv noise-floor dependency is GONE, not accepted (2026-09-09)** —
  build_pool runs at step 2 and card-mana.csv is rebuilt at step 3, so the floor judged the
  pool by the PREVIOUS cycle's population; it now scores against its OWN fetched corpus
  (0 of 15,977 cells moved). `--refetch` (`make refresh REFETCH=1`). [G-18]
- **`card-wishlist.csv` is UNOWNED craft targets**, with DFCs under their full
  `Front // Back` name. `--rank` blends a hand-graded Power 50/50 with theme fit plus a
  bounded cross-deck breadth bonus; **lands rank on manabase value instead**, since theme
  fit would sink them. `--budget` turns a wildcard budget into a craft plan and must show
  every check `--rank` runs — it once dropped the rotation flag and planned two rotating
  cards into a 3-slot budget. The filter flags apply to `--rank`/`--budget`/`--by-set`,
  and a filtered view is normalized against the WHOLE wishlist. `pow~` marks a
  CONDITIONAL power a rarity+role seed structurally cannot price. **The Power scale is
  0–10 and range-ENFORCED at rank time**: a finite out-of-range cell flags `pow!` and
  scores 0 — 15 live cells carried 0–100-style grades ('84', '78'…) and were silently
  LEADING `--rank`/`--budget` until the flag landed (batch 6).
  **`--target` matches deck-id TOKENS and `--set` is exact** (BS11-34: `--target 4` used to
  match 14/40a/54); `--note` alone stays a substring search.
  **`--add` corrects a pasted printing nothing holds to the pool's** (2026-10-23: a hand-typed
  `(THB) 226` was stored verbatim for a real 224) and prints the change; `check_all` soft-sweeps
  the rest (`wishlist.printing_issues`, read through `deck.known_printings` like INV-04).
  **The file's rows end in CRLF** (the `csv` default); a rewrite with `lineterminator='\n'` touches
  every row, so a one-cell edit reads as a 164-line diff. Write it through `wishlist.py`'s own
  writer or the default terminator. **`--by-set` covers WISHLISTED cards only** — for what
  DECKS still need, use `deck.py wildcards --by-set [--decks …]` (the wishlist held 35 of
  96 missing cards, 2026-10-20). [G-19]
- **Auto-targeting a wishlist batch: trust STRONG, judge `review`.**
  `wishlist.py --suggest-targets` scores fit by theme rarity (idf) so broad decks stop
  acting as catch-alls — only a *specific* theme is a confident match. Workflow: `--add`
  → `--suggest-targets --write` → text-review the `review` cards, which the tag heuristic
  genuinely cannot place. **STRONG means one thing in both modes since BS8-38**: a specific
  theme, score ≥ 1.5 AND a clear lead (`--suggest-targets` took `lead OR score`). Measured
  before the fix, STRONG matched the hand-set Target on 20 of 86 rows — a proposal with a
  reason, never a placement. [G-20]
- **`card-pool.csv` carries a `Legalities` column**, so `deck.py suggest` filters craft
  picks to the deck's `#: format:` by default (`--format` overrides, `--any-format`
  disables). A pool built before the column lacks it — `suggest` warns and shows all
  until you rebuild. [G-21]
- **`deck.py suggest` scopes by CASTABLE COLORS, not identity**, so an off-color
  activated ability doesn't surface uncastable picks. Run it both ways every time:
  `--owned --limit 0` for 0-wildcard upgrades you already own, `--unowned` for craft
  targets. Picks are ranked by theme fit plus impact-role credit, with three BOUNDED
  modifiers — saturation-discounted role credit, a curve factor, and a power co-signal
  that only re-ranks WITHIN the on-theme set.
  **THE LIST IS A WINDOW AND THE RANKING IS THEME FIT, so read a card's ABSENCE as neither
  (BS10-05).** The footer counted the TRUNCATION, so it read "20 suggestion(s)" whether the
  ranking held 20 candidates or 958; it now prints "top N of M ranked candidate(s)"
  (`--limit 0` for all). Why it matters is measured, not asserted: across **2826 applied swaps
  that recorded a rank for the card ADDED, the MEDIAN rank is 641** and only **6%** fell
  inside the default top 20. `deck.py feedback` reports that distribution, and since
  2026-10-23 its PERCENTILE (rank ÷ candidates): raw rank tracks pool size (r 0.585), so a
  100-card Brawl deck's "median 1678" was the roster's ~21% — compare decks on the percentile. A card chosen for
  a mechanical interaction the tags do not encode ranks far down BY CONSTRUCTION — a
  different problem from the theme gate G-38 describes, and K-15 was its largest single
  cause. [G-22]
- **`deck.py engines <id>` grades a deck's two-sided ENGINES** (enabler ↔ payoff): a
  synergy tag says "sacrifice" is present, not which cards FEED the engine and which PAY
  IT OFF. The ⚠ fires only off the trustworthy PAYOFF side, since enabler cues are broad.
  A shortlist that prints the card lists — read them. **A GRAVEYARD ENGINE HAS TWO
  OWNERS**: the enabler cues are ownership-blind (opponent-discard/mill match) and the
  payoff cues were own-scoped, so a deck that fills THEIR yard and casts from it read
  "N enablers, no payoff" — decks 44/44a, four real payoffs each. `_GY_CONSUME_OPP_RE`
  (consumes their yard) is now separate from `_GY_NEED_OPP_RE` (merely wants it full —
  an opponent-MILL card is an ENABLER), and reminder text is stripped before either:
  "cards in their graveyards is a crime" made every crime card read as yard-dependent.
  **Nothing gate-checked a PROPOSED add either** — `unmet_gate_note` runs `targets`
  against a recommendation now (partial: an opponent-BOARD condition is outside that
  model). **The counters PAYOFF side read only counters GOING ON** until 2026-10-23, so
  deck 89 printed "15 enablers / 1 payoff" through Bushmaster ("creature you control WITH a
  +1/+1 counter") and Doubling Season / Vorinclex ("twice that many of those counters");
  both shapes are cues now (25 decks' payoff counts rose, 0 flags changed). [G-23]
- **`deck.py stats` prints an INTERACTION PROFILE** — the raw count treats all removal
  alike, so it splits by SPEED and by whether anything answers a NONCREATURE permanent,
  flagging "all sorcery-speed" or "no noncreature answer". **A FLASH GRANT is disclosed,
  never counted** (2026-11-30): "1 instant-speed (+12 with Gandalf the White in play)" —
  the granter must be in play first. 10 decks show one. **A PERMANENCE split since
  2026-11-30** (`removal_permanence`, report-only): graveyard · exile · library bottom/top ·
  until-leaves · neutralized in play · temporary · counter, naming the undoable pieces. 5
  misreads in 325 roster cards read, all multi-mode. Temporary exile stays removal (owner).
  **What REPEATS enters-trigger removal** (`removal_multipliers`, same day): entering-scoped
  trigger doublers, copies, spell copiers, enter-as-a-copy, recursion and own blink, each
  reaching only the types it names; `stats` and `tier`, never the floor. **Reach by TYPE
  since 2026-12-01** (`answer_types`, one parser for the noncreature figure too): a MIX flag
  at 80%+ creature-only or ≤1 noncreature answer (7 of 139 decks). [G-24]
- **`stats` / `tier` measure a PROTECTION axis** — "can this deck protect the permanent
  it wins with?" Narrower than the "Protection / trick" role on purpose (a combat pump is
  not an answer to removal), and `regenerate` is excluded because "can't be regenerated"
  is boilerplate on removal. A ZERO is flagged in both views. It is REPORTED, never fed
  into `tier_band` — a new term there would silently re-grade the roster. **Its sibling
  since 2026-10-07 is the TEMPO line** (`tempo_effects`): bounce, stun and one-turn taps on
  cards with no interaction role, reported in `stats`/`tier`/`quality` and kept out of
  `tier_band` the same way. **Single-target BOUNCE moved there OUT of interaction**
  (owner's call — the permanence line BS10-02 drew for stuns, applied to bounce); mass
  bounce stays a Sweeper. 17 decks' interaction fell, 8 tier floors moved down. **HAND
  ATTACK is the second sibling since 2026-10-25** (`hand_attack_effects` — an opponent
  discards or exiles from hand): printed in the same three views, never in `tier_band`.
  14 of 127 decks run any; counting it as interaction would raise 9 decks and move 0
  floors, and whether it should count is the owner's call. **The tempo line also reads a
  ONE-TURN STEAL and CAN'T BLOCK since 2026-11-30** (Grilka, There and Back Again); **three or
  more STUN counters left it for interaction** the same day (K-12). **A SHIELD counter is not
  read as protection** (Proud Pack-Rhino, Cloudsculpt Armorer, 2026-12-01). [G-25]
- **`tier --audit-rationale`'s SUPPRESSION RULES are the delicate part** — a citation is
  often legitimately not a claim about the current list. Keep the cue lists NARROW and
  **let a roster-wide sweep be the check**: a false positive is noisy and gets noticed, a
  false negative is silent, and three sweeps each found figures the audit had reported
  clean. A CARD citation and a FIGURE go stale differently and must not share a predicate —
  the CARD path kept a broad `remov\w*` for a year, so a card saying "removes" suppressed
  its own report. **The sweep is least optional when you WIDEN the scan**, and a widening
  that adds its own cue must carry its own guard: the 2026-09-17 COPULA patterns
  ("interaction is 7", 23 roster claims of which 5 were wrong) needed a SPEED-word
  exclusion, because a re-qualified number is a profile sub-count (G-24) and not the axis
  total, and the KEEPABLE patterns added beside them needed a past-tense guard, because the
  shared history cue reaches neither a cue INSIDE the match nor one AFTER it.
  **CLOSED** (dates in the long form): the prefix collision; the copula; `rather than` and
  bare `replace`, ORDINARY-ENGLISH cues hiding citations; a comparison word inside a
  `Measured:` listing; a GAME-EFFECT `swap`; the comma-less legend HEAD ("Sakashima").
  **STILL LIVE:** a figure spelled as a WORD is deliberately unbuilt —
  ~10–20% precision ("one" and "two" are ordinary prose — permanent false warnings, the
  G-78 bar); a per-card "N% on turn 5" has no deck-level
  value to look up; "the swap removes X" about a CUT card reads as live; a 4+-card fragment
  drops as an epithet; a card absent from the POOL is invisible; a consequence `no longer`
  hides a citation (deck 34); a cue must sit ADJACENT. [G-26]
- **Run `tier <id> --audit-rationale` after ANY deck edit.** The tier guard checks the
  LETTER; this checks the ARGUMENT — cards the prose cites that the deck no longer runs,
  and figures the live quality vector contradicts. A swap moves those numbers by
  construction. Scoped to `#: tier:` AND `#: archetype:`, for CARDS and (since 2026-08-09)
  FIGURES; this rule claimed both for a year while the figure loop read `tier` alone.
  Three families are covered that a reader would not assume: the MANABASE axis (colour
  sources, via `_figure_lookup`'s `sources_W`…`sources_G` plus `_slash_source_claims` for
  the `13/8/10 sources` idiom), the FLOOR BAND as a claim (`_FIG_FLOOR_BAND` prices a
  stated letter against `tier_band` — re-deriving `TIER_FLOOR_REQ` falsified 15 of 36 band
  claims in one day, every one reported CURRENT), and cross-deck citations by NAME, by id
  and by POSSESSIVE. Guards are measured, not invented: a DELTA ("+8 white sources") and a
  WANT ("want 13 G sources") are not claims.
  **A RENAME OR A GLOSS IS A SUPPRESSION CHANGE — re-run the audit on BOTH decks after either.**
  A name forming part of THIS deck's own name is not another deck, so adopting
  `Paradox Drive — ParadoXponential` stopped "Paradox Drive" masking inside 40a's own prose.
  **TWO RESIDUALS, ONE SHAPE — a proximity window loses a long list.** The EXCLUSION check
  misses a name several lines into a wrapped one (deck 52 named Zemo under "Deliberately NOT
  included" while running him). And **scanning `#: notes:` for staleness was measured and
  DECLINED twice** — the suppressions that make the scan trustworthy are exactly what blind
  it inside a build log, so do not re-propose it. BOARD POWER joined 2026-09-18, and the
  audit now PRINTS the families it can price — an unregistered figure reads as audited
  otherwise. [G-27]
- **`suggest`'s `Decks` column is cross-deck BREADTH, not curated fit** — castable and
  sharing a *central* theme that is also SPECIFIC, with variants collapsed to their core
  deck. Both gates are load-bearing: centrality alone left the column saturated at 99%,
  i.e. carrying no information. Read it as rough "value per wildcard". [G-28]
- **Flex-block craftables are format-scoped** — when a deck's `#: format:` changes,
  re-check its `#~` craft suggestions, because a craftable legal under the old format may
  have rotated. [G-29]
- **The pool's `Legalities` is a build-time SNAPSHOT — Standard rotates.** `suggest`
  marks an aging pick `⚠rot` from the `Released` date, `deck.py rotation` is the
  roster-wide view, and `wishlist --rank` flags a craft target rotating this year or
  next. **EVERY craft view carries the flag** — `check` inline per missing/short card,
  `wildcards` (incl. `--dedup`), `suggest --lands/--ramp/--interaction`, `tier --to`'s
  fillers. Owned rows are exempt: an owned card costs no wildcard. **The windows must
  MATCH and did not** (`rotation_risk` was a year stricter until 2026-08-28 while a
  docstring said they "cannot disagree" — **a claim that two implementations agree is not
  agreement**). Plain `suggest` excludes LANDS (a land has no cost, so G-58's printed-cost
  gate passed an off-colour one). **The year is the STANDARD YEAR, not release + 3
  (BS8-13)**; reprints: `_SET_ROTATION_OVERRIDE`, verify. **`deck.py rotation <id>`** lists
  one deck's rotating cards, OWNED included (invisible everywhere until 2026-09-06), and
  `check` ends with an `ⓘ N OWNED card(s) rotate` footer. `--any-format` drops the LEGALITY
  filter, not the deck's own rotation flag (BS11-14; plain `suggest` still drops both). Run it before a tune — **but
  `/tune-deck` deliberately does NOT: recommendations ignore rotation so the human decides.
  A design choice, not drift; do not "fix" it into that skill.** [G-30]
- **A COST THAT SCALES WITH A DECK COUNT IS INVISIBLE TO EVERY MODEL HERE, because they all price the PRINTED cost (added 2026-09-03).** Three templatings, one effect — `Affinity for artifacts` (52 pool instances), `costs {1} less to cast for each Equipment you control` (134), and a type-scoped `Equip Wizard {1}` beside a plain `Equip {3}` (16 cards); **64 pool cards** resolve to a countable type. Found because `suggest-homes` ranked Wizard's Staff into a **ONE-Wizard** deck above two **20-Wizard** decks: the printed cost is identical everywhere. `cost_scale_resource` / `cost_scale_support` / `cost_scale_boost` mirror the doubler trio, feed `suggest-homes` and `cut_keep_score`, and read the **TYPE LINE, never a tag** (K-04 — Salt Road Packbeast is tagged `artifacts` off its affinity KEYWORD while its real resource is creatures). **SCOPE IS THE G-76 LINE:** only a count the DECK'S COMPOSITION decides; "for each card exiled this way" / "in your party" / "in your graveyard" are game state (55 instances) and are left alone rather than answered wrongly. Calibrated from the measured distribution per `_DOUBLER_CALIB`'s lesson — nonzero support runs p25 2 / p50 3 / p75 10 / p90 22, so the floor is **4** (three artifacts is not an artifact deck), key 10, cap 12 (under the doubler's 18: a discount changes WHEN you cast, a doubler changes what the card DOES). Roster diff: **17 of 64 scaler cards re-ordered, 5 changed top pick; 2 of 115 `cuts` top-3 moved, 0 changed #1.** Plural resources singularise against the real type list — a naive `[:-1]` makes "Allies" → "allie", a type nothing carries, so the count is a silent 0. [G-83]
- **A CHOSEN-TYPE PAYOFF IS WORTH THE DECK'S BIGGEST CREATURE TYPE, and K-13 says why
  nothing could see it (added 2026-09-09).** **45 pool cards** are this family — they
  template "choose a creature type … of that type" and so **name no type at all**, which is
  why a literal type-name search returns nothing and reads as a finished answer. They share
  ONE deciding number, the largest creature type the deck can field. **The type is chosen ON
  RESOLUTION, so one of these is never dead, only un-maximised.** `type_scale_payoff` /
  `type_scale_support` / `type_scale_boost` mirror the doubler and cost-scale trios and feed
  `suggest-homes` and `cut_keep_score`; floor **7**, key **13**, cap 12 at 18, calibrated
  from the roster per `_DOUBLER_CALIB`'s lesson. The count is PRINTED per row as
  `✦ N <type>` (G-52). **The two BLANKET CONVERTERS are EXCLUDED, not counted** — Arcane
  Adaptation and Leyline of Transformation make every creature the chosen type, so they are
  worth MORE the more scattered your types are and counting them ranks them backwards; a
  converter scoped to ITSELF (Metallic Mimic) stays in. Changelings count toward every type
  (G-59); subtypes come from `creature_subtypes`, which `cut_keep_score`'s `tribal` term
  already uses, so the two cannot disagree (G-70); ties break on the NAME (G-54).
  **Residuals:** `creature_subtypes` walks EVERY face of a type line and **front-only was
  measured and REJECTED** (it trades DFC over-counts for hard ZEROES, and a silent zero is
  worse); the count reads CREATURES while a few members say "permanent … of that type"; and
  **the NAMED-type half is deliberately unbuilt** — `tribal` already serves most of it and
  the noun extraction misfires. G-67's triage line: a TAXONOMY widening, not a pattern
  hole. [G-84]
- **`deck.py suggest-homes <card>` is the cross-deck fit pass** — every deck where the
  card is castable, format-legal and shares a *central* theme, labelled KEY /
  role-player / tangential, strongest first, with the card's oracle text and a cut hint
  from the same ranking `cuts` prints. Trust KEY, judge role-player, read tangential as
  "probably not for this deck". Overlays it applies that theme overlap cannot see: a
  rainbow FIXER is promoted by the deck's colour count, a DOUBLER by the deck's magnitude
  on its axis, and cost-shaped themes (graveyard/mill/discard) count only when the deck
  fields payoffs — filling your graveyard is value in a reanimator deck and damage in a
  control deck. It is a SHORTLIST: grade from full text, preview with `swap`.
  **A SATURATED KEY SAYS SO** (`_HOMES_KEY_SATURATED`, the roster twin of `screen`'s
  `_SCREEN_KEY_SATURATED`): KEY in ≥15% of the roster is a fact about the TAGS, not a
  recommendation. A GENERIC theme (signature OR top theme, since 2026-11-20) EARNS KEY
  only by clearing **`structural_overlay_hit`** — ONE definition across all THREE callers
  (G-40/G-70), each branch at its FLOOR; a SPECIFIC theme still mints alone. **Three
  LANES admit a deck with NO shared theme (2026-11-20):** an artifact payoff meets the
  deck's artifact count, an artifact meets its artifact payoffs, a counters/tokens feeder
  meets its MULTIPLIERS (plus-one replacements count); and the NEEDS lane ranks removal
  and ramp into the ≤5 decks wanting it most. **A LAND takes its own path (G-90).** On a 101-card test set KEY
  fell 218 → 158 and known homes rose 4 → 11 of 16. **RESIDUALS (gotchas section):** a
  ZERO-ROW result is a THEME miss, not a colour-identity fact. **CLOSED 2026-11-29:**
  removal UPGRADES (≤2 rows: beats the weakest instant/sorcery on two of four axes) and a
  BLINK lane (own-blink text, floor 6). [G-31]
- **Castability reads the PRINTED COST (`suggest-homes`, the last identity-subset holdout,
  converted 2026-08-20 — G-58) and says nothing about PIPS.** A `{W}{W}{W}{W}{W}` was KEY for
  decks with 10–11 white sources, roughly a 1% chance on turn five. `pip_depth_warning`
  prints `⚠⚠ 5x{W} vs 10 sources` from the same hypergeometric model `consistency` uses.
  It is a FLAG, never a score change. **A HYBRID IS "STRICTLY EASIER" ONLY WHILE BOTH
  HALVES ARE LIVE** — at ZERO sources of one, `{B/G}` IS `{B}`, and every probability
  surface dropped it entirely, reporting **100%** because nothing was left to constrain
  on: 41 roster cards, 27 overstated by 5+ points, the worst at 100% against a true
  52.5% and absent from `consistency`'s table while its strictly EASIER twin was
  flagged. ONE definition, `binding_pips` (per symbol: `hybrid_binding`, BS11-61), read by all
  four surfaces; `pip_depth_warning` flags the worst-FAILING colour, not the deepest (BS11-67). **Two 2026-08-13 fixes, and both are the G-40 shape
  — a working primitive nothing asked.** It had ONE caller, `suggest-homes`, so the
  DECK-level recommender that surfaces craft targets never ran it; `cmd_suggest` calls it
  now. And the floor was 3 pips, so `{2}{B}{B}` Elegy Acolyte was recommended into a deck
  holding EIGHT black sources — 45% on curve — and the helper returned None. The bar is
  pip-count aware now (`_PIP_DEPTH_TARGET_BY_PIPS`): 3+ pips grade at 0.70 UNCHANGED, 2
  pips at 0.55. Read the bands as different claims — 3+ says "you cannot cast this", 2
  says "you will cast this late". 0.55 was measured, not chosen: at 0.70 the 2-pip band
  fires on 109 maindecked cards against 25 today and most are ordinary 10–11-source
  cards, which trains you to ignore it; at 0.55 it fires on 43 and isolates 3–9
  sources. [G-32]
- **A DOUBLER is worth what it doubles, so `doubler_support` counts the deck's feeders**
  on that axis (tokens / counters / triggers / lifegain / damage — FIVE since 2026-09-06),
  bounded and promoting to KEY only at real density. `doubler_restriction` reads the
  doubler's OWN scope so a restricted one isn't counted against the whole deck.
  **IT MATCHES TWO VOICES, and only the passive one until 2026-09-17** — so DOUBLING
  SEASON scored `None` on BOTH its axes while Elspeth ("…ARE CREATED instead") matched.
  The active branch ("IT CREATES twice that many") needs that LITERAL phrase, since a
  plus-N replacement is templated identically (Doc Samson is +1), and excludes an
  OPPONENT clause so Vorinclex's halving is not your doubler.
  **TYPE SCOPE CLOSED 2026-11-20** (`doubler_type_scope`): a tribal doubler counts only its
  tribe (Splinter 27 → 12 in deck 20; Harmonic Prodigy KEY 11 → 2 decks). Residual: the
  `triggers` floor was calibrated on unscoped counts, so scoped support reads below it.
  **GAP 2 CLOSED 2026-10-01: a doubler can double MORE THAN ONE axis** (Doubling Season
  was priced as tokens only). **`doubler_best`** prices it on the axis THIS deck feeds most
  — density above each axis's floor, the MAX since one card can feed two — for `✱`,
  `screen` and `suggest-homes` alike; the `counters` tag reads "one or more counters".
  **A BOUNDED TERM IS ONLY BOUNDED USEFULLY IF THE ROSTER SPANS ITS RANGE (2026-09-03)**:
  `_DOUBLER_CALIB` sets floor/key per axis at that axis's OWN p25/p75 — one global set let
  every deck clear `triggers` and 92% pin the cap. **Re-derive when a distribution moves**,
  and **never read one axis discriminating as evidence all five do**. [G-33]
- **Before committing a deck edit run `deck.py preflight <id>`, and grade a cut/swap with
  `deck.py quality`.** `preflight` folds legal + owned + castable + a full `check_all`
  into one READY/BLOCKED verdict; the gate runs `--cached`, so after `make postedit` it
  replays that green run instead of paying ~40 s again (a failure is never cached). `quality --json` before, `--vs FILE` after, flags
  regressions so a swap that worsens the deck self-catches — a SOFT guard, since an
  intentional trade is fine; an uncrafted add prints as `ⓘ to craft`, never a regression. **`quality`, `tier`, `stats` and `consistency` print the card
  count against `legal`'s own size rule** (`deck_size_problem`, 2026-11-29) — a 99-card
  scratch copy was once reported as exactly 100. [G-34]
- **`deck.py mana` also lints color SOURCES, not just pip demand** — `△ Pip-intensive` flags
  strict pips thin against the deck's sources. **Sources are read
  from the land's TEXT through `lib.land_production` (BS8-01) — ONE count,
  `deck.deck_source_profile`, behind every source figure (`mana`, `consistency`, the
  recommenders, the rationale audit).**
  An extra-cost any-colour land IS counted and labelled (a Gate-only colour is `board`);
  spend-only mana is NOT; a basic
  fetch counts for each basic the deck runs that it can FIND — a TYPED one ("a basic Forest,
  Plains, or Island") only for those types (`fetch_types`); a land-TYPE fetch ("a Forest or
  Island card") for each colour of the lands it finds, duals too (2026-12-27). **`free` MEANT FOUR THINGS
  until 2026-09-04**:
  choose-ONCE-on-entry sets `chosen` (counted for ACCESS, denied BREADTH);
  transform-gated, GRANTED and extra-tap clauses are out; an entry-turn-only colour (Mirrex) is `entry`, never counted (2026-11-06). **`lib.tapland_kind` is the ONE tapping predicate** (the tempo
  line, `·tapped?`, `_land_value`'s premium): `fast` and `check` (a basic gate, floor 12)
  earn the shockland premium; a SLOWLAND and a board state stay conservative; a fetch with
  no mana of its own (Evolving Wilds) reads tapped (2026-11-02). **A TYPE-NAMED gate ('a Plains or an Island') is read
  against the deck's OWN lands' types (basics and typed nonbasics) since 2026-09-23 — pass
  `basic_types`, or it reads `check` for a deck that cannot meet it.**
  **NONLAND sources are DISCLOSED since 2026-09-18, never counted**: `consistency` prints
  `ⓘ N NONLAND mana source(s) are NOT in the counts above` (**125 of 161 decks**). BOARD-dependent
  colour (Vivid) and creature-GRANTED mana are labelled since 2026-10-06, as is a permanent making EVERY land any colour
  (`land_rainbow_enablers`) and firebending (`combat-only`), both 2026-10-25. IDENTITY is a
  fallback ONLY for a text printing no mana ability (Duskmantle's U/B is an activation COST).
  `uncounted_mana_sources` reuses `land_production`, so they cannot drift. [G-35]
- **`deck.py consistency <id>` is the PROBABILITY layer `mana` lacks** — keepable %,
  screw/flood, land-drop consistency and per-card P(cast on curve), with a Karsten-style
  source recommendation. Run it whenever a splash, a double pip or a top-end bomb is in
  question; it is what settles "is this actually castable" instead of hand-waving from a
  source count. A thin (≤3-source) splash is reframed "cast late or cut" rather than
  printing an impractical land count. The land-count advisory checks the neighbour before
  prescribing a direction: on a low curve BOTH directions used to trip ("consider fewer"
  at 24 lands, "consider more" at 23, where keepable was worse), so when neither helps it
  now says the threshold is unreachable and points at cast-on-curve — which is the number
  that settles the question anyway. A planning aid, not a guarantee. Its pips are
  `binding_pips`, so a hybrid whose deck has sources for only ONE half is priced as
  that colour rather than skipped (G-32). **Its → note is a JOINT plan** (`joint_source_plan`,
  BS11-68): the probability multiplies across colours, so per-colour advice left a
  two-colour card below target, and 136 below-target rows printed no note at all. An
  empty deck file is refused, not priced as 60 cards. **Three ⓘ lines:** basic
  fetches outnumbering basics and true fetches outnumbering lands to find (the counts price
  only the FIRST search), and `basic_rebalance_hint`, the ONE basic swap between colours the deck
  already runs that most lowers summed cast-on-curve shortfall, gains printed beside costs.
  Its floor (16 points) is p75 of the roster's gains, so it fires on 17 of 124; it moves a
  SOURCE, not a land TYPE, and is a hint, never an edit. **`--tempo` (2026-10-28) simulates
  one land a turn and TAPPED lands**, paired, so a tapland swap is measurable; report-only. [G-36]
- **`deck.py suggest --lands <id>` is the manabase RECOMMENDER** — plain `suggest` is
  structurally blind to lands (it filters to cards sharing a synergy theme). Scored on
  FIXING value plus bounded synergy/scarce-colour nudges, and it applies the deck's
  `#: format:`. RESTRICTED mana is half-premium, `·restricted`. `·tapped?` is
  the human read for a condition this model cannot settle, and it has been WRONG twice:
  for SHOCKLANDS until 2026-09-04, and for FASTLANDS and met CHECKLANDS until 2026-09-20 — all three earn the premium
  and print `·shock` / `·fast` / `·check` (G-35, BS11-31). **The G-35 breadth credit re-ranks the #1 pick
  in 22 of 115 decks** — fetches beat untapped duals on FIXING; `_LAND_BREADTH_PER_COLOR`
  is the dial; a TYPED fetch is priced only on the colours it reaches. **A LAND ALREADY IN THE DECK IS A PICK (2026-09-20)** — a SECOND
  copy of an untapped dual is often the fix. Only the format copy limit and basics exclude, and an `In` column labels
  the duplicate. **The RIDER breaks ties, and only ties (2026-09-06)**: `_land_utility` (creature /
  draw / scry / surveil / sink / ping / life; `sink~` = one creature type) is a SORT KEY
  after the score, never a score term — the smallest fixing step is 0.1, so any additive
  nudge would re-rank lands on something other than fixing. The default view footnotes
  the OWNED lands its window hid.
  **`/tune-deck` runs this EVERY run since 2026-09-23**, not only on a
  mana deficit. **A FETCH is scored by how
  its basic ARRIVES since 2026-11-30** (`lib.fetch_delivery`: untapped full premium, four-lands
  half, tapped none, {1}-later −0.5). **True fetches (Flooded Strand) are picks since
  2026-12-27**, priced on what this deck's lands let them find; `·finds N` counts those, `⚠N fetches` a crowd. [G-37]
- **`deck.py lands <id>` PLANS A PACKAGE OF LAND SWAPS (2026-12-28)** — `suggest --lands`
  ranks adds alone; this names each CUT and measures the set. It plays `consistency --tempo`'s
  own simulation (`_sim_play`, ONE play rule), adds the best swap until the next is worth
  under 0.3 points of average on-curve chance, then retests on fresh shuffles and
  drops what does not hold. It PRINTS, never writes: apply its `swap --package` line.
  `--owned` / `--unowned` filter.
  **It prices MANA only, so what it refuses to cut is half the tool**
  (`land_keep_reason`): a land with any ability its whitelist does not know, an artifact land,
  a `#: protect:` land or one a `#: notes:` sentence says was KEPT, a type another card counts,
  an enters trigger the deck doubles or is built on (G-42), an unseen untap condition, a basic
  that fetches, gates or basic SEARCHES need. Each prints as `kept: <reason>`;
  `--allow-cut "<land>"` lifts one, `--keep "<land>"` adds one. **Two rules judge the PAIR
  (`land_swap_refused`):** in a landfall or lands-from-graveyard deck only another
  self-sacrificing land replaces one, and no swap leaves a search with less to find (a card
  replaying lands makes a fetch search again).
  **`--decks 84-124` / `--all` plan many decks, `--craft N` ranks
  the unowned lands on top of each owned plan** (minutes; saved per deck, so rerun to resume).
  **`suggest-homes <land>` measures the land in every deck** and names a LAND as the cut. **A spell you can play as a land** (`lib.spell_land_text`) is priced
  apart, never cut. **Read both texts, `Basics:` and `Life:`**: life paid
  costs nothing here. **A swap measured by a script skips all this.**
  **Residuals:** a choose-a-colour land and a Pathway are priced as true duals; nonland mana
  is not counted; it plays five turns, so a late-game cost is invisible. [G-90]
- **`deck.py coverage` lists what NO deck plays** (2026-12-29; `--format standard` for 60
  cards): decks per GAME PLAN (`deck_plan`, the tier floor's own answer), colour combinations by
  commander identity, play styles, and tribes ranked by PAYOFFS (G-59), each with pool depth, owned count, the most copies in any ONE deck and possible
  commanders. "Plays" means 7+ cards per 60 (12 at 100 cards), the 25th percentile of a deck's
  largest specific theme in both formats; half of that is a side theme. **A shortlist, never a
  verdict:** a style that wins with three cards (extra turns) reads uncovered, and a style in
  neither `_COVERAGE_SHAPES` nor `_COVERAGE_TAGS` shows only in the "other mechanics" line,
  which prints so the list's misses stay visible (G-67); its side themes and
  the `GENERIC_THEMES` (tokens, counters, by deck count) print too. **The `discard` TAG is the
  OPPONENT's half only**; you discarding is `self_discard_effects`. Styles this file already measures
  (hand attack, board wipes) call the same primitive. REPORT-ONLY. [G-91]
- **`suggest --ramp / --interaction / --needs` are the NEEDS model** — the structural
  axes theme-`suggest` is blind to (fixing, acceleration, interaction). **If the scorecard
  says the deficit is interaction or mana, the fix comes from here, not from plain
  `suggest`.** Never weaken the gated theme filter to surface them; add a parallel path.
  Board-dependent removal is FLAGGED `⚠ scales w/ <axis>` rather than silently boosted —
  the honest stance for a fuzzy signal. Their castability filter reads the PRINTED COST
  via `_candidate_castability`, same as `suggest` proper — they were the two siblings the
  G-58 fix missed, hiding 34 castable interaction cards and 25 mana sources from
  mono-color decks on exactly the paths this rule routes deficits to (BS-01).
  **`--needs`' source count was the last G-35 holdout, CLOSED 2026-10-01**: `deck_needs`
  summed land colour IDENTITY (an any-colour land read zero, a gated Verge full) and now
  reads `deck_color_sources`. 53 of 114 decks' headers changed; 0 disagree with
  `consistency`; `deficit`, which `--ramp` ranks on, follows it. **`--interaction` prints
  `fills:` (this deck's gaps a pick closes) and `also:` (cast payoffs, resource lanes, enter
  repeaters) since 2026-12-01; `--sort gap` is opt-in, the score unchanged.** [G-38]
- **`cuts` folds a card-QUALITY (power) co-signal**, so an on-theme-but-weak card sorts
  UP the cut list and an on-theme bomb is protected. Bounded and neutral-centred, so it
  only breaks near-ties; a `Pw` column shows it. Still grade from the oracle text, not
  the number. [G-39]
- **`cuts` folds a MULTIPLIER co-signal (`✱`), and the bug it fixed was a CALLER, not a
  model.** A doubler's worth lives in the rest of the deck, and both halves of the cut
  score are blind to that — so Delney, which doubles the trigger of every small creature
  in deck 46's engine layer, ranked as that deck's WEAKEST card while `suggest-homes`
  scored it correctly off the same primitive. Routed through those same primitives so the
  two cannot disagree; bounded, zero below a feeder floor, and it only ever RAISES a
  keep-score. **A pure-function anchor cannot see whether a caller asks — that is the
  recurring failure shape here.** **`unmet_gate` is the bigger instance**: built for
  `redundancy`, it had that ONE caller while `swap` and both recommenders proposed cards
  without it (wired 2026-09-08/09). The second wiring taught the newer half — **a primitive
  correct for one caller was 85% WRONG on a 40-row craft table** (82 hits, 12 real), because
  a single-card surface hides a false positive a ranking surface repeats. **Reaching a new
  caller is not free: re-measure the primitive AT that caller.** [G-40]
- **`cuts` flags COST-AS-UPSIDE (`⚡`)** — a cost that is a benefit in THIS deck (a
  landfall kicker returning a land, Warp in a counters deck, a sacrifice feeding an
  outlet, a discard filling a reanimator's yard). Every model grades a card in isolation,
  where an additional cost reads as a drawback. A FLAG for a human read, never a score
  change. **A PAY-LIFE RULE WAS PROPOSED, MEASURED AND DECLINED (2026-09-18) — do not
  restart it; the numbers sit at `_COST_UPSIDE`.** The broad form scores **22%** precision
  over 91 roster pairs: **46%** are shocklands and equip costs, which you pay FOR
  something, **26%** are cheap-but-not-upside, and **6%** are BACKWARDS — "ward—pay 5
  life" is the OPPONENT's cost read as yours, G-42's own signature. The narrow form (gate:
  a payoff that TRIGGERS on losing life) fires on **1 of 112 decks** off 7 pool cards, and
  not on deck 41, which motivated it. **The SHAPE was wrong**: every rule here encodes a
  cost that FEEDS something — a sacrifice feeds an outlet, a discard fills the yard — and
  paying life feeds nothing. Deck 41 needed the weaker claim "this cost is CHEAP here",
  which its own `#: notes:` now carries. [G-41]
- **The MIRROR of cost-as-upside has no flag: a fine card that fights your own engine.**
  Graveyard hate in a graveyard deck, hand attack against a deck you want holding cards.
  Two such cards shipped into finished decks. **When a deck DEPENDS on a zone being
  populated, audit every card that empties it** — grading a card in isolation cannot see
  this. **Same shape one resource over: BLINK ERASES +1/+1 COUNTERS** (the creature
  returns as a new object), so a flicker package in a counters deck resets the
  investment it is meant to protect — the question was asked of deck 63 and the answer
  came from measuring ETB density (7 of 35 nonland cards) against the erasure, not from
  the cards' own text. Before adding blink, count what the blink would DISCARD.
  **A MANABASE SWAP IS THE SAME SHAPE AND LOOKS LIKE PURE UPSIDE**: deck 78's green rebuild traded two lands with enters triggers (gain 1 life; scry 1) for two with NO triggered ability at all, halving what Starfield Vocalist could double in a deck whose thesis IS trigger multiplication (2026-09-02).
  Every tool here scores a land on FIXING and none asks what trigger it was carrying, so **before a land swap in a doubler deck, diff the ETB text of both sides**. Nothing catches this: G-27 keeps `#: notes:` out of the staleness scan on purpose.
  **THREE FLAGS WERE MEASURED AND DECLINED — do not restart any:** 2026-09-09, 44 hits, **23
  BACKWARDS**, ≤14% precision; 2026-10-23, token-vs-NONTOKEN sacrifice, ~5% (1 of 20 KEY verdicts);
  2026-12-14, cards blocking your OWN targeting (Kira) — n=1, owner declined. **A sacrifice is a
  CHOICE, and the identical text is upside in one deck and a conflict in another — separated
  by the deck's PLAN, which no text model here holds.** [G-42]
- **Grade a modal / split / adventure card by the FACE YOU CAST, not the half you want.**
  Decadent Dragon was drafted for its `{2}{B}` adventure half and cut once `consistency`
  priced its `{2}{R}{R}` FRONT face at 53% on turn four. **The AUTOMATED half landed
  2026-09-14 (BS10-08)**: castability reads the FRONT (G-02) while every recommender prints
  the whole `Front // Back` name, and **102 of the pool's 308 split / Adventure / Room cards
  (33%)** need a colour on the BACK that the front does not — so a mono-U deck was shown
  "Failure // Comply" (`{1}{U} // {W}`) with nothing saying half of it is uncastable.
  `split_back_offcolor` prints `⚠back:<colours>` in `suggest`, `screen` and the dashboard's
  craft table. **Scoped to faces you CAST**: a TRANSFORM DFC reaches its back by
  transforming, not paying, so Norman Osborn and Bruce Banner — the two cards G-58 names as
  exactly this mis-bin — must not fire, and the ambiguous middle is DECLINED (213 of 308
  qualify; the 157 creature/land-faced DFCs stay out, G-76's scope line). Disclosure only —
  0.46% of candidate rows roster-wide, never a filter or a score change. Deck 49's Decadent
  Dragon is this rule's own worked case, flagged by its own tool. [G-43]
- **`cuts` folds an ability-DISTINCTIVENESS co-signal (`Uq`)** — the card-level analog of
  the deck-idf theme model, so a generic-ability filler sorts UP the cut list and a
  distinctive card is mildly protected. It takes the MAX of tag-rarity and a
  structural-TEXT signal, so the text half can only ever RESCUE a mis-tagged card, never
  inflate a genuinely generic one. **Residual: a distinctive card with neither a rare tag
  nor an unusual text shape still reads generic — `Uq` is a shortlist signal, not a
  verdict.** [G-44]
- **`deck.py tier <id> --to <TIER>` assembles a concrete CUT→ADD tune package** — the
  measurable gap, the owned (0-wildcard) and craft fillers that close it, each paired
  with a weakest-fit cut from the SAME ranking `cuts` prints, and a projection of the
  resulting floor. It flags a cut that itself feeds interaction/card-advantage or is a
  mana source. It PRINTS, never writes: card selection stays a human call. **Both filler
  halves apply the deck's format filter** — the owned half once skipped the check its
  craft sibling applied and offered non-Standard cards; when two functions answer the
  same question for owned vs unowned, diff their filters. **It runs on an UNTIERED deck and on a
  ≥2-band mismatch since 2026-10-31** — both verdict branches returned first, so `--to` printed
  nothing on exactly the decks that ask for a path; `--strict` still exits 1, after it. [G-45]
- **`deck.py redundancy <id>` plans consistency the "virtual copies first" way** —
  distinct, similar-but-different cards that do the same job, keeping the singleton feel,
  with true 4-of duplicates only as a fallback when nothing of comparable quality exists.
  This is why a functionally-dense singleton can defensibly grade A: the tier floor counts
  EFFECTS, not distinct cards. [G-46]
- **Building a deck FROM SCRATCH has four helpers**: `deck.py similar <id>` (is it
  distinct or a near-duplicate — read the ✦ SPECIFIC overlaps, not the number),
  `deck.py resolve <names…>` (names → valid deck lines, reporting ambiguity instead of
  guessing), `pool.py --role` (survey owned cards by what they DO), and
  **`deck.py screen <id> <names…>`** — re-score a candidate pile against the deck AS IT
  IS NOW. **Re-run `screen` after ANY change of plan, not once**: a pile graded against
  the first draft's plan keeps those verdicts, which is how four cards were excluded for
  reasons that had expired. Its `★ STRICT UPGRADE` test is deliberately conservative, so
  its silence is not a verdict — and when KEY fires on ≥40% of a pile `screen` SAYS SO:
  measured at 45–51% on the two mono-black decks, where the signature theme sits on half
  the colour's pool. Read the ORDER, not the word. `similar` likewise prints `▸ Most
  shared CARDS` when its theme ranking disagrees with actual card overlap — deck 52a
  reads 96% against deck 6 (4 shared cards) and 81% against its own parent (14). Theme
  similarity and card overlap are different questions, and SOME OVERLAP IS FINE. [G-47]
- **Every role COUNT carries its own uncertainty** (`deck.count_conf`), because a
  heuristic classifier reports a false negative as a FACT. `stats`/`tier` render `7`,
  `3 +2?`, or `8 +4? (3 unclassified)`. The remainders are QUANTITY-WEIGHTED like the
  counts they annotate. The bare ints still feed `tier_band`; the annotated string is
  what a human reads. [G-48]
- **`deck.py shape <id>` answers WIDE vs TALL** — the structural question themes
  structurally cannot, since `counters` is the same tag whether they all go on one
  creature or spread across twelve. Reading `#: archetype:` prose instead produced the
  worst misread of the cycle; the header is the older claim, and the measurement wins.
  [G-49]
- **`deck.py resolve --format` warns on cards not legal in the format.** Resolving a
  printing is not a legality check, and that gap let a supplemental card reach a finished
  60-card deck file. [G-50]
- **`deck.py redundancy` also lists INTERCHANGEABLE cards** — groups of nonland cards
  with identical role sets inside a 1-mana band. Reported as GROUPS, not pairs, and cards
  with NO detected role are never grouped: no signal beats a guess. [G-51]
- **A VERDICT surface must print its evidence.** `cuts` and `swap` print full oracle text
  and produced the fewest bad calls; `suggest-homes` handed out KEY/role-player labels
  with no text at all, which is how a card was rated KEY for a deck whose engine it mills
  away. Keep it that way. [G-52]
- **A CAPABILITY THAT WORKS AND IS NEVER REACHED is invisible to every correctness
  gate.** Every gate verifies a model is right; none can see a command nothing runs.
  `check_commands.py` closes it — every subcommand and script must be invoked by a skill,
  called by another module, or exempted WITH A REASON, and a stale exemption is itself a
  failure. Coverage requires a REAL call, not a prose mention — on ALL THREE paths: the
  script half accepted any filename mention until 2026-08 (two of `build_pool.py`'s three
  were warnings NOT to run it) and wants `python3 scripts/<fn>`; the Makefile half matched
  COMMENTS until BS4-25; and the SUBCOMMAND half counted a caution ("never run `deck.py
  sync` blindly") until BS4-09. **That last one is where the obvious fix was wrong**:
  demanding the executable shape there would have failed 27 of 34 live subcommands, since
  the skills write 30 of their references bare and only 3 sit in fenced code blocks — so a
  caution CLAUSE is suppressed instead, which measured as costing zero coverage.
  **MAKEFILE TARGETS joined the gate at BS8-25**, and its first run found `make postedit` —
  G-69's after-every-deck-edit tail — reachable from NO skill: the Makefile had only ever
  been an INPUT to the script half's proof. The commit tail runs it now. [G-53]
- **A SET plus a sort key that can TIE is a nondeterministic output.** Tied themes left
  in set-iteration order made an unchanged build produce different output every run.
  **Before sorting anything derived from a set, ask what happens when the key ties** —
  make the key a total order. **First LIVE violation, 2026-08-12: `deck.py similar`
  answered differently on every run** (five `PYTHONHASHSEED` values, five outputs) —
  `_deck_central_weights` built its weight vector by iterating `_central_themes()`, a
  SET, and the display truncates to `shared[:5]`, so WHICH themes you were shown changed
  run to run on the exact ✦ SPECIFIC overlaps G-47 says to grade from. **The fix is the
  KEY, not the return type**: two callers do `ctags & _central_themes(...)`, so making it
  a tuple is a TypeError. Fix the ORDER where order is consumed, and remember a float SUM
  over a set is the same bug wearing arithmetic. **ENFORCED since 2026-08-12 by
  `tests/test_determinism.py`** (7 commands × 2 `PYTHONHASHSEED` values, byte-compared).
  It sits in PYTEST, not `check_all`, for G-55's reason — it needs separate interpreters —
  so `make check` alone misses this class and `make verify` catches it. [G-54]
- **NO GATE BUILT AN ARGPARSE TREE, so a broken `--help` was invisible** for four days
  with three green workflows. `check_all` imports `deck` as a MODULE and calls its MODEL
  functions — 18 of them (re-counted 2026-10-03), and **zero `cmd_*`**, which this rule claimed for a year: the
  untested surface is therefore the whole COMMAND layer, not just the argparse tree.
  `tier --to` pairing a filler with a cut that undid its own gap (2026-08-24) lived
  exactly there. The CLI is covered by `tests/test_cli.py` and a CI smoke step. Note argparse renders help through `help % params`, so **a bare `%` in a
  help string raises — write `%%`** — and the top-level help expands every subaction, so
  one bad string takes the whole `--help` down. [G-55]
- **`swap --apply` records the decision to `recommendations.csv`** — where `cuts` ranked
  the card you cut and whether `suggest` surfaced the add, captured against the PRE-swap
  deck. `deck.py feedback` reads it back and **leads with the DISAGREEMENTS**, because an
  agreement is contaminated by the shortlist's own influence. REPORT-ONLY, and it must stay
  so: `tests/test_recommendations.py` forbids a scoring function reading the ledger — 7
  functions scanned, the DELEGATES (`cut_keep_score`, `_weakest_cut`) included. Recording
  never blocks a swap (any exception is caught AFTER the deck file is written). An UNDONE
  swap is not a decision either: `swap --undo` removes its own row (one step — after any
  other edit it refuses, and the remedy is an ordinary reverse swap). **A swap
  applied only to MEASURE something still leaves a row** — use a dry run or a scratch copy,
  which since 2026-09-06 can live OUTSIDE decks/: `find_deck(id, allow_path=True)` lets the
  21 read-only commands take an existing `.txt` path, so a measurement needs no temporary
  variant that INV-04 and every roster view count as a deck. WRITERS never take a path.
  **`swap_outcomes` joins the ledger to `matches.csv`** — the one signal these models cannot
  influence — banned from those same seven functions for a STRONGER reason (a win rate looks
  like ground truth), split per DECK, refusing to read under 20. G-57 governs it. [G-56]
- **Match results are FREE from `Player.log`, and the two lines AROUND the result JSON are
  the load-bearing halves.** `finalMatchResult` carries the outcome and both seats but NOT
  which seat is yours; that is only in the `Match to <userId>:` prefix, so a paste of the
  JSON alone is unparseable and the parser SKIPS rather than guessing — a 50%-accurate
  record is worse than an empty one. **`courseId` is NOT a deck, it is the AVATAR
  cosmetic**; the columns are `My Avatar` / `Opponent Avatar`. The deck you played is in
  **`EventSetDeckV3`**, joined on TIMESTAMP and resolved `--deck` → `#: arena:` header →
  the name's leading NUMBER, with the run PRINTING the route AND the two integers behind
  each W/L (G-52). **Two reason fields and only one carries information**: `Reason`
  (`matchCompletedReason`) is `Success` for every match that COMPLETED — 58 of 58 — while
  `Ended By` (Game vs Concede) varies and is most of the signal at low n. **Read with
  restraint** — under 20 matches `--report` refuses a percentage. The per-deck split
  CANNOT reach that floor at 111 decks (best row n=8), so it also POOLS, which answers a
  different question: whether YOU are winning, never whether a deck is good. **Hand
  rows carry `manual-` ids; the watermark excludes them by `is_manual_id` (BS8-03).** [G-57]
- **NEVER widen `#: colors:` for a HYBRID card, and never reject a card for a widening you
  do not need.** Both halves were violated in one cycle: 26b's header was widened to UBR
  for `{B/R}` Bullseye, and Don & Raph was kept OUT of mono-blue 47 because its R identity
  "would widen `#: colors:`". `deck.py mana` already prints "identity has R (hybrid — paid
  on-color)" and `preflight` reads "castability PASS (+1 hybrid stray, ok)". Widening is
  WORSE than unnecessary: a wider baseline stops flagging a genuinely off-colour card added
  later. **The distinction is HYBRID vs GOLD and only the printed COST shows it** —
  `Color(s)` is identity and reads the same for both. Read the cost from `card-mana.csv` /
  `deck.py mana`, never from identity. **BULK-TRIAGE VARIANT, the costly one: never sort a
  PILE on the `Color(s)` column.** Hand-filtering 111 cards that way binned nine as
  off-colour of which EIGHT were castable — five hybrids, plus `{6}` Ramos (identity from a
  MANA ABILITY) and `{U}` Bruce Banner / `{1}{U}` Norman Osborn (identity from a TRANSFORM
  cost); only Iroh was truly gold. The one-card rule is easy to hold and a 111-row filter is
  where it breaks. **`deck.py screen <id> <pile>` is the tool** — it prints the cost and
  reads castability from it; `/add-cards` requires it over ~10; the `tier --to`/`redundancy` fillers joined at BS8-05, `cross_deck_breadth` (Bullseye 13 → 34 decks) and the wishlist's `--rank`/`--suggest-targets` loops at BS8-14/36 — diff every `<= declared` site before calling the family closed. [G-58]
- **A TRIBE'S VIABILITY IS ITS PAYOFF COUNT, NOT ITS BODY COUNT, and changelings cannot fix
  the missing half.** Measured across eight tribes: Dragon 71 bodies / 20 payoffs (built as
  deck 49), Dinosaur 52/11, Vampire 69/3, Mutant 79/**2**, Demon 28/1, Plant 27/1, God 21/**0**,
  Leviathan 5/0. Mutant has the MOST bodies of any tribe considered and is unbuildable —
  body count is the number that is easy to measure and the one that does not decide anything.
  A changeling is every creature type, so it RECEIVES tribal effects and never provides one:
  ten changelings in a Demon deck give you eleven Demons and still exactly ONE card that
  cares. Count the payoffs first (search the effect shape per K-13 — "Xs you control", "for
  each X", "X spells you cast"), and only then ask whether the bodies exist. The inverse
  reading — that a deep tribe must be supportable — is what makes a shallow archetype look
  buildable right up until the deck has no reason to share a type. [G-59]
- **An `{X}` SPELL IS PRICED WITH X = 0, so a curve reading UNDER-reads any deck running
  several — and the distortion runs BOTH ways.** `mana_value` counts X as 0, which is what
  the rules say off the stack: right for castability and cast-on-curve probability, wrong
  as a CURVE reading. Deck 50a was misread twice in one cycle, in both directions, while
  its real curve barely moved. `stats` lists `✕ X-COST cards` with each one's BOOKED MV (MV 1 only for a one-pip X
  spell; X read off the FRONT face — BS11-71); `tier` prints an advisory.
  REPORT-ONLY and it must stay so — a new term in `tier_band` would silently re-grade the
  roster, exactly as the protection axis is kept out. **A CHEAT COST is the same distortion
  the other way (2026-09-06)**: an alternative cost books at the PRINTED cost, so Bygone
  Colossus (Warp {3}) read MV 9 and moved 56b's aggro floor. **IMPENDING was missing from
  that pattern until 2026-09-15 — it prints a COUNT between keyword and cost
  (`Impending 4—{1}{G}{G}`) — and since `effective_avg_mv` returns None when nothing is
  priced, SEVEN of the nine decks holding one printed no advisory AT ALL. Its cheap cast
  buys the permanent and its enters trigger but NOT a creature for N turns, which
  `impending_delay_note` DISCLOSES rather than gates; it was also the one member of that
  pattern missing from `CHEAPER_KW`, so ◊ and ⌁ disagreed. 0 floors moved.** **A
  REANIMATOR plays below its curve too** (`free_return_note`, 2026-11-29): `stats`, `tier`
  and `consistency` disclose the MV 5+ creatures it can return free, never priced. [G-60]
- **"EFFECTIVE AVG MV" PRICES ONLY THE PRINTED ALT COSTS, and said so nowhere (2026-09-14).**
  `effective_avg_mv` substitutes what `_ALT_COST_RE` finds — the ten printed alternative
  costs, Warp / Plot / Foretell / Impending among them — while `classify_cost` flags a much
  wider ◊ set (affinity, improvise, convoke, delve, evoke, "costs {N} less") that it never
  prices, because what those shrink by is a BOARD STATE the curve does not have. So deck 47,
  whose whole premise is a discount, printed "effective avg MV 3.51 against 3.54 printed" and
  meant the printed curve — a 0.03 correction on a list that routinely casts a {6} for
  {U}{U}. `unpriced_discount_cards` now says so at `stats` and `tier`, derived from the same
  two primitives the ◊ list and the effective figure already use so the three cannot
  disagree (G-40). **DISCLOSURE, never pricing** — report-only for G-25/G-60's reason, and do
  not "finish" it by feeding `tier_band`. **`_UNPRICED_DISCLOSE_FLOOR = 3` is p75 of its own
  axis, not 1**: across the **79 decks that print an effective figure** the unpriced count
  runs p25 1 / p50 2 / p75 3 / p90 5 / max 12, so a floor of 1 fires on 93% (the G-07
  saturation shape) against **38 of 79 (48%)** at 3. BOTH figures are registered in
  `figure_drift`, which is what caught the population move when impending joined.
  **Until 2026-11-02 it read keywords from a field `load_card_data` never carries**, so
  every KEYWORD discount (convoke, affinity, improvise, delve) was invisible to it while the
  ◊ list beside it named the same cards; it reads `load_keywords()` now (31 decks' counts
  rose). Its fourth reader since that day is `consistency`, which marks a cast-on-curve
  row `◊` and names the discount it books at the printed cost. [G-85]
- **BOARD PRESENCE IS AN AXIS AND NOTHING HERE MEASURED IT until 2026-09-18.** The tier
  floor reads interaction + card advantage, `cuts` reads theme fit and role credit, and
  `stats` counted creatures without ever asking how big they are — so a deck can clear an
  A floor on resilience while fielding nothing that ends a game, and the only way to see
  that was to hand-roll the sum, done six times in one session before `board_power`
  existed. It is a SEPARATE axis, not a restatement of the floor: **r = −0.147 against a
  ±0.188 noise band at n=112**. Roster distribution min 23 / p10 42 / **p50 63** / p90 123
  / max 229 (n=161, 2026-12-28). **REPORT-ONLY, and it must stay so** — a new `tier_band` term silently
  re-grades the roster, the reason the protection axis (G-25) and the X-cost advisory
  (G-60) are kept out and the reason the payoff-density term was simulated and DECLINED
  2026-09-03. `deck_quality_vector` publishes it, `tier_band` ignores it, and a test pins
  that two decks differing only in creature SIZE land in the same band. **THREE THINGS IT
  CANNOT SEE, disclosed rather than guessed at:** a printed `*`/X power is counted APART
  and never coerced to 0 (G-16), which is no corner case — **98 of 161 decks** hold one,
  so a bare sum would under-report on 61% of the roster; TOKENS and other created bodies
  read ZERO, so a card making two 3/3s contributes nothing; and VEHICLES are counted
  apart, not being creatures until crewed. Read the figure as a FLOOR on what the deck can
  present, never a ceiling. [G-86]
- **A COLOUR A LAND MAKES ONLY WHILE YOU CONTROL A LAND OF A NAMED TYPE IS NOT A FULL
  SOURCE, and until 2026-09-26 every count here read it as one.** Two templatings: the
  Verge cycle's second colour ("Activate only if you control a Mountain or a Plains") and
  the MSH basic cycle ("…or if you control a basic land" — Gathering Place, Training
  Compound, Dark Fortress, Gleaming Bastion). `lib.land_production` now reports them in
  **`gated`** (a subset of `free`, like `chosen`), and `deck.deck_source_profile` prices each
  by **`lib.gated_source_credit`** — the chance one of the two other lands you control on
  turn three carries a named type, the framing `_CHECKLAND_BASIC_FLOOR` already rests on —
  rounded per COLOUR. Enablers are TYPES, not names: a shockland enables a Verge exactly as a
  basic does. **Validated, not asserted**: on nine decks the tool's cast-on-curve change
  tracks a gate-honouring simulation within ~1 point on average, against the 4.6-point bias
  it removes. Roster: **93 of 114 decks** run a gated land; **42** changed source counts, all
  down; **0 tier floors moved** (the floor reads no sources). `mana`/`consistency` list each
  gated land with its credit. **The recommender half CLOSED 2026-10-06**: `suggest --lands`
  passes `_land_value` a per-colour `gate_credit` from the same `gated_source_credit` (the
  deckless `wishlist --rank` keeps full credit); 57 of 117 decks' #1 land pick changed, all
  a Verge that had tied an ungated untapped dual. The checkland gate reads typed nonbasics
  too now, one answer to "do I control a land of type X" (0 roster changes). **Residuals:**
  board-state gates (Spire of
  Industry's artifact, Gemstone Caverns' luck counter) are
  unmodelled and Leyline of the Guildpact is only disclosed (G-35); and a per-card "N% on curve" in deck prose is unaudited (G-26), so a figure
  quoted before this change may be stale without a warning. [G-87]
- **BEFORE DISMISSING A CARD, COUNT THE DECK PROPERTY ITS VALUE DEPENDS ON.** Four
  dismissals were overturned in one cycle, all the same shape — a card judged on its own
  text when the decision belonged to a number in the LIST. Michelangelo was called
  "circular, it needs combat damage" in the same commit that added Rogue's Passage to
  force damage through (the deck had SIX enablers); the power-as-mana dorks were called
  circular because "only Craterhoof pumps", in a deck running Colossification (+20/+20,
  not a win condition); Groundchuck & Dirtbag was cut as "a six-drop worth less than a
  two-drop" from the deck with 27 LANDS AND ONE CREATURE MANA SOURCE, which is precisely
  what its land-doubling reads; Agatha's Soul Cauldron was called "too narrow, needs
  exiled creatures" in the deck that SELF-MILLS four different ways. The control case is
  The Earth Crystal — rejected twice, correct the third time, with the card unchanged and
  the deck different. **State the count, then decide** (lands vs creature mana sources,
  trample grants, mill effects, counter sources), and when a card is parked say WHICH
  number would have to move for it to come back. [G-61]
- **BLIND MILL IS A CLOCK, NOT INTERACTION, and that is provable, not a matter of taste.**
  Milling M cards makes the opponent draw library positions M+1..M+D instead of 1..D, and
  in a random permutation any fixed set of D positions has the same distribution — so
  `P(they draw one of their k answers)` is IDENTICAL either way. Mill changes neither
  threat density nor access; it changes exactly one thing, the turn the library empties.
  Its payoff is binary, so it belongs next to the deck's other CLOCKS (turns-to-kill),
  never in its removal count. It is most tempting when you are behind on board, which is
  exactly when milling six does nothing about the threat killing you. **Three exceptions,
  all needing the mill to stop being blind:** SELECTIVE mill ("look at top X, bin one") IS
  interaction; mill + graveyard EXILE answers recursion (blue/colorless Standard: Ghost
  Vacuum, Soul-Guide Lantern, Wreck Remover, Mechanical Mobster); and a library already
  short. **The inverse is the G-42 shape** — blind mill FEEDS a graveyard deck. If the
  scorecard really says interaction, the fix is `suggest --needs` per G-38, not a mill
  card. Deck 51 is the worked case: its mill package is a second win condition. [G-62]
- **THE FRONT FACE AND THE STORED METADATA DISAGREE — ON EVERY COLUMN, AND IN EVERY
  INDEX.** G-02 is one member of a class that has produced bugs on five COLUMNS — cost,
  colour (identity hid 55 castable red cards — G-58), TYPE (deck 49 read 26 lands holding
  25; `suggest --lands` offered 81 back-face lands, G-37), name twice, rarity — plus the
  **Ask which face a column describes; alias an INDEX via `lib.alias_front` in a SECOND
  pass — NEVER in-pass with `setdefault`, which lets a DFC seen early claim the bare front
  key a distinct card owns (BS4-18 closed the last four, three of them indexing Scryfall
  RESPONSES and so invisible to the pool-reading scan) — key every name JOIN, a writer's
  too, on `_ms_key`, and read a `#:` header's card names through
  `deck._header_card_keys`.** Typed input passes through `lib.normalize_card_name` first,
  so `A /// B` reaches the same key as `A // B` — and a bare `//` inside a name (SP//dr)
  is left alone. The ingest writers and INV-01's key do the same since 2026-12-27. Gated by `check_dfc`'s registry, its AST scan for name-index
  BUILDERS and its editor-payload scan. That scan was POOL-scoped — hiding FOUR
  library-side indexes from a gate built for its own bug class (BS6-01) — and now covers
  both files; **a gate whose scope excludes the file the bug lives in is absent, not
  narrow.** It also needs a probe the index can HOLD: a pool-only probe passed VACUOUSLY. [G-63]

- **A reanimator's uncastable bombs need `#: uncastable-ok:`, and everything else's do
  not.** The castability lint and `tier_band` both model "you cannot cast this" as a build
  ERROR, which is right by default and wrong for a whole archetype: one five-colour bomb in
  mono-black 52a moved `preflight` READY→BLOCKED and the floor A→C, for a card working as
  designed. The header is OPT-IN and PER-CARD (`#: uncastable-ok: A; B`, semicolons, like
  `#: protect:`) — most uncastable cards really are mistakes, so the default stays a hard
  FAIL. An exempt card is still PRINTED by `mana` and counted in `preflight` as
  "(+N intended, exempt)"; it leaves the failure list, not the page. [G-64]
- **Never hand-write a deck line's `(SET) COLLECTOR#` — get it from `deck.py resolve`,
  and verify a freshly WRITTEN file with `deck.py resolve --check <id>`** (strict: an
  unheld printing FAILS there, where check_all keeps it soft — eleven hand-written
  numbers shipped wrong across the two 2026-08-21 drafts and only a hand-run diff
  caught them; /draft-deck Stage 4 now runs it).
  Those fields were validated by NOTHING: `1 Eaten Alive (ZZZ) 172` passed `legal`, passed
  `check` (which reported it OWNED, because ownership joins on the NAME), passed
  `preflight` READY and passed `check_all`. A deck file could be integrity-clean and
  un-importable at once, and deck 52 was written with `(FDN) 610` against a real 172. Now:
  a set code that exists nowhere is a HARD INV-04 failure; an unheld collector number in a
  real set is a SOFT warning. **`card-printings.csv` holds every Arena printing (2026-12-30,
  `build_printings.py`), so a real alternate verifies and only a typo warns.** To choose a
  card's ART: `deck.py printings "<card>"` lists each ARTWORK once (same-art
  reprints share a line; `--all` splits them), `deck.py set-printing <id>
  "Card=(SET) #" --apply` writes one; `--fix` leaves it alone. A basic's
  NUMBER is exempt — Arena prints several arts per set — but its SET code is checked
  (BS11-04). `resolve --fix --apply` takes a deck id, never a path, and rewrites only the
  `(SET) #` span. `deck.py legal <id>` lists both. [G-65]
- **`deck.py targets <id>` answers whether the deck holds TARGETS for its own gated
  effects** — MV caps ("reanimate a creature MV 4 or less"), sacrifice costs, count
  thresholds. Every other model here grades a card in ISOLATION, so a gate with nothing
  behind it is invisible (deck 52: 24 ways to return a creature, 8 worth returning, counted
  by hand). This is the automated half of
  G-61's "state the count, then decide". `✗ NOTHING` is a dead card; `⚠ thin` (≤3) is the
  shape to read. Counts exclude the card itself. Heuristic and report-only. **The TOKEN residual is CLOSED (2026-09-09)** — `_makes_token` counts
  a token PRODUCER as fodder (deck 58: 17, not 1). The rule it earned: **a report-only residual is priced at the
  surface that reads it, so wiring a primitive to a RANKING surface re-prices every residual
  it carries.** **Live residuals:** gates match reminder-STRIPPED text except the
  library-search family (`_TARGET_KEEP_REM`, where G-75's riders live), and a generic
  "create a token that's a copy" is not counted — what it copies is unknowable. Types come
  from the FRONT face (BS11-70: the whole `A // B` line made a flip-Saga a creature card and
  dropped `Artifact // Land`). **The MV-cap gate reads YOUR creature CARDS since
  2026-10-06** — a bare "mana value N or less" read removal as a reanimation gate. The typed
  non-creature cap ("nonland permanent / artifact card with mana value N or less") joined 2026-11-05.
  **Third section since 2026-11-02, the LEGEND RULE**: copy effects that keep legendary
  status vs the legendary share of what they copy (`⚠` at ≥67%, 8 of 37 decks).
  **Also since 2026-11-02: mana-spent, "if you control a <creature type>" and "if it wasn't
  cast" gates**; type presence stays OFF `unmet_gate`, where it doubled `suggest`'s "needs"
  rows with riders (G-40). [G-66]

- **A GATE THE DECK MEETS FOR FREE IS NOT A COST, AND EVERY MODEL HERE READ IT AS ONE.**
  G-66's `targets` counts CARDS IN THE LIST, so a card gated on a GAME STATE was invisible
  in **both directions** (2026-08-24: Ketramose needs seven cards in exile against **three**
  sources; Lake-town Toymaker's "drawn two or more cards this turn" is UNCONDITIONAL in the
  deck that draws one every turn, and it was one confirmation from being cut as conditional).
  `deck.py targets` prints a STATE GATES section reporting both ends (`CANNOT turn on` /
  `thin` / `free`), with proxies from `role_tally` so a gate and `stats` cannot disagree.
  **Only 2 of 6 families shipped** — lifegain, artifacts and drain are structurally always
  satisfied, and delirium MIS-PROXIES (it asks about the GRAVEYARD). **Two more landed
  2026-09-06**: HASTE-gated evasion (Speed; proxy = haste sources, 52 decks hold zero) and
  ATTACKS ALONE — the first INVERTED family: always reachable, so it fails by CONFLICT in a
  go-wide deck (`_STATE_INVERTED`, proxy = `_WIDE_CUES`; decks 3 and 55 on Team Avatar).
  **Residual: the live families are n=4 / 1 / 1 / 13** — read a band as provisional.
  **SPELL-TYPE payoffs joined 2026-11-29**: instant/sorcery and noncreature-spell payoffs,
  graded against that count PER 60 (deck 110 excluded eight by hand); FLURRY was measured
  and dropped, its proxy the wrong question, like delirium. [G-76]
- **A PREVIEWED SET IS IN SCRYFALL MONTHS BEFORE YOU CAN PLAY IT, and the pool took its
  printings.** Scryfall indexes spoiled cards immediately and `unique=cards` returns the
  NEWEST printing, so a reprint in an unreleased set became the ONLY printing the pool
  held — and `deck.py resolve`, the MANDATED source of deck-line printings (G-65), emitted
  it. Measured 2026-08-24: 114 pool rows dated in the future, **109 deck lines across 47
  files**, and two round-tripped through an Arena export into `card-library.csv`, so
  OWNERSHIP recorded an unreleased printing too. `build_pool`'s defaults now carry
  **`date<=now`** — the literal token `now` is load-bearing, since the freshness reuse
  compares `stamp_query == query` and a formatted date would refetch daily. A custom
  `--query` is NOT rewritten. **`resolve --fix <deck> --apply` is the repair half**
  (G-77: `--check`'s only remedy was a hand edit). Backstop: a `check_all` soft sweep on
  the POOL, since one report covers every craft recommender at once. **Residual:
  `Released` is still read only for rotation elsewhere — no per-card surface asks "is this
  out yet", so a stale or custom-query pool re-opens it.** **The INVERSE happens too**: Arena
  can release a set before Scryfall's date (Reality Fracture, 2026-09-30 against 10-02), and
  its cards cannot enter a deck file until `make refresh REFETCH=1` after that date. Queue
  such swaps in `#: notes:`; do not loosen the bound. **On the release day itself, CHECK
  THE POOL COUNT**: Scryfall's search sits behind a 16-hour Cloudflare cache, so the
  canonical `game:arena date<=now` URL served a pre-release copy and the refresh rebuilt
  the OLD pool silently (2026-10-02, Reality Fracture); an equivalent reordered `--query`
  is a different URL and fetched it. Unfixed in the tooling. A refetch can also MOVE an owned
  card's printing (2026-12-01: MBC); `build_pool` names it and `enrich.py --repoint` re-keys it. [G-79]

- **A CARD THAT GRANTS A KEYWORD IS A CARD ABOUT THAT KEYWORD, and the tagger only read
  what a card HAS.** Keyword tags came from Scryfall's `keywords` field, so a lord handing
  the team deathtouch carried no `deathtouch` tag and looked like a card with nothing to do
  with the deck built on it. **1,994 pool cards grant one of the twelve evergreens**, and
  for FOUR the granted case is the MAJORITY, so the tag tracked the exception (haste has since crossed to a FIFTH at 366 grant vs 359 have — a 7-card margin that can flip on any pool rebuild, so do not harden the count). `tags_for`
  reads grants from TEXT now (`granted_keywords`, reminder text stripped, opponent- and
  loss-scoped clauses excluded). Tags feed `cuts` / `suggest` / centrality (deck 31's Venom
  Connoisseur went fit 17 → 68) while `tier_band` grades on `role_tally`, which reads
  TEXT — K-14 diff **0 decks, 0 tier floors**. **The LIST itself was the evergreen set, so
  the same asymmetry stayed open one keyword over until 2026-09-02**: a card that HAD
  convoke was tagged, one that
  GAVE it was not. Five added (ward/convoke/affinity/prowess/flash) on two measured tests:
  already a live pool tag, and real granted instances. `cascade` passed the first, failed
  the second, LEFT OUT. 55 cards, 0 floors — re-run that diff on any addition. [G-80]

- **AN ADVISORY YOU CAN ONLY ACT ON BY A FORBIDDEN EDIT IS A HAZARD, NOT A WARNING.**
  G-05's `section_mismatch` correctly flags an add that inherited the cut card's
  `# section`, but the only way to act on it was to hand-edit the deck file — and G-65
  forbids exactly that. Relocating four lines by hand in one 2026-08-24 session invented
  two collector numbers (`(HOB) 26` for a real 24, `(HOB) 21` for a real 19), caught only
  because `resolve --check` happened to be run after. **`swap --section "<header
  substring>"`** now moves the line VERBATIM as part of the same write, so the printing
  fields cannot be retyped; it refuses an absent or ambiguous header BEFORE writing, and
  the warning now names it. **`deck.py move <id> "<card>" --section` (2026-08-27) is the
  standalone form** — relocating an ALREADY-written line used to take a swap-out/swap-in
  pair, which polluted recommendations.csv with rows that were relocations, not decisions.
  **When a warning's only remedy is a manual edit of a file the rules say never to edit
  manually, the tool owes you the mechanical form of that edit** — and since 2026-10-20
  (G-05) `swap` makes it itself when the misfit is an objective type fact. [G-77]

- **A SHARING CLAIM IS NOT A COMPARISON, and the citation audit suppressed it as one.**
  `_cites_as_history` treats any clause naming another deck as comparison context, which
  is right for "where deck 42 spends its splash on X" and WRONG for "only FIVE nonland
  cards are shared (X, …)" — the second asserts X is in THIS deck. Deck 43's tier block
  named a card it had not run in months. Narrow `_SHARING_CUES` carve-out; roster sweep
  returned 0 new hits. **The residual is bigger than the fix and is MEASURED, not
  guessed: `_RATIONALE_MIN_LEN = 9` hides every single-word card name shorter than that**,
  which is what actually hid `Erode` — lowering it to 5 surfaces 7 roster hits of which
  only 3 are real (43 Wolfbat, 42a Ahriman ×2 — all three fixed on discovery), and to 7
  gives 3 real against 2 false. Both rates would put permanent false warnings in
  `check_all`, which trains you to ignore the sweep, so **the floor stays at 9 and short
  single-word citations remain invisible**. Re-measure before changing it. [G-78]

- **A TUTOR IS WORTH THE NUMBER OF THINGS IT CAN FIND IN *THIS* DECK, and that number was
  checked by nothing.** Deck 76 ran ZERO basics while TWO cards searched for them
  (Bloomvine Regent's Omen half, Encroaching Dragonstorm) — found by the USER IN PLAY, by
  no gate, and the second had been ADDED the day before *on the fetched basics as its
  stated rationale*. `deck.py targets` now counts library searches and `check_all` sweeps
  the ZERO case. **Three build-earned constraints, all still live:** the gate is
  ZERO-ONLY (a thin count is editorial, an empty one is dead text); it SKIPS the
  saturating searches — an unconditional "search your library for a card" is always
  satisfiable, as are the creature/land/artifact type-wide ones; and it must NOT skip
  LANDS, which is where fetches live (its own test caught that omission, and the fix
  immediately found two more). **Read a hit as a claim about the SEARCH, never the CARD:**
  Hobbit Hole's basic fetch works in the decks where only its Halflingcycling rider
  whiffs, and The Masters of Evil is still a Villain anthem. [G-75]
- **A PATTERN SET IS A WHITELIST, AND A WHITELIST'S MISSES ARE INVISIBLE.** `_ROLE_PATTERNS`
  matches PHRASINGS, and Magic templates one effect several ways — so a card worded a way no
  pattern anticipates scores ZERO roles, and the tier floor, `cuts`, the quality guard and
  `check_all` inherit that as fact. The DEFAULT failure is a silent UNDER-count; a too-broad
  pattern OVER-counts just as silently (BS2-06). **A PATTERN hole is fixed and measured; a
  TAXONOMY hole (selection, hand attack, extra combat, taxing) re-scores the roster — triage by
  that line.** Three shapes recur, check them first: **reuse** (ask which rule a family takes),
  **family disagreement** (diff a family's members against each other — "dealS" vs "each DEAL";
  `destroy target nonland permanent` with no exile twin; MASS BOUNCE, 2026-09-18, where
  destroy-all and exile-all scored while return-all-to-hand scored NOTHING across 22 pool
  cards — 0 of 114 tier floors moved, and the regression test had to be a NEGATIVE
  assertion, since truncating the pattern makes it BROADER and a positive one passes), and **the proximity window**
  (2026-09-12: an intervening if-clause outran card advantage's 60-char span; 22 cards gained
  the role, THREE tier floors moved, and widening the window was measured and REJECTED for
  crossing into granted abilities — **fix the CLAUSE, not the window**). Its MIRROR, 2026-09-21:
  a topdeck-to-hand pattern drafted with a TIGHT span dropped ten cards reading *otherwise, put
  it into your hand* — the DESTINATION clause discriminates, the window was innocent. **Run the SUITE after a
  role-pattern change, not just `check_all`**: the roster figure sweep names every deck whose
  `#: tier:` prose still cites the old number (eight, that day). `check_roles.py` makes holes
  visible: read `role_baseline.txt` and `--tags` as a DELTA. Real-text fixtures. Hand attack
  left that hole list 2026-10-25 as a report-only line (G-25), not a role. [G-67]
- **A TOOL THAT REJECTS THE FORM THE PROJECT ITSELF WRITES DOWN.** Two bugs an hour apart on
  2026-09-01, one shape: the interface disagreed with an artifact the repo produces, and
  REPORTED SUCCESS. `wishlist.py --add` silently dropped `--target`/`--note` — they are
  `--rank`/`--budget` FILTERS and argparse shares flags across modes, so the add printed
  "Added 1 card(s)" and wrote BLANK cells, while **`/add-wishlist`'s own recipe names
  "Stage 2 — Set the Target" as a step no flag performed** (G-53 one layer up: documented,
  never built). It now stamps only the rows THAT RUN added — a re-add must not clobber a
  hand-set Target, so with `--target` it APPENDS the id (`82; 32`, 2026-10-07) — and REFUSES an unknown deck id before any Scryfall work (G-74's
  asymmetry). And ten deck dirs are ZERO-PADDED on disk while `find_deck` matched exactly,
  so `deck.py stats 06` failed for `decks/06-dead-or-alive/`: the id you read off an `ls`
  was the one form every by-id command rejected. `_norm_deck_id` normalizes BOTH sides, and
  **INV-04's duplicate-id gate was re-keyed to it in the same change** — `06` and `6` now
  collide, so the raw-keyed gate would have been blind to the one new way of making the
  collision it exists to catch. **Widen a resolver, widen its gate.** And STORE the canonical
  form: accepting `06` but writing it verbatim split one deck across two `--report` rows, so
  `--add`, `--deck` and `wishlist --add --target` now write `6` (BS11-33). [G-82]

- **A `#:` HEADER THAT LISTS CARD NAMES GOES STALE, AND UNTIL 2026-08-07 NOTHING CHECKED
  ONE.** `#: protect:` and `#: uncastable-ok:` are read by the tooling as INSTRUCTIONS, so
  an entry naming a card the deck no longer runs is a silent no-op — `cuts` excludes
  protected cards BY NAME, and the zero-protection flag prints "names N build-around
  card(s)" from the same list (deck 26b reported FIVE against a real four in its tier cap).
  `#: uncastable-ok:` is the more dangerous half — it SUPPRESSES a castability failure, so a
  stale entry is a disabled check. No gate saw the class: INV-04 validates LINES, the
  rationale audit reads PROSE. `deck.header_card_staleness` sweeps the roster inside
  `check_all` (soft — pruning is editorial); joined on `_ms_key` per G-63. **A scripted
  header insert must anchor on the REAL line (`^#: protect: <Name>`)** — prose quotes the
  header name in backticks, and on 2026-09-08 an insert before the first substring split two
  `#: tier:` lines; this sweep caught both in the same run. [G-68]

- **A BASELINE UPDATED BEFORE THE GATE THAT READS IT IS A MUTED GATE.** `make postedit`
  ran `check_roles.py --update-baseline` unconditionally and FIRST, so every new zero-role
  card was acknowledged before `check_all` could warn about it. **FIXED broad-scan-7: the
  acknowledge step runs LAST** (dashboard → `check_all` → `--update-baseline`). Because it
  rewrites the file from the CURRENT set, it NAMES every card it acknowledges and REFUSES a
  jump over `--max-new` (`MAXNEW`, default 8; `make postedit MAXNEW=40` for a bulk pass);
  `check_keywords.py --update-baseline` has the same guard. **When an acknowledge step and a
  warn step share one command, the ORDER decides whether the warning exists.** The other
  trap is the SOFT/HARD split: a new zero-role card is a soft warning locally and a HARD
  `test_check_roles` failure in CI — PR #169 (2026-09-08) went red on three deck-71 cards
  committed after `check_all` alone. The tail's `make postedit` is the acknowledge; run it. [G-69]

- **BUILDABILITY IS PER CARD NAME, NEVER PER LINE — one definition, `deck_requirements` /
  `deck_build_gap`.** A deck may list the same card on two lines, and owned counts are
  per-name (copies are fungible across printings), so "do I own this deck" must compare
  TOTAL need against TOTAL owned. `cmd_check` always did and said so in a comment — and a
  comment is not a mechanism: `app.py`'s `/decks` overview and `check_all`'s info summary
  each re-derived the question per LINE, so a deck listing 2+2 of a card owned 3 read
  "buildable" on those two surfaces while `deck.py check`, the dashboard and the deck
  editor called it short. Three implementations of one question, and the two that drifted
  were the two that copied the loop instead of calling it — the shape `check_agreement.py`
  exists to catch, in a spot it does not reach. `/decks` also counted LINES as `unique`.
  **When you find yourself writing a second loop over `cards` that compares against owned,
  call the helper instead.** [G-70]

- **A MEMOIZED TABLE IS SHARED STATE, and a helper that mutates its ARGUMENT will mutate
  it.** `_file_memo` hands every caller the same dict, and its docstring rested the whole
  memo on "every caller treats these tables as READ-ONLY — verified by scanning all of
  scripts/". Five sites in that same file were mutating them: `fetch_missing_mana` /
  `fetch_missing_rarities` write into the dict they are GIVEN, and `cmd_stats`, `cmd_mana`,
  `cmd_consistency`, `_do_swap` and `cmd_wildcards` were handing them the cached object.
  Invisible on a one-shot CLI run; in the Flask editor — one process, many decks — deck B's
  Stats tab computed its curve from costs deck A's Mana tab had live-fetched, so the editor
  disagreed with a fresh `deck.py stats B` depending on click order. **Pass
  `dict(load_*())` whenever a fetcher will touch it.** The transferable half: *a claim
  about all callers is only as good as the last person who added one* — the property is
  pinned behaviourally now (`TestMemoizedTablesAreNotMutated`), because a source scan is
  what failed. [G-71]
- **A CONTROL BUILT IN JAVASCRIPT IS A CONTROL ONLY IF IT GOES THROUGH `a11y()`.** Four
  times a click handler has been bound to a non-interactive node (collection pips I-01,
  editor tabs S-2, the triage Deck cell and card-finder chips in 2026-08) — **all in the
  GENERATED pages**, which `tests/test_templates.py` pins only where NAMED. Inside a table,
  a11y in `sortableTable`'s `onRowExtra`: `redraw()` rebuilds `<tbody>` every sort. The same
  files hide hardcoded colours (gallery's `#0f1115` track; the dashboard's mana tokens had
  no light value at all, BS6-02).
  **AN A11Y'D NODE IS NOT A11Y'D BEHAVIOUR** (`attachHover`'s focus listeners on bare spans
  — `focus` neither fires on a non-focusable node nor bubbles, BS6-03) **and a node carrying
  a STATE ITS ROLE CANNOT HOLD is not a control** (focusable `<h2>` + `aria-expanded`
  announced "heading level 2" and nothing else; the control is a `<button>` inside the
  heading since BS8 P-07). **Write a scenario step from the FEATURE, not from the fix.** **A STATIC A11Y GATE WAS MEASURED UNBUILDABLE — do not restart it**
  (three designs, every flag FALSE). The COLOUR half IS gated since 2026-08-26: a page must
  define every `var(--x)` it emits. Scenario 7 stays the a11y half's only coverage. [G-72]
- **A DECK'S REPO NAME AND ITS ARENA NAME ARE DIFFERENT STRINGS, and NEITHER is
  authoritative — so never gate anything on their agreeing.** Of 22 CORRECT `#: arena:`
  mappings, **8 DISAGREED** ("49 Big Draco" was repo deck 49 "Scaleforge"): the Arena names
  are FLAVOUR names, so a name-agreement check on the attribution path would block a
  correct attribution 36% of the time (the G-07 saturation shape). The leading NUMBER stays
  the only match key; the repo name is merely DISCLOSED beside a guess. `--sync-names
  --apply` is the RECONCILE half (adopted 12 on 2026-08-14) and is a **DRY RUN without
  `--apply`** (it wrote on its own until 2026-08-26). Four earned rules: identity is the
  **DeckId GUID**, never a card list (it changes the moment you tune); **typography is not
  a rename**; a variant keeps its `<parent> — <variant>` prefix, and renaming a PARENT
  orphans its variants — flagged, never cascaded; a rename **strands prose citations** (50
  of 106 decks are named in another's prose). **The divergence REGROWS** from client-side
  renaming, so today's agreement is a snapshot, not a reason to add the gate — docs cite it
  with examples that now read as agreements *because* the sync ran. Re-measure first.
  The rename test strips only the REPO's gloss (`_rename_key`), so an Arena-side
  "(old)"→"(new)" is a rename; a parent that only prefixes a WORD ("Dino"/"Dinosaur") is
  not stripped from a variant (BS11-37/38). [G-73]

- **THE RESULT LINES CANNOT SEE WHAT YOU FACED OR WHY YOU LOST; THE PLAY-BY-PLAY SEES MOST
  OF IT; a PHONE GAME never reaches the desktop log at all.** Since 2026-09-27
  `scripts/mtga_extract.sh` (the Mac's `~/mtga-logs/extract.sh`, embedded VERBATIM in
  `/log-matches` and pinned by a test) reduces each game's game-state stream to one
  `[MTGA-GAME]` line, and the parser fills On Play (BLANK cells only; a
  typed value wins and a disagreement is reported), mulligans, Turns (Arena counts BOTH
  players' turns), opponent colours and cards (names cached in `arena-cards.csv`).
  Opponent ARCHETYPE and why you lost stay hand-only —
  so `--apply` prints a ready `--annotate` line per new loss and `/log-matches` Stage 1d
  asks for the word; never fill one in yourself. **`Suggested Why` (2026-11-02)** is a
  guess from three rules registered before any data (keep / screw / flood, the last two
  from per-turn land counts); only `--accept` after the owner confirms moves it into Loss
  Reason, and `--review` rates each rule from 20 confirmed losses. The paste is anonymised (`ME`/`OPP`). A match to throw out is `void=<why>`, never a deleted row — the next paste re-adds it.
  **Which writer depends on whether Arena logged the match**: `--add` for one it never
  saw; **`--annotate` (`<matchId> …`) for one it DID** — it UPDATES, where `--add` would
  append a SECOND row, since a hand row has no matchId to dedupe on. The **loss vocabulary
  is CLOSED so it can be COUNTED** (`flood screw slow answer removed keep misplay
  outclassed`). Validation is asymmetric: an unknown DECK or matchId is REFUSED, an
  unknown `why` is warned and RECORDED. The dashboard's **"Log a match"** panel does
  both from a phone — it is STATIC, queues in `localStorage` and hands back lines, and
  emits only the id, so a misparse there cannot corrupt a stored W/L. [G-74]

- **AN EARLY DROP THAT ONLY MAKES MANA IS NOT A CLOCK, and `early_drops` counted them
  alike.** A turn-two mana dork and a turn-two beater are one number to
  `deck_quality_vector`, so "nine early drops" was leaned on in chat as a curve argument
  for deck 59 where FOUR of the nine tap for mana — the misread came from the tool's own
  figure and reversed on a hand recount. Worse one layer down: `_clock_score`, the term
  that lets an **aggro** plan substitute speed for the interaction the floor demands, read
  the count WHOLE — a ramp deck declaring `#: plan: aggro` would collect full clock credit
  for a board that does nothing (the deck-56a shape: an input that looks like a description
  and behaves like a grade). `_MANA_SOURCE_RE` splits them off the card TEXT; `quality` /
  `tier --to` render `9 (4 mana sources)` and the clock counts THREATS. K-14 diff: **0 of
  114 decks change band** — no aggro-plan deck is mana-dense today, so this buys nothing
  now and stops a future one buying a band. SIX decks read mana-dense; deck 17 is 12 early
  drops of which **6** are mana, a different deck than "12". The bare int still feeds
  `tier_band` and the F10 guard, like `count_conf` (G-48). A curve averaged over ZERO priced
  cards is no data, not 0.0 (`avg_mv_n`, BS11-72), so it earns no clock credit. [G-81]

- **THE TEST SUITE MUST NOT WRITE THE REPO'S OWN DATA, and for weeks one test did on every
  run.** `test_app_editor`'s no-Origin `/api/revert` probe ran without the fixture that
  repoints `app.DEFAULT_CSV`, so each pytest run restored the newest `.bak` over
  `card-library.csv` — UNDOING the last library write. Invisible because the newest backup
  usually held the same bytes; on 2026-10-01 it discarded a `tag_synergies --merge` twice,
  once through the SessionStart hook's suite. **Two guards now:** an autouse fixture gives
  every editor test a COPY of the library and mana files (opt-OUT, since opt-in is the
  shape that failed), and `tests/conftest.py` fingerprints the canonical data files, every
  deck file and the `.bak` NAMES beside them, failing the session if any moved — the
  `.bak` half catches a revert that restores identical bytes. **Never edit data or deck
  files while a suite runs** (the guard fails it, correctly); if it fires, `git checkout
  -- <file>`, delete the new `.bak`, and give the offending test a path fixture. [G-88]

- **A BUILDER PAGE IS TEMPLATE + DATA, AND THE REASON IS THE ONLY THING STORED.** A pile
  graded against decks lives in `builds/<slug>/build.json` (decks, piles, placements,
  reasons, verdicts) and renders through `scripts/builder.py` + `scripts/builder_template.html`;
  oracle text, owned counts, roles, each deck's floor / interaction / sources and `cuts` ranks
  are DERIVED at render. **A reason or VERDICT star is graded against a deck VERSION** (`graded_at`, a
  list hash); `builder.py check` and a soft `check_all` line call it stale only when a card
  that entered or left the deck is its own card or is NAMED in its reason. Re-read it, never re-stamp. **A card has ONE name on a build** (the full `Front // Back`). **The theme-fit grade is
  NOT shown**: it misreads graveyard polarity (G-42). **The page edits nothing**: a pick is a
  request; `builder.py apply <slug> --db <dump>` turns the board's picks into a checked plan
  (dry run; `--hold <card>` skips picks), writes it with `--apply` (swaps via `deck.py swap`;
  unpaired picks reach recommendations.csv), and leaves a `cleanup.json` (send its `batches`) that moves settled
  marks to the record's `done` history and logs what landed. **Write a board record with
  `update` of your own fields only** (`reply`/`replyTo`, `sug`, cleanup) — the page likewise
  sends only what the owner changed, so neither erases the other. `update` DEEP-MERGES maps, so a
  smaller `pair` clears nothing: send `{"__delete__": true}` (the page writes `null`). Suggested cuts are `sug`,
  never picks. Hidden roles sit beside the counted figures, never in the floor (G-25). Restyle
  the TEMPLATE; republish with `builder.py publish-plan <out>` (the
  page AND its changed images, then `--mark`). **"Use this art" is a pick too** (`art`): `apply` writes that printing (G-65). A deckless pile boards on a SEED (`new --seed`, then `attach`). `/pile-analysis` Stage 6 owns publishing and the request queue. [G-89]

## Known Issues

Same convention as above — `[K-nn]` resolves in `docs/gotchas.md`.

- **An unindexed keyword is a HOLE every tag-gated predicate inherits**, not an inert
  gap. The acknowledged-but-unindexed list is `scripts/keyword_baseline.txt`. Triage a
  new set's keywords PER KEYWORD, not in bulk — of the ten this rule used to list,
  SEVEN were themed in 2026-08 (vivid→multicolor·payoff, job select→equipment·tokens,
  opus→spellslinger·payoff, increment→counters·spellslinger, infusion→lifegain·payoff,
  disappear→sacrifice·aristocrats, paradigm→exile cast·card advantage) and THREE were
  deliberately left, for three different reasons. **2026-11-02:** constellation → enchantments·payoff (the
  text-read enchantments theme, K-15's twin), battalion → go-wide·aggro, seek → card draw;
  ascend, conjure and partner stay baselined (no shared theme; Alchemy creation; deckbuilding only). **A keyword's reported COUNT is not
  its population**: Scryfall lists `Jump` on all 11 `Jump-start` cards, so mapping it
  would have put `evasion` on 11 graveyard spells for the sake of 2 real ones — the same
  source artifact that emits `Triple`/`Double`/`Somersault` off Tiered's mode names —
  and `undying`, added 2026-08-09, is the same shape: it reports 2 cards, of which the
  new one (Shadow of the Goblin) merely has an ABILITY NAMED "Undying Vengeance" and no
  Undying mechanic at all. Baselined, not themed.
  `tiered` is a COST SHAPE, not a resource, and its six cards' effects already tag
  correctly from text. A standing warning is a decision nobody has made yet. [K-01]
- **A keyword maps to the resources it COSTS** — `forage` → `["graveyard", "food"]`, not
  `sacrifice`. Mapping it changed only 2 of 9 cards because the rest quote reminder text
  the TEXT rules already read; the keyword map exists for the cards that state a keyword
  bare, and that tail is invisible unless you check them. [K-02]
- **`tag_synergies.py` text-tags fixing + topdeck-value engines** so they stop hiding
  under `selection`/`tokens` (cast-from-top → `card advantage`; spend-as-any-color and
  `land token` → `ramp`; all-basic-land-types → `mana`). **Residual: a fixer whose value
  scales with colour count but whose text carries no explicit any-colour / basic-land-type
  cue is still invisible — grade those from full text. The type-naming half is CLOSED
  (2026-08-20): a card whose text names a CARD TYPE it interacts with but never is —
  Gilgamesh digging for "Equipment cards" — now carries that tag via
  `_TYPE_MATTERS_RES`, 285 tags across 203 pool cards, nothing lost. A "what does this
  card look for" read still beats the tags for the fixer half.** [K-03]
- **Never gate a predicate on a derived TAG — it inherits every hole in the tagger.**
  `_is_color_fixer` did, so the roster's two best fixers (keying off unindexed Vivid) read
  as non-fixers and `suggest-homes` proposed cutting the BETTER fixer. Read TEXT, in
  mana/land-type context, and exclude reminder text. When a gate blocks a fix, check
  whether it encodes the intent or merely the old implementation. (Vivid has since been
  themed — which does not retire the rule, it demonstrates it: reading TEXT is what made
  the fixer overlay survive the keyword being unindexed, and will again.) **G-80 is this
  rule one layer over and the costliest instance:** `cuts`' fit term is gated on derived
  tags, so when the tagger read only the keywords a card HAS, a deck-31 engine piece
  scored fit 17 and was offered as a cut. The user caught it; no gate could. [K-04]
- **`pay life` is a tagged theme** (360 pool cards, 2.2% — specific enough to build
  around): YOU losing life as a cost, plus the cards that only CARE. "Each opponent loses
  2 life" is a DRAIN effect — the opposite card, deliberately not tagged. [K-05]
- **CHECK `MECHANIC_RULES` FOR THE NAME BEFORE ADDING A THEME.** `heist` (cast a card
  that was THEIRS) was first drafted as `theft`, a name already taken by the
  "gain control of" rule — reusing it silently UNIONED two mechanically unrelated effects
  and destroyed the specificity that makes an idf theme useful, **with `check_all` green
  throughout, because a tag collision breaks no invariant.** [K-06]
- **`exile cast` is the SIBLING of `heist` and stays separate** — casting your OWN exiled
  cards (impulse / Warp / Plot / Foretell / Adventure, 282 pool cards). The two only look
  alike; a deck built on one gets nothing from the other. [K-07]
- **`keyword_frequencies()` counts DISTINCT CARDS, not rows** — the mana file keys a DFC
  under its full `Front // Back` name, so a two-faced card could contribute two rows and
  clear the one-card noise floor without a second card existing. [K-08]
- **`tags_for` and `classify_roles` must agree on the same text.** Three phrases
  disagreed, each leaving a card with a blank Synergies cell and therefore invisible to
  every tag-based recommendation. **The 2026-08-19 instance runs the OTHER way and is
  worse, because nothing is blank**: Dead Weight is tagged `removal` by the tagger and
  scored ZERO roles by the classifier — and it is the ROLE model that feeds `tier_band`
  (BS6-10). It is a GATE now: `check_roles.py --tags` sweeps the pool for it,
  baselined at 68 and soft in `check_all`, reading `MECHANIC_RULES` live, never a copy.
  **The rules read the CARD, not what it describes (BS8-31; `target_counts` joined 2026-09-09, minus the library-search family whose riders LIVE in reminder text)** — `sacrifice`/`removal`
  on reminder-stripped text, `reanimator` needs a graveyard→battlefield clause,
  `landfall`/`convoke` no longer map to `ramp`; `--merge` cannot REMOVE a stale library
  tag, so the pool is the corrected store. **THAT WAS TRUE OF THE FILE AND FALSE OF THE
  MODEL (BS9-01)**: `load_card_meta` was library-first, so every OWNED card fed
  `cuts`/`suggest`/centrality the STALE row (219 of 2,576; 105 of 113 decks). POOL-first
  now; a BLANK pool cell never overrides; `check_agreement._agree_synergy_store` holds it.
  **Two READERS kept the library-first order (BS11-41)**: `card.py` (`synergy_cell`) and the
  gallery (`load_pool_tags`) read pool-first now, and `load_card_meta`'s correction reaches a
  library row stored under a DFC FRONT name (10 cards, 8 decks had missed it);
  `check_agreement._agree_card_synergies` holds `card.py` to the model.
  **Residual: 353 pool blanks — a new theme for four cards is not the fix.** [K-09]
- **THE TAGGER HAD NO `artifacts` RULE AT ALL, the largest single cause of the median-rank
  finding G-22 records (added 2026-09-14).** Every `artifacts` tag came from the KEYWORD map (affinity /
  improvise / modular / craft…), so a card whose whole text is "artifacts you control get
  +1/+1" carried NO artifact theme — and `suggest` / `cuts` / `suggest-homes` / centrality are
  all theme-fit driven. **NOT an `_TYPE_MATTERS` entry**: that table's first pattern is
  `(a|an|target|…) <TYPE>`, which for artifacts matches **427 pool cards** — every "destroy
  target artifact", i.e. artifact HATE tagged as synergy (the G-42 shape).
  `_ARTIFACT_MATTERS_RE` matches **302 pool cards, 1.84%** — beside `exile cast` (1.79%) and
  `pay life` (2.2%), under the 3.86% `exile cast` was capped to avoid. **The `(?<!or )` /
  `(?! or creature)` guards and the `an|another|one or more` anchor are load-bearing**: without
  the anchor it matches "when THIS artifact enters" (every artifact with an ETB), and `artifact
  or creature` is **236 cards** of generic either-type text. Reads `_clean_text` (K-09). Pool
  tag 158 → 415; **0 of 112 tier floors moved** (G-80: tags feed cuts/suggest, the floor reads
  TEXT). **Its twin `_ENCHANTMENT_MATTERS_RE` (2026-11-02)** carries the same
  guards plus a count span that cannot cross a comma: 101 pool cards, 0.63%. Residual: BEING an artifact is deliberately untagged (~19% of the pool) — G-83's
  `cost_scale_resource` answers that from the TYPE LINE. [K-15]
- **After editing a tag pattern, regenerate BOTH derived tag stores** —
  `tag_synergies.py --merge` for the LIBRARY and **`build_pool.py --all` for the pool**,
  which re-derives every pool row's `Synergies` through the same `tags_for()`. Skipping
  the pool rebuild used to leave unowned craft candidates ranking on stale tags SILENTLY;
  since BS2-23 the pool's build stamp carries a content hash of the tagger AND (since
  BS4-37, narrowed by BS5-06) of `deck.ENGINE_THEMES`, which the tagger reads, so an edit to either
  defeats the freshness reuse and `make refresh` really does re-derive them. **That
  sentence was false for a year of stamps** — a pre-BS2-23 stamp had no hash and the reuse
  path never wrote one, so the check could not arm (BS3-02, G-18). VERIFY the pool
  actually changed after a tag edit; do not trust the step announcing itself. Never point
  `tag_synergies.py` or `enrich.py` at `card-pool.csv` — both write the library's 8
  columns and would destroy the pool's own. [K-10]
- **A few genuinely text-less vanilla creatures trip validate's blank-Card-Text
  warning** — expected, not an error. `card.py` / `deck.py text` label a resolved row
  with blank text "(no rules text — a vanilla creature (K-11), not a data gap)" since
  2026-08, so the blank no longer reads as an enrichment failure; only an UNRESOLVED
  card still says enrich/build. [K-11]
- **The functional-role breakdown and the castability lint are HEURISTIC, and they
  silently UNDER-count.** So every count carries its own uncertainty: `stats`/`tier`
  print `7`, `3 +2?`, or `8 +4? (3 unclassified)` plus a "⚠ Possible UNDER-COUNT" list,
  and card advantage splits `(N repeatable, M one-shot)` (a 1-3 quality SCALE was
  DECLINED). **Read the uncertainty, not just the number** — deck 40a was once graded on
  interaction 3 against a hand count of 7. `role_tally` is the ONE canonical counter, so the number
  `stats` shows is the number the tier floor grades on. **When editing a role pattern,
  run a roster-wide before/after diff**: three sweeps found large silent under-counts,
  and a card sorted into the WRONG bucket is harder to detect than one in no bucket at
  all. The castability lint reads the deck's `#: colors:` header, so a stale header
  manufactures phantom strays — a flag is a review signal, not a hard failure.
  **CONNIVE is an unread keyword here**, so a FLAT metric after a tune is not proof the
  tune failed. **The dated widenings since 2026-10-07 are in the long form; the latest, 2026-11-30
  (two passes):** a dig behind a COST, Urza's impulse, a WHENEVER fallback draw, Deep Space 9's
  upkeep cheat, a repeating graveyard recast, a DRAFT, library TUCK variants, and **3+ stun
  counters as REMOVAL** (1–2 stay tempo, the owner's call). The Paradigm keyword alone was
  measured and REJECTED. 0 floors moved in either pass. **Over-counts, same day:** an
  "if you do" LOOT is not card advantage, nor is a loyalty −6+ ULTIMATE's emblem a floor role;
  deck 48's floor A→B (claimed B), with the owner. Unread: a draw behind "tap an artifact; if
  you do" (Saheeli's +1). [K-12]
- **A LITERAL TYPE-NAME SEARCH CANNOT SEE THE CHOOSE-A-TYPE CATEGORY, and a false negative
  there reads as a finished answer.** A sweep for "Robots you control get" / "for each
  Robot" returned zero and an archetype was declined in writing as "bodies without a
  payoff" — but FOURTEEN such cards exist in those colours, five of them genuine lords,
  because they say "as this enters, choose a creature type" and so NEVER contain the type
  name. K-04 one layer earlier: that rule says do not gate a PREDICATE on a derived tag,
  this one says do not gate a SEARCH on a literal name when the effect is worded
  generically. **Search the EFFECT SHAPE, not the noun**, and treat a zero-result sweep as
  an unverified search, not a fact about the format. **`pool.py --regex '<shape>'` IS that
  search** (BS10-06) — a regex over oracle text with reminder text stripped the way
  `classify_roles` reads it (`--regex-raw` keeps it), composable with `--within` /
  `--legal` / `--type` / `--full`. Until it existed every such sweep was a hand-written
  heredoc, which is how a rule mandating the search kept being answered by a literal one:
  `--text` is a SUBSTRING match and always was. **G-84 is the automated half** — the
  44-card chosen-type family, now measured rather than asserted. [K-13]
- **`deck.py tribes` READ A CARD'S OWN NAME AS A TRIBAL REFERENCE — FIXED 2026-09-19, and
  the REUSE is the lesson.** A self-reference is a clause like any other, so *"Exile Spirit
  Water Revival"* made that draw spell a **Spirit payoff** and Winter Soldier a Soldier
  payoff; found in deck 16, where a phantom "6 qualifying Spirits" nearly became an argument
  for adding a Spirit producer — **a false positive on a VERDICT surface reads as evidence**
  (G-52). `tribe_payoff_refs` is now the one predicate `cmd_tribes` and its tests share, and
  it strips the name through **`strip_own_name`**, shared with `_upgrade_clauses`.
  **ROUTING IT THROUGH `_upgrade_clauses` WHOLESALE — the obvious G-40 move — WOULD HAVE
  EMPTIED THE LIST, not fixed it**: that helper LOWERCASES, and `_tribe_ref_re` is
  case-SENSITIVE because Magic capitalises types, so every payoff would have stopped
  matching at once. Share the primitive, not the pipeline. Roster diff: **367 → 336 rows,
  17 cards dropped, 0 newly admitted**, and Human Torch correctly keeps `Hero` while losing
  `Human` (which is only in his name). The worry that it would also drop real payoffs
  credited via their name **measured at ZERO** — a genuine lord has a second clause the
  token guard admits (Lathliss keeps Dragon on *"{1}{R}: Dragons you control get +1/+0"*).
  **RESIDUAL, measured and DECLINED:** BS8-33 discards a whole clause, so a lord that
  references AND creates in one sentence is under-counted; excising just the create-span
  admits 17 more at **12 real / 5 false**. A separate bug in the opposite direction — do not
  fold it in without its own measurement. [K-16]
- **THE TAGGER'S TRIBES COME FROM A REAL TYPE LIST, AND EVERY THEME HAS ONE SPELLING
  (BS11-75/78, 2026-10-02).** The tribal-payoff regexes chopped an `s`, so "Elves you
  control" minted `Elve` (and `Heroe`, `Allie`, `Werewolve`, `Dwarve` — 97 tags on 38
  non-types, plus junk capitals like `Nontoken`) while the payoff never got its real tribe:
  G-83's "Allies → allie" bug, one file over. `_resolve_tribe` now checks candidates against
  `_TRIBE_VOCAB` (Scryfall's subtype catalogs, embedded so the pool fingerprint covers it),
  including same-form plurals (Merfolk, Kithkin) and Mice/Oxen. **A new set's new tribe is
  untagged until that list grows** — `check_all`'s soft `unknown subtype` radar
  (`check_keywords.unknown_subtypes`) says so. And `Equipment`/`equipment` (plus Aura, Saga,
  Vehicle, Planeswalker, Food, Clue, Treasure) were TWO tags on 1,358 pool cards, doubling
  the theme's weight while a card with only one spelling shared nothing with the other:
  `canonical_tags` keeps the LOWERCASE theme spelling, in `tags_for` and in `--merge`.
  Same batch: `blink` ignores transform returns and earthbend reminders, `graveyard`
  ignores the crime / Role / madness reminders (a blanket reminder strip was measured and
  REJECTED — it dropped real descend/retrace/explore cards), and self-damage is not `burn`.
  Roster diff: **0 tier floors moved**, `cuts` top-3 changed in 10 of 114 decks. **Residual:**
  a SINGULAR reference ("a Dragon you control attacks") is still uncaptured — 492 tags if
  widened, a measured pass of its own. [K-17]
- **A DRAW REACHED BY PAYING A COST IS A DRAW — FIXED 2026-08-07, and the fix's SHAPE is
  the rule.** Every Card-advantage pattern was TRIGGER-shaped, so `+1: Draw a card`,
  `{3},{T}: Draw a card` and every planeswalker's draw ability scored ZERO (187 pool cards,
  24 of them planeswalkers). An activated ability is repeatable BY CONSTRUCTION, which is
  the same argument the `whenever` pattern already rested on. **What made it safe to widen
  was three exclusions taken from rules this module already stated, not invented:** a
  `(?m)^` LINE anchor (an ability owns its line, so a cost quoted inside REMINDER text —
  every Clue and Blood maker — stays out); `discard` in the cost span (rummaging is
  card-neutral, the same rule `_LOOT_RE` implements one clause over); and `sacrifice this`
  (consuming the source makes it a ONE-SHOT cantrip, which the cantrip rule already
  excluded — keeping those took the change from 24 decks to 58 and re-graded the roster off
  a flood-insurance land). `_LOOT_RE` also gained the SINGULAR pair, which had been excluded
  only by accident. Result: 18 decks up, 12 down, **interaction unchanged and ZERO tier
  floors moved**. Prefer that shape — measure the floors before widening a role bucket. [K-14]

## Cycle Workflow Config

The canonical shape of this section is defined by `setup-cycle.md` in
[claude-workflow-tools](https://github.com/robinchoudhuryums/claude-workflow-tools) — the
command that writes it. Keep the fields TERSE and in that shape: the vendored workflow
commands read them, so the field structure is load-bearing. Detail belongs in
`docs/cycle-config.md` under the `[C-nn]` anchor a field carries.

**Test Command:** `python3 scripts/check_all.py` — the deterministic integrity gate; it
exits non-zero on any hard invariant break. INV-01…04 plus **thirteen model-sanity
gates** (`check_rankings`, `check_colors`, `check_dfc`, `check_suggest`, `check_engines`,
`check_tier`, `check_patterns`, `check_commands`, `check_agreement`, `check_docs`, and the
soft `check_keywords` (+ its unknown-subtype radar, K-17) / `check_roles` / `check_themes` / rationale-and-flex sweeps) — plus
EIGHT further SOFT roster sweeps this list used to omit: wishlist target drift, the G-68
card-name-header staleness pass, the tier-mismatch pass, (2026-08-11) the `#~ note:`
figure sweep, (2026-08-19) the tag/role disagreement sweep (`check_roles --tags`) and
the committed-dashboard freshness check, and (2026-08-24) TWO more — the G-75
dead-library-search sweep (a tutor whose named resource the deck holds ZERO of) and the
G-79 unreleased-pool sweep (a card-pool row from a set that is not out yet, which every
craft recommender would price a wildcard for) — and (2026-09-02) a NINTH, the BS8-06
tier-floor-spread sweep (`deck.tier_floor_spread`: one floor band holding >85% of the
roster means the thresholds have stopped discriminating), and (2026-09-03) a TENTH, the
BS8-22 figure-drift sweep (`check_docs.figure_drift`: a MEASUREMENT a CLAUDE.md rule cites
as its evidence that no longer matches the data, with a tolerance on roster and ledger counts — it lived inside a gate that runs and was
itself reached by nothing but a hand run), and (2026-09-20) an ELEVENTH, the G-10
collection-freshness sweep (`check_all.collection_freshness_soft`: are the repo's OWNED
counts trustworthy — `lib.collection_stamp_note` had three states and three consumers and
this gate, the one that runs every session, was not one of them), and (2026-10-20) a TWELFTH,
the blank-legality count (`check_all.pool_legality_soft`: a pool row with no Legalities reads
as unverified, so a stale pool hides behind the honest verdict), and (2026-10-23) a THIRTEENTH,
the wishlist-printing sweep (`wishlist.printing_issues`: a row naming a `(SET) COLLECTOR#` no
pool or library row holds — the wishlist twin of INV-04's unverified-printing line). Two things to know
before touching it: it imports `deck` as a MODULE and calls its MODEL functions (no
`cmd_*` at all), so it never
builds an argparse tree — the CLI surface is covered by `tests/test_cli.py` and a CI smoke
step — and the reference-table loaders are memoized, which is what makes a roster-wide
sweep affordable enough to run automatically. What each gate guards, and the bug that
earned it: [C-01]

**Health Dimensions:**
- Data Integrity — CSV structure, no drift between library and derived files
- Enrichment & Tagging Accuracy — Scryfall-sourced fields and synergy tags
- Deck Tooling Correctness — deck.py / query.py / pool.py behavior
- Deck-Building Insight — mana (hybrid-aware), tribes, cost-nature, pool value
- Presentation & Interface — gallery/dashboard correctness and freshness, plus the
  interface layer `/broad-scan` Stage 3 grades structurally (keyboard/assistive access,
  empty-loading-error states, responsive posture, theme-token completeness, feedback on
  failure) across dashboard.html, gallery.html, templates/ and app.py
- Documentation Currency — README / CLAUDE.md / docs match the code and data

**Subsystems:**
- Data: card-library.csv, card-pool.csv, card-mana.csv, card-wishlist.csv, card-printings.csv
  (every Arena printing; feeds no score), matches.csv
  (LIVE since 2026-08-10 — 254 matches, 251 attributed across 60 decks, pooled 130-122-1 plus
  1 voided; the best per-deck row is n=16 (deck 79) against the 20-match floor after ten
  weeks, which is why `--report` also POOLS, and why the four HAND columns exist at all —
  G-74; Opponent Archetype is still EMPTY in all 254 rows and Loss Reason holds only 2
  (hand-annotated 2026-10-16), so scenario 11 remains the only thing that can prove that loop
  closes, while On Play is filled on 71 from the play-by-play, which reached its first real
  rows 2026-09-27), recommendations.csv,
  collection-stamp.json (written only by `import_collection.py --apply` — the date owned
  counts were last EXACT; absent until the first run, and since 2026-09-20 `check_all`
  says so once per session as well as every craft surface saying it inline) [C-02]
- Outcomes: scripts/parse_matches.py, scripts/mtga_extract.sh (the play-by-play reducer,
  also the Mac's `~/mtga-logs/extract.sh`), arena-cards.csv (Arena id → card name cache),
  recommendations.csv + `deck.py feedback` — the only subsystems that have seen a real
  game or a real decision [C-03]
- Ingest & Enrich: scripts/import_arena.py, scripts/import_collection.py,
  scripts/verify_ingest.py, scripts/enrich.py, scripts/tag_synergies.py,
  scripts/build_pool.py, scripts/build_printings.py, scripts/build_mana.py,
  scripts/reconcile_crafts.py, scripts/sheets_sync.py, scripts/scryfall.py, scripts/lib.py [C-04]
- Analysis: scripts/deck.py, scripts/query.py, scripts/card.py, scripts/pool.py,
  scripts/wishlist.py, scripts/validate.py, scripts/check_all.py + the thirteen
  `check_*.py` gates, scripts/keyword_baseline.txt, scripts/role_baseline.txt,
  scripts/tag_role_baseline.txt, **.github/workflows/integrity.yml** — the zero-dependency
  CI half: `check_all.py` plus the `--help` CLI smoke step that exists because check_all
  builds no argparse tree (G-55). Named here since 2026-08-26; it had lived only in
  `docs/cycle-config.md` prose, so the file list said CI ran pytest and nothing else;
  **scripts/session_check.sh** + `.claude/settings.json` — the SessionStart hook: runs
  `check_all --quiet` on every session start and the full pytest suite only when the
  HEAD tree of scripts/ tests/ Makefile pytest.ini changed since the last green run
  (signature in the gitignored `.cycle/.tests-green-sig`; `rm` it to force); `check_all
  --cached` keeps its own green-run replay in the gitignored `.cycle/.check-all-green.json`,
  keyed on the whole working tree plus the date (2026-11-07) [C-05]
- Presentation: scripts/build_gallery.py, gallery.html, image-manifest.json,
  scripts/build_dashboard.py, dashboard.html, .github/workflows/pages.yml,
  scripts/app.py, templates/, Makefile, scripts/builder.py + scripts/builder_template.html
  + builds/ (the Builder, G-89) [C-06]
- Testing: tests/ (40 test files + conftest: the markup-contract, CLI-entry-point and
  command-output, analysis-model, gate-pinning, shared-primitive and ingest layers, the
  2026-08 ingest-writer / sync-guard / resilience-layer / CLI-filter coverage of the
  formerly untested scripts, plus test_check_all.py, the gate runner's own mutation layer;
  test_app_editor.py, the editor's write-safety pins (importorskip'd on Flask);
  test_check_dfc.py, which pins the G-63 builder SCAN rather than the registry it
  feeds; test_writer_mutations.py, which runs each write-safety property against a
  mutant writer so the property is proven load-bearing; and test_gates_fire.py, the
  watched-it-fail layer for the seven gates that had none — so all thirteen model-sanity
  gates now have one; and test_dashboard_js.py, the CROSS-LANGUAGE layer running the dashboard's JS
  matcher under Node against `match_paste`); and test_tempo_sim.py, the `consistency --tempo` land-drop simulation (enter clauses on real text, closed-form agreement), test_land_planner.py and test_land_roster.py, the `deck.py lands` planner on it for one deck and many (G-90), test_printings.py (the Arena printing list and `set-printing`, G-65), and test_builder.py + test_builder_template.py, the Builder's data model, render/site and the page's own JS under Node against the deck model, requirements-dev.txt + requirements-app.txt
  (CI installs BOTH, and sets PYTEST_NO_SKIPS so a skip FAILS, at collection too since BS8-07 — installing only -dev
  silently skipped the editor's six write-safety pins on every run),
  pytest.ini, .github/workflows/tests.yml, + test_templates.py's TOKEN gate (a GENERATED
  page must define every `var(--x)` it emits — G-72 one file over), + conftest's
  REPO-DATA guard (the run fails if a test wrote a canonical CSV, a deck file or a `.bak`
  beside one — G-88; `test_conftest_data_guard.py` proves it under parallel workers, which
  `make test-units`, CI and the SessionStart hook use via pytest-xdist) [C-07]
- Decks: decks/

**Invariant Library:**
- INV-01 | card-library.csv has the canonical 8-column header, every row has 8 fields, no duplicate (Card Name — front face, so `A // B`, `A /// B` and `A` collide — Set Code, Collector #) printing, and Quantity Owned is blank or a non-negative integer | Subsystem: Data | Verify: scripts/check_all.py (via validate.py)
- INV-01b | Every card-library.csv row's Set Code is one some card-pool.csv printing carries — the library twin of INV-04's `bad_set` (BS8-34: a fabricated `(ZZZ) 999` printing became owned inventory with every gate green; the exact collector pairing is deliberately not checked, since the pool keys one printing per card) | Subsystem: Data | Verify: scripts/check_all.py (`check_library_printings`)
- INV-02 | Every Card Name in card-library.csv has a row in card-mana.csv | Subsystem: Data | Verify: scripts/check_all.py
- INV-03 | Derived reference files exist AND keep their own schema: card-mana.csv (Card Name/Mana Cost/Mana Value/Keywords), card-pool.csv (…/Rarity; Legalities+Released+Power+Toughness warn if absent), card-printings.csv (Card Name/Set Code/Collector #; the FILE is optional, absent only warns), gallery.html AND dashboard.html (each has usable CONTENT — non-trivial size + the `#data` island — since existence alone passed a truncated build) | Subsystem: Data/Presentation | Verify: scripts/check_all.py
- INV-04 | Every deck file under decks/ parses with no malformed card lines, AND every line's `(SET)` code exists in the pool, the library or card-printings.csv (a COLLECTOR # none of them holds, within a real set, is a soft warning), AND card lines under a `Sideboard`/`Maybeboard`/`Companion` heading and quantity-0 lines are malformed (deck files are the maindeck — BS11-05/73), AND the roster's ids are unambiguous — no two files claim one deck id, and no top-level decks/ directory is variant-shaped (`73a-…`), both of which let a by-id command silently validate one file while editing another | Subsystem: Decks | Verify: scripts/check_all.py
- INV-05 | Color(s) stores color identity; actual mana cost lives only in card-mana.csv | Subsystem: Data | Verify: design/manual
- INV-06 | Synergy tags are keyword-aware — regenerate after imports with `make refresh` (G-13: the Makefile is the ONE executable order, never retyped here; its tag step runs `--merge`, which preserves hand-curated tags, where `--force` replaces them) | Subsystem: Ingest | Verify: manual

**Policy Configuration:**
Policy threshold: 6/10
Consecutive cycles: 2

**Regression Scenarios** (manual walks; the Test Command above is the primary gate).
Scenarios 5–8 need **a person at a browser** — they are the perceptual and interaction
checks a code read structurally cannot make. `/broad-scan` Stage 3 emits new ones in this
format.

1. Ingest a batch | Subsystem: Ingest & Enrich
   Steps: `import_arena.py <file>` → `make refresh` → `verify_ingest.py <file>`
   Expected: check_all clean, gallery card count == library row count, and every pasted
   card present at the expected count. `verify_ingest.py` is the step nothing else
   covers — check_all proves the library is self-consistent, not that it contains what
   you pasted. [C-08]
2. Analyze a deck | Subsystem: Deck Tooling Correctness
   Steps: `deck.py check|mana|consistency|lands|tribes|stats|shape|legal|cuts|tier|tier
   --audit-rationale|redundancy|targets|text|verify <id>`, plus `feedback`, `suggest <id>
   --lands|--ramp|--interaction|--needs`, `screen <id> <names>`, and roster-wide `audit`
   / `suggest-homes` / `similar` / `resolve` / `rotation` / `pool.py --role`. Also
   `deck.py --help` and one subcommand help.
   Expected: no traceback; each command reports the axis it owns. [C-09]
3. Refresh derived data | Subsystem: Ingest & Enrich
   Steps: `make refresh` (never the steps by hand — the Makefile is the one executable
   definition of the order)
   Expected: check_all reports all invariants hold.
4. Edit via the app | Subsystem: Presentation & Interface
   Steps: start `scripts/app.py`, change a quantity and Save, add a card, open a deck (Decks →),
   change a card's quantity and Save; run `check_all.py`
   Expected: CSV + deck file updated, `.bak`s written, all invariants hold (INV-02 since
   an add appends a card-mana.csv row; INV-04 since a deck save re-parses cleanly). A
   deck save against a file changed underneath (e.g. a CLI `swap --apply` while the tab
   was open) is refused with a 409 "reload the page" toast, never silently overwritten.
   So is a REVERT from a collection page loaded before a CLI write (BS11-43); and a
   Remove followed by Revert leaves check_all green, the mana row restored (BS11-44).
5. Light-mode status colors | Subsystem: Presentation & Interface
   Steps:
     - Open `dashboard.html`, press `t` (or click the theme toggle) for light mode
     - Look at the roster-triage Action pills (TUNE / craft / review / ok)
     - Look at a deck card's build badge (buildable / N missing / N short)
     - Expand "Recently edited" — the +added / −removed delta lines
     - Paste any deck into the stale-deck panel — the in-sync / drifted text
     - Still in light mode, open a two-or-three-colour DECK: the Stats tab's "Color
       identity" bars and the Mana tab's "Strict color requirements" pip bars
     - Then `gallery.html` in a LIGHT OS scheme (it has no toggle — it follows the OS):
       the "Collection overview" bar tracks, each colour bar, and a card's ×N badge /
       set-code label
   Expected: green/amber/red read clearly against the LIGHT panel background, are
   distinguishable from each other and from body text, AND each pill still reads as a
   bounded CHIP — a visible fill and border, not a loose coloured word. The TEXT moved
   onto `var(--ok)` / `var(--warn)` / `var(--bad)` at I-03; the FILLS and BORDERS
   followed at S-9, via `color-mix` off the same tokens (they had been dark-tuned
   literals whose ~1.3:1 edge disappeared over a white panel). A washed-out pill means
   one regressed back off the tokens. **The gallery leg is NEW and its palette has never
   been rendered by anyone**: the bar tracks must read as a light neutral (`--track`, not
   the `#0f1115` literal they carried until BS5-10), every colour bar must be visible
   against that track (`--W…--C` are mid-tone in light mode — the dark pastels vanish on
   it), and the ×N / set-code plates stay deliberately DARK because they sit on card ART,
   so check their ink is still light-on-dark rather than dark-on-dark. **The DECK-tab leg
   is the same bug one file over** (BS6-02): the dashboard's `--W…--Cc` had no light value
   at all while their bar track flips near-white, so those two panels painted cream on
   white. Both pages now use the SAME mid-tone values — if one looks right and the other
   does not, one of them drifted off the shared set.
6. Phone width — dashboard AND editor | Subsystem: Presentation & Interface
   Steps:
     - Open `dashboard.html` at 390×844 (or a real phone); scroll top to bottom
     - Open the roster-triage table and the wishlist table
     - Open a deck modal from the section-nav and switch tabs
     - Then `make app` at the same width: the collection grid, `/decks`, and a DECK
       editor page — scroll each, and edit a card line's quantity
   Expected: the page body NEVER scrolls sideways; the wide tables scroll inside their
   own boxes; the section-nav strip scrolls horizontally; every grid is one column. In
   the deck editor each card line WRAPS — the name on its own row above the
   qty/set/№/status fields — and a long `#` comment line scrolls inside its own row.
   The editor leg is new: `templates/` had no breakpoints at all until S-3, when a card
   row needed 472px inside the 350px a 390px viewport leaves.
7. Keyboard-only traversal | Subsystem: Presentation & Interface
   Steps: in `dashboard.html`, using Tab / Shift-Tab only, reach a colour filter chip, a
   quick-filter pill, a roster-table sort header, **a Triage row's DECK NAME and a Card
   finder CHIP** (both mouse-only until BS5-02/03), a section header (collapse it with
   Enter or Space) and a deck's ⤢ opener; open the modal, Tab through it, press Escape.
   On a deck card's tab strip try ← / →, then check the card image appears on focus at
   **ALL THREE** preview surfaces — a wishlist card NAME, a card name in the roster
   CRAFT-PLAN table, and a card in the IMPACT grid ("cards that advance the most decks");
   re-Tab to the craft table after clicking a sort header. Then the EDITOR (`make app`, `templates/collection.html`) colour
   pips, and the DECK editor's (`templates/deck.html`) Analysis tab strip; remove a card
   line with its ✕ and watch where focus lands.
   Expected: every control reachable with a VISIBLE focus ring; Enter and Space both
   activate; ← / → move along a tab strip (S-2 made them real tablists); the card
   preview follows FOCUS, not just the mouse, **at all three surfaces — this step used to
   name only the wishlist one, which is the single site where it worked, so the walk passed
   over a feature inert at the other two for months (S-7, fixed BS6-03)**; removing a row leaves focus on the
   next row's ✕, never on `<body>` (S-6); Tab inside the modal never reaches the page
   behind; Escape returns focus to the ⤢ that opened it. The Triage deck name and the
   Card finder chip must BOTH filter the deck list on Enter AND on Space, and the Triage
   one must survive a SORT click (its a11y is applied per-redraw, so sorting and re-Tabbing
   is the real test). **Walk it once in each OS
   colour scheme** — the editor pages follow `prefers-color-scheme` since S-8 and no
   longer snap to forced dark mid-walk. The MARKUP half is pinned by
   `tests/test_templates.py`; what needs a person is the perceptual part. Full step list,
   the I-01/I-04 acceptance criteria, and the known SUCCESS-toast-cut-short-by-reload
   caveat: [C-11]
8. Editor failure feedback | Subsystem: Presentation & Interface
   Steps:
     - `make app`, open the editor, then STOP the server (Ctrl-C)
     - In the still-open page: edit a quantity and Save; click a card's ✕ and confirm;
       click Revert and confirm
   Expected: all three show a toast naming the failure. Remove and Revert used to do
   nothing at all — the rejected fetch died as an unhandled rejection right after a
   destructive confirm (F-02). This is that fix's acceptance test.
9. Log a session of matches | Subsystem: Outcomes
   Needs **a person with a real `Player.log`** — check_all never touches
   `parse_matches.py`, and its pytest layer runs against synthetic fixtures, so the
   end-to-end path is covered by nobody else.
   Steps: paste (or `cat`) an archive → `parse_matches.py <file>` (dry run) →
   `--apply` → `--report`; then rename a deck in the Arena client, play once, and
   re-run. Then the HAND path, which no log can exercise: `make log-match DECK=<id>
   R=L WHY=flood` (dry run, then `APPLY=1`), and the dashboard's "Log a match" panel
   on a PHONE — queue two matches, reload the page, confirm the queue survived, copy
   the block and feed it to `--add`.
   Expected: the dry run prints a `Deck attribution` block naming every Arena deck and
   the ROUTE that resolved it; re-running is idempotent (dedup by matchId); the rename
   re-maps in the SAME run, because header sync precedes the mapping. A match whose
   deck selection is missing stays blank rather than borrowing a neighbour's, and
   `--report` refuses a percentage under 20 matches. With `extract.sh` installed, each
   match whose play-by-play was captured also gets a `Game details` line — check its
   play/draw against what you remember, since an inverted seat read would flip every row
   the same way (first real paste, 9 games, confirmed correct by the owner 2026-09-27;
   still unchecked on a best-of-three). A loss with game details carries a `Suggested
   Why`; the first one after re-installing the 2026-11-02 extractor is the first real
   check of its land counts, so compare it with what you remember. Full steps + the launchd archive setup:
   `.claude/commands/log-matches.md`. [C-12]
10. Log-a-match panel — selected state and focus ring | Subsystem: Presentation & Interface
    Steps: open `dashboard.html`, expand "Log a match" (starts collapsed); click W, L, D
    and then Play / Draw; Tab into the Deck select, the Opponent input, each segment
    button and a queued row's ✕; repeat in the other theme (press `t`).
    Expected: the selected segment has a visible tinted FILL and an accent border, clearly
    distinct from its neighbours — not just a colour change in the label. Field labels
    (DECK, RESULT, ON THE, …) read as muted against the value. Every focus ring is the
    accent purple used elsewhere, and the ✕ ring is accent, **NOT red**. A fill-less "on"
    segment or a red ring means the panel regressed off the shared tokens. **This palette
    has never been rendered by a person with the tokens correct** — the panel was built
    against token names that did not exist (`--acc`, `--dim`, `--fg` for `--accent`,
    `--ink2`, `--ink`), so every one of them silently fell back to the browser default;
    `tests/test_templates.py` now fails the build on an undefined token, but what the
    corrected palette LOOKS like is perceptual and unverified.
11. Log-a-match end to end on a phone | Subsystem: Presentation & Interface / Outcomes
    Steps: at 390×844 queue two matches with different decks, a `why` and a note; RELOAD;
    confirm the queue survived; Copy all; feed the block to `parse_matches.py --add`
    (dry run, then `APPLY=1`); then `--report`.
    Expected: no sideways body scroll, one column, the queue survives the reload; Copy all
    either copies or focuses-and-selects the textarea with the "Select-and-copy the box
    below" toast (a `file://` open is not a secure context, so the fallback is the
    EXPECTED path, not a failure); `--report`'s manual-axis section shows a non-empty Loss
    Reason tally for the first time. The hand-only columns (G-74) are still empty in every
    row (C-02 carries the live count), so this scenario is the only thing that can prove
    the loop closes at all.

12. Dashboard first paint on a light-OS machine | Subsystem: Presentation & Interface
    Steps: set the OS to light, clear the page's `localStorage` (`mtga-prefs`), hard-reload
    `dashboard.html`; then reload once with JavaScript DISABLED; then in dark theme open
    the Log-a-match Deck dropdown.
    Expected: the page paints LIGHT immediately — no dark flash before the script runs, and
    light even with scripts off (BS8 P-04 added a head-script stamp plus a build-time
    `@media (prefers-color-scheme: light)` twin of every light token block). The native
    dropdown popup matches the DARK theme rather than rendering light chrome (`color-scheme`).
13. Deck-select type-ahead | Subsystem: Presentation & Interface
    Steps: Tab into Log-a-match → Deck; type `t`, then `g` then `d`, then `/`.
    Expected: the selection moves to matching deck names and nothing else happens. Until
    BS8-20 `isTyping` checked INPUT/TEXTAREA only, so `t` toggled the theme, `g` armed the
    jump prefix and `/` yanked focus to the filter — on a 115-option picker.
14. Palette and modal with a screen reader | Subsystem: Presentation & Interface
    Steps: with VoiceOver/NVDA, press ⌘K, arrow down twice, Escape; then open a deck's ⤢.
    Expected: "dialog, Jump to a deck or section", then a LIST of N options with the current
    one announced as selected as you arrow (BS8 P-06 put the rows in a `listbox` and drove
    `aria-activedescendant`); the deck modal announces the deck's name, not "dialog".
15. Section header — announcement AND appearance | Subsystem: Presentation & Interface
    Steps: with a screen reader, Tab to the "Triage" section header and press Enter twice;
    then LOOK at every section header in both themes.
    Expected: announced as a collapsible control whose expanded state changes (BS8 P-07 —
    the control is a `<button>` inside the `<h2>`; the heading stays a heading for
    heading-jump navigation and is no longer itself focusable). **The visual half is what no
    test can make**: the button is `all:unset` + flex, so the header must look exactly as it
    did — same size, weight and spacing, caret still hard right — and the focus ring must
    frame the header row rather than a bare word.
16. Deck editor unsaved-changes prompt | Subsystem: Presentation & Interface
    Steps: `make app`, open a deck, change a quantity, click "← Decks"; then repeat and
    click Save (which reloads).
    Expected: the first leaves a browser leave-page prompt (BS8 P-08); the SAVE reload does
    NOT prompt — the guard is bypassed once a save succeeds, as on the collection page.
17. Mini curve vs Stats tab | Subsystem: Presentation & Interface
    Steps: find a deck running a 0-MV nonland card; compare the deck card's mini curve "1"
    bar with the Stats tab's 0 and 1 columns.
    Expected: they agree. P-10 was FIXED at BS11-51 — both curves now draw a separate "0"
    bar when a deck has an MV-0 nonland. No roster deck has one today, so the fix is
    unverified on real data: this scenario confirms it the first time one is added.
18. Live-sync failure honesty, and a truncated paste | Subsystem: Presentation & Interface
    Steps: open `dashboard.html` in a browser with site storage blocked (or a Safari private
    window) and click ⟳; then paste a TRUNCATED deck export into the stale-deck panel.
    Expected: the sync says it could not store the snapshot and does NOT reload behind a
    "Synced live" toast (BS8 P-05); the paste reads "⚠ TRUNCATED? paste holds N of M cards
    — a fragment, not a drift" rather than "⟳ drifted — 0 added / 44 removed" (BS8-43).

19. Degraded analysis panels on the published page | Subsystem: Presentation & Interface
    Steps: open the deployed dashboard (or the committed `dashboard.html`); open six or
    seven deck modals spread across the roster; read the Legal, Cuts and Arena panels in
    each. Then run `python3 scripts/build_dashboard.py --out /tmp/d.html` and read stderr.
    Expected: no panel contains the text `[analysis error`, and stderr carries no
    `deck analysis failed for N/113` line. The build REFUSES success only when HALF or
    more decks are affected; below that it publishes, so before BS9-04 a 1–49% regression
    shipped to Pages with a green build and silent output — up to 57 decks. The
    sub-majority WARN added there is what a fresh run surfaces; this walk is what catches
    it on a page already published. `--out` writes a throwaway copy, so it is safe to run
    against the real data at any time. Since BS11-50 the Pages run ANNOTATES each `WARN`
    and the page's `[analysis error` count, so also check the latest deploy's annotations.

20. Dashboard JS-painted colours in light mode | Subsystem: Presentation & Interface
    Steps: press `t` for light mode; look at a deck card's colour pie, the roster
    colour-distribution bars, and a colour filter chip in its "on" state.
    Expected: every colour is a mid-tone visible on the white panel, matching the Stats
    tab's identity bars. Those three are painted from JS inline styles, which used hex
    constants that bypassed the light tokens until BS11-52 — washed-out pastels mean it
    regressed.
21. Leverage card and its nested link by keyboard | Subsystem: Presentation & Interface
    Steps: Tab to an impact/leverage card, then to its ↗ link; press Enter on each.
    Expected: the card shows a focus ring and toggles its filter; the link opens Scryfall
    and does NOT toggle the card (BS11-47: a bubbled Enter used to reach the card).
22. Toast legibility | Subsystem: Presentation & Interface
    Steps: trigger a live-sync failure (storage blocked), a copy, and a queued match.
    Expected: each message can be read in full before it disappears. Open: the dashboard
    toast clears after 1.7s (the editor's after 4s); it is a live region since BS11-45, so
    a screen reader hears it, but a slow sighted reader may not.
23. Variant row layout | Subsystem: Presentation & Interface
    Steps: open a deck that has variants, in both themes and two browsers.
    Expected: the badges inside each variant row (a native `<button>` since BS11-48) sit on
    one line aligned like the parent row, and the focus ring frames the whole row.

24. Collection search | Subsystem: Presentation & Interface
    Steps: on the published dashboard, open "Collection"; pick W and U; step the match mode
    through All of / Exactly / Castable within / Any of; switch Colours from to identity; set
    Pips to UU; copy the 🔗 link into a new tab; repeat at 390×844.
    Expected: the four modes give four different counts (All of excludes mono-colour cards;
    Castable within includes colourless and lands), the link restores the same search, the
    body never scrolls sideways, and a dashboard opened from disk still loads the data (it
    falls back to the published `collection.json`). The match logic is pinned under Node
    (`test_dashboard_js.py`); what needs a person is the controls and the phone layout.

25. Builder pages on Pages | Subsystem: Presentation & Interface
    Steps: open the deployed dashboard; follow the ⚒ header link and the Builder section's
    project card; on the project page switch theme (`t`), collapse the card pane (`p`) and
    hover a row; open Compare, select a pile card and press ⇄ on a deck card; mark one
    ownership correction and one "counts as interaction"; press `u`; open Your picks and
    Copy as text; repeat at 390×844 and keyboard-only. Then: set Verdict and Decision
    filters and sort by verdict; on the claude.ai board, reply to a note (Claude writes
    `reply`) and confirm it shows under the note, Accept one dashed suggestion and Dismiss
    another (a suggested SWAP must mark, or clear, both of its cards at once, and one `u` undo
    both), in Compare click a name in the swap package (its card image opens; ‹ › step through
    the package), press ✉ Tell Claude once (one comment naming the new marks; a second press
    with nothing new says so), check the deck panel's "N / 100 · K cuts to go" line, and mark a card WHILE
    Claude writes a reply to it (the reply must survive); on an added card open "Choose a cut", hover and arrow
    through it (the preview follows) and pick one; in Compare click a deck card (the pile
    card must stay selected); bulk-mark the shown cards, then press `u` once; queue a pile
    move from the pane; on a build of four or more decks open a row's ⋯ menu. Then a ONE-DECK
    build (`builder.py new <slug> --decks <id>`, rendered with `site` or `render`): open
    and collapse a verdict section, change the Pile menu, mark an add and watch the deck
    panel's curve, reload.
    Expected: card images load (hot-linked from Scryfall); ← Dashboard returns; the theme
    matches the dashboard's; the curve and conflict box update; undo reverses the last
    change; the copied block holds `swap --package`, ownership and hidden-role lines that
    `python3 scripts/builder.py picks <slug> -` reads back; no sideways body scroll on a phone.
    The cut list does not jitter under the pointer; one `u` reverses a whole bulk mark; the
    move shows "queued for Claude" and counts on the Add cards tab. The one-deck page opens
    on Compare with no pile tabs and no deck letters on its buttons; ✗ starts collapsed and
    a collapsed section stays collapsed after the reload; the curve moves with each pick.
    The Pages job refuses a listed project page with no data island, but how the page
    looks and feels is perceptual and unverified.

**Frozen Subsystems:** none.

**Deploy Command:**
Presentation: `.github/workflows/pages.yml` — rebuilds `build_dashboard.py` offline and
publishes `dashboard.html` to GitHub Pages on every push to `main`; the same job builds the
Builder pages (`builder.py site --out _site`) and refuses a missing picker or a data-less
project page.

Data + local tooling ship by commit/push (no build/release step). The
one deployed artifact is the roster **dashboard**, and since 2026-08-24 the workflow
INSPECTS the page it is about to publish (non-trivial size + the `#data` island, the same
two facts INV-03 checks on the committed copy) — nothing looked at it before — and since
BS11-50 turns every build `WARN` and the page's `[analysis error` count into run annotations:
`.github/workflows/pages.yml` rebuilds
`build_dashboard.py` offline and publishes it to GitHub Pages on every push to `main`.
`build_dashboard.py` restyles are **template-only** — the data pipeline feeding the
`#data` island is the source of truth and must stay untouched by any restyle. The
published page assumes a **2023-or-later browser**: it has long used `backdrop-filter`
and `aspect-ratio`, and S-9 added `color-mix` (Chrome 111 / Safari 16.2 / Firefox 113)
so the status pills' fills derive from the same token as their text. [C-10]

## Command provenance

`broad-scan`, `broad-implement`, `test-sync`, `sync-docs`, `health-pulse`,
`roadmap`, `sync-commands`, `targeted-audit`, `targeted-implement`,
`pr-review`, `regression`, `reflect`, `cycle-init`, `cycle-status` and
`cycle-resume` in `.claude/commands/` are copied **verbatim** from
[claude-workflow-tools](https://github.com/robinchoudhuryums/claude-workflow-tools)
— currently synced to template **v1.33.0**;
they stay project-agnostic and read everything from the Cycle Workflow Config
above. To update them, run **`/sync-commands`** with a path/URL to that repo (it
reports the template VERSION + CHANGELOG and diffs each file) and re-copy any it
flags OUTDATED — don't edit them here. They span the **Tier-1 loop** the project
runs (`broad-scan` → `broad-implement` → `test-sync` → `sync-docs`) plus **Tier-2
depth** (`targeted-audit`/`targeted-implement` for a single subsystem, `pr-review`
for per-change health) and the meta commands (`health-pulse`, `roadmap`,
`sync-commands`) and, since 2026-09-08, the **state-and-measurement** half of Tier 3
(`regression`, `reflect`, `cycle-init`, `cycle-status`, `cycle-resume`).

**THE TIER-3 REJECTION WAS RE-DERIVED 2026-09-08 AND SPLIT IN TWO.** It had read:
"deliberately NOT vendored — that two-axis-scoring ceremony outweighs its benefit at
this project's size". Two measurements retired half of that. **The ceremony was already
being paid**: `/health-pulse` IS vendored, so the two-axis scoring already runs here
directionally, and `/broad-implement`'s mandated summary block carries `NET SCORE`, so
**78 of 86 blocks already had one** — what was skipped was never the ceremony, it was the
AGGREGATION, and those 78 scores had never once been read as a trend. **And the state
layer was vendored half-open**: both implement commands WRITE `.cycle/STATE.md` in their
CHECKPOINT step while the commands that DEFINE and BOUND it were not vendored, so it grew
to **2,913 lines / 45 sections / 66 "Where I left off" headings** — against the
24-section, 347-line shape the template repo diagnosed as a defect in its OWN copy
(v1.29.0 F15) and fixed by splitting history out. A reader is told to consult it "before
re-proposing a rejected fix" and **39 decided-against passages were buried in it**. Split
the same way: STATE.md is the rolling 7-section file, `.cycle/HISTORY.md` holds the
narrative. **Keep STATE.md to those seven sections** — `/cycle-status` and `/cycle-resume`
read the FIRST match of each heading, so a second `## Where I left off` shadows the real one.
`/reflect` adds the one bucket the record lacks: **`Defensive` appears in 0 of 86 blocks
while 17 of 86 report a measured-zero roster impact** ("0 tier floors moved", "0 of 114
decks change band") — the project records that honestly every time and never aggregated it.
`/regression` is the blast-radius pass `check_all` structurally cannot make (it verifies
invariants; it does not ask what OUTSIDE the changed scope could break), and its step 4 is
Parallel Source-of-Truth Drift — this project's dominant bug class (G-70, G-35, G-30, G-63,
G-71, K-09). Cycle numbering starts at **8**, adopted from the scan number the blocks and
the BS8-nn anchors already use; `metrics.csv` is backfilled per cycle from the blocks that
carried a score, and `defensive_count` is blank there because it was never taken.

**`audit`, `plan`, `implement`, `systems-map` and `setup-cycle` stay DECLINED** — they
duplicate the Tier-1/Tier-2 loop this project actually runs, and `/setup-cycle` generates
a config far weaker than the hand-built one above. One measured caveat: `/audit` is the
only template command whose focus list names *parallel source-of-truth*, and **neither
`broad-scan.md` nor `targeted-audit.md` mentions it** (nor test-gap coverage) — this
project's scans have found that class repeatedly anyway, so it is found by instinct rather
than by instruction. **PROJECT_HEALTH.md was deliberately NOT created**: the Health
Synthesis (§6a) is a console prompt, not a vendored command, and `/health-pulse` is
read-only, so the file would sit empty while reading as a live status board.
The `.cycle/` state dir was never part of what was declined — this project uses one
(see "Session state" below). And **`systems-map` was re-tested, and the vendoring stays declined** — but
the MAP itself landed: **`docs/systems-map.md`** is a hand-written, TASK-first map (the
five things the user does: ingest · draft · tune+apply · prioritize crafts · log matches), not the
module map the generic Tier-3 command produces. That distinction is why the command was
still not worth vendoring: the module structure was never the friction. The map's
deliverable is the list of **reconciliation points** — every place a human must resolve
two answers by hand — plus the overlapping-answer inventory with MEASURED agreement
rates. Regenerate it by hand when a cycle adds a subcommand or a skill stage.
`check`, `refresh`, `add-deck`, `draft-deck`, `tune-deck`, `add-cards`,
`add-wishlist`, `roster-review`, `ingest`, `log-matches`, `pile-analysis`, and
`apply-changes` are project-specific. **A skill drifts behind the
tooling silently** — `/tune-deck` was still built around the command set it shipped with
and had no step for `consistency` (the probability layer), `engines`, `shape`, `cuts`,
`flex`, the protection axis, the role counts' own uncertainty, or the post-edit rationale
re-grounding. The load-bearing omission was the needs-aware `suggest
--needs/--interaction/--ramp/--lands`: plain `suggest` filters candidates to cards sharing
a synergy THEME and so structurally CANNOT surface removal or a land, i.e. the one
recommender a tune-for-interaction would reach for is blind to the fix. Re-read a skill
against the tool list whenever a cycle adds a command. `draft-deck` (BUILD a new
deck from scratch around a concept — survey the owned pool by role via `pool.py --role`,
scaffold the lines with `deck.py resolve`, then validate + tune for distinctiveness via
`deck.py similar`; the create-a-list counterpart to `/add-deck`, which INGESTS a pasted
list), `add-cards` (the cross-deck FIT PASS for cards you already own — it used to
catalog AND place, duplicating `/ingest`'s reconcile recipe and carrying its own copy of
the rebuild chain; cataloging now has one definition in `/ingest`, which runs the fit
pass itself whenever an ingest added NEW cards, so the half that actually decides
something stopped being the optional half), `add-wishlist` (intake UNOWNED craft targets to the wishlist —
add+enrich+Power-seed, set the home Target, do the cross-deck fit review via the
specific-theme-gated `suggest-homes`, audit), `log-matches` (record played matches from
Arena's `Player.log` into `matches.csv` via `parse_matches.py`, reconcile deck names with
`--sync-names`, then read the record with the restraint it needs — see G-57/G-73 below), and `apply-changes` (apply confirmed
swaps, run the F10 quality guard, re-ground the `#: tier:` prose via
`--audit-rationale`, verify + commit) **orchestrate the scripts, never
re-implement them** — the scripts stay the single source of truth so the skills
can't drift. `add-cards` is the OWNED-card counterpart to `add-wishlist`'s unowned
craft-target intake. **Every skill that WRITES ends with the shared verify+commit tail
in `docs/verify-commit-tail.md`** (check_all-first, the Co-Authored-By/Claude-Session
trailer, no model ID, branch-restart on a merged PR, and closing what it closed in
`.cycle/NEXT-SESSION.md`) — edit that one file to change the commit discipline for all.
**That sentence said "All" for a year and it covered 5 of 12** (2026-08-25 skill sweep):
`/ingest` and `/refresh` rewrite `card-library.csv` and every derived file and had NO
commit step at all — an ingest simply ended at its report and left the repo dirty —
while `/add-deck` carried its own one-line commit instruction and so inherited none of
the four rules. All three cite the tail now. `/add-cards` is the one that legitimately
does not: it writes nothing (it proposes; `/apply-changes` applies), and naming it here
as a tail-user was the claim that made the real gaps invisible. The tail's own header
lists the current writers — **add a new writing skill to that list and cite the file
from the skill in the same change**, since a skill only follows it if it SAYS so.

## Session state — where to look when resuming

A fresh session loads THIS file automatically and nothing else, so anything a
resuming session needs has to be named here or it is not found. That is not
hypothetical: this file's own recurring lesson is that a capability nothing reaches
is invisible, and a handoff nobody is told to read is the same failure one layer up.

- **`.cycle/NEXT-SESSION.md` — read this FIRST when starting fresh.** The current
  cycle's diagnosis, the agreed next task, the measurements not worth re-deriving,
  and the traps. It is written for a session with no context and supersedes the
  older blocks where they disagree.
- **`.cycle/*-analysis.md`** — a LIVE `/pile-analysis` working doc, if one exists.
  Carries that pile's decision framework, its standing error list and the
  consolidated swap plan; it is TEMPORARY and says so, and it is deleted once the
  swaps land. Named here because a fresh session loads nothing else, and the whole
  point of committing it per batch is that it outlives one context window.
  **Which docs are live, and which are due to be folded and deleted, is
  `python3 scripts/cycle_docs.py` (`--due` for the second).** Every doc's FIRST line is
  `<!-- status: OPEN|AWAITING-OWNER|DRAFTED|DONE deck=<id> since=<date> -->`, and `check_all`
  soft-warns on a DONE doc, a DRAFTED one older than 14 days, or a doc with no readable
  status. Until 2026-12-14 this paragraph carried a hand-kept list of 25 docs that no longer
  matched the folder (34 were on disk; calix's said IN PROGRESS for a deck already drafted).
  Folding moves a doc's durable findings into the deck's `#: notes:`. Every deleted doc is in
  `git log --diff-filter=D -- .cycle/`, including the four cleared UNAPPLIED on 2026-09-23 at
  the owner's instruction — a deliberate abandonment, not a completion (`.cycle/HISTORY.md`
  under that date). **A finished doc left in place reads as live to anything that greps** —
  the `docs/tooling-improvement-plan.md` lesson, one directory over.
- **The SessionStart hook** (`.claude/settings.json` → `scripts/session_check.sh`)
  prints `[card-library] … integrity: OK, N soft` and either a pytest result or
  "unchanged since last green run — skipped". A skip is a cached green, keyed on the
  HEAD tree of the code paths; a deck/CSV-only change does not rerun the suite, by design.
- **`.cycle/STATE.md`** — the ROLLING state of the CURRENT cycle, in exactly seven
  sections (Current / In progress / Completed / Pending / Open follow-on / Decisions
  made / Where I left off). `/cycle-status` and `/cycle-resume` read it, and they read
  the FIRST match of each heading — **a second `## Where I left off` silently shadows
  the real one**, which is how this file reached 2,913 lines before the 2026-09-08 split.
  Narrative goes to HISTORY.md, per-run summaries to `.cycle/blocks/`.
- **`.cycle/HISTORY.md`** — the completed-cycle narrative split out of STATE.md
  (45 sessions, newest first): what was completed, decisions made, and what was decided
  AGAINST. **Read it before re-proposing a rejected fix** — that is the half of the old
  STATE.md worth keeping, and it was the half being buried.
- **`.cycle/metrics.csv`** — one `phase=reflect` row per cycle (net score, production
  fixes, new failure modes, defensive count). `/reflect` is its ONLY writer for those
  columns; the implement commands write STATE.md, not metrics, so never add a row for an
  implement/plan/audit phase or the totals double-count. Cycles 2–8 are backfilled from
  the blocks that carried a `NET SCORE`; `defensive_count` is blank there because no
  `/reflect` ran and the bucket was never taken. `.cycle/estimates.csv` is its
  estimate-vs-actual sibling, header-only until the first `/reflect`.
- **`.cycle/blocks/*.md`** — one verbatim implementation summary per
  `/broad-implement` run. `/broad-scan` and `/roadmap` consume these in a FRESH
  session, which is why they live on disk rather than only in chat.
- **`docs/verify-commit-tail.md`** — the commit discipline every writing skill ends
  with. Live.
- **`docs/cycle-config.md`** — the long form of the Cycle Workflow Config fields (what
  each gate guards and the bug that earned it, the full subsystem file inventories, the
  full regression-scenario steps), keyed by the `[C-nn]` anchor. Its canonical shape
  comes from `setup-cycle.md` in claude-workflow-tools — keep the fields terse. Live.
- **`docs/gotchas.md`** — the long form of every Common Gotchas / Known Issues rule:
  the incident, the measurement and the reasoning behind each, keyed by the `[G-nn]` /
  `[K-nn]` anchor the rule carries. CLAUDE.md holds the rule and any live residual so a
  session can act safely without opening this; open it to find out WHY. Live.
- **`docs/systems-map.md`** — the TASK-first map, and **the router from what the user
  ASKED to which skill answers it**. Its five task sections are named for the five things
  Robin does — *Ingest new cards* (`/ingest`), *Build a new deck* (`/draft-deck`),
  *Refine a deck* (`/tune-deck` → `/apply-changes`), *Prioritize crafts*
  (`/add-wishlist`), *Log matches* (`/log-matches`, §5b), plus §5c *Work a pile on a page*
  (the Builder, G-89) — each with the real command path, per-command costs, and every
  **reconciliation point** where a human must settle two answers, plus the
  overlapping-answer inventory with measured agreement.
  **Open it whenever a request names a deck task in the user's own words** ("refine
  this deck", "what should I craft", "I opened some packs") — nothing else in this file
  maps an ASK to a skill, so an agent that skips it improvises the sequence. Measured
  2026-09-08: 15 of the 16 commands `/tune-deck` runs are independently named in Common
  Gotchas, so improvising recovers most of the TOOLS and none of the ORDER — and the
  handoff to the skill that writes is the step it drops. Live.
- **`ROADMAP.md`** — long-range ideas; regenerate with `/roadmap`. Live.
- **`docs/tooling-improvement-plan.md` — DELETED 2026-08-12**, and the reasoning is
  worth keeping for the next document like it. Findings F01–F15 had all landed cycles
  earlier, nothing referenced it, and one instruction had gone WRONG (F01 specified
  adding `lib.full_card_text()`, which was added, never acquired a caller, and was
  deleted as dead code). A status header saying "historical, do not follow" was tried
  first and is not enough: the file still read like a plan to anything that grepped it,
  which is exactly how a fresh session finds things. **A completed plan is not a
  record** — the record is `.cycle/blocks/`, which is per-run, dated and consumed by
  the workflow commands. Git holds the file if it is ever wanted.
