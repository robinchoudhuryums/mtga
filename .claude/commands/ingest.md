Route incoming card data to the right ingest tool, then rebuild what depends on it.

There are five ways card data enters this repo and they are NOT interchangeable — they
disagree about what a quantity MEANS. Picking the wrong one either undercounts your
collection or silently overwrites it. This command is the front door: it identifies what
you actually have, hands off to the right tool, and then runs the shared tail that every
ingest needs and that is easy to forget.

It **orchestrates the existing scripts and never re-implements them**, so it cannot drift
from their behaviour. Read CLAUDE.md's Common Gotchas first — especially the deck-dump
undercount and the DFC front-vs-full-name convention.

## Stage 1 — Identify what you have

Ask, or infer from `$ARGUMENTS` / the user's last message. **The deciding question is
whether the quantities are LOWER BOUNDS or AUTHORITATIVE.**

| What you have | Route | What a quantity means |
|---|---|---|
| Arena export of cards you just **crafted or opened** | `reconcile_crafts.py` (Stage 2 below) | lower bound; takes `max(existing, line)` |
| A **deck list** you built in Arena, to true up counts | `import_arena.py <file> --skip-basics` | lower bound — each line is what that deck plays, not what you own |
| A **tracker's full-collection CSV/TSV** | `import_collection.py` | **authoritative** — sets exact counts, including DOWN |
| The companion **Google Sheet** | `sheets_sync.py pull` | authoritative; needs credentials — run `sheets_sync.py check` first, it reports every missing setup part and writes nothing |
| A **new deck** to store in the repo | `/add-deck` | not an ownership change at all |
| One card to fix by hand | `make app` (the Flask editor) | interactive |

Signatures to tell them apart:
- Lines like `1 Doctor Doom (MSH) 95`, often under a `Deck` header → an **Arena export**.
  If the user says they *crafted/opened* these, it is the crafted-cards route; if it is a
  list they *built*, it is the deck-dump route.
- A header row with comma/tab-separated columns (`Card Name,Set,Quantity` or similar) →
  a **tracker collection export**.
- If it is ambiguous, ASK. Guessing between "lower bound" and "authoritative" is the one
  mistake here that loses data.

## Stage 2 — Dry-run, always

Every tool here defaults to a dry run. Show the user what would change before writing:

- `python3 scripts/reconcile_crafts.py <export>` — adds to the library, appends the
  `card-mana.csv` row, drops the card from `card-wishlist.csv`
- `python3 scripts/import_arena.py <file> --skip-basics --dry-run`
- `python3 scripts/import_collection.py <file>` — also reports cards owned here but
  ABSENT from the export; those are left alone unless you pass `--zero-missing`
- `python3 scripts/sheets_sync.py check` then `python3 scripts/sheets_sync.py pull --dry-run`

Report the counts and anything flagged (unparseable lines, ambiguous name-only rows,
cards about to be zeroed), then **ask before applying**. Only `import_collection.py` can
lower a count, so give its output the closest read.

Apply with `--apply` (or, for `import_arena.py`, by dropping `--dry-run`).

## Stage 3 — The shared tail

**This is the part that gets skipped, and skipping it leaves the integrity gate red with
no hint why.** A newly added card has no `card-mana.csv` row, so INV-02 fails until
`build_mana.py` runs.

```
make refresh
```

That is the whole tail, in the one place the order is defined. **Do not hand-run the
steps** — the order is a real dependency graph (`build_mana --pool` READS
`card-pool.csv`; `tag_synergies` reads `card-mana.csv`), it used to be written out in
four places, and three of them — including this one — had `build_pool.py` in the wrong
position. Getting it wrong is quiet: a newly released set's pool cards end up with no
mana row until the next cycle, so they rank with no cost and no keyword tags. The
Makefile target announces each step, so a failure is still attributable.

It is INCREMENTAL — each step skips what it has already done, so a small ingest fetches
only the cards it added and a no-change run needs no network at all. (`make refresh
REFETCH=1` forces a full re-price, for an errata sweep.) If Scryfall is unreachable and
the batch DID add cards, say which steps were skipped and that INV-02 stays red until
they run.

