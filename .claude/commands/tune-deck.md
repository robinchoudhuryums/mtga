Analyze a deck and propose improvements — with owned cards and craftable upgrades.

Input: a deck id in $ARGUMENTS (e.g. `18` or `18a`).

## Stage 0 — Read the play-style profile

Check CLAUDE.md's **Player Profile** for the default deck-building style on the
creative ↔ competitive dial, and honor any per-run override in $ARGUMENTS
(e.g. `19 competitive`, `19 creative`). The style changes how you weight cuts and
swaps (see "Play-style weighting" below) — not the data-gathering.

## Stage 0b — Ask how the deck has been LOSING (before any analysis)

The tools grade a list in isolation; the owner's games are the one input that says what
the list actually fails against. Run `python3 scripts/parse_matches.py --report --deck <id>`
and, **whenever the record is empty, thin, or the owner mentions games it cannot hold**,
ask for them in one short question before Stage 1. **Phone games never reach the desktop
`Player.log`** (G-74), so "I played five games on my phone" always means an empty record.
Ask, per loss: what the opponent was on (colours, key cards or archetype) and why it was
lost, in the closed vocabulary `flood · screw · slow · answer · removed · keep · misplay ·
outclassed` (G-74) — "slow" = out-tempoed, "answer" = had no answer to a threat,
"removed" = the key piece was killed.

Then:
- **Offer to log them** as hand rows, so the next tune can read them: one line each,
  `<deck> L opp=<archetype> why=<word> note=<free text>`, through
  `python3 scripts/parse_matches.py <file> --add` (dry run) then `--add --apply`
  (`/log-matches` Stage 1b owns the details). Never invent an `opp` or `why` the owner
  did not give.
- **Turn the answers into QUESTIONS for Stage 1, never into verdicts.** Five games is a
  sample that says what the deck has MET, not how good it is (G-57). "Lost to fliers"
  asks "does the list hold any answer to a flier?"; "slow" asks the early-game and tempo
  questions in Stages 2c-tempo and the scorecard; "screw/flood" asks `consistency`. The
  card text and the tools settle each one, and the report says which loss each finding
  answers.

## Stage 1 — Gather the full picture (before recommending anything)

Read the actual card text — never judge by mana value or a single subtype:
0. **`python3 scripts/deck.py text <id>` FIRST — phased ingestion.** Dump and
   *read* the full oracle text of every nonland card before running any other
   analysis. This is non-negotiable: the recurring mis-grade in past sessions came
   from grading a keep/cut/swap off a role label, a tag match, or a truncated
   `Card Text[:N]` slice — missing board-wide effects (M.O.D.O.K.), modal /
   leaves-play triggers (Momo), alt-costs, and deck-dependent scaling. The dump
   prints a `⚠` on exactly those classes (board-wide / modal / leaves-play /
   converge·devotion·affinity·X / ◊·△ cost). Ingest the whole deck's text here so
   nothing downstream is graded from a summary.
1. `python3 scripts/deck.py check <id>` — owned vs. craft targets.
2. `python3 scripts/deck.py stats <id>` — types, curve, the ◊ (cheaper) /
   △ (added-cost) flags, and a **Functional roles** breakdown (heuristic count of
   removal / counters / card advantage / ramp / anthems). Use the roles numbers —
   especially the interaction total — to ground the Health scorecard instead of
   eyeballing "light on interaction". Treat printed MV skeptically for ◊/△ cards.
   **Read the uncertainty, not just the number.** The classifier reports a false
   negative as a FACT — a card it can't parse contributes 0, and 0 reads as "none".
   `stats` prints `7`, `3 +2?`, or `8 +4? (3 unclassified)` plus a "⚠ Possible
   UNDER-COUNT — verify" list and a `(classifier found no role for N noncreature
   spell(s))` line. **Read those cards' text before citing the count** — deck 40a
   was once graded on interaction 3 against a hand count of 7. Also record
   **protection** (real ward/hexproof/indestructible, not combat pumps): a ZERO
   against a `#: protect:` build-around is a finding, and it is reported but
   deliberately NOT in the tier floor, so only a human read surfaces it.
   Two report-only lines are worth a sentence in the report when they print: the
   **`Enters-trigger removal`** line names the cards that repeat a removal-on-entry
   effect (spell copies, enter-as-a-copy, blink, recursion), which makes that SHAPE of
   removal worth more in this deck than its single-card text suggests; and a
   **reanimator** deck's `ⓘ … can come back from the graveyard` note says its curve
   reads higher than it plays, because the big creatures it returns are booked at their
   printed cost.
