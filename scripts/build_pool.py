#!/usr/bin/env python3
"""Build card-pool.csv — an Arena card reference for deck-building.

This is the pool of cards you could play/craft, separate from card-library.csv
(what you own). It's pulled from Scryfall's `game:arena` filter and, by default,
restricted to Standard-legal cards. Each row carries a Rarity column (the
wildcard cost of anything you don't yet own) and a Legalities column (a
`;`-joined list of formats the card is legal in) so tools can filter a
suggestion to a deck's format — `deck.py suggest` does this by default.

The pool is regenerable — rerun after a new set releases (or to change scope).
Ownership is not stored here; pool.py computes it by joining against
card-library.csv, so this file stays a pure reference.

Usage:
    python3 scripts/build_pool.py                 # Standard-legal Arena cards
    python3 scripts/build_pool.py --all           # every Arena-craftable card
    python3 scripts/build_pool.py --query "game:arena legal:pioneer"
    python3 scripts/build_pool.py --out other.csv

Needs outbound access to api.scryfall.com. No API key required.
"""

import argparse
import csv
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

from lib import (REPO_ROOT, DEFAULT_CSV, eprint, atomic_write, csv_schema_error,
                 load_rows, orphaned_printings)
from enrich import color_shorthand, oracle_fields
from tag_synergies import tags_for
import scryfall
from scryfall import ScryfallUnavailable, NotFound

POOL_PATH = os.path.join(REPO_ROOT, "card-pool.csv")
# Sidecar stamping when the pool was last built, so `deck.py suggest` can warn that
# Standard legality may be stale (cards rotate on a schedule) and prompt a rebuild.
POOL_BUILD_STAMP = os.path.join(REPO_ROOT, "card-pool.build")
POOL_HEADER = ["Card Name", "Type", "Card Text", "Color(s)", "Synergies",
               "Set Code", "Collector #", "Rarity", "Legalities", "Released",
               "Power", "Toughness"]
SEARCH_URL = "https://api.scryfall.com/cards/search"

# A PRINTING FROM A SET THAT HAS NOT BEEN RELEASED MUST NOT ENTER THE POOL.
# Scryfall indexes previewed cards the moment they are spoiled, and `unique=cards`
# returns the NEWEST printing — so a reprint in a spoiled set silently became the only
# printing this file holds. Measured 2026-08-24: `!"Watery Grave"` resolved to TRK
# (released 2026-11-13) while its EOE and GRN printings were discarded, and since
# `deck.py resolve` is the MANDATED source of deck-line printings (G-65), 109 deck lines
# across 47 decks were written against a set three months out. Two of them round-tripped
# through an Arena export into `card-library.csv`, so ownership recorded an unreleased
# printing too.
#
# `date<=now` is load-bearing as the literal token `now`, NOT a formatted date. The
# freshness reuse below compares `stamp_query == query`, so a query string carrying
# today's date would differ every day and force a full ~4-minute refetch on every
# `make refresh` — turning a correctness fix into a permanent tax, which is how a
# useful signal becomes one an operator waves through (the K-01 shape).
#
# Scope note: a caller-supplied `--query` is NOT rewritten. It is an explicit request
# for a specific scope, and silently editing it would defeat the reason to pass one;
# `--query` owns its own date bound.
RELEASED_ONLY = "date<=now"
QUERY_ALL = f"game:arena {RELEASED_ONLY}"
QUERY_STANDARD = f"game:arena legal:standard {RELEASED_ONLY}"

# Formats worth tracking for deck-building (Arena formats + the major paper
# ones). The Legalities column stores a `;`-joined subset of these in which the
# card is legal, so tools can filter a suggestion to a deck's format.
POOL_FORMATS = ["standard", "pioneer", "modern", "legacy", "vintage", "pauper",
                "historic", "timeless", "alchemy", "explorer", "brawl"]


def legalities_str(card):
    """`;`-joined POOL_FORMATS the card is legal (or restricted) in."""
    leg = card.get("legalities", {})
    return ";".join(f for f in POOL_FORMATS if leg.get(f) in ("legal", "restricted"))


