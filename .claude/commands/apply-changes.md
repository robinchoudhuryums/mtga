Apply confirmed deck swaps, keep flex/wishlist in sync, verify and commit.

The WRITE half of a tune: `/tune-deck` proposes, this applies. Never hand-edit a
deck line (G-65).

Input: a deck id + a list of swaps in $ARGUMENTS or the user's latest message —
each as `−<cut> / +<add>` (from a `/tune-deck` Recommended-changes block or
named directly in chat). Apply these **only after the user has confirmed them**
(the standing "propose, don't apply until confirmed" rule); this skill is the
apply half of that loop.

This skill **orchestrates the existing scripts** — `deck.py swap` does the real
edit (with a `.bak`, an INV-04 re-parse, and stale-flex retirement), `deck.py
quality` is the regression guard, `deck.py preflight` is the gate. Read CLAUDE.md
Common Gotchas first (the swap gotcha especially: grade every cut from FULL
oracle text against THIS deck's engine, never a role/fit label).

## Stage 0 — Input from a Builder page (if the swaps came from one)

The owner may paste a Builder page's **Your picks → Copy as text** block instead of a swap
list (or ask you to read the claude.ai board's `picks` collection). Turn it into checked
commands first — never apply the block's lines by eye:

**Preferred: `python3 scripts/builder.py apply <slug> --db <dump>`** (a dump of the board's
`picks` collection, made with ArtifactData `list` + `out_dir`, with the `list` result's
`version N` lines saved as `<dump>/versions.txt` — the files carry no versions), or `… apply <slug> -` with a
copied block on stdin. Its dry run is the checked plan for every deck: swaps, unpaired adds and
cuts, protect changes, bench lines, with every pick the deck already shows skipped as applied.
Confirm it with the owner; read the add list against the conversation, since a card added and
later cut in chat still carries its add mark. `--apply` writes it (swaps through `deck.py swap`,
the rest as one INV-04-checked write) and prints the legality, printing and rationale checks;
then send each entry of the `batches` list in the `cleanup.json` it leaves beside the dump as
one ArtifactData `batch` (its `picks` updates move settled marks into `done` and delete cleared
`pair` keys; its `log` entry goes in the `log` collection), so an applied mark cannot come back
and the owner sees what landed. `update` merges nested objects recursively, so a smaller `pair`
map clears nothing — the batches send a cleared key as `{"__delete__": true}`. `--hold "<card>"`
(repeatable) leaves named picks out of the run. Write each `picks` record with `update` of
those fields only, never a whole-record `set` (it would erase marks made since the dump).
Unpaired adds and cuts are recorded in recommendations.csv (`Source` = `builder`, the
missing half blank), as each swap already is. Bench lines the board no longer marks are only listed
(`--retire-bench` removes them, for a round marked on one surface only). Stages 1, 3 and 4
below still apply around it: the quality snapshot before, the guard and preflight after.

`python3 scripts/builder.py picks <slug> -` (paste on stdin) is the read-only form. It prints, per deck:
- `deck.py swap <id> --package "CUT=ADD" …` with only the pairs whose cut is in the deck
  and whose add is not, and a `skipped:` line naming every other pair and why;
- `protect` / `unprotect` lines checked against the deck's `#: protect:` header — a header
  edit, made by script, not a swap;
- an ownership block (`reconcile_crafts --set-exact` lines) — that is an **/ingest** batch,
  run there as a dry run first, never from this skill;
- `builder.py hidden …` commands for roles the owner says the tools miss — run them; they
  change only the project, never a count;
- one `deck.py flex <id> --add "+Card | BENCH (builder <slug>): …"` line per benched card —
  run each with `--apply` in the same commit as the swaps, so the bench lands in the deck
  file's `#~` block where the next `/tune-deck` reads it (`deck.py flex <id>` lists them).
  It refuses a card the deck runs or another flex line already names — say which, never
  hand-edit the line in. Keep out stays a note;
- a `deck.py set-printing <id> "Card=(SET) #" …` line for the artworks the owner chose
  ("Use this art") — run it with `--apply` after the swaps. `builder.py apply` does this itself.

Preview the package (`deck.py swap <id> --package …`), confirm with the owner, then run the
stages below per swap. Adds with no cut chosen are a question for the owner, not a guess.
After the commit, re-render the board (`builder.py render <slug> --target artifact --out
.cycle/board-<slug>`) and republish, so the applied picks fold away; the Pages copy
rebuilds on merge.

## Stage 1 — Snapshot quality BEFORE the change (F10 guard baseline)

1. `python3 scripts/deck.py quality <id> --json > /tmp/quality-<id>-before.json`
   — captures the deck's quality vector (buildable, uncastable strays,
   interaction / card-advantage counts, curve, central themes) so the same
   change can be graded after.

## Stage 2 — Apply each swap (read both cards' full text first)

With more than one swap, **preview the set as one change first**:
`python3 scripts/deck.py swap <id> --package "<cut>=<add>" …` prints the combined vector,
tier floor and legality, and flags an add outside a commander's identity, writing nothing.
**Once the pairs are confirmed, apply them the same way: add `--apply` to that command.**
It re-runs the preview (refusing before any write if a pair no longer fits), then applies
each pair through the same single-swap code, in order, in one process — the same per-swap
`.bak`, INV-04 re-check, identity refusal and one ledger row per swap scored against the
deck just before it, so the result is identical to N separate `--cut/--add --apply`
calls (measured: 5 pairs 23 s → 9 s). It stops at the first failing pair and names what
landed; `--undo` still reverses only the last swap. Read each pair's printed preview in
its output for the section warnings step 3 describes, and fix a misfile with `deck.py
move`.

For each `−cut / +add`:

2. **Preview it:** `python3 scripts/deck.py swap <id> --cut "<cut>" --add "<add>"`
   (dry run) — prints the **full oracle text of BOTH cards** plus the
   card-count / creature / avg-MV / color deltas. Grade the cut from that text
   against this deck's engine (a "sacrifice"/"attacks alone"/kicker clause is
   often an upside here — CLAUDE.md). If the preview changes your mind, stop and
   say so rather than applying a bad swap.
   A land swap also prints the land planner's own checks (`⚠ basics`, `⚠ fetch lands`,
   a self-sacrificing land the deck rewards, an ability the cut land takes with it). They
   warn and never refuse: put each one in front of the owner before applying.
