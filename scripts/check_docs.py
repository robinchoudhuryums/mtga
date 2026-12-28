#!/usr/bin/env python3
"""Doc-structure gate — keeps CLAUDE.md's rules and their evidence linked.

CLAUDE.md is the ONLY file a fresh session loads automatically, and it had grown to
2,219 lines because every operative rule carried the incident that produced it: 57
Common Gotchas averaging 22 lines each, the longest 97. The rules and the evidence were
fused, so a session could not load one without the other.

The split puts the imperative rule (plus any still-live residual) in CLAUDE.md and the
reasoning, measurements and incident in an evidence file, keyed by a stable anchor whose
PREFIX names the destination — ``G``/``K`` for the Common Gotchas and Known Issues rules
(``docs/gotchas.md``), ``C`` for the Cycle Workflow Config fields
(``docs/cycle-config.md``). **Nothing was deleted** — the history is why the rules are
trusted, and a rule that looks arbitrary is exactly the one a later session "simplifies"
away.

Cycle Workflow Config has a further constraint: its canonical shape is defined by
``setup-cycle.md`` in claude-workflow-tools, the command that WRITES it. Test Command is a
single line, a Subsystem is a comma-separated file list, a Regression Scenario is Steps
plus Expected. Keep the fields terse and in that shape.

That arrangement only survives if something enforces it, because it is a hand-kept
cross-reference and this project's recurring lesson is that those rot (``check_patterns``
fell 13 patterns behind; ``_INLINE_PARSE_ALLOW`` could name deleted code). Five checks:

  1. Every anchor in CLAUDE.md resolves to a section in the evidence file its PREFIX
     names. A ``[C-nn]`` heading sitting in gotchas.md would resolve but send the reader
     to the wrong document, so that is a failure too.
  2. Every section in an evidence file is referenced by CLAUDE.md — **no orphans**. A
     stranded section is evidence nothing can reach, which is the same failure as an
     unreachable command: it reads as covered while covering nothing.
  3. No duplicate anchors anywhere.
  4. The section headings the VENDORED workflow commands depend on still exist.
     ``broad-scan`` / ``broad-implement`` / ``health-pulse`` / ``sync-docs`` say
     "read CLAUDE.md (especially Common Gotchas and Key Design Decisions)" and
     "CLAUDE.md's Cycle Workflow Config"; they are copied verbatim from
     claude-workflow-tools and must not be edited here, so renaming a section would
     break them with no local fix.
  5. A per-bullet LINE CAP on the split sections. Past it a rule is certainly
     carrying its evidence again, and without this the file re-fuses in a few cycles —
     the regression is gradual and no other check can see it. Deliberately no exemption
     list: an allowlist here would rot exactly like the registries above, and a rule too
     long for the cap has somewhere to put the overflow.

Distribution-independent, no third-party deps. check_all.py folds this in as a HARD
gate. Run standalone (``python3 scripts/check_docs.py``). Returns a list of error
strings; empty == healthy.
"""
import os
import re
import sys

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CLAUDE_MD = os.path.join(REPO_ROOT, "CLAUDE.md")
GOTCHAS_MD = os.path.join(REPO_ROOT, "docs", "gotchas.md")
CYCLE_MD = os.path.join(REPO_ROOT, "docs", "cycle-config.md")

# Anchor prefix -> the evidence file that must define it. One prefix per destination, so
# a rule's anchor says WHERE its long form lives: G/K are the Common Gotchas and Known
# Issues rules, C the Cycle Workflow Config fields.
EVIDENCE = {"G": GOTCHAS_MD, "K": GOTCHAS_MD, "C": CYCLE_MD}

# Sections the vendored commands name. Renaming one breaks a command we may not edit.
REQUIRED_SECTIONS = [
    "Common Gotchas",
    "Known Issues",
    "Key Design Decisions",
    "Cycle Workflow Config",
]
# Cycle Workflow Config carries these as bold field labels rather than headings.
REQUIRED_LABELS = ["Invariant Library", "Test Command", "Subsystems"]

