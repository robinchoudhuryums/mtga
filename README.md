# MTG Arena Card Library

A structured record of Robin's MTG Arena collection, used as a reference during
deck-building sessions. The collection lives in a single CSV file at the repo
root; a small set of standard-library Python scripts help validate, enrich,
search, and build decks against it.

## The data: `card-library.csv`

One row per unique card **printing** (the same card in two sets = two rows).

| Column           | Notes |
|------------------|-------|
| Card Name        | Full printed name. For MDFC/Adventure cards, front-face name only (unless the back matters for search, e.g. `Cheerful Osteomancer // Raise Dead`). |
| Type             | Full type line, e.g. `Legendary Creature — Merfolk`. |
| Card Text        | Oracle text, verbatim where wording affects rulings. |
| Color(s)         | Color/mana shorthand, e.g. `U`, `B/G`, `Colorless`. |
| Synergies        | Free-text deck-building tags, separated by semicolons. |
| Set Code         | Three/four-letter set code. |
| Collector #      | Collector number within that set printing. |
| Quantity Owned   | Integer count owned. Left **blank** (not `0`) when ownership is unconfirmed. |

Fields containing commas are quoted per standard CSV escaping (the scripts
handle this automatically).

## Tooling

All scripts live in `scripts/` and run on Python 3 with no dependencies, except
`sheets_sync.py` (see below). Run them from the repo root.

### Import — get card data into the library

Five tools write owned-card data, and they are **not** interchangeable: they disagree
about what a quantity means. A deck dump is a **lower bound** (it says what that deck
plays, not what you own); a collection export is **authoritative**. Picking wrong either
undercounts your collection or overwrites it, so `/ingest` exists to route the choice:

| What you have | Tool | A quantity means |
|---|---|---|
| Cards you just crafted or opened | `reconcile_crafts.py` (via `/ingest`) | lower bound — takes `max(existing, line)` |
| A deck list you built in Arena | `import_arena.py --skip-basics` | lower bound |
| A tracker's full-collection CSV/TSV | `import_collection.py` | **authoritative** — sets exact, including down |
| The companion Google Sheet | `sheets_sync.py pull --apply` | authoritative (needs credentials; dry-run without `--apply`) |
| One card to fix by hand | `make app` | interactive |

```
python3 scripts/import_arena.py batch.txt                # merge a deck/collection export
python3 scripts/import_arena.py deck.txt --skip-basics   # true up owned counts from a built deck
python3 scripts/import_collection.py collection.csv      # dry run; --apply to write
```

`import_arena.py` parses MTG Arena's `<qty> <Name> (<SET>) <collector#>` format and
merges into `card-library.csv`, keyed by Card Name + Set Code + Collector # (one row per
printing). Re-imports take the **max** quantity seen (decks share one collection, so
counts don't sum); basic lands are skipped by default (`--include-basics` imports them;
`--skip-basics` is still accepted). A line with **no collector
number** — `4 Llanowar Elves`, or `4 Llanowar Elves (DOM)` from a website list — is
treated as a NAME-level claim rather than a printing: it is compared against the summed
total across every printing you own and tops up the first row only if it exceeds that,
so it can never append a phantom printing that makes a real 4 read as 8.

`import_collection.py` is the counterpart for a full-collection export, and the only tool
here that can **lower** a count — which is why it is dry-run by default, refuses an export
covering under half the library, and leaves cards absent from the export alone unless you
pass `--zero-missing`. A successful `--apply` also stamps **`collection-stamp.json`** —
the date the counts were last *exact* (an apply that finds nothing to change still stamps:
a verified match is a reconcile). Until that stamp exists, `deck.py check`, `deck.py
wildcards` and `card.py` print a one-line ⓘ note that owned counts are **lower bounds**;
once it ages past ~30 days they print its age instead. That note is the honest version of
a mistake that actually happened: a card the owner held read `OWNED: 0` and was excluded
from a recommendation on a wildcard cost nobody owed. Commit the stamp like any other
data file. Columns are matched by alias against the header (so most trackers
work unchanged) and it stops rather than guessing if it can't identify one; map them with
`--map name=Card,qty=Have`. A **finish** column (foil/non-foil), when present, is part of
the identity: foil and non-foil rows of one printing are separate Arena copies and their
quantities **sum**, while a repeated row with the same finish still takes the max (one
holding stated twice) — a finish-blind read halved split holdings on the one tool that
can lower a count.

**Several export printings of one card SUM onto the library row they resolve to.** A
tracker exports one row per *printing*, while the library may hold fewer printings of that
card and ownership is counted per *card* (copies are fungible across sets) — so
`2× (M19) 314` plus `1× (DOM) 168` against a library holding only the DOM printing means
you own **3**. Each entry used to be assigned in turn, so the last one won and the rest
were silently dropped: the row landed on 1 or 2 depending on the order the export happened
to list them, and the report printed one clean line and looked right. A *repeated*
printing is the opposite case and is not summed — a tracker emitting the same
`(name, set, collector)` twice is stating one holding twice, not two holdings, so
identical export keys collapse on `max` first. The same holds when the library keeps the
card in *several* printings and the export names one it does not have: those copies fold
onto an existing printing (one from the same set when there is one) rather than being
filed as ambiguous and dropped. Only a row with **no** set or collector number, for a card
held in several printings, is reported as ambiguous and left alone.

Two more `import_collection.py` safety rules, both about mis-shaped exports. A row whose
quantity cell can't be read as a plain integer (`"1,024"`, `"4 (foil)"`, `"2.0"`) is
warned and **left unchanged — it can never be zeroed by `--zero-missing`**, because the
export mentioned the card, so "absent from the export" is false; fix the column (or
`--map qty=<column>`) if those rows should be set. And when the export has **no
set/collector column at all**, repeated rows of one card are read as distinct printings
and **summed** (a tracker exports one row per printing), with a per-card "SUMMED to N"
warning — the take-the-max rule applies only where a real printing key exists to tell a
restated holding from a second printing.

**After any import, rebuild the derived data** — a new card has no `card-mana.csv` row,
so INV-02 fails until `build_mana.py --pool` runs. `/refresh` runs the whole chain.

### Validate — catch problems early

```
python3 scripts/validate.py
```

Checks the header, that every row has all 8 columns, that Card Name is present,
that Quantity Owned is blank or a non-negative integer, and that there are no
duplicate printings. Warns about rows still missing Type/Card Text. Exits
non-zero on errors, so it doubles as a pre-commit / CI check.

### Enrich — auto-fill from Scryfall

```
python3 scripts/enrich.py --dry-run     # preview
python3 scripts/enrich.py               # fill blank Type / Card Text / Color(s) / Collector #
```

Looks cards up on [Scryfall](https://scryfall.com/docs/api) in **batches** (75 per
request via the collection endpoint, so a few hundred cards take seconds) and
fills only **blank** fields — your Synergies and Quantity Owned are never
touched. So you can add rows with just a Card Name (and ideally a Set Code) and
let this backfill the rest. Handles multi-face cards (with a single-card fallback
for `Front // Back` names).

**Set codes & collector numbers:** Type, Card Text, and Color(s) are the same
across every printing, so they're filled from any match. Collector # is
printing-specific: it's filled from the batch match when that printing's set
equals the row's Set Code, and otherwise via a targeted `/cards/named?exact=&set=`
lookup of the row's own set (the batch endpoint returns one representative
printing per name — usually the newest, rarely the row's set — so this makes the
number actually resolve for older printings). Set mapping applies first (known
Arena→Scryfall differences, e.g. Arena `DAR` = Scryfall `DOM` for Dominaria). If
neither resolves the row's set, Collector # is left as-is, so a wrong number is
never written silently — and enrich now **reports** the set codes it couldn't
resolve (rather than leaving them blank silently), so an Arena-specific code shows
up as a prompt to add it. (Add more mappings in `SET_ALIASES` at the top of
`scripts/enrich.py` as you hit them.)

> Requires outbound access to `api.scryfall.com`. Some managed/CI environments
> block it by policy; if so, run enrich locally. No API key needed.

### Tag synergies — populate deck-building tags

```
python3 scripts/tag_synergies.py --dry-run   # preview
python3 scripts/tag_synergies.py             # fill blank Synergies cells only
python3 scripts/tag_synergies.py --merge     # ADD new tags to non-blank cells, keep hand edits
python3 scripts/tag_synergies.py --force     # REPLACE every cell (destructive — clobbers hand edits)
```

Derives tags for the Synergies column from each card's type line (tribal
subtypes, key card types), oracle text heuristics (counters, graveyard,
reanimator, lifegain, removal, burn, ramp, tokens, …), and — when `card-mana.csv`
has been built — **Scryfall's authoritative keyword list** mapped to
deck-building themes (Surveil → `surveil; graveyard`, Convoke → `convoke;
go-wide; ramp`, Escape → `graveyard; recursion`, …). Using Scryfall's per-card
keywords means real-keyword coverage is complete and maintained, not a hand-kept
list; a `FLAVOR_KEYWORDS` denylist drops card-*unique* Universe-Beyond flavor
ability names (Firaga, Wave Cannon, and the Marvel signature moves — Trick Arrows,
Radar Sense, Technopathy, …) that Scryfall also reports as keywords, so they don't
pollute the tags. The denylist is guarded in both directions: `check_keywords.py`
flags a new set's keyword that isn't indexed yet, and its `flavor_overreach()`
flags a denylisted word that shows up on several cards — i.e. a *real* mechanic
being suppressed. A recurring mechanic that just isn't themed yet (Vivid, Opus,
Jump, …) belongs in `scripts/keyword_baseline.txt`, not the denylist.
Note the writer emits only the canonical 8 library columns, so point it at
`card-library.csv` only — it refuses any other CSV; refresh the pool's tags with
`build_pool.py --all`. Fills only blank cells by default; **`--merge`** adds
newly-derived tags to non-blank cells while KEEPING existing/hand-curated ones (the
safe refresh mode), and `--force` REPLACES every cell (use it only for a deliberate
destructive regenerate). It also warns when `card-mana.csv` is older than the
library, since new cards would otherwise get keyword-less tags. One theme worth knowing about: **`pay life`** tags a card that spends *your* life for an
effect (357 pool cards). It's scoped to you — "each opponent loses 2 life" is a drain
effect, the opposite card — and it exists because an entire archetype was invisible
without it: Dark Confidant read as a *tangential* fit for the deck built around paying
life, on a shared creature type. **`heist`** is the other one to know: it tags a card that
lets you CAST a card out of an opponent's zone (84 pool cards, 0.53%). Keep it distinct from
the older **`theft`** tag, which means "gain control of" — stealing a permanent already on
the battlefield. They are different mechanics, and naming a new theme after an existing one
merges the two silently, since a tag collision breaks no invariant and `check_all` stays
green. Check `MECHANIC_RULES` for the name before adding a theme. These make `query.py
--synergy` / `pool.py --synergy` and the gallery filters useful; tags are
hand-editable. Rerun `build_mana.py` then `tag_synergies.py --merge` after
importing new cards to refresh keyword-aware tags without losing curation.

Each theme has ONE spelling: a type tag and its theme collapse to the lowercase form
(`equipment`, not `Equipment` + `equipment`), and a tribe named in a card's text ("Elves you
control") resolves to the real type (`Elf`) against the subtype list embedded in
`tag_synergies.py`; `check_all` warns when a pool card carries a subtype that list lacks.

Keyword tags read what a card **grants**, not only what it has. Scryfall's `keywords`
field describes the printed card, so a lord handing the whole team deathtouch used to
carry no `deathtouch` tag at all — and for four evergreens the granted case is the
*majority* (indestructible 224 pool cards grant it against 83 that have it; hexproof 151
vs 56), meaning the tag was tracking the exception. `granted_keywords()` reads grants from
oracle text, with reminder text stripped and opponent-scoped or loss clauses excluded, so
a card that strips flying from *their* team is not a flying card.

The list it reads is no longer evergreen-only. That was the same asymmetry one keyword
over — a card that HAD convoke was tagged and one that GAVE it was not — so **ward,
convoke, affinity, prowess and flash** were added on two tests a candidate has to pass
together: it must already be a live pool tag (so no new theme is introduced and the grant
resolves through the same `KEYWORD_THEMES` table as a native keyword), and it must have
real granting cards in the pool. `cascade` passes the first and fails the second, and is
deliberately left out — an unexercised whitelist entry is one nobody can check. Re-run the
roster diff before adding a sixth: the widening moved 55 pool cards and **zero** tier
floors, because `tier_band` grades on `role_tally`, which reads text rather than tags.

### Query — search the collection

```
python3 scripts/query.py --color U --type Merfolk      # blue Merfolk
python3 scripts/query.py --synergy counters            # counters-matter cards
python3 scripts/query.py --set MSH --text "draw a card"
python3 scripts/query.py --min-owned 1 --count         # how many distinct cards you own
python3 scripts/query.py --color G --csv               # emit CSV to pipe elsewhere
                                                       # (--csv emits the LIBRARY columns,
                                                       #  so it refuses a derived file)
```