3. **Apply it:** add `--apply` — writes with a `.bak`, re-checks INV-04, bumps an
   existing line instead of duplicating if the add is already present, and
   **auto-retires `#~` flex lines** the swap made stale (a line proposing the
   card you just maindecked, or cutting one you just removed).

   Section placement is AUTOMATIC when the card's TYPE settles it (a land
   swapped in under `# Nonland`/`# Interaction` moves to the deck's land
   header; the preview prints `↪ section: will place under …`), and
   `--keep-section` opts out, with `--package` too. When the preview instead prints `⚠ section
   comment` (a role misfit or several candidate headers), decide the home and
   pass **`--section "<header substring>"`** in the SAME command. Never move the
   line by hand afterwards: relocating four lines that way in one session
   invented two collector numbers, because a hand edit retypes the `(SET)
   COLLECTOR#` fields that G-65 says must come from the resolver. `--section`
   moves the line verbatim and refuses an absent or ambiguous header before
   writing anything.

   If you only notice the misfiled section AFTER the swap landed, use
   **`python3 scripts/deck.py move <id> "<card>" --section "<header substring>"
   --apply`** — the same verbatim relocation as a standalone command. Never fix
   it with a swap-out/swap-in pair: that writes the pair to recommendations.csv
   as if cutting the card you just added were a decision (four such rows had to
   be pruned from the ledger on 2026-08-27). `move` writes no ledger row,
   because a relocation is not a decision (G-56).

   **If the owner wants a different ART for a card**, `python3 scripts/deck.py printings
   "<card>"` lists each Arena artwork once (reprints of the same art share a line) and `python3 scripts/deck.py set-printing <id>
   "<card>=(SET) NUMBER" --apply` puts one in the deck. Never retype the fields. It changes no
   card, so it needs no quality check and writes no ledger row.

   In a Brawl / Commander deck the preview flags an add outside the commander's
   colour identity (`⛔ identity`) and `--apply` REFUSES it — pick another card.

   If a swap was applied in error, **`python3 scripts/deck.py swap <id> --undo
   --apply`** reverses the deck's LAST swap and removes its ledger row. Do it
   BEFORE editing the notes: after any other change to the file it refuses, and
   the remedy is then an ordinary reverse swap.

   It also appends a row to `recommendations.csv` scoring the recommenders against
   this decision — where `cuts` ranked the card you cut, and whether `suggest`
   surfaced the card you added. **Report the line it prints** when the models
   disagreed with the swap (a cut the model wanted to KEEP): that is not a reason
   to reverse the swap, but it is worth a sentence on what the ranking couldn't
   see. Read the accumulated ledger any time with
   `python3 scripts/deck.py feedback [<id>]` — it leads with the disagreements,
   refuses to summarize a small sample, and never feeds back into a score.
4. **Handle the add's ownership:**
   - **Unowned add →** wishlist it targeted at this deck:
     `python3 scripts/wishlist.py --add -` with a one-line export (Target set to
     `<id>`), or flag it as a craft in the report. `--add` auto-seeds a heuristic
     Power and the F03 land-value axis handles lands; hand-adjust bombs.
   - **Now-owned add** (you crafted it as part of this change) → catalog it with
     `python3 scripts/reconcile_crafts.py <export> --apply` and prune it from the
     wishlist (see `/add-cards` Stage 1).
5. **Freed cut:** if the cut card is now run in **no** deck (`card.py "<cut>"`
   shows `in decks: (none)`), note it — it's a free wildcard's worth of card
   sitting idle, a candidate for another deck. Copies are fungible, so a cut here
   never "frees" a copy for elsewhere — it was already available everywhere; the
   note is just "nothing plays this now."
