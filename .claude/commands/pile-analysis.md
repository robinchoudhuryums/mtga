Work a LARGE card pile (60+ cards) against one or more decks, in batches.

Keeps a running analysis doc that survives context loss.

Input: a pile dump (Arena export lines, or bare names) plus the deck(s) it is aimed at,
in $ARGUMENTS or the user's latest message.

**Use `/add-cards` instead for a small pile of owned cards you just want placed** — that
is a one-pass fit check across the roster and it is finished in a single reply. This
command is for the case `/add-cards` handles badly: a pile too big to hold in one
context, aimed at a specific deck or deck family, where the answer is a *ranked swap
plan* and possibly a *new variant deck* rather than a list of homes.

It exists because that job was done once by hand and the expensive failures were all
process failures, not card-reading failures:

- the first pass graded every card on its **hard-cast rate**, which was the wrong number
  for those decks — and nothing caught it for 200+ cards;
- the session **compacted mid-analysis**, and only the parts written to disk survived;
- the same misreadings recurred batch after batch because nothing recorded them;
- three cards were dismissed by **category** ("landfall payoffs") rather than by text,
  and half of them were not payoffs at all.

This skill **orchestrates the existing scripts** and never re-implements them. Read
CLAUDE.md's Common Gotchas first — G-59 and G-61 (count before you decide), G-58
(identity is not castability), G-02/G-43/G-63 (front face vs stored metadata), G-42
(a card that fights your own engine), and G-67 (a pattern set is a whitelist).

---

## Stage 0 — Set up the working doc, before reading a single card

**Deduplicate the pile against every existing deck first.** A pile aimed at deck N is
usually 20–30% cards deck N already runs, and grading those is pure waste.

```
python3 - <<'PY'
import sys, os, re
sys.path.insert(0, "scripts"); import deck as D
pile = [l.strip() for l in open("<pile file>") if l.strip()]
names = [m.group(1).strip() for l in pile
         if (m := re.match(r"^\d+\s+(.+?)(?:\s+\([A-Z0-9]{2,5}\)\s*\d+)?$", l))]
inuse = set()
for p in __import__("glob").glob("decks/*/*.txt"):
    try: _m, cards = D.parse_deck_file(p)
    except Exception: continue
    inuse |= {n for _q, n, _s, _c in cards}
seen, rem = set(), []
for n in names:
    if n in seen: continue
    seen.add(n)
    if n not in inuse: rem.append(n)
print(f"{len(names)} lines / {len(seen)} distinct / {len(seen)-len(rem)} already in decks "
      f"-> {len(rem)} to evaluate")
open("<scratchpad>/pile-remaining.txt", "w").write("\n".join(rem))
PY
```

Then create `.cycle/<pile-name>-analysis.md` with the skeleton in **Stage 5**, marked
`TEMPORARY`, and **start the Builder project beside it** — the page the owner reviews the
pile on (G-89):

```
python3 scripts/builder.py new <slug> --decks <id> [<id> …] [--keys K …] --title "<pile name>"
python3 scripts/builder.py add <slug> --file <scratchpad>/pile-remaining.txt
```

**A pile aimed at a deck that does not exist yet** (a new commander, a variant still to be
drafted) boards on a SEED instead — a placeholder deck holding only the commander, kept at
`builds/<slug>/seed.txt` and outside every roster view:

```
python3 scripts/builder.py new <slug> --seed --format "Brawl" --colors WUB \
    --commander "<commander>" --title "<pile name>"
```

The owner marks adds against the seed as the draft list; `apply` and `picks` do nothing to a
seed. Once `/draft-deck` has written the deck, `python3 scripts/builder.py attach <slug> S <id>`
swaps it in under the same key, so every mark and verdict carries over, and `check` then lists
each reason as graded before the deck existed — re-read them against the real list.

Commit both **before batch 1**. The commit is the point: a doc that only
exists in chat does not survive compaction, and this process reliably outlives one
context window.

## Stage 1 — Write the FRAMEWORK before batch 1. Do not skip this.

**This is the step whose absence caused the original re-do.** Before grading anything,
write a section that answers: *for THESE decks, what number actually decides a card?*

