# Tooling plan — Builder publishing, board authoring, deck checks, homes lanes (2026-11-29)

**Status: A–E DONE (2026-11-29); F STOPPED after its audit, awaiting the owner's choice of option** (see `.cycle/blocks/11-tooling-plan-EF-broad-implement.md`). TEMPORARY working doc: each batch is one `/broad-implement`
run; delete this file once the last batch lands (its record is then `.cycle/blocks/`).

Source: the owner's request after the deck 108–110 builds — items 1–8 of the "holes surfaced
recently" list, plus two open follow-ons from STATE.md (the needs lane's removal ranking and
the blink ETB lane).

## Sequence

| Order | Batch | Items | Size | Why here |
|---|---|---|---|---|
| 1 | **A — Board publishing safety** | #1, #2, #5c | small | Two real incidents this month; every later batch republishes boards |
| 2 | **B — Board authoring** | #3, #4, #5b | medium | Builds on A; makes the new paired-swap accept reliable |
| 3 | **C — Deck checks** | #6, #7 | small–medium | Independent; #7 is a 99-vs-100 slip that already happened |
| 4 | **D — Reanimation curve disclosure** | #8 | small | Same shape as an existing disclosure (G-85) |
| 5 | **E — Homes lanes** | removal upgrade, blink ETB | medium | Needs one owner decision (E1) and roster measurement |
| 6 | **F — Pile-first (deckless) boards** | #5a | medium–large | Touches the most template code; least urgent |

A must precede B (B's publishes rely on A's guard). C, D and E are independent of each other
and of A/B; they can be reordered freely. F goes last because it is the only item that can
grow past a batch; it stops and reports if the template audit finds it larger than planned.

---

## Batch A — Board publishing safety

**A1. `publish-plan --mark <path> …` marks only what was sent.** Today `--mark` records every
file as published, so a partial upload needs a hand edit of `.published.json` (done once this
month, with the wrong hash format). With paths, it records only those files, refusing any path
not in the render. Plain `--mark` keeps today's behaviour.
Files: `scripts/builder.py` (`publish_plan`, argparse).

