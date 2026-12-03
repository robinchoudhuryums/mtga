Ingest a constructed deck the user pasted (an MTG Arena export) into the repo.

Input: an Arena deck export in $ARGUMENTS or the user's latest message
(`<qty> <Name> (<SET>) <collector#>` lines, optional `Deck`/section headers).

Steps:
1. Pick the next deck number and a short slug; create `decks/NN-slug/deck.txt`.
   Add a `#:` metadata header (name, format, colors, notes) and the card list
   (group nonland / lands for readability — grouping is cosmetic).
   **A Brawl export** starts with a `Commander` block. Put the commander's line under a
   `# Commander` section in the file (it counts toward the size) and add
   `#: commander: <name>`. Mind the inverted format labels (G-09): Arena's 100-card
   "Brawl" is `#: format: Historic Brawl` here, Arena's 60-card "Standard Brawl" is
   `#: format: Brawl`. A `Sideboard` / `Companion` block is not maindeck; leave it out.
1b. `python3 scripts/deck.py resolve --check NN` — every `(SET) COLLECTOR#` checked
   against known printings, strictly. An export can carry a printing the pool no longer
   holds (Scryfall moves printings, G-79); repair with `resolve --fix NN --apply`, never by
   retyping the fields.
1c. `python3 scripts/deck.py legal NN` — size (60, or exactly 100 for Historic Brawl),
   copy limit, format legality, and for Brawl the commander and every card's colour
   identity. A pasted Arena deck is legal in Arena by construction, so a failure here
   usually means a wrong `#: format:` label.
2. `python3 scripts/deck.py check NN` — see what's owned vs. flagged.
2b. **`python3 scripts/deck.py text NN` — read the full oracle text of the whole
   deck once, now.** Ingestion is the cheapest time to actually read every card:
   it surfaces mistyped/mismatched names (a wrong printing resolves to blank or the
   wrong text), off-color cards the `#: colors` guess missed, and hidden board-wide
   / leaves-play / alt-cost effects (flagged `⚠`) — so a later `/tune-deck` starts
   from a deck you've genuinely read, not a card list. Note anything surprising in
   the `#: notes`.
3. **Determine ownership intent.** If this is a deck the user has BUILT and
   owns, reconcile the catalog from it (a built deck is ownership evidence):
   `python3 scripts/import_arena.py decks/NN-slug/deck.txt` (basics are skipped by
   default since BS11-28; `--skip-basics` is still accepted)
   then **`make refresh`** — the ONE definition of the rebuild order (G-13): enrich,
   pool, `build_mana` (the card-mana.csv row INV-02 demands for every new card),
   tags, gallery, `check_all`. Never `enrich.py` alone: that left INV-02 red at the
   commit tail this skill ends with, on every deck that added a card (BS8-09). This
   adds owned-but-uncatalogued cards and raises undercounted quantities. If the deck is ASPIRATIONAL / not fully owned
   (a build target), do NOT reconcile — leave it as a WIP so `check` shows the
   craft targets.
4. Confirm colors from `python3 scripts/deck.py stats NN` and fix the `#: colors`
   label if the guess was wrong. Note any off-color splash.
5. If the library changed, `make refresh` in step 3 already rebuilt the gallery
   (quantity badges); nothing to run here.
6. `python3 scripts/validate.py` (or `/check`) to confirm clean.
7. Report the roster with `python3 scripts/deck.py list`, then commit the deck
   file (and card-library.csv / gallery.html if step 3 reconciled) per the shared
   **verify + commit tail** in `docs/verify-commit-tail.md` verbatim: `check_all`
   gates the commit, the message ends with the CURRENT session's
   `Co-Authored-By:` / `Claude-Session:` trailer and never contains the model ID,
   the push goes to the working branch (restarted from `main` first if its PR is
   already merged), and anything this closes in `.cycle/NEXT-SESSION.md` is
   edited in the same commit. This step used to spell out its own one-line commit
   instruction, which is how it missed every one of those rules.

Watch for: cards that are a DIFFERENT printing of one already catalogued (new
row, per one-row-per-printing); `//` double-faced names; the basics skip, on by
default, so basic lands don't pollute the collection. For a deck ALREADY in the repo that
drifted in Arena, use `deck.py sync` (dry run) or `deck.py verify <id>` instead of a new
deck file.
