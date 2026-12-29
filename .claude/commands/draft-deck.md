Build a NEW deck from scratch around a concept, from your owned pool + craft targets.

The create-a-list counterpart to `/add-deck` (which ingests a pasted
list). Orchestrates the existing scripts; it never re-implements their logic, so
it can't drift from them.

Input: a concept in $ARGUMENTS or the user's latest message — colors and an
archetype/idea (e.g. "Simic ramp-control around Paradox Surveyor",
"mono-red aggro", "Orzhov aristocrats"), optionally a format (default Standard)
and any must-include cards.

Read CLAUDE.md's Common Gotchas first (especially the build-from-scratch helpers
`deck.py similar` / `deck.py resolve` and `pool.py --role`, and the Competitive
Tiering rubric — never auto-write an inflated tier).

## Stage 0 — No concept yet? Start from what the roster lacks
If the user asked for something new without naming a commander or theme, run
`python3 scripts/deck.py coverage` (5 seconds; `--format standard` for 60 cards). It lists
how many decks play each game plan (aggro, midrange, control, combo), then
the colour combinations, play styles and tribes no deck plays, each with its pool depth,
owned count and possible commanders. It is a shortlist from tags and text shapes (G-91):
read the full text of two or three commanders with `card.py`, offer those as concepts, and
let the user pick before Stage 1.

## Stage 1 — Survey the pool by what cards DO (not just tags)
For the concept's colors + format, list the owned (and craftable) options by
FUNCTIONAL role, so the skeleton is built from real cards:
`python3 scripts/pool.py --owned --within <COLORS> --legal <fmt> --role <ramp|draw|removal|counter|sweeper|payoff|cheat>`
(`--within` is the SUBSET filter — identity fits a deck of those colors, colorless
included — the castable-in-my-deck question; `--color` is the superset filter and
returns five-color cards for a three-color query)
(repeat per role; add `--unowned` for craft targets, `--synergy <theme>` for the
concept's signature theme, `--full` to read a card's text before including it).
`deck.py suggest --lands --owned <existing-deck-in-colors>` is a quick owned-manabase
scan if a same-color deck exists to borrow the land read from.

**A 100-card Brawl deck** (most recent drafts: decks 100–110 are all 100-card Brawl) also
needs acceleration and fixing chosen up front, not discovered at the end. Run the role
survey for `ramp` with `--unowned` too, and once a first list exists, `deck.py suggest NN
--ramp` / `--needs` (Stage 5). Deck 100 shipped with 35 lands and two rocks and lost its
games to slow starts: the fourth land on turn 4 was a 49% event. Pick the ramp while the
list is still a draft.

## Stage 2 — Draft the list and scaffold the lines
Pick a coherent list, leaning on owned cards and marking craft targets:
- **60-card** (Standard, Historic, Standard Brawl): ≈24–26 lands + ramp + card advantage
  + interaction + payoffs/finishers.
- **100-card Brawl**: the commander plus 99, singleton, every card inside the
  commander's colour identity, and **36–40 lands plus ramp** (the norm `consistency`
  prints; Brawl's free first mulligan is already in its keepable figure). Count rocks
  and mana creatures as ramp, never as lands.

Then turn the names into valid deck lines instead of hand-looking-up printings:
`python3 scripts/deck.py resolve <names…>`  (or pipe a name list on stdin; optional
leading quantity per line). It reports unresolved/ambiguous names — fix those, don't
guess. Pass `--expect 60` (or **`--expect 100`** for Brawl, commander
included): the resolver prints a total-count line and hard-fails a miscount (the
59-card off-by-one shipped twice before that flag existed). Pass `--format "historic
brawl"` too, so a card legal elsewhere but not in the deck's format is flagged now.

## Stage 3 — Create the deck file
Next deck number + a short slug → `decks/NN-slug/deck.txt`. Paste the resolved lines
(group nonland / lands cosmetically) under a `#:` header: `name`, `format`, `colors`,
`archetype` (state the PLAN and the intended DISTINCTIVENESS), `protect` (the
signature cards the tooling must never propose cutting). **Leave `#: tier:` until
Stage 5** — grade it from the floor, don't guess.