5b. **Swap pages that pair against the cut.** A Builder swap page (`builds/<slug>/swaps.json`)
   holds suggested pairs, each naming a deck card to cut. When your swap removes that
   card, the page no longer builds: `test_repo_swap_board_renders_offline` fails CI for the
   `packs` page (twice on 2026-12-03, from deck 100's Arcane Signet and Sheoldred's Edict
   swaps), and the published site skips a broken page with a warning rather than failing. Find every pair aimed at this deck's cut:
   `grep -l '"deck": "<id>"' builds/*/swaps.json`, then for each such page
   `python3 scripts/builder.py swaps <slug> --out <scratch dir> --no-images` (about 25 s;
   it exits with `deck <id> does not run <card>` per stale pair). Drop a pair the swap
   superseded, or retarget its `cut` to the card that now fills that slot when the pair
   still makes sense — say which in the commit. Edit the JSON with the file's own
   one-space indent, so the diff is the pair and nothing else.
5c. **Keeps recorded in `#: notes:`.** If the confirmed swap list cuts a card the deck's
   notes say the owner chose to keep ("Tidus kept by the owner"), stop and ask — a keep
   in notes binds like `#: protect:`, and a later message may simply have forgotten it.
   When the owner confirms a new keep in chat, record it in the round's note line.

## Stage 3 — Grade the change with the quality guard (F10)

6. `python3 scripts/deck.py quality <id> --vs /tmp/quality-<id>-before.json` —
   diffs after-vs-before and flags **regressions**: interaction/card-advantage
   dropped, castability broke, a central theme lost its last copy, or the curve
   got heavier with no offsetting gain. It's a **soft** guard (intentional trades
   are fine) — but if it warns, re-read the cut from full text and justify the
   trade in the report, or reconsider the swap. A clean run prints "net
   improvement / no regressions."
7. For a *proposed* (not-yet-applied) add you're unsure about, `deck.py quality
   <id> --add "<name>"` warns if it's only a **tangential** fit.

## Stage 4 — Verify

8. **`make postedit` FIRST, then `python3 scripts/deck.py preflight <id>`.** postedit
   rebuilds the dashboard and runs the full gate (`check_all.py --cached`); preflight's
   own integrity line then REPLAYS that green run instead of a second ~40 s full run,
   and the commit tail's gate is the same run again. The cache keys on the whole
   working tree plus the date and never stores a failure, so any later edit (a prose fix
   from Stage 5, a wishlist row) simply forces one fresh run — correct, only slower, so
   make the deck and prose edits before this step when you can. preflight is legal +
   owned/buildable + castable + integrity in one block. A hard FAIL (illegal /
   uncastable / broken integrity) must be resolved before committing; unowned craft
   targets are WARN, not blockers, for a WIP deck.

## Stage 5 — Structured report

9. Report, scannably:
   - **Swaps applied:** each `−cut / +add` with the operative oracle clause of
     the cut quoted (grade-from-text) and the wildcard cost of any crafted add.
   - **Quality delta:** the F10 before/after — interaction / card-advantage /
     curve / central-theme changes; state "net improvement" or name each
     regression and why it's an acceptable trade.
   - **Wishlist / flex changes:** rows added or pruned, flex lines auto-retired.
   - **Tier:** run `python3 scripts/deck.py tier <id>` — it shows the claimed
     `#: tier:` against the tier its post-change metrics now support. If the letter
     no longer matches (the guard flags a mismatch, or the change plausibly moves
     it), **prompt the user to re-grade** against the CLAUDE.md rubric (e.g. "the
     metrics floor is now B — confirm and I'll update the header"). **Never
     auto-write a tier letter** — tier is a competitive judgment (design
     constraint).
   - **Tier rationale (mandatory, not optional):** run `python3 scripts/deck.py
     tier <id> --audit-rationale`. The guard above checks the LETTER; this checks
     the ARGUMENT — cards the prose cites that the swap just cut, and figures
     (interaction / card advantage / curve / protection) the swap just moved. A
     swap changes those numbers *by construction*, so the rationale goes stale on
     essentially every application of this skill, and nothing else in the pipeline
     reads it. **Fix the prose in the same commit as the swap** — updating a
     quoted figure to the live value is a factual correction, not a re-grade, so
     do it directly; only the tier LETTER needs the user. If a cut card is still
     cited, either rewrite the sentence or, when the rationale legitimately
     documents the cut, put the change-cue ADJACENT to the name ("X was CUT
     because …") so the audit reads it as history.
   - **Verification:** the preflight verdict.
   - **Arena block:** paste `python3 scripts/deck.py arena <id>` — the clean
     `Deck`-prefixed import block the user pastes into Arena on mobile (the raw
     file with `#` headers is useless to them).

## Stage 6 — Commit

Commit the deck file (+ any wishlist/library/gallery changes) per the shared
**verify + commit tail** in `docs/verify-commit-tail.md` verbatim: `check_all`
must pass first; the commit ends with the `Co-Authored-By:` / `Claude-Session:`
trailer and never contains the model ID; push to the working branch (restart from
`main` first if its PR is already merged).
