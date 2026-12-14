# Tooling plan — findings surfaced 2026-12-09 → 12-14 (TEMPORARY)

**Status: Batches A–D DONE 2026-12-14** (blocks `.cycle/blocks/11-tooling-plan-dec-A-broad-implement.md`, `-B-`, `-C-`, `-D-`; D's fold of the due docs is a separate pass; A's three mass-removal holes fixed the same day). Batch E not started. Delete this file once every batch has
landed. The record is then `.cycle/blocks/`, one block per batch, not this file (CLAUDE.md
on `docs/tooling-improvement-plan.md`: a finished plan left in place reads as live).

Each finding below says what happened, **why it can happen again** (the root cause, not the
instance), the fix for now, and the **prevention**: a gate or test that would have fired on
the original incident. The project's rule for a prevention is that it is shown failing first
(the incident reproduced) and then passing. A fix with no prevention is half done.

Order: A → B → C → D, then E only if its measurement clears the bar. A batch is one
`/broad-implement`-sized change with its own block.

---

## Batch A — classifier hole, and a cut planner that trusted it (finding #1)

**What happened.** Moonlight Hunt ("Choose target creature you don't control. Each creature
you control that's a Wolf or a Werewolf deals damage equal to its power to that creature")
scores ZERO roles. `tier 115 --to A` then proposed it as the CUT paired with an interaction
ADD: a plan to close an interaction gap that removed an uncounted interaction card.

**Root cause, two layers.**
1. *The pattern.* `_ROLE_PATTERNS` has an anaphor pattern for "choose target creature …
   deals N damage to that creature" (Trial of Agony) but only for a FIXED number. Its
   scaling twin ("deals damage equal to … to that creature") was never written. This is
   G-67's family-disagreement shape: two members of one family, one covered.
2. *The baseline mutes the hole.* `scripts/role_baseline.txt` holds 634 acknowledged
   zero-role cards (19% of roster cards). Moonlight Hunt is line 363. Once a card is in the
   baseline nothing ever looks at it again, so "acknowledged" has come to mean "forgotten".
   The baseline header itself says "some are classifier holes nobody has triaged yet".
3. *The planner.* `tier --to`'s cut picker (`_weakest_cut`) ranks a zero-role card as the
   weakest, which is exactly backwards when `stats` is already printing "(classifier found
   no role for … Moonlight Hunt — read if grading)". Two surfaces in one tool disagree.

**Fix now.**
- Add the scaling anaphor pattern beside the fixed one, with the same two guards
  (`choose … target creature` upstream; `(?!'s)` against "that creature's controller").
  Measure on the whole pool before and after; per K-12, diff the roster and report tier
  floors moved.

**Prevention.**
- **Anaphor parity test** (tests/): every damage pattern that has a `to target` form and a
  `that creature` form must cover both the fixed and the scaling size. It is the
  family-disagreement check G-67 asks for, written as a test so the next family member
  added cannot skip its twin.
- **Planner guard**: `tier --to` and `cuts`' auto-pairing must not offer, as the cut for an
  interaction add, a card that is (a) a zero-role noncreature spell or (b) in the deck's
  "Possible UNDER-COUNT" list. Print it instead with the reason: "not offered: possibly
  uncounted interaction". The test reproduces deck 115 as it was on 2026-12-14.
- **Baseline triage pass, made routine.** Add `check_roles.py --suspects`: baseline cards
  whose text carries a removal/draw/counter SHAPE (target creature you don't control,
  destroy, exile target, counter target, draw) and still score nothing. Run it in
  `make postedit` as a printed count (soft, never gating), so "acknowledged" stops meaning
  "never re-read". First run's list is triaged by hand in this batch.

**Done when:** Moonlight Hunt reads as removal; the deck-115 replay offers no Moonlight
Hunt cut; `--suspects` exists with its first list triaged; the roster diff is recorded.

---

## Batch B — the Builder's bookkeeping (findings #4 and #6)

### B1. Board writes need versions the dump does not carry (finding #4)

**What happened.** Two ArtifactData batches failed this week: an `update` of an existing
record without `if_version` is refused.