Case-insensitive substring filters, AND-ed together — except `--color`, which
matches the color-identity **set**: `--color R` returns cards whose identity
contains R (gold cards included, Colorless excluded), `--color colorless` returns
only colorless cards. (The old substring match returned every Colorless card for
`--color R` — the word contains an "r".) Table output by default.
`--min-owned` sums copies across printings (they're fungible in Arena), and
`--count` reports **distinct cards**, not CSV rows — a card printed in two sets is
one card. `--type` is a whole-word match (`--type Elf` does not hit Shapeshifter), in
`query.py`, `pool.py` and `wishlist.py` alike. `query.py` searches only cards you **own** (`card-library.csv`); to search
the full set of cards you *could* play, use `pool.py` below.

### Card — inspect one card in full

```
python3 scripts/card.py "morningtide"            # substring / fuzzy match
python3 scripts/card.py "Ghalta, Primal Hunger"  # exact
```

Every printout ends with a `━━ end · <name> ━━` bar. That is not decoration: piping this
command through `head`/`sed` silently re-creates the partial-text read it exists to
prevent — and it has happened, from the inside, during grading. No closing bar means you
did not see the whole card. Its synergy tags come from `card-pool.csv` first (the corrected store, K-09), the
library row only where the pool cell is blank.

Prints one card's **complete, untruncated oracle text** alongside its mana cost,
**format legality** (from the pool's `Legalities` column), owned quantity,
rarity/wildcard, and which decks run it — in a single view. Use it as the default
way to read a card before grading a cut or recommending a craft: it removes the
temptation to read a *sliced* text dump (which once hid a card's game-changing
clause), and it puts legality up front so a Historic-only card is never mistaken
for a Standard-legal craft (`✗ NOT Standard-legal`). Matches the library first,
then the pool, so it works for unowned cards too.

### Card pool — reference cards you don't own yet

For deck-building you often want to see options beyond your collection. The pool
is a separate reference of Arena-playable cards (built from Scryfall), kept apart
from your owned inventory. `card-library.csv` stays exactly your collection.

```
python3 scripts/build_pool.py            # (re)build card-pool.csv — Standard-legal Arena cards
python3 scripts/build_pool.py --all      # every Arena-craftable card (~16.1k) instead
                                         #   both defaults carry `date<=now`: a set that is
                                         #   SPOILED but unreleased must not supply printings
python3 scripts/build_pool.py --allow-shrink   # permit an empty / far-smaller result to overwrite
python3 scripts/build_printings.py             # (re)build card-printings.csv — every Arena printing, for choosing art
```

`build_pool.py` refuses to overwrite an existing pool with an **empty** result (a
query typo, or Scryfall's zero-match 404) or one **less than half** the current row
count — so a mistaken query, or a plain Standard rebuild run over a full `--all`
pool, can't silently destroy the reference. Pass `--allow-shrink` when the shrink
is intentional. (The write itself is atomic, so an interrupted build leaves the
existing pool intact.) `--out` is schema-guarded in both directions: pointed at a file
that already holds a *different* schema — `--out card-library.csv`, say — it refuses
before doing any work, rather than overwriting your inventory with the pool's columns.

`card-pool.csv` carries a **Rarity** column (= Arena wildcard cost) and a
**`Released`** column (each card's set release date). `build_pool.py` also writes
a `card-pool.build` sidecar stamping when the pool was last built (plus the query it
was built for, and a content hash of `tag_synergies.py` — so editing a tag pattern
defeats the one-week freshness reuse and the pool's `Synergies` really are re-derived,
which used to be a silent no-op) — together these
let `deck.py suggest` reason about **rotation** (Standard holds ~the last 3 years
of sets), flagging picks whose set has aged out even when the static `Legalities`
snapshot still says `standard`. Search the pool with `pool.py`, which joins
against what you own so each result is flagged owned or craftable:

```
python3 scripts/pool.py --color U --text "counter target"    # all blue counters, owned or not
python3 scripts/pool.py --color G --synergy ramp --unowned   # green ramp you'd need to craft
python3 scripts/pool.py --synergy removal --rarity rare,mythic --unowned
python3 scripts/pool.py --type Merfolk --count               # how many exist vs. how many you own
python3 scripts/pool.py --within WUBRG --role ramp --unowned # anything a five-colour deck could CAST
python3 scripts/pool.py --regex 'choose a creature type'     # search the EFFECT SHAPE, not the noun
```

**`--regex` searches oracle text as a regular expression, and it is the one to reach
for when the effect has no fixed noun.** `--text` is a substring match, so a literal
search cannot see a generically-worded effect: a chosen-type lord says "as this enters,
choose a creature type" and never contains the type name, a steal effect says "exchange
control" rather than "destroy", and a zero-result substring sweep reads like a fact about
the format when it is only an unverified search. Reminder text is stripped before matching,
the same way the synergy tagger and the role classifier read a card, so `(You may cast…)`
boilerplate cannot mint a hit — pass `--regex-raw` to keep it (fetch-land riders live
there). It composes with every other filter:

```
python3 scripts/pool.py --regex 'artifacts you control (get|have)' --within U --legal standard
python3 scripts/pool.py --regex 'exchange control of|gain control of target' --unowned --full
```

`--legal` takes the repo's format names and reads them the way `deck.py legal` does:
`brawl` is the 100-card format and `standard brawl` the 60-card one (checked against
Scryfall's `standard`), with a one-line note naming the size each search covers. An unknown format is
refused with the list, rather than silently matching nothing.

`--color` matches the identity set, as in `query.py` (`--color R` excludes
Colorless; `--color colorless` for colorless cards). **`--within` is its
complement and the one to reach for when surveying for a DECK**: `--color` asks
"does this card's identity CONTAIN these colours" (a superset test, so `--color G`
on a WUBRG deck returns mono-green cards and misses every gold one), while
`--within WUBRG` asks "does this card FIT a deck of these colours" — a subset
test, colourless passes. Drafting a three-colour deck and filtering with `--color`
is how a survey silently excludes most of the cards it was run to find. The other
filters are substrings. Each row shows `×N` (copies owned) or `craft`, plus rarity; the
summary totals the wildcard cost of the craftable results. Rebuild the pool after a new set
releases. For formats outside the stored pool (e.g. a one-off Historic card),
just ask Claude Code — it can query Scryfall live and cross-check your library.

### Wishlist — track craft targets you don't own yet

`card-wishlist.csv` is a curated shortlist of **unowned** cards worth crafting,
slotting into a deck, or building a new concept around — kept apart from your
owned inventory (`card-library.csv`) and the full pool (`card-pool.csv`). Each card
is auto-enriched (Rarity, Color, Type, oracle text, synergy tags) from the pool,
with a Scryfall fallback for cards the pool lacks (e.g. newer double-faced cards,
stored under their full `Front // Back` name). Three columns are yours to annotate:
**Target** (a deck id, `general`, or `concept: …`), **Note** (why it caught your
eye), and **Power** (a 1–10 hand-graded constructed-power score — see `--rank`
below, which blends it with theme fit).

```
python3 scripts/wishlist.py --add batch.txt   # append a batch (enriches + AUTO-seeds a Power estimate)
python3 scripts/wishlist.py --add batch.txt --target 6 --note "why"   # ...stamping the home deck + note onto the NEW rows (an unknown deck id is refused before any Scryfall work); re-adding a listed card with --target APPENDS that deck to its Target; a pasted (SET) COLLECTOR# no pool/library row holds is replaced by the pool's printing, and the change is printed
python3 scripts/wishlist.py                    # browse the whole wishlist
python3 scripts/wishlist.py --set SOS --rarity rare,mythic   # filter (AND-ed; --set exact, --target per deck id, --note substring)
python3 scripts/wishlist.py --color R --synergy firebending  # by color/theme (--color is set-matched, like query.py)
python3 scripts/wishlist.py --target 14        # what you've earmarked for a deck
python3 scripts/wishlist.py --by-set           # PACK OPTIMIZATION: cards per set, by rarity
python3 scripts/wishlist.py --rank             # WILDCARD PRIORITY: theme fit + hand-graded power, blended
python3 scripts/wishlist.py --budget "9M 10R 38U 48C"   # optimal craft plan within a wildcard budget (shows the same ⚠rot + pow?/pow!/pow~ checks as --rank)
python3 scripts/wishlist.py --budget "3R" --set TMT     # ...scoped to one set (filters apply to --rank/--budget/--by-set)
python3 scripts/wishlist.py --seed-power       # first-pass heuristic estimate for BLANK Power cells (+ --write)
python3 scripts/wishlist.py --owned            # cards you've since acquired — prune these
python3 scripts/wishlist.py --audit-targets    # flag cards whose Target deck can't cast them (hybrid-aware color drift); exits non-zero if the roster can't be loaded — a SKIP is not a clean bill
python3 scripts/wishlist.py --suggest-targets  # propose a Target per card (confidence-flagged)
python3 scripts/wishlist.py --suggest-targets --write   # auto-fill the confident picks
```

**Auto-targeting workflow (efficient + catch-all-resistant).** `--suggest-targets`
scores each card's fit to every deck by **theme rarity (idf)**: a card that shares
a *specific* theme with a deck (food → Gastromancer, earthbend → Earth Kingdom,
the Ninja `sneak` package → Honor Among Thieves) gets a confident `STRONG`/`ok`
pick, while a card that only overlaps on *generic* themes (`etb`, `counters`,
`tokens`, `lifegain`, …) — the ones central to nearly every deck — is flagged
`review`. That idf-weighting is deliberate: raw theme-overlap makes broad decks
(5-color, or many-themed like Gastromancer) act as **catch-alls** that soak up
anything castable; weighting by rarity kills that. Evergreen keywords (trample,
deathtouch, …) are excluded from the signal too, so an incidental keyword can't
manufacture a false-confident match. The intended loop for a new batch:

1. `wishlist.py --add batch.txt` — append + enrich.
2. `wishlist.py --suggest-targets --write` — auto-fill the `STRONG`/`ok` picks
   into blank `Target`s (never overwrites your edits without `--overwrite`).
3. Judge only the `review` cards from card text — they're the generic-value /
   multi-home / new-concept cards where the tag heuristic genuinely can't decide.

`--by-set` is the gem-spending view: it ranks the sets by how many wishlist cards
each pack could net you (broken down by rarity), so you open the highest-value
packs first. `--rank` is the **wildcard-spend order**. It scores each card on three
independent axes and blends them:

- **Fit** — theme fit (the same idf model as `--suggest-targets`). This is a synergy
  signal, **not** raw power — an idf model can't tell that a generic-tagged
  planeswalker is a bomb.
- **Power** — the hand-graded 1–10 `Power` column (constructed impact), so those
  bombs aren't buried by a low fit score.
- **Breadth** — cross-deck reuse (the `use` column, ★ at ≥3): how many decks the card
  is castable in **and** shares a *specific* theme with (generic overlap doesn't
  count). A **bounded** bonus to the blend, so a multi-home craft outranks an equal
  fit+power one-deck sidegrade without ever dominating — craft once, play it
  everywhere (copies are fungible across decks).

A fourth column, **`uq` (ability-distinctiveness, 0–10)**, is *diagnostic* (it does
**not** feed the blend): how distinctive a card's abilities are — ~0 is generic
templating (`etb`/`tokens`/`sacrifice`, the overlap that trips broad synergy checks),
high is a distinctive mechanic. It's the **max of two signals**: **tag-rarity** (how
rare the card's synergy tags are across the pool) and a **structural** read of the
oracle text's shape (an unusual non-ETB trigger, a non-mana activated ability, rule-
bending/replacement language, modality) — so a distinctive card whose ability was
*tagged* generically is still caught by its text (Ragnarok's dies-trigger, a copy
engine), while a truly generic card (low on both) stays ~0. A low `uq` on a `review`
card confirms it's filler; a high `uq` says the tags under-read it (grade from text).
The same metric feeds a **bounded** nudge in `deck.py cuts` (its `Uq` column) — a
generic-ability body sorts up the cut list, a distinctive card is protected —
orthogonal to Power (a vanilla 6/6 is high power, low distinctiveness).

**Lands are scored on a different axis.** A land has no synergy themes, so theme
fit would sink it to ~0; instead `--rank` rates a land on **manabase value** for
its target deck — how much of the deck's colors it actually produces (a WB dual in
a mono-W deck is half-dead), with a bonus for entering untapped — on the same
0–10 scale, then blends that with `Power`. So a dual or verge that fixes a
two-color deck ranks as the real upgrade it is (`sig: manabase (land)`), instead
of being buried under spells.

A craft target whose Standard-legal set rotates this year or next is flagged
**`⚠rot~YEAR`** — a wildcard there won't last, so verify before spending (the timing
is a heuristic from set release; a reprint can read early).

The two are normalized and blended 50/50 into a `combined` score; the list still
groups into fit tiers (A = confident home / real breadth, B = one clear deck,
C = situational). A **`state`** column shows each card's target deck as
`tier·remaining-crafts` (★ = the card helps *finish* a near-complete deck), so a
wildcard that **upgrades a deck you already play** (low remaining) reads apart from
one that only **builds an unbuilt project** (a big remaining count) — the strategic
overlay the raw combined score can't capture. Cards with a blank `Power` are marked
`pow?` and flagged, since `--add` auto-seeds an estimate you should review. The
published wishlist artifact renders the same data with a
live **fit↔power slider** so you can reweight the ranking on the fly. `--owned`
flags anything you've since crafted so you can drop it (or reconcile it with
`reconcile_crafts.py`, below). Set `Target`/`Note`/`Power` by editing the CSV
directly. Paste a new batch anytime — Claude Code can add it and suggest which
deck each card fits.

**Ranking sanity is gated.** Because the fit model's "specific theme" cutoff is
distribution-sensitive (it once drifted and silently reclassified a real tribe as
"generic", burying bombs), `scripts/check_rankings.py` asserts the cutoff still
behaves — a rare theme stays *specific*, a broad theme stays *generic* — and it
runs inside `check_all.py`, so a scoring regression fails the integrity gate.

### Reconcile crafts — fold newly-crafted cards into the library

```
python3 scripts/reconcile_crafts.py crafts.txt          # dry run (default)
python3 scripts/reconcile_crafts.py crafts.txt --apply   # write, with .bak backups
```

When you craft (or discover you already own) cards, paste them as an Arena export
(`1 Doctor Doom (MSH) 95`). This adds each to `card-library.csv` (a double-faced
card under its **front** name, matching the library convention — and a printing the
library already stores under its full `A // B` name is matched by front face and
bumped in place, never duplicated), adds the matching
`card-mana.csv` row so INV-02 keeps holding (a **blank** row when the card has no
source mana row yet — a later `build_mana.py`/`/refresh` fills the cost), drops it
from `card-wishlist.csv`, and lists the decks that reference it so you can re-check
buildability. For a **new** card the line's quantity is the owned count; for a card
**already** in the library it takes `max(existing, line)`, so pasting a deck-dump
slice (each line a lower bound) can't silently drop a real count — pass
`--set-exact` to set the count exactly (allowing a deliberate decrease). Within one
pasted deck, `Deck` and `Sideboard` copies of a printing **add up** (a Bo3 export with 2
maindeck and 2 sideboard proves 4), using the same section-aware reading as
`import_arena.py`; the section headers themselves are not reported as cards. Lines that
look like a card but don't parse are reported (not silently skipped), and **basic lands
are skipped** — they aren't part of the collection (unlimited in Arena), so pasting a
full deck list here is safe; the skipped lines are listed rather than silently dropped.
Dry-run by default; after `--apply`, run `build_gallery.py` + `check_all.py` (or `/refresh`).
This is the fast fix for the **"not in library" undercount symptom** — a card you
own that `deck.py check` still lists as a craft target.

**Never pipe an `--apply` run through `head`.** The writes run BEFORE the report by
design: the report used to come first, so a pipe that closed early
(`... --apply | head -6`) raised `BrokenPipeError` on the next `print()`, exited 1, and
wrote **nothing** — after printing what read as a success summary, because the one
disambiguating line (`Applied (with .bak backups)`) fell below the cutoff. Two batches
were lost that way on 2026-08-18. Writing first means a truncated pipe can only cost you
OUTPUT, never DATA, but the truncated report is still unreadable — use `tail`, or no pipe
at all. Note `check_all` cannot catch this class: a card missing from `card-library.csv`
breaks no invariant, which is exactly why `verify_ingest.py` exists (see below).

### Deck — manage decks and variations

```
python3 scripts/deck.py list          # every deck + variant, with buildable status
python3 scripts/deck.py wildcards     # roster-wide crafting plan (wildcards to finish decks)
python3 scripts/deck.py wildcards --dedup   # cross-deck union of craft targets, best value-per-copy first
python3 scripts/deck.py wildcards --by-set --decks 84 85 86   # pack planning: what these decks still need, grouped by set
python3 scripts/deck.py audit         # roster triage: one line per deck — which decks need a tune
                                      #   (incl. Pld = matches played, report-only)
python3 scripts/deck.py similar 40    # decks most alike by central-theme overlap (is it distinct?)
python3 scripts/deck.py resolve "Bloom Tender" "2 Island"   # names → deck lines `<qty> Name (SET) #`
python3 scripts/deck.py resolve --check 76   # verify a WRITTEN deck's (SET) COLLECTOR# fields (strict)
python3 scripts/deck.py resolve --fix 76 --apply   # ...and REPAIR the bad ones in place (never by hand; a deck id, not a path — only the (SET) # part of each line changes)
python3 scripts/deck.py printings "Fatal Push"   # each Arena artwork once: set, number, year, artist, showcase / borderless, which decks use it (--all: every printing)
python3 scripts/deck.py set-printing 128 "Fatal Push=(KLR) 84" --apply   # use that art in one deck (dry run without --apply; `=default` goes back)
python3 scripts/deck.py check 20a      # owned vs needed + a castability lint (off-color cards)
python3 scripts/deck.py diff 20 20a   # what variant 20a changes vs base deck 20
python3 scripts/deck.py arena 20a      # emit an Arena-importable decklist to paste back (a Brawl deck's commander goes under its own Commander heading, as Arena exports it)
python3 scripts/deck.py stats 20a      # curve, colors, types, cost flags, roles + interaction profile + protection / tempo / hand-attack lines
python3 scripts/deck.py mana 20a       # hybrid-aware color requirements + castability lint
python3 scripts/deck.py consistency 20a # opening-hand keepable %, land drops, P(cast on curve) + source fix; a ◊ row's discount (convoke, affinity, "costs less") is not priced — it books the printed cost
python3 scripts/deck.py consistency 20a --tempo # + a simulation of one land a turn and TAPPED lands: what the taplands cost on curve, per card and per turn (report-only; compare two manabases on scratch copies)
python3 scripts/deck.py lands 20a      # a measured PACKAGE of land swaps: each cut and add with its text and gain, retested on fresh shuffles, then the spells you can also play as a land and what each costs the mana; --owned / --unowned, --keep / --allow-cut "<land>", --max N (prints, never writes; 5–45s)
python3 scripts/deck.py lands --decks 84-124 --owned   # the same plan for many decks, most to gain first (--all for the roster); saved deck by deck, so a stopped run carries on
python3 scripts/deck.py lands --decks 84-124 --craft 10  # the unowned lands that help the most decks, measured on top of each deck's owned plan (minutes)
python3 scripts/deck.py tribes 20a     # creature-subtype breakdown + type-matters synergies
python3 scripts/deck.py engines 20a    # enabler ↔ payoff balance for the deck's engine themes
python3 scripts/deck.py targets 20a    # TARGETS for its own gated effects (MV caps, sac costs) + STATE gates (dead / free / CONFLICT — an attacks-alone card in a go-wide deck) + LEGEND RULE (copy effects vs a legend-heavy list)
python3 scripts/deck.py suggest 20a --owned   # pool cards that fit; --owned = 0-wildcard upgrades
python3 scripts/deck.py suggest 20a --lands --owned  # MANABASE recommender: owned lands that fix your colors (fixing + synergy + scarce-color nudges; any-colour lands and basic fetches included). A land ALREADY in the deck is a candidate — an `In` column shows the copies you run, since "play a second one of that untapped dual" is the commonest real manabase fix; only the format copy limit and basics are excluded.
python3 scripts/deck.py suggest 20a --needs   # STRUCTURAL needs the theme model can't see: fixing · acceleration (--ramp) · interaction (--interaction, board-scalers flagged; each pick prints `fills:` for this deck's interaction gaps it closes and `also:` for what else it feeds, `--sort gap` ranks on that); its colour sources are the same count `consistency` prints
python3 scripts/deck.py legal 20a      # construction lint: deck size, copy limits, format legality
python3 scripts/deck.py shape 20a      # wide vs tall, fast vs slow — the structural read themes can't give
python3 scripts/deck.py cuts 20a       # rank the deck's weakest-fit cards as cut candidates
python3 scripts/deck.py screen 20a <names>    # re-score candidate cards against the deck AS IT IS NOW (★ strict upgrade, ✱ multiplier)
python3 scripts/deck.py flex 20a       # suggested swaps (#~ lines) + stale ones: dead -Out, already-run +In, contradicted note figures
python3 scripts/deck.py swap 20a --cut A --add B   # preview deltas + FULL oracle text of both; --apply writes (.bak) + auto-retires stale #~ flex lines
python3 scripts/deck.py swap 20a --cut A --add B --apply --section Removal   # ...and file the new line under `# Removal` (verbatim; never hand-move a card line)
python3 scripts/deck.py swap 20a --undo --apply   # reverse this deck's LAST swap and drop its ledger row; refuses if the file changed since
python3 scripts/deck.py swap 20a --package "A=B" "C=D"   # preview several swaps as ONE change: combined vector, floor, legality; writes nothing
python3 scripts/deck.py swap 20a --package "A=B" "C=D" --apply   # ...then apply them in order, one process: same .bak / checks / ledger rows as single swaps
python3 scripts/deck.py apply-flex 20a 2      # promote flex swap #2 into the 60 (--apply writes)
python3 scripts/deck.py feedback             # how cuts/suggest scored against the swaps you applied (report-only)
pbpaste | python3 scripts/deck.py verify 20a  # diff a pasted Arena export against the stored deck
pbpaste | python3 scripts/deck.py sync        # reconcile MANY decks from one Arena paste (--apply to write)
python3 scripts/deck.py text 20a              # full oracle text of every card (read before grading)
python3 scripts/deck.py suggest 20a --unowned --full  # picks WITH full text + keywords + flags
python3 scripts/deck.py suggest 20a --unowned --limit 0  # the WHOLE ranking, not the top-20 window
python3 scripts/deck.py suggest-homes "Crib Swap"    # which decks a card fits, with a fit-strength label
python3 scripts/deck.py rotation             # roster-wide: which Standard decks run cards aging out (what rotates next); --within N, --years N, --format
python3 scripts/deck.py rotation 20a          # ONE deck's rotating cards by year, OWNED included (check flags craft targets only)
python3 scripts/deck.py brawl                 # roster-wide: which decks are closest to a legal Brawl conversion + the best commander for each
python3 scripts/deck.py coverage              # roster-wide: decks per game plan, then colour combinations, play styles and tribes NO deck plays, with possible commanders; --format standard, --limit 0
python3 scripts/deck.py preflight 20a         # one-call verify: legal + owned + castable + integrity
python3 scripts/deck.py quality 20a --json    # deck-quality vector; --vs FILE diffs a before-snapshot
python3 scripts/deck.py tier 20a              # claimed #: tier: vs the tier its metrics support
python3 scripts/deck.py tier 20a --to A       # gap to A + owned fillers AND craft targets for the short axis
python3 scripts/deck.py tier 20a --audit-rationale  # is the #: tier: argument still true? (cut cards, stale figures)
python3 scripts/deck.py redundancy 20a        # competitive consistency: virtual (functional) copies first, duplicates as fallback
python3 scripts/deck.py history 20a           # the deck's git change history (its changelog); --since YYYY-MM-DD adds the net card change since then
python3 scripts/deck.py quality 20a --at HASH # compare this deck's list at a past commit vs now
```

`feedback` closes the loop on the recommenders. Every ranking model here grades
itself on its own argument; `swap --apply` is the only moment a real add/cut
*decision* is observable, so it now appends a row to `recommendations.csv` recording
where `cuts` ranked the card you cut and whether `suggest` surfaced the card you
added. The report **leads with the disagreements** — swaps where the model wanted to
keep the card you cut — because an *agreement* is contaminated: you read the shortlist
before deciding, so a high agreement rate partly measures the list's influence rather
than its accuracy. A disagreement is a case the model got wrong either way. Below ~20
swaps it refuses to compute a rate at all.

The rate is **split by creature vs noncreature cut**, because one pooled number hid a
two-fold difference: at 100 swaps the pooled figure reads 62%, while noncreature cuts
agree 83% and creature cuts sit at 42% — a coin flip, and the median creature cut sits
61% toward "keep", i.e. the model typically wanted to keep the card you cut. (The sample
has doubled since the split was first measured at n=52, where the three figures read
63% / 90% / 45%; the conclusion held and both segments drifted slightly WORSE, which is
the honest direction for a signal that was never re-weighted.) The cause is that `cuts` scores a
card by *summing* theme weights over its tags with no normalization for tag count, and
creatures carry roughly twice as many tags as noncreature spells (tribes, keywords and
ability tags), so they are systematically protected from the cut list. Normalizing was
simulated across all 64 decks and does not fix it, so this is reported rather than
re-weighted: **on a creature-heavy deck, treat the cut ranking as a shortlist rather
than a signal** and grade from the printed oracle text. It is **report-only and never feeds back
into a score** — the scoring terms are bounded and gated by `check_suggest` so they
can't silently reorder a tuned deck, and an automatic re-weighting would defeat that
invisibly. The rank of each chosen add is also printed as a **percentile** of the candidates it was
ranked among: a 100-card Brawl deck ranks against about four times as many cards as
a Standard deck, so its raw ranks run about four times higher for the same quality of pick —
compare decks on the percentile. Note that "add not surfaced" is expected to be common: `suggest` filters to
cards sharing a synergy theme, so it is structurally blind to lands and off-theme
removal (that's what `--lands` / `--interaction` / `--ramp` are for).

`feedback` also prints an **Outcomes** section, joining the ledger to `matches.csv`. That
join is the only signal in this toolkit the models cannot influence: everything else grades
them on their own argument, and even the agreement rate above is partly the shortlist's
influence on you. It splits each deck's record at its **first recorded swap** — per deck,
never per swap, because a deck accumulates many swaps whose windows overlap almost
completely and pinning a result on one of four changes made the same week is a story, not a
measurement. **It refuses to report a rate below ~20 games on one side**, which is where
the record sits today (651 swaps against 82 logged matches, best deck n=8), so what it prints is the
COVERAGE — how far the record is from being readable — rather than a number. That refusal
is the honest output; the analysis exists now so it is ready when the games are. Like every
other read of the match record, it never feeds back into a score, and
`tests/test_recommendations.py` enforces that structurally.

`audit` is the **roster triage** for when you don't want to full-tune all your
decks at once. It prints one offline line per deck — competitive **`Tier`**
(S/A/B/C/D win-capability, from the deck's `#: tier:` header; sort with
`--by-tier`), ownership drift (`Own`), construction legality (`Legal`), color
strays (`Cast`: `Nu` uncastable / `Ns` identity stray / `Na` of those, an off-color
ABILITY), interaction count (`Int`),
and central-theme count (`Thm`) — then
labels each deck **★ TUNE** (a hard problem: illegal or uncastable cards),
**craft** (just unbuilt), **review** (a soft flag: an off-color **ability** or thin
interaction), or **ok**. Only `Na` reaches the `review` verdict: a stray explained by a
hybrid pip is a card you simply pay on-color — two R/W hybrids in a mono-W deck are
white cards there — whereas an off-color activated ability is dead mana you can't spend.
Counting both had put 22 of 63 decks in `review` with nothing actionable in any of them. It reuses the exact `check` / `legal` / `mana` / `stats`
primitives, so a flag means the same thing it does in those commands — but across
the whole roster in one pass and with no Scryfall calls. Use it to pick the few
decks worth the expensive `/tune-deck` read; `--flagged` hides the `ok` rows.

