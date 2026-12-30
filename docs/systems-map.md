# Systems map — task-first

**Status: LIVE.** Regenerate when a cycle adds a subcommand or a skill stage.
The repo's size today (re-taken **2026-12-28**): 163 deck files, 4,948 owned
printings, a 16,461-card pool, 36 `deck.py` subcommands and 254 logged matches. The
reconciliation inventory in §6 and the measured agreement rates were last re-measured
**2026-09-03** (broad-scan #8, BS8-26 — the header had carried the 2026-07-29 measurement
at 64 decks while calling itself LIVE, which is the "a handoff that IS read and is wrong"
shape); re-measure them before quoting a rate as current. The WORKFLOW prose below is unchanged from 2026-07-29 and still holds; §5b was
added 2026-08-10 when match logging went from a written-but-unused tool to a live
workflow.

This maps the five things the user actually **does**, not the modules the code is
organised into. That choice is the point: the module structure
(`deck.py` / `lib.py` / `wishlist.py` / the gates) is already legible and is not where
the friction is. The friction is in composition — which commands to run, in what order,
and **what to do when two of them disagree**.

So the deliverable here is the **reconciliation points**: every place a human has to
resolve two answers by hand. Everything else is context for those.

---

## 1. How to read this

- **⚖ marks a reconciliation point** — two commands answer overlapping questions and
  the tooling does not settle it for you.
- Costs are wall-clock for a cold process, which is how a skill actually invokes them.
  They are small; **cost is not the friction in this repo** — the number of judgment
  calls is.
- A command that PRINTS a shortlist is never a verdict. The repo's standing rule is
  grade-from-oracle-text; the map does not repeat that per row.

---

## 2. Ingest new cards — `/ingest`

| # | Command | Returns | Cost |
|---|---|---|---|
| 1 | *route the paste* | which of 5 writers owns this data | — |
| 2 | `reconcile_crafts.py <export>` / `import_arena.py` / `import_collection.py` | dry-run diff, then `--apply` | <1s |
| 3 | `make refresh` | rebuilt derived data | **13s** no-change / ~5 min full |
| 4 | `verify_ingest.py <export>` | per-card present / at count / mana-covered | <1s |
| 5 | `card.py "<name>"` per new card | full text, legality, owned, decks | 0.3s |
| 6 | `deck.py suggest-homes "<name>"` per new card | ranked homes + a cut hint (a land: measured gain) | 3.1s; a land 15–35s |
| 7 | `deck.py check <id>` for touched decks | newly buildable? | 0.3s |

**Reconciliation points**

- ⚖ **Step 1 is the whole risk.** Five writers disagree about what a quantity MEANS —
  lower bound (`import_arena`, `reconcile_crafts`) vs authoritative (`import_collection`,
  which is the only one that can lower a count). Nothing detects a wrong choice
  afterwards: both outcomes leave `check_all` green. The skill routes it; a human
  answering "is this a deck list or a collection export?" is the actual gate.
- **Step 3 used to cost the same for a 4-card ingest as for a full rebuild** — ~10 min,
  re-pricing ~15.9k cards through Scryfall's rate limit. **Fixed:** every step now skips
  work it has already done, so a no-change refresh is **13s** (nearly all of it the final
  `check_all`) and needs no network, and a four-card ingest fetches four cards.
  `make refresh REFETCH=1` forces the full rebuild. No longer a reconciliation point.
- **Step 4 is the one nothing else covers.** `check_all` proves the library is
  self-consistent, not that it contains what you pasted; a card that never arrived
  breaks no invariant.

## 3. Build a new deck — `/draft-deck`