2c. `python3 scripts/deck.py consistency <id>` — the PROBABILITY layer `mana`
   lacks: keepable %, screw/flood, land-drop consistency, and per-card P(cast on
   curve) with a Karsten-style source recommendation. Run it whenever a splash, a
   double pip, or a top-end bomb is in question — it is what settles "is this
   actually castable" instead of hand-waving from a source count. Grade a modal /
   split / adventure card by the FACE YOU CAST: Decadent Dragon was drafted for
   its `{2}{B}` adventure half and cut once `consistency` priced its `{2}{R}{R}`
   FRONT face at 53% on turn four.
2c-bis. `python3 scripts/deck.py targets <id>` — do this deck's GATED cards have
   anything to point at? MV caps ("reanimate a creature MV 4 or less"), sacrifice
   costs and count thresholds all name a resource, and the count of cards satisfying
   it lives in the LIST, not in the card. Read this before cutting a gated card as
   weak — and before adding one. It is the automated half of the "state the count,
   then decide" discipline that overturned four dismissals.
   Its second block, STATE GATES, answers the mirror question and is the one that
   catches a bad CUT: a card gated on a game state the deck always reaches ("if you've
   drawn two or more cards this turn" in a deck built to draw two) is marked `free`,
   and a free condition is not a condition. Deck 43's Lake-town Toymaker was one
   confirmation from being cut as conditional while scoring fit 17 / power 2 / no
   detected role — its whole value was an interaction between three other cards. When
   a row says `free`, re-grade the card as if the clause were not there.
   The same block also prices **casting payoffs** (2026-11-29): a card that pays off
   "whenever you cast an instant or sorcery" or "a noncreature spell" is counted against
   how many such spells the list holds, per 60 cards. A `⚠ thin` or `✗ CANNOT turn on`
   row there is a payoff built for a resource the deck does not run — deck 37a holds 16
   noncreature-spell payoffs on 10 noncreature spells. Read it before adding another
   payoff, and as a cut signal for the payoffs (or an add signal for the spells).
   Its third block, LEGEND RULE, lists copy effects that keep legendary status: a
   `⚠ legend rule` row copies from a pool that is mostly your own legends, so each copy
   of one costs you a permanent. Read whether the card has other modes or targets before
   treating that as a cut.

2d. `python3 scripts/deck.py engines <id>` — enabler ↔ payoff balance (dead
   payoffs / under-enabled engine), and `python3 scripts/deck.py shape <id>` for
   WIDE vs TALL. Themes structurally cannot answer shape — `counters` is the same
   tag whether they all go on one creature or spread across twelve — and reading
   `#: archetype:` prose instead of measuring produced a real misread (deck 30 was
   called a wide deck from its own header while the open question was whether a
   TALL plan duplicated it). The header is the older claim; the measurement wins.
2e. `python3 scripts/parse_matches.py --report --deck <id>` — the deck's PLAYED record,
   if it has one: each match with play/draw, turns, the opponent's colours and cards, and
   the owner's loss reason. **Context only, and say so in the report.** At a few games it
   says what the deck has MET, not how good it is: never cite it as the reason for a cut,
   an add or a tier letter (G-57 — and the rubric's own finding that the record correlates
   with nothing at this sample size). Its use is a QUESTION to check in the card text: if
   three losses were all to fliers, does the list hold any answer to one? The card text
   and the tools above settle that, not the record.
2b. `python3 scripts/deck.py tier <id>` — the claimed `#: tier:` vs the tier its
   measurable quality vector supports. If the deck is being tuned to climb a tier,
   add `--to <NEXT>` (e.g. `--to A`): it prints the **exact measurable gap** (e.g.
   "+3 interaction") plus the owned, on-color, 0-wildcard cards that fill the short
   axis. Use this to make the tune **tier-targeted** — aim the Recommended-changes
   block at closing that specific axis, not generic "improvement." The tool does the
   arithmetic; the card SELECTION (which fillers preserve the engine/identity, what to
   cut) stays your judgment — protect signature/spice per the play-style profile.
3. `python3 scripts/deck.py mana <id>` — hybrid-aware color requirements. This,
   not stats' rough color identity, is the truth about how many sources each
   color needs. Hybrids don't demand their off-color.
4. `python3 scripts/deck.py tribes <id>` — creature subtypes and type-matters
   payoffs (which payoff cards reward which types, how many creatures qualify).
5. `python3 scripts/deck.py suggest <id>` — on-color, on-theme pool cards, owned
   vs. craftable with rarity (auto-filtered to the deck's format). Run it BOTH
   ways every time: `--owned --limit 0` to scour the whole collection for
   0-wildcard upgrades already in the roster, AND `--unowned --limit 0` for craft
   targets (these feed Section 6 — always evaluate them, even for a fully-owned deck).
   **`--limit 0` ON BOTH HALVES, and the craft half is the one that used to be
   missing it.** The default prints a top-20 WINDOW, and the ranking is theme fit —
   measured across 2543 applied swaps, the MEDIAN rank of the card actually added is
   **603** and only **7%** fell inside that window (G-22). So a tune
   that reads the default list is reading the page the eventual pick is usually not
   on. `suggest` now prints "top N of M ranked candidate(s)" so the window is
   visible; `deck.py feedback` reports the distribution. A card chosen for a
   mechanical interaction the tags do not encode ranks far down BY CONSTRUCTION —
   scan deeper, and treat a card's ABSENCE from the top of the list as no evidence.
   **Add `--full`** so the picks come with full oracle text + keyword line + ⚠
   flags — grade every ADD from that text, not the tag-match line (same phased-
   ingestion discipline as `text`/`cuts`; the funnel is "shortlist cheap, read the
   finalists"). For a themed deep-read of the whole library or pool, `query.py
   --synergy X --full` / `pool.py --synergy X --full` dump full text + keywords too.
   **When the question is "does this deck have payoffs for X", use `pool.py --regex
   '<effect shape>'`, not `--text`.** `--text` is a substring match, and a
   generically-worded effect never contains the noun — a chosen-type lord says "as
   this enters, choose a creature type" and never names the type, a steal effect says
   "exchange control". A zero-result substring sweep reads like a fact about the
   format when it is only an unverified search (K-13). Reminder text is stripped, so
   it reads a card the way the tagger and the role classifier do.
5b. **`suggest` alone is BLIND to structural needs — use the needs modes when the
   gap is structural.** The theme model answers "what SYNERGIZES"; it filters
   candidates to cards sharing a synergy theme, so a removal spell, a mana dork or
   a land can never surface through it no matter how badly the deck wants one.
   That is by design (the idf model was built to reject catch-alls) — the parallel
   path is `deck.py suggest <id> --needs` (fixing · acceleration · interaction in
   one view), or `--interaction` / `--ramp` / `--lands` individually. **If the
   scorecard says the deficit is interaction or mana, the fix comes from here, not
   from plain `suggest`.** Board-dependent removal is FLAGGED `⚠ scales w/ <axis>`
   with the deck's strength on that axis — grade those from text.
   `--interaction` prints two report-only columns per pick: `fills:` (the deck's
   interaction gaps it closes — a card type nothing answers yet, instant speed, a
   permanent answer) and `also:` (what else it does here: a noncreature spell for the
   deck's cast payoffs, a resource lane such as the artifact count, the copy and
   recursion effects that would fire its enters trigger again). **`--sort gap`** reorders by
   gaps closed instead of score. Interaction that ALSO feeds the engine is the strongest
   pick; deck 100's Reflection Net (a flash artifact that exiles) was chosen that way.
5c. **`python3 scripts/deck.py suggest <id> --lands` EVERY RUN — it is not gated on the
   scorecard, and it used to be.** 5b's "if the scorecard says the deficit is … mana"
   is the right rule for `--ramp` and `--interaction`, and it was the wrong one for
   `--lands` from the moment G-37 landed (2026-09-20): a land ALREADY IN THE DECK
   became a pick, so the recommender's commonest output is now "play a SECOND copy of
   the untapped dual you already run" — advice aimed squarely at a manabase that is
   NOT deficient, i.e. exactly the deck the gate skipped. **58 of 112 decks' #1 pick is
   a duplicate of a land they already play.** Deck 2 is the worked case that found
   this: mono-red, R 24, every card casting on curve at ≥90%, so no scorecard would
   ever have opened this list — and a second Fire Nation Palace was sitting in it,
   free, adding a firebending mana sink for zero change to any probability figure.
   **Read the TEMPO line, not just the colour counts.** `consistency` prints
   `ⓘ taplands: N of M nonbasic land(s) enter tapped`, split into unconditional and
   conditional. An UNCONDITIONAL tapland swapped for an untapped dual of the same
   colours moves no source count and no cast-on-curve figure — the whole gain is the
   turn it stops costing, and every probability surface here is blind to it by design
   (G-35). That is a real upgrade the scorecard cannot show you.
   A `·check` rider is deck-aware since 2026-09-22 — it is only credited as untapped
   when the deck actually runs a basic of the type the gate NAMES — so trust the
   marker, but read `·tapped?` as the human call G-37 says it is.
   **Then `python3 scripts/deck.py lands <id>` for the actual swaps (G-90, 2026-12-28).**
   `suggest --lands` ranks adds; `lands` searches for a PACKAGE, names each cut, and measures
   the set on fresh shuffles (5–45 seconds; it prints, never writes). Read both printed texts
   of each swap, its `gives up:` and `deck note:` lines, and the `kept:` list — a land kept
   for its ability is the owner's call to release with `--allow-cut "<land>"`. Its `Basics:` line
   says what searches for a basic; never measure land swaps with a script of your own, which
   skips every keep rule. Read its last list too,
   the spells you can also play as a land: each shows what the mana loses, often nothing, for a
   spell in a land's slot (Brawl decks only; no Standard set has them now). Carry the
   `swap --package` line into the Recommended-changes block with the package gain beside it.
5d. **`python3 scripts/deck.py consistency <id> --tempo` — what the tapped lands cost
   (2026-10-28).** The access table above cannot see the turn a tapland costs; `--tempo`
   simulates one land a turn with each land's enter clause read against the lands in
   play, twice per shuffle (as built, and every land untapped), and prints the gap per
   card and per turn. The roster median is **2.7** points of on-curve chance per card
   (p90 5.3) — a deck above ~5 has a manabase that is costing it games, which is the
   first thing to check when the owner reports losing to faster decks. **Judge a land swap
   by its measured gain**: `deck.py lands` prints it per swap; for a swap it did not propose,
   build a scratch copy (`consistency <path> --tempo` takes a path) and compare; a single land moves a deck ≤0.5 points, so a land plan is a
   package, not one card. Read the land TEXT before swapping — a tapland often carries the
   deck's engine (a self-sacrificing land in a Szarel deck), and the rarer untapped land
   that keeps the engine is the real alternative.
6. `python3 scripts/deck.py cuts <id>` — the ranked weakest-fit shortlist, with the
   full oracle text of the top candidates, a `⚠ context` flag on deck-dependent
   mechanics, `⚠interaction` on removal rows (with the deck's interaction count),
   `⚡` on a cost that is an UPSIDE in this deck, and `Pw`/`Uq` co-signals. It is a
   SHORTLIST SIGNAL, NOT A GRADE — it cannot see raw power or spice, so an
   off-theme bomb sorts high (Etali, whose text IS the deck's plan, sorted first in
   deck 24 purely because the classifier found no role on it). Read the printed
   text, then preview with `deck.py swap` before recommending. Also check the
   MIRROR of `⚡`: a fine card that fights your own engine (graveyard hate in a
   graveyard deck, hand attack against a deck you want holding cards) — no flag
   catches that, only a full-text read against the deck's plan. `cuts` now folds in a
   ✱ MULTIPLIER co-signal, because a doubler's value is in the rest of the deck and
   both halves of the cut score were blind to it — Delney, which doubles the triggered
   ability of every small creature in deck 46's engine layer, ranked as that deck's
   WEAKEST card while `suggest-homes` scored it correctly off the same primitive.
   **Before naming ANY cut, read the deck's `#: notes:` for cards the owner has already
   chosen to keep** ("Tidus kept by the owner", "the owner keeps Hangarback Assembler"),
   and treat them like `#: protect:`. A keep decision recorded in notes binds the next
   tune; on 2026-12-02 a card the notes said the owner kept was proposed as a cut three
   times in one session.
6a. **`python3 scripts/deck.py screen <id> <cards you are considering>`** — score a
   batch of candidates against the deck AS IT IS NOW, rather than against whatever
   plan it had when you last looked at them. Flags a ★ STRICT UPGRADE of a card
   already in the 60 (Prayer of Binding is Liminal Hold plus Flash, and nothing
   noticed while both sat in the same conversation) and a ✱ multiplier. Re-run it
   after any change of plan — stale verdicts are the failure it exists to prevent.
6b. `python3 scripts/deck.py flex <id>` — retire or retarget any `#~` line that is
   already stale before adding new ones, so the block doesn't accumulate two lines
   proposing the same cut.
7. For every card you'd cut OR keep, its full text is already in the Stage 1.0
   dump — a card's real value is in its text (tap engines, alt costs, token
   generation), which the tribes/curve/role tools miss.

**Grade-from-text rule (mandatory).** In the Stage 2 report, **quote the operative
oracle clause** for every card you cut, keep-as-signature, or swap — never a role
or tag label. If you can't quote it, you haven't read it: go back to the `text`
dump. This makes each grade auditable and is the enforced version of "read the
card."

**Verification pass (the secondary pass — do it before finalizing).** Re-read the
full text of every card named in a cut/keep/swap against this checklist, since a
label can hide any of them:
- **board-wide** — does it affect *all* creatures / permanents / each opponent?
  (a sweeper, an anthem, a team-buff, a one-sided wrath)
- **modal / leaves-play** — "choose one/two", or a trigger on dying / leaving /
  being sacrificed that changes its real value.
- **alt / added cost** — evoke/warp/flashback/kicker/station/improvise/affinity:
  the printed MV lies; grade the *effective* cost.
- **deck-dependent scaling** — converge/devotion/affinity/X/"for each artifact":
  check it against THIS deck's actual board, not in the abstract.
- **mis-grouping** — confirm the type line (a "land" or "Defender" may actually be
  an artifact-creature anchor that feeds your payoffs). If a re-read changes a
  grade, say so explicitly in the report ("on a full-text re-read, X is a keep
  because …").

## Stage 2 — Deliver a STRUCTURED report

Use these sections and headings, in order. Keep it scannable: severity- and
wildcard-tagged, with discrete swaps the user can accept or reject individually.

**1. Snapshot** — archetype · format · colors · card/land count · buildability
(owned N / craft M, with the wildcard breakdown by rarity). One status line.

**2. Health scorecard** — rate each dimension **Strong / OK / Weak** + one line:
mana base (sources vs. strict requirements, and the `consistency` cast-on-curve
numbers where a color is thin) · curve fit (for this archetype's speed; credit ◊
cost-reducers) · synergy density (theme/tribal count, payoff-to-enabler ratio from
`engines`) · interaction (amount AND type — the `stats` profile splits it by SPEED,
by what it answers (`Answers by type`, with a MIX flag) and by PERMANENCE (graveyard vs
exiled-until vs temporary); `suggest --interaction` names the gaps a pick `fills`) · card advantage / reach ·
**protection** (can the deck defend the permanent it wins with? a ZERO against a
`#: protect:` card is a real finding) · consistency (redundancy vs. singleton
context) · **early game** — count from the Stage 1.0 text dump the interaction that
costs **2 or less** (the profile splits speed, not cost) and the plays that affect the
board by turn 2–3, and read the `--tempo` turn-2/3 rows beside them. A deck that loses
"slow" is usually short here, and no other line of the scorecard shows it. **Carry the count uncertainty into the rating** — write "interaction 6
(+2 unread)", never a bare 6, when `stats` flagged unclassified cards.

**3. Keep — validated strengths + signature/spice** — engines/cards that are
working; say *explicitly* not to cut them (guardrail against over-tuning). Split
out a **Signature & spice** line: the cards that give the deck its identity / fun
factor. At a creative-leaning style these are *protected* — never cut them for a
generic upgrade unless they're actively non-functional.

**4. Findings** — tagged **Critical / Moderate / Minor**, each grounded in card
text; separate problems from opportunities.

**5. Recommended changes** — ranked; each a discrete swap:
`− Out / + In` | wildcard cost (rarity + owned/craft) | impact deltas (creatures /
tribe / curve / color) | **two-axis verdict: power (helps/neutral/hurts) + fit/fun
(on-identity/neutral/off-identity)** | confidence. Rating both axes keeps the
power-vs-flavor trade visible instead of collapsing it into one "worth it." **If the
goal is a tier climb, lead with the swaps that close the `deck.py tier --to` gap**
(the specific axis it named — e.g. interaction) and say how far each moves it toward
the next floor, so the block is aimed at the target, not scattered.

**6. Craft upgrades** — ALWAYS run `deck.py suggest <id> --unowned --limit 0` (it
auto-filters to the deck's `#: format:`; `--limit 0` for the median-603 reason in
Stage 1.5 — the default top-20 holds the eventual pick 7% of the time) and surface the craftable cards that
would improve the deck, read from card text (don't trust the tag match). Do this
**even when the deck is fully owned**. **Tag every pick with an explicit weight so
the user never burns a wildcard on a lateral card:**
- **★ Marked upgrade** — fills a real gap or a large power jump. Worth the
  wildcard; lead with these.
- **~ Sidegrade** — lateral / ~85% of something you already run. Name it only to
  say *skip it* (unless the user specifically wants it).
- **· Minor** — marginal. Explicitly tell the user not to spend a wildcard.

`suggest --unowned` prints a **`Decks` column** (cross-deck reuse: how many of the
user's decks the card is castable + on-theme in). Factor it into the weight — a
card that's only a ~ sidegrade *here* but a marked upgrade in 2-3 other decks earns
its wildcard on reuse (tag it "~ here / ★ across the roster" and name the other
decks). A pick that fits only this deck is judged on this deck alone.

**Before recommending ANY craft, check whether an OWNED card already does ~the
same job** (from the `--owned` scan) — if one does, the craft is at best a
sidegrade: recommend the owned card and downgrade the craft's weight. If nothing
clears the ★ bar, say so plainly ("no craft target beats what you own"). Prefer a
lower-rarity card that does ~90% of a rare's job. For WIP decks, also give the
craft plan for the not-yet-owned cards. Offer to record the top picks as a flex
block (carry the ★/~/· weight into the block).

**7. Routes / branches** — when directions genuinely diverge (e.g. more tempo vs.
more midrange), present as forks with trade-offs, not one linear answer.

**8. Decisions for you** — judgment calls that hinge on preference/meta; surface
them, don't decide unilaterally.

**9. Bottom line** — the single highest-value move + the net wildcard spend.

## Criteria (rules the report must honor)

- **Ground every call in card text.** When the tools contradict a first-glance
  judgment, the data wins — say so.
- **Wildcard-aware always.** Tag every craft with rarity + a worth-it verdict;
  prefer owned or lower-rarity alternatives (an uncommon that does ~90% of a
  rare's job usually wins).
- **Judge against the deck's own intent/archetype**, not a generic ideal.
- **Discrete, individually-acceptable swaps** — never a monolithic "new list."
- **Show before/after deltas** for each change.
- **Respect singleton-vs-playset context** — tuning a 60-card highlander differs
  from a 4-of Standard list.
- **A Brawl deck (`#: format: Brawl`, 100 cards, or `Standard Brawl`, 60) is graded and tuned as Brawl.**
  The 100-card tier floor is scaled per 60, so `tier --to` already asks for the right
  number of cards; `consistency` includes Arena's free first mulligan; and 100-card Brawl
  does not rotate, so no ⚠rot flag appears there (CLAUDE.md, Competitive Tiering). Count
  the commander as a card the deck always has, taxed {2} per recast, and build
  consistency from virtual copies only, since every card is a singleton.
  Four Brawl reads every tune makes, whatever the play-style dial:
  - **Run `deck.py redundancy <id>` every time.** A singleton draws a random slice of its
    plan, so the "virtual copies" pass is not a competitive-only luxury here — it is how
    the deck finds its engine in a 100-card library.
  - **Commander dependence.** Count the cards whose text needs the commander on the
    battlefield (or reads its type/name) and say what the deck does on the turns she is
    dead or taxed out. A list that is mostly dead cards without its commander has a single
    point of failure the tier floor cannot see.
  - **Commander protection.** The `protection` axis counts the deck; ask specifically
    what keeps the COMMANDER alive (ward, hexproof, indestructible, counter magic, a
    sacrifice outlet's recursion) — removal on her every turn is the commonest way a
    commander deck loses.
  - **The format is 1v1 at 25 life, and every opponent has a commander they can recast.**
    Answers that remove a threat permanently and cheaply matter more than in 60-card
    Standard, and a deck with no instant-speed answer to a recurring commander will meet
    one in nearly every game.

## Play-style weighting (creative ↔ competitive)

Apply the profile from Stage 0. The dial changes *recommendations*, never the
honesty of the data (always still report the by-the-numbers pick).

- **Creative-leaning** (default for this repo — see CLAUDE.md): optimize for
  interesting/entertaining play, not raw win-rate.
  - **Protect signature/spice cards** — don't cut a functional-but-quirky card
    just because a generic "better" option exists.
  - **Power-gap threshold for homogenizing swaps** — only suggest replacing a
    flavorful card with a staple when the power gap is *large*; otherwise keep
    the flavorful card and merely *note* the option.
  - **Reserve a fun budget** — leave ~15–20% of flex slots for pure-flavor picks
    even if suboptimal; call them out as intentional.
  - Frame trade-offs as choices ("the netdeck pick is X; your Y does ~85% and is
    more your style"), and lead with fit/fun in the two-axis verdict.
- **Competitive-leaning**: flip it — prioritize power, recommend the staples,
  minimal fun budget, lead with the power axis.
  - **Optimize consistency the "virtual copies first" way.** A singleton/highlander
    list draws a random slice of its plan; competitive quality wants redundancy. Run
    **`deck.py redundancy <id>`** — it flags the deck's *thin* effects and proposes
    **functional (virtual) copies FIRST** (distinct similar-but-different cards that do
    the same job, keeping the singleton feel), falling back to true **4-of duplicates**
    only when there aren't enough of acceptable quality. Prefer the functional fills;
    settle for duplicates only where the tool says a specific effect can't be
    diversified at comparable power. This is what lets a functionally-dense singleton
    grade A (the tier floor counts effects, not distinct cards) without losing its
    variety — grade the virtual copies from full text like any other add.
- **Balanced**: in between — surface both the staple and the spicy option and let
  the user pick.

## If asked to build it

Create a variant `<id>a`/`<id>b` (a full list — variants are self-contained), or
overwrite the base if the user wants it promoted to primary. Then show
`deck.py diff <base> <new>`, `deck.py mana <new>`, the Arena import block via
`deck.py arena <new>`, and the wildcard tally. Deck files save with a `.bak` and
must re-parse cleanly (INV-04).

**Then re-ground the prose the change just invalidated.** A tune moves the exact
figures the deck file argues from, so run:

```
python3 scripts/deck.py tier <id>                     # letter vs the new floor
python3 scripts/deck.py tier <id> --audit-rationale   # the ARGUMENT, not the letter
```

Fix every stale figure the audit names **in the same edit as the swap** — correcting
a quoted number to the live value is a factual correction, not a re-grade, so do it
directly. The tier LETTER is different: prompt the user, never auto-write it. Also
re-check `#: colors:` if the swap changed the deck's real castable colors (a stale
header manufactures phantom "uncastable" rows in `audit`/`mana`/`check`), and the
`# section` comment the add inherited from the cut — `swap --apply` warns on an
unambiguous mismatch, and a file that lies to the next reader is the cost of ignoring
it.

**Whenever you apply changes to a deck** (build or swap), finish by pasting the
`deck.py arena <id>` output — the clean, `Deck`-prefixed import block — directly
in chat. The user often imports on mobile (Arena → Decks → Import from clipboard)
and can't run the command themselves, so the raw file (with its `#` headers) is
useless to them; the pasted block is what they actually use.

## Recording flex swaps

When the report surfaces discrete swaps the user might want later (Section 5),
you can persist them as a **flex block** at the end of the deck file so they
travel with the deck instead of living only in chat. These are `#~` comment lines
— ignored by the parser, absent from the Arena export — so they're safe to append
to any list (see `decks/README.md` → *Flex section*):

```
# Flex — suggested swaps (comments; not part of the 60). See: deck.py flex <id>
#~ -Card Out | +Card In | one-line reason grounded in card text
```

Read them back with `deck.py flex <id>` (enriches each `+In` with cost, rarity,
owned count); the editing app shows them in a read-only panel. Promote one into
the 60 with `deck.py apply-flex <id> <n>` (dry-run by default; `--apply` writes a
`.bak` and drops the consumed flex line). To preview any swap's before/after
deltas first, use `deck.py swap <id> --cut A --add B` — it prints the real card
types (so a "vanilla flyer" that's actually a Bird won't slip past) plus the
card-count / creature / avg-MV / color-identity deltas. To preview the whole proposed SET
as one change, use `deck.py swap <id> --package "A=B" "C=D" …` — the combined vector,
tier floor and legality, plus each pair's identity verdict, with nothing written.

## Stage 8 — Hand the confirmed swaps to `/apply-changes`

This command PROPOSES; it never writes to a deck file. Once the user confirms a
set of swaps, run **`/apply-changes <id>`** and stop there — do not apply them
yourself. That skill is the only path carrying the three things a tune needs on
the way out: the F10 `quality --vs` regression guard, the mandatory
`tier <id> --audit-rationale` re-grounding (a swap moves the numbers the `#: tier:`
prose cites, by construction), and the shared verify+commit tail.

**Never hand-edit a deck line.** `deck.py swap --apply` (with `--section` to
relocate) and `deck.py move` are the only sanctioned write forms — retyping a
`(SET) COLLECTOR#` by hand is what G-65 and G-77 exist to prevent, and it has
invented wrong collector numbers twice.

If the user wants none of the swaps, that is a complete outcome: say so and stop.