def _get(url):
    """Fetch a Scryfall URL as JSON via the shared resilient client (retries
    429/5xx/timeout; raises ScryfallUnavailable on give-up)."""
    return scryfall.get_json(url)


def fetch_all(query):
    """Fetch every card matching a Scryfall query (unique by card)."""
    cards = []
    url = f"{SEARCH_URL}?{urllib.parse.urlencode({'q': query, 'unique': 'cards'})}"
    while url:
        data = _get(url)
        cards += data.get("data", [])
        eprint(f"       fetched {len(cards)} / {data.get('total_cards', '?')}")
        url = data.get("next_page") if data.get("has_more") else None
        time.sleep(0.1)
    return cards


DECK_LINE_RE = re.compile(r"^\s*\d+\s+(.+?)\s+\(([A-Za-z0-9]+)\)\s+(\S+)")


def orphan_report(cards, library_path=DEFAULT_CSV, decks_dir=None):
    """Lines warning that a REFETCH dropped a printing the repo still holds (G-79).

    The pool keys one printing per card, and a refetch can MOVE it: on 2026-12-01 Scryfall
    stopped listing three Mystery Booster Commander (MBC) reprints as Arena printings, so
    the rebuilt pool carried no MBC row and INV-01b went red on an owned `(MBC) 64` with no
    hint why. This names each library row and deck line whose Set Code the NEW pool lacks,
    with the pool's printing and the command that re-keys it. Report-only: the pool is
    still written, because Scryfall is the reference for what Arena prints."""
    pool_rows = [{"Card Name": c.get("name", ""), "Set Code": c.get("set", "").upper(),
                  "Collector #": c.get("collector_number", "")} for c in cards]
    lines, rows, orphans = [], [], []
    if os.path.exists(library_path):
        _, rows = load_rows(library_path)
        orphans = orphaned_printings(pool_rows, rows)
    for o in orphans:
        to = f"({o['pool_set']}) {o['pool_cn']}" if o["pool_set"] else "no pool printing at all"
        lines.append(f"  library: {o['name']} ({o['set']}) {o['cn']} -> {to}")
    pool_sets = {r["Set Code"].lower() for r in pool_rows if r["Set Code"]}
    # A deck line passes INV-04 on a set code the pool OR the library holds — but not on
    # one the repoint above is about to take out of the library.
    lib_sets = ({(r.get("Set Code") or "").strip().lower() for r in rows}
                - {o["set"].lower() for o in orphans})
    decks_dir = decks_dir or os.path.join(REPO_ROOT, "decks")
    deck_hits = []
    for root, _dirs, files in os.walk(decks_dir):
        for fn in sorted(files):
            if not fn.endswith(".txt"):
                continue
            path = os.path.join(root, fn)
            with open(path, encoding="utf-8") as fh:
                for ln in fh:
                    m = DECK_LINE_RE.match(ln)
                    if m and m.group(2).lower() not in pool_sets | lib_sets:
                        deck_hits.append(f"  deck: {os.path.relpath(path, REPO_ROOT)}: "
                                         f"{m.group(1)} ({m.group(2).upper()}) {m.group(3)}")
    lines += sorted(deck_hits)
    if not lines:
        return []
    return (["WARNING: the new pool no longer carries these printings (INV-01b / INV-04 will "
             "fail until they are re-keyed):"] + lines
            + ["  repair: python3 scripts/enrich.py --repoint (library, dry run with "
               "--dry-run), then python3 scripts/deck.py resolve --fix <id> --apply (decks)"])


