#!/usr/bin/env python3
"""Sanity anchors for the gap-aware suggest/cuts scoring (deck.py).

Improvements #1 (diminishing-returns role credit) and #2 (curve-gap factor) add
NEEDS-awareness to `suggest`/`cuts` — but a bad weighting could silently reorder a
tuned deck's recommendations. These checks lock in the properties that keep the new
terms SAFE modifiers rather than dominant ones, the same way check_rankings guards the
wishlist model and check_colors guards color parsing. Distribution-independent, so they
keep holding as the collection changes.

  1. Backward-compat: `_role_credit(roles)` with no saturation == the original flat
     credit (base 3 + 6 per impact role).
  2. Diminishing returns: for an impact role, credit STRICTLY decreases as the deck
     already runs more of it; a scarce role (0 owned) scores strictly above a
     saturated one (many owned), and the impact bonus never goes negative or exceeds
     the un-saturated max.
  3. Curve factor is BOUNDED to [0.85, 1.15] for every input — the guarantee that it
     can only re-rank near-ties, never override a clear theme-fit winner.
  4. Curve factor is archetype-SAFE: an over-full bucket is penalized (<1) at any MV,
     a thin CHEAP bucket (MV ≤ 3) is boosted (>1), and a thin EXPENSIVE bucket is left
     alone (==1) — so it never pushes an off-plan top-end card on an aggro deck.

Run standalone (`python3 scripts/check_suggest.py`) or via check_all.py. Returns a
list of human-readable error strings; empty == healthy.
"""
import os
import sys
import re
import inspect

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def check():
    """Return a list of error strings (empty == healthy). Never raises."""
    try:
        import deck
    except Exception as e:  # pragma: no cover - import guard
        return [f"suggest scoring: could not import deck.py ({e})"]

    errs = []
    rc = deck._role_credit
    R = next(iter(deck.IMPACT_ROLES))  # some impact role, e.g. "Removal (spot)"

    # (1) backward-compat: no saturation == flat original.
    if rc({R}) != 3 + 6:
        errs.append(f"_role_credit({{{R}}}) flat != 9 (base 3 + impact 6); got {rc({R})} "
                    "— the un-saturated credit changed, which shifts every existing rank.")
    if rc(set()) != 0:
        errs.append(f"_role_credit(∅) != 0; got {rc(set())}.")

    # (2) diminishing returns: strictly decreasing, bounded, non-negative.
    seq = [rc({R}, {R: k}) for k in (0, 1, 2, 4, 8)]
    if not all(a > b for a, b in zip(seq, seq[1:])):
        errs.append(f"_role_credit not strictly decreasing in saturation for {R}: {seq} "
                    "— the Nth copy of a role must be worth less than the 1st (#1).")
    if not (seq[0] <= rc({R}) and min(seq) >= 3):  # base (3) always present; never below
        errs.append(f"_role_credit saturation out of bounds for {R}: {seq} "
                    f"(un-saturated flat {rc({R})}, base 3).")

    # (3) curve factor bounded to [0.85, 1.15] for a wide sweep of inputs.
    cf = deck._curve_gap_factor
    curves = [{}, {1: 4, 2: 4, 3: 2}, {2: 12}, {5: 1}, {1: 1, 2: 1, 3: 1, 4: 1, 5: 1, 6: 1, 7: 1}]
    for cv in curves:
        for mv in (None, 0, 1, 2, 3, 4, 5, 6, 7, 12):
            f = cf(mv, cv)
            if not (0.85 <= f <= 1.15):
                errs.append(f"_curve_gap_factor({mv}, {cv}) = {f} escapes [0.85, 1.15] "
                            "— the bound that keeps curve a tie-breaker, not a lever.")

    # (4) archetype safety: penalize over-full at any MV; boost thin CHEAP only;
    #     leave thin EXPENSIVE alone.
    lopsided = {1: 8, 2: 8, 6: 0, 3: 0}          # cheap-heavy deck, thin at 3 and 6
    if not cf(2, lopsided) < 1.0:
        errs.append("_curve_gap_factor should PENALIZE an over-full cheap bucket "
                    f"(MV2 in {lopsided}); got {cf(2, lopsided)}.")
    if not cf(3, lopsided) > 1.0:
        errs.append("_curve_gap_factor should BOOST a thin cheap bucket "
                    f"(MV3 in {lopsided}); got {cf(3, lopsided)}.")
    if cf(6, lopsided) != 1.0:
        errs.append("_curve_gap_factor must NOT boost a thin EXPENSIVE bucket "
                    f"(MV6 in {lopsided}) — archetype-unsafe; got {cf(6, lopsided)}.")
    if cf(0, lopsided) != 1.0:
        errs.append("_curve_gap_factor must NOT boost MV 0 (lands / free spells aren't a "
                    f"spell-curve slot); got {cf(0, lopsided)}.")

    # (5) power co-signal (#6): bounded to a modest additive contribution, and a mythic
    #     bomb outweighs a common vanilla — but the weighted power (≤10) stays small next
    #     to a strongly-on-theme card's theme_w, so it can't override theme fit.
    ps = deck._power_seed
    bomb = {"Rarity": "Mythic", "Type": "Legendary Planeswalker",
            "Card Text": "Destroy target permanent. Draw two cards."}
    vanilla = {"Rarity": "Common", "Type": "Creature — Bear", "Card Text": ""}
    pb, pv = ps(bomb), ps(vanilla)
    if not (0.0 <= pv <= 10.0 and 0.0 <= pb <= 10.0):
        errs.append(f"_power_seed out of [0,10]: bomb {pb}, vanilla {pv}.")
    if not pb > pv:
        errs.append(f"_power_seed: a mythic bomb ({pb}) should outrank a common vanilla ({pv}).")
    if deck._SUGGEST_POWER_W * 10 > 15:
        errs.append(f"_SUGGEST_POWER_W too large ({deck._SUGGEST_POWER_W}): max power "
                    "contribution should stay a modest co-signal (≤ ~role-credit scale), "
                    "not override theme fit.")

    # (6) color-fixer overlay (suggest-homes): the fixer boost must be 0 below 3
    #     colors (mono/two-color decks don't want rainbow fixing), non-decreasing in
    #     color count, and CAPPED — so it re-ranks fixer-eligible decks without ever
    #     dwarfing a genuine theme match.
    #
    #     `_is_color_fixer` reads TEXT ONLY. This anchor used to assert the opposite —
    #     that rainbow text with no `ramp`/`mana` tag must NOT qualify — and that
    #     assertion was itself the bug: the tag comes from `tag_synergies`' hand-kept
    #     keyword map, so every fixer built on an UNINDEXED mechanic read False. Bloom
    #     Tender and Prismatic Undercurrents both key off Vivid (in keyword_baseline.txt,
    #     mapped to nothing), so both scored as non-fixers while a 3-mana one-mana dork
    #     scored as one, and suggest-homes proposed cutting them FOR it. The old anchor's
    #     own example — "create a land token that is every basic land type" tagged only
    #     `tokens` — is Overlord's ability, i.e. it asserted a real fixer must be
    #     rejected. The strictness now lives in requiring MANA/land-type context, which
    #     is what the tag was standing in for, so the guards below test that instead.
    fb = deck._fixer_boost
    boosts = [fb(n) for n in range(1, 7)]
    if not (fb(0) == 0 and fb(1) == 0 and fb(2) == 0):
        errs.append(f"_fixer_boost must be 0 below 3 colors; got {boosts[:2]} for 1–2 colors "
                    "— a mono/two-color deck must not get a rainbow-fixer bump.")
    if not all(a <= b for a, b in zip(boosts, boosts[1:])):
        errs.append(f"_fixer_boost not non-decreasing in color count: {boosts} "
                    "— a fixer must be worth at least as much in a wider deck.")
    if fb(5) != fb(6) or fb(6) != fb(20):
        errs.append(f"_fixer_boost is not CAPPED (fb(5)={fb(5)}, fb(6)={fb(6)}, fb(20)={fb(20)}) "
                    "— an uncapped bump could dwarf theme fit.")
    isf, frate = deck._is_color_fixer, deck._fixer_rate
    if isf(set(), "Add {G}{G}."):
        errs.append("_is_color_fixer flagged a mono-color ramp spell "
                    "— it must require explicit any-color/every-basic-land-type text.")
    for _txt in ("Target creature gains protection from the color of your choice.",
                 "Draw a card for each color among permanents you control."):
        if isf(set(), _txt):
            errs.append(f"_is_color_fixer flagged non-mana 'any color' text ({_txt!r}) "
                        "— the cue must sit in MANA or land-type context.")
    if not isf(set(), "create a tapped land token that is every basic land type"):
        errs.append("_is_color_fixer failed to flag a canonical rainbow fixer "
                    "(every-basic-land-type) — the Overlord anchor.")
    if not isf(set(), "{T}: For each color among permanents you control, "
                      "add one mana of that color."):
        errs.append("_is_color_fixer failed to flag Bloom Tender's per-color production "
                    "— the UNINDEXED-mechanic regression (Vivid tags to nothing).")
    # A Treasure token's REMINDER text says 'Add one mana of any color'. Counting those
    # would make ~150 pool cards read as manabase fixers — a signal that fires on
    # everything carries none. The same ability as REAL text must still qualify.
    if isf(set(), 'create a Treasure token. (It\'s an artifact with "{T}, Sacrifice '
                  'this token: Add one mana of any color.")'):
        errs.append("_is_color_fixer counted a Treasure token's parenthetical REMINDER "
                    "text — reminder text must be stripped or the signal saturates.")
    if not isf(set(), "{1}, {T}, Sacrifice this artifact: Add one mana of any color."):
        errs.append("_is_color_fixer rejected a real (non-reminder) any-color ability "
                    "— the reminder strip must not swallow stated abilities.")
    # RATE: broad fixing is worth full value at any cost; a SINGLE any-color source is
    # discounted by what it costs, bounded and monotonic, and never to zero.
    if frate("create a land token that is every basic land type", 9) != 1.0:
        errs.append("_fixer_rate must be 1.0 for a BROAD fixer regardless of MV "
                    "— that value doesn't decay with mana cost.")
    _sing = "{T}: Add one mana of any color."
    _rates = [frate(_sing, m) for m in (1, 2, 3, 5, 9)]
    if not all(a >= b for a, b in zip(_rates, _rates[1:])):
        errs.append(f"_fixer_rate not non-increasing in MV for a single source: {_rates}")
    if not all(deck._FIXER_RATE_FLOOR <= r <= 1.0 for r in _rates):
        errs.append(f"_fixer_rate out of [floor,1] bounds for a single source: {_rates} "
                    "— it is a bounded discount, never a veto.")
    if frate(_sing, 3) >= deck._FIXER_KEY_RATE:
        errs.append("a 3-mana single any-color source must fall BELOW _FIXER_KEY_RATE, so "
                    "the colour-count overlay promotes it to role-player and not KEY "
                    "(the Guy in the Chair regression).")
    if frate(_sing, 1) < deck._FIXER_KEY_RATE:
        errs.append("a 1-mana single any-color source must clear _FIXER_KEY_RATE "
                    "— the discount must not punish efficient fixing.")

    # (7) cuts power co-signal (#3): the keep-score nudge from a card's 0–10 power must
    #     be BOUNDED (±cap), neutral at the center, and monotonic (a bomb is protected,
    #     a weak on-theme body sorts up) — so it only breaks near-ties in the cut ranking
    #     and never overrides theme fit (mirrors the suggest power co-signal, anchor 5).
    cpa = deck._cuts_power_adj
    cap = deck._CUTS_POWER_CAP
    if not all(abs(cpa(p)) <= cap for p in (0, 1, 2.5, 5, 7.5, 10)):
        errs.append(f"_cuts_power_adj escapes ±{cap} for an in-range power (0–10): "
                    f"{[cpa(p) for p in (0, 5, 10)]}.")
    if not (cpa(100) == cap and cpa(-100) == -cap):
        errs.append(f"_cuts_power_adj clamp doesn't engage on an out-of-range power: "
                    f"cpa(100)={cpa(100)}, cpa(-100)={cpa(-100)} (want ±{cap}).")
    if cpa(deck._CUTS_POWER_NEUTRAL) != 0.0:
        errs.append(f"_cuts_power_adj not neutral at center {deck._CUTS_POWER_NEUTRAL}: "
                    f"got {cpa(deck._CUTS_POWER_NEUTRAL)}.")
    if not (cpa(9) > cpa(5) > cpa(1)):
        errs.append(f"_cuts_power_adj not monotonic in power: {[cpa(1), cpa(5), cpa(9)]} "
                    "— a bomb must be protected and a weak card made more cuttable.")
    if cap > 3.0:
        errs.append(f"_CUTS_POWER_CAP too large ({cap}): the power nudge must stay a "
                    "tie-breaker next to theme fit, not a lever.")

    # (8) cuts ability-distinctiveness co-signal: the keep-score nudge from a card's 0–10
    #     distinctiveness must be BOUNDED (±cap), neutral at the center, and monotonic (a
    #     distinctive-mechanic card is protected, a generic-ability filler sorts up) — so it
    #     only breaks near-ties and never overrides theme fit. Mirrors anchor 7; also proves
    #     it stays ORTHOGONAL to power (its own bounded term, not folded into the power adj).
    cua = deck._cuts_uniq_adj
    ucap = deck._CUTS_UNIQ_CAP
    if not all(abs(cua(u)) <= ucap for u in (0, 1.5, 4, 6, 8, 10)):
        errs.append(f"_cuts_uniq_adj escapes ±{ucap} for an in-range distinctiveness (0–10): "
                    f"{[cua(u) for u in (0, 4, 10)]}.")
    if not (cua(100) == ucap and cua(-100) == -ucap):
        errs.append(f"_cuts_uniq_adj clamp doesn't engage out-of-range: "
                    f"cua(100)={cua(100)}, cua(-100)={cua(-100)} (want ±{ucap}).")
    if cua(deck._CUTS_UNIQ_NEUTRAL) != 0.0:
        errs.append(f"_cuts_uniq_adj not neutral at center {deck._CUTS_UNIQ_NEUTRAL}: "
                    f"got {cua(deck._CUTS_UNIQ_NEUTRAL)}.")
    if not (cua(9) > cua(4) > cua(1)):
        errs.append(f"_cuts_uniq_adj not monotonic in distinctiveness: {[cua(1), cua(4), cua(9)]} "
                    "— a distinctive card must be protected and a generic-ability filler cut.")
    if ucap > 3.0:
        errs.append(f"_CUTS_UNIQ_CAP too large ({ucap}): the distinctiveness nudge must stay a "
                    "tie-breaker next to theme fit, not a lever.")

    # The distinctiveness metric itself: a vanilla card (only a tribe tag) must read ~0, a
    # rare-mechanic tag must outscore a generic one, and everything stays in [0, 10].
    import lib
    idf = {"etb": 1.6, "landcycling": 7.0, "Bear": 6.0}
    n = 15000
    vanilla = lib.distinctiveness_score(["Bear"], idf, {"Bear"}, n)
    generic = lib.distinctiveness_score(["etb"], idf, {"Bear"}, n)
    rare = lib.distinctiveness_score(["landcycling", "etb"], idf, {"Bear"}, n)
    if not (0.0 <= vanilla <= 0.0):
        errs.append(f"distinctiveness_score: a vanilla card (tribe tag only) must be 0.0, got {vanilla}.")
    if not (0.0 <= generic < rare <= 10.0):
        errs.append(f"distinctiveness_score: a rare mechanic ({rare}) must outscore a generic "
                    f"tag ({generic}); both in [0,10].")

    # Structural signal (oracle-text shape): a vanilla / plain-ETB / bare-mana body must read
    # LOW; an unusual dies-trigger-that-recurs must read high; and card_distinctiveness must
    # take the MAX so a generically-TAGGED but structurally-rich card is RESCUED, never a
    # generic one inflated (structural only ever raises).
    sd = lib.structural_distinctiveness
    sd_vanilla = sd("Trample")
    sd_etb = sd("When this creature enters, create a 1/1 white Soldier creature token.")
    sd_mana = sd("{T}: Add {G}.")
    sd_rich = sd("When this creature dies, destroy target permanent and return target "
                 "nonlegendary permanent card from your graveyard to the battlefield.")
    if not all(0.0 <= v <= 10.0 for v in (sd_vanilla, sd_etb, sd_mana, sd_rich)):
        errs.append(f"structural_distinctiveness out of [0,10]: "
                    f"{sd_vanilla}, {sd_etb}, {sd_mana}, {sd_rich}.")
    if not (sd_vanilla <= 1.0 and sd_mana <= 1.0 and sd_etb <= 2.0):
        errs.append(f"structural_distinctiveness must read a vanilla/plain-ETB/bare-mana card "
                    f"LOW (vanilla {sd_vanilla}, ETB {sd_etb}, mana {sd_mana}).")
    if not (sd_rich > sd_etb):
        errs.append(f"structural_distinctiveness: an unusual dies-trigger ({sd_rich}) must "
                    f"outscore a plain ETB token-maker ({sd_etb}).")
    # The MAX combine: a generically-tagged card with rich structure is rescued (uses the
    # real pool model for the tag term; structural is pure).
    rescue_text = ("When this creature dies, destroy target permanent and return target card "
                   "from your graveyard to the battlefield.")
    if lib.card_distinctiveness(["etb", "tokens"], rescue_text) < 4.0:
        errs.append("card_distinctiveness: the structural signal must RESCUE a mis-tagged "
                    "distinctive card (etb/tokens tags + a rich dies-trigger) above generic.")
    if lib.card_distinctiveness(["etb", "tokens"], "") > lib.card_distinctiveness(["etb", "tokens"], rescue_text):
        errs.append("card_distinctiveness: structural must only ever RAISE (max), never lower, "
                    "the tag-only score.")

    # (9) `suggest --lands` co-signals: the SYNERGY and SHORTFALL nudges must stay BOUNDED and
    #     non-negative, so a land is chosen for FIXING first and the ability/scarcity terms
    #     only re-rank near-ties (fixing is 0–10; these caps are ≤2). A land sharing nothing /
    #     producing no scarce color reads 0.
    lsb = deck._land_synergy_bonus
    lfb = deck._land_shortfall_bonus
    themes = {"equipment": 17, "counters": 3, "pump": 15}
    if lsb([], themes) != 0.0 or lsb(["counters"], {}) != 0.0:
        errs.append("_land_synergy_bonus must be 0 with no tags or no themes.")
    if not all(0.0 <= lsb(t, themes) <= deck._LAND_SYN_CAP
               for t in ([], ["counters"], ["equipment"], ["equipment", "pump"])):
        errs.append(f"_land_synergy_bonus escapes [0, {deck._LAND_SYN_CAP}].")
    if not (lsb(["equipment"], themes) > lsb(["counters"], themes)):
        errs.append("_land_synergy_bonus: a land on the deck's TOP theme must beat one on a "
                    "minor theme.")
    deficit = {"W": 0.30, "R": 0.05}
    if not all(0.0 <= lfb(c, deficit) <= deck._LAND_SHORT_CAP
               for c in ([], ["W"], ["R"], ["W", "R"])):
        errs.append(f"_land_shortfall_bonus escapes [0, {deck._LAND_SHORT_CAP}].")
    if not (lfb(["W"], deficit) > lfb(["R"], deficit)):
        errs.append("_land_shortfall_bonus: producing the SCARCER color (W) must beat the "
                    "well-served one (R).")
    if lfb(["W"], {}) != 0.0 or lfb(["W"], {"W": 0.0, "R": 0.0}) != 0.0:
        errs.append("_land_shortfall_bonus must be 0 when nothing is scarce.")
    if deck._LAND_SYN_CAP > 3.0 or deck._LAND_SHORT_CAP > 3.0:
        errs.append("land co-signal caps too large: fixing (0–10) must stay dominant.")

    # (10) the NEEDS-model co-signals (--ramp / --interaction) stay bounded: accel-want in
    #      [0,1] and rising with curve; restriction-fit centered/bounded (± for match/mismatch,
    #      0 unrestricted); scaling-boost bounded/non-negative and rising with deck support.
    aw = deck._accel_want
    if not (aw(2.0, 0.0) == 0.0 and 0.0 <= aw(3.0, 0.3) <= 1.0 and aw(4.0, 0.6) >= aw(3.0, 0.3)):
        errs.append(f"_accel_want must be 0 for a lean curve, ≤1, and rise with top-heaviness "
                    f"(got {aw(2.0, 0.0)}, {aw(3.0, 0.3)}, {aw(4.0, 0.6)}).")
    rf = deck._ramp_restriction_fit
    cap = deck._RAMP_RESTRICT_CAP
    if rf("no restriction here", {"equipment": 0.4}) != 0.0:
        errs.append("_ramp_restriction_fit must be 0 for unrestricted mana.")
    hi = rf("Spend this mana only to cast an Equipment spell.", {"equipment": 0.5})
    lo = rf("Spend this mana only to cast an Equipment spell.", {"equipment": 0.0})
    if not (0 < hi <= cap and -cap <= lo < 0):
        errs.append(f"_ramp_restriction_fit: + when the type is dense, − when scarce, ±{cap} "
                    f"(got hi {hi}, lo {lo}).")
    sb = deck._int_scaling_boost
    scap = deck._INT_SCALE_CAP
    if sb(None, 1.0) != 0.0:
        errs.append("_int_scaling_boost must be 0 for a non-scaling card.")
    if not (0.0 <= sb("fight", 0.9) <= scap and sb("fight", 0.9) > sb("fight", 0.1)):
        errs.append(f"_int_scaling_boost must be [0,{scap}] and rise with deck support "
                    f"(got {sb('fight', 0.9)} vs {sb('fight', 0.1)}).")
    if any(c > 3.0 for c in (deck._RAMP_ACCEL_CAP, cap, scap)):
        errs.append("needs-model caps too large: they must stay bounded tie-breakers.")

    # (11) fit_strength must NOT credit a bare BROAD-TRIBE overlap as a home (the
    #      Hawkeye-"KEY"-in-every-Hero/Human-deck over-assignment, tagging-misreads #4):
    #      a broad background tribe (_GENERIC_TRIBES) can't mint KEY even as the top theme
    #      or via a #: protect: signature — while a NARROW tribe and a specific theme still
    #      do. This keeps the tribe demotion from silently regressing into a false KEY.
    fs = deck.fit_strength
    if fs(["Human", "Hero"], {"Human": 19, "Hero": 15}, "", 8, 8) != "tangential":
        errs.append("fit_strength: a bare broad-tribe overlap must be tangential, not KEY.")
    if fs(["Human"], {"Human": 19}, "", 8, 8, signature={"Human"}) != "tangential":
        errs.append("fit_strength: a broad tribe must not mint KEY via a #: protect: signature.")
    if fs(["Ninja"], {"Ninja": 10}, "", 8, 8) != "KEY":
        errs.append("fit_strength: a narrow build-around tribe must still read KEY.")
    if fs(["Human", "Dinosaur"], {"Human": 5, "Dinosaur": 10}, "", 8, 8) != "KEY":
        errs.append("fit_strength: a specific theme alongside a broad tribe must still read KEY.")
    if not deck._GENERIC_TRIBES or "wizard" in deck._GENERIC_TRIBES:
        errs.append("_GENERIC_TRIBES must be non-empty and must NOT include real tribal "
                    "signatures (e.g. Wizard).")

    # (11b) THE SIGNATURE PASSED TO fit_strength MUST BE THE STRICT ONE. Anchor 11 closed
    #       the broad-TRIBE route to a false KEY; the same hole stayed open one category
    #       over, for a GENERIC THEME. `_signature_themes` unions every `#: protect:`
    #       card's tags, so deck 37's signature held 25 themes (etb, removal, sacrifice,
    #       combat, tempo, …) and Azula, Cunning Usurper — a Human Noble Rogue — read KEY
    #       for three WIZARD-tribal decks on `Human, etb` alone. Roster-wide the loose set
    #       produced 99 KEYs across a 14-card sample where the strict set produces 54, and
    #       every one of the 45 differences was KEY -> tangential.
    #       This is a WIRING anchor, not a pure-function one, and deliberately so — the
    #       F-18 lesson. It stays: the strict signature is the caller's job and only
    #       reading the call site can catch a caller that builds the loose one.
    #
    #       WHAT CHANGED 2026-09-18: this comment used to add "so the strictness cannot
    #       live in the function … asserting fit_strength(signature={'etb'}) == tangential
    #       would contradict the rescue". The first half was measured wrong — even with
    #       the STRICT signature the branch minted 97.3% of every KEY verdict roster-wide
    #       — and the second half confused two different tightenings. A generic signature
    #       theme now has to EARN its KEY through a structural overlay, and when it does
    #       not it falls through to the branches BELOW rather than being forced to
    #       tangential. So the rescue below is untouched, and the assertion the old
    #       comment warned against is still one nobody makes.
    #
    #       2026-11-20 (M4): the TOP-THEME route asks the same question, so the rescue now
    #       needs the card to engage the spine structurally — a counter-doubler does, which
    #       is what the overlay predicate stands for here. Without it a generic spine is a
    #       role-player: that route had minted 148 KEYs on one 101-card ingest, Replicator
    #       KEY in 13 decks on `tokens` / `lifegain`. Deck 30's rescue cards (Innkeeper's
    #       Talent, Branching Evolution, Hardened Scales, Kami, Conclave Mentor) were
    #       measured identical before and after, through the widened multiplier lanes.
    if fs(["counters"], {"counters": 12}, "", 8, 8, signature={"counters"},
          overlay=lambda: True) != "KEY":
        errs.append("fit_strength: the #: protect: rescue must still promote a deck's real "
                    "build-around spine (a counters deck protecting counter-doublers).")

    # (11c) …and the other side of that branch: a GENERIC signature theme that is NOT the
    #       deck's spine must NOT mint a KEY on its own. This is the saturation anchor —
    #       before it, the signature branch returned 97.3% of all KEY verdicts and the two
    #       branches designed to discriminate were dead at 1.5% and 1.2%. The card here
    #       shares only `tokens`, which the deck protects but which is far from its top
    #       theme, and it clears no structural overlay, so it is a role-player, not a home.
    #       Kept as a PURE-function anchor because this half genuinely does live in the
    #       function — unlike 11b's, which is about what the caller hands it.
    if fs(["tokens"], {"tokens": 2, "Cat": 10}, "", 8, 8, signature={"tokens"}) == "KEY":
        errs.append("fit_strength: a GENERIC signature theme that is not the deck's spine "
                    "must not mint KEY by itself (the 97.3%-of-all-KEY saturation).")
    #       …and the overlay is what earns it back. A doubler whose axis the deck feeds
    #       is the case the branch exists for, so with an overlay that clears, KEY returns.
    if fs(["tokens"], {"tokens": 2, "Cat": 10}, "", 8, 8, signature={"tokens"},
          overlay=lambda: True) != "KEY":
        errs.append("fit_strength: a generic signature theme MUST still mint KEY when the "
                    "card clears a structural overlay for the deck (the G-33 rescue).")
    src = inspect.getsource(deck.cmd_suggest_homes)
    if "_strong_signature_themes" not in src or re.search(
            r"[^_]_signature_themes\(", src):
        errs.append("cmd_suggest_homes must build its fit_strength signature from "
                    "_strong_signature_themes (>=2 protected cards), not the loose union.")

    # (12a) the suggest-homes curve co-signal `_home_curve_fit` stays a bounded, never-
    #       boosting SORT nudge: 1.0 within ~2 MV of a deck's average, penalized beyond,
    #       capped at _HOME_CURVE_CAP, and 1.0 on an unknown MV — so it can only reorder
    #       same-strength fits, never relabel or override theme fit (finding #5).
    hcf = deck._home_curve_fit
    if hcf(None, 3.0) != 1.0 or hcf(5.0, 0.0) != 1.0:
        errs.append("_home_curve_fit must be 1.0 when a MV is unknown.")
    if hcf(4.0, 2.5) != 1.0:
        errs.append("_home_curve_fit must not penalize a card within ~2 MV of the average.")
    heavy = hcf(6.0, 2.4)
    if not (1.0 - deck._HOME_CURVE_CAP <= heavy < 1.0):
        errs.append(f"_home_curve_fit must penalize a top-heavy card within [1-cap,1) (got {heavy}).")
    if hcf(11.0, 2.0) < 1.0 - deck._HOME_CURVE_CAP:
        errs.append("_home_curve_fit must never exceed the _HOME_CURVE_CAP penalty.")
    if deck._HOME_CURVE_CAP > 0.25:
        errs.append("_HOME_CURVE_CAP too large: the curve nudge must stay a bounded tie-breaker.")

    # (12b) `_central_themes` admits a curated high-precision mechanical sub-theme
    #       (_MECHANIC_SUBTHEMES) at a flat floor of 2 so a secondary payoff surfaces, but a
    #       GENERIC theme at the same low weight STAYS gated behind the 25% cutoff (the
    #       relaxation can't fake a generic overlap into a home) — centrality residual fix.
    mech = next(iter(deck._MECHANIC_SUBTHEMES))
    tw = {"tokens": 20, mech: 2}                 # mech at wt 2, cutoff = 0.25*20 = 5
    cen = deck._central_themes(tw)
    if mech not in cen:
        errs.append(f"_central_themes must admit a mechanical sub-theme ({mech}) at floor 2.")
    if "counters" in deck._central_themes({"tokens": 20, "counters": 2}):
        errs.append("_central_themes must still gate a GENERIC theme at low weight (no free pass).")
    if not deck._MECHANIC_SUBTHEMES or deck._MECHANIC_SUBTHEMES & deck.GENERIC_THEMES:
        errs.append("_MECHANIC_SUBTHEMES must be non-empty and disjoint from GENERIC_THEMES.")

    # (13) END-TO-END WIRING anchors. Every check above — here and in the sibling gates —
    #      exercises a PURE FUNCTION in isolation. That is why F-01 shipped past eleven
    #      green checks: `_cuts_power_adj` was provably bounded, monotonic and
    #      neutral-centred, but its CALLER handed the power seed an Arena wildcard letter
    #      where a rarity word was expected, so every rare and mythic scored as an
    #      uncommon and real bombs sorted to the top of the cut list. A model can be
    #      correct in every part and still be wired up wrong. These anchors therefore run
    #      the real ENTRY POINTS over a synthetic, fully-controlled deck + pool and assert
    #      on the OUTPUT ORDER, which is what a user actually sees.
    errs += _wiring_flags()

    # 14. DOUBLER co-signal — bounded, floored, and RESTRICTION-AWARE.
    #     A card that doubles tokens/counters/triggers is worth the deck's DENSITY of that
    #     thing, which theme overlap cannot see (it reads membership, not magnitude): Exalted
    #     Sunborn scored deck 45 over Knight's Edge while 45 fields 6 token-makers to
    #     Knight's Edge's 14. The term must stay bounded so it re-orders near-ties without
    #     overriding theme fit, must be ZERO for a deck that barely does the thing, and must
    #     honour a doubler's own scope — Delney only doubles triggers of creatures with
    #     "power 2 or less", and counting every trigger inflated one deck's support from 4
    #     to 24, enough to flip it over the KEY threshold by itself.
    if deck.doubler_boost(0) != 0 or deck.doubler_boost(deck._DOUBLER_MIN_SOURCES - 1) != 0:
        errs.append("doubler_boost must be ZERO below _DOUBLER_MIN_SOURCES — a deck that "
                    "barely makes tokens does not want a token doubler.")
    if deck.doubler_boost(10_000) > deck._DOUBLER_CAP:
        errs.append(f"doubler_boost must be capped at _DOUBLER_CAP "
                    f"({deck._DOUBLER_CAP}); got {deck.doubler_boost(10_000)}.")
    _lo = deck.doubler_boost(deck._DOUBLER_MIN_SOURCES)
    _hi = deck.doubler_boost(deck._DOUBLER_MIN_SOURCES + 5)
    if not (_lo < _hi):
        errs.append("doubler_boost must RISE with support — otherwise it cannot "
                    "distinguish a 14-token deck from a 6-token one, which is its purpose.")
    if deck.doubler_axis("If one or more tokens would be created under your control, twice "
                         "that many of those tokens are created instead.") != "tokens":
        errs.append("doubler_axis no longer detects a token doubler (Exalted Sunborn).")
    if deck.doubler_axis("Shock deals 2 damage to any target.") is not None:
        errs.append("doubler_axis must return None for an ordinary card.")
    # THE ACTIVE VOICE of the same effect. This probe tested only the PASSIVE form above,
    # which is exactly why no gate caught that DOUBLING SEASON — the card the mechanic is
    # named after — scored None on BOTH of its axes until 2026-09-17. A gate whose fixture
    # encodes one member of a family cannot see the family disagreement (G-67).
    if deck.doubler_axis("If an effect would create one or more tokens under your control, "
                         "it creates twice that many of those tokens instead.") != "tokens":
        errs.append("doubler_axis no longer detects an ACTIVE-voice token doubler "
                    "(Doubling Season / Anointed Procession / Parallel Lives).")
    if deck.doubler_axis("If you would put one or more counters on a permanent or player, "
                         "put twice that many of each of those kinds of counters on that "
                         "permanent or player instead.") != "counters":
        errs.append("doubler_axis no longer detects an ACTIVE-voice counter doubler "
                    "(Vorinclex / Innkeeper's Talent).")
    # TWO AXES IN ONE CARD. Doubling Season doubles tokens AND counters, and the probes
    # above each hold one sentence — so nothing saw that only the FIRST axis was ever read
    # (G-33 gap 2). Every pricing caller goes through `doubler_best`, which needs both.
    if deck.doubler_axes("If an effect would create one or more tokens under your control, "
                         "it creates twice that many of those tokens instead.\nIf an effect "
                         "would put one or more counters on a permanent you control, it puts "
                         "twice that many of those counters on that permanent "
                         "instead.") != ("tokens", "counters"):
        errs.append("doubler_axes must report EVERY axis a doubler doubles — Doubling "
                    "Season doubles tokens AND counters, and a counters deck prices it on "
                    "the second (G-33 gap 2).")
    if deck.doubler_axis("If you would put one or more counters on a permanent you control, "
                         "put that many plus one of each of those kinds of counters on that "
                         "permanent instead.") is not None:
        errs.append("doubler_axis must NOT read a plus-N COUNTER replacement as a doubler "
                    "(Doc Samson is +1, not x2) — the same discriminator lifegain needs.")
    if deck.doubler_axis("If an opponent would put one or more counters on a permanent or "
                         "player, they put half that many of each of those kinds of "
                         "counters on that permanent or player instead, rounded "
                         "down.") is not None:
        errs.append("doubler_axis must NOT read an OPPONENT-scoped halving as your doubler "
                    "(Vorinclex's second clause).")
    if deck.doubler_restriction("a creature you control with power 2 or less") != 2:
        errs.append("doubler_restriction must read a doubler's own power scope (Delney); "
                    "without it a restricted doubler's support is roughly doubled.")
    if deck.doubler_restriction("twice that many of those tokens") is not None:
        errs.append("doubler_restriction must be None for an unrestricted doubler.")

    # (16) The CUTS side of the same signal. A multiplier's worth is in the rest of the
    #     deck, and BOTH halves of the cut score are blind to it: theme-fit sees few tags
    #     and `_role_credit` sees no role, because "doubles a trigger" is not a role. So
    #     Delney ranked as the WEAKEST card in deck 46 while `suggest-homes`, reading the
    #     same primitive, scored it correctly — the model was right and one caller never
    #     asked. Bounded and ZERO below the floor, because a doubler with nothing to
    #     double genuinely is cuttable; it must never LOWER a keep-score, or the
    #     no-support case gets punished twice (theme-fit already handles it).
    if deck._cuts_multiplier_adj(0) != 0 or \
            deck._cuts_multiplier_adj(deck._CUTS_MULT_MIN_SOURCES - 1) != 0:
        errs.append("_cuts_multiplier_adj must be ZERO below _CUTS_MULT_MIN_SOURCES — a "
                    "doubler with nothing to double is genuinely cuttable.")
    if deck._cuts_multiplier_adj(10_000) > deck._CUTS_MULT_CAP:
        errs.append(f"_cuts_multiplier_adj must be capped at _CUTS_MULT_CAP "
                    f"({deck._CUTS_MULT_CAP}); got {deck._cuts_multiplier_adj(10_000)}.")
    if min(deck._cuts_multiplier_adj(n) for n in range(0, 40)) < 0:
        errs.append("_cuts_multiplier_adj must never be NEGATIVE — the no-support case is "
                    "already handled by theme fit, and subtracting punishes it twice.")
    _m_lo = deck._cuts_multiplier_adj(deck._CUTS_MULT_MIN_SOURCES)
    _m_hi = deck._cuts_multiplier_adj(deck._CUTS_MULT_MIN_SOURCES + 4)
    if not (_m_lo < _m_hi):
        errs.append("_cuts_multiplier_adj must RISE with support — a doubler is worth "
                    "what it doubles.")
    # The LIFEGAIN axis, added because The Wind Crystal read as no doubler at all. The
    # discriminator matters: a replacement effect that is not a DOUBLING is templated
    # identically ("you gain that much life plus 1 instead" — Angel of Vitality).
    if deck.doubler_axis("If you would gain life, you gain twice that much life "
                         "instead.") != "lifegain":
        errs.append("doubler_axis no longer detects a lifegain doubler (The Wind Crystal).")
    if deck.doubler_axis("If you would gain life, you gain that much life plus 1 "
                         "instead.") == "lifegain":
        errs.append("doubler_axis must NOT read a plus-N lifegain replacement as a "
                    "doubler (Angel of Vitality is +1, not x2).")

    return errs