`text` dumps every nonland card's **full oracle text** with a `⌘ keywords:` line
(Scryfall's per-card keyword list) and a `⚠` on the classes a role/tag label can
miss — board-wide / modal / leaves-play / deck-dependent (converge·devotion·
affinity·X) / ◊·△ alt-cost. It's the "read before grading" step: never judge a
cut/keep/swap from a role label or a truncated field. `deck.py cuts` and `deck.py
suggest --full` print the same text+keywords+flags for cut candidates and for
add/craft picks respectively, so both sides of a swap are graded from text. The
keyword line means a named mechanic (Warp, Increment, …) is surfaced explicitly
rather than skimmed as an ordinary word. `query.py --full` / `pool.py --full` do
the same for a themed deep-read of your owned library or the whole pool.

`cuts` also marks **`⚡ cost-as-upside`**: a card's additional cost reads as a
drawback to every model here, because they all grade a card *in isolation* — but in
the matching deck the same clause is an engine trigger. A kicker that returns a land
re-triggers landfall; a Warp / "when this leaves the battlefield" clause is what moves
its counters onto your threat; a sacrifice cost feeds your outlets. The flag fires only
when the deck's own themes invert the cost, and it never changes the ranking — it tells
you to read the card in context before cutting it.

`cuts` also marks **`✱ multiplier`**, and the reason it had to is worth stating: a
doubler's value lives in the *rest* of the deck, and **both** halves of the cut score
are blind to that — theme fit sees a card with few tags, and role credit sees no
functional role, because "doubles a trigger" is not a role. So Delney, Streetwise
Lookout, which doubles the triggered ability of every creature in a deck's small-body
engine layer, ranked as that deck's **weakest card**. The information was already in
the toolkit: the doubler model was built for `suggest-homes` and scored Delney
correctly, restriction and all. `cuts` simply never asked. It now routes the same
primitives, bounded and worth zero when the deck doesn't feed the axis — a doubler with
nothing to double genuinely *is* cuttable.

**`deck.py screen <id> <names…>`** re-scores a list of candidate cards against the deck
**as it currently stands**. That sounds like `suggest-homes` for a batch, but it exists
for a different failure: a pile graded *once* keeps those verdicts after the plan
changes. A 76-card pile screened against one plan, then re-read only for the cards
someone happened to re-raise, carries expired reasoning forward on everything else —
which is how four genuinely good cards stayed excluded for reasons that had stopped
being true. Re-run it after **any** change of plan, not once.

It prints each candidate's **full oracle text by default** (`--no-text` suppresses it,
`--full` remains as a no-op). The text was implemented from the start — behind an opt-in
flag that no skill and no session ever passed, so the highest-volume verdict surface
handed out KEY/tangential labels bare, and five cards in one session were mis-graded from
exactly those labels. Evidence on a verdict surface is opt-*out* now, never opt-in: a
label is how a card gets mis-graded; the text is how it gets read.

It also answers a question nothing else asked: is this candidate a **`★ STRICT
UPGRADE`** of a card already in the 60? Prayer of Binding is Liminal Hold plus Flash —
identical cost, identical text — and Liminal Hold was in the deck while Prayer of
Binding sat on the excluded list. The test is deliberately conservative *text
containment*: every clause of the incumbent present in the candidate, same or lower
mana value, and the candidate doing strictly more. Identical text at identical cost is
**redundancy, not an upgrade** — often a good thing. It misses most real upgrades by
design, so its silence is not a verdict.

`sync` is `verify`'s write half, for many decks at once: pipe an export containing one
or many `Deck` blocks and it matches each block to its closest stored deck (the same
auto-match the dashboard's stale-check uses) and **rewrites the drifted files to match
Arena**. Dry-run by default — `--apply` writes each with a `.bak` and the INV-04
re-check. Edits are line-level, so an existing card keeps its printing and its place in
the file and only its quantity changes; the `#:` header, `# Creatures` section comments
and `#~` flex lines survive. If a block matches two variants nearly equally it's flagged
**low confidence** and skipped on `--apply` (re-paste that deck alone, or `--force`).
A block holding fewer than 75% of the matched deck's cards is flagged **TRUNCATED?**
and skipped the same way — a partial paste is a subset, so it would otherwise match
with full confidence and rewrite the stored deck down to the fragment (`--force` for
a deliberate cut). The mirror case — a block more than 125% the size of its match, which
is usually two decks run together — is flagged **OVERSIZED?** and skipped too. A
`Companion` block is treated like a sideboard: a companion starts outside the game.
Before this, spotting drift and repairing it were separate jobs: you read a diff, then
hand-edited each file.

**Placement is automatic when the type settles it.** An added card that inherits a
section its TYPE contradicts — a land under `# Nonland` or `# Interaction`, a spell under
`# Lands` — is moved, verbatim and in the same write, to the one header that fits; a land
always goes to the deck's one land header. The dry run and `--package` say where it will
land (`↪ section: will place under …`). When the mismatch is about what the card DOES
(protection under `# Interaction`), or two headers fit, it only warns and names them,
because a person may have filed it there on purpose. `--keep-section` leaves the line in
the cut card's slot, for one swap or a whole `--package`. A spell you can also play as a land
may sit under either header. Only a header's leading label counts (`# Lands (24) — duals…` claims
lands; `# Interaction / tricks` claims nothing), and a header that wraps onto several `#`
lines is one section.

**`swap --section "<header substring>"`** places the added line under a named
`# section` and overrides the automatic placement. Use it whenever the swap's
section-mismatch warning fires, and **never move the line by hand**: relocating four
lines that way in one session invented two collector numbers, because a hand edit
retypes the `(SET) COLLECTOR#` fields that only `resolve` is allowed to produce. The
flag moves the line verbatim as part of the same write, and refuses an absent or
ambiguous header *before* writing — so a mistyped section aborts the swap rather than
leaving a misfiled line with an error printed after the fact. Ambiguity refuses rather
than guessing, because filing a card under a header you did not choose is the same lie
the warning is about.

**`deck.py move <id> "<card>" --section "<header substring>"`** is the standalone form,
for a misfiled section you only notice *after* a swap has landed. Same verbatim
relocation, same refuse-ambiguous-before-writing, dry-run until `--apply` — and it writes
**no `recommendations.csv` row**, because a relocation is not a decision. Before it
existed the only repair was a swap-out/swap-in pair, which recorded both halves to the
ledger as if cutting the card you had just added were a real call; four such rows had to
be pruned. Never fix a section with a swap pair again.

`verify` reconciles a decklist you've edited in Arena against the repo: pipe or pass
its **Arena export** (`<qty> <Name> (SET) <#>`) and it reports **identical** or a
`+/−` differential by card — `+` = the paste has more, `−` = the repo has more. It
compares by card **name and quantity** (printings and basic-land art of the same
card count as a match, since Arena copies are fungible), includes basics, and exits
non-zero when they differ, so it's scriptable. Sideboard, Maybeboard and Companion lines
in the paste are ignored (stored decks are the maindeck) — the same rule `sync` applies,
so the two can't disagree about one export.

