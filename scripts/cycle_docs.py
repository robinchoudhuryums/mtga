#!/usr/bin/env python3
"""List the TEMPORARY working docs in .cycle/ (`*-analysis.md`) by state, age and deck.

Every working doc starts with one machine-readable line:

    <!-- status: DRAFTED deck=115 since=2026-12-09 -->

    state  OPEN            being graded / worked
           AWAITING-OWNER  graded; the owner's picks are the next step
           DRAFTED         a deck exists from it; tuning may still be open
           DONE            finished — fold its findings into the deck's `#: notes:`, then delete
    deck   comma-separated deck ids (optional: a roster-wide doc has none)
    since  the date the doc entered that state

Why (2026-12-14): 34 working docs had accumulated, 18 of them saying DRAFTED and some
saying IN PROGRESS for a deck that already existed. The fold-and-delete step lived only in
`/pile-analysis` Stage 6 prose, the status line was free text no tool could read, and
CLAUDE.md carried a hand-kept list of live docs that no longer matched the folder. This
command replaces that list; `check_all` reads `sweep()` as a soft line.

    python3 scripts/cycle_docs.py            # every working doc, oldest state first
    python3 scripts/cycle_docs.py --due      # only the ones to fold and delete
"""
import argparse
import datetime
import glob
import os
import re
import sys

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CYCLE_DIR = os.path.join(REPO_ROOT, ".cycle")
STATES = ("OPEN", "AWAITING-OWNER", "DRAFTED", "DONE")
STATUS_RE = re.compile(
    r"^<!-- status: (?P<state>[A-Z-]+)(?: deck=(?P<decks>[\w,.-]+))?"
    r" since=(?P<since>\d{4}-\d{2}-\d{2}) -->\s*$")
# A DRAFTED doc older than this is due: the deck exists, so what the doc still holds is
# either an open owner decision (which belongs on the board) or findings to fold.
DRAFTED_DUE_DAYS = 14
# NEXT-SESSION.md is read FIRST by every fresh session; past this it has re-grown into the
# history file STATE.md became before the 2026-09-08 split.
NEXT_SESSION_MAX_LINES = 400


def working_docs(cycle_dir=CYCLE_DIR):
    return sorted(glob.glob(os.path.join(cycle_dir, "*-analysis.md")))


def parse_status(path):
    """{'state', 'decks', 'since'} from the doc's first line, or None if it has none."""
    try:
        with open(path, encoding="utf-8") as fh:
            first = fh.readline()
    except OSError:
        return None
    m = STATUS_RE.match(first)
    if not m or m.group("state") not in STATES:
        return None
    return {"state": m.group("state"),
            "decks": [d for d in (m.group("decks") or "").split(",") if d],
            "since": m.group("since")}


def rows(cycle_dir=CYCLE_DIR, today=None):
    """[(name, status-or-None, age_days-or-None)] for every working doc."""
    today = today or datetime.date.today()
    out = []
    for p in working_docs(cycle_dir):
        st = parse_status(p)
        age = None
        if st:
            age = (today - datetime.date.fromisoformat(st["since"])).days
        out.append((os.path.basename(p), st, age))
    return out


def is_due(st, age):
    return bool(st) and (st["state"] == "DONE"
                         or (st["state"] == "DRAFTED" and age is not None
                             and age > DRAFTED_DUE_DAYS))


def sweep(cycle_dir=CYCLE_DIR, today=None):
    """Soft lines for check_all: docs due to be folded and deleted, docs with no readable
    status line, and an over-long NEXT-SESSION.md. [] when all is well."""
    rs = rows(cycle_dir, today)
    out = []
    due = [n for n, st, age in rs if is_due(st, age)]
    bad = [n for n, st, _ in rs if st is None]
    if due:
        out.append(f"working docs: {len(due)} DONE or DRAFTED >{DRAFTED_DUE_DAYS} days — fold "
                   f"their findings into the deck's `#: notes:` and delete them "
                   f"(python3 scripts/cycle_docs.py --due): {', '.join(due[:4])}"
                   + (" …" if len(due) > 4 else ""))
    if bad:
        out.append(f"working docs: {len(bad)} with no readable status line (first line must be "
                   f"`<!-- status: STATE deck=ID since=YYYY-MM-DD -->`): {', '.join(bad[:4])}"
                   + (" …" if len(bad) > 4 else ""))
    ns = os.path.join(cycle_dir, "NEXT-SESSION.md")
    if os.path.exists(ns):
        with open(ns, encoding="utf-8") as fh:
            n = sum(1 for _ in fh)
        if n > NEXT_SESSION_MAX_LINES:
            out.append(f"NEXT-SESSION.md is {n} lines (> {NEXT_SESSION_MAX_LINES}): move dated "
                       "records to HISTORY.md — it is read first by every fresh session")
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--due", action="store_true", help="only the docs to fold and delete")
    args = ap.parse_args()
    rs = rows()
    order = {s: i for i, s in enumerate(STATES)}
    rs.sort(key=lambda r: (order.get(r[1]["state"], 9) if r[1] else -1,
                           -(r[2] or 0), r[0]))
    shown = 0
    print(f"{'state':15} {'age':>4}  {'decks':22} doc")
    for name, st, age in rs:
        if args.due and not is_due(st, age):
            continue
        shown += 1
        if st is None:
            print(f"{'?? NO STATUS':15} {'':>4}  {'':22} {name}")
            continue
        flag = "  ← fold & delete" if is_due(st, age) else ""
        print(f"{st['state']:15} {age:>3}d  {','.join(st['decks']) or '—':22} {name}{flag}")
    if not shown:
        print("(none)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