**If the pool step prints a moved-printing WARNING** (G-79, 2026-12-01: Scryfall can stop
listing a printing for Arena, as it did for MBC), the library or a deck still names a
printing the refreshed pool no longer holds, and INV-01b turns red. The warning prints
the repair: `python3 scripts/enrich.py --repoint --dry-run`, then without `--dry-run`, re-keys the
owned rows, and `python3 scripts/deck.py resolve --fix <id> --apply` rewrites the deck
lines. `/refresh` describes the same case.

## Stage 3b — Verify the ingest actually landed

```
python3 scripts/verify_ingest.py <the same export>          # or --exact
```

Every failure mode in this subsystem is a SILENT UNDERCOUNT, and `check_all` cannot see
one: a card that never arrived breaks no invariant, so the gate stays green. This reads
the paste back against the library and reports, per card, whether it is present, at the
expected count, and covered by `card-mana.csv`.

Pass `--exact` **only** for the authoritative `import_collection.py` route — it requires
`owned == pasted`, which is right for a full-collection export and wrong for every other
route, where a line is a lower bound. A non-zero exit means the ingest is not finished:
re-run it for the named cards, or run `make refresh` if the gap is the mana rows.

## Stage 3c — Find homes for the NEW cards

**Run this whenever the ingest added a card that is not already in a deck.** Cataloging is
bookkeeping; placing the cards is the point, and it used to live in a separate command
that was easy not to run.

**"New to the LIBRARY" is not "new to the ROSTER", and taking the first for the second
made this stage ask the wrong question about 75 cards at once (2026-09-17).** This
paragraph used to read, in full: *"You already know which cards are new:
`reconcile_crafts.py` lists them under 'Add to library'."* That is right for a craft or
pack ingest and WRONG for an ownership RECONCILE, where the export is built from decks
you already play — every added row is a card already maindecked somewhere, so the rule
returned 75 "new" cards of which **0 were new to the roster**, and Stage 3c then asked
"where should this go?" about cards that already had a home. The fit pass that followed
was saturated by construction: 70 of 75 produced a KEY row, 756 rows in total.

So split the two cases before running anything:

- **A card absent from every deck file** is a genuine placement — run the full pass below.
- **A card already maindecked somewhere** is an ownership CORRECTION. The question is not
  "where does this go" but **"does it earn a SECOND home"** — so exclude the decks it
  already lives in (`card.py` prints them on its `in decks:` line) and grade only what is
  left. Lead with the NARROW matches: `suggest-homes` warns when KEY is saturated for a
  card, and a card KEY in two decks shares something specific with them, while one KEY in
  a quarter of the roster is matching a generic tag (G-31 — KEY is theme overlap alone).
- **Skip the stage entirely** when nothing was added at all — a deck-dump true-up or a
  tracker import that only adjusted counts has no cards to place, and a full-collection
  import of a thousand rows must not trigger a thousand fit passes.

Partition them with the "Add to library" list ("Quantity bumped" is NOT new) crossed
against deck membership. For each card that survives, in this order — never grade from a
tag or a role label, which is CLAUDE.md's recurring mis-grade:

1. `python3 scripts/card.py "<name>"` — complete oracle text, mana cost, **format
   legality**, owned quantity, and which decks already run it. A card that is not legal
   in a format is not a candidate for a deck in that format; say so and stop offering it
   there. Heed any `⚠ unindexed mechanic` line — that keyword is not in the synergy map,
   so grade its effect from the text rather than the tags.