`suggest` fingerprints a deck by its **colors** — the deck's declared
`#: colors:`, falling back to its cards' mana **costs** (never color *identity*,
so a card's off-color activated abilities don't drag in uncastable picks) — and
its synergy themes (weighted by how central each is), then scores the Arena pool
(`card-pool.csv`) for cards that fit — castable, sharing the deck's themes, not
already in the list — and flags each as owned (`×N`) or `craft` with its wildcard
rarity. Use `--owned` to
scour only what you already have (0-wildcard upgrades sitting in your roster),
`--unowned` for craft targets only, and `--limit N` (or `--limit 0` for no cap)
to size the list. It composes the same synergy tags and color data the rest of
the tooling uses, so brew upgrades fall out of what you already own plus what
you'd craft.

The ranking is **needs-aware**, not just theme overlap: the impact-role credit is
**saturation-discounted** (the deck's 9th removal spell scores far below its 1st, so
`suggest` stops piling onto an effect you're already deep in), the score is nudged by
a bounded **curve factor** (gently favoring a thin cheap slot, penalizing an over-full
one), and a modest **power co-signal** (the wishlist's rarity+role seed) floats a
BOMB up even on a modest theme fit — all bounded so theme fit stays in charge, and
gated so a weighting change can't silently reorder a tuned deck.

Each pick also carries a **`Decks` column** — a cross-deck reuse count of how many
of your *other* decks the card is *castable* (its identity ⊆ the deck's colors)
**and** shares a **specific central** theme with (the deck being analyzed is excluded,
so it can't inflate its own picks). "Central" means a theme carried by at least a
quarter of that deck's most-common theme's copies; "**specific**" means it isn't one of
the generic themes nearly every deck shares (`etb`, `tokens`, `counters`, `lifegain`, …)
or a broad background tribe — unless it's that deck's `#: protect:` build-around spine.
Centrality alone wasn't enough: it left the count saturated (99% of a deck's picks
scored ≥3, and the median pick "fit" 31 of 56 other decks), so the column said nothing.
It's the same gate the wishlist's `use` column applies, so the two breadth signals
agree. Read it as a rough value-per-wildcard signal (a craft that fits several decks
outranks a one-deck sidegrade) — breadth, not curated fit. A "High cross-deck reuse"
line summarizes the top picks.

By default `suggest` also **filters to the deck's `#: format:`** (using the
`Legalities` column `build_pool.py` writes), so it won't recommend a card you
can't legally play or acquire in that format — a Historic deck gets Historic-legal
picks, a Standard deck gets Standard-legal ones. Override with `--format <fmt>`
(e.g. `--format standard` to check what a Historic brew would need for Standard)
or `--any-format` to turn the filter off. (Requires a legality-aware pool; rerun
`build_pool.py` if yours predates the column.)

On top of that static filter, `suggest` layers a **date-aware rotation check**:
using each card's `Released` date and today's date, it marks a pick **`⚠rot`**
when its set is more than ~3 years old (rotated out of Standard, or rotating
soon) — so a stale `Legalities` snapshot can't surface a card you can no longer
play. It also warns when the `card-pool.build` stamp is old (the pool itself may
have gone stale since a rotation), prompting a `build_pool.py` rebuild to refresh
both the legality snapshot and the date stamp.

`wildcards` reads every deck's craft targets (cards you're short of), prices each
by rarity (= its Arena wildcard, from `card-pool.csv`, with a live Scryfall
fallback for non-Standard cards), and reports three things: per-deck wildcards to
finish (closest-to-done first), the **highest-leverage crafts** (one card that
unblocks multiple decks), and the total wildcards to make the *whole* roster
buildable — deduplicated, since one shared collection means a card is only ever
short by `max(any deck needs) − total owned`. `--dedup` turns that union into the
whole report: one row per distinct craft target with copies short, rarity, the decks
it serves and a `⚠rot~YEAR` flag, ranked by decks-served then rarity — the "most
efficient next N crafts" view. `check` marks rotating craft targets the same way, so
a wildcard about to leave Standard is flagged wherever the spend decision happens.
`resolve --expect 60` fails a from-scratch draft that doesn't total 60 (it always
prints the total). **`resolve --check <deck>` is the other half — run it on any
freshly written deck file.** It re-reads an existing file's `(SET)` and
`COLLECTOR #` fields against known printings instead of resolving names, and it is
STRICT where `check_all` is soft: an unheld printing FAILS here, because a drafted
file's lines were supposed to come from `resolve` in the first place, so a mismatch
there is a typo (a real alternate art is in `card-printings.csv` and passes). Eleven hand-written land
numbers shipped wrong across two from-scratch drafts and only a hand-run diff caught
them; `/draft-deck` Stage 4 now runs this first.

**Split, Room and Adventure cards are read on their FRONT face.** Scryfall stores both
halves joined by `" // "` (Funeral Room is `{2}{B} // {6}{B}{B}`) and you never pay both,
so the merged string over-counts pips — and a split card's *rules* mana value is the
combined total, which is correct but useless for a curve: Funeral Room arrived at **MV
11** and read as a `{B}{B}{B}` turn-5 play when the door you cast is one black pip on
turn 3. `lib.front_face_cost` / `lib.mana_value` fix both, matching the front-face
convention already used for double-faced card ownership. A **modal** double-faced card is
stored the same way (`Bruce Banner` is `{U} // {2}{R}{R}{G}{G}`), since either face is
castable from hand; a **transform** DFC keeps one cost, because its back face is reached
by transforming rather than by paying. Everything downstream reads the front half either
way. More generally, a `Front // Back` card's *cost*, *colour*, *type* and *name* columns
each describe a different face than you expect — see gotcha **G-63**.