# --------------------------------------------------------------------------- #
# (13) end-to-end wiring anchors
# --------------------------------------------------------------------------- #
_SYN_POOL_HEADER = ["Card Name", "Type", "Card Text", "Color(s)", "Synergies",
                    "Set Code", "Collector #", "Rarity", "Legalities", "Released"]
# A deliberately minimal world: one deck, one theme, and cards that differ ONLY on the
# axis under test, so an assertion can't pass for the wrong reason.
#
# The two bodies below are byte-identical apart from RARITY — same type, same (empty)
# text, same tribe — which isolates the rarity floor from every other term in the
# keep-score. An earlier draft used a mythic BOMB with real removal/draw text: it passed
# even with the F-01 defect reintroduced, because the role credit alone kept it above the
# fillers. An anchor that cannot fail on the bug it names is worse than no anchor, so the
# cards are chosen to make the rarity term the ONLY thing that can separate them.
#
# The names matter too. `rank_cut_candidates` breaks ties alphabetically, so "Alpha"
# (mythic) / "Zeta" (common) means a TIE — which is exactly what a broken rarity floor
# produces — sorts the mythic to the top of the cut list, failing the assertion. Naming
# them the other way round would make a tie look correct and hide the regression.
_SYN_CARDS = [
    # name,                type,                text, tags,     rarity,    colors, cost (mv)
    ("Alpha Mythic Body",  "Creature — Wizard",  "",   "Wizard", "Mythic",  "U", ("{2}{U}", 3)),
    ("Zeta Common Body",   "Creature — Wizard",  "",   "Wizard", "Common",  "U", ("{2}{U}", 3)),
    ("Omega Wizard Pick",  "Creature — Wizard",  "",   "Wizard", "Uncommon", "U", ("{2}{U}", 3)),  # pool-only
    ("Zeta Offtheme Body", "Creature — Bear",    "",   "Bear",   "Common",  "U", ("{2}{U}", 3)),   # pool-only
    # (13d) discriminators for the SIBLING-CASTABILITY parity anchor. Identity and
    # printed cost deliberately DISAGREE on the first three — the exact input that
    # separates a cost-based filter (_candidate_castability) from an identity-subset
    # one. BS-01 was precisely this: the fix landed in suggest_scored and not in
    # suggest_mana / suggest_interaction, and no gate could see the difference
    # because no synthetic card discriminated the two filters.
    ("Hybrid Removal Pick", "Instant", "Destroy target creature.",
     "", "Uncommon", "U/R", ("{1}{U/R}", 2)),          # castable in mono-U; identity is not ⊆ {U}
    ("Rainbow Rock Pick", "Artifact", "{T}: Add one mana of any color.",
     "", "Uncommon", "W/U/B/R/G", ("{3}", 3)),          # castable ANYWHERE; 5-color identity
    ("Hybrid Wizard Pick", "Creature — Wizard", "",
     "Wizard", "Uncommon", "U/R", ("{1}{U/R}", 2)),     # suggest_scored's copy of the same case
    ("Offcolor Zap", "Instant", "Destroy target creature.",
     "", "Common", "W", ("{W}{W}", 2)),                 # genuinely UNCASTABLE in mono-U
]
_SYN_IN_DECK = ("Alpha Mythic Body", "Zeta Common Body")