def corpus_keyword_frequencies(cards):
    """({keyword_lower: distinct cards carrying it}, corpus size) over the cards being
    tagged — the population the noise floor should actually be judged against.

    `tags_for` otherwise scores it from card-mana.csv, which `make refresh` rebuilds at
    step 3, one step AFTER this builder runs. See `tags_for`'s docstring for the measured
    consequence; the short version is that a keyword absent from the stale mana file reads
    as frequency 0, which `is_noise_keyword` treats as NOT noise, so every keyword unique
    to a card added in the same run earned a bare tag for at least one cycle.

    DISTINCT CARDS, not rows — the same unit `keyword_frequencies` counts, and the K-08
    trap in the other direction: Scryfall returns one object per card with a DFC named
    `Front // Back`, so a set of names is already per-card, but it is built explicitly so
    a future `unique=prints` query cannot silently double-count a keyword over the floor.
    """
    seen = {}
    for c in cards:
        name = (c.get("name") or "").strip()
        if not name:
            continue
        for kw in (c.get("keywords") or []):
            k = (kw or "").strip().lower()
            if k:
                seen.setdefault(k, set()).add(name)
    return {k: len(v) for k, v in seen.items()}, len({
        (c.get("name") or "").strip() for c in cards if (c.get("name") or "").strip()})


def row_for(card, freq=None, corpus=None):
    type_line, text = oracle_fields(card)
    tags = tags_for({"Type": type_line, "Card Text": text}, card.get("keywords"),
                    freq, corpus)
    return {
        "Card Name": card.get("name", ""),
        "Type": type_line,
        "Card Text": text,
        "Color(s)": color_shorthand(card),
        "Synergies": "; ".join(tags),
        "Set Code": card.get("set", "").upper(),
        "Collector #": card.get("collector_number", ""),
        "Rarity": card.get("rarity", "").capitalize(),
        "Legalities": legalities_str(card),
        # Set release date (YYYY-MM-DD) — feeds deck.py suggest's rotation-risk flag
        # (Standard holds ~the last 3 years of sets).
        "Released": card.get("released_at", ""),
        # Base printed power/toughness, front face for a DFC. Kept as the RAW string,
        # never coerced to an int: Magic prints `*`, `1+*`, `X` and `∞`, and rounding
        # those to a number would invent a fact. `lib.card_power()` parses it and
        # returns None for anything non-numeric, so a caller has to handle "unknown".
        #
        # Why this exists: nothing in the repo stored P/T, so a whole class of card was
        # ungradeable by ANY tool — "whenever a creature with power 4 or greater enters,
        # draw a card" (Garruk's Uprising), Doran-style toughness-matters payoffs, and
        # "power 4 or greater" conditions generally. Grading those had to be done by
        # hand, and it produced a real mis-read: Mossborn Hydra looks like a big body but
        # is printed 0/0 and enters with one counter, so it does NOT trigger Garruk.
        **_pt_fields(card),
    }


def _pt_fields(card):
    """{'Power': str, 'Toughness': str} for a card, using the FRONT face of a DFC (the
    same convention build_mana.py uses for mana cost). Empty strings for a noncreature."""
    p, t = card.get("power"), card.get("toughness")
    if p is None and t is None:
        faces = card.get("card_faces") or []
        if faces:
            p, t = faces[0].get("power"), faces[0].get("toughness")
    return {"Power": "" if p is None else str(p), "Toughness": "" if t is None else str(t)}


FRESH_DAYS = 7          # a pool younger than this is reused unless --refetch