The first pass through one pile graded on hard-cast rate. The decks in question cast
their expensive spells from the graveyard for a flat `{1}`, so printed cost was close to
irrelevant — and roughly two hundred cards were graded against the wrong axis before
anyone noticed. The framework is what makes batch 1 and batch 6 comparable.

Ask, and write down:

- **What does this deck pay for a card, versus what is printed on it?** Cost reducers,
  alternative costs, recursion and cheat effects all break the printed number. If two
  decks in the family pay differently, that difference IS the framework.
- **Which gates read a number, and which number?** "Mana **value**" and "mana **spent**"
  select opposite card pools. So do "cards in your graveyard" and "cards you've drawn".
- **What does the deck already have too much of?** Run `deck.py stats`, `engines`,
  `shape`, `targets` and `tier` once, now, and record the live vector in the doc. Every
  later verdict is relative to those numbers.
- **What is structurally invisible?** Note the axes no tool scores — G-67's whitelist
  problem, unindexed keywords (K-01), themes with no tag.

Record it as numbered rules. Later batches cite them by number, which is what keeps a
six-batch analysis internally consistent.

## Stage 2 — Batch at 30, and read the FULL text of every card

Thirty is the working size: small enough to read completely, large enough that patterns
across the batch become visible.

**Bulk-pull complete oracle text. Never grade from a summary, a tag list, or memory.**

```
PYTHONPATH=scripts python3 - <<'PY'
import csv
import deck as dk
from lib import card_colors
names = [...]   # this batch
pool = {r['Card Name']: r for r in csv.DictReader(open('card-pool.csv'))}
mana = {r['Card Name']: r for r in csv.DictReader(open('card-mana.csv'))}
lib  = {}
for r in csv.DictReader(open('card-library.csv')):
    lib[r['Card Name']] = lib.get(r['Card Name'], 0) + int(r.get('Quantity Owned') or 0)
for n in names:
    p = pool.get(n)
    if not p:
        print(f"\n### {n} -- NOT FOUND", [k for k in pool if n.split(',')[0].lower() in k.lower()][:3]); continue
    m = mana.get(n, {}); ci = card_colors(p.get('Color(s)', ''))
    # CASTABILITY FROM THE PRINTED COST, never from `Color(s)` (G-58). This line used to
    # read `ci <= set("<deck colors>")` and print ✗OFF — the exact identity-subset triage
    # G-58 records mis-binning 9 of a 111-card pile, 8 of them castable, INSIDE the skill
    # that tells you not to do it two paragraphs down (BS8-25).
    cast_ok, note = dk._candidate_castability(m.get('Mana Cost', ''), ci, set("<deck colors>"))
    ok = "✓" if cast_ok else "✗OFF " + "".join(sorted(ci))
    if cast_ok and note: ok += "  (" + note + ")"
    std = "" if 'standard' in (p.get('Legalities') or '') else "  !!NOT-STANDARD"
    print(f"\n### {n}  {m.get('Mana Cost','?')}  MV {m.get('Mana Value','?')}  "
          f"{p.get('Rarity','')[:1]} own={lib.get(n,0)}  {ok}{std}")
    print(f"    [{p.get('Type','')}]")
    for line in (p.get('Card Text','') or '').split("\n"): print(f"    {line}")
PY
```

Notes on that pull, each of which cost something the first time:

- **A name that does not resolve is a name to fix, not a card to skip.** Split, Adventure,
  Room and DFC cards live under `Front // Back`; the near-match list is there so a typo
  ("Photoon Blast Barrage") gets corrected rather than dropped.
- **Check Standard legality in the pull, not later.** One candidate was graded, ranked and
  written into a plan before anyone noticed it had rotated.
- **The printed MV of a split/Room card is the COMBINED cost** (G-02). Grade the face you
  cast (G-43).
- **Off-colour by IDENTITY is not off-colour by CAST COST** (G-58). A card whose colour
  comes from a transform ability or a mana ability is castable; `deck.py screen <id>` and
  `preflight` are the arbiters, not the `Color(s)` column. The pull above reads the cost
  through `deck._candidate_castability` — the same primitive `screen` uses — so this note
  and the code now agree. **For a pile over ~10 cards run `deck.py screen <id> <names…>`
  anyway**: it applies the deck's format, the strict-upgrade test and the KEY-saturation
  warning, none of which this pull has.

### Grading rules for the batch

