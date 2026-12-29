#!/usr/bin/env python3
"""Render a self-contained roster dashboard (dashboard.html).

A read-only, always-current view of the two things that otherwise only live
behind a terminal prompt: the roster-wide CRAFT PLAN (deck.py wildcards +
wishlist --rank) and every deck's ANALYSIS (stats / mana / legal / cuts / craft
picks). It reuses deck.py's own commands verbatim — capturing their output — so
the numbers match the CLI exactly, with no reimplemented logic to drift.

Offline by design: deck.py's live-Scryfall fallbacks are disabled here, so the
build never blocks on (or crashes from) a slow network and runs in CI. It reads
only committed data (card-library.csv, card-mana.csv, card-pool.csv,
card-wishlist.csv, decks/), so an unowned WIP card missing from those may show as
unknown / '?', exactly as the CLI's offline path does.

Usage:
    python3 scripts/build_dashboard.py             # writes dashboard.html
    python3 scripts/build_dashboard.py --out x.html
"""

import argparse
import contextlib
import io
import json
import os
import re
import time
from types import SimpleNamespace

from lib import DEFAULT_CSV, REPO_ROOT, load_rows, eprint, atomic_write
import deck as deckmod
import wishlist

OUT = os.path.join(REPO_ROOT, "dashboard.html")

# The files the dashboard is DERIVED from. If any has CHANGED since the page was
# built, the page describes a roster that no longer exists.
_SOURCES = ("card-library.csv", "card-mana.csv", "card-pool.csv", "card-wishlist.csv")


def _source_files():
    """Every file the dashboard is derived FROM, repo-relative, in a total order."""
    out = [rel for rel in _SOURCES if os.path.exists(os.path.join(REPO_ROOT, rel))]
    for root, _dirs, files in os.walk(os.path.join(REPO_ROOT, "decks")):
        out += [os.path.relpath(os.path.join(root, f), REPO_ROOT)
                for f in files if f.endswith(".txt")]
    return sorted(out)


def source_fingerprints():
    """{repo-relative path: short content hash} over every dashboard input.

    CONTENT, NOT MTIME — the F-04 rule, and this function exists because the FIRST
    version of this check broke it. It compared `os.path.getmtime` of each source
    against the page's `generated` stamp, which is right in a working tree and wrong
    everywhere else: a fresh `git clone` (or a CI checkout) stamps every file with
    checkout time, so the sources always read NEWER than the committed page and the
    check reported a permanent, unfixable STALE. It failed CI on the very PR that
    added it. mtime records when a file was WRITTEN, not what it CONTAINS — the same
    trap `lib.latest_backup` documents one directory over, one layer up: there a
    `.bak` inherits its SOURCE's mtime, here a checkout invents one.

    A hash answers the question actually being asked ("did an input change?") and is
    identical in a clone, in CI and on the machine that built the page. Hashing all
    117 inputs measures at 15ms, which is why the whole-file read is affordable."""
    import hashlib
    out = {}
    for rel in _source_files():
        try:
            with open(os.path.join(REPO_ROOT, rel), "rb") as fh:
                out[rel] = hashlib.sha256(fh.read()).hexdigest()[:12]
        except OSError:
            continue
    return out


def dashboard_staleness(out=None):
    """(n_changed, first_changed_source) if the committed dashboard's inputs have moved
    since it was built, else None. `None` also for "no dashboard yet", "no readable data
    island" and "a page built before fingerprints existed" — absence is not staleness,
    and a missing page is INV-03's business for the gallery and nobody's for this one.

    WHY THIS EXISTS (BS6-04). `make postedit` rebuilds this page after every deck edit,
    and skipping it is silent: the committed page keeps its old numbers, `check_all`
    stays green, and the only symptom is a human reading a roster that moved. It was
    three days and two cycles stale when the broad scan found it.

    The DEPLOYED copy is not at risk: pages.yml rebuilds from committed data on every
    push to main. This guards the local snapshot, which is the one people open.

    STATED RESIDUAL: it watches DATA, not code. A `_ROLE_PATTERNS` edit re-scores every
    deck without touching a single file in `_SOURCES`, so this check stays quiet for it.
    That is deliberate, and it is the lesson `tagger_fingerprint` paid for twice: hashing
    deck.py wholesale made the pool read stale after almost every session (BS4-37, undone
    by BS5-06), and a signal that cries wolf every cycle is one an operator waves
    through. Data staleness is the case that actually recurs — a deck edit without a
    rebuild — so that is the case this catches."""
    import json
    import re as _re
    path = out or OUT
    if not os.path.exists(path):
        return None
    try:
        with open(path, encoding="utf-8") as fh:
            src = fh.read()
        m = _re.search(r'<script id="data"[^>]*>(.*?)</script>', src, _re.S)
        stored = json.loads(m.group(1)).get("sources") if m else None
    except (OSError, ValueError, KeyError, TypeError, json.JSONDecodeError):
        return None
    if not isinstance(stored, dict) or not stored:
        return None
    live = source_fingerprints()
    changed = sorted(k for k in set(live) | set(stored) if live.get(k) != stored.get(k))
    return (len(changed), changed[0]) if changed else None


def _loss_reasons():
    """{token: gloss} from parse_matches — never a copy. Empty if it cannot be imported,
    which degrades the form's dropdown to free text rather than to a stale list."""
    try:
        import parse_matches as pm
        return dict(pm.LOSS_REASONS)
    except Exception:
        return {}


def _known_archetypes():
    """Opponent archetypes already recorded, for the form's suggestion list."""
    try:
        import parse_matches as pm
        seen = {(r.get("Opponent Archetype") or "").strip()
                for r in pm.load_matches()}
        return sorted(x for x in seen if x)
    except Exception:
        return []


def _builds():
    """Builder projects for the dashboard's Builder section (title, decks, counts — no
    derivation; the pages themselves are built by `builder.py site` in the Pages job)."""
    try:
        import builder
        return {"projects": builder.summaries()}
    except Exception as e:  # one bad build file must not take the dashboard down
        return {"projects": [], "error": f"{type(e).__name__}: {e}"}


def _no_network():
    """Neutralize deck.py's live-Scryfall fallbacks so the build stays offline
    and can't hang/crash on a slow or blocked Scryfall (the audit's F1)."""
    deckmod.fetch_missing_mana = lambda names, mana: mana
    deckmod.fetch_missing_rarities = lambda names, rar: rar


def _capture(fn, ns):
    """Run a deck.py cmd_* with stdout/stderr captured; never raise."""
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
        try:
            fn(ns)
        except Exception as e:  # best-effort: one bad card shouldn't kill the build
            buf.write(f"\n[analysis error: {e}]")
    return buf.getvalue().rstrip()


def deck_detail(did):
    """The text analysis panels, captured from the real deck.py commands. (Stats
    and Mana are rendered visually from deck_viz instead — see below.)"""
    return {
        "legal": _capture(deckmod.cmd_legal, SimpleNamespace(id=did, fmt=None)),
        "cuts": _capture(deckmod.cmd_cuts, SimpleNamespace(id=did, limit=8)),
        # The clean Arena-importable block (Deck-prefixed, comments/metadata
        # stripped) — what the copy button hands to the clipboard.
        "arena": _capture(deckmod.cmd_arena, SimpleNamespace(id=did)),
    }


def deck_viz(meta, cards, carddata, mana, keywords, by_key, by_name):
    """Structured data for the visual Stats/Mana tabs — the SAME per-card
    primitives cmd_stats/cmd_mana use (deckmod._primary_type, classify_roles,
    classify_cost, parse_pips, _castability), just aggregated for charting instead
    of ASCII bars, so the numbers match the CLI. Pass the big lookup tables in
    (loaded once by collect) so this stays cheap per deck."""
    B = deckmod.BASICS
    types, colors, curve, roles = {}, {}, {}, {}
    cheaper, gated, seen_flag = [], [], set()
    curve_unknown = 0
    for q, n, s, c in cards:
        nl = n.lower()
        cd = carddata.get(nl)
        tline = (cd["type"] if cd else "") or ""
        ptype = "Land" if nl in B else deckmod._primary_type(tline)
        types[ptype] = types.get(ptype, 0) + q
        if ptype == "Land":
            continue
        col = (cd["colors"] if cd else "") or ""
        if col.lower() == "colorless":
            colors["C"] = colors.get("C", 0) + q
        else:
            for ch in col.upper():
                if ch in "WUBRG":
                    colors[ch] = colors.get(ch, 0) + q
        entry = mana.get(nl)
        mv = entry[1] if entry else None
        if mv is None:
            curve_unknown += q
        else:
            curve[min(mv, 7)] = curve.get(min(mv, 7), 0) + q
        for label in deckmod.classify_roles(cd["text"] if cd else ""):
            roles[label] = roles.get(label, 0) + q
        if n not in seen_flag:
            ch2, ga = deckmod.classify_cost(keywords.get(nl), cd["text"] if cd else "")
            if ch2:
                cheaper.append({"name": n, "why": ", ".join(ch2)})
            if ga:
                gated.append({"name": n, "why": ", ".join(ga)})
            seen_flag.add(n)

    # Mana requirements (hybrid-aware) + castability lint — mirrors cmd_mana.
    declared = deckmod._declared_colors(meta)
    strict_pips = {c: 0 for c in "WUBRG"}
    cards_need = {c: 0 for c in "WUBRG"}
    hyb, hybrid_only, mana_unknown = {}, 0, 0
    hyb_sets = set()
    for q, n, s, c in cards:
        nl = n.lower()
        if nl in B:
            continue
        row = by_key.get((nl, s.lower(), c.lower())) or by_name.get(nl)
        if row and "Land" in deckmod._primary_type((row.get("Type") or "")):
            continue
        entry = mana.get(nl)
        if entry is None:
            mana_unknown += q
            continue
        if not entry[0]:
            continue
        strict, hybrid = deckmod.parse_pips(entry[0])
        for col, cnt in strict.items():
            strict_pips[col] += cnt * q
        for col in strict:
            cards_need[col] += q
        for h in hybrid:
            k = "/".join(sorted(h))
            hyb[k] = hyb.get(k, 0) + q
            hyb_sets.add(h)
        if hybrid and not strict:
            hybrid_only += q
    # A hybrid binds as a single colour when the deck has sources for only ONE of its
    # halves (BS13-01) — the same rule `deck.py mana` and `consistency` apply. Without it
    # this panel repeats the blanket "payable with either color" that made deck 14 look
    # fine, and the dashboard becomes the surface that disagrees, which is the failure the
    # note just below records for `#: uncastable-ok:`.
    _src = deckmod.deck_source_profile(cards, by_key, by_name, carddata,
                                       deck_meta=meta)[0]
    # `deckmod.hybrid_binding` — the one per-symbol rule `binding_pips` uses (BS11-61).
    _binds = {"/".join(sorted(h)): deckmod.hybrid_binding(h, _src) for h in hyb_sets
              if deckmod.hybrid_binding(h, _src)}

    # `#: uncastable-ok:` exempts a reanimator's intended-uncastable bombs (F-02), so the
    # dashboard must pass the same exemption the CLI does — otherwise a deck reads BLOCKED
    # here and READY there.
    uncastable, off_ident, _off_ability, _intended = deckmod._castability(
        cards, declared, mana, carddata, deckmod._uncastable_ok(meta))

    tally = deckmod.role_tally(cards, carddata)
    return {
        "types": [{"t": t, "n": types[t]} for t in sorted(types, key=lambda x: -types[x])],
        # a spell you can also play as a land is filed under its spell type above
        "land_note": deckmod.also_land_line(cards, carddata) or "",
        "colors": {c: colors[c] for c in "WUBRGC" if colors.get(c)},
        "curve": {str(b): curve.get(b, 0) for b in range(8)},
        "curve_unknown": curve_unknown,
        "roles": [{"label": l, "n": roles[l]} for l in deckmod.ROLE_ORDER if roles.get(l)],
        # Canonical once-per-card interaction (matches deck.py stats / the triage Int
        # column); the old bucket-sum double-counted a card in >1 interaction role (F7).
        "interaction": tally["interaction"],
        "interaction_also_land": tally["interaction_also_land"],
        "cheaper": cheaper, "gated": gated,
        "mana": {
            "declared": "".join(sorted(declared)),
            "strict": [{"c": c, "pips": strict_pips[c], "cards": cards_need[c]}
                       for c in "WUBRG" if cards_need[c]],
            "hybrids": [{"colors": k, "n": v, "binds": _binds.get(k, "")}
                        for k, v in sorted(hyb.items(), key=lambda kv: -kv[1])],
            "hybrid_only": hybrid_only, "unknown": mana_unknown,
            "uncastable": [{"name": n, "why": w} for n, w in uncastable],
            "off_ident": [{"name": n, "why": w} for n, w in off_ident],
        },
    }


_CRAFT_TOTALS = {}


def craft_rows(d, problems=None):
    """Structured craft picks (unowned, on-color, on-theme) for the interactive
    table — from the SAME suggest_scored() the `deck.py suggest` CLI renders, so
    the dashboard table can't drift from the command.

    Appends a reason to `problems` when the picks could not be COMPUTED, which is what
    makes the failure visible to main()'s aggregate self-check. That check inspected only
    the three `detail` text panels, so a roster-wide `suggest_scored` regression rendered
    every craft table empty, exited 0, and Pages published a page that reads "nothing to
    craft" rather than "the recommender is broken" (broad-scan BS5-05).

    A `no-themes` deck is NOT a problem — a list whose cards carry no synergy tags
    legitimately has nothing to score, and counting it would make the gate fire on data
    rather than on a regression. `no-pool` is, even though INV-03 also covers it: this
    build is the surface where its consequence shows up."""
    try:
        res = deckmod.suggest_scored(d, unowned=True, limit=15)
    except Exception as e:
        eprint(f"WARN: craft picks for deck {d['id']} unavailable ({e})")
        if problems is not None:
            problems.append(f"{d['id']}: {type(e).__name__}: {e}")
        return []
    if not res.get("ok"):
        if res.get("reason") == "no-pool" and problems is not None:
            problems.append(f"{d['id']}: no card-pool.csv to score against")
        return []
    # `back_off` rides along because this table is the page's "spend a wildcard here"
    # surface, and a split / Adventure card's BACK half can need a colour the deck does
    # not have (BS10-08). Measured AT THIS CALLER before wiring, per G-40's rule that
    # reaching a new caller is not free: 7 of 1,680 rendered rows across 7 decks (0.42%)
    # — rare, but each one is a wildcard the page recommends for half a card.
    # How much of the ranking these 15 rows are (BS10-05). The page can only ship a
    # window, and a reader who does not know a window exists reads its absence as
    # absence — measured over 783 applied swaps, the MEDIAN rank of the card actually
    # added is 407, so "not on this table" is very weak evidence of "not worth crafting".
    _CRAFT_TOTALS[d["id"]] = res.get("candidates")
    return [{"name": p["name"], "rarity": p["rarity"], "decks": p["decks"],
             "matches": p["matches"], "back_off": p.get("back_off") or ""}
            for p in res["picks"]]


# A `#: format:` header is free text, and the roster writes it two ways — 107 decks say
# "Standard" and four say "standard". The shelf grouping keys on this string and `FMT_ORDER`
# is title-cased, so a lowercase header matched no entry, sorted to the end and got a SHELF
# OF ITS OWN: decks 44, 44a, 45 and 45a sat in a second "standard" section away from the
# other 107, which is exactly what a user reported seeing.
#
# G-08's rule is the fix and it already existed: every legality and recommender surface
# reads the format through the canonical helper, never the raw string. This is the one
# surface that still read the raw string, so it routes through `normalize_format` too and
# then title-cases for display — `normalize_format` lowercases (it is built for the
# construction-rule sets), and a shelf heading wants "Standard Brawl", not "standard brawl".
# An EMPTY header still yields "", which the template turns into "Unspecified" as before.
def _display_format(raw):
    """The `#: format:` header as ONE canonical display label, via `normalize_format`."""
    return deckmod.normalize_format(raw or "").title()


# The `#: notes:` build log is stored one header line per source line and `parse_deck_file`
# joins them into ONE string with no newlines at all — so the raw value is a 2,793-char
# (deck 41) to 16,540-char (deck 50) wall of text. The roster does not write it that way:
# 59 of the 111 decks with notes structure it with SHOUTED lead-ins ("WHY THE SWAP WORKS
# —", "RECURSION —", "UNGRADED ON PURPOSE"), and that structure is the only paragraphing
# the prose has. Splitting on it is a PRESENTATION concern and lives here rather than in
# `deck.py`, which has no reason to care.
#
# Split in PYTHON, not in the page's JS: the payload then ships an array and there is no
# second copy of this regex to drift from the first — the cross-language bug class
# `tests/test_dashboard_js.py` exists for.
_NOTE_LEAD_RE = re.compile(
    r"(?<=[.!?:;—] )(?=[A-Z][A-Z0-9’'\-]*(?:\s+(?:[A-Z0-9’'\-]{2,}|[A-Z]))+[\s—:,])")


def _notes_paragraphs(meta):
    """The deck's `#: notes:` prose as paragraphs, split on its own shouted lead-ins.

    A sentence boundary is REQUIRED before a lead, so a shout mid-sentence never splits;
    a lead needs TWO shouted tokens, so a lone acronym ("MV 5 is the cap", "WIP.") does
    not either. Measured over the roster: 59 of 111 decks split, p50 2 paragraphs, max 40
    (deck 50) with a 40-char shortest — every one a real section, and the 52 that do not
    split are genuinely written as one block.
    """
    txt = (meta.get("notes") or "").strip()
    if not txt:
        return []
    return [p.strip() for p in _NOTE_LEAD_RE.split(txt) if p.strip()]


def _flex_entries(path):
    """The deck's `#~` block as [{in, out, note}], through `deck.parse_flex` — the one
    parser, never a second reading of the same lines."""
    try:
        return [{"in": (e.get("in") or "").strip(),
                 "out": (e.get("out") or "").strip(),
                 "note": (e.get("note") or "").strip()}
                for e in deckmod.parse_flex(path)]
    except Exception:
        return []


def _git_info(path, windows):
    """The git-derived "recently edited" fields for ONE deck, through the same deck.py
    helpers the CLI uses — only the scheduling around them changed (2026-11-07)."""
    return {"hist": deckmod.deck_git_history(path, limit=6),
            "recent_delta": deckmod.deck_recent_card_delta(path),
            "delta_windows": {k: deckmod.deck_card_delta_since(path, since)
                              for k, since in windows.items()}}


def _prefetch_git(roster, windows, workers=8):
    """{deck path: _git_info(...)} for the whole roster, run on a thread pool.

    Each deck costs ~9 `git` subprocesses, so the roster's ~1,150 calls were ~40 s of a
    serial rebuild spent waiting on git. The calls are independent read-only queries
    whose answers do not depend on order, and the results are keyed by path, so the
    payload is byte-identical to the serial loop; threads, not processes, because the
    time is spent blocked in a child process."""
    from concurrent.futures import ThreadPoolExecutor
    paths = [d["path"] for d in roster]
    with ThreadPoolExecutor(max_workers=workers) as ex:
        return dict(zip(paths, ex.map(lambda p: _git_info(p, windows), paths)))


def collect():
    """Gather the structured dashboard payload from committed data only."""
    _no_network()
    _, rows = load_rows(DEFAULT_CSV)
    by_key, by_name, qty = deckmod.load_collection()
    rarities = deckmod.load_rarities()
    rar_of = lambda name: rarities.get(name.lower(), "?")
    # Big lookup tables loaded ONCE and shared across every deck's viz (each is a
    # multi-MB CSV read), instead of re-reading them per deck.
    carddata = deckmod.load_card_data()
    mana = deckmod.load_mana()
    keywords = deckmod.load_keywords()
    leg = deckmod.load_legalities()
    cmeta = deckmod.load_card_meta()

    # "Since date X" windows for the recently-edited panel — cumulative net card change
    # over the last 7 / 30 days, computed at build time from git (the static page can't
    # run git, so a few windows are precomputed and toggled client-side; the CLI
    # `deck.py history <id> --since <date>` covers arbitrary dates).
    import datetime
    _today = datetime.date.today()
    _win = {"7": (_today - datetime.timedelta(days=7)).isoformat(),
            "30": (_today - datetime.timedelta(days=30)).isoformat()}

    decks, buildable = [], 0
    craft_problems = []          # decks whose craft picks could not be COMPUTED (BS5-05)
    # Roster-wide page, so it shows the ROSTER: a `#: status: example` placeholder is
    # excluded here exactly as it is from `deck.py audit`, whose scorer this shares —
    # otherwise the triage table leads with the same permanent false positives (F-06).
    _roster = list(deckmod.roster_decks())
    _git = _prefetch_git(_roster, _win)
    for d in _roster:
        meta, cards = deckmod.parse_deck_file(d["path"])
        total = sum(q for q, *_ in cards)
        # Counts through the ONE definition (G-70). This was the third surface still
        # re-deriving them after BS4-13 consolidated two, and it keyed the per-name
        # aggregation on the raw DISPLAY name where `deck_requirements` keys lowercase
        # (broad-scan BS5-04). No basics special-case is needed — `deck.owned()` reports
        # a basic as unlimited, which is why `deck_build_gap` does not carry one either.
        missing, short = deckmod.deck_build_gap(cards, qty)
        # The per-card copies-short list has no shared helper (nothing else needs it), but
        # it iterates the SAME canonical requirements, so it cannot disagree with the
        # counts above about what the deck needs.
        shorts = []
        for _nl, n, _s, req in deckmod.deck_requirements(cards):
            have, _found = deckmod.owned(qty, n)
            miss = max(0, req - have)
            if miss > 0:
                shorts.append((n, miss))
        ok = (missing == 0 and short == 0)
        buildable += 1 if ok else 0
        # Emit the BREAKDOWN as data, not just its display string. The roster
        # "Wildcards needed" KPI used to re-parse `wc` with /(\d+)\s*([MRUC])/g, so a
        # formatting change in `deck._wc_str` — a separator, a label, a zero suppressed
        # differently — would silently zero the panel with everything still green. Every
        # other derived number on this page routes through a shared primitive; this was
        # the one read back out of prose (BS4-42).
        wc_by = deckmod._wc_breakdown(shorts, rar_of)
        wc = deckmod._wc_str(wc_by)
        decks.append({
            "id": d["id"],
            "core": d["core"],
            "name": d["name"] or d["id"],
            "archetype": deckmod._deck_identity(meta, width=140),
            "format": _display_format(meta.get("format")),
            # The FULL `#: archetype:` prose. `archetype` above is `_deck_identity`'s
            # one-line card label, truncated at 140 chars — which is 11% of the average
            # deck's synopsis (p50 981 chars, max 5240) and cut 83 of the 109 decks that
            # have one. That truncation happens at BUILD time, so the rest never reached
            # the browser at all and the modal's "…" was the end of the data, not a CSS
            # clamp. Both are kept: the card wants a label, the modal wants the prose.
            "synopsis": (meta.get("archetype") or "").strip(),
            # The `#: notes:` build log — the per-deck reasoning record, 111 decks and
            # 319 KB of prose, which the page carried none of. Paragraphed at build time
            # (see `_notes_paragraphs`) because the stored form has no line breaks.
            "notes": _notes_paragraphs(meta),
            # The `#~` flex block — proposed swaps and craft notes the repo file carries
            # and the page did not surface at ALL. 84 decks have one, 935 entries.
            "flex": _flex_entries(d["path"]),
            "colors": (meta.get("colors") or "").strip().upper(),
            "variant": bool(d["variant"]),
            "total": total,
            "missing": missing,
            "short": short,
            "buildable": ok,
            "wc": wc,
            "wcBy": {r: int(wc_by.get(r, 0)) for r in ("M", "R", "U", "C")},
            "craft": craft_rows(d, craft_problems),
            "craftTotal": _CRAFT_TOTALS.get(d["id"]),
            "viz": deck_viz(meta, cards, carddata, mana, keywords, by_key, by_name),
            "detail": deck_detail(d["id"]),
            # Roster-triage score from the SAME audit_deck() the `deck.py audit` CLI
            # uses (shared scorer, so the dashboard view can't drift from the command).
            "audit": deckmod.audit_deck(d, by_name_qty=qty, carddata=carddata,
                                        mana=mana, leg=leg, cmeta=cmeta),
            # Card multiset for the client-side "stale deck" compare — SAME semantics
            # as `deck.py verify` (deckmod._multiset: keyed by lowercased name,
            # quantities summed, printings/basics fungible), so the browser diff and
            # the CLI can't disagree. Stored as {name_lower: [display, qty]}.
            "cards": {nl: [disp, q] for nl, (disp, q) in deckmod._multiset(cards).items()},
            # "Recently edited" panel — the repo→Arena sync direction (which decks I've
            # changed and need to re-import), the mirror of the paste-based stale-deck
            # compare (Arena→repo). All from git via the SAME helpers deck.py history
            # uses: last_edited + recent commit subjects (the changelog), and the
            # card-level delta of the most recent edit. Empty/None when git history is
            # unavailable (e.g. a shallow CI checkout — pages.yml sets fetch-depth: 0).
            "last_edited": (hist[0]["date"] if (hist := _git[d["path"]]["hist"]) else None),
            "recent_changes": [{"date": h["date"], "subject": h["subject"]} for h in hist[:5]],
            "recent_delta": _git[d["path"]]["recent_delta"],
            # cumulative net change over each window (for the panel's "since" toggle)
            "delta_windows": _git[d["path"]]["delta_windows"],
        })

    # Wishlist wildcard-priority tiers (structured, from the real _rank_scores).
    tiers = {"A": [], "B": [], "C": []}
    rollup = {"A": {}, "B": {}, "C": {}}
    wishlist_error = ""
    try:
        wl = wishlist.load_wishlist()
        for s in (wishlist._rank_scores(wl) if wl else []):
            t = s.get("tier", "C")
            tiers.setdefault(t, []).append(s)
            r = s.get("rarity") or "?"
            rollup.setdefault(t, {})[r] = rollup.setdefault(t, {}).get(r, 0) + 1
    except Exception as e:
        # Carried in the payload (BS11-49): the page HID the whole section on an empty
        # tier set, so a ranking failure read as "you have no wishlist".
        wishlist_error = str(e) or e.__class__.__name__
        eprint(f"WARN: wishlist ranking unavailable ({e})")

    # Rotation exposure — what rotates next and which decks it hits (serialized from
    # deckmod.rotation_sweep; the rollup's sets become counts for JSON). Degrades to
    # available:False when the pool lacks the Released column.
    try:
        rdecks, rrollup, rmeta = deckmod.rotation_sweep("standard", years=3, within=2)
        rotation = {
            "available": bool(rmeta["has_released"]),
            "this_year": rmeta["this_year"], "within": rmeta["within"],
            "by_year": [{"year": y, "slots": rrollup[y]["slots"],
                         "cards": len(rrollup[y]["cards"]), "decks": len(rrollup[y]["decks"])}
                        for y in sorted(rrollup)],
            "by_deck": [{"id": d["id"], "name": d["name"], "n": d["n_slots"], "cards": d["atrisk"]}
                        for d in rdecks if d["n_slots"]],
        }
    except Exception as e:
        rotation = {"available": False, "error": str(e)}

    return {
        "generated": time.strftime("%Y-%m-%d %H:%M"),
        # Content hashes of every input, so `dashboard_staleness` can ask "did a
        # source CHANGE" instead of "is a source newer" — a question a fresh clone
        # can answer and mtime cannot. See `source_fingerprints`.
        "sources": source_fingerprints(),
        # For the match-logging form. `loss_reasons` comes from parse_matches' own
        # LOSS_REASONS rather than a copy, so the page's dropdown cannot drift from the
        # vocabulary the CLI validates against — the K-09 "two models, same question"
        # shape, avoided by having one definition. `archetypes` seeds the opponent
        # datalist from what has already been recorded, so a second device reuses the
        # existing spelling instead of minting `mono-red` beside `Mono Red`.
        "loss_reasons": _loss_reasons(),
        "archetypes": _known_archetypes(),
        "totals": {"printings": len(rows), "decks": len(decks), "buildable": buildable},
        "roster_plan": _capture(deckmod.cmd_wildcards, SimpleNamespace()),
        "decks": decks,
        "wishlist": tiers,
        "wishlist_error": wishlist_error,
        "wishlist_rollup": rollup,
        "rotation": rotation,
        "builds": _builds(),
        # NOT rendered — build-time diagnostics main()'s self-check reads (BS5-05). Kept
        # in the payload rather than in a module global so the check grades the artifact
        # it is about to publish, the way the `[analysis error` scan already does.
        "_craft_problems": craft_problems,
    }


# --------------------------------------------------------------------------- #
# Rendering — a single self-contained page. Data is embedded as JSON and drawn
# client-side. Two DIFFERENT escaping rules apply, and the difference matters:
#   * `el(tag, cls, txt)` and `preOf()` set .textContent — inherently inject-proof.
#   * the ~30 `innerHTML` sites build markup by concatenation, so every interpolated
#     value MUST go through `esc()` (escapes & < > "), including inside a quoted
#     attribute. That is the rule to keep when editing them; this comment used to
#     claim the page was textContent-only, which would have made an unescaped
#     `innerHTML` interpolation look safe (broad-scan F-15).
# "<" in the JSON is escaped so it can't close the <script> block.
# --------------------------------------------------------------------------- #
TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>MTGA Roster Dashboard</title>
<script>
// FIRST-PAINT theme (BS8 P-04): the light theme existed only as a JS-applied attribute set
// after a ~1.9 MB body parsed, so a light-OS visit painted dark and flipped. Same rule as
// restorePrefs(): a stored choice wins, else the OS scheme.
(function(){ try { var p = JSON.parse(localStorage.getItem('mtga-prefs') || '{}') || {};
  var t = p.theme || (window.matchMedia && window.matchMedia('(prefers-color-scheme: light)').matches ? 'light' : 'dark');
  document.documentElement.setAttribute('data-theme', t); } catch (e) {} })();
