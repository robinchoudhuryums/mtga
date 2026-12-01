---BROAD SCAN IMPLEMENTATION SUMMARY---
Findings implemented:
- B3.1 Card advantage missed four shapes: Deep Space 9's upkeep cheat, a repeating graveyard recast (Narset, Enlightened Exile), Improvisation Capstone's exile-until-you-cast, and a DRAFT on a trigger or behind a non-discard cost (Support Skyforge)
- B3.2 Library tuck variants scored no interaction (owner: tuck is interaction)
- B3.3 Three or more stun counters graded as interaction; 1–2 stay tempo (owner's call)

Files modified: scripts/deck.py, scripts/role_baseline.txt (postedit prune), dashboard.html (postedit),
tests/test_deck.py, CLAUDE.md (K-12, G-25), docs/gotchas.md (K-12, G-25 long forms),
decks/30, 54, 54b, 71, 82, 92, 94, 100, 102 (`#: tier:` figures re-grounded),
.cycle/deck110-tooling-plan.md, .cycle/STATE.md

CHANGES:
B3.1 | scripts/deck.py | Card advantage gains: "exile the top N … put all … cards exiled this way onto the battlefield" (1 pool text); "whenever … from your/a graveyard … you may cast the copy" (4); "exile cards from the top of your library until … you may cast … from among them" (1); "whenever …, draft a card" (11) and a line-anchored activated draft without discard/self-sacrifice/self-exile in the cost (4). The Paradigm KEYWORD was measured and REJECTED (it credited Germination Practicum's counters and Echocasting Symposium's token copy).
B3.2 | scripts/deck.py | Tuck patterns: any `_PERM_TYPE` and up to three qualifiers for top/bottom ("attacking or blocking creature", "enchantment"); "target spell or …" and a qualifier before the type for "into … library"; the tuck in the sentence after the target ("Its owner shuffles it into their library"). 7 cards.
B3.3 | scripts/deck.py | `_STUN_N` (three or more, X, twice X); a Removal pattern scoped to a target / enchanted creature / opponents' creatures, including the two-sentence "Tap target creature. Put N stun counters on it." form. 8 cards; self-stunners (Ambling Stormshell, Sleep-Cursed Faerie) excluded; 1-counter stun stays tempo.
Roster | decks/ | 16 decks changed: interaction up in 4 (68, 82, 98, 40-brawl), card advantage up in 12 (110 +4), 0 tier floors moved. Nine decks' quoted figures corrected; deck 82's prose now says one above its A line.

TEST RESULTS: full pytest suite passed; check_all OK; check_patterns 472 live; check_roles --tags no new disagreements; check_docs OK.
REGRESSION RISKS: The widened top/bottom tuck pattern has no own-permanent guard (as before); measured 3 new cards, all opponent-targeted. Cards gaining Removal leave the tempo line (tempo counts only no-interaction cards), so some decks' tempo figure drops by design.
INVARIANTS AT RISK: None (no canonical data written).
NET SCORE: 3 − 0 = 3

OPERATOR ACTIONS / DEPLOY:
- None
Deploy: Presentation — `.github/workflows/pages.yml` rebuilds and publishes the dashboard on the next push to `main` (dashboard.html rebuilt by `make postedit`).

FOLLOW-ON ITEMS:
- The vraska Builder board still carries the HIDDEN card-advantage marks on Narset, Enlightened Exile, Improvisation Capstone, Deep Space 9 and Support Skyforge; the tooling now counts all four, so the marks are redundant (`builder.py hidden vraska "<card>" --role card-advantage --remove`).
- Batches 4–6 of `.cycle/deck110-tooling-plan.md`.
- Pre-existing CLAUDE.md figure drift (G-35 107 → 112 / 141 → 147; G-22 2238 → 2532).

DOCUMENTATION UPDATES NEEDED:
- None beyond K-12 and G-25 (CLAUDE.md + long forms), made in this run.
---END BROAD SCAN IMPLEMENTATION SUMMARY---