def _syn_world(tmp):
    """Write a synthetic pool CSV + deck file; return (pool_path, deck_dir)."""
    import csv as _csv
    pool = os.path.join(tmp, "pool.csv")
    with open(pool, "w", newline="", encoding="utf-8") as fh:
        w = _csv.DictWriter(fh, fieldnames=_SYN_POOL_HEADER)
        w.writeheader()
        for i, (n, ty, tx, tags, rar, cols, _cost) in enumerate(_SYN_CARDS):
            w.writerow({"Card Name": n, "Type": ty, "Card Text": tx, "Color(s)": cols,
                        "Synergies": tags, "Set Code": "SYN", "Collector #": str(i),
                        "Rarity": rar, "Legalities": "standard", "Released": "2024-01-01"})
    dpath = os.path.join(tmp, "90-synthetic")
    os.makedirs(dpath, exist_ok=True)
    with open(os.path.join(dpath, "deck.txt"), "w", encoding="utf-8") as fh:
        fh.write("#: name: Synthetic\n#: format: Standard\n#: colors: U\n\n")
        for n in _SYN_IN_DECK:
            fh.write(f"1 {n} (SYN) 0\n")
        fh.write("58 Island\n")
    return pool, dpath


def _wiring_flags():
    """Run the real ranking ENTRY POINTS over a synthetic world and assert output order.
    Distribution-independent (nothing depends on the real collection), and it exercises
    the row-building glue the pure-function checks can't see."""
    import tempfile
    import shutil
    try:
        import deck
    except Exception as e:  # pragma: no cover - import guard
        return [f"wiring anchors: could not import deck.py ({e})"]

    errs = []
    tmp = tempfile.mkdtemp(prefix="mtga-wiring-")
    saved = {k: getattr(deck, k) for k in
             ("POOL_CSV", "DECKS_DIR", "load_card_data", "load_card_meta", "load_mana",
              "load_rarities", "load_collection", "load_legalities", "_power_seed")}
    try:
        pool, _ = _syn_world(tmp)
        carddata = {n.lower(): {"name": n, "type": ty, "text": tx, "colors": cols}
                    for n, ty, tx, _tg, _r, cols, _c in _SYN_CARDS}
        from lib import card_colors as _cc   # the ONE Color(s) parser — never inline
        cardmeta = {n.lower(): {"colors": _cc(cols),
                                "synergies": [t for t in tg.split(";") if t]}
                    for n, _ty, _tx, tg, _r, cols, _c in _SYN_CARDS}
        rar = {n.lower(): deck.WC_LETTER[r.lower()] for n, _ty, _tx, _tg, r, _co, _c in _SYN_CARDS}
        mana = {n.lower(): cost for n, _ty, _tx, _tg, _r, _co, cost in _SYN_CARDS}
        deck.POOL_CSV = pool
        deck.DECKS_DIR = tmp
        deck.load_card_data = lambda: dict(carddata)
        deck.load_card_meta = lambda: dict(cardmeta)
        deck.load_mana = lambda: dict(mana)
        deck.load_rarities = lambda: dict(rar)
        deck.load_legalities = lambda: {n.lower(): {"standard"} for n, *_ in _SYN_CARDS}
        deck.load_collection = lambda: ({}, {}, {n.lower(): 4 for n, *_ in _SYN_CARDS})

        d = deck.find_deck("90")
        if d is None:
            return ["wiring anchors: synthetic deck did not resolve — harness broken, "
                    "not a product failure."]

        # (13a) `rank_cut_candidates`: a MYTHIC bomb that shares the deck's only theme
        #       must not be its most-cuttable card. Under F-01 the mythic seeded as an
        #       uncommon, its power nudge went NEGATIVE, and it outranked vanilla commons
        #       on the cut list — visible only end-to-end, since the pure power function
        #       was (and is) correct.
        rows, _central, _prot, _int = deck.rank_cut_candidates(d)
        order = [r[1] for r in rows]              # most-cuttable first
        pw = {r[1]: r[9] for r in rows}
        if pw.get("Alpha Mythic Body", 0) <= pw.get("Zeta Common Body", 0):
            errs.append(
                f"wiring: two IDENTICAL vanilla bodies scored the same power "
                f"(mythic {pw.get('Alpha Mythic Body')} vs common "
                f"{pw.get('Zeta Common Body')}) — they differ only in rarity, so the "
                "rarity floor is not reaching the ranking. deck.py passes "
                "load_rarities() WILDCARD LETTERS ('M'), which the seed must normalize "
                "(audit F-01).")
        if order and order[0] == "Alpha Mythic Body":
            errs.append(
                f"wiring: rank_cut_candidates ranks the MYTHIC of two otherwise-identical "
                f"bodies as the MOST cuttable (order: {order}) — the power co-signal is "
                "absent from the keep-score, so the tie fell through to alphabetical.")

        # (13b) `suggest_scored`: the off-theme card must not be suggested (the idf theme
        #       filter still gates the candidate set), and the on-theme, on-color, legal
        #       one that ISN'T in the deck must be.
        res = deck.suggest_scored(d, limit=0)
        names = [p["name"] for p in res.get("picks", [])]
        # `ok` FALSY in the synthetic world is itself a wiring failure (BS2-33): the
        # positive anchors below were guarded on `res.get("ok")`, so a regression that
        # makes suggest_scored BAIL — a new required pool column, a changed find_deck
        # contract, an early return — evaporated both assertions and left only an
        # absence check an empty pick list satisfies. The loudest wiring failure was
        # the one case the wiring anchors skipped.
        if not res.get("ok"):
            errs.append(f"wiring: suggest_scored returned ok={res.get('ok')!r} "
                        f"(reason={res.get('reason')!r}) in the synthetic world — it "
                        "bailed before scoring anything, so every positive anchor "
                        "below is vacuous. Fix the wiring, not the anchors.")
        if "Zeta Offtheme Body" in names:
            errs.append("wiring: suggest_scored surfaced an OFF-THEME card — the theme "
                        "filter is not gating the candidate set.")
        if res.get("ok") and "Omega Wizard Pick" not in names:
            errs.append(f"wiring: suggest_scored dropped an on-theme, on-color, "
                        f"format-legal pick that isn't in the deck (got {names}).")

        # (13c) the SHARED breadth rule is what both models call.
        fps = [("a", {"U"}, {"Wizard"}), ("b", {"U"}, {"Bear"}), ("c", {"B"}, {"Wizard"})]
        got = deck.cross_deck_breadth({"U"}, {"Wizard"}, fps)
        if got != 1:
            errs.append(f"wiring: cross_deck_breadth counted {got}, expected 1 (castable "
                        "AND shares a specific theme — 'b' shares none, 'c' is off-color).")
        try:
            import wishlist as wl
            wgot = wl._breadth_of({"U"}, {"Wizard"},
                                  [("a", {"U"}, {"Wizard"}, {}), ("b", {"U"}, {"Bear"}, {}),
                                   ("c", {"B"}, {"Wizard"}, {})],
                                  {"Wizard": 9.0, "Bear": 9.0}, 1.0)
            if wgot != got:
                errs.append(f"wiring: wishlist breadth ({wgot}) disagrees with "
                            f"deck.cross_deck_breadth ({got}) on identical input — the two "
                            "breadth signals have drifted apart again (audit F-04).")
        except Exception as e:
            errs.append(f"wiring: wishlist breadth helper unavailable ({type(e).__name__}: {e})")

        # (13d) SIBLING CASTABILITY PARITY — the BS-01 gate. `suggest_scored`,
        #       `suggest_mana` and `suggest_interaction` all answer "is this candidate
        #       castable here?", and the G-58 fix (read the PRINTED COST via
        #       _candidate_castability, never color identity) landed in the first and
        #       skipped the other two for a full cycle: 34 castable interaction cards
        #       and 25 mana sources were hidden from mono-color decks, on exactly the
        #       recommenders G-38 routes deficits to — with every gate green, because
        #       no synthetic card DISCRIMINATED the two filters. These three do:
        #       identity and printed cost disagree on each (a mono-U-castable {1}{U/R}
        #       hybrid, a {3} rock with 5-color identity, and their suggest_scored
        #       twin), plus a genuinely uncastable {W}{W} control. A revert to an
        #       identity-subset filter in ANY sibling makes its pick vanish and this
        #       anchor fail.
        needs = deck.deck_needs(d)
        ipicks = [p["name"] for p in deck.suggest_interaction(d, needs, fmt="standard")]
        mpicks = [p["name"] for p in deck.suggest_mana(d, needs, fmt="standard")]
        if "Hybrid Removal Pick" not in ipicks:
            errs.append(f"wiring: suggest_interaction dropped a mono-U-castable "
                        f"{{1}}{{U/R}} hybrid (got {ipicks}) — its castability filter is "
                        "reading color IDENTITY again, not the printed cost (BS-01/G-58).")
        if "Offcolor Zap" in ipicks:
            errs.append("wiring: suggest_interaction surfaced a {W}{W} card to a mono-U "
                        "deck — the castability filter admitted a genuinely uncastable "
                        "candidate.")
        if "Rainbow Rock Pick" not in mpicks:
            errs.append(f"wiring: suggest_mana dropped a {{3}} rock whose 5-color "
                        f"identity comes from its mana ability (got {mpicks}) — its "
                        "castability filter is reading color IDENTITY again (BS-01; the "
                        "Haunted Screen case, invisible to EVERY deck).")
        if res.get("ok") and "Hybrid Wizard Pick" not in names:
            errs.append(f"wiring: suggest_scored dropped the on-theme {{1}}{{U/R}} hybrid "
                        f"(got {names}) — the cost-based filter regressed in the sibling "
                        "that was fixed first (G-58).")
    except Exception as e:  # pragma: no cover - harness guard
        errs.append(f"wiring anchors errored ({type(e).__name__}: {e})")
    finally:
        for k, v in saved.items():
            setattr(deck, k, v)
        # A memo derived from `load_card_data` keeps the SYNTHETIC world after the loaders
        # are restored: `_cost_scale_subtypes` is built once from whatever the loader
        # returned, so after `suggest_interaction` began reaching it (batch 6's `also:`
        # column) the rest of `check_all` priced cost scaling on the fixture's subtypes
        # (G-83's figure read 39 against a real 64).
        deck._cost_scale_subtypes.cache_clear()
        shutil.rmtree(tmp, ignore_errors=True)

    # (15) `_weakest_cut` must not be chosen BLIND to the card being added. The hint
    #      ranks on theme fit + role credit, and NEITHER has a fixing term, so a
    #      rainbow fixer — few synergy tags, no classified role — sorts to the top of
    #      the cut list in exactly the multi-colour decks that need it. Adding a fixer
    #      therefore proposed cutting a BETTER fixer (Bloom Tender out of deck 17,
    #      Prismatic Undercurrents out of deck 13). This has to be a WIRING anchor, in
    #      the F-01/11b sense: `_fixer_rate` and `_fixer_boost` can each be provably
    #      bounded and correct while the cut half stays blind, because they never meet.
    _dmeta = {}
    _cards = [(1, "Rainbow Rock", "SET", "1"), (1, "Filler Bear", "SET", "2"),
              (4, "Mountain", "SET", "3")]
    _cmeta = {"rainbow rock": {"synergies": []}, "filler bear": {"synergies": ["Bear"]}}
    _cdata = {
        "rainbow rock": {"type": "Artifact", "text": "{T}: Add one mana of any color."},
        "filler bear": {"type": "Creature — Bear", "text": "Vanilla."},
        "mountain": {"type": "Basic Land — Mountain", "text": ""},
    }
    #      BASELINE UPDATED 2026-08: the "no classified role" half of that premise is
    #      no longer true. `_ROLE_PATTERNS` required a literal `{` after "add", so
    #      "{T}: Add one mana of any color" — how Magic templates EVERY rainbow source —
    #      scored zero roles. With that closed, a fixer earns Ramp/fixing credit and no
    #      longer tops the cut list on its own. The `add_is_fixer` guard still matters:
    #      role credit makes a fixer less cuttable, not uncuttable.
    blind = deck._weakest_cut(_dmeta, _cards, _cmeta, _cdata, add_is_fixer=False)
    guarded = deck._weakest_cut(_dmeta, _cards, _cmeta, _cdata, add_is_fixer=True)
    if blind == "Rainbow Rock":
        errs.append("_weakest_cut ranks a rainbow fixer most-cuttable again — the "
                    "Ramp/fixing role credit that closed this (2026-08) has regressed.")
    if guarded == "Rainbow Rock":
        errs.append("_weakest_cut proposed cutting a rainbow fixer to make room for "
                    "another fixer — the add-blind cut regression (decks 13/17).")
    if guarded != "Filler Bear":
        errs.append(f"_weakest_cut(add_is_fixer=True) should fall through to the next "
                    f"candidate, got {guarded!r}.")
    return errs


def main():
    # `--help` prints this module's docstring and exits (BS11-56): the gates took no
    # arguments, so `--help` was ignored and the CI smoke step ran every gate in full.
    if any(a in ("-h", "--help") for a in sys.argv[1:]):
        print(__doc__)
        return 0
    errs = check()
    if errs:
        print("Suggest scoring sanity: FAIL")
        for e in errs:
            print(f"  ✗ {e}")
        return 1
    print("Suggest scoring sanity: OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