</script>
<style>
  :root { color-scheme: dark light; }
  :root, [data-theme="dark"] { color-scheme: dark; }
  [data-theme="light"] { color-scheme: light; }
  :root, [data-theme="dark"] {
    --bg:#0a0c0f; --panel:#171b21; --panel2:#12151a; --elev:#141820; --elev2:#101318;
    --ink:#e6e9ef; --ink-bright:#f2f4f8; --ink-soft:#d5dae3; --ink2:#8b93a1; --ink2b:#9aa4b2; --ink3:#6b7480;
    --line:rgba(255,255,255,.07); --line2:rgba(255,255,255,.1); --hair:rgba(255,255,255,.05);
    --fill:rgba(255,255,255,.03); --fill2:rgba(255,255,255,.02);
    --accent:#8f7bf2; --accent-ink:#c9c0ff; --accent-bg:rgba(143,123,242,.16); --accent-line:rgba(143,123,242,.3);
    --header:rgba(10,12,15,.82); --cardsh:rgba(0,0,0,.6);
    --ok:#4bbd83; --warn:#c68b18; --bad:#dd6a4d;
    --code-bg:#0b0e13; --code-ink:#cdd6e4;
  }
  [data-theme="light"] {
    --bg:#eef0f4; --panel:#ffffff; --panel2:#f6f7fa; --elev:#ffffff; --elev2:#f1f3f7;
    --ink:#1b1e25; --ink-bright:#0e1116; --ink-soft:#39414f; --ink2:#5a6472; --ink2b:#48505e; --ink3:#8a93a1;
    --line:rgba(18,24,34,.1); --line2:rgba(18,24,34,.15); --hair:rgba(18,24,34,.07);
    --fill:rgba(18,24,34,.035); --fill2:rgba(18,24,34,.02);
    --accent:#6a57e0; --accent-ink:#5646c4; --accent-bg:rgba(106,87,224,.12); --accent-line:rgba(106,87,224,.32);
    --header:rgba(238,240,244,.85); --cardsh:rgba(30,42,66,.14);
    --ok:#1c9d5f; --warn:#b7770d; --bad:#c9482b;
    --code-bg:#f4f5f8; --code-ink:#2b3240;
  }
  /* Self-hosted-free typography: the design's faces first, system fallbacks so the
     page stays fully offline (no CDN, no committed font bloat). */
  :root {
    --font-display:'Space Grotesk', ui-sans-serif, system-ui, -apple-system, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif;
    --font-body:'Manrope', ui-sans-serif, system-ui, -apple-system, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif;
    --font-mono:'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
    --W:#efe4bf; --U:#5aa9ec; --B:#b9a6d6; --R:#ec7a63; --G:#6cc684; --Cc:#b9c0cc;
    --Wf:#2a2618; --Uf:#06263d; --Bf:#241833; --Rf:#350e08; --Gf:#06280f; --Ccf:#1c2129;
  }
  /* MANA COLOURS IN LIGHT MODE (broad-scan BS6-02). The six above are pastels tuned to
     glow against #0a0c0f, and they live in a bare `:root` with no `[data-theme="light"]`
     twin — but they are used two ways, and only one of them survives the flip. As a PIP
     background they are fine either way (a coloured chip with dark ink). As a BAR FILL
     they sit on `.hbar .track`, which is `--fill2` — and `--fill2` flips to
     rgba(18,24,34,.02) over a white panel, so the deck detail's "Color identity" bars
     (renderStats) and "Strict color requirements" pip bars (renderMana) painted cream on
     near-white: two panels carrying no readable information in light mode.

     This is BS5-10 one file over. build_gallery.py hit the identical bug, fixed it by
     giving the mana tokens mid-tone light values, and wrote the rule down — "a pastel
     fill on a light track is invisible" — and the dashboard sibling was never brought
     along. Same VALUES as the gallery's light block, deliberately, so the two pages
     cannot drift into disagreeing about what white looks like.

     The `-f` ink twins need no override: they are dark inks used only as pip TEXT on
     the coloured chip above, which stays coloured in both schemes. */
  [data-theme="light"] {
    --W:#d9c88a; --U:#5f9fd6; --B:#9a86b4; --R:#d4705c; --G:#63a877; --Cc:#a8adb8;
  }
  * { box-sizing:border-box; }
  body { margin:0; background:var(--bg); color:var(--ink); font-family:var(--font-body);
    -webkit-font-smoothing:antialiased; transition:background .3s,color .3s; }
  a { color:var(--accent); text-decoration:none; }
  a:hover { color:var(--accent-ink); text-decoration:underline; }
  ::selection { background:var(--accent-bg); }
  ::-webkit-scrollbar { height:10px; width:10px; }
  ::-webkit-scrollbar-thumb { background:var(--line2); border-radius:6px; }
  ::-webkit-scrollbar-track { background:transparent; }
  pre { margin:0; }
  h1,h2,h3,h4 { font-family:var(--font-display); }
  .mono { font-family:var(--font-mono); }
  @keyframes auraDrift { 0%{transform:translate(-3%,-2%) scale(1)} 50%{transform:translate(4%,4%) scale(1.1)} 100%{transform:translate(-3%,-2%) scale(1)} }
  @keyframes auraDrift2 { 0%{transform:translate(3%,0) scale(1.05)} 50%{transform:translate(-5%,3%) scale(1)} 100%{transform:translate(3%,0) scale(1.05)} }
  @keyframes auraPulse { 0%,100%{opacity:.75} 50%{opacity:1} }
  @keyframes foilShift { to{background-position:200% 0} }
  @keyframes previewIn { from{opacity:0;transform:scale(.96)} to{opacity:1;transform:none} }
  @keyframes spin { to{transform:rotate(360deg)} }
  @keyframes impactPulse { 0%,100%{box-shadow:0 0 0 1px var(--accent-line),0 0 26px -6px var(--accent-line)} 50%{box-shadow:0 0 0 1px var(--accent),0 0 34px -2px var(--accent-line)} }
  @media (prefers-reduced-motion: reduce) { * { animation-duration:.001ms !important; animation-iteration-count:1 !important; transition-duration:.001ms !important; } }

  /* aura background */
  .aura { position:fixed; inset:0; pointer-events:none; z-index:0; overflow:hidden; }
  .aura b { position:absolute; border-radius:50%; display:block; }
  .aura .a1 { top:-170px; left:16%; width:540px; height:380px; background:radial-gradient(circle,rgba(143,123,242,.26),transparent 68%); filter:blur(52px); animation:auraDrift 15s ease-in-out infinite, auraPulse 7s ease-in-out infinite; }
  .aura .a2 { top:-130px; right:10%; width:440px; height:320px; background:radial-gradient(circle,rgba(90,169,236,.15),transparent 66%); filter:blur(58px); animation:auraDrift2 19s ease-in-out infinite; }
  .aura .a3 { top:-90px; left:52%; width:360px; height:260px; background:radial-gradient(circle,rgba(108,198,132,.09),transparent 64%); filter:blur(60px); animation:auraDrift 23s ease-in-out infinite; }
  [data-theme="light"] .aura { opacity:.6; }

  /* header */
  header { position:sticky; top:0; z-index:10; background:var(--header); backdrop-filter:blur(14px);
    -webkit-backdrop-filter:blur(14px); border-bottom:1px solid var(--line); padding:18px 24px; }
  .hwrap { max-width:1180px; margin:0 auto; display:flex; flex-wrap:wrap; align-items:flex-end; justify-content:space-between; gap:18px; }
  .htitle { display:flex; align-items:center; gap:11px; }
  .hdot { width:9px; height:9px; border-radius:2px; background:var(--accent); box-shadow:0 0 12px 2px var(--accent-line); }
  h1 { margin:0; font-size:23px; font-weight:600; letter-spacing:-.01em; color:var(--ink-bright); text-shadow:0 0 34px var(--accent-bg); }
  h1 .dim { color:var(--ink3); font-weight:500; }
  .hsub { margin-top:6px; color:var(--ink2); font-size:12.5px; }
  .hsub .link { cursor:pointer; color:var(--accent-ink); }
  .kbd { font-family:var(--font-mono); border:1px solid var(--line2); border-radius:5px; padding:1px 6px; font-size:11px; }
  .stalechip { cursor:pointer; font-size:11px; font-weight:600; padding:1px 8px; border-radius:999px;
    background:color-mix(in srgb, var(--warn) 16%, transparent); color:var(--warn);
    border:1px solid color-mix(in srgb, var(--warn) 30%, transparent); }
  .hactions { display:flex; gap:11px; flex-wrap:wrap; align-items:stretch; }
  .iconbtn { align-self:stretch; width:42px; border-radius:12px; border:1px solid var(--line); background:var(--fill);
    color:var(--ink2); font-size:15px; cursor:pointer; transition:all .15s; }
  .iconbtn:hover { color:var(--accent-ink); border-color:var(--accent-line); }
  a.iconbtn { display:inline-flex; align-items:center; justify-content:center; text-decoration:none; }
  .buildgrid { display:grid; grid-template-columns:repeat(auto-fill, minmax(min(100%, 280px), 1fr)); gap:12px; margin-top:10px; }
  .buildcard { display:block; text-decoration:none; color:var(--ink); background:var(--fill); border:1px solid var(--line); border-radius:12px; padding:12px 14px; }
  .buildcard:hover, .buildcard:focus-visible { border-color:var(--accent-line); }
  .buildcard b { display:block; font-family:var(--font-display); font-size:15px; color:var(--ink-bright); }
  .buildcard span { display:block; font-size:12px; color:var(--ink2); margin-top:3px; }
  .kpi { background:var(--fill); border:1px solid var(--line); border-radius:12px; padding:9px 16px; min-width:90px; }
  .kpi.hot { background:var(--accent-bg); border-color:var(--accent-line); box-shadow:0 0 22px -8px var(--accent-line); }
  .kpi .n { font-family:var(--font-display); font-size:24px; font-weight:600; color:var(--ink-bright); line-height:1.1; font-variant-numeric:tabular-nums; }
  .kpi.hot .n { color:var(--accent-ink); }
  .kpi .n small { color:var(--ink2); font-size:16px; }
  .kpi .lbl { font-size:10px; text-transform:uppercase; letter-spacing:.12em; color:var(--ink2); margin-top:3px; }
  .kpi.hot .lbl { color:var(--accent-ink); opacity:.8; }

  main { position:relative; z-index:1; max-width:1180px; margin:0 auto; padding:28px 24px 64px; }
  section { margin-bottom:40px; scroll-margin-top:90px; }
  h2.sec { display:flex; align-items:center; gap:10px; font-size:12px; font-weight:600; text-transform:uppercase;
    letter-spacing:.16em; color:var(--ink2); margin:0 0 16px; padding-bottom:10px; border-bottom:1px solid var(--line); }
  h2.sec .tick { width:14px; height:2px; background:var(--accent); box-shadow:0 0 8px var(--accent); border-radius:2px; }
  .panel { background:linear-gradient(180deg,var(--elev),var(--elev2)); border:1px solid var(--line); border-radius:14px; }
  .ptitle { font-family:var(--font-display); font-size:11px; text-transform:uppercase; letter-spacing:.12em; color:var(--ink2); margin-bottom:13px; }

  /* analytics */
  .analytics { display:flex; gap:16px; flex-wrap:wrap; align-items:stretch; margin-bottom:16px; }
  .ring-card { flex:0 0 auto; display:flex; align-items:center; gap:16px; padding:16px 20px; }
  .ring { width:78px; height:78px; border-radius:50%; display:flex; align-items:center; justify-content:center; box-shadow:0 0 24px -6px var(--accent-line); }
  .ring .hole { width:57px; height:57px; border-radius:50%; background:var(--elev2); display:flex; flex-direction:column; align-items:center; justify-content:center; }
  .ring .rn { font-family:var(--font-display); font-size:18px; font-weight:600; color:var(--ink-bright); line-height:1; }
  .ring .rl { font-size:8px; text-transform:uppercase; letter-spacing:.1em; color:var(--ink2); margin-top:2px; }
  .needs-card { flex:1; min-width:290px; padding:15px 20px 12px; }
  .needbar { display:flex; align-items:center; gap:12px; margin-bottom:10px; }
  .needbar .nl { width:82px; font-size:12px; color:var(--ink-soft); font-family:var(--font-mono); }
  .needbar .nt { flex:1; height:9px; border-radius:6px; background:var(--hair); overflow:hidden; }
  .needbar .nf { height:100%; border-radius:6px; }
  .needbar .nc { width:24px; text-align:right; font-family:var(--font-mono); font-size:12px; color:var(--ink-bright); }
  .distgrid { display:grid; grid-template-columns:repeat(auto-fit,minmax(300px,1fr)); gap:16px; }
  .dist-card { padding:15px 18px; }
  .cbars { display:flex; align-items:flex-end; justify-content:space-around; height:96px; gap:10px; }
  .cbar { flex:1; display:flex; flex-direction:column; align-items:center; gap:6px; height:100%; justify-content:flex-end; }
  .cbar .cn { font-size:11px; font-family:var(--font-mono); color:var(--ink-soft); }
  .cbar .cf { width:100%; max-width:34px; border-radius:5px 5px 0 0; transition:height .4s ease; }
  .cbar .cp { width:16px; height:16px; border-radius:50%; display:inline-flex; align-items:center; justify-content:center; font-size:9px; font-weight:800; border:1px solid rgba(0,0,0,.28); }
  .fbar { display:flex; align-items:center; gap:12px; margin-bottom:10px; }
  .fbar .fl { width:96px; font-size:12px; color:var(--ink-soft); white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
  .fbar .ft { flex:1; height:9px; border-radius:6px; background:var(--hair); overflow:hidden; }
  .fbar .ff { height:100%; border-radius:6px; background:linear-gradient(90deg,#9a86ff,#6a57e0); }
  .fbar .fc { width:24px; text-align:right; font-family:var(--font-mono); font-size:12px; color:var(--ink-bright); }
  .rcurve { display:flex; align-items:flex-end; justify-content:space-around; height:96px; gap:8px; }
  .rcol { flex:1; display:flex; flex-direction:column; align-items:center; gap:6px; height:100%; justify-content:flex-end; }
  .rcol .rn2 { font-size:10px; font-family:var(--font-mono); color:var(--ink2); }
  .rcol .rf { width:100%; border-radius:4px 4px 0 0; background:linear-gradient(180deg,#9a86ff,#6a57e0); box-shadow:0 0 10px -3px var(--accent-line); }
  .rcol .rm { font-size:9.5px; font-family:var(--font-mono); color:var(--ink3); }

  /* controls */
  .controls { display:flex; justify-content:space-between; align-items:center; gap:14px; flex-wrap:wrap; margin-bottom:14px; }
  .ctl-left { display:flex; align-items:center; gap:12px; flex-wrap:wrap; }
  input.filter { padding:9px 13px; border:1px solid var(--line2); border-radius:9px; background:var(--fill2); color:var(--ink); font-size:13px; font-family:inherit; outline:none; }
  input.filter:focus { border-color:var(--accent); box-shadow:0 0 0 3px var(--accent-bg); }
  /* Keyboard focus must be VISIBLE, or making the controls reachable (I-01) just moves
     an invisible cursor around. :focus-visible, not :focus, so a mouse click doesn't
     leave a ring behind. Uses the accent token so it tracks both themes. */
  :focus-visible { outline:2px solid var(--accent); outline-offset:2px; border-radius:4px; }
  [role="button"], [role="tab"], [role="option"] { cursor:pointer; }
  #deckfilter { width:250px; max-width:100%; }
  .colchips { display:flex; gap:5px; }
  .colchip { width:26px; height:26px; border-radius:8px; display:inline-flex; align-items:center; justify-content:center; font-family:var(--font-display); font-size:12px; font-weight:700; cursor:pointer; user-select:none; transition:all .15s; background:var(--fill); color:var(--ink2); border:1px solid var(--line2); }
  .viewbtns { display:flex; gap:6px; }
  .pill, .viewbtn, .simchip { font-family:inherit; font-size:11.5px; font-weight:600; padding:6px 12px; cursor:pointer; user-select:none; transition:all .15s; border:1px solid var(--line2); background:var(--fill2); color:var(--ink2); }
  .pill { border-radius:999px; }
  .viewbtn, .simchip { border-radius:8px; }
  .pill.on, .viewbtn.on, .simchip.on { border-color:var(--accent); background:var(--accent-bg); color:var(--accent-ink); }
  .quickrow { display:flex; align-items:center; gap:14px; flex-wrap:wrap; margin-bottom:16px; }
  .quickrow .pills { display:flex; gap:6px; flex-wrap:wrap; }
  .grow { flex:1; }
  .ghostbtn { font-size:11.5px; font-weight:600; padding:6px 12px; border-radius:8px; cursor:pointer; color:var(--ink2); border:1px solid var(--line2); background:var(--fill2); transition:all .15s; }
  .ghostbtn:hover { color:var(--accent-ink); border-color:var(--accent-line); }
  .impactbanner { display:flex; align-items:center; gap:10px; margin-bottom:14px; padding:9px 14px; border-radius:10px; background:var(--accent-bg); border:1px solid var(--accent-line); font-size:12.5px; color:var(--ink); }
  .impactbanner strong.c { color:var(--accent-ink); }
  .impactbanner .x { cursor:pointer; font-size:12px; font-weight:600; color:var(--accent-ink); }

  /* deck grid */
  .grid { display:grid; grid-template-columns:repeat(auto-fill,minmax(324px,1fr)); gap:14px; align-items:start; }
  .deck { background:linear-gradient(180deg,var(--panel),var(--panel2)); border:1px solid var(--line); border-radius:14px; padding:16px; box-shadow:0 12px 30px -22px var(--cardsh); transition:border-color .15s,transform .15s; }
  .deck:hover { border-color:var(--accent-line); transform:translateY(-2px); }
  .deck.impacted { animation:impactPulse 1.6s ease-in-out infinite; border-color:var(--accent-line); }
  .deck .dtop { display:flex; justify-content:space-between; align-items:flex-start; gap:8px; }
  .deck h3 { margin:0; font-size:15.5px; font-weight:600; color:var(--ink-bright); }
  .deck h3 .id { color:var(--ink3); font-weight:500; font-size:12.5px; }
  .pin { cursor:pointer; color:var(--ink3); margin-right:5px; }
  .pin.on { color:var(--accent-ink); }
  .badges { display:flex; gap:6px; flex-wrap:wrap; justify-content:flex-end; }
  .badge { font-size:11px; font-weight:600; padding:2px 9px; border-radius:999px; white-space:nowrap; }
  /* Status chips: fill AND border derive from the status token, which already flips
     per theme — I-03 moved only the `color:` here, leaving ~14 dark-tuned literal
     rgba fills whose .28-.3 borders fell to roughly 1.3:1 over light mode's white
     panel, so the pills lost their chip shape and read as loose coloured words
     (broad-scan S-9). color-mix keeps both themes on ONE declaration. */
  .b-ok { background:color-mix(in srgb, var(--ok) 14%, transparent); color:var(--ok);
    border:1px solid color-mix(in srgb, var(--ok) 28%, transparent); }
  .b-missing { background:color-mix(in srgb, var(--bad) 16%, transparent); color:var(--bad);
    border:1px solid color-mix(in srgb, var(--bad) 30%, transparent); }
  .b-short { background:color-mix(in srgb, var(--warn) 16%, transparent); color:var(--warn);
    border:1px solid color-mix(in srgb, var(--warn) 30%, transparent); }
  .deck .arch { color:var(--ink2); font-size:12.5px; margin:7px 0 9px; line-height:1.45; min-height:2.6em; }
  .deck .metaline, .modal .metaline { display:flex; gap:9px; align-items:center; flex-wrap:wrap; font-size:11.5px; color:var(--ink2); }
  .vtag { border:1px dashed var(--line2); border-radius:999px; padding:1px 9px; color:var(--ink2b); }
  .pips { display:inline-flex; gap:4px; }
  .pip { width:16px; height:16px; border-radius:50%; display:inline-flex; align-items:center; justify-content:center; font-size:9px; font-weight:800; border:1px solid rgba(0,0,0,.28); }
  .pip.W{background:var(--W);color:var(--Wf)} .pip.U{background:var(--U);color:var(--Uf)} .pip.B{background:var(--B);color:var(--Bf)}
  .pip.R{background:var(--R);color:var(--Rf)} .pip.G{background:var(--G);color:var(--Gf)} .pip.C{background:var(--Cc);color:var(--Ccf)}
  .minirow { display:flex; align-items:flex-end; gap:14px; margin-top:13px; padding:11px 12px; background:var(--fill2); border:1px solid var(--hair); border-radius:10px; }
  .minipie-wrap { display:flex; flex-direction:column; align-items:center; gap:4px; }
  .minipie { width:40px; height:40px; border-radius:50%; display:flex; align-items:center; justify-content:center; box-shadow:0 0 14px -3px var(--cardsh); }
  .minipie .hole { width:23px; height:23px; border-radius:50%; background:var(--panel2); display:flex; align-items:center; justify-content:center; font-family:var(--font-mono); font-size:9.5px; font-weight:800; color:var(--accent-ink); }
  .minicap { font-size:8.5px; text-transform:uppercase; letter-spacing:.1em; color:var(--ink3); }
  .minicurve { flex:1; min-width:0; }
  .minicurve .bars { display:flex; align-items:flex-end; gap:4px; height:36px; }
  .minicurve .bars i { flex:1; background:linear-gradient(180deg,#9a86ff,#6a57e0); border-radius:3px 3px 0 0; min-height:3px; box-shadow:0 0 8px -2px var(--accent-line); }
  .minicurve .lbls { display:flex; gap:4px; margin-top:4px; }
  .minicurve .lbls i { flex:1; text-align:center; font-size:8.5px; color:var(--ink3); font-family:var(--font-mono); font-style:normal; }
  .curvena { flex:1; font-size:11px; color:var(--ink3); font-family:var(--font-mono); }
  .wcline { margin-top:11px; font-family:var(--font-mono); font-size:12px; color:var(--ink2); }
  .wcline b { color:var(--accent-ink); font-weight:600; }
  .drow { display:flex; gap:10px; align-items:center; margin-top:12px; flex-wrap:wrap; }
  .cta { font-family:inherit; font-size:12px; font-weight:600; padding:7px 12px; border-radius:9px; cursor:pointer; color:#fff; background:linear-gradient(180deg,#9a86ff,#7c66f0); border:1px solid rgba(255,255,255,.14); box-shadow:0 0 0 1px var(--accent-line),0 6px 16px -8px var(--accent-line); }
  .cta:hover { filter:brightness(1.08); }
  .expand { cursor:pointer; user-select:none; font-size:12px; font-weight:600; color:var(--accent); }
  .iconlink { cursor:pointer; font-size:13px; color:var(--ink3); padding:2px 4px; }
  .iconlink:hover { color:var(--accent-ink); }
  .detail { margin-top:13px; border-top:1px solid var(--line); padding-top:12px; }
  /* Nested variant decks — a core deck's variants render as a clearly-labelled, always-
     visible strip inside its card (never collapsed away, so they can't be missed), each
     row opening the full variant in the detail modal. Template-only; reads d.core/variant. */
  .variants { margin-top:12px; border-top:1px dashed var(--line2); padding-top:9px; }
  .vhdr { font-size:11px; font-weight:700; text-transform:uppercase; letter-spacing:.05em; color:var(--ink-soft); display:flex; align-items:center; gap:7px; margin-bottom:7px; }
  .vhdr .vn { font-variant-numeric:tabular-nums; background:var(--fill2); border:1px solid var(--line2); border-radius:999px; padding:0 7px; color:var(--ink2); font-weight:600; }
  .vrow { display:flex; align-items:center; gap:8px; width:100%; text-align:left; font-family:inherit; cursor:pointer; padding:7px 9px; margin-left:10px; border:1px solid var(--line); border-left:3px solid var(--accent-line); border-radius:9px; background:var(--fill); color:var(--ink); transition:border-color .15s,background .15s,transform .1s; }
  .vrow + .vrow { margin-top:6px; }
  .vrow:hover { border-color:var(--accent); background:var(--accent-bg); transform:translateX(2px); }
  .vrow.impacted { border-left-color:var(--accent); animation:impactPulse 1.6s ease-in-out infinite; }
  .vrow .vid { font-size:11.5px; font-weight:600; color:var(--ink3); font-variant-numeric:tabular-nums; }
  .vrow .vname { font-size:12.5px; font-weight:600; color:var(--ink-bright); white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
  .vrow .vgrow { flex:1 1 auto; }
  .vrow .badges { justify-content:flex-end; }
  .vrow .vopen { color:var(--ink3); font-size:13px; }
  .vrow:hover .vopen { color:var(--accent-ink); }
  .tabs { display:flex; gap:6px; flex-wrap:wrap; margin-bottom:10px; align-items:center; }
  .tab { font-size:12px; padding:5px 11px; border-radius:8px; cursor:pointer; transition:all .15s; font-family:inherit; border:1px solid var(--line2); background:var(--fill2); color:var(--ink2); }
  .tab.on { border-color:var(--accent); background:var(--accent-bg); color:var(--accent-ink); box-shadow:0 0 14px -3px var(--accent-line); }
  pre.code { background:var(--code-bg); border:1px solid var(--line); color:var(--code-ink); padding:13px; border-radius:10px; font-family:var(--font-mono); font-size:12px; line-height:1.55; overflow-x:auto; white-space:pre; }
  table.dt { width:100%; border-collapse:collapse; font-size:12.5px; }
  table.dt th { text-align:left; padding:6px 8px; border-bottom:1px solid var(--line2); font-weight:600; font-size:10.5px; text-transform:uppercase; letter-spacing:.08em; cursor:pointer; user-select:none; white-space:nowrap; color:var(--ink2); }
  table.dt th.num, table.dt td.num { text-align:right; }
  table.dt th.on { color:var(--accent-ink); }
  table.dt td { padding:6px 8px; border-bottom:1px solid var(--hair); color:var(--ink-soft); }
  table.dt td.re { text-align:right; font-variant-numeric:tabular-nums; color:var(--accent-ink); }
  table.dt td.mt { color:var(--ink2); font-size:11.5px; }
  .hovname { cursor:help; border-bottom:1px dotted var(--line2); }
  .scry { font-size:10px; color:var(--ink3); text-decoration:none; }
  .wcp { font-family:var(--font-mono); font-weight:800; font-size:12.5px; }
  .wcp.Rare{color:#c99b1e} .wcp.Uncommon{color:#8595a8} .wcp.Common{color:#8a94a2}
  .wcp.Mythic { background:linear-gradient(100deg,#f4a03a,#ffe4ab,#f4a03a,#ffca6d); background-size:200% 100%; -webkit-background-clip:text; background-clip:text; -webkit-text-fill-color:transparent; color:transparent; animation:foilShift 2.6s linear infinite; }

  /* compact */
  .compact { background:linear-gradient(180deg,var(--elev),var(--elev2)); border:1px solid var(--line); border-radius:12px; overflow:hidden; }
  table.ct { width:100%; border-collapse:collapse; font-size:13px; }
  table.ct th { text-align:left; padding:9px 12px; border-bottom:1px solid var(--line2); font-weight:600; font-size:10.5px; text-transform:uppercase; letter-spacing:.08em; cursor:pointer; user-select:none; white-space:nowrap; color:var(--ink2); }
  table.ct th.num, table.ct td.num { text-align:right; }
  table.ct th.on { color:var(--accent-ink); }
  table.ct td { padding:9px 12px; border-bottom:1px solid var(--hair); color:var(--ink-soft); }
  table.ct td .id { color:var(--ink3); font-weight:400; font-size:11.5px; }
  table.ct td.wc { font-family:var(--font-mono); font-size:12px; color:var(--accent-ink); }
  .miniimport { font-family:inherit; font-size:12px; font-weight:600; padding:5px 9px; border-radius:8px; cursor:pointer; color:var(--accent-ink); background:var(--accent-bg); border:1px solid var(--accent-line); }
  .emptymsg { color:var(--ink2); font-size:13px; padding:20px 0; }

  /* leverage */
  .levgrid { display:grid; grid-template-columns:repeat(auto-fill,minmax(280px,1fr)); gap:12px; }
  .lev { display:flex; align-items:center; gap:10px; padding:12px 14px; border-radius:12px; cursor:pointer; background:linear-gradient(180deg,var(--panel),var(--panel2)); border:1px solid var(--line); transition:border-color .15s; }
  .lev:hover { border-color:var(--accent-line); }
  .lev.on { border-color:var(--accent); box-shadow:0 0 18px -6px var(--accent-line); }
  .lev .cnt { width:34px; height:34px; flex:0 0 auto; border-radius:9px; display:flex; align-items:center; justify-content:center; font-family:var(--font-display); font-size:15px; font-weight:700; color:var(--accent-ink); background:var(--accent-bg); border:1px solid var(--accent-line); }
  .lev .body { min-width:0; flex:1; }
  .lev .nm { font-size:13.5px; font-weight:600; color:var(--ink-bright); cursor:help; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
  .lev .ds { font-size:11px; color:var(--ink2); margin-top:2px; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
  .sechint { font-size:12.5px; color:var(--ink2); margin-bottom:14px; line-height:1.5; max-width:640px; }

  /* wishlist */
  .wltop { display:flex; align-items:center; gap:12px; flex-wrap:wrap; margin-bottom:16px; }
  #wlfilter { width:340px; max-width:100%; }
  .wlrar { display:flex; gap:6px; flex-wrap:wrap; }
  .rchip { font-family:var(--font-mono); font-size:12px; font-weight:800; min-width:26px; text-align:center; padding:4px 9px; border-radius:8px; border:1px solid var(--line2); background:var(--fill2); color:var(--ink2); cursor:pointer; user-select:none; transition:color .15s,border-color .15s,background .15s; }
  .rchip:hover { border-color:var(--accent-line); color:var(--accent-ink); }
  .rchip.on { background:var(--accent-bg); border-color:var(--accent-line); color:var(--accent-ink); }
  .wltip { font-size:11px; color:var(--ink3); }
  .simbar { display:flex; align-items:center; gap:12px; flex-wrap:wrap; margin-bottom:8px; padding:12px 15px; border-radius:12px; background:linear-gradient(180deg,var(--elev),var(--elev2)); border:1px solid var(--line); }
  .simbar .st { font-family:var(--font-display); font-size:11px; text-transform:uppercase; letter-spacing:.1em; color:var(--ink2); }
  .simbar .sr { font-size:13px; color:var(--ink-soft); }
  .simbar .sr b { font-family:var(--font-display); color:var(--accent-ink); font-size:16px; }
  .simbar .sr .slash { color:var(--ink3); }
  .simdelta { font-weight:700; font-size:12.5px; }
  .simdelta.up { color:var(--ok); } .simdelta.zero { color:var(--ink3); }
  .tierhdr { display:flex; justify-content:space-between; align-items:baseline; margin:18px 0 6px; gap:12px; flex-wrap:wrap; }
  .tierhdr h3 { margin:0; font-size:14px; font-weight:600; color:var(--ink); display:flex; align-items:center; gap:9px; }
  .tierdot { width:8px; height:8px; border-radius:50%; }
  .tierhdr .roll { color:var(--ink2); font-size:11.5px; font-family:var(--font-mono); }
  .wltable { background:linear-gradient(180deg,var(--elev),var(--elev2)); border:1px solid var(--line); border-radius:12px; overflow:hidden; }
  table.wt { width:100%; border-collapse:collapse; font-size:13px; }
  table.wt th { text-align:left; padding:8px 12px; border-bottom:1px solid var(--line2); font-weight:600; font-size:10.5px; text-transform:uppercase; letter-spacing:.08em; cursor:pointer; user-select:none; white-space:nowrap; color:var(--ink2); }
  table.wt th.num, table.wt td.num { text-align:right; }
  table.wt th.on { color:var(--accent-ink); }
  table.wt td { padding:8px 12px; border-bottom:1px solid var(--hair); color:var(--ink-soft); }
  table.wt td.re { text-align:right; font-variant-numeric:tabular-nums; color:var(--accent-ink); }
  table.wt td.tg { color:var(--ink2b); }
  table.wt td.sg { color:var(--ink2); font-size:12px; }
  /* Collection search (sec-coll) */
  .collctl { display:flex; flex-wrap:wrap; gap:10px 14px; align-items:flex-end; margin:10px 0 12px; }
  #collq { width:320px; max-width:100%; }
  .collfield { display:flex; flex-direction:column; gap:4px; font-size:10.5px; font-weight:600; color:var(--ink2); text-transform:uppercase; letter-spacing:.06em; }
  .collfield select, .collfield input { padding:7px 9px; border:1px solid var(--line2); border-radius:8px; background:var(--fill2); color:var(--ink); font-family:inherit; font-size:12.5px; font-weight:500; text-transform:none; letter-spacing:0; }
  .collmv { display:flex; align-items:center; gap:4px; color:var(--ink2); }
  .collmv input { width:62px; }
  #collpips { width:92px; }
  .collcheck { display:flex; align-items:center; gap:6px; font-size:12.5px; color:var(--ink2); padding-bottom:7px; }
  .collctl select:focus-visible, .collctl input:focus-visible { outline:2px solid var(--accent); outline-offset:1px; }
  .collsum { font-size:12.5px; color:var(--ink2); margin:4px 0 10px; }
  .collcost { font-family:var(--font-mono); font-size:11.5px; white-space:nowrap; color:var(--ink2b); }
  .wlname { cursor:pointer; border-bottom:1px dotted var(--line2); }

  /* roster triage (preserved) */
  .auditsummary { display:flex; gap:8px; flex-wrap:wrap; margin:2px 0 12px; }
  .auditsummary .chip { font-size:12px; color:var(--ink2); border:1px solid var(--line2); border-radius:999px; padding:3px 10px; }
  .auditsummary .chip b { color:var(--ink); }
  table.at { width:100%; border-collapse:collapse; font-size:13px; }
  table.at th { text-align:left; padding:7px 10px; border-bottom:1px solid var(--line2); font-weight:600; font-size:10.5px; text-transform:uppercase; letter-spacing:.06em; cursor:pointer; user-select:none; color:var(--ink2); white-space:nowrap; }
  table.at th.num, table.at td.num { text-align:right; }
  table.at th.on { color:var(--accent-ink); }
  table.at td { padding:7px 10px; border-bottom:1px solid var(--hair); color:var(--ink-soft); }
  table.at tbody tr.clk { cursor:pointer; }
  table.at tbody tr.clk:hover td { background:var(--accent-bg); }
  a.goto { color:var(--accent); cursor:pointer; }
  .vpill { font-size:11px; font-weight:700; padding:2px 9px; border-radius:999px; white-space:nowrap; text-transform:uppercase; letter-spacing:.03em; }
  .v-tune { background:color-mix(in srgb, var(--bad) 16%, transparent); color:var(--bad); }
  .v-craft { background:color-mix(in srgb, var(--warn) 16%, transparent); color:var(--warn); }
  .v-review { background:var(--accent-bg); color:var(--accent-ink); } .v-ok { background:color-mix(in srgb, var(--ok) 14%, transparent); color:var(--ok); }
  .tierpill { font-size:11px; font-weight:800; padding:2px 8px; border-radius:6px; min-width:20px; display:inline-block; text-align:center; }
  .t-s { background:color-mix(in srgb, var(--accent) 28%, transparent); color:var(--accent-ink); }
  .t-a { background:color-mix(in srgb, var(--ok) 20%, transparent); color:var(--ok); }
  .t-b { background:color-mix(in srgb, var(--warn) 20%, transparent); color:var(--warn); }
  .t-c { background:color-mix(in srgb, var(--bad) 16%, transparent); color:var(--bad); }
  .t-d { background:var(--line2); color:var(--ink2); }
  .cell-flag { color:var(--bad); font-weight:600; } .cell-ok { color:var(--ink3); } .cell-muted { color:var(--ink3); }
  .why { color:var(--ink2); font-size:11.5px; }
  .auditnote { color:var(--ink2); font-size:12px; margin:10px 0 0; line-height:1.5; }

  /* card finder + stale (preserved) */
  .cardfind-row { border-top:1px solid var(--hair); padding:9px 2px; }
  .cardfind-row:first-child { border-top:none; }
  .cardfind-name { font-weight:600; font-size:14px; color:var(--ink-bright); }
  .cardfind-count { font-weight:400; font-size:12px; color:var(--ink2); margin-left:6px; }
  .cardfind-decks { margin-top:6px; display:flex; flex-wrap:wrap; gap:6px; }
  .deckchip { font-size:12px; padding:3px 9px; border:1px solid var(--line2); border-radius:12px; cursor:pointer; background:var(--fill2); color:var(--ink); }
  .deckchip:hover { border-color:var(--accent); color:var(--accent-ink); }
  .deckchip b { font-variant-numeric:tabular-nums; }
  .staletext { width:100%; min-height:120px; padding:10px 12px; border:1px solid var(--line2); border-radius:9px; background:var(--fill2); color:var(--ink); font-family:var(--font-mono); font-size:12.5px; resize:vertical; }
  .staleactions { margin:10px 0 4px; display:flex; gap:8px; }
  .stalecard { border:1px solid var(--line); border-radius:10px; padding:10px 14px; margin:10px 0; background:linear-gradient(180deg,var(--elev),var(--elev2)); }
  .stalecard h4 { margin:0 0 4px; font-size:14px; color:var(--ink-bright); }
  .stalecard .sub2 { font-size:12px; color:var(--ink2); margin-bottom:6px; }
  .stale-sync { color:var(--ok); font-weight:600; } .stale-drift { color:var(--warn); font-weight:600; } .stale-nomatch { color:var(--bad); font-weight:600; }
  /* recently-edited panel */
  .recdelta { display:flex; flex-wrap:wrap; gap:5px; margin:5px 0 8px; }
  .recdelta span { font-size:11.5px; font-weight:600; padding:1px 8px; border-radius:999px; font-family:var(--font-mono); }
  .radd { color:var(--ok); background:color-mix(in srgb, var(--ok) 12%, transparent); }
  .rrem { color:var(--bad); background:color-mix(in srgb, var(--bad) 12%, transparent); }
  .reclog { margin:2px 0 9px; padding:0; list-style:none; }
  .reclog li { font-size:12px; color:var(--ink2); padding:1px 0; }
  .reclog .recdate { color:var(--ink3); font-family:var(--font-mono); font-size:11px; margin-right:7px; }
  .winseg { display:inline-flex; border:1px solid var(--line2); border-radius:8px; overflow:hidden; margin:0 0 13px; }
  .winseg span { font-size:11px; font-weight:600; padding:4px 11px; cursor:pointer; color:var(--ink2); background:var(--fill2); border-left:1px solid var(--line2); }
  .winseg span:first-child { border-left:0; } .winseg span.on { background:var(--accent-bg); color:var(--accent-ink); }
  /* rotation panel */
  .rotyear { display:flex; flex-wrap:wrap; gap:8px; margin:4px 0 15px; }
  .rotyearchip { border:1px solid var(--line2); border-radius:10px; padding:7px 13px; background:var(--fill2); font-size:12px; color:var(--ink2); }
  .rotyearchip b { font-size:15px; color:var(--ink-bright); font-family:var(--font-mono); margin-right:6px; }
  .rotyearchip.soon { border-color:var(--warn); color:var(--warn); } .rotyearchip.soon b { color:var(--warn); }
  .rotdeck { border:1px solid var(--line); border-radius:10px; padding:8px 14px; margin:8px 0; background:linear-gradient(180deg,var(--elev),var(--elev2)); }
  .rotdeck h4 { margin:0 0 6px; font-size:13.5px; color:var(--ink-bright); }
  .rotcards { display:flex; flex-wrap:wrap; gap:5px; }
  .rotcards span { font-size:11px; font-family:var(--font-mono); color:var(--ink2); background:var(--fill); border-radius:999px; padding:1px 8px; }
  .rotcards span.soon { color:var(--warn); }
  .rotwl { color:var(--warn); font-weight:700; font-size:10.5px; font-family:var(--font-mono); }
  /* format shelves in the deck grid */
  .fmtgroup { font-size:12.5px; font-weight:700; color:var(--ink-soft); text-transform:uppercase; letter-spacing:.06em; margin:20px 0 11px; padding-bottom:6px; border-bottom:1px solid var(--line); display:flex; align-items:center; gap:9px; }
  .fmtgroup:first-child { margin-top:2px; }
  .fmtcount { font-size:11px; font-weight:600; color:var(--ink2); background:var(--fill2); border:1px solid var(--line2); border-radius:999px; padding:1px 8px; letter-spacing:0; text-transform:none; }
  .difflist { font-family:var(--font-mono); font-size:12px; margin:6px 0 0; }
  .diffadd { color:var(--ok); } .diffrem { color:var(--bad); }
  .staletot { font-size:13px; margin:2px 0 10px; }

  /* viz stats/mana (preserved, restyled) */
  .viz { display:flex; flex-direction:column; gap:15px; }
  .vizsec h4 { margin:0 0 7px; font-size:11px; text-transform:uppercase; letter-spacing:.05em; color:var(--ink2); }
  .hbar { display:grid; grid-template-columns:96px 1fr auto; align-items:center; gap:8px; margin:3px 0; font-size:12.5px; }
  .hbar .lbl { color:var(--ink); white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
  .hbar .track { background:var(--fill2); border:1px solid var(--line2); border-radius:5px; height:14px; overflow:hidden; }
  .hbar .fill { height:100%; background:var(--accent); border-radius:4px; min-width:2px; }
  .hbar .val { font-variant-numeric:tabular-nums; color:var(--ink2); min-width:1.6em; text-align:right; }
  .curve { display:flex; align-items:flex-end; gap:6px; height:92px; }
  .curvecol { flex:1; display:flex; flex-direction:column; align-items:center; justify-content:flex-end; height:100%; gap:4px; }
  .curvebar { width:100%; max-width:34px; background:linear-gradient(180deg,#9a86ff,#6a57e0); border-radius:4px 4px 0 0; min-height:2px; }
  .curvecol .cn, .curvecol .cx { font-size:11px; color:var(--ink2); font-variant-numeric:tabular-nums; }
  .fill.W,.pipfill.W{background:var(--W)} .fill.U,.pipfill.U{background:var(--U)} .fill.B,.pipfill.B{background:var(--B)}
  .fill.R,.pipfill.R{background:var(--R)} .fill.G,.pipfill.G{background:var(--G)} .fill.C,.pipfill.C{background:var(--Cc)}
  .flags { display:flex; flex-wrap:wrap; gap:6px; }
  .flag { font-size:11.5px; border:1px solid var(--line2); border-radius:6px; padding:2px 7px; background:var(--fill2); }
  .castlist { font-size:12px; margin:4px 0 0; padding-left:18px; color:var(--ink); }
  .metaline2 { font-size:12px; color:var(--ink2); margin-top:5px; }
  /* The modal's full synopsis. Capped and scrollable rather than truncated: the longest
     is 5240 chars and would push the tabs off-screen, but cutting it is what the user
     was complaining about. */
  .msyn { color:var(--ink2); font-size:12.5px; margin-top:5px; line-height:1.5; max-width:520px;
          max-height:8.5em; overflow-y:auto; white-space:pre-wrap; }
  .flexrow { border:1px solid var(--line); border-radius:10px; padding:10px 12px; margin-bottom:9px; }
  .flexswap { font-size:12.5px; font-weight:600; margin-bottom:5px; }
  .flexin { color:var(--ok); } .flexout { color:var(--bad); }
  .flexnote { font-size:12px; color:var(--ink2); line-height:1.5; white-space:pre-wrap; }
  .notepara { font-size:12.5px; color:var(--ink); line-height:1.6; margin:0 0 11px; max-width:640px; }
  .notepara:last-child { margin-bottom:0; }

  /* palette / modal / preview / toast */
  .overlay { position:fixed; inset:0; z-index:60; background:rgba(6,8,11,.6); backdrop-filter:blur(4px); -webkit-backdrop-filter:blur(4px); display:flex; align-items:flex-start; justify-content:center; }
  .palette { width:min(560px,94vw); background:linear-gradient(180deg,var(--panel),var(--panel2)); border:1px solid var(--accent-line); border-radius:14px; box-shadow:0 30px 80px -20px rgba(0,0,0,.6),0 0 44px -14px var(--accent-line); overflow:hidden; }
  .palette .pin { display:flex; align-items:center; gap:10px; padding:14px 16px; border-bottom:1px solid var(--line); color:var(--ink3); }
  .palette input { flex:1; background:transparent; border:none; outline:none; color:var(--ink); font-size:15px; font-family:inherit; }
  .palette .body { max-height:52vh; overflow-y:auto; padding:6px; }
  .pitem { display:flex; align-items:center; justify-content:space-between; gap:10px; padding:10px 12px; border-radius:9px; cursor:pointer; }
  .pitem.sel { background:var(--accent-bg); }
  .pitem .pt { font-size:13.5px; color:var(--ink); font-weight:500; }
  .pitem .ps { font-size:11px; color:var(--ink2); }
  .pitem .tag { font-size:10px; font-weight:700; padding:2px 8px; border-radius:6px; background:var(--fill); color:var(--ink2); border:1px solid var(--line2); }
  .palette .foot { display:flex; gap:14px; padding:9px 16px; border-top:1px solid var(--line); font-size:10.5px; color:var(--ink3); font-family:var(--font-mono); }
  .modal { width:min(680px,96vw); background:linear-gradient(180deg,var(--panel),var(--panel2)); border:1px solid var(--accent-line); border-radius:16px; box-shadow:0 40px 100px -24px rgba(0,0,0,.7),0 0 50px -16px var(--accent-line); overflow:hidden; margin-bottom:16px; }
  .modal .mhead { display:flex; justify-content:space-between; align-items:flex-start; gap:12px; padding:18px 20px 14px; border-bottom:1px solid var(--line); }
  .modal h3 { margin:0; font-size:19px; font-weight:600; color:var(--ink-bright); }
  .modal h3 .id { color:var(--ink3); font-weight:500; font-size:14px; }
  .modal .mx { cursor:pointer; font-size:18px; color:var(--ink3); line-height:1; padding:2px 4px; }
  .modal .mbody { padding:16px 20px 20px; }
  .preview { position:fixed; width:224px; height:312px; border-radius:14px; box-shadow:0 22px 60px -12px rgba(0,0,0,.7),0 0 0 1px var(--accent-line); z-index:80; pointer-events:none; background:#0b0e13; overflow:hidden; animation:previewIn .12s ease both; }
  .preview img { width:100%; height:100%; object-fit:cover; }
  .preview .spin { position:absolute; inset:0; display:flex; align-items:center; justify-content:center; }
  .preview .spin i { width:26px; height:26px; border-radius:50%; border:3px solid rgba(255,255,255,.15); border-top-color:#9a86ff; animation:spin .8s linear infinite; display:block; }
  .preview .err { position:absolute; inset:0; display:flex; flex-direction:column; gap:6px; align-items:center; justify-content:center; color:#8b93a1; font-size:12px; text-align:center; padding:0 16px; }
  .preview .cap { position:absolute; left:0; right:0; bottom:0; padding:14px 10px 8px; font-size:11px; font-weight:600; color:#fff; text-align:center; background:linear-gradient(0deg,rgba(0,0,0,.82),transparent); text-shadow:0 1px 3px rgba(0,0,0,.8); }
  .toast { position:fixed; left:50%; bottom:28px; transform:translateX(-50%) translateY(16px); background:var(--panel); color:var(--ink); border:1px solid var(--accent-line); box-shadow:0 0 26px -6px var(--accent-line); padding:10px 18px; border-radius:10px; font-size:13px; opacity:0; pointer-events:none; transition:opacity .2s,transform .2s; z-index:70; }
  .toast.show { opacity:1; transform:translateX(-50%) translateY(0); }
  .foot { color:var(--ink3); font-size:11.5px; margin-top:18px; border-top:1px solid var(--line); padding-top:14px; line-height:1.55; }
  .foot code { font-family:var(--font-mono); color:var(--ink2b); }

  /* ── Progressive disclosure: collapsible sections, section nav, capped lists ── */
  h2.sec.clik { cursor:pointer; }
  /* The collapse CONTROL is a real <button> inside the <h2> (BS8 P-07): a heading cannot
     carry aria-expanded, so the state was announced to nobody. Styled to disappear into
     the heading — it inherits every text property and spans the full row. */
  h2.sec .secbtn { all:unset; cursor:pointer; display:flex; align-items:center; gap:inherit;
    width:100%; font:inherit; color:inherit; letter-spacing:inherit; }
  h2.sec .secbtn:focus-visible { outline:2px solid var(--accent); outline-offset:3px; border-radius:4px; }
  h2.sec .caret { margin-left:auto; font-size:11px; color:var(--ink3); font-family:var(--font-mono); font-weight:400; transition:color .15s; }
  h2.sec.clik:hover .caret { color:var(--accent-ink); }
  section.collapsed > *:not(h2.sec) { display:none; }
  section.collapsed h2.sec { margin-bottom:0; border-bottom-color:transparent; }
  /* sticky section-nav strip inside the header */
  /* ---- match logger. Phone-first: the form is a single column under 640px and every
     control clears the 44px touch target, because this is the one panel meant to be
     used one-handed on a couch rather than at a desk.

     COLOURS COME FROM THE SAME TOKENS AS EVERY OTHER PANEL, and this comment used to
     CLAIM that while the block below used three names no theme defines: `--acc`,
     `--dim` and `--fg`, against the design system's `--accent` / `--ink2` / `--ink`
     (broad-scan S2-01). An undefined custom property is invalid at computed-value time,
     so nothing errored and each one failed differently: `.segbtn.on` fed `--acc` to
     `color-mix()`, which made the whole `background` declaration an invalid VALUE — so it
     was dropped and the SELECTED result lost its fill; the four `outline:2px solid` rules
     reading `--acc` fell back to `currentColor` and, being more specific, OVERRODE the
     correct global `:focus-visible` — turning the queue row's ✕ ring red, since the same
     rule sets its colour to `--bad`.

     Note the token names are written BARE here, never as a `var(...)` call: the test
     below scans this file's raw source, so quoting the broken form in prose would
     re-arm the very check that catches it. The light-mode leg of
     Scenario 5 could not cover it because the bug was not a light/dark gap: BOTH themes
     define all 27 tokens, and these three were in neither.

     `tests/test_templates.py::TestGeneratedPagesDefineEveryTokenTheyUse` now fails on a
     `var(--x)` with no `--x:` anywhere in the page. That check is worth having where the
     a11y one G-72 measured as unbuildable is not: "references a variable it never
     defines" has no legitimate form, so it cannot false-positive. ---- */
  .logform { max-width:1180px; margin:10px auto 0; display:grid; gap:10px;
             grid-template-columns:repeat(auto-fit, minmax(210px, 1fr)); }
  .logfield { display:flex; flex-direction:column; gap:5px; min-width:0; }
  .logfield > span { font-size:11px; letter-spacing:.06em; text-transform:uppercase; color:var(--ink2); }
  .logfield select, .logfield input { min-height:44px; padding:8px 10px; font:inherit;
      color:var(--ink); background:var(--panel2, var(--panel)); border:1px solid var(--line);
      border-radius:8px; min-width:0; }
  .logfield select:focus-visible, .logfield input:focus-visible { outline:2px solid var(--accent); outline-offset:1px; }
  .logwide { grid-column:1 / -1; }
  .segbar { display:flex; gap:6px; }
  .segbtn { flex:1; min-height:44px; display:flex; align-items:center; justify-content:center;
      border:1px solid var(--line); border-radius:8px; background:var(--panel2, var(--panel));
      color:var(--ink2); font-weight:600; cursor:pointer; user-select:none; }
  .segbtn.on { color:var(--ink); border-color:var(--accent);
               background:color-mix(in srgb, var(--accent) 18%, transparent); }
  .segbtn:focus-visible { outline:2px solid var(--accent); outline-offset:1px; }
  .logrow { display:flex; align-items:center; gap:8px; padding:7px 10px; border-bottom:1px solid var(--line); font-size:13px; }
  .logrow .lx { margin-left:auto; cursor:pointer; color:var(--ink2); padding:4px 8px; border-radius:6px; }
  .logrow .lx:hover, .logrow .lx:focus-visible { color:var(--bad); outline:2px solid var(--accent); outline-offset:1px; }
  .logw { color:var(--ok); font-weight:700; } .logl { color:var(--bad); font-weight:700; }
  .logd { color:var(--warn); font-weight:700; }
  .logsub { max-width:1180px; margin:22px auto 0; font-size:14px; font-weight:600; color:var(--ink);
            border-top:1px solid var(--line); padding-top:16px; }
  .annocard { max-width:1180px; margin:10px auto 0; border:1px solid var(--line); border-radius:10px;
              padding:10px 12px; background:var(--panel); }
  .annohead { display:flex; align-items:center; gap:8px; flex-wrap:wrap; font-size:13px; margin-bottom:8px; }
  .annohead .mid { color:var(--ink2); font-family:ui-monospace,SFMono-Regular,Menlo,monospace; font-size:11px; }
  .annogrid { display:grid; gap:8px; grid-template-columns:repeat(auto-fit, minmax(190px, 1fr)); }
  @media (max-width:640px){ .annogrid { grid-template-columns:1fr; } }
  .logout { min-height:76px; margin-top:10px; font-family:ui-monospace,SFMono-Regular,Menlo,monospace; font-size:12px; }
  #logqueue:empty + .logout { display:none; }
  @media (max-width:640px){ .logform { grid-template-columns:1fr; } }
  .secnav { max-width:1180px; margin:12px auto 0; display:flex; gap:7px; overflow-x:auto; scrollbar-width:none; padding-bottom:1px; }
  .secnav::-webkit-scrollbar { display:none; }
  .navchip { flex:0 0 auto; font-size:11.5px; font-weight:600; padding:4px 11px; border-radius:999px; border:1px solid var(--line2); background:var(--fill2); color:var(--ink2); cursor:pointer; white-space:nowrap; transition:color .15s,border-color .15s,background .15s,opacity .15s; }
  .navchip:hover { color:var(--accent-ink); border-color:var(--accent-line); }
  .navchip.active { background:var(--accent-bg); border-color:var(--accent-line); color:var(--accent-ink); }
  .navchip.col { opacity:.5; }
  .navchip.col::before { content:'▸ '; color:var(--ink3); }
  /* "show all / show fewer" row inside a capped sortable table */
  tr.morerow td { cursor:pointer; text-align:center; color:var(--accent-ink); font-size:12px; font-weight:600; padding:10px; background:var(--fill2); border-bottom:none; letter-spacing:.02em; }
  tr.morerow td:hover { background:var(--accent-bg); }
  tr.morerow .morebtn { all:unset; display:block; width:100%; cursor:pointer; }
  tr.morerow .morebtn:focus-visible { outline:2px solid var(--accent); outline-offset:2px; }

  /* ── Mobile / narrow viewports ─────────────────────────────────────────────
     Template-only responsive layer (the #data island / pipeline is untouched).
     Two jobs: (1) collapse the multi-column grids to one column and tighten the
     chrome so nothing is cramped, and (2) keep the WIDE data tables scrolling
     INSIDE their own box so the page body never scrolls sideways on a phone. */
  @media (max-width:720px){
    header{ padding:12px 13px; }
    .hwrap{ gap:12px; }
    h1{ font-size:19px; }
    .hsub{ font-size:11.5px; }
    .hactions{ gap:8px; }
    .kpi{ padding:7px 11px; min-width:0; flex:1 1 auto; }
    .kpi .n{ font-size:20px; }
    .kpi .n small{ font-size:13px; }
    main{ padding:20px 13px 52px; }
    section{ margin-bottom:30px; scroll-margin-top:74px; }
    h2.sec{ letter-spacing:.1em; }
    /* one column for every multi-column grid. minmax(0,1fr) — NOT 1fr — so a card
       with a nowrap/ellipsis line can't force its track past the viewport (1fr keeps a
       min-content floor, which blew the leverage cards out to ~2700px). */
    .grid, .distgrid, .levgrid{ grid-template-columns:minmax(0,1fr); }
    /* wide data tables scroll within their own container, NOT the page */
    #audit, .wltable, .compact{ overflow-x:auto; -webkit-overflow-scrolling:touch; }
    table.at, table.wt{ min-width:560px; }
    .modal .mbody{ overflow-x:auto; -webkit-overflow-scrolling:touch; }
    /* filter inputs span the row instead of overflowing it */
    #deckfilter, #wlfilter, #cardfind, #collq{ width:100%; }
    .wltop, .ctl-left{ width:100%; }
  }
  @media (max-width:430px){
    main{ padding:16px 10px 46px; }
    header{ padding:10px; }
    h1{ font-size:17px; }
    h1 .dim{ display:none; }   /* keep the title on one line on the smallest screens */
    .kpi .n{ font-size:18px; }
    .kpi .lbl{ font-size:9px; }
  }
</style>
</head>
<body>
<div class="aura"><b class="a1"></b><b class="a2"></b><b class="a3"></b></div>

<header>
  <div class="hwrap">
    <div>
      <div class="htitle"><span class="hdot"></span>
        <h1>MTG Arena <span class="dim">— Roster Dashboard</span></h1>
      </div>
      <div class="hsub" id="hsub"></div>
    </div>
    <div class="hactions">
      <button class="iconbtn" id="btnsync" title="Sync live from GitHub Pages">⟳</button>
      <button class="iconbtn" id="btnshare" title="Copy shareable link to this view">🔗</button>
      <button class="iconbtn" id="btntheme" title="Toggle light / dark">◐</button>
      <a class="iconbtn" id="btnbuilder" href="builder.html" title="Deck builder — piles of candidate cards beside the decks they are for" aria-label="Deck builder">⚒</a>
      <div class="kpi"><div class="n" id="kpiPrint">0</div><div class="lbl">printings</div></div>
      <div class="kpi"><div class="n" id="kpiDecks">0</div><div class="lbl">decks</div></div>
      <div class="kpi hot"><div class="n" id="kpiBuild">0</div><div class="lbl">buildable now</div></div>
    </div>
  </div>
  <nav class="secnav" id="secnav" aria-label="Jump to section"></nav>
</header>

<main>
  <section style="margin-bottom:20px">
    <div class="analytics">
      <div class="panel ring-card">
        <div class="ring" id="ring"><div class="hole"><span class="rn" id="ringLabel">0%</span><span class="rl">ready</span></div></div>
        <div>
          <div style="font-family:var(--font-display);font-size:14px;color:var(--ink);font-weight:600">Buildable now</div>
          <div style="font-size:12px;color:var(--ink2);margin-top:4px;max-width:168px;line-height:1.45" id="buildSummary"></div>
        </div>
      </div>
      <div class="panel needs-card">
        <div class="ptitle">Wildcards needed · whole roster</div>
        <div id="needbars"></div>
      </div>
    </div>
    <div class="distgrid">
      <div class="panel dist-card"><div class="ptitle">Color identity · decks per color</div><div class="cbars" id="colorDist"></div></div>
      <div class="panel dist-card"><div class="ptitle">Formats</div><div id="formatDist"></div></div>
      <div class="panel dist-card"><div class="ptitle">Mana curve · whole roster</div><div class="rcurve" id="rosterCurve"></div></div>
    </div>
  </section>

  <section id="sec-find">
    <h2 class="sec"><span class="tick"></span>Find a card — which decks run it</h2>
    <input class="filter" id="cardfind" aria-label="Find a card across all decks" style="width:340px;max-width:100%" placeholder="type a card name (incl. variants)…" autocomplete="off" spellcheck="false">
    <div id="cardfindout" style="margin-top:10px"></div>
  </section>

  <section id="sec-coll">
    <h2 class="sec"><span class="tick"></span>Collection search — the cards you own, by mana cost</h2>
    <p class="auditnote">Arena's colour filter answers "has <i>any</i> of these colours", so blue + white also returns every mono-blue and mono-white card. Here the match mode decides: <b>All of</b> (blue + white = cards whose cost has both), <b>Exactly</b> (those colours and no others), <b>Castable within</b> (everything a deck of those colours can cast, colourless included), or <b>Any of</b> (Arena's behaviour). Colours come from the printed <b>mana cost</b> by default — a hybrid {W/U} counts as both — or from colour <b>identity</b>. Searches the owned library (<code>card-library.csv</code>); the data loads the first time you open this section.</p>
    <div class="collctl">
      <input class="filter" id="collq" aria-label="Search your collection by name, type or rules text" placeholder="name, type or rules text… (tag:&lt;name&gt; for a synergy tag)" autocomplete="off" spellcheck="false">
      <div class="colchips" id="collcols" role="group" aria-label="Colours to match"></div>
      <label class="collfield"><span>Match</span><select id="collmode" aria-label="Colour match mode"><option value="all">All of these</option><option value="exact">Exactly these</option><option value="within">Castable within these</option><option value="any">Any of these</option></select></label>
      <label class="collfield"><span>Colours from</span><select id="collbasis" aria-label="Read colours from"><option value="cost">Mana cost</option><option value="id">Colour identity</option></select></label>
      <div class="collfield"><span>Mana value</span><span class="collmv"><input id="collmvmin" type="number" min="0" max="20" inputmode="numeric" placeholder="min" aria-label="Minimum mana value">–<input id="collmvmax" type="number" min="0" max="20" inputmode="numeric" placeholder="max" aria-label="Maximum mana value"></span></div>
      <label class="collfield"><span>Pips, at least</span><input id="collpips" placeholder="e.g. UU" maxlength="12" autocomplete="off" spellcheck="false" aria-label="Minimum coloured pips, for example UU"></label>
      <label class="collfield"><span>Type</span><select id="colltype" aria-label="Card type"></select></label>
      <label class="collfield"><span>Rarity</span><select id="collrar" aria-label="Rarity"></select></label>
      <label class="collfield"><span>Set</span><select id="collset" aria-label="Set"></select></label>
      <label class="collcheck"><input type="checkbox" id="collstd"> Standard-legal only</label>
      <button class="ghostbtn" id="collreset" type="button">Reset</button>
    </div>
    <div class="collsum" id="collsum" role="status" aria-live="polite"></div>
    <div id="collout"></div>
  </section>

  <section id="sec-triage">
    <h2 class="sec"><span class="tick"></span>Roster triage — which decks need a tune</h2>
    <div class="auditsummary" id="auditsummary"></div>
    <div id="audit"></div>
    <p class="auditnote" id="auditnote"></p>
  </section>

  <section id="sec-recent">
    <h2 class="sec"><span class="tick"></span>Recently edited decks — push your repo changes back to Arena</h2>
    <p class="auditnote">The decks you've changed most recently in the repo (from git history), newest first — the <b>repo&nbsp;&rarr;&nbsp;Arena</b> direction. After editing a list here, copy its Arena import block and re-import it in the app so the two stay in sync. The mirror of the stale-deck check below (Arena&nbsp;&rarr;&nbsp;repo). Shows the card-level change of the most recent edit plus the commit changelog.</p>
    <div id="recentout"></div>
  </section>

  <section id="sec-stale">
    <h2 class="sec"><span class="tick"></span>Check for stale decks — paste your Arena export(s)</h2>
    <p class="auditnote" id="stalenote">Paste one deck's Arena export to see if it drifted from the stored list, or paste several <code>Deck</code> blocks at once for a roster staleness report. Each block is auto-matched to its closest stored deck (variants included) — Arena exports don't carry a deck name. Compared by card name + quantity; printings and basic-land art are treated as the same card (same rules as <code>deck.py verify</code>). Nothing is uploaded — the compare runs entirely in your browser.</p>
    <textarea id="staletext" class="staletext" aria-label="Paste an Arena deck export to compare against the stored deck" placeholder="Deck&#10;1 Y'shtola Rhul (FIN) 86&#10;…"></textarea>
    <div class="staleactions"><button class="cta" id="stalego">Compare</button><button class="ghostbtn" id="staleclear">Clear</button></div>
    <div id="staleout"></div>
  </section>

  <section id="sec-log">
    <h2 class="sec"><span class="tick"></span>Log a match — phone-friendly, queues locally</h2>
    <p class="auditnote">Arena's log records the deck you submitted and the raw result, and <b>nothing about what you faced, whether you were on the play, or why you lost</b> — and a phone game never reaches the desktop log at all. Log those here. This page is static, so nothing is uploaded and nothing is written to the repo: matches queue in <b>this browser</b> until you copy them out. Then run <code>parse_matches.py &lt;file&gt; --add --apply</code>, or just paste the block into a session.</p>
    <div class="logform">
      <label class="logfield"><span>Deck</span><select id="logdeck" aria-label="Deck you played"></select></label>
      <div class="logfield"><span>Result</span><div class="segbar" id="logresult" role="group" aria-label="Match result"></div></div>
      <div class="logfield"><span>On the</span><div class="segbar" id="logplay" role="group" aria-label="On the play or the draw"></div></div>
      <label class="logfield"><span>Opponent</span><input id="logopp" list="logopplist" autocomplete="off" placeholder="mono-red" aria-label="Opponent archetype"><datalist id="logopplist"></datalist></label>
      <label class="logfield" id="logwhywrap"><span>Why lost</span><select id="logwhy" aria-label="Reason for the loss"></select></label>
      <label class="logfield logwide"><span>Note</span><input id="lognote" placeholder="optional — kept a greedy 3-lander" aria-label="Free-text note"></label>
    </div>
    <div class="staleactions"><button class="cta" id="logadd">Add match</button><button class="ghostbtn" id="logcopy">Copy all</button><button class="ghostbtn" id="logclear">Clear queue</button></div>
    <div id="logqueue"></div>
    <textarea id="logout" class="staletext logout" readonly aria-label="Queued matches, ready to copy"></textarea>

    <h3 class="logsub">…or annotate matches Arena already logged</h3>
    <p class="auditnote">Paste a <code>Player.log</code> block (the same one <code>make matches</code> extracts) to list its matches and add the parts the log cannot see. These <b>update</b> the rows the log created — they join on Arena's match id, so they can never double-count a match you already ingested. Ingest the log first; annotate after.</p>
    <textarea id="annotext" class="staletext" aria-label="Paste a Player.log block to annotate its matches" placeholder="[UnityCrossThreadLogger]8/20/2026 7:44:21 AM: Match to ABC…: MatchGameRoomStateChangedEvent&#10;{ &quot;timestamp&quot;: …"></textarea>
    <div class="staleactions"><button class="cta" id="annogo">Find matches</button><button class="ghostbtn" id="annocopy">Copy annotations</button><button class="ghostbtn" id="annoclear">Clear</button></div>
    <div id="annoout"></div>
    <textarea id="annoline" class="staletext logout" readonly aria-label="Annotation lines, ready to copy"></textarea>
  </section>

  <section id="sec-builder">
    <h2 class="sec"><span class="tick"></span>Builder — candidate piles beside the decks they are for</h2>
    <p class="auditnote">Each project is a pile of cards graded against one or more decks (<code>builds/&lt;slug&gt;/build.json</code>), published as its own page. Mark adds, cuts and notes there; they stay in that browser, and <b>Copy as text</b> hands them to Claude. Rebuilt from the deck files on every deploy, so the deck figures are current.</p>
    <div id="builderout"></div>
  </section>

  <section id="sec-rotation">
    <h2 class="sec"><span class="tick"></span>Standard rotation — what rotates next, and which decks it hits</h2>
    <p class="auditnote">Cards in your Standard decks whose set is closest to rotating out (release year + ~3). A wildcard on a soon-rotating card won't last — this is <code>deck.py rotation</code> on the dashboard. Timing is a heuristic from set release (the pool keys one printing per card, so a reprint can read early) — verify against the official schedule before disenchanting.</p>
    <div id="rotationout"></div>
  </section>

  <section id="sec-decks">
    <h2 class="sec"><span class="tick"></span>Decks &amp; variants</h2>
    <div class="controls">
      <div class="ctl-left">
        <input class="filter" id="deckfilter" aria-label="Filter decks by id, name, or colors" placeholder="filter by id, name, or colors…">
        <div class="colchips" id="colchips"></div>
      </div>
      <div class="viewbtns">
        <span class="viewbtn on" id="viewGrid">▦ Grid</span>
        <span class="viewbtn" id="viewCompact">≣ Compact</span>
      </div>
    </div>
    <div class="quickrow">
      <div class="pills" id="quickpills"></div>
      <span class="grow"></span>
      <span class="ghostbtn" id="copyall">⧉ Copy all imports</span>
    </div>
    <div id="impactbanner"></div>
    <div id="deckview"></div>
  </section>

  <section id="sec-leverage">
    <h2 class="sec"><span class="tick"></span>Crafting leverage — most-shared cards</h2>
    <div class="sechint">Cards that appear in the most decks' craft lists — one wildcard here advances several decks at once. Click a card to highlight the decks it touches.</div>
    <div id="leverage"></div>
  </section>

  <section id="sec-wishlist">
    <h2 class="sec"><span class="tick"></span>Wildcard priority — wishlist</h2>
    <div class="wltop">
      <input class="filter" id="wlfilter" aria-label="Filter the wishlist by card, target, or signal" placeholder="filter wishlist by card, target, or signal…">
      <div class="wlrar" id="wlrar" aria-label="Filter by wildcard rarity"></div>
      <span class="grow"></span>
      <span class="wltip">tip: click a card to see which decks it unlocks</span>
      <span class="ghostbtn" id="exportwl">⧉ Export wishlist</span>
    </div>
    <div class="simbar">
      <span class="st">Payoff simulator</span>
      <div class="pills" id="simchips" style="display:flex;gap:6px;flex-wrap:wrap"></div>
      <span class="grow"></span>
      <span class="sr">Projected buildable&nbsp; <b id="simBuild">0</b><span class="slash">/<span id="simTotal">0</span></span> <span class="simdelta zero" id="simDelta"></span></span>
    </div>
    <div id="wishlist"></div>
  </section>

  <section id="sec-plan">
    <h2 class="sec"><span class="tick"></span>Craft plan — whole roster</h2>
    <pre class="code" id="plan" style="padding:16px 18px;font-size:12.5px;line-height:1.6"></pre>
  </section>

  <div class="foot" id="foot"></div>
</main>

<div id="overlays"></div>
<div id="preview"></div>
<div class="toast" id="toast" role="status" aria-live="polite"></div>

<script id="data" type="application/json">__DATA__</script>
<script>
"use strict";
// A live sync stashes the fresher payload in sessionStorage and reloads; prefer it
// over the embedded snapshot so the fresher data survives the reload (and a new
// tab/session falls back to the committed embedded data).
const _live = (function(){ try { return sessionStorage.getItem('mtga-live'); } catch(e){ return null; } })();
// Two guards, both bought by BS4-41.
//  (1) The embedded snapshot is the FLOOR. `JSON.parse` on the stored payload used to run
//      unguarded at the top of the script, so a truncated/tampered `mtga-live` (a quota-
//      capped setItem is enough) threw before anything rendered and the page became dead
//      chrome — every panel empty, no error, for the rest of the tab session.
//  (2) Prefer the stored payload only when it is genuinely FRESHER. `syncLive` compares
//      `generated` before STORING, but the loader preferred the stored copy
//      unconditionally, so a locally rebuilt (newer) dashboard.html kept showing the older
//      synced data in any tab that had ever synced.
const D = (function(){
  const embedded = JSON.parse(document.getElementById('data').textContent);
  if (!_live) return embedded;
  let live;
  try { live = JSON.parse(_live); }
  catch (e) {
    try { sessionStorage.removeItem('mtga-live'); } catch (_) {}
    console.warn('mtga: stored live payload was unreadable; using the embedded snapshot.', e);
    return embedded;
  }
  const lt = Date.parse((live.generated||'').replace(' ','T'));
  const et = Date.parse((embedded.generated||'').replace(' ','T'));
  if (isNaN(lt) || (!isNaN(et) && et >= lt)) return embedded;
  return live;
})();
const esc = s => (s==null?'':''+s).replace(/[&<>"]/g, m => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[m]));
const WC = {Mythic:'M',Rare:'R',Uncommon:'U',Common:'C'};
const RANK = {Mythic:3,Rare:2,Uncommon:1,Common:0};
const rankOf = r => (r in RANK ? RANK[r] : -1);
// The colour tokens, not their DARK hex values (BS11-52): these paint inline styles — the
// deck pie, the roster colour bars, an "on" filter chip — so hex literals bypassed the
// light-theme `--W…--Cc` overrides and painted dark pastels on a white panel (the BS6-02
// class, through `style=` instead of a stylesheet).
const COLBG = {W:'var(--W)',U:'var(--U)',B:'var(--B)',R:'var(--R)',G:'var(--G)',C:'var(--Cc)'};
const COLFG = {W:'var(--Wf)',U:'var(--Uf)',B:'var(--Bf)',R:'var(--Rf)',G:'var(--Gf)',C:'var(--Ccf)'};
const LIVE_URL = 'https://robinchoudhuryums.github.io/mtga/';   // Pages serves the dashboard AS index.html
const STALE_DAYS = 7;
const $ = id => document.getElementById(id);
const el = (tag, cls, txt) => { const e = document.createElement(tag); if (cls) e.className = cls; if (txt != null) e.textContent = txt; return e; };
// Keyboard + assistive access for controls built from <span>/<div>/<th>/<h2> (I-01).
// 26 of 34 click handlers sat on non-interactive elements with no role, no tabindex and
// no key handler, so everything below the three text inputs and the header buttons was
// mouse-only: sort headers, section collapse, every filter chip, the detail tabs, the ⤢
// modal opener. Wrapping at CONSTRUCTION rather than rewriting each handler keeps the
// diff small and can't change click behaviour — the key handler just calls node.click(),
// so whatever onclick is assigned afterwards runs unchanged.
//
// Deliberately NOT applied to the modal/palette BACKDROP or the stopPropagation guards:
// a backdrop is not a control (Escape closes both, and the close ✕ is focusable), and
// giving it role="button" would announce a control that isn't one.
function a11y(node, opts){
  const o = opts || {};
  // role:null means KEEP the element's native role. The unconditional 'button'
  // default erased load-bearing semantics wherever a11y() touched a semantic
  // element: role="button" on the nine <h2> section headers removed every heading
  // from the accessibility tree (heading-jump navigation — NVDA/JAWS H, the
  // VoiceOver rotor — found nothing on a ~2000-line page), and on the sort <th>s it
  // replaced columnheader, which both broke cell-by-cell table navigation and made
  // aria-sort invalid, silently undoing the S3 fix that re-applies it every redraw
  // (broad-scan BS2-16). Interactive-but-semantic elements keep their role and gain
  // focus/keys/state attributes instead.
  if (o.role !== null) node.setAttribute('role', o.role || 'button');
  // `native:true` = a real <button>: it is focusable and answers Enter/Space by itself,
  // and binding the synthetic click here would fire the toggle TWICE (BS8 P-07).
  if (!o.native) node.tabIndex = 0;
  if (o.label) node.setAttribute('aria-label', o.label);
  if (o.pressed != null) node.setAttribute('aria-pressed', String(!!o.pressed));
  if (o.expanded != null) node.setAttribute('aria-expanded', String(!!o.expanded));
  if (o.selected != null) node.setAttribute('aria-selected', String(!!o.selected));
  if (!o.native) node.addEventListener('keydown', e => {
    // Only the node's OWN keystrokes (BS11-47): keydown bubbles, so Enter on a focusable
    // child — the ↗ Scryfall link inside a leverage card — toggled the card instead of
    // following the link.
    if (e.target !== node) return;
    // Space scrolls the page by default, so both keys need preventDefault. Enter and
    // Space are what a real <button> responds to.
    if (e.key === 'Enter' || e.key === ' ' || e.key === 'Spacebar'){
      e.preventDefault();
      node.click();
    }
  });
  return node;
}
const preOf = txt => { const p = el('pre','code'); p.textContent = txt; return p; };
const scryUrl = name => 'https://scryfall.com/search?q=' + encodeURIComponent('!"' + (name||'').split('//')[0].trim() + '"');

// ---------- prefs + deep-link ----------
const STATE = { theme:'dark', viewMode:'grid', quickFilter:'all', activeColors:{}, open:{}, pinned:{},
  deckFilter:'', wlFilter:'', wlRarity:{}, simMode:'off', impactCard:'', modalDeck:'', paletteOpen:false, paletteQuery:'', paletteIndex:0, gPrefix:false, col:null };
function parseHash(){
  const raw = (location.hash||'').replace(/^#/,''); if (!raw) return {};
  if (raw.startsWith('deck-')) return {d:raw.slice(5)};
  const o = {}; raw.split('&').forEach(kv => { const [k,v] = kv.split('='); if (k) o[k] = decodeURIComponent(v||''); }); return o;
}
function restorePrefs(){
  let p = {}; try { p = JSON.parse(localStorage.getItem('mtga-prefs')||'{}')||{}; } catch(e){}
  // Follow the OS on a FIRST visit, like the three editor pages have since S-8; a
  // stored choice still wins. A light-OS user previously got dark until they found
  // the toggle, and the two surfaces of one tool disagreed about the default.
  STATE.theme = p.theme || (window.matchMedia
    && window.matchMedia('(prefers-color-scheme: light)').matches ? 'light' : 'dark');
  STATE.viewMode = p.viewMode || 'grid'; STATE.quickFilter = p.quickFilter || 'all';
  // STATE.open is deliberately NOT restored from localStorage. It used to be, so an
  // analysis panel you expanded once stayed expanded on every later visit with nothing
  // on screen to explain why — the URL looked clean because the hash is the OTHER half
  // of this. A disclosure you clicked to read something is transient; the theme, view
  // mode, colour chips and pinned decks below are preferences you deliberately set.
  // The HASH path still opens decks (see `h.d` further down) so a deep link and the 🔗
  // share button keep working, and that route is VISIBLE in the address bar.
  STATE.activeColors = p.activeColors || {}; STATE.open = {}; STATE.pinned = p.pinned || {};
  STATE.secCollapsed = p.secCollapsed || {}; STATE.wlRarity = p.wlRarity || {};
  const h = parseHash();
  if (h.v) STATE.viewMode = h.v;
  if (h.f) STATE.quickFilter = h.f;
  if (h.q != null) STATE.deckFilter = h.q;
  if (h.c != null) { STATE.activeColors = {}; [...h.c].forEach(c => { if ('WUBRG'.includes(c)) STATE.activeColors[c] = true; }); }
  if (h.d) { h.d.split(',').forEach(id => { if (id) STATE.open[id] = true; }); STATE._jump = h.d.split(',')[0]; }
  // A shared Collection search (`k=` holds its non-default filters as JSON). Stored RAW
  // here — the defaults it merges over are defined further down the script.
  if (h.k) { try { const k = JSON.parse(h.k); if (k && typeof k === 'object') { STATE.col = k; STATE._collOpen = true; } } catch(e){} }
  document.documentElement.setAttribute('data-theme', STATE.theme);
}
// `includeOpen` is false for the ADDRESS BAR and true for the 🔗 share button, and the
// split is the point. Expanding an analysis panel used to rewrite the URL with `d=<id>`,
// so a plain refresh re-opened it — the visible half of the same complaint the
// localStorage restore caused invisibly. A disclosure you clicked to read something is
// not part of "the view you are on"; it IS part of a link you deliberately hand someone,
// which is why the share button still captures it and an inbound `#d=` still opens it.
function buildHash(includeOpen){
  const p = [];
  if (STATE.viewMode !== 'grid') p.push('v=' + STATE.viewMode);
  if (STATE.quickFilter !== 'all') p.push('f=' + STATE.quickFilter);
  if (STATE.deckFilter) p.push('q=' + encodeURIComponent(STATE.deckFilter));
  const cols = ['W','U','B','R','G'].filter(c => STATE.activeColors[c]).join('');
  if (cols) p.push('c=' + cols);
  const open = includeOpen ? Object.keys(STATE.open).filter(k => STATE.open[k]) : [];
  if (STATE.col){
    // Only the NON-default Collection filters, so an untouched section adds nothing to
    // the URL and a shared search stays short.
    const nd = {};
    Object.keys(STATE.col).forEach(k => { const v = STATE.col[k];
      if (v === '' || v === false || v == null || (k === 'mode' && v === 'all') || (k === 'basis' && v === 'cost')) return;
      nd[k] = v; });
    if (Object.keys(nd).length) p.push('k=' + encodeURIComponent(JSON.stringify(nd)));
  }
  if (open.length) p.push('d=' + open.join(','));
  return p.length ? '#' + p.join('&') : ' ';
}
function persist(){
  try { history.replaceState(null,'',buildHash(false)); } catch(e){}
  try { localStorage.setItem('mtga-prefs', JSON.stringify({theme:STATE.theme, viewMode:STATE.viewMode, quickFilter:STATE.quickFilter, activeColors:STATE.activeColors, pinned:STATE.pinned, secCollapsed:STATE.secCollapsed, wlRarity:STATE.wlRarity})); } catch(e){}
}
// Restore prefs + deep-link BEFORE anything renders, so control highlights (color
// chips, quick pills, view toggle) and the deck/wishlist views all reflect saved state.
restorePrefs();
document.documentElement.setAttribute('data-theme', STATE.theme);

// ---------- toast + clipboard ----------
const toastEl = $('toast'); let toastT;
function toast(msg){ toastEl.textContent = msg; toastEl.classList.add('show'); clearTimeout(toastT); toastT = setTimeout(() => toastEl.classList.remove('show'), 1700); }
function writeClip(text, done){
  if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(text).then(done).catch(() => fallbackCopy(text, done));
  else fallbackCopy(text, done);
}
function fallbackCopy(text, done){
  const ta = el('textarea'); ta.value = text; ta.style.position = 'fixed'; ta.style.opacity = '0';
  document.body.appendChild(ta); ta.select();
  // execCommand REPORTS failure by returning false — it throws only in some engines —
  // so ignoring the return toasted "copied" over an empty clipboard on file:// and iOS
  // (BS11-46). Only a true return is a copy.
  let ok = false;
  try { ok = document.execCommand('copy'); } catch(e){ ok = false; }
  if (ok) done(); else toast('Copy failed — this browser blocked clipboard access here');
  document.body.removeChild(ta);
}

// ---------- derived per-deck ----------
function colorCount(colors){ return [...(colors||'')].filter(c => 'WUBRG'.includes(c)).length; }
function pieFor(colors){
  const cols = [...(colors||'')].filter(c => 'WUBRG'.includes(c));
  if (!cols.length) return 'conic-gradient(var(--Cc) 0% 100%)';
  if (cols.length === 1) return 'conic-gradient(' + COLBG[cols[0]] + ' 0% 100%)';
  const seg = 100/cols.length; let acc = 0; const stops = [];
  cols.forEach(c => { stops.push(COLBG[c] + ' ' + acc + '% ' + (acc+seg) + '%'); acc += seg; });
  return 'conic-gradient(' + stops.join(',') + ')';
}
// Curve buckets from the STRUCTURED viz.curve, not text-parsed: MV 1..6+, plus an MV-0
// bucket when anything costs 0. `Math.max(1, mv)` folded MV 0 into the "1" bar, so the
// mini and roster curves disagreed with the Stats tab, which splits them (P-10, BS11-51).
// The 0 bar is shown only when non-empty, so most decks keep the six-bar shape.
function curveBuckets(curves){
  const b = [0,0,0,0,0,0,0];
  curves.forEach(cv => { for (let mv = 0; mv <= 7; mv++){ b[Math.min(6, mv)] += cv[String(mv)] || 0; } });
  const labels = ['0','1','2','3','4','5','6+'];
  return b[0] ? {b, labels} : {b: b.slice(1), labels: labels.slice(1)};
}
function miniCurve(viz){
  if (!viz || !viz.curve) return null;
  const {b, labels} = curveBuckets([viz.curve]);
  if (!b.some(x => x)) return null;
  const max = Math.max(...b, 1);
  return b.map((c,i) => ({mv:labels[i], count:c, h:Math.round(c/max*100) + '%', title:'MV ' + labels[i] + ' · ' + c + ' cards'}));
}
D.decks.forEach(d => { d._cc = colorCount(d.colors); d._pie = pieFor(d.colors); d._curve = miniCurve(d.viz); });

// ---------- header + KPIs ----------
$('hsub').innerHTML = 'Read-only snapshot · generated ' + esc(D.generated) +
  ' · numbers match <code>deck.py</code> · <span class="link" id="palettehint">press <span class="kbd">⌘K</span> to search</span>';
const t = D.totals;
$('kpiPrint').textContent = t.printings;
$('kpiDecks').textContent = t.decks;
$('kpiBuild').innerHTML = t.buildable + '<small>/' + t.decks + '</small>';
$('simTotal').textContent = t.decks;
(function(){
  const pct = t.decks ? Math.round(100 * t.buildable / t.decks) : 0;
  $('ring').style.background = 'conic-gradient(var(--accent) ' + pct + '%, var(--line2) 0)';
  $('ringLabel').textContent = pct + '%';
  $('buildSummary').textContent = t.buildable + ' of ' + t.decks + ' decks are fully owned and ready to play right now.';
})();
$('plan').textContent = D.roster_plan || '(no craft plan)';

// ---------- analytics: needs / color / format / roster curve ----------
(function(){
  const N = {M:0,R:0,U:0,C:0};
  // Structured counts from the island (BS4-42) — never re-parsed from `d.wc`, which is
  // a DISPLAY string owned by deck._wc_str. Falls back to the old parse for a stale
  // sessionStorage payload built before `wcBy` existed.
  D.decks.forEach(d => {
    if (d.wcBy) { ['M','R','U','C'].forEach(r => { N[r] += (d.wcBy[r] || 0); }); return; }
    const re = /(\d+)\s*([MRUC])/g; let m; while ((m = re.exec(d.wc||''))) N[m[2]] += +m[1];
  });
  const order = [['M','Mythic'],['R','Rare'],['U','Uncommon'],['C','Common']];
  const max = Math.max(1, ...order.map(o => N[o[0]]));
  const grad = {M:'linear-gradient(90deg,#f4a03a,#ffca6d)', R:'linear-gradient(90deg,#caa63a,#e6c866)', U:'linear-gradient(90deg,#7f8ba0,#9aa4b2)', C:'linear-gradient(90deg,#6b7480,#8a94a2)'};
  const wrap = $('needbars');
  order.forEach(([k,lab]) => {
    const row = el('div','needbar');
    row.innerHTML = '<span class="nl">' + lab + '</span><div class="nt"><div class="nf" style="width:' + Math.round(100*N[k]/max) + '%;background:' + grad[k] + '"></div></div><span class="nc">' + N[k] + '</span>';
    wrap.appendChild(row);
  });
})();
(function(){
  const counts = {W:0,U:0,B:0,R:0,G:0};
  D.decks.forEach(d => [...(d.colors||'')].forEach(c => { if (c in counts) counts[c]++; }));
  const max = Math.max(1, ...Object.values(counts));
  const wrap = $('colorDist');
  ['W','U','B','R','G'].forEach(c => {
    const col = el('div','cbar');
    col.innerHTML = '<span class="cn">' + counts[c] + '</span>'
      + '<div class="cf" style="height:' + Math.round(100*counts[c]/max) + '%;background:' + COLBG[c] + ';box-shadow:0 0 12px -3px ' + COLBG[c] + '"></div>'
      + '<span class="cp" style="background:' + COLBG[c] + ';color:' + COLFG[c] + '">' + c + '</span>';
    wrap.appendChild(col);
  });
})();
(function(){
  const fmt = {};
  D.decks.forEach(d => { const f = (d.format||'—').trim() || '—'; fmt[f] = (fmt[f]||0) + 1; });
  const rows = Object.entries(fmt).sort((a,b) => b[1]-a[1]);
  const max = Math.max(1, ...rows.map(r => r[1]));
  const wrap = $('formatDist');
  rows.forEach(([label,n]) => {
    const row = el('div','fbar');
    row.innerHTML = '<span class="fl">' + esc(label) + '</span><div class="ft"><div class="ff" style="width:' + Math.round(100*n/max) + '%"></div></div><span class="fc">' + n + '</span>';
    wrap.appendChild(row);
  });
})();
(function(){
  const {b, labels} = curveBuckets(D.decks.filter(d => d.viz && d.viz.curve).map(d => d.viz.curve));
  const max = Math.max(1, ...b); const wrap = $('rosterCurve');
  b.forEach((c,i) => {
    const col = el('div','rcol');
    col.innerHTML = '<span class="rn2">' + c + '</span><div class="rf" title="MV ' + labels[i] + ' · ' + c + ' cards" style="height:' + Math.round(100*c/max) + '%"></div><span class="rm">' + labels[i] + '</span>';
    wrap.appendChild(col);
  });
})();

// ---------- Scryfall hover preview (non-blocking) ----------
const imgCache = {};
const previewBox = $('preview');
let previewOn = false;
function cardDeckCount(name){ return D.decks.filter(d => (d.craft||[]).some(c => c.name === name)).length; }
function showPreview(name, x, y){
  const front = (name||'').split('//')[0].trim(); if (!front) return;
  previewOn = true;
  const src = 'https://api.scryfall.com/cards/named?fuzzy=' + encodeURIComponent(front) + '&format=image&version=normal';
  const n = cardDeckCount(name);
  const cap = n ? name + ' · in ' + n + ' deck' + (n===1?'':'s') : name;
  previewBox.className = 'preview'; previewBox.style.display = 'block';
  previewBox.innerHTML = '<div class="spin"><i></i></div><div class="cap">' + esc(cap) + '</div>';
  positionPreview(x, y);
  const img = new Image();
  img.onload = () => { if (!previewOn) return; imgCache[src] = 'ok'; previewBox.innerHTML = ''; previewBox.appendChild(img); const cp = el('div','cap'); cp.textContent = cap; previewBox.appendChild(cp); };
  img.onerror = () => { if (!previewOn) return; imgCache[src] = 'err'; previewBox.innerHTML = '<div class="err"><span style="font-size:20px">🂠</span>No card image found</div><div class="cap">' + esc(cap) + '</div>'; };
  img.src = src; img.alt = 'card preview';
}
function positionPreview(x, y){
  const w = 224, h = 312, pad = 18;
  let left = x + pad; if (left + w > window.innerWidth - 8) left = x - w - pad;
  let top = Math.max(8, Math.min(y - h/2, window.innerHeight - h - 8));
  previewBox.style.left = left + 'px'; previewBox.style.top = top + 'px';
}
function hidePreview(){ previewOn = false; previewBox.style.display = 'none'; previewBox.innerHTML = ''; }
// Complete the tabs pattern the per-tab a11y() calls start (Batch E / S-2):
// role="tab" outside a tablist is invalid ARIA — "the container role is what makes
// the individual roles mean anything", the exact rule tests/test_templates.py pins
// for the EDITOR's strip, whose comment claims it mirrors this file. It didn't:
// this side had neither the container role, a tabpanel, nor aria-controls, so a
// screen reader announced "Craft, tab" with no group, no "2 of 5", and no
// relationship to the content below. Also installs Left/Right arrow navigation and
// keeps aria-selected live across clicks (the strips don't rebuild on switch).
function tablist(strip, panel, label, pid){
  strip.setAttribute('role','tablist');
  strip.setAttribute('aria-label', label);
  panel.id = pid; panel.setAttribute('role','tabpanel');
  [...strip.children].forEach(t => t.setAttribute('aria-controls', pid));
  strip.addEventListener('click', () => [...strip.children].forEach(t =>
    t.setAttribute('aria-selected', String(t.classList.contains('on')))));
  strip.addEventListener('keydown', e => {
    if (e.key !== 'ArrowRight' && e.key !== 'ArrowLeft') return;
    const ts = [...strip.children]; const i = ts.indexOf(document.activeElement);
    if (i < 0) return;
    e.preventDefault();
    const n = ts[(i + (e.key === 'ArrowRight' ? 1 : ts.length - 1)) % ts.length];
    n.focus(); n.click();
  });
}

function attachHover(node, name, focusHost){
  node.addEventListener('mouseenter', e => showPreview(name, e.clientX, e.clientY));
  node.addEventListener('mousemove', e => { if (previewOn) positionPreview(e.clientX, e.clientY); });
  node.addEventListener('mouseleave', hidePreview);
  // Keyboard parity (Batch E / S-7): I-01 made these nodes focusable and announced,
  // but the card image — the EVIDENCE for a craft decision (G-52 in interface form)
  // — only appeared on mouse hover. Mirror it on focus/blur, positioned from the
  // focused element's own box since there is no cursor.
  //
  // THE FIX ONLY EVER REACHED ONE OF ITS THREE CALL SITES (broad-scan BS6-03). `focus`
  // does not fire on a non-focusable element and does not bubble, and two of the three
  // nodes handed to this function are bare <span>s: `craftNameCell`'s `.hovname` in the
  // roster craft table, and the `.nm` in the "cards that advance the most decks" grid.
  // Only the wishlist site passes an a11y'd node, so the S-7 guarantee held there and
  // silently did not elsewhere — and Scenario 7 walks exactly that one, so the check
  // passed while two thirds of the feature was inert. This is G-40's shape in the
  // interface layer: a working primitive nobody asked.
  //
  // So the focus host is explicit. By default it is the node itself, MADE focusable —
  // which is what a bare span needs. A call site whose node already sits inside a
  // focusable control passes that control instead, so no nested tab stop is created
  // inside a role="button" (the leverage card, where the whole card is the control).
  const host = focusHost || node;
  if (host === node && !node.hasAttribute('tabindex')){
    node.tabIndex = 0;
    if (!node.hasAttribute('aria-label')) node.setAttribute('aria-label', name + ' — show card image');
  }
  host.addEventListener('focus', () => {
    const r = host.getBoundingClientRect();
    showPreview(name, r.right, r.top + r.height / 2);
  });
  host.addEventListener('blur', hidePreview);
}

// ---------- generic sortable table ----------
// opts.limit (optional): show only the first N rows (after sorting) with a "show all"
// toggle row — the progressive-disclosure cap for long lists (wishlist / triage).
function sortableTable(cls, cols, rows, sortState, onRowExtra, opts){
  opts = opts || {};
  const tbl = el('table', cls);
  const thead = el('thead'), htr = el('tr');
  cols.forEach(c => {
    const th = a11y(el('th', (c.num?'num':'') + (sortState.key===c.key?' on':''), ''),
                    {label:'Sort by ' + c.label, role:null});   // keep columnheader — aria-sort lives there
    if (sortState.key===c.key) th.setAttribute('aria-sort', sortState.dir>0?'ascending':'descending');
    th.textContent = c.label + (sortState.key===c.key ? (sortState.dir>0?' ▲':' ▼') : '');
    th.onclick = () => { if (sortState.key===c.key) sortState.dir = -sortState.dir; else { sortState.key = c.key; sortState.dir = c.num?-1:1; } redraw(); };
    htr.appendChild(th);
  });
  thead.appendChild(htr); tbl.appendChild(thead);
  const tb = el('tbody'); tbl.appendChild(tb);
  function redraw(){
    let rs = rows.slice();
    if (sortState.key){ const {key,dir} = sortState; rs.sort((a,b) => { const va=a[key], vb=b[key]; const cmp = (typeof va==='number'&&typeof vb==='number') ? va-vb : (''+va).localeCompare(''+vb); return cmp*dir; }); }
    const capped = opts.limit && !opts._exp && rs.length > opts.limit;
    const shown = capped ? rs.slice(0, opts.limit) : rs;
    tb.innerHTML = '';
    shown.forEach(r => {
      const tr = el('tr');
      cols.forEach(c => { const td = el('td', (c.num?'num ':'') + (c.cls||'')); if (c.node) td.appendChild(c.node(r)); else if (c.html) td.innerHTML = c.html(r); else td.textContent = c.get(r); tr.appendChild(td); });
      if (onRowExtra) onRowExtra(tr, r);
      tb.appendChild(tr);
    });
    // progressive-disclosure toggle row (only when the list is longer than the cap)
    if (opts.limit && rs.length > opts.limit){
      // A real <button> INSIDE the cell (BS11-53): the cell itself was a focusable <td>
      // with no role and no expanded state, so it announced as a table cell. role=button
      // on the <td> would break the row's structure — the P-07 shape (control inside the
      // structural element, not the element turned into a control).
      const tr = el('tr','morerow'); const td = el('td'); td.colSpan = cols.length;
      const b = el('button','morebtn', opts._exp ? ('▴ show top ' + opts.limit) : ('▾ show all ' + rs.length + '  (+' + (rs.length - opts.limit) + ')'));
      b.type = 'button'; b.setAttribute('aria-expanded', String(!!opts._exp));
      td.onclick = () => { opts._exp = !opts._exp; redraw(); const nb = tb.querySelector('tr.morerow button'); if (nb) nb.focus(); };
      td.appendChild(b); tr.appendChild(td); tb.appendChild(tr);
    }
    // rebuild header arrows — and aria-sort, which was set only at construction, so
    // after any sort click a screen reader heard the ORIGINAL sort state (S3).
    [...htr.children].forEach((th,i) => { const c = cols[i]; th.className = (c.num?'num':'') + (sortState.key===c.key?' on':''); th.textContent = c.label + (sortState.key===c.key ? (sortState.dir>0?' ▲':' ▼') : '');
      if (sortState.key===c.key) th.setAttribute('aria-sort', sortState.dir>0?'ascending':'descending');
      else th.removeAttribute('aria-sort'); });
  }
  redraw();
  return tbl;
}
function wcPill(rarity){ const s = el('span','wcp ' + rarity); s.textContent = WC[rarity]||'?'; return s; }
function craftNameCell(r){
  const td = el('span');
  const nm = el('span','hovname', r.name); attachHover(nm, r.name); td.appendChild(nm);
  td.appendChild(document.createTextNode(' '));
  const a = el('a','scry','↗'); a.href = scryUrl(r.name); a.target = '_blank'; a.rel = 'noopener'; a.title = 'Open on Scryfall'; td.appendChild(a);
  // The row prints the whole `Front // Back` name while castability read the FRONT face
  // (G-02), so half this card may be uncastable here. Disclosure, never a filter — the
  // front half is genuinely castable and the card may be worth the wildcard for it alone.
  if (r.back_off){
    td.appendChild(document.createTextNode(' '));
    const b = el('span','flag','\u26a0 back:' + r.back_off);
    b.title = 'The BACK half of this split/Adventure card needs ' + r.back_off
            + ', which this deck does not cast. The front half is fine (G-43: grade it by the face you cast).';
    td.appendChild(b);
  }
  return td;
}

// ---------- viz stats/mana (fed by deck.viz — same numbers as the CLI) ----------
function bar(label, value, max, cls){ const pct = max>0 ? Math.round(100*value/max) : 0; return '<div class="hbar"><span class="lbl">' + esc(label) + '</span><span class="track"><span class="fill ' + (cls||'') + '" style="width:' + pct + '%"></span></span><span class="val">' + value + '</span></div>'; }
function vizSection(title, inner){ return '<div class="vizsec"><h4>' + esc(title) + '</h4>' + inner + '</div>'; }
function renderStats(v){
  let html = ''; const cur = v.curve, cmax = Math.max(1, ...Object.values(cur).map(Number)); let cols = '';
  for (let b = 0; b < 8; b++){ const n = cur[String(b)] || 0; cols += '<div class="curvecol"><span class="cn">' + (n||'') + '</span><div class="curvebar" style="height:' + (n?Math.max(Math.round(100*n/cmax),3):0) + '%" title="MV ' + (b===7?'7+':b) + ': ' + n + '"></div><span class="cx">' + (b===7?'7+':b) + '</span></div>'; }
  html += vizSection('Mana curve' + (v.curve_unknown ? ' · ' + v.curve_unknown + ' unknown' : ''), '<div class="curve">' + cols + '</div>');
  const tmax = Math.max(1, ...v.types.map(x => x.n));
  html += vizSection('Types', v.types.map(x => bar(x.t, x.n, tmax)).join('') + (v.land_note ? '<div class="metaline2">' + esc(v.land_note) + '</div>' : ''));
  const ck = Object.keys(v.colors), clmax = Math.max(1, ...ck.map(c => v.colors[c]));
  if (ck.length) html += vizSection('Color identity', ck.map(c => bar(c, v.colors[c], clmax, c)).join(''));
  if (v.roles.length){ const rmax = Math.max(1, ...v.roles.map(r => r.n)); html += vizSection('Functional roles', v.roles.map(r => bar(r.label, r.n, rmax)).join('') + '<div class="metaline2">interaction total: <b>' + v.interaction + '</b> (removal + sweeper + counter' + (v.interaction_also_land ? '; ' + v.interaction_also_land + ' also playable as a land' : '') + ')</div>'); }
  if (v.cheaper.length || v.gated.length){ const chips = v.cheaper.map(x => '<span class="flag" title="' + esc(x.why) + '">◊ ' + esc(x.name) + '</span>').join('') + v.gated.map(x => '<span class="flag" title="' + esc(x.why) + '">△ ' + esc(x.name) + '</span>').join(''); html += vizSection('Cost flags — ◊ cheaper than MV · △ added cost', '<div class="flags">' + chips + '</div>'); }
  const wrap = el('div','viz'); wrap.innerHTML = html; return wrap;
}
function renderMana(v){
  const m = v.mana; let html = '';
  if (m.strict.length){ const smax = Math.max(1, ...m.strict.map(x => x.pips)); html += vizSection('Strict color requirements (pips that MUST be paid with that color)', m.strict.map(x => '<div class="hbar"><span class="lbl">' + x.c + '</span><span class="track"><span class="fill pipfill ' + x.c + '" style="width:' + Math.round(100*x.pips/smax) + '%"></span></span><span class="val">' + x.pips + ' · ' + x.cards + 'c</span></div>').join('')); }
  else html += vizSection('Strict color requirements', '<div class="metaline2">No strict single-color pips.</div>');
  if (m.hybrids.length) html += vizSection('Hybrid pips (payable with either color \u2014 unless only one has sources)', '<div class="flags">' + m.hybrids.map(h => '<span class="flag"><b>' + esc(h.colors) + '</b> ×' + h.n + (h.binds ? ' \u26a0 binds as {' + esc(h.binds) + '}' : '') + '</span>').join('') + '</div>');
  let cast;
  if (!m.declared) cast = '<div class="metaline2">No declared colors — castability lint off.</div>';
  else if (!m.uncastable.length && !m.off_ident.length) cast = '<span class="badge b-ok">every nonland card fits ' + esc(m.declared) + ' ✓</span>';
  else { cast = ''; if (m.uncastable.length) cast += '<div class="metaline2"><span class="badge b-missing">' + m.uncastable.length + ' uncastable off ' + esc(m.declared) + '</span></div><ul class="castlist">' + m.uncastable.map(x => '<li>' + esc(x.name) + ' — ' + esc(x.why) + '</li>').join('') + '</ul>'; if (m.off_ident.length) cast += '<div class="metaline2"><span class="badge b-short">' + m.off_ident.length + ' stray outside ' + esc(m.declared) + '</span></div><ul class="castlist">' + m.off_ident.map(x => '<li>' + esc(x.name) + ' — ' + esc(x.why) + '</li>').join('') + '</ul>'; }
  html += vizSection('Castability', cast);
  const notes = []; if (m.hybrid_only) notes.push(m.hybrid_only + ' hybrid-only card(s)'); if (m.unknown) notes.push(m.unknown + ' card(s) with no cost data');
  if (notes.length) html += '<div class="metaline2">' + notes.join(' · ') + '</div>';
  const wrap = el('div','viz'); wrap.innerHTML = html; return wrap;
}

// ---------- deck filtering ----------
const TABS = [['craft','Craft picks'],['arena','Arena import'],['stats','Stats'],['mana','Mana'],['cuts','Cuts'],['legal','Legal'],['flex','Flex'],['notes','Build log']];
const QUICK = [['all','All'],['buildable','Buildable now'],['needsMythic','Needs mythic'],['incomplete','Needs work']];
function filteredDecks(){
  const q = (STATE.deckFilter||'').toLowerCase().trim();
  const cols = Object.keys(STATE.activeColors).filter(c => STATE.activeColors[c]);
  let list = D.decks.filter(d => {
    if (q && !((d.id+' '+d.name+' '+d.colors+' '+d.format+' '+d.archetype).toLowerCase().includes(q))) return false;
    if (cols.length && !cols.every(c => (d.colors||'').includes(c))) return false;
    if (STATE.quickFilter === 'buildable' && !d.buildable) return false;
    if (STATE.quickFilter === 'incomplete' && d.buildable) return false;
    if (STATE.quickFilter === 'needsMythic' && !/\dM/.test(d.wc||'')) return false;
    return true;
  });
  list.sort((a,b) => (STATE.pinned[b.id]?1:0) - (STATE.pinned[a.id]?1:0));
  return list;
}
const craftSort = {}, compactSort = {key:null,dir:1};
function craftTable(d){
  const cols = [
    {key:'name', label:'Card', node:craftNameCell},
    {key:'_rank', label:'WC', num:true, node:r => wcPill(r.rarity)},
    {key:'decks', label:'reuse', num:true, cls:'re', get:r => r.decks},
    {key:'matchesStr', label:'matches', cls:'mt', get:r => r.matchesStr},
  ];
  const rows = (d.craft||[]).map(r => ({...r, _rank:rankOf(r.rarity), matchesStr:(r.matches||[]).join(', ')}));
  if (!(d.id in craftSort)) craftSort[d.id] = {key:null,dir:1};
  return sortableTable('dt', cols, rows, craftSort[d.id]);
}
function detailBody(d, k){
  if (k === 'craft'){
    if (!(d.craft||[]).length) return preOf('No craft picks — nothing on-color and on-theme to craft here.');
    const wrap = el('div');
    if (d.craftTotal && d.craftTotal > (d.craft||[]).length){
      const hint = el('div','metaline2',
        'Top ' + (d.craft||[]).length + ' of ' + d.craftTotal + ' ranked candidates. '
        + 'Rank is THEME FIT, not a verdict — run `deck.py suggest ' + d.id + ' --unowned --limit 0` for the rest.');
      wrap.appendChild(hint);
    }
    wrap.appendChild(craftTable(d));
    return wrap;
  }
  if (k === 'stats') return renderStats(d.viz);
  if (k === 'mana') return renderMana(d.viz);
  if (k === 'flex'){
    const fx = d.flex || [];
    if (!fx.length) return preOf('No `#~` flex block — this deck files no proposed swaps or craft notes.');
    const wrap = el('div');
    wrap.appendChild(el('div','metaline2',
      fx.length + ' flex note(s) from the deck file. Advisory — a flex line is a human note, '
      + 'so nothing edits one; `deck.py flex ' + d.id + '` retires or retargets a stale one.'));
    fx.forEach(e => {
      const row = el('div','flexrow');
      if (e['in'] || e.out){
        const sw = el('div','flexswap');
        if (e['in']) sw.appendChild(el('span','flexin', '+' + e['in']));
        if (e['in'] && e.out) sw.appendChild(document.createTextNode('  /  '));
        if (e.out) sw.appendChild(el('span','flexout', '\u2212' + e.out));
        row.appendChild(sw);
      }
      if (e.note) row.appendChild(el('div','flexnote', e.note));
      wrap.appendChild(row);
    });
    return wrap;
  }
  if (k === 'notes'){
    const ns = d.notes || [];
    if (!ns.length) return preOf('No `#: notes:` block — this deck files no build log.');
    const wrap = el('div');
    wrap.appendChild(el('div','metaline2',
      'The deck file\'s `#: notes:` build log — why the list is what it is. '
      + 'Prose, not a measurement: nothing re-grounds it when the deck changes.'));
    ns.forEach(t => wrap.appendChild(el('p','notepara', t)));
    return wrap;
  }
  return preOf((d.detail && d.detail[k]) || '(no output)');
}
function deckBadges(d){
  const wrap = el('div','badges');
  if (d.buildable){ wrap.appendChild(el('span','badge b-ok','buildable ✓')); }
  else { if (d.missing) wrap.appendChild(el('span','badge b-missing', d.missing + ' missing')); if (d.short) wrap.appendChild(el('span','badge b-short', d.short + ' short')); }
  return wrap;
}
function pipsRow(colors){
  const s = el('span','pips');
  [...(colors||'')].filter(c => 'WUBRGC'.includes(c)).forEach(c => s.appendChild(el('span','pip ' + c, c)));
  return s;
}
function isImpacted(d){ return STATE.impactCard && (d.craft||[]).some(c => c.name === STATE.impactCard); }
function deckCard(d, variants){
  const card = el('div','deck' + (isImpacted(d) ? ' impacted' : ''));
  card.id = 'deck-' + d.id;
  const top = el('div','dtop');
  const h = el('h3');
  const pin = a11y(el('span','pin' + (STATE.pinned[d.id]?' on':''), STATE.pinned[d.id]?'★':'☆'),
                   {label:'Pin ' + d.name + ' to top', pressed:!!STATE.pinned[d.id]}); pin.title = 'Pin to top';
  pin.onclick = () => { STATE.pinned[d.id] = !STATE.pinned[d.id]; persist(); renderDecks(); };
  h.appendChild(pin); h.appendChild(document.createTextNode(d.name + ' ')); const ids = el('span','id','#' + d.id); h.appendChild(ids);
  top.appendChild(h); top.appendChild(deckBadges(d)); card.appendChild(top);
  card.appendChild(el('div','arch', d.archetype));
  const meta = el('div','metaline');
  if (d.variant) meta.appendChild(el('span','vtag','variant of #' + d.core));
  if (d.format) { const f = el('span',null,d.format); f.style.color = 'var(--ink2b)'; meta.appendChild(f); }
  meta.appendChild(pipsRow(d.colors));
  meta.appendChild(el('span',null,d.total + ' cards'));
  card.appendChild(meta);
  // mini row: pie + curve
  const mini = el('div','minirow');
  const pieWrap = el('div','minipie-wrap');
  const pie = el('div','minipie'); pie.style.background = d._pie; const hole = el('div','hole', d._cc + 'c'); pie.appendChild(hole);
  pieWrap.appendChild(pie); pieWrap.appendChild(el('span','minicap','colors')); mini.appendChild(pieWrap);
  if (d._curve){
    const mc = el('div','minicurve'); const bars = el('div','bars'); const lbls = el('div','lbls');
    d._curve.forEach(cv => { const i = el('i'); i.style.height = cv.h; i.title = cv.title; bars.appendChild(i); const l = el('i',null,cv.mv); lbls.appendChild(l); });
    mc.appendChild(bars); mc.appendChild(lbls); mini.appendChild(mc);
  } else mini.appendChild(el('div','curvena','curve n/a'));
  card.appendChild(mini);
  // wc line
  if (d.buildable){ const w = el('div'); w.style.marginTop = '11px'; w.appendChild(el('span','badge b-ok','no wildcards needed')); card.appendChild(w); }
  else { const w = el('div','wcline'); w.innerHTML = 'to finish&nbsp; <b>' + esc(d.wc||'—') + '</b>'; card.appendChild(w); }
  // actions
  const drow = el('div','drow');
  const copy = el('button','cta','⧉ Copy Arena import'); copy.onclick = () => writeClip((d.detail&&d.detail.arena)||'', () => toast('#' + d.id + ' ' + d.name + ' import copied'));
  drow.appendChild(copy);
  const exp = a11y(el('span','expand', STATE.open[d.id] ? '▾ analysis' : '▸ analysis'),
                   {label:'Analysis for ' + d.name, expanded:!!STATE.open[d.id]});
  exp.onclick = () => { STATE.open[d.id] = !STATE.open[d.id]; persist(); renderDecks(); };
  drow.appendChild(exp);
  drow.appendChild(el('span','grow'));
  const mod = a11y(el('span','iconlink','⤢'), {label:'Open detail for ' + d.name}); mod.title = 'Open detail'; mod.onclick = () => openModal(d.id); drow.appendChild(mod);
  const prn = a11y(el('span','iconlink','🖨'), {label:'Print craft plan for ' + d.name}); prn.title = 'Print craft plan'; prn.onclick = () => printDeck(d); drow.appendChild(prn);
  card.appendChild(drow);
  // detail
  if (STATE.open[d.id]){
    const det = el('div','detail'); const tabs = el('div','tabs');
    const curTab = (STATE._tab && STATE._tab[d.id]) || 'craft';
    const body = el('div');
    TABS.forEach(([k,label]) => { const tb = a11y(el('span','tab' + (k===curTab?' on':''), label), {role:'tab', selected:k===curTab}); tb.onclick = () => { STATE._tab = STATE._tab||{}; STATE._tab[d.id] = k; body.innerHTML=''; body.appendChild(detailBody(d,k)); [...tabs.children].forEach(x => x.classList.remove('on')); tb.classList.add('on'); }; tabs.appendChild(tb); });
    tablist(tabs, body, 'Deck ' + d.id + ' analysis tabs', 'tabpanel-' + d.id);
    det.appendChild(tabs); body.appendChild(detailBody(d, curTab)); det.appendChild(body); card.appendChild(det);
  }
  // Nested variants — a labelled, always-visible strip; each row opens the full variant.
  if (variants && variants.length){
    const vs = el('div','variants');
    const vh = el('div','vhdr'); vh.appendChild(document.createTextNode('↳ Variants'));
    vh.appendChild(el('span','vn', variants.length)); vs.appendChild(vh);
    variants.forEach(v => {
      const row = el('button','vrow' + (isImpacted(v) ? ' impacted' : ''));
      row.appendChild(el('span','vid','#' + v.id));
      row.appendChild(el('span','vname', v.name));
      row.appendChild(el('span','vgrow'));
      row.appendChild(deckBadges(v));
      row.appendChild(el('span','vopen','⤢'));
      row.title = 'Open ' + v.name + ' (#' + v.id + ')';
      // A real <button>: role:null + native:true (BS11-48) — otherwise a11y() adds a redundant
      // role and a synthetic Enter/Space click on top of the native one (the P-07 shape).
      row.type = 'button';
      a11y(row, {label:'Open ' + v.name + ' (#' + v.id + ')', role:null, native:true});
      row.onclick = () => openModal(v.id);
      vs.appendChild(row);
    });
    card.appendChild(vs);
  }
  return card;
}
function compactTable(list){
  const wrap = el('div','compact');
  const cols = [
    {key:'name', label:'Deck', html:d => esc(d.name) + ' <span class="id">#' + esc(d.id) + '</span>'},
    {key:'colors', label:'Colors', node:d => pipsRow(d.colors)},
    {key:'format', label:'Format', get:d => d.format||'—'},
    {key:'total', label:'Cards', num:true, get:d => d.total},
    {key:'_status', label:'Status', num:true, node:d => deckBadges(d)},
    {key:'wc', label:'To finish', cls:'wc', get:d => d.buildable ? '—' : (d.wc||'—')},
    {key:'_copy', label:'', node:d => { const b = el('button','miniimport','⧉'); b.title = 'Copy Arena import'; b.onclick = () => writeClip((d.detail&&d.detail.arena)||'', () => toast('#' + d.id + ' import copied')); return b; }},
  ];
  const rows = list.map(d => ({...d, _status:(d.buildable?3:0)-(d.missing||0)-(d.short||0)}));
  wrap.appendChild(sortableTable('ct', cols, rows, compactSort));
  return wrap;
}
// Group a shelf's decks into families: a core deck + its SAME-shelf variants nested under
// it. First-appearance order is preserved (so it tracks the pinned-first list order), then
// pinned families float to the top. A variant whose core isn't in this shelf (a Brawl
// variant of a Standard deck) becomes its own anchor — cross-format families never merge.
function buildFamilies(list){
  const idx = {}, fams = [];
  list.forEach(d => { const k = d.core || d.id; if (!(k in idx)){ idx[k] = fams.length; fams.push([]); } fams[idx[k]].push(d); });
  const out = fams.map(members => {
    const ms = members.slice().sort((a,b) => (''+a.id).localeCompare(''+b.id, undefined, {numeric:true}));
    let ai = ms.findIndex(d => !d.variant); if (ai < 0) ai = 0;
    return { anchor: ms[ai], variants: ms.filter((_,i) => i !== ai) };
  });
  const pinned = f => (STATE.pinned[f.anchor.id] || f.variants.some(v => STATE.pinned[v.id])) ? 1 : 0;
  out.sort((a,b) => pinned(b) - pinned(a));
  return out;
}
function renderShelf(arr, g){ buildFamilies(arr).forEach(f => g.appendChild(deckCard(f.anchor, f.variants))); }
function renderDecks(){
  const list = filteredDecks();
  const host = $('deckview'); host.innerHTML = '';
  // impact banner
  const ib = $('impactbanner'); ib.innerHTML = '';
  if (STATE.impactCard){
    const n = D.decks.filter(d => (d.craft||[]).some(c => c.name === STATE.impactCard)).length;
    const bn = el('div','impactbanner');
    bn.innerHTML = 'Crafting <strong class="c">' + esc(STATE.impactCard) + '</strong> advances <strong>' + n + '</strong> deck' + (n===1?'':'s') + ' — highlighted below.';
    bn.appendChild(el('span','grow'));
    const x = a11y(el('span','x','clear ✕'), {label:'Clear card filter'}); x.onclick = () => { STATE.impactCard = ''; renderDecks(); }; bn.appendChild(x);
    ib.appendChild(bn);
  }
  $('copyall').textContent = '⧉ Copy all imports (' + list.length + ')';
  if (!list.length){ host.appendChild(el('div','emptymsg','No decks match the current filters.')); return; }
  if (STATE.viewMode === 'grid'){
    // Group into per-format "shelves" (Standard / Alchemy / Brawl / …) when the filtered
    // set spans more than one format; otherwise a single flat grid. Template-only — reads
    // d.format straight from the payload.
    const FMT_ORDER = ['Standard','Alchemy','Brawl','Standard Brawl','Historic','Timeless','Explorer','Pioneer','Pauper','Unspecified'];
    const groups = {};
    list.forEach(d => { const k = d.format || 'Unspecified'; (groups[k] = groups[k] || []).push(d); });
    const keys = Object.keys(groups).sort((a,b) => {
      const ia = FMT_ORDER.indexOf(a), ib = FMT_ORDER.indexOf(b);
      return (ia < 0 ? 99 : ia) - (ib < 0 ? 99 : ib) || a.localeCompare(b);
    });
    if (keys.length <= 1){
      const g = el('div','grid'); renderShelf(list, g); host.appendChild(g);
    } else {
      keys.forEach(k => {
        const hdr = el('div','fmtgroup'); hdr.appendChild(document.createTextNode(k));
        hdr.appendChild(el('span','fmtcount', groups[k].length)); host.appendChild(hdr);
        const g = el('div','grid'); renderShelf(groups[k], g); host.appendChild(g);
      });
    }
  }
  else host.appendChild(compactTable(list));
}
// controls wiring
$('deckfilter').value = STATE.deckFilter;
$('deckfilter').addEventListener('input', e => { STATE.deckFilter = e.target.value; persist(); renderDecks(); });
(function(){
  const wrap = $('colchips');
  ['W','U','B','R','G'].forEach(c => {
    const chip = a11y(el('span','colchip', c), {label:'Filter by ' + c, pressed:!!STATE.activeColors[c]}); chip.title = c;
    const paint = () => { const on = !!STATE.activeColors[c]; chip.style.background = on?COLBG[c]:'var(--fill)'; chip.style.color = on?COLFG[c]:'var(--ink2)'; chip.style.borderColor = on?COLBG[c]:'var(--line2)'; chip.style.boxShadow = on?('0 0 12px -2px '+COLBG[c]):'none'; chip.setAttribute('aria-pressed', String(on)); };
    chip.onclick = () => { STATE.activeColors[c] = !STATE.activeColors[c]; persist(); paint(); renderDecks(); };
    paint(); wrap.appendChild(chip);
  });
})();
(function(){
  const wrap = $('quickpills');
  QUICK.forEach(([k,label]) => { const p = a11y(el('span','pill' + (STATE.quickFilter===k?' on':''), label), {pressed:STATE.quickFilter===k}); p.onclick = () => { STATE.quickFilter = k; persist(); [...wrap.children].forEach(x => x.classList.remove('on')); p.classList.add('on'); renderDecks(); }; wrap.appendChild(p); });
})();
// a11y() wraps: these four spans (plus exportwl / palettehint below) missed the
// I-01 keyboard pass — every sibling control in this file is wrapped, and a
// keyboard user could not switch view, copy imports, or export the wishlist.
a11y($('viewGrid'), {label:'Grid view', pressed: STATE.viewMode==='grid'});
a11y($('viewCompact'), {label:'Compact view', pressed: STATE.viewMode==='compact'});
a11y($('copyall'), {label:'Copy all deck imports'});
$('viewGrid').classList.toggle('on', STATE.viewMode==='grid');
$('viewCompact').classList.toggle('on', STATE.viewMode==='compact');
function setView(mode){ STATE.viewMode = mode; persist();
  $('viewGrid').classList.toggle('on', mode==='grid'); $('viewCompact').classList.toggle('on', mode==='compact');
  $('viewGrid').setAttribute('aria-pressed', String(mode==='grid'));
  $('viewCompact').setAttribute('aria-pressed', String(mode==='compact'));
  renderDecks(); }
$('viewGrid').onclick = () => setView('grid');
$('viewCompact').onclick = () => setView('compact');
$('copyall').onclick = () => { const list = filteredDecks(); const text = list.map(d => '// #' + d.id + ' ' + d.name + '\n' + ((d.detail&&d.detail.arena)||'')).join('\n\n'); writeClip(text, () => toast(list.length + ' deck imports copied')); };
renderDecks();

// ---------- recently edited (repo -> Arena sync) ----------
function relDays(dateStr){
  if (!dateStr) return '';
  const then = new Date(dateStr + 'T00:00:00').getTime();
  if (isNaN(then)) return dateStr;
  const days = Math.floor((Date.now() - then) / 86400000);
  if (days <= 0) return 'today';
  if (days === 1) return 'yesterday';
  if (days < 30) return days + 'd ago';
  if (days < 365) return Math.floor(days / 30) + 'mo ago';
  return Math.floor(days / 365) + 'y ago';
}
function deltaOf(d, win){ return win === 'last' ? d.recent_delta : ((d.delta_windows||{})[win] || null); }
function renderRecent(){
  const host = $('recentout'); if (!host) return; host.innerHTML = '';
  const TCLS = {S:'t-s', A:'t-a', B:'t-b', C:'t-c', D:'t-d'};
  const list = D.decks.filter(d => d.last_edited).slice()
    .sort((a,b) => (b.last_edited||'').localeCompare(a.last_edited||'') || (a.id < b.id ? -1 : 1));
  if (!list.length){ host.appendChild(el('p','auditnote','No git edit history in this build — a shallow checkout hides edit dates (the deployed page uses fetch-depth: 0).')); return; }
  const win = STATE.recentWin || 'last';
  const seg = el('div','winseg');
  [['last','last edit'],['7','net · 7d'],['30','net · 30d']].forEach(([k,label]) => {
    const s = a11y(el('span', k===win?'on':null, label), {pressed:k===win});
    s.onclick = () => { STATE.recentWin = k; renderRecent(); };
    seg.appendChild(s);
  });
  host.appendChild(seg);
  const shown = STATE.recentAll ? list : list.slice(0, 15);
  shown.forEach(d => {
    const card = el('div','stalecard');
    const h = el('h4'); h.innerHTML = esc(d.name) + ' <span class="id">#' + esc(d.id) + '</span>';
    const tier = d.audit && d.audit.tier;
    if (tier && TCLS[tier]) h.insertAdjacentHTML('beforeend', ' <span class="tierpill ' + TCLS[tier] + '">' + tier + '</span>');
    card.appendChild(h);
    const dl = deltaOf(d, win);
    const cap = win === 'last'
      ? ('edited ' + relDays(d.last_edited) + ' · ' + d.last_edited)
      : ('net change since ' + ((dl && dl.base_date) || (win + 'd ago')));
    card.appendChild(el('div','sub2', cap));
    if (dl && (((dl.added||[]).length) || ((dl.removed||[]).length))){
      const dv = el('div','recdelta');
      (dl.added||[]).forEach(a => dv.appendChild(el('span','radd', '+' + (a[1] > 1 ? a[1] + '× ' : '') + a[0])));
      (dl.removed||[]).forEach(a => dv.appendChild(el('span','rrem', '−' + (a[1] > 1 ? a[1] + '× ' : '') + a[0])));
      card.appendChild(dv);
    } else if (win !== 'last'){
      card.appendChild(el('div','sub2', dl ? 'no net change in this window' : 'created within this window — entirely new'));
    }
    if (d.recent_changes && d.recent_changes.length){
      const ul = el('ul','reclog');
      d.recent_changes.forEach(c => { const li = el('li'); li.innerHTML = '<span class="recdate">' + esc(c.date) + '</span>' + esc(c.subject); ul.appendChild(li); });
      card.appendChild(ul);
    }
    const bar = el('div','staleactions');
    const imp = el('button','cta','⧉ Copy Arena import');
    imp.onclick = () => writeClip((d.detail && d.detail.arena) || '', () => toast('#' + d.id + ' import copied — paste into Arena'));
    bar.appendChild(imp);
    card.appendChild(bar);
    host.appendChild(card);
  });
  if (list.length > 15){
    const t = el('button','ghostbtn', STATE.recentAll ? '▴ show top 15' : '▾ show all ' + list.length);
    t.onclick = () => { STATE.recentAll = !STATE.recentAll; renderRecent(); };
    host.appendChild(t);
  }
}
// The builder pages live beside the dashboard on Pages; a copy opened from disk links there.
const SITE_BASE = location.protocol === 'file:' ? LIVE_URL : '';
function renderBuilder(){
  const host = $('builderout'); if (!host) return; host.innerHTML = '';
  const B = D.builds || {projects: []};
  if (B.error){ host.appendChild(el('p','auditnote','Builder projects could not be read: ' + B.error + ' — run `python3 scripts/builder.py check <slug>`.')); return; }
  if (!B.projects.length){ host.appendChild(el('p','auditnote','No open builder projects — `/pile-analysis` starts one.')); }
  else {
  const grid = el('div','buildgrid');
  B.projects.forEach(p => {
    const a = el('a','buildcard'); a.href = SITE_BASE + p.page;
    a.appendChild(el('b', null, p.title));
    a.appendChild(el('span', null, p.decks.map(d => d.label + ' (deck ' + d.id + ')').join(' · ')));
    a.appendChild(el('span', null, p.cards + ' cards · ' + p.reasons + ' reasons'));
    grid.appendChild(a);
  });
  host.appendChild(grid);
  }
  const all = el('a', null, 'All builder projects, closed ones included →'); all.href = SITE_BASE + 'builder.html';
  const pp = el('p','auditnote'); pp.appendChild(all); host.appendChild(pp);
}
{ const bb = $('btnbuilder'); if (bb) bb.href = SITE_BASE + 'builder.html'; }
function renderRotation(){
  const host = $('rotationout'); if (!host) return; host.innerHTML = '';
  const R = D.rotation || {available:false};
  // A build FAILURE is not a missing column (BS11-49): the rebuild-the-pool hint was
  // printed for both, sending you to a 16k-card refetch for a bug in rotation_sweep.
  if (R.error){ host.appendChild(el('p','auditnote','Rotation view failed to build: ' + R.error + ' — run `python3 scripts/deck.py rotation` to see why.')); return; }
  if (!R.available){ host.appendChild(el('p','auditnote','Rotation dates unavailable — rebuild the pool (build_pool.py --all) so card-pool.csv carries the Released column.')); return; }
  if (!R.by_deck || !R.by_deck.length){ host.appendChild(el('p','auditnote','No cards rotating within the next ' + (R.within||2) + ' year(s). ✓')); return; }
  const soonYear = (R.this_year || 0) + 1;
  const yr = el('div','rotyear');
  (R.by_year||[]).forEach(b => {
    const chip = el('div','rotyearchip' + (b.year <= soonYear ? ' soon' : ''));
    chip.appendChild(el('b', null, '~' + b.year));
    chip.appendChild(document.createTextNode(b.slots + ' slots · ' + b.cards + ' cards · ' + b.decks + ' decks' + (b.year <= soonYear ? ' ⚠' : '')));
    yr.appendChild(chip);
  });
  host.appendChild(yr);
  R.by_deck.forEach(d => {
    const card = el('div','rotdeck');
    card.appendChild(el('h4', null, d.name + '  #' + d.id + '  ·  ' + d.n + ' rotating'));
    const cc = el('div','rotcards');
    d.cards.forEach(c => cc.appendChild(el('span', c.rotates <= soonYear ? 'soon' : null,
      '~' + c.rotates + ' ' + (c.qty > 1 ? c.qty + '× ' : '') + c.name)));
    card.appendChild(cc);
    host.appendChild(card);
  });
}
renderRecent(); renderBuilder(); renderRotation();

// ---------- leverage ----------
(function(){
  const map = {};
  D.decks.forEach(d => (d.craft||[]).forEach(c => { if (!map[c.name]) map[c.name] = {name:c.name, rarity:c.rarity, decks:[]}; map[c.name].decks.push(d.name); }));
  const list = Object.values(map).filter(x => x.decks.length >= 2).sort((a,b) => b.decks.length - a.decks.length || (RANK[b.rarity]||0) - (RANK[a.rarity]||0) || a.name.localeCompare(b.name));
  const host = $('leverage');
  if (!list.length){ host.appendChild(el('div','emptymsg','No cards are shared across multiple decks yet.')); return; }
  const CAP = 12;
  let levAll = false;
  function drawLev(){
    host.innerHTML = '';
    const g = el('div','levgrid');
    const shown = levAll ? list : list.slice(0, CAP);
    shown.forEach(lv => {
      const card = el('div','lev' + (STATE.impactCard===lv.name?' on':''));
      const cnt = el('div','cnt', lv.decks.length); card.appendChild(cnt);
      const body = el('div','body');
      const nmrow = el('div'); nmrow.style.display='flex'; nmrow.style.alignItems='center'; nmrow.style.gap='6px';
      // Focus host is the CARD, not this span: the card is already the a11y'd control
      // (below), so a second tab stop inside it would nest a focusable node in a
      // role="button". Mouse behaviour is unchanged — hover still keys off the name.
      const nm = el('span','nm', lv.name); attachHover(nm, lv.name, card); nmrow.appendChild(nm);
      nmrow.appendChild(wcPill(lv.rarity));
      const a = el('a','scry','↗'); a.href = scryUrl(lv.name); a.target='_blank'; a.rel='noopener'; nmrow.appendChild(a);
      body.appendChild(nmrow);
      body.appendChild(el('div','ds', lv.decks.join(', ')));
      card.appendChild(body);
      a11y(card, {label:'Show decks that ' + lv.name + ' advances', pressed:STATE.impactCard===lv.name});
      card.onclick = e => { if (e.target.tagName === 'A') return; STATE.impactCard = STATE.impactCard===lv.name ? '' : lv.name; renderDecks(); [...g.children].forEach(x => x.classList.remove('on')); if (STATE.impactCard) card.classList.add('on'); const s = $('sec-decks'); if (s) window.scrollTo({top:s.getBoundingClientRect().top + window.scrollY - 82, behavior:'smooth'}); };
      g.appendChild(card);
    });
    host.appendChild(g);
    if (list.length > CAP){
      const t = el('button','ghostbtn', levAll ? ('▴ show top ' + CAP) : ('▾ show all ' + list.length + '  (+' + (list.length - CAP) + ')'));
      t.style.marginTop = '12px';
      t.onclick = () => { levAll = !levAll; drawLev(); };
      host.appendChild(t);
    }
  }
  drawLev();
})();

// ---------- wishlist + simulator ----------
const wlSort = {};
const wlOpts = {};   // per-tier show-all state for the progressive-disclosure cap
const WL_LABELS = {A:'Tier A — craft first', B:'Tier B — targeted upgrade', C:'Tier C — situational'};
const TIERDOT = {A:'#f4a03a', B:'var(--accent)', C:'#7d8595'};
function rollStr(o){ return ['Mythic','Rare','Uncommon','Common'].filter(k => o && o[k]).map(k => o[k] + ' ' + k).join(' · '); }
const anyWl = ['A','B','C'].some(k => (D.wishlist[k]||[]).length);
function renderWishlist(){
  const host = $('wishlist'); host.innerHTML = '';
  if (D.wishlist_error){ host.appendChild(el('p','auditnote','Wishlist ranking failed to build: ' + D.wishlist_error + ' — run `python3 scripts/wishlist.py --rank` to see why.')); return; }
  if (!anyWl){ $('sec-wishlist').style.display = 'none'; return; }
  const q = (STATE.wlFilter||'').toLowerCase().trim();
  const rarSel = Object.keys(STATE.wlRarity||{}).filter(k => STATE.wlRarity[k]);  // empty = all rarities
  const filtering = !!q || rarSel.length > 0;
  let anyShown = false;
  ['A','B','C'].forEach(tier => {
    let rows = (D.wishlist[tier]||[]).map(r => ({...r, _rank:rankOf(r.rarity), priNum:(typeof r.pri==='number'?r.pri:parseFloat(r.pri)||0), target:(r.target||'').toString(), sig:r.sig||''}));
    if (q) rows = rows.filter(r => (r.name+' '+r.target+' '+r.sig).toLowerCase().includes(q));
    if (rarSel.length) rows = rows.filter(r => STATE.wlRarity[r.rarity]);
    if (!rows.length) return;
    anyShown = true;
    // Rollup reflects what's SHOWN (so a rarity/text filter keeps the header honest),
    // computed from the filtered rows rather than the static full-tier composition.
    const roll = {}; rows.forEach(r => { roll[r.rarity] = (roll[r.rarity]||0) + 1; });
    const hdr = el('div','tierhdr');
    hdr.innerHTML = '<h3><span class="tierdot" style="background:' + TIERDOT[tier] + ';box-shadow:0 0 8px ' + TIERDOT[tier] + '"></span>' + WL_LABELS[tier] + '</h3><span class="roll">' + rows.length + ' cards · ' + esc(rollStr(roll)) + '</span>';
    host.appendChild(hdr);
    const cols = [
      {key:'name', label:'Card', node:r => { const s = el('span'); const nm = a11y(el('span','wlname', r.name), {label:'Show decks ' + r.name + ' advances'}); nm.onclick = () => { STATE.impactCard = STATE.impactCard===r.name ? '' : r.name; renderDecks(); const sec = $('sec-decks'); if (sec) window.scrollTo({top:sec.getBoundingClientRect().top + window.scrollY - 82, behavior:'smooth'}); }; attachHover(nm, r.name); s.appendChild(nm); s.appendChild(document.createTextNode(' ')); const a = el('a','scry','↗'); a.href = scryUrl(r.name); a.target='_blank'; a.rel='noopener'; s.appendChild(a); if (r.rot){ s.appendChild(document.createTextNode(' ')); const w = el('span','rotwl','⚠rot~'+r.rot_year); w.title = 'Set rotates ~'+r.rot_year+' — a wildcard here won\'t last long'; s.appendChild(w); } return s; }},
      {key:'_rank', label:'WC', num:true, node:r => wcPill(r.rarity)},
      {key:'target', label:'Target', cls:'tg', get:r => r.target},
      {key:'reuse', label:'reuse', num:true, cls:'re', get:r => r.reuse},
      {key:'priNum', label:'pri', num:true, get:r => (typeof r.pri==='number'?r.pri.toFixed(2):r.pri)},
      {key:'sig', label:'signal', cls:'sg', get:r => r.sig},
    ];
    if (!(tier in wlSort)) wlSort[tier] = {key:null,dir:1};
    if (!(tier in wlOpts)) wlOpts[tier] = {limit:12};
    wlOpts[tier].limit = filtering ? 0 : 12;   // an explicit filter shows every match; else cap at 12
    const box = el('div','wltable'); box.appendChild(sortableTable('wt', cols, rows, wlSort[tier], null, wlOpts[tier])); host.appendChild(box);
  });
  if (!anyShown) host.appendChild(el('div','auditnote', 'No wishlist cards match this filter.'));
}
$('wlfilter').addEventListener('input', e => { STATE.wlFilter = e.target.value; renderWishlist(); });
// rarity filter chips (M/R/U/C) — multi-select, empty = all rarities (mirrors the deck color chips)
(function(){
  const host = $('wlrar'); if (!host) return;
  ['Mythic','Rare','Uncommon','Common'].forEach(rar => {
    const c = a11y(el('span','rchip' + (STATE.wlRarity[rar] ? ' on' : ''), WC[rar]),
                   {label:rar + ' only', pressed:!!STATE.wlRarity[rar]});
    c.title = 'Show ' + rar + ' only (toggle; combine several)';
    c.onclick = () => { STATE.wlRarity[rar] = !STATE.wlRarity[rar]; c.classList.toggle('on', !!STATE.wlRarity[rar]); c.setAttribute('aria-pressed', String(!!STATE.wlRarity[rar])); persist(); renderWishlist(); };
    host.appendChild(c);
  });
})();
a11y($('exportwl'), {label:'Export wishlist to clipboard'});
$('exportwl').onclick = () => { const lines = ['MTGA WILDCARD WISHLIST']; ['A','B','C'].forEach(k => { const rows = D.wishlist[k]||[]; if (!rows.length) return; lines.push('', WL_LABELS[k]); rows.forEach(r => lines.push('  [' + (WC[r.rarity]||'?') + '] ' + r.name + ' — ' + (r.target||'') + ' (pri ' + (typeof r.pri==='number'?r.pri.toFixed(2):r.pri) + ')')); }); writeClip(lines.join('\n'), () => toast('Wishlist copied to clipboard')); };
// simulator
const SIM = [['off','Off'],['A','+ Tier A'],['AB','+ Tier A & B'],['all','+ All tiers']];
function craftedSet(mode){ const set = new Set(); const tiers = mode==='A'?['A']:mode==='AB'?['A','B']:mode==='all'?['A','B','C']:[]; tiers.forEach(k => (D.wishlist[k]||[]).forEach(r => set.add(r.name))); return set; }
function projectedBuildable(mode){ if (mode==='off') return D.totals.buildable; const set = craftedSet(mode); return D.decks.filter(d => d.buildable || ((d.craft||[]).length > 0 && d.craft.every(c => set.has(c.name)))).length; }
function renderSim(){
  const b = projectedBuildable(STATE.simMode); $('simBuild').textContent = b;
  const delta = b - D.totals.buildable; const de = $('simDelta');
  de.textContent = delta > 0 ? '▲ +' + delta : (delta === 0 ? '±0' : '' + delta);
  de.className = 'simdelta ' + (delta > 0 ? 'up' : 'zero');
}
(function(){ const wrap = $('simchips'); SIM.forEach(([k,label]) => { const c = a11y(el('span','simchip' + (STATE.simMode===k?' on':''), label), {pressed:STATE.simMode===k}); c.onclick = () => { STATE.simMode = k; [...wrap.children].forEach(x => x.classList.remove('on')); c.classList.add('on'); renderSim(); }; wrap.appendChild(c); }); })();
renderWishlist(); renderSim();

// ---------- roster triage (preserved) ----------
(function(){
  const SEV = {TUNE:0, craft:1, review:2, ok:3};
  const VLAB = {TUNE:'★ tune', craft:'craft', review:'review', ok:'ok'};
  const VCLS = {TUNE:'v-tune', craft:'v-craft', review:'v-review', ok:'v-ok'};
  const TCLS = {S:'t-s', A:'t-a', B:'t-b', C:'t-c', D:'t-d'};
  const rows = D.decks.map(d => { const a = d.audit; const cast = (!a.uncast && !a.stray) ? '✓' : [a.uncast?a.uncast+'u':'', a.stray?a.stray+'s':'', a.stray_ability?a.stray_ability+'a':''].filter(Boolean).join(' ');
    return { id:d.id, name:d.name, deck:'#'+d.id+' '+d.name, sz:a.sz, tier:a.tier||'', _tierord:({S:0,A:1,B:2,C:3,D:4})[a.tier] ?? 5, short:a.short, illegal:a.illegal, uncast:a.uncast, stray:a.stray, stray_ability:a.stray_ability||0, cast, _castsev:a.uncast*100+(a.stray_ability||0)*10+a.stray, int:a.int, thm:a.thm, verdict:a.verdict, why:a.why, _sev:SEV[a.verdict] }; });
  rows.sort((x,y) => x._sev - y._sev || (''+x.id).length - (''+y.id).length || (''+x.id).localeCompare(''+y.id));
  const flag = (n, sfx) => n ? '<span class="cell-flag">' + n + sfx + '</span>' : '<span class="cell-ok">✓</span>';
  const cols = [
    {key:'deck', label:'Deck', html:r => '<a class="goto" data-goto="' + esc(r.name) + '">' + esc(r.deck) + '</a>'},
    {key:'_tierord', label:'Tier', num:true, html:r => r.tier ? '<span class="tierpill ' + TCLS[r.tier] + '">' + r.tier + '</span>' : '<span class="cell-muted">·</span>'},
    {key:'sz', label:'Sz', num:true, get:r => r.sz},
    {key:'short', label:'Own', num:true, html:r => flag(r.short,'✗')},
    {key:'illegal', label:'Legal', num:true, html:r => flag(r.illegal,'✗')},
    {key:'_castsev', label:'Cast', num:true, html:r => (r.uncast||r.stray) ? '<span class="cell-flag">' + esc(r.cast) + '</span>' : '<span class="cell-ok">✓</span>'},
    {key:'int', label:'Int', num:true, get:r => r.int},
    {key:'thm', label:'Thm', num:true, get:r => r.thm},
    {key:'_sev', label:'Verdict', num:true, html:r => '<span class="vpill ' + VCLS[r.verdict] + '">' + VLAB[r.verdict] + '</span>' + (r.why ? ' <span class="why">' + esc(r.why) + '</span>' : '')},
  ];
  const sort = {key:null,dir:1};
  // Progressive disclosure: default to the ACTIONABLE decks (tune/craft/review); the
  // "ok" decks are the bulk and the least interesting, so they hide behind a toggle.
  const flagged = rows.filter(r => r.verdict !== 'ok');
  const okN = rows.length - flagged.length;
  let showAllDecks = flagged.length === 0;  // if nothing's flagged, just show all
  const host = $('audit');
  function drawAudit(){
    host.innerHTML = '';
    // The Deck cell is an <a> with NO href, which is not a link and not focusable — so the
    // triage table's one documented action ("Click a deck to filter the list below") was
    // mouse-only, past three prior a11y passes (broad-scan BS5-02). a11y() in onRowExtra,
    // not after appendChild: sortableTable's internal redraw() rebuilds <tbody> on every
    // SORT click, so attributes applied once would be thrown away by the first sort.
    host.appendChild(sortableTable('at', cols, showAllDecks ? rows : flagged, sort, (tr, r) => {
      tr.classList.add('clk');
      const a = tr.querySelector('a.goto');
      if (a) a11y(a, {label: 'Filter the deck list to ' + r.name});
    }));
    if (okN > 0 && flagged.length > 0){
      const t = el('button','ghostbtn', showAllDecks ? ('▴ hide ' + okN + ' ok deck' + (okN===1?'':'s')) : ('▾ show all ' + rows.length + '  (+' + okN + ' ok)'));
      t.style.marginTop = '11px';
      t.onclick = () => { showAllDecks = !showAllDecks; drawAudit(); };
      host.appendChild(t);
    }
  }
  drawAudit();
  const c = {TUNE:0,craft:0,review:0,ok:0}; rows.forEach(r => c[r.verdict]++);
  $('auditsummary').innerHTML = '<span class="chip"><b>' + c.TUNE + '</b> to tune</span><span class="chip"><b>' + c.craft + '</b> to craft</span><span class="chip"><b>' + c.review + '</b> to review</span><span class="chip"><b>' + c.ok + '</b> ok</span>';
  $('auditnote').textContent = 'Offline triage — same numbers as deck.py audit. Tier = competitive grade (S→D, · = ungraded) from each deck’s #: tier: header; click the Tier header to sort. Own/Legal/Cast ✓ = clean; Cast Nu = uncastable, Ns = off-identity stray. ★ tune = a hard problem; craft = unbuilt; review = a soft flag. Click a deck to filter the list below.';
  $('audit').addEventListener('click', e => { const a = e.target.closest('[data-goto]'); if (!a) return; STATE.deckFilter = a.dataset.goto; $('deckfilter').value = a.dataset.goto; persist(); renderDecks(); $('sec-decks').scrollIntoView({behavior:'smooth', block:'start'}); });
})();

// ---------- card finder (preserved) ----------
(function(){
  const idx = new Map();
  for (const d of D.decks){ for (const nl in (d.cards||{})){ const [disp, qty] = d.cards[nl]; let e = idx.get(nl); if (!e){ e = {disp, decks:[]}; idx.set(nl, e); } e.decks.push({id:d.id, name:d.name, qty}); } }
  const entries = [...idx.values()].sort((a,b) => a.disp.localeCompare(b.disp));
  const out = $('cardfindout'), inp = $('cardfind');
  function draw(q){
    q = (q||'').trim().toLowerCase();
    if (!q){ out.innerHTML = '<p class="auditnote">Searches ' + entries.length + ' distinct cards across every deck and variant. Click a deck to jump to it.</p>'; return; }
    if (q.length < 2){ out.innerHTML = ''; return; }
    const hits = entries.filter(e => e.disp.toLowerCase().includes(q)).slice(0, 50);
    if (!hits.length){ out.innerHTML = '<p class="auditnote">No card matching “' + esc(q) + '” in any deck.</p>'; return; }
    out.innerHTML = hits.map(e => { const decks = e.decks.slice().sort((a,b) => (''+a.id).localeCompare(''+b.id, undefined, {numeric:true})); const chips = decks.map(d => '<span class="deckchip" data-id="' + esc(d.id) + '"><b>' + esc(d.id) + '</b>' + (d.qty>1?' ×'+d.qty:'') + ' · ' + esc(d.name||d.id) + '</span>').join(''); return '<div class="cardfind-row"><div class="cardfind-name">' + esc(e.disp) + '<span class="cardfind-count">in ' + decks.length + ' deck' + (decks.length>1?'s':'') + '</span></div><div class="cardfind-decks">' + chips + '</div></div>'; }).join('');
    // a11y() before the handler: a bare <span> with a click listener is not a control —
    // the card finder's deck chips were the second mouse-only surface on this page
    // (broad-scan BS5-03), the same defect the collection pips (I-01) and the deck
    // editor's analysis tabs (S-2) each had. Routed through the shared helper so all
    // four now answer to one interaction contract.
    out.querySelectorAll('.deckchip').forEach(ch => { a11y(ch, {label: 'Filter the deck list to deck ' + ch.dataset.id}); ch.addEventListener('click', () => { STATE.deckFilter = ch.dataset.id; $('deckfilter').value = ch.dataset.id; persist(); renderDecks(); $('sec-decks').scrollIntoView({behavior:'smooth', block:'start'}); }); });
  }
  draw(''); inp.addEventListener('input', e => draw(e.target.value));
})();

// ---------- stale-deck compare (preserved) ----------
(function(){
  // Kept deliberately in lockstep with the PYTHON side (import_arena.LINE_RE / SECTIONS,
  // which `deck.py verify` uses), because the docs promise this panel applies "the same
  // rules". It had drifted on three points, so the browser and the CLI could return
  // different sync verdicts for the same paste (broad-scan F-17): the `4x Name` form was
  // rejected, `#` / `//` comment lines were parsed as cards, and `about` was missing from
  // the section list. Any change here needs the same change in import_arena.py.
  const SECTION = /^(sideboard|commander|companion|maybeboard|about)\b/i;
  function parseLine(raw){ const line = raw.trim(); if (!line) return null;
    if (line.startsWith('#') || line.startsWith('//')) return null;   // comment, not a card
    const m = line.match(/^(\d+)\s*[xX]?\s+(.+?)(?:\s+\(([^)]+)\)(?:\s+\S+)?)?$/);
    if (!m) return null;
    // Arena exports a split card as `Crime /// Punishment`; same rules as
    // lib.normalize_card_name, which leaves a bare `//` inside a name (SP//dr) alone.
    const name = m[2].trim().replace(/\s+/g,' ').replace(/\s*\/{3,}\s*/g,' // ').replace(/\s+\/\/\s*|\s*\/\/\s+/g,' // ');
    if (!name) return null;
    // Front-face normalized, mirroring deck._ms_key. The stored side of this compare is
    // deck._multiset (serialized into d.cards), so keying the pasted side on the raw name
    // would report a phantom +1/-1 for every `Front // Back` card whose two legitimate
    // spellings differ between Arena and the repo (broad-scan F-02). 14 deck files carry
    // one. Any change to the key belongs on BOTH sides, like match_paste's sort key.
    return {nl:name.toLowerCase().split(' // ')[0], disp:name, qty:parseInt(m[1],10)}; }
  // Sideboard/maybeboard/companion CARD lines are dropped, mirroring Python strip_boards — stored
  // decks are maindeck-only, so a 7-card sideboard must not read as drift (BS-07; the JS
  // half previously dropped only the headings and counted the cards). Headings are KEPT
  // in the segment (parseLine ignores them) so the format hint below can see `Commander`.
  // A Brawl export puts its Commander (and a Companion / About) section BEFORE the `Deck`
  // line it belongs to, so a lead section just before a marker moves into the deck the
  // marker opens — mirroring deck._lead_tail / split_paste. Split on the marker alone, a
  // real Brawl paste became a lone-commander block plus a 99-card deck (2026-09-29).
  function leadTail(seg){ let start = -1; for (let i = 0; i < seg.length; i++){ const t = seg[i].trim().toLowerCase(); const m = t.match(/^(deck|sideboard|commander|companion|maybeboard|about)$/); if (!m) continue; if (/^(commander|companion|about)$/.test(t)){ if (start < 0) start = i; } else start = -1; } return start; }
  function splitDecks(text){ const segs = []; let cur = null, body = 0, started = false, skipping = false; for (const ln of text.split(/\r?\n/)){ const t = ln.trim(); if (/^deck\s*$/i.test(t)){ let carry = []; if (cur){ const i = leadTail(cur.slice(body)); if (i >= 0) carry = cur.splice(body + i); } cur = carry; body = carry.length; segs.push(cur); started = true; skipping = false; continue; } if (SECTION.test(t)){ skipping = /^(sideboard|maybeboard|companion)\b/i.test(t); if (!started){ cur = []; segs.push(cur); started = true; } cur.push(ln); continue; } if (skipping) continue; if (!started){ cur = []; segs.push(cur); started = true; } cur.push(ln); } return segs.filter(s => s.length); }
  // 'commander' | 'sixty' | null — mirrors deck.paste_format_hint: a Commander heading
  // or ~100-card size says commander-shaped; <=75 says sixty; between is ambiguous.
  function formatHint(seg, nCards){ for (const ln of seg){ if (/^commander\s*$/i.test(ln.trim())) return 'commander'; } if (nCards >= 90) return 'commander'; if (nCards > 0 && nCards <= 75) return 'sixty'; return null; }
  function deckFormatClass(d){ const f = (d.format||'').trim().toLowerCase(); if (!f) return null; return (f === 'brawl' || f === 'commander' || f === 'standard brawl') ? 'commander' : 'sixty'; }
  function multiset(lines){ const m = {}; for (const ln of lines){ const p = parseLine(ln); if (!p) continue; if (m[p.nl]) m[p.nl][1] += p.qty; else m[p.nl] = [p.disp, p.qty]; } return m; }
  function diffSets(pasted, stored){ const names = new Set([...Object.keys(pasted), ...Object.keys(stored)]); let added = 0, removed = 0; const diffs = []; for (const nl of names){ const p = pasted[nl]?pasted[nl][1]:0, s = stored[nl]?stored[nl][1]:0; const disp = (pasted[nl]&&pasted[nl][0]) || (stored[nl]&&stored[nl][0]) || nl; if (p > s){ added += p-s; diffs.push({sign:'+', qty:p-s, name:disp}); } else if (s > p){ removed += s-p; diffs.push({sign:'-', qty:s-p, name:disp}); } } diffs.sort((a,b) => a.sign===b.sign ? a.name.localeCompare(b.name) : (a.sign==='-'?-1:1)); return {added, removed, diffs}; }
  // Ranked with deck.match_paste's EXACT key — (drift asc, shared desc, id asc) — then
  // best/runner-up read off the front. The previous version compared drift alone with a
  // strict `<`, so on an equal-drift TIE the first deck in iteration order won while
  // Python preferred more shared cards and then the lower id: the browser and the CLI
  // could name different decks for the same paste, in precisely the sibling-variant case
  // the low-confidence flag exists for (broad-scan F-08). The docstring on match_paste
  // promises the two are identical, so any change to that key belongs here too.
  function bestMatch(pasted, fmtHint){
    const ranked = D.decks.map(d => {
      const r = diffSets(pasted, d.cards||{});
      const shared = Object.keys(pasted).filter(nl => (d.cards||{})[nl]).length;
      const cls = deckFormatClass(d);
      const mm = (fmtHint && cls && cls !== fmtHint) ? 1 : 0;
      return {deck:d, drift:r.added + r.removed, shared, mm, ...r};
    });
    // Plain < / > on the id, NOT localeCompare: Python sorts strings by CODEPOINT, while
    // locale collation can ignore punctuation at the primary level and would order
    // "3-standard-brawl" against "3b" differently. Deck ids carry hyphens, so that is reachable.
    // Format-mismatched decks sort behind ALL format-consistent ones, and the runner-up
    // is the best SAME-class rival — a Brawl sibling must neither win a sixty-shaped
    // paste nor trigger low confidence on it (the deck 3 vs 3-standard-brawl confusion). Mirrors
    // deck.match_paste exactly; change both or neither.
    ranked.sort((a,b) => (a.mm - b.mm) || (a.drift - b.drift) || (b.shared - a.shared)
                      || (a.deck.id < b.deck.id ? -1 : a.deck.id > b.deck.id ? 1 : 0));
    const best = ranked[0] || null;
    if (best) best.runnerUp = ranked.slice(1).find(r => r.mm === best.mm) || null;
    return best;
  }
  // `oversized` mirrors deck.match_paste's BS11-10 twin of it (over 125% of the deck).
  // `truncated` mirrors deck.match_paste (BS8-43): a paste under 75% of the matched
  // deck's total is a FRAGMENT, and reporting it as "drifted — 0 added / 44 removed"
  // invited a sync that would cut the sixty down to the fragment (the G-08 guard, which
  // this panel lacked). Same threshold; change both or neither.
  function analyzeOne(seg){ const pasted = multiset(seg); const nCards = Object.values(pasted).reduce((a,v) => a+v[1], 0); if (!nCards) return null; const uniq = Object.keys(pasted).length; const m = bestMatch(pasted, formatHint(seg, nCards)); if (!m || m.shared < Math.max(3, uniq*0.3)) return {unmatched:true, nCards, uniq}; const ru = m.runnerUp; const lowconf = !!(ru && (ru.drift - m.drift) <= 2 && ru.shared >= m.shared*0.8); const deckTotal = Object.values(m.deck.cards||{}).reduce((a,v) => a+v[1], 0); const truncated = nCards < deckTotal * 0.75; const oversized = nCards > deckTotal * 1.25; return {unmatched:false, deck:m.deck, sync:m.drift===0, added:m.added, removed:m.removed, diffs:m.diffs, shared:m.shared, nCards, deckTotal, truncated, oversized, lowconf, runnerUp:lowconf?ru.deck:null}; }
  function stalecardEl(r){ const box = el('div','stalecard'); if (r.unmatched){ box.innerHTML = '<h4>Unmatched paste <span class="stale-nomatch">no close deck</span></h4><div class="sub2">' + r.nCards + ' cards, ' + r.uniq + ' unique — doesn’t closely match any stored deck.</div>'; return box; } const d = r.deck; const status = r.sync ? '<span class="stale-sync">✓ in sync</span>' : (r.truncated ? '<span class="stale-nomatch">⚠ TRUNCATED? paste holds ' + r.nCards + ' of ' + r.deckTotal + ' cards — a fragment, not a drift</span>' : r.oversized ? '<span class="stale-nomatch">⚠ OVERSIZED? paste holds ' + r.nCards + ' cards vs ' + r.deckTotal + ' — two decks run together?</span>' : '<span class="stale-drift">⟳ drifted — ' + r.added + ' added / ' + r.removed + ' removed</span>'); const conf = r.lowconf && r.runnerUp ? ' · <span class="stale-nomatch">⚠ low confidence — #' + esc(r.runnerUp.id) + ' ' + esc(r.runnerUp.name) + ' is nearly as close</span>' : ''; box.innerHTML = '<h4>#' + esc(d.id) + ' ' + esc(d.name) + ' ' + status + '</h4><div class="sub2">matched by ' + r.shared + ' shared cards' + (d.variant?' · variant':'') + (r.sync?'':' · update it in Arena or in the repo') + conf + '</div>'; if (!r.sync){ const dl = el('div','difflist'); dl.innerHTML = r.diffs.map(x => '<div class="' + (x.sign==='+'?'diffadd':'diffrem') + '">' + x.sign + x.qty + '  ' + esc(x.name) + '</div>').join(''); box.appendChild(dl); const note = el('div','metaline2', '+ = your Arena paste has more · − = the stored repo deck has more'); box.appendChild(note); } return box; }
  const out = $('staleout');
  $('stalego').addEventListener('click', () => { out.innerHTML = ''; const segs = splitDecks($('staletext').value); if (!segs.length){ out.innerHTML = '<div class="metaline2">Nothing to compare — paste an Arena export above.</div>'; return; } const results = segs.map(analyzeOne).filter(Boolean); if (!results.length){ out.innerHTML = '<div class="metaline2">No card lines found in the paste.</div>'; return; } if (results.length > 1){ const drifted = results.filter(r => !r.unmatched && !r.sync); const synced = results.filter(r => !r.unmatched && r.sync).length; const unm = results.filter(r => r.unmatched).length; const s = el('div','staletot'); s.innerHTML = '<b>' + results.length + '</b> decks checked · <span class="stale-sync">' + synced + ' in sync</span> · <span class="stale-drift">' + drifted.length + ' drifted</span>' + (unm?' · <span class="stale-nomatch">'+unm+' unmatched</span>':'') + (drifted.length?'<br>Update in Arena: ' + drifted.map(r => '#'+esc(r.deck.id)+' '+esc(r.deck.name)).join(', '):''); out.appendChild(s); } results.forEach(r => out.appendChild(stalecardEl(r))); });
  $('staleclear').addEventListener('click', () => { $('staletext').value = ''; out.innerHTML = ''; });
})();

// ---------- modal ----------
function modalDeckObj(id){ return D.decks.find(d => d.id === id); }
// ---------- overlay focus management (I-04) ----------
// Escape and the backdrop already closed both overlays, but focus was never moved in,
// never trapped, and never restored — so a keyboard user who opened the modal was left
// tabbing through the page BEHIND it, and on close landed back at the top of the
// document. Now that the ⤢ opener is itself reachable (I-01), that gap is on the path.
let _focusReturn = null;
function _focusables(root){
  return [...root.querySelectorAll(
    'a[href], button, input, select, textarea, [tabindex]:not([tabindex="-1"]), [role="button"], [role="tab"], [role="option"]')]
    .filter(n => !n.disabled && n.offsetParent !== null);
}
function _trapFocus(e){
  // Only while an overlay is up. Tab cycles within it; everything else is untouched.
  if (e.key !== 'Tab') return;
  const root = document.querySelector('.modal, .palette');
  if (!root) return;
  const items = _focusables(root);
  if (!items.length) return;
  const first = items[0], last = items[items.length - 1];
  // If focus escaped the overlay entirely (it starts on <body> after a re-render),
  // pull it back rather than letting Tab walk the page behind the backdrop.
  if (!root.contains(document.activeElement)){ e.preventDefault(); first.focus(); return; }
  if (e.shiftKey && document.activeElement === first){ e.preventDefault(); last.focus(); }
  else if (!e.shiftKey && document.activeElement === last){ e.preventDefault(); first.focus(); }
}
window.addEventListener('keydown', _trapFocus, true);   // capture: run before the app's own keymap

function openModal(id){
  // Remember where focus came from BEFORE the overlay renders, so closing can put it
  // back on the ⤢ (or table row) the user opened it from.
  if (!STATE.modalDeck) _focusReturn = document.activeElement;
  STATE.modalDeck = id;
  renderOverlays();
  const m = document.querySelector('.modal');
  if (m){
    m.setAttribute('role', 'dialog');
    m.setAttribute('aria-modal', 'true');
    const md = modalDeckObj(id);           // an unnamed dialog announces as "dialog" — name it (P-06)
    m.setAttribute('aria-label', md ? ('Deck #' + md.id + ' ' + md.name) : 'Deck details');
    const items = _focusables(m);
    if (items.length) items[0].focus();
  }
}
function closeModal(){
  STATE.modalDeck = '';
  renderOverlays();
  // Restore only if the element is still in the document — a re-render can replace it.
  if (_focusReturn && document.contains(_focusReturn)) _focusReturn.focus();
  _focusReturn = null;
}
function printDeck(d){
  const escp = t => (t||'').replace(/[&<>"]/g, m => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[m]));
  const rows = (d.craft||[]).map(c => '<tr><td>' + escp(c.name) + '</td><td>' + c.rarity + '</td><td>' + (c.decks||0) + '</td><td>' + escp((c.matches||[]).join(', ')) + '</td></tr>').join('');
  const css = 'body{font-family:-apple-system,Segoe UI,Roboto,sans-serif;color:#111;margin:32px;max-width:640px}h1{font-size:20px;margin:0 0 2px}.sub{color:#666;font-size:13px;margin-bottom:18px}table{width:100%;border-collapse:collapse;font-size:13px;margin:8px 0 22px}th,td{text-align:left;padding:6px 8px;border-bottom:1px solid #ddd}th{font-size:11px;text-transform:uppercase;letter-spacing:.06em;color:#666}pre{background:#f4f4f6;padding:12px;border-radius:8px;font-size:12px;white-space:pre-wrap}h2{font-size:13px;text-transform:uppercase;letter-spacing:.08em;color:#666;margin:20px 0 6px}';
  const table = rows ? '<table><thead><tr><th>Card</th><th>WC</th><th>reuse</th><th>matches</th></tr></thead><tbody>' + rows + '</tbody></table>' : '<p>No craft picks.</p>';
  const body = '<h1>' + escp(d.name) + ' <span style="color:#999">#' + d.id + '</span></h1><div class="sub">' + escp(d.format) + ' · ' + d.total + ' cards · to finish: ' + escp(d.wc) + '</div><h2>Craft picks</h2>' + table + '<h2>Arena import</h2><pre>' + escp((d.detail&&d.detail.arena)||'') + '</pre>';
  const auto = '<scr' + 'ipt>window.onload=function(){setTimeout(function(){window.print()},250)}</scr' + 'ipt>';
  const doc = '<!doctype html><html><head><meta charset="utf-8"><title>' + escp(d.name) + ' — craft plan</title><style>' + css + '</style></head><body>' + body + auto + '</body></html>';
  const w = window.open('', '_blank'); if (!w){ toast('Allow pop-ups to print'); return; }
  w.document.open(); w.document.write(doc); w.document.close();
}
function renderOverlays(){
  const host = $('overlays'); host.innerHTML = '';
  if (STATE.paletteOpen) host.appendChild(paletteEl());
  if (STATE.modalDeck){ const d = modalDeckObj(STATE.modalDeck); if (d) host.appendChild(modalEl(d)); }
}
function modalEl(d){
  const ov = el('div','overlay'); ov.style.zIndex = 65; ov.style.alignItems = 'flex-start'; ov.style.padding = '7vh 16px 16px'; ov.style.overflowY = 'auto';
  ov.onclick = closeModal;
  const m = el('div','modal'); m.onclick = e => e.stopPropagation();
  const head = el('div','mhead');
  const left = el('div');
  left.innerHTML = '<h3>' + esc(d.name) + ' <span class="id">#' + esc(d.id) + '</span></h3>'
    + '<div class="msyn">' + esc(d.synopsis || d.archetype || '') + '</div>';
  const meta = el('div','metaline'); meta.style.marginTop = '8px';
  if (d.format){ const f = el('span',null,d.format); f.style.color = 'var(--ink2b)'; meta.appendChild(f); }
  meta.appendChild(pipsRow(d.colors)); meta.appendChild(el('span',null,d.total + ' cards'));
  const bg = deckBadges(d); [...bg.children].forEach(c => meta.appendChild(c));
  left.appendChild(meta); head.appendChild(left);
  const x = a11y(el('span','mx','✕'), {label:'Close'}); x.onclick = closeModal; head.appendChild(x); m.appendChild(head);
  const body = el('div','mbody');
  const tabs = el('div','tabs'); const cur = {k:(STATE._mtab||'craft')}; const bodyIn = el('div');
  const bar = el('div'); bar.style.display='flex'; bar.style.gap='6px'; bar.style.flexWrap='wrap'; bar.style.alignItems='center'; bar.style.marginBottom='12px';
  TABS.forEach(([k,label]) => { const tb = a11y(el('span','tab' + (k===cur.k?' on':''), label), {role:'tab', selected:k===cur.k}); tb.onclick = () => { STATE._mtab = k; cur.k = k; bodyIn.innerHTML=''; bodyIn.appendChild(detailBody(d,k)); [...tabs.children].forEach(z => z.classList.remove('on')); tb.classList.add('on'); }; tabs.appendChild(tb); });
  tablist(tabs, bodyIn, 'Deck ' + d.id + ' analysis tabs (modal)', 'tabpanel-modal');
  bar.appendChild(tabs); bar.appendChild(el('span','grow'));
  const imp = el('button','miniimport','⧉ Import'); imp.onclick = () => writeClip((d.detail&&d.detail.arena)||'', () => toast('#'+d.id+' import copied')); bar.appendChild(imp);
  const prn = el('button','ghostbtn','🖨 Print'); prn.onclick = () => printDeck(d); bar.appendChild(prn);
  body.appendChild(bar); bodyIn.appendChild(detailBody(d, cur.k)); body.appendChild(bodyIn); m.appendChild(body);
  ov.appendChild(m); return ov;
}

// ---------- command palette ----------
function paletteItems(){
  const q = (STATE.paletteQuery||'').toLowerCase().trim();
  const secs = [ {title:'Decks & variants', sub:'jump to section', tag:'§', act:() => jumpTo('sec-decks')},
    {title:'Wildcard priority', sub:'wishlist', tag:'§', act:() => jumpTo('sec-wishlist')},
    {title:'Craft plan', sub:'whole roster', tag:'§', act:() => jumpTo('sec-plan')},
    {title:'Crafting leverage', sub:'most-shared cards', tag:'§', act:() => jumpTo('sec-leverage')},
    {title:'Roster triage', sub:'which decks need a tune', tag:'§', act:() => jumpTo('sec-triage')},
    {title:'Recently edited', sub:'push repo changes to Arena', tag:'§', act:() => jumpTo('sec-recent')},
    {title:'Standard rotation', sub:'what rotates next', tag:'§', act:() => jumpTo('sec-rotation')} ];
  const decks = D.decks.map(d => ({title:d.name + '  #' + d.id, sub:(d.format?d.format+' · ':'') + (d.colors||'—') + ' · ' + (d.buildable?'buildable':(d.wc||'')), tag:'deck', act:() => { STATE.open[d.id] = true; persist(); renderDecks(); setTimeout(() => { const e2 = $('deck-'+d.id); if (e2) window.scrollTo({top:e2.getBoundingClientRect().top + window.scrollY - 82, behavior:'smooth'}); }, 40); }}));
  let items = secs.concat(decks);
  if (q) items = items.filter(it => (it.title + ' ' + it.sub).toLowerCase().includes(q));
  return items;
}
function openPalette(){ if (!STATE.paletteOpen) _focusReturn = document.activeElement; STATE.paletteOpen = true; STATE.paletteQuery = ''; STATE.paletteIndex = 0; renderOverlays(); const p = document.querySelector('.palette'); if (p){ p.setAttribute('role','dialog'); p.setAttribute('aria-modal','true'); } setTimeout(() => { const i = document.querySelector('.palette input'); if (i) i.focus(); }, 20); }
function closePalette(){ STATE.paletteOpen = false; renderOverlays(); if (_focusReturn && document.contains(_focusReturn)) _focusReturn.focus(); _focusReturn = null; }
function paletteEl(){
  const ov = el('div','overlay'); ov.style.alignItems = 'flex-start'; ov.style.padding = '12vh 16px 16px'; ov.onclick = closePalette;
  const p = el('div','palette'); p.onclick = e => e.stopPropagation();
  p.setAttribute('role', 'dialog'); p.setAttribute('aria-modal', 'true'); p.setAttribute('aria-label', 'Jump to a deck or section');
  const top = el('div','pin'); top.innerHTML = '<span style="color:var(--accent);font-size:15px">⌘</span>';
  const inp = el('input'); inp.value = STATE.paletteQuery; inp.placeholder = 'Jump to a deck or section…';
  // A placeholder is a last-resort accessible name: many AT configurations demote it,
  // and it disappears the moment the user types. This is a dialog's only control.
  inp.setAttribute('aria-label', 'Jump to a deck or section');
  inp.setAttribute('role', 'combobox'); inp.setAttribute('aria-controls', 'palette-list'); inp.setAttribute('aria-expanded', 'true'); inp.setAttribute('aria-autocomplete', 'list');
  inp.addEventListener('input', e => { STATE.paletteQuery = e.target.value; STATE.paletteIndex = 0; drawItems(); });
  top.appendChild(inp); top.appendChild(el('span','kbd','esc')); p.appendChild(top);
  const body = el('div','body'); p.appendChild(body);
  // `role=option` rows need a LISTBOX parent, and the input's ↑↓ selection has to be
  // announced through aria-activedescendant — both were missing (BS8 P-06).
  body.id = 'palette-list'; body.setAttribute('role', 'listbox'); body.setAttribute('aria-label', 'Matches');
  function drawItems(){
    const items = paletteItems(); body.innerHTML = '';
    inp.setAttribute('aria-activedescendant', items.length ? 'pitem-' + STATE.paletteIndex : '');
    if (!items.length){ body.appendChild(el('div',null,'No matches')).style.cssText = 'padding:18px;text-align:center;color:var(--ink2);font-size:13px'; return; }
    items.forEach((it,i) => { const row = a11y(el('div','pitem' + (i===STATE.paletteIndex?' sel':'')), {role:'option', selected:i===STATE.paletteIndex}); row.id = 'pitem-' + i; row.innerHTML = '<div style="display:flex;flex-direction:column;gap:1px"><span class="pt">' + esc(it.title) + '</span><span class="ps">' + esc(it.sub) + '</span></div><span class="tag">' + it.tag + '</span>'; row.onmouseenter = () => { STATE.paletteIndex = i; [...body.children].forEach(z => z.classList.remove('sel')); row.classList.add('sel'); }; row.onclick = () => { closePalette(); it.act(); }; body.appendChild(row); });
  }
  drawItems(); p._draw = drawItems;
  const foot = el('div','foot'); foot.innerHTML = '<span>↑↓ navigate</span><span>⏎ open</span><span>esc close</span>'; p.appendChild(foot);
  ov.appendChild(p); return ov;
}

// ---------- header buttons + keyboard ----------
$('btntheme').onclick = () => { STATE.theme = STATE.theme==='dark'?'light':'dark'; document.documentElement.setAttribute('data-theme', STATE.theme); persist(); };
$('btnshare').onclick = () => { const url = location.href.split('#')[0] + buildHash(true).replace(/^ $/,''); writeClip(url, () => toast('View link copied to clipboard')); };
$('btnsync').onclick = () => syncLive(false);
a11y($('palettehint'), {label:'Open command palette'});
$('palettehint').onclick = openPalette;
function jumpTo(id){ const e = $(id); if (e) window.scrollTo({top:e.getBoundingClientRect().top + window.scrollY - 82, behavior:'smooth'}); }
// SELECT included (BS8-20): the Log-a-match deck picker has 115 options and type-ahead
// is how a keyboard user reaches one — `t` toggled the theme instead, `/` yanked focus.
function isTyping(e){ const t = e.target; return t && (t.tagName === 'INPUT' || t.tagName === 'TEXTAREA' || t.tagName === 'SELECT' || t.isContentEditable); }
window.addEventListener('keydown', e => {
  if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'k'){ e.preventDefault(); openPalette(); return; }
  if (STATE.paletteOpen){
    const items = paletteItems();
    if (e.key === 'Escape'){ e.preventDefault(); closePalette(); }
    else if (e.key === 'ArrowDown'){ e.preventDefault(); STATE.paletteIndex = Math.min(items.length-1, STATE.paletteIndex+1); const p = document.querySelector('.palette'); if (p && p._draw) p._draw(); }
    else if (e.key === 'ArrowUp'){ e.preventDefault(); STATE.paletteIndex = Math.max(0, STATE.paletteIndex-1); const p = document.querySelector('.palette'); if (p && p._draw) p._draw(); }
    else if (e.key === 'Enter'){ e.preventDefault(); const it = items[STATE.paletteIndex]; if (it){ closePalette(); it.act(); } }
    return;
  }
  if (STATE.modalDeck && e.key === 'Escape'){ closeModal(); return; }
  if (isTyping(e) || e.metaKey || e.ctrlKey || e.altKey) return;
  if (STATE.gPrefix){ STATE.gPrefix = false; const map = {d:'sec-decks', w:'sec-wishlist', p:'sec-plan'}; if (map[e.key]){ e.preventDefault(); jumpTo(map[e.key]); return; } }
  if (e.key === 'g'){ e.preventDefault(); STATE.gPrefix = true; clearTimeout(window._gt); window._gt = setTimeout(() => STATE.gPrefix = false, 1200); return; }
  if (e.key === 't'){ e.preventDefault(); $('btntheme').click(); return; }
  if (e.key === '/'){ e.preventDefault(); $('deckfilter').focus(); return; }
  if (e.key === '?'){ e.preventDefault(); openPalette(); return; }
});

// ---------- live sync (fixed to Pages index.html) ----------
let syncing = false;
function syncLive(silent){
  if (syncing) return; syncing = true;
  if (!silent) toast('Syncing from GitHub Pages…');
  const re = new RegExp('<scr' + 'ipt id="data"[^>]*>([\\s\\S]*?)</scr' + 'ipt>');
  fetch(LIVE_URL, {cache:'no-store'}).then(r => r.text()).then(html => {
    const m = html.match(re); if (!m) throw new Error('no data block');
    const data = JSON.parse(m[1]);   // JSON.parse un-escapes the island's < automatically
    const fresh = Date.parse((data.generated||'').replace(' ','T'));
    const cur = Date.parse((D.generated||'').replace(' ','T'));
    if (!(fresh > cur)){ syncing = false; if (!silent) toast('Already up to date — ' + esc(D.generated)); return; }
    // Stash the fresher payload and reload; the top-of-script loader prefers it, so
    // every section cleanly re-derives from the new data without a manual re-render.
    // The success toast used to precede the store, so a quota / storage-blocked browser
    // (the island is ~1.9 MB) reloaded onto the same stale snapshot behind "Synced live"
    // (BS8 P-05). Store first; on failure say so and do NOT reload.
    try { sessionStorage.setItem('mtga-live', m[1]); }
    catch(e){ syncing = false; toast('Live sync failed — this browser will not store the fresh snapshot (storage blocked or full); showing last snapshot'); return; }
    syncing = false; toast('Synced live — ' + (data.totals ? data.totals.decks : D.decks.length) + ' decks · reloading');
    setTimeout(() => location.reload(), 450);
  }).catch(e => { console.warn('live sync failed', e); syncing = false; if (!silent) toast('Live sync failed — showing last snapshot'); });
}
// Auto background-sync only when the snapshot is stale (>7 days).
(function(){ const ts = Date.parse((D.generated||'').replace(' ','T')); if (!isNaN(ts) && (Date.now() - ts) > STALE_DAYS*864e5){ const chip = a11y(document.createElement('span'), {label:'Sync from GitHub Pages'}); chip.className = 'stalechip'; chip.textContent = 'stale · sync ⟳'; chip.title = 'Snapshot is over a week old — click to sync'; chip.onclick = () => syncLive(false); $('hsub').appendChild(document.createTextNode(' · ')); $('hsub').appendChild(chip); } })();

$('foot').innerHTML = 'Live snapshot from committed data — hit ⟳ to re-sync from GitHub Pages, or regenerate with <code>python3 scripts/build_dashboard.py</code>. Card previews &amp; links via Scryfall. The judgment calls (craft X or Y, tuning) still live in the chat — this shows state, not decisions.';

// ---------- match logger ----------
// The page is STATIC (GitHub Pages), so this cannot write matches.csv and does not try.
// It queues rows in localStorage under its own key and hands back the exact `--add`
// lines. localStorage is the load-bearing part, not a nicety: the intended use is
// logging a game on a phone mid-session, and without it a tab reload or a backgrounded
// browser silently discards an evening's matches — which is the failure mode that makes
// someone stop trusting the tool.
const LOGKEY = 'mtga-matchlog';
let LOGQ = [];
try { LOGQ = JSON.parse(localStorage.getItem(LOGKEY) || '[]') || []; } catch(e){ LOGQ = []; }
const LOGSEL = { result:'W', play:'' };

function logPersist(){ try { localStorage.setItem(LOGKEY, JSON.stringify(LOGQ)); } catch(e){} }

function logLine(m){
  // Must round-trip through parse_manual's shlex split, so anything with a space is
  // quoted and an embedded quote is stripped rather than escaped — a stray quote would
  // make the whole line unparseable, and losing a note beats losing the match.
  const q = v => { const t = String(v).replace(/"/g,''); return /\s/.test(t) ? '"'+t+'"' : t; };
  let out = m.deck + ' ' + m.result;
  if (m.opp)  out += ' opp=' + q(m.opp);
  if (m.why)  out += ' why=' + m.why;
  if (m.play) out += ' play=' + m.play;
  if (m.date) out += ' date=' + m.date;
  if (m.note) out += ' note=' + q(m.note);
  return out;
}

function logRender(){
  const box = $('logqueue'); if (!box) return;
  box.innerHTML = '';
  LOGQ.forEach((m, i) => {
    const row = el('div','logrow');
    const cls = m.result === 'W' ? 'logw' : (m.result === 'L' ? 'logl' : 'logd');
    const bits = [esc(m.deck)];
    if (m.opp) bits.push('vs ' + esc(m.opp));
    if (m.play) bits.push('on the ' + esc(m.play));
    if (m.why) bits.push('· ' + esc(m.why));
    if (m.note) bits.push('— ' + esc(m.note));
    row.innerHTML = '<span class="' + cls + '">' + esc(m.result) + '</span> <span>' + bits.join(' ') + '</span>';
    // Removing a row leaves focus on the NEXT row's ✕, never on <body> (S-6).
    const x = a11y(el('span','lx','✕'), {label:'Remove this queued match'});
    x.onclick = () => {
      LOGQ.splice(i,1); logPersist(); logRender();
      const next = box.querySelectorAll('.lx');
      (next[Math.min(i, next.length-1)] || $('logadd')).focus();
      toast('Removed — ' + LOGQ.length + ' queued');
    };
    row.appendChild(x);
    box.appendChild(row);
  });
  const out = $('logout');
  if (out) out.value = LOGQ.map(logLine).join('\n');
}

(function initMatchLog(){
  const sec = $('sec-log'); if (!sec) return;
  const dsel = $('logdeck');
  (D.decks || []).slice().sort((a,b) => String(a.id).localeCompare(String(b.id), undefined, {numeric:true}))
    .forEach(d => { const o = document.createElement('option'); o.value = d.id; o.textContent = d.id + ' · ' + d.name; dsel.appendChild(o); });
  const dl = $('logopplist');
  (D.archetypes || []).forEach(a => { const o = document.createElement('option'); o.value = a; dl.appendChild(o); });
  const wsel = $('logwhy');
  wsel.appendChild(new Option('— not recorded —',''));
  Object.entries(D.loss_reasons || {}).forEach(([k,v]) => wsel.appendChild(new Option(k + ' — ' + v, k)));

  function seg(host, values, key){
    host.innerHTML = '';
    values.forEach(([val,label]) => {
      const b = a11y(el('span','segbtn', label), {label:label, pressed:LOGSEL[key] === val});
      b.onclick = () => {
        LOGSEL[key] = (LOGSEL[key] === val && key === 'play') ? '' : val;   // play/draw is clearable
        seg(host, values, key);
        if (key === 'result') syncWhy();
      };
      host.appendChild(b);
    });
  }
  // `why` is meaningless on a non-loss and the CLI REFUSES it there, so the control is
  // disabled rather than left to produce a line that gets rejected on the far side.
  function syncWhy(){
    const isLoss = LOGSEL.result === 'L';
    wsel.disabled = !isLoss;
    if (!isLoss) wsel.value = '';
    $('logwhywrap').style.opacity = isLoss ? '1' : '.45';
  }
  seg($('logresult'), [['W','Win'],['L','Loss'],['D','Draw']], 'result');
  seg($('logplay'), [['play','Play'],['draw','Draw']], 'play');
  syncWhy();

  $('logadd').addEventListener('click', () => {
    if (!dsel.value){ toast('Pick a deck first'); return; }
    LOGQ.push({ deck:dsel.value, result:LOGSEL.result, play:LOGSEL.play,
                opp:$('logopp').value.trim(), why:wsel.disabled ? '' : wsel.value,
                note:$('lognote').value.trim(), date:new Date().toISOString().slice(0,10) });
    logPersist(); logRender();
    $('lognote').value = '';           // the note is per-match; deck and opponent usually repeat
    toast(LOGQ.length + ' match(es) queued');
  });
  $('logcopy').addEventListener('click', async () => {
    if (!LOGQ.length){ toast('Nothing queued yet'); return; }
    const text = LOGQ.map(logLine).join('\n');
    // Clipboard needs a secure context; the published page is HTTPS but a local file://
    // open is not, so failure is expected rather than exceptional — fall back to
    // selecting the textarea so the copy is still one gesture.
    try { await navigator.clipboard.writeText(text); toast('Copied ' + LOGQ.length + ' line(s)'); }
    catch(e){ const o = $('logout'); o.focus(); o.select(); toast('Select-and-copy the box below'); }
  });
  $('logclear').addEventListener('click', () => {
    if (!LOGQ.length){ toast('Queue is already empty'); return; }
    // Confirm, because the queue is the ONLY copy — nothing has reached the repo yet.
    if (!confirm('Discard ' + LOGQ.length + ' queued match(es)? They have not been copied anywhere.')) return;
    LOGQ = []; logPersist(); logRender(); toast('Queue cleared');
  });
  logRender();
})();

// ---------- annotate matches the LOG already recorded ----------
// The paste is read ONLY to identify matches and label them for the human. Every
// annotation this emits is keyed on Arena's matchId and carries no deck, result or
// date — so if this parser got the seat wrong, the worst case is a confusing LABEL,
// never a wrong W/L in matches.csv. The Python parser stays the single source of truth
// for everything the log can answer; this supplies only what it cannot.
const ANNOKEY = 'mtga-annotations';
let ANNO = {};
try { ANNO = JSON.parse(localStorage.getItem(ANNOKEY) || '{}') || {}; } catch(e){ ANNO = {}; }
let ANNOFOUND = [];
function annoPersist(){ try { localStorage.setItem(ANNOKEY, JSON.stringify(ANNO)); } catch(e){} }

function parseLogBlock(text){
  const out = [];
  parseLogBlock.dropped = 0;   // event lines that would not parse (a truncated paste) — BS8-43
  let me = null, deck = '';
  (text || '').split(/\r?\n/).forEach(raw => {
    const m = raw.match(/Match to ([A-Za-z0-9_\-]+)\s*:/);
    if (m) me = m[1];
    if (raw.indexOf('EventSetDeckV3') >= 0){
      const n = raw.replace(/\\/g,'').match(/"Name":"([^"]*)"/);
      if (n && n[1]) deck = n[1];
    }
    if (raw.indexOf('matchGameRoomStateChangedEvent') < 0) return;
    const i = raw.indexOf('{'); if (i < 0) return;
    let d; try { d = JSON.parse(raw.slice(i)); } catch(e){ parseLogBlock.dropped += 1; return; }
    try {
      const info = d.matchGameRoomStateChangedEvent.gameRoomInfo;
      const players = info.gameRoomConfig.reservedPlayers;
      const fin = info.finalMatchResult;
      if (!fin || !fin.matchId) return;
      // No `Match to` header means the local seat is UNKNOWN. Python skips the match
      // outright there; here the row is still useful for annotating, so it is kept with
      // the result shown as '?' — displayed as unknown, never guessed.
      const mine = me ? players.find(p => p.userId === me) : null;
      const winner = (fin.resultList || []).filter(r => r.scope === 'MatchScope_Match').pop();
      // A DRAW has no winning team (Python: `winningTeamId in (None, 0)` → 'D'); it used to
      // label as a LOSS here (BS8-43). The panel emits only the id, so a stored W/L was
      // never at risk — the label the user saw was.
      const wt = winner ? winner.winningTeamId : undefined;
      const res = (mine && winner) ? ((wt == null || wt === 0) ? 'D' : (mine.teamId === wt ? 'W' : 'L')) : '?';
      const opp = players.find(p => !mine || p.userId !== me);
      out.push({ id: fin.matchId, result: res, deck: deck,
                 date: d.timestamp ? new Date(+d.timestamp).toISOString().slice(0,10) : '',
                 oppAvatar: (opp && opp.courseId) ? String(opp.courseId).replace(/^Avatar_Basic_/,'') : '' });
    } catch(e){ /* a state change that is not a completed match */ }
  });
  const seen = new Set();
  return out.filter(m => !seen.has(m.id) && seen.add(m.id));
}

function annoLine(m){
  const a = ANNO[m.id] || {};
  const q = v => { const t = String(v).replace(/"/g,''); return /\s/.test(t) ? '"'+t+'"' : t; };
  const bits = [];
  if (a.opp)  bits.push('opp=' + q(a.opp));
  if (a.why)  bits.push('why=' + a.why);
  if (a.play) bits.push('play=' + a.play);
  if (a.note) bits.push('note=' + q(a.note));
  return bits.length ? m.id + ' ' + bits.join(' ') : '';
}
function annoSync(){
  const box = $('annoline'); if (box) box.value = ANNOFOUND.map(annoLine).filter(Boolean).join('\n');
}

function annoRender(){
  const host = $('annoout'); if (!host) return;
  host.innerHTML = '';
  if (!ANNOFOUND.length){ annoSync(); return; }
  const head = el('div','metaline2', ANNOFOUND.length + ' match(es) found. Fill in what the log could not see — blanks are simply not written.');
  host.appendChild(head);
  ANNOFOUND.forEach(m => {
    const a = ANNO[m.id] = ANNO[m.id] || {};
    const card = el('div','annocard');
    const h = el('div','annohead');
    const cls = m.result === 'W' ? 'logw' : (m.result === 'L' ? 'logl' : 'logd');
    h.innerHTML = '<span class="' + cls + '">' + esc(m.result) + '</span>' +
                  '<b>' + esc(m.deck || 'deck unknown') + '</b>' +
                  '<span class="mid">' + esc(m.date) + ' · ' + esc(m.id.slice(0,8)) + '</span>' +
                  (m.oppAvatar ? '<span class="mid">their avatar: ' + esc(m.oppAvatar) + '</span>' : '');
    card.appendChild(h);
    const g = el('div','annogrid');

    const oppL = el('label','logfield'); oppL.innerHTML = '<span>Opponent</span>';
    const oppI = document.createElement('input');
    oppI.setAttribute('list','logopplist'); oppI.value = a.opp || '';
    oppI.placeholder = 'mono-red'; oppI.setAttribute('aria-label','Opponent archetype for this match');
    oppI.oninput = () => { a.opp = oppI.value.trim(); annoPersist(); annoSync(); };
    oppL.appendChild(oppI); g.appendChild(oppL);

    const whyL = el('label','logfield'); whyL.innerHTML = '<span>Why lost</span>';
    const whyS = document.createElement('select');
    whyS.setAttribute('aria-label','Reason for the loss');
    whyS.appendChild(new Option('— not recorded —',''));
    Object.entries(D.loss_reasons || {}).forEach(([k,v]) => whyS.appendChild(new Option(k + ' — ' + v, k)));
    whyS.value = a.why || '';
    // Same rule the CLI enforces: a loss reason on a non-loss is refused there, so it is
    // not offerable here. '?' counts as non-loss — an unknown result must not invite one.
    whyS.disabled = m.result !== 'L';
    if (whyS.disabled) whyL.style.opacity = '.45';
    whyS.onchange = () => { a.why = whyS.value; annoPersist(); annoSync(); };
    whyL.appendChild(whyS); g.appendChild(whyL);

    const playL = el('div','logfield'); playL.innerHTML = '<span>On the</span>';
    const bar = el('div','segbar'); bar.setAttribute('role','group');
    bar.setAttribute('aria-label','On the play or the draw for this match');
    [['play','Play'],['draw','Draw']].forEach(([val,label]) => {
      const b = a11y(el('span','segbtn', label), {label:label, pressed:a.play === val});
      if (a.play === val) b.classList.add('on');
      b.onclick = () => {
        a.play = (a.play === val) ? '' : val; annoPersist();
        bar.querySelectorAll('.segbtn').forEach((n,i) => {
          const v = i === 0 ? 'play' : 'draw';
          n.classList.toggle('on', a.play === v);
          n.setAttribute('aria-pressed', String(a.play === v));
        });
        annoSync();
      };
      bar.appendChild(b);
    });
    playL.appendChild(bar); g.appendChild(playL);

    const noteL = el('label','logfield logwide'); noteL.innerHTML = '<span>Note</span>';
    const noteI = document.createElement('input');
    noteI.value = a.note || ''; noteI.placeholder = 'optional';
    noteI.setAttribute('aria-label','Free-text note for this match');
    noteI.oninput = () => { a.note = noteI.value.trim(); annoPersist(); annoSync(); };
    noteL.appendChild(noteI); g.appendChild(noteL);

    card.appendChild(g);
    host.appendChild(card);
  });
  annoSync();
}

(function initAnnotate(){
  if (!$('annogo')) return;
  $('annogo').addEventListener('click', () => {
    const found = parseLogBlock($('annotext').value);
    if (parseLogBlock.dropped) toast(parseLogBlock.dropped + ' event line(s) looked TRUNCATED and were skipped — paste the whole line');
    if (!found.length){
      $('annoout').innerHTML = '<div class="metaline2">No completed matches in that paste. It needs the <code>matchGameRoomStateChangedEvent</code> lines — see <code>make matches</code>.</div>';
      ANNOFOUND = []; annoSync(); return;
    }
    ANNOFOUND = found;
    annoRender();
    const unknown = found.filter(m => m.result === '?').length;
    toast(found.length + ' match(es)' + (unknown ? ' · ' + unknown + ' with an unknown seat' : ''));
  });
  $('annocopy').addEventListener('click', async () => {
    const text = ANNOFOUND.map(annoLine).filter(Boolean).join('\n');
    if (!text){ toast('Nothing annotated yet'); return; }
    try { await navigator.clipboard.writeText(text); toast('Copied ' + text.split('\n').length + ' line(s)'); }
    catch(e){ const o = $('annoline'); o.focus(); o.select(); toast('Select-and-copy the box below'); }
  });
  $('annoclear').addEventListener('click', () => {
    if (!confirm('Clear the paste and every annotation typed against it? They have not been copied anywhere.')) return;
    ANNOFOUND.forEach(m => { delete ANNO[m.id]; });
    ANNOFOUND = []; $('annotext').value = ''; annoPersist(); annoRender(); toast('Cleared');
  });
})();

// ---------- collapsible sections + section-nav strip (progressive disclosure) ----------
// ---------- collection search (sec-coll) ----------
// Arena's colour filter is "has ANY of these colours" over colour IDENTITY, so blue +
// white returns every mono-blue and mono-white card too. This searches the owned library
// by the PRINTED COST with an explicit match mode. The data is a separate file
// (collection.json, written by `build_dashboard.py --collection-out` in the Pages
// workflow) fetched the first time the section opens, so the dashboard's own load stays
// the size it was. The four functions below are pure and are run under Node by
// tests/test_dashboard_js.py against the Python-side fixtures.
const COLL_FILE = 'collection.json';
const COLL_DEF = {q:'', cols:'', mode:'all', basis:'cost', mvMin:'', mvMax:'', pips:'', type:'', rar:'', set:'', std:false};
const COLL_TYPES = ['Creature','Instant','Sorcery','Enchantment','Artifact','Planeswalker','Land','Battle','Legendary'];
const COLL_RAR = [['M','Mythic'],['R','Rare'],['U','Uncommon'],['C','Common']];
let COLL = null, collLoading = false, collTimer = 0;
const collSort = {key:'n', dir:1};
const collOpts = {limit:150};

// The colours a card counts as. Cost basis: required pips, both halves of every hybrid
// {W/U}, and the colour of a {2/W} or {U/P} symbol. Identity basis: Color(s) as stored.
function collColorSet(c, basis){
  if (basis === 'id') return new Set([...(c.i||'')]);
  const s = new Set([...(c.s||''), ...(c.o||'')]);
  (c.h||[]).forEach(g => [...g].forEach(x => s.add(x)));
  return s;
}
// sel: a string of selected chips from 'WUBRGC'. C means colourless.
function collMatchColors(c, sel, mode, basis){
  const want = [...(sel||'')].filter(x => 'WUBRG'.includes(x));
  const wantC = (sel||'').includes('C');
  if (!want.length && !wantC) return true;
  const S = collColorSet(c, basis);
  const colorless = S.size === 0;
  if (mode === 'any') return (wantC && colorless) || want.some(x => S.has(x));
  if (!want.length) return colorless;                  // only C chosen: colourless cards
  if (mode === 'within'){
    // Castable by a deck of exactly these colours (colourless always is). On the cost
    // basis a hybrid needs only ONE of its halves, and a {2/W} or {U/P} symbol needs
    // neither — which is the difference between "within" and a plain subset test.
    if (basis === 'id') return [...S].every(x => want.includes(x));
    if (![...(c.s||'')].every(x => want.includes(x))) return false;
    return (c.h||[]).every(g => [...g].some(x => want.includes(x)));
  }
  if (mode === 'exact') return S.size === want.length && want.every(x => S.has(x));
  return want.every(x => S.has(x));                    // 'all'
}
// "UU" -> {U:2}; anything that is not a colour letter is ignored.
function collParsePips(str){
  const o = {};
  [...(str||'').toUpperCase()].forEach(ch => { if ('WUBRG'.includes(ch)) o[ch] = (o[ch]||0) + 1; });
  return o;
}
function collFilter(cards, f){
  f = f || {};
  const q = (f.q||'').trim().toLowerCase();
  const tag = q.match(/^tag:\s*(.+)$/);
  const pips = collParsePips(f.pips);
  const mvMin = (f.mvMin === '' || f.mvMin == null) ? null : +f.mvMin;
  const mvMax = (f.mvMax === '' || f.mvMax == null) ? null : +f.mvMax;
  const typeRe = f.type ? new RegExp('\\b' + f.type + '\\b') : null;
  return cards.filter(c => {
    if (q){
      if (tag){ if (!(c.g||'').toLowerCase().split(/;\s*/).includes(tag[1].trim())) return false; }
      else if (!((c.n||'') + '\n' + (c.t||'') + '\n' + (c.x||'')).toLowerCase().includes(q)) return false;
    }
    if (!collMatchColors(c, f.cols, f.mode || 'all', f.basis || 'cost')) return false;
    if (mvMin != null && !(c.v != null && c.v >= mvMin)) return false;
    if (mvMax != null && !(c.v != null && c.v <= mvMax)) return false;
    if (typeRe && !typeRe.test((c.t||'').split(' // ')[0])) return false;   // the front face's type
    if (f.rar && c.r !== f.rar) return false;
    if (f.set && !(c.e||'').split(',').includes(f.set)) return false;
    if (f.std && !c.l) return false;
    for (const k in pips) if (((c.p||{})[k]||0) < pips[k]) return false;
    return true;
  });
}
function collRender(){
  const host = $('collout'), sum = $('collsum');
  if (!COLL) return;
  const list = collFilter(COLL.cards, STATE.col);
  const capped = list.length > collOpts.limit && !collOpts._exp;
  sum.textContent = list.length + ' of ' + COLL.cards.length + ' owned cards match'
    + (capped ? ' · showing ' + collOpts.limit + ' (sort, or "show all" below)' : '')
    + ' · collection data from ' + COLL.generated;
  host.innerHTML = '';
  if (!list.length){ host.appendChild(el('div','emptymsg','No owned cards match these filters.')); return; }
  const RR = {M:3, R:2, U:1, C:0};
  const rows = list.map(c => ({c, n:c.n, m:c.m||'', t:c.t||'', v:(c.v == null ? -1 : c.v), rr:(c.r in RR ? RR[c.r] : -1), q:c.q||0, d:c.d||0}));
  const cols = [
    {key:'n', label:'Card', node:r => { const s = el('span','', r.n); attachHover(s, r.n); return s; }},
    {key:'m', label:'Cost', cls:'collcost', get:r => r.m || '—'},
    {key:'t', label:'Type', cls:'sg', get:r => r.t.split(' // ')[0]},   // the front face; the back's type adds noise, not a filter
    {key:'v', label:'MV', num:true, get:r => r.v < 0 ? '—' : r.v},
    {key:'rr', label:'Rarity', get:r => r.c.r || '?'},
    {key:'q', label:'Owned', num:true, get:r => r.q},
    {key:'d', label:'In decks', num:true, get:r => r.d || '—'},
  ];
  const box = el('div','wltable'); box.appendChild(sortableTable('wt', cols, rows, collSort, null, collOpts)); host.appendChild(box);
}
function collChanged(){ collOpts._exp = false; persist(); collRender(); }
function collFillSets(){
  const sel = $('collset'); if (!sel || !COLL) return;
  const sets = [...new Set(COLL.cards.flatMap(c => (c.e||'').split(',').filter(Boolean)))].sort();
  sel.innerHTML = '';
  sel.appendChild(new Option('Any set', ''));
  sets.forEach(x => sel.appendChild(new Option(x, x)));
  sel.value = STATE.col.set || '';
}
function collLoad(){
  if (COLL || collLoading) return;
  collLoading = true;
  $('collsum').textContent = 'Loading your collection…';
  // Same-site first (the published page), then the live Pages copy — which is what a
  // dashboard opened from disk reaches, since a file:// page cannot fetch a sibling file.
  const urls = [];
  if (/^https?:$/.test(location.protocol)) urls.push(COLL_FILE);
  urls.push(LIVE_URL + COLL_FILE);
  const tryNext = i => {
    if (i >= urls.length){
      collLoading = false;
      $('collsum').innerHTML = 'Could not load the collection data. It is published with the GitHub Pages site — open <a href="' + LIVE_URL + '">the live dashboard</a>, or build it with <code>python3 scripts/build_dashboard.py --collection-out collection.json</code> and serve this folder over http.';
      return;
    }
    fetch(urls[i], {cache:'no-cache'})
      .then(r => { if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); })
      .then(data => {
        if (!data || !Array.isArray(data.cards)) throw new Error('not collection data');
        COLL = data; collLoading = false; collFillSets(); collRender();
      })
      .catch(e => { console.warn('collection: ' + urls[i] + ' failed', e); tryNext(i + 1); });
  };
  tryNext(0);
}
function secOpened(id){ if (id === 'sec-coll') collLoad(); }
(function collInit(){
  STATE.col = Object.assign({}, COLL_DEF, STATE.col || {});
  if (STATE._collOpen){ STATE.secCollapsed = STATE.secCollapsed || {}; STATE.secCollapsed['sec-coll'] = false; }
  const f = () => STATE.col;
  const chips = $('collcols'), paints = [];
  ['W','U','B','R','G','C'].forEach(c => {
    const chip = a11y(el('span','colchip', c), {label:(c === 'C' ? 'Colourless' : 'Colour ' + c), pressed:f().cols.includes(c)});
    chip.title = c === 'C' ? 'Colourless' : c;
    const paint = () => { const on = f().cols.includes(c); chip.style.background = on?COLBG[c]:'var(--fill)'; chip.style.color = on?COLFG[c]:'var(--ink2)'; chip.style.borderColor = on?COLBG[c]:'var(--line2)'; chip.setAttribute('aria-pressed', String(on)); };
    chip.onclick = () => { const s = f().cols; f().cols = 'WUBRGC'.split('').filter(x => x === c ? !s.includes(c) : s.includes(x)).join(''); paint(); collChanged(); };
    paint(); paints.push(paint); chips.appendChild(chip);
  });
  const ty = $('colltype'); ty.appendChild(new Option('Any type', '')); COLL_TYPES.forEach(t => ty.appendChild(new Option(t, t)));
  const ra = $('collrar'); ra.appendChild(new Option('Any rarity', '')); COLL_RAR.forEach(([k,l]) => ra.appendChild(new Option(l, k)));
  $('collset').appendChild(new Option('Any set', ''));
  const fields = {collq:'q', collmode:'mode', collbasis:'basis', collmvmin:'mvMin', collmvmax:'mvMax', collpips:'pips', colltype:'type', collrar:'rar', collset:'set'};
  const sync = () => { Object.keys(fields).forEach(id => { $(id).value = f()[fields[id]]; }); $('collstd').checked = !!f().std; paints.forEach(p => p()); };
  Object.keys(fields).forEach(id => {
    const node = $(id), key = fields[id];
    const typing = node.tagName === 'INPUT';
    node.addEventListener(typing ? 'input' : 'change', () => {
      f()[key] = node.value;
      if (typing){ clearTimeout(collTimer); collTimer = setTimeout(collChanged, 160); } else collChanged();
    });
  });
  $('collstd').addEventListener('change', e => { f().std = e.target.checked; collChanged(); });
  $('collreset').onclick = () => { STATE.col = Object.assign({}, COLL_DEF); sync(); collChanged(); };
  sync();
})();

// DOM order; 3rd field = default-collapsed. The utility/lookup sections start CLOSED so
// the page opens on the planning views, not a wall of every tool at once.
const SECTIONS = [
  ['sec-find','Finder',true], ['sec-coll','Collection',true], ['sec-triage','Triage',false], ['sec-recent','Recent',true],
  ['sec-stale','Stale',true], ['sec-log','Log match',true], ['sec-builder','Builder',false], ['sec-rotation','Rotation',true], ['sec-decks','Decks',false],
  ['sec-leverage','Leverage',false], ['sec-wishlist','Wishlist',false], ['sec-plan','Craft plan',false],
];
function secIsCollapsed(id, def){ return (STATE.secCollapsed && id in STATE.secCollapsed) ? !!STATE.secCollapsed[id] : def; }
function applyCollapsed(id, collapsed){
  const sec = $(id); if (!sec) return;
  sec.classList.toggle('collapsed', collapsed);
  const car = sec.querySelector('h2.sec .caret'); if (car) car.textContent = collapsed ? '▸' : '▾';
  const chip = document.querySelector('.navchip[data-nav="' + id + '"]'); if (chip) chip.classList.toggle('col', collapsed);
}
(function initSections(){
  const nav = $('secnav');
  STATE.secCollapsed = STATE.secCollapsed || {};
  SECTIONS.forEach(([id,label,def]) => {
    const sec = $(id); if (!sec || sec.style.display === 'none') return;  // skip hidden (e.g. empty wishlist)
    if (nav){
      const chip = a11y(el('span','navchip', label), {label:'Jump to ' + label}); chip.dataset.nav = id;
      chip.onclick = () => { if (sec.classList.contains('collapsed')){ STATE.secCollapsed[id] = false; applyCollapsed(id, false); persist(); } secOpened(id); window.scrollTo({top:sec.getBoundingClientRect().top + window.scrollY - 70, behavior:'smooth'}); };
      nav.appendChild(chip);
    }
    const h = sec.querySelector('h2.sec'); if (!h) return;
    h.classList.add('clik');
    if (!h.querySelector('.caret')) h.appendChild(el('span','caret'));
    const collapsed = secIsCollapsed(id, def);
    STATE.secCollapsed[id] = collapsed;
    applyCollapsed(id, collapsed);
    if (!collapsed) secOpened(id);
    // The section headers are the page's primary navigation — every section collapses
    // through them — and they were <h2> with a bare onclick (I-01). BS2-16 kept the <h2>
    // a heading, but a focusable heading carrying aria-expanded is still not a control:
    // the heading role does not support the state, so a screen reader announced
    // "heading level 2" and nothing else (BS8 P-07). The CONTROL is now a real <button>
    // inside the heading (heading-jump navigation keeps working; the button announces
    // its expanded state); the <h2> itself is no longer focusable.
    const btn = document.createElement('button'); btn.type = 'button'; btn.className = 'secbtn';
    while (h.firstChild) btn.appendChild(h.firstChild);
    h.appendChild(btn); h.tabIndex = -1; h.removeAttribute('role');
    a11y(btn, {label:label + ' section', expanded:!collapsed, role:null, native:true});  // keep the <h2> a heading
    btn.setAttribute('aria-controls', id);
    btn.onclick = () => { const c = !sec.classList.contains('collapsed'); STATE.secCollapsed[id] = c; applyCollapsed(id, c); btn.setAttribute('aria-expanded', String(!c)); persist(); if (!c) secOpened(id); };
  });
  // scroll-spy: highlight the nav chip of the last section scrolled past
  const ids = SECTIONS.map(s => s[0]).filter(id => { const e = $(id); return e && e.style.display !== 'none'; });
  function spy(){
    let cur = ids[0];
    ids.forEach(id => { if ($(id).getBoundingClientRect().top - 88 <= 0) cur = id; });
    document.querySelectorAll('.navchip').forEach(c => c.classList.toggle('active', c.dataset.nav === cur));
  }
  window.addEventListener('scroll', () => { if (window._spyRAF) return; window._spyRAF = requestAnimationFrame(() => { window._spyRAF = 0; spy(); }); }, {passive:true});
  spy();
})();

// ---------- init ----------
// (Prefs were restored at the top, so every section above already rendered with saved
// state.) Deep-link: scroll to a linked deck once the grid is in the DOM.
if (STATE._jump){ setTimeout(() => {
  let e2 = $('deck-' + STATE._jump);
  const jd = (D.decks||[]).find(d => d.id === STATE._jump);
  if (!e2 && jd && jd.core) e2 = $('deck-' + jd.core);          // a nested variant → its family card
  if (e2) window.scrollTo({top:e2.getBoundingClientRect().top + window.scrollY - 82, behavior:'smooth'});
  if (jd && jd.variant) openModal(jd.id);                        // open the variant's full detail
}, 150); }
</script>
</body>
</html>
"""


_LIGHT_BLOCK_RE = re.compile(r'\n  \[data-theme="light"\] \{\n(.*?)\n  \}', re.S)


# --- Collection search (the "Collection" section) --------------------------------- #
# Arena's own colour filter answers "has ANY of these colours", so W+U returns mono-W,
# mono-U and W/U cards together, and it reads colour IDENTITY rather than the cost. The
# Collection section searches the owned library by the PRINTED MANA COST instead, with a
# match mode (all of / exactly / castable within / any of). Its data is a SEPARATE file
# the page fetches on first open, because embedding ~1.4 MB of card text in the
# dashboard island would put every phone load past 4 MB for a section most visits never
# open.
_COST_SYM_RE = re.compile(r"\{([^}]+)\}")
_WUBRG = "WUBRG"


def cost_colors(cost):
    """The colour facts of a PRINTED mana cost, for the Collection search.

    Returns ``(strict, hybrid, soft, pips)``:
      strict — colours some symbol REQUIRES ({U}), across every castable face;
      hybrid — one sorted colour string per true hybrid symbol ({W/U} -> "WU"); either
               half pays it;
      soft   — colours in a symbol payable WITHOUT that colour ({2/W}, {U/P}); the card
               reads as that colour but a deck without it can still cast it;
      pips   — {colour: count} of strict pips on the FRONT face only — the face you cast
               (G-02/G-43), so "at least UU" means the cost you actually pay.

    Colour membership reads EVERY castable face, deliberately unlike the castability
    models' front-face rule: a search for "blue AND white cards" should find a split card
    whose two halves are blue and white. A transform DFC's back has no cost, so only
    castable faces contribute. Colour IDENTITY is a separate field; never derive one from
    the other (INV-05)."""
    strict, hybrid, soft, pips = set(), [], set(), {}
    for face_i, face in enumerate((cost or "").split(" // ")):
        for sym in _COST_SYM_RE.findall(face):
            s = sym.upper()
            if "/" in s:
                parts = s.split("/")
                cols = [p for p in parts if p in _WUBRG]
                if not cols:
                    continue
                if len(cols) == len(parts):
                    hybrid.append("".join(sorted(set(cols), key=_WUBRG.index)))
                else:
                    soft.update(cols)
            elif s in _WUBRG:
                strict.add(s)
                if face_i == 0:
                    pips[s] = pips.get(s, 0) + 1
    order = lambda cs: "".join(sorted(cs, key=_WUBRG.index))
    return order(strict), hybrid, order(soft - strict), pips


def collection_payload():
    """The owned library as search records for the Collection section.

    One record per CARD, not per printing: copies are fungible across printings, so the
    quantity is the sum over every printing (CLAUDE.md, "Owned copies are fungible"), and
    a DFC stored under both its front and its full name is ONE card (BS6-01) — keyed on
    the front face, displayed under the longest stored spelling. Compact keys keep the
    file small; the page's search code is the only reader."""
    from lib import card_colors
    _, rows = load_rows(DEFAULT_CSV)
    mana = deckmod.load_mana()
    rarities = deckmod.load_rarities()
    legal = deckmod.load_legalities()
    meta = deckmod.load_card_meta()
    carddata = deckmod.load_card_data()
    front = lambda n: n.split(" // ")[0].strip().lower()

    in_decks = {}
    for d in deckmod.roster_decks():
        try:
            _m, cards = deckmod.parse_deck_file(d["path"])
        except Exception:                      # a malformed deck is INV-04's business
            continue
        for _q, n, _s, _c in cards:
            in_decks.setdefault(front(n), set()).add(d["id"])

    recs = {}
    for r in rows:
        name = (r.get("Card Name") or "").strip()
        if not name:
            continue
        k = front(name)
        rec = recs.get(k)
        if rec is None:
            rec = recs[k] = {"n": name, "qty": 0, "sets": [], "row": r}
        elif len(name) > len(rec["n"]):
            rec["n"] = name
        try:
            rec["qty"] += int(r.get("Quantity Owned") or 0)
        except ValueError:
            pass
        sc = (r.get("Set Code") or "").strip().upper()
        if sc and sc not in rec["sets"]:
            rec["sets"].append(sc)

    out = []
    for k, rec in recs.items():
        r, name = rec["row"], rec["n"]
        nl = name.lower()
        cost, mv = mana.get(nl) or mana.get(k) or ("", None)
        strict, hybrid, soft, pips = cost_colors(cost)
        cd = carddata.get(nl) or carddata.get(k) or {}
        text = (r.get("Card Text") or "").strip() or (cd.get("text") or "")
        typ = (r.get("Type") or "").strip() or (cd.get("type") or "")
        tags = (meta.get(nl) or meta.get(k) or {}).get("synergies") or []
        rec_out = {
            "n": name, "t": typ, "x": text, "m": cost, "v": mv,
            "s": strict, "h": hybrid, "o": soft, "p": pips,
            "i": "".join(c for c in _WUBRG if c in card_colors(r.get("Color(s)") or "")),
            "r": (rarities.get(nl) or rarities.get(k) or "?"),
            "e": ",".join(rec["sets"]), "q": rec["qty"],
            "g": "; ".join(tags),
            "d": len(in_decks.get(k, ())),
            "l": "standard" in (legal.get(nl) or legal.get(k) or set()),
        }
        out.append(rec_out)
    out.sort(key=lambda c: c["n"].lower())
    return {"generated": time.strftime("%Y-%m-%d %H:%M"), "count": len(out), "cards": out}


def _with_light_scheme_fallback(template):
    """Emit every `[data-theme="light"] { … }` token block a second time under
    `@media (prefers-color-scheme: light) { :root:not([data-theme="dark"]) { … } }`, so a
    light-OS visit paints light BEFORE any script runs and with scripts blocked (BS8
    P-04). One definition of the light palette — the template's — copied at build time,
    never a second hand-kept block (the drift shape G-72 records for the editor pages)."""
    blocks = _LIGHT_BLOCK_RE.findall(template)
    if not blocks:
        return template
    fallback = "".join(
        "\n  @media (prefers-color-scheme: light) {\n    :root:not([data-theme=\"dark\"]) {\n"
        + body + "\n    }\n  }" for body in blocks)
    marker = "\n  * { box-sizing:border-box; }"
    assert marker in template, "light-scheme fallback anchor moved"
    return template.replace(marker, fallback + marker, 1)


def main():
    ap = argparse.ArgumentParser(description="Render the roster dashboard (dashboard.html).")
    ap.add_argument("--out", default=OUT)
    ap.add_argument("--collection-out", metavar="FILE",
                    help="also write the Collection section's search data (JSON) to FILE. "
                         "The Pages workflow publishes it beside the dashboard; the page "
                         "fetches it the first time the section is opened.")
    args = ap.parse_args()

    if args.collection_out:
        coll = collection_payload()
        body = json.dumps(coll, ensure_ascii=False, separators=(",", ":"))
        atomic_write(args.collection_out, lambda fh: fh.write(body), backup=False)
        print(f"Wrote {args.collection_out}: {coll['count']} cards.")

    eprint("Collecting deck analysis (offline)...")
    payload = collect()
    data_json = json.dumps(payload, ensure_ascii=False).replace("<", "\\u003c")
    html = _with_light_scheme_fallback(TEMPLATE).replace("__DATA__", data_json)
    # atomic_write, not a plain open() — a crash mid-write would otherwise leave a
    # truncated dashboard.html that still exists (broad-scan F-10). Matters more here
    # than for the gallery: the Pages workflow writes this straight into _site/, and a
    # half-written page would deploy. backup=False — fully derived and regenerable.
    atomic_write(args.out, lambda fh: fh.write(html), backup=False)
    t = payload["totals"]
    print(f"Wrote {args.out}: {t['decks']} decks ({t['buildable']} buildable), "
          f"{t['printings']} printings.")

    # Aggregate self-check (audit A6): per-deck analysis errors are tolerated — one
    # bad card must not fail the whole build (that's why _capture swallows them) — but
    # a WHOLESALE failure (analysis erroring for a majority of decks, i.e. a real
    # deck.py cmd_* regression) must NOT deploy as a green success. Mirror
    # build_gallery.py: the file is still written for inspection, but say so plainly
    # and exit non-zero so CI/Pages doesn't publish a page of "[analysis error]" panels.
    MARK = "[analysis error"
    err_decks = [d["id"] for d in payload["decks"]
                 if any(MARK in (d.get("detail", {}).get(k) or "")
                        for k in ("legal", "cuts", "arena"))]
    ndecks = len(payload["decks"])
    if ndecks and len(err_decks) * 2 >= ndecks:
        eprint(f"WARN:  deck analysis failed for {len(err_decks)}/{ndecks} decks "
               f"(e.g. {', '.join(err_decks[:6])}) — a deck.py command likely regressed. "
               f"The dashboard was written but is DEGRADED; refusing to report success.")
        return 1
    # SUB-MAJORITY, and it had no voice at all (BS9-04). The threshold above is the
    # DEPLOY gate: below half, the build returned 0 and printed NOTHING, so 1-49% of the
    # roster — up to 57 decks — could publish `[analysis error]` panels to Pages under a
    # green build with silent output. The craft sibling twenty lines down has had BOTH
    # halves since BS5-05: the same majority refusal AND an `if craft_bad:` line for the
    # smaller case. Two functions answering "did this degrade?" for the text panels and
    # for the craft table, and only one of them said anything below the threshold — the
    # G-45 shape ("when two functions answer the same question, diff their filters").
    # Warn, do not fail: a handful of degraded panels is worth publishing around, and
    # promoting it to a non-zero exit would block the deploy on one bad card.
    if err_decks:
        eprint(f"WARN:  deck analysis failed for {len(err_decks)}/{ndecks} deck(s): "
               f"{', '.join(err_decks[:6])}" + (" …" if len(err_decks) > 6 else "")
               + " — those panels will publish reading `[analysis error]`. Run "
                 "`python3 scripts/deck.py legal|cuts|arena <id>` on one to see why.")
    # The FOURTH analysis payload. The scan above covers the three `detail` text panels
    # and has never covered `craft`, which is built by a different function with its own
    # try/except — so a roster-wide `suggest_scored` regression published an empty craft
    # table under a green build, reading as "nothing to craft" rather than "the
    # recommender is broken" (BS5-05). Same majority threshold and same posture: the file
    # is still written for inspection, but success is not reported.
    # The three ROSTER-level panels the per-deck scan above cannot see (BS11-49): the
    # craft plan is a `_capture` of `cmd_wildcards` (so it fails as an `[analysis error`
    # string), while the wishlist and rotation builders catch their own exceptions. Each
    # is one panel, so a failure WARNS and publishes around it, like the sub-majority case.
    roster_bad = []
    if MARK in (payload.get("roster_plan") or ""):
        roster_bad.append("roster craft plan (deck.py wildcards)")
    if payload.get("wishlist_error"):
        roster_bad.append(f"wishlist ranking ({payload['wishlist_error']})")
    if (payload.get("rotation") or {}).get("error"):
        roster_bad.append(f"rotation ({payload['rotation']['error']})")
    for what in roster_bad:
        eprint(f"WARN:  {what} failed — that panel will publish reading an error.")
    craft_bad = payload.get("_craft_problems") or []
    if ndecks and len(craft_bad) * 2 >= ndecks:
        eprint(f"WARN:  craft picks failed for {len(craft_bad)}/{ndecks} decks "
               f"(e.g. {'; '.join(craft_bad[:3])}) — suggest_scored likely regressed, or "
               f"card-pool.csv is unusable. The dashboard was written but its craft tables "
               f"are EMPTY; refusing to report success.")
        return 1
    if craft_bad:
        eprint(f"WARN:  craft picks unavailable for {len(craft_bad)} deck(s): "
               f"{'; '.join(craft_bad[:6])}"
               + (" …" if len(craft_bad) > 6 else ""))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