**Brawl headers.** Add `#: commander: <name>` and put the commander's own line under a
`# Commander` section (it counts toward the 100). The format names are Arena's (G-09):
the 100-card queue is `#: format: Brawl`, the 60-card one `#: format: Standard Brawl`;
never write "Historic Brawl". Add `#: plan:` deliberately — it is a grading
input, not a label (an `aggro` plan swaps the interaction floor for a clock score).

## Stage 4 — Read it, then validate
0. `python3 scripts/deck.py resolve --check NN` — verify every `(SET) COLLECTOR#`
   in the file you just wrote against known printings, STRICTLY. This exists
   because eleven hand-written collector numbers shipped wrong across two
   consecutive drafts (decks 76/77) — real sets, wrong numbers, the class
   `check_all` keeps soft — and only a hand-run diff caught them. Do not proceed
   on a non-zero exit.

   **Repair it with `python3 scripts/deck.py resolve --fix NN` (dry run), then
   `--fix NN --apply`** — it rewrites each bad `(SET) COLLECTOR#` to the
   resolver's printing in place, preserving the quantity, name and any trailing
   comment verbatim, with a `.bak` and an INV-04 re-check. **Never retype the
   fields by hand.** That is the operation G-65 forbids and G-77 was written
   about: relocating four lines by hand in one session invented two collector
   numbers, which is the same failure this step is here to catch. Until
   `--fix` existed this step's only remedy WAS the hand edit — an advisory you
   can only act on by a forbidden edit is a hazard, not a warning.
1. `python3 scripts/deck.py text NN` — read the FULL oracle text of the whole deck
   once now (cheapest time): catches mistyped/mismatched names (a wrong printing
   reads blank/wrong), off-color cards, and hidden `⚠` effects.
2. `python3 scripts/deck.py legal NN` — size (60, or exactly 100 for Brawl) +
   copy limit + format legality; a Brawl deck also validates `#: commander:` and every
   card's colour identity (a craft target reads as `not in library`, not illegal — that's
   fine for a WIP).
3. `python3 scripts/deck.py preflight NN` — legal + owned/buildable + castability +
   integrity in one block; resolve any hard FAIL (illegal / uncastable / broken).
4. `python3 scripts/deck.py mana NN` and `python3 scripts/deck.py consistency NN` —
   confirm the manabase supports the colored/double-pip and X-cost costs. Read the
   land-drop line (P of the fourth land by turn 4) and the land-count advice; a 100-card
   deck below the 36–40 norm needs lands or ramp before it needs anything else. Then
   **`consistency NN --tempo`** prices the turns the tapped lands cost (roster median
   2.7 points of on-curve chance per card; above ~5 the manabase is losing games).
5. `python3 scripts/deck.py targets NN` — does the list contain TARGETS for its own
   gated effects? A card whose text names a resource (an MV cap on what it can
   reanimate, a sacrifice cost, a count threshold) is only as good as the number of
   cards in THIS deck that satisfy it, and every other model here grades a card in
   isolation. A `✗ NOTHING` row is a dead card; a `⚠ thin` row is the shape that made
   deck 52's first draft hold 24 ways to return a creature against 8 worth returning.
   **Read the STATE GATES block too, especially the casting payoffs** (2026-11-29): a
   card that pays off "whenever you cast an instant or sorcery / a noncreature spell" is
   counted against how many such spells the list holds, per 60 cards. A row of `⚠ thin`
   payoffs means the draft is built around a resource it does not run — deck 37a holds
   16 noncreature-spell payoffs on 10 noncreature spells. Fix it in the draft, either by
   adding the spells or by cutting payoffs.
6. `python3 scripts/deck.py stats NN` — read the **Interaction profile**, not just the
   total: speed (instant vs sorcery), `Answers by type` (a `thin interaction MIX` flag
   means almost every answer hits only creatures), and permanence (graveyard vs exiled
   until a permanent leaves vs temporary). Its `Enters-trigger removal` line names what
   repeats a removal-on-entry card (copies, blink, recursion) — a reason to prefer that
   shape of removal in a deck that already copies or replays its permanents.

