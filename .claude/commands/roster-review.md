Survey the whole collection — what to tune, what rotates, what drifted, what to craft.

This is the ROSTER loop. `/tune-deck` and `/apply-changes` cover one deck deeply;
nothing covered the question "across the whole roster, what should I work on?", so five
genuinely useful commands (`audit`, `rotation`, `brawl`, `verify`, `sync`) existed
and were only ever run when someone remembered them. `check_commands.py` now fails
the build if that happens again.

Everything here is READ-ONLY and offline except the optional repair in step 5.
Nothing is written without asking first.

## 1. Triage — which decks need attention

`python3 scripts/deck.py audit --flagged`

One line per deck: ownership drift, legality, castability, interaction count,
central themes, and a verdict of **★ TUNE** / **craft** / **review** / **ok**.

Read the verdicts as a SHORTLIST, not a grade:
- **★ TUNE** — a hard problem (illegal or genuinely uncastable card). Fix these.
- **craft** — the list is fine, you just don't own it all yet. Not a defect.
- **review** — a soft flag: an off-color ABILITY (`Na` in the Cast column) or thin
  interaction. Worth a look, not a verdict. A hybrid you pay on-color shows as `Ns`
  and deliberately never reaches this bucket.
- Add `--by-tier` to sort by competitive tier instead of verdict; ungraded decks sort
  last with `·` in the Tier column. **List the untiered decks** in the report — a deck
  with no letter is invisible to the tier guard (8 on 2026-12-02).
- Two report-only columns: **`Crv`** counts cards casting on curve below 50% by turn 4
  off a non-splash colour (`deck.py consistency <id>` explains each), and **`Pld`** counts
  recorded matches — a COUNT for "which decks are still untested", never a win rate.

### 1b. The integrity gate's roster sweeps

`python3 scripts/check_all.py` — read its **SOFT WARNINGS** block, which is a roster
pass the audit table does not repeat:
- a claimed tier two bands above its floor, or below it with no argument for that
  (the tier guard), and `#: tier:` prose citing a card or figure that has changed;
- `tier floor spread` (one band holding over 85% of the roster: re-derive the table,
  never a deck defect);
- `castability` (the same under-50% cards as `Crv`, named);
- `dead library search(es)` (a tutor whose resource the deck holds none of);
- `builder <slug>: N reason(s) name a card that entered or left a deck` — a Builder board
  graded against an older list; `python3 scripts/builder.py check <slug>` names them;
- owned counts as LOWER BOUNDS (the collection-freshness line, G-10).

### 1c. Per-deck model flags the audit does not carry

Two report-only flags print only per deck, so sweep them across the roster:
```
python3 -c "import sys; sys.path.insert(0,'scripts'); import deck as D; print('\n'.join(r['id'] for r in D.roster_decks()))" > /tmp/ids.txt
xargs -P 6 -I{} sh -c 'python3 scripts/deck.py stats {} 2>&1 | grep "thin interaction MIX" | sed "s/^/{}: /"' < /tmp/ids.txt
xargs -P 6 -I{} sh -c 'python3 scripts/deck.py targets {} 2>&1 | grep -E "CANNOT turn on|CONFLICT|⚠ thin" | sed "s/^/{}: /"' < /tmp/ids.txt
```
The first finds decks whose removal almost all answers creatures only (7 on 2026-12-02).
The second lists gated cards with too little behind them; the **casting payoff** rows
("instants + sorceries" / "noncreature spells", counted per 60) are the ones that most
often mean a real tune — deck 37a ran 16 noncreature-spell payoffs on 10 such spells.

### 1d. After a tooling change: re-score the roster

When `scripts/` changed what a model counts (a role pattern, the tier table, a tag rule),
the question "does any deck need re-evaluating" is answered by scoring every deck with
the OLD and NEW code against the SAME deck files, so every difference is the tooling's:
`git worktree add <scratch>/oldtool <commit before the change>`, copy `decks/` and the
four canonical CSVs into it, then run one script in each tree that prints each
`roster_decks()` id with `deck_quality_vector`'s interaction and card advantage and
`tier_band`, and diff the two. A moved floor against an unchanged claimed letter is the
re-grade list (`deck.py tier <id>` for each); remove the worktree afterwards
(`git worktree remove --force`). On 2026-12-02 this found 36 decks' counts changed and 2
floors moved, both already settled.

## 2. Rotation exposure — what leaves Standard next

`python3 scripts/deck.py rotation`