| # | Command | Returns | Cost |
|---|---|---|---|
| 0 | `deck.py coverage` (no concept yet) | decks per game plan; colours, play styles and tribes no deck plays, with possible commanders | 5s |
| 1 | `pool.py --owned --role <role>` (×7 roles) | owned cards by what they DO | ~0.5s each |
| 1b | `pool.py --within <colors> …` | the same survey scoped to what the deck can CAST (subset test — `--color` is a SUPERSET test and silently drops the gold cards) | ~0.5s |
| 2 | `deck.py resolve <names…>` | pasteable `<qty> Name (SET) #` lines | 0.4s |
| 3 | `deck.py text NN` | full oracle text of the draft | 0.3s |
| 3b | `deck.py resolve --check NN` | verify the WRITTEN file's `(SET) #` fields (strict; 11 hand-written numbers shipped wrong before this existed) | 0.4s |
| 4 | `deck.py legal NN` → `preflight NN` | construction lint → one-call gate | 0.3s → **~41s cold, ~0.2s cached** |
| 5 | `deck.py mana NN` + `consistency NN` | pip demand → cast probabilities | 0.9s |
| 6 | `deck.py similar NN` | is it a duplicate of an existing deck? | 0.5s |
| 7 | `deck.py screen NN <rejected pile>` | re-score the pile against the CURRENT plan | ~1s |
| 8 | `deck.py cuts NN` + `suggest NN --owned/--needs` | trim filler, slot upgrades | 0.8s / 1.6s |
| 9 | `deck.py tier NN` | the metrics floor to grade the letter against | 0.6s |

**Reconciliation points**

- ⚖ **`similar` gives a number, not a verdict.** A cosine of 84% can rest on five
  shared cards, four of them lands. `--full` prints the shared card names; the
  distinct-or-duplicate call is human.
- ⚖ **`screen` must be re-run after any change of plan.** Its whole reason to exist is
  that a pile graded once keeps stale verdicts. Nothing detects staleness — the
  re-run is a discipline, not a check.
- ⚖ **`preflight` runs the full `check_all` (~41s) unless nothing changed since its
  last green run** — `--cached` then replays it (~0.2s; a failure is never cached). Run
  `make postedit` first and preflight's gate is the replay (2026-11-07).

## 4. Refine a deck — `/tune-deck` → `/apply-changes`

The longest path, and the one that most needs a map.

**Gather (`/tune-deck` Stage 1)** — 16 commands, ~11s total plus `lands` (5–45s):

| Command | Answers | Cost |
|---|---|---|
| `text` | the full oracle text (read FIRST, always) | 0.3s |
| `check` | do I own it | 0.3s |
| `stats` | curve, roles, interaction profile (speed · answers by type · permanence · enters-trigger repeaters), protection, count uncertainty | 0.7s |
| `consistency` | keepable %, land drops, P(cast on curve); `--tempo` adds what tapped lands cost on curve (simulated) | 0.6s (`--tempo` ~2s) |
| `lands` | which lands to swap for which, measured as a package; `kept:` names what it will not cut | 5–45s |
| `engines` | enabler ↔ payoff balance | 0.5s |
| `shape` | wide vs tall | 0.3s |
| `targets` | does the deck hold what its gated cards need; state gates met for free; copy effects against a legend-heavy list | 0.5s |
| `parse_matches.py --report --deck` | what the deck has met and lost to — context only, never a reason for a swap | <1s |
| `tier` / `tier --to A` | claimed letter vs floor / the measurable gap | 0.6s |
| `mana` | hybrid-aware pip demand + source lint | 0.3s |
| `tribes` | type-matters payoffs | 0.3s |
| `suggest --owned/--unowned` | on-theme adds | 0.9s |
| `suggest --needs/--interaction/--ramp/--lands` | STRUCTURAL adds themes can't see; `--interaction` prints `fills:` (gaps closed) and `also:`, `--sort gap` opt-in | 1.6s |
| `cuts` | ranked weakest-fit + full text | 0.8s |
| `screen` / `flex` | candidate re-score / stale flex lines | ~1s |