1. **Cite the framework rule by number** for anything you accept or reject on cost.
2. **Count before you dismiss** (G-61, G-59). "Too narrow" is a claim about a number in
   the deck list — state the number. "This tribe has no payoffs" is a claim about the
   pool — search the *effect shape*, not the noun (K-13), because a zero-result literal
   search is an unverified search, not a fact. **`pool.py --regex '<shape>'` is the tool
   that performs it**, added 2026-09-14; before it existed every such sweep was a
   hand-written heredoc, which is how a rule mandating the search kept being answered by
   a literal one — `--text` is a SUBSTRING match and always was. Reminder text is
   stripped, so it reads a card the way the tagger and the role classifier do
   (`--regex-raw` keeps it). It composes with `--within` / `--legal` / `--role`.
3. **Grade the ability that PAYS, not the one that is broken.** Four cards were rejected
   in one pass on a clause that did not fire, while their unconditional mana or copy
   ability went unread.
4. **Read the trigger's cadence.** "Once per turn" and "once per attacking creature per
   combat" are different cards.
5. **Look for the G-42 shape in reverse** — a strong card that fights your own engine.
   Two of the best-looking cards in one pile exiled the graveyard the deck ran on.
6. **Never dismiss by category.** "Landfall payoffs belong in a landfall deck" swept out
   six cards in one line; three of them were not payoffs at all but *recovery* for a cost
   that deck's own engine imposed.
7. **Watch for variant-deck signals.** If a coherent cluster keeps getting rejected for
   the *same* reason ("wants to attack", "wants mana spent"), that is not noise — it is a
   different deck asking to be built. Note it in Cross-batch observations; decide at the
   end, not mid-batch.

## Stage 3 — Update the doc, then COMMIT, after every batch

Add the batch's verdict table, fold anything new into the standing error list and the
cross-batch observations, and **re-rank the consolidated plan** — it is a live answer, not
an append-only log.

**Record the batch in the Builder project too**, in the same commit: for each card graded,
`python3 scripts/builder.py place <slug> "<card>" <pile key>` and
`python3 scripts/builder.py reason <slug> "<card>" --group "<group>" --text "<why>"`, and the
batch's verdict per deck as `python3 scripts/builder.py verdict <slug> --file <tsv>` (lines of
`card<TAB>deck<TAB>mark`, the §4 legend — the page shows them as stars and filters on them). The
reason is the one thing the project stores by hand — everything else on the page is derived
from the deck files when it is rendered — and it records the deck lists it was graded
against, so `builder.py check <slug>` names it once a deck changes. Write it for a reader
who has the card text beside it: the deck-specific reason, not a restatement of the card.

Then commit. Per batch, not per session. This is the whole reason the process survives.

## Stage 4 — When a number looks wrong, suspect the tooling (G-67)

A dense read of 150+ cards is the most reliable classifier-hole detector this project has;
one pass surfaced **eight** holes, every one found by a human noticing a figure did not
match a card that had just been read.

When `cuts` calls a card roleless, or a deck's interaction or card-advantage figure
contradicts a card you just read:

```
python3 scripts/check_roles.py --all | head -40     # is it a known zero-role card?
PYTHONPATH=scripts python3 -c "import deck as D; print(D.classify_roles('<oracle text>'))"
```

If it is a hole, fix the pattern **in a batch at the end**, not one at a time — each fix
costs a roster-wide `#: tier:` prose sweep (K-12 requires the before/after diff), and
three separate sweeps in one session is three chances to introduce an error. Record the
hole in the doc as you find it and keep reading.

## Stage 5 — The doc skeleton

```markdown
<!-- status: OPEN deck=<id> since=<YYYY-MM-DD> -->
# <pile> — analysis (TEMPORARY working doc)

**Status: IN PROGRESS.** Delete once the swaps land and the findings are folded into the
deck files' `#: notes:` blocks. A scratchpad, not a source of truth — decks/ are.

**Source list:** <path> (<N> cards after removing those already in decks).

## 1. The decision framework          <- Stage 1; numbered rules, cited later by number
## 2. Standing error list             <- every misreading, so batch N+1 does not repeat it
## 3. Cross-batch observations        <- emerging themes, variant signals, open decisions
## 4. Running verdicts                <- one table per batch: card | deck A | deck B | note
## 5. Consolidated plan (live)        <- per deck: tiered ADDS with reasoning,
                                         CUTS with reasoning, and a PROTECT list
                                         naming what the ranking structurally cannot see