def tagger_fingerprint():
    """Hash of every file `tags_for()`'s OUTPUT depends on. Recorded in the build stamp so
    a tag-pattern edit defeats the freshness reuse: K-10 mandates `build_pool.py --all`
    after one, and the reuse made that mandated command a silent no-op for up to a week
    (broad-scan BS2-23). Returns "" when unreadable, which compares equal to nothing and
    so never forces a rebuild on its own.

    It hashed `tag_synergies.py` ALONE, which is not the full dependency: `tags_for` reads
    `deck.ENGINE_THEMES` through `_engine_keywords` → `is_noise_keyword`, so an
    ENGINE_THEMES edit changes pool tags without defeating the reuse — the same blind-spot
    shape BS2-23 fixed, one module further out (BS4-37).

    BS4-37 then hashed deck.py AS A WHOLE, reasoning that a narrower hash would need a
    hand-kept list of the attributes the tagger reaches. The cost was described as "an
    occasional unnecessary rebuild" and measured as anything but: deck.py changes in
    essentially every cycle, so the pool read STALE after almost every session — it was
    stale on 2026-08-12 purely because unrelated `similar` and buildability edits had
    landed — forcing a ~4-minute full refetch of 15.9k cards for a reason that was almost
    never real. A signal that cries wolf every cycle is one an operator learns to wave
    through, which is the same "standing warning nobody acts on" failure K-01 records.

    So the hash reads the VALUE the tagger actually consumes, not the file that holds it.
    That is not a hand-kept registry: `_engine_keywords` reads exactly one attribute, and
    if it ever reads a second, the fix is to add it here — a one-line, visible dependency,
    versus a coarse hash whose false positives hide the true ones. Canonicalised with
    `sort_keys` so the fingerprint cannot itself become order-dependent (the leaves are
    lists today, but a future set would silently make this hash-seed dependent — the exact
    G-54 shape, in the mechanism meant to detect change).

    card-mana.csv is NOT a dependency (it used to be — its keyword frequencies fed the
    noise floor, so a keyword crossing the one-card floor was invisible to this hash).
    Since 2026-09-09 the floor is scored against the build's OWN fetched corpus (G-18;
    see the "Score the keyword noise floor" comment in `main`), so nothing outside these
    hashed values changes the tags and there is nothing left for `--refetch` to cover on
    that account."""
    import hashlib
    here = os.path.dirname(os.path.abspath(__file__))
    h = hashlib.sha1()
    try:
        with open(os.path.join(here, "tag_synergies.py"), "rb") as fh:
            h.update(fh.read())
    except OSError:
        return ""
    # The one thing `tags_for` reads out of deck.py (via tag_synergies._engine_keywords).
    try:
        import json
        import deck as _dk
        h.update(json.dumps(getattr(_dk, "ENGINE_THEMES", {}),
                            sort_keys=True, default=str).encode("utf-8"))
        # Two more inputs a pool ROW depends on that the bytes above do not hold
        # (broad-scan BS11-26): `tags_for` strips reminder text with `lib.REMINDER_RE`,
        # which moved INTO lib.py, so a reminder-regex edit re-tags the pool while this
        # hash stayed the same; and `row_for`'s Legalities cell is POOL_FORMATS-joined.
        import lib as _lib
        h.update(_lib.REMINDER_RE.pattern.encode("utf-8"))
        h.update(json.dumps(POOL_FORMATS).encode("utf-8"))
    except Exception:
        # Unreadable => UNKNOWN, and unknown must not silently mean "unchanged": returning
        # "" makes the stamp compare unequal to nothing and rebuild, the conservative
        # direction (and the same one the OSError above takes).
        return ""
    return h.hexdigest()[:16]


def read_stamp():
    """(iso_date, query, tag_fingerprint) from the card-pool.build sidecar.

    The sidecar has always held the build DATE on its first line; the QUERY is a second
    line added for the freshness check. `deck.pool_staleness_days` reads `[:10]` of the
    stripped file, so the date must stay first — that keeps the older reader working
    unchanged.
    """
    if not os.path.exists(POOL_BUILD_STAMP):
        return None, None, None
    try:
        lines = open(POOL_BUILD_STAMP, encoding="utf-8").read().splitlines()
    except OSError:
        return None, None, None
    date = (lines[0].strip() if lines else "") or None
    # Line 3 (optional) is the tag-pattern fingerprint — absent in a stamp written
    # before BS2-23, which reads as "unknown" and must NOT force a rebuild.
    # A BLANK third line is UNKNOWN too, never a fingerprint: a run whose fingerprint
    # failed stamped "", and "" == "" then read as "tags unchanged" and reused the pool
    # forever — the opposite of the rule the comment in `tagger_fingerprint` states
    # (broad-scan BS11-26).
    return (date, (lines[1].strip() if len(lines) > 1 else None),
            ((lines[2].strip() or None) if len(lines) > 2 else None))


def stamp_age_days(date):
    if not date:
        return None
    try:
        import datetime
        return (datetime.date.today()
                - datetime.date.fromisoformat(date[:10])).days
    except Exception:
        return None