`stats` also flags **cost nature** — `◊` for cards whose text reduces their cost
or grants flash (convoke/delve/"costs {1} less", so the printed mana value doesn't
mislead), `△` for abilities/modes that carry an added or conditional cost, `✕` for
**X-cost cards**, which the curve books with X counted as 0 off the stack (so `{X}{G}`
reads MV 1 and `{X}{R}{R}` MV 2; `stats` prints each card's booked MV) (right for castability, wrong as a curve reading — a card you cast for four
registers as a one-drop *and* as an early drop; `tier` prints a matching "avg MV
under-reads" advisory beside the vector) — and
breaks the nonland spells into **functional roles**: a heuristic read of card text
that counts removal / counters / card advantage / ramp / anthems (with an
interaction total), so "light on interaction" is *measured*, not eyeballed. Because
that regex read can silently **under**-count a phrasing it doesn't recognize,
`stats` (and `tier`) also run a **coverage self-audit**: a broad lexical net flags
any card whose text *reads like* interaction / card advantage the classifier didn't
tag ("⚠ Possible UNDER-COUNT — verify"), so a miss becomes an explicit prompt to
read the card rather than a silent gap in the count. It never changes a count — it
tells you where to look. It also prints **board power** — the total printed power of the
creatures the deck fields — because nothing here measured that axis until 2026-09-18, and
a deck can post strong interaction and card advantage while fielding nothing that ends a
game. It is report-only and never reaches the tier floor. Printed `*`/X power is counted
apart rather than treated as 0, and **tokens count for nothing**, so read the figure as a
floor on what the deck can present rather than a ceiling. (Working that list is worth the time: the second pass
through it found that the bounce pattern required the literal text "owner hand"
while Magic writes "to its *owner's* hand", so every unconditional bounce spell in
the collection had been scoring zero roles. Fixing that plus six other templatings
moved 34 of 58 decks, all upward. Parenthetical **reminder text** is stripped before
the net runs, because Ward's reminder — "…counter it unless that player pays {2}" —
was reporting every warded creature as a missed answer.) `stats` also prints an
**interaction profile**: the raw
count treats all removal alike, so it breaks interaction down by **speed** (instant
vs sorcery) and by whether it can answer a **noncreature permanent** (planeswalker /
enchantment / artifact), flagging "all sorcery-speed" or "no noncreature answer".
Since 2026-11-30 it also prints **Answers by type** (creature · artifact · enchantment ·
planeswalker · counters · sweepers, with a MIX flag when 80%+ of the answers hit creatures
only or at most one hits a noncreature), a **Permanence** split (graveyard · exiled until a
permanent leaves · temporary · counter, naming the cards that come back), and the
**enters-trigger removal** a deck repeats (doublers, copies, blink, recursion). A flash grant
is shown as `+N with <card> in play`, never counted. All report-only; the tier floor still
reads the bare interaction count.

**Since 2026-10-07 single-target bounce is not interaction.** It hands the card back after
a turn, so it now counts on a report-only **tempo** line beside protection — bounce, stun
counters and one-turn tap-downs on cards with no interaction role, e.g. `tempo 3 (1 bounce,
1 stun, 1 tap)` in `stats`, `tier` and `quality`. Like protection, tempo never feeds the
tier floor. Mass bounce still counts as a sweeper. The same pass made **steal Auras**
("You control enchanted creature" — Control Magic, Kitnap) count as removal and **copy
effects** (token copies, clones, "becomes a copy") count as payoffs.

**Since 2026-10-25 hand attack has its own report-only line too** — `hand attack N` in
`stats`, `tier` and `quality`, for cards that make an opponent discard or exile from their
hand. It never feeds the tier floor: counting it as interaction would move no deck's floor
today, and whether it should count is an open owner's call. In the same pass,
`consistency` gained an ⓘ line naming any permanent that makes **every land any colour**
(Leyline of the Guildpact). The source counts still exclude it, since they price the lands
without it in play.

Every role **count carries its own uncertainty**. A heuristic classifier reports a
false negative as a fact — a card it can't parse contributes 0, and `0` reads as
"none" rather than "not detected". So counts render as `7`, `3 +2?` (two more cards
read like that role but couldn't be tagged), or `8 +4? (3 unclassified)`. 52 of 57
decks show uncertainty inline; one of them was graded on interaction 3 when a hand
count said 7.

**Four output changes worth knowing about.** `deck.py screen` says so when its `KEY`
label is SATURATED — measured at 45–51% of the pile on a mono-black graveyard deck, where
the deck's signature theme sits on half the colour's card pool; the ordering still carries
information, the word does not. `deck.py similar` prints `▸ Most shared CARDS` whenever its
theme ranking disagrees with actual card overlap (deck 52a reads 96% similar to deck 6, with
which it shares 4 cards, and 81% to its own parent, with which it shares 14) — theme
similarity and card overlap are different questions, and some overlap between decks is
expected. `deck.py cuts` prints which axis the deck is short on, so a "this removal is
redundant" note is read in context rather than trimming cheap cards from a deck that is
already too slow, and flags `⌁ scales w/ <axis>` for a card whose value is a count in the
deck rather than in its own text. `deck.py cuts` also flags **`✚ NEWCOMER`** on any card
added to that deck by a swap in the last 14 days: right after a tune, the freshly added
structural cards (protection, removal, engines) dominate the weakest-fit list because
their *tag* profiles are thin by nature — one session ranked a card as the #1 cut minutes
after adding it. The annotation is display-only; the ranking never reads the ledger. And
`deck.py consistency` no longer prescribes a land
count when moving that way makes things worse — on a low curve both directions used to
trip, so it now says the keepable threshold is unreachable and points at cast-on-curve.
Its `→ want N sources` note is a **joint** plan: a two-colour card's probability is the
product of both colours, so the advice raises whichever colours it takes to reach the
target together, and every card below target gets a note.
It also prints a **tapland line** — how many nonbasics enter tapped, unconditional vs
conditional — because every probability it computes prices color *access*, and a land
pass once raised every castability figure while quietly taking the deck to 7 unconditional
taplands. The tempo cost is invisible to the model; the line says so instead of implying
the manabase got strictly better.

It also names the **nonland mana sources it is NOT counting** — the rocks, dorks and
mana-producing artifacts that `suggest --ramp` happily recommends. The exclusion itself is
right and stays: a rock costs a card and a turn, so it is not a land drop and must not
inflate a land count. But the *silence* meant two surfaces disagreed by construction, and
two decks had hand-written the workaround into their own notes before the tool said it.
Nothing about the numbers changes; the line tells you every cast-on-curve figure below it
is a floor for that deck.

Three more notes appear only when they apply. When the deck's **basic fetches outnumber its
basics**, it says so and names any card that replays lands from the graveyard, because every
count prices a fetch's *first* search, not a library that has run out of basics. True fetch
lands (Windswept Heath) get the same check: one is named when the lands it can find number
no more than the fetches that share them, and `suggest --lands` marks a fetch that would be
in that position once added (`⚠4 fetches`). And a
**basic rebalance** line proposes the one basic swap between colours you already run (say a
Mountain for a Forest) that most lowers the deck's summed cast-on-curve shortfall, printing
the cards it helps beside the cards it costs. It is calibrated to speak on roughly one deck
in seven, and it moves a *source*, not a land type, so checklands and Verges are not
re-priced. Fetch lands that can only find certain basics (the SNC hideouts, the Landscapes,
Maestros Theater) count only for the basic types they name.

**`deck.py targets <id>`** answers a question every other model here is structurally
blind to: a card whose text names a RESOURCE — "return target creature card with mana
value 4 or less", "sacrifice an artifact or creature", "eight or more permanent cards in
your graveyard" — is worth exactly as much as the number of cards in *this* deck that
supply it, and every scoring function grades a card in isolation. It prints, per gated
card, what the text needs and how many cards in the list satisfy it: `✗ NOTHING` is a dead
card, `⚠ short of N` is an unmet threshold, `⚠ thin` fires at ≤3. Counts exclude the card
itself. The recursion row reports the count that actually decides something — not "how
many creatures" (nearly all of them) but how many are MV 5+, i.e. big enough that cheating
them into play gains real mana. Deck 52's concept pile turned out to hold **24 ways to
return a creature against 8 worth returning**, which redirected the whole build; before
this command that number had to be derived by hand.

**And the second half of that report answers the mirror question: is a gate FREE?**
Every gate model here asks whether a condition is *unmet* and none asked whether it is
*trivially met* — yet a card whose gate the deck always satisfies is not a conditional
card at all, and reading it as one is how a genuinely good card gets cut. `targets` now
prints a **STATE GATES** section for cards gated on a game state rather than on cards in
the list, flagging `CANNOT turn on` / `thin` / `free`. Both ends showed up on one deck in
one session: Ketramose, the New Dawn needs seven cards in exile against three sources
(a near-blank 4/4), while Lake-town Toymaker needs "drawn two or more cards this turn" in
the deck whose whole second engine draws a second card every turn — an unconditional
repeatable pump that `cuts` had scored fit 17, power 2, uniqueness 0 and **no functional
role at all**, because its value lives entirely in an interaction between three other
cards. Proxy counts come from `role_tally`, the same canonical counter `stats` prints.

Only **two of six** gate families survived measurement, and that is the more useful part
of the story. A roster sweep found lifegain (10 rows, counts 10–18) and artifact (9 rows,
counts 8–9 against a stated need of 3) gates structurally always satisfied — you only
play those cards in the deck that feeds them — so the flag never varied and carried no
information. Delirium was worse than saturated: its proxy counted card types in the
*deck* when the card asks about the *graveyard*, a bound any 60-card list clears. Lowering
a band until a saturated family varies manufactures a signal rather than finding one, so
those families were dropped instead.

**Three more gate shapes are counted since 2026-11-02:**
- "if at least N mana was spent to cast it": the deck's spells of that kind at mana value
  N or more, with X spells listed beside the count;
- "if you control a <creature type>": creatures of that type plus changelings;
- "if it wasn't cast": cards that reanimate, cheat in, blink or cast for free, including a
  card's own plot.

The type-presence count is shown here only. On the recommenders (`swap`, `suggest`,
`screen`) it mostly flagged cost reductions and riders, so it is left out there.

**A third section reports the LEGEND RULE.** A copy of a legendary permanent you control is
a second permanent of that name, and the legend rule makes you put one into the graveyard.
So `targets` lists each copy effect that keeps legendary status, with how many of the
other cards of the types it can copy are legendary, and flags `⚠ legend rule` at two in
three or more. Copy effects that cannot collide (the copy is not legendary or takes
another name, copies only nonlegendary creatures, copies tokens or a card off the
battlefield, or copies only what an opponent controls) are listed on a "Not counted" line
with the reason, and a card that turns the legend rule off for the whole deck (Sakashima)
silences the flag. Across the roster it flags 8 of the 37 decks that run such an effect.

**A deck line's printing is now checked.** `(SET)` and `COLLECTOR #` used to be read by
nothing — a line naming a set code that does not exist passed `legal`, passed `check`
(which reported it OWNED, since ownership joins on the name), passed `preflight` READY and
passed `check_all`. A nonexistent set code is now a hard INV-04 failure; an unheld
collector number inside a real set is a soft warning. `card-printings.csv` lists every
printing on Arena, so a real alternate art is accepted and only a wrong number warns. Basic
lands are exempt — Arena prints several arts per set. Get printings from **`deck.py resolve`**,
choose a different art with **`deck.py set-printing`**, never by hand,
and verify a freshly written file with `deck.py resolve --check <id>`.

**A deck id must be unambiguous, and that is now checked too.** Two files can claim
one id — two `NN-*` directories sharing a number, or two `NNa-*.txt` variants in a
parent — and `find_deck` picks one silently, so every by-id command validates or
edits one file while the other sits unchecked. A duplicate id is a hard INV-04
failure, as is a top-level `decks/` directory with a variant-shaped name (`73a-…`):
a variant lives inside its parent deck's directory, and the near-miss shape — a new
`decks/73a-posse/` created while `73a` already existed inside the parent — has
different ids, so the duplicate check cannot see it. **A zero-padded id resolves to
the same deck** — ten deck directories are padded on disk (`decks/06-dead-or-alive/`)
while the id is `6`, and `find_deck` used to reject the padded form, so the id you read
off an `ls` was the one every by-id command refused. `deck.py stats 06` and `… 6` are
now the same deck, and the duplicate-id check is keyed on that same normalization, so
`06` and `6` in two different files read as the collision they are.

**`#: uncastable-ok: Card A; Card B`** exempts named cards from the castability failure and
from the tier floor's uncastable cap. It exists for reanimator decks, where a bomb you
cannot cast is the *point*: without it, one five-colour card in a mono-black reanimator
moved `preflight` from READY to BLOCKED and the metrics floor from A to C. Opt-in and
per-card on purpose — most uncastable cards really are mistakes, so the default stays a
hard fail. Exempt cards are still printed by `deck.py mana` and counted in `preflight` as
`(+N intended, exempt)`; they leave the failure list, not the page.

**`deck.py shape <id>`** answers the structural question themes cannot: **wide or
tall, fast or slow?** `counters` is the same tag whether they all go on one creature
or spread across twelve. It scores token-creation and count-scaling against
*amplifiers* (doubling, equipment pump, "where X is its power") and folds in creature
density, then prints the effect lists — not just the verdict.

`stats` also runs a **power-threshold check**. A payoff that keys on "power 4 or
greater" reads unconditional to a synergy model, but only fires off bodies that meet
the bar on their **printed** stats — and a counters deck full of X-creatures printed
0/0 meets it far less often than it looks. The pool now stores Power/Toughness, so
this is measurable: in deck 40a, Garruk's Uprising sees only 2 of 23 creature copies.
(A creature that grows *after* it enters still won't satisfy an *enters* trigger.)

`stats` (and `tier`) also report a **protection** count — real ward / hexproof /
indestructible / protection-from effects, deliberately narrower than the broad
"Protection / trick" role, which lumps a combat pump in with an actual answer to
removal. It answers a question nothing else measured: *can this deck protect the
permanent it wins with?* A **zero** is flagged, naming the `#: protect:`
build-arounds at risk — an all-in single-threat deck with no ward/hexproof anywhere
in 60 cards used to look perfectly healthy on every view.

`engines <id>` grades the deck's two-sided **engines**: a synergy tag says "sacrifice"
is in the deck but not which cards FEED the engine (outlets/fodder) vs PAY IT OFF
(death triggers). It classifies each card as an **enabler** and/or **payoff** for the
engine themes (sacrifice, counters, tokens, graveyard, lifegain, food) and flags a
lopsided engine — the ⚠ fires only off the trustworthy payoff side ("payoffs but no
enablers" = dead payoffs; "payoff-heavy" = under-enabled). A shortlist that prints the
card lists to grade; `stats` surfaces the flag inline.
`mana` and `check` add a **castability lint** that flags any card whose real color
needs fall outside the deck's declared `#: colors:` — a strict off-color pip means
uncastable; an off-color *identity* is a softer heads-up, labelled with which kind it
is: `(hybrid — paid on-color)`, `(off-color ability)`, or `(cost unknown — run deck.py
mana …)`. `check` stays offline and reads no mana costs, so it reports the third rather
than guessing; `mana` gives the definitive read. `tribes` reads oracle text to surface
**type-matters payoffs** — e.g. a Saga that rewards Krakens/Leviathans/Merfolk/
Octopuses/Serpents will list those types and how many of your creatures qualify —
so cross-type tribal synergies aren't missed. **Read the printed list, not the
qualifying count:** the scan walks oracle clauses and a card's self-reference is a clause,
so a card whose own NAME contains a creature type can read as a payoff for it — "Exile
Spirit Water Revival" makes a draw spell a Spirit payoff. 16 roster cards are this shape
(K-16). Report-only, so it misleads a reader rather than moving a score.

`legal` is a **deck-construction lint**: it checks deck size against the format
minimum (60, or 100 for Commander-likes — and in Brawl/Commander the size is EXACT), the
copy limit (4 of any nonbasic — or 1 in singleton formats like Brawl — unless the card's
own text says otherwise: "any number of cards named …" or "up to seven …"), basic lands
against a Brawl commander's colour identity, and every nonbasic card's legality in the deck's
`#: format:` (using the pool's `Legalities` column; `--format` overrides). The pool's
keys are Scryfall's, whose `brawl` is the 100-card format, so a 60-card `Standard Brawl`
deck is checked against `standard` and a `Brawl` deck against `brawl`
(`deck.pool_format_key` — every recommender applies the same mapping). Basics
are exempt; a card absent from the pool is reported as *legality-unverified* rather
than failed, and the command exits non-zero on a real construction violation — so a
deck can be checked legal before you paste it into Arena. `cuts` is the counterpart
to `suggest` (which proposes adds): it ranks the deck's nonland cards **weakest-fit
first** as cut candidates, scoring each from data the tooling already computes — how
central its synergy themes are to the deck, whether it fills a functional role
(**saturation-aware**, so a redundant piece sorts up the cut list while the deck's
*only* counterspell keeps full credit and stays protected), and its tribal
contribution — and shows those components so you judge. It doesn't know your
spice/signature cards from the numbers alone, so read it as a shortlist, not a
verdict; pair it with `suggest` and preview the result with `swap`.

To hard-protect a deck's signature/spice cards, add a **`#: protect:`** header —
`#: protect: Thousand-Year Storm; Niv-Mizzet, Visionary` (semicolon-separated,
repeatable across lines; card names contain commas, so `;` is the separator).
`cuts` then keeps those cards **off** the cut list (and lists them as protected),
and `swap --cut`-ing one prints a warning. Use it for the cards a deck is built
around so the tooling never proposes cutting them.

`suggest-homes <land>` measures the land instead: it swaps it into every deck that can play
it and prints the gain in points of on-curve chance with the land to cut (15–35 seconds). A
land that does more than make mana also gets the theme rows below.

`suggest-homes <card>` answers "which of my decks does this new card improve" —
it scans every deck for the ones where the card is *castable* and shares a
*central* theme, and tags each fit with a **strength** label: **KEY** (shares the
deck's *signature* theme, OR shares a **specific** non-generic theme AND fills an
interaction / card-advantage gap the deck is short on), **role-player** (a secondary
specific theme), or **tangential** (only generic overlap — etb/tokens/lifegain/…,
or a broad background tribe like Human/Hero/Villain, which carry no home signal).
The role-gap KEY is gated on a specific-theme match, so a generically-good removal
or card-advantage card no longer reads KEY in every low-interaction deck it merely
shares an etb/tokens tag with — its broad utility shows up in the wishlist `--rank`
`use` (breadth) column instead. **Since 2026-11-20** a generic theme (signature or the
deck's top theme) earns KEY only when the card engages it structurally (a doubler or
multiplier with feeders, a cost-scaler or chosen-type payoff with its resource, or one of
the lanes below), and three **structural lanes** admit decks that share NO theme: an
artifact payoff meets the deck's artifact count by type line, an artifact meets the deck's
artifact payoffs, and a counters/tokens feeder meets the deck's multipliers (doublers and
plus-one replacements). Removal, ramp and fixing take a **needs lane**: the ≤5 castable,
legal decks that most want that job, labelled with the deck's own count (e.g.
`[needs: interaction 11 vs A-line 12]`). Fits are scoped to decks where the card is **legal
in that deck's `#: format:`** (`--any-format` to disable), the card name resolves
like `card.py` (exact → DFC front → unique substring), and a bounded curve nudge
flags a top-heavy / win-more card as `⚠ top-heavy for this curve` in a low-curve deck. A **rainbow mana fixer** gets a
color-count overlay, since its fixing value scales with the deck's colors — something
theme overlap alone can't see. Fixers are recognised from oracle **text** in explicit
mana or basic-land-type context, deliberately not from a synergy tag: the tag comes from
a hand-kept keyword map, so gating on it meant any fixer built on an *unindexed* mechanic
read as a non-fixer. Bloom Tender and Prismatic Undercurrents both key off Vivid, which
maps to no theme, and both scored as non-fixers while a mediocre 3-mana dork scored as
one. The overlay covers any-color production, a mass grant ("creatures you control have
`{T}: Add one mana of any color`"), color-agnostic spending permission, per-color
production, and a basic-land fetch that scales with your colors. A Treasure token's
parenthetical *reminder* text is excluded — counting it would make ~150 pool cards read
as manabase fixers.

How much the fixer **buys** is then priced in. Broad fixing (several colors at once, or a
grant) is full value at any mana cost; a single any-color source is discounted by what it
costs. So a fixer reads **KEY in a 4+-color deck** only if it clears that efficiency bar
— a 3-mana one-mana-any-color dork gets **role-player** instead — and role-player in a
3-color deck. And the **suggested cut is chosen with the add in view**: the cut ranking
scores theme fit and role credit, neither of which has a fixing term, so a fixer (few
tags, no classified role) used to sort straight to the top of the cut list in exactly the
multi-color decks that need it. Adding a fixer therefore proposed cutting a *better* one.
Incumbent fixers are now excluded when the add is itself a fixer.
A **doubler** (tokens / counters / triggers / lifegain / damage) is weighed against how much
this deck actually has to double — Exalted Sunborn shares `tokens` with a 14-token deck
and a 6-token deck, and theme overlap scored them identically — so its feeder count
drives a bounded fit bump and promotes it to KEY past a threshold. The doubler's own
scope is read off its text, so Delney's "power 2 or less" filters the count rather than
over-crediting it — but only a *power* scope is parsed, so a doubler scoped by creature
**type** is still counted against the whole deck (Splinter, Radical Rat's Ninja-only
trigger doubling reads 27 feeders in deck 20 against a real 12). Treat a `✱ multiplier`
figure on a tribal doubler as an upper bound. The **lifegain** axis was added last, because The Wind Crystal read
as no doubler at all while the list stopped at three; it requires the literal "twice
that much", since a replacement that is *not* a doubling is templated identically
(Angel of Vitality's "plus 1 instead" is +1, not ×2). A card that doubles **two** things —
Doubling Season, tokens *and* counters — is priced on whichever this deck feeds more
(`doubler_best`, shared by `cuts`, `screen` and `suggest-homes`); until 2026-10-01 only the
first axis was read, so it scored as a token doubler in counters decks.
Castability here is an **identity subset** test, which says nothing about whether you
can pay the pips: Anti-Venom (`{W}{W}{W}{W}{W}`) read KEY for decks with 10 white
sources, roughly 1% castable on turn five. A cost demanding 3+ strict pips of one
colour is now priced against the deck's real sources and flagged `⚠⚠ 5x{W} vs 10
sources`, with the count that would clear the bar. It's a flag, never a score change.
Rows sort strongest-fit first, print the card's oracle text, and name the single
weakest nonland cut candidate per deck. Because copies are fungible, slot a card into
*every* deck it earns, not one.

`preflight <id>` is the one-call gate the editing skills run before committing: it
folds `legal` (construction) + owned/buildable + castability + a full `check_all`
integrity pass (run `--cached`: it replays the last green run when nothing it reads has
changed, so preflight after `make postedit` is near-instant) into one structured PASS/FAIL block with a **READY / BLOCKED**
verdict, exiting non-zero only on a hard failure (an illegal deck or broken
integrity — unowned craft targets on a WIP deck are a WARN, not a block).
`quality <id>` computes a **deck-quality vector** (buildable · uncastable strays ·
interaction / card-advantage role counts · curve · central themes); `--json`
snapshots it before a change and `--vs FILE` diffs after, flagging **regressions**
(interaction dropped, castability broke, a central theme lost its last copy, the
curve got heavier) so a cut/swap that *worsens* the deck self-catches. A card you have not
crafted is printed as information, not as a regression. It's a soft
guard — intentional trades are fine — so it warns rather than blocking unless
`--strict`; `--add NAME` warns if a proposed add is only a tangential fit.

`tier <id>` keeps the competitive **`#: tier:` letter honest**. It's a human
judgment (never auto-assigned), but it should be *defensible* against the deck's
metrics — so `tier` shows the claimed letter next to the **tier floor** the
measurable quality vector supports (interaction + card-advantage, castability), and
flags a **mismatch** when the letter sits ≥2 bands above that floor (inflated or
stale) or, conversely, when a deck looks **under-graded**. The floor is blind to
raw card power / bombs / meta, so it deliberately under-rates — a letter one band
above it is fine (that band credits the intangibles); two bands is the red flag. The
band thresholds live in one table (`deck.TIER_FLOOR_REQ`), re-derived from the roster
distribution on 2026-09-02 after the old ones had every deck at A or B; `check_all`
warns when one floor band holds more than 85% of the roster again. A
roster-wide pass is a **soft, non-gating** `check_all` warning, so an inflated or
stale tier can't hide. The floor is **archetype-aware**: an aggro deck closes on a
fast clock (low curve + cheap threats + reach), not an interaction suite, so for an
**aggro** plan a bounded clock score substitutes for the interaction the floor
otherwise demands — a fast burn deck isn't floored at C for light removal — while
every other plan grades exactly as before. Set the plan with a **`#: plan:
aggro|control|combo|midrange`** header (else it's read from `#: archetype:` or
inferred). See the tier **rubric** in [`CLAUDE.md`](CLAUDE.md).

Add **`--audit-rationale`** to check the *argument*, not just the letter. A
`#: tier:` rationale is prose, so nothing kept it honest as the list changed
underneath it — it can end up arguing from cards that were cut, or quoting figures
the deck no longer has. `deck.py tier <id> --audit-rationale` flags both, and
reports nothing when the rationale is current. It reads **`#: archetype:` as well as
`#: tier:`** — the archetype block is equally a claim about the current list, and being
the header a reader trusts first, it is the one that rots unnoticed. `#: notes:` is
deliberately excluded: it is a build log, where naming a card you cut is correct. It never edits the prose; a stale
argument is how a defensible letter quietly becomes an indefensible one. **You no
longer have to remember to run it** — `check_all` sweeps the whole roster as a soft
warning, and `/apply-changes` and `/tune-deck` run the per-deck form at the moment of
the edit, where a human is present to fix the wording. Correcting a quoted figure to
the live value is a factual correction; only the tier *letter* is a judgment call.

Add **`--to <TIER>`** (e.g. `deck.py tier 30 --to A`) for a **tier-gap diagnostic**:
it reports the exact measurable work to reach that band's floor ("+3 interaction")
and lists the owned, on-color, **0-wildcard** cards that fill the short axis, plus a
pointer to `cuts` for room. It does the *arithmetic*; the card **selection** — which
fillers preserve the engine/identity, what to cut — stays a `/tune-deck` judgment
call (protect signature/spice). `/tune-deck` runs it so a tune aims at a concrete
tier target instead of generic improvement. The gap list shows both **owned**
fillers (0 wildcards) and **craft targets** (unowned, cheaper wildcard first), so
it doubles as a wildcard-spend planner for lifting a deck a tier. **Both lists are
filtered to the deck's `#: format:`** — owning a card is not a licence to play it,
since the pick costs no wildcard but still costs a deck slot. (Only the craft half
checked that at first, which is how Deadly Dispute and Dovin's Veto, neither
Standard-legal, were offered to Standard decks.)

**A 100-card Brawl deck is graded per 60.** Interaction and card advantage are counts, so a
100-card list would clear the 60-card floor on size alone; for `#: format: Brawl`
the floor (and `suggest --needs`' interaction minimum) scales by size / 60. Every Brawl
recommender also holds to the commander's colour identity, `consistency` counts Arena's
free first mulligan, and 100-card Brawl does not rotate, so it shows no rotation flags.
The same per-60 scale reaches `cuts`, `audit` and `mana`'s thresholds, and a
"commander's color identity" land such as Command Tower counts as the commander's colours
in `mana`, `consistency` and the dashboard (the `suggest` recommenders still read it as
any colour).

A deck's **change history is git** — no in-file changelog to go unwieldy or drift.
`deck.py history <id>` prints the deck file's commit log (each message states the
thematic + technical *why*), and `deck.py quality <id> --at <hash>` re-scores that
past version's list against current card knowledge and diffs it vs now — so "was my
previous version better, technically?" is answerable directly (interaction / curve /
central-theme deltas), and `git show <hash>:<path>` recovers the full old list.

Decks live under `decks/` as one folder per core deck, with variations as sibling
files (`deck.txt` → id `1`, `1a-*.txt` → id `1a`). Basics are treated as
unlimited. Full format + structure docs are in [`decks/README.md`](decks/README.md).

**Mana analysis (`stats` curve and `mana`) reads `card-mana.csv`** — real mana
costs captured from Scryfall by `build_mana.py`. This matters because the CSV's
Color(s) column stores color *identity*, which can't tell a hybrid `{W/U}`
(payable with either color) from a strict `{W}{U}` (needs both). `deck.py mana`
counts hybrids as flexible, so "how much white do I really need?" gets an honest
answer. Rebuild the data after importing new cards:

```
python3 scripts/build_mana.py          # refresh card-mana.csv from card-library.csv
python3 scripts/build_mana.py --pool   # also cover card-pool.csv names
python3 scripts/build_mana.py --allow-shrink   # permit a deliberate narrowing of scope
```

Like `build_pool.py`, it **refuses to shrink the file by more than half** — this tool
defaults to library-only, so a plain rerun over a pool-scoped file would silently discard
~14k rows (and disable the one-card keyword heuristic, which needs a pool-sized corpus).
Names the batch endpoint can't match by their FULL name — split, room and double-faced
cards like `Life // Death` — get a second, **batched** pass through the same
`/cards/collection` endpoint using each card's front-face name, accepted only when the
resolved card is the one asked for (a bare front name can name a different card: `Life` is
also a card). Anything still unmatched is written blank **and reported**, never silently.
That retry used to be one request per name, which on the ~700 two-faced names tripped
Scryfall's rate limiter and made a full `--refetch` slower than the entire rest of the
build; batched, the same set is nine requests.

### Gallery — a visual, filterable view of the collection

```
python3 scripts/build_gallery.py     # resolve card images + build gallery.html
open gallery.html                    # (macOS) view it in your browser
```

Generates a self-contained `gallery.html`: a **collection dashboard** (totals,
color/type/set breakdowns, and clickable top-synergy chips) above a filterable
grid of your cards with real card art, quantity badges, and set/collector labels.
Search by name/type/text/synergy (a synergy chip searches `tag:<name>`, an exact-tag
match; tags come from the pool first), filter by color (WUBRG/Colorless) or set, and
sort by name/set/quantity — all in the browser, no server. Card data is embedded
in the file; images are hotlinked from Scryfall's CDN (so you need internet to see
the art, but the file stays tiny and portable).

Image URLs are resolved via Scryfall's batch endpoint (≈4 requests for a few
hundred cards) and cached in `.image-cache.json` (gitignored) so rebuilds are
instant and the canonical CSV is never modified. They're also written to
`image-manifest.json`, which **is** committed — so a fresh clone (or anyone you
share the repo with) can render the art and rebuild with `--no-fetch` offline,
without the gitignored working cache. Use `--no-fetch` to rebuild from the
manifest/cache without touching the network. Rerun after importing new cards.

### Dashboard — an always-on roster view (craft plan + deck analysis)

```
python3 scripts/build_dashboard.py            # writes a self-contained dashboard.html
python3 scripts/build_dashboard.py --out x.html
python3 scripts/build_dashboard.py --collection-out collection.json   # + Collection search data
```

Surfaces the two things that otherwise live only behind a terminal prompt — the
roster-wide **craft plan** (`deck.py wildcards`) and each deck's **analysis** — as
one self-contained page. It opens with a **Roster triage** table (the `deck.py
audit` scorecard): one sortable row per deck — Own / Legal / Cast / Int / Thm — with
a color-coded **★ tune / craft / review / ok** verdict, so you see at a glance which
decks need attention; click a deck to filter the list below to it. Every deck (and
variant) shows its buildable status and a one-click **⧉ Copy Arena import** button
(the clean `deck.py arena` block, for pasting into Arena on mobile); expanding a deck
gives sortable **Craft picks** and a **Wishlist priority** table (the `wishlist.py
--rank` tiers), plus Stats / Mana / Cuts / Legal / Arena panels and two that carry the
deck file's own prose: **Flex** (the `#~` suggested-swap block, via `deck.parse_flex`) and
**Build log** (the `#: notes:` history, paragraphed on its leading capitalised phrases).
Those two exist because the reasoning behind a deck lived only in the file — the page could
tell you a deck's curve but not why a card was cut. The triage and craft
numbers come from the same `audit_deck()` / `suggest_scored()` the CLI renders, so
the dashboard can't drift from the commands.

The page is a **premium dark / light theme** (violet accent; toggle with the ◐ button
or `t`, remembered across visits). Up top, an **analytics band** shows the buildable-ready
%, wildcards-needed by rarity, and color / format / mana-curve distributions across the
whole roster. The deck grid filters by **color pips** or quick filters (Buildable / Needs
mythic / Needs work) and switches to a **Compact** table. A **Crafting-leverage** section
ranks the cards shared by the most decks' craft lists — click one to highlight every deck
it advances — and a **payoff simulator** projects how many more decks become buildable if
you craft each wishlist tier. A **⌘K command palette** (plus `g d`/`g w`/`g p` jumps and
`/` to focus the filter) navigates; hovering a craft- or wishlist-card name shows its
**Scryfall image**; **⤢** opens a per-deck detail modal and **🖨** prints its craft plan.
The 🔗 button copies a deep-link that restores the current filters / view.

It also has a **"Check for stale decks"** panel: paste one deck's Arena export to see
whether it drifted from the stored list, or paste several `Deck` blocks at once for a
roster staleness report (*N in sync · M drifted*, naming the decks to update). Each
paste is **auto-matched to its closest stored deck — variants included** (Arena
exports carry no deck name), then diffed by card name + quantity with printings and
basic-land art treated as fungible — the **same rules as `deck.py verify`**, run
entirely client-side (nothing is uploaded). Use it to spot which decks you've edited
in Arena but not yet updated in the repo (or vice-versa).

Its mirror is the **"Recently edited decks"** panel — the *repo→Arena* direction: the
decks you've changed most recently (from git history), newest first, each showing the
edit date, the card-level change of the most recent edit (with a *last edit / net·7d /
net·30d* "since" toggle), the commit changelog, and a **⧉ Copy Arena import** button to
re-import into Arena. A **"Standard rotation"** panel shows what rotates next (by year,
⚠ SOON) and which decks it hits — the dashboard view of `deck.py rotation`. (Both need
the pool's `Released` column: `build_pool.py --all`; the recently-edited dates need
git history, so `pages.yml` checks out with `fetch-depth: 0`.) When your roster spans
more than one format, the **Decks & variants** grid splits into per-format shelves
(Standard / Brawl / Alchemy / …) so each game-type reads separately.

A **"Find a card"** search box (top of the page) is the dashboard mirror of
`card.py`'s *in decks* line: type any card name and it lists every deck **including
variants** that runs it (with the copy count), each a click-through chip that
filters the deck list to that deck. It searches the same per-deck card multisets the
stale-deck compare uses, entirely in-browser.

A **"Collection search"** section searches the cards you OWN by their **printed mana
cost**, which Arena's own filter cannot do: Arena matches *any* selected colour over colour
identity, so blue + white also returns every mono-blue and mono-white card. Pick colours,
then a **match mode** — *All of* (blue + white = cards whose cost has both), *Exactly*
(those colours and no others), *Castable within* (everything a deck of those colours can
cast, colourless included; a hybrid needs only one half, `{2/W}` needs neither) or *Any
of* (Arena's behaviour) — and optionally read colour **identity** instead of cost. Also
filters by mana value range, minimum pips (`UU` = at least two blue pips on the face you
cast), type, rarity, set and Standard legality, plus `tag:<name>` for a synergy tag. The
search is kept in the URL, so 🔗 shares it. Its data is a separate `collection.json`
(`build_dashboard.py --collection-out FILE`, run by `pages.yml`) that the page fetches the
first time the section opens, so the rest of the dashboard loads no slower; a dashboard
opened from disk fetches the published copy instead.

**Progressive disclosure** keeps the page from reading as a wall: every section
**collapses** (the utility ones — card finder, stale-check, recently-edited, rotation —
start closed), a **section-nav strip** in the header jumps to any section (auto-expanding
it) with a scroll-spy highlight, and the long lists (wishlist tiers, crafting leverage)
**cap at a dozen rows** with a *show all* toggle. The roster-triage table defaults to the
**actionable** decks (the dashboard analog of `deck.py audit --flagged`). The **wishlist**
filters by free text (card / target / signal) **and by wildcard rarity** — click the
`M`/`R`/`U`/`C` chips (multi-select; empty = all) to scope the craft list to the wildcards
you're spending, the dashboard mirror of `wishlist.py --rarity`. All of this persists in
the same `localStorage` prefs as the theme/filters. The layout is **responsive down to
phone widths** — grids collapse to one column, wide tables scroll inside their own box,
and the section-nav scrolls horizontally.

The **build** is **offline** — it disables `deck.py`'s live-Scryfall fallbacks and reads
only committed data (`card-*.csv` + `decks/`), so it never touches the network and runs
in CI. The **page** stays self-contained (data embedded, system-font stack, no CDN) and
works fully offline; its only online touches are **optional and non-blocking** — Scryfall
hover images, and a **⟳ live re-sync** that pulls the latest published snapshot from Pages
— each falling back to the embedded data if the network is unavailable.

**Hosting it (GitHub Pages).** `.github/workflows/pages.yml` rebuilds the dashboard
and publishes it on every push to `main`, so it stays current at a permanent,
bookmarkable URL with no local setup. One-time operator steps:

1. Make the repo **public** (GitHub Pages on a *private* repo requires GitHub Pro).
2. **Settings → Pages → Build and deployment → Source: "GitHub Actions."**

Once enabled, the site publishes at `https://<owner>.github.io/<repo>/` on the next
push to `main`. A build that degrades a few panels still publishes, but every warning it
printed shows as an annotation on the workflow run, so a green deploy cannot hide one.
Prefer not to host it? The self-contained `dashboard.html` opens
straight from disk — no server, no setup.

**Theme.** The dashboard has its own toggle (`t`), and a first visit follows your OS: the
theme is stamped in a head script *before* the body parses, and the light palette is also
emitted as a `prefers-color-scheme` block, so a light-OS machine paints light immediately
and stays light even with JavaScript disabled. Section headers collapse from a button
inside the heading, so they answer Enter/Space and announce their open/closed state while
staying reachable by heading-jump navigation.

### Builder — piles of candidate cards beside the decks they are for

`scripts/builder.py` keeps a deck-building pile as data: `builds/<slug>/build.json` holds
only what was decided by hand (the decks, the piles, where each card sits, the reason
written for it, and a verdict star per deck). Each deck gets its own pile, plus the deck-less
ones named for the deck count: "Doesn't fit" for one deck; "Either deck" and "Fits neither"
for two; "More than one deck" and "Fits none" for three or more. Everything else — oracle text, cost, roles, owned count, each deck's live
floor, interaction, card advantage, sources and `cuts` ranks — is derived from the repo
when the page is built, so a page can never show stale deck figures.

```bash
python3 scripts/builder.py new sultai --decks 75-brawl 96 --keys T G
python3 scripts/builder.py new borg --seed --format "Brawl" --commander "Locutus of Borg"
                                # a pile-first board: a seed deck until the real one is drafted
python3 scripts/builder.py attach borg S 110    # …then swap the drafted deck in (marks carry over)
python3 scripts/builder.py add sultai --file pile.txt --pile B     # Arena export lines work
python3 scripts/builder.py reason sultai "Opt" --text "Scry, then draw" --group Draw
python3 scripts/builder.py verdict sultai "Opt" G strong   # a per-deck star (★★★ ★★ ★ ◇ △ ✗); --file for many
python3 scripts/builder.py check sultai        # reasons and verdicts written before a deck changed
python3 scripts/builder.py site --out _site     # every project for GitHub Pages (offline)
python3 scripts/builder.py render sultai --target artifact --out .cycle/board   # a claude.ai board
python3 scripts/builder.py picks sultai copied.txt   # the page's Copy-as-text → swap --package lines
python3 scripts/builder.py apply sultai --db board-db  # the board's picks → a checked plan; --apply writes it
python3 scripts/builder.py publish-plan .cycle/board  # files changed since the last publish; --mark after
```

On GitHub Pages the dashboard links to `builder.html`, a list of projects, and each
project is its own page (`builds/<slug>.html`). On a project page you can mark adds, cuts,
and, per deck, Bench (a maybe for later) and Keep out — a deck's own pile offers them for that
deck, a shared pile for every deck, and for one deck Add, Bench and Keep out clear each other —
pair an add with the card it replaces — the card pane's cut list shows the deck's cards
in cut order with a full preview on hover or focus, and an add with no cut yet is labelled
"needs a cut" (the **Compare** tab puts a pile beside a deck's list, with its mana curve now
and after, the deck's swap package, and a deck card opened beside the selected pile card),
on a one-deck build the page opens on **Compare**: the piles become a Pile menu, the
candidates are grouped by your verdict (★★★ first, ✗ collapsed), the deck panel shows the curve
now and after your picks, and the buttons read + Add / Bench / Keep out with no deck letter;
filter to cards still undecided for a deck, mark every shown undecided card at once (one undo
reverses it), ask Claude to move a card to another pile, write notes, flag a role the
tools miss ("counts as interaction") and queue an ownership correction. Picks stay in that
browser; **Your picks → Copy as text** gives Claude `swap --package` lines, protect
requests, a `deck.py flex --add` line per benched card (so the bench lands in the deck
file's `#~` block), and an `/ingest` block for the ownership corrections. The projection's tier floor
uses only the counted figures — hidden roles are shown beside it, never inside it.
On the claude.ai board Claude reads your picks directly: `apply` applies only what you
confirm, moves the settled marks into each card's history (shown under **Your picks**), and
logs what landed. Claude's replies to your notes appear under the note, and cuts it proposes
appear as dashed suggestions you Accept or Dismiss. The deck panel counts the cards still to
cut ("109 / 100 · 9 cuts to go"). Each deck panel also has **Copy Arena import**: the deck
file's `deck.py arena` block (commander first) as of the page's build, ready for Arena's
Import — not your pending picks; if the clipboard is blocked, the block opens selected.
A card with more than one artwork on Arena shows **Arena printings** in its pane — every
distinct illustration with its set, collector number, rarity and treatment (showcase,
borderless …), oldest first. For a deck that runs the card (or that you marked it for),
**Use this art** asks for that printing in the deck list; `apply` writes it and the pane then
reads "In use". The Arena import block names it. A borderless frame of
the same art is not listed, since Scryfall's `unique:art` keeps one printing per illustration.
The list is cached in `builds/<slug>/printings.json`, so the offline Pages build has it.

### Editing app — edit the collection in your browser (optional)

```
make app                               # one command: venv + install + launch + open browser
# ...or manually:
pip install -r requirements-app.txt
python3 scripts/app.py                  # opens http://127.0.0.1:5000 in your browser
python3 scripts/app.py --port 8000 --no-browser
```

`make app` sets up an isolated `.venv`, installs Flask into it, launches the app,
and opens your browser — so from a fresh clone it's a single command. (Run
manually if you prefer; `--no-browser` skips the auto-open.)

Two behaviours worth knowing before you edit:

- **A deck save is refused if the file changed underneath it.** Open a deck page,
  run `deck.py swap --apply` (or `sync`) against the same deck in a terminal, then
  Save: you get a "the deck file CHANGED since this page loaded it" toast instead of
  a silent overwrite of the swap. Reload, re-apply your edit, save again. The
  collection CSV has always worked this way; the deck editor joined it later.
- **Revert is refused from a page that is out of date.** Revert restores the newest
  backup, whichever tool wrote it — so if `import_collection --apply` (or any CLI write)
  ran after the page loaded, Revert says the file changed instead of undoing the import.
  Reload, then revert from there if you still mean to. Reverting a Remove also brings back
  the card's `card-mana.csv` row.
- **Add checks the set code.** It is stored the way Scryfall spells it (Arena's `DAR`
  becomes `DOM`), and a code no card-pool printing carries is refused — leave the field
  blank, or `make refresh` first when the set is brand new.
- **The editor follows your OS colour scheme.** All three pages ship a light palette
  and switch on `prefers-color-scheme`; there is no in-page toggle. The dashboard's
  toggle can't drive them — it lives on a different origin (a `file://` or Pages URL
  versus `127.0.0.1`), so its stored choice never reaches the editor.

**Run it in the cloud, without a local clone (GitHub Codespaces).** The editor is
a small server that reads and *writes* your CSV/deck files, so it can't run on a
static host like GitHub Pages — but a Codespace is a live git checkout, which is
exactly what it needs:

1. On the repo page, **Code → Codespaces → Create codespace on `main`**.
2. In the Codespace terminal: `make app ARGS='--no-browser'`.
3. When the "port 5000 is available" prompt appears (or via the **Ports** tab),
   open the forwarded URL — the full editor, in your browser.
4. **To keep your edits, commit and push from the Codespace** (`git add -A &&
   git commit -m "edits" && git push`) — the app writes to the Codespace's copy
   of the repo, so unpushed changes are lost when it's deleted.

Codespace port-forwarding is private to your GitHub account, which matters since
the app has no auth. (A public host like Render is a poor fit: its free-tier disk
is ephemeral so edits vanish on restart, edits don't flow back to git, and the
auth-less editor would be exposed publicly.)

A small local Flask app that turns the collection into an **editable** grid: card
art (from `image-manifest.json`), search/color/set filters, and each card's
`Quantity Owned` and `Synergies` as inline fields with live "dirty" highlighting.
Edit the fields and **Save**; **＋ Add card** a new printing (its type/text/color/
synergies auto-fill from Scryfall by exact name); remove a printing with the `✕`
on its tile; or **⤺ Revert last save** to undo. It binds to `127.0.0.1` by default —
a personal, local tool, so there's no auth. Because there's no auth, it **refuses**
to run `--debug` on a non-local `--host` (the Flask debugger would be a remote
code-execution console) and prints a loud warning on any non-local bind. Its write
endpoints are serialized behind a single lock, so two overlapping requests can't
lose an edit.

"No auth" still shouldn't mean "any website can drive it", so every request passes a
small guard: a state-changing request carrying a cross-site `Origin` is rejected
(**CSRF** — most endpoints were only accidentally safe, because a form post can't set
`Content-Type: application/json`, but `/api/revert` takes no body at all, so any page
you visited while the editor was running could have rolled your collection back), and
while bound to loopback the `Host` header must be a loopback name (**DNS rebinding** —
otherwise a hostile hostname resolving to 127.0.0.1 can script the editor and read the
whole collection). Same-origin traffic from the editor's own page, and non-browser
clients like `curl` that send no `Origin`, are unaffected.

**Every change is safe by construction:** the new rows are written to a temp file
and run through `validate.py` first; only if that passes is the current CSV backed
up to a timestamped `.bak` (gitignored) and then atomically replaced. Bad input —
a non-numeric quantity, a duplicate printing — is rejected before anything is
written, so the inventory can't be corrupted, and any change is one `.bak` away
from undo. **Revert** restores the most recent snapshot — snapshotting the current
state to a fresh `.bak` first and swapping the file in atomically, so a revert
can't leave a half-written CSV and is itself undoable. Backups are timestamped to
the microsecond, so two saves in the same second never overwrite each other. Adding
a card also appends a `card-mana.csv` row (only after the library write succeeds),
so the integrity gate's INV-02 keeps holding; run `build_mana.py` (or `/refresh`)
afterwards to fill in its real mana cost/keywords.

**Deck editing** lives under the same app: the **Decks →** link opens a deck list
(with live buildable status), and each deck opens an editor where you change
quantities, add/remove cards, and see **live buildability** (owned vs. needed,
short/missing) update as you type. Saving writes the deck's `.txt` file through
the same safe path — validated (every card line must re-parse to the *exact* same
card it was entered as, INV-04, so a name containing `(` or `#` — which the parser
would read as a set delimiter / comment — is rejected rather than silently
mangled), backed up to a `.bak`, atomically replaced — and it preserves the file's
`# Creatures` / `# Lands` section comments. The editor also lets you
edit the `#:` metadata fields, run **Stats / Mana / Tribes / Suggestions**
analysis tabs (the same `deck.py` output, in-browser), and **＋ New deck** to
create a fresh numbered deck.

Flask is the only part of the toolkit with a dependency; it's isolated in
`requirements-app.txt`, and the core scripts and `check_all.py` never import it —
the zero-dependency guarantee is about the *tooling*, not the test run. **CI does
install it**, and has since 2026-08-24: `tests/test_app_editor.py` importorskips
Flask, so installing only `requirements-dev.txt` meant its six write-safety pins on
the editor — the code that writes `card-library.csv` and your deck files — skipped on
every push and every PR, visible only as an unremarkable `1 skipped`. The workflow now
installs both files and sets `PYTEST_NO_SKIPS=1`, under which any skip is a failure, so
the next optional dependency cannot quietly take a module out of coverage. Locally a
skip is still fine: running without Flask is the same split `make app` draws.

### Sheets sync — round-trip with Google Sheets (optional)

```
pip install -r requirements.txt
export GOOGLE_APPLICATION_CREDENTIALS=/path/to/service-account.json
export MTGA_SHEET_ID=<sheet id from its URL>
python3 scripts/sheets_sync.py check           # is the setup complete? writes nothing
python3 scripts/sheets_sync.py push            # local CSV  -> Google Sheet
python3 scripts/sheets_sync.py pull            # DRY RUN: reports what it would write
python3 scripts/sheets_sync.py pull --apply    # Google Sheet -> local CSV (writes)
```

**Start with `check`.** Setup has four independent parts — two packages, a key
file, a sheet id — plus sharing the sheet with the service account's
`client_email`, and each used to announce itself only by failing a real transfer,
so a missing share and a typo'd tab name looked alike. `check` reports every part,
lists the tabs it can see, and moves no data.

Keeps the CSV and the companion Google Sheet in sync. `pull` overwrites the local
CSV, so it is **dry-run by default** (`--apply` to write), the incoming rows are
run through `validate.py` on a temp file first (and the current CSV is backed up
to a timestamped `.bak`), and **both directions refuse a >50% row-count shrink**
without `--allow-shrink` — `validate.py` passes a header-only sheet with zero rows,
so a cleared or wrong-but-existing tab would otherwise look valid while replacing
the whole inventory, and `push` CLEARS the tab before writing, so a short local CSV
would destroy the remote copy you would otherwise recover from. A sheet with a
matching header but bad rows can't corrupt the inventory. Reading never creates a
worksheet: a typo'd `--worksheet` on `pull` used to add an empty tab to your
spreadsheet and then report it empty; it now names the tabs that do exist.
`push` writes cells as **RAW**
values, so a field whose text begins `=`, `+`, `-`, or `@` is stored literally and
never evaluated as a spreadsheet formula (a CSV-injection guard, and it also keeps
leading-zero collector numbers intact). Setup details are in the docstring at the
top of `scripts/sheets_sync.py`. (Since the CSV is the interchange format, you can
also import/export manually in Sheets without this — note that a *manual* File →
Import applies Sheets' own formula parsing, which this RAW guard can't cover.)

### Verify an ingest — did the cards you pasted actually land?

```
python3 scripts/verify_ingest.py cards.txt          # after importing
python3 scripts/verify_ingest.py cards.txt --exact  # tracker-export route only
```

Every failure mode in the import path is a **silent undercount**, and `check_all`
cannot see one — it proves the library is internally consistent, and a card that
never arrived breaks no invariant. This reads the paste back and reports, per
card, whether it is present, at the expected count, and covered by
`card-mana.csv` (the INV-02 step that is easy to skip). Double-faced cards pasted
under their full `Front // Back` name resolve to the library's front-name row, and
basic lands are skipped — they are deliberately not in the collection.

`--exact` requires `owned == pasted`; use it **only** for the authoritative
`import_collection.py` route. Every other route treats a line as a lower bound.
The input can be an Arena-style paste **or the collection CSV/TSV itself**: when no
Arena lines parse, the file is re-read through `import_collection`'s own parser — so
the post-import check the tool tells you to run actually works on the file you just
imported (it used to fail every row of a CSV and then claim the cards were "never
ingested by ANY tool").

The comparison is per **card**, not per line: owned copies are summed across printings,
while a tracker export carries one line per printing, so all the lines resolving to one
library row are added up before the check. Comparing a summed total against a single
line's share made `--exact` structurally unable to pass a *correct* multi-printing
import — and in the default lower-bound mode it hid real shortfalls, since owned 2
against lines of 2 and 1 passed both `>=` tests while the paste claimed 3.

### Rebuilding derived data

```
make refresh
```

Runs the whole chain in dependency order: `enrich` → `build_pool --all` →
`build_mana --pool` → `tag_synergies --merge` → `build_gallery` → `check_all`.
(`make postedit` is the separate after-a-DECK-edit tail — rebuild the dashboard,
run the gate (`check_all.py --cached`), THEN re-baseline roles — offline and independent of this chain. That order
is load-bearing and used to be the reverse: acknowledging the baseline first consumed the
warning the gate existed to raise, on the exact workflow the warning was built for. The
re-baseline step NAMES every zero-role card it acknowledges and refuses a jump over
`MAXNEW` (default 8), since a large jump is a `_ROLE_PATTERNS` regression rather than a
batch of new cards; use `make postedit MAXNEW=40` for a deliberate bulk acknowledge.)
The order is a real dependency graph (`build_mana --pool` reads `card-pool.csv`;
`tag_synergies` reads `card-mana.csv`'s keywords), and getting it wrong is quiet
rather than loud — a new set's pool cards end up with no mana row until the next
cycle. The Makefile is the one place it is defined. Slow, and needs Scryfall.

### Matches — record what actually happened (optional)

```
make matches                                           # extract from Player.log + dry run
make matches APPLY=1                                   # …and write matches.csv
python3 scripts/parse_matches.py session.log --apply   # or point it at a paste yourself
python3 scripts/parse_matches.py --report              # win/loss per deck
python3 scripts/parse_matches.py --report --deck 21    # one deck's matches: play/draw, turns, opponent colours and cards, loss reason
```

`make matches` wraps the grep below so neither it nor the log path has to be
remembered; `MTGA_LOGS=…` overrides the location for Windows or a non-default install.

Every other tool here grades a deck on its **list**. This one records **games**.
Turn on Arena → Settings → Account → **Detailed Logs (Plugin Support)**, restart
Arena, then extract the three relevant line shapes in **one** grep (`Player.log`
is overwritten on every launch, so grab it before relaunching — or set up the
launchd rolling archive in `.claude/commands/log-matches.md` Stage 0 once, after
which nothing is ever lost and the per-session step is pasting
`~/mtga-logs/arena.log`):

```
p=~/Library/Logs/"Wizards Of The Coast"/MTGA          # macOS
grep -hE 'Match to .*MatchGameRoomStateChangedEvent|"finalMatchResult"|==> EventSetDeckV3' \
    "$p"/Player*.log \
  | sed -E 's/\\"(MainDeck|Sideboard)\\":\[[^]]*\]/\\"\1\\":[]/g'
```

The `sed` drops `EventSetDeckV3`'s card lists, which nothing here reads — attribution uses
only the deck name, its `DeckId` and a timestamp off the same line. It is not cosmetic: a
real 52-card selection line is 1919 bytes and slims to 152, once per event join. Slim at
**paste** time, never inside the archive script — two forms of one line would defeat the
archive's own dedupe.

**All three are required.** The JSON carries the result and both players' seats
but not *which seat is yours* — that appears only in the `Match to <userId>:`
header prefix — so a paste of the JSON alone is skipped with a warning rather than
guessed at (`--me <userId>` overrides). Rows dedupe by Arena's match id, so
re-pasting an overlapping log is safe. No userId or player name is ever stored.

**Trim the paste to what is new.** Dedupe makes re-pasting *correct*; it does not make it
cheap — the rolling archive keeps growing, so a paste is mostly matches recorded weeks
ago, read and discarded. Three flags fix that in the pipe rather than by consuming the
archive (which must stay intact: it is what `--annotate` joins against after the fact, and
what makes a failed `--apply` recoverable):

```
python3 scripts/parse_matches.py --watermark              # the newest date already recorded
python3 scripts/parse_matches.py session.log --since-last # …and filter the paste to it
python3 scripts/parse_matches.py session.log --since 2026-08-25
```

The watermark is derived from `matches.csv` itself, never a sidecar stamp — a second file
holding the same fact is a second thing that can drift. Hand-entered rows (`--add`, a phone
game the log never saw) carry a `manual-YYYYMMDD-NN` id and are excluded by that prefix, so
they cannot advance it — or they would filter out LOG matches that were never ingested. The boundary day is **inclusive**: one day routinely
holds both recorded and unrecorded matches, so `>` would drop a real one; the overlap costs
nothing, because dedupe is exactly what it is for.

Each new match prints **the evidence behind its verdict** — `[my team 1 · winner 1]`, the
two integers the W/L came from — because an inverted seat read would make every row in a
paste wrong in the same direction, which looks like a losing streak rather than a bug.
Rows also record **`Ended By`** (Game vs Concede). The neighbouring `Reason` column holds
`matchCompletedReason`, which is `Success` for every match that completed and so carries
nothing; `Ended By` is the half that varies, and at small samples it is most of the signal
— a concede-win on turn three is not the same evidence as a game-win.

The third shape, `EventSetDeckV3`, is **the deck you played**. A seat's `courseId`
looks like a deck id and is not — it is the AVATAR cosmetic (`Avatar_Basic_*`),
changed independently of the deck, and it is recorded as `My Avatar` /
`Opponent Avatar` for exactly that reason. `EventSetDeckV3` carries the Arena deck
name, a stable `DeckId` GUID and a timestamp; each match is joined to the selection
immediately before it, then resolved to a repo deck by `--deck <id>`, else a
`#: arena: <name-or-GUID>` deck header, else the Arena name's leading number
("07 Earth's Mightiest" → deck 7) when that deck exists. The run prints every name
with the route that resolved it. Unattributed matches are kept, never dropped.

Those headers keep themselves current: every `--apply` ingest also harvests the
paste's deck summaries and writes any new or renamed header before resolving the
matches, so a deck renamed in the Arena client re-maps in the same run.
`--map-decks` is the explicit roster-wide version — feed it a grep for
`'==> (EventSetDeckV3|DeckUpsertDeckV3)'` and it maps every deck the client has
touched (not `DeckGetDeckSummariesV3`: despite the name, Arena logs it with no
payload — measured 0 decks from 5 calls):

```
python3 scripts/parse_matches.py session.log --map-decks           # dry run
python3 scripts/parse_matches.py session.log --map-decks --apply   # writes, with .baks
```

Two Arena decks claiming one repo deck (an old copy left in the client) write
**nothing** and are reported for a hand call — a header naming the wrong one of
the two is worse than no header, because matches would then attribute to it with
full confidence.

#### The four things the log cannot see — and the one platform it misses

Arena records the deck you submitted and the raw outcome. With the play-by-play extractor
installed (`/log-matches` Stage 0), it also fills `On Play`, both players' mulligans,
`Turns` and the opponent's colours and cards. It records **nothing about the opponent's
archetype or why you lost** — and a **phone game never reaches the desktop log at all**,
because `Player.log` is written by the install that played the match. Three columns are
yours to fill: `Opponent Archetype`, `Loss Reason` and `Note` (and `On Play` for a match
the play-by-play did not capture). Blank always means "not recorded", never a value.

**Which writer depends on whether Arena logged the match.**

```
make log-match DECK=49 R=L OPP=mono-red WHY=flood        # one match, dry run
make log-match DECK=49 R=W APPLY=1                       # …and write it

python3 scripts/parse_matches.py lines.txt --add --apply       # a whole session
python3 scripts/parse_matches.py notes.txt --annotate --apply  # matches already logged
python3 scripts/parse_matches.py --review                      # losses still without a reason
python3 scripts/parse_matches.py --accept 1a2b3c4d --apply     # confirm a suggested reason
```

**Suggested loss reasons.** A loss with game details gets a `Suggested Why` from three
rules fixed before any data existed. `keep` fires when you mulliganed to 5 or fewer.
`screw` fires when you had 2 or fewer lands in play at the end of your 4th turn. `flood`
fires when lands were 60% or more of the cards you saw, over 7 or more of your turns. The
suggestion never fills `Loss Reason` on its own. `--accept` (all suggestions, or the ids
you name; dry run until `--apply`) confirms it through the `--annotate` writer, and a
wrong one is corrected with `--annotate`. `--review` lists the unconfirmed losses and how
often each rule has matched your own reason, and gives percentages only from 20 confirmed
losses. `screw` and `flood` need the extractor from 2026-11-02, so re-install
`extract.sh` from `/log-matches` Stage 0.

`--add` takes `<deck> <W|L|D>` plus `opp= why= play= event= date= note=` and **appends**.
`--annotate` takes `<matchId> opp= why= play= note=` and **updates in place**. Use the
right one: a match Arena already logged has a row, and `--add` cannot dedupe (a hand row
has no Arena match id), so pushing logged matches through it would double-count exactly
the ones you cared enough to annotate. `--annotate` refuses `deck`, `result` and `date` —
the log owns those — and an empty value clears a field, so a wrong annotation is fixable
without editing the CSV. To throw a match out (you stepped away, misclicked into a queue),
annotate it `void=<why>`; never delete the row, because the next paste would add it back
as a live result. A voided match counts in no tally — not the per-deck table, not the
loss reasons, not `feedback`'s games — and its note keeps the result it replaced
(`void (was L): stepped-away`), so `void=no` restores exactly that. A void older than that
note format restores from its game score, and is refused rather than guessed when the
score is tied; `void=no` on a match that was never voided is refused too.

A zero-padded deck id (`06`) is accepted everywhere and stored canonical (`6`), so one
deck never splits across two report rows.

The loss vocabulary is **closed so it can be counted**: `flood screw slow answer removed
keep misplay outclassed`, with free-text `note=` beside it. Free text cannot answer "which
of my decks flood out", which is the only reason to record a reason at all. An unknown
deck or match id is refused; an unknown reason is warned about and **recorded anyway**,
because the vocabulary is a guess someone will outgrow and losing a real match to protect
it is the worse trade. Archetypes are slug-normalized, so `Mono Red`, `mono-red` and
`MONO  RED` count as one instead of splitting into three rows that each fall under the
read floor.

**From a phone: the dashboard's "Log a match" panel.** The published page is static, so it
writes nothing — it queues matches in that browser's `localStorage` and hands back these
exact lines to copy. Paste a `Player.log` block into its second box and it lists every
match with date, deck, result and the opponent's avatar, ready to annotate. It parses that
block **only to label the rows for you**: every line it emits carries the match id and your
four fields, never a deck or a result, so a parsing error there cannot put a wrong W/L into
`matches.csv`.

`--report` then breaks the record down by opponent archetype and by play/draw under the
same 20-match floor, and tallies loss reasons as **counts, never rates** — "6 of my losses
were flood" is a tally of things that happened, not an estimate of a probability.

Deck **names** are reconciled separately. A repo deck's name and its Arena name are
different strings and neither is authoritative — of 22 correct mappings, 8 disagreed
("49 Big Draco" was repo deck 49 "Scaleforge"), which is exactly why attribution matches
on the leading number and never on the name. `--sync-names` adopts Arena's name into
`#: name:`, for GUID-matched decks only:

```
python3 scripts/parse_matches.py --sync-names            # PREVIEW, from the stored headers
python3 scripts/parse_matches.py --sync-names --apply    # …adopt them
python3 scripts/parse_matches.py session.log --sync-names --apply   # …or from a paste
```

**`--sync-names` selects the reconcile; `--apply` writes it** — the same split as every
other writer here. Without `--apply` you get the plan and nothing else. (Until 2026-08-26
the flag wrote on its own, and the sourceless form could not be previewed at all; it
adopted ten names unannounced in one session.) A routine `session.log --apply` ingest
never renames a deck — the rename has to be asked for by name.

**Most repo names also carry a GLOSS** — a short parenthetical premise, so
`Moon Spirit` reads `Moon Spirit (WU waterbend tempo)` in the roster views and you can tell
what a clever name actually does. Arena has no such thing to offer, so the gloss is split
off before any comparison (`_name_key` / `_name_gloss` / `_name_bare`): adding or editing
one is **not** a rename and fires nothing, a real Arena rename still fires through one, and
`--sync-names --apply` re-appends the gloss instead of letting Arena's bare name strip every
premise line. Adding a gloss *is* a suppression change for the rationale audit, though — see
G-27; `deck.display_name` drops it before truncating so column widths stay readable.

It reports the plan on every run, flag or not. Typography alone is not a rename,
a variant keeps its `<parent> — <variant>` prefix, and it flags what a rename would strand:
prose citations in other decks, and variants left carrying the old parent name. **It is
opt-in and needs re-running** — the divergence regrows the next time a deck is renamed in
the client.

`--report` shows W/L per deck and **refuses to print a percentage below ~20
matches**, with a 95% Wilson interval above that. A win rate separates a broken
deck from a fine one; it will not separate a 55% deck from a 45% one without
hundreds of games. Read it for disasters, not for marginal swaps.

Because the per-deck split cannot reach that floor at this roster size — the best row sits
at n=4 across 100+ decks — the report also **pools**: `ALL DECKS`, then a Play/Ladder
split, each printing the distance to a readable sample as a countdown. Pooling answers a
different question and the report says so every time: it tells you whether *you* are
winning, never whether a deck is good, because it averages a tuned deck with a brew.

## Typical workflow

1. Add rows to `card-library.csv` (Card Name + Set Code + Quantity is enough).
2. `python3 scripts/enrich.py` to backfill card details from Scryfall.
3. `python3 scripts/validate.py` to confirm the file is clean.
4. `python3 scripts/query.py …` while brewing; `python3 scripts/deck.py …` to
   check buildability.

## Integrity check & workflow commands

`python3 scripts/check_all.py` is the project's integrity gate — it verifies the
invariants in [`CLAUDE.md`](CLAUDE.md) (CSV structure, `card-mana.csv` coverage,
derived files present **and still carrying their own columns** — a pool that lost
its `Rarity`/`Legalities` is a hard failure, not a silent degrade — decks parse)
plus thirteen **model-sanity checks** that keep the
grading/ranking models from silently drifting: the **ranking model**
(`check_rankings.py`), **color parsing** (`check_colors.py` — also a static scan
banning the naive inline `WUBRG` parse outside `lib.py`), the **DFC ownership-join**
convention (`check_dfc.py` — an owned double-faced card must resolve by its front
face), the needs-aware **suggest/cuts scoring** (`check_suggest.py` — bounded
modifiers, power never overrides theme fit), the **engine classifier**
(`check_engines.py`), the archetype-aware **tier floor** (`check_tier.py` —
non-aggro grades unchanged, the aggro clock only ever raises a band),
**role coverage** (`check_roles.py` — a card in a deck that classifies to NO functional
role at all, baselined; `_ROLE_PATTERNS` is a whitelist of phrasings, so its misses are
silent under-counts the tier floor inherits as fact — plus `--tags`, a pool-scoped sweep
for cards `tag_synergies` calls `removal` from their text while `classify_roles` scores
no interaction role, which is the half that can see a hole in a card you don't own), and
**dead patterns** (`check_patterns.py`). That last one guards this project's
signature bug: a regex that *compiles fine and can never fire*. Every card-text
pattern must match at least one card in the ~16.1k-card pool, and no pattern source
may contain a Python tuple repr like `(0, 2)` — which is what a `{0,2}` quantifier
becomes when an f-string eats it. Both historical instances of that bug (the `{0,2}`
one, and `(?:owner|their) hand` demanding the text "owner hand" while Magic writes
"owner's hand") were invisible to unit tests, because each pattern had been tested
against a string written to match it. The gate found a third on its first run.
Then **workflow coverage** (`check_commands.py` — every subcommand and script must be
reachable from a skill, or exempted with a reason: a capability that works and is never
reached is invisible to every correctness gate above), and **model agreement**
(`check_agreement.py`). That last one covers what the others structurally cannot:
**two functions that are each correct and disagree with each other.** Every check above
evaluates a model in isolation, and a divergence exists only *between* models — which is
how `suggest-homes` came to print a "weakest card" cut hint that `deck.py cuts` did not
rank first on **36 of 64 decks**, with every gate green. It registers questions with two
implementations each (the most-cuttable card, a card's format legality, copies owned, the
interaction count, the power seed, owned-vs-craft filler filters) and fails when they
disagree — on the live roster, not a fixture, because a synthetic case only proves the
pair agrees on the example its author wrote. Finally **doc structure**
(`check_docs.py`): CLAUDE.md is the only file a fresh session loads automatically, so
each operative rule lives there and its evidence — the incident, the measurement, the
reasoning — lives in `docs/gotchas.md` under an anchor. That is a hand-kept
cross-reference, so the gate checks the link in BOTH directions (a dangling anchor loses
the evidence; an orphaned section is evidence nothing can reach), asserts the section
headings the vendored workflow commands name verbatim still exist, and caps a bullet's
length so the two files cannot quietly re-fuse. It exits
non-zero on any hard break. It also
emits **soft warnings** (never gating): wishlist target drift (a card whose target
deck can no longer cast it); **new unindexed card mechanics** (`check_keywords.py`);
**theme coverage** — `check_themes.py` flags an owned card whose text plays a theme
it isn't tagged with (a stale tag distorts every recommendation), summarized to one
line; **tier mismatch** — a deck whose claimed `#: tier:` sits ≥2 bands above its
measurable floor; **stale flex lines** — a `#~ -Out | +In` suggestion whose cut card
already left the deck, **or whose add card the deck already runs** (the `+In` half went
unchecked until 2026-08-11 and found seven more; basics are exempt, since `+Island` against
a deck running Islands proposes a 25th land rather than a duplicate); **stale `#~ note:`
figures** — a number written into a flex note that the live quality vector contradicts,
figures only, because a build log naming an absent card is correct by construction;
**stale tier rationales** — a `#: tier:` argument citing a card the deck no longer
runs, or quoting a figure the live quality vector contradicts; and **dead library
searches** — a card that searches your library for a resource the deck holds ZERO of
(a basic-land fetch in a deck with no basics, a tribal tutor with nothing to find).
That last one came from a game: deck 76 ran zero basics while two cards searched for
them, and no gate could see it because every model here grades a card in isolation. That last one is the
cautionary tale: the check EXISTED for a long time and nothing ran it. `deck.py tier
<id> --audit-rationale` could always find these, but only one deck at a time, on
demand, and the instruction to run it after every edit lived in prose no script
executed — so its two siblings above swept the roster every run while it waited to be
remembered, and 13 stale figures across 10 decks piled up with every gate green. Same
shape as the dead-regex bugs it sits next to: a check that cannot fire is not a check.
A SessionStart hook runs the gate (quiet) **and the unit layer** so
drift in either surfaces immediately; `make verify` runs both before you commit.

A **pytest unit layer** (`tests/`) complements the gate — fast, isolated tests that
pin the pure helper functions (color/DFC parsing, mana pips, role tally, tier floor,
engine roles, rotation math, ingest/tagging). It's dev-only: `pip install -r
requirements-dev.txt` then `make test-units`, which runs it across your CPU cores (a bare
`pytest` runs one test at a time and takes several times as long), or `make verify` for both
gates at once — the integrity check alone passes while a unit test is red; the core tooling and
`check_all.py` stay pure standard library. Both run in CI (`.github/workflows/tests.yml`).

Claude Code slash commands live in `.claude/commands/`:

- **Project:** `/check` (integrity), `/refresh` (rebuild derived data),
  `/ingest` (**start here for any incoming card data** — routes to the right one of the
  five ingest tools, then runs the rebuild chain), `/add-deck` (ingest a pasted deck),
  `/draft-deck` (build a new deck from scratch around a concept), `/tune-deck`
  (deck-building analysis for ONE deck), `/roster-review` (the roster loop — triage,
  rotation exposure, craft plan, Brawl conversions, Arena drift), `/add-cards` (the
  cross-deck FIT PASS for cards you ALREADY own — cataloguing lives in `/ingest`, which
  runs this pass itself whenever an ingest added new cards; reach for it directly to
  re-run placement after a retune, after `tag_synergies` gains a theme, or for a card
  you have owned for months), `/add-wishlist` (intake unowned craft targets to
  the wishlist — enrich, set the home Target, do the cross-deck fit review),
  `/pile-analysis` (work a LARGE pile — ~60+ cards — against a deck or deck family in
  batches of 30, keeping a committed working doc that survives context loss; reach for it
  when `/add-cards` would be too big a single pass, and when the answer wanted is a ranked
  swap plan rather than a list of homes),
  `/apply-changes` (apply confirmed swaps, run the quality guard, verify + commit).

  The per-deck loop is `/tune-deck` → `/apply-changes`; the roster loop is
  `/roster-review` → pick a deck → the per-deck loop. `check_commands.py` fails the build
  if a command exists that no workflow drives, so this list can't silently fall behind
  the tooling again.
- **Audit (from claude-workflow-tools):** `/broad-scan`, `/broad-implement`,
  `/sync-docs`, `/health-pulse` (quick directional read), `/roadmap` —
  project-agnostic; they read the **Cycle Workflow Config** in `CLAUDE.md` (Test
  Command = `check_all.py`, Health Dimensions, Subsystems, Invariant Library) for
  all project specifics. See also [`ROADMAP.md`](ROADMAP.md).

  Cycle state lives in `.cycle/` — start a fresh session at
  [`.cycle/NEXT-SESSION.md`](.cycle/NEXT-SESSION.md) (the current diagnosis, the
  agreed next task, and the measurements not worth re-deriving), with `STATE.md` for
  the current cycle's rolling seven-section state, `HISTORY.md` for the completed-cycle
  prose record, `metrics.csv` for the per-cycle net-score trend, and `blocks/` for the
  per-run implementation summaries.
