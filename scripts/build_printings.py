#!/usr/bin/env python3
"""Build `card-printings.csv`: every MTG Arena printing of every card.

`card-pool.csv` keeps ONE printing per card (Scryfall `unique=cards`), which is what every
analysis wants and is why a deck line could not name any other art: the repo had no way to
tell a real alternate printing from a typo (G-65). This file is that second list. It answers
one question, "is `(SET) NUMBER` a printing of this card on Arena?", and nothing here feeds a
score, a role or a legality.

Read by `deck.known_printings` (so INV-04, `resolve --check` / `--fix` and `wishlist --add`
accept a real printing) and by `deck.py printings` / `set-printing`. OPTIONAL: without it the
readers fall back to the pool's and the library's printings.

    python3 scripts/build_printings.py            # reuse a list under 30 days old
    python3 scripts/build_printings.py --refetch  # fetch again now
"""

import argparse
import csv
import datetime
import os
import re
import sys
import time
import urllib.parse
from concurrent.futures import ThreadPoolExecutor

import scryfall
from build_pool import POOL_PATH, RELEASED_ONLY, SEARCH_URL, stamp_age_days
from lib import REPO_ROOT, atomic_write, csv_schema_error, eprint
from scryfall import NotFound, ScryfallUnavailable

PRINTINGS_PATH = os.path.join(REPO_ROOT, "card-printings.csv")
PRINTINGS_STAMP = os.path.join(REPO_ROOT, "card-printings.build")
PRINTINGS_HEADER = ["Card Name", "Set Code", "Collector #", "Set Name", "Rarity",
                    "Released", "Artist", "Look", "Art"]
FRESH_DAYS = 30

# Three date slices fetched side by side: about 125 pages end to end took five minutes one
# after another. The slices cover every date exactly once, and the last keeps the pool's
# `date<=now` bound, so a spoiled but unreleased set never enters (G-79).
SLICES = ("date<2021-06-01", "date>=2021-06-01 date<2024-06-01", f"date>=2024-06-01 {RELEASED_ONLY}")
QUERIES = tuple(f"game:arena {s}" for s in SLICES)

# Frame flags a person would call a different look. `legendary`, `inverted` and the like sit on
# most modern cards and say nothing.
LOOK_FX = {"showcase": "showcase", "extendedart": "extended art", "etched": "etched",
           "textless": "textless"}


def look_of(card):
    """The sorted visual labels of one Scryfall card object ([] for an ordinary frame)."""
    out = {LOOK_FX[x] for x in (card.get("frame_effects") or []) if x in LOOK_FX}
    if card.get("border_color") == "borderless":
        out.add("borderless")
    if card.get("full_art"):
        out.add("full art")
    return sorted(out)


def art_of(card):
    """The start of Scryfall's illustration id: reprints of one painting share it, so readers can
    offer an ARTWORK once however many sets carry it. A double-faced card keeps it per face."""
    return (card.get("illustration_id") or (card.get("card_faces") or [{}])[0].get("illustration_id") or "")[:8]


def row_for(card):
    return {"Card Name": card.get("name", ""), "Set Code": (card.get("set") or "").upper(),
            "Collector #": card.get("collector_number", ""), "Set Name": card.get("set_name", ""),
            "Rarity": (card.get("rarity") or "").capitalize(), "Released": card.get("released_at", ""),
            "Artist": card.get("artist", ""), "Look": "; ".join(look_of(card)),
            "Art": art_of(card)}


def fetch_slice(query):
    """Every printing matching `query`. A slice with no cards is [] (Scryfall answers 404)."""
    cards, url = [], f"{SEARCH_URL}?{urllib.parse.urlencode({'q': query, 'unique': 'prints'})}"
    while url:
        try:
            data = scryfall.get_json(url)
        except NotFound:
            break
        cards += data.get("data", [])
        url = data.get("next_page") if data.get("has_more") else None
        time.sleep(0.2)
    if cards and len(cards) < (data.get("total_cards") or 0):
        raise ScryfallUnavailable(f"{query!r} returned {len(cards)} of {data['total_cards']} printings")
    eprint(f"       {query}: {len(cards)} printings")
    return cards


def _header(path):
    with open(path, newline="", encoding="utf-8") as fh:
        return next(csv.reader(fh), None)


def _newest(path):
    try:
        with open(path, newline="", encoding="utf-8") as fh:
            return max((r.get("Released") or "" for r in csv.DictReader(fh)), default="")
    except OSError:
        return ""


def reuse_reason(path, stamp, pool, max_age=FRESH_DAYS):
    """Why the list on disk can stand, or "" when it must be fetched: younger than `max_age`
    days, built from the same queries, and no newer card in the pool (a new set landed)."""
    if not os.path.exists(path) or _header(path) != PRINTINGS_HEADER:   # an older list lacks a column
        return ""
    try:
        date, query = (open(stamp, encoding="utf-8").read().split("\n") + ["", ""])[:2]
    except OSError:
        return ""
    age = stamp_age_days(date.strip())
    if age is None or age > max_age or query.strip() != " | ".join(QUERIES) or _newest(pool) > _newest(path):
        return ""
    return f"built {age} day(s) ago"


def main():
    ap = argparse.ArgumentParser(description="Build the list of every Arena printing.")
    ap.add_argument("--out", default=PRINTINGS_PATH)
    ap.add_argument("--refetch", action="store_true", help="fetch even when the list is still fresh")
    ap.add_argument("--allow-shrink", action="store_true",
                    help="permit a result under half the size of the list on disk")
    args = ap.parse_args()
    problem = csv_schema_error(args.out, PRINTINGS_HEADER)
    if problem:
        eprint(f"ERROR: {problem}")
        return 1
    why = "" if args.refetch or args.out != PRINTINGS_PATH else reuse_reason(args.out, PRINTINGS_STAMP, POOL_PATH)
    if why:
        print(f"{os.path.basename(args.out)} is fresh ({why}); not rebuilt.")
        return 0
    eprint("Fetching every Arena printing (about two minutes)…")
    try:
        with ThreadPoolExecutor(len(QUERIES)) as ex:
            cards = [c for part in ex.map(fetch_slice, QUERIES) for c in part]
    except ScryfallUnavailable as e:
        eprint(f"ERROR: could not reach Scryfall: {e}\n       {args.out} was left unchanged.")
        return 1
    # `184★` (the Japanese War of the Spark arts) is not a number a deck list can carry.
    rows = {(r["Card Name"], r["Set Code"], r["Collector #"]): r for r in map(row_for, cards)
            if re.fullmatch(r"[A-Za-z0-9-]+", r["Collector #"])}
    existing = 0
    if os.path.exists(args.out):
        with open(args.out, newline="", encoding="utf-8") as fh:
            existing = sum(1 for _ in csv.DictReader(fh))
    if not args.allow_shrink and (not rows or len(rows) < existing // 2):
        eprint(f"ERROR: got {len(rows)} printings against {existing} on disk; {args.out} left "
               f"unchanged (--allow-shrink to force).")
        return 1

    def _write(fh):
        w = csv.DictWriter(fh, fieldnames=PRINTINGS_HEADER)
        w.writeheader()
        w.writerows(rows[k] for k in sorted(rows))
    atomic_write(args.out, _write)
    if args.out == PRINTINGS_PATH:
        today = datetime.date.today().isoformat()
        atomic_write(PRINTINGS_STAMP, lambda fh: fh.write(f"{today}\n{' | '.join(QUERIES)}\n"), backup=False)
    print(f"Wrote {len(rows)} printings of {len({k[0] for k in rows})} cards to {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