def main():
    ap = argparse.ArgumentParser(description="Build the Arena card-pool reference.")
    ap.add_argument("--query", help="custom Scryfall query (overrides --all)")
    ap.add_argument("--all", action="store_true", help="every Arena card (not just Standard)")
    ap.add_argument("--out", default=POOL_PATH)
    ap.add_argument("--allow-shrink", action="store_true",
                    help="permit overwriting even when the new pool is empty or far "
                         "smaller than the existing file (a deliberate narrow --query)")
    ap.add_argument("--refetch", action="store_true",
                    help="rebuild even when the existing pool is still fresh")
    ap.add_argument("--max-age", type=int, default=FRESH_DAYS, metavar="DAYS",
                    help=f"reuse a pool built within this many days (default "
                         f"{FRESH_DAYS}; 0 always rebuilds)")
    args = ap.parse_args()
    # The MIRROR of F-02 (broad-scan Batch G). lib.csv_schema_error closed "a library
    # writer pointed at a derived file"; nothing closed the other direction, so
    # `--out card-library.csv` would overwrite the inventory with THIS builder's
    # header — and the shrink guard cannot object, because 15.9k rows over 2,085 is
    # GROWTH. Refuse UP FRONT, before any Scryfall traffic, the way enrich.py does
    # (tests/test_enrich.py pins that ordering for F-02 itself).
    problem = csv_schema_error(args.out, POOL_HEADER)
    if problem:
        eprint(f"ERROR: {problem}")
        return 1

    query = args.query or (QUERY_ALL if args.all else QUERY_STANDARD)

    # FRESHNESS SKIP — the whole cost of this tool is the paginated fetch: measured
    # 222.5s of a 224.3s run (99%), 91 pages at ~2.4s each, against 1.8s to derive every
    # row. So the only lever is not fetching.
    #
    # Skipping is CORRECT, not just fast, because this file is the whole Arena card pool
    # and is INDEPENDENT OF WHAT YOU OWN. The motivating case — `make refresh` after an
    # ingest — changes the LIBRARY; the pool is unaffected, so re-fetching 15.9k cards
    # to write out the same rows was pure waste.
    #
    # What genuinely does go stale is `Legalities` (rotation, bans, Alchemy rebalances)
    # and the arrival of a new SET, which is why this is a time window rather than a
    # blanket reuse: past --max-age it always rebuilds. `deck.pool_staleness_days` and
    # `suggest`'s stale-pool warning already exist for exactly this question, so the
    # freshness notion is established here, not invented.
    #
    # The recorded QUERY must match too. `--all` and the Standard-only default produce
    # different files, and reusing a Standard-scoped pool for an `--all` request would
    # silently freeze the wrong scope — the shrink guard below catches a shrink, but it
    # cannot see that the file answers a different question.
    #
    # ...and the pool's `Synergies` must not be stale either (broad-scan BS2-23).
    # G-18 justifies the reuse with "the pool is independent of what you OWN, so an
    # ingest cannot change it" — true for the INGEST case, and false for the other
    # documented reason to run this: K-10 mandates `build_pool.py --all` after a
    # tag-pattern edit, because every pool row's Synergies is derived inside
    # `row_for()` at FETCH time. Skipping on freshness made that mandated command a
    # silent no-op for up to a week, with step 2/6 of `make refresh` announcing
    # itself as having run and check_all green throughout. So: a tagger newer than
    # the pool defeats the freshness reuse.
    # The signal is the tagger's CONTENT, not its mtime. A fresh clone stamps every
    # file with the same checkout time in arbitrary order, so an mtime comparison
    # would force a ~5-minute full rebuild on the first refresh after every clone —
    # and this repo already learned "content, not mtime" the hard way (F-04, where a
    # copy2'd .bak's mtime described its CONTENTS' age, not the backup's).
    # An ABSENT fingerprint (a stamp written before BS2-23) is UNKNOWN, and unknown has
    # to mean rebuild-once. It first meant "don't force a rebuild", to spare people one
    # surprise refetch — and that quietly disarmed the whole mechanism: the reuse path
    # returns before any stamp is written, so a legacy two-line stamp never ACQUIRES a
    # fingerprint, and as long as the pool stayed fresh no tag edit would ever be
    # detected. Found the only way it could be: the seven K-01 keyword mappings were
    # added, `make refresh` ran and announced build_pool, and card-pool.csv came back
    # byte-identical (broad-scan BS3-02). The grace clause is the same shape as the bug
    # it was bolted onto — a freshness check that cannot see the thing it exists to see.
    # It costs one full rebuild, exactly once per stamp, and then the escape hatch works.
    stamp_date, stamp_query, stamp_tags = read_stamp()
    fingerprint = tagger_fingerprint()
    # An UNCOMPUTABLE current fingerprint ("") cannot vouch for the pool either.
    tags_changed = stamp_tags is not None and (not fingerprint or stamp_tags != fingerprint)
    tags_unknown = stamp_tags is None
    age = stamp_age_days(stamp_date)
    if tags_changed and not args.refetch:
        print("tag_synergies.py is newer than the pool — rebuilding so every row's "
              "Synergies is re-derived through the current tags_for() (K-10).")
    elif tags_unknown and not args.refetch and os.path.exists(args.out):
        print("This pool was built before the tag fingerprint existed, so whether its "
              "Synergies match the current tags_for() is unknown — rebuilding once to "
              "record it. Later refreshes reuse a fresh pool as before (BS3-02).")
    if (not args.refetch and args.out == POOL_PATH and os.path.exists(args.out)
            and age is not None and args.max_age > 0 and age <= args.max_age
            and stamp_query == query and not tags_changed and not tags_unknown):
        eprint(f"Pool built {age} day(s) ago for the same query — reusing "
               f"{os.path.basename(args.out)} (--refetch to rebuild, --max-age to change "
               f"the window).")
        print(f"{args.out} is fresh ({age}d old); not rebuilt.")
        return 0
    if not args.refetch and stamp_query is not None and stamp_query != query:
        eprint(f"Existing pool was built for query {stamp_query!r}, not {query!r} — "
               f"rebuilding.")

    eprint(f"Fetching pool for query: {query!r}")
    try:
        cards = fetch_all(query)
    except ScryfallUnavailable as e:
        eprint(f"ERROR: could not reach Scryfall: {e}\n"
               f"       A slow/blocked Scryfall stopped the pool build; the existing "
               f"card-pool.csv was left unchanged. Rerun where it's reachable.")
        return 1
    except NotFound:
        # Scryfall's search endpoint 404s when a query matches nothing — the empty
        # result F3 guards against. Treat it as zero cards so the guard below refuses
        # to overwrite instead of crashing with a traceback.
        cards = []

    # Sanity floor before we overwrite (audit F3): a query typo or a short/garbled
    # first page can return [] (or a tiny slice) with NO exception, and writing that
    # would silently destroy the ~15.8k-row reference AND stamp it fresh. Refuse to
    # clobber a healthy existing pool with an empty/drastically-smaller result unless
    # --allow-shrink says the shrink is intended.
    existing = 0
    old_names, old_newest = set(), ""
    if os.path.exists(args.out):
        try:
            with open(args.out, newline="", encoding="utf-8") as fh:
                for r in csv.DictReader(fh):
                    existing += 1
                    old_names.add(r.get("Card Name") or "")
                    old_newest = max(old_newest, r.get("Released") or "")
        except OSError:
            existing = 0
    if not args.allow_shrink:
        if not cards:
            eprint(f"ERROR: Scryfall returned 0 cards for query {query!r}; refusing to "
                   f"overwrite {args.out} with an empty pool ({existing} existing row(s) "
                   f"left unchanged). Check the query, or pass --allow-shrink to force.")
            return 1
        if existing and len(cards) < existing // 2:
            eprint(f"ERROR: query {query!r} returned {len(cards)} cards, less than half "
                   f"the existing {existing}; refusing to overwrite {args.out} (left "
                   f"unchanged). If this shrink is intended, pass --allow-shrink.")
            return 1

    # Sort by set then collector number for readability.
    def sort_key(c):
        cn = c.get("collector_number", "")
        return (c.get("set", ""), int(cn) if cn.isdigit() else 0, cn)
    cards.sort(key=sort_key)

    # Score the keyword noise floor against THIS corpus, not card-mana.csv (which
    # `make refresh` rebuilds one step later — see `tags_for`). `is_noise_keyword` has
    # always taken an explicit corpus; nothing passed one, so the pool was judged by a
    # file describing a different, staler population.
    #
    # THE CORPUS SIZE DECIDES WHETHER THE FLOOR ENGAGES AT ALL, and the two scopes fall
    # on opposite sides of `_NOISE_MIN_CORPUS` (5000). Measured 2026-09-09:
    #   --all              15,977 cards  -> floor engages, self-consistent. This is the
    #                                      scope `make refresh` uses (G-18).
    #   default (Standard)  4,887 cards  -> BELOW the floor, so the heuristic disengages
    #                                      and every keyword is emitted.
    # That is the guard working as its own comment describes ("a small corpus degrades to
    # today's behaviour, never a confident wrong one") — judging a Standard-only pool by
    # the full Arena population is scoring one population with another, which is the bug
    # this change exists to remove, not a behaviour worth preserving. Note 4,887 sits just
    # under 5,000: a Standard rotation can move the narrow build across the threshold, so
    # read a narrow pool's bare keyword tags as unfiltered by default.
    kw_freq, kw_corpus = corpus_keyword_frequencies(cards)

    def _write(fh):
        writer = csv.DictWriter(fh, fieldnames=POOL_HEADER, quoting=csv.QUOTE_MINIMAL)
        writer.writeheader()
        for c in cards:
            writer.writerow(row_for(c, kw_freq, kw_corpus))
    atomic_write(args.out, _write)
    if args.out == POOL_PATH:
        for line in orphan_report(cards):
            eprint(line)
    # Stamp the build date so suggest can flag a stale pool (rotation happened since),
    # plus the QUERY so the freshness skip above can tell a full-pool build from a
    # Standard-only one. Date stays on line 1 for `deck.pool_staleness_days`.
    import datetime
    if args.out == POOL_PATH:
        atomic_write(POOL_BUILD_STAMP,
                     lambda fh: fh.write(datetime.date.today().isoformat() + "\n"
                                         + query + "\n"
                                         + tagger_fingerprint() + "\n"))
    new_names = {c.get("name") or "" for c in cards}
    added, gone = len(new_names - old_names), len(old_names - new_names)
    print(f"Wrote {args.out}: {len(cards)} cards"
          + (f" ({added} new, {gone} gone since the previous pool)." if old_names else "."))
    for line in refetch_staleness_warning(args.refetch, old_names, new_names, old_newest,
                                          max((c.get("released_at") or "" for c in cards),
                                              default="")):
        eprint(line)
    return 0


def refetch_staleness_warning(refetched, old_names, new_names, old_newest, new_newest):
    """Warning lines when a REFETCH returned exactly the pool already on disk.

    On a set's release day Scryfall's search sits behind a long CDN cache, so the canonical
    query can serve a pre-release copy and the refresh silently rebuilds the OLD pool
    (2026-10-02, Reality Fracture — G-79, "unfixed in the tooling"). A refetch is asked
    for precisely when something new is expected, so an identical card set with the same
    newest release date is the signature of that cache, and the one thing worth saying."""
    if not refetched or not old_names or old_names != new_names or new_newest > old_newest:
        return []
    return [f"WARN:  the refetch returned exactly the previous pool ({len(new_names)} cards, "
            f"newest release {old_newest or 'unknown'}). If you expected a new set or card, "
            "Scryfall's search cache may be serving a stale copy (G-79): check for it with "
            "card.py, and if missing rebuild with an equivalent, reordered --query."]


if __name__ == "__main__":
    sys.exit(main())