```

Legend for the verdict tables: `★★★ take · ★★ strong · ★ real · ◇ situational · △ marginal · ✗ out`.

**The doc and the Builder project hold different things.** The doc holds the framework, the
error list and the plan; the project holds each card's pile and reason, and the page renders
them beside live deck figures. Do not copy verdict tables into reasons, or reasons into the
doc — each has one home.

**The consolidated plan is the deliverable.** A verdict table is raw material; a tiered
add list, each add's cut candidates, and the reason each is cuttable is the thing the user
acts on. Include a **protect list** — `cuts` ranks on theme fit and role credit, so a
card whose value sits in the rest of the deck (a doubler, a cost reducer, an unindexed
mechanic) sorts to the top of the cut list and must be named as off-limits with the reason
the ranking cannot see it.

## Stage 6 — Close out

1. Present the consolidated plan and get the user's picks. **Propose, do not apply.**
2. Applying is `/apply-changes`; drafting a variant the pile surfaced is `/draft-deck`.
3. **Keep the first line current** — `<!-- status: STATE deck=<id> since=<date> -->`, STATE one
   of OPEN / AWAITING-OWNER / DRAFTED / DONE (it is what `check_all` and
   `python3 scripts/cycle_docs.py --due` read; the prose Status line is for people). Set
   DRAFTED when a deck is written from the pile, DONE when the owner's picks have landed.
   Once the swaps land, fold the durable findings into the deck files' `#: notes:` and
   **delete the working doc** — a temporary file left behind reads as live guidance.
