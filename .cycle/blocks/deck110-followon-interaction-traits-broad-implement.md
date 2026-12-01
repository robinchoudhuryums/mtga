---BROAD SCAN IMPLEMENTATION SUMMARY---
Findings implemented:
- F1 `interaction_traits` (G-31's removal-upgrade lane) read scope from `_NONCREATURE_ANSWER_CUES` while `stats` read `answer_types`; one parser now, and the cue list is retired

Files modified: scripts/deck.py, scripts/check_patterns.py, tests/test_deck.py, docs/gotchas.md (G-24 long form), dashboard.html (postedit), .cycle/STATE.md

CHANGES:
F1 | scripts/deck.py | `interaction_traits` scope = counter or `answer_types` ∩ {artifact, enchantment, planeswalker}; `_NONCREATURE_ANSWER_CUES` deleted (no callers left); `answer_types` tightened: `\bexiles?\b` / `\bdestroy\b` (not "exiled"), only a TAP sentence carries its target forward, and a copy's object (`_ANSWER_COPY_RE`) is skipped.
F1 | scripts/check_patterns.py | cue list unregistered; `_ANSWER_COPY_RE` registered (472 live).
F1 | tests/test_deck.py | the two tests pinning the cue list now pin `answer_types` (creature-or-enchantment reads enchantment; a Food reminder adds nothing).

MEASURED: 1,379 pool instant/sorcery candidates × 146 decks. Wide 585 → 746 (167 gained, a random 25 read, all real; 3 lost, none a noncreature answer). Weakest answer changed in 5 decks (55, 56, 84, 61, 99), all correct. Visible `suggest-homes` upgrade rows (≤2 per card) changed for 74 candidates (5%). Profile figures quoted in deck prose and the 7-deck mix flag unchanged.

TEST RESULTS: full pytest suite passed (exit 0); check_all OK, 24 soft; check_patterns 472 live; check_docs OK.
REGRESSION RISKS: `suggest-homes`' upgrade lane re-ranks for ~5% of interaction candidates; no score or floor reads it.
INVARIANTS AT RISK: None.
NET SCORE: 1 − 0 = 1

OPERATOR ACTIONS / DEPLOY:
- None
Deploy: Presentation — `.github/workflows/pages.yml` on the next push to `main`.

FOLLOW-ON ITEMS:
- `removal_repeaters` reads graveyard-to-battlefield recursion only; a return from EXILE (Mechtitan Core's "return all cards exiled with this Vehicle … to the battlefield") is not seen.

DOCUMENTATION UPDATES NEEDED:
- None.
---END BROAD SCAN IMPLEMENTATION SUMMARY---