**Root cause.** `builder.py db_versions()` reads versions from a dump with wrapped records
(`{id, version, data}`). The dump we actually make, ArtifactData `list` with `out_dir`,
writes BARE records (`{card, note, picks, sug}`), so it finds no versions and the emitted
ops silently omit `if_version`. The code handles a format the workflow does not produce,
and nothing tells you so until the write fails.

**Fix.** First establish where the version lives in what the `list` call returns (the tool
result, or a sidecar it writes). Then either capture it into the dump, or have `suggest` and
`apply` take a `--versions` file built from that result.

**Prevention.** `suggest` and `apply --apply` **refuse to emit** an `update` for a record that
exists in the dump without a version. They print "re-dump with versions" instead, so the
failure happens offline, before the write, with a fix in the message. Test: a bare dump
must make `suggest` exit non-zero for an existing card and succeed for a new one (`set`).

### B2. Stale-reason warnings that no one can act on (finding #6)

**What happened.** `check_all` prints 17 builder lines, 690 stale reasons in all, 394 of
them on one board (sultai). A warning that never shrinks is skipped, which is the G-07
saturation shape. Two other standing warnings have the same shape:
- **5 dead library searches**, all the accepted cases G-75 itself names (Hobbit Hole's
  Halflingcycling, The Masters of Evil's Plan search). Their remedy text reads "or accept
  it", and there is no way to record that.
- **2,593 `.bak` files** on disk, 2,179 of them under `builds/` (626 in `builds/omo` alone),
  because every `place` / `reason` / `verdict` call makes one. They are gitignored, so this
  costs disk and listing noise rather than repo size, but nothing ever prunes them.

**Root cause.** A board has no lifecycle. It is created, worked, and then left in place with
no "done" state, so every later deck edit keeps aging its reasons. Same for an accepted
standing warning: there is no record of the acceptance, so it fires forever.

**Fix.**
- `build.json` gains a `status` (`open` / `closed`); `builder.py close <slug>` sets it. A
  closed board is skipped by the stale-reason sweep and still renders. Close the boards
  whose deck has been tuned past them (owner confirms the list).
- The sweep prints ONE line: total, board count, and the top three boards, not one line per
  board.
- Dead-search sweep: skip a search that is a discard-from-hand rider (typecycling, "Discard
  this card: Search") on a card that has another function. That rule comes from G-75's own
  text, so it is a narrowing with a written basis, not a judgement call. Measure first: the
  expected result is 5 → 0 with no real hit lost.
- Bulk Builder writes (`reason --file`, `verdict --file`, `place` in a loop) take one backup
  per command, not per card. `lib` gains a retention helper (keep the newest N backups per
  target, default 20), called by Builder writes only. The canonical CSVs keep every backup,
  as now.

**Prevention.** A test that a closed board produces no sweep line, and that a bulk
`reason --file` of 30 cards leaves exactly one new `.bak`.

---

## Batch C — a stale pool that answers "not found" (finding #3)

**What happened.** Baloth Prime is on Arena but was not in `card-pool.csv`, because the
pool built 2026-12-01 was being reused (G-18's one-week freshness). `resolve` printed
`⚠ not found` and the card read as nonexistent until `make refresh REFETCH=1`.

**Root cause.** "Not in the pool" and "not on Arena" print the same message. The pool is a
snapshot, and the refresh's freshness reuse is right for its cost but wrong when the
question is a card released since the last build.

**Fix.** Where a typed name fails against the pool (`deck.py resolve`, `screen`,
`wishlist.py --add`, `card.py`), make one `scryfall.py` named lookup restricted to Arena.
If it exists: print "on Arena but not in the pool (built YYYY-MM-DD) — run `make refresh
REFETCH=1`". If Scryfall is unreachable: say "not in the pool; could not check Scryfall"
rather than "not found". Offline behaviour otherwise unchanged.

**Prevention.** A test with a stubbed Scryfall client: a name present upstream and absent
from the pool yields the refetch message, never the bare "not found". And a check after a
refetch that the pool's row count did not FALL (G-79's Cloudflare-cache case, which today
is caught only by reading the count by eye).

---

## Batch D — working docs with no terminal step (finding #5)

**What happened.** 34 `.cycle/*-analysis.md` docs are on disk. 18 say DRAFTED and 7 more say applied or
all batches done, and some status lines are wrong (calix still says IN PROGRESS; deck 117 exists).
CLAUDE.md's hand-written list of live docs no longer matches the folder, and
`.cycle/NEXT-SESSION.md` has grown to 1,229 lines, the shape STATE.md reached before the
2026-09-08 split.

**Root cause.** The fold-and-delete step lives only in prose (`/pile-analysis` Stage 6.3),
nothing checks it, and the status line is free text, so a tool cannot tell a live doc from a
finished one. The CLAUDE.md list is a second, hand-kept copy of what `ls` already knows.

**Fix.**
- A **machine-readable first line** in every working doc:
  `Status: <OPEN|DRAFTED|AWAITING-OWNER|DONE> deck=<id>[,<id>] since=<date>`.
  Migrate the 34 docs.
- **`python3 scripts/cycle_docs.py`**: lists working docs by state and age, and the deck each
  one names. CLAUDE.md's "Session state" paragraph points at this command instead of
  carrying the list.
- **A soft `check_all` line**: "N working docs DRAFTED/DONE for more than 14 days — fold
  their findings into `#: notes:` and delete". This is the gate that would have fired.
- **Fold the finished ones now**, one commit per deck, with the owner confirming which
  boards/docs are closed (pairs with B2's `close`).
- NEXT-SESSION.md: split dated history out to HISTORY.md the way STATE.md was, keeping a
  short current section. `check_docs` gains a size check on it (soft) so the regrowth is
  seen.

**Prevention.** The status-line format is checked by `check_docs` (an unparseable status is a
soft warning), so a doc cannot silently drop out of the sweep.

---

## Batch E — a card that blocks your own engine (finding #2) — MEASURE FIRST

**What happened.** Kira, Great Glass-Spinner ("Creatures you control have 'Whenever this
creature becomes the target of a spell or ability for the first time each turn, counter
that spell or ability'") countered Omo's own everything-counter trigger. Found in play.

**Why this is last and conditional.** G-42 records two engine-conflict flags that were
measured and declined (≤14% and ~5% precision). This one has a narrower shape, so it may
clear the bar where those did not, but that is a hypothesis.

**Proposed shape.** One side: cards that counter or tax targeting of YOUR OWN permanents
regardless of who targets (Kira's template, and similar). Other side: the deck's own cards
whose triggers target "target creature you control" or "up to one target creature". Flag on
single-card surfaces only (`screen`, `swap` preview, `suggest-homes`), never a ranking or
score (G-40: re-measure at each caller).

**Pre-registered bar.** Sweep the pool for the first side and the roster for pairs. Build it
only if precision on a hand-read sample is at least 50% AND it catches deck 115's Kira. If
it fails either, record the numbers in G-42 as a third declined flag and stop.

**Measurement (2026-12-14).** Side one (cards that block or punish targeting by their OWN
controller) is tiny on Arena: across the 16,461-card pool only Kira, Great Glass-Spinner,
Greater Auramancy (shroud on your enchantments and enchanted creatures) and Phantasmal Image /
Shieldback (sacrificed when targeted) qualify; Treacherous Blessing and Helix Pinnacle are self-only,
and Frost Titan, Diffusion Sliver, Reidane and Species 8472 read an OPPONENT's targeting only
(each read by hand). Roster today: 0 decks run any of them; the one case ever is deck 115's Kira
(cut 2026-12-14). Side two (own targeting: equipment, auras, pumps, "target creature you control")
is near-universal: 154 of 156 decks, median 5, p90 14, deck 115 13. Against the bar: 1 of 1
precise and it catches Kira, so it clears on paper, at n=1 over a two-card family; and since side
two is near-universal a flag fires on essentially any deck adding one — it would restate the
card's own text with a count. Owner's call: build the narrow add-time disclosure, or record it in
G-42 as a third declined flag.

---

## Not in this plan

- **The 46 low-castability cards** (finding 10) are per-deck tuning, not tooling.
- **Builder `.bak` retention for canonical files** stays as is: every backup of
  card-library.csv / deck files is kept, as G-15 and the revert path rely on them.