4. **Show the pile on a page.** Confirm the project first —
   `python3 scripts/builder.py check <slug>` (every card resolves, sits on a pile, and has a
   reason or is already in a deck) — then pick the surface:
   - **claude.ai board** (picks shared with Claude through the artifact's store):
     `python3 scripts/builder.py render <slug> --target artifact --out .cycle/board-<slug>`
     and publish `.cycle/board-<slug>/index.html` with the Artifact tool, sending
     `img/thumbs.jpg` and `img/lg/*.jpg` as files (`root` = that directory). An artifact
     version holds at most 511 files and one publish at most 255 files / 64 MB, so split the
     large images across publishes. After any deck change, re-render and republish the page
     (only new cards need their images sent). Give the owner the link.
     **Send what `python3 scripts/builder.py publish-plan .cycle/board-<slug> --batches 25` lists**
     (one JSON array per publish, the page and its thumbnail/art sheets in batch 1), read each
     image before it goes up, then record exactly what went up:
     `python3 scripts/builder.py publish-plan .cycle/board-<slug> --mark <path> …` (bare `--mark` =
     everything). It refuses to record the page without a changed sprite sheet, or the reverse —
     the page indexes those sheets by position. **Declare `capabilities: {db: {}, user: {}, comments: {}}`**
     on a board's first publish (later publishes carry it forward): `comments` powers the page's
     **✉ Tell Claude** button, which posts one comment naming the owner's new marks and notes
     and sends it to Claude — the only board action that wakes this session.
   - **GitHub Pages**: nothing to run — the Pages job builds every project on the next merge
     to `main` (`builder.py site`), and the dashboard's Builder section links to it.
5. **Read and apply the owner's picks.** On the claude.ai board, dump the `picks` collection
   with the ArtifactData tool (`action: "list"`, `collection: "picks"`, `out_dir:
   <scratchpad>/board-db`; doc id = card-name slug; `picks` ⊂ add<KEY> / cut<KEY> /
   prot<KEY> / unprot<KEY> / bench<KEY> / out<KEY>, plus `pair`, `note`, `own`, `hid`, `art` (the chosen Arena printing per
   deck, which `apply` writes); a legacy
   deck-less `bench` / `out` reads as every deck the card is not being added to). **Save the
   `list` RESULT's file listing — the lines ending `version N` — as
   `<scratchpad>/board-db/versions.txt`**: the dumped files carry no versions, and `suggest` /
   `apply --apply` refuse to write to an existing record without one. Then
   `python3 scripts/builder.py apply <slug> --db <scratchpad>/board-db` prints the checked
   plan: swaps, unpaired adds and cuts, protect changes and bench lines, with every pick the
   deck already shows skipped as applied. Show it to the owner; a pick is a REQUEST, and only
   what they confirm is applied. **Read the add list against the conversation**: a card added
   and later cut in chat still carries its old add mark and reads as pending until it is
   cleared. Then rerun with `--apply`: swaps go through `deck.py swap`, the rest is one
   INV-04-checked write, and the legality, printing and rationale checks print. It writes
   `cleanup.json` beside the dump — **write it to the board in the same step**: send each entry
   of its `batches` list as one ArtifactData `batch` (pinned `update`s of each record's `picks`,
   `done` and any cleared `pair` key, then the `log` entry's `set`), so an applied mark cannot
   come back. **Never clear a `pair` key by writing a smaller map**: the board's `update` merges
   nested objects recursively, so `pair: {}` clears nothing — send the key as
   `{"__delete__": true}` (the batches already do). `apply --hold "<card>"` (repeatable; the short
   name before a comma is enough) leaves named picks out of a partial apply, and holding either
   half of a paired swap holds the swap. A settled mark moves to `done` (history the
   page shows), so a mark that leaves `picks` with no `done` entry is one the owner took back.
   **Reply to the owner's notes on the board**: the dry run lists the notes still waiting;
   answer each by updating that record's `reply` (the answer) and `replyTo` (the note text it
   answers). **Propose cuts as suggestions, not picks**: the page draws a suggestion (`sug`)
   dashed and it counts for nothing until the owner accepts one. **A suggested swap is two
   halves** — an add on the incoming card and a cut on the card it replaces, each naming the
   other in `pair` — and accepting or dismissing either half settles both. Write them with
   `python3 scripts/builder.py suggest <slug> --db <dump> --swap "ADD=CUT" --why-add "…" --why-cut "…"`
   (`--cut NAME --why-cut "…"` for a lone cut; `--file rows.tsv` for many; `--key K` on a
   many-deck build): it writes `<dump>/suggest.json`, ONE ArtifactData `batch` — an `update`
   of `sug` alone (with `if_version`) on a card that has a record, a `set` on one that does
   not — and refuses a name that is not on the build or not in the deck.
   **Every write to a `picks` record is an ArtifactData `update` naming only the fields you
   own** (`reply` + `replyTo`; `sug`; the cleanup's `picks` + `pair` + `done`), never a `set`
   of the whole record: a `set` from a copy read minutes earlier erases a mark the owner made
   since. The page does the same in reverse — it sends only the fields the owner changed and
   never `reply` / `replyTo` — so the two writers no longer overwrite each other. `set` only a
   record that does not exist yet (a suggestion on an unmarked card).
   Bench lines for cards no longer benched are only listed; `--retire-bench` removes them, and
   use it only when the owner marked on this one surface (a GitHub Pages copy keeps its own
   picks in the browser). On Pages, ask the owner for **Your picks → Copy as text** and pass
   the block as `builder.py apply <slug> -`; they press Clear applied marks there afterwards.
   Commit with the shared tail, and record the owner's notes where they belong.
6. **Process Add-cards requests** (claude.ai board only, and only when the owner says so):
   read the `requests` collection; for each `status: pending` doc —
   - `python3 scripts/builder.py add <slug> "<name>" … --pile <dest>` when `dest` is a pile
     key (a name not on Arena is refused before anything is written — reply with that);
     for `auto`, grade the cards (Stage 2's full-text pull) and `place` each;
   - write each card's `reason`, grading it exactly like a batch card;
   - an `add<KEY>` dest means the owner wants it IN that deck: propose the swap with a cut,
     never apply it from here;
   - a `move:<pile>` dest (the card pane's "Move to pile") is a re-filing: run
     `python3 scripts/builder.py place <slug> "<name>" <pile>`, re-read the card's reason
     and verdicts against the pile it now sits in, and rewrite whichever no longer holds;
   - re-render, republish (the new cards' images too), then set the request doc's
     `status: "done"` and a one-line `reply` with ArtifactData.

Every commit this skill makes carries the shared verify + commit tail in
`docs/verify-commit-tail.md` — `check_all.py` first, the session's own trailer, no model
ID, and no PR unless the user asks.