**A2. The page and its thumbnail sheet go together.** The wrong-thumbnail incident on the
Zuko board came from publishing `index.html` without the rebuilt `img/thumbs.jpg`. When both
have changed, `publish-plan` prints them as one group, and `--mark index.html` refuses unless
`img/thumbs.jpg` is marked in the same call (the page's sprite map indexes that exact sheet).
Same rule for `img/arts-*.jpg`, which the page also indexes.

**A3. A deterministic sprite.** `_sprite` lays cells out in the order the image URLs arrive.
Today the Vraska sheet changed by 137 bytes with the same cards, which forced a re-upload.
Sort the slugs before laying out, so the sheet changes only when the card SET changes.
Test: render twice, same bytes; add a card, sheet changes.

**A4. `publish-plan --batches N`** prints the send list as numbered batches of at most N files
(default 25, never above the 255-per-publish cap), the page first in batch 1 with its sheet.
The 253-image Vraska upload took ten hand-built lists. Reading each image before upload stays
a manual step: it is a standing rule, not tooling.

Tests: `tests/test_builder.py`. Docs: the pile-analysis skill's Stage 6 (publish recipe);
G-89's long form in `docs/gotchas.md` (G-89 itself is near the 300-word cap).

## Batch B — Board authoring

**B1. `builder.py suggest <slug> --db <dump> --swap "ADD=CUT" --why-add … --why-cut … [--key K]`**
writes the ArtifactData batch for a suggested swap: an add half and a cut half, each with
`pair` set to the other card's name, so the new paired accept never depends on parsing text.
It reads the dump to choose `update` (record exists: touches only `sug`, merged with any
existing suggestions) or `set` (new record). `--cut NAME --why …` writes a lone cut suggestion.
Output is a JSON file for one ArtifactData `batch` call; the tool writes nothing to the board.

**B2. A "Tell Claude" button on the board.** The page declares the `comments` capability (full
form) beside `db`/`user`. The button is enabled only while `canSendToClaude()` is available.
It sends one comment summarising what changed since the last send, naming the cards involved
(per deck and kind) plus new notes. The viewer is asked for consent once, the first time. Without the capability,
or with `off`/`no_session`, the button stays hidden or disabled with its reason. The summary
builder is a pure function, tested under Node. The send itself cannot be tested headless, so
it joins regression scenario 25 as a person-at-a-browser step.
Open detail for the build: read `comments.d.ts`' `SendToClaudeTarget` for the anchor the send
needs.

**B3. `builder.py reason <slug> "<card>" --add [--pile K]`** adds the card first when it is not
on the board, instead of failing (the Vraska build needed a separate `add` pass).

Tests: `tests/test_builder.py` (B1, B3), `tests/test_builder_template.py` (B2 summary).
Docs: pile-analysis skill (suggestions now via B1; the button), G-89 long form.

## Batch C — Deck checks

**C1. Spell-count state gates in `deck.py targets`.** A payoff that triggers on a spell TYPE
is only as good as the deck's count of that type. Candidate families for `_STATE_GATES`:
- **instant/sorcery payoffs** ("whenever you cast an instant or sorcery", magecraft, "instant
  and sorcery spells you cast") against the deck's instant + sorcery count. This is the deck
  110 case: 8 payoffs graded and excluded against 6 such spells.
- **noncreature-spell payoffs** (prowess, "whenever you cast a noncreature spell") against the
  noncreature nonland count.
- **second-spell payoffs** (flurry) against a two-spells-a-turn proxy.

**Measure each family before adding it** — the table's own rule: a family earns a row only if
a real deck can FAIL it. The noncreature and flurry families may saturate, as lifegain and
artifacts did; drop any that do and record the numbers in the comment block, as those four
were. Bands come from roster percentiles. Report-only. Not wired into `unmet_gate`, because
G-40 says re-measure at each new caller.

**C2. Card count on every graded read.** `quality`, `consistency`, `tier` and `stats` print the
card count and warn when it is not the format's size: 100 for Historic Brawl, 60 for (Standard)
Brawl, under 60 otherwise. This matters most on a scratch-copy path, where the 99-card list was
reported as 100. Reuse `legal`'s size rule, one definition (G-70).

Tests: `tests/test_deck_*` fixtures; a roster before/after showing which decks each new gate
fires on. Docs: G-66/G-76 residual lines and long form.

## Batch D — Reanimation curve disclosure

**D1. `free_return_cards`:** for a deck that puts creatures from the graveyard onto the
battlefield, report the expensive creatures it can return (MV 5+) and the cards that return
them. It reuses the `targets` "brought in uncast" family's proxy and the MV-cap gate
(G-66), so the two cannot disagree. Printed as an ⓘ line in `stats`, `tier` and `consistency`,
like G-85's unpriced-discount line, and never priced into the curve or `tier_band` (the
G-60/G-85 discipline). The floor sits at p75 of its own roster axis so it does not saturate
(G-07). Register the figure in `figure_drift` if CLAUDE.md cites it.
Worked case: deck 109 (Celes).

## Batch E — Homes lanes (`deck.py suggest-homes`)

**E1. Removal upgrade.** The needs lane admits only decks at most 2 above their A-line
interaction, ranked by need, so a premium answer never reaches a deck already well supplied
(Sheoldred's Edict → decks 98, 87, 92). Proposal: a second interaction path that admits a deck
when the card DOMINATES that deck's weakest interaction card. Dominates means mana value no
higher, speed no slower, the same or wider scope (creature / noncreature), and unconditional
where the old card is conditional. Label `[upgrade: replaces X]`, role-player, at most 2 of
the lane's 5 rows. **Owner decision (2026-11-29): two of the four axes is enough** — the card must beat the weakest
answer on at least two of them.

**E2. Blink ETB lane.** Nothing reads what a blink deck gains from a card with an
enters-the-battlefield trigger (Deanna Troi, Mikaeus → deck 95). Lane: the deck's own-blink
count (read from TEXT, K-04, never the `blink` tag) at or above a floor, and the card has an
own ETB trigger or enters-with counters. Floor and key from roster p90/p75, per `_LANE_CALIB`'s
method. Also check the G-42 inverse: blink erases +1/+1 counters, so an enters-with-counters
card in a counters deck needs the same read deck 63 got.

Measure both on G-31's 101-card test set: KEY count, known homes found, and the
`_HOMES_KEY_SATURATED` rate before and after. Docs: G-31 residuals (both currently listed as
open there).

## Batch F — Pile-first boards (deckless `builder.py new`)

**F1.** `new` without `--decks` creates a pile-only board: piles, reasons and verdict text, no
Compare, deck panel or deck letters, and `add-deck` attaches the deck later. Deck 110 had to be
drafted before the Vraska board could exist.
**First step is an audit, not code:** count the template's assumptions of at least one deck
(`DK[0]`, `K1`, `ONE`, `DECKS[...]`). If the count is large, stop and report the scope before
building, per `/broad-implement`'s rule.

---

## Owner decisions (answered 2026-11-29)

1. **E1:** beating the weakest answer on **two of the four** axes (mana value, speed, scope,
   unconditional) is enough to be offered as an upgrade.
2. **B2:** a one-time consent prompt is fine; the message **names the cards involved**.
3. **C1:** families that measure as saturated are dropped, not tuned.