Cards that leave Standard, by STANDARD YEAR (the rotation the set belongs to, not
release + 3 — G-30), soonest first, plus the most-exposed decks. **100-card Brawl does
not rotate**, so those decks show nothing here; Standard Brawl rotates with Standard. Use it to decide what NOT to craft. If it prints a rebuild
prompt, the pool predates the `Released` column — run `/refresh` first.

## 3. Craft plan — where the wildcards go

`python3 scripts/deck.py wildcards --dedup`
`python3 scripts/wishlist.py --rank`

`wildcards` is the roster-wide "what finishes a deck" view. Run it **`--dedup`**
here: plain `wildcards` reports per deck, so a card three decks are short of
appears three times and nothing tells you that. `--dedup` is the cross-deck UNION
ranked by decks-served per copy, which is the question this section's heading
actually asks. Read the two columns as different things: **Decks** is how many
decks that one card unblocks (copies are fungible — a `Decks 3` card is one
craft serving all three simultaneously, never three crafts), while **Copies** is
what you must still craft — the most any *single* deck needs, minus what you
already own across every printing. Drop `--dedup` only when you want the per-deck
breakdown of a specific deck's gap.
Both views carry the `⚠rot` flag.

`--rank` is the value-per-wildcard ranking. **Do not ask for, or plan around, the
current wildcard balance** — the Player Profile puts balances out of scope unless Robin
raises them. If Robin does give a budget, `wishlist.py --budget "9M 10R 38U 48C"` is the
SPEND view and the only one that shows every check, including the `⚠rot` flag on a card
about to rotate.

**Lands need their own question**, since theme fit says nothing about them:
`python3 scripts/deck.py lands --decks <range> --craft 10` ranks the unowned lands by what they
add on top of the best plan from owned lands, and `python3 scripts/deck.py lands --all --owned`
lists the decks whose owned lands already hold an upgrade. Both take minutes and save as they
go; run them in the background, and rerun the same command to carry on after a stop.

## 4. Brawl conversions — cheap format wins

`python3 scripts/deck.py brawl`

Ranks every deck by distance to a legal Brawl conversion (duplicates to trim to
singleton, plus cards outside the best in-deck commander's color identity) and
names that commander. Decks that already have a `*-brawl` variant are marked.
Only worth acting on if you actually play Brawl — otherwise read and move on.

## 4b. Coverage — what does nothing on the roster play?

`python3 scripts/deck.py coverage` (100-card Brawl; `--format standard` for 60 cards)

Lists how many decks play each game plan, the colour combinations with no deck, then the play styles and tribes no deck plays,
with pool depth, owned count, the most copies any one deck holds and possible commanders.
Report the two or three gaps with the most owned cards, and read the commander's text
(`card.py`) before recommending one. A gap is an idea for `/draft-deck`, never a defect.

## 5. Arena drift — has the repo fallen behind?

The repo only updates when someone writes a deck file, so decks edited in the Arena
client silently diverge. Ask the user to paste an Arena export (one or many `Deck`
blocks), then:

`python3 scripts/deck.py verify <id>` — for a single deck you already identified
`python3 scripts/deck.py sync -` — for a multi-deck paste; auto-matches each block

`sync` is DRY-RUN by default. Report the diff and **ask before running `--apply`**,
which rewrites deck files (with a `.bak` and an INV-04 re-check). A block matching
two variants nearly equally is reported LOW CONFIDENCE and skipped — re-paste that
deck alone rather than forcing it, since rewriting the wrong sibling is the one
expensive mistake here.

If the user has no export handy, say so and skip this step rather than guessing.

**If `--apply` ran, this skill has WRITTEN deck files** — so it ends with the shared
**verify + commit tail** in `docs/verify-commit-tail.md` verbatim (`make postedit` for a
deck-file change, the CURRENT session's trailer, no model ID, the branch rule). The skill
said "nothing is written without asking first" and then had no commit step at all, so a
rewritten deck sat uncommitted in a dirty tree (BS8-25).

## Report

Finish with a short prioritized summary — the point of this command is to end with
a decision, not five tables:

1. **Act now** — any ★ TUNE deck, any deck that drifted from Arena, any tier-guard
   flag, and any deck with a row of thin casting payoffs (1c).
2. **Spend on** — the top few craft targets, with anything `⚠rot` called out as a
   wildcard that won't last.
3. **Watch** — decks with heavy rotation exposure this year or next.
4. **Ignore** — say plainly what came up clean, so the absence of a flag is on the
   record rather than assumed.

Then suggest the natural next step: `/tune-deck <id>` for the worst offender, or
`/add-wishlist` if the craft plan turned up gaps. Do not start tuning inside this
command — the roster pass picks the target, the deck pass does the work.