2. `python3 scripts/deck.py suggest-homes "<name>"` — every deck the card is castable in
   and shares a central theme with, each row labelled **KEY** / **role-player** /
   **tangential**, with a suggested cut. Rows sort strongest-first. Costs ~2s per card.
   Since 2026-11-20 it also admits decks with NO shared theme through structural lanes —
   an artifact payoff / artifact against a real artifact deck, a counters or tokens feeder
   against a deck that multiplies them, and removal / ramp into the ≤5 decks that
   most need the job. A lane row's shared-themes column shows the count in brackets
   (`[29 artifact count]`, `[needs: interaction 11 vs A-line 12]`); read that number as the
   evidence (G-31).
   **A land is measured instead** (15–35 seconds): the rows under "Where it helps the mana"
   give the gain in points of on-curve chance and name the land to cut. Read both lands' text,
   propose it in every deck that gains, and plan a whole manabase with `deck.py lands <id>`.
   After a batch of new lands, `deck.py lands --decks <range> --owned` plans every deck at once.
3. Grade each real fit from the Stage-1 text **against that deck's engine** — a clause
   that reads as a drawback in isolation is often an upside in the matching deck (the
   swap gotcha). Classify it:
   - **key upgrade** — beats a current card on a real axis; name the cut and confirm it
     from full text (`deck.py cuts <id>`).
   - **sidegrade** — lateral; say *skip* unless the user wants it.
   - **different-flavor** — not stronger, but changes how the deck plays; offer it as a
     creative option (honor the Player Profile).
4. **Copies are fungible — propose a card in EVERY deck it earns, never one.** One owned
   copy plays in all of them simultaneously; never ask the user to pick a home or split
   copies.

**Propose, do not apply.** This command catalogs and recommends; `/apply-changes` performs
the swaps once the user confirms.

## Stage 4 — Report

- What was ingested, by which route, and what changed (added / bumped / zeroed).
- Anything the tool refused or flagged, verbatim — an unparseable line or an ambiguous
  name-only row is a card that did NOT get counted.
- The `verify_ingest.py` verdict — say plainly whether every pasted card landed, and name
  any that did not. This is the answer to "did my ingest work", so do not bury it.
- **Homes for the new cards** (Stage 3c): per card, the fit rows as
  `card → deck (strength) — cut candidate — key upgrade / sidegrade / different-flavor`,
  with the operative oracle clause quoted for each recommended swap. State the
  **no-home** cards plainly too — owned, but nothing fits yet. Say which partition each
  card came from: a genuine placement, or a correction being asked whether it earns a
  SECOND home. And if you ran a fit pass whose KEY label came back saturated, report THAT
  rather than the rows — a saturated list is a fact about the tags, and handing it over as
  a recommendation is how a tag match gets mistaken for a read of the card.
- **Decks that became newly buildable.** An ingest is the one event that flips a deck
  from "craft targets outstanding" to "ready to build", and nothing else in the workflow
  reports it — `/roster-review` would, but that is a periodic survey nobody runs after a
  pack. Check the decks `reconcile_crafts.py` listed under "Decks referencing a
  reconciled card" with `deck.py check <id>` and name any that now own everything.
- The `check_all` result.
- Then suggest the natural follow-up: `/apply-changes <id>` to perform any swap the user
  confirms, or `/roster-review` if a lot changed (rotation exposure, craft plan, Arena
  drift — the roster-level questions this command deliberately does not answer).

## Stage 5 — Commit

An ingest REWRITES the source of truth (`card-library.csv`) and everything the rebuild
chain derives from it, so it cannot end at a report: this command had no commit step at
all and left the repo dirty for whoever ran it next. Commit the library plus whatever
Stage 2's rebuild actually changed (`card-mana.csv`, `card-pool.csv`, `gallery.html`,
`card-wishlist.csv` if `reconcile_crafts.py` pruned a row) per the shared **verify +
commit tail** in `docs/verify-commit-tail.md` verbatim — `check_all` gates the commit,
the CURRENT session's `Co-Authored-By:` / `Claude-Session:` trailer ends the message, the
model ID never appears in it, the push goes to the working branch, and anything this
closes in `.cycle/NEXT-SESSION.md` is edited in the same commit.

The Stage 3 fit pass is deliberately NOT part of this: it proposes swaps and writes no
deck file, so there is nothing of its to commit until `/apply-changes` runs.