## Stage 5 — Tune for DISTINCTIVENESS + quality
1. **`python3 scripts/deck.py similar NN`** — the whole point of a from-scratch deck:
   is it distinct, or a near-duplicate of an existing one? Read the ✦ SPECIFIC-theme
   overlaps and the `⚠ overlap` vs `· value overlap` labels; `--specific-only` for a
   pure-identity lens. If it duplicates a deck's *identity* (shared dominant specific
   theme + colors + win-con), pivot the plan (a different payoff/axis) before tuning
   further — that's how deck 40 avoided being "deck 30 minus red".
2. **`python3 scripts/deck.py screen NN <the cards you did NOT use>`** — re-score the
   REJECTED pile against the deck as it now stands. This is not optional bookkeeping:
   a pile graded against the first draft's plan keeps those verdicts after the plan
   changes, and re-reading only the cards the user re-raises leaves the rest stale
   (deck 46 lost Shrike Force, Linden and The Wind Crystal that way, and kept an
   exclusion note for Prayer of Binding that compared it to the wrong card). Run it
   again after ANY change of plan, not just once. It also flags a candidate that is a
   ★ STRICT UPGRADE of a card already in the 60, and a ✱ multiplier whose value is in
   the rest of the deck rather than its own text.
3. `deck.py cuts NN` (weakest-fit, full text) + `deck.py suggest NN --owned --limit 0` /
   `--needs` — trim off-plan filler and slot owned upgrades. **`--limit 0`, not the
   default.** `suggest` prints a top-20 WINDOW ranked by THEME FIT, and measured across
   2543 applied swaps the median rank of the card actually added is **603** — only 7%
   fell inside that window (G-22; `deck.py feedback` reports the current figure, and its
   percentile is the fair comparison across deck sizes). It bites harder here than in a tune: a deck being drafted
   has no existing list to anchor on, so the window is a larger share of what you see.
   The footer now names the window ("top N of M ranked candidate(s)"); scan past it. Honor the Player Profile
   (protect signature/spice, keep it flavorful). Preview any swap with `deck.py swap`.
4. `python3 scripts/deck.py tier NN` — read the metrics floor and set `#: tier:` to a
   letter you can DEFEND (at most one band above the floor; never auto-inflate — it's
   a human competitive judgment). Add a rationale; mark PROVISIONAL if it's a WIP brew.

## Stage 6 — Verify & commit
**If the deck was drafted from a pile that has a Builder project** (`/pile-analysis` keeps
one; `python3 scripts/builder.py check <slug>` lists it), add the new deck to it so the page
grades the pile against this list too:
`python3 scripts/builder.py add-deck <slug> NN [--key K] [--label L]` — or, when the board was
started on a SEED for this deck (`builder.py check` names it; `new --seed`),
`python3 scripts/builder.py attach <slug> <seed key> NN`, which keeps the key so the owner's
marks carry over — then `place` each
card the draft used or rejected on the right pile and write its `reason` (Stage 5's screen
verdicts are the raw material). **If there is no project**, keep the bench as one:
`python3 scripts/builder.py new <slug> --decks NN`, `add` the cards Stage 5 rejected with a
reason each — that is the list a later tune reaches for. Either way the page is rendered and
published per `/pile-analysis` Stage 6 (claude.ai board), or by the Pages job on merge.

Ownership intent: a from-scratch deck is normally ASPIRATIONAL — leave it a WIP so
`check` shows the craft targets; do NOT reconcile the catalog from it (that's for a
deck you've actually built and own). If the library didn't change, no gallery rebuild
is needed. Rebuild the dashboard so the new deck appears
(`python3 scripts/build_dashboard.py`). Then follow the shared **verify + commit tail**
in `docs/verify-commit-tail.md` verbatim (check_all first; the `Co-Authored-By:` /
`Claude-Session:` trailer, no model ID; restart the branch from `main` first if its PR
is already merged). Report the roster with `deck.py list` and the Arena import block
(`deck.py arena NN`).
