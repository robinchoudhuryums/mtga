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

- **Deck 129 (Clone Club, Jackal, Genius Geneticist, green-blue 100-card Brawl) DRAFTED (2026-12-30).** Last of the owner's four (Hylda 126, Goatnapper 127, Eriette 128, Jackal 129). A ladder of creatures at every mana value, each copied when it matches Jackal's power: thirteen at mana value 1 plus seven X creatures, because a goldfish simulation showed the first rung decides the game. Floor A, claimed B provisional and unplayed. Bench of 33 graded cards in `builds/clone-club` (key J), board https://claude.ai/artifact/GfXSsDbUXpL4LBWy4VgXT3 (slug 7eda1b2c-b221-4409-ba09-4dfdbd1e9556). `deck.py lands` crashed on this deck when its plan cut the last basic search (Prismatic Vista); fixed the same day with a test.
- **Deck 128 (Strings Attached, Eriette the Beguiler, white-blue-black 100-card Brawl) DRAFTED (2026-12-30).** Aura theft: 24 Auras steal what they are put on, up to their own mana value; Thassa and Restoration Angel keep a stolen creature for good; Starfield of Nyx, Sun Titan, Tameshi and three copy enchantments repeat the steal without targeting. Floor A, claimed B provisional and unplayed. Bench of 51 graded cards in `builds/strings-attached` (key E), board https://claude.ai/artifact/UTKbh383DnsbbizX3XQMg6 (slug de538b17-c151-424a-8199-8c13cc459363). Tooling hole seen while drafting: Bound in Gold and Faith's Fetters ("Enchanted permanent can't attack…") score no removal role, while the same text with "creature" (Lawmage's Binding) does. 
- **Deck 127 (Kid Napping, The Grand Goatnapper, black-red 100-card Brawl) DRAFTED (2026-12-30).** Goats and changelings discount nine-to-twelve mana spells; the commander marks and steals a creature each turn; Kiki-Jiki plus Zealous Conscripts is an endless-attackers combo. Floor A, claimed B provisional and unplayed. Bench of 40 graded cards in `builds/kid-napping` (key G), board https://claude.ai/artifact/4AMfprnnAroNSVzJYg3YMt (slug 1999d90e-a549-4095-9036-35dc021886f7).
- **Deck 126: ten swaps in two rounds; five of the owner's board picks applied and the board re-graded (2026-12-30).** In: Cyclonic Rift, Faramir, Gold-Forged Thopteryx, Namor, Lavinia. Then five more, also applied (`.cycle/hylda-pile-analysis.md` §6): Roaming Throne, Spark Double, Thousand-Year Elixir, The One Ring, Ojutai Exemplars. Ace Flockbringer then replaced Raft Security Officer. Frost Titan replaced Suppression Ray. Icewrought Sentry stays. Urza replaced Azorius Signet and North Pole Patrol replaced No More Lies. Then Kykar replaced Rapid Hybridization, Esper Sentinel replaced Rapier Wit and Ornithopter of Paradise replaced Ring of the Lucii. Sink into Stupor replaced one Snow-Covered Plains. Nothing is waiting; Windswept Heath for one Snow-Covered Island is optional (+0.3).
- **Deck 126 (Cold Shoulder, Hylda of the Icy Crown, white-blue 100-card Brawl) DRAFTED (2026-12-30).** Tap control, floor A, claimed B provisional and unplayed; Intruder Alarm plus Zhalfirin Decoy or Kapsho Kitefins plus a mana creature is an endless-4/4 combo (deck notes). Bench of 172 cards in `builds/cold-shoulder` (key H), board https://claude.ai/artifact/SgWFLJB4FwjyMRbYXjM1bG (slug cff87f69-97ee-460b-bcca-2980c4597703). The owner then brought a 147-card pile (2026-12-30): all graded, plan in `.cycle/hylda-pile-analysis.md`, 7 recommended swaps plus 15 snow basics and 3 optional swaps suggested on the board, six swaps and the snow basics APPLIED (Kiora kept by the owner; Virtue of Loyalty for Quiet Contemplation still open). White-blue Birds is on hold behind the owner's draft list.
- **All six tooling gaps closed (2026-12-29)**, blocks `11-tooling-gaps-broad-implement.md` and `11-coverage-command-broad-implement.md`. `deck.py coverage` lists what no deck plays; run it when the owner wants a new deck idea (it prints decks per game plan too: 41 of 46 Brawl decks are midrange, none combo). The owner leans to white-blue Birds under Kastral next. The owner has not said whether spells playable as lands count in full toward the tier floor (91, 94, 96, 110, 124 hold their A on them).
- **Spells playable as lands (2026-12-29): 17 swaps in 12 Brawl decks APPLIED** (91, 96, 110, 92, 88, 56, 95, 86, 114, 112, 125, 121; each deck's notes carry its line). 26 more were offered and not chosen: Fell the Profane for a Swamp in 87, 93, 104, 108, an Island in 22, 75, 98, 116, 122, a Mountain in 109, a Forest in 105, Fabled Passage in 113, Hidden Lair in 100, Isolated Chapel in 106; Bridgeworks Battle for a Forest in 94, 97, 105, 115 and Canopy Vista in 117; Witch Enchanter for a Plains in 104, Bleachbone Verge in 106, Gathering Place in 78; Shatterskull Smashing for a Mountain in 118; Sink into Stupor for an Island in 115, 120; Stump Stomp for Thornspire Verge in 124. Not decks 89 or 119. The planner's basics and sac-land rules landed the same day (G-90).
- **Deck 125 (Solve for X) board is open, awaiting the owner's picks (2026-12-28).** Project `builds/solve-for-x` (100 cards, key S), board https://claude.ai/artifact/HBNSvWaXUpY4NK2adUatfw. Thirty-one swaps are APPLIED (2027-01-01: Kamahl's Druidic Vow for Unstoppable Plan, Naru Meha for Valley Floodcaller; 2026-12-29: Disciple of Freyalise for a Forest, Bridgeworks Battle for a Forest, Sink into Stupor for an Island, The Ozolith for Broodguard Elite, Spinning Wheel Kick for Swiftfoot Boots, Primal Might for Mana Sculpt, Rhystic Study for Geometer's Arthropod); floor A, interaction 15, card advantage 9. All 208 board cards are graded. Two swaps are SUGGESTED and held by the owner: Solve the Equation for Chrome Host Seedshark, Mystical Tutor for Glamdring. The owner keeps Jadzia, Stonecoil Serpent, Berta and Blue Sun's Twilight; Simic Ascendancy stays optional. Troyan for a mana piece was asked about and advised against (2026-12-29). Star Trek Doctors were checked: Bones McCoy is the only new fit, benched; most Doctors are white and illegal here. Still marked and open: adds Flux Channeler, Troyan, Shark Typhoon, Nissa, Evolution Sage, Green Sun's Twilight. Ask about Jadzi, Steward of Fate (unmarked) and unprotecting Geometer's Arthropod. TOOLING HOLE: a card added to a build by its front name (Jin-Gitaxias, Glamdring) shows twice once the deck line stores `Front // Back`; fixed by hand twice in build.json, the real fix is in builder.py's name join. Read the picks with `builder.py apply solve-for-x --db <dump>`.
- **Deck 22-brawl (Hama waterbend): seventeen swaps APPLIED (2026-12-28/29), board current.** Project `builds/hama` (182 cards, key H), board https://claude.ai/artifact/4JuRn7Uy2A9eFZBJMfVcFR. Floor A, interaction 13, card advantage 14, board power 79. No suggestion pending.
- **Deck 3-brawl (Dion Knights) board is open, awaiting the owner's picks (2026-12-28).** Project `builds/knights-edge` (161 cards graded, key K), board https://claude.ai/artifact/TvgYNTDEBVfiUTVRDaaBUr (slug da0c6494-7532-4c36-8a5b-eb29dacd836f). Nineteen swaps are APPLIED (sixteen spells led by Picard, Jitte, Cloud, Odric, Sephara, The One Ring, The Seriema and God-Eternal Oketra; three Plains for Monumental Henge, Three Tree City and Emeria's Call); floor A, interaction 15, card advantage 8, protection 16, board power 87. All 161 board cards are graded against that list. The owner is reviewing the board. SUGGESTED, not applied: Metallic Mimic for Nadaar. Read the picks with `builder.py apply knights-edge --db <dump>`.
- **60-card Brawl decks are gone (2026-12-28, owner's rule: only Standard and 100-card Brawl).** Deck 3 (`3-brawl`, Dion Knights) and deck 22 (`22-brawl`, Hama waterbend) were converted; the 60-card Katara (78) and Ignis Scientia (40) were deleted by the owner's decision, Ignis because 29 of its 34 nonland cards matched Standard deck 40. The X-spell Brawl deck drafted in its place is deck 125 (Zimone, Infinite Analyst).
The heading used to read "THE 2026-08-24 SESSION" while the stamps under it ran to
2026-10-01 (BS11-65). The NEWEST stamp is always the first one; each supersedes the
stamps below it where they disagree.

> **STATE STAMP, 2026-12-28 (NEWEST — supersedes the stamps below where they disagree).**
>
> **Decks 120–124 were drafted since the last stamp**, all 100-card Brawl: 120 Katara, 121 Horobi,
> 122 Obeka, 123 Yuma, 124 Iroh. All are ungraded in play. The owner reports 122 plays badly
> when the extra upkeeps do not arrive; its `#: notes:` hold the swaps made for that. Decks
> 105, 107, 108, 111, 112, 114, 115 and 118–124 were ingested as crafted from their deck lists, so
> owned counts are still minimums.
>
> **Brawl names are Arena's since 2026-12-27.** 100 cards is `#: format: Brawl`, 60 cards is
> `Standard Brawl`; no deck uses "Historic Brawl" any more (it still parses as an alias). Notes dated earlier read the other way.
>
> **The December land rounds are applied:** 184 swaps in 35 decks (84–124), then decks 56, 75 and
> 78's Brawl lists and six more for three new lands, all owned. Each deck's notes carry its line.
> The tool that replaces the throwaway scripts is `deck.py lands <id>`, `--decks`, `--craft` (G-90).
>
> **The eight-item tooling plan of 2026-12-27 is COMPLETE and its doc deleted** (blocks
> `.cycle/blocks/11-tooling-plan-1227-A/B/C/D/E-broad-implement.md`): full suite 9 min → 80 s;
> three-slash names, fetch-target warnings, `backup`; the land planner; the roster planner and land
> placement; nine write-ups folded (decks 111–119, `Open:` lines in their notes) and roster
> figures in CLAUDE.md given a drift tolerance.
>
> **With the owner, nothing blocked on them:**
> - A full collection export from a tracker app, for `import_collection.py` (counts have never been exact).
> - Held land swaps, each about +0.2 to +0.3 points: decks 95, 105, 114. Smaller gains were also seen in
>   88, 90, 91, 96. Deck 116 has an all-owned land option in its notes.
> - Proposed swaps never answered: 111 Xenagos for Kraven; 109 Virtue of Persistence for The Eldest
>   Reborn; 94 Hardened Bonds for Double Major; and the `Open:` lines in decks 111–119.
> - Whether decks 16, 41, 51, 52a, 54b, 60, 69 and 83 are fully owned.
> - Decks 84, 85, 86, 101, 102, 106, 108, 110, 111 and 112 are ahead of Arena; import blocks were given to the owner 2026-12-28.
> - Finished Builder boards are closed in the repo, but 13 pages stay up on claude.ai until the
>   owner says to remove them.
> - Lands worth crafting across 84–124, measured: Waterlogged Grove (6 decks, +2.2 points in all),
>   Arid Mesa (5, +1.5), Clearwater Pathway (4, +1.5), Marsh Flats (4, +1.3), Bloodstained Mire (4, +1.2).
>
> **FIXED 2026-12-28:** `parse_matches.py --report` crashed at its play/draw table. Four tables and
> `--report --deck` shared the bug; every rate now goes through `_read_of`.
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

> **Older stamps and every dated section below them (2026-08-09 → 2026-12-01) moved VERBATIM to
> `.cycle/HISTORY.md`**, under "NEXT-SESSION.md records, moved 2026-12-14" and "… moved 2026-12-28". This
> file is read FIRST by every fresh session and had grown to 1,238 lines; `check_all` now
> soft-warns past 400 (`scripts/cycle_docs.py`). Keep it to the current state: new stamps go on
> top, and a stamp older than the last two cycles moves to HISTORY.md.
