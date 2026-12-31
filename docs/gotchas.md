# Gotchas — the long form

The evidence behind every rule in CLAUDE.md's **Common Gotchas** and **Known Issues**.

CLAUDE.md is auto-loaded by every session, so it carries the operative rule and any
still-live residual; the reasoning, the measurements and the incident that produced each
rule live here, one anchor away. **Nothing was deleted in the split** — every section
below is the original text, moved verbatim.

Read this when you need to know *why* a rule exists, when a rule looks arbitrary and you
are tempted to simplify it, or when you are working directly on the subsystem it governs.
The history is why the rules are trusted: several of them look like over-engineering
until you read the bug that produced them.

`scripts/check_docs.py` gates the link in both directions — a CLAUDE.md anchor with no
section here, or a section here nothing points at, fails the build.


---

# Common Gotchas


## [G-01] Inspect one card with `card.py <name>`, never a truncated slice

**Inspect one card with `card.py <name>`, never a truncated slice.** `scripts/card.py
"<name>"` (substring/fuzzy match) prints a card's **complete, untruncated oracle
text** plus mana cost, **format legality**, owned quantity, rarity/wildcard, and
which decks run it — all in one place. It exists to stop two recurring mistakes:
(1) grading a card from a *sliced* read (piping `query.py --full` through `head`
hid Morningtide's Light's "prevent all damage" clause and mis-graded the cut), and
(2) recommending a craft without a **legality check** (Champion of Rhonas / Chord
of Calling read as green cheat enablers but are Historic-only, not Standard;
Heartfire Hero likewise). Before grading or recommending ANY card in chat, run
`card.py` — the pool's `Legalities` column is authoritative, so "it's in the pool"
is NOT "it's Standard-legal." **In code, never slice a card's text to
grade/classify/rank it** — the rule holds today because every evaluator reads a
whole `Card Text` cell off `load_card_data()` (library→pool) or a pool row, and
truncation appears only in DISPLAY (a first-line preview in a filler list).
`load_card_data()` is the ONE name→card accessor; a `lib.full_card_text()` was once
added as a dedicated funnel but never acquired a caller (every evaluator already
holds a carddata dict, and a second cache of the same column is worse than one), so
it was removed rather than left as dead code the docs pointed at (broad-scan F-07).
Note `load_card_data` resolves library-first, so a library row with BLANK text would
shadow a populated pool row — harmless today (all 6 blank-text rows are genuinely
vanilla in both files) but the thing to check if an evaluator ever reads a card as
text-less.

### Its key convention is not the CSV convention, and the mismatch fails silently (2026-08)

Every CSV reader in this repo keys on the **exact card name** and exposes the CSV's own
column names (`Card Name`, `Card Text`, `Mana Cost`). `load_card_data()` does neither:

- keys are **lowercased** — `cd["joo dee, one of many"]`, not `cd["Joo Dee, One of Many"]`
- the oracle field is **`text`**, not `Card Text`; the others are `name`, `type`, `colors`,
  `power`, `toughness`

So the natural sweep — `(cd.get(name) or {}).get("Card Text")` — matches **nothing**, for
**every** card, and returns an empty string rather than raising. Written ad hoc during the
deck 52 pass to count scry/surveil sources, it reported **0 sources for all three decks**
and looked like a clean result. It was only caught because the author happened to know Joo
Dee surveils.

**This is the K-13 shape one layer down.** K-13 says a zero-result *search* is an unverified
search, not a fact about the format. This says a zero-result *accessor sweep* is not a fact
about the deck. Both fail the same way: a false negative arrives formatted exactly like an
answer. When an ad-hoc sweep returns zero, spot-check one card you KNOW should match before
believing it.


**The 2026-08 variant came from the INSIDE: `card.py` piped through `sed -n '1,14p'`.**
The command exists so a grader sees the whole card, and its output was truncated by the
grader's own shell pipe — repeatedly, in the same sessions where cards were being graded
from labels (Ouroboroid, Dollmaker's Shop, Crystal Barricade, all corrected by the user).
No tool can stop its caller truncating stdout; what it CAN do is make the truncation
visible, so `card.py` now ends every printout with `━━ end · <name> ━━`. An output without
the closing bar was cut short — treat it as an unread card. The general rule: on a verdict
surface, evidence must be opt-OUT, never opt-in; the same session found `screen`'s oracle
text sitting behind a `--full` flag that no skill and no session had ever passed.

## [G-02] A split / Room / Adventure card's stored cost covers BOTH halves — read the FRONT face

**A split / Room / Adventure card's stored cost covers BOTH halves — read the FRONT
face.** Scryfall joins them with `" // "` (Funeral Room is `{2}{B} // {6}{B}{B}`), and
you never pay both, so reading the merged string over-counts pips for all 292 such
cards in the pool and 15 across the roster. Worse, a split/Room card's *rules* mana
value is the COMBINED total — which is correct and useless: Funeral Room came through
at **MV 11**, inflating deck 42a's curve and making `consistency` read it as a
`{B}{B}{B}` turn-5 play when the door that deck casts is `{2}{B}`, one black pip on
turn 3. **`lib.front_face_cost()`** takes the castable half and **`lib.mana_value()`**
computes MV from one face; `parse_pips` reads the front face and `load_mana`
recomputes MV whenever the cost contains `" // "`. FRONT is the convention, matching
`owned_qty`'s DFC rule — the creature on an Adventure card, the cheap door on a Room —
and Adventure cards already stored the front-face value, so recomputing AGREES with
them and only corrects the split/Room shape. Roster diff when this landed: 18 of 59
decks changed, **every one downward**. Residual 1: a deck that plays a split card mainly
for its BACK half reads cheaper than it plays; grade that from the printed card.

**Residual 2, found while building deck 51 and worse because it sits on the surface a
session is TOLD to trust.** `card.py` prints the mana value stored in `card-mana.csv`,
which for a two-half card is the COMBINED total — so a Room reads far MORE expensive than
it plays, the opposite direction from residual 1. Mirror Room // Fractured Realm displays
`{2}{U} // {5}{U}{U} (MV 10)`, and it was very nearly filed as an unbuildable ten-drop; it
is a `{2}{U}` THREE-DROP whose back door unlocks separately for `{5}{U}{U}`, and you never
pay ten. The analysis paths are all correct — `deck.py stats 51` counts it at MV 3, and
`consistency` prices it off the front face — so the *inspection* surface and the *analysis*
surface disagree about the same card. G-01 tells a session to run `card.py` before grading
anything, which is exactly when this misleads. **Read the printed COST, not the MV,
whenever a name contains `" // "`.** The narrow code fix would be for `card.py` to render
`mana_value(front_face_cost(cost))` and show the combined total only as an aside; until
that lands the rule above is the mitigation.

**Residual 3, closed 2026-09-15, and it is the SAME SHAPE A THIRD TIME: a recompute from
the raw cost.** Residual 2 was `card.py` reading the stored combined MV; this one is two
functions in `deck.py` recomputing MV from `entry[0]` when `load_mana` had already put the
correct, front-faced number in `entry[1]` beside it. `effective_avg_mv` did
`pmv = mana_value(entry[0])`, so the **printed** figure it reports — the one `stats` and
`tier` render in the same block as the vector's `avg_mv` — summed both halves of every
split / Room / Adventure cost. `cheat_cost_cards` did the same in `printed_mv`.

Measured at the fix: **616 of the `card-mana.csv` rows carry a `//` cost and all 616
disagree between the stored MV and `mana_value(raw)`; 27 of 112 decks printed a wrong
figure, by up to +0.45** (deck 23 read 3.78 against a live 3.33, 51a 3.61 against 3.22,
69a 4.29 against 4.00). `cheat_cost_cards` was LATENT rather than live — **0** of those
616 rows also carries warp / plot / foretell, so no verdict flipped — and it was fixed
anyway, because the comparison it performs is a mana-value test and a combined total would
admit a card whose alternative cost is not actually cheaper the moment such a printing
exists. After the fix, 0 of 112 decks disagree and `cheat_cost_cards`' output is byte-identical
on all 112.

**Why nothing caught it for the function's whole life.** Both figures are report-only by
the G-60 discipline (`tier_band` and `deck_quality_vector` never read them), so no tier
floor moved, no invariant broke and no gate had anything to fire on — the number was simply
wrong, in print, on a quarter of the roster. It surfaced only because an Adventure card
(Thranduil, Sindarin Liege // Silvan Rally, `{2}{G/U}{G/U} // {1}{G/U}{G/U}`, front face 4
and combined 7) entered deck 50a during a tune and made `tier` print "effective avg MV 4.15
(printed 4.18)" directly beneath a vector reading 4.09.

**The transferable half, and the thing that makes this rule's wording load-bearing.**
CLAUDE.md had said "Use `lib.front_face_cost()` / `lib.mana_value()`", which reads as *either
of these is safe*. `mana_value` sums whatever it is handed; its own docstring already said
to pass one face. The safe call is `mana_value(front_face_cost(c))`, and better still is not
to recompute at all — **`load_mana` did the front-facing once, so `entry[1]` is the answer
and `entry[0]` is raw input.** `deck_shape`, `deck_needs` and every other consumer read
`entry[1]`; these two were the outliers. The fix reads `entry[1]` in both, which makes them
agree with the vector by CONSTRUCTION rather than by two implementations happening to match
— the G-70 rule one file over.

**Gated now by `check_agreement`'s ninth pair, `_agree_avg_mv`** (QUESTION: what is this
deck's printed average mana value? A = `deck_quality_vector`'s `avg_mv`; B =
`effective_avg_mv`'s printed element), which sweeps the live roster and additionally runs a
synthetic split-cost control with the raw-cost recompute as the deliberately wrong
implementation — since whether the roster happens to hold a `//` card in a deck that also
prints an effective figure is an accident of the current lists. Watched it fail in both
halves before the fix was restored. `tests/test_deck_models.py` pins the behaviour on both
functions, each mutation-tested against the old code.

**Later development: MODAL double-faced cards now store both costs the same way.** A
modal DFC is castable as either face, so it belongs in the same `A // B` convention, and
`build_mana` used to keep only the front — see G-63 for the incident and the wider class.
Two things follow for this rule. Every reader here is unaffected, because they all take
the head of the string via `front_face_cost` and that is still the front face. And a modal
DFC does NOT hit residual 2 above: Scryfall's `cmc` for one is the FRONT face's value
(Bruce Banner is MV 1, not MV 6), so `card.py` prints `{U} // {2}{R}{R}{G}{G} (MV 1)` —
correct on both halves. The combined-MV trap is specific to split and Room cards.


## [G-03] Don't judge a card by printed mana value or a single subtype

**Don't judge a card by printed mana value or a single subtype.** `deck.py
stats` flags cost flexibility (`◊` cheaper / `△` added cost), buckets spells
into functional roles (removal / card advantage / ramp / …, heuristic from
oracle text), and `deck.py tribes` reads oracle text for cross-type synergies
(e.g. a Serpent feeding a Leviathan payoff). `deck.py mana` / `check` also run
a castability lint against the deck's declared `#: colors:`. Read the card text
(stored in the CSV) for real evaluation.


## [G-04] A `#~` flex line rots SILENTLY — `deck.flex_staleness()` is the check

**A `#~` flex line rots SILENTLY — `deck.flex_staleness()` is the check.**
`swap --apply` retires only the lines invalidated by the swap it is PERFORMING, and
`--audit-rationale` reads `#: tier:` / `#: archetype:` prose and never the flex block,
so a line can sit for rounds proposing a cut that already happened. Surfaced by
`deck.py flex <id>` and as a soft `check_all` warning; it found FIVE on its first run
(decks 6, 7, 9 and 38a ×2). Note two of those were **obsolete rather than mis-aimed** —
38a's "add a 2nd protection piece" was written when protection was thin and `stats` now
counts six — so the fix is sometimes to RETIRE the line, not retarget it. Advisory: a
flex line is a human note, so this never edits one.

**BOTH HALVES OF THE LINE ROT, and only one was checked (fixed 2026-08-11).** A `#~`
line is `-Out card | +In card | reason`, and `flex_staleness` only ever verified the
`-Out`. Deck 28 carried `-Triumphant Chomp | +Bushwhack` while Bushwhack was already in
the maindeck — a line proposing an add the deck runs — and `deck.py flex` printed it
without comment. The gap had been written down as a RULE rather than noticed as a bug:
the function's own docstring said "a line with no `-Out` (a pure note, or an add-only
suggestion) is never stale — there is nothing to check it against." There is, namely
whether the deck already runs the `+In`. First roster sweep found **8, of which 7 were
real**; the one false positive was deck 51's `-Krang, Utrom Warlord | +Island | THE 25TH
LAND`, and it produced the exemption: basics are unlimited in Arena, so `+Island` against
a deck already running Islands proposes one more land, not a duplicate. A pure NOTE (no
`-Out` and no `+In`) really does have nothing to check against and is still never stale.

**FIGURES IN `#~ note:` PROSE ARE CHECKED TOO** (`note_figure_staleness`, 2026-08-11),
and the asymmetry with card names is the whole design. The card half was measured first
and DECLINED: 252 absent-card citations across 51 decks of 537 note lines, because a
build log discussing cards the deck does NOT run is correct by construction — the same
reasoning G-27 uses to keep `#: notes:` out of the staleness scan. A bare present-tense
FIGURE is a different object: it is a claim about the CURRENT list wherever it is
written, and deck 50's parked-suggestion note argued from "this deck's whole advantage is
a 3.11 curve with 21 early drops" against a live 3.31 / 16. Funnel: **47 raw matches → 9
reported, 8 genuinely stale.** Most of the suppression was already there (arrow/delta,
quoted spans, cross-deck ids and names, population subjects); three rules were added.

Two of the three are SHARED with the `#: tier:` scan, because the trap is in the figure
PATTERNS both use, and neither had a live instance in tier prose to expose it:

- **A percentage is not an average mana value.** "cast-on-curve 76.7%" matches
  `curve (\d+\.\d+)` and was reported as a 76.7 avg MV, twice, in deck 28's notes.
- **A "draw N" count is not a card-advantage figure.** "sac->draw 2 card advantage"
  matches `(\d+) card[- ]adv`; the 2 belongs to "draw" and the adjacency is a coincidence.

The third is deliberately NOT shared. `_FIGURE_PAST` constrains its cue to 24 characters
before the figure, which is right for `#: tier:` prose (a claim, where history is the
exception) and wrong for a build log (history-dense by construction): deck 50a's "it read
avg MV 4.18 with SEVEN early drops and interaction 4" sits the cue ~48 characters from
the figure it governs. Widening the shared window would loosen every other suppression —
`_figure_is_history`'s own comment says so — so the note scan re-reads the SAME cues
CLAUSE-scoped instead. That preserves the distinction that decided two live cases:
`\bread\b` does not match "reads", so 50a's past "it read" is suppressed while deck 31's
live "role_tally still reads card-adv 1" is still reported.

**Residual, kept rather than papered over with a one-instance cue:** a figure describing
a HYPOTHETICAL configuration reads as a live claim. Deck 26's "the best curve of the
three pass-3 alternatives (avg MV 3.61, early drops 11)" was 1 of the 9 — that number was
true of an option, not of the deck. The fix for that shape is what the warning already
advises: mark it as history.


## [G-05] A swap inherits the cut card's `# section` comment

**A swap inherits the cut card's `# section` comment.** The add takes the cut's line
slot, so it lands under whatever header preceded it — which is how a counter battery
(Broodguard Elite) ended up filed under `# Card advantage`, the section Kiora had
occupied. Harmless to the tooling, but the file then lies to the next reader, and these
files are read far more often than they're parsed. `swap --apply` now warns via
`section_mismatch`. Only UNAMBIGUOUS headers are checked — "Counter DOUBLERS" means
+1/+1 counters, not counterspells, and "Threats"/"Payoff"/"Creatures" are too broad to
contradict — and a card the classifier gave NO role gets softer "verify" wording rather
than a mismatch claim, since a no-role read usually means a lexicon gap, not a weak card.
Advisory: it never moves the line, because that's a human editorial call.

**2026-10-20 (Brawl tooling Batch 7) — AUTOMATIC on a TYPE misfit, by the owner's call.**
The 84–86 Brawl builds kept landing a land in a spells section on a land-for-spell swap,
and the only repair was a second command. `auto_section` now moves the line, verbatim and
in the same write, when the inherited header makes a TYPE claim the card fails (Lands /
Nonland / Creatures / Noncreature / Planeswalkers) and exactly one other typed header fits.
A LAND outside any land header goes to the deck's one land header, however the inherited
header reads, because a role header like `# Ramp` also "fits" a land by role. A ROLE misfit
stays a warning with candidates: the role classifier is K-12's heuristic, and a person may
file protection under "Interaction" on purpose. `section_fit` is the one verdict behind both
the warning and the move (G-40).
Two measurements decided the shape, both replays over the roster's 5,439 existing card
placements, which a person filed and which are therefore mostly right:
- **Header text is prose.** Reading a type or role word anywhere in it flagged 260
  placements, most of them the header's DESCRIPTION ("# Lands-from-graveyard engine",
  "# Interaction / tricks", "# Planeswalkers and support"). So only the HEAD claims: the
  text before a dash, paren or colon, every `/ + , & and` piece a known label. That
  flags 57: 13 type misfits, every one a real misfile, plus 44 role misfits.
- **Most headers WRAP onto several `#` lines.** Read line by line, a land sat "under" its
  own header's second line, and the first replay planned to move **73** lands out of the
  section they were already in. Adjacent comment lines are now one header, named by the
  first line. That also fixed a latent `move --section` bug: a needle could match a
  continuation line and insert the card mid-header.

The final replay moves **4** lines, all objectively misfiled: 35a's two lands under a
spells header and 37a's two creatures under `# Noncreature`. They were left for the owner.


## [G-06] Previewing and applying swaps

**Previewing and applying swaps.** `deck.py swap <id> --cut A --add B` shows a
swap's before/after deltas plus the **full oracle text of BOTH the cut and add
cards** (not just the type line) — so a later ability can't hide behind a
truncated read (this is how M.O.D.O.K.'s board-wide −1/−1 and Momo's modal
leaves-play trigger got missed when grading cuts from a sliced text field).
**Always grade a cut from full oracle text — the `swap` preview or the text
block `cuts` now prints — never from a role/fit label or a `Card Text[:N]`
slice.** **And grade the text against THIS deck's engine, not the card in the
abstract:** a cost or effect that reads as a downside in isolation is often an
*upside* in the matching deck — a "sacrifice an artifact / creature" cost is
cheap and *triggers your payoffs* in a Food/aristocrats deck (Deadly Precision
in deck 21), "attacks alone" can be a finisher while your other creatures hold
back to block (Team Avatar), a kicker unlocks a mode the base card hides (Divine
Resilience → mass indestructible), and a symmetric board wipe is a *reset the
reanimator rebuilds from* (Villainous Wrath / Rise of Sozin). Ask "what does
this do *here*" before calling it weak — repeated mis-grades this session traced
to judging cards in isolation. `--apply` writes with a `.bak` and an INV-04
re-check; if the add card is already in the deck it bumps that line rather than
adding a second line for the same card, and it **auto-retires `#~` flex lines
made stale by the swap** (a line proposing the card you just maindecked, or
cutting a card you just removed) — replacing the first with an `applied` note.
`deck.py apply-flex <id> <n>` promotes a `#~` flex line into the 60. Both
default to a dry run.

**The identity gate and `--undo` (2026-10-20, tooling batches 2–3).** Leonardo, the Balance has a
`{W}{U}{B}{R}{G}` activated ability, so black is in its colour identity, and `swap --apply` wrote it into
the G/R/U/W Fantastic Four Brawl deck (86) without a word; only `preflight` caught it, after the write.
`_do_swap` now takes the same `commander_identity_lock` and the same `card_colors(colors) <= lock` test
`legality_report` uses, so `swap` and `legal` cannot disagree: a `⛔ identity` line in the preview, and a
refusal on `--apply` that happens before the ledger row and before any write (owner's call: refuse and
warn, no `--force`). Measured before it landed: 8 commander-format decks, all 8 locks placeable, 0 holding
an off-identity card — the gate cannot trap an existing deck. The round trip that followed (Leonardo in,
then back out) left two ledger rows to prune by hand, which is what `swap <id> --undo` exists for: it
re-applies the ledger's last cut/add to the newest backup, requires that to equal the current file as a
multiset of lines (so `--section` and a `move` of the added card pass), restores the backup byte-for-byte
through `_safe_write_lines`, and drops the row. It refuses after any other edit — including a `move` of an
UNRELATED card, which restoring would have silently reverted (found in review, closed before commit).

**`swap --package` (2026-10-20, tooling batch 4).** Every multi-swap proposal in the decks 84–86 builds was
previewed with a hand-rolled scratch simulator, which crashed with a bare IndexError on a misspelled cut.
`swap <id> --package "cut=add" …` applies the pairs IN ORDER with the same `_swap_edit_lines` an applied swap
uses, grades a temp copy with `deck_quality_vector` (the `_quality_vector_at` pattern), runs one
`legality_report`, and prints per pair the identity verdict `--apply` would give and the section advisory. It
writes nothing and records no ledger row. A test pins that its printed figures equal the vector of the same
pairs actually applied.


## [G-07] Triage the roster before full-tuning it

**Triage the roster before full-tuning it.** `deck.py audit` is the cheap,
offline funnel that answers "which decks actually need a tune" so you don't run
the expensive `/tune-deck` text-read on all 30+ decks. One line per deck reusing
the same primitives the single-deck commands do — ownership drift (`check`),
construction legality (`legal`), color strays (`mana`/`check` castability),
interaction count and central-theme count (`stats`) — labelled **★ TUNE** (hard:
illegal / uncastable), **craft** (unbuilt), **review** (soft: an off-color ABILITY
or thin interaction), or **ok**. `--flagged` drops the ok rows. Each deck also
carries a competitive **`Tier`** (S/A/B/C/D win-capability) read from its `#:
tier:` header — shown as a column and sortable with `deck.py audit --by-tier`
(and a color-coded pill on the dashboard). The dashboard opens
with the same scorecard as a sortable **Roster-triage** table (both render from a
shared `audit_deck()` scorer, so CLI and page can't drift). It's a SHORTLIST
SIGNAL like `suggest`/`cuts`: a flag says "look here," then grade the flagged deck
from `deck.py text` + `/tune-deck` — a review/ok label is not a verdict on the
deck. (A stale `#: colors:` header inflates the `Cast` column — a deck whose header is
narrower than the colors it actually casts shows spurious "uncastable" rows; fixing the
header to the deck's real castable colors clears it, same as it does for `mana`/`check`.)
**The `review` verdict counts only an off-color ABILITY, never a hybrid you pay
on-color** — `_castability` returns `off_ability` as a subset of `off_identity`, and
`audit_deck` reads the subset. Counting every identity stray had saturated the flag:
it fired on 22 of 63 decks, and on ALL 26 flagged decks every flagged card's strict
pips were inside the declared colors, i.e. a measured 0% actionable rate (broad-scan
F-03). Knight's Edge is mono-W and runs two R/W hybrids that are simply white cards
there; Super-Skrull casts for `{1}{B}{B}{B}` but its `{4}{R}` ability is dead in a
deck with no red, and only the second is worth a look. Roster impact: review 22 → 6,
ok 22 → 38. Nothing became invisible — the `Cast` column still shows every stray as
`Ns` (matching `deck.py mana`) and marks the actionable subset `Na`, so the column
says WHY a deck did or didn't reach the verdict. Same saturation shape as audit F-04's
`Decks` column: a flag that always fires reads as working.

**The `Pld` column — the first outcome data on a structural surface, and it is kept
report-only on purpose.** `matches.csv` finally holds real games, and the question it can
support at n=9 is not "which deck wins" but "which decks have never been tested" — 34
decks carry a provisional tier promising a re-grade *after real games*, and this column
says which ones are still waiting. So it is a COUNT, deliberately not a W-L: `--report`
already refuses a percentage below 20 matches, and a `2-2` sitting in a skimmable triage
table is exactly the invitation that refusal exists to decline. Four design rules, each
mutation-tested:

* **It never reaches the verdict.** `played` is added to the returned dict BELOW the
  verdict computation, which does not read it; a test grades the same deck with `{}`,
  `{id: 1}` and `{id: 999}` and asserts every other field is identical. Letting 2 games
  re-sort a roster triage is the failure `_MIN_SAMPLE` exists to prevent, and the same
  reason the protection axis (G-25) and the X-cost advisory (G-60) are kept out of
  `tier_band`.
* **The `played` kwarg is OPTIONAL.** `matches.csv` is deliberately not an invariant, and
  `build_dashboard.py` calls `audit_deck` with explicit kwargs — a required parameter
  would have broken the dashboard build. The loader degrades to `{}` on any failure, and
  that path needed its own test: the ABSENT-file case never reaches the handler (
  `load_matches` checks `os.path.exists` and returns `[]`), so a mutation replacing
  `except: return {}` with `raise` stayed green until a test put a directory where the
  CSV goes.
* **It counts ROWS, not results.** A match with a mangled `Result` cell was still played.
* **An all-`·` column is disambiguated in prose.** Dots mean either "never played" or "no
  record exists", and only one of those is about the decks — so an empty record prints
  "that is a missing RECORD, not 99 untested decks". A count attributed to a deck id the
  roster no longer has is also named, since an orphan would otherwise just quietly stop
  appearing.

One wiring trap is worth its own note, because it made every fixture pass against live
data. `load_match_counts` is `@_file_memo("MATCHES_CSV")`, but `pm.load_matches()`'s
default argument binds `MATCHES_CSV` **at definition time** — so a bare call reads the
real record forever while the memo keys on whatever `deck.MATCHES_CSV` currently points
at. The two disagree, and the loader serves data from a file the cache is not watching:
the exact stale-cache bug `_file_memo`'s own docstring describes for `POOL_CSV`, one
module over. Pass the path explicitly. The path itself lives in `lib.MATCHES_CSV` — one
definition, read by both `parse_matches` (which owns the file) and `deck` (which reports
from it), the same consolidation `BASICS` got.


## [G-08] Stored decks drift from the real Arena decks

### BS8-04 (2026-09-02): the pool's legality key for Brawl

The label inversion above was fixed in `normalize_format`, and the LEGALITY lookup was
never brought along: every surface tested the raw format string against the pool's
`Legalities` column, whose keys are Scryfall's — and Scryfall's `brawl` is Arena's
100-card Historic Brawl, with no `standardbrawl` key in the pool at all. So a
`#: format: Brawl` (60-card Standard Brawl) deck was checked against the Historic card
pool: Manamorphose passed `legal` in deck 3-standard-brawl, `suggest` on it returned 2,238 of
3,228 picks that were not Standard-legal, and a `Historic Brawl` deck got no legality
check ("isn't tracked"). `check_agreement` samples exactly those decks against the same
wrong key, so it passed. `deck.pool_format_key` maps `brawl` → `standard` and
`historic brawl` → `brawl` and is read by `legality_report`, `brawl_readiness`, every
`suggest` mode, `screen`, `suggest-homes` and the three fillers. The transferable shape:
a consistent-but-wrong PAIR is invisible to an agreement gate; only an external fact
(the format's real definition) can catch it.

**Stored decks drift from the real Arena decks.** The user edits decks in the Arena
app; the repo only updates when someone writes the deck file, so the two silently
diverge (hit this session: deck `12` had been changed to 2× Super Intelligence / −Futurist
Forge in Arena while the repo still showed the old list). Catch it with **`deck.py verify
<id>`** (pipe/paste an Arena export — reports *identical* or a `+/−` diff, printing- and
basic-fungible) or the dashboard's **"Check for stale decks"** panel (paste one or many
`Deck` blocks; it auto-matches each to its closest stored deck — variants included — and
flags the drifted ones). **Then repair it with `deck.py sync`** — the WRITE half of
`verify`: pipe or pass an export containing ONE OR MANY `Deck` blocks and it matches each
to its closest stored deck (same rule as the dashboard panel) and rewrites the drifted
files to match. That "same rule" is now PINNED by tests rather than asserted in a
docstring: the JS copy had drifted on the TIE-BREAK, comparing drift alone with a strict
`<` so an equal-drift tie went to whichever deck came first in iteration order, while
Python preferred more shared cards then the lower id — same paste, two answers, in
exactly the sibling-variant case the low-confidence flag exists for (broad-scan F-08).
Both now sort by `(drift asc, shared desc, id asc)`, and the JS uses `<`/`>` on the id
rather than `localeCompare`, because Python compares CODEPOINTS and locale collation can
ignore the hyphen in an id like `3-standard-brawl`. Dry-run by default; `--apply` writes each with a `.bak` and the INV-04
re-check. Line-level editing, so an existing card keeps its printing and section position
and only its QUANTITY changes, dropped cards lose their line, new cards are appended after
the last card line, and the `#:` header / `# Creatures` comments / `#~` flex lines all
survive. A block matching two variants nearly equally is reported LOW CONFIDENCE and
SKIPPED on `--apply` (rewriting the wrong sibling is the one expensive mistake here) —
re-paste that deck alone, or pass `--force`. Previously the only repair was reading a diff
and hand-editing each file.

**The truncation guard (broad-scan BS2-01, 2026-08-07).** The anti-force-fit floor —
"share at least max(3, 30% of the block's distinct cards)" — is measured against the
PASTE, and a partial paste is a strict SUBSET of its deck, so it passed trivially with
full confidence. Reproduced: the first 8 lines of deck 52 dry-ran as `⟳ #52 — drifted:
0 added / 52 removed`, not low-confidence, and `--apply` would have rewritten the stored
60 down to the fragment with INV-04 green (deck size is not an invariant) and the real
list surviving only as a `.bak`. An Arena export is always the WHOLE deck, and the
largest legitimate shrink a sync performs is trimming an oversized draft (64→60 ≈ 0.94
of the stored total), so `match_paste` now flags a paste under **75%** of the stored
total as `truncated`; `cmd_sync` prints `⚠ TRUNCATED?` with both totals in the dry run
and refuses the write without `--force` — the same handling as a low-confidence sibling
match, because the MATCH is usually right and it is the WRITE that must not happen.

**The same-deck claim guard (BS2-10, same scan).** Blocks are matched independently, so
two pasted blocks could both resolve to ONE stored deck — pasting a 52/52a family where
one variant is retired makes both blocks legitimately match the survivor — and the write
loop then wrote the file TWICE, the second write clobbering the first with only an
intermediate `.bak` between them. The low-confidence rule compares a block against
runner-up DECKS, never blocks against each other, so it could not see this. `cmd_sync`
now claims each stored deck for the first block that matches it; a later block matching
the same deck is reported ("✗ block N: ALSO matched #id, already claimed by block M")
and skipped — re-paste it alone if it is the real list. Exit is non-zero, since
something needs attention.

### Boards, companions and an oversized paste (scan #11 Batch 2, 2026-10-02)

- **Companion (BS11-12).** When `split_paste` began carrying a LEADING `Companion` block
  into the deck it precedes (so a Brawl commander stays with its deck), `strip_boards`
  still kept Companion lines — so an in-sync deck exported with a companion read
  "+1 Jegantha" and `--apply` would have written a 61st card. A companion starts outside
  the game, so it is a board now, in `strip_boards` and the dashboard's `splitDecks` alike.
- **Oversized (BS11-10).** TRUNCATED guarded the lower bound only. A 79-card block (deck 64
  plus 22 cards of deck 63) matched deck 64 at full confidence as "19 added". Over 125% of
  the stored total is flagged OVERSIZED and skipped by `--apply` unless `--force`; the
  dashboard matcher carries the same flag, pinned by the cross-language test.
- **`verify` vs `sync` (BS11-08).** `verify` kept sideboard lines and only warned, so the
  same paste read "+2 Duress", exit 1, under `verify` and "in sync" under `sync`. Both
  run `strip_boards` now.

**2026-10-02 (BS11-06/40) — two more readers of the raw string.** `pool.py --legal` compared the typed name against the pool's Scryfall keys, so `--legal "historic brawl"` matched nothing and `--legal brawl` silently meant the 100-card format; it now resolves through `deck.pool_format_key`, refuses an unknown name with the list, and prints a note when the repo name maps to a different key. `rotation_sweep` selected decks by the raw header, so the roster rotation view held 109 decks against 113 that rotate; it selects by pool key now, leaving out only the non-rotating Historic Brawl deck. One pool test fixture had encoded `--legal brawl` as the 100-card format, i.e. it pinned the bug.

## [G-09] Legality lint and cut candidates are separate from ownership

**Legality lint and cut candidates are separate from ownership.** `deck.py check`
answers "do I own this deck"; `deck.py legal <id>` answers "is it a *legal* deck"
— size vs the format minimum, the copy limit (4, or 1 in singleton formats), and
each nonbasic's legality in the deck's `#: format:` (from the pool's `Legalities`
column; `--format` overrides). It exits non-zero on a real violation but treats a
pool-absent card as *unverified*, not illegal (so WIP/older-print decks aren't
false-flagged). It's **format-aware for Alchemy and Brawl**: a Standard card that
isn't Alchemy-legal is *rebalanced* (plays as its `A-` version), so `--format alchemy`
notes it rather than flagging it illegal; and a **Brawl/Commander** deck (a singleton
format) enforces the 1-of limit AND validates the `#: commander:` header — it must be
a legendary creature/planeswalker in the deck, and every card's **color identity** must
sit within the commander's (Brawl's defining rule, which is stricter than Standard's
castability check — a `W/R`-identity card is fine in a mono-W Standard deck but illegal
under a mono-W commander). Game-type variants are organized as `<core>-<format>` decks
(e.g. `3-standard-brawl`) — see `decks/README.md`. **`deck.py brawl`** is the roster-wide
counterpart: it ranks every deck by *distance to a legal Brawl conversion* (duplicates
to trim to singleton + cards outside the best in-deck commander's color identity) and
names that commander, so you can see which decks convert cleanest — a shortlist like
`audit`/`rotation`, marking cores that already have a `*-brawl` variant. `deck.py cuts <id>` is the counterpart to `suggest` (adds): it
ranks nonland cards weakest-fit first (central-theme fit + **impact-weighted**
functional role + tribal contribution) **and prints the full oracle text of the top
candidates plus a `⚠ context` flag on deck-dependent mechanics (converge / devotion /
affinity / X-cost) and a `⚠interaction` tag on removal/counter/sweeper rows showing
the deck's interaction count (with a header warning when the deck runs <5)** — so the
shortlist never silently lists the interaction you deliberately tuned in as
"weakest" (a recurring mis-read: Shock / Spell Pierce sorting to the top of a
freshly-firmed removal suite). A card on the deck's `#: protect:` **signature theme
also gets a keep-boost**, so a generic-tagged-but-central theme (e.g. counters in a
deck that protects counter-doublers) isn't mistaken for filler. This is because the
role/fit line is a SHORTLIST SIGNAL, NOT A GRADE: its classifier can miss what a
card does and can't see spice/signature cards. (Role credit is now impact-weighted — removal / card advantage / ramp /
cost-reduction / payoff engines get a bonus via `_role_credit`, so a strong card no
longer floats to the top of the cut list just for being off-theme; two detection
bugs that hid Shuri's cost-reduction and Mjölnir's removal are fixed too. The
residual is inherent: an off-theme power card with **zero** matching themes still
sorts low in a tuned deck — a synergy model can't see raw power, which is why the
oracle text is printed and why wishlist ranking pairs fit with a hand-graded Power.)
**That residual has now been MEASURED, and it is creature-shaped.** `fit` is an
UNNORMALIZED SUM — `for t in tags: fit += theme_w[t]` — so tag count drives the
keep-score, and every co-signal (`_cuts_power_adj` / `_cuts_uniq_adj` /
`_cuts_multiplier_adj`) is bounded to ±3 and cannot reach a term spanning that range.
Roster-wide, **correlation(tag count, keep-rank) = +0.73, positive in 64 of 64 decks**.
Creatures carry ~5.7 tags against ~3.0 for noncreature spells (tribes + keywords +
ability tags), so they are systematically protected — which is why the ledger's
creature segment sits at a 45% agreement rate against 90% for spells.
**Normalizing does NOT fix it, and that was simulated across all 64 decks before the
idea was dropped:** capping at the top-3 themes moves the correlation +0.73 → +0.72 and
changes **1% of top-5 shortlist slots**; mean-of-hits reaches +0.60 and over-rewards a
narrow card that hits its one theme. The effect is not double-counting WITHIN a card —
tag count proxies for "is this card described by the tag vocabulary at all", and a card
matching zero themes gets fit 0 and sorts straight to the top regardless of quality.
So this stays a documented property, reported by `deck.py feedback`, not a re-weighting
— and re-weighting off the ledger is what `tests/test_recommendations.py` structurally
forbids anyway. Practical consequence: **on a creature-heavy deck the cut ranking is a
shortlist, not a signal.**
**The standing fix-hypothesis was TESTED and REJECTED.** The proposal on file was that
bodies compete on stats / evasion / curve slot, that theme-fit structurally cannot see
any of that, and that `card-pool.csv` already carries `Power`/`Toughness` which nothing
in the cut ranking reads — "the most promising unexplored direction." It was
pre-registered (signal defined from Magic first principles before any result was
computed; one evaluation; no coefficient tuned against the outcomes), then scored
against all 31 creature cuts in the ledger on git-reconstructed PRE-SWAP deck snapshots
so both models saw identical input. Results: as a bounded ±3 co-signal it moved 4 cuts
up and 5 down (p=1.00) and left agreement at 48% — **as predicted, because a ±3 term
provably cannot reach a `fit` whose roster median is 44 (IQR 31–59)**. Scaled up to
span that whole IQR it moved 11 up and 16 down (p=0.44) and made agreement slightly
WORSE (48% → 45%). The decisive measurement is the separation check: a cut creature's
body quality (mean 4.83) is indistinguishable from the median body of the creatures
that STAYED in the same deck (5.00), and the cut card was the worse body only 17 of 31
times — **chance, p=0.72**. The creatures you cut are simply not the worse bodies, so
P/T is not the missing signal. Note the first run of this test was itself invalid and
had to be thrown out: the hand-guessed vanilla benchmark `P+T ≈ 2·MV+1` measured 2
points too generous on this corpus and the raw curve-redundancy count punished every
creature in a 24-creature deck, so 14% of bodies clamped at 0 and the scale was
destroyed — recalibrating against the CORPUS (pool median P+T per MV; redundancy as a
SHARE of the deck's creatures) re-centred it at mean 5.21 before the single real run.
What the experiment DID find is that the 45% is not a property of creatures at all:
per deck it runs 0/6, 1/6, 3/6, 2/4, 4/4 — **0% to 100%** — so the figure says more
about which decks happened to be edited than about how `cuts` grades bodies.
`deck.py feedback` now discloses that per-deck breakdown under the weak segment
(`segment_concentration`). A tempting story — deck 46 was rebuilt from scratch during
the ledger window, and a cut during a BUILD means "this didn't make the 60", which is
not the question `cuts` ranks — fits deck 46 (0/6) but **not deck 3 at 1/6**, an
ordinary tune; excluding deck 46 moves the segment only 45% → 56%, still under the
noncreature 90%. Treat all of that as exploratory: 4–6-row subgroups with enormous
overlapping intervals. **The next real move is more ledger data, not another signal.** **Read the printed oracle text (and check any `⚠ context` mechanic
against the deck's actual colors/board), then preview the swap with `swap`
(which re-shows both cards' full text) before recommending or applying a cut.**
Repeated cut mis-grades in past sessions traced to trusting the label instead
of the text — don't. For a holistic add/cut pass, prefer the `/tune-deck`
skill, which protects signature/spice cards and reserves a fun budget. To
hard-protect a deck's signature/spice cards, add a **`#: protect: Card A; Card
B`** header (semicolon-separated — card names contain commas): `cuts` then keeps
them off the cut list and `swap --cut`-ing one warns. Set these for cards a deck
is built around so the tooling never proposes cutting them.


**The two REPORT-only annotations above the cut table, and what each was for.** `cuts`
prints the axis the deck is SHORT on above the ranking, because a `⚠interaction` note
once put four ONE-MANA spells at the top of the cut list of the slowest deck on the
roster — the ranking answered "weakest fit" while the reader was being told the deck
needed interaction, and nothing reconciled the two. And it flags `⌁scales w/ <axis>` for
a card whose printed stats are its FLOOR rather than its value: Cat-Gator reads as a
7-mana 3/2 until you notice its ETB damage counts the Swamps you CONTROL. Neither
changes a score.

**The `#: protect:` keep-boost reads the STRICT spine, and the loose union saturated.**
`rank_cut_candidates` gave a +2 keep-boost to any card sharing `_signature_themes` — the
union of every `#: protect:` card's tags. Measured across the 22 decks that declare one, it
fired on **87% of nonland cards, and 100% in decks 20 and 46**: a boost applied to every
card in a ranking is a constant, carrying no information where it saturates and applied off
a 25-theme union where it does not. It now reads `_strong_signature_themes` (≥2 protected
cards), which fires on 66% — the same fix `check_suggest` anchor 11b forces on
`cmd_suggest_homes`, one caller over, for the same reason. The rescue the term exists for
survives: deck 30 protects counter-doublers and its strict signature is exactly
`{counters}`. Roster diff: 14 of 64 decks re-scored, 4 top-cut candidates moved (deck 36a's
moved OFF Vizier of the Menagerie, one of the fixers the tooling is meant to protect).

### 2026-08-09 — Arena's two Brawl formats, and the alias that was missing

**2026-12-27 — the names were switched to Arena's.** `#: format: Brawl` is the 100-card queue
and `Standard Brawl` the 60-card one; "Historic Brawl" is no longer written anywhere, only
accepted as an alias. The owner found three decks (then `56-`, `75-` and `78-historic-brawl`)
filed apart from forty others in the same format, and asked for no "historic brawl" decks at
all. Forty-three headers, seven deck ids and filenames, and the ids in recommendations.csv,
the wishlist and the Builder projects moved together: `NN-historic-brawl` is now `NN-brawl`,
and the old 60-card `NN-brawl` is `NN-standard-brawl`. `find_deck` still resolves an old
`NN-historic-brawl` id; an old 60-card `NN-brawl` id cannot be told apart, so read notes and
commits dated before this day with that in mind. Everything below describes the old, inverted names.


Arena renamed Historic Brawl to plain **"Brawl"** and calls the 60-card version
**"Standard Brawl"**. This repo kept the older names, so the two labels are INVERTED
against the client UI:

| Arena's label | cards | `#: format:` here |
|---|---|---|
| Brawl | 100, singleton, Historic pool | `Historic Brawl` |
| Standard Brawl | 60, singleton, Standard pool | `Brawl` |

Deck 40-standard-brawl (Paradox Drive; deleted 2026-12-28) was a **Standard Brawl** conversion and correctly carried
`#: format: Brawl`.

The latent bug found while documenting this: `#: format:` is hand-written free text,
and the construction-rule sets (`SINGLETON_FORMATS`, `BIG_DECK_FORMATS`,
`_COMMANDER_FORMATS`) were tested with raw lowercased strings containing SPACES, while
`_FORMAT_SLUGS` — the list used for legality lookup — carries the HYPHENATED
`historic-brawl`. So a deck written `#: format: historic-brawl` matched neither
singleton nor big-deck: a 100-card commander deck would have been given a **60-card
floor and a 4-copy limit**, with `legal` printing a clean bill. Both construction checks
off at once, from a spelling the repo's own slug list uses.

Fixed with `normalize_format()` (lowercase, collapse whitespace, alias
`historic-brawl`/`historicbrawl` → `historic brawl` and `standard brawl` → `brawl`),
applied at every set test in `legality_report`. Pinned by `TestFormatNormalization`,
including a 99-card deck that must not be flagged undersized.

The general shape is one this file already knows: a set-membership test against a
hand-written string is only as good as its alias table, and the failure is silent in
the permissive direction.

**The third refuted fix, 2026-08-27: role-credit reweighting.** Motivated by a real
pattern — right after a tune, the freshly added structural cards top the cut list (Delney
fit 3; Dracogenesis ranked the #1 cut minutes after being added) — the candidate change
was to raise `_role_credit`'s base from 3 to 6 per role. Measured before writing a line of
production code: the tweak fixed **0 of the 7 named mis-ranks** (Delney 1→1, Dracogenesis
1→1, Crystal Barricade 4→4, The Arkenstone 9→9; Ouroboroid moved the WRONG way) while
changing the top-3 cut set of **28 of 116 decks**. The reason is structural, not a matter
of weight: the worst offenders score **zero roles** (`classify_roles` reads text and their
value lives in clauses no pattern covers — G-67's whitelist, deliberately narrow), and any
multiplier of zero is zero. The failures that CAN be addressed were addressed elsewhere:
G-80 fixed the granted-keyword half of thin tag profiles, and the `✚ NEWCOMER` display
annotation names the post-tune inversion without touching a score. The keep-score's
machinery (role credit, saturation, power/uniq/multiplier co-signals) already exists and
is anchored by `check_suggest`; the lesson stands — measure the fix-rate against the churn
BEFORE believing a weight change, because the plausible story ("roles don't feed fit")
was simply false on inspection.

### The value that IS a count, and the punctuation that hid it (widened 2026-09-03)

Every scoring model in this repo grades a card in isolation, so a card whose power or
effect size is a COUNT of something you control reads at its FLOOR — a 7-mana 3/2 whose
ETB deals damage equal to your Swamp count scores as a 7-mana 3/2. `_deck_state_axis` is
the flag that says so (`⌁scales w/ <axis> — graded here at its FLOOR`), with
`_int_scaling` as its removal-only sibling. Both are REPORT-ONLY, deliberately: the axis
is fuzzy, and a score change on a fuzzy signal is the thing this module keeps having to
undo.

The resource class was `[\w' -]`, which cannot cross punctuation, and two ordinary Magic
templatings sit on the far side of it:

    Toph's power is equal to the number of +1/+1 counters on lands you control.
    … gets +1/+1 for each artifact and/or enchantment you control.

The first carries `+` and `/` AND a nested zone ("on lands" before "you control"); the
second carries the `/` in "and/or". Both returned None, so the two cards most obviously
in this family were the two the flag could not see.

**Measured on the pool: 781 in-scope clauses (a count of something you control, or in
your graveyard, or on the battlefield), of which the old form missed 46 across 39 cards —
6%, every one compound or punctuated.** After widening, 1 clause is still missed (Lunar
Insight, "different mana values AMONG nonland permanents", an *among*-phrasing rather
than a punctuation problem). Only **+8 cards gained an axis they wholly lacked**; the
other 31 already matched on a second clause, which is why the headline count moved 715 →
723 rather than 715 → 754.

**The widening did NOT cross the scope line, and that was the thing to check.** G-76's
distinction holds: a count the DECK'S COMPOSITION decides is an axis, a GAME STATE at
resolution time is not. Cards in your hand, creatures in your party, opponents you have,
modes chosen, colours of mana spent — all still return None, verified by test and by a
sweep confirming zero axis strings contain a game-state word. Widening a report-only flag
is the safe direction anyway: a false positive is a visible line someone dismisses, where
a false negative is silent, which is the asymmetry G-26 records for the rationale audit.

**`cuts` is a shortlist, and the measurement that says so.** On a creature-heavy deck it
is close to a coin flip: 50% agreement against 86% on noncreature cards, at n=31 and
n=103. Three fixes for that were pre-registered and REFUTED — body quality, tag-count
normalization and role-credit reweighting fixed **0 of 7** mis-ranks while churning **28 of
116** top-3 sets. The worst offenders are ZERO-role cards, which no weight can help, which
is why the standing instruction is to read the oracle text rather than derive a fourth fix.

**The `_deck_state_axis` widening (2026-09-03).** The resource class could not cross
punctuation, so a COMPOUND resource ("artifact and/or enchantment you control") and
COUNTERS-ON-PERMANENTS ("the number of +1/+1 counters on lands you control" — Toph, the
Blind Bandit) both fell out of it. Measured across the pool: **781 in-scope clauses, 46
missed across 39 cards → 1**, with **+8 cards** gaining an axis they wholly lacked. The
widening deliberately did NOT cross G-76's scope line.

### Copy limits a card sets itself, Brawl's exact size, and basics' identity (BS11-01/02/03, 2026-10-02)

`legal` applied the format's copy limit to every nonbasic. Fourteen pool cards override
it in their own text — "A deck can have any number of cards named Slime Against Humanity"
(also Hare Apparent, Tempest Hawk, Relentless Rats…) and "up to seven" (Seven Dwarves) /
"up to nine" (Nazgûl) — so a legal 10-Slime deck read "max 4" (deck 64 runs three).
`card_copy_limit` reads that text, in singleton formats too. Brawl and Commander decks are
an EXACT size, and `legal` checked only the minimum, so a 107-card Historic Brawl list
read clean. And the copy-count loop skipped basics before the identity check ran, so four
Mountains in a G/W/U Katara deck passed; basics now go through the identity check while
staying exempt from the copy limit. Roster sweep after the change: 0 decks with problems.

**A BLANK legality cell is unverified too (2026-10-20, tooling batch 1).** `load_legalities` stored a blank
`Legalities` cell as an empty set, and `legality_report` read an empty set as "legal in nothing", so
`legal` reported Searing Soloist "not legal in historic brawl" — a false FAIL that also failed `preflight` —
while Scryfall had it legal. 31 pool rows were blank, all from the 2026-10 release: the pool had been built
before those sets' legality data existed, and `build_pool`'s 7-day freshness reuse kept it. The verdict now
routes a falsy entry to the unverified list (the value stays an empty SET, not None, because
`check_agreement` iterates every value — a None version was caught in review). `build_pool.py --all
--refetch` filled all 31 (every one legal in Brawl), and `check_all.pool_legality_soft` counts blank rows
from now on. Still open: `suggest` / `screen` / `cuts` read the column directly and EXCLUDE a blank row
silently rather than labelling it unverified.

## [G-10] "Not in library" for a card you own is the deck-dump undercount symptom

**"Not in library" for a card you own is the deck-dump undercount symptom.**
`import_arena.py` takes a lower bound per line, so a card can end up
*undercounted or entirely absent* from `card-library.csv` — then `deck.py
check` reports it as a craft target even though you own it. Fastest fix:
`reconcile_crafts.py <arena-export>` — paste the crafted/owned cards as an Arena
export ("1 Doctor Doom (MSH) 95"), and it adds each to `card-library.csv` (DFC
stored under its **front** name), adds the matching `card-mana.csv` row — a
**blank** one when the card has no source mana row yet, so INV-02 always holds
and `build_mana.py`/`/refresh` fills the cost later (audit F8) — drops it
from `card-wishlist.csv`, and lists the decks to re-check. For a card already in
the library it takes `max(existing, line)` so a deck-dump slice can't drop a real
count (`--set-exact` forces the exact/lower value, audit F17); unparseable lines
are reported, not skipped silently. Dry-run by default; `--apply` writes with
`.bak`s; then run `build_gallery.py` + `check_all.py` (or `/refresh`). (The DFC front-vs-full name handling — pool/mana key `A // B`, the
library keys `A` — was the most error-prone part when done by hand.) Alternatives:
`import_arena.py <deck> --skip-basics` (trues up from a built deck), or append the
`card-pool.csv` row manually. Hit repeatedly in practice (Primeval Bounty, Cat
Collector, Inspiration from Beyond, Dion, Atlantis Attacks, the deck 20–22 FDN
cards, The Everflowing Well, …).


### 2026-08-09 — ownership data was wrong four times in one session

Cosmogrand Zenith 1→2, Halana and Alena 1→2, Ruby, Daring Tracker absent→2, Castle Doom
2→3. Every one was found because the user said "I actually have N", not by any gate:
`check_all` cannot see an undercount, because a missing or low count breaks no invariant.

The reason this is a gotcha and not a chore is the Castle Doom case. A dedup pass over
eleven decks was recommending which duplicate crafts to swap out, and deck 48's argument
opened with "the pending third copy is a rare craft that deepens the deck's worst
weakness". The first clause was false — the copy was owned. The recommendation happened
to survive re-testing on the manabase argument alone (Castle Doom's coloured mana is
artifact-spell-only, and the 39% it cannot cast contains the keystone and every removal
spell), but that was luck, not method.

The rule that follows: craft cost is REPORTED, never REASONED FROM. CLAUDE.md's Player
Profile already says to build the optimal list without gating on ownership; this is the
same rule from the other direction — do not let a craft cost enter the argument as a
*reason* either. When a recommendation does depend on ownership, say so explicitly, so
the premise most likely to be false is the one the reader checks first.


### 2026-08-18: `--apply | head -N` silently lost two batches

`reconcile_crafts.py` computed its changes, printed the full report, and only then
called `_bak_write` three times. Every `print()` between those two points is a place the
process can die, and piping to `head -N` guarantees it will: once `head` has taken its N
lines it closes the pipe, the next `print()` raises `BrokenPipeError`, and Python exits 1
**before any file is touched**.

The failure is maximally deceptive. The report that already reached the terminal reads
`Add to library: 2` followed by the card names — indistinguishable from a successful run,
because the one line that would have disambiguated it (`Applied (with .bak backups)`) is
below the `head` cutoff. Two batches were lost this way in one session:

- Nexus of Becoming + Racers' Scoreboard ×2 — found later by a CSV parse, and confirmed
  by `git show` on the commit that claimed to carry them
- Krang & Shredder — found because a follow-up `grep` came back empty

Both were invisible to `check_all`: a card missing from `card-library.csv` breaks no
invariant, which is the same structural blindness `verify_ingest.py` exists to cover. The
`/ingest` skill mandates that verify step; ad hoc `reconcile_crafts` calls outside the
skill have no such backstop, which is how both slipped through.

Reproduced deliberately before fixing: a card referenced in a deck file produces a
`Decks referencing a reconciled card` section after line 6, so `... --apply | head -6`
exits 1 and writes nothing, while the same command with `| head -8` (or any `tail`, which
drains the pipe) completes normally. That is why the failure looked intermittent — it
depended entirely on how many lines the report happened to emit.

**Fix:** the writes now run before the report. A truncated pipe can lose OUTPUT but never
DATA. `test_writes_land_even_when_stdout_dies_mid_report` pins the ordering by raising
`BrokenPipeError` from a monkeypatched `print` partway through and asserting the rows are
on disk anyway; it was watched to fail against the unfixed source first.

**Generalize it:** any script here that both mutates a canonical file and narrates what it
did should do the durable work first. Narration is the part that is safe to lose.

### 2026-09-20 — the freshness fact existed and never reached the gate

`lib.collection_stamp_note` was already well built: three states (never reconciled / stale,
with the age in days / fresh, returning None) and three consumers — `card.py` and two
`deck.py` sites. What it did not have was a session-level surface. `check_all` — the gate
the SessionStart hook runs on **every** session — never called it, so the fact rode along
beside individual craft costs where it is easy to scroll past.

The cost, measured the day it was found: five land counts were stale in
`card-library.csv` (Hallowed Fountain 1 against a real 2, Gleaming Bastion 1 against 3,
Agna Qel'a 1 against 2, Uthros 1 against 2, Frontier Bivouac 1 against 2). Two decks were
therefore reported as needing **nine rare wildcards** for a manabase rebuild that actually
cost **zero**. No gate saw it; the user mentioned the real counts in passing.

This is G-53 one layer over — a capability that works and is never reached is invisible to
every correctness gate — and the remedy is the same: give it a caller.
`collection_freshness_soft()` is a module-level function rather than an inline block in
`main()` specifically so it can be watched failing, which is `test_check_all.py`'s own
standing rule.

On saturation (G-07): the warning stays on until someone runs `import_collection.py`,
which is deliberate. It is one binary fact about the repo with a one-command remedy that
clears it permanently — not a per-row verdict firing on most of a table, which is the shape
G-07 is about.

### Four ingest holes closed before the first full reconcile (scan #11 Batch 1, 2026-10-02)

- `import_collection` filed a PRINTED row for a printing the library lacked, for a card held
  in two or more printings, as a name-only ambiguity and dropped its copies (library AAA×1 +
  BBB×1, export adding CCC×2 planned 2 against a real 4). It now folds onto an existing
  printing, as the single-printing branch always did (BS11-19).
- `import_collection --library <path>` wrote the REPO's stamp and mana rows; a scratch
  `--apply` certified the real collection as exactly reconciled (BS11-20).
- `reconcile_crafts` read line by line and took `max()` across Deck and Sideboard — a Bo3
  export proving 4 recorded 2 — and listed the `Sideboard` header as unparseable. It now
  takes quantities from `import_arena.parse`, the one section-aware aggregation (BS11-24).
- `import_arena` imported basics unless `--skip-basics` was passed; it skips them by
  default now (BS11-28).

## [G-11] MTG Arena set codes can differ from Scryfall

**MTG Arena set codes can differ from Scryfall** (e.g. Arena `DAR` = Scryfall
`DOM`). `enrich.py` maps known ones (`SET_ALIASES`). It fills a row's Collector #
from the batch match when that printing's set lines up, else via a targeted
`/cards/named?exact=&set=` lookup of the row's own set (the batch endpoint
returns one representative printing per name, rarely the row's set) — and still
never writes a number from an unconfirmed printing: a set it can't resolve
leaves Collector # blank.



**The ingest writers re-key Arena-only codes (2026-12-21, deck 106).** `import_arena.py`
stored a pasted line's set code verbatim, so a card already owned under the Scryfall code
(Shalai `(DOM) 35`) gained a SECOND row under Arena's spelling (`(DAR) 35`) — and since every
consumer sums across printings, a lower-bound line became an OVER-count: Shalai, Woodland
Cemetery, Isolated Chapel and Mythweaver Poq (`Y24` = `YLCI`) each read 2 against a real 1,
and Hamza (`Y25` = `YTDM`) turned INV-01b red. `enrich.py --repoint` would not have repaired
it: it SUMS on merge, which is right for a printing that genuinely moved and wrong for a
duplicate. `reconcile_crafts.py` had the same gap one branch over (it records the PASTED
printing when the exact pool key misses — right for a real set like ANB, wrong for an Arena
spelling). Both now route through `import_arena.pool_remap`: a code that NO pool or library
row carries is re-keyed onto the pool's printing of that card before matching, so the
ordinary keyed merge takes the max; a card the pool lacks is left exactly as pasted.
Pinned by `TestArenaOnlySetCodes` and `test_arena_only_set_code_lands_on_the_owned_pool_printing`.
**A split card's SEPARATOR is an Arena spelling too (2026-12-27).** Arena exports `Crime /// Punishment`;
Scryfall and every file here write `Crime // Punishment`. `import_arena.parse` kept the three slashes, so
an ingest of deck 106's list appended a second row for a printing already owned as `Crime` (OTP) 39, with
blank text and a blank mana row. INV-01's duplicate key split on ` // ` only and stayed green; the owned
count read 1, so nothing else noticed. The paste parser (and so `reconcile_crafts`, `verify_ingest` and
`deck.py sync`), the tracker reader, `wishlist --add`, the Sheet pull and the editor's Add now pass names
through `lib.normalize_card_name`, and `validate.py` builds its key from it. The gate was watched failing
on the live row before that row was removed.

## [G-12] WIP decks legitimately show "missing" cards

**WIP decks legitimately show "missing" cards** in `check_all.py` — those are
craft targets not yet owned (e.g. Atlantis Attacks 18/18a). Not a failure.


## [G-13] Regenerate derived data with `make refresh` — never by hand

**Regenerate derived data with `make refresh` — never by hand.** The order is a real
dependency graph (`build_pool.py` is independent, taking keywords straight off the
Scryfall response; `build_mana.py --pool` READS `card-pool.csv`; `tag_synergies.py`
reads `card-mana.csv`'s keywords; `build_gallery.py` last), and it had been written out
in **eleven** places — this line, Regression Scenario 1, `/refresh`, `/ingest`,
`/add-cards`, and printed or docstring'd copies inside `import_arena.py` (×2),
`import_collection.py` (×2) and `reconcile_crafts.py` — of which only `/refresh` had it
right. The rest put `build_pool.py` AFTER `build_mana.py`, `/ingest` claimed it matched
`/refresh` while contradicting it, and `import_arena.py`'s docstring asserted "IN THIS
ORDER" over the wrong one. The first sweep found four and fixed five; the copies inside
SCRIPTS survived it, which is the worse half — a stale doc misleads a reader, a printed
recipe is an instruction someone follows. `tests/test_verify_ingest.py` now fails the
build on any new copy (`_restates_chain`, which distinguishes a RECIPE — both builders
as adjacent invocations or an arrow chain — from the many legitimate one-tool mentions
like "built by build_mana.py", because a check that flagged those would be deleted). Getting
it wrong is QUIET: a newly released set's pool cards get no `card-mana.csv` row until
the next cycle, so they rank with no cost and no keyword tags, and no invariant notices
(INV-02 covers the LIBRARY, not the pool). The Makefile target is now the one
executable definition; the correct order is `enrich` → `build_pool --all` →
`build_mana --pool` → `tag_synergies --merge` → `build_gallery` → `check_all`. Use **`--merge`** (adds
newly-derived tags without removing existing/hand-curated ones), not `--force`,
which REPLACES every cell and clobbers hand edits (audit F10). `tag_synergies`
also warns when `card-mana.csv` is older than the library — rebuild it first or
new cards get keyword-less tags (audit F21).


## [G-14] Scryfall egress

**Scryfall egress**: needs `api.scryfall.com` + `*.scryfall.io` allowed; some
managed environments block it. Enrichment/pool/mana builds require it. All
Scryfall access now goes through **`scripts/scryfall.py`** (a shared, resilient
client): a slow/flaky Scryfall — read-timeout, 5xx, or a truncated body, none of
which are `URLError` subclasses — maps to `ScryfallUnavailable` (transient) and a
real 404 to `NotFound`, so the **interactive tools degrade instead of crashing**:
`deck.py mana/stats/wildcards/swap` show `?`/unknown, `build_gallery.py` flags
missing art and exits non-zero (instead of reporting an imageless gallery as
success), `wishlist.py --add` marks rows added name-only-due-to-outage
distinctly from a genuine no-match, and the editor's `/api/add` returns an
`enrich_status` of `ok`/`miss`/`offline` instead of 500-ing — it used to hand-roll
its own urllib call catching only `URLError`, so a READ timeout (a `TimeoutError`,
which is NOT a URLError subclass) escaped and crashed the request (audit F-09).
**Every** Scryfall call goes through the shared client; a new one that doesn't will
hit this same class of bug. The rebuild scripts (`enrich.py` /
`build_mana.py` / `build_pool.py`) also fail cleanly on an outage — a clear error
and a non-zero exit that leaves the existing derived file unchanged, rather than
crashing or writing a partial-blank file over good data.


### BS8-09 (2026-09-02): `/add-deck` ended in a red gate by construction

The skill's step 3 reconciled a built deck with `import_arena … --skip-basics` and then
`enrich.py`, and its step 7 is the shared commit tail, which requires `check_all` green.
Nothing between them ran `build_mana`, so every deck that added a new card left INV-02
failing at the exact gate the tail demands — `import_arena` even printed the warning
pointing at `make refresh`. The step now says `make refresh`, the one definition of the
order this rule exists for; the gallery step that followed is folded into it.

### Two more exception types escaped `_TRANSIENT` (BS11-25, 2026-10-02)

Same shape as the Batch G pair. A non-UTF-8 body — a proxy's HTML error page — fails
inside `json.load` with `UnicodeDecodeError` before any JSON is decoded, and that is a
`ValueError`, not a `JSONDecodeError`. And `http.client.BadStatusLine` / `LineTooLong`
come from `getresponse()`, which urllib does not wrap the way it wraps `request()`'s
`OSError`. Both escaped as tracebacks past every caller's `except ScryfallUnavailable`.
No data was lost (the rebuilders write atomically), but the clean abort and the retry
were skipped. Both are in the tuple now, pinned by `tests/test_scryfall.py`.

## [G-15] The optional editing app (`scripts/app.py`) mutates `card-library.csv`

**The optional editing app (`scripts/app.py`) mutates `card-library.csv`** via
validated writes + a timestamped `.bak`, appends a `card-mana.csv` row when you
add a card (to keep INV-02), and also edits deck files under `decks/` (gated on
INV-04 — the file must re-parse with every card line intact — `.bak`'d, with
section comments preserved). After an app-editing session, run `/refresh` so
derived data catches up — an added card needs `build_mana.py` for its real
cost/keywords, `tag_synergies.py` for keyword tags, and `build_gallery.py` for
its art (until then it shows a fallback tile).


### BS8-18 / BS8-19 / BS8-42 (2026-09-02): the editor's gates equal the integrity gate

Three findings from one live exercise of every mutating route (~80 requests, zero 500s):

- **The CSV save had no staleness contract** while its docstring and
  `tests/test_app_editor.py` both claimed "the same 409 contract the CSV save has had
  all along". It wrote quantity AND synergies from the client, so a tab that edited only
  synergies after a CLI import raised a quantity regressed the count silently — the G-10
  "count went DOWN" shape, invisible to `check_all`. `/api/save` now takes
  `{"edits": [...], "lib_token": "…"}` (a bare list still works), refuses a stale token
  with 409, and returns the new token; the page reads it from the `#data` element.
- **The deck save was gated on parse fidelity alone.** An unknown `(SET)` code, a
  smuggled raw line and a header value containing a newline all returned 200 "Saved"
  and left `check_all` red on INV-04. `_write_deck` now runs `printing_problems` and
  `malformed_deck_lines` — the two checks the gate runs — before promote, and surfaces
  an unverified collector number as a warning in the payload, like the gate's soft half.
- **Three app write paths flipped the file mode to 0600** (`_safe_write`, `_write_deck`,
  the add rollback): each did its own `mkstemp` + `os.replace` without the `copymode`
  that `lib.atomic_write` documents fixing, and `test_writer_mutations.py` pins the
  property on `lib.atomic_write` only. Masked locally because git ignores non-exec bits.

**2026-10-02 (BS11-42/43/44/53) — the collection editor's other three writers.** BS8-18 gave Save a staleness token; Revert, Add and the legacy save body did not follow. **Revert** restored the newest `card-library.csv.*.bak` — whoever wrote it — with no token, so a page left open across `import_collection --apply` undid the import while still showing the pre-import state and calling it "the last save"; it now requires the page's `lib_token` (absent or stale → 409). It also restored the LIBRARY only, while Remove prunes a card's mana row with its last printing, so remove-then-revert brought the card back with no mana row and broke INV-02; `_restore_mana_rows` re-adds a blank row per restored name. **Add** stored the Set Code exactly as typed — Arena's `DAR`, or a typo — which saved with a success toast and failed INV-01b on the next `check_all` (BS8-19's deck hole, on the CSV side); it now aliases through `enrich.SET_ALIASES`, stores uppercase, and refuses a set no card-pool.csv printing carries. The **bare-list** save body, kept for a "cached pre-token page", skipped the token check entirely; nothing sends it, so it is refused. None of the four had fired on record.

## [G-16] `card-pool.csv` carries printed `Power` / `Toughness`

**`card-pool.csv` carries printed `Power` / `Toughness`** (front face for a DFC), so
"power N or greater" conditions are gradeable at last. Nothing stored P/T before, which
left a whole class of card unanswerable by ANY tool — Garruk's Uprising's "whenever a
creature you control with power 4 or greater enters", Doran-style toughness-matters
payoffs, every "power 4+" condition — and it produced a real mis-read: **Mossborn Hydra
looks like a big body but is printed 0/0** and enters with a single counter, so it does
NOT trigger Garruk on entry. Values are stored RAW and parsed by **`lib.card_power()`**,
which returns `None` for the 91 pool cards printed `*` / `1+*` / `X` rather than
inventing a number — never `int()` the column yourself, and note `card_power(0)` is a
real 0 (every X-creature is 0/0), which is why the helper can't use `value or ""`.
`load_card_data()` exposes `power`/`toughness` and **backfills them from the pool onto
library rows**, since the library CSV has no such columns and is read first — without
that, exactly the cards you OWN would read as unknown. `deck.py stats` uses it for a
**power-threshold check**: a payoff keying on "power N+" is flagged when few of the
deck's creatures meet the bar on PRINTED stats (40a: Garruk's Uprising sees 2 of 23).
A creature that GROWS after it enters still won't satisfy an ENTERS trigger, so printed
stats are the correct and conservative read. Rebuild via `build_pool.py --all`; INV-03
treats the columns as OPTIONAL so a pool built before them still passes.
**The flag is SCOPED, because counting your own creatures is only the right question for
some "power N+" clauses — 16 of the roster's 27 flags (59%) were false in two shapes.**
(1) REMOVAL / opponent-facing (83 pool cards): "Destroy target creature with power 4 or
greater" (Sandbenders' Storm, Battle Menu, Valorous Stance) measures the WRONG BOARD —
the card wants THEIR creatures big — and for a sweeper like Dusk, few of your own
qualifying is the entire point, so the warning inverted the card. (2) **"TOTAL power N
or greater"** (153 pool cards, the bigger cause and one nobody reported): teamwork's
"tap any number of creatures you control with total power 4 or more" and Betor's "if
creatures you control have total toughness 10 or greater" are SUMS — three 2/2s satisfy
"total power 4" — so counting bodies at printed power ≥4 is the wrong ARITHMETIC, not a
conservative read of the right one. Deck 34 was told 0 of its 19 creatures could pay a
cost it pays trivially. `_POWER_SCOPE_MINE_RE` opts IN on "you control" rather than
blacklisting the bad shapes, because Magic's templating puts "you control" directly
before "with power N" and an affirmative test can't be widened by a phrasing nobody has
written yet; the cost is losing a scope spelled another way (Gwenna's "whenever you cast
a creature spell with power 5 or greater"), which is the right direction to err on a
list that exists to be read card-by-card. Found by asking why deck 13's earthbend deck
was flagged for a removal spell — then the pool survey turned up the larger `total`
family that the single reported case never hinted at.


### 2026-08-09 — the ENTERS-trigger caveat is generic, and it produced a false weakness

`stats`' power-N flag ends with "(Printed stats: a body that GROWS after it enters still
won't satisfy an ENTERS trigger.)" That parenthetical is appended to EVERY firing of the
flag, whatever the card's actual trigger timing.

Deck 56a fired it on two cards, and neither has an enters trigger:

- Scalestorm Summoner — "Whenever this creature **attacks**, create a 3/1 … **if you
  control** a creature with power 4 or greater"
- Ruby, Daring Tracker — "Whenever Ruby **attacks while you control** a creature with
  power 4 or greater"

Both read the board at attack time, so a creature grown by Ashroot Animist, Halana,
Ouroboroid, Bulk Up or Twin Blades satisfies them. In an ultra-tall counters deck that
pumps every combat, the printed-power count (5 of 19 creature copies) understates the
gate badly rather than overstating it.

The caveat was taken at face value and written into 56a's `#: tier:` block as a fourth
weakness supporting a grade. It had to be retracted the same day. The flag is still worth
having — it catches genuinely dead payoffs — but the count answers "how many bodies are
printed at power N", which is only the same question as "does this trigger fire" when the
trigger checks at ETB. Read the timing first.

### 2026-08-09, later the same day — FIXED: the timing now travels with the flag

`power_threshold_flags` reads the gated trigger's timing from its own ability line
(the `(?m)^` one-ability-per-line convention K-14 rests on): `attack` beats `enters`
when a line has both, because the attack reading — printed count is a FLOOR — is the
conservative one for a growing board. `stats` renders a per-timing caveat: ENTERS keeps
the old warning, ATTACK says pumped bodies DO qualify, anything else says to read the
trigger. Pinned in `TestPowerThresholdFlags::test_attack_time_gates_report_their_timing`;
the 56a incident's two cards now print the floor-reading caveat live.

## [G-17] `card-wishlist.csv` records Power PROVENANCE

**`card-wishlist.csv` records Power PROVENANCE** in a `Power Source` column
(`seed` / `hand` / `unknown`). `--add` and `--seed-power` both write a heuristic
estimate into the same cell a hand grade goes in, so nothing could tell an auto-seed
from a human judgment — which forced "verify this number" onto every row including the
graded ones. `wishlist.power_is_seeded()` treats `seed`, `unknown` and blank as
untrusted. **`unknown` is a deliberate third value:** rows predating the column were
mostly auto-seeds but some were hand-graded, so defaulting either way would be wrong in
one direction. Set `Power Source=hand` when you grade one.

**2026-08 (BS-17):** a row added name-only during a Scryfall outage was seeded from
BLANK Type/Text/Rarity — a flat 2.0, so a Mythic bomb ranked like filler — and the seed
was permanent: the F20 re-enrich backfilled the card's data but seeding only iterates
NEW rows, and `--seed-power` fills only blank cells. The re-enrich branch now recomputes
the seed when `power_is_seeded()` says the number is untrusted (seed/unknown/blank); a
hand grade is never touched. Verified: 2.0 from no data → 6.5 once the data arrived.


## [G-18] `card-pool.csv` now holds the full Arena pool

**`card-pool.csv` now holds the full Arena pool** (`build_pool.py --all`,
~15.8k cards) and **`card-mana.csv` covers it** (`build_mana.py --pool`), so
unowned cards have real costs/tags. Both tools DEFAULT to the smaller scope
(Standard pool / library-only mana), so a plain rebuild would SHRINK coverage back —
pass `--all` / `--pool` (as `/refresh` does) to keep full coverage. **Both now REFUSE
a >50% shrink** (`--allow-shrink` to force): `build_pool.py` always did, and
`build_mana.py` gained the same guard after the file was found at 1,695 rows against a
15,850-card pool — this exact mistake, which had also silently disabled the one-card
keyword heuristic that needs a pool-sized corpus. A FULL-refetch mana build is slow
(Scryfall rate limits ~15.9k cards, plus a front-face pass), which is why
`build_mana.py` is now INCREMENTAL by default — it reuses the rows already resolved and
fetches only what is new or still unresolved, with `--refetch` (or
`make refresh REFETCH=1`) for the full re-price. The pool build itself is fast
(paginated search, ~90 requests). `build_mana.py` falls back to a **front-face
`/cards/named` lookup** for names the batch endpoint won't match — SPLIT and room cards
(`Life // Death`), ~630 of them — and accepts the result only when the resolved card IS
the one asked for, since a bare front name can be a different card and a wrong cost is
worse than a blank one.

**The freshness reuse had a hole the reasoning did not cover (BS2-23, fixed 2026-08-07).**
The justification above — "the pool is the whole Arena pool and independent of what you
OWN, so an ingest cannot change it" — is sound for the INGEST case and false for the other
documented reason to run `build_pool.py --all`: **K-10 mandates it after a tag-pattern
edit**, because every pool row's `Synergies` is derived inside `row_for()` at FETCH time.
So a tagger edit followed by `make refresh` left the library re-tagged and the 15.9k-row
pool on the OLD tags for up to a week — with step 2/6 printing "card-pool.csv is fresh
(1d old); not rebuilt", `check_all` green throughout, and unowned craft candidates ranking
on stale tags. The stamp now carries a third line: a content hash of `tag_synergies.py`.
A mismatch defeats the reuse and prints why.

**Content, not mtime — and that choice is the interesting part.** The first implementation
compared the tagger's mtime to the pool's, which works on a developer's machine and is
wrong in general: git stamps every file at CHECKOUT time in arbitrary order, so a fresh
clone would have forced a ~5-minute full rebuild on its first `make refresh`, every time.
This repo had already learned the same lesson from the other direction at F-04, where a
`copy2`'d `.bak`'s mtime describes when its CONTENTS were written rather than when the
backup was taken.

**BS3-02: the grace clause disarmed the whole mechanism, and it took another instance of
the original bug to notice.** A stamp written before BS2-23 has no third line. That read
as None = "cannot tell" and — by explicit design — never forced a rebuild, so that the
upgrade would cost nothing. But **the reuse path returns before any stamp is written**,
so a legacy two-line stamp could never ACQUIRE a fingerprint: as long as the pool stayed
inside the freshness window, the escape hatch could not arm itself, and no tag edit would
ever be detected. The claim in the sentence above — "the upgrade costs exactly one pool
build, once" — described intended behaviour the code did not implement.

It surfaced the only way it could. The seven K-01 keyword mappings were added, `make
refresh` ran, step 2/6 announced `build_pool.py`, `check_all` came back green — and
`card-pool.csv` was byte-identical, with all seven mappings absent from the 16k-row
reference. That is BS2-23's bug happening again, inside its own fix.

The fix is that **unknown means rebuild once**: an absent fingerprint now defeats the
reuse and prints why, the build records the fingerprint, and every later refresh reuses a
fresh pool exactly as before. Pinned by four tests in `tests/test_build_pool.py`,
including the pair that matters — an unknown fingerprint rebuilds, and the run after it
reuses (so "once" is really once). The test helper `_stamp` now writes a three-line stamp
by DEFAULT, because the two-line double it used to write was quietly asserting the old
behaviour in the same file that was supposed to guard the new one.

The general lesson, which is this file's most repeated: **a grace clause added so a fix
costs nothing is a place where the fix can cost nothing.** If "unknown" can never become
"known", the state machine has one absorbing state and it is the broken one.


### 2026-09-09 — the refresh ORDER made the pool's noise floor read a stale population

`make refresh` runs `build_pool.py` at step 2 and `build_mana.py --pool` at step 3, and
that order is a real dependency: build_mana reads card-pool.csv to know which cards to
resolve (G-13). But the arrow ran the other way too, invisibly. `tags_for` reaches
card-mana.csv through `is_noise_keyword`, so **the pool's keyword noise floor was judged
against the previous cycle's mana file.**

**Scope, measured — it was narrower than it first looked.** Per-card keywords never
lagged: `build_pool.py` passes Scryfall's live `card.get("keywords")` straight into
`tags_for`. And `is_noise_keyword` short-circuits on anything in `KEYWORD_THEMES`,
`FLAVOR_KEYWORDS` or `deck.ENGINE_THEMES` **before** any frequency read, so all 218
indexed keywords were immune. Only the ~225 UNINDEXED keywords were exposed.

**The failure direction is the "absent = unknown" shape this file already records for the
build stamp (BS3-02).** The guard is `0 < freq.get(k, 0) <= _NOISE_MAX_CARDS`, so a
keyword the stale file has never seen scores frequency 0 — which is not `> 0`, therefore
NOT noise, therefore emitted. Every keyword unique to a card added in that same run earned
a bare tag for at least one cycle. Measured across the 2026-09-09 refresh, exactly three
keywords flipped, all on the second derive:

| keyword | freq | cause |
|---|---|---|
| `halflingcycling` | 0 → 1 | absent from the stale mana file |
| `designed only for killing` | 0 → 1 | absent from the stale mana file |
| `undying` | 2 → 1 | K-08's DFC double-count, corrected by the mana rebuild |

**What made a one-cycle lag permanent.** `build_pool`'s reuse guard returns early when the
pool is inside the freshness window, the query matches and the tagger fingerprint is
unchanged — and the fingerprint hashes `tag_synergies.py` plus `deck.ENGINE_THEMES`, never
card-mana.csv. That omission was a deliberate, documented non-goal (a derived file's hash
changes on every mana rebuild, so the reuse would never fire). The consequence was not
documented: on any refresh cadence faster than the window, the stale tags survived until
something else forced a rebuild. Here they survived until an unrelated tagger edit did.

**The opposite direction is structurally possible and has not fired:** a stale `freq=1` for
a keyword a new set expands onto many cards would SUPPRESS a real mechanic's tag for a
cycle. Nothing measures it, because nothing looks.

### The fix, and why it is not a workaround

`is_noise_keyword(kw, freq=None, corpus=None)` has always accepted an explicit corpus —
`check_keywords.py` and the tests pass one. `tags_for` was the single caller that did not
thread it. It now does, and `build_pool` computes frequencies from **its own fetched
corpus**, which it already holds in full (`fetch_all` completes before any row is built).

That is strictly more correct rather than merely earlier: the floor now describes exactly
the population being tagged, instead of a different file that happened to sit nearby. It
also dissolves the non-goal — the noise floor no longer depends on anything outside the
tagger fingerprint, so there is nothing left to hash.

**Verification: a full `--all --refetch` rebuild changed 0 of 15,977 Synergies cells.**
That is the result to want. The two corpora agree while they are in sync, so the change is
a no-op today and only bites when they diverge — which is the bug.

**CORPUS SIZE DECIDES WHETHER THE FLOOR ENGAGES, and the two scopes straddle the
threshold.** `_NOISE_MIN_CORPUS` is 5,000; measured 2026-09-09, `--all` returns 15,977
cards and the Standard-only default returns **4,887**. So a narrow build now sits just
below the floor and emits every keyword unfiltered. That is the guard behaving as its own
comment describes — "a small corpus degrades to today's behaviour, never a confident wrong
one" — and judging a Standard-only pool by the full Arena population is scoring one
population with another, the very thing this change removes. But 4,887 against 5,000 is
close: a Standard rotation can move the narrow build across the threshold in either
direction, so read a narrow pool's bare keyword tags as unfiltered by default.

### The fingerprint missed two inputs, and a blank one read as a match (BS11-26, 2026-10-02)

`tags_for` strips reminder text with `lib.REMINDER_RE`, which had moved into lib.py, so a
reminder-regex edit re-tagged the pool while the hash of `tag_synergies.py`'s bytes stayed
the same; and `row_for`'s Legalities cell is joined from `POOL_FORMATS`. Both are hashed
now. Separately, a run whose fingerprint could not be computed stamped `""`, and the next
failure's `""` compared EQUAL — reuse forever, the opposite of the rule the function's own
comment states. `read_stamp` now reads a blank third line as unknown (rebuild once), and
an uncomputable current fingerprint counts as changed. The fingerprint VALUE changed with
this fix, so the first `make refresh` after it rebuilds the pool once — expected.

## [G-19] `card-wishlist.csv` is UNOWNED craft targets

**`card-wishlist.csv` is UNOWNED craft targets**, separate from the owned library
and the full pool. `wishlist.py --add <arena-export>` appends a batch, enriching
each card (Rarity/Color/Type/text/Synergies) from `card-pool.csv` with a Scryfall
fallback — double-faced cards are stored under their **full `Front // Back` name**
(matching the pool) so joins work, unlike the library's front-name convention.
`--by-set` is the pack/gem-optimization view (wishlist cards per set by rarity);
`--budget "9M 10R 38U 48C"` turns a wildcard budget into an optimal craft plan
(top `combined` per rarity cap + alternates + an import block — optimal because Arena
wildcards are strictly per-rarity, so the problem separates and top-K per rarity IS
the answer). **`--budget` is the SPEND view, so every check `--rank` runs has to
appear here too** — it was computing each pick's `rot` flag in `_rank_scores` and then
discarding it at print time, so a 3-slot uncommon budget came back with TWO cards
leaving Standard and no warning. Same shape as the `suggest --lands` legality bug: the
recommender that actually costs you resources was the one missing the check.
**The filter flags (`--set`/`--rarity`/`--color`/…) now apply to `--rank`/`--budget`/
`--by-set`**, which previously dropped them silently — `--budget "3R" --set TMT`
planned against the whole wishlist and returned FIN cards. The maintenance commands
(`--suggest-targets`/`--audit-targets`/`--seed-power`) deliberately keep the FULL list,
since auditing a filtered subset would report "clean" while leaving the rest unchecked.
A filtered view is **normalized against the whole wishlist** (`_rank_scores(rows,
keep=…)` scores everything, then filters): `fitN` is `pri` scaled to the max in the
scored set while `power` is not rescaled, so scoring only the subset inflates fit
relative to power and can genuinely reorder the picks — the normalization denominator
is a property of the CORPUS, not of the view. `--seed-power`
first-passes BLANK `Power` cells with a heuristic estimate (rarity floor + roles;
review it — the classifier undersells bombs); `--owned` flags cards you've since
crafted so you can prune them (or feed them to `reconcile_crafts.py`). `--add`
marks a **CONDITIONAL power** as `pow~` in `--rank`: a rarity+role seed grades a card in
ISOLATION and structurally cannot price one that scales with YOUR deck (X-cost, kicker,
exhaust, warp, landfall, "equal to …", "for each … you control"). Every Power that needed
hand-correcting in practice was this class — Repulsive Mutation seeded near-zero though
its counter is unconditional once the threat is big, Mona Lisa at 2.5 though she's a
3-mana rock that taps for 3, Procrastinate at 1.0 though twice-X stun counters lock a
creature for four untaps. The flag fires **even when Power is filled**, because the CSV
records no PROVENANCE — a value may be a `--add` auto-seed rather than a hand grade. It
says "verify from text", not "wrong". `--add`
**auto-seeds a heuristic `Power`** on the newly-appended rows (so a fresh card
never ranks at a 0.0 blank — the Elf engine and the Dino/Enchantress batches each
sank until graded; review the estimate and hand-adjust the bombs). `--audit-targets`
flags any card whose **Target deck can no longer cast it** (color/theme drift after
a retune — e.g. Neriv orphaned when deck 14 went Mardu→Rakdos) or has blank Power;
it's also folded into `check_all` as a **soft, non-gating warning**. The castability
check is **hybrid-aware** (`_pips_castable`, unit-tested): it reads the card's mana
cost and treats a hybrid pip as payable by either color, so a `{W/U}` card (Sun-Spider)
isn't false-flagged as off-color in a W/B deck — matching deck.py's own castability
lint rather than the raw color-identity subset. `--rank` shows
a **`state`** column (target deck's tier·remaining-crafts, ★ = this card helps
*finish* a near-complete deck) so "upgrade a BUILT deck" reads apart from "build an
UNBUILT one" — the strategic overlay the raw score can't show. `--rank` and
`--budget` **exclude cards you already own** (DFC front-name aware) so a craft plan
never tells you to craft what you have (audit F19); a **non-numeric or non-finite**
(`nan`/`inf`) `Power` is flagged `pow!` (scored 0.0 but surfaced, not silently sunk —
audit F9/A10); and
re-running `--add` on a batch **re-enriches** rows that were added name-only during
an earlier Scryfall outage instead of skipping them as dupes (audit F20).
`Target`/`Note`/`Power` are hand-annotated: `Target` is a
deck id / `general` / `concept: …`; **`Power` is a 1–10 hand-graded constructed-
power score** that `--rank` blends 50/50 with theme fit — plus a **bounded
cross-deck reuse (breadth) bonus** (the `use` column, ★ at ≥3; guarded as
bounded/capped by `check_rankings` anchor 5) so a multi-home craft outranks an equal
fit+power one-deck sidegrade — into a `combined` score
(an idf theme model can't see raw power, so bombs like Doctor Doom get buried
without it — the Power column is the fix; the artifact exposes a live fit↔power
slider). **Lands rank on a different axis:** a land has no synergy themes, so
theme fit would sink it — `--rank` instead rates a land on **manabase value** for
its target deck (how much of the deck's colors it produces, +untapped bonus, on
the same 0–10 scale) and blends *that* with `Power`, tagging it `manabase (land)`.
So a dual/verge that fixes a two-color deck ranks as the upgrade it is instead of
bottoming out under spells; the same dual pointed at a mono-color deck stays low.
The wishlist CSV itself isn't gated by check_all, but the **ranking
model is** — `check_rankings.py` (run inside check_all) guards the specific-theme
cutoff so a scoring change can't silently reclassify a real tribe as "generic".

**2026-08 (batch 6): the Power scale is now range-enforced at rank time.** The
NaN/inf guard (audit A10) and the non-numeric flag (F9) both existed, and a large
FINITE typo passed straight between them: `_rank_scores` now treats a Power outside
0–10 exactly like those (flag `pow!`, score 0.0, named in the ⚠ report). The
incident that earned it: **15 live cells carried 0–100-style grades** ('84', '78',
'74', '66', '60', '52'…) — an entire batch apparently graded on the wrong scale —
and because `combined` blends power at 50%, they didn't just distort the ranking,
they LED it: Pensive Professor sat at #1 with combined 42.3 on a 0–10 scale, so
every `--rank` and `--budget` run was steering wildcards by mis-scaled cells. The
flag replaces a silent over-rank with a loud under-rank; the cells are hand-grade
data (G-17) and stay yours to re-grade — `wishlist.py --rank` lists all 15.

**2026-09-08 — CRLF.** `card-wishlist.csv` rows end in `\r\n` (Python `csv`'s default
terminator). A scripted one-cell retarget written with `lineterminator='\n'` produced a
164-insertion / 164-deletion diff; rewriting with the default terminator made it one line.
`wishlist.py`'s `_write` already uses the default — route edits through it.

**BS11-34 (2026-10-02) — `--target` and `--set` were SUBSTRING filters.** The Target cell
holds deck ids (`14; 40a`), so `--target 4` matched every deck id containing a 4 — 14, 40a,
54 — and `--set M` matched every set code with an M in it. `_target_tokens` now splits the
cell on `;`/`,`, strips zero padding (G-82's `06` = `6`) and matches the requested ids as a
token SET; `--set` compares the code exactly. `--note` stays a substring search on purpose —
a note is prose, and a word inside it is exactly what you are looking for.

**Re-adding a listed card (2026-10-07).** A name-only line matches the listed row by NAME
(it used to append a duplicate, because the dedupe key carried the input's set/collector),
and `--target` on a re-add APPENDS the deck id rather than being dropped — see G-82.

**The deck view of `--by-set` (2026-10-20, tooling batch 5).** Asked "which packs serve decks 84–86", the
wishlist could answer for 35 of the 96 cards those decks were missing; the other 61 were never wishlisted.
`deck.py wildcards --by-set [--decks …]` groups the shared-collection shortfall (a card short in several
decks counts once, at the most any deck needs) by the set each deck line names. `wishlist --by-set` stays the
view of the wishlist itself.

**A pasted printing is validated (2026-10-23, deck-89 tooling Batch 1).** `--add` stored the line's
`(SET) COLLECTOR#` verbatim, so a hand-typed `1 Polukranos, Unchained (THB) 226` became a row for a
printing that does not exist (real: 224) — G-65's never-hand-write rule with no check behind it on
this writer, caught only by reading the row back. A pool-enriched add whose printing neither the pool
nor the library holds now stores the pool's printing (what `deck.py resolve` emits) and prints the
change after the write; an owned alternate art the library holds is kept. Validation reads
`deck.known_printings`, the index INV-04's printing check uses, so a deck line and a wishlist row
cannot disagree. `check_all` soft-sweeps older rows (`wishlist.printing_issues`): 1 live hit at
landing, Pinnacle Starcage (EOE) 33 against a resolved 27. Known edge: re-adding a line with the
same wrong printing as a stale row dedupes on the CORRECTED key, so it appends beside it.

## [G-20] Auto-targeting a wishlist batch: trust STRONG, judge `review`

**Auto-targeting a wishlist batch: trust STRONG, judge `review`.** `wishlist.py
--suggest-targets` scores each card's deck fit by **theme rarity (idf)** so broad
decks stop acting as catch-alls: naive theme-overlap over-assigns to 5-color
decks (17) and many-themed decks (21 Gastromancer) because *generic* themes
(etb/counters/tokens/lifegain/sacrifice) are central to nearly every deck and
carry ~no signal — only a *specific* theme (food, earthbend, firebending, Ninja
`sneak`, reanimator, Merfolk, …) is a confident match. Evergreen keywords
(trample/deathtouch) are excluded from the signal (they'd else fake a match).
Workflow for a new batch: `--add` → `--suggest-targets --write` (fills only
blank Targets with STRONG/ok picks) → text-review the `review` cards (generic/
multi-home/new-concept — the tag heuristic genuinely can't place these). This is
why the first batch's 21/17 buckets needed a manual text pass and were trimmed.


## [G-21] `card-pool.csv` carries a `Legalities` column

**`card-pool.csv` carries a `Legalities` column** (`;`-joined formats a card is
legal in) so `deck.py suggest` filters craft picks to the deck's `#: format:`
by default (override `--format` / disable `--any-format`). It's captured free
during `build_pool.py`, but a pool built before the column exists lacks it —
`suggest` then warns and shows all until you rebuild. `pool.py --legal <fmt>`
uses the same data.


## [G-22] `deck.py suggest` scopes by castable colors, not identity

**`deck.py suggest` scopes by castable colors, not identity.** It builds the
deck's colors from the declared `#: colors:` (else mana costs), so a card's
off-color *activated abilities* (e.g. Super-Skrull's `{4}{R}`) don't surface
uncastable picks. Run it both ways: `--owned --limit 0` scours the collection
for 0-wildcard upgrades already owned; `--unowned` lists craft targets. Picks are
ranked by theme fit **plus the same impact-role credit `cuts` uses** (`_role_credit`),
so among on-theme options a removal / card-advantage / ramp / cost-reduction / payoff
card outranks a same-theme vanilla body instead of being buried by tag overlap alone.
That ranking is now **needs-aware**: the role credit is **saturation-discounted** (the
8th removal spell is worth far less than the 1st, so `suggest` stops recommending an
effect the deck is already deep in and `cuts` ranks a redundant piece as more cuttable
while protecting a scarce one — #1); the score is nudged by a bounded (±15%) **curve
factor** that gently favors filling a thin CHEAP slot and penalizes an over-full one
(#2); and a modest **power co-signal** (the wishlist's rarity+role seed) surfaces an
owned/craftable BOMB with only modest theme overlap without pulling in off-theme junk
(it only re-ranks WITHIN the on-theme set — #6). All three are BOUNDED modifiers on the
dominant theme-fit signal, gated by `check_suggest.py` so they can't silently reorder a
tuned deck.

**Raw rank is not comparable across decks (2026-10-23, deck-89 tooling Batch 4).** Deck 89's chosen adds read
"median 1678, four times the roster's 433", which was taken as a ranking failure and planned as a fix. Normalised
by the candidates each add was ranked among (`Add Of`), deck 89 sits at a median 0.206 against the roster's
0.208 — the same. Raw rank tracks candidate-pool size at r = 0.585 over 79 decks with n ≥ 8 (a Historic Brawl
deck ranks against ~8,100 candidates, a Standard deck ~2,000); the hypothesis that many generic central themes
dilute fit measured r = 0.136 against a ±0.225 noise band. `add_rank_stats` gained `median_pct` and `feedback`
prints it; the raw figures this rule cites are unchanged, so the G-22 figure gate is untouched.

## [G-23] `deck.py engines <id>` grades a deck's two-sided ENGINES

**`deck.py engines <id>` grades a deck's two-sided ENGINES** (enabler ↔ payoff, #3).
A synergy tag says "sacrifice" is in the deck; it can't say which cards FEED the engine
(outlets/fodder) vs PAY IT OFF (death triggers). `engines` classifies each card's text
as enabler and/or payoff for the engine themes (sacrifice, counters, tokens, graveyard,
lifegain, food) and flags a lopsided engine — the ⚠ fires only off the trustworthy
PAYOFF side ("payoffs but NO enablers" = dead payoffs; "payoff-heavy" = under-enabled),
since enabler cues are broad; `deck.py stats` surfaces the flag inline. It's a shortlist
that prints the card lists — read them, the classifier is heuristic. **Two combat-/self-
fed false-positive classes are now discriminated (guarded by `check_engines.py`):** a
**`sacrifice` "whenever ~ dies" DEATH trigger** is split from an outlet-dependent "whenever
you sacrifice" payoff and is COMBAT-FED — exempt from the dead-payoff ⚠ once the deck fields
≥`_COMBAT_FED_MIN` (6) creatures (so a go-wide/deathtouch deck that trades constantly no
longer reads as "payoffs sit dead" — the deck-31 misfire); and **`graveyard` self-recursion**
(flashback / escape / disturb / unearth / harmonize / jump-start / retrace / aftermath /
"cast from graveyard") counts as its OWN enabler, so a flashback-heavy yard isn't flagged
"payoff-heavy" (the deck-9 misfire). The fix is SURGICAL: a genuine thin-enabler signal —
e.g. many "N cards in your graveyard" *value* payoffs with few active fillers — still flags,
because combat fills the yard only slowly there (unlike an immediate death trigger).

### 2026-08-28: a graveyard engine has TWO OWNERS, and the two sides disagreed about which

`ENGINE_THEMES["graveyard"]`'s **enabler** cues are ownership-BLIND — `\bmill\b` and
`discard[^.]*card` match "each opponent discards a card" and "target opponent mills three"
— while its **payoff** cues are own-scoped: `from your graveyard`, `cards? in your
graveyard`. A card paying off from *their* yard ("cast … from that player's graveyard")
matches nothing. So a deck built to fill the OPPONENT's graveyard and cast out of it
counted every enabler and zero payoffs: decks **44 and 44a both read "12 enablers, no
payoff — your engine has no reward"** while fielding four working payoffs apiece (both
Tinybones, Shark Shredder, Hama).

Fixed at the `engine_balance` caller, deliberately **not** in `ENGINE_THEMES`: that dict's
VALUE is hashed into the pool build stamp (G-18/K-10), so editing it defeats the freshness
reuse and forces a full pool refetch — too high a price for a reporting bug.

**Two corrections the first version needed, both found by measuring instead of shipping:**

1. **The crime reminder text was matching.** "Targeting opponents, anything they control,
   and/or **cards in their graveyards** is a crime" contains the literal phrase
   `_GY_NEED_OPP_RE`'s third branch looks for, so every crime card read as needing an
   opponent's yard populated — measured on four (Servant of the Stinger, Rattleback
   Apothecary, Riverchurn Monument, Deepmuck Desperado). This is precisely the trap
   `role_coverage_flags` already records for Ward's reminder tripping the Counter cue, and
   `_REMINDER_RE` already existed to strip it. Side benefit: one spurious zone-conflict ⛔
   disappears roster-wide (3 → 2 — deck 31's Raven Eagle was firing on three reminder-text
   "dependents").
2. **"Needs their yard" ≠ "consumes their yard", and only the second is a payoff.**
   Riverchurn Monument mills "cards equal to the number of cards in their graveyard": it
   genuinely wants their yard full — so the broad predicate keeps it, and the zone-conflict
   flag is right to — while it FILLS yards, which is the enabler role. Counting it as a
   payoff inverted its role. Hence the split into `_GY_CONSUME_OPP_RE` (cast/play/return/
   exile **from** their graveyard) alongside the broad `_GY_NEED_OPP_RE`.

Roster diff: **10 verdicts move, all graveyard, all upward**, with the two heist decks
flipping off the false "no payoff". `engines` is report-only, so no graded axis moves.

**The caller pin needed a specific deck.** 44a scores 4 payoffs under *either* predicate,
so a test written against it passed with the broad version restored; deck **51a** (9 vs 12)
is the one that can tell them apart. A pure-function anchor cannot see whether a caller
asks (G-40) — and neither can a caller test on a deck where the two answers coincide.

### The mirror gap, same session: nothing gate-checked a PROPOSED add

`target_counts` (G-66) answers "does this deck hold what this card's text asks for" — for
cards **already in the list**. Nothing ran it on a card being *recommended*, so
`redundancy`'s virtual-copy planner offered **Party Dude** (draws only when an OPPONENT's
artifact dies) and **Agent Maria Hill** (needs a teamwork cost the deck has none of) as
card-advantage copies for deck 6 — two of four picks, each drawing exactly zero.
`unmet_gate_note` closes the wiring.

**It is a PARTIAL fix and the residual is the interesting half.** Neither motivating card
is caught, for two different and defensible reasons: "pay a teamwork cost" triggers are
**n=1 in the entire pool** (a gate family for one card is the over-fitting the 2026-08-19
triage declined), and Party Dude's condition is about the **opponent's board**, which no
deck-content gate can answer — it is outside `target_counts`' model, not a hole in it. The
wiring was verified live rather than left as dead code (G-53): it reports Hobbit Hole's
Halfling gate as 0 against deck 6.

**Counters payoffs that never say a counter is going ON (2026-10-23, deck-89 tooling Batch 3).** Every payoff cue
read the act of placing a counter, so a card that rewards a creature for HAVING one — Bushmaster's "each other
creature you control with a +1/+1 counter on it has deathtouch" — and the doublers that say "counters" without
"+1/+1" (Doubling Season, Vorinclex) were enablers or nothing. Deck 89 read 15 enablers / 1 payoff; now 15 / 4.
Roster: 25 decks' counters payoff counts rose, 0 flags changed. These strings live in `ENGINE_THEMES`, which the
pool build stamp hashes by VALUE (G-18), so the next `make refresh` rebuilds the pool once; the tagger extracts only
`\b`-wrapped literals from these patterns and the new ones carry none, so no pool tag changes.

## [G-24] `deck.py stats` also prints an INTERACTION PROFILE

**`deck.py stats` also prints an INTERACTION PROFILE** (#5): the raw interaction count
treats all removal alike, so `stats` breaks it down by SPEED (instant vs sorcery) and by
whether it can answer a NONCREATURE permanent (planeswalker / enchantment / artifact),
flagging "all sorcery-speed" or "no noncreature answer" — measured, not eyeballed.

**2026-11-30 — a FLASH GRANT is disclosed beside the instant count (deck 110).** Gandalf the
White reads "you may cast legendary spells and artifact spells as though they had flash", so
all twelve of deck 110's sorcery-speed answers (every one an artifact or a legend) can be cast
on the opponent's turn once he is in play; the profile said "1 instant-speed" and nothing
else. `_flash_grant_classes` reads the class list off a PERMANENT's text ("spells this turn"
and "this spell" are one-shots and do not match), `_flash_class_covers` matches it against
each sorcery-speed answer's front-face type line (`noncreature` and `historic` are handled;
any other class word is a type or subtype), and the line prints `(+N with <card> in play)`.
It is never added to the instant count, since the granter must be on the battlefield first,
and the all-sorcery warning still fires, naming the granter. Roster: 10 decks show a grant.

**2026-11-30 — a removal PERMANENCE split (deck-110 plan batch 4, report-only).** The owner ruled
that temporary exile stays removal: whether ANY answer sticks depends on the opponent's cards (a
destroyed creature can be reanimated, an exile-until-leaves comes back when its source dies). So
the nuance is disclosed, not graded. `removal_permanence` puts each interaction piece in one
category by the FIRST shape in `_PERMANENCE_ORDER` that matches, the qualified shapes tested
before the plain exile they contain: temporary (returns on a set turn) · until-leaves (including
the old "when this leaves, return the exiled cards" wording) · to hand (mass bounce) · library
top · library bottom/shuffled · neutralized in play (an aura lock, lost abilities, stun, a steal)
· permanent exile (including "if it would die, exile it instead") · to the graveyard (the
default: destroy, damage, sacrifice, -N/-N, fight) · counter. A sentence about a CARD in a
graveyard (Sundering Archaic's tuck) and a blink of your own creature (Go Ninja Go) are skipped.
`stats` prints the split and names the undoable pieces with what undoes them.
**Measured on the roster (566 distinct interaction cards):** graveyard 419, exile 43, counter 38,
until-leaves 27, neutralized 25, library top 4 / bottom 3, temporary 3, hand 3, unread 1. Every
non-graveyard row (147), every graveyard row without a destroy/damage cue (133) and a random 45
of the other 286 were read: **5 misreads**, all multi-mode cards whose first matching shape is
not the main mode (Nicol Bolas, God-Pharaoh's −12 exile over his −4; Sorin of House Markov's
−6 steal over his −1 damage; Abyssal Harvester exiling its OWN tokens; School Daze's "Fight
Crime" mode NAME read as a fight; Ajani, Strength of the Pride unread). The first draft had 9
more, fixed before landing: "loses all abilities until end of turn. Destroy those" (Day of Black
Sun), a SELF-untap clause (Grimgrin), "their owner's hand", and a graveyard-COUNT sentence
("cards in your graveyard") that the skip had removed whole (Quag Feast, Cloud of Darkness).
**Deck 110 was the worked case and the plan's claim about it was WRONG**: the plan said most of
its removal was until-leaves; the split reads 8 to the graveyard, 3 until-leaves, 1 temporary.
Never a `tier_band` term (pinned).

**2026-11-30 — what REPEATS enters-trigger removal (deck-110 plan batch 5, report-only).** An
interaction piece whose answer sits in its own enters trigger answers again every time it enters
again, and nothing said which cards make it do that. `enter_removal_pieces` takes each own
`When(ever) this … enters` line (plus a modal trigger's `•` mode lines) and keeps the card when
that line alone carries an interaction role through `classify_roles`; a trigger gated on being
CAST ("if you cast it", "if {R}{R} was spent to cast it": Crystalline Entity, Vibrance) is left
out, since a copy, a blink or a return never meets it. `removal_repeaters` reads six shapes:
- a trigger **doubler** through `doubler_axes`' own `triggers` pattern, kept only when its event
  is ENTERING ("if a legendary permanent or an artifact entering causes…": Gandalf the White,
  Panharmonicon) or unscoped ("a triggered ability of a legendary creature you control"), with
  its power (`doubler_restriction`) and type (`doubler_type_scope`) scope; a dying / attacking /
  drawing / life-gain doubler (Teysa Karlov, Isshin, Krang, Dr. Beverly Crusher) and one scoped
  to the EQUIPPED creature or what is attached to it (Wizard's Staff, Cloud) are not repeaters;
- a token **copy** when an artifact or creature enters (Ultron, Artificial Malevolence);
- a permanent-**spell copy** ("whenever you cast an artifact spell, … copy it": Iron Man,
  Bleeding Edge, Mendicant Core); a copier that needs the spell to TARGET (Shiko and Narset) or
  names no permanent type is not one;
- **enter as a copy** (Dominion Saboteur); graveyard-to-battlefield **recursion** of another
  card (Salvation Engine; a card returning ITSELF, Bloodghast, is not); an own **blink**.
Each names the card types it reaches ("a noncreature, nonland permanent card" reaches no
creature, Builder's Talent), and a piece counts only when its front type line carries one.
`stats` prints the line whenever the deck has a piece, `tier` only when something repeats one.
**Measured on the roster (149 decks):** 111 hold a piece (116 distinct cards), 53 hold a
repeater (68 distinct). The first pass read 27 wrong repeaters (event-scoped doublers, land and
self recursion, the Staff), all fixed before landing; of the 68 left, Roaming Throne is
over-broad (its chosen type is unknowable, so it reaches every creature). Deck 110: 7 pieces,
all reached by Gandalf, Ultron, both spell copiers, Dominion Saboteur and Salvation Engine, and
Xho Cai's blink reaches the one creature (Vault Guardsman). Never a `tier_band` term (pinned).

**2026-12-01 — reach by TYPE, and a MIX flag (deck-110 plan batch 6, report-only).** The profile
counted one lumped "can answer a noncreature permanent" figure from `_NONCREATURE_ANSWER_CUES`,
which missed "damage to target creature OR PLANESWALKER" (Road Rage, Bite Down, Wrath of the
Bloodmane), Vehicle answers (Ride's End) and "up to one OTHER target nonland permanent", and
credited a graveyard artifact card (Brilliance Unleashed) and a "destroy each other creature"
sweeper. `answer_types` reads each sentence that carries a removal verb and collects the type
words it names, skipping "this <type>" (the card itself), a type followed by "card" or "you
control", and "a permanent left the battlefield" / "destroyed this way"; "it" after a tap carries
the previous sentence's target; "any target" and a bare "targets" reach creatures and
planeswalkers. The profile's noncreature figure now comes from the same parser, so the two
cannot disagree: it changed in 78 of 149 decks (deck 110 5→7, deck 48 4→3, 48a 5→7, prose
re-grounded). `stats` prints `Answers by type` with counters, sweepers and removes-for-good as
COUNTS, and flags a thin MIX when a deck with 5+ pieces is 80%+ creature-only or holds at most one
noncreature answer: 7 of the 139 such decks (06, 10, 14, 39, 56a, 62, 87), beside the 3 deck-20
lists the zero rule already flags. Sweepers, counters and removes-for-good stay counts because as
flags they fired on 70, 94 and 89 of 139 decks. **Residual:** a multi-mode walker's
ultimate is read only when nothing else answers.

**2026-12-01 (follow-on) — the removal-upgrade lane reads the same parser, and the cue list is
retired.** `interaction_traits`' scope axis (G-31's upgrade lane in `suggest-homes`) still read
`_NONCREATURE_ANSWER_CUES`, so `stats` and the lane disagreed about which answers reach past
creatures. It reads `answer_types` now and the cue list is deleted (its two pinning tests moved
onto the parser). Measured over 1,379 pool instants and sorceries against 146 decks: 167
candidates newly read as wide (a random 25 read, all real: "creature or planeswalker" damage,
Vehicle removal, divided "targets", control steals) and 3 stopped (Gix's Command, Scrollshift,
Brilliance Unleashed, none a noncreature answer); the weakest answer changed in 5 decks (55,
56, 84 Boros Charm → Valorous Stance; 61 Ride's End → Run Over; 99 70,000 Light-Years →
Spectacular Tactics), and the at-most-two upgrade rows `suggest-homes` shows changed for 74
candidates (5%). Two parser reads were tightened on the way: "exiled" is not the verb `exile`
(Housemeld read as an enchantment answer), and only a TAP carries its target into the next
sentence, while a copy's object is what is copied, not answered (Mythos of Illuna).

## [G-25] `deck.py stats` / `tier` measure a PROTECTION axis

**`deck.py stats` / `tier` measure a PROTECTION axis** — "can this deck protect the
permanent it wins with?" Nothing asked that before: `stats`, `quality` and `tier` all
counted interaction and card advantage, so an all-in single-threat deck with ZERO
ward / hexproof / indestructible in 60 cards looked healthy, and the gap had to be
found by hand-grepping the deck list. `role_tally` now returns **`protection`** via
`protection_effects()` — deliberately NARROWER than the "Protection / trick" role,
which lumps a combat pump ("gets +2/+2 until end of turn") in with a real answer to
removal. `regenerate` is excluded on purpose: "It can't be regenerated" is boilerplate
on removal spells, so keying on the word would score half the format's removal as
protection. A **zero** is flagged in both views, naming the `#: protect:` build-arounds
at risk. It is REPORTED, never fed into `tier_band` — that formula is anchored by
`check_tier.py`, and a new term would silently re-grade the roster. It found 5
zero-protection decks on first run (2, 37/37a/37b, 40), three of them with `#: protect:`
headers.

**2026-10-07 — the TEMPO line, and BOUNCE leaves interaction.** Stuns and one-turn taps were
excluded from interaction on the permanence argument (BS10-02) and so counted nowhere: a deck
built on them read as answering nothing. `tempo_effects` (bounce / stun / tap, reminder-stripped,
checked in that order, one kind per card) now feeds a `tempo` count in `role_tally`, counted only
for a card with NO interaction role — the complement of the axis, so a steal Aura that also stuns
stays one interaction card. It is printed beside protection in `stats`, `tier` and `quality` and,
like protection, is never read by `tier_band` (a test pins that the band ignores it).

Single-target bounce was the inconsistent case: it hands the card back after a turn, which is the
same line, yet 167 of the pool's 194 bounce cards scored `Removal (spot)`. The owner moved it
(2026-10-07). Measured on the roster, asserting zero errors: 19 decks' interaction changed (17
down from bounce, 2 up from steal Auras), card advantage 0, **8 tier floors moved down** (18,
40a, 47 and 51 A→B; 22, 22-standard-brawl, 67 and 68 B→C) against a simulation that predicted 6 — its
narrower regex missed the multi-target ETB form. No claimed letter ends up two bands above its
floor. 15 decks' `#: tier:` figures were re-grounded the same day. MASS bounce stays a Sweeper: a
whole board returned is not a one-card tempo play, and that call was the owner's to revisit.
The bounce cue also left `_INT_CUES`, so a bounce card is not reported as an interaction
under-read; `check_roles.zero_role_cards` and the `unclassified` list skip a tempo card, which
is seen, just not as a role.

**Hand attack, 2026-10-25 — the tempo line's second sibling.** `hand_attack_effects` reads
`_HAND_ATTACK_RE` on reminder-stripped text: an opponent or each player discards, a card is exiled
from an opponent's hand, and the reveal/look-then-take forms (Thought Rattle's discard sits a
sentence after the reveal, so that branch allows up to 120 characters on one line). `role_tally`
publishes `per_role["hand_attack"]`, `deck_quality_vector` carries `hand_attack`, and `stats`,
`quality` and the `tier` vector line print it; a test pins that `tier_band` ignores it. Measured:
236 pool cards, a 15-card sample all genuine; 14 of 127 decks run any (p50 0, p90 1, max 19, deck 70).
Counting a hand-attack card with no other interaction role AS interaction would raise interaction in
9 decks and move **0** tier floors. It stays report-only as the owner's call, not because the number
forbids it.

**2026-11-30 — two more TEMPO kinds: a one-turn steal and "can't block" (deck 110).** Grilka
("gain control of target creature … until end of turn") and There and Back Again's chapter I
("target creature can't block") read tempo 0. The steal pattern needs "until end of turn", so
a permanent steal stays interaction; "can't block" does not match "can't BE blocked". Pool:
44 steals, 48 can't-block cards that had no interaction or tempo role. Roster diff: 15 decks'
tempo rose (11 can't-block, 2 steal, 2 both kinds), 0 interaction, card advantage or tier
floors moved. Tempo counts only cards with no interaction role, as before.

**2026-11-30 — three or more STUN counters moved from tempo to interaction (owner's call).** One
stun counter is a turn of tempo; N counters keep a tapped creature down for N untap steps, so
3+ (and X) now score `Removal (spot)` and leave this line, since tempo counts only cards with
no interaction role. Measurement and scope in K-12's long form.

**2026-12-01: shield counters are invisible to this axis.** Proud Pack-Rhino ("put a shield
counter on target permanent") and Cloudsculpt Armorer ("put a shield counter on target artifact or
creature") both left deck 110's protection at 4 in a swap preview, though a shield counter stops
the next damage or destroy effect, which is exactly a wrath answer that Padeem's hexproof is not.
`_PROTECTION_RE` names hexproof, indestructible, ward, protection from, can't-be-targeted,
counter-a-spell-that-targets and phasing. Not widened: a shield counter is one-shot and lands on
ONE permanent, so whether it belongs beside a team-wide hexproof grant is a scope question to
measure (pool count, roster diff) before deciding.

## [G-26] `deck.py tier <id> --audit-rationale` catches a STALE tier argument

**`deck.py tier <id> --audit-rationale` catches a STALE tier argument** — and its
SUPPRESSION RULES are the delicate part, because a citation is often legitimately not
a claim about the current list. Two families, both windowed ±140 chars:
`_HISTORY_CUES` (the card left / was held out) and **`_COMPARISON_CUES`** (the sentence
changed subject — `path to`, `vs`, `unlike`, `distinctness`, `consider`), plus an exact
mask of every **roster DECK name**, since a deck name that is also a card name
("Blood Price", "Sacrifices") read as a stale citation whenever one deck's prose named
another for contrast — which is what the distinctness prose is FOR. Getting these wrong
is asymmetric: a false positive is noisy and gets noticed, a **false negative is
silent**. One did hide for a while — a bare `over` in `_HISTORY_CUES`, which matched
"card advantage 9 **over** a 2.86 curve", the house phrasing for a quality vector, so
the cue meant to catch a PAST figure was suppressing the sentence that states the
CURRENT one. Deck 43 quoted interaction 10 against a live 8 and the audit said clean.
Removing `over` then exposed the case it had been covering by luck — a figure written
as a TRANSITION (`card advantage 0→1` states the OLD value first), now handled
explicitly by **`_ARROW_AFTER`**. Keep these cue lists NARROW and let the roster-wide
sweep be the check.
**A SECOND, larger false negative had the same shape, and the root cause was reusing
ONE rule for two different questions.** A CARD citation and a FIGURE go stale
differently: a card is history when the SENTENCE is about a change ("Essence Scatter
became hard counters"), which is why its ±140-char sweep for any change-word is right;
a figure is history only when **the NUMBER ITSELF is stated as past**. Running the
card rule over figures meant ordinary domain vocabulary suppressed live claims — and
`remov\w*` (in the list to catch "removed") matches **"removal"**, the commonest noun
in a rationale arguing about interaction. `"The floor reads A on interaction 9 … five
surplus REMOVAL spells were traded"` was silenced by its own subject matter. So were
`"…interaction 13 … THE PAYOFF IS THE ONE CRAFT TARGET"` and `"\"restore the
interaction\" WAS not the whole fix … At interaction 6"`. Figures now go through
**`_figure_is_history`**: BACKWARD-looking only, ~24 chars, for past-tense language
directly governing that number (`was`, `up from`, `it cited a 2.65 curve`), plus the
arrow and a tightened comparison window. Separately the avg_mv pattern read only
`curve of 2.44` / `avg MV 2.44` while the rationales write **`a tight 2.44 curve`** —
14 uses against 1 roster-wide, so that half of the audit was decorative. Both fixed
together surfaced **13 stale figures across 10 decks** where the audit had reported
clean, with **zero** false positives on the roster sweep. The lesson generalizes past
this file: when one predicate serves two callers, check that the QUESTION is the same,
not just the shape of the data.
**The residual that fix left was a REVERSED claim, now closed by `_cites_as_arriving`.**
A replacement names TWO cards and only one of them may legitimately be absent:
"Essence Scatter became hard counters" documents a card that LEFT, but `"Spell Pierce
was CUT for Shriek, Treblemaker"` names Shriek as the card that came IN — so when that
swap was reverted the sentence asserted a swap that no longer existed, and the audit
reported the deck clean through both directions because "CUT" sat adjacent either way.
The check now un-suppresses a citation on the ARRIVING side of a directional cue
(`cut/traded/swapped/exchanged … for X`, `became X`, `replaced by X`, `+X`), closed by a
DEPARTING marker (`over Y`, `instead of Y`, `-Y`) since "+A (over B)" names both sides.
**A THIRD sweep found the audit had been reporting the whole roster clean while TWELVE
figures were stale — and this time the misses were in the PATTERNS, not the cues.**
Three independent holes, all the same shape. (1) **Parenthesised figures.** The prose
writes `interaction (3)`, `interaction total (3)`, `card advantage is thinner (3)`,
`curve (2.81)`; the patterns demanded whitespace then digits, so every one was invisible
— eight sat on the roster and deck 23 reported clean while quoting a 3.6 curve against a
live 3.47. (2) **Number-first figures.** The roster writes `7 interaction` far more often
than `interaction 7` — 13 interaction figures, 3 card-advantage, 1 protection, none ever
read. This is EXACTLY the avg_mv miss already recorded two paragraphs up ("14 uses
against 1 roster-wide"), repeated on the three axes the tier floor is actually computed
from, which is the argument for fixing a class rather than an instance. (3) **`early_drops`
was in the quality vector with NO pattern at all**, so that count could rot in total
silence; deck 23 claimed "6 one-two-drops" against a live 11.
Two false-positive classes came out of the same sweep and shaped the fix. The house style
is a number-first claim followed by a **BREAKDOWN** — "7 interaction (5 spot removal + 2
sweepers)" — so a permissive `\((\d+)` read the first SUB-COUNT as the claim and reported
four decks stale against numbers they never asserted; requiring the bracket to close on
the digits (`\((\d+)\)`) keeps the genuine cases and drops every breakdown. And a figure
inside **quotation marks** cites earlier prose rather than claiming it (deck 7's `The old
one-line reason ("thin interaction (3)") is no longer true`) — `_figure_is_history` cannot
reach that with a 24-char window and widening it would loosen every other suppression, so
it now treats an ODD count of preceding quote marks as a quoted span. All twelve findings
were UNDER-statements (live exceeded quoted in 11 of 12), so no tier letter was at risk —
but that is luck, not a property of the bug.
**The KNOWN RESIDUAL is the label side, and it is live:** the figure patterns read
`protection N` and `curve of N` / `a N curve`, so **"protection is 1"** and **"the
reported 2.57"** both sailed through on deck 42a while the real values were 3 and 2.91.
A copula or a participle between the label and the number still hides a figure. Widen it
only with a roster sweep — the gap is deliberately bounded to two intervening lowercase
words so a label cannot reach across a clause and adopt an unrelated number.
Two of MY OWN cue bugs surfaced on the roster sweep, not from reasoning: `re.I` silently
defeated the case-SENSITIVE capital that makes `+X` a card name, so the `+` in "hard
counters + a mythic finisher" read as a swap marker; and "cut for" is not always a
replacement — "two heist cards were CUT for **cause**: Doom Reigns Supreme wants five
Villains" means cut for a REASON, so the arriving card must sit immediately after the
cue (short gap, no `.;:—` in it). Both directions are unit-tested, and the roster sweep
is the check that found them — run it on any cue-list change.
**A SECOND LIVE RESIDUAL, on the CARD side: a change-cue about one card suppresses a
citation of a DIFFERENT card in the same window — even when that clause says the card
STAYS.** Deck 42a's rationale read *"Heartless Act was CUT on exactly that reasoning …
which is why Hero's Downfall and Erode stay"*, and when **Erode** was cut for Ruthless
Lawbringer the audit still reported the deck **clean**: `_HISTORY_CUES` saw `CUT` within
±140 chars of `Erode` and suppressed it. The suppression window is card-BLIND — it asks
"is there change language nearby", not "is this change language about THIS card" — and a
rationale legitimately naming a card it cut is exactly why the window is wide. What makes
this case tractable is that the suppressed clause carries the OPPOSITE of a history
marker: `stay` / `stays` / `remains` / `is kept` asserts CURRENT membership, so a
citation carrying one should be un-suppressed the way `_cites_as_arriving` un-suppresses
the arriving side of a replacement. **Not yet fixed** — per the rule two paragraphs up, a
cue-list change needs a roster sweep first. Until then, a "X stays" claim in a `#: tier:`
rationale is NOT covered by the audit; check it by hand after a swap.

**2026-08 extension — SHORTHAND is handled in both directions.** The scan matched FULL
names only, so a rationale abbreviating an ABSENT card was invisible: deck 28's
archetype cited "Gishath" after Gishath, Sun's Avatar was cut, deck 36's cited
"Okinec Ahau" after Sovereign Okinec Ahau was cut, and both audits reported clean —
two consecutive misses on the header a reader trusts first. `_shorthand_index` now
maps the comma-heads ("Gishath") and capitalized word-tails ("Okinec Ahau") of every
multi-word card name to the full name(s) they abbreviate, and `rationale_staleness`
scans the prose's capitalized 1–3-word spans against it (prose-driven, so cost scales
with the rationale, not the pool). Design points, each earned by the roster sweep that
validated the fix: an AMBIGUOUS fragment stays in the index and flags when EVERY
candidate is absent ("Okinec Ahau" abbreviates both Envoy of and Sovereign — dropping
ambiguity would have re-lost the real miss), a fragment shared by 4+ names is dropped
as an epithet; the ten GUILD names are blocklisted (four decks say "Rakdos" meaning
the color pair); the in-deck suppression gate uses PLAIN containment so "Tishana"
reads as shorthand for an in-deck "Tishana's Tidebinder" (the word-boundary rule
treats the apostrophe as in-word, and over-suppression is the safe direction); and a
citation immediately followed by a negation ("Note Mjölnir does NOT do this") is a
contrast with an absent card, suppressed positionally like the simile rule
(`_NEGATION_AFTER`). The sweep's single surviving flag was a TRUE positive — deck 21's
archetype still claimed Ragost as its core after Ragost moved to variant 21a.

**2026-10-31 — the comma-LESS legend title.** Only COMMA heads were fragments, so a legend
titled "X of …" / "X the …" had no short form at all: deck 95's archetype said "Sakashima
copies the best one" after *Sakashima of a Thousand Faces* was cut (and "Emiel" after *Emiel
the Blessed*), and the audit read it clean. `_shorthand_index` now adds the single-word head
of a comma-less title, under the comma-head's ≥4-char floor, ≤3-name cap and in-deck
suppression, scoped to legendary CREATURES and PLANESWALKERS — a legendary artifact in the
same shape heads on a common noun ("Mask of …", "Throne of …", "Ring of …") that prose
capitalizes at a sentence start. **The type is read from the FRONT face (G-63)**: *Throne of
the Grim Captain* is an artifact on its front and a creature on its back, and the first draft,
reading the whole `A // B` type line, admitted "Throne" as a person's name — caught by its own
test. Roster sweep of `rationale_staleness` before/after across 130 decks: **0 findings added,
0 lost**, so the change bought detection without moving any live verdict.

**2026-08-11, a PREFIX COLLISION the epithet cap structurally could not see.** The
shorthand pass scanned `masked`, which blanks only the cards the deck RUNS. So an
ABSENT card's full name was still sitting in the text when the fragment pass ran, and a
fragment of it resolved to a DIFFERENT card: deck 28's prose cited "Savage Land Dinosaur"
— one real stale citation — and the audit reported TWO, the second being "Ka-Zar of the
Savage Land", a card the prose never names. Fixing the single real citation cleared both
flags, which is how the false one was identified. Note this is NOT the ambiguity case the
cap governs: "Savage Land" abbreviates exactly ONE card, so it was never ambiguous — it
is a prefix of a longer name, which is a different failure.

The fix scans a string with every OCCURRING full card name blanked, not just the in-deck
ones. Blanking the SUPPRESSED names too is the load-bearing half: without it the fragment
path smuggles back a citation the full-name scan deliberately let go under history,
simile or negation, which would quietly defeat every suppression above it. Length-
preserving, like the mask it extends, so positions stay comparable.

Two guards landed with it, both latent in the FIGURE patterns rather than the card scan,
and both now called by every consumer of those patterns — the `#: tier:` scan had the
same bugs with no live instance to expose them. A `%` immediately after a match means a
percentage, not an average mana value ("cast-on-curve 76.7%" was reported as a 76.7 avg
MV); and a "draw N" count is not a card-advantage figure ("sac->draw 2 card advantage").
See G-04 for the `#~ note:` scan they were found by.

**A residual this fix does NOT close, found while fixing the others:** a figure needs its
cue ADJACENT to the number. Deck 26b's `#: tier:` says "the fastest curve here at 2.44"
against a live 2.5, and `curve(?: of)?[  ]+(\d+\.\d+)` cannot match across the
intervening words. Left rather than widened, because widening a figure pattern mid-change
is exactly what the archetype-figure extension above shows needs its own sweep.

**2026-08, the FALSE-POSITIVE direction — a DATE read as a figure.** Every fix above
widens what the audit catches; this one narrows it, and the asymmetry is the point. The
NUMBER-FIRST figure patterns (`(\d+)[ ]+interaction`, `…protection`, `(\d+\.\d+)[ ]+curve`
and six siblings) opened with a bare unanchored `(\d+)`, so the group matched the TAIL of
any larger number sitting before the metric word. Deck 63's rationale said *"three cards
after the 2026-08 protection pass"* and the audit reported **`protection 08` against a
live 4** — a claim the prose never made, on a deck whose protection figure was correct.
`_FIG_NUM` / `_FIG_DEC` now prefix those nine patterns with `(?<![\d.])(?<!\d-)`, which
rejects a number preceded by a digit, a decimal point, or the `YYYY-MM` digit-hyphen
shape (each lookbehind fixed-width, as Python requires). It also, deliberately, rejects a
RANGE — *"2-3 interaction"* states a band, not a figure, and auditing a band against an
exact live value would flag prose that is not making an exact claim. **Why this mattered
more than its size suggests:** a false positive here is the expensive direction. Every
other entry in this section documents a SILENT MISS, which costs you one stale sentence;
a false positive trains you to skim past the audit, which costs you all of them. The fix
was validated both ways — four unit cases pin the date, the range and the still-caught
real figure, and a roster-wide diff of old-vs-new matching confirmed the guard rejects
**zero** spans of genuine prose across all 95 decks.


### 2026-08-09 — a figure quoted about ANOTHER deck reads as a claim about this one

Deck 56a's re-graded `#: tier:` block argued that sitting one band below its parent was
coherent, and supported it by citing deck 56's vector: "deck 56 core is a genuine aggro
deck (clock 5/7, interaction 7, avg MV 2.42) and holds A AT its floor."

`--audit-rationale` reported two stale figures: interaction 7 vs live 4, avg mv 2.42 vs
live 2.67. Both "stale" numbers were correct — about deck 56. The scan extracts numbers
from a `#: tier:` block and compares them against the vector of the deck that OWNS the
block; it has no notion of a figure attributed to a different deck, and no cue list can
give it one, since "deck 56 core is…" is exactly the shape of an ordinary claim.

Fixed by dropping the numbers and keeping the comparison in words, with a note in the
file so a later editor does not helpfully restore them. The general rule: **compare with
`deck.py tier <other-id>`, do not quote its numbers into this deck's prose.** This is the
same family as the other G-26 residuals — the audit reasons about a block's text without
a model of who a sentence is about.

### 2026-08-09 — the fixture-driven rework: five live misses in one session

One session produced five audit misses and one false positive, all on real decks, all
while the audit printed "rationale is current". Each was reproduced as a failing
fixture BEFORE any fix (scratch copies of the exact transient file states), then fixed,
then swept roster-wide. The diagnoses:

1. **Possessive citations were invisible.** `_find_word_bounded`'s apostrophe rule —
   built so *Deliberate* cannot match "Deliberately" — read the `'s` in "Aven
   Interrupter's {W}{W}" as "inside a longer word". Fixed: a terminal `'s` is grammar.
2. **A cue word inside the card's own name suppressed it.** `_HISTORY_CUES` has
   `swap\w*`, and *Crib Swap* was suppressed by the "Swap" in its own name — the
   `remov\w*` incident's class, one level worse, since no prose edit can ever fix a
   card whose NAME matches a cue. Fixed: the citation's span is excluded from the cue
   window.
3. **Short comma-heads were not shorthand.** The index required a 6-char head, so
   "Inti" (also Ruby, Zuko, Suki, Momo — the whole Universe-Beyond first-name class)
   could never be detected as a stale abbreviation. Lowered to 4; the epithet cap and
   a new label-idiom rule ("Down: the manabase…" must not read as *Down, Down to
   Goblin-town*) carry the false-positive load.
4. **Suppression crossed sentence boundaries.** The flat ±140-char window let "were
   cut for the aristocrats package." suppress a citation of a DIFFERENT card in the
   NEXT sentence (deck 66's Spider-Islanders). Fixed: both cue families are
   clause-scoped; comparison cues (and an explicit "deck N" reference) reach one
   clause further back, because distinctness passages set their frame first.
5. **Figures about another deck flagged against this one** (the 56a false positive).
   Fixed: a figure whose clause names a different deck id is skipped.

The first roster sweep of the fixed scanner found **six real stale rationales**
(decks 30, 37b, 44, 48a, 51a, 58 — including an archetype block citing a card that
never made the deck's final 60, and one asserting "the second Archivist stays" about
a list with no Archivist at all), every one previously reported clean. All six prose
blocks were corrected in the same commit. Nine cue-list false positives surfaced in
the intermediate sweep and were closed by cue additions (`used to`, `missing`,
`exclud\w*`, `would`, `rather than`, `parent`, `sibling`, `same shape`) — each
recorded in the cue lists' own comments.

The meta-lesson repeats `check_agreement`'s: a check that passes while missing things
reads as coverage. What broke the standoff was FIXTURES FROM LIVE MISSES — not
re-reasoning about cue lists — and a roster sweep after every change.

**The copula, closed 2026-09-17.** Every figure pattern required the number ADJACENT to its
label (`interaction[ ]+(\d+)`), so "interaction is 7" matched nothing. This file had carried
"a copula hides a figure" as a known residual for a year with nobody measuring it. The sweep:
**23 copula claims across the roster, 5 of them wrong** — deck 27 said "card advantage is 1"
against a live 4, deck 57 "Card advantage reads 5" against 6, decks 44/46/56b likewise on
protection. A 26% error rate on the exact axes a tier letter rests on.

The verb list is CLOSED (reads / is / sits at / stands at / comes to / runs / counts) and was
taken from what the roster actually writes, not invented. ONE exclusion, and it was earned:
deck 26b writes "the interaction is 1 instant-speed against 11 sorcery-speed", which is a
claim about the interaction PROFILE that `stats` splits by speed (G-24), not the axis total.
It was the only one of the 23 whose number is re-qualified, it DID match the new pattern, and
only an unrelated suppression kept the audit quiet on it — a false positive waiting to fire
rather than a rule.

**KEEPABLE, added in the same pass.** Nine percentage claims sat in the roster's prose and
NONE was verifiable, because every figure resolves through `_figure_lookup`, which holds the
quality vector and has no probability term. `_keepable_at` is pure arithmetic over the land
count, so the figure costs no per-card work, and it WILL drift — any manabase change moves
it. Routed through `opening_land_stats`, the helper `consistency` prints from.

Both keepable patterns carry their OWN past-tense guard, because the shared
`_figure_is_history` can reach neither shape: it looks only BEFORE the match and only within
24 characters. Deck 35a writes "keepable was 80%", where the cue sits INSIDE what a greedy
pattern swallows; deck 51 writes "86.0% keepable; that figure was wrong", where it sits
after. Both were real false positives on the day the patterns were written — 2 of 13 — and
two permanent false warnings in `check_all` is precisely the rate G-78 refused, because it
trains you to ignore the sweep.

**Why the WORD-SPELLED figure stays unbuilt.** Measured the same day: a broad pattern returns
44 roster candidates at roughly 10–20% precision, because "one" and "two" are ordinary
English — "Protection was the ONE", "the ONE weakness", "interaction 6 is ONE of". Narrowing
to the unambiguous `<word> <axis>` form gives 10 matches of which the apparent failures are
history ("it SCORED zero interaction UNTIL the"), a hyphenate my own regex split
("NEAR-zero interaction"), and a claim about a different list entirely ("that test's green
list ran zero protection", which sits in `#: notes:` and is outside the scan by design). The
same triage line G-67 draws, and the same answer the `#: notes:` scan got twice.
**`rather than` WAS A CUE, AND ORDINARY ENGLISH IS A FALSE-NEGATIVE ENGINE (2026-09-21).**
`_COMPARISON_CUES` carried `rather than` for the "consider X rather than Y" sense. But the
cue is a ±140-char window cue inside the citation's clause, and this repo's prose writes the
phrase constantly in its ordinary sense — "capped **rather than** raised", "a number that is
real **rather than** a pile of cantrips", "Elspeth's 0 refills the board **rather than** the
hand". Any card citation sharing that clause went unreported. Two real misses: deck 69's
`#: archetype:` still argued from The Chief Warg after it was swapped out, and deck 43's
`#: tier:` listed **Chart a Course** among its current draw spells three days after its own
`#: notes:` recorded swapping it for School Daze.

**The diagnosis was wrong first, and the way it was wrong is the lesson.** The bug was filed
as *positional* — "the audit does not read a citation inside a parenthetical" — on a
three-probe comparison that looked clean: the live parenthetical citation was unflagged, the
same slot with a different absent card was unflagged, and the same name moved OUTSIDE the
parentheses WAS flagged. Every one of those observations is reproducible. The inference was
still wrong: moving the name 15 characters earlier pushed `rather than` one character past
the end of the 140-char window, and nothing about parentheses was involved. A later attempt
to reconstruct the probe from re-worded prose failed to reproduce it, which is what forced
instrumenting `_clause_bounds` and the cue search directly instead of inferring from
input/output pairs. **Three consistent probes are not a mechanism.**

**The roster sweep, and why the cost was paid narrowly.** Removing the cue took flagged card
citations 0 → 4. Graded by hand: 1 real (deck 43) and 3 false, i.e. 25% precision — below the
bar G-78 sets, so the cue could not simply be deleted. But each false positive named a
NARROWER rule that should have fired:

* deck 28 — "Boros Charm **in over** Nurturing Bristleback restored interaction to 6". This
  repo's own replacement idiom, naming the card that LEFT. `_cites_as_arriving` covered only
  the arriving side, so `in over` / `in for` joined `_HISTORY_CUES`. Roster cost: 0
  additional suppressions.
* deck 45a ×2 — "none of **45's** three payoffs (Quintorius, Fire Lord Zuko, Appa) trigger on
  a graveyard cast". `_cites_as_history` tested the other-deck frame with `_OTHER_DECK_RE`,
  the word-anchored `deck 42` form ALONE, while the possessive `42's` is the commoner idiom
  here by 35 occurrences to a handful — and the FIGURE half had used the combined
  `_other_deck_ids` helper all along. A primitive wired to some callers and not this one
  (G-40), masked for as long as the broad cue was there to hide it. `own_id` is threaded
  through so a deck naming its OWN id still audits.
* deck 78 — "Bard, King of Dale (ADDED 2026-09-02 **for** Invasion Tactics)". Legitimate
  history in an idiom no cue covers. Fixed in the PROSE (`, replacing Invasion Tactics`,
  which `replac\w*` already reads) rather than by growing the cue list, per G-26's
  narrowness rule: one deck's phrasing is not a reason to widen a roster-wide predicate.

After all three, the roster sweep reports **0** card citations with 0 false positives, and
the deck-69 case that started it flags correctly. Three of the four regression tests fail
against a mutant carrying the old cue lists; the fourth (a deck citing its own id must still
audit) passes either way by design — it guards the widening, it does not pin it.

**2026-10-06 — two more suppression holes, one shape.** (1) The bare verb `replace`: deck
42a's "what the uncounted pieces cannot REPLACE is a cheap unconditional answer, which is
why Hero's Downfall stays" hid a card cut months earlier, behind `replac\w*` matching
ordinary English (probed: removing the sentence's "CUT" changed nothing). Narrowed to
`replac(?:e[sd]|ing)` — the tensed forms the roster uses for swap history ("Torment
replaced Feed", "Binding replaces Jet", "replacing Invasion"); "replacement" (a rules term)
dropped too. Roster sweep: 0 claims changed either way (42a had been corrected by hand).
(2) The ±60-char comparison window silences every figure near a `_COMPARISON_CUES` word,
including figures the writer LABELLED live. A figure inside an explicit `Measured:` /
`Live vector:` / `Live:` listing — same sentence, no `.`/`;` break — is now exempt from the
comparison check only (the arrow / quote / past-cue guards still apply). Roster: 1 new hit,
1 real — deck 24's "21 central themes" against a live 20, fixed in the same change.

**2026-10-07 — a GAME-EFFECT `swap`, the same shape again.** Deck 32's interaction list
described Kitsune as an "enter/combat-damage control swap", and the bare `swap\w*` cue in
`_HISTORY_CUES` suppressed every card within the 140-char window. A cut Exclusion Mage cited
MID-list audited clean, while the same name moved FIRST in the list (just outside the window)
was reported. It read as a positional bug, exactly as the `rather than` miss did; instrumenting
the cue search named the word. `swap` is now not a cue right after `-`, `control ` or `life `
— the roster spells the effect "P/T-swap", "toughness-swap", "control swap" and "life swap" —
while the deck-edit idiom ("swapped in over", "the 2026-10-01 swaps") still suppresses.
Roster sweep: 0 findings changed either way (deck 32 had been corrected by hand when the miss
was noticed). Residual: an unqualified effect verb ("this deck swaps from AHEAD", the
life-exchange decks 41/42) is still a cue; no citation sits near one today.

**2026-10-09 — a CONSEQUENCE `no longer`, logged and deliberately NOT fixed.** Deck 34's tier
note read "…Spider-Ham (animal lord) and Patchwork Banner (chosen-type lord + fixing) — so
losing Zookeeper no longer blanks the board" after Patchwork Banner had been cut, and the audit
reported "rationale is current". `no longer` in `_HISTORY_CUES` sat in the same clause (an
em-dash is not a clause boundary) and suppressed the citation, though it described the BOARD,
not the card — the `rather than` / `replace` / `swap` shape once more. Caught by hand. Roster
sweep with `no longer` removed from the cue list: **0** other citations surface across 119
decks, so one instance does not earn a narrowing (G-78's bar: a fix with no live hit is a
defensive change, and every cue edit risks the suppressions the audit's trust rests on).
Re-measure if a second instance turns up.

## [G-27] `deck.py tier <id> --audit-rationale` catches a STALE tier argument

**`deck.py tier <id> --audit-rationale` catches a STALE tier argument.** The `#: tier:`
rationale is prose, so nothing kept it honest as the list changed underneath it — and it
went stale twice in one session (40a's argued from Chelonian Tackle and Unforgiving Aim
after both were cut; deck 40's cited a 2.26 curve after a swap moved it to 2.32). The
tier guard only compares the LETTER to the floor; it never reads the argument. This does:
it flags cards the rationale cites that are no longer in the deck, and figures that
contradict the live quality vector. Card matching is CASE-SENSITIVE against known card
names (prose capitalizes a citation, so a lowercase "counterspell" isn't one), masks the
cards the deck DOES run first (else "the Ooze Spill" reported the card *The Ooze*), and
suppresses citations sitting next to change/flex language — a rationale legitimately
documents what it cut. Scoped to `#: tier:` AND `#: archetype:` — the archetype block makes
claims about the current list just as the tier rationale does ("these cards push your life
total up" is false once those cards are cut), and it is the header a reader trusts first.
It was added to the scope after a deck's own archetype text survived three rounds of swaps
that removed every card it named; it earned its keep again when deck 48's archetype block
went on citing Robotics Mastery a pass after the cut. `#: notes:` is a free-form build log where
naming an absent card is CORRECT. Report-only; it never edits the prose. Note the practical
consequence of the suppression window: a rationale that legitimately NAMES a card it cut
must put the change-cue ADJACENT to the name ("X and Y were CUT because…"), not a sentence
later — three separate rewrites this cycle were needed for exactly that. **Run it after
any deck edit** — a defensible grade rotting into an indefensible one is the exact
failure the tier guard exists to prevent.

### Two calibration notes from the 2026-08 deck 52 pass

**"Adjacent" means the same clause, and a wrapped `#:` line break can break it.** Deck 52's
prose read *"Hero's Downfall came out for Sothera, and / Vayne's Treachery came out for
Zodiark"* — the first passed, the second was reported stale, because the cue and the name
landed on opposite sides of a continuation line. Rewriting the second as **"Vayne's
Treachery was CUT for Zodiark"** cleared it. When the audit flags a card you know you
documented, try moving the cue *before* the name in the same clause first.

**Residual: the EXCLUSION check has a proximity window and misses a wrapped list.**
Deck 52's `#: notes:` carried a five-line "Deliberately NOT included and why:" list with
Baron Helmut Zemo named on the **third** continuation line — while the deck was running
him. `wrong_exclusion_claims` returned `[]`. The check pairs the exclusion cue with names
near it, and "near" does not span a wrapped `#: notes:` list. This is precisely the
false-negative direction G-26 warns is the dangerous one: *a false positive is noisy and
gets noticed, a false negative is silent.* Until it is fixed, re-read the exclusion list by
eye whenever a swap adds a card the deck once rejected — which is common, since a
reconsidered card is exactly the kind that gets excluded in writing first.

**The FIGURE half only joined the archetype scan on 2026-08-09 (BS4-07), and this rule
claimed otherwise for a year.** `rationale_staleness` swept `("tier", "archetype")` for
CARD citations from the day it was written, while the figure loop iterated `tier_prose`
alone — so the documented scope was true of half the function, and an `#: archetype:`
figure could contradict the live vector indefinitely. Deck 26a quoted *"avg MV 3.05, 15
early drops"* against a live 2.97, and the audit reported the deck clean.

Widening it was not a one-line change, which is the part worth carrying forward. The first
roster sweep after the fix returned **three hits, of which only one was genuine**:

| deck | quoted | live | verdict |
|---|---|---|---|
| 26a | avg MV 3.05 | 2.97 | **genuine** — corrected |
| 44a | card advantage 0 | 3 | FALSE — the figure is about deck 1, named "Black Sun" |
| 49 | avg MV 5.30 | 4.03 | FALSE — the figure is about *Standard's* Dragons |

Deck 44a's clause is *"DISTINCTNESS vs 1 Black Sun … Black Sun is aggro-sacrifice with a
5/7 clock and card advantage 0"*. The existing cross-deck suppressor is `_OTHER_DECK_RE`,
which matches the literal `deck N` — and prose names a deck by its NAME. Deck 49's is
*"Standard's Dragons average MV 5.30, so a deck that wants to field several must SOLVE ITS
OWN MANA"*: a true claim about the format that the scan read as a claim about the list.

Two clause-scoped suppressions were added — another roster deck named by NAME (reusing
`_roster_deck_names`, which the CARD scan has masked with since it was written), and
`_POPULATION_SUBJECT_RE` for a possessive population subject. The possessive form is
deliberate: *"Standard's Dragons average…"* names a population, while *"fine in Standard,
avg MV 2.4"* is still a claim about this deck and must keep auditing.

**Then the deck-name suppression muted the one genuine hit**, and the reason is a naming
convention rather than a bug in the idea: deck 26a is named **"Iron Forge — Virulent"**, so
its PARENT's name is a substring of its OWN, and an exact-match exclusion treated "Iron
Forge" as another deck. The rule is now *a name that is part of THIS deck's own name is not
another deck*. Final state: one genuine hit roster-wide, corrected, with a behavioural
anchor asserting the roster figure sweep stays clean.

The lesson is G-26's, earned again: **the roster-wide sweep is least optional exactly when
you WIDEN a scan.** Two-thirds of the new reports were false, and the fix for them was one
naming convention away from silently deleting the only true one.


### Re-measured and re-declined: scanning `#: notes:` (2026-08-31)

`#: notes:` has always been out of the staleness scan on a DESIGN argument — it is a
build log, and naming an absent card there is correct. Two live misses in one session put
the argument to the test: deck 59's notes listed **Ancestors' Aid** among the sinks that
"must be castable in combat" after it was cut, and described **Famished Worldsire**'s
devour-land as opt-in after that card was gone. Both are claims about the current list
sitting in a header full of claims about the past.

The shape that looked separable was **enumeration**: a card named in the same clause as
cards the deck DOES run is being listed as part of the current list, while a build-log
citation stands alone or beside other absent cards. Implemented as `_notes_live_claim`,
reusing every existing suppression.

**Measured, in two rounds:**

| variant | roster hits | precision (graded on the first 60) |
|---|---:|---|
| clause co-lists a live card | 81 across 34 decks | ~27 real / ~33 false (**45%**) |
| …plus a clause-wide history cue | 61 across 24 decks | fewer false, and it also drops real hits (deck 21's "~4 red-capable sources (…)", deck 26's Fin Fang Foom trigger count) |

The false positives are not noise to be tuned away; they are the header working as
intended. `OUT: A · B · C · …`, `IN: …`, `Craft targets: …`, `THE TOKEN-MAKERS
DELIBERATELY EXCLUDED: …` — deck 26a's notes *say* the exclusion list lives there
"because --audit-rationale audits that block for cards the deck does not run", so the fix
would break a contract the data itself documents. The second round exists because those
list headers sit hundreds of characters from their last item, past
`_cites_as_history`'s ±140 window — G-27's documented proximity residual, one header over.

**What settles it is that neither variant catches the motivating case.** The pre-fix
deck-59 clause was:

> …its sinks must be castable in combat: Bolt Bend (…), The Last Agni Kai and Ancestors'
> Aid — Rough Rhino Cavalry and its {8} exhaust **were CUT** 2026-08-31 for Hugs.

The change-cue for a *different* card sits ~45 characters after the stale citation, inside
the same clause. Run against a reconstructed pre-fix file, both variants return `[]`. The
suppression that makes the tier/archetype scan trustworthy is exactly what blinds it here,
because `#: notes:` is where change-language and live claims are most densely interleaved
— that is what a build log *is*.

Declined, and reverted rather than shipped behind a flag. The residual stands: **a live
claim in `#: notes:` goes stale silently**, and the only thing that finds it is reading
the header after a swap. Re-measure before trying again; the numbers above are the bar.

**THE MANABASE AXIS WAS OUTSIDE THE FIGURE SCAN ENTIRELY, and that is a different kind of
gap from a missed phrasing.** Every family in `_RATIONALE_FIGURES` resolves against
`deck_quality_vector`, which has no colour-source term — so a colour-source claim could
not be checked by any pattern, however well written. Deck 78's tier block said "~51%
against 13/8/8 sources", the manabase was rebuilt to 13/8/10 (56.6%), and
`--audit-rationale` reported the rationale **current** (2026-09-02).

Fixed by widening the LOOKUP rather than adding a parallel pass: `_figure_lookup` returns
the vector plus `sources_W`…`sources_G`, so one pattern per colour reuses every
suppression the loop already applies. A second scan would have had to reimplement them,
which is the drift this file warns about everywhere else.

Two guards, both measured on the roster rather than invented. **DELTAS** — prose writes a
change as often as a count ("wanting roughly +8 white sources", deck 19) and a delta is
not a holding. **WANTS** — `deck.py consistency` prints "want 13 G sources (have 8, +5)"
and that line gets pasted into rationales verbatim.

**The sweep found a false positive the existing suppressions could not see, and fixing it
was the larger half.** `_OTHER_DECK_RE` requires the literal word *deck* before an id, but
the prose's commoner idiom is the POSSESSIVE — `42's`, `68a's` — **35 occurrences
roster-wide** against a handful of the explicit form. Deck 68b's archetype reads
"{1}{G}{G}{G} on 68a's 12 green sources", a claim about another deck that flagged against
68b's own 17. `_other_deck_ids` now reads both idioms, gating the possessive on the id
being a REAL roster id so it cannot eat ordinary prose. Roster diff: **4 flags → 3, the
one suppressed being exactly that false positive, and nothing else moved.**

Colour sources were the first figure family where bare-id citation is normal prose, which
is why the hole surfaced here and not in five years of interaction figures. **Residual,
small and honest:** a possessive of a single-digit number that happens to be a deck id
("the 4's slot") would suppress. Measured at **1 roster occurrence, itself a genuine deck
reference**, so the hazard is theoretical rather than observed.

### The FLOOR BAND — the one structural claim nothing could check (2026-09-03)

Every figure family this audit prices resolves through `_figure_lookup`, and everything
it holds is a NUMBER: the quality vector plus, since BS8-16, the colour-source counts.
But the commonest structural assertion a `#: tier:` block makes is a LETTER — "the
metrics floor is A", "graded one band UNDER its A metrics floor" — and a letter matched
no pattern, so it was unverifiable by construction rather than by oversight.

That is not a hypothetical gap, and the cycle before had already sprung it. Re-deriving
`TIER_FLOOR_REQ` from the roster distribution (BS8-06) moved thirty-odd floors, and the
prose citing the OLD bands was never swept: **36 floor-band claims across the roster, 15
of them false the same day**, every one reported CURRENT by `--audit-rationale`. Thirteen
were stale in one direction (claiming A against a live B or C), which is what a threshold
change looks like when nothing re-grounds the arguments that quoted the old thresholds.

`_FIG_FLOOR_BAND` prices a claim against `tier_band` — a pure function of the vector, so
unlike every figure family beside it there is no judgment in the comparison and no
tolerance to tune. Measured on the roster at **36 raw hits → 15 reported → 15 real**.
All fifteen were re-grounded the same day and **no tier letter was touched**: a letter is
a human competitive judgment, and correcting the floor a block cites is a different act
from re-grading the deck that cites it. Most of the fifteen had simply stopped being
"one band under an A floor" and become "at a B floor" without the list changing at all.

**Two calibrations, both earned by a measurement rather than chosen.**

The first is a deliberate divergence from the numeric families sitting beside it. A band
claim is NOT suppressed by the shared `_figure_is_history`. That rule keys on a change
narrative (`4 -> 7`, `re-graded B→A`), which for a NUMBER is good evidence the figure
next to it is the value being quoted FROM; for a BAND the same narrative means the
opposite — "interaction 4 -> 7 … put the metrics floor at A" asserts where the change
LANDED. Applying the shared rule dropped 3 of the 15 (decks 12/23/69a), all three real.
What actually marks a band claim as history is the TENSE of the verb the pattern already
captured — "the floor READ A" against "the floor READS A" — plus a narrow explicit cue
(`used to`, `before`, `until`, `previously`, `no longer`). An earlier draft of that cue
list carried `had`, and deck 23's innocent parenthetical "(it had zero)" suppressed a
genuinely stale claim four words later: a retrospective cue must be about the FLOOR.

The second is the roster's one false positive. Deck 75 writes "still held ONE band under
the floor **at B**", where B is the LETTER the deck is held at, not the floor. The bare
`at` verb is what admits it — and it cannot simply be dropped, because its sibling "put
the metrics floor at A" needs it and is a real claim. So only the `at` form is guarded,
and only against a band-relative preposition (`under|over|above|below` + `the|its`),
after which the letter is where the deck is held rather than where the floor reads.

A third guard came from the fix's own prose. Re-grounding fifteen blocks meant writing
"…which moved the A bar to interaction 7" fifteen times, and `interaction\s+(\d+)` reads
that as a claim that THIS deck's interaction is 7 — the sweep went from 0 hits to 8 on
text written to fix it. The wording is "raised the A floor's interaction requirement to
7" instead. **A rule's explanation lives in the same corpus the rule scans**, which is a
hazard specific to a self-describing repo and worth remembering the next time an
explanatory sentence has to name the number it is explaining.

**The manabase axis was outside the scan altogether until 2026-09-02.** Every figure family
resolves against `deck_quality_vector`, which has no colour-source term — so deck 78 claimed
"~51% against 13/8/8 sources" straight through a rebuild to 13/8/10 and the audit reported
CURRENT. Fixed by widening the LOOKUP rather than adding a parallel pass, so one pattern per
colour reuses every existing suppression. The per-colour patterns could not see the idiom
that motivated them (deck 78 writes `13/8/10 sources`), so `_slash_source_claims` checks the
slash form as a multiset over the deck's `#: colors:` and renders live counts in the prose's
own order (BS8-16). It found deck 78 stale the day it landed, because any-colour lands count
as sources now.

**The possessive hole it exposed.** `_OTHER_DECK_RE` needs the literal word *deck*, but the
prose's commoner idiom is the POSSESSIVE (`68a's 12 green sources`) — **35 roster
occurrences** — so a cross-deck claim flagged against the citing deck. `_other_deck_ids`
reads both now, gating the possessive on a REAL roster id. Roster: 4 flags → 3, the
suppressed one exactly that false positive. Note `_other_deck_ids` returns EMPTY for a bare
`40a Some Name`: the id route needs the word *deck* or a possessive, so the roster-NAME mask
carries the commonest cross-deck citation.

**The floor band was the one claim nothing checked (2026-09-03).** Every figure resolves
through `_figure_lookup`, which holds NUMBERS, while a rationale's commonest structural
assertion is a LETTER ("the metrics floor is A") — unverifiable by construction. Re-deriving
`TIER_FLOOR_REQ` (BS8-06) left **15 of the roster's 36 floor-band claims false the same
day**, every one reported CURRENT. `_FIG_FLOOR_BAND` prices them against `tier_band`: 15
hits, 15 real, all re-grounded, **no tier letter touched**. Two calibrations — a band claim
is NOT suppressed by the shared `_figure_is_history`, because a change narrative names where
a NUMBER came FROM but where a BAND LANDED (the shared rule silently dropped 3 real hits);
and "held one band under the floor **at B**" names the LETTER, the roster's one false
positive.

**Why `#: notes:` staleness scanning stays declined.** Re-measured 2026-08-31: 81 roster
hits at ~45% precision, 61 of them carrying a clause-wide history cue. Deck 59's cut
Ancestors' Aid is caught by NEITHER — its own clause said another card "were CUT … for
Hugs". The suppressions that make this scan trustworthy are exactly what blind it in a build
log, which is why the answer has been no twice.

**A GLOSS is a rename for suppression purposes, and it broke the audit the OTHER way
(2026-09-19).** Glossing 49 deck names with a one-line premise — `Black Sun` becoming
`Black Sun (mono-B sac/drain)` — changed no card and no figure, and immediately produced a
FALSE POSITIVE two decks away: deck 44a was flagged `card_advantage 0 vs live 7` because
`_roster_deck_names` had only the glossed form, so deck 1's bare name "Black Sun" no longer
masked a citation of it inside 44a's prose. The rename case this section already documents
runs the opposite direction — a name that should stop masking and doesn't — which is why
the gloss case was not anticipated: adding text to a name can UNMASK as easily as removing
it. `_roster_deck_names` now registers BOTH the glossed and the bare form of every deck
name. The related half sits in `parse_matches`: `_name_key` / `_name_gloss` / `_name_bare`
split the parenthetical off so that a repo-side gloss is not read as an Arena rename, a
REAL rename still fires through one, and `--sync-names --apply` re-appends the gloss rather
than letting Arena's bare name silently strip every premise line (verified: arena
`16 Water Bender` against repo `Moon Spirit (WU waterbend tempo)` adopts as
`Water Bender (WU waterbend tempo)`, while arena `16 Moon Spirit` fires no rename at all).
## [G-28] `deck.py suggest` shows a cross-deck reuse count (`Decks` column)

**`deck.py suggest` shows a cross-deck reuse count (`Decks` column).** For each
pick it counts how many of your OTHER decks (the deck being analyzed is excluded,
so it can't inflate its own picks) the card is *castable* (its identity ⊆ the
deck's declared/derived colors) **and** shares ≥1 *central* theme with (a theme
carried by ≥25% of that deck's most-common theme's copies, floor 2) that is also
**SPECIFIC** — a generic theme (etb/tokens/counters/lifegain/…) or a broad
background tribe doesn't count, unless it's that deck's `#: protect:` build-around
spine (≥2 protected cards). That gate is load-bearing: centrality alone left the
count saturated — nearly every deck is central on the same handful of generic
themes, so 99% of a deck's picks scored ≥3 and the median pick "fit" 31 of 56 other
decks, i.e. the column carried no information (audit F-04). **VARIANTS are collapsed to
their core deck** and `#: status:` placeholders are excluded — 19/19b/19c are one
archetype's worth of value, not three homes (the second inflation source). Median reuse
is now ~1–2 of 41 core decks, spread 0–19. Both models route the counting rule through
**`deck.cross_deck_breadth`**, each supplying its own notion of a "specific" theme
(deck.py's denylist vs the wishlist's idf cutoff — a deliberate difference), so the RULE
can't drift apart again the way it did; `check_suggest` anchor 13 asserts the two agree
on a synthetic card. Read it as a rough "value per wildcard": a craft that fits several
decks outranks a one-deck sidegrade — still breadth, not curated fit. A "High
cross-deck reuse" line summarizes the top fits≥3. Factor it into a craft's ★/~/·
weight in a flex block.


## [G-29] Flex-block craftables are format-scoped

**Flex-block craftables are format-scoped.** When a deck's `#: format:` changes,
re-check its `#~` craft suggestions — a craftable legal under the old format may
have rotated (hit moving decks 1/2 Historic→Standard). `deck.py flex <id>` plus
the pool's `Legalities` column confirm.


## [G-30] The pool's `Legalities` is a build-time SNAPSHOT — Standard rotates

**The pool's `Legalities` is a build-time SNAPSHOT — Standard rotates.** So a
card the pool still marks `standard` may have aged out since the last
`build_pool.py`. `deck.py suggest` guards against this with a **date-aware
rotation check**: `build_pool.py` now writes a `Released` date per card and a
`card-pool.build` date sidecar, and `suggest` marks a pick **`⚠rot`** when its
set is >~3 years old (rotated / rotates soon) and warns when the pool stamp
itself is stale. Treat `⚠rot` as "verify before crafting" and rebuild the pool
(`build_pool.py --all`, per `/refresh`) to refresh both the legality snapshot and
the date stamp. `rotation_risk()` returns False on a blank `Released` (graceful
before a pool rebuild adds the column), so the flag only fires once the data
supports it. The **roster-wide counterpart is `deck.py rotation`**: for each
Standard deck it lists the cards past the ~3-year window (same `rotation_risk`
primitive), a rollup by rotation year (soonest first, `⚠ SOON` for this/next year),
and the most-exposed decks — *what rotates next and which decks it hits*. It reads
the pool's `Released` column (rebuild `build_pool.py --all`, else it prints a
rebuild prompt) and scopes with `--format` / `--years` / `--within` (how many years
ahead to surface — since a freshly-built pool holds only currently-legal cards, it
ranks by each card's rotation YEAR rather than a strict >years boolean). It's also a
**dashboard panel** (Standard rotation), and `wishlist.py --rank` flags a craft target
whose Standard-legal set rotates this year/next as **`⚠rot~YEAR`** (don't spend a
wildcard on a card about to leave the format). **Reprint caveat, now partly encoded:**
the pool keys ONE printing per card, so a card reprinted into a set with an announced
non-standard legality window inherited the wrong date — Genesis Wave read `⚠rot~2027`
off its Foundations printing when FDN is Standard-legal through **2029**, i.e. it was
flagged "about to leave the format" with four years left (it ranked 27th; it now ranks
4th). `deck.rotation_year(released, years, set_code)` consults
**`_SET_ROTATION_OVERRIDE`** (add a row per announced long-legality set), and
`rotation_risk` routes through it so the two primitives can't disagree. `rotation_risk`
is calendar-YEAR based, not days-since-release, because rotation happens at an annual
fall rotation: a 2023 set rotates during 2026 and is at risk for all of 2026, not only
after its third birthday. The RESIDUAL is still real — a card whose newest printing the
pool didn't capture can read early; verify against the official schedule.

**2026-08 extension — the CRAFT views carry the flag too.** The wishlist was the only
flagged craft surface, and a deck line that never reached the wishlist bypassed it:
deck 28's craft plan held FOUR LCI cards rotating within months, invisible to `check`,
`wildcards` and `audit` alike, and caught only by a human cross-referencing `rotation`
output during a roster review. `deck.craft_rot_note()` (same `rotation_year` primitive,
same this-year-or-next window as the wishlist flag, so the surfaces cannot disagree)
now marks each missing/short card `⚠rot~YEAR` inline in `deck.py check` — with a
closing advisory naming the flagged cards — and in `wildcards`' leverage list.
`wildcards --dedup` (the cross-deck UNION of craft targets, one row per card with
copies-short under shared-collection math, rarity, decks-served and the rot flag,
ranked by decks-served then rarity) formalizes the craft-efficiency question that four
2026-08 ingest cycles answered by hand. First run of the flag found deck 49 holding
FIVE 2026-rotating craft targets nothing had reported.

### 2026-08-28: the two windows were a year apart, and the docstring said they weren't

The sentence above — "same this-year-or-next window as the wishlist flag, so the surfaces
cannot disagree" — was a CLAIM, not a mechanism, and it was false. `craft_rot_note`
(`check`, `wildcards`, `tier --to`) and `wishlist --rank/--budget` tested
`yr <= today.year + 1`; **`rotation_risk` tested `yr <= today.year`**, one year stricter.
Its last remaining caller was `suggest --unowned` — the format's craft recommender — so
that one surface under-flagged by a full rotation.

Found while tuning deck 44a: `suggest --unowned` offered **Valgavoth, Terror Eater** (DSK,
rotates ~2027) with no ⚠rot, in the same session `deck.py check` warned about OTJ/BLB/MKM
craft targets rotating in that same 2027 wave. Fixed at the primitive rather than the
caller, so any future caller inherits it. Measured: the Standard-legal pool flag rate goes
**11% → 34%**, which is not inflation — it is the share of Standard that rotates within
~15 months, and the rate the other four surfaces had been showing all along. Both existing
`rotation_risk` test boundaries were unaffected (a release 3 years ago still flags, 1 year
ago still doesn't); only the 2-years-ago band moved, which is exactly the gap.

**The transferable half:** a docstring asserting that two implementations agree is worth
nothing — `check_agreement` exists for this shape, and this pair was not in it. The
property is now pinned behaviourally: a test sweeps four release ages and asserts
`bool(craft_rot_note(...)) == rotation_risk(...)` at each.

### The same session, one surface over: plain `suggest` offered a LAND

Castability reads the PRINTED COST (G-58) and **a land has no cost**, so
`_candidate_castability("")` returns castable for every land — an off-colour one included.
That is how a U/G Town (Balamb Garden, SeeD Academy) was recommended to Rakdos deck 44a,
whose fixing it cannot provide. `suggest-homes` had already solved this with an identity
fallback and `functional_theme_options` carried an outright land exclusion;
`suggest_scored` had neither. Plain `suggest` is the THEME path and structurally cannot
grade a manabase — `suggest --lands` is the recommender (G-37) — so it excludes lands,
front-face typed per G-63.

**The test for it was wrong first, in the instructive way.** The first version asserted via
AST that `suggest_scored` calls `_primary_type`, and PASSED with the guard deleted, because
the function already called it once on the deck's own cards. An AST scan that cannot
distinguish two call sites is G-53's comment-vs-call trap one layer in; the test drives the
real function and reads the real picks now.


### BS8-13 / BS8-12 (2026-09-02): the Standard year, and one rotation predicate

`rotation_year` was `release year + 3`. Standard rotates ONCE a year, with the fall set,
and a set released January–July leaves with the PREVIOUS fall's Standard year — so the
heuristic dated every spring set a year late: MKM/OTJ/BIG (Feb–Apr 2024) rotate in 2026
with WOE/LCI, DFT/TDM/FIN (Feb–Jun 2025) in 2027 with BLB/DSK, and the code said 2027 and
2028; DFT/TDM craft targets carried no ⚠rot inside the promised this-year-or-next window.
The rule is now `standard_year = year if month >= 8 else year - 1`, checked against every
set from DMU (2022) to TLA (2025); `_SET_ROTATION_OVERRIDE` still wins for an announced
exception (Foundations). Note the pool's `Released` is per PRINTING, so a reprint's date
is the input — the override table is where that is corrected.

`⚠rot` also had two predicates with two scopes: `craft_rot_note` (check / wildcards /
the needs recommenders) required Standard legality; `suggest_scored` used `rotation_risk`
bare, so it flagged OWNED rows (deck 1: Scavenger's Talent, Reckless Lackey) and printed
⚠rot on 20–29 of 40 picks for each Brawl deck. `rotation_risk` now takes the card's
legalities, `craft_rot_note` delegates to it, and `suggest` flags only unowned picks for
a deck on Standard's card pool — which INCLUDES 60-card Brawl (it rotates with Standard;
the scan's "Brawl decks should not flag" was wrong for that half) and excludes Historic
Brawl.

### 2026-09-06 — the per-deck view, and why `check` stayed quiet

`check` prints `⚠rot` on CRAFT targets only, by design (an owned card costs no wildcard), and `rotation` printed all 111 decks, so an owned rotating card was found by hand on the day the 56a manabase was rebuilt: Commercial District (MKM) and Restless Ridgeline (LCI), both leaving with the 2026 rotation, sat in a deck that `check` had just called fine. `deck.py rotation <id>` is the per-deck view (owned included, by year, `⚠ SOON`), `_deck_atrisk` is the one routine behind it and the sweep so the two cannot disagree, and `check` ends with a one-line `ⓘ N OWNED card(s) rotate out this year or next` footer on the same within=1 window as `craft_rot_note`. The `--format` default changed from `standard` to None so the per-deck view reads the deck's own `#: format:`; the roster sweep still assumes Standard.


**`/tune-deck` deliberately does NOT run `deck.py rotation`, and that is a design choice.**
The rule above says "run it before a tune", which is right for a *human* preparing one — but
the skill omits it on purpose: tune recommendations should ignore rotation so the human
decides whether to run a card despite it, rather than having the tool quietly discount a
card that leaves Standard next year. A 2026-09-08 discoverability review first read the
omission as skill drift (G-53's shape) and was corrected by the owner. Recorded here because
the rule's own imperative is what would make the next session "fix" it back.

**2026-10-02 (BS11-13/14).** Under `--any-format` the filter format is the empty string, and `suggest --lands/--ramp/--interaction` took that as "no format, so no rotation" — 78-brawl and every Standard deck alike lost the ⚠rot flag on exactly the run meant to widen the search. They fall back to the deck's own `#: format:` now. `suggest_lands`' copy limit had the same confusion the other way, reading `--format` instead of the deck. **Residual:** plain `suggest` (`suggest_scored`) still drops ⚠rot entirely under `--any-format`, now the one surface that differs from its siblings.

## [G-31] `deck.py suggest-homes <card>` automates the "which of my decks does this new card improve" fit 

**`deck.py suggest-homes <card>` automates the "which of my decks does this new
card improve" fit pass** (the manual dance repeated every craft this session —
Doctor Doom, Elspeth, Wan Shi Tong, Shark Shredder). It scans EVERY deck and
lists the ones where the card is both *castable* (its identity ⊆ the deck's
declared/derived colors), **legal in that deck's `#: format:`** (the pool's
`Legalities` snapshot, so a non-Standard card like Triumph of the Hordes isn't
offered as a Standard home — `--any-format` disables; unverified/pool-absent =
legal, like `suggest`/`legal`), **and** shares ≥1 *central* theme — with
**cost-shaped themes gated** (`_drop_cost_themes`): filling your graveyard is VALUE in a
reanimator deck and DAMAGE in a control deck that needs its counterspells in the library,
but theme overlap sees one tag either way. Genesis Wave read **KEY for a Simic control
deck purely on a `graveyard` match** — i.e. it scored highly BECAUSE it mills you.
`graveyard`/`mill`/`discard` now count as a fit only when the deck fields ≥2 cards that
PAY THEM OFF, reusing `engine_roles` rather than adding a model; it drops the theme for
20 of 56 decks and keeps it for the real graveyard decks. (Note the motivating case is
NOT filtered — that deck does field 3 graveyard payoffs, so the KEY is defensible on that
axis; the objection to Genesis Wave there rests on its `GGG` cost against 15 green
sources and on binning 15 of 34 nonlands.) Same 25%-centrality test as `suggest`'s reuse
count (same
25%-centrality test as `suggest`'s reuse count), ranked by theme-fit, marking where
it's already maindecked and naming the single weakest nonland cut candidate per deck
(`#: protect:` cards excluded). The card name is resolved like `card.py` (exact →
DFC front → unique substring), so a partial name (`Ojer Taq`) or a God//Land DFC
resolves instead of "not found". It's a SHORTLIST, not a verdict — the cut is one
heuristic pick, so still grade from full oracle text via `deck.py cuts <id>` and
preview with `deck.py swap` before applying. **That cut hint is now the SAME ranking
`cuts` prints** — it used to be a private three-term copy (`_weakest_cut`: theme fit
over central themes + unsaturated role credit) that inherited NONE of the co-signals
`rank_cut_candidates` gained, so it had no power, distinctiveness, multiplier, tribal
or signature term and a role credit blind to how much of that role the deck already
runs. **The two disagreed on 36 of 64 decks**, and not cosmetically: `suggest-homes`
proposed cutting **Bloom Tender** from deck 17 and **Vizier of the Menagerie** from
decks 34/36 — the roster's best fixers, and the exact cards the `_is_color_fixer` work
was done to protect (the `add_is_fixer` guard only fires when the card being ADDED is
a fixer, so it never covered these). Both now score through one **`cut_keep_score`**
(with `cut_scoring_context` supplying the deck-level terms), ties break on the card
name so a min-scan can't resolve a tie by deck-file order, and `check_agreement.py`
holds them together on the live roster. This is the F-01 shape one more time and the
reason a pure-function anchor could not see it: every co-signal is provably bounded
and separately gated, and **a second caller that never calls them is invisible to all
of that**. Cost: `suggest-homes` went 0.6s → 3.1s for the real ranking. Because copies are fungible, it
reminds you to slot a card into *all* decks that earn it, not pick one home. A
**bounded curve co-signal** (`_home_curve_fit`, capped at `_HOME_CURVE_CAP`) gently sorts
a top-heavy / win-more card (an ~11-mana Aettir and Priwen, MV well above a deck's average
nonland MV) BELOW efficient fits in a low-curve deck and flags the row `⚠ top-heavy for
this curve` — a one-sided nudge that never boosts, never relabels the KEY/role-player/
tangential verdict, and only reorders same-strength fits (finding #5; anchor 12). Each
fit row now carries a **strength label** (`KEY` / `role-player` / `tangential`):
KEY = it shares the deck's *signature* theme (the top central theme, **or any theme
carried by the deck's `#: protect:` cards** — so a counter-doubler reads KEY in a
counters deck even though "counters" is idf-generic, correcting a blind spot where the
deck's actual spine looked tangential), OR it shares a **specific** (non-generic) theme
AND fills an interaction/card-advantage gap the deck is short on; role-player = a
secondary specific central theme; tangential = generic overlap only
(etb/tokens/lifegain/…). **The role-gap KEY is gated on a specific-theme match**
(`fit_strength` checks generic-only → tangential BEFORE the gap branch): otherwise a
generically-good removal / card-advantage card read KEY in *every* low-interaction deck
it merely shared an etb/tokens tag with (Get Lost "KEY" in 15 decks). Its broad utility
is real, but it belongs to the cross-deck **breadth** signal (wishlist `--rank` `use`
column), not a specific home — so `suggest-homes` no longer inflates it. `GENERIC_THEMES`
(the low-signal denylist behind "specific") covers the broad matters-generics PLUS
card-selection/value and the evergreen combat keywords (flying/ward/first strike/…), so
a keyword-only overlap never fakes a specific fit. **Broad background creature TRIBES
get the same treatment** via `_GENERIC_TRIBES` (Human/Hero/Villain — so common in a
superhero/anime multiverse they carry no home signal): a bare shared tribe can't mint
KEY even as the deck's top theme OR via a `#: protect:` signature (the Hawkeye-"KEY"-in-
every-Hero/Human-deck over-assignment, tagging-misreads #4). Narrow build-around tribes
(Ninja/Cat/Dinosaur/Wizard/Merfolk/…) stay SPECIFIC — a real tribal payoff still reads
KEY (guarded by `check_suggest` anchor 11). Rows sort strongest-first — trust KEY,
judge role-player, and read a tangential fit as "probably not for this deck" (fit_strength
is unit-tested). The same classifier flags a merely-tangential add in `deck.py quality --add`. **A rainbow fixer gets a
color-count-aware overlay** on top of `fit_strength`: a card whose value is
multi-color fixing (`_is_color_fixer`, read from oracle TEXT in explicit mana /
basic-land-type context) is promoted to **KEY in a 4+-color deck / role-player in a
3-color one** (and gets a bounded fit bump, `_fixer_boost`), because fixing value
scales with the deck's color count — something a theme-overlap model can't see. It
never demotes a fit `fit_strength` already rated KEY, and does nothing below 3 colors
(mono/two-color decks don't want the fixing). This closed the Overlord → decks 17/21a
miss. **The promotion is RATE-GATED and the cut side is add-AWARE — both because the
overlay shipped a backwards recommendation.** See the fixer-overlay gotcha below.

### Two residuals, both measured on one card (Chandra, Spark Hunter, 2026-08-07)

**A zero-row result is a THEME miss, not a colour-identity fact.** Asked which Abzan angle
the roster did not cover, a `suggest-homes` sweep returned no WBG rows and that was written
up as "you have no white-black-green deck." There are FOUR — 6 Dead or Alive, 13 Earth
Kingdom, 20b Abzan Toughness Ramp, 21 Gastromancer. What the sweep actually measured was
that no WBG deck shared a *central, specific* theme with the card, which is a different and
much narrower claim. The check costs one command: read `#: colors:` before concluding a
colour pair is unbuilt. This is the K-13 shape one layer up — a zero-result sweep is an
unverified search, not a fact — and it is the more dangerous version, because the sweep
here did not fail. It answered a question correctly; the question was just not the one
being reported.

**KEY scores THEME OVERLAP alone, so for a structurally-valued card it carries little.**
Chandra, Spark Hunter rated KEY in **14 of 42** decks. Nearly every one of them shared only
the generic red trio `burn, card draw, noncombat damage`, and nine of the fourteen ran
**zero artifacts** — where she is a four-mana Merfolk Looter. What actually decided her five
placements was a set of counts the model cannot see, measured by hand per G-61:

| deck | artifact cards | token producers | Vehicles | the deciding payoff |
|---|---|---|---|---|
| 48a Motor Pool | 19 | 17 | **7** | her combat trigger is live at all |
| 48 Doombots | 22 | 12 | 1 | Mechan Assembler, once per turn, matches her `0` |
| 58 Treasure Planet | 0 | **19** | 0 | Crime Novelist / Krenko / Pirate Peddlers read her `+2` |
| 10 Mad Villainy | 9 | 7 | 0 | card advantage 1 — the deficit her `+2` fixes |
| 45a Grixis Mayhem | 2 | 2 | 0 | 5 Mayhem cards want a free repeating discard |

Note the two rows that break the pattern in opposite directions: **58 holds zero artifact
CARDS** and is one of the best homes on the list (its resource is tokens — the G-66
residual), and **45a holds two** and is a fine home for a reason unrelated to artifacts at
all. Neither is derivable from the KEY label. The rule is not "distrust KEY"; it is that
KEY answers "does this share a theme", and for a card whose text names a resource, the
question that decides is "how much of that resource does the deck hold".

**The roster KEY-saturation warning (2026-09-17).** `screen` has warned since G-47 when KEY
fires on ≥40% of a PILE, and `suggest-homes` had no equivalent — so a card KEY in a QUARTER
of the roster was presented exactly like one KEY in two decks. Found when an ownership
reconcile surfaced 75 cards and the fit pass returned **756 KEY rows across 70 of them**,
which reads as 756 recommendations and is really a fact about the tags.

`_HOMES_KEY_SATURATED = 0.15` is derived, not chosen. Across those 75 cards on a 114-deck
roster the KEY-deck count runs p25 4 / p50 9 (8%) / p75 14 (12%) / max 30 — Patchwork Banner,
26%, matching on `mana` and `pump`. At 0.15 the warning fires on 14 of 75 (19%), the same
band as `_UNPRICED_DISCLOSE_FLOOR` (30%) and well clear of the G-07 saturation shape, where a
warning that fires on everything trains you to ignore it. It is LOWER than the pile threshold
because the denominators differ: a `screen` pile is pre-filtered to one deck's plausible adds,
where 40% KEY is unremarkable, while a roster is every deck you own.

It REPORTS and never re-scores, the protection-axis and count-confidence stance. The
worked case: Volley Veteran ("damage equal to the number of Goblins you control") read KEY
for deck 39, a Humans/Equipment deck, on the `etb` tag alone — the count that decides the
card is zero.

**BS11-16 (2026-10-02) — the overlay gate passed BELOW the floor.** `structural_overlay_hit`
tested `doubler_support(...)`, `cost_scale_support(...)` and `type_scale_support(...)` for
truthiness, so one feeder cleared it — Delney passed in 114 of 114 decks and reached its
floor in 0 — and the chosen-type branch tested a TUPLE, which is always true. The finding
named the doubler branch; the other two were the same defect in the same function and were
fixed with it. Each branch now clears only at the floor its own boost uses (doubler via
`doubler_best`, which also applies the card's power restriction). Measured with `screen`'s
inputs over every structural pool card × 114 decks: 305 of 2,035 KEY verdicts fell to
role-player (doubler 120, cost-scale 132, chosen-type 51, both 2), deck 46's Elspeth (4
token feeders, floor 5) among them. The KEY 18.6% → 10.2% figure above predates this.

**THE RESOURCE, MULTIPLIER AND NEEDS LANES, AND THE TOP-THEME CONDITION (2026-11-20).**
Found by hand-checking the 101 cards of one ingest (decks 94, 100, 103) against the roster,
after the fit pass handed back 96 KEY rows for 38 cards and missed every real home that was
not a theme match. Four causes, four fixes, measured on that same 101-card set before and
after (`suggest-homes` per card, new-home rows only):

| | before | after |
|---|---|---|
| KEY rows | 218 | 158 |
| known homes found (as KEY or role-player) | 4 / 16 | 11 / 16 |
| KEY decks per card, p90 / max | 6 / 15 | 4 / 13 |

1. **No shared theme meant no row, whatever the structural fit.** Every overlay sat AFTER
   `if not shared: continue`, so a card with no theme in common reached no deck: Seat of
   the Synod and deck 84 (29 artifacts, 10 artifact payoffs) share nothing. Three LANES
   (`resource_lane_hits`) now admit such a deck: an artifact PAYOFF (K-15's
   `_ARTIFACT_MATTERS_RE`, imported, never copied) against the deck's artifact count read
   from TYPE LINES; a card that IS an artifact against the deck's artifact-payoff count;
   and a counters/tokens FEEDER against the deck's MULTIPLIERS — the reverse of
   `doubler_support`, reading the same `_DOUBLER_AXES` feeder patterns. A multiplier here
   includes the plus-one replacements (Doc Samson, Hardened Scales, Peregrin Took,
   Donatello), which `_DOUBLER_AXES` rightly keeps out of DOUBLER pricing. Calibrated from
   the 140-deck roster with the floor near p90: artifacts p90 9 → floor 10 / key 20;
   artifact payoffs nonzero in 39 decks, p90 2 → 5 / 10; counter multipliers nonzero in
   28, max 5 → 2 / 3; token multipliers nonzero in 30, max 4 → 2 / 3. A lane-only row is
   role-player; KEY only at an ARTIFACT lane's key level.
2. **Removal, ramp and fixing share no theme with anything** (G-38's point about plain
   `suggest`). Vanishing Verse and Sheoldred's Edict, which no deck ran, read "tangential"
   everywhere. The NEEDS lane (`needs_axis`, `_needs_lane_rows`) ranks the ≤5 castable,
   legal decks that most want the job — interaction by distance to the deck's A-line
   (excluding decks more than 2 above it), ramp by `_accel_want`, fixing by colours
   covered — and upgrades a tangential row or adds one. It is bounded because
   interaction sits AT the A line roster-wide (41 of 140 below it), so "is this deck short"
   alone would both flood and hide.
3. **The top-theme branch minted KEY for a generic theme unconditionally.** The 2026-09-18
   fix made a generic SIGNATURE theme earn KEY through the overlay; a generic theme that was
   also the TOP theme reached `specific` by the same route and minted with no check —
   148 of the set's KEYs, including Replicator in 13 decks on `tokens` / `lifegain`,
   Gaseous Anomaly in 7 on `card draw`, Winter, Cursed Rider in 6 on `graveyard`. It now
   asks the same overlay. **This changed a pinned contract on purpose**: the old
   `test_the_signature_rescue_is_preserved` asserted KEY with no overlay. The rescue it
   pins survives because the overlay was widened in the same change: `screen 30` on
   Innkeeper's Talent, Branching Evolution, Hardened Scales, Kami of Whispered Hopes,
   Conclave Mentor, The Ozolith and Deanna Troi, and `screen 86` on Deanna, Mikaeus,
   Hardened Scales and Gaseous Anomaly, read IDENTICAL before and after.
4. **Saturation** fell as a consequence of 3, not by a new threshold.

**Residuals, measured rather than tuned away:** Sheoldred's Edict misses decks 98, 87 and
92 — they sit 2–3 above their A line, so the lane ranks needier decks first; that is the
lane working, and a premium answer that is an UPGRADE rather than a need is a power read
this model does not make. Deanna Troi and Mikaeus miss deck 95, which has ZERO counter
multipliers: the hand pick rested on BLINK (an enters-with counter re-applies on every
flicker), an interaction no lane reads.

**BOTH CLOSED 2026-11-29 (tooling plan, batch E).** *The removal upgrade* (owner's bar: beat
the deck's weakest answer on TWO of four axes — mana value lower, faster, wider scope,
unconditional where the old one is conditional). `interaction_traits` reads speed and scope
exactly as `interaction_profile` does, and conditions from `_INT_CONDITIONAL_RE` plus
`_int_scaling`. Only an INSTANT or SORCERY is an answer to replace: measured on Sheoldred's
Edict, the weakest "answer" first read Eradicator Valkyrie, then Sorin, Vengeful Bloodlord and
Theater of Horrors — removal riding on a body or an engine, which an instant in its seat would
lose. A sweeper is neither replaced nor a replacement. At most `_UPGRADE_MAX_ROWS` = 2 of the
lane's 5 rows, taken from the END of the need ranking, ordered by axes won. The path found a
SCOPE hole in the shared cue list: "exile target monocolored permanent" (Vanishing Verse) and
an edict naming a planeswalker read creature-only; two cues added, 14 pool interaction cards
newly wide, 4 roster decks' noncreature count rose, 0 profile flags changed, 0 floors (the
profile is report-only). Result on the hand list: the Edict's two upgrade seats go to decks
104 and 109 (three axes each over Karai's Technique and Come Back Wrong), not 98/87/92 — 87
and 92 qualify on two axes and are outranked; 98's weakest is Ojutai's Command, which the
Edict beats on MV alone. *The blink lane*: `own_blink_count` runs the tagger's `_blink` on
each card's TEXT (K-04). Roster, 147 decks: 44 nonzero, p25 1 / p50 1 / p75 2 / p90 6 /
max 11, so floor 6 (p90 — p75 is one incidental flicker) and key 9. Card side: an own ENTERS
trigger on a creature, or a payoff for OTHER creatures entering; KEY only for the latter at
the key, since most pool creatures carry some enters trigger. The G-42 inverse is printed, not
scored: a card entering with counters ON ITSELF reads `[⚠ N blink effects reset its counters]`
— Mikaeus enters with X, and a blinked Mikaeus has X = 0. Test set: KEY 168 → 170, role-player
648 → 659, known homes 8 → 9 of 16 (Deanna Troi → 95 KEY; Mikaeus → 95 stays out, correctly).
**CLOSED 2026-11-20:** the rainbow-fixer overlay
promoted Gaseous Anomaly in 4- and 5-colour decks off its Planet token. `_fixer_rate` now
prices the ACTIVATION COST on the line that delivers the any-colour mana
(`_fixer_activation_mv`), so a land whose rainbow source sits behind "{5}{U}, {T},
Sacrifice this land:" rates 0.33, not 1.0. Pool diff: exactly six cards moved, all of them
New Planet makers (the five Anomaly lands and Saurian Explorer's {6} ability); Gaseous
Anomaly's KEY homes fell 10 → 2, and the two that remain are theme matches.

## [G-32] `suggest-homes` reads CASTABILITY as an identity SUBSET — which says nothing about whether you c

**`suggest-homes` reads CASTABILITY as an identity SUBSET — which says nothing about
whether you can pay the pips.** A card is "castable" here when its color identity ⊆ the
deck's colors, so **Anti-Venom (`{W}{W}{W}{W}{W}`) was rated KEY for decks 29/29a**, where
10–11 white sources put it at roughly a **1%** chance of being castable on turn five. The
identity test is right for *routing* and structurally blind to *depth*. `deck.py
pip_depth_warning(cost, sources)` closes it with the same hypergeometric model
`consistency` uses: a cost demanding ≥`_PIP_DEPTH_MIN` (3) strict pips of one color is
priced against the deck's real sources (`deck_color_sources`) at turn `_PIP_DEPTH_TURN`
(5), and anything under `_PIP_DEPTH_TARGET` (70%) prints `⚠⚠ 5x{W} vs 10 sources` on the
fit row plus the source count that would clear the bar. It's a FLAG, never a score change
— a deck can legitimately want a color-hungry bomb and fix for it — but the number is now
on screen instead of implied by a subset test that can't see it.

### 2026-08-13 — two gaps closed, both found by the OWNER catching a bad recommendation

`deck.py suggest 55a --unowned` offered **Elegy Acolyte (`{2}{B}{B}`)** as a craft target
to Mardu Spellstorm, which holds **8 black sources**. The owner declined it on a manabase
read; `consistency` priced it at **40.0% on turn four** against a Karsten target of 20
sources. Neither the flag above nor anything else had said a word. Two separate reasons:

**1. The primitive had ONE caller.** `pip_depth_warning` was wired into `cmd_suggest_homes`
and nothing else — so the deck-level recommender, the surface that actually proposes craft
targets, never called it. This is exactly the shape G-40 names: *a pure-function anchor
cannot see whether a caller asks.* The helper was correct, documented and unit-tested the
whole time. `cmd_suggest` calls it now and prints `⚠⚠2x{B} vs 8 src` inline plus a summary
line pointing at `consistency`.

**2. The 3-pip floor excluded the card entirely.** `_PIP_DEPTH_MIN` was 3 — *"only 3+ pips
of ONE colour are worth checking"* — and Elegy Acolyte has two. Even wired in, it would
have returned None. The test suite pinned this exactly (`pip_depth_warning("{3}{W}{W}",
{"W": 8}) is None`), which is the test-double-encoding-old-behaviour case: that assertion
was updated deliberately, not reactively.

**Why 0.55 and not 0.70 for the 2-pip band — measured across all 37 deck files:**

| setting | maindecked cards flagged |
|---|---|
| `MIN=3, target=0.70` (the old rule) | 25 |
| `MIN=2, target=0.70` | **109** |
| `MIN=2, target=0.55` | **43** |
| `MIN=2, target=0.50` | 30 |

Straight `MIN=2` at the existing 0.70 adds 84 flags, ~3 per deck, and the additions are
overwhelmingly ordinary — Vampire Nighthawk on 11 black sources, Phyrexian Arena on 11,
Angelic Destiny on 11. That is noise that teaches a reader to skip the flag. At 0.55 the
band isolates the real class: 2 pips on **3–9** sources — Wonder Man on 3 red, Progenitus
and Appa on 4 white, deck 21's black cards on 5, Overlord on 6, Elegy Acolyte on 8. The
3+ band keeps 0.70 so its meaning is untouched, and a test pins that it is unchanged.

**BS11-61 / BS11-67 (2026-10-02).** `cmd_mana` and `build_dashboard` each re-implemented
the "which colour does this hybrid bind to" loop that `binding_pips` holds; they agreed when
found, which is a property of that day. `hybrid_binding(h, sources)` is now the per-symbol
rule all three call. Separately, `pip_depth_warning` chose the colour with the MOST pips and
broke ties by the cost string's order, so `{W}{W}{U}{U}` off W15/U6 returned None while
`{U}{U}{W}{W}` flagged U, and deck 73a's Aurelia (W-2 at 0.525) went unflagged. It now judges
each colour against its own pip-count bar and returns the worst FAILING one (lowest P, then
more pips, then name) — the choice `cmd_consistency`'s `worst_col` already made.

## [G-33] `suggest-homes` also weighs a DOUBLER against the deck's magnitude on its axis

**`suggest-homes` also weighs a DOUBLER against the deck's magnitude on its axis.** A
doubler (Exalted Sunborn, Delney, Anointed Procession, a counters doubler) is worth
roughly what it doubles, and theme overlap cannot see that: Exalted Sunborn shares
`tokens` with a deck that makes 14 tokens and with one that makes 6, and scored them the
same — which is how it read `role-player` for Knight's Edge (deck 3) while ranking a
6-token deck above it. `doubler_axis(text)` classifies the card on one of
`_DOUBLER_AXES` (tokens / counters / triggers), `doubler_support()` COUNTS the deck's
cards that feed that axis, and `doubler_boost()` turns the count into a bounded fit bump
(`_DOUBLER_PER_SOURCE` 1.2 per feeder, capped at `_DOUBLER_CAP` 18, zero below
`_DOUBLER_MIN_SOURCES` 5), promoting to **KEY** at `_DOUBLER_KEY_SOURCES` (10) the way
the fixer overlay promotes at 4 colors — necessary because the strength label sorts ahead
of raw fit. `doubler_restriction()` reads the doubler's OWN scope off its text
(`_DOUBLER_POWER_RE`, e.g. Delney's "power 2 or less") and filters the feeder count to
match; without it Delney's support in deck 24 read 24 instead of 4 — enough to flip it
over the KEY threshold, i.e. the restriction is load-bearing, not a nicety. The cap is set
at 18 rather than 12 so the term stays linear across the realistic 4–15 feeder range
instead of saturating at 10 and calling a 14-token deck the same as a 10-token one.
Bounded and gated by `check_suggest` anchor 14. Exalted Sunborn → deck 3 moves
role-player/51 → KEY/69; Delney goes tangential (a bare `Human` overlap) → KEY for the
decks it actually doubles.
**KNOWN GAP: `doubler_restriction` parses a POWER scope and nothing else, so a doubler
scoped by creature TYPE is counted against the whole deck.** Splinter, Radical Rat —
"If a triggered ability of a **Ninja** creature you control triggers, that ability
triggers an additional time" — scores support **27** in deck 20 against a correct
Ninja-restricted **12**, because `_DOUBLER_POWER_RE` sees no "power N or less" and
returns `None`, which `doubler_support` reads as unrestricted. It is the same defect the
Delney case above calls load-bearing, one scope-kind over: the restriction was built for
the shape that motivated it and the type shape was never asked about. Deck 20's LABEL
does not move (both counts clear `_DOUBLER_KEY_SOURCES`; the boost only goes 18.0 → 14.4,
and 18 is the cap), which is exactly why it survived — a wrong number that lands on the
right side of a threshold looks like a working model. It WILL mis-rank a tribal doubler
in a deck that fields few of its tribe, which is the case `suggest-homes` exists to
judge. Read a `✱ multiplier` figure on a type-scoped doubler as an upper bound until
this is fixed; the fix is a second scope pattern feeding the same filter, not a second
model.

**CLOSED 2026-11-20, exactly that way.** `doubler_type_scope` reads two templatings —
"triggered ability of (a|an|another) X [or … Y] [creature] you control" and "If a(n) X you
control entering" — and `doubler_best` passes the result to `doubler_support`'s new
`types=` filter (a changeling counts toward a creature type, G-59). Every captured word must
be a real subtype or the scope is dropped, so Traveling Chocobo's "a land or Bird" stays
unrestricted rather than half-read. Seven pool doublers now carry a scope (Harmonic
Prodigy, Splinter, Katara, Twinflame Travelers, Naban, Bifur, Sanctum of All). Deck 20's
Splinter reads **12**, the figure above. `suggest-homes` KEY: Harmonic Prodigy 11 → 2,
Katara 8 → 3, Twinflame Travelers 9 → 0, Splinter 2 → 1, and every remaining KEY is a deck
that already runs the card; `cuts` in decks 20/24/46/78/103 is byte-identical. **Residual:**
the `triggers` floor (20) was calibrated on UNSCOPED counts, so a scoped doubler in its own
deck now reads below it (Splinter 12, Katara 17, Harmonic Prodigy 19) — re-derive that
floor for scoped doublers if a tribal doubler's home starts reading wrong.

### The bounded term that was bounded to a CONSTANT (fixed 2026-09-03)

`doubler_boost` is a bounded fit bump: zero below a floor, linear after, hard-capped so it
reorders near-ties without overriding a genuine theme match. All three constants were
GLOBAL — one floor, one KEY threshold, one cap for all four axes — and for three of the
four they are, in effect, roster percentiles. Feeder counts across the 115 decks:

    axis        p10  p25  p50  p75  p90  max   at/over the old cap (15 feeders)
    tokens        3    5    8   11   16   29    16 decks = 14%
    counters      2    3    6   10   13   25     8 decks =  7%
    lifegain      1    3    5    8   13   30    10 decks =  9%
    triggers     17   20   23   25   30   35   106 decks = 92%

Floor 5 sits at tokens' p25, KEY 10 at its p75, the cap is reached around p90. Those are
sane calibrations for a distribution that starts near zero. The `triggers` axis starts at
**10** — its roster MINIMUM is twice the floor and its p10 exceeds the count at which the
cap is reached — so on that axis every deck cleared the floor, every deck cleared the KEY
promotion, and 92% pinned the cap. The term was a constant, and it was a constant on the
axis carrying **32 of the pool's 57 doubler cards**.

The reason is the feeder pattern, not the doublers. `triggers` feeds on
`\bwhenever\b|\bwhen .{0,40}?enters\b`, which matches a large share of any 60-card deck,
where `creates? … token` or `put a +1/+1 counter` matches a designed subset. Two axes were
measuring different KINDS of quantity against one scale.

**How it surfaced.** Wizard's Staff — `Equipped creature has prowess. If a triggered
ability of equipped creature triggers, that ability triggers an additional time. Equip
Wizard {1}. Equip {3}.` — is a trigger doubler, correctly identified by `doubler_axis`.
`suggest-homes` ranked deck 57 (ONE Wizard, 22 trigger feeders) above 37b (20 Wizards, 35)
and 37 (21 Wizards, 30). All three collected the identical +18, so ranking fell through to
raw theme overlap, where 57's `prowess` tag — a tag the card carries because Scryfall
lists the keyword it GRANTS — won. The user spotted the ranking as obviously wrong before
any gate did; no gate could, because every anchor tests that the term is bounded and
monotonic, and a constant is both.

**`cut_keep_score`'s twin was worse.** `_cuts_multiplier_adj` pins its 3.0 cap at 9
feeders against that roster minimum of 10, so it was maxed for every trigger doubler on
**100%** of decks. It was only checked because the comment beside its caller promises the
two models "can't disagree" — they agreed perfectly, both saturated.

**The fix has two halves, and the second is the root cause.** `_DOUBLER_CALIB` gives an
axis its own floor/key at that axis's p25/p75 (`triggers` → 20/25; the other three keep
the globals their distributions already match). And density is now counted ABOVE the
floor rather than from zero: the floor is the axis's zero point by definition, so growing
from actual zero double-counts the baseline every deck already has — harmless where that
baseline is small next to the range, saturating where it is not. `support - floor + 1`
keeps the floor the first QUALIFYING level rather than the zero level, which is what the
pre-existing anchor pins.

**Roster diff:** 17 of 54 doubler cards re-ordered their deck list (triggers 12, tokens 3,
counters 2), 4 changed their top pick, and **0 of 115 decks changed their `cuts` top-3** —
the keep-bias change removes a latent saturation without churning any current ranking.

**The residual, stated because the fix does not reach it.** After recalibration deck 57
still edges 37b by a point (49 vs 48) on raw theme overlap. What would settle it is
`Equip Wizard {1}` — a TYPE-CONDITIONAL COST REDUCTION that makes the card cost a third as
much to move in a Wizard deck — and nothing here models that. That is a separate defect
from this one, and the honest reading of the remaining gap.

**The transferable rule: a bounded term needs its bounds checked against the DISTRIBUTION
it will see, not against the range its author imagined.** The cap's own comment stated the
premise — "real decks feed an axis with 4-15 cards" — and it was true of the three axes
its author had in mind. The same shape as the tier floor reading A for 104 of 117 decks
(BS8-06) and `suggest`'s breadth column saturating at 99% (G-28): a signal that never
varies is indistinguishable from a signal that is working, until something it ranks is
obviously wrong.

### 2026-09-06 — the fifth axis, `damage`, and the feeder that was rejected

Twinflame Tyrant, Collective Inferno and Gratuitous Violence (17 pool cards, 9 roster decks) doubled nothing the model could see, so `suggest-homes` ranked Twinflame KEY in 56a on Dragon/evasion overlap alone. The obvious feeder — every creature plus every burn spell — was measured and rejected: roster min 11 / p25 21 / p90 29, i.e. every deck clears any floor and the term would pin the cap the way `triggers` did. NONCOMBAT damage text runs min 0 / p25 1 / p50 2 / p75 7 / p90 10 and discriminates; the doubler's combat half is something every deck gets equally and so cannot rank one home over another. `_DOUBLER_CALIB["damage"] = (2, 7)` (floor at p50, since one burn spell is not a burn deck). Roster diff on ten doublers' `suggest-homes` top-5: 4 changed, 2 changed #1 (Lightning, Army of One; The Rollercrusher Ride), all toward burn-dense decks; 0 floors.

**The saturation measurement (2026-09-03).** The floor/key/cap were one set of globals for
all four axes then defined, and they are roster PERCENTILES for three of them (floor 5 ≈
p25, key 10 ≈ p75, cap ≈ p90). `triggers` has a roster **MINIMUM of 10** (p50 23, p90 30),
so every deck cleared the floor AND the KEY promotion and **92% pinned the cap** —
constant roster-wide, on the axis holding 32 of the pool's 57 doubler cards.
`cut_keep_score`'s twin saturated at 9 feeders, i.e. **100%**. Measured cost: Wizard's
Staff (`Equip Wizard {1}`, a trigger doubler) scored the identical +18 in deck 37 (30
feeders), 37b (35) and 57 (22), so a ONE-Wizard deck outranked two 20-Wizard decks. Fixed
by `_DOUBLER_CALIB` (per-axis floor/key at that axis's own p25/p75) plus growth measured
above the floor. Roster diff: **17 of 54 doubler cards re-ordered, 4 changed top pick, 0 of
115 `cuts` top-3 moved.**

**The fifth axis, `damage` (2026-09-06).** Twinflame Tyrant / Collective Inferno /
Gratuitous Violence (17 pool cards) had no axis at all, so `suggest-homes` ranked Twinflame
KEY in deck 56a on Dragon/evasion alone. Its FEEDER is NONCOMBAT damage text, deliberately
not "creatures + burn": every deck has creatures, so that count runs 11..36 and would have
saturated exactly like `triggers`. Calibrated (2, 7) from the noncombat count's p50/p75
(min 0 / p25 1 / p50 2 / p75 7 / p90 10). Roster diff: 4 of 10 doublers' top-5 changed, 2
changed #1, all toward burn-dense decks; 0 tier floors moved.

**The active voice, and why Doubling Season was invisible (2026-09-17).** `_DOUBLER_AXES`
matched only the PASSIVE templating of the global replacement — "twice that many of those
tokens ARE CREATED instead" (Elspeth, Storm Slayer; Bard, King of Dale). Doubling Season,
Anointed Procession and Parallel Lives use the ACTIVE voice, "If an effect would create one
or more tokens …, IT CREATES twice that many", and matched nothing; Doubling Season missed
on BOTH of its axes, since the counters pattern was passive too. G-67's family-disagreement
shape: diff a family's members against each other.

Two discriminators keep the widened pattern honest, and neither was invented — both were
taken from rules the module already stated. The active branch requires the literal "twice
that many" rather than reusing the passive branch's looser `instead`, because a replacement
that is NOT a doubling is templated identically: Doc Samson, Super Psychiatrist reads "put
that many PLUS ONE of each of those kinds of counters instead", which is the lifegain axis's
Angel of Vitality case one axis over. And it is scoped to "an effect"/"you" and never "an
opponent", because Vorinclex's second clause HALVES an opponent's counters.

Pool: **71 → 76 detected doublers, zero lost** — Doubling Season, Anointed Procession,
Parallel Lives (tokens), Vorinclex, Innkeeper's Talent (counters). Roster diff: **0 of 111
tier floors moved** (predicted — G-80: tags and overlays feed cuts/suggest while `tier_band`
grades on `role_tally`, which reads TEXT) and **1 of 111 `cuts` top-3 sets changed** — deck
78, where Doubling Season moved DOWN the cut list and now carries its `✱multiplier` flag.
That deck's own thesis card had been ranked its second-weakest, the same shape G-40 records
for Delney in deck 46. `check_suggest`'s doubler probe tested only the passive form and so
could not have caught this; it now covers both voices and both near-miss families.

### 2026-09-26 — `doubler_axis` returns ONE axis, and Doubling Season's counter half is unread

Found tuning deck 30, a counters/Fractal deck whose thesis is doubling. The owned Doubling
Season ranked **1,325th of 1,469** owned candidates in `suggest`, `screen` called it
*tangential* with `✱ multiplier — doubles tokens (6 feeders)`, and once it was added `cuts`
ranked it the deck's **2nd-weakest card**. Two causes, neither the BS11 voice fix:

- `doubler_axis` walks `_DOUBLER_AXES` and returns the FIRST axis whose pattern matches.
  BS11 taught both the tokens and counters patterns the active voice, so Doubling Season
  matches both — but tokens is tried first, so every consumer (`doubler_support`, the
  `cuts` ✱ term, `screen`, `suggest-homes`) prices it against 6 token feeders instead of
  17 counter feeders.
- The tagger gives no `counters` tag to a doubler that says bare "counters" rather than
  "+1/+1 counters": Doubling Season carries only `tokens`; Loading Zone carries
  `exile cast; warp; tempo; cost-reduction`; Doc Samson carries `Gamma; Doctor; Hero; mana`.
  The Earth Crystal and Michelangelo, which say "+1/+1 counters", ARE tagged.

Workaround applied: Doubling Season is in deck 30's `#: protect:`. The fix is a
multi-axis return (take the axis with the most support) plus a `counters` tag for the
generic replacement — measure both roster-wide before landing (G-40).

### 2026-10-01 — closed: multi-axis pricing, and the `counters` tag reads the replacement

**Code half.** `doubler_axes(text)` returns every axis a card doubles; `doubler_axis` keeps
returning the first, as a LABEL. Pricing goes through one new primitive, `doubler_best(text,
cards, carddata)` → `(axis, support)`, which picks the axis whose support sits furthest
above that axis's own floor (`doubler_calib`) — raw counts are not comparable when the
triggers floor is 20 and the token floor 5. It is the MAX, not a sum: one card can feed
two axes ("create a token with a +1/+1 counter on it"), and a sum would count it twice
toward boosts that are capped below what a sum reaches anyway. `cut_keep_score`'s ✱ term,
`screen` and `suggest-homes` all call it, so they cannot disagree (G-70);
`structural_overlay_hit` asks whether ANY axis has support. Only two pool cards double
two axes (Doubling Season, Primal Vigor).

- Code alone, roster: `✱` re-priced Doubling Season on **counters** in decks 4 (27
  feeders, was tokens 14), 78 (13, was 11) and 78-standard-brawl (12, was 11); in deck 30 (scratch
  copy without `#: protect:`) counters 18 against tokens 9, keep-score 11.77 → 12.67.
  0 tier floors, 0 interaction/card-advantage changes, 0 `cuts` #1 changes.
- `suggest-homes "Doubling Season"`: 40 of 42 rows re-ordered, 6 counters decks promoted
  role-player → KEY (30, 68, 7, 29a, 13, 40a), 2 tangential → role-player; #1 unchanged.

**Tag half.** The tagger's `counters` rule (`"+1/+1 counter"`, `"counter on"`…) never saw
the replacement templating, which names no counter kind and says "count**ers** on". A third
alternation, `one or more counters | counters? would be put`, tags **12 pool cards, every
one a counters card** (Doubling Season, Loading Zone, Doc Samson, Winding Constrictor,
Vorinclex, Rikku, Goldberry, Aragorn Company Leader, Captain Marvel Apex Avenger, All Will
Be One, Putrid Hexhag, The Great Goblin). The plural `counters on` was measured and
rejected: 90 cards, mostly "remove all counters on" / "the number of counters on".
`make refresh` rebuilt the pool (the stamp hash saw the tagger change, K-10) and
`--merge` tagged 4 library rows.

- Tags, roster: Doubling Season left the `cuts` top 3 in **5 decks** (4, 58, 69b, 78,
  78-standard-brawl) and Doc Samson left deck 4's; 0 `cuts` #1 changes; 0 tier floors. Deck 7's
  central themes moved 14 → 12 (Doc Samson's tag concentrated its weight on counters) and
  its `#: tier:` figure was re-grounded.
- `suggest-homes "Loading Zone"`: 13 rows / KEY 4 → **47 / 26** — the same as its
  already-tagged siblings (Innkeeper's Talent and The Earth Crystal 47 / 24, Michelangelo
  52 / 28). It had been the family outlier, not now an inflated one. KEY at ~23% is what
  the counters axis's key-at-p75 calibration predicts, and the KEY-saturation warning
  fires for the whole family; that warning's "KEY scores THEME OVERLAP ALONE" wording is
  wrong for a doubler-density KEY (follow-on, not fixed here — FIXED 2026-10-06:
  `suggest-homes` records which branch minted each KEY and the note attributes them;
  Doubling Season reads "10 via the doubler (counters) overlay, 8 via the doubler (tokens)
  overlay, 16 on theme overlap", and when overlays mint the majority it explains a DENSITY
  verdict instead of blaming the tags).

The same refetch carried three days of Scryfall drift unrelated to this change: nine
Reality Fracture reprints became Standard-legal at the oracle level (Chandra Torch of
Defiance, Tarmogoyf, the five slowlands, Tetsuko Umezawa, Yargle), which re-ordered 8
decks' `--ramp` lists and changed 2 decks' #1 pick to Chandra.

Deck 30 keeps Doubling Season in `#: protect:` — it is a signature card, which is a
reason that outlives the workaround.
## [G-83] A cost that SCALES with a deck count, priced by nothing

Every model in this repo prices a card at its PRINTED cost. That is right for most cards
and wrong for a family of about sixty, whose cost falls with a count of something you
control. Three templatings, one effect:

    Affinity for artifacts                                       52 pool instances
    This spell costs {1} less to cast for each Equipment …      134 instances
    Equip Wizard {1}  /  Equip {3}                               16 cards

64 pool cards resolve to a resource a deck's composition actually decides.

**How it surfaced.** `suggest-homes` ranked Wizard's Staff — `Equip Wizard {1}` against a
plain `Equip {3}` — into deck 57, which runs ONE Wizard, above decks 37 and 37b, which run
21 and 20. The card's printed cost is identical in all three, so nothing separated them;
the equip is a two-thirds discount in a Wizard deck and full price in a prowess deck, and
that fact reached no scorer. It was found the way the doubler saturation was: a person
looked at a ranking and said it was obviously wrong.

**Scope is the line G-76 already draws.** Only a count the DECK'S COMPOSITION decides is
priced. "for each artifact you control" is a deck-building fact. "for each card exiled
this way", "for each creature in your party", "for each creature card in your graveyard"
are GAME STATE at cast time, and a deck-list count is not the quantity they ask about —
55 pool instances are state-shaped and are deliberately left alone rather than answered
wrongly. A resource is also only accepted if it names a REAL card type or a subtype the
pool actually prints, so a phrase the patterns mis-slice fails to match instead of
becoming a resource no card can satisfy (which would read as a silent zero).

**It reads the TYPE LINE, never a synergy tag.** K-04 in its plainest form: Salt Road
Packbeast carries the tag `artifacts`, mapped from its affinity KEYWORD, while its actual
resource is creatures — "Affinity for creatures (This spell costs {1} less to cast for
each creature you control.)". A tag-gated implementation would have counted the wrong
thing and looked like it worked.

**Plural resources singularise against the real type list**, as candidates rather than
blind edits. A naive `[:-1]` turns "Allies" into "allie", a type nothing carries, so
`cost_scale_support` returns 0 and the card reads as having no discount at all — the
failure is invisible because zero is a legitimate answer. `_cost_scale_singulars` offers
`ies→y`, `ves→f`, `es→`, `s→` and each is checked against the pool's own subtypes.

**Calibration follows `_DOUBLER_CALIB`'s lesson rather than repeating its mistake.**
Across all 7,360 (scaler card, deck) pairs support is nonzero on 57%, and those nonzero
counts run **p25 2 / p50 3 / p75 10 / p90 22 / max 35**. A couple of copies of a type is
the ORDINARY case and says nothing, so the floor has to sit above it: floor **4** (a deck
with three artifacts is not an artifact deck), key **10** (p75, a real build-around), cap
reached near p90. The cap is **12** against the doubler's 18, on a judgment stated so it
can be argued with — a discount changes WHEN you cast a card, a doubler changes what the
card DOES, and the second is worth more. Bounded either way, so neither can override a
genuine theme match.

**Roster diff:** 17 of 64 scaler cards re-ordered their deck list and 5 changed their top
pick; on the `cuts` side 2 of 115 decks changed their top-3 and **none** changed their #1.
Both cut moves are the intended behaviour — Claws Out ("affinity for Cats") leaves the Cat
deck's cut list, Polliwallop ("affinity for Frogs") drops down the Frog deck's.

**The residual, and it is not this defect.** After the fix deck 57 still sits second for
Wizard's Staff, ahead of deck 37, on raw theme overlap: it shares four central themes to
37's two, and one of them is `prowess`, which the Staff genuinely grants. The Wizard decks
now bracket it and 37b leads. Theme overlap favouring a deck the card really does fit is
the model working, not a further hole.

## [G-34] Before committing a deck edit, run `deck.py preflight <id>` — and grade a cut/swap with `deck.py

**Before committing a deck edit, run `deck.py preflight <id>` — and grade a
cut/swap with `deck.py quality`.** `preflight` is the one-call gate the editing
skills use: it folds `legal` + owned/buildable + castability + a full `check_all`
pass into one PASS/FAIL block with a READY/BLOCKED verdict (hard-fails only on an
illegal deck or broken integrity; WIP craft targets are WARN). `quality <id>`
computes a deck-quality vector (buildable · uncastable · interaction/
card-advantage · curve · central themes); snapshot it with `--json` **before** a
change, then `--vs FILE` **after** to flag regressions (interaction dropped,
castability broke, a central theme lost its last copy, curve heavier) so a swap
that *worsens* the deck self-catches. It's a SOFT guard — an intentional trade
(e.g. dropping card advantage for interaction in an aggressive deck) is fine and
it only warns; grade the flagged axis from full text before accepting or
reverting. This is what the `/apply-changes` skill runs around every swap.

**Ownership left the regression list on 2026-12-29.** `--vs` used to print "became UNbuildable"
when an add was not owned, and `--strict` failed on it, so every craft target read as a deck
getting worse. The Player Profile says craft cost is information; it prints as `ⓘ to craft` now.


## [G-35] `deck.py mana` also lints color SOURCES, not just pip demand

**`deck.py mana` also lints color SOURCES, not just pip demand.** After the pip
breakdown it prints "Color sources (lands producing each color)" (basics by
name, nonbasics by color identity — mana dorks aren't counted, and since
2026-09-18 `consistency` SAYS SO; see "The nonland sources the count excludes"
at the end of this section) and flags cards
whose strict colored pips look thin against those sources (`△ Pip-intensive`:
wants CC with <9 sources, or C with <4). This catches the "wants UU but this is
really a U-splash" problem the castability lint (which only checks identity ⊆
declared colors) can't see — e.g. a 3-source green splash flagging GG cards. A
heuristic review signal, not a hard fail; it doesn't gate `check_all.py`.

### BS8-01 (2026-09-02): sources are read from TEXT, in one place

"Nonbasics by colour identity" was the bug. A `{T}: Add one mana of any color` land is
identity Colorless, so every such land counted as ZERO sources — in `mana`, in
`consistency`'s `_deck_source_counts`, and in `deck_color_sources` (which feeds
`pip_depth_warning` and the rationale audit's colour figures). The three copies agreed
with each other, so `check_agreement` could not see it. Measured on deck 21a: B read 5
against a real 12, and `consistency` prescribed "+15 B sources"; 29 roster decks changed
when the count was corrected, and 30 of the 40 `△ Pip-intensive` flags `mana` printed
were artefacts.

`lib.land_production` now reads a land's oracle text (reminder text stripped, one ability
per line): colours added freely, colours added under "Spend this mana only …", colours
added by an ability with an EXTRA mana cost or a sacrifice, an any-colour flag and a
basic-fetch flag; identity is the fallback for the colours the text does not file under
a restriction. `deck.deck_source_profile` is THE count — basics by name; free and
extra-cost production counted (an extra-cost any-colour land IS a source of the colour
from the turn after it lands; it is labelled so a reader can discount it on curve); a
fetch counted for each colour the deck runs a basic of; spend-only mana NOT counted and
listed. `mana` and `consistency` print the composition under the count. The judgment
call recorded here is the extra-cost policy: counting them is optimistic by a turn on
curve, not counting them was the original error. One direction it moved DOWN: a
Village-cycle land's identity colour is spend-only and no longer counts (deck 34 −1 U,
deck 68b −1 W). Note the scan's "seven unconditional in 21a" was itself wrong — one is
free, six are extra-cost, two are restricted; read the labels, not the total.

### 2026-09-04 — the recommender did not agree with the source count

`deck_source_profile` counts a basic fetch as a source of every colour the deck runs a
basic of. `wishlist._land_value`, the model `suggest --lands` ranks on, did not:

    multi = 1.0 if len(used) >= 2 else 0.5 if len(used) == 1 else 0.0
    base  = 3.5 + 4.5 * match * multi

`multi` capped at two colours, so a WUR fetch and a UR tapped dual both computed
`match 1.0 · multi 1.0` -> **base 8.0, identical**. Fetches then lose the synergy
tiebreak (they carry no theme tags), so on deck 57's full 216-row ranking they sat at
**rank 45-47, score 9.5, behind 29 cards tied at exactly 10.5**. Three fetches were the
largest manabase upgrade available to that deck — every worst cast-on-curve row moved
5-8 points — and the tool never surfaced them; the user found them by asking.

Fixed with `_LAND_BREADTH_PER_COLOR` (0.75, cap 1.5), **additive and one-directional UP**.
The multiplicative alternative (dividing by the deck's colour count) would have LOWERED
every two-colour dual in every three-colour deck — re-ranking the roster to fix an
ordering at the top. Nothing below three colours moves, so no existing recommendation is
withdrawn.

### The live residual: `land_production`'s `free` set means three different things

Measured the same day, while testing whether `match` should stop penalising a land for
producing colours BEYOND the deck's. That change is CORRECT in isolation (an any-colour
land scored 8.4, below a fetch's 8.8, when it is strictly the better fixer) but it moved
the **#1 land pick in 89 of 115 decks**, and the cause is not the `match` logic:

* **any-colour every tap** — Starting Town. Genuinely covers every colour, repeatedly.
* **choose ONCE on entry** — Uncharted Haven, Night Market, Valgavoth's Lair, Crossroads
  Village, Mirage Mesa, Edgewall Inn, Tarnation Vista. These supply exactly **one** colour
  per game, fixed when they enter.
* **reachable only by TRANSFORMING** — Branch of Vitu-Ghazi taps for `{C}`; its "add two
  mana of any one color" line fires only when it is turned face up via Disguise. As a land
  it produces no coloured mana at all, and it scored **10.0**, the maximum.
* plus **Scene of the Crime**, whose any-colour ability costs an extra "tap an untapped
  creature you control" and is filed `free`.

All of them report five FREE colours, so any breadth-aware term over-credits nine
Standard lands. **FIXED 2026-09-04**, all four shapes: choose-once sets a new `chosen` key (kept in
`free`, so ACCESS counting is unchanged, and excluded from the breadth credit because it
cannot supply two colours at once); transform-gated lines, granted abilities and extra
non-mana tap costs are excluded. A FOURTH shape surfaced during the fix — **Forgotten
Monument** grants "{T}, Pay 1 life: Add one mana of any color" to OTHER Caves and taps for
`{C}` itself; it had risen to #1 in dozens of decks. Roster effect: the #1 land pick moves
in **8 of 115** decks, every one of them dropping a land that fixes nothing, and colour
SOURCE counts are unchanged because **no roster deck runs any of the ten**.

The `match` follow-on was re-tested on the corrected primitive and is STILL not safe —
**88 of 115** decks change their #1 pick, because the model cannot see an entry condition
(Command Bridge sacrifices itself unless you tap a permanent) and any-colour lands
therefore sweep the top. It stays reverted; do not re-apply without solving that.

### The nonland sources the count excludes (added 2026-09-18)

Counting LANDS and only lands is right and stays: a rock or a dork costs a card and a
turn, so it is not a land drop and must not inflate a land count. **The exclusion was
never the bug. Its SILENCE was.** `consistency` prices every cast-on-curve figure off that
count while `suggest --ramp` recommends exactly the nonland sources it cannot see, printing
"acceleration want: HIGH" on the same deck — two surfaces disagreeing by construction, and
neither said so.

The evidence that the RULE was wrong rather than the decks: **two decks had independently
written the workaround into their own `#: notes:`** before any tool said it. Deck 23 — "a
23rd white source that `consistency` does NOT count, since that model reads lands only" —
and deck 41. When two writers route around a documented rule, the rule is the thing that is
wrong.

`uncounted_mana_sources` prints `ⓘ N NONLAND mana source(s) are NOT in the counts above`,
REPORT-ONLY: no figure moves. Its production rules are **`lib.land_production`'s, run on a
nonland card's text**, so the disclosure and the land count cannot drift apart (G-70) —
which is the entire point, the finding being two surfaces disagreeing. That reuse buys
three exclusions for free, each matching what the land count already does:

- **SPEND-ONLY mana is not counted.** G-35 says so for lands, so counting it here would
  have made the disclosure contradict the rule it exists to complement — 8 roster cards,
  Giada and Hydro-Channeler among them.
- **GRANTED abilities are not counted**, so "Lands you control have '{T}: Add …'" reads as
  the land UPGRADE it is rather than a new source.
- **Extra-cost abilities are counted but LABELLED**, exactly as a land's are.

The PERMANENT filter is the function's own: a land's Add clause is repeatable by tapping, a
sorcery's is a one-shot ritual.

Measured: **75 of 112 decks, 76 distinct cards**, hand-checked at 74 of 76. The two
residuals are an aura that upgrades a LAND ("Enchanted land has '{T}: Add two mana…'",
New Horizons — `_GRANTED_ABILITY_RE` does not phrase-match that form) and one "target
player adds" that could name the opponent (Radiant Lotus).

**Two earlier measurements of this were WRONG, and the error is the lesson.** A
hand-rolled regex written during triage reported 40 decks. `_MANA_SOURCE_RE` — the
EXISTING primitive, which has exactly one caller — reported 89 decks / 97 cards at much
worse precision, matching rituals, spend-restricted mana and granted abilities alike.
G-40's rule fired exactly as written: *reaching a new caller is not free, so re-measure the
primitive AT that caller.* Neither number survived contact with a hand-check.

### 2026-09-20 — the `conditional` tapland bucket held four opposite behaviours

`tapland_kind` returned `conditional` for every non-shock clause, and all three consumers
treated that as "may not be met, score it as tapped". Measured over the pool's 87
conditional lands, the bucket was really four families with **opposite early-game
profiles**:

| clause | pool | when it is untapped |
|---|---|---|
| `fast` — "two or **fewer** other lands" | 11 | turns 1-3 — the best tempo land there is |
| `check` — a basic-land gate | 35 | from turn two, in any deck with real basics |
| slowland — "two or **more** other lands" | 10 | turn 4+ — tapped when it matters |
| board state — "a player has 13 or less life" | 10 | late, if at all |

The project already had half the insight written down: `tapland_profile`'s own docstring
names the 13-or-less-life case as "usually tapped exactly when you want it untapped". What
it had no way to do was tell that case apart from a checkland, whose gate is a fact about
the **deck list** rather than the board.

`_TAPLAND_FAST_RE` and `_TAPLAND_CHECK_RE` split them. `fast` earns the untapped premium
outright, on the same reasoning that already admits a shockland's pay-at-will clause.
`check` earns it only when the CALLER supplies a basic count clearing
`_CHECKLAND_BASIC_FLOOR`; `basics=None` means unknown and stays conservative, which is what
keeps `wishlist --rank` — which has no deck — scoring exactly as before.

**The floor is 12, the roster's p25** (114 decks: min 4 / p10 9 / p25 12 / p50 15.5 / p75
19 / max 24; no deck runs zero). At 12 basics in a 24-land deck, the conservative model —
the chance at least one of the two lands you already control on turn three is a basic —
reads **76%**, and the real rate is higher because you sequence (lead on the basic, play
the checkland second) and because you draw more lands. Only turn one is reliably tapped,
which is equally true of the shockland that already takes the full premium.

Impact: 35 of 676 pool land rows change score once a deck's basics are known; 11 fastlands
gain it unconditionally. Consumers now test `TAPLAND_CONDITIONAL_KINDS` rather than
string-matching, so adding a fifth kind cannot silently change what an existing
`in ("shock", "conditional")` test meant.

### 2026-09-23 — the `check` premium read the basic COUNT and never the basic TYPE

The 2026-09-20 split above put `check` in `TAPLAND_CONDITIONAL_KINDS` and let a deck
earn the untapped premium once it cleared `_CHECKLAND_BASIC_FLOOR = 12` basics. That is
the right rule for the GENERIC spelling — "unless you control a basic land", where any
basic satisfies the gate — and it was wrong for the TYPE-NAMED cycle, which
`_TAPLAND_CHECK_RE` matches in the same alternation: "unless you control a Plains or an
Island" names two basics, and a deck's TOTAL basic count says nothing about whether it
runs either of them.

Found from the other end, during a manabase pass on deck 2 (mono-red, 23 Mountain).
`suggest 2 --lands` ranked **Cori Mountain Monastery** at #2, scored 7.2, labelled
`·check` — tied with Fire Nation Palace, which genuinely is untapped there. Its gate is
a Plains or an Island. The deck runs neither, and never will. It always enters tapped.

Measured before the fix, over on-colour candidates only (a land whose production the deck
cannot use is filtered out before scoring, so those pairs never mattered): **81 (deck,
land) pairs across 54 of 114 decks** were credited the premium for a land that can never
be untapped in them. Worked examples, all verified by hand against the deck's basics:
deck 11 (Swamp only) was offered Great Arashin City, gated on a Forest or a Plains;
deck 50 (Forest only) was offered Kishla Village, gated on an Island or a Swamp.

The fix is in the predicate, not the caller, because G-35's whole point is that there is
ONE of it. `lib.tapland_check_types(text)` reads which basics the gate names — `None` for
a non-checkland, an EMPTY frozenset for the generic form, a non-empty one for the named
cycle — off *named capture groups added to `_TAPLAND_CHECK_RE` itself* rather than a
second regex, since a parallel pattern for "which types" is the drift shape this project
keeps paying for. `tapland_kind(text, basic_types=None)` then returns `unconditional` for
a named gate the deck cannot meet, which is the literal truth and keeps it out of
`TAPLAND_CONDITIONAL_KINDS`, so no consumer has to special-case it. Omitting
`basic_types` reproduces every pre-fix answer exactly — `wishlist --rank` has no deck and
must not silently re-rank.

Three callers opted in: `wishlist._land_value` (the premium), `deck.suggest_lands` (the
premium AND the `·check` marker, which was making the same wrong claim to the reader),
and `deck.tapland_profile` (the `consistency` tempo line, which walks a deck's own lands
and so always knew the answer). `lib.BASIC_TYPE_COLORS` is the one basic-name→colour map
both files read.

Roster diff, measured by running `suggest_lands` over all 112 decks twice with the
predicate monkeypatched back to its pre-fix form: **79 (deck, land) scores moved, 91
`·check` rider labels corrected, 63 decks changed at least one row, and 6 decks' #1 pick
changed** — 11/52/53/70 off Great Arashin City onto Realm of Koh, 50/69a off Kishla
Village onto Ba Sing Se. Every one of the six moves off a land the deck cannot untap.

The empty-frozenset-vs-`None` distinction is the part that is easy to get wrong and is
pinned by its own test: `if not types` merges "any basic satisfies this" with "this is
not a checkland", and merging them would hand the generic cycle to the type check, where
`need & basic_types` is empty for every deck and every checkland reads unconditional.

**2026-10-02 (BS11-17) — "your commander's color identity" is not five colours.** Command Tower and its kin were read as any-colour lands, so a G/W/U Brawl deck counted a black and a red source it could never produce. `lib.land_production(commander=)` resolves the clause to the commander's colours (an EMPTY set — no commander — produces nothing, which is the rules answer; `None` keeps the old all-five read for callers that cannot know). `deck_source_profile` and `uncounted_mana_sources` take `deck_meta=`, passed by `mana`, `consistency` and the dashboard. **Residual closed 2026-12-28 (tooling plan batch D):** `deck_color_sources` takes `deck_meta=` and `wishlist._land_value` takes `commander=`, and a test fails any caller that leaves the header out. Roster diff over 161 decks: source counts fell in 36 (only colours outside the commander's identity), no needs header changed, no #1 land pick changed, and Command Tower's own rank rose in the four mono-colour Brawl decks (118 57→11, 119 39→2, 120 55→10, 121 38→4), where five colours had read as four wasted. The live case the fix guards is a hybrid pip: one invented black source made `{W/B}` "either half" in a white deck and silenced the depth warning.

**2026-10-06 — the nonland disclosure's two silences, and a wider any-colour read.**
Deck 21 runs Bloom Tender (Vivid: "For each color among permanents you control, add one
mana of that color") and Enduring Vitality ("Creatures you control have '{T}: Add one mana
of any color.'"), and `consistency` printed no `ⓘ NONLAND` line at all: `land_production`
read the first as producing nothing, and the second is a GRANTED ability, excluded by
design. Pool survey of permanents whose mana `land_production` read as nothing: 148, most
of them Treasure-maker reminder text (correctly excluded). Three spellings of "you pick the
colour" were never matched — "N mana in any combination of colors" (the plural has no
"any" after "of"), "N mana of different colors", "a chosen color" — and "Choose a color.
Add … mana of that color" is per-activation any-colour access. 35 pool cards moved from
nothing to a reading, Desert Cenote (a LAND) among them. A board-dependent colour (Vivid,
"color among…", "a color of a permanent you control", "the exiled card's colors") goes to
a new `board` bucket, NEVER `free`, so no count moves — and three cards that WERE read as
free rainbow sources move out of `free` correctly: Plaza of Heroes, Mox Amber and The Grey
Havens (their colour depends on which legends you control). The disclosure labels a board
source `board-dependent` and a creature grant `granted to creatures`; a grant to lands /
Treasures / Caves / artifacts stays silent (an upgrade of something already counted). An
ENTERS-triggered Add is excluded as a one-shot (Realm-Scorcher Hellkite, Outcaster
Trailblazer); attack- and counter-triggered mana recurs and stays (Electro, Berta) — a first
draft that dropped every triggered line removed 30 real disclosures. Roster: 79 → 80 decks
disclose; Bloom Tender appears in 10, Enduring Vitality in 10. Nine decks' SOURCE counts
rose, every one from Baxter Building or Three Tree City now counting as a {4}/{2} filter,
the existing `conditional` convention; 0 tier floors moved (the floor reads no sources).

**Typed basic fetches (2026-10-23, deck-89 tooling Batch 2).** `land_production` reported only THAT a
land fetches a basic, and every consumer credited it with every colour the deck runs a basic of. That is
true of Evolving Wilds ("a basic land card") and false of a fetch that names its types — the SNC
hideouts ("a basic Forest, Plains, or Island card"), Maestros Theater, the Landscapes. Deck 89 read
Maestros Theater (Island / Swamp / Mountain) as a green source. `fetch_types` now carries the named
types (None = any basic) and `deck_source_profile` counts the intersection with the deck's basics. Pool:
146 untyped, 45 typed, none misread. Roster diff: ONE deck's sources moved (89: G 25 → 24), 0 tier floors.
**Residual, measured and left:** a NONBASIC typed fetch (Misty Rainforest, Polluted Delta, Scalding
Tarn — "a Forest or Island card") did not match `_FETCH_BASIC_RE` at all and counts as NO source; its
real reach is the deck's basics AND typed duals of those types. Only deck 89 ran them (3 cards).

**CLOSED 2026-12-27, once 38 decks ran them.** The residual had stopped being small: the 2026-12-27 land
swaps put real fetches in most Brawl decks, and `consistency` showed colours FALLING as they went in (deck
78: U 21 → 18, its commander 74% → 67% on turn three) while `--tempo`, which had its own reading of the same
text, showed a gain. `lib.typed_fetch` is now the one reading, used by both; `land_production` returns the
types as `fetch_land`, and `deck_source_profile` counts the fetch for each colour of every land in the deck
carrying one of them. Roster: 38 of 163 decks' sources rose, none fell, 0 tier floors moved (the floor reads
no sources), and `check_all`'s "below 50% on curve" sweep fell from 63 cards to 38. Convention kept from
basic fetches: one findable dual makes the fetch a full source of its colours; depletion is not modelled.
**The recommender half closed the same day**: see the 2026-12-27 entry under G-37.

Moved here from the rule to keep it under the word cap: the nonland exclusion is right (a rock is not a
land drop) and its SILENCE was not; Vivid-style colour is `land_production`'s `board` bucket, never
`free`; and `uncounted_mana_sources` runs `land_production` on a NONLAND's text, so the spend-only and
granted-ability exclusions are literally the same ones.

**2026-10-25, two narrowings and a disclosure.** `lib._EXTRA_RESOURCE_COST_RE` (`{E}`, "remove a …
counter from") files an any-colour ability behind energy or counters as `conditional`, labelled
the way an extra mana cost already was (Aether Hub, Mirrodin's Core). `lib._GATE_ONLY_RE` ("a Gate
you control could produce") files Plaza of Harmony's colour under `board`, since what it makes
depends on the Gates you hold. Reflecting Pool and pay-life lands are unchanged. Roster: 0 decks'
source counts moved, because no deck ran these lands. Separately, `deck.land_rainbow_enablers`
(`_LAND_RAINBOW_RE`) names the nonland PERMANENTS that make every land any colour or every basic
type (Leyline of the Guildpact, Chromatic Lantern style), and `consistency` prints them as an ⓘ
line. Instants and sorceries are excluded, because a one-turn effect is not a manabase. The line
is disclosure only, and no count reads it: the source figures stay what the lands make with the
permanent absent.

**Identity is a FALLBACK, not a source (2026-10-25).** `land_production` folded a card's colour
identity into `free` unconditionally, on the ground that a land's identity IS its mana symbols.
That is true of a dual whose text is only reminder (Blood Crypt) and false of a land whose
identity comes from an activation COST: Duskmantle, House of Shadow ("{T}: Add {C}." /
"{U}{B}, {T}: … mills") read as an untapped U/B dual and topped `suggest --lands` for deck 91.
Identity now applies only when the reminder-stripped text prints no mana ability at all. Pool:
87 rows changed, all identity-from-cost corrections (the Kaldheim sac-uncommons now make one
colour, the Landscapes keep only their fetch, The World Tree is a G land, Skemfar Elderhall
stops being a B source); the Thriving lands needed one guard, since identity had been what kept
their printed colour out of `chosen`, and the line now says so itself (`printed`). Roster: 2 of
126 decks' source counts moved (89: B 24→23; 90: −1 each of B/R/U/W), 0 tier floors.
**Firebending joined the nonland disclosure the same day** (`combat-only`): its mana lives in
reminder text every reader strips, so a deck of firebenders disclosed nothing; 21 roster decks.
Mis-flag to avoid when grading this area: Demolition Field IS a basic fetch for you (its full text
ends "You may search your library for a basic land card") — a 200-character slice hid that.

**2026-11-02 — moved here from the rule to make room.** The rule used to say that
`tapland_kind`'s `conditional` bucket **merged FOUR opposite behaviours until
2026-09-20**: a fastland, a met checkland, a slowland and a board-state condition all read
as one "maybe tapped". `fast` and `check` now earn the shockland premium, and the other two
stay conservative.

**Same day (tooling Batch G): a fetch with no mana of its own reads TAPPED.** Evolving
Wilds, Terramorphic Expanse, Hobbit Hole, the five SNC hideouts and Escape Tunnel enter
untapped but make no mana themselves; they fetch a basic that "enters the battlefield
tapped", so the mana arrives a turn late, exactly as from a tapland. `tapland_kind` read
them as None (untapped), so `suggest --lands` printed no `·tapped` and `consistency`'s
tapped-land count missed them. They read "unconditional" now, and Fabled / Elven Passage,
which untap the fetched land with enough lands, read "conditional". A fetch land that also
taps for mana itself (the Landscapes, Promising Vein, Urza's Cave) stays None.
- 28 of 134 decks' tapped-land counts rose.
- No score moved: `_land_value` already withheld the untapped premium from any fetch.
- The tempo simulation was unchanged: it checks the fetch before the enter clause.
- Hobbit Hole's 11.5 in deck 40, filed as an untapped-dual score, was fixing 8.0 + synergy
  2.0 + scarce-colour 1.5 all along. The real defect was the missing marker.


**Entry-turn-only colour (2026-11-06).** Mirrex reads "{T}: Add one mana of any color. Activate
only if this land entered this turn." — any colour on the turn it is played, {C} for the rest
of the game. `land_production` filed it `free`, so it counted as a five-colour source in every
source figure; found checking deck 97's manabase, where it inflated W/R/G by one each. It now
lands in an `entry` bucket that `deck_source_profile` does not count and labels "colour only on
the turn it enters". The lookahead in `_ENTRY_TURN_ONLY_RE` is load-bearing: the MSH cycle
("…entered this turn OR if you control a basic land") is a standing gate G-87 prices, and must
stay free and gated. Roster diff: 1 of 135 decks (97, the only Mirrex deck), 0 tier floors.
**Spire of Industry was left `free` deliberately**: its "if you control an artifact" is a
deck-composition fact, no roster deck runs it, and moving it to `board` would zero it in the
artifact decks that would play it. Residual: `suggest --lands` still credits it in a deck with
no artifacts.

## [G-36] `deck.py consistency <id>` is the PROBABILITY layer `mana` lacks

**`deck.py consistency <id>` is the PROBABILITY layer `mana` lacks.** `mana` diagnoses
("wants UU, only 6 U sources — thin"); `consistency` puts numbers on it via an exact
hypergeometric model: opening-hand **keepable %** (2–5 lands in 7), **screw/flood %**,
**land-drop consistency** (P of ≥N lands by turn N), and — per colored card — **P(casting
on curve)** at turn = its mana value (capped at 5), with a **Karsten-style source
recommendation** for the ones that come up short ("62% on T3 → want +2 R sources"). This
is what caught deck 8's 1-red-source splash reading 12% on turn 2 (The Ruinous Wrecking
Crew) — the "is this splash even castable" question the source-count lint only hand-waves.
The fix note is source-count-aware: a **thin (≤3-source) splash** color is reframed as
"cast late or cut, don't chase it on curve" rather than printing an impractical land
count (15 R sources), and an **early double pip in a MAIN color** ({B}{B} on T2) reads
"color-hungry — expect it a turn or two later" instead of being mislabeled a splash.
Strict pips, plus any hybrid that BINDS — a hybrid is strictly easier only while the
deck can produce either half, and at zero sources of one, `{B/G}` IS `{B}` (`binding_pips`,
added 2026-09-17; the same rule `mana` uses);
multi-color costs use per-color independence (a mild over-estimate). `--on-draw` models
the extra card; `--target P` sets the cast-probability bar (default 0.90). A planning
aid, not a guarantee (mulligans/scry/draw shift the real numbers) — it doesn't gate
`check_all.py`. Pure math helpers (`hypergeom_at_least`, `cards_seen`, `cast_probability`,
`min_sources_for`, `opening_land_stats`) are unit-tested in `tests/test_deck.py`.

**BS11-68 / BS11-74 (2026-10-02).** The → note asked for `min_sources_for` on the worst
colour alone, but `cast_probability` multiplies every colour's term, so following the advice
could still leave the card under target (deck 30's Cuboid Colony at 83.9%), and a row whose
colours each cleared the target ALONE printed nothing while jointly below it — 136 such rows
roster-wide. `joint_source_plan` adds one source at a time to the colour with the lowest term
until the product reaches target (reducing to `min_sources_for` for one colour) and returns
None past the land count, which routes to the colour-hungry note. Every below-target row now
has a note. Separately, `total or 60` labelled an empty file a "60-card deck"; it is refused.

**2026-10-06 — P(a tapland in your first three land drops).** Hand-rolled six times on
2026-09-20 and it decided both manabases, so `consistency` now prints it under the tapland
line: hypergeometric over the deck's lands (`deck.tapped_in_first_drops`), unconditional
taplands first and "if every conditional one enters tapped" beside it. A CEILING on the
tempo cost — you choose which land to play, and a turn-1 tapland usually costs nothing.
REPORT-ONLY, like `tapland_profile`, for G-25/G-60/G-86's reason.

**Fetch pressure and the basic rebalance (2026-10-23, deck-89 tooling Batch 2).** Two report-only
lines. `fetch_pool_pressure` fires when basic fetches number at least the deck's basics and names any
card that "plays lands from your graveyard" — deck 89 ran 11 against 10 with Szarel and Ancient
Greenwarden replaying them, and every count prices only the first search (a failed search still
sacrifices, so a sacrifice payoff still fires; the land drop is what is lost). 1 of 124 decks at landing;
69b next at 6 against 8. `basic_rebalance_hint` answers a question no surface asked — whether the
EXISTING basics sit in the right colours. Deck 89's Forest-for-Mountain fix (18 red sources for 6 red
cards, 23 green for 47) was found by hand-building scratch variants; the hint is that search, through
`cast_on_curve_rows`, for each pair of basic types the deck runs (never moving the last basic of a
colour, never proposing a colour with no basic). Calibration: 69 of 124 decks show SOME gain; nonzero
gains run p25 4.6 / p50 8.6 / p75 16.0 / p90 25.3 / max 45.8 summed points, so a floor of 0 would fire on
56% for a point or two (the G-07 shape) and p75 (the G-85 rule) fires on 17. It sums shortfall over every
card equally, so it prints the costs beside the gains: a key card in the losing colour is the reader's
call. It moves a SOURCE, not a land TYPE — checklands, Verges and typed fetches are not re-priced.

**`--tempo` (2026-10-28) is the half the closed form cannot price.** The table above asks
whether the right SOURCES are among the cards seen by turn N, so a tapland and an untapped
dual of the same colours score identically — Dragonskull Summit against Thriving Moor in
deck 92 priced at exactly zero, and the decision could only be guessed. `simulate_tempo`
deals the deck and plays one land a turn, reading each land's enter clause through
`lib.tapland_kind` against the lands actually in play (checkland types and typed duals,
fast/slow windows, Starting Town's first three turns, snarls revealing from hand, shocks
paid, Verge gates, fetches finding a tapped basic; a BOARD condition — 13 life, a
planeswalker, an Equipment — counts as tapped). Each target turn is played toward that
turn (taplands early, an untapped land on the turn), a cost is payable only by Hall's
condition (one land makes ONE mana — the access model lets a dual pay both halves of
{B}{R}), and each shuffle is played twice, honouring enter clauses and with every land
untapped, so the gap is the tempo cost with the sampling noise largely cancelled.
Validated: with every land untapped the "N lands by turn N" figure matches the closed form
within ~2 points (the residual is fetch thinning). Measured over all 131 deck files at the
time: tapped lands cost a median **2.7** points of on-curve chance per card (p25 1.0 / p75
4.0 / p90 5.3; worst 45a at 14.5, 89 at 12.9). A SINGLE land swap moves a deck ≤0.4
points: Summit for a basic gained colour access but lost ~0.5 points of turn-2 mana (it can
enter tapped before a Swamp or Mountain), Summit for a tapland gained ~0.3 points a turn.
REPORT-ONLY for G-25's reason — it never reaches `tier_band`. Not modelled: mulligans,
card draw, a shock's life, colours behind an extra mana cost.

**True fetches run out too (2026-12-27).** `fetch_target_pressure` is the land-TYPE twin of the
basic-fetch line: it names a fetch whose findable lands number no more than the fetches that share them,
counting a shared land once. Deck 84 ran three fetches over three findable lands, so the third could find
nothing, while the source counts credited all three in full. Measured on the 38 decks running a true
fetch: it fires on 5 (84, 98, 100, 107, 110). Counting basic fetches as competitors too would
fire on 12, and was left out: a basic fetch can usually take a different basic. `suggest --lands`
prints `⚠N fetches` on a pick that would be crowded once added. No score or source count changes;
`--tempo` already removes each land it fetches.

## [G-37] `deck.py suggest --lands <id>` is the manabase RECOMMENDER `consistency` was missing

**`deck.py suggest --lands <id>` is the manabase RECOMMENDER `consistency` was missing.**
`consistency` DIAGNOSES a color-source shortfall ("want 18 R, have 12") but nothing turned
that into a list of lands — and plain `suggest` is structurally BLIND to lands (it filters
candidates to cards sharing a synergy THEME, and lands rarely do, so a manabase fix never
surfaces; this is why a batch of hand-picked land/fixer suggestions once had to be found by
a manual CSV query). `--lands` scores each on-color land by **FIXING value** (`wishlist.
_land_value` — produces the deck's colors, untapped premium; the DOMINANT 0–10 axis) plus
two BOUNDED nudges: **synergy** (`_land_synergy_bonus` — a land whose ability plays a deck
theme, e.g. Abandoned Air Temple's team-pump in a go-wide deck: *lands sometimes have
relevant text*) and **shortfall** (`_land_shortfall_bonus` — favor the color the deck is
scarcest on, from strict pip-demand vs current sources). Both caps ≤2 so fixing decides and
the nudges only break near-ties (gated by `check_suggest` anchor 9). `--owned` scours the
collection for 0-wildcard fixers (usually the answer — it surfaced deck 39's owned Boros
duals); `--unowned` ranks craft targets (untapped premium duals first); `--full` prints the
land's oracle text so you grade the ability, not just the fixing. It excludes lands already
in the deck and off-color/colorless-only lands (they don't fix THIS deck).
**It now defaults to the deck's own `#: format:`, as the card-facing `suggest` always did.**
It previously filtered only when someone passed `--format` explicitly, so a plain
`suggest --lands <id>` on a Standard deck offered Underground River and Duskmantle, House of
Shadow as craft targets — neither Standard-legal. On a WILDCARD-SPEND recommender an
unfiltered pick costs real resources, and it is the "recommending a craft without a legality
check" failure this file warns about elsewhere. Found by USING the tool to build a deck, not
by a test. `--any-format` still shows everything.

### LIVE RESIDUAL (2026-08): the top of the list is not always a land

Replacing an unowned mythic land in deck 52, `suggest --lands 52` returned this top four,
and **not one of them is playable in the slot**:

| Rank | Card | Score | Why it fails |
|---|---|---|---|
| 1 | Mudflat Village | 9.2 | `{T}: Add {B}. **Spend this mana only to cast a creature spell.**` 16 of the deck's 36 nonland cards are noncreature spells — 44% cannot use it. Its other ability returns Bat/Lizard/Rat/Squirrel; the deck has none |
| 2 | Tarrian's Journal | 9.2 | **Not a land.** Front is a `{1}{B}` Legendary Artifact — Book |
| 3 | Grasping Shadows | 8.3 | **Not a land.** Front is a `{3}{B}` Enchantment |
| 4 | Aclazotz, Deepest Betrayal | 8.1 | **Not a land.** Front is a `{3}{B}{B}` Legendary Creature — Bat God |

Ranks 2–4 all carry a land on the **back** face, reachable only by transforming — never by
a land drop. The card that was actually correct, **Hidden Necropolis** (a common whose
`{4}{B}, {T}, Sacrifice` discovers 4), ranked **8th**; the next-best real land, Midgar,
ranked 8th-equal and is a genuine land only because ITS front face is the land half.

**Why nothing caught it.** Maindecking rank 2, 3 or 4 in the `# Lands` block leaves the deck
with one fewer real land and **INV-04 passes**: the line parses, the set code exists, the
collector number is held, the card is Standard-legal. `check_all` has no notion of "is this
line a land". The deck would simply play badly.

**Root cause is G-63's class one layer out.** The pool row for a DFC records a land type
whenever EITHER face is a land, and the candidate filter read that row. The accessor rule
("ask which face a column describes") was never applied to the land-ness predicate itself.

**FIXED 2026-08-09.** `suggest_lands` now admits a candidate only when
`_primary_type(type_line) == "Land"` — the FRONT face, which is what a land drop can play.
Measured: **81 pool cards** carry `// Land` on a non-land front and were all eligible
before. Midgar, City of Mako correctly SURVIVES the change (`Land — Town // Sorcery —
Adventure`), which is the case `lib.primary_type`'s own docstring calls out.

The lesson is not "DFCs are tricky" — it is that **`wishlist._is_land` was given this
exact fix in BS2-11 and its sibling recommender was not.** One rule, applied in one place
and not the other, for a year, on two commands that answer the same question about the
same pool rows. When you fix a face-reading predicate, grep for the others.

**Rank 5 was recorded as a fourth miss, and on re-measurement IT IS NOT ONE.** The claim
was that Great Arashin City (*"enters tapped unless you control a Forest or a Plains"*,
unreachable in mono-black) "scored 5.8 fixing rather than the 4.6 given to a flatly-tapped
land, i.e. the scorer treated an unsatisfiable condition as sometimes-satisfied." Measured
2026-08-09:

| land | shape | fixing |
|---|---|---|
| Great Arashin City | mono-B, conditionally tapped | 5.8 |
| Foul Roads | mono-B, conditionally tapped | 5.8 |
| Forum of Amity | **B/W dual**, tapped | 4.6 |

The 5.8-vs-4.6 gap is COLOUR MATCH — a mono-coloured source the deck fully uses against a
dual it half-uses — and has nothing to do with tapping. Both conditional lands are denied
the untapped premium exactly as a flat-tapped land is, because the substring test sees
"enters tapped" in the clause. **The original note compared two cards that differ on a
second axis and attributed the gap to the first.** Re-measure a scoring claim against a
control that differs in only the axis being blamed.

**The real limitation is the OPPOSITE one, and it is conservative.** A conditional land is
scored as always-tapped even for a deck that trivially meets the condition (Great Arashin
City enters untapped in anything running a Forest), so it is UNDER-scored, never over-.
Deciding satisfiability needs the deck's contents, which `_land_value` is not given — so
`suggest --lands` prints `·tapped?` and the clause instead of guessing (G-52).

**The RESTRICTED-MANA miss was real, and is fixed (2026-08-09).** Mudflat Village reads
*"{T}: Add {B}. Spend this mana only to cast a creature spell."* — a black source for
creatures and nothing at all for a removal spell — and it ranked **#1** of deck 52's land
suggestions at 7.2 fixing. `_land_value` now tracks restricted production separately (per
LINE, because the qualifying sentence follows the Add sentence inside one ability, and the
clause scan stops at the period before it) and HALVES the fixing premium when every colour
the deck wants from that land is restricted. Mudflat drops to 5.4, below the unrestricted
mono-B sources at 5.8, which is the ordering a manabase wants. 37 pool lands carry the
clause. The discount is one-directional — it can only lower a land, never invent one — and
half rather than zero because the restriction is narrow: near-full value in a creature
deck, near-dead in a spell deck, and `_land_value` is told only the deck's COLOURS. Hence
the `·restricted` marker for the judgment the score cannot make.

**So: read the type line, the tapped clause and the spend clause.** The type-line half is
now enforced and the restricted half is priced; the two `·` markers are there because the
remaining judgments need the deck, not the card.

### 2026-09-04 — `·tapped?` was a second, narrower copy of the tapland predicate

`suggest_lands` decided conditional-tapping with a bare `tapped and "unless" in low`,
while `tapland_profile` used `deck._TAPLAND_COND_RE`. Two implementations of one question
inside one file — and the narrower one missed every SHOCKLAND, which states its condition
BEFORE the tap clause ("As this land enters, you may pay 2 life. If you don't, it enters
tapped"). Both surfaces route through the one predicate now; fixing the classifier alone
would have left the sibling wrong.

### The breadth credit's measured cost

The G-35 credit re-ranks the **#1 land pick in 22 of 115 decks** — 21 at 0.5 and 25 at
1.0, so the constant is not what drives it. The flip is fetch-over-untapped-dual, and it
happens because the pre-existing gap was only **0.2** (deck 8: untapped dual 11.7, fetch
11.5) with fetches already carrying a **+1.3** synergy-tag advantage that was just barely
insufficient. Any positive credit tips it.

Judged defensible: in a three-colour deck a basic fetch genuinely is the better FIXER,
which is the axis this model scores, and the tempo cost is reported separately — by the
`·tapped` marker and by `consistency`'s tapland line, which the shockland fix above has
just made trustworthy. The top of a three-colour deck's list is now an 8-way tie among
seven basic fetches plus Demolition Field; that is HONEST rather than saturated (those
cards have the same effect) and the `Have` column does the disambiguating.

### 2026-09-06 — the rider is a tie-break, and why not a score term

`suggest 56 --lands --owned` scored Temple of Triumph, Boros Guildgate, Sun-Blessed Peak and Wind-Scarred Crag identically at 10.9: every term is about FIXING and nothing read the ETB or the activated ability (the blindness G-42 records for doubler decks). `_land_utility` reads seven cues on reminder-stripped text (creature land 0.4, draw sink 0.4, scry / surveil / activated sink 0.3, ETB ping 0.2, lifegain 0.1; a sink restricted to one creature type prints `sink~`) and is used as the SECOND SORT KEY only. An additive nudge was considered and declined: the smallest fixing step between real land classes is 0.1 (a choose-one any-colour land against a filter land), so any nudge large enough to matter crosses it and re-ranks lands on the rider. Pinned: every pick's `score` equals fix + syn + short, and score order is unchanged.

### 2026-09-20 — a land already in the deck was never a candidate

`suggest_lands` opened with the candidate filter `suggest` proper uses:

```python
if not name or nl.split(" // ")[0] in deck_names or nl in BASICS:
    continue
```

For NONLAND cards that is right and G-04 says why — proposing a card the deck already
runs is the `+In` staleness bug, which deck 28 hit live. `suggest_lands` inherited it
verbatim, and for a MANABASE it is wrong: two-to-four copies of a dual is ordinary
construction, so the filter made the recommender structurally unable to say the sentence
that fixes most manabases — *play another copy of the untapped dual you already run*.

Found by hand. Standard holds exactly **three** W/U duals that do not enter
unconditionally tapped (Floodfarm Verge, Gleaming Bastion, Hallowed Fountain) out of
fifteen dedicated W/U duals; decks 16 and 79 each ran **singletons of all three**, and
duplicating them was the entire fix for both, at zero wildcards. What the tool offered
instead was its untapped top end — Hobbit Hole, Evolving Wilds, Elven Passage, Escape
Tunnel — every one a basic-FETCH that puts the fetched basic in **tapped**, so they score
high on G-35 fixing breadth and are strictly worse than a tapland on the axis in question.

Now only the format copy limit and basics exclude, and an `In` column carries the count
already in the deck so a duplicate cannot read as a new card. Roster diff: **58 of 112
decks' #1 land pick is now another copy of a land they run**, and every example is a
singleton untapped dual (the Verge cycle, Floodfarm Verge, Bleachbone Verge…). A
duplicate appears somewhere in the top five for **96 of 112**.

### 2026-09-23 — the recommender was correct and `/tune-deck` was not running it

The 2026-09-20 change above only pays off if the list gets OPENED, and the skill that
tunes decks was gating it. `.claude/commands/tune-deck.md` step 5b grouped `--lands` with
`--ramp` and `--interaction` under one rule — *"if the scorecard says the deficit is
interaction or mana, the fix comes from here"* — which is right for the other two and
became wrong for `--lands` the moment a land already in the deck became a pick. The
recommender's commonest output is now advice for a manabase that is **not** deficient,
i.e. precisely the deck the gate skips.

Deck 2 is the worked case that found it. Mono-red, R 24, `consistency` reporting every
coloured card casting on curve at ≥90% — no scorecard would ever have opened the list.
Sitting in it: a second Fire Nation Palace, owned, adding a firebending mana sink to a
deck with no other flood outlet, at **R 24 → 24 and keepable 84.4% → 84.4%**. Nothing a
probability surface can show, because nothing on a probability surface moves.

That is the general shape, and it is why the new step 5c tells you to read the TEMPO line
rather than the colour counts. Swapping an unconditional tapland for an untapped dual of
the same colours moves no source count and no cast-on-curve figure; the entire gain is
the turn it stops costing, and `consistency` is blind to that by design (G-35 —
report-only tempo context, never a score). Deck 1 took exactly that trade the same day:
−Bloodfell Caves −Temple of Malice for second copies of Blazemire Verge and Blood Crypt,
**B 17 → 17, R 16 → 16, every cast-on-curve figure identical**, taplands 5 → 4 with the
two unconditional ones gone. The rotation cost is real and was reported rather than
buried: Temple of Malice (FDN) was legal to ~2029 and the two adds run to ~2027 and
~2028.


The transferable half: *a filter copied between two surfaces carries the assumption that
justified it.* Skip-what-you-run encodes "one copy is enough", which is true of a spell
and false of a land.

**BS11-31 (2026-10-02).** Shocklands earned the untapped premium from 2026-09-04 but still
printed the bare `·tapped?`, whose legend says "scored as tapped" — the marker contradicted
the score beside it. They print `·shock` now, and the legend names it.

**Owned options are footnoted (2026-10-20, tooling batch 5).** The default view leads with craft targets,
so on deck 85 all 50 owned qualifying lands sat below the 20-row window and the best of them (#28 of 247)
surfaced only once `--owned` was added by hand. `suggest_lands` now counts owned picks before the window cuts
the list, and the default view prints how many qualify, how many were shown, and where the best ranks.

**Typed fetches in the recommender (2026-10-23).** `suggest --lands 89` ranked Brokers Hideout,
Cabaretti Courtyard and Obscura Storefront in its top six as `Prod BRG`, score 12.3, above every
untapped dual — `_land_value` and `suggest_lands` both credited a fetch with every deck colour. They
read `fetch_types` now; deck 89's #1 pick moved to Demolition Field, the only #1 change on the roster.
Open question, not built: a `{1}`-to-sacrifice untyped fetch (Demolition Field, Promising Vein, Shire
Terrace) is priced like any fetch, with no tempo discount for the activation.

Moved here from the rule (word cap): the rider-tiebreak case was four Boros taplands tied at 10.9 — a
scry, nothing, a draw sink, a life point; and the owned-lands footnote landed 2026-10-20.

**2026-10-25:** the G-35 narrowing reaches `suggest --lands` through `land_production`, so Aether
Hub, Mirrodin's Core and Plaza of Harmony no longer price as free five-colour lands. They fell out
of deck 90's top picks, and no other deck's #1 pick changed.

Moved from CLAUDE.md for the word cap (2026-11-30): a TYPED fetch is priced only on the
colours it reaches — three SNC hideouts read as BRG tri-lands in deck 89 until 2026-10-23.

**2026-11-30 — a FETCH is scored by how its basic ARRIVES (deck 110, the owner's call).**
`_land_value` withheld the untapped premium from every basic fetch, so Prismatic Vista (basic
arrives untapped) tied Terramorphic Expanse (tapped) at 10.3, and Promising Vein (taps for
{C}, pays {1} later for a TAPPED basic) outranked Fiery Islet. `lib.fetch_delivery` classifies
the search: `untapped` (Vista) earns the full 1.5, `partial` (Fabled Passage, untapped once
you control four lands) 0.75, `tapped` (Evolving Wilds; Elven Passage too, whose untap needs
an Elf, a deck fact the helper cannot see) 0, `delayed` (a mana cost on the fetch) −0.5.
Two synergy fixes ride with it. A fetch never says "Add", so in a deck whose central themes
include `mana` every other land took the synergy nudge and every fetch none; a fetch now
reads as producing mana. **Dropping `mana` from land synergy for EVERY land was measured and
REJECTED**: it changed the #1 pick in 96 of 147 decks, letting incidental tags (`etb`) outrank
fixing. And a fetch's own `sacrifice` / `ramp` / `pay life` tags no longer count, since that
is how a fetch works: left in, Fabled Passage outranked Blood Crypt in a two-colour sacrifice
deck on synergy alone. Last, an exact tie puts a turn-one-untapped land before a `partial`
fetch; by name alone, "Fabled" beat "Hallowed Fountain" and lost to "Blood Crypt" (14 of the
31 #1 changes before that rule). Final roster diff: #1 pick changed in **18 of 147** decks
(10 Prismatic Vista, 7 Fabled Passage where its breadth scores strictly higher, 1 Blooming
Marsh replacing the delayed Demolition Field); best OWNED pick changed in 32 (Promising Vein
lost all 5 of its).

**2026-12-27: the true fetch lands.** `suggest_lands` skipped any land that prints no mana, so the ten
Onslaught/Zendikar fetches and Potential Horizon could not be recommended to any deck, however many shocklands
they could find; `wishlist --rank` priced the three on the wishlist as neutral (3.5). `deck.typed_fetch_reach`
is now the one reading `deck_source_profile` and `suggest_lands` share: the colours of every land carrying a
named type, how many there are (`·finds N`), and whether any of them can enter untapped (a deck whose only
Forest is a triome earns no untapped premium). A fetch that finds nothing is still skipped. On an exact tie an
untapped dual comes first (it needs nothing left in the library), then the fetch that finds more. Potential
Horizon enters tapped when you go first, so it earns half the premium; `tapland_kind` read it as
unconditional. Roster: fetches appear in 43 of 161 decks (every deck that has a target and where they are
legal), the #1 pick changed in 23, and no other land's order moved. Checked against `simulate_tempo` on four
decks (one basic swapped for each candidate): the fetches landed level with the best untapped duals, Potential
Horizon below them on the play, and tapped basic fetches last. Single-land differences there are within noise,
so read the top group as a tie. **Residual:** depletion is not SCORED (`·finds 3` scores as `·finds 14`; a crowded pick is marked, G-36),
and `wishlist --rank` has no deck, so it credits a fetch only with the types it names.

## [G-38] `deck.py suggest --ramp / --interaction / --needs` are the NEEDS model — the structural axes the

**`deck.py suggest --ramp / --interaction / --needs` are the NEEDS model — the structural
axes theme-`suggest` is blind to.** The theme model answers "what SYNERGIZES"; a mana dork,
a fixer, or a board-dependent removal spell fills a STRUCTURAL need (fixing / acceleration /
interaction) it can't see — so these opt-in modes score against a shared **`deck_needs(d)`**
profile (per-color source deficit, curve top-heaviness → accel-want, interaction count vs
target) instead of themes. Never weaken the gated theme filter to surface them (the idf model
was BUILT to reject catch-alls); add a parallel path. **`--ramp`** ranks repeatable mana
sources (dorks/rocks; instants/sorceries excluded as one-shot rituals) by CHEAPNESS × the
deck's accel-want (a cheap dork ramps a top-heavy deck; a 2-color deck's fixing is nearly
solved, so fixing is only the bounded scarce-color bonus) + **restriction-fit** (a restricted
dork — "add R only for Equipment spells" — is boosted in a matching deck, penalized in a
mismatched one; `_ramp_restriction_fit`) + a power tiebreak — surfaces Purple Dragon Punks
atop deck 39. **`--interaction`** surfaces removal INCLUDING off-theme (the fix — theme-suggest
filters it out), ranked by power + a bounded **scaling boost** for a board-dependent spell the
deck supports (`_int_scaling` detects fight / "damage = N you control" / X-cost; `_scaling_
metric` reads the deck's strength on that axis) and FLAGS it `⚠ scales w/ <axis>` for a human
read — never a silent boost (the honest stance for a fuzzy signal). **`--needs`** is the
one-stop view composing all three (fixing · acceleration · interaction). All nudges bounded,
gated by `check_suggest` anchor 10.

**2026-08 (BS-01):** `--ramp` and `--interaction` filtered candidates by color IDENTITY,
not printed cost — the G-58 bug re-introduced on exactly the paths this rule routes
deficits to, hiding a measured 34 castable interaction cards + 25 mana sources from
mono-color decks. Both now use `_candidate_castability`, the same filter as `suggest`
proper. Full incident under G-58's 2026-08 addendum.

### 2026-09-26 — `--needs` prints its own source count

`cmd_suggest_needs` prints `sources …` from `deck_needs`, which sums each land's colour
IDENTITY (plus basics). Every other surface reads `deck_source_profile` (G-35). The two
disagree whenever a deck runs a basic fetch (counted per basic colour by G-35, colourless
by identity), a type-gated colour (G-87 credit vs a full source) or an off-colour dual:

| deck | `--needs` | `consistency` |
|---|---|---|
| 30 | G 15, R 10, U 12 | U 13, R 11, G 15 |
| 17 | B 9, G 11, R 8, U 8, W 8 | W 9, U 9, B 10, R 9, G 12 |
| 1  | B 17, R 16 | B 16, R 15 |

`deck_needs` also uses the figure to pick the "scarcest" colour it nudges the fixing
list toward, so the disagreement can change a recommendation, not just a header. Not
fixed here (a sync-docs pass writes no code); the fix is to route `deck_needs` through
`deck_source_profile` and re-measure the fixing picks.

### 2026-10-01 — closed: `deck_needs` reads the shared count

`deck_needs` now takes its sources from `deck_color_sources` (→ `deck_source_profile`),
restricted to the deck's colours — the call `suggest_lands` already made, one function
over. Its land loop no longer counts anything; it only skips lands so they stay out of
the pip demand and the type shares.

Measured over the 114-deck roster against the pre-fix snapshot:

- **53 of 114** decks' `--needs` source counts changed, in BOTH directions. Under:
  any-colour and basic-fetch lands carry colourless identity, so deck 21a read
  B 5 / G 6 / R 3 / W 3 against a real 12 / 13 / 10 / 10. Over: a Verge's gated second
  colour (G-87) read as a full source, so deck 28 read G 16 against 12.
- **0 of 114** now disagree with `consistency`'s count (checked with the library-row
  inputs `consistency` itself uses, not just the carddata path).
- `deficit` is derived from these numbers and feeds `--ramp`'s fixing term: **5 decks'**
  `--ramp` top-10 re-ordered, **0** changed their #1 pick. 0 tier floors moved (the floor
  reads no sources).

Pinned by `test_deck_models.TestDeckNeeds.test_sources_are_the_shared_manabase_count`,
which uses an any-colour land the identity sum read as zero and fails on the old code.


**2026-12-01 — the removal recommender says WHAT ELSE a pick does and WHICH GAP it closes
(deck-110 plan batch 6, report-only).** `interaction_context` reads the deck once — its profile,
its gaps (instant-speed under a quarter of the suite; a permanent type with zero answers; a thin
noncreature mix; no answer that removes a target for good) and its enters-trigger repeaters —
and `interaction_fit` prints two notes per pick: `fills:` names the gaps the card closes, and
`also:` names a spell-type cast payoff it feeds (3+ in the deck, the `_STATE_GATES` patterns),
every resource lane it clears (`resource_lane_hits`, the lanes `suggest-homes` reads, G-40) and
the cards that would make its enters trigger fire again (batch 5's repeaters). The SCORE is
unchanged and pinned; `--sort gap` is the opt-in order (most gaps closed, then score).
**Measured at this caller** (every fifth deck, top 20 picks, 22 decks / 440 rows): 94 rows carry
a `fills` (for good 57, artifact 37, enchantment 33, planeswalker 14, noncreature 9), and `also`
reads noncreature-spell 60, enters-again 15, counters multipliers 10. "For good" is the commonest
gap because 14 of the 22 decks hold no exile or bottom-of-library answer at all. Instant never
appears in a default top 20 (the score ranks on card power, and the strongest picks are
sorcery-speed walkers), which is what `--sort gap` is for. Two reads fixed while measuring: a
walker's −6+ ultimate line is read only when nothing else answers anything (Liliana, Dreadhorde
General's −9 filled "artifact" and "enchantment" in six decks), and batch 5's Gandalf scope fell
back to "every permanent" because its event clause ran past a 60-character window.
**A new caller re-prices a memo (G-71's shape, one layer over):** the `also:` lanes reach
`cost_scale_resource`, whose `_cost_scale_subtypes` is an `lru_cache` built once from
`load_card_data`. `check_suggest`'s wiring harness swaps in a synthetic loader and runs
`suggest_interaction`, so the memo was built from the fixture and outlived the restore: the rest
of `check_all` priced cost scaling on the fixture's subtypes, and `figure_drift` caught G-83's
pool count reading 39 against a real 64. The harness now clears that memo on exit, pinned by a
test that fails without it.

## [G-39] `deck.py cuts` folds a card-QUALITY (power) co-signal into the ranking (#3)

**`deck.py cuts` folds a card-QUALITY (power) co-signal into the ranking (#3).** Theme
fit alone can't tell a vanilla body from a bomb that share one tag, so cuts blends the
wishlist's rarity+role **Power** estimate into the keep-score: an on-theme-but-WEAK card
sorts UP the cut list (flagged "on-theme but low power") and an on-theme BOMB is
protected. It's a **bounded** nudge (`_cuts_power_adj`, ±`_CUTS_POWER_CAP`, neutral at
power 5) — it only breaks near-ties, never overrides theme fit — and is gated by
`check_suggest.py` anchor 7 (mirrors the suggest power co-signal, anchor 5). A `Pw`
column shows each card's power; still grade from the printed oracle text, not the number.


## [G-40] `deck.py cuts` folds a MULTIPLIER co-signal (`✱`) — and the bug it fixes is a caller, not a mode

**`deck.py cuts` folds a MULTIPLIER co-signal (`✱`) — and the bug it fixes is a caller,
not a model.** A doubler's worth lives in the REST of the deck, and BOTH halves of the
cut score are structurally blind to that: theme-fit sees a card with few tags, and
`_role_credit` sees no functional role, because "doubles a trigger" is not a role. So
**Delney, Streetwise Lookout — which doubles the triggered ability of every creature in
deck 46's small-body engine layer (10 feeders) — ranked as that deck's WEAKEST card**,
with Valkyrie's Call just behind it. The information was already in the codebase:
`doubler_axis` / `doubler_support` were built for `suggest-homes` and score Delney
correctly, *including* its "power 2 or less" restriction. `cuts` simply never asked.
`_cuts_multiplier_adj` routes the SAME primitives into the keep-score — not a second
model, so the two cannot disagree about what a doubler is worth — bounded to
0…`_CUTS_MULT_CAP` and **ZERO below `_CUTS_MULT_MIN_SOURCES`**, because a doubler in a
deck that does not feed its axis genuinely is cuttable. It only ever RAISES a
keep-score: the no-support case is already handled by theme-fit, and subtracting there
would punish the same card twice. Gated by `check_suggest` anchor 16, which pins the
bounds AND (in `tests/test_deck_models.py`) the WIRING — a pure-function anchor cannot
see whether a caller asks, which is exactly the F-01/F-18 failure shape and exactly what
went wrong here. Roster impact: 15 multipliers across 11 decks re-scored; every
non-doubler unchanged.
**A LIFEGAIN axis was added to `_DOUBLER_AXES` at the same time**, because The Wind
Crystal ("if you would gain life, you gain twice that much life instead") read as no
doubler at all — the axis list stopped at tokens/counters/triggers. It requires the
literal `twice that much` rather than reusing the other axes' looser `instead`
alternative, because a replacement that is NOT a doubling is templated identically:
Angel of Vitality's "you gain that much life plus 1 instead" is +1, not ×2, and would
have qualified. Pool diff: 53 → 57 doublers, the four new ones all genuine.


### 2026-09-08/09 — `unmet_gate` is the bigger instance of this rule

`unmet_gate` answers "would adding this card bring a gate the deck holds nothing for". It
was built for `redundancy`'s virtual-copy planner and had **that one caller**, while the
surface the rules mandate for grading a change (`swap`, G-06) and both recommenders went on
proposing cards without it. `swap` was wired 2026-09-08; `suggest` and `suggest-homes`
2026-09-09.

**The second wiring is the one that taught something new.** A primitive that had been
correct enough for a single-card surface was **85% wrong on a 40-row craft table**: replaying
`suggest --unowned --limit 40` across the roster produced 82 dead-gate hits over 4,520 picks,
of which **12 were real**. Two defects, both invisible until then:

| defect | share of the 82 | why a single-card surface hid it |
|---|---:|---|
| a card that MAKES its own resource (Huatli's Dinosaur tokens) | 40 (49%) | one wrong line in a card you are already reading in full |
| a gate quoted only in REMINDER text (Bargain) | 17 (21%) | ditto |
| a deck whose fodder is TOKENS, not cards (G-66's own residual) | 17 of the 25 survivors | `targets` prints the list beside the number, so a human corrects it |

After all three fixes: **12 hits, 12 real on manual review** (The Lion-Turtle ×6 with no
Lessons, Magnetic Snuffler ×3 and Ezrim ×1 in decks with neither artifact cards nor artifact
tokens, Colossal Rattlewurm ×2 with no Deserts).

The rule to carry: **reaching a new caller is not free. Re-measure the primitive AT that
caller** — a false positive a human absorbs once is a false positive a ranking repeats forty
times, and the rate at which a warning becomes noise is the rate G-27 declined the
`#: notes:` scan over.

## [G-41] `deck.py cuts` flags COST-AS-UPSIDE (`⚡`) — a cost that is a BENEFIT in this deck

**`deck.py cuts` flags COST-AS-UPSIDE (`⚡`) — a cost that is a BENEFIT in this deck.**
Every scoring model here grades a card in ISOLATION, where an additional cost reads as a
drawback; in the matching deck the same clause is an engine trigger. CLAUDE.md warned
humans about this in prose ("ask what does this do *here*") but nothing detected it, so a
card whose cost is secretly an upside sorted like one with a real drawback.
`cost_upside_flags(text, deck_themes)` pairs a cost pattern with the themes that invert
it: a **kicker returning a land** in a LANDFALL deck re-triggers every landfall payoff
(Chocobo Kick); **Warp / "when this leaves the battlefield"** in a COUNTERS deck is what
moves the counters onto your threat (Broodguard Elite); a **sacrifice** cost feeds a sac
outlet; a **discard** cost fills a reanimator's yard. Shown in the cut table and again in
the oracle-text block. It is a FLAG for a human read, never a score change — the same
posture as `⚠ scales w/`, because the signal is real but too fuzzy to move a ranking.

### A PAY-LIFE RULE WAS PROPOSED, MEASURED AND DECLINED (2026-09-18)

Do not restart it. It was proposed for a REAL miss: during the deck 41 tune, three cards
were graded down in chat for costing life — in the deck whose whole thesis is spending life
for cards and then exchanging life totals with Mister Negative. The user caught it; no tool
could, and this table is where such a rule would live.

**BROAD form** — gate on a deck whose CENTRAL themes include lifegain / pay life / drain /
lifelink (50 of 112 decks). Fires on **91 (deck, card) pairs at 22% precision**, and that
figure is GENEROUS, because the bucket counting it was itself gated on a regex conflating
"whenever you GAIN life" with "whenever you LOSE life". The failures:

| share | bucket | why it is wrong |
|---|---|---|
| **46%** | NOT REWARDED | shocklands ("as this land enters, you may pay 2 life"), equip costs, a land's own "{T}, pay 1 life: add". You pay those FOR something; the drawback is never the payoff. |
| **26%** | CHEAP, not upside | the deck tolerates the cost. That is a different claim from the one ⚡ makes. |
| **6%** | BACKWARDS | "ward—pay 5 life" is the OPPONENT's cost, read as yours. Literally G-42's signature — the flag built, measured at 23 of 44 hits pointing the wrong way, and declined. |
| 22% | arguably right | …and inflated, per above. |

**NARROW form** — gate on the deck fielding a payoff that TRIGGERS on you losing life, the
only shape that makes the cost feed something. Unbuildable: **1 of 112 decks** holds one,
off **7 pool cards** in the whole pool, and it is **not deck 41**, the deck that motivated
the finding. Deck 41's refund is Mister Negative's life SWAP, which no text model here
holds.

**THE SHAPE WAS WRONG, and that is the transferable part.** Every rule in `_COST_UPSIDE`
encodes a cost that FEEDS something — a sacrifice feeds an outlet, a discard fills the
yard, a land bounce re-triggers landfall. Paying life feeds nothing. What deck 41 needed
was the weaker claim "this cost is CHEAP here, because the deck refunds it", and ⚡ asserts
the stronger one. Until something models a life-total swap, the deck's own `#: notes:` is
the right home for that judgment, which is where it now lives.


## [G-42] The MIRROR of cost-as-upside: a fine card that fights your own engine

**The MIRROR of cost-as-upside: a fine card that fights your own engine.** The `⚡` flag
catches a drawback that is secretly an upside here; nothing catches an UPSIDE that is
secretly a drawback here, and that shape shipped into two finished decks. Strategic Betrayal
and Pit of Offerings both read as perfectly good cards — and both EXILE an opponent's
graveyard, while four heist cards in each deck (Tinybones the Pickpocket, Shark Shredder,
Hama, Azula/Rakdos) need that graveyard FULL. `deck.py cuts` did rank Strategic Betrayal
second-weakest, so the shortlist saw it; only the full-text read explained WHY. The general
rule: when a deck DEPENDS on a zone being populated, audit every card that empties it —
graveyard hate in a graveyard deck, hand attack in a deck that wants them holding cards.
Grading a card in isolation cannot see this, which is the same blind spot `⚡` exists for.



**2026-08 — a new member of this class, found by asking rather than by shipping.** The
question was whether white BLINK effects would suit deck 63 (Abzan +1/+1 counters), since
blink is a known way to re-buy ETB triggers. Two measurements answered it, and neither is
visible in any single card's text. First, DENSITY: only **7 of 35 nonland cards** in that
deck are ETB-triggered, and the seven are small (one counter, two, three) — so
re-triggering them is a worse rate than simply casting another placer. Second, and
decisive: **a blinked creature returns as a NEW OBJECT with no counters on it.** In a deck
whose whole plan is accumulating counters on bodies, blink erases the investment it looks
like it should protect — the G-42 shape exactly, a perfectly good card fighting its own
engine, invisible to every model that grades a card in isolation. The contrast that makes
it a rule rather than an anecdote: the same effect is CORRECT in deck 41 (Darkforce
Inversion), which is built on big one-shot ETBs with nothing to erase. **The deck decides,
not the card.** One partial exception is worth knowing: Daydream returns the creature
*with* a +1/+1 counter, so it replaces one of what it erases — which makes it a
PROTECTION card (save the body, lose the counters, beat losing both), never an engine
piece. Generalised: before adding a blink, bounce or flicker package, count what it would
DISCARD, not just what it would re-trigger.

### A manabase swap is the same shape, and it looks like pure upside (2026-09-02)

The blink case above is about a package you ADD. This is the same erasure arriving through
a change nobody grades as an engine change at all.

Deck 78 "Team Avatar" is built on trigger multiplication — Katara doubles an **Ally's**
triggered ability, Starfield Vocalist doubles any **permanent's** enters-caused one. Its
manabase was rebuilt the same week to fix a green shortfall (G 8 → 10 sources, hard
taplands 4 → 1), which it did, and the rebuild was measured carefully on exactly those
axes. What no one measured is that it removed **Birnin Zana Plaza** ("When this land
enters, you gain 1 life") and **Temple of Enlightenment** ("When this land enters, scry
1"), and that their replacements **Gathering Place** and **Urban Retreat** have no
triggered ability whatsoever — only mana abilities and an activated one. Starfield sees
nothing from either.

So the deck's noncreature permanents that Starfield can double went from four to **two**
(Sheltered by Ghosts; Overlord of the Mistmoors while impending), and the deck's own
`#: notes:` went on asserting four, naming two lands the file no longer contained.

Three things make this worth its own entry rather than a footnote to the blink case:

- **Every model here scores a land on FIXING.** `suggest --lands` ranks on fixing value
  with bounded synergy and scarce-colour nudges; `mana` and `consistency` price sources
  and pips. Not one of them asks what triggered ability a land was carrying, because for
  99% of decks a land's trigger is a rounding error. In a doubler deck it is the payoff.
- **It reads as pure upside in every view that exists.** The rebuild improved the colour
  rows, cut taplands, and regressed no metric the quality guard tracks. There is no
  surface on which this shows up as a cost.
- **No gate catches the stale claim either, and that is deliberate.** G-27 keeps
  `#: notes:` out of the staleness scan on purpose: a build log may legitimately name a
  card the deck no longer runs, and the measured precision of scanning it was ~45%.

The trade itself was still correct — two cantrip-scale doubled triggers against the fixing
was a good price. **Being unable to see that a price was paid is the defect.** Before a
land swap in a deck whose engine reads triggers, diff the ETB text of both sides, and say
in the notes what the swap cost.

### 2026-09-09 — a flag for this was built, measured and DECLINED

Do not restart it. Two forms were tried.

**Broad form** — a card that consumes a resource the deck's other cards COUNT. 44
(card, deck) pairs fire on the live roster across 13 decks, and **23 of the 44 read
backwards**:

| family | rows | why it is backwards |
|---|---:|---|
| fetchlands (Evolving Wilds, Terramorphic Expanse, Vibrant Cityscape, Hobbit Hole, Elven Passage) | 12 | they sacrifice themselves and **replace** what they sacrificed — the land count is unchanged, and in a landfall deck the sacrifice IS the payoff |
| sacrifice outlets in decks whose plan is sacrificing (Legion Extruder, Castle Doom, Technodrome, Ahriman, June, Killmonger, Tom Bert and William, Esoteric Duplicator) | 11 | that is G-41's cost-as-UPSIDE, one rule up, saying the opposite thing about the same text |

Of the remaining 21, at best 3–6 are real, and every one of those is an **optional activated
ability** — a tension, not a defect. Precision ≤14%, against the ~45% at which G-27 declined
the `#: notes:` staleness scan for exactly this reason.

**Narrow form** — a card that *unconditionally* empties a zone the deck depends on, G-42's
first named example. **0 live instances on the roster**: a gate with no probe it can hold,
the vacuous-probe shape G-63 records.

**The structural reason, which is the transferable part:** a sacrifice is a CHOICE, and the
identical text is cost-as-upside in one deck and a conflict in another. The two readings are
separated by the deck's PLAN, which no text model here holds. That is why G-42's genuine
instances are found by COUNTING what the deck depends on — the human read G-61 already
mandates — and never by reading the card.

**A TOKEN-VS-NONTOKEN SACRIFICE FLAG WAS MEASURED AND DECLINED (2026-10-23, deck-89 tooling Batch 4) — do not
restart it.** Deck 89's commander (Szarel) triggers only on NONTOKEN sacrifices, and its pile analysis excluded three
cards as token-sacrificers. The proposal: flag a card whose every sacrifice is of a token when the deck's payoff is
nontoken-gated. Measured: 66 pool cards carry a nontoken-gated payoff and 17 roster decks run one, but in 16 of them
it is ONE incidental card (8 of those also run token-inclusive payoffs, where a token sacrifice still pays; 8 have no
sacrifice engine at all) — only deck 89 has the gate as its always-on engine (3 gated payoffs, the commander one of
them). Over 129 Historic-Brawl-legal token-only sacrificers, `suggest-homes` gave 20 KEY verdicts in those 17 decks;
19 are KEY for a Food / Treasure / tokens theme the nontoken card has nothing to do with, and 1 (Peregrin Took in 89)
is the case the flag targets — ~5% precision. Same verdict as the 2026-09-09 flag above: whether a sacrifice counts
is the deck's PLAN. **The measurement also overturned the motivating read:** of the three cards excluded as
"token-only", Izoni, Thousand-Eyed ("Sacrifice another creature") and Zopandrel ("Sacrifice two other creatures")
are OUTLETS that sacrifice nontoken creatures too — only Slimefoot and Squee ("Sacrifice a Saproling") was right.
Read the cost's OBJECT, not the card's token output.

Moved from the rule (word cap, 2026-10-23): the deck-78 land trade of 2026-09-02 was still the right
call — the blindness to the lost ETB triggers was the problem, not the trade.

**A THIRD flag was measured and declined on 2026-12-14: cards that block the owner's OWN targeting.**
It was prompted by deck 115. Kira, Great Glass-Spinner counters the first targeting of each of your
creatures each turn, Omo's own trigger included. The owner found the conflict in play, and no tool had
flagged it.
- **Side one** — cards that block or punish targeting by their OWN controller. In the 16,461-card
  Arena pool only these qualify: Kira; Greater Auramancy (shroud on your enchantments and enchanted
  creatures); and Phantasmal Image / Shieldback, which are sacrificed when targeted and so hurt only if
  you target them. Treacherous Blessing and Helix Pinnacle are self-only.
- **Look-alikes that do NOT conflict:** Frost Titan, Diffusion Sliver, Reidane and Species 8472 read
  only an opponent's targeting. Each was read by hand.
- **Roster:** 0 decks hold any of them; the only case ever was deck 115's Kira, cut the same day.
- **Side two** — the deck targeting its own creatures (equipment, auras, pumps, "target creature you
  control") — is near-universal: 154 of 156 decks, median 5, p90 14.

It cleared the pre-registered bar only on paper: 1 of 1 precise, and it caught Kira. That is n=1 over a
two-card family, and because side two is near-universal the flag would fire on essentially any deck
adding one of these cards. It would restate the card's own text with a count attached. The owner
declined it. **Read the card's text when adding Kira or Greater Auramancy.** That is the whole remedy.
Record: `.cycle/blocks/11-tooling-plan-dec-E-declined.md`.

## [G-43] Grade a modal / split / adventure card by the FACE YOU CAST, not the half you want

**Grade a modal / split / adventure card by the FACE YOU CAST, not the half you want.**
Decadent Dragon was drafted into a Rakdos deck for its `{2}{B}` adventure half (a two-card
heist) and cut once `deck.py consistency` priced its `{2}{R}{R}` FRONT face at 53% on turn
four. The rationalization — "the half this deck actually wants is castable" — is exactly what
the front-face costing convention exists to prevent, and `consistency` is the tool that
settles it.


## [G-44] `deck.py cuts` also folds an ability-DISTINCTIVENESS co-signal — the card-level analog of the de

**`deck.py cuts` also folds an ability-DISTINCTIVENESS co-signal — the card-level analog
of the deck-idf theme model.** The deck theme model weights how rare a theme is across
*decks*; nothing measured how generic a *card's own abilities* are, so a body carrying
five common tags (`etb; tokens; sacrifice; lifegain; pump`) tripped broad synergy-overlap
everywhere, indistinguishable from a distinctive-mechanic card. `lib.card_distinctiveness`
scores that from **pool tag-rarity**: a card's ability tags mapped to pool-idf, evergreen
keywords and bare creature TRIBES excluded (identity, not ability — a niche tribe isn't a
distinctive *mechanic*; noncreature subtypes like Equipment/Aura/Case are kept), scored on
its *rarest* couple of tags (top-2 mean, so a standout ability isn't diluted by also
carrying etb) normalized to 0–10. A vanilla card reads ~0; a rare mechanic reads high.
cuts shows a **`Uq`** column and blends it as a **bounded, orthogonal-to-power** keep nudge
(`_cuts_uniq_adj`, ±`_CUTS_UNIQ_CAP`, neutral at 4) — a generic-ability filler sorts UP the
cut list (flagged "generic ability — trips broad synergy checks"), a distinctive card is
mildly protected; gated by `check_suggest.py` anchor 8. It's **orthogonal to power** on
purpose (a vanilla 6/6 is high power, low distinctiveness), so it earns its own small term.
Tags are a lossy projection, so a **second, complementary signal** closes the residual:
`lib.structural_distinctiveness` reads the oracle TEXT's SHAPE — an unusual (non-ETB)
trigger, a non-mana activated ability, rule-bending / replacement language, modality,
clause depth — to catch "this card does something the tags didn't capture," with NO
corpus / build artifact / normalization pipeline (the cheap alternative to a text
TF-IDF model; option 2 of the two follow-ups). `card_distinctiveness(tags, text)` returns
the **MAX** of the tag-rarity and structural signals, so the structural term only ever
RAISES a score — it RESCUES a mis-tagged distinctive card (Ragnarok's dies-trigger 2.1→7.5,
Thousand-Year Storm's copy engine 3.6→7.5) but can never inflate a truly generic one
(vanilla / plain-ETB / bare-mana all stay low; the mana-dork activated ability is excluded).
Both callers pass the card's text; omitting it is tag-only (backward-compatible). The
RESIDUAL caveat is now small but real: a distinctive card with *neither* a rare tag *nor*
an unusual text shape still reads generic — so `Uq` remains a shortlist signal, not a
verdict (a full oracle-TEXT-rarity model is the heavier follow-up if this ever misfires).
`wishlist.py --rank` shows the metric as a **`uq` diagnostic column** (display-only there —
it does NOT feed `combined`): a low `uq` on a `review` card confirms filler, a high `uq`
says the tags under-read it — grade from text.


## [G-45] `deck.py tier <id> --to <TIER>` now assembles a concrete CUT→ADD tune package (#4)

**`deck.py tier <id> --to <TIER>` now assembles a concrete CUT→ADD tune package (#4).**
Past the measurable gap + owned/craft fillers, it pairs each filler that closes the gap
with a weakest-fit cut from the SAME ranking `deck.py cuts` prints (so the two can't
disagree), then **projects the resulting quality vector and floor** ("interaction 2→5 ⇒
floor C→A ✓"). It flags a cut that itself feeds interaction/card-advantage ("⚠ pick
another cut") **or is a mana source** (a dork/rock/ramp spell — "⚠ losing it may hurt
the manabase", caught via `_produces_mana` so an "add one mana" dork the role classifier
misses still flags) and notes when the cut list is exhausted before the gap closes. It's a
STARTING plan that PRINTS, never writes — the card selection stays a human call (protect
signature/spice — that's `/tune-deck`); preview any line with `deck.py swap`.
**Its OWNED filler list used to skip the legality check its CRAFT sibling applied** —
so `--to A` printed one list headed "format-legal" and an unfiltered one directly above
it, and offered **Deadly Dispute** and **Dovin's Veto**, neither Standard-legal, to
Standard decks. Owning a card is not a licence to play it: the pick costs no wildcard
but it still costs a DECK SLOT, and an illegal maindeck card is a worse outcome than a
wasted craft. `owned_role_fillers` now filters on the deck's `#: format:` exactly as
`craft_role_fillers` does (pool-absent/unverified legality = legal, matching
`legal`/`suggest`). Same shape as the `suggest --lands` bug one command over, and the
same lesson: **when two functions answer the same question for owned vs unowned cards,
diff their filters** — one of them will be missing a check. Fixing it exposed a second,
older bug underneath: `load_card_data` keys a DFC under BOTH `Front // Back` and its
front face, and both rows carry the same display name, so a double-faced filler printed
**twice**, wasting a line of a six-line list. Deduped on the display name. Both are
pinned in `tests/test_deck_models.py` (verified to fail on the un-fixed code).

**2026-10-31 — `--to` was unreachable on the decks that most need it.** `cmd_tier` printed its
claim verdict and RETURNED in two branches — the untiered note and the ≥2-band mismatch —
both before the gap block, so `tier <id> --to A` printed the vector and nothing else on a
freshly drafted deck (no letter yet) and on one whose letter the guard had just called
stale. Found asking deck 95, a new 100-card draft, for its path to A; the workaround was a
scratch copy carrying a placeholder `#: tier:`. The verdict's exit code is now HELD in `rc`
and returned after `--to`, so every pre-existing path keeps its exit status (`--strict` on a
mismatch still exits 1, after printing the path). `TestTierToReachesEveryVerdict` pins both
branches, choosing a roster deck that floors at B or below rather than hardcoding one (BS8-24),
and the roster-wide plan test now reaches untiered decks too.


## [G-46] `deck.py redundancy <id>` plans competitive CONSISTENCY the "virtual copies first" way

**`deck.py redundancy <id>` plans competitive CONSISTENCY the "virtual copies first" way.**
A singleton/highlander deck draws a random slice of its plan; the fix for competitive
quality is redundancy — but the *first* lever is **functional redundancy** (distinct,
similar-but-different cards that do the same job — "virtual copies"), which raises
consistency while keeping the singleton feel, and only THEN true 4-of duplicates. The
command buckets the deck's cards by EFFECT (functional roles + specific non-generic
synergy themes), prints each effect's **depth** (distinct cards providing it = its
virtual-copy count), flags the **thin** ones (≤`_REDUNDANCY_THIN`), and for each proposes
how to firm it to `--target` (default `_REDUNDANCY_TARGET`=4): **functional copies FIRST**
(owned/craft distinct cards via `owned/craft_role_fillers` for a role, `functional_theme_
options` for a theme), with **true duplicates only as a FALLBACK** when there aren't enough
of acceptable quality. The decision is the pure, unit-tested `plan_redundancy_fill` — it
prefers a virtual copy unless it's >`_REDUNDANCY_QUALITY_TOL` (1.5 on the 0–10 power scale)
below your best existing copy, else recommends duplicating the strongest existing card.
This is why a functionally-dense singleton (e.g. Wizardz 37b's ping win-con as a virtual
~10-of: Coruscation Mage + Firebrand Archer + Thunderdrum Soloist + Black Waltz + the token
makers) can defensibly grade A: **the tier floor counts effects, not distinct cards**, so
virtual copies score the same floor while dodging singleton variance — a notch below a
true-4-of build (the copies aren't identical — a quality tax — and can't STACK a keystone),
but a real A when the plan hinges on no single card. `/tune-deck` runs it in the competitive
flow (semi-singleton first, duplicates as fallback). It PRINTS a shortlist — grade the
virtual copies from full text like any other add.


## [G-47] Building a deck FROM SCRATCH (not a pasted list) has four helpers

**Building a deck FROM SCRATCH (not a pasted list) has four helpers** — the tooling is
strong at ANALYZING/tuning a list but these close the gap at CREATING one. **`deck.py
similar <id>`** ranks the decks most alike by central-theme overlap (cosine over the
weight vectors, GENERIC themes/tribes DAMPED via `_SIM_GENERIC_DAMP` so a shared SPECIFIC
theme drives the score, not "we both draw cards") + a color-overlap %. It marks each shared
theme `✦` when SPECIFIC (an identity theme) and splits the verdict: a `⚠ overlap` (≥60% AND
shares a specific theme — a real duplicate-identity signal) from a softer `· value overlap`
(high sim on generic value themes only — both are value decks, not the same deck), so a
diffuse good-stuff deck doesn't false-alarm as a duplicate. A generic-by-idf theme is
RESCUED to specific (✦) when it's a deck's real BUILD-AROUND spine — carried by ≥2 of its
`#: protect:` cards (`_strong_signature_themes`), so a counters-doubler deck reads counters
as its identity (30↔04 flags ⚠), while a lone protected bomb's incidental card-draw/etb tag
can't promote a diffuse deck's generic overlap into a false match. `--specific-only` scores
identity themes alone (a diffuse deck then honestly reads as sharing nothing specific). The roster "is
this deck distinct or a duplicate?" check (answers the question a from-scratch build always
raises; it's a SHORTLIST — grade the DOMINANT theme + win-con from `deck.py text`, not the
number — a shared tribe can be incidental, e.g. Druid mana dorks). **`deck.py resolve <names…>`** turns card names into
ready-to-paste deck lines `<qty> Name (SET) #` with a valid printing (exact → DFC front →
unique-substring, OWNED printing preferred; reads args or stdin, optional leading qty),
reporting unresolved/ambiguous names instead of guessing — removes the hand printing-lookup
(and the off-by-one that shipped a 59-card draft). **`pool.py --role <removal|sweeper|
counter|draw|ramp|cheat|payoff>`** filters the collection by FUNCTIONAL role (via
`classify_roles`, aliased to friendly names), so you survey owned cards by what they DO,
not just their synergy tags — the deckbuild axis `--synergy` couldn't reach.
**`deck.py screen <id> <names…>`** is the fourth, and it exists for a failure the other
three cannot touch: a candidate pile graded ONCE keeps those verdicts after the plan
changes. Deck 46's 76-card pile was screened against a "one enormous body" plan; when
the plan became "several growing lifelink bodies with an Angel sub-theme and recursion",
only the cards the user re-raised got re-graded and the rest carried stale reasoning
forward — Shrike Force, Linden, The Wind Crystal and Prayer of Binding all sat in that
bucket, each excluded for a reason that had expired. `screen` re-scores a whole list
against the deck AS IT IS NOW (fit strength, roles, shared central themes, legality,
owned-vs-craft), so an answer cannot be stale by construction. **Re-run it after any
change of plan, not once.** It carries two flags nothing else does: **`✱ multiplier`**
(as `cuts` now does), and **`★ STRICT UPGRADE`** — in-deck cards the candidate strictly
beats. That second one is the bug it was built for: **Prayer of Binding is Liminal Hold
with FLASH** — identical `{3}{W}`, identical text — and Liminal Hold sat in the 60 while
Prayer of Binding sat on the excluded list under a note comparing it to a different card
entirely. `strict_upgrades` is a deliberately conservative TEXT-CONTAINMENT test
(reminder text stripped, self-references normalised via `_UPGRADE_SELF_RE` so modern
"this creature" templating matches older "<Name>" templating): every clause of the
incumbent must appear in the candidate, at the same or lower mana value, and the
candidate must do strictly MORE. Identical text at identical cost is **redundancy, not
an upgrade** — often a good thing (virtual copies), and flagging it would fire on every
deck's own redundancy. Color identity is deliberately NOT in the test (`screen` flags
off-color separately) so a text-containment result never depends on the deck's colors.
It misses most real upgrades by design; **its silence is not a verdict**. Driven by
`/draft-deck` Stage 5 and `/tune-deck` step 6a.


### BS8-32 (2026-09-02): ★ STRICT UPGRADE could not see a body

`strict_upgrades` was a pure text-containment test — every clause of the incumbent
present in the candidate, at equal or lower cost — so Lifecreed Duo (1/2, {1}{W}) was
printed as a ★ STRICT UPGRADE of Dazzling Angel (2/3, {2}{W}) on the verdict surface
G-47 sends a pile through; 121 pool groups shared the shape. Power and toughness are part
of "strictly more" now: a smaller body on either axis blocks the flag, a bigger one at
equal text and cost earns it, and a `*`/X body (`card_power` → None) neither blocks nor
grants.

## [G-48] Every role COUNT now carries its own uncertainty

**Every role COUNT now carries its own uncertainty** (`lib`-free `deck.count_conf`).
A heuristic classifier reports a false negative as a FACT: a card it can't parse
contributes 0, and `0` reads as "none" rather than "not detected". That is the single
most damaging failure this toolkit has had — deck 40a was graded on interaction 3
against a hand count of 7. `role_tally` now also returns `interaction_unread` /
`card_advantage_unread` (a broad cue fired but no role matched), **`unclassified`** (a
noncreature spell that matched NO role and tripped NO cue — the Broken Wings /
Repulsive Mutation case, the worst kind, so it is reported even though it can't be
attributed to one axis) and `unreadable` (no oracle text on file). `stats` and `tier`
render `7`, `3 +2?`, or `8 +4? (3 unclassified)`. 54 of 59 decks show uncertainty
inline — mostly the `unclassified` channel, which is exactly the queue the second
under-count sweep was mined out of. The bare ints are unchanged for `tier_band` and the F10 guard, which compare
numbers; the annotated string is what a human reads.
**The remainders are QUANTITY-WEIGHTED, like the counts they annotate.** They used to be
card counts, so `8 +4?` compared a weighted base against an unweighted remainder and a
deck running 4× of a card with no oracle text on file reported `+1?` for four unread
copies (broad-scan F-09) — understating uncertainty, which is the wrong direction for a
signal whose entire job is to stop a heuristic count reading as fact. They are deduped by
NAME first, because `role_coverage_flags` emits one entry per LINE and a card split
across two printing lines would otherwise be weighted twice. Only the annotation moved:
the bare ints feeding `tier_band` were verified unchanged on all 63 decks.


## [G-49] `deck.py shape <id>` answers WIDE vs TALL, FAST vs SLOW

**`deck.py shape <id>` answers WIDE vs TALL, FAST vs SLOW** — the structural question
themes structurally cannot: `counters` is the same tag whether they all go on one
creature or spread across twelve. Reading `#: archetype:` prose instead produced the
worst misread of the cycle (deck 30 was called a wide deck from its header while the
open question was whether a TALL counters plan duplicated it). Scores WIDE cues (token
creation, anthems, count-scaling) against TALL cues — deliberately only AMPLIFIERS
(doubling, equipment/aura pump, "where X is its power"), because the first draft keyed
on "put a +1/+1 counter on target creature" and read a 27-creature WIDE board as tall;
a single counter is wide glue too. Creature DENSITY is folded in (≥22 copies pushes
wide, ≤14 pushes tall) since a text scan can't see it. Prints the effect lists, not
just the verdict. Note it reads deck 30 as BALANCED against its own "go wide" header —
14 creatures plus counter-doublers genuinely is both, and the header is the older claim.


## [G-50] `deck.py resolve --format` warns on cards not legal in the format

**`deck.py resolve --format` warns on cards not legal in the format** (default
standard; `any` disables). Resolving a printing is not a legality check, and that gap
let Bloodchief Ascension — a TLE supplemental card — reach a finished 60-card deck
file, caught only two validation steps later by `deck.py legal`.


## [G-51] `deck.py redundancy` also lists INTERCHANGEABLE cards

**`deck.py redundancy` also lists INTERCHANGEABLE cards** (`near_duplicates`): groups
of nonland cards with identical non-empty role sets inside a 1-mana band. `redundancy`
buckets by EFFECT ("how many virtual copies do I have"); nothing answered "which of my
specific cards are the same card here", and that gap produced a real bad
recommendation — cutting Chelonian Tackle was proposed without noticing Epic Fight
already provided the fight mode. Reported as GROUPS, not pairs (a 6-card removal suite
is 15 pairs and one useful fact), split into cost bands so a 1-drop and a 6-drop aren't
called interchangeable, and cards with NO detected role are never grouped — no signal
beats a guess.


## [G-52] The VERDICT surfaces now print evidence

**The VERDICT surfaces now print evidence.** `cuts` and `swap` print full oracle text
and produced the fewest bad calls all cycle; `suggest-homes` handed out KEY /
role-player / tangential labels with no text at all, which is how Genesis Wave was
rated KEY for a deck whose engine it mills away. `suggest-homes` now always prints the
card's oracle text, and `deck.py similar --full` lists the shared nonland CARD names —
the concrete evidence behind a theme cosine that can read 84% on five shared cards,
four of them lands.


## [G-53] A CAPABILITY THAT WORKS AND IS NEVER REACHED is invisible to every correctness gate

**A CAPABILITY THAT WORKS AND IS NEVER REACHED is invisible to every correctness
gate.** Eleven gates verify that each model is right; not one can see a command nothing
runs. That is not hypothetical — it is written a few paragraphs down in this file:
`/tune-deck` sat on the command set it shipped with while `consistency`, `engines`,
`shape`, `cuts`, `flex` and the needs-aware `suggest --needs/--interaction/--ramp/
--lands` were built around it, and *"the one recommender a tune-for-interaction would
reach for is blind to the fix."* Every one of those was correct, gated, documented —
and unused. The SKILLS are the composition layer, and they were the last hand-kept
registry with no gate, exactly like `check_patterns`' coverage list (13 patterns
behind), `_INLINE_PARSE_ALLOW` (could name deleted code) and the argparse tree (no gate
ever built one). **`check_commands.py` closes it as a hard `check_all` gate**: every
`deck.py` subcommand and every runnable script must be invoked by a skill, called
programmatically by another module, or listed in `INTERACTIVE_ONLY` **with a reason** —
and a stale exemption naming a command that no longer exists is itself a failure.
Two design points worth keeping. Coverage requires a REAL call (`cmd_*`) or a skill
invocation, **not a prose mention**: the first draft matched the string `deck.py <name>`
anywhere under `scripts/`, and since every docstring here cross-references commands, it
passed five genuinely unreachable ones — a check that cannot fire, in the check written
to stop checks that cannot fire. And the first honest run flagged `audit`, `brawl`,
`rotation`, `sync`, `verify` — **all roster-level**, which is the actual finding: the
per-deck loop had `/tune-deck` and `/apply-changes`, and the roster loop had no workflow
at all. **`/roster-review`** is what closed it (triage → rotation → craft plan → Brawl
→ Arena drift), so those five are now driven rather than remembered.


### BS8-25 (2026-09-03): the Makefile was an input to the proof, never a subject of it

`check_commands` proved every deck.py SUBCOMMAND and every SCRIPT is reachable from a
workflow, and read the Makefile only as one of the places a script could be invoked FROM.
So a TARGET that nothing runs was the one shape the gate could not see: `make postedit` —
the after-every-deck-edit tail G-69 exists to order correctly — was named by no skill at
all (`/apply-changes` rebuilt nothing, `/draft-deck` called `build_dashboard.py` directly),
which is why the committed dashboard went stale until a soft warning noticed. Targets are
now covered on the same rule as scripts: a real `make <target>` in a skill or in
`docs/verify-commit-tail.md`, or an `INTERACTIVE_ONLY` entry with a reason (the table grew a
`make` kind, five entries — help, check, test-units, verify, clean-venv — and stale-entry
checking to match). The gate fired on `postedit` on its first run; the commit tail runs it
for a deck-file change now.

Three skill defects were found in the same pass. `/ingest` and `/add-cards` pointed the
crafted-cards case at each other (the 2026-08-25 refactor moved cataloging into `/ingest`
and left the pointer behind); `/ingest` names `reconcile_crafts.py` directly now.
`/pile-analysis`'s inline pull computed castability as `card_colors(…) <= deck colours` and
printed ✗OFF — the exact G-58 identity-subset triage its own note two paragraphs down
forbids — and now reads the printed cost through `deck._candidate_castability`.
`/roster-review` runs `deck.py sync --apply`, which rewrites deck files, and had no commit
step at all; it cites the shared tail and is named in the tail's writer list.

## [G-54] A SET plus a sort key that can TIE is a nondeterministic output

**A SET plus a sort key that can TIE is a nondeterministic output.** `wishlist`'s
displayed `sig` changed between runs of unchanged code: `shared = ctags & central` is a
SET, and `sorted(..., key=lambda t: -idf[t])` left tied themes in set-iteration order.
`Aura`, `aura` and `enchant` all score idf 3.1135, so the signal flipped among them on
every build — and `PYTHONHASHSEED` changed it too. Nothing was WRONG in any single run,
which is why it survived: the cost was that `dashboard.html`'s `#data` island churned on
every rebuild (every Pages deploy republished a payload differing from the last for no
real reason) and the live ⟳ sync could show different signals from the local snapshot.
The fix is to make the key a TOTAL order — `(-idf[t], t)` — so ties break alphabetically
and stably; the same bug sat at two sites (`_rank_scores` and `cmd_suggest_targets`).
**Before sorting anything derived from a set, ask what happens when the key ties.** This
was found by CHECKING the "restyle is template-only" claim (rebuild twice, diff the
payload) rather than asserting it — worth keeping as a habit for any dashboard change,
since a build-to-build diff is the only thing that makes this class visible.

**The first LIVE violation of the rule, 2026-08-12 (broad-scan BS5-01).** The rule above
was written and then broken, in a command a skill runs. `deck.py similar` produced a
different output on every invocation:

    $ for s in 1 2 3 4 5; do PYTHONHASHSEED=$s python3 scripts/deck.py similar 40 | md5sum; done
    731be5ac…  0c6bffc8…  99b2adbb…  924ed4bb…  5b18b811…

Three sites, one cause. `_deck_central_weights` returned `{t: tw[t] for t in
_central_themes(tw)}` — a dict built by iterating a SET, so its key order was hash-seed
dependent; `cmd_similar` then sorted `set(aw) & set(bw)` on `-min(aw[t], bw[t])`, a key
that ties constantly; and `_theme_cosine` summed `a[t]*b[t]` over a set, so even the
similarity VALUE carried float-addition jitter that could flip a row-sort tie.

Why it mattered rather than merely being untidy: the display prints `shared[:5]` and the
⚠ headline names `top[5][:3]`, so the truncation decided WHICH themes a reader saw. Deck
40 read `✦Druid` against 40a on one run and `removal` on the next — and G-47's standing
instruction for this command is "read the ✦ SPECIFIC overlaps, not the number".

**Two things to carry forward.** First, the fix is the KEY, never the return type: two
callers do `ctags & _central_themes(theme_w)`, so returning a tuple would be a TypeError,
and the honest fix is a total order at each site that CONSUMES order (sorted dict build,
`(-weight, t)` tie-break, `sorted(shared)` before the sum). Second, a float SUM over a set
is this same bug wearing arithmetic — associativity makes the result order-dependent in
the last bits, which is enough to reorder a sort. A determinism check is cheap: run the
command twice under different `PYTHONHASHSEED` values and diff. Doing that across the
whole CLI found `similar` and nothing else — `stats`, `cuts`, `tier`, `suggest`, `audit`,
`wildcards`, `screen`, `brawl`, `rotation`, `wishlist --rank`, `pool.py` and `query.py`
were all already stable.


**ENFORCEMENT, 2026-08-12.** This rule was written after the wishlist incident and then
BROKEN in `deck.py similar`, because nothing executed it. `tests/test_determinism.py` now
runs seven read-only commands (`similar`, `stats`, `cuts`, `tier`, `suggest`, `audit`,
`wishlist.py --rank`) under two `PYTHONHASHSEED` values and compares stdout byte for byte.

It lives in the PYTEST layer rather than `check_all` for the reason G-55 gives about the
argparse tree: the check needs SEPARATE INTERPRETERS with a controlled environment, and
`check_all` imports `deck` as a module and calls `cmd_*` in-process — its memoized loaders
and absence of subprocesses are exactly what keep it at ~4s. Cost measured at 7.3s. The
consequence worth knowing: `make check` alone does NOT cover this class; `make verify` and
CI do. It carries `test_the_check_can_actually_fail`, which proves the seed reaches the
subprocess, so the seven assertions cannot go quietly vacuous.


## [G-55] NO GATE BUILT AN ARGPARSE TREE, so a broken `--help` was invisible

**NO GATE BUILT AN ARGPARSE TREE, so a broken `--help` was invisible.** `check_all.py`
imports `deck` as a MODULE and calls `cmd_*` functions directly; `main()` and the
parser only exist under `__main__`, and nothing in `tests/` constructed an
`ArgumentParser`. So `deck.py --help` crashed for four days with three green workflows
(broad-scan F-01/F-12). The cause is a rule worth knowing before you touch any help
string: **argparse renders help through `help % params`, so a bare `%` raises
`ValueError: unsupported format character` — write `%%`.** Worse, the top-level help
EXPANDS EVERY SUBACTION, so one bad string among 33 subparsers takes the whole
`--help` down, i.e. the discovery surface for the project's main tool — the very
"tool list" CLAUDE.md tells you to re-read a skill against. Now covered twice:
`tests/test_cli.py` runs `--help` on every script in `scripts/` (33 today; the test
lists the directory rather than a fixed set, so the COUNT can't go stale even when this
sentence does) plus each deck.py subcommand in a
thread pool (~2s, asserting no traceback and that argparse scripts exit 0 with usage —
argparse use is detected from SOURCE, not a hardcoded list, so it can't go stale), and
a dependency-free shell mirror in `.github/workflows/integrity.yml`, which runs on
EVERY push rather than just main + PRs. Both were verified to fail on a reintroduced
bug. One trap found while writing the CI half: the first shell extraction of the
subcommand list silently yielded ZERO subcommands and still passed, because it guarded
on `[ -z "$subs" ]` and a whitespace-only capture is not empty — a check that covers
nothing while reporting success, which is the exact failure this whole family is about.
It now guards on the COUNT (`-lt 25`).


## [G-56] `swap --apply` is the only moment a real add/cut DECISION is observable — it now records one

**`swap --apply` is the only moment a real add/cut DECISION is observable — it now
records one.** Every ranking model here (`cuts`, `suggest`, the bounded co-signals, the
whole gated stack) had been graded on argument and anchor tests and never against a
decision anyone actually made. That is the same gap CLAUDE.md records for the `Decks`
column: it read as working right up until someone MEASURED it and found a 0% actionable
rate. `deck.py swap --apply` / `apply-flex --apply` now append a row to
**`recommendations.csv`** — where `cuts` ranked the card you cut (rank/total, plus
whether it was `#: protect:`ed) and whether `suggest` surfaced the card you added in its
default top 20. Ranks are captured against the PRE-swap deck, because that is the list
the decision was made against; re-deriving one later would score against a deck the swap
already changed. `deck.py feedback [<id>]` reads it back.
**The report LEADS WITH DISAGREEMENTS, and that ordering is the whole design.** An
agreement is contaminated: you read `cuts` before deciding, so a high agreement rate
partly measures the shortlist's INFLUENCE rather than its accuracy — a metric that
cannot distinguish "the model is right" from "the model was persuasive" is the
saturation failure again. A DISAGREEMENT (you cut a card the model put in its keep half)
is a case the model got wrong whichever way the decision was reached, so it is the
informative direction. Below `_RECS_MIN_SAMPLE` (20) the report refuses to compute a
rate at all, the same restraint `parse_matches --report` and `count_conf` show.
**The rate is SEGMENTED by creature vs noncreature cut, because ONE pooled number hid
a two-fold split.** At 52 scored swaps the pooled figure read 63%, and underneath it
noncreature cuts agreed **19/21 (90%, median 10% toward "keep")** while creature cuts
sat at **14/31 (45%, median 56%)** — a coin flip. **At n=100 the split is unchanged in
kind and slightly worse in degree: pooled 60/96 (62%), noncreature 40/48 (83%, median
14%), creature 20/48 (42%, median 61% toward "keep").** The sample doubling without the
gap closing is the useful part — this was never re-weighted, so the drift is the signal
moving on its own rather than a fix regressing. A single rate averaging a healthy and
a broken channel reads as healthy: the same saturation failure as the `Decks` column at
99% and the `review` verdict firing on 22 of 63 decks. `recommendation_segments(rows,
is_creature)` takes an INJECTED classifier so the summary stays pure and a test can
supply a fake, and an unclassifiable card gets its own **`unknown`** bucket rather than
defaulting into `noncreature` — folding it in would corrupt exactly the segment that
reads as calibrated (the `lib.card_power` rule, one table over). Each segment is held
to the same `_RECS_MIN_SAMPLE` floor as the pooled rate; splitting a sample is the
moment that restraint is easiest to forget.
**The CAUSE is in `cuts` and is NOT a re-weighting candidate** — see the fit-sum note
in the `cuts` section below. The honest fix was to REPORT the weak regime, which is the
same posture as `⚠ scales w/`, `pow~` and `count_conf`: when a signal is unreliable in
a known regime, say so rather than presenting it as fact.
**"Add not surfaced" is EXPECTED and is not on its own a model miss** — `suggest` filters
to cards sharing a synergy THEME and is structurally blind to lands and off-theme
removal (that is what `--lands`/`--interaction`/`--ramp` exist for), so read that count
as "which fills the theme model can't reach."
**It is REPORT-ONLY and must stay that way.** The scoring terms are bounded and anchored
by `check_suggest` precisely so they cannot silently reorder a tuned deck; a feedback
loop that quietly re-weighted them would defeat that by construction *and do it
invisibly*, since every pure-function anchor would still pass. `tests/test_recommendations.py`
pins this structurally — no function in the scoring stack may reference the ledger — so
wiring feedback into a score requires deleting a test, which is the point: it makes the
decision visible instead of incidental. Recording is also **never fatal to a swap**: each
model call sits in its own guard, a swap whose telemetry fails is still saved, and a row
is written only AFTER the edit lands (so a rejected write leaves no phantom row).
**That guarantee covers a REJECTED write, not a REVERTED one, and the difference bites.**
A swap applied purely to MEASURE something — `cp` the deck file, `swap --apply`, read the
new vector, restore the file — leaves the ledger row behind, because the edit did land and
restoring a file is invisible to the ledger. It happened here: a Foot Elite → Requisition
Raid row recorded a decision nobody made, and the ledger's whole value is that a
disagreement is a case the model got wrong, so a fabricated row is worse than a missing
one. Prefer a `--dry-run` `swap` or a scratch COPY of the deck when you are only
measuring; if you do apply-and-revert, delete the trailing row in the same commit.


**OUTCOMES, joined 2026-08-12 (broad-scan E2).** `recommendations.csv` records what the
models said and what the human decided; `matches.csv` records what then happened. Both
existed for a cycle with nothing connecting them, so every ranking model here was graded on
its own argument plus `feedback`'s agreement rate — a number this file already warns is
contaminated, because the human reads the shortlist before deciding. An outcome is the only
signal in this project the models cannot influence.

`swap_outcomes(rows, matches)` splits each deck's W/L at its FIRST recorded swap. Per DECK
and not per SWAP, deliberately: a deck accumulates many swaps whose windows overlap almost
completely, and attributing a result to one of four changes made the same week is a story,
not a measurement. Draws and unreadable Result cells decide nothing but still count as
games played; a match with a blank Deck (the parser refusing to guess a seat) joins to
nothing rather than being borrowed into a record.

It REFUSES to read below 20 games on one side, and that is where the record sits: at the
time of writing, 365 swaps against 9 matches, 8 attributed, 3 decks with both, largest
post-swap sample n=4. The section prints the coverage so the distance from signal is
visible, and says plainly that no outcome is reported and none should be inferred. Building
it before the data exists is the point — the analysis is in place when volume arrives.

**It is banned from the seven scoring functions for a STRONGER reason than the ledger is.**
A win rate looks like ground truth, which makes it the single most tempting thing here to
feed back into a ranking. Doing so would defeat the bounded-and-anchored property
`check_suggest` exists to hold AND would point the models at an 8-match sample.
`tests/test_recommendations.py` scans for `swap_outcomes`, `MATCHES_CSV` and
`load_match_counts` alongside `load_recommendations`.

### 2026-09-06 — measuring on a scratch copy without a roster file

Every scratch measurement on 2026-09-05/06 needed a throwaway `56z-scratch.txt` INSIDE `decks/56-boros-tall/`, because `find_deck` resolved ids only; while it existed, INV-04, `check_all` and every roster view counted it as a deck, and a `swap --apply` on it would have written the ledger row this rule warns about. `find_deck(deck_id, allow_path=True)` now accepts an existing `.txt` path for the 21 read-only commands; the writers (`swap`, `move`, `apply-flex`) and the roster-reasoning commands (`preflight`, `history`) keep the id-only form, pinned by a source test. A path that IS a roster file resolves to its real record so the printed id is the roster id.

**Undo removes its own row (2026-10-20, tooling batch 3).** An undone swap was never a decision, so it
must not survive in `feedback`: `swap <id> --undo` drops the row it reverses through
`drop_recommendation`, the same atomic, backed-up rewrite as `append_recommendation`. One step only, by the
owner's call — not a history. The deck 86 Leonardo round trip is the incident: two rows pruned by hand.


## [G-57] Match results are FREE from `Player.log` — the lines AROUND the result JSON are the load-bearing halves

**Match results are FREE from `Player.log` — the header line is the load-bearing half.**
Arena's "Detailed Logs (Plugin Support)" setting writes match events locally; that is the
same feed every third-party tracker reads, and their subscriptions buy cloud analytics,
not log access. (COLLECTION data was locked down years ago, which is why ingestion has to
undercount — see the deck-dump gotcha. MATCH results were not.) `scripts/parse_matches.py`
(`/log-matches`) turns a paste into `matches.csv`. Two line shapes are needed and **both
are required**: the `finalMatchResult` JSON carries the outcome and both players' seats
but **NOT which seat is yours** — the local userId appears only in the `Match to <userId>:`
header prefix. A paste of the JSON alone is unparseable, so the parser SKIPS with an
actionable warning rather than guessing; a 50%-accurate record would be worse than an
empty one because it looks like data. (`--me <userId>` is the escape hatch.) Three more
things the real log settled, none of them guessable from the JSON alone: the log line's
LOCAL timestamp must beat the JSON's UTC epoch (an evening session otherwise files a day
late — the sample's own header said 7/27 while its epoch resolved to 7/28), the epoch is
still the right FALLBACK when no header date exists (a blank Date sorts to the top and
can't be scoped in time), and an unmapped match is kept and surfaced, never dropped.
Deliberately stores no userId and no playerName: neither is needed for a win rate, and a
match log is not a place to accumulate identity. The scan keys on the EVENT rather than on `"finalMatchResult"`, because a
truncated paste is the expected failure and that marker sits LATE in the line, after both
seats — so any realistic width cap removed it and the match was dropped in **silence**
while the run reported success. Found by a test, and it is this project's signature bug
class one more time: the check keyed on the thing the failure destroys.
**Read the record with restraint.** Below `_MIN_SAMPLE` (20) matches `--report` refuses
to print a percentage at all, and above it prints a 95% **Wilson** interval (the naive
normal approximation is wrong at exactly these sample sizes). A win rate separates a
BROKEN deck from a fine one; it will not separate a 55% deck from a 45% one without
hundreds of games. Never write one into `#: tier:` — tier grades the LIST against the
rubric, and a small-sample rate is not evidence at that resolution, so citing one would
be precisely the stale-rationale failure `--audit-rationale` exists to catch. Same
restraint `count_conf` shows for role counts: a number that looks certain when it isn't
is the expensive kind of wrong.

**`courseId` is NOT a deck — it is the AVATAR, and the whole first pass was built on the
opposite assumption.** The field sits on each `reservedPlayers` seat next to `eventId`,
its name reads like a deck-list identifier, and the parser's docstring, its `--report`
footer and the `/log-matches` skill all documented a `#: arena: <courseId>` header as the
way to attribute a match to a repo deck. Nine real matches were recorded that way, all
with a blank `Deck`. Then someone read the values: **all eleven distinct ones across both
seats carried the literal `Avatar_` prefix** — `Avatar_Basic_BlackPanther_MSH`,
`Avatar_Basic_Galactus_MSH`, `Avatar_Basic_Kaito_NEO`, and so on. It is the AVATAR
cosmetic, a global profile setting the player changes independently of the deck, and it
identifies nothing. On 2026-08-07 the recorded value went CaptainMarvel → Galactus at
exactly the point the deck changed, which is what made it look like a deck id; on
2026-08-09 the same Galactus value covered a completely different deck. The columns are
`My Avatar` / `Opponent Avatar` now, precisely so the next reader cannot repeat it — and
the "opponent DECK is kept, that is an archetype not a person" line the privacy paragraph
used to carry was wrong for the same reason: an avatar is a cosmetic, and it tells you
nothing about what they were playing. **The general shape: a field whose NAME asserts a
meaning is a claim, not a measurement.** `Color(s)` (identity, not cost) and a DFC's
stored Mana Value (both faces) are the same failure in the card data; this is it in the
match data, and it survived a docstring, a skill and a committed CSV because nobody
looked at what the column contained.

**The deck actually played is in `EventSetDeckV3`, and the join is on TIME.** Arena writes
that line when it submits a deck for an event, 2–20 seconds before the match starts across
the whole sample. Its payload is JSON inside a JSON string and carries the Arena deck NAME,
a stable `DeckId` GUID, and a `LastPlayed` local timestamp — enough to attribute every
match except one whose log had already rotated. Four details are load-bearing:

* **The regex path is the primary one, not the fallback.** The documented extraction pipes
  through `cut`, so neither `json.loads` survives the truncation. The extractors read a
  backslash-STRIPPED copy of the raw line, which is why `\"DeckId\":\"…\"` is matched as
  `"DeckId":"…"`. `"Name"` is capital-N while every sibling attribute key is lower-case
  `"name"`, and `"EventName":"Play"` has no quote before `Name`, so neither can be confused
  with the deck's own name.
* **Timestamps beat log order.** A pure order walk breaks on the paste people actually
  produce: running the match grep and the `EventSetDeckV3` grep as separate commands puts
  every selection in one block and every match in another, and order then hands the single
  last selection to every match — one deck for the whole session, which reads as data.
* **A selection more than 12 hours before a match is refused, with a warning.** Arena
  re-submits the deck on every event join, so a real selection is seconds old; anything
  hours old means the log that held the right one rotated. Without the bound the 7/27 match
  would have borrowed an 8/07 deck. Blank is the only safe direction — an unattributed
  match is a visible gap, a wrongly attributed one is a fabricated win rate.
* **Name → repo id resolves most-explicit-first** (`--deck` → `#: arena:` header, which
  takes the Arena NAME or the GUID or both, comma-separated → the Arena name's leading
  number), and the run PRINTS every name with the route that resolved it, because a
  heuristic that ASSIGNS data has to show its work (the G-52 rule). The prefix step is
  accepted only when the id it produces is a deck that exists. Its regex is
  case-SENSITIVE on the variant letter and requires the letter be adjacent to the number:
  the first draft, `^\s*0*(\d+)\s*([a-z]?)` with `re.I`, read "07 Earth's Mightiest" as
  deck **"7e"**. Note the Arena name need not resemble the repo name at all — when
  measured on 2026-08-14, Arena's "45 The Exiles" was repo deck 45 "Exile Dividend", and 8
  of the 22 paired decks diverged the same way — so a name-similarity check would have
  REJECTED a correct match, and the number is the only part that carries the mapping.
  `--sync-names` is the RECONCILE half (adopting Arena's name for GUID-paired decks, which
  is how deck 45 came to be called "The Exiles" here). It is opt-in, so the divergence
  regrows on the next client-side rename: the number stays the only safe match key.

**Doing the whole roster: `--map-decks`.** Setting `#: arena:` one deck at a time is where
a wrong header hides, and a `#:` header naming something that does not exist is a silent
no-op — the G-68 class exactly. Every message type that mentions a deck (`EventSetDeckV3`
= the deck submitted for an event, `DeckUpsertDeckV3` = the deck just
saved/renamed/imported) nests the SAME `{"DeckId":…,"Name":…}` object, so one bounded
pattern harvests the client's whole deck list rather than one pattern per message layout.
**`DeckGetDeckSummariesV3` is NOT a third source, and the first draft of this section said
it was.** Its name promises the whole collection and it was written into the suggested
grep, the module docstring and a test's docstring on the strength of the name alone —
measured against the first real paste, Arena logs its request and a bare `<== …(id)` ack
with NO payload: 0 decks from 5 calls, against 21 from `DeckUpsertDeckV3`. The same
field-name-as-claim trap as `courseId`, caught the same way (reading the values), and the
grep now excludes it so nobody hauls in dead lines. Three rules make the
bulk write safe: the LAST name for a GUID wins, because a deck renamed in the client
appears under both and `setdefault` would keep the dead one (the G-63 first-writer-claims-
the-key trap, one file over); the `.{0,200}?` window between DeckId and Name is the whole
guard against a summary that has no Name reaching forward and labelling itself with its
neighbour's deck; and two Arena decks resolving to ONE repo deck — which is what an old
copy left in the client looks like — write NOTHING and are reported, because a header
naming the wrong one of two is worse than none: the parser would then attribute matches to
it with full confidence. Writes route through `deck._safe_write_lines`, which re-parses the
file and verifies the copy count is unchanged before replacing it, so a header edit
provably cannot touch a card line.

**Header upkeep rides along with every ingest (`sync_headers`).** A separate `--map-decks`
run is upkeep nobody performs — the G-53 shape, a working capability nothing reaches — and
any paste that can attribute a match already carries the summaries that keep headers
current. So the normal `--apply` flow runs the same plan/write machinery quietly (it
reports only what CHANGES, so a routine ingest is not buried under an all-unchanged roster
listing), with two ordering rules that are the actual content of the fix: the sync runs
BEFORE the deck mapping is built, so a header written from this paste resolves this
paste's own matches (a client-side RENAME is exactly this shape — the new name has no
prefix match and only the freshly-written GUID header can place it); and it runs BEFORE
the no-matches bailout, because the first integration put it after, and a summaries-only
paste — the `--map-decks` extraction shape fed to the normal command — died with "check
that Detailed Logs is enabled", a misleading error about a setting that was fine, without
writing the headers it carried. Both orderings are mutation-tested.

**The rolling archive (Stage 0 of `/log-matches`).** `Player.log` is overwritten on every
Arena launch, so every extraction habit has a structural hole: a session not grabbed
before the next launch is gone, and the roster's 2026-07-27 match is a permanent casualty
(its deck attribution is unrecoverable — the 12-hour bound exists to keep a rotated log's
stale selection from being borrowed in its place). A launchd job appending the filtered
lines to `~/mtga-logs/arena.log` every 15 minutes closes the hole; line-identical dedupe
(`awk '!seen[$0]++'`) is safe because every captured line shape carries a timestamp or an
id, and re-ingesting the archive is idempotent because match dedup is by `matchId`. The
setup block lives in the skill so it survives being needed only once.

Two supporting fixes came out of the same change. `load_matches` renames the pre-rename
columns on READ, because `write_matches` emits only `HEADER` and would otherwise have
rewritten an existing `matches.csv` with those cells blank — silently losing the one field
the old rows had. And the F-02 mirror guard had to learn one exception: it compares headers
and cannot tell "another file's schema" from "an earlier version of my own", so it refused
the very write that performs the migration.

**2026-08-14: that allowance was EXACT, and an exact allowance works exactly once.** It
hard-coded the single header the module emitted before the avatar rename. Adding a column
(`Ended By`, below) made the THEN-CURRENT file an "earlier schema" too — which an exact
match cannot see — so the guard would have refused the very migration write it exists to
permit, reproducing the bug by being narrow. `_is_own_earlier_schema` now asks a general
question: every column is one of MINE, in MY order, no duplicates, and the core three
(`Date` / `Match ID` / `Result`) present. That accepts any past or intermediate shape —
columns here have been both RENAMED and INSERTED MID-HEADER, so neither a prefix nor a
subset test would do — while still refusing a foreign CSV, which would have to be an
ordered sub-sequence of these thirteen names by accident. **The transferable form: a
migration guard that remembers ONE predecessor is a guard against the migration you
already did.**

**Two reason fields, and for a year only the uninformative one was stored.** `Reason` holds
`matchCompletedReason`, which is `Success` for every match that COMPLETED — by
construction. All 15 rows of the first real record read `Success`; the column carried zero
bits. Meanwhile the MATCH-scope result's own `reason` — `ResultReason_Game` vs
`ResultReason_Concede` — was read and discarded. That one varies (2 of 3 in the batch that
surfaced it) and is most of the signal at low n, which is where this record permanently
lives: a concede-win on turn three is not the same evidence about a deck as a game-win.
`Ended By` now carries it. `Reason` is KEPT rather than replaced, because a non-Success
value (a disconnect, a timeout) is genuinely worth having and simply has not fired yet.
Pre-existing rows are BLANK, not backfilled to "Game" — they were parsed before the field
was read, so the value is unknown. Six were recovered from logs still on disk, through
`parse_log` rather than by hand, and the first thing they showed was that deck 15's 2–0
was two opponent concedes.

**The verdict surface prints its evidence (G-52).** The W/L is derived from two integers —
your seat's `teamId` against the match's `winningTeamId` — and printed as a single letter.
A single inverted seat read would flip EVERY row in a paste the same direction, which reads
as a losing streak rather than as a bug, so the first fifteen matches were checked by
re-reading the raw JSON by hand, one at a time. The dry run now prints `[my team 1 · winner
1]` per new match. The fields ride on the row as underscore keys and never reach the CSV;
they key on PRESENCE, not truthiness, so a CSV-loaded row prints nothing while a parsed row
whose seat has no `teamId` prints `?` — that being the least trustworthy verdict there is,
it must not share the silent-empty branch.

**The per-deck split cannot reach the sample floor, so `--report` also POOLS.** At 106
decks the arithmetic never arrives: after a month of play the best per-deck row sat at n=4
against a floor of 20, and every new match splits further. A record that can never be read
is a record nobody keeps. Pooling fixes the denominator by answering a DIFFERENT question,
and that difference has to stay in front of the reader or the number gets used for deck
decisions it cannot support — `ALL DECKS` measures the player and the roster together, not
any deck in it. The EVENT split (Play vs Ladder) is the one cut worth making at this size,
since the two face different opposition. The `_MIN_SAMPLE` refusal is unchanged: pooling
buys a reachable denominator, not permission to read a small one, and the distance prints
as a countdown ("5 more for a read") rather than as a wall.

**The extraction recipe strips the card arrays.** `EventSetDeckV3`'s `MainDeck` is never
read — attribution uses only Name, DeckId and LastPlayed off the same line — and it is
almost the whole payload: a real 52-card selection line measures 1919 bytes and slims to
152, a 92% cut, once per event join. Both documented recipes pipe through
`sed -E 's/\\"(MainDeck|Sideboard)\\":\[[^]]*\]/\\"\1\\":[]/g'`. Slim at PASTE time,
never at capture: doing it inside `snapshot.sh` would put two forms of each line in the
rolling archive and defeat its own `awk '!seen[$0]++'` dedupe. Before this existed the
pastes were hand-trimmed in an editor, which is JSON surgery on the one line the whole
attribution chain depends on.


### BS8-03 (2026-09-02): the hand-row guard never fired

`ingest_watermark` skipped rows with a BLANK Match ID, describing them as hand rows —
but `parse_manual` stamps every `--add` row `manual-YYYYMMDD-NN` so `--annotate` and
dedup have a key. The guard therefore matched nothing the writer produces, and a phone
game logged today advanced the watermark to today; `--since-last` then dropped every
older un-ingested desktop line as "already recorded". The test that pinned the guard
used a blank id too, which is why it passed. Hand rows are now recognised by
`parse_matches.is_manual_id` (one prefix constant, `MANUAL_ID_PREFIX`), and the fixture
uses the writer's real id shape.

## [G-58] Never widen `#: colors:` for a HYBRID card — and never reject a card for a widening you don't need

**Never widen `#: colors:` for a HYBRID card, and never reject a card for a widening you
do not need.** Both halves of this were violated inside a single cycle, in opposite
directions, and each cost something real.

**The widening.** Bullseye, Death Dealer (`{B/R}` in its activation) was added to deck 26b,
and the header was widened from `UR` to `UBR` "for" it. That was wrong twice: the card is
payable entirely with red, so the deck needs no black source; and a three-colour baseline
is a WEAKER lint than a two-colour one, because the castability check measures strays
against the declared identity. Widening bought nothing and disarmed the guard — a genuinely
off-colour black card added later would have passed silently. Reverted; header stays `UR`.

**The rejection.** The mirror error is worse because it is invisible. Don & Raph, Hard
Science (`{1}{U/R}{U/R}`) was kept out of mono-blue deck 47 on the written ground that its
R colour identity "would widen `#: colors:` and cost the mono-colour manabase that is this
deck's main structural advantage". Neither clause survives contact: every pip is payable
with blue, so the manabase is untouched and `consistency` still reports every coloured card
on curve at ≥90%; and the header never needed to move. A strong card — it grants affinity
for artifacts to the next noncreature spell each time it attacks, which is deck 47's entire
premise handed to cards that lack it — sat out a whole pass for a bookkeeping fiction.

**The tooling was never confused; only the prose was.** `deck.py mana` prints
`Don & Raph, Hard Science — identity has R (hybrid — paid on-color)` under a "Castable,
but color identity strays" heading, and `preflight` renders the same fact as
`castability PASS (+1 hybrid stray, ok)`. A hybrid stray is the EXPECTED steady state of a
correctly-narrow header, not a defect to design away.

**The distinction that actually decides it is HYBRID vs GOLD, and `Color(s)` cannot show
it.** Colour identity reads `U/R` for both `{U/R}` and `{U}{R}`; only the printed cost
separates them. In the same cycle Captain Storm, Cosmium Raider (`{U}{R}`, gold) genuinely
WAS uncastable in mono-blue 47 and had to go to a two-colour deck, while Don & Raph
(`{1}{U/R}{U/R}`, hybrid) was fine there — two cards with identical identity and opposite
verdicts. This is INV-05 and the `card-mana.csv` design decision applied to a deck header
rather than to a card: read the cost from `card-mana.csv` / `deck.py mana`, never infer a
mana requirement from identity. Related but distinct: [G-32] (identity-subset castability
says nothing about whether you can pay the PIPS) and [G-35] (`mana` lints colour SOURCES
against strict pips). Neither of those states the header rule, which is why it was
re-derived wrongly.


---

# Known Issues


### BS8-05 (2026-09-02): the fillers were three more holdouts

The "last identity-subset holdout converted 2026-08-20" claim was false for a year:
`owned_role_fillers`, `craft_role_fillers` and `functional_theme_options` (the
`tier --to` planner and `redundancy`'s virtual copies) still tested `ident <= declared`.
Measured: Bullseye, Death Dealer (`{2}{B/R}`, the card this rule names) was excluded from
mono-black 52a, and 10–17 castable owned interaction cards per deck were hidden from the
wildcard-spend planner (deck 42: 17, deck 1: 13). All three now go through
`_filler_castable`, which reads the printed cost via `_candidate_castability` and keeps
identity only as the fallback for a card with no cost on file. The lesson is the audit
shape, not the fix: a claim that a family is closed is checked by grepping the
predicate (`<= declared`), not by remembering which functions were converted.

## [G-67] A pattern set is a whitelist, and a whitelist's misses are invisible

### 2026-09-29 — three holes from one craft list, and the guard that kept a fourth out

Found by grading a 37-card craft list for 78-brawl, not by a gate: three cards read
as nothing the tier floor counts while their text is removal or card advantage.

**Tuck, family disagreement.** `target creature[^.]{0,80}?into (their|its) … library` read
CREATURE only, while the PUT-on-top/bottom tuck beside it already took any permanent — so
Happy Hogan's "the owner of target creature … puts it into their library" scored and Wan Shi
Tong's "target nonland permanent's owner puts it into their library" did not. Widened to
`_PERM_TYPE` (the noun, not the window): 9 pool cards, Chaos Warp and Deem Inferior among them.

**"ANOTHER / OTHER target".** The main destroy/exile pattern had no slot for "another"
(Fiend Hunter, Hostage Taker, Noxious Gearhulk) or its sibling "up to one OTHER target"
(Solitude, Azog) — the second spelling is the same family, so both went in. **This one needed a
guard**, because the shape is shared with BLINKS: Flickerwisp, Eldrazi Displacer, Wiccan and
Phelia return the card in the same ability, and Dedicated Dollmaker hands its owner a token
copy. The negative lookahead is line-scoped (`[^\n]`), which is what keeps Fiend Hunter IN — its
"When this creature leaves the battlefield, return the exiled card" is an O-ring on its own
line. The negative test is the load-bearing one: dropping the lookahead makes the pattern
BROADER, so a positive fixture passes either way (the mass-bounce lesson again); the unguarded
pattern was confirmed to match Flickerwisp.

**Remove-a-counter, then draw.** Dawn of a New Age's "At the beginning of your end step, remove
a hope counter from this enchantment. If you do, draw a card." — the sentence break stopped the
end-step draw pattern short. Fixed on the CLAUSE (a counter removed from this permanent, then
"if you do, draw"), not by letting `[^.]` cross a period: 1 pool card, exactly the target.

**Measured**: 26 pool cards gained a role, 0 lost one; 25 are unambiguous answers or draw, the
26th (Invasion of New Phyrexia) scores off its transformed back face, as every DFC's full text
already does. Roster: **6 decks +1 interaction (15, 16, 20a, 20b, 42, 72), 0 tier floors
moved**; three `#: tier:` blocks quoted the old figure and were corrected in the same change.

**RESIDUAL, measured and NOT fixed here:** the plain `exile target …` pattern has no blink guard,
so 15 pool cards whose ability returns the card score as removal (Flicker of Fate, Spaceshift,
Hallowed Respite…). Several are real removal in another mode (Parting Gust, Touch the Spirit
Realm, Conciliator's Duelist), so the fix is not simply "add the same lookahead" — it LOWERS
existing counts and needs its own roster diff. The two branches of one family now disagree in
the conservative direction only.


### 2026-09-21 — the proximity window's mirror: the WINDOW was innocent

Two holes, found while tuning deck 3 by hand — again not by a gate.

**F1, `Team pump / anthem`, purely defensive.** The third pattern read `creatures you
control (?:of the chosen type |with [^.]{0,30}?)get \+`. The author anticipated *of the
chosen TYPE* and missed *of the chosen COLOUR*, so Heraldic Banner and Caged Sun scored
ZERO roles. Two pool cards, one Standard-legal, **zero decks run either** — the
family-disagreement shape this rule already tells you to check first, and it cost nothing
this month. Widened to `(?:type|colou?r)`.

**F2, Card advantage, a live mis-grade.** No pattern covered the topdeck-reveal-to-hand
family (*"look at the top card of your library. If it's an artifact or creature card, you
may reveal it and put it into your hand"*), so Sidequest: Catch a Fish scored Ramp/fixing
ALONE. 25 pool cards.

**The first draft of F2 was WRONG, and that is the entry worth keeping.** It was written
`look at the top card of your library\.[^.]{0,80}?put (?:it|that card) into your hand` —
a same-sentence span, on the stated theory that the SENTENCE BOUNDARY separates card
advantage from ramp. It does not. Risen Reef, Fecund Greenshell, Wickerfolk Thresher and
Parcelbeast all read *"if it's a land, put it onto the battlefield. OTHERWISE / IF YOU
DON'T, put it into your hand"* — you get the card either way, so they ARE card advantage,
and the tight span silently dropped ten of them. The real discriminator is whether the
card **reaches your hand at all**: the 8 genuine negatives (Lantern of Revealing, Raiders'
Karve, Mobile Homestead…) never say "into your hand" anywhere, so the DESTINATION clause
excludes them with no help from the span, which is now `.{0,220}?`.

This is 2026-09-12 in reverse. There the fix was the clause and widening the window was
rejected; here the window was BLAMED and the clause was doing the work all along. In both
cases the question that settles it is *which sub-clause actually discriminates*, and the
span is whatever that clause needs to reach.

A regression test asserting the tight theory had already been written and would have
pinned the wrong behaviour permanently. It was rewritten before the change landed. All
four new tests were proven load-bearing against targeted mutants: tightening the span back
to `[^.]{0,80}` fails `test_topdeck_to_hand_survives_an_intervening_sentence` (Risen Reef's
real text), and widening the destination to "onto the battlefield" fails
`test_topdeck_that_NEVER_reaches_hand_is_not_card_advantage` (Lantern of Revealing's).
The negative half is the one that constrains — truncating a regex makes it BROADER, so a
positive-only test passes vacuously.

Roster diff (the K-12 mandated measurement): **card advantage moved on 3 deck files**
(03-knights-edge 4→5 and its brawl twin 1→2, 73-dukes-vigil 1→2) and **ONE tier floor
moved — deck 73 C→B**. Deck 73's claimed B had been a live mis-grade, and its own
`#: tier:` block predicted the fix: it listed Traveling Botanist sixth among cards whose
draw no pattern read. `check_roles` baseline: 0 newly acknowledged, 1 stale entry pruned;
coverage 1405 → 1406 of 1884. Reminder text is stripped upstream by `_clean_text`, which
is why Search for Azcanta's surveil reminder (*"put that card into your graveyard"*) does
not match.

**Deck 61 was predicted to move and did NOT.** `role_tally` skips LANDS by design and
Bucolic Ranch is a Land. The pre-fix estimate had been made by adding +1 to a quality
vector rather than asking whether the card is counted at all — the cheap way to be wrong
about a blast radius.

**Residual, not examined:** the 8 battlefield-only members of the family are ramp and
score no Ramp/fixing role from these patterns. A separate axis.


### 2026-09-12 — two proximity-window holes, and why the fix was the clause

Found while grading a single card (Spider-UK) for deck 23, not by a gate.

**Hole 1 — card advantage, an intervening if-clause. This one reaches `tier_band`.**

Both trigger-shaped card-advantage patterns allowed 60 characters between the trigger and
the draw. Magic templates a large family with a condition in between:

    at the beginning of your end step, if <condition>, draw a card

A real condition runs longer than 60 characters — Spider-UK's is 85, Avengers Assemble!'s
is 104 — so both scored ZERO card advantage while reading, in plain English, "draw a card"
every turn. Measured: **72 pool cards** template a conditional triggered draw, **42 were
missed**, and **22** had no card advantage from any other pattern. All 22 are true
positives. Seven were maindecked across ten roster decks.

**Widening the window to 120 was measured and rejected.** It covers the same phase-trigger
cards (51/51), but lets the `whenever` pattern cross into a GRANTED ability quoted inside
another clause: Hydroponics Architect grants a land *"when this land enters, draw a card"*,
which is the one-shot ETB cantrip the cantrip rule deliberately excludes; Sygg and
Ambassador of Evendo are the same shape. Anchoring on `, if … ,` admits none of them.

Two scoping choices carry the safety, and both are worth preserving if the pattern is ever
edited:

- The draw sits **immediately after the condition's closing comma**, so
  `…, if X, target player draws a card` does not match — the words "target player" fall
  between the comma and the draw. That is what keeps an opponent's draw out *without* a
  variable-length lookbehind, which `re` does not support.
- Bare `when` is **excluded**; only `at the beginning of` (a phase trigger recurs) and
  `whenever` (recurs by construction) open the pattern. `When this creature enters, if X,
  draw a card` is a one-shot cantrip and stays out, exactly as the plain ETB form does.

Roster diff (the K-12 mandated measurement): **10 decks changed card advantage, 3 tier
floors moved** — deck 7 B→A, deck 20 C→B, deck 23 B→A. Floor spread went A 65/B 43/C 6 to
A 67/B 41/C 5, top band 59%, well under the 85% `tier_floor_spread` alarm.

**Hole 2 — the noncreature-answer cues, report-only (G-24).**

`_NONCREATURE_ANSWER_CUES` listed `destroy target nonland permanent` and **no exile twin**,
which is precisely the family-disagreement shape this rule already warns about. The exile
form matched only *by accident*, when the word "artifact"/"enchantment" happened to appear
later in the same sentence — so Banishing Light (*"…until this ENCHANTMENT leaves"*)
counted and Sheltered by Ghosts (*"…until this AURA leaves"*), an identical effect, did
not. Separately, every `exile target` / `destroy target` cue required "target" to follow
the verb immediately, so the optional-target templating (`exile UP TO ONE target nonland
permanent` — Prayer of Binding, Celebrate the Mountain-king, Cityscape Leveler) defeated
all of them.

63 pool cards exile a nonland permanent, 42 were missed. Across the whole cue list, **102
interaction cards newly read as a noncreature answer, with 0 false positives** — own-permanent
and own-graveyard scopes were checked explicitly, since *"return up to one target permanent
card FROM YOUR GRAVEYARD"* is recursion, not an answer. **0 tier floors moved**, as expected:
this list feeds `interaction_profile` only.

**The process lesson.** Closing the card-advantage hole left EIGHT decks citing the old
under-counted figure in their `#: tier:` prose, and `test_the_roster_figure_sweep_is_clean`
named every one of them in a single failure message. A floor-moving pattern fix is only
affordable *because* that sweep exists — without it the stale rationales would have been
found one deck at a time, months later. Run the suite, not just `check_all`, after a role
pattern change.

`deck._ROLE_PATTERNS` is the model that decides what a card *does*. It is a list of
regexes matched against oracle text — i.e. a **whitelist of phrasings** — and Magic
templates the same effect several different ways. When a card is worded a way no pattern
anticipates, `classify_roles` returns an empty set, and that zero propagates: into
`role_tally`, into the interaction and card-advantage figures the tier floor grades on,
into `cuts`' "role not auto-detected" ranking, into the `quality --vs` guard, and into
`check_all`'s own reporting. It is **never an error**, and the DEFAULT failure is a
silent under-count that every consumer treats as fact — but "never an over-count" turned
out to be false: a too-broad pattern over-counts the same silent way (see the BS2-06
exception below).

### The eight holes, all found in one 2026-08 session, none by a gate

| effect | what was indexed | what was missing |
|---|---|---|
| targeted removal | `destroy target X` | `choose target X … destroy the chosen permanent` (Quag Feast) |
| noncreature answer | `creature or planeswalker` | `creature or enchantment` |
| noncreature answer | creature/artifact/enchantment | spacecraft, vehicle |
| damage removal | `deals N damage to target` | `divided as you choose among` (Death to Our Enemies) |
| scaling damage | `equal to … power` | equal to any other expression (Combustion Technique) |
| card advantage | the `investigate` KEYWORD | a spelled-out `create a Clue token` |
| card advantage | draw effects | impulse — `exile the top card, you may play it` |
| ramp / fixing | `{t}: add {` | `{T}: Add one mana of any color` |

Every one was discovered because a human was grading a specific card and noticed the
number was wrong. That is not a repeatable process, which is the whole argument for the
gate below.

### A ninth, 2026-08-11 — and it was found the same way

Both variable-damage removal patterns assume the clause reads "deals damage **equal to
X** … **to target**". Magic also templates the target first, and that half was indexed by
nothing:

> Triumphant Chomp deals damage **to target creature** equal to 2 or the greatest power
> among Dinosaurs you control, whichever is greater.

A `{R}` sorcery that kills anything up to a 12/12 scored ZERO functional roles, so it was
the "1 unclassified noncreature" `stats` reported — and `cuts`, which folds role coverage
into its ranking, listed it as deck 28's **weakest card**. The user kept it on the merits
and said so; that objection is what surfaced the hole.

The added pattern is `deals? damage to (any target|… target (?!player|opponent|spell))
[^.]{0,60}?equal to`, and the exclusions extend BS2-06's guard rather than inventing one:
player-only burn must not read as spot removal, and "target **spell's controller**"
(Refuse) is a player too — that was the single false positive when the pattern was
measured against the whole pool, which is the measurement this rule demands before
widening a role bucket. Roster before/after: **2 decks moved** (28 interaction 6→7, 28a
3→4) and **ZERO tier floors**, the same shape K-14 reports. `role_baseline.txt`'s entry
for Triumphant Chomp was pruned as part of the fix — a baseline listing a card that now
scores a role is a test double encoding the old behaviour.

### The largest one, and why it mattered

The ramp pattern was `\{t\}: add \{` — a literal `{` required right after "add". That
reads `{T}: Add {G}` and misses `{T}: Add one mana of any color`, which is how Magic
templates **every rainbow source in the format**. Bloom Tender, Great Divide Guide,
Springleaf Drum and Agatha's Soul Cauldron all scored **zero roles** — in the three decks
(54, 54a, 54b) whose #1 graded weakness was, at that moment, the manabase.

Deck 45 is the other worked case: built entirely on cast-from-exile, it measured **card
advantage 0** because impulse was not indexed at all, and nothing complained.

### The one measured OVER-count (broad-scan BS2-06, fixed 2026-08-07)

This anchor claimed the failure mode was *always* an under-count. The second broad scan
falsified that: the fixed-damage removal pattern — `deals? \d+ damage to
(?:target|any target|another target)` — had no target-type guard, so **damage aimed at a
player** classified as spot removal and counted as interaction, the axis `tier_band`
grades on. Its own sibling three lines down (the scaling-damage pattern) carried exactly
the missing guard, with a comment calling it load-bearing. 89 pool cards of player-only
burn (HYDRA Assault Robot, Shocking Sharpshooter, Ozai's Cruelty …) matched only this
pattern; **14 roster decks over-reported interaction** (deck 10 read 15 against a real
12), feeding `tier_band`, `audit`'s thin-verdict, `deck_needs["int_short"]` and `cuts`'
is-interaction guard. The fix added `(?!(?:player|opponent)\b(?! or planeswalker))` —
the trailing clause keeps the 42 pool cards templated "target player **or planeswalker**"
counted, because those CAN answer a planeswalker. Measured roster-wide before landing,
per the K-14 discipline: 14 decks moved, **zero tier floors moved**, two honestly-roleless
cards (Hawkeye's player-only burn mode; Ozai's Cruelty) baselined from full text, and the
nine `#: tier:` figures the change staled were re-grounded in the same commit. The
transferable lesson: an over-broad pattern is as silent as a missing one, and the
roster-wide before/after diff is the only check that sees either direction.

### The gate

`scripts/check_roles.py` + `scripts/role_baseline.txt`, on the `keyword_baseline.txt`
design. Scope is every nonland, non-blank-text card in any `decks/*.txt`; it reports the
ones `classify_roles` returns nothing for and that are not baselined. Three deliberate
choices:

- **Deck-scoped, not pool-scoped.** A ~30k-card pool sweep is noise. A card in a deck is
  one some model has already been asked about.
- **Soft, not hard.** A genuinely roleless card — a vanilla body, a pure combat trick, a
  build-around whose value sits on another card — is a legitimate zero, and it breaks no
  invariant.
- **Read as a DELTA, not a target.** The baseline is 367 and a meaningful fraction of it
  is legitimately roleless. The gate's job is that the set only ever shrinks and that a
  NEW zero gets looked at once.

### Two habits the fix earned

**Write a new pattern's fixture from the card's real text, never a paraphrase.** The first
draft of the ramp fix used "add one mana of any color" — but Bloom Tender's actual text is
the Vivid form, *"For each color among permanents you control, add one mana of **that**
color"*. The paraphrase would have shipped a pattern for a card that does not exist. The
test written from the card's real text is what caught it, and it caught it *after* the
roster diff had already been run and looked clean.

**Check for a test double encoding the old behaviour before you run the suite, not after.**
`check_suggest.py` anchor 15 and its pytest twin asserted that a rainbow fixer ranks
most-cuttable — on the explicit premise that it carries "no synergy tags **and no
classified role**". The ramp fix falsifies the second half, so the anchor started failing
for the right reason. It was re-premised rather than deleted: role credit makes a fixer
*less* cuttable, not uncuttable, so the `add_is_fixer` guard it protects is still load-bearing.

### 2026-08-19: four more holes, found by triaging the `check_roles` backlog

The earlier holes were each found by a human reading one card. This pass worked the other
way round — down the 30-card `check_roles` zero-role list — and found four, of which the
largest had been sitting in plain sight for the life of the pattern set.

| Hole | Templating no pattern read | Pool cards |
| --- | --- | --- |
| Removal — back-referenced target | "Choose two target creatures … deals 5 damage to **that creature**" (Trial of Agony, Spiked Pit Trap) | 3 |
| Removal — optional target on the scaling half | "deals damage equal to its power to **up to one** target creature" (Thorin, Mountain-king + 7) | 8 |
| Card advantage — combat trigger, other word order | "at the beginning of **combat on your turn**, draw a card" (Nexus of Becoming, Mister Fantastic) | 2 |
| **Team pump — tribal lords** | "**Other Elves** you control get +1/+1" — the pattern hard-coded the noun `creatures` | **146** |

The anthem hole is the instructive one. It is not an exotic templating; it is how *every
lord ever printed* is worded, and the roster has tribal decks built out of nothing else.
It survived because anthem is not one of the axes `tier_band` grades, so no floor ever
moved and no gate ever complained — the invisibility G-67 is about, in its purest form.
Twelve of the cards it fixed were already sitting *acknowledged* in `role_baseline.txt`,
which is exactly what a baseline is for: it kept them nameable until someone looked.

Two false-positive classes were measured and excluded before anything shipped, both on the
back-reference pattern: "that creature's **controller**" is reach at a player, not an
answer (Blur of Blades), and "that creature" also back-references a **blocker** in ordinary
combat triggers (Ashmouth Hound, Ornery Goblin). Requiring an explicit upstream "choose …
target creature" and a `(?!'s)` guard takes the pattern to 3 matches, all true.

The K-14 before/after diff over all 113 decks: **3 decks moved on a graded axis (26a +1
interaction, 26b +1 card advantage, 74 +1 interaction), ZERO tier floors moved.** Two
`#: tier:` figures went stale as a direct consequence and were re-grounded — which is the
G-27 rationale sweep doing its job, and the reason to run the diff at all.

**The transferable habit:** the zero-role backlog is a *worklist*, not a chore. Reading it
end to end costs one pass and found in four cards what a year of incidental discovery
found in nine. What remains after this pass is mostly not holes at all — 11 of the 26
still-unclassified cards are Equipment (attach / equip / hone counters), a card class this
taxonomy has no bucket for. That is a TAXONOMY question, not a pattern question, and the
two must not be confused: adding a bucket re-scores every deck that runs the type.

### 2026-08-27: the per-turn engine family — K-14's shape, one bucket over

The deck-49 and 68b tuning sessions each surfaced a card graded "no detected role" while
being its deck's engine: **Ouroboroid** ("At the beginning of combat on your turn, put X
+1/+1 counters on each creature you control") and Dragonmaster Outcast (upkeep Dragon
factory). Cause: every `Payoff / engine` pattern was **`whenever`-shaped**, so the same
payoff on a per-turn clock scored zero — the literal K-14 failure (all Card-advantage
patterns were trigger-shaped) recurring in the neighbouring bucket. The widening argument
is also K-14's: a beginning-of-your-phase trigger is repeatable BY CONSTRUCTION.

The pattern scopes to YOUR phases (`combat on your turn | your upkeep | your end step |
each of your turns`) with the same payoff alternation as the whenever catch-all, plus the
non-`a` counter quantities (`X`, `two`, `that many`) the catch-all still misses. Scoping
is what keeps out the two measured negative classes: a symmetric each-player gift
(Howling Mine) and an opponent-scoped denial clause (Urabrask, Heretic Praetor — whose
"draw a card" sits inside an opponent-upkeep replacement).

Measured before shipping, per this rule's own discipline: **+187 pool cards** (14-card
random sample read end to end — all genuine engines, zero false positives), **47 roster
cards** of which **19 were previously ZERO-role**, **60 of 114 decks' Payoff counts up**
(deck 60: 0→2), and the axes that grade: **interaction 0 moved, card advantage 0 moved,
tier floors 0 moved**. The only quality-vector changes were 15 decks' "unclassified"
uncertainty lists shrinking — the confidence channel getting more honest, which is the
change working as intended. 21 `role_baseline.txt` entries pruned (`--update-baseline`);
the 138-entry tag-disagreement baseline was untouched.

**Family B — evasion grants (the Delney half) — measured and DECLINED.** 47 zero-role
roster cards mention unblockable/menace, but nearly all are native-evasion *bodies*, and
evasion is already counted where it decides something: the quality vector's **reach** axis
reads `_EVASION_TAGS`, and since G-80 a granted keyword lands in the tag model that feeds
`cuts`/`suggest` fit. Delney's own mis-rank was fixed by the G-40 multiplier co-signal.
A new "Evasion" role would be a TAXONOMY change (ROLE_ORDER + IMPACT_ROLES + every stats
display) that double-counts reach and fixes no live mis-rank — the same
taxonomy-vs-pattern line the 2026-08-19 pass drew for Equipment.

### 2026-08-28: the backlog triaged as FAMILIES, and two more holes closed

The per-turn pass left two follow-ons; both landed the next day, plus a structured triage
of the whole 463-entry zero-role baseline — grouped by effect shape (K-13: search the
shape, not the noun) instead of read card by card.

**Closed — the whenever catch-all's counter quantity.** The catch-all read the literal
`put a +1/+1 counter`, but "put **two** / **X** / **that many** +1/+1 counters" is how
Magic templates every scaling counter payoff — Serra Redeemer, Woodland Champion, 34 pool
cards, none matched. The quantity alternation the per-turn pattern shipped with now sits
in the catch-all too (a strict superset of the old pattern). Measured: 25 decks' Payoff
counts up, graded axes 0, floors 0, vectors 0.

**Closed — `ward` joins the Protection / trick role.** The role counted bare `hexproof`
and `indestructible` but not their modern replacement, while `_PROTECTION_RE` (the G-25
axis) always counted ward — the K-09 two-models shape, on the same text. **259 pool
cards** gained the role, **131 of them otherwise ZERO-role** — the largest single family
since the lord anthem (146). Measured: 58 decks' Protection / trick counts up, the
protection AXIS unchanged everywhere (it already counted ward), interaction /
card-advantage / floors 0 / 0 / 0 — the role is in neither `_INTERACTION_ROLES` nor
`IMPACT_ROLES`, so the diff confirms what the wiring implies. The negative fixture is the
devotion reminder ("counts **toward** your devotion" — embedded `ward` the word boundary
must keep out, live on 30+ pool cards).

**Triaged and left, with reasons** (the families the probe sweep surfaced, sized on the
then-463-entry baseline):

| family | n | verdict |
|---|---|---|
| equip / attach | 38 | taxonomy — no bucket; parked by the 2026-08-19 pass, unchanged |
| one-shot ETB token makers | 29 | correct zero — one-shot is not an engine (the repeatability rule) |
| scry / surveil / explore | 28 | taxonomy — a Selection bucket would be a new axis, not a pattern |
| sacrifice outlets | 15 | taxonomy — an outlet is an ENABLER; `engine_roles` owns that side |
| opponent discards | 15 | taxonomy — hand attack has no bucket; adding one to `_INTERACTION_ROLES` would re-grade the roster, a tier_band change this rule forbids making silently |
| tap-downs | 7 | correct zero — the neutralization family's PERMANENCE line, working |
| blind mill | 6 | correct zero BY POLICY — G-62: a clock, not interaction |
| treasure/food one-shots | 5 | correct zero — same one-shot rule |

The distinction that organizes the whole table: a **pattern** hole is a phrasing an
existing bucket missed (fix it, measure, ship); a **taxonomy** hole needs a new bucket
and re-scores every deck that runs the type (a design decision, not a fix). The backlog
after both closures is 445, and the residual is now mostly taxonomy by count.

### Relationship to the neighbouring rules

G-53 says a capability that works and is never reached is invisible to every correctness
gate. This is the same shape one layer down: **a pattern that was never written is
invisible too.** K-12 says the role counts under-count and to read the uncertainty channel
— that is the symptom; this is the cause, and `check_roles` is the instrument.

### 2026-09-06 — three pattern families and one bucket, with the day's measurement

The 201-card pile read (deck 56) listed the zero-role cards it had graded by hand, and they fell into shapes rather than one-offs. REACH: every self-referencing damage source is templated "to any OTHER target" (Pain for All, Iron Fist, Red Hulk, Self-Destruct's "X damage to any other target … where X is its power") and none matched the `any target` alternation that Infernal Phantom passed; `deals that much damage to each opponent` was a second miss. MULTIPLIERS: a trigger doubler ("triggers an additional time" — Delney, which `suggest-homes` already scored as ✱ multiplier while `cuts` called it 56a's weakest card), a damage doubler ("deals double that damage", "double all damage that sources you control") and a spell copier ("copy target instant/sorcery/creature … spell", scoped so a clone does not match) are Payoff / engine — a card whose value is what the rest of the deck does. LOCK and REDIRECT: "opponents can't cast spells" (Grand Abolisher, Voice of Victory, Jennifer Walters, Kutzil's combat-only lock) and "change the target of target spell" (Return the Favor, Bolt Bend, Redirect Lightning) are Protection / trick — role credit; `protection_effects` and `_INTERACTION_ROLES` pinned unchanged. The BUCKET: `Equipment / attach` (equip, equipped creature, reconfigure, attach … to), 39 roster cards, last in `ROLE_ORDER`, never interaction. Measured across all 114 decks in three snapshots: 0 floor bands moved, interaction / card advantage / clock 0 changed, reach +1 to +4 in 8 decks, 562 → 540 → 501 zero-role cards, and every card that left the baseline without being named in a finding was read (Avatar's Wrath, Bolt Bend, Callous Sell-Sword, Cloud, Katara the Fearless, Kitsa, Kutzil, Mirror Room, Redirect Lightning, Sawblade Skinripper, Splinter, Starfield Vocalist, Traveling Chocobo — all true positives). **The stale record**: two handoff blocks that day carried "tap-down / neutralize" as an untaken taxonomy item; it had closed on 2026-08-19 (see the neutralization section above). A follow-on list is a claim about the code and goes stale like any other prose.

**2026-09-08 — two holes baselined, not fixed.** Kitnap's Aura-steal wording ("You control
enchanted creature") scores no Removal role, and Eluge, the Shoreless Sea's "costs {U} (or
{1}) less to cast" scores no Cost-reduction role (the pattern wants a digit). Both sit in
`role_baseline.txt` pending a K-14 floor diff; prune them when the patterns land.


### 2026-09-14 (BS10-01 / BS10-02) — one hole, one decision, and they look identical from the data

A broad scan filed two interaction-taxonomy findings side by side, both measured the same
way and both reading like this rule's family-disagreement signature. **One was a real hole
and the other was a documented decision.** The difference is not visible in the measurement,
because a measurement counts the EFFECT and cannot see the DECISION.

**BS10-01 — REAL, fixed.** Permanent steal and exchange (`gain control of target …`,
`exchange control of …`) scored no interaction role on **91 of 98** pool cards, against the
bounce sibling's 4%. Taking their creature answers it AND keeps it, and this module already
treats the effect as an answer — the shrink-Aura guard upstream calls Duskmourn's
Domination's "You control enchanted creature" a Control-Magic steal and a real answer. Only
the `gain control of target` templating had no pattern.

**Half the family is not an answer, and that half is the larger one.** A THREATEN ("gain
control of target creature UNTIL END OF TURN. Untap it. It gains haste") hands the creature
back: an alpha-strike or sacrifice-outlet enabler, an aggro finisher. **48 of the 103 steal
cards are that shape**, and counting them would have inflated exactly the decks that run
them — the same call G-62 makes about blind mill, and the same PERMANENCE line the
neutralization block already draws.

Two construction notes worth keeping. The duration cue sits in the same sentence but on
EITHER side of the phrase (Grishnákh reads "until end of turn, gain control of…"), so the
exclusion is clause-scoped with a tempered token rather than a proximity window — this
rule's own "fix the CLAUSE, not the window". And **the trailing temper must be anchored on
`(?:\.|$)`**: a bare `{0,N}` with nothing after it matches zero characters and excludes
nothing, which is how a first draft let Act of Treason and Captivating Crew straight
through while reporting a plausible-looking count.

Three exclusions, each earned by reading a card in full rather than by reasoning: an
OPPONENT gaining control is a DONATION (Harmless Offering, Discerning Financier); "gain
control of target OPPONENT" is a player, not a permanent (Emrakul, the Promised End); and
"until the end of your next turn" is a second Threaten templating (Evil's Thrall). Validated
against a hand-graded list of 10 that must stay out and 10 that must come in: 20 of 20.

Roster diff: **1 of 112 tier floors moved** (deck 47 B → A, on Trade the Helm — the exact
card that deck's `#: tier:` block had been arguing was missing from the count), interaction
up on 2 decks, `cuts` top-3 on 1. Bands A 67/41/4 → 68/40/4.

**BS10-02 — REFUTED, and the exclusion re-affirmed.** The scan measured the one-turn
tap-down family ("doesn't untap during its controller's NEXT untap step") as 33 of 34
scoring no interaction role and filed it as a pattern hole. The two templatings really are
disjoint — 37 permanent, 39 one-turn, **zero overlap** — which is exactly what a real
family-disagreement looks like. But the permanent half is the half this bucket wants, and
the block's own comment had already drawn the line: *a one-turn effect is TEMPO, not an
answer*, and *a tempo card read as removal would inflate the axis the tier floor grades on,
which is the BS2-06 failure*. Widening it would have added 36 cards to that axis.

The refutation is now recorded at the exclusion itself, because that is where someone
re-filing it will land. **The two outcomes are consistent rather than merely coexisting:**
the same permanence line that keeps one-turn tap-down out is what makes the steal pattern
exclude Threatens. A scan that files both as holes has found one hole and one decision.

**The transferable rule: before widening a role bucket, read the comment at the exclusion.**
A measured gap is evidence that a pattern does not match something. It is not evidence that
it should.

**Hand attack left the taxonomy-hole list on 2026-10-25**, and not by becoming a role. The
taxonomy line held: making it a role would re-score the roster. So it is reported beside the tempo
line instead (G-25), and the measurement of what counting it would do (9 decks, 0 floors) is on
record for the owner's call. The same batch fixed four PATTERN holes, each found by reading deck
90's cards against figures that did not match (K-12): X-scaled drain, "are every basic land type",
seek, and the empowered Jace's −3. The drain diagnosis is the worked case for "check the
phrasing before the trigger". Sanctum of Stone Fangs was first suspected of an unmatched trigger
wording. The actual hole was the `X` in "loses X life", and Northern Air Temple had only ever
matched through its second, literal "loses 1 life" clause.

## [K-01] A handful of recurring Universe-Beyond flavor *mechanics* (Vivid, Job select, Opus, Increment, I

A handful of recurring Universe-Beyond flavor *mechanics* (Vivid, Job select,
Opus, Increment, Infusion, Paradigm, Disappear, Tiered, **Jump**) aren't in
`tag_synergies.py`'s keyword→theme map, so they're tagged verbatim. They live in
`scripts/keyword_baseline.txt` — the acknowledged-but-unindexed list — so the radar
stays quiet about them; theming them is ROADMAP Tier 1.
**Vivid is the cautionary one on this list:** an unindexed keyword is not inert, it is a
hole every tag-gated predicate inherits — `_is_color_fixer` gated on a `ramp`/`mana` tag
and so read the roster's two best fixers as non-fixers (see the fixer-overlay gotcha).
**`renew` and `triple` were the standing pair, and they triaged in OPPOSITE
directions** — which is the argument for doing this per-keyword rather than in bulk.
`renew` (Tarkir: Dragonstorm, 14 pool cards, every one on the same template) is a real
mechanic of exactly the `forage` shape — a COST plus an EFFECT — so it maps to the two
resources it touches: **`["graveyard", "counters"]`**, since it is activated FROM your
graveyard and puts counters on a creature. Deliberately NOT `sacrifice` (nothing is
sacrificed) and NOT `recursion`: the card is EXILED to pay for the counters and never
comes back, so a renew card in the yard is a resource to spend, not a rebuy, and tagging
it recursion would point reanimator decks at cards that do not recur.
**The mapping changed ZERO stored tags, and that is the forage lesson at full strength.**
All 14 cards state the template without reminder text ("Exile this card from your
graveyard: Put a +1/+1 counter …"), so the TEXT rules already earned both tags —
`tag_synergies --merge` tagged 0 rows and no pool row would change. The mapping's real
job is to DECLARE the mechanic: that silences the radar, and it permanently exempts the
keyword from `is_noise_keyword`, which matters the day a set ships with only one renew
card. Note a mapped keyword KEEPS its literal tag (`forage` does too) — mapping adds the
themes, it does not replace the name.
**`triple` is not a mechanic at all** and must not be themed: Scryfall is surfacing the
ordinary WORD from "deals triple that damage" (Fiery Emancipation, City on Fire) and
"Triple target creature's power" (Tifa's Limit Break). Three unrelated cards, no shared
template. Its sibling **`double` appears on the very same card and was already in
`keyword_baseline.txt`**, so `triple` goes there beside it — following the precedent
rather than inventing a theme. It is baselined rather than denylisted because
FLAVOR_KEYWORDS is for card-UNIQUE flavor ability names, which a common English word is
not.
The lesson worth keeping: **a standing warning is a decision nobody has made yet.** These
two fired on every `check_all` run for several cycles, which is the saturation failure
this file documents elsewhere — a channel that always fires reads as working, and a
genuinely new mechanic arriving beside them would have been invisible.

### 2026-08: the remaining ten, triaged one at a time (broad-scan H-6)

Seven were themed, three were left. Every mapping's DELTA was measured before landing,
because K-02's whole point is that a mapping's value is invisible without one — most
cards quote reminder text the TEXT rules already read, so the map earns its keep on the
tail that states the keyword bare.

| keyword | pool cards | themes | cards that GAINED a theme |
|---|---|---|---|
| vivid | 17 | `multicolor`, `payoff` | 17/17 |
| job select | 16 | `equipment`, `tokens` | **2**/16 |
| opus | 11 | `spellslinger`, `payoff` | 11/11 |
| increment | 10 | `counters`, `spellslinger` | 10/10 |
| infusion | 13 | `lifegain`, `payoff` | 13/13 |
| disappear | 9 | `sacrifice`, `aristocrats` | 9/9 |
| paradigm | 5 | `exile cast`, `card advantage` | 5/5 |

`vivid` scales with "the number of colors among permanents you control" — the same
family as `converge` (colors of mana SPENT), hence the same theme. Nothing in the text
rules reads a colour COUNT, which is why 17/17 gained both, and why K-04's fixer overlay
was blind to Bloom Tender for so long. `job select` is the K-02 shape at full strength:
14 of 16 print the reminder text ("create a 1/1 Hero token, then attach this to it") and
already tagged; the two that state it bare are the reason the map exists. `disappear`
gets `morbid`'s exact pair, deliberately — its known adjacency to BLINK is left untagged
because several disappear cards accumulate +1/+1 counters, which blink ERASES (G-42), so
a `blink` tag would recommend a package that fights half of them. `paradigm` is K-07's
`exile cast` by definition: cast a free copy of your own exiled spell each main phase.

**The three that were left, each for a different reason — this is why bulk triage is
wrong:**

* **`jump` — a SOURCE artifact, and the most instructive of the three.** It reports 13
  cards, of which **11 are `Jump-start` cards**: Scryfall lists both "Jump" and
  "Jump-start" in their keyword arrays. Only Freya Crescent and Kain genuinely have Jump
  ("during your turn, this has flying"). Mapping it to `evasion` would have put that
  theme on 11 unrelated graveyard spells. **A keyword's reported count is not its
  population** — check what the cards actually say before believing the tally.
* **`tiered` — a cost SHAPE, not a resource.** "Choose one additional cost", with
  escalating modes. Its six cards span burn (Fire Magic, Thunder Magic), bounce (Ice
  Magic), lifegain/protection (Restoration Magic) and pump (both Limit Breaks), and the
  text rules already tag each correctly. Any single theme would be wrong for five of
  them, and a new theme for six cards is the fix K-09 warns off.
* **`triple`** — already triaged out once, unchanged. Tiered cards also emit `Double`,
  `Final Heaven` and `Somersault` as keywords, which is the same artifact as `jump`.

Note the follow-through this required: K-10 mandates rebuilding BOTH tag stores after a
pattern edit, and the mechanism meant to enforce that turned out to be disarmed — see
[G-18]'s BS3-02 entry, which was found by this very edit coming back a no-op.


**2026-11-02 — the six keywords baselined on 2026-11-01, triaged one at a time.** Three are themed:
- constellation → enchantments·payoff. It needed the enchantments theme first (K-15's long form).
- battalion → go-wide·aggro, battle cry's shape (6 pool cards).
- seek → card draw (99 pool cards), the tag side of a fact the role classifier already read (K-09).

Three stay baselined, for three different reasons:
- ascend counts PERMANENTS, which no theme here measures.
- conjure is Alchemy card creation whose effects vary card by card.
- partner is a deckbuilding rule with no play effect.

**`backup` → `counters` (2026-12-27).** The gap was smaller than ROADMAP said: 20 of the 21 backup cards
already carried `counters`, because the pool prints their reminder text. Doomskar Warrior prints the bare
keyword and was the one miss. Diff: 1 pool tag, 0 of 163 decks' tier floors or cut lists.

## [K-02] `forage` was THEMED rather than baselined, and the 7-of-9 split is the lesson

**`forage` was THEMED rather than baselined, and the 7-of-9 split is the lesson.**
It is a COST — "exile three cards from your graveyard or sacrifice a Food" — so it maps
to `["graveyard", "food"]`, the two resources it consumes. Deliberately NOT `sacrifice`:
the keyword only means the card MAY pay with a Food, and the cards that really do
sacrifice earn that tag from their own text. **Mapping it changed only 2 of the 9
forage cards**, because the other 7 quote the reminder text — which contains the words
"graveyard", "sacrifice" and "Food" — and so already earned the tags from the TEXT
rules. The two that changed (Traverse Valley, whose entire text is "Kicker—Forage.",
and Euru, Acorn Scrounger) carry the keyword with no reminder, and were tagged neither.
So a text-only tag model looks like it works on this mechanic right up until it meets a
card that states the keyword bare — the keyword map is what covers that tail, and the
gap is invisible unless you check the cards whose text OMITS the reminder. Note the
graveyard side EMPTIES the yard; the tag can't express direction, and that asymmetry is
the zone-conflict detector's job (`_GY_HATE_*` / `_GY_NEED_*`), not the tag model's. Card-*unique* flavor ability
names (Firaga, Wave Cannon, Murasame, and the Marvel signature moves — Trick Arrows,
Radar Sense, Technopathy, …), which Scryfall also reports as keywords, are dropped
via the `FLAVOR_KEYWORDS` denylist so they don't pollute the tags.
**Triage a new set's keywords promptly, and triage on the right axis.** When MSH
shipped, its 27 signature moves went unindexed: `check_all` emitted 27 soft warnings
on EVERY run — saturating the one channel the radar exists to use — and 11 leaked
into the Synergies vocabulary, where `lib.pool_ability_model`'s tag-idf scored a
one-card tag as near-maximally distinctive and inflated those cards' `Uq`. The test
is **card-uniqueness across the POOL, not the collection**: `jump` reads as one
*owned* card but Kain and Freya both carry "Jump — During your turn, ~ has flying",
so it is a real mechanic and belongs in the baseline, NOT the denylist. Both
directions are guarded — `check_keywords.check()` flags an unindexed keyword,
`check_keywords.flavor_overreach()` flags a denylisted word that turns up on ≥3
owned cards, is ALSO mapped in `KEYWORD_THEMES`, or is named in `deck.ENGINE_THEMES`
as a real engine mechanic. That last cross-check exists because `harmonize` — a
graveyard self-recursion keyword deck.py counts as a graveyard ENABLER — sat
denylisted for a full cycle: the collection holds exactly ONE Harmonize card, so the
owned-count signal could never reach the threshold. **Card-uniqueness is judged across
the POOL, and a keyword another subsystem already treats as a mechanic is never flavor.**
That rule is now MECHANICAL rather than hand-kept: `tag_synergies.is_noise_keyword`
drops a keyword carried by exactly ONE card in the corpus, so a new set's signature moves
are suppressed with no code change. It engages only when `card-mana.csv` is POOL-scoped
(`build_mana.py --pool`) — at library scope a pool-wide mechanic can sit on one owned
card (harmonize did), so below the corpus floor it falls back to the explicit list rather
than guess. A keyword in `KEYWORD_THEMES` or named in `deck.ENGINE_THEMES` is never
suppressed. `FLAVOR_KEYWORDS` remains an override for what the corpus can't settle, and
`check_keywords.known_keywords()` counts the heuristic's drops as known so the radar
doesn't re-report them as new mechanics.


## [K-03] `tag_synergies.py` text-tags fixing + topdeck-value engines

**`tag_synergies.py` text-tags fixing + topdeck-value engines** so they stop
hiding under `selection`/`tokens`: "cast/play … from the top of your library" →
`card advantage` (Vizier of the Menagerie, Realmwalker, Bolas's Citadel); "spend
mana of any type / as though it were any color" → `ramp` (Vizier, Fist of Suns);
a card that makes a **`land token`** → `ramp` (the regex requires the phrase *land
token* directly, so a creature token whose ability merely mentions "land" — Gysahl
Greens, Fat Chocobo — isn't mis-tagged); and a card that turns lands into **"every/
all/each basic land type"** → `mana` (rainbow fixing: Overlord of the Hauntwoods'
Everywhere token, Energybending) — so these surface on ramp/value in `suggest` /
`suggest-homes` / `cuts` instead of hiding under `tokens`. **The residual is now
mostly closed for detectable fixers:** a card whose fixing value SCALES with the
target deck's color count used to mis-grade as *role-player* when it was really
KEY, so `suggest-homes` now applies a **color-count-aware fixer overlay**
(`_is_color_fixer` + `_fixer_rate` + `_fixer_boost`, guarded by `check_suggest`
anchors 6 and 15) — a rainbow fixer reads **KEY in a 4+-color deck / role-player in a
3-color one** (Overlord → decks 17/21a, previously role-player/tangential). The
remaining residual is only a fixer whose value scales with color count but whose text
lacks an explicit any-color / basic-land-type cue (so `_is_color_fixer` can't see it)
— grade those from full text (why the shortlists print "grade from text").

**2026-08, the same invisibility one theme over (Gilgamesh, Master-at-Arms):** his text
digs six cards for "Equipment cards" — an equipment-MATTERS payoff — but because he never
equips, attaches or enters as Equipment, the tagger gave him `Human; Samurai; selection`
and no equipment theme. `suggest-homes` therefore ranked him tangential everywhere and
never surfaced deck 39 (Starforge, 13 Equipment), his objectively best home; the fit was
found only by a human asking "what does this card LOOK FOR" and counting it in the deck
(13 Equipment → ~1.3 hits per dig, twice per turn cycle). The rule generalizes K-03's
residual from fixers to any card whose value keys a card TYPE its own type line and
keywords don't carry.


## [K-04] The fixer overlay recommended cutting the BETTER fixer, and it took three separate blind spots t

**The fixer overlay recommended cutting the BETTER fixer, and it took three separate
blind spots to do it.** `suggest-homes "Guy in the Chair"` ({2}{G}, `{T}: Add one mana
of any color`) rated it **KEY at fit 70 for deck 13** and proposed cutting **Prismatic
Undercurrents**; for deck 17 it proposed cutting **Bloom Tender**. Both incumbents are
strictly better fixing than the card being added. Every gate was green throughout,
because each piece was individually correct.
(1) **A TAG GATE made the predicate a hostage of the keyword map.** `_is_color_fixer`
required `ctags & {ramp, mana}`. Bloom Tender (`{T}: For each color among permanents
you control, add one mana of that color`) and Prismatic Undercurrents (fetch X basics,
X = your colour count) both key off **Vivid** — which sits in `keyword_baseline.txt` as
acknowledged-but-unindexed and therefore tags `vivid`, matching nothing. So the two
best fixers on the roster read `is_fixer=False` while a mediocre dork read True. The
fix reads TEXT ONLY; the strictness the tag was standing in for now lives in requiring
**mana / land-type context**, so "protection from the color of your choice" still fails.
The general lesson: *a predicate gated on a derived tag inherits every hole in the
tagger* — and `keyword_baseline.txt` is a list of known holes.
(2) **The boost read only the deck's colour count, never what the fixer BUYS.**
Overlord of the Hauntwoods (a permanent land token with every basic land type) and Guy
in the Chair collected the identical +16 and the identical automatic KEY. `_fixer_rate`
splits **BROAD** (several colours at once, a mass grant, or colour-agnostic spending
permission — full value at any cost) from a **SINGLE** any-colour source (discounted by
mana cost, floored, never zero), and the KEY promotion is gated on `_FIXER_KEY_RATE`.
Guy in the Chair drops to role-player; Bloom Tender / Prismatic Undercurrents / Vizier /
Enduring Vitality all rate 1.0 and read KEY.
(3) **`_weakest_cut` was computed BLIND to the card being added** — the caller asked
only "what is this deck's weakest card". The keep-score is theme-fit + role credit and
NEITHER has a fixing term, so a fixer (few tags, no classified role) sorts to the TOP
of the cut list in exactly the multi-colour decks that need it. It now takes
`add_is_fixer` and excludes incumbent fixers when the add is one: swapping fixing for
fixing is a wash, and the ranking cannot see which is better. Deliberately NOT a
general same-role exclusion — removal and card advantage already reach the keep-score
through `_role_credit`, so excluding those would double-count. Fixing is the resource
the score is blind to, which is why it needs the guard.
**Two process notes worth keeping.** The roster-wide before/after diff (CLAUDE.md's
own rule for pattern edits) was load-bearing *twice*: the first sweep silently dropped
**38 real fixers** by omitting `any one color` / `any of the exiled card's colors`, and
it added **190** by counting a **Treasure token's parenthetical REMINDER text** ("It's
an artifact with `{T}, Sacrifice this token: Add one mana of any color.`") — which would
have made ~150 pool cards read as manabase fixers, the saturation failure again. Reusing
`_REMINDER_RE` fixes the second; Chromatic Sphere states the same ability as REAL text
and correctly survives. Net after both corrections: 304 → 377 recognised fixers, and
`check_all` output is byte-identical (the overlay is scoped to `suggest-homes`). And
**anchor 6 had to be rewritten, not extended** — it asserted that rainbow text with no
fixing tag must NOT qualify, using *Overlord's own ability* as the negative example. The
anchor was pinning the bug. When a gate blocks a fix, check whether it encodes the
intent or merely the old implementation.


## [K-05] `tag_synergies.py` text-tags LIFE AS A COST (`pay life`) — an entire archetype the tag model cou

**`tag_synergies.py` text-tags LIFE AS A COST (`pay life`) — an entire archetype the
tag model could not see.** 351 pool cards (2.2%) spend YOUR life for an effect and none
carried a tag for it, so deck 42's whole thesis was invisible: Dark Confidant, the most
on-thesis card available for an Orzhov life-as-currency deck, read `tangential` in
`suggest-homes` on a shared creature type. Scoped to YOU losing life — "each opponent
loses 2 life" is a DRAIN effect, the opposite card — with a payoff side ("whenever you
lose life", "if you've lost life") the way `lifegain` also tags cards that only CARE.
At 2.2% it reads as a SPECIFIC theme, which is the point: deck 42 now reads KEY.


## [K-06] `tag_synergies.py` text-tags HEIST (`heist`) — casting cards you don't own

**`tag_synergies.py` text-tags HEIST (`heist`) — casting cards you don't own.** 82 pool
cards (0.52%), so it reads as maximally SPECIFIC to the idf model: right for a build-around
and well clear of the 4-card floor that got a `clone` tag rejected. Before it existed, the
spine of a theft deck was invisible — Dream Harvest, Outrageous Robbery, Kotis, Laughing
Jasper Flint and Rakdos, the Muscle all carried a blank or near-blank Synergies cell.
**CHECK `MECHANIC_RULES` FOR THE NAME BEFORE ADDING A THEME.** The first draft was called
`theft` — which was already taken by the "gain control of" rule (Act of Treason, Agent of
Treachery, stealing a permanent already on the battlefield). Reusing the name silently
UNIONED the two: 93 gain-control cards merged in, taking the theme from 81 to 174 cards and
destroying exactly the specificity that makes an idf theme useful — **and `check_all` stayed
green throughout, because a tag collision breaks no invariant.** The two effects are
mechanically different and a deck built on one is not helped by the other, so they stay
separate tags (`heist` = cast their card, `theft` = gain control of their permanent).
Matching needs TWO parts with a BACKWARD PROXIMITY window, because the cast clause and the
opponent's zone usually sit in DIFFERENT SENTENCES ("…exiles the top card of their library.
You may cast it") — a same-sentence regex structurally cannot see the commonest templating.
Both halves are required so the large self-exile families (impulse, foretell, adventure,
plot) stay out. Four pattern bugs surfaced while building it, every one found by reading
real cards rather than testing the regex against strings written to match it: `(?:cast|play)`
without `\b` matched the `play` inside "each PLAYer … from their graveyard" (13 graveyard-HATE
cards tagged as heists); `(?:an?|each|that )?` carried a trailing space on `that ` but not
`each`, so "from EACH opponent's graveyard" never matched; the zone pattern assumed one word
order and missed "from THE TOP OF target player's library"; and the opponent-subject branch
let its gap cross a comma, so "if an opponent lost life this turn, exile the top two cards of
YOUR library" read as a heist. All three patterns are registered with `check_patterns.py`.


## [K-07] `tag_synergies.py` text-tags SELF-EXILE CASTING (`exile cast`) — the sibling theme to `heist`

**`tag_synergies.py` text-tags SELF-EXILE CASTING (`exile cast`) — the sibling theme to
`heist`.** `heist` is deliberately narrow (cast a card that was THEIRS), and that
narrowness left a real archetype untagged: the impulse / Warp / Plot / Foretell / Adventure
family casts from exile too, and the payoffs ("whenever you cast a spell from exile",
"spells you cast from exile cost {1} less", "cast a spell from anywhere other than your
hand") reward BOTH halves. 266 pool cards, 1.68% — specific by the idf model, and it is
what makes decks 45/45a gradeable as a single archetype rather than a pile of unrelated
exile cards. `is_exile_cast_text(type_line, text)` treats an **Adventure type line** as an
automatic enabler (the mechanic IS cast-from-exile, and no oracle phrasing states it), then
matches `_EXILE_CAST_ENABLE` (the keyword family) or `_EXILE_CAST_PAYOFF`. Kept SEPARATE
from `heist` on purpose — the two only look alike; a deck built on casting your own exiled
cards gets nothing from an opponent's graveyard, which is exactly the mistake the
`theft`/`heist` collision taught.


## [K-08] `keyword_frequencies()` counts DISTINCT CARDS, not rows

**`keyword_frequencies()` counts DISTINCT CARDS, not rows.** It backs
`is_noise_keyword`'s one-card-in-the-corpus test, and the mana file stores a DFC under its
full `Front // Back` name while other tables key the front — so a two-faced card could
contribute two rows and clear the "carried by exactly one card" floor without a second
card existing. "Goblin Formula", a genuinely card-unique flavor keyword, escaped the noise
filter that way. Front-names are collapsed into a set before counting.


## [K-09] Three phrases where `tags_for` and `classify_roles` disagreed on the SAME text

**Three phrases where `tags_for` and `classify_roles` disagreed on the SAME text**, each
leaving a card with a completely blank Synergies cell and therefore invisible to every
tag-based recommendation. All three are ALIGNMENT fixes, not new concepts: `draw cards
equal to` → `card draw` (The Ten Rings sat in a deck untagged), `gain(s) life equal to`
→ `lifegain` **and** the Lifegain ROLE (Exsanguinate read no roles at all; 68 pool
cards), and `costs {N} less` → `cost-reduction`, which already existed on 167 pool cards
but only ever arrived via the KEYWORD map (affinity/delve/warp/sneak/plot), so a card
that plainly SAYS it costs less had nothing. Pool blanks 417 → 384. **Deliberately NOT
fixed:** a `clone` tag for the four remaining "becomes a copy of" cards — that would be
a new theme for four cards rather than an alignment. The residual 384 is a long tail of
genuinely un-themeable effects (Oust, Exploration, Wish).


### The first instance ON A GRADED AXIS, 2026-08-19 (BS6-10)

The three phrases above cost a card its **Synergies cell** — bad, but the failure is visible:
a blank cell shows up in the tagger's own coverage counts. The disagreement is worse when it
runs the other way, because then nothing is blank and nothing looks wrong.

**Dead Weight** is the worked case. `tag_synergies` tags it `removal` — correctly, off
`Enchanted creature gets -2/-2` — while `classify_roles` returned an EMPTY set, because
`_ROLE_PATTERNS` had no removal-Aura templating (G-67). So the card was simultaneously a
removal card to the tag model and a roleless card to the role model, and it was the ROLE
model that feeds `role_tally` → the interaction figure → `tier_band`. Nothing was blank;
`check_themes` was green; `check_roles` was green (the card is unowned, and that radar is
roster-scoped). The disagreement was only visible by asking the two models the same question
and comparing.

**That comparison is cheap and worth re-running when either model changes.** A sweep for
"tagged `removal` but no `Removal (spot)`/`Sweeper`/`Counter` role" returns **388** pool cards
after the BS6-10 fix — of which **250 are deathtouch bodies**, where the divergence is
correct: the tagger is making a claim about a BODY, not about spot removal. That leaves **138
to read**. Do not treat the raw count as a defect total; subtract the known-legitimate class
first, then read what is left, the way the zero-role backlog is read.

**And note why this sweep is the tractable form of the "scan the pool" idea.** A pool-wide
ZERO-ROLE scan is what `check_roles._roster_cards` deliberately refuses — 5,368 nonland pool
cards score no role, which is 33% of the pool and unreadable as a worklist. The DISAGREEMENT
between two models is two orders of magnitude smaller and is what actually surfaced Dead
Weight. If a pool-scoped radar is ever built, build it on disagreement, not on zero.

The pool-blank residual stands at **380** and is still the long tail the rule describes
(Oust, Exploration, Wish). A new theme for four cards is still not the fix.

### It is a STANDING GATE now, not a measurement someone ran once (2026-08-19)

The comparison above was run by hand to find Dead Weight. `check_roles.py --tags` makes it
permanent: a pool-scoped sweep for cards the tagger calls `removal` from their TEXT while
`classify_roles` scores no interaction role, baselined at 138, folded into `check_all` as
a soft warning, with `--update-tag-baseline`, `--max-new` and the G-69 delta report.

**Two design choices are the whole reason it is readable.**

First, it is scoped by CONSTRUCTION rather than by an allowlist. It reads the tagger's own
`MECHANIC_RULES` predicates live — never a copy, because comparing a model against a stale
imitation of itself is precisely the drift this sweep exists to detect — and the KEYWORD
path is excluded because `deathtouch`/`fight` map to `removal` through `KEYWORD_THEMES`,
a different table this never touches. That exclusion is **250 of the 388** raw
disagreements; an allowlist would have had to enumerate them and would have rotted.

Second, it asks the NARROW question. The obvious design — a pool-scoped zero-role radar,
which is what the broad scan originally proposed — was measured and rejected:
`check_roles._roster_cards` already refuses pool scope in its docstring, and the numbers
back it. **5,368 nonland pool cards score no role, 33% of the pool.** The disagreement set
is 138. Build a radar on disagreement, not on zero.

Watched failing at introduction: removing the pattern that fixed BS6-10 brings back 16
disagreements, Dead Weight among them.

### BS8-31 (2026-09-02): the tag rules read the card, not what it describes

Five themes deck centrality cares about carried measured false positives: `sacrifice`
609 of 2,117 (29%) from reminder or quoted text — every Blood/Clue/Mutagen maker, every
blitz reminder and all 125 Sagas' "(… Sacrifice after III.)" — which moved 29 decks'
central themes (deck 71 5→0, 74a 18→6); `ramp` 196 of 477 (41%) via the keyword map
(`landfall` is a payoff, `convoke` a discount); `reanimator` 36% false plus 60 real
reanimators missed for lacking the word "creature"; `removal` 15.6% cue-less (graveyard
hate, self-blink, -N/-0); `spellslinger` missing the "noncreature spell" templating
(212 cards). Fixed with the same guards the role classifier grew at BS8-27/30: a
`_clean_text` that strips reminder AND quoted text before the `sacrifice` and `removal`
rules, a one-clause `reanimator`, `ramp` dropped from the two keyword mappings, and the
noncreature form. Pool (re-derived via `build_pool --all`): sacrifice 2117→1551, ramp
477→298, reanimator 543→472, spellslinger 509→620, removal 1689→1578; 1,286 pool rows
change a tag. **The LIBRARY keeps its stale tags**: `tag_synergies --merge` only ADDS
(it cannot tell a hand-curated tag from a rule-added one), so an owned Saga still carries
`sacrifice` in card-library.csv until a prune mode exists — a follow-on, not a fix here.


**CLOSED 2026-09-08 (BS9-01), and NOT by the prune mode the paragraph above predicted.**
The library's stale tags were never the live defect — *which store the MODEL reads* was.
`deck.load_card_meta` iterated `(card-library.csv, card-pool.csv)` with a first-wins skip,
so for every OWNED card it returned the UNCORRECTED library row: exactly the cards BS8-31
had corrected. Measured: **219 of 2,576 shared cards disagreed** (`sacrifice` on 131 — every
Saga — `ramp` 39, `reanimator` 32, `removal` 16) and **105 of 113 roster decks ran at least
one**, feeding theme fit, centrality, `suggest`, `suggest-homes`, `cuts`' fit term, `similar`
and the wishlist idf a tag set the project had already fixed and stored elsewhere.

Nothing could see it, and the reason is instructive: `check_roles --tags` sweeps the POOL, so
it compared the corrected store with itself; `check_themes` is MISSING-only, so an EXTRA
stale tag is invisible to it by construction; and `check_agreement`'s `_agree_weakest_cut`
takes `load_card_meta()` as its shared INPUT, so both of its implementations inherited the
same wrong tags and agreed perfectly. A divergence that exists only BETWEEN a model and its
store is exactly the shape `check_agreement` was built for, and it had no such pair.

The fix is precedence, not a prune: **Synergies are POOL-first, colours stay library-first**
(the finding was about tags; re-sourcing identity is a separate, wider change), and a BLANK
pool cell never overrides, so the pool's ~340 blanks cannot empty a library row. The library
still carries its stale tags — it is the inventory, not the tag store — and that is now
harmless rather than a follow-on.

Roster diff: 483 list-level tag changes = 225 real set changes + 258 pure re-orderings;
**0 of 113 tier floors moved** (the K-14 test — `tier_band` grades on `role_tally`, which
reads TEXT, so tags cannot reach it); central-theme set moved on 36 decks; `cuts` top-3
changed on 27. Two tags are dropped that the tagger cannot emit — `fear` on Wraith, Vicious
Vigilante and `undying` on Shadow of the Goblin — and BOTH are Scryfall ability-NAME
artefacts, the K-01 shape (Wraith's ability is *named* "Fear Gas"; its text is "can't be
blocked"), so dropping them is a correction rather than the loss of a hand-curated tag.
Held by `check_agreement._agree_synergy_store`, mutation-proven in `tests/test_gates_fire.py`.

**The first measurement of that roster diff was wrong and reported a clean zero on all three
axes** — every accessor signature was off (`rank_cut_candidates` takes a deck record,
`tier_band` a vector, `_central_themes` theme weights), so all 113 decks fell into `except`.
G-01's shape exactly. The rerun asserts >100 decks produced a real ranking before reporting.

**BS11-41 (2026-10-02) — the pool-first fix reached the MODEL and missed two READERS.**
BS9-01 flipped `load_card_meta` to pool-first, but `card.py` (the surface G-01 mandates
before grading a card) and the gallery's synergy chips still printed the LIBRARY cell, so the
card you inspected showed the stale tags while the recommenders scored the corrected ones.
Both now read pool-first (`card.synergy_cell`, `build_gallery.load_pool_tags`, the latter
registered in `check_dfc`'s aliased loaders since it keys pool names). Wiring a TENTH
`check_agreement` pair (`_agree_card_synergies`) to hold `card.py` against `load_card_meta`
immediately exposed a gap in the model itself: a library row stored under a DFC's FRONT name
never picked up the pool row keyed `Front // Back`, so 10 cards across 8 decks (14, 34, 45,
51, 52, 54, 55, 62) still fed the stale library tags. `load_card_meta` now applies a second
front-name pass — only where no exact pool row exists, per G-63's never-in-pass rule. The
gallery search also gained `tag:<name>` as an EXACT token match, so a chip for `tokens` no
longer matched every `token`-substring card.

## [K-10] `tag_synergies.py` also text-tags MECHANICAL-SYNERGY payoffs the keyword map missed (tagging-mis

**`tag_synergies.py` also text-tags MECHANICAL-SYNERGY payoffs the keyword map missed
(tagging-misreads fix)** — the class of fit the tag model was blind to because it saw a
card's own keywords/subtypes but not what its TEXT rewards: **`toughness matters`**
("assigns/deals combat damage equal to its toughness", Doran-style — Bark of Doran +
Kingpin, so a toughness-swap payoff isn't a bare `equipment/pump` body); **`noncombat
damage`** (the literal phrase — Hawkeye/Ojer Axonil amplifiers + the "whenever a source
deals noncombat damage" draw engine — PLUS a repeatable **pinger**: a PERMANENT, not a
one-shot instant/sorcery burn spell, whose ability deals damage to a player / any target
/ each opponent, so a ping-ENGINE deck reaches critical mass on the theme while a couple
of burn SPELLS can't fake it into any aggressive deck; combat-damage triggers excluded);
**`spell copy`** (Pyromancer's Goggles); and a
**tribal-matters PAYOFF** tag — a lord/tutor gets the creature TYPE it rewards even when
it isn't that type itself ("Dinosaurs you control" / "search for a Dinosaur card" →
`Dinosaur`, so Huatli reads KEY in a Dino deck, not role-player). The tribal scan runs on
ORIGINAL-case text (MTG capitalizes real tribes but lower-cases generic "creatures/lands",
a strong natural filter) with a `_NON_TRIBE_WORDS` denylist for sentence-initial capitals.
**These sub-themes surface even as a SECONDARY payoff:** they'd otherwise sit below the
25%-of-top-theme centrality cutoff in a deck with a dominant theme (toughness-swap with
only Kingpin+Bark; noncombat-damage with 2 cards under a heavy Wizard theme), so
`_central_themes` admits the curated `_MECHANIC_SUBTHEMES` set (`toughness matters` /
`noncombat damage` / `spell copy`) at a **flat floor of 2** — the specific-effect analog
of the `#: protect:` signature rescue (a real 2-card payoff sub-synergy reads central,
while a GENERIC theme at the same low weight STAYS gated behind the 25% cutoff, so the
relaxation can't fake a generic overlap into a home; guarded by `check_suggest` anchor 12).
So Bark → 20a/20b and Hawkeye → the ping decks now auto-surface. A tribal payoff clears
the plain cutoff easily (a Dino deck runs ~19 Dinosaurs). After editing these
patterns, regenerate BOTH derived tag stores: `tag_synergies.py --merge` for the
LIBRARY, and **`build_pool.py --all` for the pool** — which re-derives every pool row's
`Synergies` through the same `tags_for()`. Do NOT point `tag_synergies.py` (or
`enrich.py`) at `card-pool.csv`: both write through `lib.write_rows`, which emits only
the canonical 8 LIBRARY columns, so it silently dropped the pool's `Rarity` /
`Legalities` / `Released` and broke every format filter, rotation flag and wildcard
price (audit F-02). Both now refuse a non-library target up front
(`lib.csv_schema_error`), and `check_all` fails if a derived file loses its own
columns. Skip the pool rebuild and UNOWNED craft candidates read stale pool tags.


## [K-11] A few genuinely text-less vanilla creatures trip validate's blank-Card-Text warning (expected, n

A few genuinely text-less vanilla creatures trip validate's blank-Card-Text
warning (expected, not an error).

**2026-08 update — the inspection surfaces now say so.** `card.py` and `deck.py text`
printed "(no oracle text on file — enrich/build the pool)" for a blank-text row, which
is WRONG advice for a vanilla: it sent a session to Scryfall to re-learn that
Quakestrider Ceratops is a 12/8 with no abilities (Tyrox, Saurid Tyrant and Terrian,
World Tyrant likewise — DFT prints several legendary vanillas). A row that RESOLVED
(a real type line from the pool/library) with blank text now prints "(no rules text —
a vanilla creature (K-11), not a data gap)"; only a card with no resolved row at all
still directs you to enrich/build. The distinction is computed from the row, not
guessed: enrichment fills Type and Card Text together, so a populated type line with
empty text is the vanilla signature.


## [K-12] The functional-role breakdown (`deck.py stats`) and castability lint (`deck.py mana` / `check`) 

The **functional-role** breakdown (`deck.py stats`) and **castability lint**
(`deck.py mana` / `check`) are heuristic. Roles are matched from oracle text, so
modal cards land in several buckets and single-draw cantrips are deliberately
*not* counted as card advantage. Because regex matching inevitably misses
phrasings and silently *under*-counts, `stats` and `tier` run a **coverage
self-audit** (`role_coverage_flags`, F15): a broad lexical net flags any card
whose text reads like interaction / card advantage the classifier *didn't* tag,
printing a "⚠ Possible UNDER-COUNT — verify" list so a miss is explicit, never
silent. It only prompts a human read; it never changes a count. **That net is now
built as a strict SUPERSET of the precise patterns** (`_INT_CUE_PATS` /
`_CA_CUE_PATS` union the compiled role regexes in), because a phrasing used to be
missable by BOTH — Repulsive Mutation's "counter up to one target spell unless…"
was too narrow for the Counter pattern *and* absent from the net, so the
under-read was invisible to the audit that exists to catch under-reads.
**A hands-on session found the under-count was much larger than "a residual":**
three cards that unambiguously interact scored ZERO roles, and one deck read
interaction 3 against a hand count of 7. All are fixed and unit-tested — removal
now matches a permanent-type LIST (`destroy target artifact or enchantment`,
`destroy target artifact, enchantment, or creature with flying` — previously
unmatched by the hand-kept alternation), a counter accepts `up to N target`,
library-TUCK removal counts (`shuffle … target creature … into their owners'
libraries` — Floodpits Drowner leaves the battlefield, so it IS an answer), and
card advantage covers `five` / `half X`. Conversely a **LOOT** (`draw N, then
discard N`) is no longer card advantage: it's card-neutral, the same reason a
single-draw cantrip is excluded. Roster impact when this landed: 26 of 56 decks
gained interaction, 2 lost card advantage (both Kiora), 6 metrics floors moved
B→A. **When editing these patterns, run a roster-wide before/after diff** — a
bare `{0,2}` inside an `rf"…"` regex silently compiles to the literal `(0, 2)`,
and only that diff caught it (46 decks had lost all "destroy target creature").
**`check_patterns.py` now catches this class mechanically** (a hard `check_all` gate):
every card-text pattern must match ≥1 pool card, and no pattern source may hold a
tuple repr. Run the diff anyway for anything that changes a COUNT — the gate proves a
pattern is alive, not that it matches the right cards.
**A SECOND sweep, driven by reading the audit's own output, was larger still** —
proof the coverage list is worth actually working through rather than glancing at.
The big one: the bounce pattern spelled `(?:owner|their) hand`, which requires the
literal text "owner hand", while MTG writes "to its **owner's** hand" — so EVERY
unconditional bounce spell in the collection scored zero roles for the entire life
of the pattern (note `owner'?s?`; this is the same class of typo as the `{0,2}`
one). Six more templatings were missing: EDICT (`target opponent sacrifices a
creature of their choice` — it answers hexproof), X-damage removal (the fixed
patterns all demand a DIGIT), the Aura form of the library tuck, mass edict (`each
player sacrifices all other creatures`) → Sweeper, a REPEATABLE upkeep draw →
Card advantage (the cantrip exclusion is about ONE-SHOT single draws; Phyrexian
Arena accrues every turn), and fixed damage to each opponent → Burn/drain. Roster
impact: 34 of 58 decks moved, all upward — interaction 415→464, card advantage
104→112, unclassified 174→157, under-read 48→10. Deck 22 re-graded C→B on it, and
ten more decks had stale figures in their `#: tier:` prose corrected.
**A THIRD under-count sat in the CARD-ADVANTAGE half, and it is the one case so far
that NO uncertainty channel could reach.** The repeatable-draw rule above was added as
a single pattern keyed on the literal word **`upkeep`** — but repeatability comes in
two templatings, and that pattern read only one. A **PHASE** trigger recurs every turn
and Magic writes it on the end step, the draw step and combat as readily as the upkeep
(Haliya, Guided by Light draws at the beginning of your END STEP); and a **`WHENEVER`**
trigger recurs by construction (Exemplar of Light draws every turn it gets a counter).
Neither matched the precise pattern NOR the broad `_CA_CUES` net — the "missable by
BOTH" failure the superset property exists to prevent — so deck 46 reported card
advantage 1 against a real 3. **The reason it was invisible is worth keeping:** both
cards DID match a role (Payoff, Lifegain), so `unclassified` — which by definition only
names cards matching NOTHING — could never reach them, and `under_read` fires per-axis
but is driven by the same cue net that missed them. A card sorted into the *wrong*
bucket is therefore harder to detect than one sorted into no bucket at all. Found by
hand-counting a deck's draws while drafting it, not by any gate.
**The fix is a DISCRIMINATION problem, not a widening one, and the roster diff is what
proved it.** A naive `whenever .* draw a card` took the pool from 777 card-advantage
cards to 1200 — and **45 of those were the exact inverse of the role**: `Whenever you
draw a card, <effect>` (Chasm Skulker, Orcish Bowmasters, Queza) puts the draw in the
CONDITION, so the card CARES about drawing and does not draw. Scoring a draw-PAYOFF as
a draw is backwards, and it is the same shape as the `theft`/`heist` tag collision.
Magic templates a trigger as `Whenever <condition>, <effect>`, so requiring the draw to
fall AFTER the comma separates them; final count 1163. **`When` vs `Whenever` is the
other load-bearing distinction** — "When this creature enters, draw a card" is a
one-shot ETB cantrip (Inspiring Overseer) and stays excluded, which is the cantrip rule
this pattern implements rather than an oversight. Roster impact: 38 of 64 decks moved,
**all upward**, median card advantage 1→2.5 (not saturated — 5 decks still read 0 and
the max is 12); three metrics floors moved (38 and 38a C→B, 42a B→A); no deck landed
≥2 bands off its claimed letter; and **15 decks had a stale card-advantage figure in
`#: tier:` prose**, every one an under-statement. Note 42a now sits one band BELOW its
floor by deliberate choice, which the guard permits and does not nag about.
The coverage net also **strips parenthetical REMINDER text** before matching, because
Ward's reminder ends "…counter it unless that player pays {2}" and was reporting every
warded creature as a missed interaction piece. A FALSE cue is the expensive kind of
error here — the list exists to be read card-by-card — and the strip cannot create a
blind spot, since the net contains the precise patterns and the flag only fires when
NO role was tagged.
The interaction / card-advantage counts are computed by ONE canonical
`role_tally` (F13) — quantity-weighted, a card counted once per axis, basics and
nonbasic lands skipped — that `stats`, `audit`, and the `quality`/`tier` vectors
all route through, so the number you eyeball in `stats` is the number the tier
floor grades on (three separate counters used to disagree by ±1). It also returns
**`protection`** (see below). The lint reads the deck's `#: colors:` header,
so a stale or intentionally-narrow header flags cards as off-color — a header
narrower than the deck's real card pool reads as multicolor strays. Fixing a stale
header to the deck's real castable colors clears the false positives (e.g. deck
`13` was corrected `GR`→`GWBR`). Treat a flag as signal to review, not a hard
failure — it doesn't gate `check_all.py`.
An identity stray now says WHICH KIND it is, in three cases: `(hybrid — paid
on-color)`, `(off-color ability)`, or `(cost unknown — run deck.py mana …)`. The third
exists because **`check` deliberately passes an EMPTY mana dict to stay offline**, and
with no cost to read nothing can be shown to be hybrid-explained — so `check` would
otherwise assert "off-color ability" for a card it cannot classify (false for deck 3's
two R/W hybrids). It still COUNTS an unknown as actionable, so the offline path
over-reports rather than silently clearing a deck; only the claim is softened to match
the evidence. Run `deck.py mana` (which loads real costs) for the definitive read.

### CONNIVE is an unread keyword, and a flat metric after a tune is not proof (2026-08)

Deck 52 took a **ten-swap** tuning pass aimed squarely at card advantage. The metric read
**3 before and 3 after.**

The axis had genuinely moved. `classify_roles` returns `['Payoff / engine', 'Recursion']`
for **Baron Helmut Zemo**, whose only repeatable ability is *"whenever you cast a black
spell from your hand, Baron Helmut Zemo **connives**"* — in a mono-black list that is a
draw-and-discard every single turn. **Funeral Room // Awakening Hall** and **Susur Secundi,
Void Altar** classify the same way for the same reason: their card draw is behind a keyword
or a stationed ability the pattern set does not read.

**The failure mode this creates is a bad decision, not a bad number.** Seeing card advantage
unmoved after a tune, the natural next move is to spend more slots on the same axis — in a
deck that had already fixed it, and whose real constraint had by then become the curve
(2.86 → 3.31 avg MV across the same ten swaps). Adding an eleventh card would have made the
deck worse while chasing a metric that was wrong.

Recorded in the deck's own `#: tier:` prose so the next reader does not repeat it. **When a
targeted tune leaves its target axis flat, check whether the adds are classified before
concluding the tune failed.** Fixing this means teaching `_ROLE_PATTERNS` the keyword —
`connive` is a draw-then-discard, so it belongs in card advantage alongside the explicit
"draw a card" texts.

### CONNIVE is an unread keyword here

Baron Helmut Zemo connives on every black spell and classifies as Payoff/Recursion, so
deck 52's card advantage stayed at 3 across a ten-swap pass that genuinely moved the axis.
A FLAT metric after a tune is not proof the tune failed.

### 2026-09-04 — the count flattens repeatable and one-shot, and a 1-3 SCALE was declined

`role_tally` returned **6** for a card-advantage set holding one repeating engine, one
net-+1 planeswalker activation and four one-shots. The USER caught it; no tool did.
`count_conf` (G-48) annotates CLASSIFICATION uncertainty, never quality dispersion inside
the count. Two deck-57 tuning decisions leaned on the integer first.

**The proposal was a 1-3 "limited / versatile" scale for the role buckets. Declined, four
reasons in order of weight:**

1. It changes the UNITS of the only two terms `tier_band` reads — not a new term, the
   existing ones rescaled. `TIER_FLOOR_REQ` would need re-deriving (it already was,
   BS8-06), and **110 of 117 deck files cite interaction/card-advantage figures in
   `#: tier:` prose**; every one goes stale in a single commit.
2. The classifier is the weak link, not the granularity: **560 of 1882 roster cards (30%)
   score ZERO roles**. Precision on top of that grades confidence that is not there.
3. "Versatile / strong" is exactly the fuzzy judgment this repo keeps as a FLAG rather
   than a score (G-09's `⚠ scales w/`, G-25's protection axis, G-41's cost-as-upside).
4. The failure was ONE structural distinction, not a missing scale.

**Built instead: `card_advantage_split`, the G-81 pattern.** An orthogonal REPORT-ONLY
split rendered beside the count — `card advantage 6 (4 repeatable, 2 one-shot)` — with the
bare int still feeding `tier_band`. Repeatable = a permanent supplying it through a
recurring trigger or an activated ability (K-14's argument: an activated ability is
repeatable by construction); one-shot = an instant/sorcery or a single ETB.

Note the automated split is MORE generous than a hand read: on deck 57 it calls Ral and
Ghost-Spider repeatable (loyalty and a counter-sink genuinely are, in principle) where a
human counting "engines" would say only Charred Foyer. Read it as a structural split, not
a power judgment — which is the whole point of not building the scale.

### 2026-09-26 — a one-sided sweeper scores no role

Soul Immolation ("deals X damage to each opponent and each creature they control") scores
ZERO roles, so deck 30's interaction reads 7 — exactly the A-floor minimum — against a
real 8, and every cut decision in that tune had to treat the deck as having no slack.
Probed: the miss is the COMBINED target list — "damage to each creature they control"
scores Sweeper alone, but "to each opponent and each creature …" scores nothing (and with
"your opponents control" scores only Burn / drain). Same
pass: Cheering Crowd ("that player may put a +1/+1 counter on this creature. If they do,
they add {C} for each counter on it") was acknowledged into `role_baseline.txt` as
zero-role — a conditional mana ability the Ramp patterns do not read. Both are G-67
PATTERN holes, not taxonomy holes; measure the roster before widening either.

### 2026-10-01 — the one-sided sweep closed (Cheering Crowd still open)

Two `Sweeper` patterns: "deals N/X damage to (each opponent | target player/opponent |
that player) and [N damage to] each creature [and planeswalker] (they | that player |
target player | your opponents) control(s)", and the scalable "deals damage to each
creature your opponents control equal to …" (Call Forth the Tempest).

**15 pool cards, all real one-sided sweeps** on a full-text read: Soul Immolation,
Tectonic Hazard, End the Festivities, Goblin Chainwhirler, Dagger Caster, Radiating
Lightning, The Fall of Kroog, Chandra's Flame Wave, Call Forth the Tempest, Sarkhan's
Unsealing, Ashling Flame Dancer, Urabrask // The Great Work, Sarkhan Dragonsoul and the
two Chandra ultimates. The 1-damage members count because the symmetric pattern already
counts a 1-damage sweep — the family rule, not a new one.

Deliberately OUT: Homing Lightning ("each other creature WITH THE SAME NAME" — spot
removal; the owner clause excludes it) and Balefire Dragon ("deals that much damage to
each creature that player controls" on combat damage — an attack trigger, not an answer
you can cast). Both are pinned as negatives.

Roster: interaction **+1 in decks 30 (7→8) and 56a (5→6)**, **0 tier floors moved**,
card advantage unchanged. `cuts`' #1 changed in one deck (56a, where Soul Immolation had
been the top cut candidate as a zero-role card). The suite's roster figure sweep caught
56a's `#: tier:` prose quoting interaction 5 — G-67's "run the SUITE" rule doing its job —
and both decks' prose was re-grounded in the same change. Cheering Crowd's conditional
mana ability is untouched: a separate pattern hole, not this family.

**2026-10-07 — steal Auras and copy effects.** The steal block's own comment called
Duskmourn's Domination's "You control enchanted creature" a Control-Magic steal, yet no pattern
read the templating: Control Magic, Confiscate, Lay Claim, In Bolas's Clutches, Kitnap, Enthralling
Hold, Grafted Identity and Coerced to Kill scored no interaction (found tuning deck 32). The pattern
is anchored to a sentence start and closed by its full stop, because Mishra's Domination ("As long
as you control enchanted creature, it gets +2/+2") is a buff and was the one false positive of the
unanchored form — 10 matches, 0 false. COPY effects ("a token that's a copy of target/each/that…",
"enter as a copy of", "becomes a copy of") joined `Payoff / engine` on the doubler argument — a
card worth what the rest of the deck is; a bare "a copy of it" (self-recursion) is excluded. ~130
pool cards; Payoff is not a `tier_band` term. Roster: 44 decks' payoff counts moved, `cuts` top-3
changed in 10, #1 in 2. Role coverage 1,507 → 1,540 of 1,991 roster cards.

**2026-10-09 — two Card-advantage holes, both found by a hand count during the deck-34 tune.**
(1) The cast-from-the-top pattern allowed three words between `cast`/`play` and `spells`, so a
TYPED or COMPOUND permission fell outside it — Traveling Chocobo ("play lands and cast Bird
spells"), Madame Web ("Spider spells and noncreature spells"), Mystic Forge, Sigarda — while
Vizier's "creature spells" matched: a family disagreement (G-67). Widened to five; exactly those
4 pool cards newly match. (2) A Saga chapter line that draws on TWO OR MORE chapters ("III, IV —
Draw a card", Old Fat Spider Can't See Me) matched nothing; a line-anchored chapter-list pattern
now counts it, excluding a single-chapter draw (a one-shot cantrip — Leaves from the Vine) and a
rummage chapter ("you may discard a card. If you do, draw", Summon: G.F. Ifrit), while the loot
rule already removes a draw-then-discard chapter (The Modern Age). 6 pool cards match, 4 real.
Roster diff: **14 decks' card advantage +1 or +2, interaction unchanged, 0 of 117 tier floors
moved**; ten `#: tier:` figures and one `#~ note:` were re-grounded in the same change.

**Moved from the rule (word cap), 2026-10-23:** the ONE-SIDED sweep hole closed 2026-10-01 — "deals X
damage to each opponent and each creature they control" (Soul Immolation) scored zero roles while the weaker
symmetric sweep scored Sweeper; 15 pool cards, interaction +1 in decks 30 and 56a, 0 tier floors moved. Balefire
Dragon's on-hit sweep stays out on purpose.

**Three pattern holes from the deck-89 build (2026-10-23, tooling Batch 3).** `cuts` offered Dryad of the
Ilysian Grove as deck 89's #1 cut in a deck built on playing lands, because an extra land drop scored no role;
Hardened Scales and Doubling Season scored none either; and Lukka, Bound to Ruin's −4 ("X damage divided as you
choose") missed Removal because the divided-damage clause required a digit. Fixes: `play (an|one|two|three|up
to N|x) additional lands?` → Ramp (32 pool cards); `(twice that many|that many plus N)…instead` → Payoff (32 pool
cards, all multipliers — an opponent HALVING clause says "half" and is pinned by a NEGATIVE test); `(\d+|x) damage
divided` → Removal (+10, all removal). Roster diff over 124 decks: Ramp up in 17, Payoff up in 31, interaction +1
in 76 (Ureni) and 89, card advantage 0, tier floors 0, `cuts` top-3 changed only in 89. Role baseline 480 → 467.
Residual: Bushmaster (a deathtouch lord) still scores no role — a taxonomy question, not a phrasing hole.

**2026-10-25 (deck 90 batches).** Burn/drain `… loses (?:\d|x life)` and Lifegain `you gain x life`
(Sanctum of Stone Fangs); Ramp `(lands? you control|enchanted land) (are|is) every basic land type`
(Leyline of the Guildpact: the "gain/have all basic land types" twin never matched "are every");
Card advantage `seeks? (a|an|one|…|that many|up to N)` with a lookahead excluding "onto the
battlefield", and a twin Ramp pattern for a land seek onto the battlefield (without it, deck 88 read
8 → 11 on land seeks); Card advantage for an empowered Jace token's "−3: Draw a card", which lives in
REMINDER text the role reader strips, so the trigger is the EMPOWER: `empower jace [3-9]`, or any
empower inside a `whenever`/landfall clause or an activated ability, while a one-off empower 1–2
stays uncounted. Pool: Card advantage +116, Lifegain +42, Burn/drain +22, Ramp +11, nothing lost.
Roster: card advantage up in 11 decks (88 8→9; 22 7→8, 24 12→14, 51 10→11, 70 6→7,
78-brawl 6→7, 80 3→7, 82 12→15, 89 12→13, 90 to 16), interaction unchanged, **0 tier
floors moved**. The six decks whose prose quoted the old figure were re-grounded the same day.

**A draw offered as a MODE of a recurring trigger (later on 2026-10-25).** Black Market
Connections' "At the beginning of your first main phase, choose one or more —" puts "• Buy
Information — Draw a card" on a bullet line the sentence windows cannot reach, so the card scored
no role. New Card-advantage pattern: phase trigger → `choose` → a `•` mode that draws, with
"hasn't been chosen" excluded (Zuko, Conflicted draws once a game). The three phase alternations
also gained the modern `first main phase` templating beside `precombat main phase` (0 cards on its
own). Pool +3 (Black Market Connections, Wardens of the Cycle, Mister Hyde, Monster Within);
roster card advantage up in 5 decks (4, 7, 69, 87, 91), **0 tier floors moved**; the three
`#: tier:` blocks quoting the old figure were re-grounded. Hand attack gained the COMPOUND clause
the same day ("Target opponent sacrifices …, discards a card, and loses 3 life" — Scarring
Memories, Cruel Ultimatum, Dusk Mangler, Smallpox; pool +4, report-only).

**The dated K-12 widenings, moved here from CLAUDE.md on 2026-11-02 to keep the rule under its
word cap.** **2026-10-07:** steal AURAS ("You control enchanted creature" — Control Magic, Kitnap) joined `Removal (spot)` and COPY effects (token copies, clones, becomes-a-copy) joined `Payoff / engine`; bounce left interaction for the tempo line (G-25). **2026-10-23:** EXTRA LAND DROPS → Ramp, "twice that many … instead" → Payoff, "X damage divided" → Removal; 0 tier floors. **2026-10-25:** X-scaled drain and lifegain, "lands … are every basic land type" → Ramp, SEEK → Card advantage (onto the battlefield is Ramp), and an empowered Jace's −3 draw when the empower is 3+ or repeatable; card advantage rose in 11 decks, 0 tier floors moved; then a draw offered as a MODE of a recurring trigger (Black Market Connections), 5 decks, 0 floors.

**2026-11-02 — seven card-draw shapes.** Each was found reading real cards, and each was measured
on the pool before it landed (64 cards gained the role, none lost it; card advantage rose by 1–3 in
37 roster decks; 0 tier floors moved, so no letter needs a re-read):
- `draws? (six|seven|…|ten) cards`: the count list stopped at five, so Jin-Gitaxias, Core
  Augur, Griselbrand and every "each player draws seven" wheel scored none (23 cards; a wheel
  counts the way "each player draws three" already did).
- `draws? an additional card`: Dictate of Kruphix, Howling Mine, Midnight Oil (8).
- `instead … you draw a card`: Notion Thief and Leader, Super-Genius (2).
- `you may play the exiled cards`: Black Cat, Cunning Thief (1).
- The phase-trigger MODE pattern now reads "at the beginning of combat on your turn" and a
  "hasn't been chosen THIS TURN" reset (Glorious Sunrise, Shadrix; 2). A bare "hasn't been
  chosen" (Zuko, once a game) stays out.
- The same draw mode on a WHENEVER trigger (Elder Gargaroth, Galadriel, Kastral, The Vision; 7).
  It excludes a rummage mode (Territorial Kavu) and a trigger that sacrifices to choose (Gorbag).
- The whenever pattern's CONDITION window went from 80 to 120 characters. A qualified
  combat-damage condition runs past 80 (Tidus, Yuna's Guardian is 94; Haliya, Kutzil). The
  condition cannot cross a period or comma, and the EFFECT window the if-clause note warns
  about is unchanged (21).
Eighteen decks' `#: tier:` prose quoted the old count and was re-grounded in the same change:
deck 87's "Leader and Black Cat score no role" stopped being true, and 78-brawl's
"losing two interaction or card-advantage cards puts the floor back at B" became interaction
only, since the sum now has three to spare.

**2026-11-23 — five holes from deck 105 (Den of Bears and Wolves), four fixed, one declined.**
Each fix is a CLAUSE, not a window (G-67), and each was measured on the pool's unique texts first:
- **Card advantage, draw as the next sentence of a cost-shaped line** (Garruk, Cursed Huntsman's
  `−3: Destroy target creature. Draw a card.`; Teferi, Time Raveler; Faerie Formation). The draw
  must OPEN the sentence after the first, on the same line, with no quote in between, so "its
  controller draws a card" and a granted ability stay out. It takes the existing `sacrifice this`
  exclusion and adds its twin, `exile this`, in cost and effect (Relic of Progenitus, Cranial
  Archive, Silent Gravestone are one-shot cantrips). 14 texts match, 3 self-exilers and 2
  rummages (Kaito, Kasmina, through `_LOOT_RE`) drop, 8 of the 9 left are genuine. Residual:
  Stone of Erech names itself in its sacrifice cost.
- **Card advantage, a WHENEVER dig to hand** ("look at the top N … reveal a <type> card from
  among them and put it into your hand"): Wildsong Howler, Kolaghan Warmonger, Ashe, Quandrix
  Apprentice. 11 texts, all repeatable. The 43 one-shot `When … enters` siblings stay out, the
  same way an ETB "draw a card" does.
- **Cost reduction / cheat, put from hand** (Sneak Attack, Through the Breach, Quicksilver
  Amulet, Stoneforge Mystic, Howlpack Piper's front). Only the CAST half of the cheat family
  ("without paying its mana cost") had been read. 66 texts carry the shape and 30 put a LAND
  first, which is Ramp's job and excluded; 35 of the other 36 newly roled.
- **Reanimation, mill then put from among them** (Vastlands Scavenger's Bind to Life, Gyruda,
  Vorinclex's Grand Evolution, Bramble Familiar). The milled cards are in the graveyard but the
  text never says so. 4 texts. NOT built: the 54-text "look at the top N, put from among them
  onto the battlefield" library cheat (Collected Company, Genesis Wave), which includes land-only
  digs and is its own question.
- **Ramp, Mythweaver Poq's conjured land duplicate.** 1 text. The basic-named sibling
  ("conjure a card named Forest") is 1 real in 3 and was not built.
- **DECLINED: a Map token as card advantage** (Sentinel of the Nameless City). A Map is an
  explore, which hands you a card only on a land reveal, and explore is card advantage nowhere
  here (33 texts). Map makers alone moved 1 deck (105, 13 → 14, 0 floors) and split the family;
  all explore moved 5 decks and deck 19b's floor B → A. That is a taxonomy change for the owner.
  A test pins the current answer.

Roster diff on main (140 decks): **interaction 0, card advantage 2 (84 14 → 15, 89 12 → 13),
0 tier floors moved**. On the deck-105 branch (142 decks) deck 105 also moved, 11 → 13. Deck 84's
`#: tier:` quoted the old figure and was re-grounded; 89 and 105 quote none.

**2026-11-30 — three card-advantage holes from deck 110 (Stone Fleet), all fixed.** Found reading
every nonland card against its counted roles. Each is a CLAUSE (G-67), measured on the pool's
unique texts first:
- **A dig to hand reached by PAYING A COST** (Tony Stark's `{1}, {T}: Look at the top four … put it
  into your hand`; Vivien Reid's +1; Narset, Parter of Veils' −2; Search for Azcanta's flipped
  land). The 2026-11-23 dig pattern is WHENEVER-gated and K-14's activated draw reads only "draw a
  card", so the cost-shaped dig fell between them. It takes K-14's shape whole: the line anchor
  and the `discard` / `sacrifice this` / `exile this` cost exclusions. 18 texts, all repeatable.
- **An impulse with the library left implied** (Urza, Lord High Artificer's `{5}: Shuffle your
  library, then exile the top card. Until end of turn, you may play that card`). Both impulse
  patterns want "the top card OF YOUR LIBRARY". 1 text.
- **A fallback draw on a repeating trigger** (Shiko and Narset, Unified's flurry: "If you don't
  copy a spell this way, draw a card"). Gated on WHENEVER and kept to one ability line: the same
  if-not shape on a one-shot spell or a Saga chapter (Adventure Awaits, Inscribed Tablet, Origin
  of the Avengers) is a cantrip and stays out. 1 text.

Roster diff (147 decks): **interaction 0, card advantage up in 9 (26, 48, 50, 50a, 81, 84 +2, 85,
90, 110 +3), 0 tier floors moved.** Six decks' `#: tier:` quoted the old figure and were
re-grounded (26, 48, 50, 50a, 81, 84). A LAND gaining the role (Avengers Tower) moves no count:
the tally reads nonland cards. NOT built, noted in the deck-110 read: Deep Space 9's upkeep "put
all permanent cards exiled this way onto the battlefield", Narset, Enlightened Exile's free recast
from a graveyard, Improvisation Capstone's paradigm, and Support Skyforge's attack-trigger draft —
each a separate shape that wants its own measurement.

**2026-11-30 (second pass, deck-110 plan batch 3) — four card-advantage shapes, library tuck,
and stun counters graded by count.** Each measured on the pool first:
- **Card advantage:** Deep Space 9's "exile the top four … put all permanent cards exiled this
  way onto the battlefield" (1 text); a REPEATING recast of a graveyard card ("whenever …
  exile … from your graveyard … you may cast the copy": Narset, Enlightened Exile, Demilich,
  Nashi, Kaervek — 4); Improvisation Capstone's "exile cards from the top of your library
  until … you may cast any number of spells from among them" (1); and a DRAFT on a repeating
  trigger or behind a non-discard cost (Support Skyforge, Celestial Vault, Garruk's −1 — 15;
  Experimental Pilot's discard-two draft stays out, as a rummage does). **The Paradigm
  KEYWORD was measured and REJECTED**: it also credited Germination Practicum (counters) and
  Echocasting Symposium (a token copy), which put no card in hand.
- **Library tuck is interaction (owner, 2026-11-30)**: the misses were a family disagreement —
  "target ATTACKING OR BLOCKING creature on top" (Azorius Charm, Warrant // Warden), "target
  ENCHANTMENT on the bottom" (Mystic Repeal), "target SPELL or nonland permanent into"
  (Commit // Memory), "target nonland HISTORIC permanent" (Lost to Legend), and the tuck in the
  sentence after the target (Unravel the Aether, Living Library). 7 cards.
- **Three or more stun counters are REMOVAL (owner, 2026-11-30)**: N counters keep a tapped
  creature down for N of its untap steps; 1–2 stay on the tempo line, X counts (it scales).
  Scoped to a target, an enchanted creature or the opponents' creatures, so a card stunning
  ITSELF (Ambling Stormshell, Sleep-Cursed Faerie) stays out. 8 cards (Freeze in Place, Stall
  Out, Impede Momentum, Procrastinate, Riverwheel Sweep, Dreamdew Entrancer, Chandra, Chill of
  Compliance's −X, Omega).

Roster diff (147 decks): **16 decks changed, interaction up in 4 (68, 82, 98, 40-standard-brawl), card
advantage up in 12, 0 tier floors moved.** Nine decks' `#: tier:` quoted the old figure and were
re-grounded (30, 54, 54b, 71, 82, 92, 94, 100, 102); deck 82 now sits one above its A line.

**2026-11-30 (third pass, deck-110 plan batch 4) — two OVER-counts, so counts go DOWN.**
- **An "if you do" loot is not card advantage.** `_LOOT_RE` read the comma and period forms
  only, so "Whenever you cast a noncreature spell, you may draw a card. If you do, discard a
  card" (Jeskai Ascendancy, Smuggler's Copter, Rook Turret, 31 pool texts) scored as card
  advantage through the `whenever … draw` trigger, and so did the rummage "you may discard a
  card. If you do, draw a card" (Sarkhan, Fireblood's +1). Equal counts only, like the comma
  form: "discard a card. If you do, draw TWO" (Bitter Reunion) stays advantage, and
  `(?<!or )` keeps "sacrifice an artifact OR discard a card. If you do, draw a card"
  (Chandra, Spark Hunter's +2), since sacrificing a token for a card is a real conversion.
- **A planeswalker ULTIMATE's emblem is not a floor role.** `_ULTIMATE_EMBLEM_RE` matches a
  `−6` or larger loyalty line granting an emblem; the floor roles (interaction and card
  advantage) are re-tested without the quoted emblem text and dropped when nothing else
  carries them. Chandra, Spark Hunter's −7 burn emblem and Karn, Living Legacy's −7 lost spot
  removal; Jace, Unraveler of Secrets' −8 lost its counter; seven −6/−8 emblems lost card
  advantage (Tezzeret, Betrayer of Flesh, Tyvar Kell, Huatli, Radiant Champion, Chandra, Chill
  of Compliance among them). A cheap emblem stays (Gideon, Ally of Zendikar's −4 is reachable
  on entry), and a payoff or anthem emblem keeps its non-floor label. `role_coverage_flags`
  strips the same text, or the emblem would come straight back as a "possible under-count".

Roster diff (147 decks): **16 decks changed — interaction down in 11 (Chandra, Spark Hunter in
every one), card advantage down in 7 — and ONE tier floor moved: deck 48 (Doombots) A→B**, its
interaction 7→6 against the A line of 7. Its claimed letter was already B (the prose argued for
grading one band under the floor), so the floor now meets the letter; the owner was asked
before it landed, as the 2026-10-07 bounce move was. Deck 110 reads interaction 12, card
advantage 18, still A at 100 cards (needs 12 and a sum of 19).

**2026-12-01, unread draw behind a tap cost.** Saheeli, Filigree Master's "+1: Scry 1. You may
tap an untapped artifact you control. If you do, draw a card." scores Team pump and Cost
reduction but no card advantage, so deck 110 read card advantage 16 with it maindecked. The
"if you do" loot exclusion is right for a discard; a TAP of an artifact costs no card, so this
is a draw. Tezzeret's +1 under Encroaching Mycosynth was noted the same week and is the same
family: the card the ability creates or taps is a cost the classifier cannot price. Measure the
pool count before widening.

**2026-12-29 — damage "to each of N targets".** Every damage pattern wanted "to target", "to any
target" or "to up to N target" straight after the size, so a spell hitting SEVERAL creatures scored
nothing while its one-target twin counted. Found on Spinning Wheel Kick ("deals damage equal to its
power to each of X target creatures and/or planeswalkers"), a card just added to deck 125 as removal
that left the deck's interaction count unmoved. One pattern now reads all three sizes (fixed, X,
"equal to …") with the family's player guard. Pool: 15 cards gained Removal, all read, 0 false
positives. Roster: decks 103 (17 → 18) and 125 (14 → 15); **0 tier floors moved**. Still unread, a
separate shape: the fixed-size optional second target ("3 damage to up to one OTHER target
creature", Sol'Kanar; "2 damage to target opponent and 2 damage to up to one target creature",
Rakdos Firewheeler).

## [K-13] A literal type-name search cannot see the choose-a-type category — and the false negative reads as an answer

**A literal type-name search cannot see the choose-a-creature-type category, and a false
negative there reads as a finished answer.** Asked whether a Robot-tribal deck had payoffs,
a pool sweep was run for `Robots you control get`, `for each Robot` and `number of Robots`
across every colour in Standard. It returned zero, and the archetype was declined in
writing — "bodies without a payoff" — with the zero quoted as a fact about the format.

**The search was wrong, not the archetype.** There are FOURTEEN cards in those colours whose
text is a lord effect, five of them genuine anthems: Leyline of Transformation, Chronicle of
Victory, Lifecraft Engine, Banner of Kinship, Adaptive Automaton, Patchwork Banner, Roaming
Throne. Every one of them reads `As this enters, choose a creature type` and then talks
about `the chosen type` — the category NEVER contains the type name, because naming it is
the player's job at resolution. The regex was searching for a word the cards structurally
cannot contain. Deck 48 (Doombots) exists only because a later card pile happened to
include Lifecraft Engine and forced the correction; nothing in the toolchain would have
surfaced it, because no gate can see a search that was run once, in chat, and believed.

**Why this is [K-04] one layer earlier.** K-04 says never gate a PREDICATE on a derived tag,
because the predicate inherits every hole in the tagger — `_is_color_fixer` read the
roster's two best fixers as non-fixers. This is the same failure moved upstream to the
SEARCH: gating on a literal noun inherits every way the effect can be phrased without it.
The two share a fix shape — read the effect, not the label.

**The rule: search the EFFECT SHAPE, not the noun.** For a tribal payoff that means
`choose a creature type`, `of the chosen type`, `creatures you control get +1/+1`, and the
kindred/changeling wordings (`is every creature type`) which reach the same place from the
other side. More generally, treat a zero-result sweep as an UNVERIFIED SEARCH rather than a
property of the format, and say so when reporting it — the honest form is "my search found
none, and here is what it searched for", which invites the correction that "there are none"
forecloses. A zero is the one result that cannot distinguish "absent" from "mis-queried".

**Residual, live.** Nothing gates this. `check_commands` can prove a command is reachable
and `check_patterns` can prove a pattern list is current, but neither can see a query typed
into a session. The only defence is the phrasing discipline above plus [G-52]'s rule that a
verdict surface must print its evidence — a sweep that shows its query is a sweep someone
can falsify.


### The BULK-TRIAGE variant: never sort a PILE on the `Color(s)` column

The rule above is easy to hold for one card and silently breaks on a hundred, because the
identity column is the one that is convenient to `GROUP BY`. A 111-card pile pasted for
deck 51 was hand-filtered with an ad-hoc script over `card-pool.csv` that read `Color(s)`,
and it binned NINE cards as "off-colour for mono-U". Eight of them were castable:

| card | printed cost | why identity lied |
|---|---|---|
| Bruce Banner | `{U}` | identity U/R/G comes from the TRANSFORM cost |
| Norman Osborn | `{1}{U}` | identity U/B/R comes from the TRANSFORM cost |
| Ramos, Dragon Engine | `{6}` | identity WUBRG comes from a MANA ABILITY |
| Abandon Attachments | `{1}{U/R}` | hybrid |
| Hama, the Bloodbender | `{2}{U/B}{U/B}{U/B}` | hybrid |
| Flotsam // Jetsam | `{1}{G/U}` // `{4}{U/B}{U/B}` | hybrid, both halves |
| Messenger Hawk | `{2}{U/B}` | hybrid |
| Vulture, Scheming Scavenger | `{5}{U/B}` | hybrid |

Exactly one, Iroh Grand Lotus `{3}{G}{U}{R}`, was genuinely gold. So the filter's error
rate on its own flagged set was 8 of 9. Two further notes worth carrying: **Standard does
not restrict by colour identity at all** (only Brawl does), so `#: colors:` was never a
legality question in the first place — it is a castability heuristic; and a **transform
cost and a mana ability both leak into identity**, which is a second route to the same
mistake that the hybrid framing alone does not cover.

**The fix is a tool, not more care.** `deck.py screen <id> <pile>` already existed and was
never run — it prints the printed mana cost per candidate and now reads castability from
it via `_candidate_castability`, which mirrors `_castability_lint` so the two cannot drift.
`/add-cards` Stage 0b now requires it for any pile over ~10 cards. Same shape as G-53: a
capability that works and is never reached is invisible to every gate.

Two tooling defects surfaced in the same pass and were fixed with it. **Name resolution
dropped 22 of the 111 names** — `resolve`/`screen` matched only exact / DFC-front /
substring, so every `Name, Epithet` legendary typed without its comma fell out, along with
anything carrying a `(note)`. That is not a uniform 20% loss: legendary creatures are
where a pile concentrates its interesting cards, so the tool returned the fifth of the
pile that most needed grading straight back to hand-triage, which is where every error
happened. `_resolve_card_name` now also matches on a punctuation-squashed key, and still
refuses to correct typos. **And `screen`'s `KEY` label fired on 66% of the pile**, tracked
to `_strong_signature_themes`: its flat `>=2` bar was tuned against a 3-to-5-card protect
list and does not survive a longer one, so 26 of 33 decks carried a signature that was
>=50% GENERIC. A generic theme now needs half the protect list; measured across 4,440
(deck, card) judgements that moved KEY from 13% to 8% with all 223 changes running
KEY -> weaker.

**2026-08: the identity-vs-cost bug was RE-INTRODUCED in the needs model** — the exact
fix `suggest_scored` received never reached its siblings. `suggest_mana` and
`suggest_interaction` still filtered candidates with `card_colors(...).issubset(deck)`,
and these are the two recommenders G-38 designates as THE fix path when a deck's
scorecard says the deficit is interaction or mana. Measured before the fix: 34
Standard interaction cards hidden from at least one mono-color deck that could cast
them — including Bullseye, Death Dealer `{2}{B/R}`, the very card this gotcha names —
and 25 mana sources, including every `{N}` rock whose 5-color identity comes from a
mana ability (Haunted Screen was invisible to EVERY deck). Both now route through
`_candidate_castability` (broad-scan BS-01). The lesson is G-45's, at class scope: a
fix applied to one sibling is a bug report about the others.

## [G-59] A tribe's viability is its PAYOFF count, not its body count — and changelings cannot fix the missing half

**A tribe's viability is its payoff count, not its body count, and changelings cannot fix
the missing half.** Asked to find a second tribal ramp deck after deck 49 (Dragons), the
obvious move was to rank creature types by how many creatures exist. That number is easy
to measure and it decides nothing. Splitting each tribe into BODIES and PAYOFFS — cards
whose text actually cares that the type is present — produced this, across Standard:

| tribe | bodies | payoffs |
|---|---|---|
| Dragon | 71 | **20** |
| Dinosaur | 52 | 11 |
| Vampire | 69 | 3 |
| Mutant | 79 | **2** |
| Demon | 28 | 1 |
| Plant | 27 | 1 |
| God | 21 | **0** |
| Leviathan | 5 | 0 |

**Mutant has the most bodies of any tribe considered and is unbuildable**: 79 creatures and
two cards that care, spread across all five colours at a maximum of 13 in any one. Dragons
work because twenty cards read the type — Dragonlord's Servant, Lathliss, Stormscale Scion,
the whole Exhale cycle. God and Leviathan have literally zero.

**Changelings are the trap inside the trap.** A changeling is every creature type, so it
RECEIVES tribal effects and never provides one. Adding ten changelings to a Demon deck
gives you eleven Demons and still exactly one card that cares — the shortage is on the side
changelings do not touch. This is the same inversion as stacking anthem *recipients* with
nothing providing the anthem (see G-58's neighbourhood and the deck 48 Adaptive Automaton
decision): a body is not a payoff, and no quantity of bodies becomes one.

**The rule: count payoffs FIRST, then ask whether the bodies exist.** Search the effect
shape rather than the noun, per K-13 — `"<Type>s you control"`, `"for each <Type>"`,
`"number of <Type>s"`, `"<Type> spells you cast"` — because a payoff phrased generically
("choose a creature type") will not contain the type name at all.

**The corollary that mattered in practice:** when a tribe fails this test, the answer is
usually to drop the tribal constraint rather than to prop it up. Deck 50 was built as a
mono-green *creature-count* deck with no tribe at all, because Craterhoof reads COUNT and
not type — which also sidestepped the deck 31 Elf and deck 28 Dinosaur collisions the
tribal versions kept running into. A separate check confirmed there is no "land-puller
tribe" in green either (Scout leads at 5 pullers of 24 bodies, then Robot 4, Insect 3,
Druid 2 — scattered, not concentrated), and Mouse is a Boros tribe (19 in Standard: W 9 /
R 6 / W-R 3 and exactly one green).

**2026-08 (BS-11): `deck.py tribes`' payoff scan was PLURAL-BLIND.** The type-matters
scan matched `\bNinja\b`, and `\b` finds no word boundary between "Ninja" and a plural
"s" — so "Ninjas you control get +1/+1", the way lords overwhelmingly template, matched
nothing. The payoff list under-reported exactly the count this rule says decides tribal
viability, on the tool built to show it: deck 49's list was missing Lathliss, Dragon
Queen and Dragonlord's Servant; deck 48's was missing Ultron, Ravenous Robots and
Mouser Foundry. Fixed with `_tribe_ref_re` (singular + English plural: -y→-ies,
-f→-ves, sibilants→-es, else +s, Mouse/Ox irregulars). Same family as K-13: a
literal-name search whose misses read as facts. The tribal TABLE above was
hand-measured at the pool level and is not invalidated by this, but a payoff count
near a viability threshold deserves a re-measure through the fixed scan.


### BS8-33 (2026-09-02): `tribes` automated the body/payoff mistake

`cmd_tribes`' "Type-matters payoffs" counted any text reference to a type the deck runs —
including "create a 4/4 green BEAR creature token", so 320 of 902 roster payoff rows
(35%) were token makers, deck 69 printed "The Earth King — rewards Bear (4 qualifying)"
on a card that makes Bears, and this rule's own measure (payoffs, not bodies) was being
inflated by bodies. A reference now has to sit outside every "create … token" clause;
changelings qualify for every type a payoff names (they ARE every type — the rule
above); and a payoff is no longer one of its own qualifiers.

## [G-60] An `{X}` spell is priced at MV 1, so a curve reading under-reads a deck that runs several

**An `{X}` spell is priced at MV 1, so a curve reading under-reads any deck running
several — and the distortion runs BOTH ways.** `lib.mana_value` counts `X` as 0 because
that is what the rules say for a spell not on the stack, and that is the RIGHT answer for
the two things it primarily serves: castability (`{X}{G}` really is castable off one
Forest) and `consistency`'s cast-on-curve probability. It is the wrong answer for the
curve, `avg_mv` and the early-drop count, all of which read the same number — a card you
realistically cast for four books as a one-drop *and* as an early drop.

**Deck 50a was misread twice in one cycle, in opposite directions.** Adding Wildwood
Scourge and Jadelight Spelunker read as avg MV 3.85 → 3.70 with early drops 10 → 12, and
the swap was described as improving the curve. Removing Jadelight Spelunker later read as
avg MV 3.55 → 3.76 with early drops 13 → 12, and was nearly rejected on that basis. The
real curve barely moved either time; both figures were the `{X}`-at-MV-1 accounting.

**The fix is a flag, not a formula change.** `deck.py stats` lists the offenders under
`✕ X-COST cards — the curve books these at MV 1, X counts as 0`, with a line reminding
the reader what that does to avg MV and the early-drop count. `deck.py tier` prints a
one-line `⚠ avg MV under-reads: N X-cost card(s)` advisory next to the vector, because
`tier` is the surface where avg MV actually gets quoted into a grade.

**Both are REPORT-ONLY and must stay so.** `x_cost_cards` is deliberately not wired into
`deck_quality_vector` or `tier_band` — a new term there would silently re-grade every
deck on the roster, which is the same reason the protection axis is reported and never
scored. `tests/test_deck_models.py::TestXCostCards` pins this with a source-level
assertion that neither function mentions the helper, alongside behavioural tests that a
fixed-cost card is not flagged and that lands and duplicate copies are excluded.

**Residual:** the flag tells you the number is soft, not what the true curve is — pricing
an `{X}` spell properly would need a model of what X you actually pay, which depends on
the board. Read the flagged cards and judge; do not try to correct `avg_mv` by hand,
because `check_tier.py` anchors the floor formula against the raw value.

### 2026-09-06 — the cheat-cost twin, and the two figures it prints

The X-cost under-read has a mirror: Warp, Plot, Foretell, Evoke, Emerge, Spectacle, Surge, Miracle and Sneak are printed alternative costs the curve never sees, so Bygone Colossus (Warp {3}) booked at nine and on its own moved 56b's aggro floor A → B (pile analysis §5.7 item 6). `cheat_cost_cards` reads the keyword's own cost off reminder-stripped text with lookbehinds that skip a GRANT ("cards in your hand have warp {2}{R}" reduces Tannuk's targets, not Tannuk), `cheat_cost_grants` names the grant with its scope clause, and `effective_avg_mv` prints three numbers — printed, alt costs substituted, and with each grant applied to the cards in its scope (`_grant_scope_matches` parses type + optional colour clauses; a subtype or mana-value scope matches nothing, the conservative miss). `tier` adds the aggro clock the effective curve WOULD read. Every one of these is ADVISORY and pinned out of `deck_quality_vector`, `tier_band` and `_clock_score`: an effective-MV TERM was considered and declined because it re-grades the roster, which is this rule.

### 2026-09-15 — impending, and the keyword that prints a COUNT

`_ALT_COST_RE` matched `\b(keyword)\b\s*[—–-]?\s*(cost)`, and **impending is the one
member of the family that prints a number between the two**: `Impending 4—{1}{G}{G}`. So
all six pool cards carrying it — the five Overlords plus Lurker in the Deep — booked at
their printed mana value, Overlord of the Hauntwoods reading MV 5 against a cast of 3.

**The cost was larger than a wrong figure, and this is the part worth carrying.**
`effective_avg_mv` returns `None` when nothing is priced, so a deck whose ONLY alternative
cost was impending printed no effective figure, no "avg MV over-reads" line and no
`⌁ CHEAT-COST` list at all. **Nine roster decks hold an impending card and SEVEN of them
got no advisory whatsoever** — the failure presented as silence, not as a wrong number,
which is why nothing looked wrong. Measured after: those 7 now print a figure, decks 67
and 78 (which already printed one for their warp/plot cards) moved 3.17 → 3.11 and
3.36 → 3.28, and **0 of 112 tier floors moved**, which G-60 guarantees structurally since
none of these figures reaches the vector.

**Why the cost is substituted at all, and what is disclosed instead.** Impending's cheap
cast is not equivalent to warp's: it buys a noncreature permanent with N time counters, so
the entry trigger fires now and the BODY arrives N turns later. Substituting is therefore
exactly right for what the deck PAYS and generous for what it FIELDS. All six cards deliver
their entry value on the cheap cast — the five Overlords read "whenever this **permanent**
enters or attacks", and Lurker in the Deep names itself, which by the rules is the same
thing — so a GATE keyed on that wording would pass all six and assert nothing, the
considered-check-that-covers-nothing shape `check_patterns` fails a build over. It is
DISCLOSED instead: `impending_delay_note` prints "buys the permanent and its enters trigger
but NOT a creature until the time counters run out: Overlord of the Hauntwoods (4 turns)"
at both `stats` and `tier`, from one definition rather than two render-site copies (G-70).

**Three ride-alongs.** `_ALT_COST_RE` tolerates the count NON-capturing on purpose —
`cheat_cost_cards` reads group(1)/group(2), and a capturing group in the middle renumbers
both for every caller and test; `_IMPENDING_RE` reads the count where it is needed, and
`check_patterns` refused the build until it was registered. And `cmd_tier`'s advisory said
"Warp/Plot/Foretell are invisible to the curve" while the pattern held nine keywords —
prose naming three members of a growing set, corrected to name the shape instead. And
`impending` turned out to be the ONE member of `_ALT_COST_RE`'s list missing from
`CHEAPER_KW`, the table behind the `◊ Effective cost may be LOWER than printed MV` list —
so deck 17's Overlord was named by the ⌁ list and absent from the ◊ one, two tables
answering "is this cheaper than it looks" and disagreeing. Adding it moved the unpriced
count on **0 of 112 decks** (`unpriced_discount_cards` is ◊ MINUS priced, and impending is
priced now), and a structural test pins the general form: every keyword in the priced
pattern must also be in `CHEAPER_KW`.

**Residual:** there is no impending GRANT form, so `_ALT_COST_GRANT_RE` was deliberately
left alone; if a future card reads "creatures in your hand have impending 2—{1}", the grant
path will not see it.

**BS11-71 (2026-10-02).** Two corrections to this rule's own wording. "Priced at MV 1" was
true only of a one-pip X spell: X counts as 0, so `{X}{R}{R}` books at 2 and 26 of the
roster's 37 X cards booked above 1. `stats` now prints each card's booked MV and the
advisories say "X counted as 0". And `x_cost_cards` scanned the stored cost, which covers
both halves of a split card, so An Unexpected Party read as an X spell off its other half;
it reads `front_face_cost` now (G-02).

## [G-61] Before dismissing a card, count the deck property its value depends on

**Before dismissing a card, count the deck property its value depends on.** Four
dismissals were overturned inside a single cycle, every one the same shape: a card judged
on its own text when the decision actually belonged to a number in the LIST. In each case
the user supplied the number and the verdict flipped immediately.

| card | the dismissal | the count that decided it |
|---|---|---|
| Michelangelo, Improviser | "circular — only triggers on combat damage to a player" | deck 50 has **six** ways to force damage through (Craterhoof ×2, Garruk's Uprising ×2, Aggressive Mammoth, Rogue's Passage) |
| Topiary Lecturer / Mona Lisa / Doc Samson / Rainveil Rejuvenator | "circular — the only pump is Craterhoof, which wins anyway" | the deck runs **Colossification**, +20/+20 and not a win condition; Topiary Lecturer also self-scales via Increment |
| Groundchuck & Dirtbag | "a six-drop worth less than a two-drop that scales" | deck 50a runs **27 lands and exactly 1 creature mana source**, so "tap a land for mana, add {G}" doubles nearly the whole base |
| Agatha's Soul Cauldron | "too narrow — needs exiled creatures with activated abilities" | deck 50a **self-mills four ways**, so it fills its own graveyard as a side effect of its engine |

**The control case is The Earth Crystal.** It was measured and rejected twice, then went
into both decks on the third pass — and the card never changed. What changed was Doc
Samson arriving in 50 (a second counter-doubler, so the two stack) and Agatha's Soul
Cauldron arriving in 50a (whose gate is creatures with +1/+1 counters). A rejection is
therefore a statement about a deck at a moment, not about a card.

**The failure mode is specifically GENERALISING FROM ONE INSTANCE.** "Craterhoof is the
only pump" was true of the best-known pump and false of the list. "It needs combat damage"
was true of the trigger and false of a deck holding six enablers. Each dismissal was a
correct sentence about the card attached to an unchecked assumption about the deck.

**The rule: state the count, then decide.** Lands vs creature mana sources, trample
grants, mill effects, counter sources, bodies of a type — these are all cheap to measure
and each one has now flipped at least one verdict. And when a card is parked rather than
rejected, say WHICH number would have to move for it to come back; that is what makes a
flex line worth reading later instead of re-litigating from scratch (see G-04 on flex
lines rotting silently, and the flex entries in decks 48 and 50 for the shape).

**Residual:** nothing gates this — no check can see a judgement made in prose. `deck.py
stats`, `shape`, `engines` and `redundancy` all print the relevant counts, so the
discipline is to run one of them before writing the word "circular" or "too narrow".

## [G-62] Blind mill is a CLOCK, not interaction — it is provably access-neutral

The question that produced this: *"if the deck is low on interaction, is mill-as-interaction
by disrupting the opponent's deck a valid tactic?"* It is the most common intuition about
mill and it is wrong for a reason that can be stated exactly, so it is worth writing down
rather than re-deriving.

**The proof.** A library is a uniformly random permutation of L cards, k of which are the
opponent's relevant threats or answers. Over the rest of the game they will draw D cards.
With no mill they draw positions 1..D. If you mill M cards first they draw positions
M+1..M+D. Any fixed set of D positions in a uniformly random permutation has the same joint
distribution of contents, so

    P(at least one of the k in their next D draws)  =  1 - C(L-k, D) / C(L, D)

in BOTH cases. Identical. Milling changes neither the density of threats in the library
(composition-neutral) nor the probability that any particular card reaches their hand
(access-neutral). It holds for every k, every D, and every M, right up until L < M + D —
at which point they deck out and lose. That boundary is the entire value of mill.

**So mill's payoff is binary.** Until the library is genuinely empty, a milled opponent is
in exactly the same position as an unmilled one. Interaction changes the board this turn;
mill changes nothing this turn and everything on the turn the library runs out. That is a
clock — the same category as a creature, priced in turns-to-kill — and it should be compared
against the deck's other clocks, never against its removal count.

**Where the intuition comes from, and why it fails hardest when invoked.** The appeal of
"mill as interaction" is strongest when you are behind on board, which is precisely when it
does least: a resolved threat is killing you and milling six does not touch it. Mill is
best when you are stable and have time — the same condition under which you did not need
interaction. The tactic is therefore anti-correlated with the deficit it is proposed to fix.

**The three real exceptions, all of which require the mill to stop being blind:**

1. **Selective mill IS interaction** — "look at the top X, put one in the graveyard" filters
   a choice and does change what they draw. Blind mill does not.
2. **Mill paired with graveyard EXILE** is disruption, because the exile half answers
   recursion. In blue/colorless Standard that is Ghost Vacuum, Soul-Guide Lantern,
   Wreck Remover, Mechanical Mobster, Magic Pot, Gravestone Strider (measured 2026-07).
3. **A library already short** — late enough that M + D exceeds L, the boundary above.

**And the inverse, which is the G-42 shape:** blind mill actively HELPS a graveyard deck.
You are filling the zone their recursion reads. A mill package should be assumed to be a
liability against recursion until the sideboard says otherwise.

**Deck 51 is the worked case.** Its mill package (Riverchurn Monument + Scrabbling
Skullcrab, amplified by The Water Crystal's +4) was added as a SECOND WIN CONDITION and the
deck's `#: tier:` block says so. It was never interaction, and the deck did not need it to
be: `suggest 51 --needs` reads "Interaction: 9/5 ok". Had interaction genuinely been the
deficit, the fix comes from the needs model per G-38 — which surfaced Summon: Bahamut
(score 9.5) and Dawnsire, Sunstar Dreadnought (6.5), both already OWNED — and not from a
mill card.

**Residual:** nothing gates this either. `role_tally` correctly does not count a mill card
as interaction, so the tooling has never made this mistake; only prose can.


## [G-63] The front face and the stored metadata disagree — on every column, not just cost

**G-02 is not a cost rule. It is one member of a class**, and the class produced four
separate bugs in a single cycle — one per column of a `Front // Back` card. Each was
found by deck work, none by a gate, and each had been live for a long time because the
wrong answer is plausible.

**COST.** Scryfall gives a split / Room / Adventure card both halves in the top-level
`mana_cost` (`{U} // {4}{U}`), but leaves a MODAL double-faced card's top-level cost
empty and puts a real cost on each face. `build_mana._front_mana` took face 0, so the
back face vanished: Bruce Banner was stored as a plain `{U}` one-drop with nothing
recording that `{2}{R}{R}{G}{G}` The Incredible Hulk is castable from that same card in
hand. **That produced a wrong answer in chat** — I told the owner both faces were
permanently unreachable, and the correction came from them, verified against Scryfall's
`layout: modal_dfc`. 49 rows were affected. Fixed in `_castable_cost`, which decides on
the SHAPE of the faces rather than a layout string: a card with a real cost on more than
one face is one you may cast either way, whatever the layout is called. A TRANSFORM DFC
is the control case and correctly keeps one cost — Scryfall writes its back face's
`mana_cost` as `""`, because that face is reached by transforming, never by paying.

**COLOR.** `Color(s)` is colour IDENTITY, so a hybrid `{U/R}` and a colorless `{6}` both
read as off-colour for a mono-blue deck. `suggest_scored` filtered candidates on that
column while the surrounding code derived the DECK's colours from printed costs — the two
halves of one function disagreeing about the same question. Measured on the red pool: 55
Standard cards a red filter hid that mono-red can cast. See G-58 for the bulk-triage
variant, where hand-sorting a 111-card pile on that column mis-binned nine cards of which
eight were castable.

**TYPE.** `_primary_type` substring-scanned the whole type line, so it returned the BACK
face's type whenever that type sorted earlier in its list — which for `Land` is always.
`Legendary Creature — God // Land` (Ojer Axonil) read as a Land, and every one of
deck.py's ~35 `"Land" in _primary_type(...)` guards then skipped the card: out of the
curve, uncounted as a creature, and ADDED to the land total. `consistency 49` reported
"Lands: 26/60" for a deck holding 25, and deck 51's tier rationale called its manabase
"flawless" on a keepable figure computed against a phantom land. 81 pool cards share the
shape.

**NAME.** `_printing_of` matched names exactly, so a DFC add resolved to nothing and
`swap --apply` wrote `1 Runescale Stormbrood` with no `(SET) NUM`. It parses, it passes
INV-04, it passes `deck.py legal` — and it fails an Arena import, which is the one place
the failure shows and the one place no gate here runs.

**NAME, a second time — and this is the one that should have been impossible.** The fix
above gave the NAME column an accessor, and a later scan found the same column broken
somewhere else: `_multiset`, the key behind `verify`, `sync`, `diff` and the dashboard's
stale-check — the commands whose entire job is matching a pasted list against a stored one
BY NAME. It keyed on the raw lowercased name, so a deck file storing
`Ojer Axonil, Deepest Might // Temple of Power` against an Arena export naming just the
front reported a real change: `+1 Ojer Axonil, Deepest Might` / `-1 Ojer Axonil, Deepest
Might // Temple of Power`. `verify` exited non-zero on an identical deck, and
`sync --apply` would have "repaired" the file by replacing the full name with the bare
front — writing back the exact un-importable line the previous fix existed to prevent,
past a green INV-04 check, because the copy count never changed. 14 deck files carry such
a line. Fixed with `_ms_key` (front-face) plus `_ms_display`, which keeps first-seen
spelling EXCEPT that the full `Front // Back` form always beats a bare front, since that
is the spelling a deck file must carry.

**RARITY — a column, and a SHAPE, that the accessor rule never covered.** `load_rarities`
reads `card-pool.csv`, which keys only the full `Front // Back` name, and it had no front
alias. 47 distinct card names across the live roster resolved to `""` — and an empty
string is not an error anywhere: `cut_keep_score` hands it to `_power_seed`, which falls
to its default (uncommon) floor. So every mythic and rare double-faced card in every deck
was seeded as low-rarity and sorted UP the cut list. Ojer Axonil's `_cuts_power_adj` came
out **−0.70 against a real +0.17** — the nudge changed SIGN, so the model was actively
arguing to cut a bomb. Avatar Aang, Bruce Banner and Clive each read 2.5 power low. The
irony is documented in the code: `cut_keep_score` already carries a note about rarity
falling through to the default floor, from the earlier fix for the rarity WORD-vs-LETTER
shape. That fix landed; this one was a different way into the same floor.

**The third lesson, which is the general one.** The first two lessons below are about
ACCESSORS, and they are correct as far as they go — but an accessor rule cannot reach an
INDEX. Auditing every reference-table loader found five that alias a DFC's front face
(`load_card_data`, `load_mana`, `load_legalities`, `load_card_meta`,
`_pool_rotation_index`) and two that did not (`load_rarities`, `load_keywords`). Nothing
gated the difference, and nothing could: each loader is individually correct against its
own file. The distinguishing feature is not the column, it is **which file the index is
built over** — a loader over the pool inherits the pool's full-name keying, while a loader
that also reads the library picks up front names for free and looks fine. So: when you
build a name-keyed index over a pool-shaped file, alias the front face — and do it in a
SECOND pass, after every real row is indexed, or a `Front // Back` row seen early will
shadow a genuinely distinct card named `Front` (`Life` is a card as well as the front of
`Life // Death`, the same trap `build_mana._front_face_retry` guards). `load_keywords` has
the same gap and was measured rather than assumed: 1 affected card, 0 behavioural
difference today, because `card-mana.csv` is built from library names too. It is left as a
known-latent case rather than fixed blind.

**The two lessons.** First, each column now has exactly ONE front-face-aware accessor:
`lib.front_face_cost` for cost, the printed cost (not `card_colors` alone) for
castability, `lib.primary_type` for type, `lib.owned_qty` / `_printing_of` for name.
Second, and this is the part that keeps repeating here: **a second copy of an accessor
carries the bug for as long as it exists.** `build_gallery.py` had its own
`_primary_type`, so P7's fix reached the deck tooling and left the gallery still
mis-typing its own breakdown — Creature over-counted by 8, Enchantment under by 9 (the
transforming Sagas), Land by 2. The definition now lives in `lib.py` and the test asserts
both callers resolve to the SAME OBJECT, not merely that they agree today; a same-answer
test would have passed against two copies.

**Standing rule.** When a name contains `" // "`, ask which face the column describes
before you trust it. A metadata column is a claim about a card, and a two-faced card is
two cards wearing one row.

**2026-08 broad scan: five more members, two of them a NEW SHAPE.** Two were the known
index shape — `load_keywords` (a front-named deck line's keywords read as a clean "no
keywords"; deck 42's Cecil, Dark Knight lost its ⌘ line) and `reconcile_crafts`' pool
map, whose "fallback" was provably dead code. Two were exact-name **JOINS**, which the
accessor rule had never been read as covering: `legality_report`'s copy counter keyed
raw line names, so 4 `Bruce Banner` + 1 `Bruce Banner // The Incredible Hulk` passed the
4-copy limit as two different cards — and `swap --apply`'s bump match was the tool that
could *create* that split state, since `_do_swap` canonicalizes an add to the pool's
full name while the deck stores the front. The fifth was the deck editor's client-side
buildability: `app.py` serialized the raw ownership index to JS, whose `name in OWNED`
lookup has no front fallback — a deck read "1 missing" in the editor while `/decks` and
`deck.py check` called it buildable, and `check_dfc`'s Python-only scan structurally
cannot see a consumer in JavaScript. All five fixed 2026-08 (the JS one by front-aliasing
the served payload). The join lesson is now in the standing rule: key every name-facing
JOIN on `_ms_key`, not only every loader.

**The JS member came back once, through the gate's own stated residual (BS4-14,
2026-08-09).** The BS-08 fix added `ownedOf(name)` — full name, then front face — and
`check_dfc._payload_flags` pinned two markers: that the helper exists, and that it
front-splits. Its docstring then said, honestly:

> Residual, stated honestly: a NEW raw lookup added elsewhere in the template would not
> fire this — the pin guards the helper, not every use.

`renderFlex` was already that raw lookup, in the same file, thirty lines below `cardStatus`.
A `#~` flex line naming a DFC by its full `Front // Back` name — which is how the wishlist
stores DFCs (G-19) and how `deck.py resolve` emits them — displayed "not owned" for a card
the deck rows above displayed correctly. One template, two consumers of one index, two
different answers.

The pin guarded the DEFINITION and not the CALLERS, which is the same shape G-40 records
for `cuts` (a pure-function anchor cannot see whether a caller asks) and the same shape
`check_commands` exists for one level up. `_payload_flags` now scans every USE of the
`OWNED` index and fails any lookup outside `ownedOf` — comment lines excluded, since the
comment explaining the fix necessarily quotes the banned shape. Mutation-tested: reverting
`renderFlex` to a raw lookup makes the gate fire.

**When a guard's docstring states a residual, that sentence is a bug report about the
guard.** This one was accurate, specific, and sat unactioned while an instance of exactly
what it described lived in the file it guarded.

**The IN-PASS aliasing members closed 2026-08-09 (BS4-18/20).** `lib.alias_front`'s
docstring has always said that aliasing inside the row loop with `setdefault` is
order-dependent and wrong, and four builders were still doing it:

| site | indexes | why the gate could not see it |
|---|---|---|
| `enrich.index_card` | Scryfall responses | scan covers POOL readers only |
| `build_mana._store` | Scryfall responses | same |
| `deck.fetch_missing_rarities` | Scryfall responses | same |
| `wishlist.owned_index` | library rows | a `+=` counter, not an index build |

The first three now index the REAL (full) name in-pass and call `lib.alias_front` once
after the fetch loop; `owned_index` sums under the stored name and adds a front alias only
where no real row claims it. The failure they share is not that a DFC's front is missing —
it is that a DFC seen EARLY claims the bare front key, so a genuinely distinct card of
that name arriving later can never claim its own. "Life" is a card as well as the front of
"Life // Death".

Measured before and after: **zero front-name collisions exist in the current Arena pool**
(706 two-faced names checked), so every one of these was latent — one printing away from
writing another card's cost, text or rarity over a real card's, silently and
order-dependently. That is the honest reason they were worth fixing anyway: the cost of
the bug is unbounded and the cost of the fix was four second-pass calls.

**2026-08-07 broad scan #2: the class reaches the ingest WRITE side (BS2-02/BS2-25,
fixed same day).** Every prior member was a READER — a loader, an index, a join, a
serialized payload. The second scan found the same shape in the writers that create
library rows. `reconcile_crafts` normalized an incoming card to its FRONT name and then
looked for the existing library row with an **exact**-name join — but the library stores
eight printings under their full `A // B` name (the DSK Rooms), so the join missed and
the tool APPENDED a second row for the *same physical printing* under the front name.
`import_arena`'s `(name, set, collector)` index had the identical miss. INV-01 is blind
(two different Card Names are not a duplicate printing), and `lib.owned_qty` resolves the
pool's full-name key to the full-name row only — so the owned count silently split
across two spellings, a real 3 reading as 1. Worse, the halves composed into a loop:
`verify_ingest` resolved full→front but never front→full, so a front-named paste of an
owned Room reported "✗ NOT in card-library.csv — re-run the ingest", and the prescribed
re-ingest *created* the duplicate. Fixes: both writers join on front faces (a collector
number is unique within a set, so `(front, set, collector)` cannot collide two distinct
cards); `reconcile_crafts`' mana-row check keys on the library row's actual spelling so
INV-02 tracks the real row; `verify_ingest._library_key` gained the front→full third
step, resolving to the STORED spelling so the quantity and mana checks read one row.
The lesson extends the standing rule again: the front-face question is not a read-side
question — **a writer that keys rows by name is a join too.**

**Batch G closed the last read-side stragglers** — `screen` / `redundancy`'s
already-in-deck filters and `similar`'s shared-card intersection, the last of which feeds
the "▸ Most shared CARDS" figure G-47 tells the reader to trust when it disagrees with the
cosine, so a card the two decks spelled differently simply never counted. `similar`
intersects KEYS through a key→display map, keeping the count right without printing
lowercased keys at the reader.

**The last member — the HEADER CONSUMERS — closed 2026-08-09 (BS4-01), and how it was
deferred is the more useful half of the story.** The `#: protect:` / `#: uncastable-ok:`
consumers (`rank_cut_candidates`, `_castability`, `_weakest_cut`, both signature-theme
functions, `recommendation_row`) compared raw lowercase names, while
`header_card_staleness` — the gate built to catch a dead header entry — joins on
`_ms_key`. So a header naming a DFC by its other face was a disabled instruction that the
gate certified as healthy: **a gate vouching for the thing it exists to detect, which is
strictly worse than no gate**, because the green check is itself the evidence of health.

It was left open on a measurement: zero live instances, all 14 DFC-bearing headers using
the full spelling. That measurement was taken 2026-08-07. **Deck 66 was drafted 2026-08-08
with `#: protect: Eddie Brock` against a line storing `Eddie Brock // Venom, Lethal
Protector`, and the count was wrong the next day** — the deck's own title card sat in its
cut ranking, and the staleness sweep reported the roster clean throughout. A
zero-instances count is a fact about a moment; the code property is whether the join can
ever be wrong, and that had not changed. **Defer on the mechanism, never on the census.**

The fix normalizes at the READER rather than per call site: `deck._header_card_keys` is
the one home both headers share, returning `_ms_key` keys, and every consumer keys its
side. Verification worth keeping: the whole 97-deck roster was A/B'd against a pre-fix
copy of `scripts/`, and **exactly one deck changed (66), with zero tier floors moved and
zero uncastable counts changed** — the `uncastable-ok` half is the one that can raise a
floor by exempting a card, and it had no live instance, so nothing silently re-graded.
Four tests pin it, three of which were confirmed to fail against the pre-fix code.

**Batch A/B of the same scan closed five more members in one pass**, all the raw-name
join shape: the swap CUT side (`_cards_after_swap` / `_swap_edit_lines` /
`_do_swap`'s protect guard — a front-name cut of a full-name-stored card refused with
"not in deck" while the ADD side had been `_ms_key`-matched since BS-05), the flex
auto-retire's add/cut/maindeck comparisons, both role fillers' already-in-deck filter
(a deck was offered its OWN maindecked DFC as a 0-wildcard filler — 25 rows roster-wide),
`card.py`'s in-decks join ("in decks: (none)" for five owned, played cards), and
`wishlist._is_land`'s whole-type-line scan (a back-face `// Land` god ranked — and was
bought in a live `--budget` — as a phantom manabase upgrade). The remaining structural
closure: `deck.load_card_meta` and `wishlist.load_pool_index` were the last two loaders
aliasing IN-pass; both now use the second-pass `lib.alias_front` and are REGISTERED in
`check_dfc._ALIASED_LOADERS`, so the behavioral anchor exercises every member.

**Typed names normalise their separator first (2026-10-20, tooling batch 1).** `Insult /// Injury` — the
three-slash spelling a paste or a hand-typed list often carries — matched no printing and kept the slashes
in its `_ms_key`, so the front-face key never reached the pool. `lib.normalize_card_name` collapses any run
of slashes to ` // ` (and extra whitespace), and `_ms_key`, `_printing_of`, `_resolve_card_name` and the
`swap` inputs call it first.

**A bare `//` inside a name is part of the name (2026-10-20, tooling batch 5).** Batch 1's first
`normalize_card_name` collapsed EVERY run of two or more slashes, so the real card "SP//dr, Piloted by Peni"
(decks 65 and 84) became "SP // dr…" and keyed as "sp" — its printing lookup failed and every `_ms_key` join
mis-read it. Found because `wildcards --by-set`, which joins through `owned()`, disagreed with a direct
`_ms_key` count by exactly that card. Only a run of three or more slashes, or a `//` already touching
whitespace, is normalised now; a test pins SP//dr.

## [G-64] A reanimator's uncastable bombs are not a build error — `#: uncastable-ok:`

**The measurement that made this a rule.** Deck 52a is a mono-black true reanimator: it
discards or mills a bomb it cannot cast and cheats it onto the battlefield. Adding ONE
five-colour card to it — Cosmic Spider-Man, a 5/5 with flying, first strike, trample,
lifelink and haste, which is exactly what you want to reanimate — produced this:

| | before | after |
|---|---|---|
| `castability` | PASS | **FAIL — 1 uncastable** |
| `preflight` | READY | **BLOCKED** |
| metrics floor | **A** | **C** |

Three tier bands and a blocked pre-commit gate, for a card doing its job. The tooling had
no term for "intentionally uncastable", so it read the archetype as a misbuild.

**Why opt-in and per-card.** Most uncastable cards genuinely are mistakes — a stray from a
mis-typed name, an off-colour card left behind after a colour change, a hybrid misread.
Weakening the default would lose all of that. `#: uncastable-ok: A; B` is the author making
a specific claim about specific cards, structurally the same as `#: protect:` naming
signature cards the tooling must never propose cutting. Semicolon-separated for the same
reason: card names contain commas.

**Nothing disappears.** `_castability` returns the exempt cards as a fourth list,
`intended`. `deck.py mana` prints them under `◆ Intentionally uncastable`, and `preflight`
appends `(+N intended, exempt)` to a PASS. G-52 — a verdict surface must print its evidence
— applies here as much as anywhere: the reader still needs to see that the deck contains
cards it cannot cast, they just should not read as failures.

**A second bug fell out of building this.** `META_RE` allowed only `[A-Za-z_]` in a `#:`
key, so `#: uncastable-ok:` did not parse at all — and neither did `#: based-on:`, which
**24 lines across the roster already used**. Those lines matched no meta key, fell through
to the card-line branch, matched no card, and vanished with no warning. Nothing read
`based-on`, so nothing ever noticed. The key pattern now allows a hyphen.

**The related fix, filed separately as F-16 and latent for a cycle.** `tier_band` returned
`"C"` outright on any stray rather than capping at it, so a deck whose measurable floor was
D got *raised* by holding a dead card. "Caps" is what the docstring and the tiering rubric
both always said; only the code disagreed. Roster sweep after the fix: **0 decks change
floor**, exactly as F-16 predicted when it was filed as latent.

## [G-65] A deck line's `(SET) COLLECTOR#` was validated by nothing

**The hole.** INV-04 asserted that a deck line PARSES. It said nothing about whether the
printing on that line exists. Every ownership and legality join keys on the card NAME, so
the set and collector fields were decorative to the tooling — while being load-bearing in
the Arena import block the same tools EMIT.

Demonstrated with a set code that does not exist:

```
1 Eaten Alive (ZZZ) 172
  deck.py legal      ->  ✓ No construction issues for standard
  deck.py check      ->  1 / 1   Eaten Alive (ZZZ)          <- reports it OWNED
  deck.py preflight  ->  Verdict: READY
  check_all.py       ->  All invariants hold. ✓
```

A deck file could be integrity-clean and un-importable at the same time. **Not
hypothetical**: deck 52 was written with `1 Eaten Alive (FDN) 610` when the real collector
number is 172, and nothing complained. It was caught only because `deck.py resolve` was run
separately and the numbers happened to be compared by eye.

**Why the rule is split hard/soft, and why basics are exempt — measured before deciding.**
A first pass over all 78 deck files found 153 mismatches. The breakdown decided the design:

- **98 basic lands.** Arena prints several arts per set — `Swamp (MSH) 291` and
  `(MSH) 292` are both real — while the pool carries one representative. A hard rule
  without an exemption would have failed **61 of 78 deck files on basics alone.**
- **28 lines with no printing stated.** Legal, if under-specified. Skipped.
- **27 non-basic mismatches** across 15 decks, and these are the real signal:
  `Explosive Derailment (DFT) 130` when the card is `(OTJ) 122`; `Mechan Navigator
  (DFT) 48` vs `(EOE) 64` in two decks; `Burst Lightning (SOA) 41` and `(DMU) 132` vs
  `(FDN) 192` in three; `Vampire Nighthawk (FDN) 186` vs `(FDN) 757` in four.

Some of those 27 may be legitimate alternate printings the pool does not carry — the pool
keys ONE printing per card by construction — which is why the collector-number check is a
WARNING. The set-code check is HARD because a code appearing in no card anywhere cannot be
right, and because it was measured at **zero roster hits** first: a check that fails
nothing today can safely be made hard.

### A basic's set code, board lines, quantity 0, and a verbatim `--fix` (scan #11 Batch 2, 2026-10-02)

- **Basics (BS11-04).** `printing_problems` skipped basics entirely, so `5 Forest (ZZZ) 193`
  passed INV-04 and `resolve --check` while `resolve --fix` — which had its own basics
  loop — proposed a correction for the same line. The SET-code half now applies to basics
  (the collector-number half stays exempt), and `--fix`'s private loop is gone.
- **Board and zero lines (BS11-05/73).** A pasted `Sideboard` block in a deck file was
  counted as maindeck (65 cards, every gate green), and `0 Shock` passed INV-04 while
  `consistency` priced it at 100% and `cuts` offered it as the top cut. Both are malformed
  lines now; `parse_deck_file` also stops counting board lines.
- **`resolve --fix` (BS11-11).** It rebuilt each line from parts — re-casing the name from
  the index, dropping indentation, re-spacing the comment — and accepted any filesystem path
  on `--apply`. It now replaces only the `(SET) #` span and writes a roster deck id only.

### Choosing a printing (2026-12-30)

The owner asked whether a deck could name the artwork they want. It could not: the repo knew
one printing per card, so any alternate from the pool's own set warned forever, one from a set
no other card came from failed INV-04, and `resolve --fix` rewrote either back to the default.
G-65's rule against typing the fields had no sanctioned way to change them on purpose.

- **`card-printings.csv`** is Scryfall's `game:arena unique=prints`: 21,565 printings of 16,466
  cards, 2,752 of which have more than one. It answers "is this real?" and feeds no score, role or
  legality. A missing `arena_id` is NOT evidence a printing is off Arena (the owner's own exports
  include AA1/AA2 cards without one). 37 rows numbered like `184★` are dropped: a deck list
  cannot carry the star. `make refresh` runs the builder after the pool; it reuses a list under
  30 days old unless the pool holds a newer card. It is committed, so CI judges the same printings.
- **`known_printings` reads it as a third source**, so INV-04, `resolve --check`, `--fix` and
  `wishlist --add` all accept a chosen printing with no change of their own. `--fix` only ever
  touches a line that function rejects, which is why a choice survives it.
- **`deck.py set-printing`** copies the fields from the list, never from what was typed. A bare set
  code works when that set holds one printing; a refusal writes none of the batch. It writes no
  recommendations row: the art is not a deck-building decision (G-56).
- **Ingest.** `import_arena.merge` keyed on the printing, so importing a deck that names an
  alternate added a second library row and the owned total (summed across printings) read 2 for a
  real 1. A line in a printing the library lacks now proves only that the card's TOTAL reaches the
  paste's total, and only the shortfall is added.
- **One line per artwork (2026-12-31, the owner's ask).** Reprints share Scryfall's illustration id,
  stored as `Art` (its first 8 characters; a double-faced card's is its front face's). Of 20,500
  nonbasic printings 1,826 repeat an artwork, and 1,067 of the 2,740 cards with several printings
  have only one art. `deck.art_groups` groups on (Art, Look), so a showcase or borderless frame of
  the same painting stays its own choice. The line is named by the printing decks already use, else
  an owned one, else the default. **The repeats stay in the FILE**: an Arena export can name any of
  them, and dropping one would make a correct deck line warn. The Builder lists one entry per
  illustration already, so a deck line naming a REPEAT of a listed art had no entry marked in use
  (three of four boards held one); `ds` maps it.
- **Unverified:** what Arena itself does on import. It reads the set and number and one player
  report says it sometimes substitutes another version you own; a same-set showcase may be a
  cosmetic style rather than a printing. Neither changes which cards the deck holds.

## [G-66] Nothing counted whether a deck holds targets for its own gated effects

**The question no command answered.** A card whose text names a resource — "return target
creature card with mana value 4 or less", "sacrifice an artifact or creature", "eight or
more permanent cards in your graveyard" — is worth exactly as much as the number of cards
in THIS deck that satisfy it. Every scoring model in `deck.py` grades a card in ISOLATION,
so that number was invisible to all of them. `engines` looked closest but answers a
different question: it grades enabler↔payoff by synergy TAG, not by arithmetic on the gate.

**What it cost.** The single most important finding of the deck 52 build — the concept pile
held **24 ways to return a creature against 8 creatures worth returning** — came from a
script written by hand for that one occasion. Nothing in the toolkit could produce it, and
the whole deck plan changed once it existed. G-61 records four separate dismissals that
were overturned by exactly this kind of count, and states the fix as a HUMAN discipline
("state the count, then decide") precisely because nothing automated it.

**What it reports.** Per gated card: the resource its text names, and how many cards in the
list supply it. `✗ NOTHING` is a dead card. `⚠ short of N` means a stated threshold is
unmet. `⚠ thin` fires at ≤3. Counts exclude the card itself — a sacrifice outlet is not its
own fodder — and exclude lands unless the gate is about lands.

**The recursion row reports the count that actually decides something.** "How many creature
cards can I return" is nearly all of them and carries no information; what mattered on deck
52 was how many are MV 5+, i.e. big enough that cheating them in gains real mana. So the row
reads `creature cards to return (9 at MV5+)`.

**One rule was written and deleted, which is the point worth keeping.** A generic "cards to
discard" gate reported **35 for every discard outlet** in a 60-card deck — "you have a
hand", true of every deck, decisive for none. That is the same saturation failure already
recorded for `suggest`'s Decks column (99%, G-28) and `cuts`' protect keep-boost (87%,
G-09). **A gate earns a row only when the resource can be SHORT.** A test now forbids the
rule returning.

**2026-08 residual, found by deck 58 (Treasure Planet): the counter sees CARDS, and a token
economy's resource is TOKENS.** The Jund Treasure deck's whole engine mints artifact tokens
(Treasures, Meteorites, Landers, Maps — 14 producer cards), and `targets` reported its two
artifact-sac payoffs as `⚠ thin — 1 artifact to sacrifice`, counting the one nontoken
artifact in the list. No list scan can see tokens, so the flag is structural, not fixable
by a better pattern. The mitigation is editorial: a deck whose gated resource is tokens
must say so in `#: notes:` (58 does), because a reader who trusts the flag would cut the
deck's best payoffs.

### 2026-09-09 — the TOKEN residual is closed, and how it stayed open

The residual this section carried read: *it counts CARDS, so a TOKEN economy reads
false-thin — deck 58's artifact-sac gates reported "1 artifact" against 14 token producers;
a deck whose resource is tokens must say so in its `#: notes:` or the flag invites a bad
cut.*

That remedy is the tell. It asked the **deck** to document around a **model** bug, and it
survived a year because the only reader was `deck.py targets`, where a human sees the card
list beside the number and silently corrects it.

Wiring `unmet_gate` into `suggest`'s craft table removed the human. The token miss
immediately became the **dominant false family there — 17 of the 25 hits that survived the
other two fixes** — because a ranking surface repeats a false positive on every row instead
of showing it once.

`_makes_token` now counts an artifact- or creature-token PRODUCER as fodder for
`sac_a` / `sac_c` / `sac_ac`. Roster diff on `deck.py targets`:

| measure | before | after |
|---|---:|---:|
| gate rows across 113 decks | 416 | 416 |
| decks whose counts changed | — | 32 |
| `✗ NOTHING` rows that became satisfied | — | 1 |
| new `✗ NOTHING` rows | — | 0 |
| deck 58's artifact-sac gates | 1 | 17 |

Row count unchanged means no gate appeared or vanished; only the counts got more honest.

**The general rule it earned: a report-only residual is priced at the surface that reads
it.** Wiring the same primitive to a ranking surface re-prices every residual it carries, so
"acceptable, it's report-only" expires the moment a second caller ranks on it.

**Live residuals.** Gate patterns match reminder-STRIPPED text, except the library-search
family (`_TARGET_KEEP_REM` — `lib_type`, `basic_any`, `basic_named`), because a keyword's
fetch rider is written ONLY in its reminder and a global strip would have deleted G-75's own
worked example silently. And a generic "create a token that's a copy of that creature" is
not counted, because what it copies is unknowable here.

**BS11-70 (2026-10-02).** `target_counts` typed each card from the whole `Front // Back`
line. A Saga that transforms into a creature counted as a creature card to return; an
Adventure creature (`Creature // Sorcery — Adventure`) failed the permanent-card test; and an
`Artifact // Land` read as a land and was skipped as a gate source. A card in a library or
graveyard has only its front face's characteristics, so the type is the front face's now —
the same reason `mv` already was. 67 gate counts moved across 18 decks.

**2026-10-06 — the MV-cap gate read the OPPONENT's permanents.** Re-measuring
`unmet_gate` at `redundancy` (the one caller never measured at its own surface, per G-40)
found 5 gate flags roster-wide, 3 of them Pest Control: "Destroy all nonland permanents
with mana value 1 or less" read as "creature MV ≤1 in the yard — 0". The `mv` gate was a
bare `mana value (\d+) or less`, which matched 249 pool cards; 160 are removal, cast
restrictions or opponent-spell triggers. Narrowed to "creature card(s) … mana value N or
less" (also "creature or Spacecraft card") or "creatures you control with mana value N or
less" — 89 pool cards. Roster `targets` rows with an MV gate: 83 → 47. Of the 15 distinct
dropped gates, 8 were removal (correct) and 7 were typed NON-creature card gates
(Primary Research's "nonland permanent card", Daring Waverider's "instant or sorcery
card", Tezzeret's "artifact card"), which had been counting CREATURES — a wrong number
replaced by none. A typed-card gate that counts the right type is the follow-on.
`redundancy`'s gate flags after: 2, both Eddie Brock, both real.

**2026-10-09 — the type-named gates matched SUBSTRINGS.** The `lib_type` (library search
for "a Plan card") and `gy_type` ("Elf cards in your graveyard") branches tested
`want in type_line`, so "Plan" matched every **Planeswalker** and **Plant**: deck 11's The
Masters of Evil reported three Plans to tutor against a real two, counting Liliana,
Dreadhorde General. Both branches now go through `lib.type_matches` (whole words, BS11-39).
Measured: of the 29 distinct words these gates capture across the pool, `plan` was the
only one a substring test mis-read (95 pool type lines); the roster diff was **1 of 407
target rows** (deck 11, 3 → 2, verdict unchanged at `⚠ thin`). A static guard for
`<var> in <type line>` was considered and not built: the 56 remaining `in` type tests all
use fixed card-type literals, and the one variable-needle site left
(`_grant_scope_matches`) iterates a fixed tuple of card types, so a scan would flag only
false positives.

## [K-14] A draw clause behind an activation cost was invisible to the role tally (fixed 2026-08-07)

`classify_roles` decides "Card advantage" from `_ROLE_PATTERNS`, and **every pattern in
that bucket is TRIGGER-shaped**:

```
\bwhenever\b[^.,]{0,80}?, [^.]{0,60}?draws? a card
at the beginning of (?:your|each|the) (?:upkeep|end step|…)[^.]{0,60}?draws? a card
draws? (?:two|three|…) cards?          draws? cards? equal to        \binvestigate\b
exile the top card of your library[^.]{0,40}\. you may play (?:it|that card)
```

There is no pattern for a card-draw clause reached by PAYING something. So all of these
score zero card advantage:

```
+1: Draw a card.                          {T}: Draw a card.
{2}{U}, {T}: Draw a card.                 {1}, Sacrifice this artifact: Draw a card.
```

while `Whenever this creature attacks, draw a card.` scores `{Card advantage, Payoff}`.
The difference is purely the grammar of the sentence, not the effect.

### The measurement (2026-08-07)

Sweeping the pool for a `<cost>: … draw a card` shape, then excluding lands (whose
activated draw is arguably not the same thing) and loot effects (deliberately excluded by
`_LOOT_RE`), and keeping only cards that score NO card advantage:

- **187 pool cards**, of which **24 are planeswalkers**
- **at least 12 on the roster**: Aether Syphon, Charging Strifeknight, Ice Cream Kitty,
  Kingpin's Enforcers, Lunar Convocation, Professor Dellian Fel, Professor Zei, Ravenous
  Amulet, Spectral Sailor, Technodrome, Vampiric Rites, Wrench

"At least" is exact: the sweep's own regex stops at a sentence boundary, so **Chandra,
Spark Hunter is missed by the measurement of the bug she demonstrates** — her clause is
`+2: You may sacrifice an artifact or discard a card. If you do, draw a card.`, and the
draw sits in the next sentence. `classify_roles` returns `{'Removal (spot)'}` for her, and
even that comes from the `−7` emblem's "deals 3 damage to any target", not from anything
she does on the turn you cast her.

### The cost, on a real swap

Deck 58 Treasure Planet, `-Elvish Archivist +Chandra`. The quality guard reported
`⚠ card advantage dropped (4→3)`. Both halves of that are backwards:

- Archivist's draw half is *"whenever one or more ENCHANTMENTS you control enter, draw a
  card"* — trigger-shaped, so it counts — and deck 58 runs **two** enchantments, so it was
  close to dead.
- Chandra's `+2` draws **every turn**, unconditionally, and counts for nothing.

The mirror image showed up in the same batch: interaction read 8→9 in deck 58 and 14→15 in
deck 10, both from her `−7` emblem parsing as removal — an ultimate that will be activated
in a small fraction of games counted as a full removal spell.

**The habit:** a ⚠ card-advantage regression on a swap involving a planeswalker or an
activated-draw engine is UNPROVEN, not a verdict. Check whether the added card's draw is
cost-shaped before accepting it, and record the reasoning in the deck's `#: notes:` (58 and
10 both do) so the next pass does not re-derive it. This is K-12's CONNIVE case one level
down — same failure, different grammar — and a G-67 whitelist miss: never an error, never
an over-count, always a silent UNDER-count.

### The fix (2026-08-07), and why its shape matters more than its content

Two patterns were added to the `Card advantage` bucket, plus one clause to `_LOOT_RE`. The
justification is not new — an activated ability is repeatable BY CONSTRUCTION, which is
verbatim the argument the `whenever …, draw a card` pattern already rested on. What needed
care was not *whether* to widen but *how far*, because this bucket has never produced an
over-count and the change had to keep it that way.

**Three exclusions, each taken from a rule the module already stated rather than invented
for the occasion:**

| exclusion | why | the rule it comes from |
|---|---|---|
| `(?m)^` line anchor | oracle text puts each ability on its own line, so a cost quoted inside REMINDER text is mid-line — every Clue and Blood token maker quotes `{2}, Sacrifice this artifact: Draw a card` and must not pick up the role from the quote | new, and the only genuinely new one |
| `discard` in the cost span | `{T}, Discard a card: Draw a card` (Charging Strifeknight, Professor Zei) is RUMMAGING — card-neutral | `_LOOT_RE`, one clause over; the only difference is which side of the colon the discard sits on |
| `sacrifice this` in the cost span | `{2}, Sacrifice this artifact: Draw a card` consumes the source, so it is a ONE-SHOT single draw | the cantrip rule this bucket already implements ("a one-card draw is deliberately NOT counted") |

The third is the one that mattered most, and it was found by measuring rather than by
reasoning. Counting self-sacrifice draws would have swept in the common
`{4}, {T}, Sacrifice this land: Draw a card` tapland cycle and taken the change from **24
decks to 58** — a roster-wide re-grade driven by flood-insurance lands. An ability-word
prefix (`Delirium — {2}{U}, {T}: Draw a card`) was added after a separate measurement showed
it changes the final answer for exactly THREE cards: Raving Visionary, Jodah's Codex,
Thought Shucker. Re-run that measurement if the prefix is ever loosened.

**`_LOOT_RE` gained the singular pair** — `draw a card, then discard a card`. Its comment
used to say connive "never counted in the first place", which was true only because nothing
matched a bare "draw a card" at all. The moment a cost-shaped pattern landed, Bag of
Holding, Collector's Vault, Agna Qel'a, Merfolk Looter and 74 others would have scored as
draw engines. The invariant is now true by construction instead of by accident.

### The measured result

Roster-wide before/after, per the K-12 mandate:

- **card advantage: 18 decks up, 12 down, 65 unchanged.** Every one of the 12 decreases is
  a looter losing a role it should never have had (Gran-Gran, Silvergill Peddler, Emet-Selch,
  Mechan Navigator). Deck 22's figure fell 11 → 8 and its `#: tier:` claim that the draws are
  "a real engine, not a pile of cantrips" went from asserted to measured.
- **interaction: unchanged on all 95 decks** — the change touches one bucket.
- **tier floors: ZERO moved.** This is the property that made the change shippable at all.
  CLAUDE.md keeps the protection axis and the X-cost advisory REPORT-ONLY precisely so a
  measurement change cannot silently re-grade the roster; a widening that DOES feed
  `tier_band` has to clear the same bar, and this one was checked before it landed rather
  than after.
- **16 decks had a stale `#: tier:` figure afterwards** and were re-grounded in the same
  commit. The largest is deck 42a at 4 → 8 — sacrifice-for-value IS that archetype, so the
  deck most exposed to this blind spot was the one built entirely on it. Deck 21a's 3 → 5
  removed one of the two weaknesses its sub-floor letter rested on, and is flagged in-file
  for a HUMAN re-grade rather than re-graded automatically.

Seven tests pin the behaviour, every fixture written from a card's real oracle text with its
newlines intact — a paraphrase would not exercise the line anchor, which is the whole
defence against the reminder-text over-count.

### The 2026-08-19 pair, found by reading the POOL corpus-wide (BS6-10)

The four holes closed earlier that day came from working `check_roles.py`'s zero-role
**roster** backlog end to end. That list is scoped to cards you OWN or run — which is the
right scope for a radar about your decks, and the wrong one for the recommender, whose
candidate set is the whole pool. Sweeping all 16,067 pool rows instead surfaced two more,
and both are on **`Removal (spot)`, i.e. the interaction axis `tier_band` actually grades**
— unlike the anthem hole above, which was invisible precisely because anthem is not graded.

| templating | example | uncounted |
|---|---|---|
| `Enchanted creature gets -N/-N` (removal Aura) | Dead Weight, Debilitating Injury, Mire's Grasp | **20** |
| `destroy target attacking or blocking creature` | Divine Verdict, Sudden Strike, Puncturing Light | 6 |
| `destroy target <colour> or <colour> creature` | Deathmark | 7 |
| `destroy target non-A, non-B, non-C creature` | Power Word Kill | 1 |

The last three are one root cause: the main pattern's adjective run is `(?:[a-z-]+ ){0,2}?`,
which covers `target TAPPED creature` but not a coordinated qualifier LIST — "attacking or
blocking" is three words, and "non-Angel, non-Demon, non-Devil, non-Dragon" is four with
commas `[a-z-]+ ` cannot cross.

**The Aura hole is the instructive one, twice over.** First, `enchanted creature can't attack
or block` (Pacifism) was ALREADY in this bucket, so the repo had long since decided a
neutralizing Aura is spot removal — the shrink-the-creature twin simply was never written.
Second, the non-Aura templating of the identical effect (`target creature gets -N/-N`) is
fully covered: **120 pool cards, zero misses.** Same effect, one noun covered and its sibling
not, which is this rule's signature. And it is a live **K-09** violation, which is how it was
found at all: `tag_synergies` tags Dead Weight `removal` while `classify_roles` returned
nothing, so the two models disagreed about the same text.

### Why both patterns are ADDITIVE rather than a widening

The obvious fix — raise the shared adjective run from `{0,2}` to `{0,5}` — was rejected. It
re-scores every removal card in the pool at once, and BS2-06 is the record of what a silent
OVER-count costs (89 player-only burn cards read as spot removal; 17 decks over-reported the
graded axis). Requiring **at least three** qualifier words instead makes the new pattern
strictly additive: anything the existing run already reaches is out of its scope, so the
roster diff attributes every change to it.

Both false-positive classes were measured against the whole pool before shipping, not
reasoned about:

- **The graveyard ZONE.** `land` and `creature` are both in `_PERM_TYPE`, so without a
  lookahead "exile target card other than a basic land card from an opponent's graveyard"
  (Kotose) and "exile target red, white, or black creature card from your graveyard"
  (Offspring's Revenge) read as removal — graveyard hate and a recursion cost, neither an
  answer to a permanent. `[^.]{0,40}` keeps the guard inside one sentence, so plain "Destroy
  target creature." is untouched. 13 matches → 11 with the guard, both drops correct.
- **`enchant creature you control`.** Craving of Yeenoghu is a BUFF Aura on your own creature
  whose recursion clause perpetually gains `"Enchanted creature gets -1/-1."` It was the only
  false positive in 23 matches. The guard must NOT catch Duskmourn's Domination, whose "You
  control enchanted creature" is a Control-Magic steal — a real answer — written in the other
  word order, which is why the guard is a literal phrase rather than a colour-of-controller
  test.

### The measured result, and the residual that is the real work

K-14 roster diff over all 113 decks: **0 decks moved a graded axis, 0 tier floors moved.** No
deck currently runs one of the 29 cards, so the entire value is upstream, in what the
recommender can see: `deck.py suggest 38 --interaction` reports "current interaction: SHORT
(3 < 5)" and previously answered with four mythics and three rares, because a 1-mana common
that fixes the deficit was not in the candidate set at all.

**The residual is bigger than the fix and is a TAXONOMY question, not a pattern one.** 124
pool cards neutralize rather than destroy and carry no interaction role: **83** tap-down
(`doesn't untap during its controller's untap step`) and **41** `loses all abilities`. Six
decks are live-affected today — deck 15 by 2, decks 16 / 27 / 32 / 38a / 38 by 1. None
crosses a band right now, but **deck 38 sits at interaction 3, exactly the B floor**, so one
cut on that axis grades it wrong in the other direction. Adding a bucket re-scores every deck
running the type, which is why it belongs with the Equipment question as a decision taken
deliberately with a K-14 diff, not slipped in as a pattern fix.

Nine tests pin the behaviour, every fixture verbatim from the card.

### The neutralization bucket, closed 2026-08-19 — and the line that closes it

The BS6-10 pair above fixed two ways of writing "destroy". This is the THIRD way Magic
answers a creature, and it was the standing TAXONOMY residual this rule carried for a
cycle: you can kill it, exile it, or **turn it off**, and `_ROLE_PATTERNS` read only the
first two — while `enchanted creature can't attack or block` (Pacifism) had been sitting
in the Removal bucket the entire time. The repo had already decided a neutralizing effect
IS spot removal. Only half the templatings were ever written.

| templating | example | closed |
|---|---|---|
| tap-down, permanent | Waterknot, Capture Sphere, Dungeon Geists, Tidebinder Mage | 37 |
| ability-strip, Aura | Frogify, Kasmina's Transmutation, Witness Protection | 19 |
| ability-strip, targeted | Oko, Patriar's Humiliation, Resolute Rejection | 6 |
| ability-strip, anaphor | The Wondrous Wasp | 1 |

**THE LINE IS PERMANENCE, and it is the durable part of this entry.** A one-turn effect
is TEMPO, not an answer, so `doesn't untap during its controller's NEXT untap step` (Frost
Lynx, White Dragon — 35 cards) and `loses all abilities UNTIL end of turn / until your
next turn` (Merfolk Trickster, Azure Beastbinder) are excluded. That is the conservative
direction: a tempo card read as removal inflates the axis the tier floor grades on, which
is the BS2-06 failure this rule already records.

Two guards carry the same weight as the patterns:

- **`its controller's`.** The identical clause is a DRAWBACK on your own card — "Colossus
  of Sardia doesn't untap during YOUR untap step" — and 11 pool cards ride on that one
  word. Without it a vanilla drawback reads as removal.
- **`except `.** Town-Razer Tyrant's "loses all abilities EXCEPT mana abilities" punishes
  a land; it does not answer a threat.

The fourth pattern matches exactly ONE card, which is normally a smell. It earns its place
by closing an INCONSISTENCY rather than adding coverage: The Wondrous Wasp strips "for as
long as this remains on the battlefield" and Ty Lee, Chi Blocker does the identical thing
one clause over and was already counted by the tap-down pattern. Two cards with one effect
shape were landing on opposite sides of the line.

### The measured result, and where the value actually landed

K-14 over 113 decks: **6 decks moved interaction, ZERO tier floors moved, ZERO letters to
re-grade** — deck 15 by 2, decks 16/27/32/38a/38 by 1, exactly the six the audit predicted.
Deck 38 moved 3 → 4, off the B floor it had been sitting exactly on. All six `#: tier:`
rationales audited clean afterwards. `role_baseline.txt` lost two entries the fix un-zeroed
(Frozen in Ice, The Wondrous Wasp), surfaced by the baseline's own stale-entry sweep.

**The payoff is upstream, in what the recommender can see, and that is the general lesson.**
Blue's removal is largely neutralization, so it was invisible to the one command that
exists to fix an interaction deficit: `deck.py suggest 47 --interaction` now surfaces Sleep
Magic, Charmed Sleep and Witness Protection — and the last of those is already OWNED. A
whitelist hole on an axis costs you the recommendation long before it costs you a grade.

### THE NEW RESIDUAL, and why the permanence rule does NOT transfer to it

`target creature gets -N/-N` is covered (120 cards). `target creature gets **+N/-N**` is
not: **5 pool cards** — Nameless Inversion, Auger Spree, Lash of Malice, Flowstone
Infusion, Desperate Measures — score no interaction role at all.

Do not fix this by extending the permanence rule, because the rule inverts here. A
toughness reduction that lasts "until end of turn" still KILLS, and a dead creature does
not come back at cleanup — so unlike an ability-strip, the temporary version does
permanent work. `Auger Spree` is a removal spell in a way `Merfolk Trickster` is not,
despite both saying "until end of turn". Any pattern for this family has to be written
against LETHALITY, not duration.

All five were already sitting in `tag_role_baseline.txt` — the tagger's `gets [+-]?N/-N`
rule caught them, the classifier did not, so the disagreement sweep carried them as
worklist entries rather than losing them. That is the sweep doing its job on the first
hole discovered after it was built.

**CLOSED the same cycle**, and the way it closed is the part worth keeping. The pattern is
scoped to the TARGETED spell, because 23 of the 29 pool cards carrying a `+N/-M` clause are
firebreathing-style self-pumps on your own body ("{U}: This creature gets +1/-1") — the same
drawback-vs-answer split `its controller's` handles for tap-down, one family over. With
`target … creature` plus a `you control` guard: 5 matches, zero false positives, and the
baseline pruned from 143 to 138 by its own stale-entry pass.

**The AURA form is deliberately left unclassified**, and this is the honest kind of residual.
Immolation ("Enchanted creature gets +2/-2") reads as removal; Mogis's Favor ("+2/-1", with
an escape cost) reads as a pump you put on your own creature. Two cards, opposite intents,
identical shape — no regex separates them, and inventing a rule that picks one would be
guessing rather than measuring. Grade those two from the card.

**And the transferable lesson is about rule REUSE, not about pumps.** The neutralization
patterns immediately above rest on PERMANENCE, and reaching for that rule here would have
been wrong in the other direction: it would have excluded exactly the cards that belong.
When a new family looks adjacent to one you have already solved, ask which rule the family
takes before reusing the one that is to hand.

**Measured 2026-08-27 and NOT taken: a "token engine" family.** Desert Were-Worm (extra
combat at total power 12) and Dragonmaster Outcast (a 5/5 every upkeep at six lands) both
score zero roles and landed in the baseline. Before treating that as two more whitelist
holes, the analogous cards were run through `classify_roles` directly: Hop to It, Head of
the Homestead and Rapacious Dragon — token MAKERS — are all zero-role too, while Lathliss
and Sally Pride DO score, and score as *Payoff / engine* for their triggers on other
events, not for the tokens they create. So the taxonomy is consistent: **token creation is
a tag, not a role; a role fires when the card pays off something else happening.** Adding
a token-engine role would not move `tier_band` (which grades interaction + card
advantage), so per the S1-04 precedent (Equipment 31, hand-attack 31 — measured, declined)
the family stays out. The two cards are acknowledged in `role_baseline.txt`, which is the
mechanism built for exactly this: a deliberate zero, on the record.

**The 2026-09-01 instance, and the reported half was the SMALLER half.** Deck 78's
`Allies at Last` — "Up to two target creatures you control each **deal** damage equal to
their power to target creature an opponent controls" — scored `['Cost reduction / cheat']`
and no interaction at all. All three damage-equal-to removal patterns were written
`dealS damage`, singular, so the PLURAL-subject templating matched nothing. It was found
by hand while grading a deck, not by a gate, and it had been quietly making every
interaction figure that deck quoted read one LOW.

Widening the verb to `deals?` moved **5** pool cards. But measuring the widening is what
surfaced the bigger hole: **`to ANOTHER target creature`**, the commonest bite/fight
templating in Magic, was excluded by both scaling patterns, which required `to target`
immediately after the size clause. The TARGET-FIRST sibling pattern one clause below had
carried `(?:another )?` since the day it was written — so the family disagreed with itself,
and the two members that were wrong were the two nobody had re-measured. Adding it took the
change from 5 cards to **15**, with **zero false positives** across the whole pool (each of
the fifteen points power-scaled damage at a target creature; the `(?!player|opponent)` guard
that keeps reach out is retained and is now pinned by its own test):

| verb only | Coordinated Clobbering, Friendly Rivalry, Terrific Team-Up, Allies at Last, Graceful Takedown |
|---|---|
| + another-target | Bolg of the North, Itzquinth Firstborn of Gishath, Breaking of the Fellowship, Garruk Savage Herald, Cosmic Hunger, Tandem Takedown, Fall of the Hammer, Mutiny, Markov Retribution, Band Together |

**K-12 diff: 4 decks moved interaction (28a 5→6, 28 7→8, 72 7→8, 78 8→9), and ZERO tier
floors moved** — which is what made the widening safe to take, and is the measurement to
run before touching a role bucket, per K-14.

Two things worth carrying forward. First, **the fix's own prose went stale by
construction**: deck 78's `#: tier:` block ARGUED this hole ("Allies at Last is removal the
classifier cannot see") as the reason its interaction figure under-read, and closing the
hole made that sentence false. The rationale audit caught it, and it was rewritten to
record the hole as history with its fix date. A model change stales a rationale exactly the
way a swap does. Second, **when a pattern family has several members, diff them against
each other** — the sibling that already handled `another` is the evidence the other two
were incomplete, and it had been sitting three lines away for as long as they had.

### Three more gate families (2026-11-02, tooling Batch F)

Each was found by a hand count in the 2026-10-08 tuning pass, the G-66 failure this table
exists to remove.

- **Mana spent** (`spent`): "whenever you cast a noncreature spell, if at least four mana
  was spent to cast it". It counts the other cards of the trigger's scope at front-face
  MV ≥ N. X spells count as 0 there, so they are listed beside the count rather than in it.
  Pool 7 cards, roster 5 rows. Deck 18's cut Ultros and Sahagin, re-probed against the
  current list, read 3.
- **Type presence** (`control`): "if you control a/another/two or more <word>". The raw
  shape matched **292 pool cards**, nearly all noise (Verges and basic-type gates, which
  G-87 owns; "a creature"; "two or more other lands"). So it counts only when the word is
  a creature subtype in the tagger's own vocabulary (K-17), Human excepted, and counts
  creatures of that type plus changelings against the stated need. Roster: 24 rows, all
  real on a spot-read. Psychic Whorl's Rat rider reads 0 in decks 44 and 44a; Beorn holds
  1 of 3 Bears in deck 88.
- **Not cast** (`notcast`): "if none of them were cast" / "enters … if it wasn't cast".
  "…cast this way" (Beseech the Mirror) is excluded. Enablers are `_UNCAST_RE` (put or
  return a creature card onto the battlefield, exile-then-return blink, a free cast,
  plot), and a card whose own text is an enabler counts itself, since Freestrider's plot
  satisfies it. **The proxy is about 3 in 4 genuine** on a 30-card sample of its 398 pool
  matches (misses: noncreature free casts, a Saga returning itself). No roster deck runs
  one today.

**Measured at the caller (G-40), and one family stopped there.** `unmet_gate` feeds
`swap`, `suggest`, `screen` and `redundancy`. With type presence included, `suggest
--unowned`'s "needs" rows on ten decks went **67 → 132**, mostly riders and cost
reductions ("costs {1} less if you control a Wizard"), where "needs" overstates a card
that still works. That family is skipped there (`_CONTROL_LABEL_MARK`) and stays in
`targets`, where the card is read beside the count. The two narrow families reach the
recommenders.

Residuals: `targets` prints counts, not the cards behind them; only the first match of a
gate per card is read (Ultros's "eight mana" clause is not reported).

### The legend-rule section (2026-11-02, tooling Batch C)

Deck 32 ran 17 legendary creatures of 24 against five copy effects that keep legendary
status, and nothing said so. A copy of your own legend is a second permanent of that name,
so the legend rule takes one of them. `targets` now prints a third section for this.
`_copy_effect_kind` reads each copy clause through `_COPY_EFFECT_PATTERNS`, the same
three templatings the `Payoff / engine` role uses (named and shared at this change, G-40).
It sorts the clause into one of seven kinds:

- keeps
- strips (the copy isn't legendary, or takes another name)
- nonlegendary-only
- self-safe (Hall of Echoes)
- card off the battlefield
- token
- opponent-only

`legend_copy_conflicts` then counts, for each keeps row, the other cards of the copyable
types in the list and how many are legendary.

**The first roster run misread four cards, all now pinned by tests:**
- Chameleon's "except **his** name is" was read as keeping the name. That false flag was deck 87's only one.
- Mirrormind Crown's "tokens that are **copies** of" skipped the object.
- Ghired and Rhys copy TOKENS, the second through the anaphor "for each creature token
  you control … a copy of that creature". They were counted against deck cards.

Two of the first ten flagged decks were false for these reasons, and the fix came before
the threshold was set.

**Calibration (134 deck files):** 37 decks run a keep-legendary copy effect (68 rows). The
legendary share of the copyable pool runs p25 0.35 / p50 0.51 / p75 0.59. A threshold of
0.67 flags 8 decks (22%): 12, 22-standard-brawl, 38, 54, 71, 78-brawl, 84 and 94. Deck 32
itself now reads 55% after its tune and is not flagged.

**Residuals:**
- A card with two copy clauses is classified by its first. None on the roster today.
- A clause naming only a creature type (Brigid's Command, a Kithkin) is counted against
  every creature.

The flag says the POOL is legend-heavy. It does not say the card is bad: Three Steps Ahead
in 84/94 is a modal spell whose copy is one of three modes.

## [G-82] A tool that rejects the form the project itself writes down

Two independent bugs found within an hour of each other on 2026-09-01, both the same
shape: **the interface disagreed with an artifact the project produces**, and in both cases
the tool reported success rather than complaining.

**`wishlist.py --add` silently dropped `--target` and `--note`.** They are query FILTERS on
`--rank` / `--budget` / `--by-set` (G-19), and argparse shares flags across modes, so
passing them with `--add` was accepted, the command printed "Added 1 card(s)", and both
cells were written BLANK. Found while wishlisting Pinnacle Starcage for deck 6 — and only
because the row was read back afterwards. What makes this a tool flaw rather than a
misuse: **`/add-wishlist`'s own recipe has "Stage 2 — Set the Target (home deck)" as a
named step, and the only ways to do it were `--suggest-targets --write` (which picks
heuristically) or "edit the CSV directly".** A documented step with no tool behind it is
the G-53 shape one layer up: not a capability nothing reaches, but a capability that was
never built while the docs described using it. `cmd_add` now stamps both onto the rows
**that run added** — never a re-add, so a hand-set Target survives — and REFUSES an unknown
deck id *before any Scryfall work*, which is parse_matches' asymmetric validation (G-74)
plus the builders' refuse-before-network-work rule. Silent no-op → written value or a
clean error; there is no third state.

**2026-10-07 — a re-add with `--target` APPENDS.** Giving Uthros Psionicist a second home
(deck 82 → `82; 32`) had no tool path: a re-add was skipped by design, so it took a scripted
CSV edit — G-77's shape, a remedy that exists only as a hand edit. "Must not clobber" never
meant "must not add": `_append_target` adds each missing id (compared through
`_norm_deck_id`, so `06` is the `6` already there), fills a blank or `—` cell, keeps
`general` / `concept: …` with the id after it, and never touches Note. Doing it exposed a
second bug the skip had hidden: the dedupe key carried the INPUT line's set/collector, so a
name-only `1 Uthros Psionicist` never matched the stored `(EOE) 84` row and appended a
DUPLICATE. A name-only line now matches a listed row of that name.

**Ten deck directories are zero-padded on disk and no by-id command accepted the padded
id.** `discover_decks` derives a core id with `str(int(...))`, so `decks/06-dead-or-alive/`
yields id `6`, while `find_deck` matched exactly — so `deck.py stats 06` answered "No deck
with id '06'" for a directory whose name is literally `06-…`. The id you read off an `ls`
was the one form the tool rejected, across `check`, `legal`, `stats`, `tier`, `cuts` and
`arena` alike. `_norm_deck_id` now strips a padded numeric prefix on BOTH sides of the
comparison, and the variant branch of `discover_decks` normalizes its digits with `int()`
like the core branch — closing a LATENT asymmetry where a file named `06a-….txt` would have
carried id `06a` against a core of `6` (no such file exists, which is exactly why nothing
caught it).

**INV-04's duplicate-id gate had to move with it.** It keyed on the raw id, so `06` and
`6` — which now resolve to the same deck — would have read as two distinct ids: the gate
built to catch "two files claim one id" would have been blind to the one new way of
creating that collision. It is re-keyed on `_norm_deck_id`, so the check and the resolver
answer the same question. **When you widen what a resolver accepts, widen the gate that
guards it in the same change**, or the gate silently narrows.

**And one mutation-testing lesson, because the first pass shipped an untested line.**
Reverting the STORED-id half of `find_deck` (`_norm_deck_id(d["id"])` → `d["id"].lower()`)
left every roster test GREEN — because `discover_decks` already canonicalizes core ids, so
that half only matters for the top-level `<name>.txt` branch, which takes its id raw. The
test that was supposed to pin the fix pinned only half of it. A monkeypatched-discovery
test now exercises the stored side. **A test written against the live roster can only
cover the paths the roster happens to use.**

### BS8-17 (2026-09-02): the gate this rule added was the next instance

`wishlist.py --add --target` refused `general`, `concept: …`, `21; 6` and `06` — the
Target column's own vocabulary, in use on 13 live rows — while `deck.py stats 06` worked;
`parse_matches.parse_manual` refused `06 L` the same way, and `deck.py feedback 06` read
"nothing recorded" for deck 6 with an unknown id indistinguishable from an un-tuned one.
All three normalize through `_norm_deck_id` now (`--target` also accepts the multi-id and
concept forms), `feedback` refuses an unknown deck by name, and `_status_label` /
`_audit_target_issues` read padded ids. The transferable point: a validator written
against the resolver's OLD form is exactly the drift this rule describes, one file over.

**2026-10-02 (BS11-33) — accept the padded form, store the canonical one.** BS8-17 made `06` ACCEPTED by `parse_matches --add` / `--deck` and `wishlist --add --target`, but all three wrote the typed spelling, so a match logged as `06` and one logged as `6` were two rows in `--report`, and `load_match_counts` (keyed on the roster id) missed the padded one entirely. Each now maps the accepted id to its roster spelling before writing; the wishlist joins multiple targets with `; `. The BS8-17 test asserted the padded STORAGE and was split. 0 padded ids were live in either file.

## [G-68] A `#:` header that lists card names goes stale, and nothing checked one

Two deck headers are a semicolon-separated list of CARD NAMES rather than prose:

```
#: protect: Monument to Endurance; Cool but Rude; Magmakin Artillerist
#: uncastable-ok: Rise of the Dark Realms; Omniscience
```

Both are read by the tooling as instructions. `_protected()` feeds `cuts`, which
hard-excludes those cards from its ranking and prints them above the table;
`_uncastable_ok()` feeds the castability lint and `tier_band`, exempting named cards from
a failure that would otherwise be hard. Neither reader validates that a name matches a
card in the deck — it builds a lowercased set and tests membership, so a name matching
nothing simply never matches anything.

### What that costs, measured on the two decks it was found on

**Deck 26b (found by hand, 2026-08-07).** Its `#: protect:` header named **Summon:
Bahamut**, a card the deck has never run — it went to variant 48a in the pivot the deck's
own `#: notes:` block records. Two separate failures:

1. **The entry protected nothing.** If the name had been a TYPO for a card actually in the
   deck rather than a leftover, the card it was meant to shield would have been silently
   cuttable the whole time, with the header on the page saying otherwise.
2. **It inflated a number a human reads.** `stats` and `tier` both print
   `⚠ ZERO protection, but #: protect: names N build-around card(s)` — 26b reported
   **five against a real four**, inside the exact sentence its `#: tier:` block uses to
   argue why the deck is capped at B. A reader checking that argument would have been
   checking a wrong figure.

**Deck 56 (found by the sweep, the first time it ran).** The Boros core deck's header
protected **Ashroot Animist** and **Halana and Alena, Partners** — both R/G, both living
only in the Gruul variant **56a**. A mono-Boros deck was protecting two green cards it
cannot even cast. Same shape as 26b: a variant split left the parent's header behind.

### Why no gate could see it

This is the project's recurring shape — a capability that exists and is never reached
(G-53) — one layer over from where it usually appears:

| what it checks | what it reads | sees a bad header entry? |
|---|---|---|
| INV-04 | deck card LINES, `(SET) COLLECTOR#` | no — a `#:` line is not a card line |
| `tier --audit-rationale` | `#: tier:` / `#: archetype:` PROSE | no — scoped to those two headers |
| `flex_staleness` | `#~` flex lines | no — different block |
| **nothing** | **`#: protect:` / `#: uncastable-ok:`** | — |

The three sibling sweeps ran on every `check_all` while this one did not exist. Note that
`protect` and `uncastable-ok` were already exactly parallel in FORM (semicolon-separated,
because card names contain commas, and both documented that way in `_protected`'s and
`_uncastable_ok`'s docstrings) — the parallel just never extended to validation.

### The fix

`deck.header_card_staleness(path)` → `[(header, name)]`, swept roster-wide inside
`check_all` as a SOFT warning. Soft because pruning a header is an editorial call: a stale
entry might be a leftover to delete or a typo to correct, and the tool cannot tell which.

The name join goes through **`_ms_key`** (G-63), which is load-bearing rather than
decorative: a header customarily names a DFC by its front face (`Ojer Axonil, Deepest
Might`) while the deck LINE stores the full `Front // Back`. A raw-name join would report
every such live entry as stale — the precise bug `_ms_key` was extracted to prevent, and
`_multiset` is the one that already made it once.

`#: uncastable-ok:` is swept alongside `#: protect:` and is the more dangerous of the two.
A stale `protect` entry disables a BOOST; a stale `uncastable-ok` entry disables a CHECK —
it exists to suppress a castability failure, so a leftover name means a genuine uncastable
card added later could be silently exempted if the names happened to collide.

Five tests pin it, including a roster-wide behavioural anchor: both known instances are
fixed, so any new hit is a regression someone introduced rather than a backlog item.

**2026-09-08 — the sweep caught a header the EDITOR broke.** Two `#: notes:` blocks were
inserted by script "before `#: protect:`", anchored on the first substring — which in decks 43
and 47 is a `#: tier:` sentence quoting the header name in backticks ("against five
`#: protect:` build-arounds"). The insert split that sentence, leaving a line that began
`#: protect:\` build-arounds…`, and `header_card_staleness` reported it in the same
`check_all` run as a protect header naming a non-card. Rule: anchor a header insert on the
real line (`^#: protect: [A-Z]`), never on the first occurrence of the string.

## [G-69] A baseline updated before the gate that reads it is a muted gate

`check_roles.py` is the radar for cards `classify_roles` scores with NO functional role.
Its contract, in its own docstring, is *"the set only ever SHRINKS, and a NEW zero gets
looked at once."* The looking-at-once is the entire value: `_ROLE_PATTERNS` is a whitelist
(G-67), its failure mode is a silent under-count, and eight such holes were found in one
2026-08 session — every one by a human reading a card.

`make postedit`, the after-every-deck-edit tail, ran:

```
python3 scripts/check_roles.py --update-baseline     # step 1
python3 scripts/build_dashboard.py                   # step 2
python3 scripts/check_all.py                         # step 3
```

and the Makefile comment explained the ordering: *"the baseline must update BEFORE
check_all or the gate warns about the cards the baseline was about to acknowledge."* That
sentence is correct about the mechanics and describes a muted radar. Step 1 consumed the
warning step 3 existed to raise, on precisely the workflow the radar was built for.

**FIXED in broad-scan-7 (S2-02): the order is reversed.** `postedit` now runs
`build_dashboard.py` → `check_all.py` → `check_roles.py --update-baseline`, and its step-3
echo says why — *"acknowledge what step 2 just reported"*. A deck edit that leaves a new
zero-role card now produces the soft warning on the run that earned it, and the same run's
step 3 clears it by name. Measured at the time: 490 of 490 zero-role cards already
baselined, so the sweep is silent on a clean tree and a firing is attributable to the edit.
The Makefile comment that justified the old order is gone with it — **that comment is the
artifact worth remembering, because it was a correct mechanical explanation of a
self-defeating design, and reading it as a reason is what kept the order in place.**

**Why it could not self-correct.** `--update-baseline` rewrites the file from the CURRENT
zero-role set — it is all-or-nothing, with no per-entry acknowledge. So it cannot
distinguish:

* one genuinely roleless new card (a vanilla body, a pure combat trick), from
* a `_ROLE_PATTERNS` edit that just re-zeroed fifty cards that used to classify.

Both are "the baseline grew." The only residual signal was an unreviewed diff of a
425-line file inside a commit that also touched decks and the dashboard, and the printed
output was a single total — a number that moves without naming what moved is exactly the
delta-blind shape K-01 documents.

**The fix keeps the ergonomics and removes the silence.** `baseline_delta()` reports what
an update WOULD change (newly-acknowledged DISPLAY names, plus pruned entries);
`--update-baseline` now always computes it first, NAMES every card it acknowledges, and
REFUSES a jump larger than `--max-new` (exit 1, writing nothing, printing the names and
the remedy). `make postedit` passes `MAXNEW`, default 8; a real bulk acknowledge is
`make postedit MAXNEW=40`, which is a deliberate act rather than a default.

**The generalization is the point.** When one command contains both an ACKNOWLEDGE step
and a WARN step over the same set, the order decides whether the warning exists at all —
and the convenience of automating the pair is what hides it. The same all-or-nothing
rewrite still sits under `check_keywords.py --update-baseline`; it is not currently
automated into a routine command, which is the only reason it is not the same bug.

**2026-09-08 — PR #169 red on main.** Three deck-71 swaps (Eluge, Fog Bank, Kitnap) were
committed after `check_all` alone; locally the three unacknowledged zero-role cards were a
SOFT warning, but `tests/test_check_roles.py::test_check_is_quiet_against_its_own_baseline`
asserts the gate is silent, so CI failed on the merge commit. `make postedit` (the commit
tail's step 3) is the acknowledge; PR #170 ran it. Two of the three were real pattern holes
(see G-67), one (Fog Bank) is roleless by design.

## [G-70] Buildability is per card NAME, never per line

"Do I own this deck" is a comparison of TOTAL need against TOTAL owned, for two reasons
that are both properties of this data rather than conventions:

* a deck file may list the same card on more than one line (two printings, or an edit
  that appended rather than bumped), and
* owned counts are per NAME, because copies are fungible across printings — the rule
  `deck.py` and `pool.py` already share.

So a per-LINE comparison asks a question nobody wanted the answer to: "is each individual
line covered by my total holding", which passes twice for a card owned once.

`cmd_check` has always done this correctly and carried a comment saying so:

```
# Aggregate copies per card first: a deck may list the same card on more than
# one line, and owned counts are per-name (fungible across printings), so the
# short/missing check must compare total-need vs total-owned, not line-by-line.
```

**A comment is not a mechanism.** Two other surfaces re-derived the same question with
their own loop and got it wrong: `app.py`'s `/decks` overview and `check_all`'s deck
buildability summary both compared each line's quantity against total owned. A deck
listing `2 Duress` + `2 Duress` with 3 owned therefore read **buildable** on those two
surfaces while `deck.py check`, the dashboard's `collect()` (which sums `need[n]`) and the
deck editor's `needFor()` all correctly read **short**. `/decks` additionally reported
`unique` as a count of LINES.

This is the shape `check_agreement.py` exists to catch — two implementations of one
question drifting — in a place it does not reach, because the drifted copies were not
functions it compares. The two that were wrong were precisely the two that had COPIED the
loop instead of calling something.

**Fixed (BS4-13) by giving the question one definition.** `deck.deck_requirements(cards)`
returns the distinct cards in first-seen order with copies summed; `deck.deck_build_gap(
cards, by_name_qty)` returns the `(missing, short)` pair. `cmd_check` calls the first — its
aggregation was extracted, not altered — and both other surfaces call the second. Verified
by cross-checking `/decks` against `deck_build_gap` for all 99 roster decks: no
disagreements.

No displayed number changed on the day of the fix, because no roster deck currently splits
a card across two lines. That is worth stating plainly: the fix is against the CASE, not
against a symptom that was visible. The case arrives the first time someone adds a second
printing of a card a deck already runs — which the editor permits and which the dashboard
and `deck.py` would then report differently from `/decks`.

**The generalizable rule:** when you are about to write a second loop over a deck's
`cards` that compares quantities against owned counts, call the helper. The first loop was
right for ten months and still produced two wrong surfaces.


## [G-71] A memoized table is shared state, and a mutating helper will mutate it

**A MEMOIZED TABLE IS SHARED STATE, and a helper that mutates its ARGUMENT will mutate
it.** `deck._file_memo` exists for a good reason — the reference CSVs were re-parsed on
every loader call, 65 decks × ~0.31s in a roster pass, which is why the rationale sweep
looked too expensive to run automatically and therefore never ran (see G-26). It takes
`check_all` from ~23s to ~4s. The cost is that every caller now receives THE SAME dict.

Its docstring acknowledged that and made a claim about it:

> Safe because every caller treats these tables as READ-ONLY — **verified by scanning all
> of scripts/ for external mutation of a loader's result**; if you ever need to mutate one,
> copy it first, since the dict is now shared.

**The scan had missed five call sites in the same file** (broad-scan BS5-13).
`fetch_missing_mana(names, mana)` and `fetch_missing_rarities(names, rarities)` write into
the dict they are GIVEN — their whole job is to fill gaps — and `cmd_stats`, `cmd_mana`,
`cmd_consistency`, `_do_swap` and `cmd_wildcards` were each handing them `load_mana()` /
`load_rarities()` directly. Demonstrated:

    >>> m1 = deck.load_mana(); m1['__probe__'] = ('{X}', 99)
    >>> '__probe__' in deck.load_mana()
    True

**Why it stayed invisible, and where it was not.** A one-shot CLI run exits before anything
else reads the polluted table, and `build_dashboard._no_network()` stubs both fetchers out,
so the published artifact was never affected. The surface that DOES notice is the Flask
editor: `/api/deck/analysis/<id>/<kind>` serves many decks from one long-lived process, so
opening deck A's Mana tab live-fetched costs into the shared table and deck B's Stats tab
then computed its curve from them — an answer that depended on what you had clicked earlier
in the session, and that disagreed with a fresh `deck.py stats B`.

**The fix** is the docstring's own prescription: the five sites pass `dict(load_mana())` /
`dict(load_rarities())`. A shallow copy suffices (values are tuples and strings) and costs
sub-milliseconds against the ~300ms parse the memo exists to avoid.

**The transferable half is about the CLAIM, not the bug.** "Verified by scanning all of
scripts/" is a statement about a moment, and it decays the instant someone adds a caller —
the same shape as G-63's "defer on the MECHANISM, never on the census" and G-53's
capability-nothing-reaches. So the property is pinned BEHAVIOURALLY now
(`tests/test_deck.py::TestMemoizedTablesAreNotMutated` stubs the fetchers with ones that
write, runs the real `cmd_*`, and asserts the shared table came back unchanged) rather than
by a second source scan — because a source scan is precisely what failed. All four pins
fail with `assert not True` against the unfixed module.


### The scan's SCOPE was the bug (BS6-01, closed 2026-08-19)

Guard (4) exists because every G-63 index bug so far was a loader nobody had listed. It
still missed four at once, and the reason was not the registry — it was the SCAN. It
looked for `csv.DictReader` plus a `card-pool.csv` cue, and every OWNERSHIP index reads
**card-library.csv**, through `lib.load_rows`. So all four sat outside a scan written to
find exactly the bug they had, while the gate reported OK.

A gate whose scope excludes the file the bug lives in is not a narrow gate, it is an
absent one. The cue sets now cover both files and both readers.

**Widening it needed two second-order fixes to stay honest, and both are reusable.**

- **A tuple-key discriminator.** The first widened run reported 8 unregistered builders,
  3 of them printing indexes keyed by `(name, set, collector)` — `app.save`,
  `validate.validate`, `import_arena.merge`. A front-face alias is meaningless for a
  printing key: that identifies one physical printing, which is INV-01's business, not
  G-63's. `_tuple_bound_names` rejects tuple keys, literal or via a tuple-bound local. A
  scan with a 3-in-8 false-positive rate is a scan that stops being read.
- **A second PROBE.** The behavioural check is `full in idx and front not in idx`, and the
  probe was the pool's first DFC — "Life // Death", which is not in the collection at all.
  So `full in idx` was False for every library-shaped loader and all four passed
  **VACUOUSLY**: registered, green, never exercised. There is now a LIBRARY probe as well,
  and a loud "alias NOT exercised" line when neither probe reaches a registered loader,
  because silence was the entire failure.

It found a live bug within minutes of being widened, which is the argument for it:
`verify_ingest.library_index` was the FOURTH library-side ownership index and was still
unaliased — the other three had been fixed by hand — so a paste naming a Room card by its
FRONT face verified as ABSENT, from the tool whose only job is confirming an ingest landed.

## [G-72] A control built in JavaScript is a control only if it goes through a11y()

**A CONTROL BUILT IN JAVASCRIPT IS A CONTROL ONLY IF IT GOES THROUGH `a11y()`.** A `<div>`,
`<span>` or href-less `<a>` carrying a click handler is invisible to a keyboard and to
assistive tech: no role, no tab stop, no Enter/Space. This project has now hit that four
times, and the pattern in WHERE is the useful part:

| where | what | found |
|---|---|---|
| `templates/collection.html` | six colour filter pips | I-01 |
| `templates/deck.html` | the four Analysis tabs | S-2 |
| `build_dashboard.py` | the roster-triage Deck cell (`<a>` with no href) | BS5-02 |
| `build_dashboard.py` | the card finder's `<span>` chips | BS5-03 |

**All three 2026-08 interface defects were in the GENERATED pages** — the two above plus
BS5-10, where `gallery.html`'s light mode painted a hardcoded `#0f1115` bar track onto a
near-white panel. That is not coincidence. `tests/test_templates.py` parses `templates/`
with `html.parser` and can assert "this element is a control"; for `build_dashboard.py` and
`build_gallery.py` the markup does not exist until the browser runs, so the file can only
be pinned by SOURCE assertions on individual named controls — and a control nobody thought
to name is unpinned by construction. The triage table's own note even told the user "Click
a deck to filter the list below" while that click was mouse-only.

**Two mechanics worth remembering.** First, `a11y(node, opts)` is the single definition of
what a control is on that page — it sets role (or preserves a semantic one with
`role:null`), `tabIndex = 0`, the aria state, and an Enter/Space handler that routes through
`.click()` so the click handler stays the only copy of the behaviour. Reuse it; do not
hand-write `tabindex` next to a listener. Second, **inside a sortable table apply it in
`onRowExtra`, not after `appendChild`**: `sortableTable`'s internal `redraw()` rebuilds
`<tbody>` on every sort click, so attributes applied once are discarded by the first sort —
which would have made the fix look correct and fail on the second interaction.

The perceptual halves (focus-ring visibility, the gallery's light palette) cannot be proven
from a file and live in Regression Scenarios 5 and 7.


**THE STATIC GATE WAS ATTEMPTED AND MEASURED UNBUILDABLE (2026-08-12). Do not restart it
from scratch — start from this measurement.** Three designs were prototyped against
`build_dashboard.py` and `build_gallery.py`:

1. Flag every `.onclick =` / `addEventListener('click'` whose target does not appear in an
   `a11y(<target>` call. **14 flags, all false.** Controls are wrapped at CREATION
   (`const pin = a11y(el('span', …), {...})`), so `a11y(pin` never appears; `$('id')`
   targets are real `<button>`s in the static HTML; overlay backdrops take a click to
   close and are correctly not focusable.
2. The same, plus declaration lookup and native-control detection. **13 flags, all false.**
   The blocker is JS variable scoping: four different `tb`, `x`, `p` and `s` exist in
   different scopes, and a regex over a Python string containing JS cannot tell them apart.
3. Markup-level rules (an `<a>` with no `href`; an element named by a delegated click
   selector without `tabindex`). Flags the two sites that ARE fixed — they are a11y'd at
   RUNTIME, so the markup legitimately lacks the attributes — plus a code COMMENT
   containing `<a>` and two `.card` ITERATION selectors.

The common cause: the a11y happens at runtime, so a markup rule flags correct code and a JS
rule cannot resolve scope. A real gate needs a JS parser, which breaks the project's
zero-dependency constraint. The only design that survives scrutiny is a baselined
delta-scan (the `check_roles` pattern), which needs ~14 acknowledged entries and inherits
G-69's acknowledge-before-warn muting risk.

**So the coverage for this class is human and scheduled**: Regression Scenario 7's keyboard
walk. That makes Scenario 7 materially more valuable than a routine perceptual check — it
is the only thing standing between this defect class and production.



---

### The next layer out: an a11y'd NODE is not a11y'd BEHAVIOUR (BS6-03, 2026-08-19)

Every instance above is a control that was never made focusable. This one is the inverse and
is harder to see: the control was fine, and a BEHAVIOUR attached to it silently was not.

`build_dashboard.py`'s `attachHover(node, name)` gives a card name a hover preview — the card
image, which is the EVIDENCE for a craft decision, i.e. G-52 in interface form. The S-7 pass
added `focus`/`blur` listeners beside the mouse ones so "the preview follows FOCUS, not just
the mouse." It has three call sites:

| call site | node | focusable? |
|---|---|---|
| `craftNameCell` — roster craft table | bare `<span class="hovname">` | **no** |
| the impact / leverage grid | bare `<span class="nm">` | **no** (the parent `.lev` card is) |
| the wishlist table | `a11y(el('span','wlname', …))` | yes |

`focus` does not fire on a non-focusable element **and does not bubble**, so the listeners on
the first two were inert from the day they were written. The feature worked at one site out
of three, and the two that failed are the craft plan and the "what does this card unlock"
grid — the two surfaces whose whole job is spending wildcards.

**What made it invisible is the shape worth remembering.** Scenario 7's step list says "focus
a wishlist card NAME to check the card image appears" — it names the ONE call site that
works. A regression scenario written from the fix rather than from the feature will keep
passing over an inert implementation indefinitely. This is G-40's lesson ("a pure-function
anchor cannot see whether a caller asks") in the interface layer, where no static gate can
reach it at all.

**The fix makes the focus host explicit** rather than adding `tabindex` blindly:
`attachHover(node, name, focusHost)`. The default host is the node itself, MADE focusable
with a `tabIndex` and an `aria-label` — what a bare span needs. The leverage grid passes its
already-a11y'd `.lev` card instead, so a second tab stop is not nested inside a
`role="button"`. Mouse behaviour is unchanged at all three sites, and a future call site
cannot inherit the bug, because the default now works.

Note this does NOT trip the redraw trap the rule above describes: `craftNameCell` is a
per-row `node:` factory that `sortableTable`'s internal `redraw()` re-invokes on every sort,
so the attributes are re-applied rather than set once and discarded.

### BS8 batch 6 (2026-09-03): three interface classes, one shape

**A state its role cannot hold (P-07).** BS2-16 correctly stopped `a11y()` erasing the
`<h2>` heading role on the nine section headers — and left them focusable headings
carrying `aria-expanded`, which the heading role does not support. A screen reader
announced "heading level 2" and no state, on what the code itself calls the page's
primary navigation. The control is now a real `<button>` inside the heading: heading-jump
navigation still finds the `<h2>`, the button announces its expanded state and owns
`aria-controls`, and `a11y(…, native:true)` skips the tabindex and the synthetic Enter/Space
handler a real button already has (binding it would fire the toggle twice). The heading
keeps `tabIndex = -1` so it is no longer in the tab order.

**Options without a listbox (P-06).** The command palette's rows were `role="option"` in a
bare `<div>` — invalid ARIA — and the input's ↑↓ selection was announced to nobody. The
body is a `listbox`, the input a `combobox` with `aria-activedescendant`, and both overlays
now carry an accessible name (the deck modal names its deck rather than announcing "dialog").

**A theme that only exists after 1.9 MB of JS (P-04).** The light palette lived solely in
`[data-theme="light"]` blocks applied by `restorePrefs()` after the body parsed, so a
light-OS visit painted dark and flipped — and stayed dark with scripts blocked. Fixed at
both ends: a head script stamps `data-theme` before the body, and `_with_light_scheme_fallback`
emits each light token block a second time under
`@media (prefers-color-scheme: light) :root:not([data-theme="dark"])` **at build time,
copied from the template's own definition**, because a hand-kept second palette is exactly
the drift this rule records. `color-scheme` is declared for both themes so native controls
match. The one-line `color-scheme` rule is deliberately NOT duplicated into the media query:
it must not override an explicit dark choice.

**Also in this batch:** global shortcuts no longer fire while focus is in a `<select>`
(BS8-20 — `isTyping` checked INPUT/TEXTAREA/contentEditable, so `t` toggled the theme on a
115-option deck picker), `syncLive` stores the payload before it claims success (P-05), and
the deck editor guards unsaved changes (P-08).

**2026-10-02 (BS11-45/47/48/52/53) — the generated page again.** The dashboard toast was not a live region (the editor templates' toasts were, and the pin read templates/ only), so every result was visual-only for 1.7s; it is pinned at the generator source now. `COLBG`/`COLFG` were dark-theme HEX constants painted through inline styles — the deck pie, the roster colour bars, an "on" colour chip — so they bypassed the `--W…--Cc` light tokens (the BS6-02 class, through `style=` rather than a stylesheet, which the token gate cannot see because no `var(--x)` was emitted); they are `var(--…)` strings now. `a11y()`'s keydown handled keys BUBBLED from a focusable child, so Enter on a leverage card's ↗ link toggled the card — it returns unless `e.target === node`. The variant-row `<button>` got the synthetic role and key handler a native control must not (the P-07 shape), and the "show all" row was a focusable `<td>` with no role or expanded state — it holds a `<button aria-expanded>` now.

## [G-73] A deck's repo name and its Arena name are different strings, and neither is authoritative

**The measurement, 2026-08-14.** The name-prefix attribution route (`"07 Earth's
Mightiest"` → deck 7) validates the leading NUMBER and nothing else, and `--apply` then
writes that guess into the deck file as a permanent `#: arena:` header, after which every
later match resolves to it with full confidence. Cross-checking the name's remainder
against the repo deck's `#: name:` looks like a free confirmation, and it was proposed as
exactly that.

It is not free. Measured over all 22 `#: arena:` headers then on the roster — **every one
of them a correct mapping** — 8 DISAGREED with the repo name under a containment test:

| Arena name | repo name at the time |
|---|---|
| 48 Doombots | Doombot Array |
| 49 Big Draco | Scaleforge |
| 26b Ancient Decay | Iron Forge — Scrapyard Tithe |
| 45 The Exiles | Exile Dividend |
| 52a Void Realm | Void Demons — Dark Realms |
| 56a Executioner's Song | One Fell Swoop — Overgrowth |
| 58 Treasure Planet | Gold Standard |
| 28 Triceraton | Dino Stampede |

The Arena names are FLAVOUR names, chosen in the client for their own reasons. A gate
would have refused a correct attribution 36% of the time — the same saturation that made
the `review` flag 0% actionable in G-07, arrived at from the opposite direction. So the
number stays the sole match key and the repo name is merely DISCLOSED next to a `name
prefix` route, with a warning that `--apply` makes the guess permanent. Disclosure over
gating, the G-38 stance for a fuzzy signal.

**The reconcile half: `parse_matches.py --sync-names --apply`.** Adopting Arena's name
into the repo removes the divergence rather than tolerating it. It reports on every run
and writes only under BOTH flags, because an `#: arena:` header is bookkeeping the tooling
owns while a deck's NAME is human-authored prose other files cite.

**That two-flag split is a 2026-08-26 fix, and the shape is worth keeping.** The helper
`sync_deck_names(text, apply=…)` had taken the parameter since it was written, and tests
covered both sides of it. What was wrong was what `main()` PASSED: `apply=args.sync_names`
on the paste path — making it the one writer in the file that ignored `--apply` — and a
hardcoded `apply=True` on the sourceless path, so the invocation whose entire purpose is
the rename could not be previewed at all. A flag that reads like "show me the renames"
performed them, and it adopted ten `#: name:` headers in one session when two had been
shown to the user. **A correct, parameterized primitive says nothing about whether its
caller asks** — G-40 one layer up, and the reason the regression tests for this drive
`main()` rather than the helper. It also runs SOURCELESS — the stored
headers already hold Arena's answer, harvested by earlier runs, so a divergence built up
over months reconciles without a paste covering all 106 decks. That is not circular: the
header is Arena's answer recorded; the sync only asks whether `#: name:` still agrees.

Four rules keep it from doing damage, and each was earned rather than assumed:

1. **Identity is the DeckId GUID.** Not the deck number, and NOT a card list — which is
   what was originally asked for. The GUID is strictly stronger: it survives every edit
   Arena permits, whereas a card list changes the moment you tune, so card-matching would
   refuse exactly the decks under active development, which are the ones most likely to
   have been renamed. It is also the only option available — nothing in this repo maps
   Arena's numeric `cardId` to a card name, and the documented extraction now strips the
   `MainDeck` array precisely because nothing reads it (G-57). A name-prefix match NEVER
   renames.
2. **Typography is not a rename.** Arena writes a curly apostrophe (`Earth's`), doubled
   spaces (`66  Lethal Protector`) and a hyphen where the repo uses an em dash
   (`Grand Lotus- Comet`). Comparison is on words only — lowercase, punctuation stripped —
   so 10 of the 22 paired decks correctly reported no change instead of churning the repo
   every run and importing the degradation. Adoption restores the em dash on the way in.
3. **The variant convention survives, in both directions.** Repo variants are named
   `<parent> — <variant>`, which G-27's rationale audit leans on ("a name forming part of
   THIS deck's own name is not another deck"). A variant adopting `Ancient Decay` becomes
   `Iron Forge — Ancient Decay`, and Arena repeating the parent is not doubled. The MIRROR
   has no automatic fix: renaming a PARENT breaks the shape for every variant beneath it,
   and those variants have no Arena GUID of their own, so nothing can rename them from
   evidence. The 2026-08-14 sync orphaned four (28a, 45a, 48a, 51a) and they were fixed by
   hand. `_variant_orphans` flags the case; it does not cascade, because composing a
   variant's new name is editorial and this tool adopts rather than composes.
4. **A rename strands prose citations.** 50 of the 106 decks are named inside another
   deck's `#:` header prose, and nothing rewrites prose automatically — the rationale audit
   reads CARD names and FIGURES, never deck names, so it cannot see this. `_name_citations`
   reports them at decision time (5 across 3 decks in the real run). Suppressed when the
   new name still CONTAINS the old one (`Unlock` → `Unlocked`, `Bird Brain` →
   `Bird Brain — Bant`), where the citation keeps reading correctly and flagging it would
   bury the real cases.

**Both warnings were blind to the GLOSS, and the citation half matched plain English
(fixed 2026-09-25).** The owner's rule that day adopted Arena's name for every deck whose
number matched, ten decks at once. Every orphan and stranded citation had to be found by
hand, because `_variant_orphans` and `_name_citations` tested the RAW `#: name:`, trailing
"(...)" premise included, and no variant or citation repeats a premise. 26
"Iron Forge (ramp into artifact bombs)" therefore flagged neither 26a nor 26b. 41 flagged
no citation, though 42 names "41 Darkforce Inversion". Meanwhile "Second Draw" was
"cited" in four decks that only say "second draw". Orphans now compare `_name_key`
(gloss-blind), and roster-wide that takes the flag from **9 to 34** variants, all 34
genuine `<parent> — <variant>` names. Citations were measured against a hand-labelled
sweep: every deck's name searched in every other deck's prose, 82 real deck→file
citations.

| Rule | Flagged | Precision | Recall |
|---|---|---|---|
| Old: raw name, case-insensitive, line by line | 53 | 58% | 40% |
| Bare name, case-insensitive | 120 | 65% | 100% |
| Bare, case-sensitive, word-bounded | 105 | 74% | 100% |
| **Shipped:** that, minus CARD names containing the deck name unless the id sits beside it, lines joined | **85** | **96%** | **100%** |
| Id-adjacent only | 58 | 100% | 74% |

Two findings came with the fix. Joining the prose lines recovered three real citations
split across a line break ("12 Drawn / Conclusions"), which the old `"\n".join` could
never match. And a VARIANT is cited by its own half ("48a Motor Pool", never "Doombots —
Motor Pool"), so that half is searched too, beside its id only: 4 roster hits, all real,
three of them the 48a citations the 2026-09-25 pass fixed by hand. The 3 residual false
hits are card SHORTHANDS ("Triceraton" for Triceraton Commander). Masking prefixes would
cost real bare citations, so they are left in.
The companion bug: Arena's "69a Bear-Wolf: Ursa Major" adopted as "Bear-Wolf — : Ursa
Major", because only " —-" were stripped after a repeated parent. `_VARIANT_SEPARATORS`
now includes the colon.

**THE DIVERGENCE REGROWS, and that is the part most likely to be misread later.** It is
generated by how decks get named in the client, not by a one-time drift, and the sync is
opt-in — so the roster is only ever as reconciled as the last run. Several docs cite the
8-of-22 measurement using examples that now read as agreements *because* the sync ran;
they are dated for that reason. **Do not read today's agreement as evidence the gate is
now safe.** Re-measure first.

**Directory slugs are cosmetic.** A deck id comes from the leading NUMBER of its directory
(`45-the-exiles` → 45) and a variant's from its filename prefix (`26b-…`), so the slug text
after the number is free-form. The slugs were re-pointed after the rename for readability
only; the convention is family-dir plus variant-suffix (`54-grand-lotus/54b-comet.txt` for
"Grand Lotus — Comet"), NOT slug-equals-name, so a variant file is slugged on its
distinguishing half alone.

**2026-10-02 (BS11-37/38) — two misses in the rename plan.** The comparison keyed both sides with `_name_key`, which drops ANY trailing parenthetical; that is right for the repo's premise gloss and wrong when Arena wrote the parenthetical, so "Foo (old)" → "Foo (new)" keyed `foo` both times and was never proposed. `_rename_key(name, current)` strips only the current name's own gloss. And `_adopted_name`'s repeated-parent strip compared letters-only keys, so parent "Dino" matched the front of "Dinosaur Party" and the variant would have adopted "Dino — saur Party"; a cut that falls inside a word is no longer a repeated parent. Neither fired on the live roster. **Residual:** the rename WARNING path still keys on `_name_key`, so it misses the same Arena-side parenthetical change.

**2026-10-06 — a paste of an OLDER copy no longer moves the header back.** With one
claimant in a paste there was nothing to compare, so `_arena_header_plan` wrote whichever
copy the paste covered — a paste of only an old copy's period moved `#: arena:` back to it
(attribution unaffected; the next newer paste moved it forward again). The plan now
compares the GUID the header already holds against the claimant by `_guid_last_played`:
the paste's own LastPlayed/LastUpdated, else the newest `matches.csv` row for that GUID.
Strictly earlier (day resolution) → status `older`, nothing written, `map_decks` prints
`<` with a one-line reason; a tie still updates.

## [G-74] The result lines cannot see what you faced or why you lost; the play-by-play sees most of it — a phone game, nothing

**The incident.** After the 2026-08-20 ingest took the record from 15 matches to 58, the
obvious next question was what the record could actually answer. Measured across all 58
rows: six of thirteen columns carried signal (`Date`, `Match ID`, `Deck`, `Result`,
`Event`, `Ended By`). `Reason` was `Success` on 58 of 58 — a literal constant. `My
Avatar` / `Opponent Avatar` are COSMETICS, not decks: `Avatar_Basic_AjaniGoldmane`
appeared 9 times because it is a common default, and reading it as an archetype is the
same misconception that once put an avatar value in a column called "Course ID" (G-57).
`Games Won`/`Games Lost` reads 0-0 on 43 rows, and even intact adds nothing — Play and
Ladder are best-of-one, so the game score restates `Result`.

So the record could say deck 35a went 0-3. It could never say *why*, or against what.

**The platform gap, which is the sharper half.** Every match in the sample showed
`"platformId": "SteamMac"` for the local seat. `Player.log` is written by the install
that played the game; a phone match writes to the phone's own sandboxed log, which Arena
neither exposes nor syncs. There is no extraction to fix and no flag to pass — phone
games are simply absent, and for a player who plays mostly on a phone the record would
be a biased sample of their own play rather than a thin one.

**The design, and the three decisions worth keeping.**

*Closed vocabulary for the loss reason.* Free text captures nuance and can never be
counted, and "which of my decks flood out" is the entire reason to record a reason. The
vocabulary is eight tokens with a free-text `note=` beside it, so the countable and the
nuanced live in different columns instead of fighting for one.

*Asymmetric validation.* An unknown DECK id is a hard reject, because it would appear in
`--report` as a deck no file backs — a phantom row reads as data. A `why` on a win is
refused, because a loss reason attached to a win is not a typo with a sensible reading.
An unknown `why` is warned about and **recorded anyway**: the vocabulary is a guess
someone will outgrow, and losing a real match to protect a list is the worse trade. The
rule generalizes — reject what would corrupt the read, warn about what merely fails to
group.

*Slug normalization on the archetype.* `Mono Red`, `mono-red` and `MONO  RED` all key
`mono-red`. Without it one archetype splits across three rows and each lands under the
20-match read floor, which is fragmentation producing the same nothing that a free-text
field produces.

**What `--add` cannot do, stated rather than hidden.** It only appends. The log path is
idempotent because Arena supplies a `matchId` to dedupe on; a hand-entered row has none,
so re-pasting lines already entered creates duplicates. The dry run printing every row is
the only available guard, and it cannot distinguish a repeat from a genuine second game
against the same deck on the same day — those are indistinguishable by construction.

**The dashboard panel is static and says so.** GitHub Pages cannot write `matches.csv`,
so the form queues rows in `localStorage` and hands back the exact `--add` lines. The
persistence is the load-bearing part rather than a convenience: the intended use is
logging a game on a phone mid-session, and without it a tab reload or a backgrounded
browser silently discards an evening's matches — the failure that makes someone stop
trusting the tool. The form's loss-reason dropdown reads `parse_matches.LOSS_REASONS`
live rather than a copy, so the page and the CLI cannot drift into disagreeing about the
vocabulary (the K-09 shape). `tests/test_parse_matches.py::TestTheDashboardFormAndTheCliAgree`
pins the emitted line's SHAPE, because nothing else connects the two modules and a
malformed line would surface only as a warning on someone's next paste.

**The `--add` vs `--annotate` split, added the same day.** The first design had one
writer. That is wrong, and the reason is worth keeping: a match Arena logged already has
a row carrying a real deck, result and date, and `--add` appends unconditionally because
a hand-entered row has no Arena `matchId` to dedupe on. Feeding logged matches through it
would have DOUBLE-COUNTED exactly the matches someone cared enough to annotate — the
subset most likely to be a deck under active tuning, so the corruption would concentrate
where the record is read hardest.

`--annotate` keys on the match id and writes only the four hand columns. That makes it
idempotent (run it twice, the row is identical), makes an empty value a legitimate CLEAR
so a wrong annotation is fixable without hand-editing the CSV, and makes an unknown id a
hard REJECT rather than a no-op — a truncated id would otherwise report success having
changed nothing. `deck`, `result` and `date` are refused outright: accepting them would
create a second, silent way to state a result, which is the "two writers, one fact" shape
that INV-03 and the `write_rows` schema guard exist to prevent one directory over.

**The page parses the log, and that is a second implementation of a question Python
already answers** — normally the `check_agreement` trap. It is acceptable here only
because of a containment property: the page reads the block ONLY to label rows for a
human, and every line it emits carries the match id and the four hand fields, never a
deck or a result. A seat-parsing error on that side can therefore produce a confusing
LABEL and nothing worse; `matches.csv`'s W/L comes from the Python parser in all cases.
Measured anyway on the 57-match sample: the page's result agreed with the stored Python
result on 57 of 57, with 0 ids found by one and not the other. Re-measure if either
parser's seat logic is touched — the containment is what makes a disagreement survivable,
not acceptable.

**2026-09-27: the play-by-play, and why this entry's title was half wrong.** Everything
above describes the three line shapes the extraction grepped. The log itself holds more:
with Detailed Logs on, Arena writes the whole game state as
`GREMessageType_GameStateMessage` lines, which name the active player on each turn, each
player's `mulliganCount`, and every card object with its owner, colours and Arena id
(`grpId`). A diagnostic on a real log measured 301 such lines / 6.5 MB for the session
and 1.0–2.4 MB per match across the 8 matches still on disk, single lines up to 88 KB.

What that settled, in order:
- **Summarise on the Mac, not in the repo.** Raw, the archive would grow by hundreds of MB
  and the 15-minute snapshot rewrites all of it each run; no paste could carry it.
  `scripts/mtga_extract.sh` keeps one ~1 KB `[MTGA-GAME]` line per finished game. That is
  the one exception to "slim at paste time, never at capture time", and it is taken only
  because the raw form cannot be kept.
- **BSD awk decides the implementation.** macOS awk scans a regex at ~3 MB/s: a full-line
  `match()` or regex `split()` cost ~10 s per pass on a 36 MB synthetic log, 70 s for the
  first draft. Splitting on the literal `{` and reading fields with `index()` took it to
  4 s (1 s under mawk), outputs byte-identical across the two awks. Tested against
  `original-awk`, the same lineage as macOS's.
- **Absent means zero.** `mulliganCount` is omitted when it is 0 (protobuf JSON drops
  defaults) — the first diagnostic's key list had no such key at all because nobody had
  mulliganed; the second found 14. The extractor reads absent as 0.
- **Names are not in the log.** An object's `name` is a localisation number; the card is
  its `grpId`, resolved through Scryfall's `/cards/arena/{id}` and cached in
  `arena-cards.csv`. A miss is not cached, and an outage writes `#<id>` that a later run
  replaces, because the derived columns are recomputed whenever a run sees the game line.
- **`On Play` is shared with the human, so it is filled only when blank** and a
  disagreement is reported, never resolved — the one place the log and a person both
  write the same cell.
- **Verified on the first real paste (2026-09-27):** 9 games across Player.log and
  Player-prev.log, every one producing a line; the owner confirmed the play/draw reads
  against memory, which is the check that catches an inverted seat. The only real-data
  surprise was an opponent object with grpId 3 (a face-down permanent), now skipped as a
  rules object rather than written as "#3".
- **Unverified:** best-of-three. The extractor assumes `gameInfo.results` accumulates one
  game entry per game played; no Bo3 log has been read.

The archive held no game-state lines before this change, so matches older than the
current `Player.log` / `Player-prev.log` can never be backfilled.

**2026-09-27, the same day: what the first real run changed.** Six follow-ups, each from a
measurement on that paste rather than from a guess:
- **Nobody reached the why column.** 0 of 191 rows carried any hand column, across 94
  losses, although `--annotate` and the dashboard panel both existed. The fill-in lived
  somewhere the owner had to go; it now comes to them. `--apply` prints a commented
  `<matchId> why= opp=` line per new loss, carrying the game details, and `/log-matches`
  Stage 1d asks for one word per loss right after the ingest. The reason is never
  inferred: the details say what happened, not what decided it.
- **The paste carried other people's ids.** 184 Arena user ids belonging to 47 people.
  `mtga-matches` now rewrites the local id to `ME` and every other `"userId"` to `OPP`
  before copying. Both seat readers (the parser and the dashboard's paste reader) match
  the header id against a seat id, so `ME`/`ME` resolves exactly as the real id did. It is
  applied at PASTE time; the Mac's archive keeps the real ids.
- **The date had to be remembered.** 43 of that paste's 46 matches were already
  recorded. `mtga-matches` with no argument now resumes from the day of its previous
  successful copy (`~/mtga-logs/.last-copy`). It records what was COPIED, not what was
  ingested, so a copy that is never pasted can skip earlier days; the message names
  `mtga-matches all` for that, and dedup by matchId keeps any over-paste harmless.
- **A match with no details was simply absent** from the details block, so a phone game
  and a missing extractor looked like nothing. Both are now named.
- **Deck 58 warned on every ingest**: three Arena decks named "58 Treasure Planet". The
  owner replaces a deck by deleting it and importing the new version as a new deck, so
  same-named copies are expected and the newest (latest `LastUpdated`) is correct. Two
  DIFFERENTLY named claimants remain a conflict. The name comparison could NOT reuse
  `_name_key`: it drops a trailing "(...)" as a repo-side gloss, which would have read
  "07 Earth's Mightiest (old)" as a copy of "07 Earth's Mightiest". The existing conflict
  test caught that.
- **Per-deck history** (`--report --deck <id>`) answers what a deck meets and loses to;
  `/tune-deck` 2e shows it as context only, never as a reason for a swap or a letter.

Residual: a paste restricted to a period when only an OLD copy was played would move the
header back to that copy. Attribution is unaffected, because every copy resolves by name.

**2026-10-02 (BS11-32/35/36) — the void round-trip.** `void=no` restored a result GUESSED from the game score (W if more game wins, else L), which inverts a match conceded in game one of a best-of-three and cannot read a blank score at all; it also silently accepted `void=no` on a row that was never voided. The void now writes the result it replaces into the note (`void (was L): <why>`), restores exactly that, keeps the ORIGINAL on a re-void, and refuses — with a warning, the row's other fields still applied — a never-voided row or a legacy `void: ` note whose score is tied. Voided rows also left three tallies: `--report` created the per-deck bucket before skipping them (a voided-only deck read 0-0-0), the loss-reason tally counted a voided loss's `why=`, and `deck.swap_outcomes` counted it as a game, so deck 17's `feedback` read 3 games against `audit`'s 2 — the one instance live in the record. The post-ingest prompt had said a blank value "records nothing"; the tested contract is that it CLEARS, and the prompt and `/log-matches` say so now.


**2026-11-02 (tooling Batch D) — suggested loss reasons, and the extractor counts lands.**
Match-digest decision 2 asked for a `Suggested Why` column that reaches `Loss Reason` only
when the owner confirms it. Its three rules were registered on 2026-09-25, before any
data, and ship as registered:
- `keep`: mulliganed to 5 or fewer;
- `screw`: 2 or fewer lands in play at the end of my 4th turn;
- `flood`: lands were at least 60% of the cards I saw, over 7 or more of my turns.

**The plan assumed facts the game line did not carry.** `cards` keeps one entry per
grpId, so four Islands read as one land, and nothing recorded a per-turn count. Only `keep`
was computable, and on the 34 recorded losses with game facts no mulligans were recorded,
so it would have suggested nothing. The owner chose to extend the extractor.
`mtga_extract.sh` now tracks zone MEMBERSHIP: Arena re-sends every changed zone with its
full `objectInstanceIds`, so the latest list per zone says who is in it. It writes
`"lands"`, each seat's lands in play at the end of every turn, and `"seen"`, the lands
and cards each seat had in hand, battlefield, graveyard and exile at game end. Two
guards:
- **A blank, never a zero, when no battlefield zone was read.** A zero would make every
  loss read as `screw`, so a parse failure must show up as "not recorded".
- **A game line from before the change reads `keep` only.** Its cell says which rules
  were not readable, which is a different fact from "none fired".

**Confirmation is the owner's.** `--accept` writes the suggested word through the
`--annotate` writer (dry run, prefix ids, a `none` is never accepted). `--review` reports
fired / agreed / named-but-silent per rule, with rates only from 20 confirmed losses. An
acceptance counts as agreement, so accepting an unread suggestion flatters the rule it is
meant to test; Stage 1d says so.

**Unverified on real data at landing:**
- the zone field names come from fixtures modelled on 17Lands' parser;
- the Mac's BSD awk could not be run in the build container (mawk only, POSIX constructs
  kept).

The first paste after the owner re-installs `extract.sh` is the test. Check one suggestion
against memory.

## [G-75] A tutor is worth the number of things it can find in THIS deck

**The incident.** Deck 76 (Spirit Call, five-colour Dragons) ran **zero basic lands**
while **two** cards searched for them: Bloomvine Regent's Omen half ("search your library
for up to two basic Forest cards") and Encroaching Dragonstorm ("...up to two basic land
cards"). The user found it by PLAYING A GAME and noticing the Omen did nothing. No gate
could see it, and the reason generalises: every model in this repo grades a card's OWN
TEXT, where "search for two basic Forests" reads as ramp. The number that decides whether
it is ramp or a blank lives in the LIST — the same G-61 shape as the four dismissals that
rule was written for.

**The aggravating half.** Encroaching Dragonstorm had been added the day before, and the
fetched basics were its *stated rationale* — the claim being that Leyline of the Guildpact
would upgrade them. That is a misread: the Leyline's "lands you control are every basic
land type" applies to lands you CONTROL, never to lands in your library, and there were no
basics to fetch in any case. So the swap traded a functional Mox Jasper for a blank, and
the reasoning was checked by nothing either.

**The fix.** `_TARGET_GATES` gained three library-search kinds — `basic_any` (basic land),
`basic_named` (basic Forest/Island/…), and `lib_type` (a named subtype: Equipment, Room,
Dragon, Plan, Halfling, or a land type where a shock counts as an Island card because the
match reads the TYPE LINE, not the name). `deck.dead_library_searches` is the zero-only
filter, and `check_all` runs it as a soft roster sweep — because the bug shipped precisely
BECAUSE nobody ran `targets` after the swap, which is the G-53 "capability that is never
reached" shape.

**Three constraints the build earned, each from something that went wrong:**

1. **ZERO-ONLY.** A thin count is an editorial judgement; an empty one is dead text. The
   roster measured 0 dead when written, so any hit is new rather than a backlog.
2. **SKIP THE SATURATING SEARCHES.** An unconditional "search your library for a card"
   (Lively Dirge, Servant of the Stinger, Hour of Victory) is always satisfiable, and the
   type-wide creature / land / artifact / nonland-permanent searches report "you have a
   deck" in a 60. Excluded by name — the same saturation rule that deleted the generic
   discard gate (G-66).
3. **DO NOT SKIP LANDS.** `target_counts` skips lands as gate sources by design, and that
   made the fetch-lands — Evolving Wilds, Terramorphic Expanse, Hobbit Hole, the exact
   place basic-fetching lives — structurally invisible. Caught by this module's own test,
   not by review. The fix immediately found two more dead searches.

**A fourth thing, caught by an existing gate.** The first `lib_type` pattern required a
capital-letter subtype to avoid matching "a card". It worked at runtime and `check_patterns`
failed it hard: that gate proves every pattern against the LOWERCASED corpus, where a
`[A-Z]` guard can never match. A pattern that is dead to its own gate is dead. Replaced
with a case-insensitive pattern plus the explicit exclusion list above.

**Read a hit as a claim about the SEARCH, not the CARD.** The first roster run found four:
The Masters of Evil in decks 20a/20b (searches for a Plan card; those decks run none — but
it is still a Villain anthem) and Hobbit Hole in 50a/69a (its basic-land fetch works fine;
only the Halflingcycling rider finds nothing).


### BS8-15 (2026-09-02): the type-search gate read "two", "black" and "nonlegendary" as types

`_TARGET_GATES`' `lib_type` pattern excluded `card` but not `cards`, and no colour or
adjective, so "search your library for two CARDS" gated on a type named "two", "a black
card" on "black" and "a nonlegendary card" on "nonlegendary" — each a false "✗ NOTHING"
in `targets` and in this rule's `check_all` sweep the day one entered a deck (none had;
Final Parting, Behold the Beyond, Mausoleum Secrets, Unmarked Grave were the pool cases).
The lookahead now covers the plural, the number words, the five colours and the
legendary / token adjectives.

## [G-76] A gate the deck meets for free is not a cost, and every model read it as one

G-66 gave the project `deck.py targets`, and its whole question is *"does this deck
CONTAIN N cards of shape X"*. All thirteen `_TARGET_GATES` entries count cards in the
list — MV caps, sacrifice fodder, graveyard types, library searches. That leaves a
second family of gated cards completely unmodelled: the ones gated on a **game state**
the deck has to reach. One 2026-08-24 session on deck 43 hit both ends of it.

**The dead end.** Ketramose, the New Dawn reads *"can't attack or block unless there are
seven or more cards in exile."* Deck 43 fielded three exile sources. The 4/4 menace
lifelink indestructible body was mostly a wall, and `targets` reported the deck clean —
its gate patterns read MV caps and sacrifice costs, not zone counts. That miss was
noticed by hand, in the same pass that noticed the card's *draw* trigger is ungated and
had exactly one repeatable enabler.

**The free end, which is the new thing.** Lake-town Toymaker reads *"At the beginning of
combat on your turn, if you've drawn two or more cards this turn, another target
creature you control gets +3/+0 and gains first strike."* Deck 43's entire second engine
is the "whenever you draw your second card each turn" cluster, turned on every turn by
Kitsa's free `{T}` loot. The condition is not a condition in that deck — the pump is
unconditional and repeatable. Every model here disagreed: `cuts` scored it **fit 17,
power 2, uniqueness 0, and no detected functional role at all**, `screen` called it
tangential on "Human, pump", and it was listed as a cut candidate in three consecutive
proposals before the user pushed back and it was re-read. The value was entirely in an
interaction between three other cards (the draw engine that frees the gate, the six
lifelink bodies that turn +3/+0 into +3 cards under Marina Vendrell's Grimoire, and Bard
the Bowman granting lifelink each turn), and a card-in-isolation grader cannot see any
of it.

So the fix reports **both ends** — `✗ CANNOT turn on`, `⚠ thin`, `✓ free`. That is the
asymmetry worth naming: every gate model in this repo asks whether a gate is DEAD and
none asks whether it is FREE, yet a free gate raises a card's grade exactly as much as a
dead one lowers it.

### What the measurement deleted

Six families were written. Four were removed after a sweep of all 116 decks, because
every instance returned the same verdict and a flag that never varies is not a flag —
the G-07 saturation lesson that already cost `suggest`'s Decks column and the `review`
audit flag.

| family | roster rows | counts | why dropped |
|---|---|---|---|
| lifegain | 10 | 10–18 | never below the band; a "gained life this turn" card is only played in a lifegain deck |
| artifacts | 9 | 8–9 vs a stated need of 3 | same structural reason |
| drain | 1 | 6 | not saturated — simply no evidence, and a band guessed off n=1 is a guess |
| delirium | 7 | 5–6 | **mis-proxied**, see below |

Delirium is the instructive failure. It is not merely saturated: the proxy measures the
wrong thing. The card asks for four card types **in your graveyard**, which depends on
self-mill and discard; counting types in the **deck** is an upper bound that any
60-card list clears by construction, since creature + instant + sorcery + land is
already four. Fixing it means modelling yard-fill, which is a different piece of work.
`descended` was never written at all — 11 pool cards and a condition nearly every deck
meets.

The temptation at this point is to lower a band until the saturated family varies. That
manufactures a signal instead of finding one, and the resulting flag is worse than no
flag because it looks like information.

### Live residuals

- The two shipped families are **n=4 and n=1** across the roster. The `draw` band
  (thin ≤2, free ≥8) is measured but thin evidence; treat it as provisional and
  re-measure when more gated cards enter the collection.
- The exile proxy counts anything that puts a card into exile, because the gate it feeds
  counts the **zone** and does not care who filled it. That is deliberately broader than
  Ketramose's own draw trigger, which fires only on exile from a graveyard or the
  battlefield. Two different questions about one card; conflating them is what made the
  deck 43 hand-count hard to reproduce.
- `_STATE_GATES` is registered in `check_patterns` so a pattern that silently matches
  nothing fails the build — without that, a dead state-gate pattern reads as "this deck
  has no gated cards", which is indistinguishable from a clean result. That is exactly
  how the digit-only descend gate hid for months.

### 2026-09-06 — two families, one of them inverted

HASTE-gated evasion: Speed, Young Avenger's "target creature with haste can't be blocked this turn except by creatures with haste" is an ability only in a deck that has haste. Pool: 3 cards (Speed, Resilient Roadrunner, Gingerbrute). Proxy = haste sources on reminder-stripped text; roster min 0 / p50 1 / p75 3 / p90 5 with 52 decks at zero, so the gate can fail; band thin ≤1 / free ≥5; one roster holder (56, count 7, free). ATTACKS ALONE: 53 pool cards, 13 roster instances in 12 decks (Team Avatar, Seifer, Luke Cage, The Last Ronin, S.H.I.E.L.D. Spy Kit, HYDRA Infiltration). The state is always REACHABLE — you may attack with one creature — so the family cannot be dead or thin; it fails by CONFLICT with a deck built to attack wide, the G-42 shape expressed as a gate. Proxy = `_WIDE_CUES` count (roster p25 3 / p50 5 / p75 9); `_STATE_INVERTED` flips the band (free ≤3, CONFLICT ≥9). Decks 3 (17 wide cues) and 55 (13) read CONFLICT on Team Avatar; 5, 6, 38, 56, 70 read free. `_STATE_FLAG["conflict"]` renders it and `_print_state_gates` counts it as a struggle. Both report-only.

## [G-77] An advisory you can only act on by a forbidden edit is a hazard

`section_mismatch` (G-05) does its job well: when a swap's added card inherits the cut
card's `# section` comment, it says so, and it stays quiet on ambiguous or absent
headers. What it did not do was give you any way to *act* on the warning. The card line
was already written at the cut card's position, so resolving the warning meant opening
the deck file and moving a line by hand.

G-65 forbids exactly that. Deck-line `(SET) COLLECTOR#` fields must come from
`deck.py resolve`, never be typed, because nothing else validates them: a wrong number
passes `legal`, passes `check` (ownership joins on the name), passes `preflight` READY
and passes `check_all`, leaving a deck file that is integrity-clean and un-importable at
once.

On 2026-08-24 the two rules collided. Eight swaps into deck 43, `section_mismatch` fired
four times, and each fix was a hand relocation of the line. Two of the four invented a
collector number — `(HOB) 26` for The Queen of Dale's real 24, `(HOB) 21` for Lake-town
Toymaker's real 19. Both were caught, but only because `deck.py resolve --check` was run
afterwards out of habit; nothing in the pipeline would have failed on them.

So the fix is `swap --section "<header substring>"`. It relocates the added line as part
of the same write, moving the line text verbatim so the printing fields cannot be
retyped, and it validates the header *before* writing — an absent or ambiguous substring
aborts the swap entirely rather than leaving a misfiled line with an error printed after
the fact. The advisory now names the flag.

The transferable rule: **when a warning's only remedy is a manual edit of a file the
project's own rules say never to edit manually, the tool owes you the mechanical form of
that edit.** A warning that pushes the reader toward a forbidden operation is worse than
silence, because it produces a second, quieter error class while looking like diligence.

### Design notes

- Ambiguity refuses rather than guessing. Filing a card under a header the author did
  not choose is the same lie the warning is about, one step removed.
- Relocation runs inside the existing `try` and before `_safe_write_lines`, so the
  card-total guard still applies. A move preserves the total by construction.
- A card already in the target section is a no-op, so the flag is safe to pass
  speculatively.

**The standalone form, 2026-08-27: `deck.py move <id> "<card>" --section "<hdr>" --apply`.**
`swap --section` only covers relocation while a swap is happening; fixing a section noticed
AFTER the write took a swap-out/swap-in pair, and that pair is recorded to
recommendations.csv as if each half were a decision — one session left four such rows,
including `cuts ranked −Dracogenesis 1/30` for a card that had been added minutes earlier
(the ranking was "keep it", read back as a disagreement about a cut nobody proposed). The
rows were pruned with a `.bak`, and `move` writes no ledger row at all: a relocation is not
a decision, which is G-56's line applied one command over. Same `_relocate_card_line`
machinery, same verbatim-line guarantee, same refuse-ambiguous-headers-before-writing.

## [G-78] A sharing claim is not a comparison, and short card names are invisible

Two findings from one investigation, and the residual is larger than the fix.

### The fix

`_cites_as_history` suppresses a card citation when the surrounding clause names another
deck, on the reasoning that a distinctness passage cites another deck's cards to contrast
with them. That is right for *"where deck 42 spends its splash on two one-shot ETB
thefts"* and wrong for *"only FIVE nonland cards are shared (Erode, Healer's Hawk, …)"* —
because a **sharing** claim asserts the named cards are in **this** deck too. It is a
statement about the current list wearing the grammar of a comparison.

Deck 43's tier block carried such a list naming a card the deck had not run in a long
time. A narrow `_SHARING_CUES` carve-out (`share`/`shared`/`sharing`/`in common`/`both
run`/`both play`/`overlap`) skips the other-deck suppression inside those clauses only;
every other cross-deck citation suppresses exactly as before. The roster sweep returned
zero new hits, and a control test pins that an ordinary comparison still suppresses —
without it the carve-out would simply be a disabled suppression.

### The residual, measured

The carve-out did **not** catch the deck 43 instance that started this. That prose wrote
*"against 42 Blood Price"* rather than *"deck 42"*, so `_OTHER_DECK_RE` never fired; the
real suppressor was `_RATIONALE_MIN_LEN = 9`, which skips any single-word card name
shorter than nine characters. `Erode` is five.

Lowering the floor was tried and measured across the whole roster:

| floor | hits | real | false |
|---|---|---|---|
| 9 (current) | 0 | 0 | 0 |
| 7 | 5 | 3 | 2 |
| 5 | 7 | 3 | 4 |

The three real ones were found and fixed on discovery: deck 43's archetype prose still
listed **Wolfbat** as a live member of its second-card cluster after it was cut, and deck
42a's tier and archetype prose both cited **Ahriman** as an active engine piece — a card
42a does not run.

The false positives are structural, not tuning noise. `Pacifism` sits next to the word
"over" ("+Summon: Bahamut over Pacifism"), and a bare "over" is deliberately excluded
from the history cues because it is the house phrasing for a quality vector ("card
advantage 9 over a 2.86 curve"). `Impulse` is a mechanic name capitalized at a sentence
start, which defeats the case-sensitivity rule that keeps ordinary vocabulary out.
`Rescue` matches inside *"Kona Rescue Beastie"* — the prose drops the comma the real card
name has, so masking by exact in-deck name does not blank it.

Either rate would put permanent false warnings into `check_all`'s soft output on every
run, and the audit's own design note is explicit that a noisy audit gets ignored, which
is worse than no audit. **The floor stays at 9.** Short single-word card citations are a
known blind spot; re-measure before changing it, and expect to fix the sentence-start and
punctuation-variant cases first if you want the floor to come down.

## [G-79] A previewed set is in Scryfall months before you can play it

`build_pool.py` fetches with `unique=cards`, which returns exactly one printing per card
— the newest. Scryfall indexes previewed cards the moment they are spoiled, weeks or
months ahead of release. Put those together and a reprint in a spoiled set silently
becomes the **only** printing the repo holds.

Measured on 2026-08-24, with Star Trek (TRK) dated three months out:

```
q = game:arena legal:standard !"Watery Grave", unique=cards
  → TRK 306, released 2026-11-13
  discarded: EOE 261 (2025-08-01), GRN 259 (2018-10-05)
```

That matters because `deck.py resolve` is the *mandated* source of deck-line printings
(G-65) — you are explicitly told never to hand-write one. So the pool's choice propagated:

- **114 pool rows** carried a future release date (TRK 91, FRA 20, MBC 3).
- **109 deck lines across 47 files** named an unreleased set — 33 shocklands and 76
  basics.
- **Two round-tripped into ownership.** A deck line went into an Arena export, came back
  through `import_arena` (which correctly records the set code it is given), and
  `card-library.csv` then listed Overgrown Tomb and Watery Grave as owned *in TRK*. Since
  `_printing_index` prefers an owned printing, those two kept resolving to TRK even after
  the pool was fixed — the corruption outlived its cause.

None of it was catchable by the existing gates. `resolve --check` passes a real set with a
real collector number, because the line is structurally valid; it is simply not importable
yet. `check_all`'s INV-04 found the set code present in the library. The deck files were
integrity-clean and un-importable at once, which is exactly the shape G-65 exists for, one
layer out.

### The fix, and the trap inside the obvious version

`date<=now` on both default queries. The literal token `now` is load-bearing, and this is
the part worth remembering: `build_pool` gates its freshness reuse on
`stamp_query == query`, so a query string carrying today's formatted date would differ on
every run, never match the stamp, and force a full ~4-minute refetch on every
`make refresh`. A correctness fix would have become a permanent tax — and a cost paid
every cycle is one an operator learns to wave through, the same failure K-01 records for
standing warnings nobody acts on. Verified that Scryfall accepts `now`; `-is:future` and
`not:future` were tested and do **not** work.

A caller-supplied `--query` is deliberately not rewritten. It is an explicit request for a
scope, and silently editing it would defeat the reason to pass one.

Impact of the rebuild: `game:arena` 16,067 → 15,973. 94 genuinely-unreleased cards
dropped, ~20 reprints re-picked to their newest *released* printing.

### The repair half, and why it had to exist

Fixing 109 lines by hand is the operation G-77 was written about — relocating four lines
by hand in one session invented two collector numbers. So `resolve --fix <deck>` rewrites
only the printing fields, carrying the quantity, name and any trailing comment over
verbatim; dry-run by default, and `--apply` goes through `_safe_write_lines` so the INV-04
parse and copy-count guard both run.

Two details it needed:

- **Keyed on (name, set, collector), not name.** A card legitimately listed under two
  printings must not have its good line rewritten because its bad twin matched.
- **Basics are included, for the set code only.** `printing_problems` exempts basics
  correctly — Arena prints several arts per set and the pool carries one — but a basic
  whose set code exists *nowhere* is equally unimportable, and 76 of the 109 lines were
  exactly that: invisible to the check meant to catch them.

A third detail was a real bug the new tests caught: the rewrite loop matched `LINE_RE`
against the raw line, and since that pattern anchors on `$`, a trailing `# comment`
swallowed the printing into the name group and the line silently failed to match. Every
other line-rewriting site here strips the comment first; this one now does too.

### Backstop and residual

`check_all` gained a soft sweep reporting unreleased rows in the pool. It is deliberately
**pool-level** rather than a flag threaded through the five craft-recommending surfaces:
the exposure is a property of the file, so one report covers `suggest` (and its
`--lands`/`--ramp`/`--interaction` siblings), `tier --to`'s craft fillers and
`wishlist --rank/--budget` at once — and being report-only it re-ranks nothing, so no
K-12 roster diff was needed.

**Live residual:** `Released` is still consumed in only one direction everywhere else —
`rotation_risk` and the ⚠rot flags, which answer *when does this leave Standard*. No
per-card surface asks *is this out yet*. A pool built with a custom `--query`, or one
built before this bound existed, re-opens the whole failure; the soft sweep is what tells
you.

### The inverse: a set you can play before the pool can hold it (2026-09-30)

The same date bound runs the other way. Arena released **Reality Fracture (FRA)** on
2026-09-30, two days before Scryfall's release date of 2026-10-02, and the owner opened
and played it at once. Because `date<=now` excludes a set until its Scryfall date, the
pool held none of it, and a deck line naming an FRA printing failed INV-04 as an unknown
set. Thirteen FRA swaps were confirmed across decks 55 and 60 in those two days and none
could be written to a deck file.

What worked: queue each confirmed FRA swap in the deck's `#: notes:` (card, collector
number, the card it replaces and why), and build the Arena import block from a scratch
copy of the repo with the FRA rows added to its pool and mana files, so the owner's deck
and the import agree. Card text for an unreleased set comes from Scryfall, which indexes a
set's cards before release, never from memory. After the date,
`make refresh REFETCH=1` brings the set in, and the queued swaps are applied with
`deck.py swap` like any other. Do not loosen `date<=now` to admit an early set: the bound
exists because the pool's newest printing becomes the one `resolve` writes.

### The release day itself: a CDN-cached search (2026-10-02, Reality Fracture)

Reality Fracture's Scryfall date was 2026-10-02. `make refresh REFETCH=1` run that day
fetched 15,761 cards — the pre-release count — while a hand `curl` of the same query read
16,047. The difference was the URL ENCODING: Python's `urlencode` and curl's
`--data-urlencode` produce different strings, Cloudflare caches per URL, and the response
for the canonical `game:arena date<=now` URL was a `cf-cache-status: HIT` with
`age: 33805` against `max-age=57600` — a 9-hour-old pre-release copy, good for 16 hours.
Nothing failed: the pool was rebuilt byte-for-byte as it was, `check_all` was green, and
the only symptom was that the new set's cards were not there. The pool was fetched with
`--query "date<=now game:arena"` (same semantics, different URL, a cache miss), and the
stamp records that query, so the next `make refresh` refetches once on the canonical URL.
**Lesson: on a set's release day, check the pool count, or that a known new card is in
it, after the refresh — do not trust the step announcing itself** (K-10's lesson, one
cause over). A tooling fix (a cache-busting parameter, or a post-fetch "newest Released
vs today" check) is not built.

**2026-12-01: a refetch can MOVE an owned printing, not just add an unreleased one.** `make
refresh`'s weekly reuse had expired, so `build_pool.py --all` refetched, and three Alchemy cards
came back on older printings: Oracle of the Alpha MBC 64 -> YDMU 4, Case of the Lost Witness
MBC 62 -> YMKM 4 (and Uncommon -> Mythic), Perforator Crocodile MBC -> YMKM. The library owns
Oracle of the Alpha as `(MBC) 64`, so INV-01b (`check_library_printings`) went HARD red: no pool
row carried MBC any more. The same refetch brought ~300 genuine oracle-text updates and 7
legality changes. Resolution that day: `card-pool.csv` and `card-pool.build` were restored to
the committed 2026-11-20 build (check_all green), and a fix was filed as a separate task: keep a
printing the library owns, or make INV-01b robust to the pool keying a different one. Root cause, found the same
day: Scryfall had stopped listing MBC (Mystery Booster Commander Edition, a PAPER set) as an
Arena printing, so the pool was RIGHT and the library row and deck 103's line carried a
non-Arena printing that the earlier pool had handed them. Keeping the dropped printing would
have been wrong. The fix: `lib.orphaned_printings` (one answer for three callers),
`build_pool` printing a WARNING naming each library row and deck line the new pool no longer
carries with the pool's printing, INV-01b's message naming that printing instead of calling
it fabricated, and `enrich.py --repoint` (offline) moving the row onto the pool's printing
with its count kept. Deck lines go through `deck.py resolve --fix <id> --apply` as before.

## [G-80] A card that grants a keyword is a card about that keyword

The tagger's keyword tags came from Scryfall's `keywords` field — what a card **has**.
Nothing read what a card **gives**. So a lord handing the whole team deathtouch carried no
`deathtouch` tag, and every model downstream of the tags saw a card with nothing to do with
the deck built around exactly that.

**The distribution is why this mattered rather than being a tidy-up.** Across
`card-pool.csv`, **1,941 cards grant one of the twelve evergreen keywords**, and for four of
them the granted case is the *majority*:

| keyword          | granted | native |
|------------------|--------:|-------:|
| haste            |     366 |    359 |
| trample          |     314 |    545 |
| flying           |     301 |   1657 |
| **indestructible**|    224 |     83 |
| vigilance        |     185 |    455 |
| lifelink         |     177 |    294 |
| **first strike** |     172 |    145 |
| **hexproof**     |     151 |     56 |
| deathtouch       |     130 |    255 |
| menace           |     126 |    290 |
| **double strike**|     112 |     75 |
| reach            |      53 |    304 |

For indestructible and hexproof the tag was tracking the *exception*. A deck built on
handing out hexproof was, to the tagger, a deck with no hexproof in it.

**How it surfaced: the user caught it, no gate could.** Deck 31 (Golgari deathtouch-poison)
was offered Venom Connoisseur as a cut candidate — a card whose entire text is about the
deck's central mechanic. The user said "Venom Connoisseur should not be a suggested cut.
Re-read it, and if you agree, then why was it suggested?" They were right, and the answer
was upstream of the cut ranking: `cut_keep_score`'s fit term is gated on derived tags, so it
inherited the tagger's hole. Fit went **17 → 68** once grants were read, and Maximum
Overdrive **4 → 57**. This is K-04 one layer over — that rule says never gate a predicate on
a derived tag; this is what it costs when you do.

**The fix reads TEXT, with three exclusions taken from the failure modes, not invented.**
`granted_keywords()` strips reminder text first (every keyword's own reminder names the
keyword), then requires a gain/have/get verb within a bounded window, then drops the clause
if it is scoped to an OPPONENT (`opponent`, `creatures you don't control`) or is a LOSS
(`loses`, `can't have`) — a card that strips flying from their team is not a flying card.

**The K-14 diff is the part worth carrying forward, and it is a NEGATIVE result.** Tags feed
`cuts`, `suggest` and theme centrality. They do **not** feed the tier floor: `tier_band`
grades on `role_tally`, which reads oracle text directly. So a change touching 1,941 pool
cards moved **0 decks, 0 tier floors and 0 role counts**. Measure both halves before
believing a tagger change is either safe or significant — this one was large in the
recommenders and inert in the grading, and the two are easy to confuse.

**The side effect that needed a human.** More tags raised the dominant theme's card count,
and `_central_themes` admits a theme at 25% of that count — so the floor rose and four decks'
quoted "N central themes" figures went stale by arithmetic. Three were mechanical
corrections. Deck 35's was not: its `#: tier:` argued its B **from** the figure ("a scattered
plan (20 central themes)"), and the live number is 13. The figure was corrected, the now-weaker
argument recorded in place, and the **letter left alone** — a tier letter is a human call.
**A tagger change that moves a centrality floor moves every prose figure derived from it**,
and nothing sweeps deck prose for arithmetic that was true when written.

**2026-09-02: the reader's own list was the evergreen set, so the asymmetry it exists to
close was still open one keyword over.** `_GRANTED_KEYWORDS` shipped as the twelve
evergreens. Every OTHER keyword a card grants stayed invisible — a card that HAS convoke
was tagged, a card that GIVES it was not. Found the ordinary way: `check_themes` flagged
Dazzling Theater ("Creature spells you cast **have convoke**") and `tags_for` returned
only `['Room']`.

Five keywords added, chosen by two measured criteria rather than by sweeping in
everything Scryfall names: each is **already a live pool tag** (so no new theme is
introduced and the grant resolves through the same `KEYWORD_THEMES` table as a native
keyword), and each has **measurable granted instances**. `cascade` met the first test and
failed the second — zero pool cards grant it — and was left out, because an unexercised
whitelist entry is one nobody can check.

**55 pool cards newly tagged** (ward 34, convoke 8, affinity 5, flash 5, prowess 3). Every
one was read back: all are genuine grants. Exactly **one** is the *cares-about* rather
than *grants* shape — Joyful Stormsculptor's "whenever you cast a spell that **has
convoke**" — and tagging a convoke payoff `convoke` is the same call K-03 makes elsewhere.
That shape is a property of the existing `(gains?|have|has|gets?)` reader, not of the
widening.

**K-14 diff: 0 decks moved a role count, 0 moved a central-theme count, 0 tier floors
moved** — as predicted, because `role_tally` reads TEXT and only `cuts` / `suggest` /
centrality consume tags. That is the measurement that made the change safe to take, and
it is the one to re-run on any future addition to this list.

## [G-81] An early drop that only makes mana is not a clock

`deck_quality_vector` counts `early_drops` as "nonland cards with mana value 2 or less,
quantity-weighted". A turn-two Llanowar Elves and a turn-two 3/1 beater are the same
number to it. They are not the same card, and two different consumers of that number
were reading it as though they were.

**The consumer that shows up in chat.** Deck 59 (2026-08-31) was being argued about — was
Nasty Little Rabbit worth a slot over Flopsie? — and I leaned on "nine early drops" as
evidence the curve was already fast enough. Then I went and read what the nine *are*:
Fire Sages, Ruby, Raucous Audience and Spider Manifestation all tap or firebend for mana.
Four of nine. For a combat-ramp deck "make mana on turn two" genuinely is the early game,
so the count was not wrong — but it was not the number the argument needed, and nothing
on the surface said so. I reversed my own recommendation on the strength of the recount.

**The consumer that grades.** `_clock_score` (G-45 / the archetype-aware floor, #4) is the
term that lets an **aggro** plan substitute speed for the interaction the resilience floor
otherwise demands, and it read `early_drops` whole:

```
c += 2 if early >= 12 else 1 if early >= 8 else 0
```

A ramp deck declaring `#: plan: aggro` with twelve cheap mana sources and no threats would
have collected the full clock credit for a board that does nothing. That is the same shape
as the `#: plan:` header buying deck 56a a band (see the rubric section) — an input to the
floor that looks like a description and behaves like a grade.

**The fix, and its measured cost.** `_MANA_SOURCE_RE` reads a mana ability off the card
text with reminder text stripped (`add {`, `add one mana of any color`, …), the same way
`granted_keywords` reads a grant rather than trusting a field. `deck_quality_vector` now
carries `early_mana` beside `early_drops`; `_clock_score` subtracts it; `quality` and
`tier --to` render `9 (4 mana sources)`.

K-14 diff before shipping: **0 of 114 decks change tier band.** No deck currently on an
aggro plan has a mana-dense early curve, so the `_clock_score` half buys nothing today —
it is there so a future ramp deck cannot buy a band it has not earned. What the *display*
half changes is visible on six decks:

| deck | plan     | early drops | of which mana |
|------|----------|------------:|--------------:|
| 17   | midrange |          12 |             6 |
| 69b  | midrange |          10 |             4 |
| 59   | midrange |           9 |             4 |
| 75   | midrange |           8 |             4 |
| 20b  | midrange |           7 |             4 |
| 76   | midrange |           6 |             2 |

Deck 17 is the one to look at: "12 early drops" and "6 early drops plus 6 mana sources"
describe very different decks, and only the second is true.

**The bare int still feeds `tier_band` and the F10 quality guard**, exactly as `role_tally`
keeps bare ints while `count_conf` renders the uncertainty for a human (G-48). The
rationale-figure audit also still compares a quoted "N early drops" against the total,
because that is what the prose means.


## [G-84] A chosen-type payoff is worth the deck's biggest creature type

Added 2026-09-09, from a post-mortem of the deck 39 tuning session.

**The incident.** Orcrist, Goblin-cleaver ("choose a creature type. Create a Treasure
token for each creature you control of that type") was argued down twice in one pass on
two claims that were both FALSE and neither of which came from a tool: that the ability is
dead without the named tribe — the type is chosen ON RESOLUTION, so it is never dead, only
un-maximised — and that deck 39 fields nothing for it, when it fields eight Humans. That
is what earned the `✦ N <type>` per-row print: the failure was a stated count that came
from nobody's tool (G-52).

**Why a literal search could not find the family.** 46 pool cards template "choose a
creature type … of that type"; less the two blanket converters, 44 are the family. They
name no type at all, so a search for "Goblins you control get" returns zero and reads as a
fact about the format rather than as an unverified search. That is K-13 exactly, one layer
on: K-13 says do not gate a SEARCH on a literal name when the effect is worded generically.

**Calibration.** Largest-creature-type count across the roster runs min 3 / p25 7 / p50 9 /
p75 13 / p90 17 / max 26, so the floor is 7 and the key 13 (cap 12, reached at 18). With
those, **23% of decks sit below the floor and 9% pin the cap** — the spread check the
`triggers` axis failed, and the reason `_DOUBLER_CALIB` exists.

**Roster diff when it landed.** 16 of 44 family cards changed their top-5 homes and 5
changed #1, all toward tribally dense decks; 3 of 14 maindecked copies moved down the cut
list; **0 of 113 `cuts` top-3 sets and 0 tier floors moved.**

**The front-only measurement.** `creature_subtypes` walks every face of a type line, which
over-counts 25 transform DFCs. Restricting it to the front face was measured and rejected:
it trades those 25 over-counts for **10 hard ZEROES** on cards whose front is a Saga or an
enchantment and whose back is genuinely that creature type. A silent zero is the worse
direction.

**Why the NAMED-type half is unbuilt.** 124 pool cards name a specific creature type, but
`cut_keep_score`'s `tribal` term already serves the 92 where the card IS that type, leaving
32 — a small increment over an existing term. The noun extraction also visibly misfires,
pulling `equipment` and `food`, which are not creature types. G-67's triage line: a
TAXONOMY widening, not a pattern hole.

### The incident

Deck 39 (Starforge) was being tuned and **Orcrist, Goblin-cleaver** was on the pile:

```
Legendary Artifact — Equipment   {3}
Equipped creature gets +2/+2 and has trample.
Whenever equipped creature deals combat damage to a player, choose a creature type.
  Create a Treasure token for each creature you control of that type.
Equip {3}
```

It was argued down twice, on two claims:

1. *"The Treasure clause is dead — this deck has no Dwarves."*
2. *"And Treasures need a dedicated payoff the deck doesn't have."*

Both are false, and the user said so. The type is chosen **on resolution**, so the ability
is never dead — it is only un-maximised; deck 39 fields **eight Humans**. And a Treasure is
mana, which needs no payoff.

The transferable part is not that the call was wrong. It is **where the numbers came from**:
every deck property the tooling has a command for was measured that session, and every
property it has no command for was *asserted*. "No Dwarves" was an assertion. Nothing here
held the number, so nothing could contradict it.

### Why no model could see it — K-13, structurally

K-13 already states the trap: *a literal type-name search cannot see the choose-a-type
category, and a false negative there reads as a finished answer.* This family is the purest
case of it. A pool sweep for "Dwarves you control get" finds these cards **never**, because
the card does not contain a type name at all — it contains the *instruction to pick one*.

`cut_keep_score` has a `tribal` term, but it counts the deck's copies of **the card's own
subtypes**, and Orcrist is an Equipment. Theme overlap sees `tokens`/`treasure`/`equipment`.
The one number that decides the card — how concentrated your creature types are — was held
by nothing.

### The family: 44 cards, one deciding number

Reminder-stripped text matching `choose a creature type` **and** `of the chosen/that type`
returns 46 pool cards; less the two blanket converters below, the family is **44**. They
look like five different effects and are one question:

| shape | examples |
|---|---|
| lord | Patchwork Banner, Rally the Ranks, Icon of Ancestry, Chronicle of Victory |
| literal count | Distant Melody, Kindred Charge, Banner of Kinship, Orcrist, Three Tree City |
| cost reducer | Herald's Horn, Urza's Incubator, Gathering Stone |
| type-restricted fixer | Cavern of Souls, Unclaimed Territory, Secluded Courtyard, Pillar of Origins |
| one-sided sweeper | Crippling Fear, Raise the Palisade |

The sweepers are worth keeping in mind: "creatures that **aren't** of the chosen type get
-3/-3" reads the same concentration from the other side, and a mono-tribe deck gets a
one-sided wrath. Same number, opposite sign.

Because the chooser picks on resolution, the deciding number is the **maximum** bucket, not
the count of any one named tribe.

### The two exclusions, and why one of them inverts

**Arcane Adaptation** and **Leyline of Transformation** both read:

> Creatures you control **are** the chosen type in addition to their other types.

These make everything the chosen type, so they are worth **more** the more scattered your
types are — the exact opposite claim to every other member of the family. Counting them
would rank them backwards, so `_TYPE_SCALE_CONVERTER_RE` drops them.

A converter scoped to **itself** — Metallic Mimic, Adaptive Automaton, Roaming Throne,
Coalition Construct ("*this creature* is the chosen type in addition to its other types") —
is a different shape and stays in. So does Lifecraft Engine, which converts only Vehicles.

### Calibration, and the check that had to be re-run

`_DOUBLER_CALIB` records the lesson: *a bounded term is only bounded usefully if the roster
spans its range*, and the `triggers` axis failed it (roster minimum 10, so 92% of decks
pinned the cap and the term was constant). Largest creature-type count across 113 decks:

| min | p10 | p25 | p50 | p75 | p90 | max |
|----:|----:|----:|----:|----:|----:|----:|
| 3 | 5 | 7 | 9 | 13 | 17 | 26 |

Floor **7** (p25 — a deck with six of a type is not a tribal deck), key **13** (p75), cap 12
reached at 18 (~p90). **23% of decks sit below the floor, 9% pin the cap**, so the term
discriminates across its whole range. `tests/test_deck.py::TestChosenTypePayoff` re-runs
that spread against the live roster rather than trusting these numbers — re-derive when the
roster moves, the standing `TIER_FLOOR_REQ` hazard.

Cap 12 rather than the doubler's 18 is a judgment, stated so it can be argued with: a
doubler multiplies whatever the deck already does; a chosen-type payoff pays off on ONE
type. A real build-around, a narrower one. Same size as `cost_scale_boost` (G-83).

### Roster diff

Measured by toggling `type_scale_payoff` off and re-running:

| surface | change |
|---|---|
| `suggest-homes` | 16 of 44 reachable family cards changed their top-5; **5 changed #1** |
| `cuts` | **0 of 113** decks changed their top-3; 3 of 14 maindecked copies moved down |
| tier floors | **0 of 113** — the role/quality vector is untouched by construction |

Every visible `suggest-homes` move is toward tribal density: Adaptive Automaton 57 → 74
(18 Dwarves), Chronicle of Victory 57 → 28a (16 Soldiers), Patchwork Banner 57 → 76
(20 Dragons). Banner of Kinship in deck 48 (13 Robots) went from the 5th most cuttable card
to the 7th, which is the mis-rank the term exists to correct.

### The count is printed, not just used

Every row carries `✦ N <type>`. G-52 says a verdict surface must print its evidence, and the
failure this closes was specifically a *stated count that came from nobody's tool* — so the
label alone would have reproduced it.

### Residuals

**Inherited from `creature_subtypes`, and front-only was measured and REJECTED.** It walks
every face of a type line. Of the 35 roster DFCs whose faces differ, **25 are
creature→creature transforms** (all-faces over-counts, since the back type needs a transform)
but **10 have a non-creature front** — a Saga or enchantment whose back genuinely is that
creature type, where front-only counts a hard **zero**. Front-only changes 23 of 113 decks'
best-type count and trades 25 over-counts for 10 silent zeroes, which is the worse direction.
The correct rule needs a per-face availability distinction the stored type line does not
carry; until then all-faces is the better of the two available approximations. G-63's column
list does not yet name TYPE on this path.

**Creatures only.** A few members read "permanent you control of that type"; a Kindred
enchantment or a type-bearing noncreature is missed.

### The NAMED-type half is deliberately unbuilt

A literal tribal lord ("Dwarves you control get +1/+1") is the obvious widening and was
measured: 124 pool cards name a specific creature type in a scaling clause, but
`cut_keep_score`'s `tribal` term already serves the 92 where the card **is** that type. That
leaves 32 — a small increment over an existing term — and the noun extraction visibly
misfires on it, pulling `equipment` and `food`, which are artifact types rather than creature
types. G-67's triage line applies: a pattern hole is fixed and measured, a taxonomy hole
re-scores the roster. This is the second.

The chosen-type half had no such overlap, which is exactly why it was the right half first.

---

## [K-15] The tagger had no `artifacts` rule at all, so an artifact deck's payoffs sank in every theme ranking

**Found 2026-09-14 (BS10-04), out of the question "why do the tooling's suggestions and the
cards I pick keep diverging?"** The measured answer from BS10-05 was that it is RANKING, not
reach: over 783 applied swaps the median rank of the card actually added is **407** of ~950
candidates. This is the largest single cause of that number.

### What was missing

`MECHANIC_RULES` had **no `artifacts` entry**. Every `artifacts` tag in the pool came from the
KEYWORD map — affinity, improvise, modular, station, prototype, craft, storied — so a card
whose entire text is "artifacts you control get +1/+1", or "draw a card for each artifact you
control", or "spend this mana only to cast an artifact spell", carried **no artifact theme**.
`suggest` / `cuts` / `suggest-homes` / centrality are all theme-fit driven, so those cards
ranked as though they had nothing to do with the deck built on them.

Deck 47 (mono-blue affinity) is the worked case. Of its 24 artifact-referencing nonland
cards the keyword path tagged 5, and **10 genuinely artifact-matters cards had no artifact
tag at all** — including both of the artifact-restricted mana sources the deck is built on
(Steelswarm Operator, Cargo Ship).

### Why it is a separate rule and not an entry in `_TYPE_MATTERS`

`_TYPE_MATTERS` (K-03's "a card whose text names a card TYPE it interacts with but never is")
looks like the natural home, and it is wrong here. Its first pattern is
`(a|an|target|another|each|any) <TYPE>`, which for artifacts matches **427 pool cards** —
every "destroy target artifact" ever printed. That is artifact HATE, and tagging it
`artifacts` would call a hoser a synergy piece, the G-42 shape. The type-matters mechanism
is right for Equipment and wrong for Artifact because only Artifact has a removal population
that large.

### The scope, measured against this file's own bands

`_ARTIFACT_MATTERS_RE` matches **273 pool cards, 1.71%** — between `exile cast` (1.68%) and
`pay life` (2.2%), and well under the **3.86%** that `exile cast` was explicitly capped to
avoid as "past the point where it still identifies an archetype". Two loosenings were
measured and REJECTED for landing there:

- **`whenever an artifact … enters` without the `an|another|one or more` anchor** also matches
  "when **this** artifact enters" — i.e. every artifact with an ETB trigger (Abzan Monument,
  Adherent's Heirloom). Those are artifacts, not artifact payoffs.
- **`artifact or creature` / `creature or artifact` is 236 cards** of generic either-type text
  (Secure Detention enchants either; Compleated Huntmaster sacs either). The `(?<!or )` and
  `(?! or creature)` guards are load-bearing, not tidiness.

Read on `_clean_text` (K-09), so affinity's own reminder text — which literally reads "for
each artifact you control" — cannot mint a hit; those cards already tag via the keyword.

### What it moved

Pool `artifacts` tag **158 → 415** cards. Roster diff, the K-12/K-14 shape:

- **0 of 112 tier floors moved**; band distribution identical at A 67 / B 41 / C 4. Expected
  and confirmed rather than assumed — G-80's rule is that tags feed `cuts`/`suggest`/
  centrality while `tier_band` grades on `role_tally`, which reads TEXT.
- `cuts` top-3 changed on **5 of 112** decks, #1 on 3 — each toward protecting an artifact
  card in an artifact deck (deck 21a's #1 cut was Radiant Lotus).
- `suggest` top-20 changed on **27** decks, #1 on 2.
- `central_themes` moved on 6 decks, and deck 47's **20 → 10 is the model getting sharper,
  not weaker**: `artifacts` went from 8 of its cards to 25 of 36 nonland, so the incidental
  tail (`Mutant`, `Ninja`, `Turtle`, `combat`, `vigilance`) stopped clearing the centrality
  bar. The deck now reads as an artifact deck. Both it and deck 51 needed their `#: tier:`
  figures re-grounded — K-12's mandated consequence, caught by the roster figure sweep.

**The validation that matters.** Re-ranking the 15 cards the user actually added to deck 47,
against the PRE-swap list (a scratch path, G-56, so `suggest` does not exclude them for
already being in the deck): **median rank 310 → 144, best rank 120 → 20**, 9 up and 5 down.
The five that moved down are the honest cost — four have no artifact-matters text at all and
are correctly untagged, and one, Three Steps Ahead ("a copy of target artifact **or** creature
you control"), is a genuine false negative bought by the 236-card `or creature` guard.

### Residuals

- **Being an artifact is not tagged, deliberately.** ~19% of the pool is artifacts; tagging
  them would destroy the theme. The "how many artifacts does this deck field" question is
  already answered correctly by G-83's `cost_scale_resource`, which reads the TYPE LINE.
- The `or creature` guard costs the genuine either-type cards an artifact deck would copy or
  sacrifice. Measured at 236 excluded against a handful of real ones; do not relax it without
  re-measuring both sides.
- BS10-01 / BS10-02 (the interaction taxonomy: exchange/gain control 79 of 84 missed,
  tap+stun 33 of 34) are the same class one model over and remain open.

---

## [G-85] "Effective avg MV" prices only the PRINTED alternative costs, and said so nowhere

**Added 2026-09-14 (BS10-07).** `effective_avg_mv` substitutes the printed alternative costs
`_ALT_COST_RE` finds — Warp, Plot, Foretell — and nothing else. `classify_cost` flags a much
wider ◊ set (affinity, improvise, convoke, delve, evoke, and the "costs {N} less" text rule)
that it never prices, because what those shrink by is a BOARD STATE the curve does not have.

So a deck whose entire premise is a discount printed **"effective avg MV 3.51 against 3.54
printed"** and meant the printed curve. Deck 47 (mono-blue affinity) carried seven such cards
plus three artifact-restricted mana sources, and the "correction" moved 0.03 on a list that
routinely casts a {6} for {U}{U}. That figure was read during a live tune. The ◊ list was
already on the page; what was missing is that the line calling itself *effective* does not use it.

### Disclosure, never pricing

`unpriced_discount_cards` is derived from the same two primitives the ◊ list and the effective
figure already use (`cheat_cost_cards` + `classify_cost`), so the three surfaces cannot
disagree (G-40). It is REPORT-ONLY at `stats` and `tier` and must stay so, for the reason G-25
and G-60 both give: the axis is fuzzy, and a score change on a fuzzy signal is what this file
keeps having to undo. Pricing affinity properly needs a board state no curve reading has.

### The floor is p75 of its own axis, not 1

`_UNPRICED_DISCLOSE_FLOOR = 3`, calibrated from the only population that can see the line —
the **43 decks that print an effective figure at all** — where the unpriced count runs
min 0 / p25 1 / p50 2 / p75 3 / p90 5 / max 11. At a floor of 1 the note fires on **83%** of
them, which is the G-07 saturation shape: a standing warning on four decks in five is one you
learn to skip. At 3 it fires on **14 of 43 (32%)**, and deck 47 — the case that found it —
carries 7.

That calibration carries the `TIER_FLOOR_REQ` hazard: it is a roster percentile, so it stops
discriminating if the distribution moves. The 14-of-43 figure is registered in
`check_docs.figure_drift` so a drift prompts re-derivation rather than going unnoticed —
the same treatment `tier_floor_spread` gets for `TIER_FLOOR_REQ` and G-84's population gets
for its floor/key.

**2026-11-02 (tooling Batch G) — the helper was blind to every KEYWORD discount.**
`unpriced_discount_cards` built its keyword map from `carddata[name]["keywords"]`. That is
a field `load_card_data` never carries, so it only ever saw the TEXT discounts ("costs {N}
less"): convoke, affinity, improvise and delve were invisible. Meanwhile the `stats` ◊ list
printed beside it reads `load_keywords()` (card-mana.csv) and named the same cards. The
docstring's "the three surfaces cannot disagree" was false the whole time, and nothing
noticed: the disclosure fired on enough decks through text discounts alone that its
silence on convoke never stood out.

It surfaced when the cast-on-curve table in `consistency` was made to disclose the
discounts it does not price. The new test (a Winnowing deck, convoke) could not pass while
the helper missed keywords. The fix reads `load_keywords()`, front-face aliased, and a
carddata entry that carries its own keywords still wins, which test fixtures use.
Measured:
- **31 of 134 decks' unpriced counts rose.**
- The disclosure population (decks printing an effective figure) is unchanged at **68**.
- p75 is still **3**, so the floor stands; it now fires on **27 of 68** (was 24).
- The floor-of-1 rate is now **93%** (was 83%); max 12 (was 11).

`figure_drift` caught the moved figures, and they were updated the same day.

## [G-86] Board presence is an axis, and nothing here measured it

**BOARD PRESENCE IS AN AXIS AND NOTHING HERE MEASURED IT until 2026-09-18.**

### What was missing

`grep -rn "board_power\|board power" scripts/*.py` returned **no hits**. The tier floor
reads interaction + card advantage; `cuts` reads theme fit and role credit; `stats`
counted creatures and never asked how big they are. So the question "why does this deck
look weak?" had no tool behind it, and the sum was hand-rolled **six-plus times in one
session** — the 2026-09-18 deck 41 tune, where the deck read weak while clearing an A
floor at **41 printed power across 19 creatures, rank 18 of 112**.

### It is a separate axis, and that is measured rather than asserted

Across the 112-deck roster, board power correlates with the two terms the floor DOES read
(interaction + card advantage) at **r = −0.147**, against a ±0.188 noise band at that n.
Indistinguishable from zero: the floor is not already seeing this in another form.

Distribution — min **23**, p10 **37**, p25 **45**, p50 **54**, p75 **66**, p90 **73**,
max **120**, mean 56.2.

### Report-only, and the reason is the same one three other rules give

A new term in `tier_band` silently re-grades the whole roster. That is why the protection
axis is kept out (G-25), why the X-cost advisory is kept out (G-60), why the
unpriced-discount disclosure is kept out (G-85), and why the payoff-density term was
simulated and DECLINED on 2026-09-03 — it moved 16 decks, cut the C band 9→1 and pushed A
to 62%, re-starting the saturation BS8-06 had just fixed.

`deck_quality_vector` publishes `board_power` / `board_unknown` so `quality --json` and the
rationale audit can reach them; `tier_band` ignores both. That is pinned behaviourally:
two decks differing only in creature SIZE must land in the same band.

### What it cannot see — disclosed, not guessed at

**Unknown power.** `lib.card_power` returns `None` for a printed `*`, `1+*` or `X` and
never coerces (G-16; `card_power(0)` is a real 0, the trap BS4-32 closed). Those copies are
counted SEPARATELY and never folded in as zero. This is not a corner case to wave away:
**70 of 112 decks** hold at least one such creature, **124 copies** in total, so a bare sum
would silently under-report on 62% of the roster. The stance is `count_conf`'s (G-48):
report the uncertainty, not just the number.

**Tokens and other created bodies read ZERO**, because they are not printed on a card in
the list. Doctor Doom's two 3/3 Doombots and Construct a Cosmic Cube's 2/1-per-turn
contribute nothing. `_makes_token` knows a card creates a token but not how big it is, and
parsing token sizes is a new pattern set carrying a whitelist's blind spots (G-67), so the
limitation is printed rather than half-modelled. **Read the figure as a FLOOR on what the
deck can present, never a ceiling.**

**Vehicles** are counted apart, not being creatures until crewed: 10 decks, 16 copies, 63
power.

### The de-duplication that came with it

`deck_quality_vector` had been running a SECOND in-loop `"Creature" in _primary_type(...)`
tally beside `board_power`'s — two answers to one question, this repo's dominant bug class
(G-70). It calls the helper now; verified a no-op at **0 creature-count diffs across all
112 decks** against a pre-change snapshot.

### The figure half, and why it shipped in the same change

Deck 41's board-power figure went stale **twice in one session** — 41→56 after one swap,
→57 after three more — while `deck.py tier 41 --audit-rationale` reported the block CURRENT
both times, because an unregistered figure is unauditable by construction. Registering the
metric and registering the CLAIM about it are one change, not two.

Two things were earned writing those patterns:

**`_FIG_GAP` is wrong for this figure.** The roster's only live board-power claim is a
worded delta — "Board power went 41 to 57" — and a gap of up to two lowercase words reads
`went 41` as a claim of 41, flagging the FROM side of the change the prose is documenting.
Adjacent forms only, plus one explicit TO-side pattern.

**`_ARROW_AFTER` only knew the arrow spelling.** `_FIG_RANGE_AFTER` is its worded form: a
figure followed by "to <digit>" is the FROM side. Two live instances on the roster (deck
41's board power, deck 47's "the axis went 6 to 7"), plus the same shape inside deck 41's
manabase line. It requires a DIGIT after "to" so "interaction 7 to answer a wrath" stays a
live claim. It is a new false-NEGATIVE surface and was counted as one: 0 live instances,
all 10 roster matches of the shape being genuine deltas or ranges.

### And the audit now says what it checked

A clean bill read "every figure matches the live vector" and MEANT "every figure I have a
pattern for matches". The gap between those is invisible, which is exactly how deck 41's
number rotted in plain sight. `audited_figure_keys()` is DERIVED from the pattern table —
never hand-listed, which would be a second source of truth for "which figures are audited"
— and `--audit-rationale` prints it on both the clean and the stale path, with an explicit
note that a number not on the list is unguarded.

Verification at the time: roster sweep reported **0 stale figures, unchanged**, so no new
false positives; the patterns were watched to FAIL on a mutated copy in all three prose
forms and to stay quiet on the correct value and on a verbless delta's FROM side.

## [G-87] A colour gated on a land TYPE is not a full source

### How it was found

The 2026-09-26 deck 17 tune (ten Verges, few typed lands). `deck.py mana` read
W 10 / U 10 / B 11 / R 10 / G 13 and `consistency` priced the five-colour cards around
57–67% on curve. A Monte Carlo that honoured each Verge's gate ("{T}: Add {R}. Activate only
if you control a Mountain or a Plains") put the same deck's average cast-on-curve, given
land drops, about **6 points lower** than the same simulation with the gates ignored. The
tool had no concept of the gate: `lib.land_production` filed the second colour as `free`.

### Scope — two templatings, and only two

Surveyed over every pool land with an "activate only if" mana line: 17 lines, of which 15
are the Verge cycle ("…a Mountain or a Plains", all ten) and the MSH basic cycle ("…if this
land entered this turn or if you control a basic land" — Gathering Place, Training Compound,
Dark Fortress, Gleaming Bastion and Hidden Lair). The other two are board states — Spire of
Industry ("you control an artifact") and Mirrex ("this land entered this turn") — and are
deliberately left unmodelled rather than answered wrongly.

### The model

`land_production` returns **`gated`**: `{colour: frozenset of WUBRG letters}`, an EMPTY set
meaning "any basic land". It is a SUBSET of `free`, following `chosen`'s precedent, so a
caller that only asks "can this land ever make R" (the recommender) is unchanged, and only
the COUNT prices the gate.

`deck_source_profile` now makes two passes — the whole manabase must be known before any
land is priced — and credits each gated colour by `gated_source_credit(enablers, nlands)`:
P(at least one of the TWO other lands you control is an enabler), hypergeometric over the
deck's other lands. Two lands on turn three is exactly the framing
`wishlist._CHECKLAND_BASIC_FLOOR` rests on for the checkland version of the same question,
so "met" means one thing. At 12 enablers in 24 lands it reads 0.78 (the floor's 76%), at 5
it reads 0.40, with none it is 0. Credits are summed and **rounded per colour**, not per
land: three Verges at 40% are one real source, where rounding each would make them zero.

Enablers are land TYPES, read from the front type line by `lib.land_basic_types`, so a
shockland ("Land — Mountain Plains") enables a Verge exactly as a basic does. A land is
never its own enabler.

### Validated against the simulation, not just asserted

The two models answer different questions (per-colour hypergeometric independence vs a
joint pip matching given land drops), so their LEVELS differ by construction. What must
agree is the CHANGE the gate makes. Nine decks, tool Δ vs simulation Δ in mean
cast-on-curve: 17 −4.9 / −5.0; 28 −9.6 / −7.2; 29 −6.4 / −5.7; 35a −4.3 / −6.1; 69b
−1.8 / −4.0; 58 −4.4 / −3.5; 45a −3.5 / −2.7; 19 −3.2 / −3.9; 06 −2.8 / −3.1. Mean absolute
disagreement **~1.1 points**, against a bias of **4.6 points** the old count carried. The
two-lands framing over-corrects slightly on deck 28 and under-corrects on 69b and 35a; a
three-lands framing was not adopted because it would trade those errors rather than remove
them, and it would stop agreeing with the checkland floor.

### Roster impact

**93 of 114 decks** run at least one gated land (Gathering Place alone: 69 copies).
**42** changed a source count, every change a decrease — distribution of sources removed
per deck: −1 ×14, −2 ×9, −3 ×10, −4 ×4, −5 ×4, −8 ×1 (deck 28, eight MSH lands against few
basics). **0 tier floors moved**: `tier_band` reads no source count. The rationale audit
and the flex-note sweep flagged three stale source figures (decks 78 ×3, 68a ×1), all
re-grounded in the same change; deck 17's tier block was rewritten because it described
the old behaviour.

### Residuals — named, not fixed here

- **The recommender half.** `suggest --lands` and `wishlist._land_value` read `free`, so a
  Verge still scores as a full dual in a deck that cannot enable it. The scoring change is
  a separate measurement (G-40: reaching a new caller is not free).
- **Two answers to "do I control a land of type X".** `tapland_kind`'s checkland gate
  counts the deck's BASICS only; this gate counts typed nonbasics too. A shockland meets
  both gates in play, so the checkland side is the conservative one — but it is a parallel
  definition, the G-70 shape.
- **Leyline of the Guildpact** makes every land every basic type and satisfies every gate;
  it is one card and is ignored, which reads conservative.
- **Per-card percentages in prose are unaudited** (G-26: an "N% on turn 5" has no
  deck-level value to look up). 42 decks' source counts moved; a percentage quoted in a
  `#: tier:` or note before this change may be stale without any warning.

**2026-10-06 — the recommender half.** `suggest_lands` now builds the deck's land
list with each land's basic types and passes `_land_value` a `gate_credit` map
({colour: `gated_source_credit(enablers, lands+1)`}); `_land_value` counts a gated colour
fractionally (`multi = min(1, 0.5 × effective colours)`, identical to the old step function
at whole numbers). `wishlist --rank` passes nothing and keeps full credit. Roster: 99 of 117
decks' land scores moved and 57 changed their #1 pick — in every spot-checked case a Verge
that had tied an untapped ungated dual on score and won the tiebreak now sits just behind
it (deck 1: Blood Crypt 11.84 over Blazemire Verge 11.54). The `tapland_kind` caller sets
(`suggest_lands`, `tapland_profile`) now include typed nonbasics' types, so a shockland
satisfies "unless you control a Plains" as G-87's gate already said; 0 roster changes.

**2026-10-25:** Gemstone Caverns (a luck counter) joins Mirrex and Spire of Industry as a
board-state gate scored as a free rainbow land. Leyline of the Guildpact is no longer silent: it is
disclosed by `consistency`'s every-land-any-colour line (G-35), though still not counted.

**2026-11-02 — the enchantments twin.** Constellation sat on the K-01 baseline because there was no
enchantments theme to map it onto. `_ENCHANTMENT_MATTERS_RE` is this rule one card type over, with
the same three guards: no hate templating, `(?<!or )`/`(?! or creature)`, and the
`an|another|one or more` enters anchor. It adds one guard of its own: the count gate's span
cannot cross a comma. The first draft read Volatile Orbit's "if you control a Planet, this
enchantment deals 4 damage" as a count of enchantments, which a 40-card sample caught. It
matches 101 pool cards (0.63%). In the roster, deck 90 (the enchantress Shrine deck) holds 6
and decks 29/29a hold 3–4.

## [K-16] `deck.py tribes` reads a card's OWN NAME as a tribal reference

`cmd_tribes`' type-matters scan asks, for each creature type the deck fields, whether any
reminder-stripped CLAUSE of a card's oracle text names it. A card's self-reference is a
clause like any other, so **"Exile Spirit Water Revival"** makes that card a Spirit payoff,
and **Winter Soldier, Icy Assassin** reads as a Soldier payoff.

The scan already carries one guard of exactly this shape — BS8-33 excluded types named
inside a `create … token` clause, because "The Earth King rewards Bear" off a 4/4 Bear token
was 320 of 902 roster rows. The self-name case is the same class and was not covered.

**Measured 2026-09-19, roster-wide:** 367 payoff rows, of which **73 name a type that also
appears in the card's own name**. Splitting those by whether the type survives deleting the
name from the text:

- **16 distinct cards are PURE false positives** — the type occurs nowhere else. Six
  Spider-Men (Spider-Gwen, Free Spirit; Spider-Man, To the Rescue; Spider-Man, Brooklyn
  Visionary; Spider-Woman, Secret Agent; Sun-Spider, Nimble Webber; Spider-Byte, Web Warden;
  Spectacular Spider-Man; Scarlet Spider, Kaine), plus Super-Skrull, Shark Shredder,
  Go Ninja Go, Enigma Drake, Avatar's Wrath, Avatar Aang, Winter Soldier and Spirit Water
  Revival.
- **30 are REAL payoffs credited for the wrong reason** — Lathliss, Dragon Queen genuinely
  rewards Dragons, but its real clause is token-creation and therefore excluded, leaving the
  name as the only surviving match. Fixing the self-name case alone would make these read as
  non-payoffs, so the two guards have to be considered together.

**How it was found.** Grading a 27-card pile against deck 16, `tribes` reported
"Spirit Water Revival — rewards Spirit (6 qualifying creatures)". The card is a draw spell
with a waterbend additional cost and has nothing to do with the Spirit creature type. The
phantom count was one step from becoming an argument for adding a Spirit producer to the
deck — **a false positive on a VERDICT surface reads as evidence** (G-52), which is the
same reason `suggest-homes` was made to print oracle text.

## What shipped (2026-09-19)

**`tribe_payoff_refs(name, text, deck_types)`** is now the single predicate behind the
payoff list. `cmd_tribes` calls it and so do the tests — which matters, because the previous
BS8-33 tests re-implemented the predicate inline and would have stayed green if the command
had stopped applying the guard. They pinned a copy, not the code.

The name strip goes through **`strip_own_name(name, text, placeholder)`**, built on
`_own_name_forms` — the full name, the front face of a split/DFC, and the pre-comma short
form — and now shared with `_upgrade_clauses`, so the two cannot drift about which spellings
count as a self-reference.

**The obvious fix was the wrong one, and this is the transferable part.** `_upgrade_clauses`
already did exactly this normalisation and had one caller, which reads as a textbook G-40
"wire the primitive to its second caller". But it LOWERCASES its text, and `_tribe_ref_re` is
case-SENSITIVE — deliberately, because Magic capitalises creature types in oracle text and a
case-insensitive scan would match prose like "in good spirits". Routing `cmd_tribes` through
it wholesale would have made **every** type reference stop matching, emptying the payoff list
rather than trimming it, and the visible symptom (fewer rows) would have looked like the fix
working. **Share the primitive, not the pipeline**: extract the part both callers agree on
and leave each one its own case handling. Verified by hashing `_upgrade_clauses` output
across all 15,867 pool cards before and after — byte-identical, so `screen` is unperturbed.

**Roster diff:** 367 → 336 payoff rows, 253 → 236 distinct cards, **0 newly admitted**. The
17 cards that lost every row are exactly the pure false positives above plus Goblin
Negotiation (whose only other "Goblin" sits in a token clause). One card changed type set
rather than disappearing: **Human Torch, Johnny Storm** keeps `Hero` — *"if you control
another Hero"* is a real payoff — and loses `Human`, which occurs only inside his own name.

**The 30 "real payoff, wrong reason" cards were a false alarm, and the correction is worth
recording.** The original measurement asked whether the type survives deleting the name from
the text, ignoring the token guard. The live question is narrower: does it survive in a
clause the token guard *admits*. Measured at the card level, the number of cards rescued by
also relaxing the token guard is **0** — a genuine lord nearly always has a second clause,
and Lathliss keeps Dragon on `{1}{R}: Dragons you control get +1/+0`, not on its name.

## Residual: BS8-33 discards the whole clause, which under-counts the other way

A lord that references a type AND creates a token of it in one sentence loses the reference,
because the guard drops the entire clause. Excising only the `create … token` SPAN and
scanning the remainder admits **17 more roster cards at 12 real / 5 false (71%)** — real:
Krenko, Mob Boss (*"X is the number of Goblins you control"*), Deeproot Pilgrimage, Genghis
Frog, Fíli the Pathfinder; false: Defend the Rider, Valor's Flagship, both Kuruk faces,
Dragonbroods' Relic.

**Measured and deliberately not folded in.** It is a different bug in the opposite direction
— K-16 over-counts, this under-counts — and 71% precision is a judgement call that deserves
its own pass rather than riding along on a fix whose own precision is 100%. Do not restart it
without re-measuring; the numbers above are the starting point.

`tribes` remains **report-only** — it feeds no score and no tier floor, so neither the bug
nor the residual can move a deck's grade.

## [G-88] The test suite must not write the repo's own data

**The incident (2026-10-01).** `tests/test_app_editor.py::TestRequestGuard::
test_a_post_with_no_origin_is_allowed` posted `/api/revert` with no Origin header to prove
the CSRF guard lets a non-browser client through. Every other write-endpoint test in that
module took the `library` fixture, which monkeypatches `app.DEFAULT_CSV` to a tmp file; this
one did not, so the request reached the REAL endpoint against the REAL `card-library.csv`.
`revert()` backs up the current file and restores the newest `.bak` by creation stamp — so
every pytest run undid the last write to the library.

It was invisible for weeks because the usual state is "the newest backup equals the current
file" (most library writes are committed before the suite next runs, and the revert's own
backup then makes the newest `.bak` identical again). The only trace was an extra `.bak`
per run in a gitignored pile of 224. It surfaced in the three-tool-gaps session:

- 15:54 `make refresh` → `tag_synergies --merge` tags four rows (Loading Zone, Doc Samson,
  Doubling Season, The Great Goblin) with `counters`.
- 16:08 the full suite runs; the probe backs the tagged file up
  (`card-library.csv.20261001-160850-*.bak`) and restores the 02:52 content — mtime and all,
  since backups are made with `copy2`. The commit that followed went out WITHOUT the tags.
- Restored by re-running the merge and committed (d4bd193).
- 18:47 the SessionStart hook's suite (code had changed since the last green run) reverted
  it AGAIN. The backups stamped 13:23 and 14:20 the same day are earlier runs of the same
  test, invisible because nothing had been written since the newest backup.

**Why a hook makes this worse than a dev-box annoyance.** `scripts/session_check.sh` runs the
whole suite at session start whenever the code tree changed. An ingest left uncommitted at
the end of one session would be silently reverted at the start of the next, and the next
commit would then carry the OLDER library — a data loss with every gate green.

**The fix has three layers.**

1. The test takes `library`. A 409 from the empty temp library is the endpoint's own answer,
   which is all it needs — it proves the guard let the request through.
2. An **autouse** `_sandboxed_library` fixture in `test_app_editor.py` copies the real
   library and mana files into `tmp_path` and points `app.DEFAULT_CSV` / `app.MANA_CSV` at the
   copies for every test. `library` still wins (its monkeypatch runs later). Opt-OUT, because
   opting in per test is exactly the shape that failed.
3. **`tests/conftest.py` fingerprints the repo's data** at `pytest_sessionstart` — the sha256
   of `card-library.csv`, `card-mana.csv`, `card-pool.csv`, `card-wishlist.csv`,
   `matches.csv`, `recommendations.csv`, `arena-cards.csv` and `collection-stamp.json`, every
   file under `decks/`, and the NAMES of the `.bak` files beside each — and
   `pytest_sessionfinish` fails the session (`ExitCode.TESTS_FAILED`, with the file list
   printed red) if any moved. **The `.bak` half is load-bearing**: a revert that restores
   identical bytes changes no content hash but always writes a backup.

**Watched it fail.** With only the guard in place and the OLD test file restored, the editor
module ran 27 tests, all passing, and the session exited 1 with
`card-library.csv (.bak files)` — the content-identical case, caught only by the `.bak`
half. The new `.bak` was deleted and the file checked out afterwards. With the fix, the full
suite (1,995 tests) exits 0 under the guard: no other test writes repo data.

**Standing rule this adds.** Never edit a data or deck file while a suite runs — the guard
will fail the run, and that is correct (it is the 2026-09-20 "no source edits mid-suite"
rule extended to data). If it fires: `git checkout -- <file>`, delete the new `.bak`, and
give the offending test a fixture that repoints the path.

**Under pytest-xdist only the controller checks (2026-12-27).** The suite runs across workers
now, and each worker is a pytest session of its own. A worker's window is not the run's: one
that starts after a bad write records the damage as its baseline, and one that is open during
another worker's write would blame itself. The controller fingerprints before the first worker
starts and after the last one exits, so it covers every test and reports once.
`tests/test_conftest_data_guard.py` pins it with a deliberate write, in one process and in two
workers, and was watched failing with the check removed.

## [K-17] The tagger invented tribes and split every type theme into two spellings

**Found by scan #11 (BS11-75…79), fixed 2026-10-02.**

**Invented tribes.** `_TRIBAL_PAYOFF_RES` captured `([A-Z][a-z]+)s you control`, i.e. the
plural minus one `s`. That is right for Knights and wrong for every other plural shape:
Elves → `Elve` (19 pool tags), Werewolves → `Werewolve` (8), Heroes → `Heroe` (8), Allies →
`Allie` (6), Dwarves → `Dwarve` (4) — 97 tags on 38 words that are not types, plus capitals
that are not types at all (`Equipped`, `Nontoken`, `Then`). The cost ran both ways: the junk
tag shared a theme with nothing, and the real tribe was missing from exactly the payoff
cards (Tyvar Kell, Voja, Allied Teamwork, Sokka's Charge, Immerwolf, Avengers Assemble!).
G-83 had fixed the identical singularisation bug in `deck.cost_scale_resource` a month
earlier; the fix reuses its shape — candidates (ies→y, ves→f/fe, es, s) checked against the
REAL type list, so a wrong guess fails to match instead of minting a type. The list is
Scryfall's creature / land / artifact / enchantment subtype catalogs, single-word entries,
embedded in `tag_synergies.py` so `build_pool`'s tagger fingerprint (G-18) re-derives the
pool when it changes. Follow-on the same day: same-form plurals (`Merfolk you control`,
26 pool cards' worth of text) and Mice/Oxen never reached the resolver because the template
demanded an `s` — 5 cards gained their tribe. `check_keywords.unknown_subtypes()` is the
list's falsifier (0 unknown today; soft, since a new set is a data refresh — G-69).
Library rows kept 20 junk tags after the rebuild because `--merge` only adds (K-09); they
were removed by name in the same commit.

**Two spellings per theme.** Type-line and `_TYPE_MATTERS` tags are Title-case
(`Equipment`), the theme rules lowercase (`equipment`), and `tags_for` de-duplicated
case-SENSITIVELY. Every consumer compares case-sensitively too, so 1,358 pool cards carried
both and double-counted the theme (deck 38: `Equipment 30` beside `equipment 23`), while a
card carrying only one spelling shared nothing with a card carrying only the other.
`--merge` de-duplicated case-insensitively, so library and pool also disagreed.
`canonical_tags` maps every tag to ONE spelling — the lowercase theme vocabulary
(`MECHANIC_RULES` names + `KEYWORD_THEMES` values) wins — and is applied at the end of
`tags_for` and to `--merge`'s kept tags. Eight collisions existed: Equipment, Aura, Saga,
Vehicle, Planeswalker, Food, Clue, Treasure.

**Three rule guards, same batch.**
- `blink` (BS11-76): 189 hits, ~37% false — 34 transform returns ("return it to the
  battlefield transformed") and 28 earthbend reminders. Now reminder-stripped (quotes kept,
  so a self-blink granted in quotes still counts) with a `(?! transformed)` guard: 130 hits,
  and the flashback blinks whose reminder said "graveyard" (Momentary Blink, Daydream) now
  count.
- `graveyard` (BS11-77): the crime definition, a Role token's upkeep rule and madness's
  "or put it into your graveyard" minted the theme on ~70 cards that never use the zone. A
  blanket reminder strip was measured first and REJECTED: 116 cards lost the tag, about 40
  of them real (descend, retrace, explore, collect evidence on cards Scryfall does not
  keyword). The fix strips only those three reminder families.
- `burn` (BS11-79): "deals 1 damage to you" (Talismans, painlands, Ancient Tomb — 37 cards
  whose only damage was that) is a cost. Inside quotes "you" is whoever received the ability
  (Relic Robber's token), so a quoted damage clause still counts.

**Roster diff (114 decks):** 0 tier floors moved (the floor reads role TEXT, not tags —
G-80), `cuts` top-3 changed in 10, cut #1 in one (deck 37), central-theme sets in 18; 1,773
pool tag cells changed. Deck 50a's `#: tier:` quoted 34 central themes against a live 33 and
was re-grounded.

**Residual, measured and left:** a SINGULAR reference — "Whenever a Dragon you control
attacks", "a Samurai or Warrior you control" — is not captured. Widening the first template
to singulars adds 492 pool tags across ~100 types, 59 of them `Army` from the amass reminder
alone; that is a G-67 widening needing its own measured pass, not a follow-on fix.

## [G-89] A Builder page is template + data, and the reason is the only thing stored

The first board typed the derived figures (floors, interaction, sources) into its data, and they
went stale at the first swap; that is why only the reason is stored.

**Image budget (2026-11-17).** The pack-pile board graded 116 cards against 18 decks, and the
page carries every deck card too: 995 cards against a 511-file artifact cap, one large image
each. `image_budget` ships the pile first, then commanders, then deck cards a reason names (the
suggested cuts), then the rest by name; a card left out is marked `nl` and the page shows it as
text. Alternate-art sheets are capped at `ART_SHEET_RESERVE` and filled pile-first.

**The pairs-only page (`builder.py swaps <slug> --out <dir>`, 2026-11-17).** When the question is
"this card or that one" rather than "where does this fit", the full board's decklists are noise. The
swap page reads `builds/<slug>/swaps.json` (each pair: deck, add, cut, verdict, reason, whether the
cut was a checked pairing) and shows each candidate beside the one deck card it would replace; text,
cost, type and owned counts are derived at render like the full board's, and a cut the deck no longer
runs is refused. Picks live in the artifact's `swaps` collection (`{pick, note}` per pair id), and
Copy picks prints `deck.py swap <id> --package` lines. Each card ships ONE 672 px image
(`img/lg/<id>.jpg`) that serves as both the thumbnail and the click-to-enlarge view, a modal
`<dialog>` that closes on Escape, a click or its close button and returns focus to the opener.
Each pair also offers OTHER CUTS (`alts`: the deck's five weakest-fit cards from
`rank_cut_candidates`, the `deck.py cuts` ranking) and shows what the swap does to the deck for
each choice (`delta`: tier floor plus the changed quality-vector figures, from the same
`_swap_edit_lines` + `deck_quality_vector` path `swap --package` previews with). The record is
`{pick, note, cut}` from the page plus `reply`, which Claude writes with an ArtifactData
`update`; the page writes only its own fields (`update` once a record exists), so a reply is
never erased. A Swap or Keep folds the pair to one line, reopened with a click.

**Where it came from (2026-11-01).** The Sultai pile (426 cards for decks 75-brawl
and 96) was first reviewed on a hand-built claude.ai board whose page held every figure
directly: each deck's interaction, card advantage, sources, crafts and the `cuts` ranks of
its list. The first swap made them wrong, and nothing could tell — the page had no link back
to the deck files. The owner then asked for the board as a standing tool on the GitHub
Pages site, which made "how does this stay true" the design question.

**The split.** `builds/<slug>/build.json` stores only what a person decided: which decks,
which piles, where each card sits, and the reason written for it. `builder.derive` reads
everything else from the deck model at render time (`deck_quality_vector`, `tier_band`,
`deck_color_sources` limited to the declared colours, `rank_cut_candidates`,
`deck_role_counts`, `role_coverage_flags`, `owned_qty`, `consistency --tempo`). Migrating the
Sultai board onto this produced field-identical data on all 426 cards except one line: the
sources string, where `deck_color_sources` padded a UBG deck with "W1 · R1" from a
commander-identity land (the G-37/BS11-17 residual) — fixed for display by reading only the
deck's declared colours.

**Reasons go stale with the deck, not with time.** A reason carries `graded_at`, a 12-char
hash of each deck's card multiset (quantity + `_ms_key`), so a swap marks it stale and a
`#: notes:` edit does not. Three "fits neither" cards on the Sultai board had been graded for
a plan the deck no longer had; the check exists for exactly that. `add-deck` deliberately
does NOT re-stamp existing reasons — a reason must not claim to have been graded against a
list it predates.

**What the page must not show or do.** The theme-fit grade is left off: in the Sultai pass it
read graveyard hate as on-theme in a graveyard deck (G-42) and rated removal tangential,
and a number on a card row reads as a verdict. Picks never write: `builder.py picks`
validates a copied block against the CURRENT deck (a cut must be in it, an add must not, a
protect request must change the header) and names everything it drops. Hidden roles
("counts as interaction") are shown as "incl. hidden" beside the counted figure and never
reach the floor letter, for the reason every report-only axis stays out of `tier_band`
(G-25, G-60, G-86). Ownership corrections become an `/ingest` batch (`reconcile_crafts
--set-exact`), because they can lower a count.

**The 511-file ceiling.** The first republish with a small and a large image per card was
refused at 640 entries: an artifact version holds at most 511 files, and one publish at most
255 files / 64 MB. The claude.ai board now ships one thumbnail sprite (`img/thumbs.jpg`) plus
one 672 px image per card, which fits about 500 cards. The Pages build hot-links Scryfall and
has no such limit; its image URLs are cached in `builds/<slug>/images.json` so the offline
Pages job needs no network.

**Alternate printings (2026-11-02).** The last approved item: every Arena artwork of a card,
view-only. One Scryfall search per 12 oracle ids with `game:arena unique:art` (a longer OR list
returned HTTP 400 — the URL overflowed); `unique:art` keeps one printing per ILLUSTRATION, so
the owner's "borderless, see-through text box" treatment of the same art collapses into the
original and never appears. Measured on the Sultai pile: 111 of 426 cards have more than one
artwork, 261 artworks in all, at most 6 for one card; every remaining "borderless" print checked
was a different illustration by a different artist. Frame flags keep only what a reader would
call a different look (showcase, borderless, full art, extended art, etched) — `legendary` and
`inverted` are on most modern cards and said nothing. On the artifact the arts ship as 5 sheets
of 60 cells (366×267 each, ~7 MB), not as files, for the 511-file reason above; on Pages they
hot-link Scryfall and open the full card. **Choosable since 2026-12-30**: the reason it was
view-only (an unknown set code was a hard INV-04 failure) went away with `card-printings.csv`
(G-65). "Use this art" stores `art: {deck key: "SET NUMBER"}` on the card's record, a request
like any mark; the page compares it with the printing the deck line names (`dp`, derived at
render) to tell a pending choice from one that has landed, `apply` writes it after the swaps so a
card being added can carry its art, and the cleanup moves it to `done`. `_cards_hash` reads
quantities and names only, so changing art never makes a reason or verdict stale.

**The picks workflow (2026-11-02, Batches 0/A/B/C).** Verdict stars are hand grades per card
per deck, stored beside the reasons and stamped with that deck's list hash; an import from an
analysis doc is stored with no stamp and reads *pre-draft* (dotted) until re-graded, a stamp
that no longer matches reads *stale* (dashed). The cut list replaced a native `<select>` that
could not show a card. Two bugs the browser walk caught are worth keeping: the hover preview
first GREW with each card, so the list moved under the pointer and the hover hopped to the
next card (a fixed height fixed it); and the arrow keys did nothing inside the phone card
sheet, because the page's keyboard handler returns early while any `<dialog>` is open and the
sheet IS one — keys a dialog must handle go before that guard. Per-deck Bench / Keep out made a
card "decided" per deck (in it, or Add/Cut/Bench/Keep out for it); a shared pile counts a card
decided only when every deck is, which is what the tab progress now reads. A deck key is its
pile's key, so `B` and `N` (the shared piles) are reserved — a Bruvac deck used to take `B`.

**Tests that hold it.** `tests/test_builder.py` (data model, staleness, picks parsing,
render, site, add-deck) and `tests/test_builder_template.py`, which runs the page's own
`project()`, `isApplied`, `conflicts` and `nextBand` under Node and compares the projection
with `deck_quality_vector` on a scratch copy of a real deck after the same swap.

**2026-11-02 — back faces.** The page showed only the FRONT of a transform or modal DFC.
`image_urls` took `card_faces[0]`, which is all a row thumbnail needs, but a reader
deciding on Rona or Tamiyo needs the other face. `back_image_urls` asks Scryfall only for
names with " // " and caches each answer in the same `images.json` under `back:<name>`.
A split, Adventure or Room card has one image showing both halves, so it is cached as ""
and never asked again: of the Sultai build's 21 split-name cards, 14 have a separate
back. The artifact target ships `img/lg/<id>--back.jpg` (14 more files, well inside the
511 cap), and Pages hot-links the URL. The pane and the zoom view have a ⟲ Flip button
and `f`. Row thumbnails, the hover peek and the sprite stay on the front.

**2026-11-02 — one-deck builds.** The owner said most builds will be for one deck, and a walk
of a one-deck copy of the Sultai board showed a page still laid out to compare decks: a `+G`
`⏸G` `⊘G` button triple on every row, verdict tags reading `G ★★`, a Compare tab that opened
on a one-option deck picker, the curve two tabs away, and an "In list" filter with nothing to
choose between. `ONE = DK.length===1` now gates five changes, and every two-deck path is
untouched:
- Compare is the home view, and the pile tabs become a Pile menu in the toolbar. The menu
  shows each pile's decided count, and the toolbar's filters, sort and bulk marks apply to
  Compare's candidate column (`toolbarFilter`, split out of `filtered`). The "In list"
  filter is HIDDEN rather than narrowed to In deck / Not in deck: the left column already
  excludes the deck's cards and the right column IS the deck, so it would filter nothing.
- The deck panel carries the live curve and the next-band line.
- Buttons read `+ Add` / `Bench` / `Keep out` / `− Cut`.
- Verdict and Decision lose their per-deck options.
- The candidates are grouped into verdict sections (`verdictSections`): ★★★…△, then
  ungraded, then ✗. ✗ starts collapsed and the choice is kept in `builder-prefs`. A
  collapsed section is out of `COLIDS.L`, so j/k and bulk marks skip it, and a jump to a
  card in it opens the section first (`revealCand`).

The shown labels (`PICKLAB`) leave the deck out, but Copy as text reads `FULLLAB`, so the
block `builder.py picks` parses is the same on one deck as on two.

**2026-11-03/04 — applying picks, and the board as a two-way record.** Three rounds of Glarb
picks were applied by hand from a dumped `picks` collection before `builder.py apply` existed;
round two found eight bench lines "unbenched" when four had only been cleared, and a dry run
of the new tool resurrected 25 add marks the owner had long since answered in chat — a mark
outlives the conversation that settled it. So:
- `apply <slug> --db <dump>` plans against the LIVE deck files (a pick the deck already shows
  is skipped as applied), writes swaps through `deck.py swap` and everything else in one
  INV-04-checked write, and leaves `cleanup.json`. Its `picks` updates MOVE each settled mark
  into the record's `done` history instead of deleting it, so a mark that leaves `picks` with
  no `done` entry is one the owner took back, and the two are told apart on the page; its
  `log` entry lists what landed. Bench lines the board no longer marks are only listed
  (`--retire-bench` removes them), because a Pages copy keeps its own picks.
- An unpaired add or cut is a decision too, so it is recorded in recommendations.csv with
  `Source` = `builder` and the missing half's columns blank (a blank add must not read as an
  unsurfaced one in `feedback`); `recommendation_row` caches its two models per deck.
- **Stale reasons were saturated**: after one Glarb trim every reason and verdict on the board
  read stale (426), so the warning said nothing. A reason or verdict is now stale only when a
  card that ENTERED or LEFT the deck since it was graded is its own card or is named in its
  reason (full name, split front, or a legend's short name of 4+ letters, whole word). The old
  list comes from `snapshots` in build.json, or the deck file's git history for a reason
  written before snapshots. Sultai: 426 → 231 reasons, verdicts 426 → 51 / 180, every one
  naming a card the trim moved.
- **Replies, suggestions, the size line.** Claude answers a note in the record's `reply` /
  `replyTo` (the note it answers; an edited note shows the reply as answering an earlier
  version), proposes cuts as `sug` (dashed, counted for nothing until accepted), and the deck
  panel shows "109 / 100 · 9 cuts to go". **The two writers raced**: the page saved with a
  whole-record `set`, so a page holding a copy older than Claude's reply erased it on its
  next save. It now sends only the fields the owner changed against the last copy it read,
  as an `update`, and never `reply` / `replyTo`; the skills write Claude's fields the same
  way. Residual: two writers changing the SAME field at once still last-writer-wins.
- **Republishing a page alone left 24 new cards without an image** and the thumbnail sprite a
  layout behind the page's sprite map. `publish-plan <out>` compares the page, sprites and
  large images with `.published.json` and lists what to send; `--mark` after the publish.

**A STANDALONE SWAP BOARD (2026-11-20).** `builder.py swaps <slug>` needs only
`builds/<slug>/swaps.json` — no `build.json` — so a board can exist without a pile project. The
swaps file may carry an optional ranked `crafts` list (`tier`, `tier_why`, `card`, `decks`, `why`,
`fallbacks`); the page renders it as a Craft order above the pairs, linking each owned stand-in to
its pair, and a `standin` verdict ("Stand-in") joins upgrade / sidegrade / spice. First use:
`builds/brawl-crafts`, the craft triage of the eight unfinished Brawl decks. A pair whose cut leaves
its deck makes the render refuse (as for every swap board), so re-render after swaps land.
**"I own this" marks (2026-11-21).** Every not-owned card on a swap board (the craft order and
each pair's cut side) has a toggle. A mark lives in the board's `owned` collection (doc id = the
card's image slug, `{own: 1|0, name}`), changes only what the PAGE counts as a craft, and leaves
Copy picks as a `reconcile_crafts --set-exact` block (one copy, the printing from `_printings`).
It never edits the library: run the block through /ingest, dry run first.

**Publishing and authoring tools (2026-11-29, tooling plan batches A and B).** Four publish
problems from the deck 108–110 boards, each closed in `builder.py`:
- **A partial upload was recorded by hand.** `publish-plan --mark` recorded every file, so
  sending four files to the Vraska board meant editing `.published.json` directly — once with
  a sha256 where `_file_sig` writes sha1. `--mark <path> …` now records exactly the files sent
  (a removed path records its removal); a path the render does not hold is refused and nothing
  is written.
- **The page and its sprite sheets went out of step.** The wrong thumbnails on the Zuko board
  came from republishing `index.html` without the rebuilt `img/thumbs.jpg`: the page carries a
  cell map for exactly the sheets it was rendered with. `tied_group` names the changed page and
  sheets (`img/thumbs.jpg`, `img/arts-N.jpg`); `--mark` refuses to record one side without the
  other, and the plan prints them as "send and mark together".
- **The sprite re-laid itself.** `_sprite` placed cells in the order image URLs arrived, so a
  re-render with the same cards produced different bytes (137 on the Vraska board) and forced a
  re-upload. Cells are SORTED by slug now; the sheet changes only when the card set does.
- **Large uploads were hand-batched.** `publish-plan --batches N` prints each publish as a JSON
  array (at most N files, never above 255), the page and its sheets first and together.

Two authoring gaps:
- **`builder.py suggest`** writes a suggested swap as BOTH halves, each naming the other in
  `pair`, as one ArtifactData batch: an `update` of `sug` alone (merged over the card's other
  suggestions, with `if_version` from a wrapped dump record) where a record exists, a `set`
  where none does. It refuses an add that is not on the build or already in the deck, and a cut
  the deck does not run. The page's paired accept (accept or dismiss either half and both
  settle) reads `pair` first and the older "Proposed for X." / "(pair: Y)" wording only as a
  fallback, so this is what keeps it reliable.
- **Board marks do not wake the session.** They are database writes; only a republish or a
  comment sent to Claude does. The page's **✉ Tell Claude** button posts one comment through
  the `comments` capability's `sendToClaude`, naming the cards: each new mark grouped by pick
  (an add with its chosen cut), new notes, and marks taken back since the last send. The
  baseline of the last send lives in the viewer's browser: it only decides what is "new", and
  losing it just lists every open mark. Consent is asked once, at the first send; the button is
  hidden unless `canSendToClaude()` is offered and disabled with the reason when it is not
  `available`. The board must declare `comments: {}` beside `db` and `user`. The send itself
  is untestable headless — `tellText` is pinned under Node, the button needs a person
  (regression scenario 25).

`builder.py reason --add [--pile K]` adds a card the build does not hold before recording its
reason, instead of failing (the Vraska build needed a separate `add` pass for 249 cards).

**Spell-type state gates, the card-count line and the reanimation note (2026-11-29, tooling
plan batches C and D).**
- **[G-76] Two families joined `_STATE_GATES`.** A payoff for casting a spell TYPE is worth the
  deck's count of that type, per 60 (`_STATE_SCALED`, the tier floor's scale), matched on
  reminder-stripped text (`_STATE_STRIPPED`, so a storm or prowess reminder is not a payoff on a
  card that only grants it). Measured across the roster before building, per the table's rule
  that a family earns a row only if a real deck can fail it: instant/sorcery payoffs, 47 decks,
  per 60 min 2.4 / p25 5 / p50 8 / p75 10 / max 15 (band thin ≤4, free ≥10); noncreature-spell
  payoffs, 67 decks, min 5 / p25 13 / p50 15 / p75 18 / max 25 (thin ≤10, free ≥18). Thin sits
  near p10 so the flag marks outliers rather than a quarter of the roster (G-07). Roster:
  instant/sorcery thin on 9 deck files, noncreature thin on 9 — 37a (sixteen noncreature
  payoffs, mostly Wizard tokens that ping on a noncreature spell, against 10 per 60) is the
  largest. FLURRY was measured and dropped: 28 decks, the cheap-spell proxy min 5.4 per 60,
  and casting two spells a turn depends on mana and hand, not the list. One measurement note:
  a variant file shares its parent's folder, so a sweep that labels rows by folder name shows
  35a's figures as "35-hack-n-slash" — label by file.
- **[G-34] `deck_size_problem` is `legal`'s size rule, extracted** (minimum 60 / 100, EXACT in a
  singleton format); `legality_report` and `deck_size_line` both call it. `quality` and `tier`
  print `Cards: N`; `stats` and `consistency`, whose headers already carry the count, print
  only the ⚠. Found on the deck 110 build, where a scratch copy read as 100 while holding 99.
- **[G-60] `free_return_cards` / `free_return_note`.** Enablers are the `Reanimation` role's own
  graveyard-clause patterns minus the self-recursion ones, read CLAUSE by clause: the broad
  pattern also matches "return this card from your graveyard" and "return all land cards", so
  each matched clause (with the dozen characters before it, since a match can start inside
  "this card") is rejected when it is about the card itself or is land-only; `targets`' MV-cap
  gate drops an enabler capped below `_TARGET_FAT_MV`. A first sweep that skipped the clause
  read counted Bloodghast and Lumra and put the enabler p75 at 4; read correctly, across the 53
  decks holding an enabler and an MV 5+ creature, enablers run p25 1 / p50 1 / p75 3 / max 24
  and targets p25 4 / p50 6 / p75 9 / max 18. Floor = the enabler p75 (3, per 60); the note
  fires on 13 of 149 deck files, deck 109 (24 enablers, 13 targets) the worked case. Report-only.

**Pile-first boards (2026-11-29, tooling plan F, option 1).** Deck 110 had to be drafted
before the Vraska board could exist, so `new` needs no real deck any more. The audit found a
true deckless board too large for a batch: every pick is keyed `add<KEY>` / `cut<KEY>` per
deck, and the template assumes a deck in about 180 places (13 single-key uses, 41 one-deck
branches, 54 `DECKS[...]` lookups, 41 `DK.` loops, 9 `CMP.deck`, 10 `LIVE[`). A SEED keeps
all of that working: `new --seed` writes `builds/<slug>/seed.txt` — `#: status: placeholder`,
the commander only, its line from `deck.py resolve` (G-65) — and the build treats it as an
ordinary deck read by path, marked `seed: true`. The page shows "Seed deck", the picks and
"N to add", and hides the floor, the tier gap and the Arena import, which mean nothing for a
list that does not exist. `apply` and `picks` skip a seed (a writer never takes a path, G-56).
`attach <slug> <key> <id>` replaces the seed with the drafted roster deck under the SAME key,
so every `add<KEY>` mark and verdict reads against the real deck; reasons keep their
`graded_at`, so `check` reports them as graded on the seed. The seed file is deleted (git keeps
it). Two earlier G-89 facts moved here from the rule for the word cap: a staleness rule that
flagged ANY deck change had marked all 426 Sultai reasons stale (2026-11-04), and republishing
`index.html` without its changed images left new cards blank. Residual: a seed's interaction
and card-advantage figures count only the commander plus the owner's adds — the draft's running
total, not a grade.

**2026-11-30 — a legend's SHORT name is a mention only when no other card shares it.** The
stale check matched "Urza" (the head before the comma) as a mention of Urza, Lord Protector,
so six reasons about Urza, Lord High Artificer went stale when Lord Protector entered deck
110. `shared_heads` lists the heads two different cards in the build share (its cards plus its
decks' lists), and `_name_forms` drops those, so such a card is matched by its full name only.
Measured across every board: 618 stale reasons before and after (none of today's rested on a
shared head), so it prevents the next false alarm rather than clearing any.

**Moved out of the CLAUDE.md rule 2026-12-20** (word cap): a ONE-DECK build opens on Compare
with verdict sections, and Copy as text stays deck-named (`FULLLAB`); a board past the
511-file cap ships large images pile-first (`image_budget`) and shows the rest as text.

**Board writes deep-merge (2026-12-20, deck 122).** The board database's `update` merges
nested objects RECURSIVELY. Measured on a scratch document: `{"pair": {"O": "X"}}` updated
with `{"pair": {}}` still read `{"O": "X"}`; a key written as `null` stores `null`, and
`{"__delete__": true}` (ArtifactData only; the page's `db.update` documents no sentinel)
removes it. Three bugs had this cause or its neighbour. (1) `apply`'s cleanup wrote the
smaller `pair` map, so four "cleared" pairs (Does Machines, Fateful Discovery, Krang,
Metalwork Colossus) survived and read as the page writing stale pairs back; `cleanup_ops` now
emits each record's exact `update` body with a cleared key as the delete sentinel, and
`cleanup.json` carries ready `batches`. (2) The page's own clear (choose-a-cut → none) had the
same flaw; `persist` now writes a cleared key as `null`, which both readers already treated as
unpaired. (3) An accepted swap is two queued writes to the add (the mark, then its pair), and
the live snapshot that landed between them REPLACED the record with the server's copy, so the
second write sent no pair — `apply` read the swap as an unpaired add plus an unpaired cut. The
snapshot handler now keeps the local copy of any record with a write in flight. Dismissing the
last suggestion on a card also deleted the record and Claude's reply with it; a record whose
server copy holds a reply or `done` history is now updated, never deleted. And `apply --hold
<card>` (repeatable; the short name before a comma matches) leaves named picks out, holding a
whole swap when either half is named, so a partial apply needs no hand-edited dump.

**One card, one name (2026-12-29).** `resolve_name` answered with the library's spelling for an
owned card and the pool's for an unowned one, so an owned two-faced card went in under its front
name and a later add under `Front // Back`. Two closed boards (Feather, Zuko) held a card twice,
each copy with its own reason. The resolver
now always returns the full pool name; a record already stored under its front name is found by
its key and keeps its spelling, because the board's marks are filed under it; `check` reports a
`duplicate`, and a test holds every repo build to one name per card.

## [G-90] `deck.py lands` plans a package of land swaps, and refuses to cut what it cannot price

**Why it exists.** `suggest --lands` ranks lands to ADD, on fixing value. It never named a cut
and could not say what a swap was worth, so the December 2026 rounds (184 land swaps in 35
decks) ran on throwaway scripts that patched the simulator from outside. This is that search
as a command (2026-12-28, tooling plan batch C).

**Method.** `simulate_tempo`'s play rule was split out as `_sim_play` and both readers call it,
so `consistency --tempo` and the planner cannot price one manabase differently (its output was
byte-identical on five decks before and after). Each round: rank the deck's cuttable lands by
what their slot is worth over a plain colourless land, rank the candidates in the weakest
slot, play every pairing of the two short lists, then the best few with more games; take the
best and repeat until the next is worth under 0.3 points. The score is the mean of
`consistency --tempo`'s "as built" column, one entry per priced card.

**Why it is fast.** A swap replaces one card in place, so on the same shuffles a game changes
only if that card was seen, or if a drawn fetch could have looked for it. `_LandTrial.diff`
replays just those games. Checked against full replays, 75 of 75 random swaps on three decks
matched to the last digit, and a test keeps pinning it. Runs take 5 to 45 seconds.

**The retest.** The best of hundreds of noisy comparisons is partly luck, so the finished
package is replayed on 8,000 shuffles the search never saw. A swap stays only if taking it
back out costs at least 0.15 points and more than twice the standard error.

**Against the hand-made packages** (the pre-swap lists of three decks, owned lands only, all
scored on 12,000 separate shuffles; percent of cards castable on their turn):

| Deck | Before | By hand | Planner |
|---|---|---|---|
| 56-brawl | 56.8 | 57.7 | 58.2 |
| 75-brawl | 43.8 | 48.4 | 49.5 |
| 78-brawl | 46.9 | 53.0 | 52.1, or 53.0 with the waived lands allowed |

Deck 78's gap is the keep rule working: Starfield Vocalist doubles the four "gain 1 life"
lands the owner chose to give up, so the planner keeps them until `--allow-cut` says so.

**What the first drafts cut, and the rule each earned.** Reading the plans, not the scores,
found every one of these:
- *Ancient Den and Seat of the Synod* out of artifact deck 110. `_primary_type` reads
  "Artifact Land" as "Land"; the check reads the printed front face now.
- *Elven Passage* out of an Elf deck. "You may behold an Elf. If you do, untap that land" is
  scored as always tapped, so an untap condition the simulation cannot see keeps a land. The
  same pattern first matched the MOUNT in "a Swamp or a Mountain" and froze every checkland.
- *Dies and attack doublers.* Teysa Karlov and Windcrag Siege were read as doubling a land's
  enters trigger. The doubler's event must be a land or a permanent entering.
- *Seven fetches over four findable lands* in deck 98. Five simulated turns never punish a
  fetch that finds nothing, so a swap that adds to that shortage is not proposed.

**The keep list is a whitelist on purpose.** `land_extras` knows the wordings of mana, entry,
fetch and five small riders (scry, surveil, life, ping, cycling); any other line makes the
land one that "does more than make mana". An unlisted wording therefore keeps a land by
mistake, which `--allow-cut` fixes, rather than cutting one by mistake, which nothing shows.
Across the roster's land lines at landing: 1,742 may be cut, 372 are kept for an ability, 38
for a type another card counts, 38 for a payoff the deck is built on, 31 by the deck's notes,
14 for a doubler, 11 by the protect list, 10 as artifacts and 10 for an unseen untap condition.

**Not proposed as adds** (`_LP_UNPRICED_RE`, named in the output): lands whose mana has a cost
or condition the simulation cannot see. Lotus Field, Gemstone Caverns, Aether Hub, Spire of
Industry, the "sacrifice it unless you pay" lands, Tarnished Citadel.

**Urborg and Yavimaya** give every land a type, so each land taps for that colour and meets a
checkland or a Verge gate (`grants` in `sim_land_model`). `suggest --lands` still skips them:
they make no mana of their own. `consistency`'s access table does not count them either.

**Across decks (batch D, 2026-12-28).** `lands --decks 84-124` and `--all` run the same plan per
deck in up to four worker processes. Each finished deck is saved to `.cycle/.land-plans.json`
(git-ignored) under a signature of the code, card data and options, so a stopped run carries on
and a rerun is instant; any edit to those inputs drops the saved rows. `--craft N` plans the
owned lands first, tries every unowned land on top, measures a shortlist of 2N as a package,
then the final N again, so a land that only duplicates another earns no slot. Decks 84–124
with `--craft 10` took 7 minutes and put Waterlogged Grove first (6 decks).

**A land's homes are measured, not ranked on `_land_value`.** `suggest-homes` used to place a
land by theme tags, so Flooded Strand had no useful answer and its cut hint was a spell. The
plan for this batch was a fast ranking on the fixing score with `--measure` as an option. On 58
deck and land pairs the fast score's rank correlation with the measured gain was 0.04 (Flooded
Strand), 0.07 (Adarkar Wastes) and 0.19 (Hengegate Pathway), and it named the same cut in 19.
So there is one path and it measures: about a second per deck, 13 seconds for a Brawl-only
land, 35 for one legal everywhere. On the lists from before the December round, every deck that
round chose for those three lands gains 0.3 points or more. A land with an ability, or one that
is an artifact or creature, also keeps the theme rows, with a land as the suggested cut.

**Spells you can play as lands (2026-12-29).** Bridgeworks Battle and Sink into Stupor went into
deck 125 by hand, for a Forest and an Island, because every land question here read a card by its
FRONT face. That is right for the 31 pool cards whose land back is reached by transforming (BS2-11
and G-37 fixed exactly that over-count) and wrong for the 50 whose back is played from hand.
`lib.spell_land_text` tells them apart, reading the back's "(Transforms from …)" and the front's
"transform": Sidequest: Catch a Fish says it only on the front. What each reader does with it:
- *Source counts* (`deck_source_profile`): a source of its land face's colours, listed under its own
  label, and not in the land count.
- *Opening hand and land drops* (`opening_land_stats`): a land against screw and toward every drop,
  never toward flood, since with lands enough you cast it.
- *`consistency --tempo` and the planner*: a land drop like any other, played after an equal card
  that is only a land. It meets no type gate.
- *`suggest --lands`*: a list of its own under the table. Ranked beside duals, a one-colour land
  would sit last and never be read.
- *`lands <id>`*: never a cut ("it is also a spell"), and never in the package search, which adds
  for mana alone and would always prefer the basic. Instead each is priced as a replacement for the
  land it costs least to lose, with the spell's text beside the figure. Cards whose land faces
  behave alike are measured once, so the list adds 3 to 6 seconds.

Measured at landing: 12 decks run one or more and gained 1 or 2 sources; **0 tier floors moved**, no
rationale went stale, and the 37 castability shortfalls are the same 37. On deck 125 the four
untapped ones not yet in the deck cost 0.0 points for a basic, and the tapped ones 0.2 to 0.3.
Since the same day `stats`, the dashboard's Types panel and the Builder's deck column print
"36 lands + 2 spells you can play as lands = 38 land drops", the interaction and card-advantage
figures say how many of their cards are "also playable as a land", and `tier` prints a line when
the floor rests on them: counted only as lands, decks 91, 94, 96, 110 and 124 would read B, not A.
They still count in full; whether they should is the owner's call. `section_fit` accepts such a
card under a land header, after `swap` had moved four of them out to the spells and each needed a `move` back.
**Residuals:** `suggest-homes` still places such a card by theme, as a spell; `lands --all` / `--craft` plan only
real lands; and the mana lost by casting the spell instead of playing it is not priced.

**Basics and self-sacrificing lands (2026-12-29).** A list of 44 spell-land swaps measured by a
throwaway script (which never asked `land_keep_reason`) had to be corrected twice, by the owner
asking "were sac-lands taken into account?" and then "was the number of basics checked?". The
planner itself failed the first question and half of the second:
- *A land that sacrifices itself.* It is a second landfall trigger, a land for the graveyard and a
  sacrifice, and the simulation sees one land. The old plans cut Fabled Passage and Prismatic Vista
  from Bumi's deck (119) for Command Tower and Reflecting Pool, and Vibrant Cityscape from deck 88
  for Brushland. With three cards that pay for it, or a commander that does (Hamza), such a land is
  now swapped only for another. `_LP_LAND_YARD_RE` is the list beside landfall: playing or returning
  lands from your graveyard, counting them there, or a trigger on one being sacrificed. PAYING a land
  as a cost (Zuran Orb) and an ultimate's emblem are not on it.
- *Basics.* A card that searches counted as ONE search however often it could, a deck with no fetch
  land was not checked at all, and nothing stopped an added basic fetch from outnumbering the
  basics. `basic_search_count` reads the printed number, 3 for "up to X" and 5 for a card that can
  search again and again (Threats Around Every Corner, The Earth King). Those two are planning
  figures, not measurements. A card counting basics in play (Phylath) keeps every one, and the plan
  prints a `Basics:` line naming what searches for one and what enchants one (Ossification).

Fifteen decks replanned before and after: the plans lost every swap of a sac-land for an ordinary
land (deck 119 from +3.9 points to +0.5, 89 from +3.5 to +1.3, 105 from +1.3 to nothing), and
still trade one such land for a better one (Fabled Passage for Marsh Flats in 106). Run time is
unchanged. **Residual:** a search for one basic type (Koth's Mountain) is met by any basic; and one or
two payoffs only print "gives up: its second landfall".

**Replayed fetches, paid searches, and hand-made swaps (2026-12-29, later the same day).**
- *A fetch played again from the graveyard searches again.* `replay_more` adds it to both checks
  (basics, and the lands a true fetch can find): 4 further searches when the COMMANDER does it
  (Szarel), 2 for a card you have to draw (Icetill Explorer, Mole Man, Ancient Greenwarden), and
  nothing more for a second one, since you still play one land a turn. The first version used 4 for
  both; one Mole Man among 60 cards then refused all three of deck 19b's Forest swaps. Both are
  planning figures. Cost, seen: deck 88 no longer takes Flooded Strand (+0.9 measured), because its
  four fetches and a replay would share four Plains.
- *A search that costs mana* (Shire Terrace, Promising Vein: "{1}, {T}, Sacrifice") now cracks in the
  simulation only when another untapped land can pay. Deck 89, the one deck running them, reads
  52.6% on curve, not 52.9%.
- *A swap typed by hand or applied as `--package`* skipped every check the planner makes: the
  seventeen spell-land swaps went in that way. `land_change_notes` prints the same facts in `swap`'s preview. It
  warns and never refuses.

**Residuals.** The mana a paid search spends is not charged to the spell it delays. Life paid for
mana is free here (the `Life:` line counts such lands). A land
that chooses its colour on entry, and a Pathway, are priced as true duals. Nonland mana,
spending restrictions and anything after turn five are not priced. The keep-by-notes rule
reads a sentence that names the land and says kept, keep or keeps, so "both Temples" is missed.

## [G-91] `deck.py coverage` lists what no deck plays, as a shortlist

**Why it exists.** On 2026-12-28 the owner asked which play styles none of the Brawl decks covered.
The answer took a throwaway script: thirty regexes over the pool, a commander search per gap, and a
hand count per deck. No command answered it. `similar` compares one deck with the others, `brawl`
ranks conversions, and `audit` grades what exists.

**What "plays" means.** The bar is 7 cards per 60, and 12 in a 100-card deck. It is measured: the
size of each deck's largest SPECIFIC theme has its 25th percentile at 7 across the 114 Standard decks
and at 12 across the 46 Brawl decks. Half the bar is a side theme. The figure is the most copies in
any ONE deck, because a roster total would call three decks with four Goblins each a Goblin deck.

**What it reuses.** Colours come from `commander_identity_lock`, tribal payoffs from
`tribe_payoff_refs`, hand attack from `hand_attack_effects`, board wipes from the Sweeper role, and
themes from the pool's tags. `_COVERAGE_SHAPES` holds only the effects no tag carries, and
`check_patterns` proves each one still matches the pool.

**Found while building it.**
- Equipment, Saga and Food topped the first tribe table: a few creatures carry each subtype. A
  type now counts only when most cards carrying it are creatures.
- "Don't untap during their next untap step" read as a lock. It is a one-turn freeze, so `next`
  is excluded.
- Krenko, Mob Boss was hidden behind weaker Goblin legends. He counts and makes Goblins in one
  sentence, which `tribe_payoff_refs` skips (K-16's residual), so commanders are ordered by how
  often their own text names the tribe.
- Emrakul, the World Anew led "stealing permanents" with three stealing cards a colourless deck
  could play. A commander whose colours hold fewer cards than the bar now sorts last.

**What it left out without saying so (closed the same day).** The owner asked what the report
checks, and three things were missing. Game plan: 41 of 46 Brawl decks are midrange, 3 control, 2
aggro and none combo, which no table showed. The generic themes (tokens, counters, lifegain) were
filtered out in silence, and so was any tagged mechanic at the side level outside the style table
(connive 11, cycling 10). All three print now, with the styles some deck does play.

**The `discard` tag reads the opponent's half.** Answering that question, the tag was quoted as
"your own discard: 9 cards in deck 109". Its rule matches "target player discards" and "discards
a". Read from the text (`self_discard_effects`), deck 108 holds 19 and plays the style. The first
draft counted "ward—discard a card", which is the opponent's cost (G-42).

**Residuals.** The plan is a hand-set header with midrange as the default, so a crowded midrange row
partly measures the label. A style that wins with a few cards (extra turns, alternate wins) reads uncovered in a
deck that runs two of them. A chosen-type payoff (G-84) serves every tribe and is counted for none.
A tribe's payoff count inherits K-16's skipped sentences. The commander order is evidence, not a
grade: read the card.
