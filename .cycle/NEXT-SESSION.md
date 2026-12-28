# Handoff — start the next session here

Rewritten 2026-08-09 after the **broad-scan-3** cycle closed, updated 2026-08-12 for the
**broad-scan-4** cycle, refreshed 2026-08-19, and again 2026-08-24 (**§0-current is the
current state and supersedes anything under it where they disagree**; the dated records that used to sit below it are in `.cycle/HISTORY.md`). Written for a session with none of this one's context. Read it before
CLAUDE.md's Common Gotchas, not instead of them. The broad-scan-2 cycle it previously
described is in `.cycle/blocks/2026-08-broad-scan2-*.md` if you need it.

**Read the evidence file when a rule's reasoning matters.** CLAUDE.md carries the RULE and
any live residual; the incident and measurement live under the anchor the rule ends with —
`[G-nn]` / `[K-nn]` in `docs/gotchas.md`, `[C-nn]` in `docs/cycle-config.md`. Nothing was
deleted; open the long form before deciding a rule looks arbitrary.

**Also live: `docs/systems-map.md`** — which command answers a question, and why two
commands disagree.

---

## 0-current. STATE STAMPS, newest first (READ THIS FIRST)

The heading used to read "THE 2026-08-24 SESSION" while the stamps under it ran to
2026-10-01 (BS11-65). The NEWEST stamp is always the first one; each supersedes the
stamps below it where they disagree.

> **STATE STAMP, 2026-12-27 (NEWEST — supersedes the stamps below where they disagree).**
> A five-batch tooling plan is under way; batches A, B and C are done (C is `deck.py lands`, G-90), D (the planner across decks, and land placement) is next:
> `.cycle/tooling-plan-2026-12-27.md` (A faster checks, B small fixes, C land swap planner,
> D planner across decks, E notes). The rest of this file is brought up to date in batch E.
>
> **STATE STAMP, 2026-12-14 (supersedes the stamps below where they disagree).**
> Decks 115–119 drafted this month (Omo, Goro ×2, Calix, Bumi); 115 got the Kira → Rapid
> Hybridization and Three Tree Mascot → Wan Shi Tong swaps. **The 2026-12 tooling plan is COMPLETE
> and its doc deleted** (blocks `.cycle/blocks/11-tooling-plan-dec-A/B/C/D-broad-implement.md`, E
> declined in `-E-declined.md`): classifier holes + tune-plan cut guard + `check_roles --suspects`;
> board versions / `builder.py close` / quieter sweeps; a pool miss says why; working-doc status
> lines + `scripts/cycle_docs.py`. 13 finished Builder boards were closed and all 14 due working
> docs were folded into their decks' `#: notes:` — the "Open:" notes there carry the owner
> decisions they held (93 tier letter, 97 Dogs depth, 103 Thryx swap, 104 two measured upgrades,
> 81 Dragon-forge/blue builds, 94 the 2026-10-27 fits sweep, 110 Cloudsculpt Armorer).
>
> **STATE STAMP, 2026-12-01.**
> **The `interaction_traits` follow-on is DONE** (it reads its scope from `answer_types`; the old
> noncreature cue list is deleted; record `.cycle/blocks/deck110-followon-interaction-traits-broad-implement.md`).
> **Deck 110 (Stone Fleet):** owner rounds 15-21 applied (each in its `#: notes:`), and the deck was
> ingested as fully crafted (`reconcile_crafts`, 26 cards; deck 102 became buildable too). Proud
> Pack-Rhino (for Elsha) and Cloudsculpt Armorer (for Starship Enterprise) are board SUGGESTIONS only.
> **Pool refreshed 2026-12-01 after the MBC fix:** Scryfall stopped listing MBC as an Arena printing,
> so Oracle of the Alpha was re-keyed to YDMU 4 (`enrich.py --repoint`) and deck 103's line fixed
> (`resolve --fix`). `build_pool` now warns when a refetch drops a printing the repo holds (G-79).
>
> **STATE STAMP, 2026-11-30.**
> **The six-batch deck-110 tooling plan is DONE (2026-12-01) and its doc deleted;** the record is
> `.cycle/blocks/deck110-batch12-`, `-batch3-`, `-batch4-`, `-batch5-` and `-batch6-broad-implement.md`.
> (Its open follow-on, `interaction_traits`, closed 2026-12-01.)
>
> **STATE STAMP, 2026-11-29.**
> **The six-batch tooling plan of 2026-11-29 is DONE** (blocks `11-tooling-plan-AB/CD/EF/F-*`; the
> plan doc is deleted): Builder publishing safety, board authoring incl. a "Tell Claude" button,
> spell-count state gates and a card-count warning, a reanimation curve disclosure, removal-upgrade
> and blink lanes in `suggest-homes`, and pile-first boards (`builder.py new --seed`, then
> `attach`). Decks 108 and 109 are settled; deck 110
> (Stone Fleet, Vraska) awaits owner picks on its board (`builds/vraska`, working doc
> `.cycle/vraska-pile-analysis.md`). New this session: a suggested swap's two halves settle
> together on the board, and swap-package names open the card image.

> **Older stamps and every dated section below them (2026-08-09 → 2026-11-02) moved VERBATIM to
> `.cycle/HISTORY.md` on 2026-12-14**, under "NEXT-SESSION.md records, moved 2026-12-14". This
> file is read FIRST by every fresh session and had grown to 1,238 lines; `check_all` now
> soft-warns past 400 (`scripts/cycle_docs.py`). Keep it to the current state: new stamps go on
> top, and a stamp older than the last two cycles moves to HISTORY.md.