# The sections whose long form lives in an evidence file.
SPLIT_SECTIONS = ["Common Gotchas", "Known Issues", "Cycle Workflow Config"]
WORD_CAP = 300              # max WORDS for one bullet in a split section
# WORDS, not lines, since 2026-09-17. The cap was 15 LINES — the right rule measured on a
# property of the FORMATTING, and a bullet evades it simply by not wrapping. Measured at
# the time: the four longest rules in the file ALL passed the line cap, and two of them
# (G-84 at 551 words, G-83 at 269) sat on a SINGLE line. A 300-word cap sits above p90 of
# the rule distribution (224), so it targets outliers rather than churning ordinary rules;
# when it was introduced it fired on exactly the four it was meant to: G-09, G-27, G-33,
# G-84. A line cap also punished the fix — wrapping a trimmed bullet to a readable width
# turned a passing 1-line rule into a failing 21-line one.

# {2,3}: gotchas are at G-67 and rising roughly monotonically — a two-digit cap
# would make the first [G-100] invisible to BOTH scans at once (reference and
# heading), so the round-trip gate would go silent exactly when the numbering
# rolled over (broad-scan batch 4).
ANCHOR_RE = re.compile(r"\[([GKC]-\d{2,3})\]")
HEADING_RE = re.compile(r"^##\s*\[([GKC]-\d{2,3})\]\s*(.*)$")