**Apply (`/apply-changes`)** — `quality --json` → `swap --package … --apply` (all pairs in
one process; 5 pairs 23s → 9s, identical file and ledger rows) → `quality --vs` → prose fixes
→ `make postedit` (dashboard ~45s + the gate) → `preflight` (the gate replayed) → `tier` →
`tier --audit-rationale` → `arena`. `swap` places a type-misfit add
(a land into the land section) itself since 2026-10-20 (G-05). A misfiled `# section` noticed
after the write is repaired with **`deck.py move <id> "<card>" --section` — never a
swap-out/swap-in pair**, which records both halves to recommendations.csv as decisions
(`move` writes no ledger row; a relocation is not a decision). A card's ART is
`deck.py printings "<card>"` → `deck.py set-printing <id> "<card>=(SET) #" --apply`, or "Use
this art" on a Builder board (G-65).

**Reconciliation points**

- ⚖ **Six commands rank cards by fit** — `cuts`, `suggest`, `suggest-homes`, `screen`,
  `redundancy`, `tier --to` — each composing the same theme-fit + role machinery
  differently. Two of them answering the same question is now gated
  (`check_agreement.py`); the rest genuinely answer different questions and the
  reconciliation is yours.
- ⚖ **`cuts` is a coin flip on CREATURES** — measured on the recommendation ledger at
  **50% against 86% on noncreature cuts, n=251** (it read 45%/90% at n=52 and 42%/83% at
  n=100, so the split is stable and the sample has now quintupled). `fit` is an
  unnormalized sum and creatures do carry more tags (pool means **5.31 vs 3.15**), but
  **that is an observation, not the cause** — normalizing was pre-registered and tested in
  2026-08, and it lifts creature agreement 53→68% while COLLAPSING noncreature 83→51%, so
  the sum is load-bearing for the segment that works (§7). **This is the regime where
  `cuts` is used most.** Read it as a shortlist, never a signal, on a creature-heavy deck.
  The standing P/T fix-hypothesis was **also tested and rejected** (§7). Two caveats attach to the creature
  rate itself: per deck it runs 0% to 100%, so it is partly a statement about which decks
  were edited; and `deck.py feedback` discloses that breakdown so you can see it. (The
  measurements in §7 below were taken at n=52 and are left at their recorded values — a
  past experiment's inputs are not restated when the sample grows.)
- ⚖ **`suggest` alone is blind to structural needs.** It filters to cards sharing a
  synergy theme, so a removal spell, a dork or a land can never surface through it.
  If the scorecard's deficit is interaction or mana, the fix comes from `--needs`,
  not from plain `suggest`. Two commands, and knowing which is the human's job.
- ⚖ **`tier` grades the LETTER; `tier --audit-rationale` grades the ARGUMENT.** A swap
  moves the figures the prose quotes *by construction*, so the rationale goes stale on
  essentially every application of `/apply-changes`.
- **Known blind spot, live:** a `"X stays"` claim in a `#: tier:` rationale is NOT
  covered by the audit (§7). Check it by hand after a swap.

## 5. Prioritize crafts — `/add-wishlist`

| # | Command | Returns | Cost |
|---|---|---|---|
| 1 | `wishlist.py --add <export> [--target <id> --note "…"]` | rows + auto-seeded Power, home deck stamped | ~1s |
| 2 | `wishlist.py --suggest-targets [--write]` | idf-weighted home deck (when step 1 had no obvious one) | ~1s |
| 3 | `deck.py suggest-homes "<card>"` per card | genuine second homes (a land: measured gain and a land to cut) | 3.1s; a land 15–35s |
| 3b | `deck.py lands --decks <range> --craft N` | the unowned lands that help the most decks, on top of each owned plan | minutes, resumable |
| 4 | `wishlist.py --rank` / `--budget "9M 10R …"` | ranked picks / a wildcard plan | 0.7s |
| 5 | `wishlist.py --audit-targets` | target a deck can no longer cast | <1s |

**Reconciliation points**

- ⚖ **The Power column mixes a machine guess with a human grade.** `Power Source`
  (`seed`/`hand`/`unknown`) is the only thing distinguishing them, and `--rank` flags a
  CONDITIONAL power as `pow~` because a rarity+role seed structurally cannot price a
  card that scales with your deck. Every Power that needed hand-correcting in practice
  was that class.
- ⚖ **Breadth (`use`) vs a specific second home.** `--rank` already credits reach; the
  human step is recording only a GENUINE specific second home in `Target`, not stuffing
  every fit into it.
- ⚖ **Setting the FIRST Target stopped being a reconciliation point on 2026-09-01.** When
  the batch has a known home, `--add --target <id>` writes it directly; step 2's
  heuristic is for a loose batch with no obvious home. Until then the two flags were
  silently dropped on `--add` and the skill told you to edit the CSV by hand (G-82), so
  the hand edit read as a required human step when it was a missing tool.

---

## 5b. Log matches — `/log-matches`

Live since 2026-08-10, and the only workflow whose input the repo does not own: it comes
from a file Arena overwrites on every launch.

| # | Command | Returns | Cost |
|---|---|---|---|
| 0 | launchd `snapshot.sh` (one-time) | a rolling `~/mtga-logs/arena.log` | 15-min timer |
| 0b | `extract.sh` (one-time, with the snapshot; re-install after 2026-11-02) | one `[MTGA-GAME]` line per game: play/draw, mulligans, turns, opponent cards, lands in play per turn, lands/cards seen | in the timer |
| 1 | `parse_matches.py <file>` | dry run + the deck-attribution routes + game details | <1s |
| 2 | `parse_matches.py <file> --apply` | matches.csv rows + refreshed `#: arena:` headers + one `--annotate` line per new loss | <1s |
| 2b | `parse_matches.py <file> --annotate --apply` | the owner's loss reason / archetype per match, or `void=<why>` to throw one out | <1s |
| 2c | `parse_matches.py --review` / `--accept [id…] --apply` | unconfirmed losses with their `Suggested Why` (keep / screw / flood) and per-rule agreement; accept writes the confirmed word through `--annotate` | <1s |
| 3 | `parse_matches.py --report` | W/L per deck, or a refusal to read it | <1s |
| 3b | `parse_matches.py --report --deck <id>` | one deck's matches with play/draw, turns, opponent colours and cards | <1s |
| — | `parse_matches.py <file> --map-decks` | roster-wide header pass (rarely needed now) | <1s |

Step 0 is the load-bearing one, and it is the only step that cannot be re-run to fix a
mistake: matches not captured before the next Arena launch are gone. Step 2 folds in the
header sync that used to be step `--map-decks`, so routine logging has no upkeep step.

**Reconciliation points**

- ⚖ **"Which deck was this?" has three answers and the tool prints WHICH ONE it used.**
  `--deck` (explicit) → `#: arena:` header → the Arena name's leading number. The third is
  a heuristic reading a naming convention, so the `Deck attribution` block is evidence to
  READ, not a receipt. Names legitimately diverge — when measured, Arena's "45 The Exiles"
  was repo deck 45 "Exile Dividend", 8 of 22 the same way — which is exactly why a
  name-similarity check would be wrong here. `parse_matches.py --sync-names` is the
  RECONCILE half: with `--apply` it adopts Arena's name into `#: name:` for GUID-paired
  decks only; without it you get the plan, and without `--sync-names` at all the plan is
  still reported. It flags both the citations and the variant names a rename would
  strand. Divergence regrows on the next client-side rename; the sync is opt-in.
- ⚖ **An unattributed match is a gap; a wrongly attributed one is a fabricated record.**
  The 12h bound and the conflict refusal both resolve toward BLANK. When `--report` says
  "N match(es) have no Arena deck at all", the honest response is usually to accept it —
  if the log rotated, nothing recovers it.
- ⚖ **The record cannot yet answer the question it exists for.** 9 matches against a
  20-match floor; `--report` refuses a percentage and that refusal is the feature. No
  `#: tier:` letter may cite it. The decision it *can* support is "which deck have I not
  played" — which is why the next build here is a games-played column in `deck.py audit`,
  not a win-rate surface.

---

## 5c. Work a pile on a page — the Builder

Added 2026-11-01. A large pile graded against one or more decks (`/pile-analysis`) is kept
as a Builder project, so the owner can review it on a page instead of in chat.

| # | Command | Returns | Cost |
|---|---|---|---|
| 1 | `builder.py new <slug> --decks …` / `add` / `reason` | `builds/<slug>/build.json` | <1s |
| 2 | `builder.py render <slug> --target artifact --out .cycle/board` | a claude.ai board (picks shared with Claude) | ~5s + first-time images |
| 2b | `builder.py site --out _site` (Pages job, every push to main) | `builder.html` + `builds/<slug>.html` | ~5s per project |
| 3 | `builder.py picks <slug> <copied>` | checked `swap --package`, protect, ownership and hidden-role lines | <1s |
| 4 | `builder.py check <slug>` (also a soft `check_all` line) | reasons written against an older deck list | ~1s |
| 5 | `builder.py verdict <slug> <card> <deck> <mark>` / `--file` | a per-deck star (★★★ … ✗), stamped like a reason | <1s |
| 6 | `deck.py flex <id> --add "+Card \| note" --apply` (from step 3's output, run by `/apply-changes`) | a benched card as a `#~` line in the deck file | <1s |
| 7 | `builder.py apply <slug> --db <dump>` (claude.ai board) / `… -` (a copied block) | dry run: the checked plan; `--apply`: writes it, records unpaired picks in recommendations.csv, leaves `cleanup.json` (`done` history + `log`) for the board | ~10s + one `deck.py swap` per swap |
| 8 | `builder.py publish-plan <out> [--mark]` | the page and images changed since the last publish | <1s |

A ONE-DECK build (the usual case) opens on Compare: the piles are a filter, the candidates
are grouped by verdict with ✗ collapsed, and the deck panel shows the live curve. A two-deck
build keeps the pile tabs.

**Reconciliation points**

- ⚖ **A pick is a request, never an edit.** The page cannot write deck files; step 3 turns
  the copied block into the `/apply-changes` input, and a pick whose cut has left the deck
  is named, not applied.
- ⚖ **A reason is graded against a deck version.** `check` flags it when a card that entered
  or left the deck is its own card or is named in it; the owner decides whether it still holds.
- ⚖ **Two writers share each board record.** The page sends only the fields the owner changed;
  Claude `update`s only `reply`/`replyTo`, `sug` and the cleanup fields. A dry run's add list is
  read against the conversation: a mark outlives the chat that settled it.
- ⚖ **A bench reaches the deck file, a keep-out does not.** Step 3 prints one `flex --add`
  per benched card; `/apply-changes` writes them with the swaps, so the next `/tune-deck`
  reads the bench. It refuses a card the deck runs or another `#~` line names.
- ⚖ **A pile move is a request.** The pane queues it; `/pile-analysis` Stage 6 re-files the
  card with `builder.py place` and re-reads its reason and verdicts.
- ⚖ **An ownership correction is an `/ingest` batch.** It can LOWER a count
  (`reconcile_crafts --set-exact`), and a card owned across two printings sums them — read
  the dry run.

---

## 6. Overlapping answers — the inventory

Every place two implementations answer one question. Measured, not asserted.

| Question | A | B | Agreement | Held by |
|---|---|---|---|---|
| Most-cuttable card in a deck | `rank_cut_candidates` | `_weakest_cut` | **64/64** (was 28/64) | `check_agreement` |
| Formats a card is legal in | `load_legalities` | `_legality_of` | agrees on a 120-card spread | `check_agreement` |
| Copies owned | `lib.owned_qty` | `deck.owned` | agrees incl. DFCs | `check_agreement` + `check_dfc` |
| Deck's interaction count | `role_tally` | `_interaction_count` | delegates | `check_agreement` |
| Card power seed | `wishlist._seed_power` | `deck._power_seed` | delegates | `check_agreement` + `check_rankings` |
| Role fillers (owned vs craft) | `owned_role_fillers` | `craft_role_fillers` | same filters | `check_agreement` |
| Cross-deck breadth | `deck.cross_deck_breadth` | wishlist `_breadth_of` | agrees | `check_suggest` #13 |
| Deck ↔ Arena paste match | `deck.match_paste` | the dashboard's JS | agrees on the tie-break | `tests/test_deck.py` |
| Derived-data rebuild order | `Makefile` | every prose copy | one definition | `tests/test_verify_ingest.py` |
| A "specific" theme | `_theme_is_generic` denylist | wishlist idf cutoff | **deliberately different** | — |
| A deck's signature themes | `_signature_themes` (loose) | `_strong_signature_themes` (strict) | **diverge — see §7** | — |
| Colour sources of a deck | ~~`cmd_mana` / `_deck_source_counts` / `deck_color_sources`~~ / ~~`deck_needs`~~ | **one** `deck_source_profile` | n/a — retired 2026-09-02; `deck_needs` (`suggest --needs`/`--ramp`) was the last holdout until 2026-10-01 (53 of 114 headers had differed) | BS8-01, G-38 |
| What a doubler is worth in a deck | ~~`doubler_axis` (first axis only)~~ | **one** `doubler_best` for `cuts` ✱, `screen`, `suggest-homes` | n/a — retired 2026-10-01 (Doubling Season was priced as tokens only) | G-33 |
| Does this card rotate? | ~~`rotation_risk` / `craft_rot_note`~~ | **one** predicate; the note delegates | n/a — retired 2026-09-02 | BS8-12 |
| Can this deck cast this card? | `_candidate_castability` (cost) | `_filler_castable` / `wishlist._castable` delegate to it | one rule at every site | BS8-05/14/36 |
| Which legality key is this format? | `pool_format_key` | — | one mapping (60-card Brawl → `standard`) | BS8-04 |
| Is this deck file valid? | `check_all` INV-04 | the editor's `_write_deck` | same two checks | BS8-19 |
| Deck ↔ paste TRUNCATION | `deck.match_paste` | the dashboard's JS | agrees since 2026-09-03 | `tests/test_dashboard_js.py` |

**Negative result worth keeping:** `suggest <deck>` and `suggest-homes <card>` are
inverse queries over the same fit question and use *different* theme gates — `suggest`
admits any theme the deck carries, `suggest-homes` requires a CENTRAL one. That looked
like a guaranteed divergence. Measured across 640 picks on 64 decks: **they agree 100%**,
because `suggest` sorts by theme weight and central themes are the heaviest, so the top
of its list always clears the stricter gate. Not a property — a consequence of the
ranking — but not currently a problem either. (My first measurement of this said 100%
*dis*agreement; it was reading a dict's keys as rows. Measure, then check the measurement.)
That agreement covers THEME rows only: since 2026-11-20 `suggest-homes` also admits decks
through structural lanes (artifact count / artifact payoffs / multiplier feeders) and a
needs lane (removal, ramp, fixing), which `suggest`'s theme filter cannot produce — the
inverse of `suggest --needs`, not a disagreement with plain `suggest` (G-31).

---

## 7. Open, measured

~~**`_signature_themes` saturates in `cuts`**~~ — **fixed.** The +2 keep-boost fired on
87% of nonland cards across the 22 `#: protect:` decks (100% in decks 20 and 46). It now
reads the STRICT spine (≥2 protected cards), firing on 66% — the same fix `check_suggest`
anchor 11b forces on `cmd_suggest_homes`. Roster diff: 14 of 64 decks re-scored, 4 top-cut
candidates moved. Deck 30's motivating case survives (strict signature = `{counters}`).

**The creature cut-ranking hypothesis: TESTED, REJECTED.** The proposal on file — bodies
compete on stats/evasion/curve slot, and `card-pool.csv` already carries `Power`/
`Toughness` that nothing in the cut ranking reads — was pre-registered and scored against
all 31 creature cuts on git-reconstructed pre-swap snapshots.

| model | paired (up/down/tied) | sign test | creature agreement |
|---|---|---|---|
| body quality as a bounded ±3 co-signal | 4 / 5 / 22 | p=1.00 | 48% → 48% |
| body quality scaled to the creature `fit` IQR | 11 / 16 / 4 | p=0.44 | 48% → **45%** |

The bounded result was predicted: `fit` has a roster median of 44 (IQR 31–59), so a ±3
term cannot reorder anything — the hypothesis is undeliverable as a bounded co-signal by
construction. The decisive number is the separation check: a cut creature's body quality
(mean 4.83) is indistinguishable from the median body of the creatures that STAYED (5.00),
and the cut card was the worse body only **17 of 31** times — chance, p=0.72.

What the test did find: the creature rate is **not a property of creatures**. Per deck it
runs 0/6, 1/6, 3/6, 2/4, 4/4 — 0% to 100%. `deck.py feedback` now prints that breakdown.
The build-vs-tune story fits deck 46 (0/6, rebuilt mid-window) but not deck 3 (1/6, an
ordinary tune), and excluding deck 46 moves the segment only 45% → 56%. All exploratory —
4–6-row subgroups. **The next move here is more ledger data, not another signal.**

**The 2026-08 re-test, at n=251 — a second hypothesis dead, and this one instructive.**
The follow-on above named "a pre-registered re-test at ~100 swaps" as the honest next
step, and the ledger passed it. The mechanism tested was the one `deck.py feedback` had
been ASSERTING in its own warning text: that the unnormalized sum protects creatures.

| model | creature n=38 | noncreature n=78 |
|---|---|---|
| M0 baseline | 20/38 (52.6%) | 65/78 (83.3%) |
| M1 normalize `fit` by tag count | 26/38 (**68.4%**) | 40/78 (**51.3%**) |
| M2 drop creature-subtype tags from `fit` | 22/38 (57.9%) | 63/78 (80.8%) |

M1 clears the creature bar easily and fails the noncreature guard by **32 points** — the
sum is carrying real signal for the segment that works, and the two segments want
different treatments. That is a statement about a single-number model, not a bug in one
term, and **the tool had been telling its reader to go fix something that would have made
it worse**; the warning now names both refuted hypotheses instead of asserting a cause.
M2 missed both criteria but is recorded as UNDERPOWERED, not rejected: the harness
resolved 38 of 103 creature rows because its snapshot selector matches a card name
anywhere in the file, including a `#:` comment. Fix that before re-asking. Full
pre-registration and results: `.cycle/blocks/2026-08-creature-cut-retest.md`.
**Do not derive a third fix from the tag-count asymmetry.**

**Other live follow-ons** (carried forward, unchanged):

- `tier --audit-rationale` STAY-marker false negative — a change-cue about one card
  suppresses a citation of another in the same ±140-char window, even when the clause
  says the card *stays*. Needs a roster sweep before landing.
- `doubler_restriction` parses POWER scopes only, so a type-scoped doubler (Splinter's
  Ninja clause) counts against the whole deck — 27 feeders in deck 20 against a
  correct 12. The `✱ multiplier` figure on a tribal doubler is an upper bound.
- ~~`make refresh` has no incremental path~~ — **done.** Every step now skips work it has
  already done; `build_mana.py` reuses its already-resolved rows and `build_pool.py` reuses
  a pool built within the last week for the same query (that fetch was 99% of the cost). Implemented as a flag on the one target (`make refresh REFETCH=1`
  forces the full re-price), never a second recipe — the order is the thing that must have
  a single definition.

---

## 8. What the map says about the surface

- **35 `deck.py` subcommands.** No task uses more than ~14 of them; the roster-level
  five (`audit`, `rotation`, `brawl`, `sync`, `verify`) belong to `/roster-review`
  alone, which is why they were unreachable until that skill existed.
- **Cost is not the constraint.** The entire tune-deck gather phase is ~10s, and
  `make refresh` is now incremental. What is expensive is human attention.
- **The commands that print EVIDENCE produce the fewest bad calls.** `cuts` and `swap`
  print full oracle text; `suggest-homes` handed out KEY/role-player/tangential labels
  with no text at all and produced the worst misread of the cycle. Every verdict
  surface now prints its evidence — keep it that way.