def _read(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def _section_bullets(lines, name):
    """The top-level bullets of one `## <name>` section, as [(head, [lines])]."""
    try:
        a = next(i for i, l in enumerate(lines) if l.startswith("## " + name))
    except StopIteration:
        return []
    b = next((i for i, l in enumerate(lines) if i > a and l.startswith("## ")), len(lines))
    out, cur, buf = [], None, []
    for l in lines[a + 1:b]:
        if re.match(r"^- ", l):
            if cur is not None:
                out.append((cur, buf))
            cur, buf = l, [l]
        elif cur is None:
            continue
        elif l and not l.startswith((" ", "\t")):
            # A non-indented, non-bullet line STARTS A NEW BLOCK and so ends the bullet.
            # Without this, a section that is not a pure bullet list (Cycle Workflow
            # Config, with its `**Field:**` labels and numbered scenarios) charged
            # everything after its last bullet to that bullet — INV-06 measured 85 lines.
            out.append((cur, buf))
            cur, buf = None, []
        else:
            buf.append(l)
    if cur is not None:
        out.append((cur, buf))
    return out


def check():
    errs = []
    if not os.path.exists(CLAUDE_MD):
        return ["CLAUDE.md is missing"]
    claude = _read(CLAUDE_MD)
    lines = claude.split("\n")

    # (4) section headings the vendored commands depend on
    for name in REQUIRED_SECTIONS:
        if f"## {name}" not in claude:
            errs.append(
                f"CLAUDE.md no longer has a '## {name}' section. The vendored workflow "
                "commands name it verbatim and cannot be edited here — restore the "
                "heading (see check_docs REQUIRED_SECTIONS).")
    for label in REQUIRED_LABELS:
        if label not in claude:
            errs.append(f"CLAUDE.md no longer mentions '{label}', which the vendored "
                        "workflow commands read out of the Cycle Workflow Config.")

    missing = [p for p in sorted(set(EVIDENCE.values())) if not os.path.exists(p)]
    for p in missing:
        errs.append(f"{os.path.relpath(p, REPO_ROOT)} is missing — CLAUDE.md's rule "
                    "anchors point at it.")
    if missing:
        return errs

    # (1)-(3) the anchor round-trip. Each prefix must be defined in ITS OWN evidence
    # file: a [C-nn] heading sitting in gotchas.md would resolve but send the reader to
    # the wrong document, which is the same failure as no evidence at all.
    defined, dupes, wrong_file = {}, [], []
    # Iterate the distinct FILES, not the prefixes: G and K share gotchas.md, so looping
    # over EVIDENCE.items() read it twice and reported every G/K anchor as a duplicate.
    for path in sorted(set(EVIDENCE.values())):
        for l in _read(path).split("\n"):
            m = HEADING_RE.match(l)
            if not m:
                continue
            a = m.group(1)
            if a in defined:
                dupes.append(a)
            defined[a] = m.group(2).strip()
            if EVIDENCE.get(a.split("-")[0]) != path:
                wrong_file.append((a, os.path.relpath(path, REPO_ROOT)))
    for a in sorted(set(dupes)):
        errs.append(f"[{a}] is defined more than once across the evidence files.")
    for a, where in sorted(set(wrong_file)):
        errs.append(f"[{a}] is defined in {where}, but its prefix belongs to "
                    f"{os.path.relpath(EVIDENCE[a.split('-')[0]], REPO_ROOT)}.")

    referenced = {}
    for i, l in enumerate(lines, 1):
        for a in ANCHOR_RE.findall(l):
            referenced.setdefault(a, []).append(i)
    for a, at in sorted(referenced.items()):
        if len(at) > 1:
            errs.append(f"CLAUDE.md references [{a}] on {len(at)} lines "
                        f"({', '.join(map(str, at[:4]))}) — an anchor names one rule.")

    for a in sorted(set(referenced) - set(defined)):
        want = EVIDENCE.get(a.split("-")[0])
        where = os.path.relpath(want, REPO_ROOT) if want else "any evidence file"
        errs.append(f"CLAUDE.md references [{a}] but {where} has no such section — "
                    "the rule's evidence is unreachable.")
    for a in sorted(set(defined) - set(referenced)):
        errs.append(f"[{a}] ({defined[a][:48]!r}) is defined but nothing in CLAUDE.md "
                    "points at it — an orphaned section reads as covered while covering "
                    "nothing.")

    # (5) the line cap that stops the two files re-fusing
    for name in SPLIT_SECTIONS:
        for head, buf in _section_bullets(lines, name):
            words = sum(len(ln.split()) for ln in buf)
            if words > WORD_CAP:
                title = re.sub(r"\s+", " ", head)[:64]
                errs.append(
                    f"CLAUDE.md '{name}' bullet is {words} words (cap {WORD_CAP}): "
                    f"{title}… — that length means the evidence has moved back in. Keep "
                    "the rule and the live residual here; put the rest in its "
                    "docs/gotchas.md section.")
    return errs


# ── Measured-figure drift ────────────────────────────────────────────────────────────
#
# CLAUDE.md's rules cite MEASUREMENTS as their evidence — "266 pool cards", "baselined at
# 138" — and the whole documentation contract is that a reader can reproduce them. Deck
# prose already has this check: `rationale_staleness` flags a `#: tier:` figure the live
# quality vector contradicts, and G-78 exists entirely about stale citations. CLAUDE.md's
# own numbers had no equivalent, and a 2026-08-24 sample of ten mechanically-derivable
# claims found SIX had drifted (K-09 138->153, G-69 425->498, K-07 266->291, K-05
# 351->357, K-09 blanks 380->371, C-02 58->62).
#
# SOFT by design, and that is not timidity. These figures are historical statements as
# much as live ones — "baselined at 138" was true when written — so a hard failure would
# make an ordinary tagger edit break the build, which is how a gate gets routed around.
# The warning names the live value so correcting it is a one-line edit.
#
# Each entry is (label, regex over CLAUDE.md, callable -> live int). The regex must
# capture the figure in group 1 and be specific enough that it cannot match a different
# sentence; a pattern matching nothing is itself reported, since a silently-dead check
# here reads exactly like a clean one (the failure mode check_patterns exists for).
def _checkland_basic_floor():
    """`wishlist._CHECKLAND_BASIC_FLOOR` — the roster p25 a deck must clear for a
    basic-gated checkland to earn the untapped premium (G-35)."""
    import wishlist
    return wishlist._CHECKLAND_BASIC_FLOOR


def _live_figures():
    import csv as _csv

    def _lines(p):
        return sum(1 for _ in open(os.path.join(REPO_ROOT, p), encoding="utf-8"))

    _WORDS = {10: "ten", 11: "eleven", 12: "twelve", 13: "thirteen", 14: "fourteen",
              15: "fifteen", 16: "sixteen", 17: "seventeen", 18: "eighteen"}

    def _gate_word():
        """The number of `check_*.py` gate modules, spelled the way CLAUDE.md writes it.
        `check_all.py` is the runner and is not one of them."""
        d = os.path.join(REPO_ROOT, "scripts")
        n = len([f for f in os.listdir(d)
                 if f.startswith("check_") and f.endswith(".py") and f != "check_all.py"])
        return _WORDS.get(n, n)

    def _entries(p):
        """Baseline ENTRIES: neither a comment nor a blank line."""
        with open(os.path.join(REPO_ROOT, p), encoding="utf-8") as fh:
            return sum(1 for ln in fh if ln.strip() and not ln.lstrip().startswith("#"))

    def _chosen_type_cards():
        """Pool cards in G-84's chosen-type payoff family, through `type_scale_payoff`
        itself — never a second copy of the predicate, which is the drift this gate
        exists to catch one layer up."""
        import csv as _csv
        import deck
        n = 0
        with open(os.path.join(REPO_ROOT, "card-pool.csv"), newline="",
                  encoding="utf-8") as fh:
            for r in _csv.DictReader(fh):
                if deck.type_scale_payoff(r.get("Card Text") or ""):
                    n += 1
        return n

    def _artifact_matters_cards():
        """K-15's pool population, through `_ARTIFACT_MATTERS_RE` itself — never a second
        copy of the predicate, which is the drift this gate exists to catch one layer up.
        It moves on any pool rebuild (a new set's artifact lords land in this family), and
        it is the figure the 1.71% band argument rests on."""
        import csv as _csv
        import tag_synergies as _T
        n = 0
        with open(os.path.join(REPO_ROOT, "card-pool.csv"), newline="",
                  encoding="utf-8") as fh:
            for r in _csv.DictReader(fh):
                if _T._ARTIFACT_MATTERS_RE.search(
                        _T._clean_text((r.get("Card Text") or "").lower())):
                    n += 1
        return n

    _unpriced_cache = {}

    def _unpriced_counts():
        """G-85's two figures from ONE roster walk -> (population, fires): how many decks
        PRINT an effective avg MV, and how many of those carry enough unpriced ◊ cards to
        trip `_UNPRICED_DISCLOSE_FLOOR`. Both are registered because that floor is a roster
        PERCENTILE and so carries the `TIER_FLOOR_REQ` hazard — a moved distribution must
        prompt a re-derivation rather than silently saturating (at a floor of 1 this reads
        80%). The POPULATION is the half that moved first: impending joining `_ALT_COST_RE`
        on 2026-09-15 took it 43 -> 50, and the fire-rate entry only carried it inside its
        own regex, where nothing could check it. One walk, ~1.7s, cached for the second
        reader; both run only while CLAUDE.md still makes the claim."""
        if "v" in _unpriced_cache:
            return _unpriced_cache["v"]
        import deck
        cd, mana = deck.load_card_data(), deck.load_mana()
        population = fires = 0
        for d in deck.roster_decks():
            try:
                _meta, cards = deck.parse_deck_file(d["path"])
                e = deck.effective_avg_mv(cards, cd, mana)
            except Exception:
                continue
            if not e or e[0] is None:
                continue
            population += 1
            if len(deck.unpriced_discount_cards(cards, cd, mana)) >= deck._UNPRICED_DISCLOSE_FLOOR:
                fires += 1
        _unpriced_cache["v"] = (population, fires)
        return _unpriced_cache["v"]

    def _unpriced_fires():
        return _unpriced_counts()[1]

    def _unpriced_population():
        return _unpriced_counts()[0]

    _board_cache = {}

    def _board_counts():
        """G-86's two figures and G-35's one, from ONE roster walk -> (median board power,
        decks holding an unknown-power creature, decks holding an uncounted nonland mana
        source). All three are numbers a RULE cites as its evidence and that a function
        here can measure, which is this registry's own bar.

        They earn entries for the `TIER_FLOOR_REQ` reason: the median anchors G-86's
        "separate axis" argument, the unknown count is the whole justification for
        reporting the remainder apart rather than folding it in as 0, and G-35's count is
        what makes the nonland disclosure worth printing. Every one of them moves on an
        ordinary deck edit. Routed through `board_power` and `uncounted_mana_sources`
        THEMSELVES — never a second copy of either predicate, which is the drift this gate
        exists to catch one layer up.

        One walk, cached for the later readers; `live_fn` only runs on a regex match, so a
        CLAUDE.md that stops making the claim pays nothing."""
        if "v" in _board_cache:
            return _board_cache["v"]
        import deck
        cd = deck.load_card_data()
        powers, unknown_decks, nonland_decks = [], 0, 0
        for d in deck.roster_decks():
            try:
                _meta, cards = deck.parse_deck_file(d["path"])
            except Exception:
                continue
            bp = deck.board_power(cards, cd)
            powers.append(bp["power"])
            if bp["unknown"]:
                unknown_decks += 1
            if deck.uncounted_mana_sources(cards, cd):
                nonland_decks += 1
        powers.sort()
        median = powers[len(powers) // 2] if powers else 0
        _board_cache["v"] = (median, unknown_decks, nonland_decks, len(powers))
        return _board_cache["v"]

    def _pool_tag(tag):
        path = os.path.join(REPO_ROOT, "card-pool.csv")
        with open(path, newline="", encoding="utf-8") as fh:
            return sum(1 for r in _csv.DictReader(fh)
                       if tag in (r.get("Synergies") or ""))

    def _pool_blank():
        path = os.path.join(REPO_ROOT, "card-pool.csv")
        with open(path, newline="", encoding="utf-8") as fh:
            return sum(1 for r in _csv.DictReader(fh)
                       if not (r.get("Synergies") or "").strip())

    # The roster-SHAPE figures (BS9-02). The six entries below this were all
    # file-and-column counts; the figure that actually went stale was the tier-floor
    # spread — the sentence CLAIMED AS THE EVIDENCE for leaving `TIER_FLOOR_REQ` alone
    # ("the spread is healthy (A 63 / B 43 / C 9 …)"), which read A 62 / B 45 / C 6 live
    # while `figure_drift` returned zero rows. A registry that covers six of CLAUDE.md's
    # ~1,100 numeric claims cannot be complete, so the rule for what earns an entry is:
    # a figure a RULE cites as its evidence, and that a function here can measure.
    #
    # `tier_floor_spread()` is a roster-wide walk (~2s); the roster call is memoized on
    # the deck files' and tables' stamps, and the four entries still share ONE lazy call — `live_fn` only runs on a regex match, so a CLAUDE.md
    # that stops making the claim pays nothing.
    _spread = {}

    def _floor(band):
        def get():
            if not _spread:
                import deck
                _spread.update(deck.tier_floor_spread()[0])
            if band == "%":
                return round(100 * max(_spread.values()) / sum(_spread.values()))
            # `.get`, not `[]`: a band with no decks in it is a real 0. When the C
            # band emptied on 2026-09-21 this raised KeyError and the entry reported
            # 'could not measure' — a dead entry, which is reported, in place of the
            # stale figure, which is not.
            return _spread.get(band, 0)
        return get

    _pool_cache = {}

    def _pool():
        """card-pool.csv rows, read once for every figure below that needs them."""
        if "rows" not in _pool_cache:
            with open(os.path.join(REPO_ROOT, "card-pool.csv"), newline="",
                      encoding="utf-8") as fh:
                _pool_cache["rows"] = list(_csv.DictReader(fh))
        return _pool_cache["rows"]

    def _cost_scale_cards():
        """G-83's pool population, through `cost_scale_resource` itself."""
        import deck
        return sum(1 for r in _pool() if deck.cost_scale_resource(r.get("Card Text") or ""))

    def _granted_evergreen_cards():
        """G-80's population, through `granted_keywords` itself. Scoped to the TWELVE the
        prose names: `_GRANTED_KEYWORDS` has held seventeen since the 2026-09-02 addition
        of ward/convoke/affinity/prowess/flash, so counting the whole list would silently
        answer a different question than the sentence asks. Rendered with a thousands
        separator because CLAUDE.md writes it that way."""
        import tag_synergies as _T
        extra = {"ward", "convoke", "affinity", "prowess", "flash"}
        twelve = [k for k in _T._GRANTED_KEYWORDS if k not in extra]
        n = sum(1 for r in _pool()
                if any(k in twelve for k in _T.granted_keywords(r.get("Card Text") or "")))
        return f"{n:,}"

    _tm_cache = {}

    def _type_matters_counts():
        """K-03's pair from ONE pool walk -> (tags, cards), through `_TYPE_MATTERS_RES`
        itself. Note the patterns are CASE-SENSITIVE (they match `Mount`/`Vehicle`), so
        they read `_clean_text` output un-lowered — lowercasing first returns a clean
        ZERO, which is the shape that reads as a finding rather than a bug (G-01)."""
        if "v" not in _tm_cache:
            import tag_synergies as _T
            tags = cards = 0
            for r in _pool():
                c = _T._clean_text(r.get("Card Text") or "")
                n = sum(1 for rx in _T._TYPE_MATTERS_RES if rx.search(c))
                if n:
                    cards += 1
                    tags += n
            _tm_cache["v"] = (tags, cards)
        return _tm_cache["v"]

    _ledger_cache = {}

    def _ledger_rank_stats():
        """G-22's figures -> (rows carrying an Add Rank, their MEDIAN, in-window %).
        Computed by `deck.add_rank_stats`, the SAME helper `deck.py feedback` prints from —
        this gate once re-derived the median itself and disagreed with feedback on an even
        count, so a doc re-synced from feedback's output turned it red (G-70). This is a DOC
        gate, not a scoring function, so it is outside the G-56 ban that
        `tests/test_recommendations` enforces on `cut_keep_score` and friends — and it
        must stay that way."""
        if "v" not in _ledger_cache:
            import deck
            rs = deck.add_rank_stats()
            _ledger_cache["v"] = ((rs["n"], rs["median"], rs["in_window_pct"]) if rs
                                  else (0, 0, 0))
        return _ledger_cache["v"]

    def _test_files():
        import glob as _glob
        return len(_glob.glob(os.path.join(REPO_ROOT, "tests", "test_*.py")))

    return [
        # Each anchored on the words AROUND its own number, never on its neighbours'
        # values — otherwise correcting A silently kills B's and C's patterns, and a dead
        # pattern is reported but a WRONG-BUT-LIVE one is not.
        ("tier-floor spread A",
         r"the spread is healthy \(A (\d+) /", _floor("A")),
        ("tier-floor spread B",
         r"the spread is healthy \(A \d+ / B (\d+) /", _floor("B")),
        ("tier-floor spread C",
         r"the spread is healthy \(A \d+ / B \d+ / C (\d+),", _floor("C")),
        ("tier-floor top band %",
         r"top band (\d+)% against the 85% alarm", _floor("%")),
        # ENTRIES, not lines (BS8-22): `_lines` counted the file's 15 comment lines, so
        # the figure this defends described the FILE while the acknowledged set — what a
        # reader takes "baselined at N" to mean — was 15 smaller.
        ("K-09 tag/role baseline",
         r"baselined at (\d+) and soft in", lambda: _entries("scripts/tag_role_baseline.txt")),
        ("K-07 `exile cast` pool cards",
         r"Foretell / Adventure, (\d+) pool cards", lambda: _pool_tag("exile cast")),
        ("K-05 `pay life` pool cards",
         r"\((\d+) pool cards, [\d.]+% —", lambda: _pool_tag("pay life")),
        ("K-09 pool blanks",
         r"Residual: (\d+) pool blanks", _pool_blank),
        ("C-02 matches.csv rows",
         r"LIVE since 2026-08-10 — (\d+) matches",
         lambda: _lines("matches.csv") - 1),
        # G-84's pool population. It earns an entry on this registry's own rule — a number
        # CITED AS EVIDENCE that is derivable live and will move on the next pool rebuild
        # (a new set's lords and banners land in this family without anyone noticing).
        # It is also the figure the calibration rests on, so a drift here is a prompt to
        # re-derive the floor/key, exactly as `tier_floor_spread` is for TIER_FLOOR_REQ.
        ("G-84 chosen-type pool cards",
         r"\*\*(\d+) pool cards\*\* are this family", _chosen_type_cards),
        # C-01 gate count. Three documents carried three different numbers (11 / 12 / 14)
        # against a real 13, because a COUNT of files is a measurement nobody re-measures
        # (BS8-26). `check_all.py` is the RUNNER, not one of the gates it runs.
        # K-15's artifact-matters population — same rule as G-84's entry above: a number
        # cited as EVIDENCE for the 1.71% band that is derivable live and moves on the
        # next pool rebuild.
        ("K-15 artifact-matters pool cards",
         r"`_ARTIFACT_MATTERS_RE` matches \*\*(\d+) pool cards", _artifact_matters_cards),
        # G-85's calibration. Anchored on the words around ITS number, never on the 43 —
        # correcting one must not kill the other's pattern. The DENOMINATOR and percentage
        # are wildcards for the same reason: they were literals (`of 50 (30%)`) until
        # 2026-09-20, so acting on the drift this entry reports — updating 15 to 16 and 50
        # to 51 — killed its own pattern, trading a true warning for a dead one.
        ("G-85 unpriced-disclosure fire rate",
         r"against \*\*(\d+) of \d+ \(\d+%\)\*\* at 3", _unpriced_fires),
        # The POPULATION was a claim the fire-rate entry only hardcoded in its own pattern,
        # so when impending joined `_ALT_COST_RE` and seven more decks began printing an
        # effective figure, the denominator moved with nothing watching it. Registered as
        # its own figure (2026-09-15).
        ("G-85 effective-figure population",
         r"across the \*\*(\d+) decks that print an effective figure\*\*", _unpriced_population),
        ("C-01 model-sanity gates",
         r"INV-01…04 plus \*\*(\w+) model-sanity", lambda: _gate_word()),
        # G-86's two and G-35's one, from one shared roster walk. Each anchored on the
        # words around ITS number, never on a neighbour's value — correcting one must not
        # kill another's pattern, since a dead pattern is reported but a wrong-but-live
        # one is not.
        ("G-86 roster median board power",
         r"p10 \d+ / \*\*p50 (\d+)\*\*", lambda: _board_counts()[0]),
        # The DENOMINATORS are wildcards in the numerator patterns and registered as their
        # own figures (BS11-59) — G-85's lesson, unapplied here: a literal `of 112` meant the
        # numerators could match while the roster they were counted over had grown to 114,
        # and correcting the denominator would have killed the numerator's pattern.
        ("G-86 decks with an unknown-power creature",
         r"no corner case — \*\*(\d+) of \d+ decks\*\* hold one",
         lambda: _board_counts()[1]),
        ("G-86 roster walked",
         r"no corner case — \*\*\d+ of (\d+) decks\*\* hold one",
         lambda: _board_counts()[3]),
        # The SHARE, registered beside the two counts that now carry a tolerance: both
        # may drift a little, and this is what still warns if they drift APART.
        ("G-86 unknown-power share %",
         r"would under-report on (\d+)% of the roster",
         lambda: round(100 * _board_counts()[1] / max(1, _board_counts()[3]))),
        ("G-35 decks with an uncounted nonland mana source",
         r"NOT in the counts above` \(\*\*(\d+) of \d+ decks\*\*\)",
         lambda: _board_counts()[2]),
        ("G-35 roster walked",
         r"NOT in the counts above` \(\*\*\d+ of (\d+) decks\*\*\)",
         lambda: _board_counts()[3]),
        # ── Added 2026-09-17. Before this the registry held 14 entries against roughly 40
        # LIVE claims in CLAUDE.md (the other ~1,100 numeric tokens are dated history,
        # which cannot rot). Every entry below is a number the file cites as EVIDENCE that
        # is derivable from a real predicate and moves on a pool rebuild or a swap — the
        # same bar G-84's and K-15's entries set. FIVE of the seven were ALREADY STALE when
        # registered, which is the argument for the registry rather than against it.
        # G-35's checkland floor is a CONSTANT the rule quotes, not a measurement, which
        # makes it the cheapest possible drift: re-calibrate `_CHECKLAND_BASIC_FLOOR` and
        # the rule silently keeps claiming the old number. Registered on G-27's standing
        # argument that an unregistered figure reads as audited.
        ("G-35 checkland basic floor",
         r"`check` \(a basic gate, floor (\d+)\)", _checkland_basic_floor),
        ("G-83 cost-scale pool cards",
         r"\*\*(\d+) pool cards\*\* resolve to a countable type", _cost_scale_cards),
        ("G-80 granted-evergreen pool cards",
         r"\*\*([\d,]+) pool cards grant one of the twelve evergreens\*\*",
         _granted_evergreen_cards),
        ("K-03 type-matters tags",
         r"`_TYPE_MATTERS_RES`, (\d+) tags across", lambda: _type_matters_counts()[0]),
        ("K-03 type-matters cards",
         r"`_TYPE_MATTERS_RES`, \d+ tags across (\d+) pool cards",
         lambda: _type_matters_counts()[1]),
        # G-22's pair. They move on EVERY applied swap — including the ones this repo's own
        # skills make — so they are the fastest-drifting figures in the file, and the
        # argument the median-rank rule rests on. Both carry a ±10% `_DRIFT_TOLERANCE`
        # (2026-10-07) so an ordinary tune does not re-fire the warning.
        ("G-22 applied swaps with a rank",
         r"across \*\*(\d+) applied swaps", lambda: _ledger_rank_stats()[0]),
        ("G-22 median add rank",
         r"the MEDIAN rank is (\d+)\*\*", lambda: _ledger_rank_stats()[1]),
        ("G-22 adds inside the suggest window %",
         r"the MEDIAN rank is \d+\*\* and only \*\*(\d+)%\*\* fell",
         lambda: _ledger_rank_stats()[2]),
        ("C-07 test files",
         r"tests/ \((\d+) test files", _test_files),
    ]


def figure_drift():
    """[(label, stated, live)] for CLAUDE.md figures that no longer match the data, plus
    ('<label> (pattern matched nothing)', …) for a claim whose regex went stale."""
    text = _read(CLAUDE_MD)
    out = []
    for label, pat, live_fn in _live_figures():
        m = re.search(pat, text)
        if not m:
            out.append((label + " — PATTERN MATCHED NOTHING", "?", "?"))
            continue
        try:
            live = live_fn()
        except Exception as e:                      # missing data file: skip, don't crash
            out.append((label + f" — could not measure ({type(e).__name__})", m.group(1), "?"))
            continue
        if str(live) != m.group(1) and not _within_tolerance(label, m.group(1), live):
            out.append((label, m.group(1), str(live)))
    return out


# Relative tolerance for figures that are COUNTS OVER A GROWING LEDGER. G-22's pair is
# recomputed from recommendations.csv, which every `swap --apply` appends to — the
# repo's own skills included — so an exact-match test re-fired this soft warning after
# EVERY tune (2026-10-07: 1112 -> 1135 and 375 -> 387 inside one deck-32 session) and
# trained the reader to skip it, the G-07 saturation shape. The rule's ARGUMENT ("the
# median add sits far outside the suggest window") holds until a figure moves by a real
# margin, so drift inside ±10% is not reported.
#
# The ROSTER figures below joined 2026-12-28 for the same reason: they count over a
# roster that gains a deck most weeks, and eight of them had drifted by 1-6% with no
# rule's argument touched. A COUNT gets 10%. A median or a SHARE gets 5%, since growth
# alone does not move those — so a change in the roster's MIX still warns while its
# growth does not. The C band stays exact: at 3 decks, one deck is news.
#
# Everything not listed here stays an EXACT match: a pool count or a constant should
# never drift silently. Keyed by label, so `_live_figures`' (label, pattern, fn)
# triples — unpacked by tests — keep their shape.
_DRIFT_TOLERANCE = {
    "G-22 applied swaps with a rank": 0.10,
    "G-22 median add rank": 0.10,
    "tier-floor spread A": 0.10,
    "tier-floor spread B": 0.10,
    "G-86 decks with an unknown-power creature": 0.10,
    "G-86 roster walked": 0.10,
    "G-35 decks with an uncounted nonland mana source": 0.10,
    "G-35 roster walked": 0.10,
    "tier-floor top band %": 0.05,
    "G-86 roster median board power": 0.05,
    "G-86 unknown-power share %": 0.05,
}


def _within_tolerance(label, stated, live):
    """True when `label` carries a relative tolerance and `live` is inside it."""
    tol = _DRIFT_TOLERANCE.get(label)
    if tol is None:
        return False
    try:
        s = float(str(stated).replace(",", ""))
        v = float(str(live).replace(",", ""))
    except ValueError:
        return False
    return s != 0 and abs(v - s) <= tol * abs(s)



def main():
    # `--help` prints this module's docstring and exits (BS11-56): the gates took no
    # arguments, so `--help` was ignored and the CI smoke step ran every gate in full.
    if any(a in ("-h", "--help") for a in sys.argv[1:]):
        print(__doc__)
        return 0
    errs = check()
    for e in errs:
        print(f"FAIL: {e}")
    # SOFT, and printed whether or not the structural check passed: a stale figure is a
    # trust problem, not a build break (see the note at `_live_figures`).
    for label, stated, live in figure_drift():
        print(f"~ figure drift: {label} — CLAUDE.md says {stated}, live is {live}")
    if not errs:
        claude = _read(CLAUDE_MD).split("\n")
        n = len(set(ANCHOR_RE.findall(_read(CLAUDE_MD))))
        files = ", ".join(sorted({os.path.relpath(p, REPO_ROOT)
                                  for p in EVIDENCE.values()}))
        print(f"Doc structure: OK ({n} rule(s) linked to {files}; "
              f"CLAUDE.md {len(claude)} lines)")
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main())
