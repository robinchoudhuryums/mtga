"""Shared helpers for the MTG Arena card library tooling.

Every script in this repo reads and writes the same CSV file, so the column
definition and the load/save logic live here in one place.
"""

import csv
import functools
import math
import os
import re
import shutil
import sys
import tempfile
from datetime import datetime

# The canonical column order. This MUST match the header row in card-library.csv
# and the companion Google Sheet, so the two stay compatible if ever merged.
HEADER = [
    "Card Name",
    "Type",
    "Card Text",
    "Color(s)",
    "Synergies",
    "Set Code",
    "Collector #",
    "Quantity Owned",
]

# The five basic land names plus Wastes. NOT part of the collection — Arena gives you
# unlimited copies — so every ingest writer skips them and every analysis treats them as
# free. Defined ONCE here after living in four modules as four identical literals: they
# could not drift without someone noticing, but a fifth writer forgetting the set entirely
# is exactly what happened to `reconcile_crafts` (BS4-03), and a name you have to import
# is one you notice you need.
BASICS = frozenset({"plains", "island", "swamp", "mountain", "forest", "wastes"})

# Repo root is the parent of the scripts/ directory this file lives in.
REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_CSV = os.path.join(REPO_ROOT, "card-library.csv")
# ONE definition of the played-match record's path, because two modules now read it:
# parse_matches.py owns the file, and deck.py's roster audit reports games played from
# it. A second `os.path.join(REPO_ROOT, "matches.csv")` is the drift shape
# `check_agreement` exists for — same reasoning as BASICS living here.
MATCHES_CSV = os.path.join(REPO_ROOT, "matches.csv")


def load_rows(path=DEFAULT_CSV):
    """Return (header, rows) where rows is a list of dicts keyed by column name.

    Raises FileNotFoundError if the CSV is missing.
    """
    with open(path, newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        header = reader.fieldnames or []
        rows = [dict(r) for r in reader]
    return header, rows


def backup_path(target):
    """A unique, lexicographically-sortable ``.bak`` path for ``target``.

    Every backup in the toolkit routes through here so the naming can't drift into the
    collision/ordering bugs audit F22 found (a second-precision name overwritten by a
    same-second write; an ``-%f.N`` counter that sorted BEFORE its base). A microsecond
    timestamp gives chronological lexical order; a sub-microsecond collision appends a
    zero-padded counter placed so it still sorts AFTER the collision-free name. ``.bak``
    files are gitignored.

    Read the newest one back with ``latest_backup``, NOT with ``max(..., key=getmtime)``
    — see that function for why mtime is the wrong key for a file made by ``copy2``.
    """
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    path = f"{target}.{stamp}.bak"
    n = 0
    while os.path.exists(path):
        n += 1
        path = f"{target}.{stamp}{n:04d}.bak"
    return path


# The stamp `backup_path` embeds: `<target>.YYYYmmdd-HHMMSS-ffffff[NNNN].bak`.
_BAK_STAMP_RE = re.compile(r"\.(\d{8}-\d{6}-\d{6})(\d{4})?\.bak$")


def backup_stamp(path):
    """The CREATION stamp `backup_path` embedded, as a sortable tuple, or None if the
    name doesn't follow the scheme (a hand-made or legacy `.bak`)."""
    m = _BAK_STAMP_RE.search(path or "")
    return (m.group(1), m.group(2) or "") if m else None


def latest_backup(paths):
    """The most recently CREATED backup among `paths` (None if empty).

    Selects on the stamp in the NAME, not on mtime, because every backup here is made
    with ``shutil.copy2`` — which copies the source's mtime. A `.bak`'s mtime is
    therefore *when its contents were written*, not when the backup was taken, and those
    orders diverge the moment anything restores an old file: `app.py`'s ``revert`` writes
    a restored (old-mtime) file back into place, so the NEXT save's backup inherits that
    old mtime and sorts before backups of newer content. Reproduced end to end — save,
    save, revert, save, revert restored the state that had already been discarded rather
    than the pre-save one, silently re-applying the change the user had just undone
    (broad-scan F-04).

    The names are microsecond-stamped at creation and lexically ordered by construction
    (that is what `backup_path` is for), so they are the reliable key. Falls back to
    mtime only when NO name carries a stamp — the legacy/hand-made case F22's mtime
    selection was reaching for; a stamped name always wins over an unstamped one, which
    is correct, since the stamped scheme is the current one.
    """
    paths = list(paths or [])
    if not paths:
        return None
    stamped = [p for p in paths if backup_stamp(p)]
    if stamped:
        return max(stamped, key=backup_stamp)

    def _mtime(p):
        # A path that has vanished sorts last rather than raising: this is the fallback
        # inside a RESTORE path, and losing the selector to a stat error is worse than
        # picking the next-newest file.
        try:
            return os.path.getmtime(p)
        except OSError:
            return -1.0
    return max(paths, key=_mtime)


def prune_backups(target, keep):
    """Delete all but the newest `keep` stamped backups of `target`; return how many went.

    For SCRATCH-LIKE targets only — a Builder project's build.json, which is rewritten once
    per `place` / `reason` / `verdict` call and had piled up 2,179 backups under builds/
    (626 for one board) by 2026-12-14. Never called for the canonical CSVs or deck files:
    `app.py revert` and G-15's recovery path rely on keeping every one of those. Only
    names `backup_path` made are touched (stamp-ordered, like `latest_backup`)."""
    import glob as _glob
    if keep < 1:
        raise ValueError("keep must be at least 1")
    paths = [p for p in _glob.glob(_glob.escape(target) + ".*.bak") if backup_stamp(p)]
    paths.sort(key=backup_stamp)
    gone = 0
    for p in paths[:-keep]:
        try:
            os.remove(p)
            gone += 1
        except OSError:
            pass
    return gone


POOL_BUILD_STAMP_PATH = os.path.join(REPO_ROOT, "card-pool.build")


def pool_built_date():
    """The pool's build date (YYYY-MM-DD) from its sidecar stamp, or None."""
    try:
        with open(POOL_BUILD_STAMP_PATH, encoding="utf-8") as fh:
            return (fh.read().strip()[:10]) or None
    except OSError:
        return None


def pool_miss_notes(names, max_names=40):
    """[(name, note)] explaining names that resolved against NOTHING in the library or the
    pool — one Scryfall /cards/collection call, through the shared client (G-14).

    "Not in the pool" and "not on Arena" used to print the same `not found`, so Baloth
    Prime — on Arena, missing only because the pool built 2026-12-01 was being reused
    (G-18's one-week freshness) — read as a typo until a full refetch (2026-12-14). The
    note now says which: ON ARENA but missing from the pool (refetch it), on Scryfall but
    NOT on Arena, not on Scryfall at all (a spelling question), or Scryfall unreachable
    (the honest "could not check"). Short timeouts and two tries: this runs on an
    interactive miss, where a minute of backoff would be worse than "could not check"."""
    names = [n for n in dict.fromkeys(n.strip() for n in names) if n][:max_names]
    if not names:
        return []
    if os.environ.get("MTGA_OFFLINE"):
        # Set by tests/conftest.py so the suite (and the CLIs it runs as subprocesses)
        # never reaches the network from an ordinary "not found".
        return [(n, "not in the pool (offline: Scryfall not checked)") for n in names]
    import scryfall
    built = pool_built_date()
    refetch = (f"on Arena but not in card-pool.csv (built {built or 'unknown date'}) — "
               "run `make refresh REFETCH=1`, then retry")
    try:
        resp = scryfall.post_collection(names, retries=2, timeout=10)
    except scryfall.ScryfallUnavailable as e:
        return [(n, f"not in the pool; could not check Scryfall ({e})") for n in names]
    today = datetime.now().strftime("%Y-%m-%d")
    found = {}
    for c in resp.get("data") or []:
        nm = (c.get("name") or "").lower()
        rel = c.get("released_at") or ""
        state = ("arena" if "arena" in (c.get("games") or []) else "elsewhere")
        if state == "arena" and rel > today:
            state = "future:" + rel           # G-79: the pool deliberately holds date<=now
        for key in {nm, nm.split(" // ")[0]}:
            if found.get(key) != "arena":
                found[key] = state
    out = []
    for n in names:
        k = normalize_card_name(n).lower()
        hit = found.get(k, found.get(k.split(" // ")[0]))
        if hit is None:
            out.append((n, "not on Scryfall either — check the spelling"))
        elif hit == "arena":
            out.append((n, refetch))
        elif hit.startswith("future:"):
            out.append((n, f"previewed for Arena, released {hit[7:]} — the pool holds only "
                           "released cards (G-79); refetch after that date"))
        else:
            out.append((n, "on Scryfall but NOT on Arena"))
    return out


# ── Forensic write log ───────────────────────────────────────────────────────────────
#
# WHO WROTE card-library.csv? On 2026-09-09 three writes stripped freshly-merged synergy
# tags off the collection's source of truth, at 22:35:01, 22:59:13 and 23:02:44. The
# `.bak` timeline proved they happened — a backup holds the PRE-write state, and each of
# those held the tagged version while the file afterwards did not — but nothing recorded
# a CALLER, so the investigation had to proceed by elimination and never finished. Cleared
# by direct before/after md5 and backup-count tests: the full pytest suite, `build_pool
# --all`, `check_all`, `make postedit`, a scratch `tag_synergies` run (whose `.bak` landed
# correctly in /tmp), and the SessionStart hook. No stray processes were running.
#
# Reconstructing a writer from backup timestamps is the wrong tool, so this makes the
# writer name itself. One append-only JSON line per write that lands INSIDE the repo.
#
# Three properties it must have, each of which this file already states elsewhere:
#   * It can NEVER fail a write. Every exception is swallowed — a diagnostic that breaks
#     the thing it observes is worse than no diagnostic, the rule `_do_swap` follows for
#     the recommendation ledger.
#   * It logs AFTER the successful `os.replace`, never before (G-10: a script that writes
#     and narrates must write first, or a broken pipe reports a write that never happened).
#   * It never routes through `atomic_write` itself — a plain append, or this recurses.
#
# Scoped to targets under REPO_ROOT so a test writing to `tmp_path` is not logged; that
# keeps a 1,789-test run from burying the handful of real writes this exists to catch.
_WRITE_LOG = os.path.join(REPO_ROOT, ".cycle", "atomic-writes.log")
_WRITE_LOG_MAX = 1_000_000          # rotate at ~1MB; one generation, so ~2MB bounded


def _write_log_enabled(path):
    """Log only real writes to files inside the repo. `MTGA_NO_WRITE_LOG=1` opts out."""
    if os.environ.get("MTGA_NO_WRITE_LOG"):
        return False
    try:
        return not os.path.relpath(os.path.abspath(path), REPO_ROOT).startswith(os.pardir)
    except (ValueError, OSError):       # different drive, unresolvable path
        return False


def _log_atomic_write(path, backup_name):
    """Append one forensic line naming the caller of a completed write. Never raises.

    The content hash is the field that separates "something wrote this" from "something
    CHANGED it" — the distinction that made the 2026-09-09 timeline so hard to read, since
    several innocent writes rewrote the file byte-identically."""
    try:
        import hashlib
        import json
        import traceback
        frames = [f"{os.path.basename(fr.filename)}:{fr.lineno} {fr.name}"
                  for fr in traceback.extract_stack()[:-2]
                  if os.path.basename(fr.filename) != "lib.py"]
        with open(path, "rb") as fh:
            blob = fh.read()
        rec = {
            "ts": datetime.now().isoformat(timespec="seconds"),
            "target": os.path.relpath(os.path.abspath(path), REPO_ROOT),
            "bytes": len(blob),
            "md5": hashlib.md5(blob).hexdigest()[:12],
            "bak": os.path.basename(backup_name) if backup_name else None,
            "pid": os.getpid(),
            "argv": " ".join(sys.argv)[:200],
            "stack": frames[-12:],
        }
        os.makedirs(os.path.dirname(_WRITE_LOG), exist_ok=True)
        try:
            if os.path.getsize(_WRITE_LOG) > _WRITE_LOG_MAX:
                os.replace(_WRITE_LOG, _WRITE_LOG + ".1")
        except OSError:
            pass
        # O_APPEND: concurrent writers cannot interleave a short line.
        with open(_WRITE_LOG, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(rec) + "\n")
    except Exception:
        pass                            # a diagnostic must never break a write


def atomic_write(path, write_fn, *, backup=True):
    """Write `path` durably: render to a temp file in the same directory, optionally
    back the existing file up to a timestamped `.bak`, then atomically ``os.replace``.

    ``write_fn(fh)`` receives the open text handle (``newline=""``, UTF-8) and writes
    the full content. A crash mid-write leaves the original file — and the ``.bak`` —
    intact: the temp is removed and never promoted. This mirrors the safety app.py /
    deck.py already use, so the ingest/rebuild write paths stop truncating the source
    of truth in place (audit F5). ``.bak`` files are gitignored. Pass ``backup=False``
    when the caller manages its own backup or the target is itself a scratch temp.
    """
    directory = os.path.dirname(os.path.abspath(path)) or "."
    fd, tmp = tempfile.mkstemp(dir=directory, suffix=".tmp")
    try:
        with os.fdopen(fd, "w", newline="", encoding="utf-8") as fh:
            write_fn(fh)
            # fsync BEFORE the rename: os.replace is atomic against a process crash
            # either way, but without the flush-to-disk a power loss shortly after a
            # "successful" write could surface an empty/old file — the docstring
            # promised "durably" and the code didn't deliver it (broad-scan batch 5).
            fh.flush()
            os.fsync(fh.fileno())
        # mkstemp creates the temp 0600 and os.replace keeps the temp's mode, so
        # every write silently flipped the canonical CSV 644 → 600 (masked locally
        # because git checkouts reset modes). Carry the target's own mode over.
        if os.path.exists(path):
            shutil.copymode(path, tmp)
        else:
            os.chmod(tmp, 0o644)
        bak = None
        if backup and os.path.exists(path):
            bak = backup_path(path)
            shutil.copy2(path, bak)
        os.replace(tmp, path)
        try:
            # fsync the DIRECTORY too, so the rename itself survives power loss.
            dfd = os.open(directory, os.O_RDONLY)
            try:
                os.fsync(dfd)
            finally:
                os.close(dfd)
        except OSError:
            pass  # some platforms can't fsync a directory; atomicity still holds
        # AFTER the replace, so the log records writes that actually landed (G-10).
        # GUARDED AT THE CALL SITE TOO, not only inside `_log_atomic_write`. The write is
        # already committed here, so an exception escaping this line would reach the
        # handler below, fail to remove a temp that no longer exists, and RE-RAISE — the
        # worst possible outcome: the file written and the caller told it failed. Found by
        # a test that makes the logger itself raise; reading the logger's own try/except
        # would have missed it, which is why write-safety properties are pinned by mutation
        # (tests/test_writer_mutations.py).
        try:
            if _write_log_enabled(path):
                _log_atomic_write(path, bak)
        except BaseException:
            pass
    except BaseException:
        try:
            os.remove(tmp)
        except OSError:
            pass
        raise


def card_colors(colstr):
    """Color IDENTITY as a set of WUBRG letters from a ``Color(s)`` cell.

    Handles the two representations used in the CSVs: the literal string
    ``"Colorless"`` (→ empty set) and slash-joined gold cards (``"B/G"`` → {B, G}).
    The naive ``{ch for ch in s.upper() if ch in "WUBRG"}`` is WRONG for
    ``"Colorless"`` — the word contains an ``R``, so a colorless card would read as
    red and get mis-routed by suggest/suggest-homes (audit F1). Slashes and spaces
    are ignored automatically because they aren't WUBRG letters (audit F2, where a
    ``.replace(" ", "")`` variant left the ``/`` in and broke the subset test).
    """
    s = (colstr or "").strip()
    if s.lower() == "colorless":
        return set()
    return {ch for ch in s.upper() if ch in "WUBRG"}


@functools.lru_cache(maxsize=1 << 16)
def normalize_card_name(name):
    """Canonical spelling of a card NAME for lookups: stripped, with the split/DFC separator
    written as `" // "`. Scryfall and Arena both spell `Insult // Injury` with two slashes, but
    a hand-typed or pasted name often arrives as `Insult /// Injury`, and no lookup keyed on the
    two-slash form matched it (2026-10-20: `_printing_of` returned no printing and `_ms_key`
    kept the three slashes, so the bare front key never reached the pool). Every name-facing
    lookup that accepts typed input routes through here, so the separator is fixed once.

    A BARE two-slash run inside a word is part of a NAME, not a separator, and must survive:
    `SP//dr, Piloted by Peni` is a real card (deck 65). The first version collapsed every
    `//` and keyed it as "sp" (caught 2026-10-20 by `wildcards --by-set` disagreeing with a
    direct count by one card). So only a run of THREE or more slashes, or a `//` that
    already touches whitespace, is normalised.

    Cached: a pure string function that every name join calls once per deck line, and a swap
    board calls it 800,000 times for a few thousand distinct names (2026-12-28)."""
    s = " ".join((name or "").split())
    s = re.sub(r"\s*/{3,}\s*", " // ", s)
    return re.sub(r"\s+//\s*|\s*//\s+", " // ", s)


def alias_front(index):
    """SECOND-PASS front-face aliasing for a name-keyed index over pool-shaped data:
    every `Front // Back` key gets its FRONT aliased to the same value — but only
    when no REAL row already claims the front name, so a distinct card named
    `Front` is never shadowed ("Life" is a card as well as the front of
    "Life // Death"). Call it AFTER the loop that inserts real rows; aliasing
    in-pass (`setdefault` inside the row loop) is order-dependent — a full-name row
    seen early claims the front before the real card's own row arrives (G-63).

    This is the index half of G-63 given ONE home: six loaders each carried their
    own copy of this loop, two aliased in-pass with the shadowing trap, and a
    seventh (`reconcile_crafts`' pool map) never aliased at all, reporting owned
    DFCs "NOT FOUND in pool" (broad-scan BS-16/batch 4). `check_dfc` behaviorally
    verifies each registered loader resolves a DFC's front key. Mutates and
    returns `index`."""
    for n in list(index):
        front = n.split(" // ")[0].strip()
        if front and front != n and front not in index:
            index[front] = index[n]
    return index


def orphaned_printings(pool_rows, library_rows):
    """Library rows whose Set Code NO pool printing carries, each paired with the pool's
    printing of that card — the repair target for INV-01b.

    The pool keys ONE printing per card (Scryfall `unique=cards`), and a refetch can MOVE
    that printing: on 2026-12-01 Scryfall stopped listing three Mystery Booster Commander
    (MBC) reprints as Arena cards, so Oracle of the Alpha's only Arena printing became
    YDMU 4 while the library still owned it as `(MBC) 64` (G-79). Shared by `build_pool`
    (warns before it writes), `enrich.py --repoint` (re-keys the rows) and `check_all`'s
    INV-01b message, so the three cannot disagree about what is orphaned.

    ``pool_rows`` / ``library_rows`` are iterables of CSV dicts (pool or Scryfall-mapped
    rows need only `Card Name`, `Set Code`, `Collector #`). Returns a list of dicts with
    `row` (the library dict itself), `name`, `set`, `cn`, `pool_set`, `pool_cn` — the
    pool fields blank when the card is not in the pool at all."""
    pool_sets, by_name = set(), {}
    for r in pool_rows:
        sc = (r.get("Set Code") or "").strip()
        if not sc:
            continue
        pool_sets.add(sc.lower())
        name = normalize_card_name(r.get("Card Name") or "")
        by_name.setdefault(name, (sc.upper(), (r.get("Collector #") or "").strip()))
    alias_front(by_name)
    out = []
    for r in library_rows:
        sc = (r.get("Set Code") or "").strip()
        if not sc or sc.lower() in pool_sets:
            continue
        name = normalize_card_name(r.get("Card Name") or "")
        pset, pcn = by_name.get(name, by_name.get(name.split(" // ")[0].strip(), ("", "")))
        out.append({"row": r, "name": name, "set": sc.upper(),
                    "cn": (r.get("Collector #") or "").strip(),
                    "pool_set": pset, "pool_cn": pcn})
    return out


def color_matches(cell, needle):
    """Does a ``Color(s)`` identity cell match a user's ``--color`` filter?

    SET semantics through ``card_colors`` on BOTH sides — never a substring test.
    The substring predecessor was the F1 trap wearing a filter's clothes:
    ``"r" in "colorless"`` is True, so ``--color R`` matched every Colorless card
    (104 of the 546 library rows it returned; all 1,116 Colorless pool cards) in
    query.py / pool.py / wishlist.py at once, and the AST gate couldn't see it
    because a substring ``in`` is not the comprehension idiom it scans for
    (broad-scan BS-10/BS-18 — check_colors now scans for this shape too).

    A needle with WUBRG letters ("R", "WU", "B/G") matches cards whose identity
    CONTAINS all of them; a needle with none ("colorless", "c") matches only
    colorless cards; None/blank means "no filter" and matches everything.
    """
    if needle is None or not str(needle).strip():
        return True
    want = card_colors(needle)
    have = card_colors(cell)
    return want <= have if want else not have


def type_matches(type_line, needle):
    """Does a ``Type`` line match a user's ``--type`` filter, as WHOLE WORDS?

    The substring test the filters used is the BS-10 trap one column over:
    ``"orc" in "sorcery"`` and ``"ant" in "instant"`` are True, so ``pool.py --type Orc
    --count`` answered 1,938 (1,789 of them Sorceries) and ``--type Ant`` 3,845 with no
    Ants at all — the tribe survey G-59 tells you to run, returning a number that reads
    as a fact (broad-scan BS11-39). Case-insensitive; a multi-word needle
    ("Legendary Creature") must appear as that whole phrase. None/blank matches all."""
    if needle is None or not str(needle).strip():
        return True
    pat = r"(?<![A-Za-z])" + re.escape(str(needle).strip()) + r"(?![A-Za-z])"
    return re.search(pat, type_line or "", re.I) is not None


def color_within(cell, needle):
    """Does a ``Color(s)`` identity cell fit WITHIN a deck of the given colors?

    The SUBSET complement of ``color_matches`` (DD-4). ``color_matches`` asks "does
    this card's identity CONTAIN the filter's colors" — right for "show me red cards",
    wrong for the question every from-scratch draft asks: "which cards are castable in
    a Naya deck". Under superset semantics ``--color WRG`` returned five-color cards,
    and both 2026-08-21 drafts fell back to hand-written subset loops for the Stage-1
    pool survey. Here the card's identity must be a SUBSET of the filter's colors, and
    a COLORLESS card always passes — it is castable in any deck. Same set discipline
    as ``color_matches``: through ``card_colors`` on both sides, never a substring.
    Note this reads IDENTITY, so a hybrid stays castable-broader than it looks and an
    ability-only off-color identity reads stricter than the printed cost (G-58) —
    a review filter, not a castability verdict.
    """
    if needle is None or not str(needle).strip():
        return True
    want = card_colors(needle)
    have = card_colors(cell)
    return have <= want


def owned_qty(index, name):
    """Quantity owned for a card name from a name→count index, DFC-aware.

    The library — and every ownership index built from it — keys a double-faced card
    under its FRONT face, while the pool / wishlist store the full ``Front // Back``
    name. So look up the full name, then fall back to the front, else an owned DFC
    reads as unowned (audit F6). Every pool-facing ownership join routes through here
    so the three copies of this logic can't drift apart.
    """
    nl = (name or "").strip().lower()
    # NOT `index.get(nl) or index.get(front, 0)`: a stored count of a real 0 — which
    # `import_collection --zero-missing` can now write and INV-01 permits — is falsy, so
    # `or` treated an explicit "you own none of this" as ABSENT and fell through to the
    # front-face key. Today the fallback also returns 0, but paired with a front-name
    # collision it would return a DIFFERENT card's count. `card_power` in this same file
    # documents exactly this trap for a printed power of 0; the lesson had not been
    # applied to quantity (BS4-19).
    if nl in index:
        return index[nl]
    return index.get(nl.split(" // ")[0], 0)


def card_power(value):
    """A card's printed power/toughness as an int, or ``None`` when it isn't a number.

    Magic prints ``*``, ``1+*``, ``X`` and ``∞`` as often as it prints ``4``, so this
    NEVER coerces — a caller that needs "power 4 or greater" gets ``None`` and must
    decide what unknown means, rather than silently treating a ``*`` as 0. A leading
    sign is accepted because a few cards print negative toughness.

    Nothing in the repo stored P/T before, which left a whole class of card
    ungradeable by any tool: "whenever a creature with power 4 or greater enters"
    (Garruk's Uprising), Doran-style toughness-matters payoffs, and every "power N or
    greater" condition. It also produced a real mis-read — Mossborn Hydra reads like a
    big body but is printed 0/0 and enters with a single counter, so it does not
    trigger Garruk on entry.
    """
    if value is None:
        return None
    # NOTE `str(value or "")` would be wrong here: a printed power of 0 is real and
    # common (every X-creature is 0/0), and `0 or ""` collapses it to unknown.
    s = str(value).strip()
    if not s:
        return None
    try:
        return int(s)
    except ValueError:
        return None


_MANA_SYMBOL_RE = re.compile(r"\{([^}]+)\}")
# Scryfall joins the two castable halves of a split / Room / Adventure card with " // ".
_COST_SPLIT = " // "


def front_face_cost(cost):
    """The half of a mana cost you actually pay — the FRONT face.

    Scryfall stores a split, Room or Adventure card's cost as ``A // B`` (e.g. Funeral
    Room's ``{2}{B} // {6}{B}{B}``), and you never pay both. Reading the merged string
    over-counts pips for EVERY such card — 292 of them in the pool, 15 across the deck
    roster — so a two-half card looked far more colour-hungry than it is: Funeral Room
    read as a ``{B}{B}{B}`` turn-5 play when the door this deck casts is ``{2}{B}``,
    one black pip on turn 3.

    FRONT is the convention, matching ``owned_qty``'s front-face rule for DFCs: it is
    the creature on an Adventure card and the cheap door on a Room. The residual is a
    deck that plays a split card mainly for its BACK half, which then reads cheaper
    than it plays — grade that from the printed card, as with any front-face read.
    """
    return (cost or "").split(_COST_SPLIT, 1)[0]


def primary_type(type_line):
    """The card's type for analysis, read from the FRONT FACE ONLY.

    A two-faced card's type line is stored as `Front // Back`, and a substring scan
    over the whole string reports the BACK face's type whenever it sorts earlier in
    `order` — which for `Land` is always. So `Legendary Creature — God // Land`
    (Ojer Axonil) and `Legendary Artifact // Legendary Artifact Land` (Matzalantli)
    both read as LAND, and every one of deck.py's ~35 `"Land" in primary_type(...)`
    guards then skipped them: excluded from the curve, uncounted as creatures, and
    ADDED to the land total. `consistency 49` reported "Lands: 26/60" for a deck
    holding 25, with keepable computed against a phantom land. 81 pool cards share the
    shape; three were live in decks (Matzalantli in 51/51a, Ojer Kaslem in 50a).

    The front face is the correct read for the same reason G-02 gives for cost: it is
    the half you cast or play. A card whose front really IS a land (Jidoor's
    `Land — Town // Sorcery — Adventure`) still reports Land, because the front says so.

    Lives HERE, not in deck.py, because build_gallery.py had its own copy carrying the
    identical back-face bug — the second copy went on mis-typing the gallery's breakdown
    for as long as it existed separately. One definition, one fix.
    """
    front = (type_line or "").split("//")[0]
    order = ["Land", "Creature", "Planeswalker", "Battle", "Artifact",
             "Enchantment", "Instant", "Sorcery"]
    for t in order:
        if t.lower() in front.lower():
            return t
    return "Other"


def spell_land_text(type_line, text):
    """The LAND face's rules text of a spell you may play as a land instead (Sink into Stupor
    // Soporific Springs), or "" for any other card.

    A MODAL card's back is played straight from hand, so it is a land drop whenever you want
    one. A TRANSFORMING card with a land back (Ojer Axonil, Growing Rites of Itlimoc) is
    not: that land is reached by the front's ability. Of the pool's 81 nonland // Land cards
    50 are modal; the other 31 say "(Transforms from …)" on the back or "transform" on the
    front, and both are read because one of them (Sidequest: Catch a Fish) says it only on
    the front. `primary_type` still calls every one of them by its front, which is right for
    a curve or a role; only a question about LAND DROPS asks this."""
    types, faces = (type_line or "").split(" // "), (text or "").split(" // ")
    if len(types) != 2 or len(faces) != 2:
        return ""
    if primary_type(types[0]) == "Land" or primary_type(types[1]) != "Land":
        return ""
    if "(transforms from" in faces[1].lower() or re.search(r"\btransform", faces[0], re.I):
        return ""
    return faces[1].strip()


def mana_value(cost):
    """Mana value of ONE cost string: generic numbers plus one per non-generic symbol.

    ``X`` counts 0 (as the rules do off the stack). Pass a single face — split costs
    should go through ``front_face_cost`` first, since a split card's *rules* mana
    value is the combined total and that is NOT the number a curve or a
    cast-on-curve probability wants.
    """
    total = 0
    for sym in _MANA_SYMBOL_RE.findall(cost or ""):
        s = sym.strip().upper()
        if s.isdigit():
            total += int(s)
        elif s in ("X", "Y", "Z"):
            continue
        elif "/" in s and any(p.isdigit() for p in s.split("/")):
            # A MONOCOLOR hybrid contributes its larger half (CR 202.3f): {2/G} is
            # mana value 2, not 1. Counting it 1 under-read Wildgrowth Archaic's
            # {2/G}{2/G} as MV 2 against a real 4, and made a recompute disagree
            # with the stored Mana Value column — a two-answers split (batch 5).
            total += max(int(p) for p in s.split("/") if p.isdigit())
        else:
            # A colored, hybrid or phyrexian symbol is worth 1 regardless of how
            # many colours it offers ({W/U} is one mana, not two; {W/P} is 1).
            total += 1
    return total


# ── Land mana PRODUCTION, read from oracle text (BS8-01 / BS8-02) ────────────────────
# Every colour-source count in the toolkit credited a nonbasic land by its colour
# IDENTITY alone, and "{T}: Add one mana of any color" lands are identity Colorless — so
# Surveillance Room, Rumble Arena, Starting Town, Secluded Courtyard and the rest counted
# as ZERO sources. Deck 21a held nine copies of such lands and `consistency` reported
# B 5, prescribing "+15 B sources" against a real deficit of a few; 28 roster decks were
# affected and 30 of the 40 `△ Pip-intensive` flags `mana` printed were artefacts. The
# three copies of the count agreed with each other, so `check_agreement` could not see
# it, and `suggest --lands` skipped every any-colour land and every basic fetch before
# scoring (`prod` was empty). ONE reader of the text, here, so the counter and the
# recommender cannot disagree about what a land produces.
# THE reminder-text stripper. Four private copies of this pattern existed — here (twice),
# in deck.py and in tag_synergies.py — and they were not even the same regex: deck's read
# `\([^()]*\)` and the other three `\([^)]*\)`, which differ the moment a reminder
# contains a nested parenthesis. Measured across all 15,977 pool texts they agree on every
# one, so this consolidation is behaviour-preserving TODAY and the divergence was latent,
# not live — which is exactly the parallel-source-of-truth shape this project keeps paying
# for (G-70, G-35, G-30, G-63, G-71, K-09). `lib` is the canonical home because it imports
# nothing from the project, so deck/tag_synergies can alias it with no cycle.
#
# The STRICTER `[^()]` form wins: on nested text it declines to span from an outer open
# paren to an inner close, which is the conservative direction.
#
# The four original NAMES are kept as aliases rather than rewritten at ~40 call sites:
# `check_patterns`' completeness registry is keyed by (module, attribute name), so
# renaming them would silently drop them out of the gate that proves they still match.
REMINDER_RE = re.compile(r"\([^()]*\)")
_LAND_REMINDER_RE = REMINDER_RE
_ADD_CLAUSE_RE = re.compile(r"\badds?\b[^.\n]*", re.I)
_ANY_COLOR_RE = re.compile(
    r"\b(?:one |two |three |X |that much |an amount of )?mana (?:in any combination )?of any "
    r"(?:one )?(?:color|type)|\bany color\b|\b(?:a|the) chosen color\b"
    # Three more spellings of "you pick the colour", none of which this matched until
    # 2026-10-06, so each produced NOTHING here: "two mana in any combination of COLORS"
    # (Key to the Archive, Cascading Cataracts — the plural has no "any" after "of"), "two
    # mana of DIFFERENT colors" (Firemind Vessel), and "a chosen color" (Desert Cenote, a
    # LAND that read as colourless). Measured over the pool before widening (G-67).
    r"|\bmana in any combination of colors\b|\bmana of different colors\b", re.I)
# "Choose a color. Add … mana of that color" — a per-ACTIVATION choice (Astral Cornucopia,
# Nykthos, Three Tree City), so it is any-colour ACCESS, not the choose-once `chosen` case.
# Matched on the LINE because the choice sits before the Add clause.
_CHOOSE_THEN_THAT_COLOR_RE = re.compile(
    r"\bchoose a colou?r\.\s.*\bmana of that colou?r\b", re.I)
# A colour that depends on what is on the BATTLEFIELD or in exile: Vivid's "For each color
# among permanents you control, add one mana of that color" (Bloom Tender, Faeburrow
# Elder), "a color of a permanent you control" (Meteor Crater), "one of the exiled card's
# colors" (Chrome Mox, Pit of Offerings). Reported in `board`, never in `free` — what it
# makes is a fact about the game, not the deck list — so no land count moves; the
# NONLAND disclosure (`deck.uncounted_mana_sources`) is the reader that needed it, because
# it reported Bloom Tender as producing nothing at all (found 2026-09-27, deck 21).
_BOARD_COLOR_RE = re.compile(
    r"\bfor each colou?r among\b|\bcolou?r of a permanent you control\b"
    r"|\bexiled cards?'?s? colou?rs\b|\bcolou?rs? among\b", re.I)
# "…of any color in your commander's color identity" — bounded by the commander, so it is
# NOT the open any-colour clause `_ANY_COLOR_RE` reads it as (BS11-17).
_COMMANDER_IDENTITY_RE = re.compile(r"\bcommander'?s? colou?r identity\b", re.I)
_EXTRA_MANA_COST_RE = re.compile(r"\{[0-9XC]\}|\{[WUBRG]\}|\{[WUBRG]/[WUBRG]\}")
# A cost that taps something OTHER than the land itself ("{T}, Tap an untapped creature
# you control: Add one mana of any color" — Scene of the Crime). `{T}` is a symbol, so the
# WORD "tap" in a cost is always an additional body; this is the non-mana sibling of
# `_EXTRA_MANA_COST_RE` and files the colour `conditional` rather than free.
_EXTRA_TAP_COST_RE = re.compile(
    r"\btap (?:an|another|two|three|four|\w+) (?:untapped )?"
    r"(?:creature|artifact|permanent|land|token)", re.I)
# Two more non-mana extra costs that the two patterns above could not see, so the land
# read as a FREE five-colour source and `suggest --lands` ranked it beside an untapped
# rainbow land (deck-90 manabase pass, 2026-10-25): an ENERGY payment (Aether Hub,
# "{T}, Pay {E}: Add one mana of any color") and a COUNTER spent from the land
# (Mirrodin's Core, "{T}, Remove a charge counter from this land: Add …").
_EXTRA_RESOURCE_COST_RE = re.compile(
    r"\{e\}|\bremove (?:a|an|one|two|three|\w+) [a-z-]+ counters? from", re.I)
# A colour bounded by the GATES you control (Plaza of Harmony: "Add one mana of any type
# that a Gate you control could produce") depends on the board, like Vivid — in a deck
# with no Gates it adds nothing, so it must not read as a five-colour free source.
_GATE_ONLY_RE = re.compile(r"\ba gate you control could produce\b", re.I)
# A colour usable ONLY on the turn the land enters (Mirrex: "{T}: Add one mana of any
# color. Activate only if this land entered this turn."). From the next turn on the land
# makes {C} alone, so as a source of a colour it is the land you play THAT turn and
# nothing after — it was read as a free five-colour source (deck 97, 2026-11-06). The
# MSH cycle's "…entered this turn OR if you control a basic land" is NOT this: its `or`
# clause is a standing gate, which `land_gate_types` prices (G-87), hence the lookahead.
_ENTRY_TURN_ONLY_RE = re.compile(
    r"\bactivate only if (?:this land|it) entered(?: the battlefield)? this turn\b(?!\s*or\b)",
    re.I)
# Production reachable ONLY by turning the permanent face up or transforming it. Branch of
# Vitu-Ghazi taps for {C} as a land; its "When this land is turned face up, add two mana of
# any one color" line needs it cast face down for {3} via Disguise first, so as a LAND it
# adds no coloured mana at all — and it was reported as a five-colour free source, scoring
# the maximum 10.0 in `suggest --lands` (2026-09-04).
_TRANSFORM_GATED_RE = re.compile(r"\b(?:turned face up|turns? face up|transformed?)\b", re.I)
# "As this land enters, choose a color. {T}: Add one mana of the chosen color." The land
# supplies exactly ONE colour per game, fixed on entry — it is NOT simultaneously a source
# of five. Kept inside `free` because for ACCESS it really is a source of whichever colour
# you name (the same generosity a fetch gets), but reported separately so a breadth-aware
# score does not credit it for colours it can never produce at the same time.
_CHOSEN_COLOR_RE = re.compile(r"\b(?:a|the) chosen color\b", re.I)
# An ability this permanent GRANTS to others is not production it has. Forgotten Monument
# reads `{T}: Add {C}.` then `Other Caves you control have "{T}, Pay 1 life: Add one mana
# of any color."` — it produces colourless and nothing else, yet was read as a five-colour
# free source and rose to #1 in dozens of decks' land suggestions (2026-09-04). The quoted
# ability belongs to the OTHER permanents; whether THEY are in the deck is a different
# question this function is not asked.
_GRANTED_ABILITY_RE = re.compile(
    r"\b(?:other\s+[\w'\- ]{0,30}|[\w'\- ]{1,30}\s+you control)\s+(?:have|has|gains?)\s+[\"“]",
    re.I)
_FETCH_BASIC_RE = re.compile(
    r"search your library for (?:a|an|up to \w+|one or more) basic "
    r"(?:land|plains|island|swamp|mountain|forest)\b", re.I)
# The basic TYPES a fetch may name, for `fetch_types` (2026-10-23). `_FETCH_BASIC_RE` above
# says only THAT a land fetches a basic, and every consumer then credited it with every
# colour the deck runs a basic of — right for Evolving Wilds ("a basic land card"), wrong
# for a TYPED fetch: the SNC hideouts ("a basic Forest, Plains, or Island card"), Maestros
# Theater, the Landscapes. Deck 89 read Maestros Theater (Island/Swamp/Mountain) as a green
# source, and `suggest --lands 89` priced three hideouts as BRG tri-lands above every
# untapped dual. The list runs from "basic" to "card"; "land" anywhere in it means any basic.
_FETCH_TYPES_RE = re.compile(
    r"search your library for (?:a|an|up to \w+|one or more) basic "
    r"((?:land|plains|island|swamp|mountain|forest)"
    r"(?:,?\s+(?:or\s+|and/or\s+)?(?:land|plains|island|swamp|mountain|forest))*)", re.I)
# A fetch for a land TYPE rather than a basic ("Search your library for a Swamp or Forest
# card" — the Onslaught/Zendikar cycle; Potential Horizon's "a land card with a basic land
# type"). It finds a shockland or triome as well as a basic, so what it can make is a fact
# about the DECK's lands, not about its basics. `_FETCH_BASIC_RE` wants the word "basic"
# and never matched one, so until 2026-12-27 every source count read these ten lands as
# ZERO sources and `consistency` showed colours FALLING when one replaced a tapped dual.
_TYPED_FETCH_RE = re.compile(
    r"search your library for (?:an? (?P<t1>Plains|Island|Swamp|Mountain|Forest) or (?:an? )?"
    r"(?P<t2>Plains|Island|Swamp|Mountain|Forest) card|(?P<any>a land card with a basic land type)), "
    r"put it onto the battlefield(?P<tapped> tapped)?", re.I)
_BASIC_TYPE_COLOR = {"plains": "W", "island": "U", "swamp": "B", "mountain": "R",
                     "forest": "G"}
# A mana ability that works only while you control a land of a named TYPE. Two templatings
# exist in the pool, and they are the only two (surveyed 2026-09-26 over every pool land
# with an "activate only if" mana line — 15 of 17 are these two; the other two are an
# artifact gate and an entered-this-turn gate, both board states outside this question):
#   the Verge cycle      "{T}: Add {R}. Activate only if you control a Mountain or a Plains."
#   the MSH basic cycle  "{T}: Add {G} or {W}. Activate only if this land entered this turn
#                         or if you control a basic land."
# Until 2026-09-26 both read as FREE, so every consumer of the source count treated a
# Verge's second colour as always on — deck 17, with ten Verges and few typed lands, read
# ~6 points higher on cast-on-curve than a simulation honouring the gate (G-87). The
# `basic` alternative is captured separately because it names no type: ANY basic land
# satisfies it, the same distinction `tapland_check_types` draws for checklands.
_LAND_GATE_RE = re.compile(
    r"activate only if (?:this land entered this turn or if )?you control "
    r"(?:(?P<basic>a basic land)"
    r"|an? (?P<g1>Plains|Island|Swamp|Mountain|Forest)"
    r"(?: or an? (?P<g2>Plains|Island|Swamp|Mountain|Forest))?)\b", re.I)


_TAPLAND_RE = re.compile(r"enters(?: the battlefield)? tapped", re.I)
# A land that fetches a basic onto the battlefield TAPPED, and whether it has a mana
# ability of its own ({T}: Add …) — see `tapland_kind`'s first branch.
_FETCH_TAPPED_RE = re.compile(r"search your library for [^.]{0,80}?onto the battlefield tapped",
                              re.I)
_OWN_MANA_RE = re.compile(r"\{T\}(?:, [^:]{0,40})?: Add\b", re.I)
_FETCH_UNTAP_RE = re.compile(r"untap that land", re.I)
# A SHOCKLAND states its condition BEFORE the tap clause — "As this land enters, you may
# pay 2 life. If you don't, it enters tapped." — so a cue required AFTER "enters tapped"
# misses all ten Standard-legal ones. Kept as its own alternative, not folded into the
# `unless|if` one, because the two conditions differ in KIND and `tapland_kind` below
# needs to tell them apart.
_TAPLAND_COND_RE = re.compile(
    # "If you were the starting player, this land enters tapped" (Potential Horizon, Desert
    # Cenote, Rising Chicane) puts its condition first: half the games, not always.
    r"if you were the starting player, this land enters tapped|"
    r"enters(?: the battlefield)? tapped[^.\n]*\b(?:unless|if )"
    r"|you may pay \d+ life[\s\S]{0,60}?enters(?: the battlefield)? tapped", re.I)
_TAPLAND_SHOCK_RE = re.compile(
    r"you may pay \d+ life[\s\S]{0,60}?enters(?: the battlefield)? tapped", re.I)
# The `conditional` bucket held FOUR behaviours with OPPOSITE early-game profiles, and
# scored and reported them identically (2026-09-20). Measured over the pool's 87
# conditional lands: "two or FEWER other lands" (11) is untapped exactly on turns 1-3,
# the best tempo land there is; a BASIC-gated clause (32: "a basic land", "two or more
# basic lands", "a Plains", "an Island or a Swamp"…) is untapped from turn two in any
# deck with a real basic count; "two or MORE other lands" (10) is tapped exactly turns
# 1-3; and a board state like "unless a player has 13 or less life" (10) is tapped when
# you want it untapped. `tapland_profile`'s docstring already named that last case — the
# project had half the distinction written down and no way to act on it.
_TAPLAND_FAST_RE = re.compile(
    r"enters(?: the battlefield)? tapped unless you control (?:two|2) or fewer other lands",
    re.I)
# A basic-land gate. Both spellings: the TYPE-named checkland cycle ("a Plains", "an
# Island or a Swamp") and the literal "a basic land" / "two or more basic lands". The
# `other` exclusion is load-bearing — "two or more other lands" is the SLOWLAND, whose
# timing is the opposite, and it must not land here.
# The two TYPE alternatives are CAPTURED (named `t1`/`t2`) so `tapland_check_types` can
# read which basics the gate actually names. One pattern, not two: a second regex for
# "which types" would be a parallel source of truth for the same question, and the two
# would drift the moment a new templating appeared. Capturing changes nothing a
# `.search()` truthiness test sees, which is all every other consumer does.
_TAPLAND_CHECK_RE = re.compile(
    r"enters(?: the battlefield)? tapped unless you control "
    r"(?:(?:a|an|one or more|two or more|\d+) basic lands?"
    r"|(?:a|an) (?P<t1>Plains|Island|Swamp|Mountain|Forest)"
    r"(?: or (?:a|an) (?P<t2>Plains|Island|Swamp|Mountain|Forest))?)",
    re.I)
# Basic land type (== its card name) -> the colour it produces. Public because
# `deck.suggest_lands` needs the same map to read a DECK's basics, and two copies of
# this table is exactly the parallel-source-of-truth shape this project keeps paying
# for. `wastes` is deliberately absent: it produces no colour, so it satisfies no
# type-named checkland gate.
BASIC_TYPE_COLORS = {"plains": "W", "island": "U", "swamp": "B",
                     "mountain": "R", "forest": "G"}


def tapland_check_types(text):
    """Which BASIC TYPES a checkland's gate names, as WUBRG letters.

    None when the land is not a checkland at all; an EMPTY frozenset for the generic
    "unless you control a basic land" form, where any basic satisfies it; a non-empty
    frozenset for the TYPE-named cycle ("unless you control a Plains or an Island").

    The distinction is what `tapland_kind` needs to stop crediting a deck for a gate it
    cannot meet. Before 2026-09-22 both spellings collapsed to `check` and the only thing
    any consumer knew was the deck's TOTAL basic count, so Cori Mountain Monastery — gated
    on a Plains or an Island — earned the untapped premium in a 23-MOUNTAIN mono-red deck,
    where it always enters tapped. Measured over the roster at the fix: 81 (deck, on-colour
    land) pairs across 54 of 114 decks were credited a premium for a land that can never
    be untapped there."""
    m = _TAPLAND_CHECK_RE.search(text or "")
    if not m:
        return None
    return frozenset(BASIC_TYPE_COLORS[g.lower()]
                     for g in (m.group("t1"), m.group("t2")) if g)
# The kinds whose tapping is CONDITIONAL rather than certain. Consumers test membership
# here instead of string-matching, so adding a kind cannot silently change what an
# existing `in ("shock", "conditional")` test means.
TAPLAND_CONDITIONAL_KINDS = ("shock", "fast", "check", "conditional")


# HOW FAST A FETCH DELIVERS (2026-11-30, deck 110). `suggest --lands` withheld the untapped
# premium from EVERY basic fetch, so Prismatic Vista (the basic arrives untapped) scored what
# Terramorphic Expanse (tapped) did, and a land that taps for colourless and later pays {1}
# to fetch a TAPPED basic (Promising Vein) scored above an untapped dual-colour painland.
_FETCH_ABILITY_RE = re.compile(
    r"(?m)^([^:\n]*):[^\n]*search your library for (?:a|an|up to \w+|one or more) basic", re.I)
_FETCH_MANA_COST_RE = re.compile(r"\{(?:\d+|[WUBRGC])\}", re.I)
_FETCH_UNTAP_LANDS_RE = re.compile(
    r"if you control (?:four|five|\w+) or more lands, untap that land", re.I)


def typed_fetch(text):
    """(types, tapped) for a land that fetches a land TYPE — `types` a frozenset of WUBRG
    letters ("a Swamp or Forest card" -> {"B", "G"}; "a land card with a basic land type" ->
    all five), `tapped` whether the land arrives tapped. None for anything else, a BASIC
    fetch included (`land_production`'s `fetch` / `fetch_types` own those)."""
    m = _TYPED_FETCH_RE.search(text or "")
    if not m:
        return None
    types = (frozenset("WUBRG") if m.group("any") else
             frozenset(_BASIC_TYPE_COLOR[m.group(g).lower()] for g in ("t1", "t2")))
    return types, bool(m.group("tapped"))


def fetch_delivery(text):
    """For a land that fetches a basic or a land TYPE: "untapped" (the basic arrives untapped — Prismatic
    Vista), "partial" (tapped, untapped once you control four lands — Fabled Passage),
    "tapped" (Evolving Wilds), or "delayed" (the fetch costs MANA on top of tapping and
    sacrificing — Promising Vein's {1}). None for a land that fetches no land. A land-TYPE
    fetch ("a Swamp or Forest card") reads "untapped": what it finds may still enter tapped,
    a fact about the deck's lands that `deck.typed_fetch_reach` answers."""
    t = text or ""
    tf = typed_fetch(t)
    if tf:
        return "tapped" if tf[1] else "untapped"
    m = _FETCH_ABILITY_RE.search(t)
    if m:
        if _FETCH_MANA_COST_RE.search(m.group(1)):
            return "delayed"
    elif not _FETCH_BASIC_RE.search(t):
        return None          # an enters-trigger fetch (the SNC hideouts) falls through
    if _FETCH_TAPPED_RE.search(t):
        # Only a LAND-COUNT untap is "partial": it is true from turn four in every deck.
        # Elven Passage untaps only if you behold an Elf, a fact about the deck this helper
        # cannot see, so it reads "tapped" (scored conservatively, like `·tapped?`).
        return "partial" if _FETCH_UNTAP_LANDS_RE.search(t) else "tapped"
    return "untapped"


def fetch_mana_cost(text):
    """How much mana a land's basic fetch costs on top of tapping and sacrificing it: 1 for
    Shire Terrace's "{1}, {T}, Sacrifice this land", 0 for Evolving Wilds or no fetch."""
    m = _FETCH_ABILITY_RE.search(text or "")
    return mana_value("".join(_FETCH_MANA_COST_RE.findall(m.group(1)))) if m else 0


def tapland_kind(text, basic_types=None):
    """None | "shock" | "fast" | "check" | "conditional" | "unconditional" — how a land enters.

    `basic_types` is the set of WUBRG letters the DECK's basic lands produce, and it is
    what makes a TYPE-NAMED checkland answerable. Pass it and a gate the deck cannot meet
    ("unless you control a Plains or an Island" in a deck with no Plains and no Island)
    reports `unconditional`, which is the literal truth there — it always enters tapped —
    so it neither earns the untapped premium nor prints `·check`. Omit it (the default)
    and the function behaves exactly as before, which is what `wishlist --rank` and any
    other deckless caller needs. The GENERIC "unless you control a basic land" form names
    no type and is unaffected: `tapland_check_types` returns an empty set for it, and the
    deck's basic COUNT is still the thing that decides it, one layer up in `_land_value`.

    ONE definition, three consumers: `deck.tapland_profile` (the tempo line `consistency`
    prints), `deck.suggest_lands`' `·tapped?` marker, and `wishlist._land_value`'s untapped
    premium. The third was the residual left after 2026-09-04's first pass fixed the other
    two: Hallowed Fountain read conditional on both REPORTING surfaces while the SCORING
    surface still withheld the premium, so it valued at 8.0 as though it always entered
    tapped.

    "shock" and "conditional" are separated because the conditions differ in kind. A
    shockland's is payable AT WILL — the same reasoning that already treats Mana
    Confluence's pay-life cost as a real source every turn — so it earns the untapped
    premium. A board-state condition ("unless you control two or more other lands") may
    simply not be met, so it stays scored conservatively as tapped and prints `·tapped?`
    for a human to judge (G-37).
    """
    if not _TAPLAND_RE.search(text or ""):
        # A FETCH WITH NO MANA OF ITS OWN (Batch G, 2026-11-02). Evolving Wilds, Hobbit
        # Hole, the SNC hideouts: the land itself enters untapped, but it makes no mana —
        # its only job is to fetch a basic that "enters the battlefield tapped", so the
        # mana arrives a turn later exactly as from a tapland. Read as untapped, Hobbit Hole
        # scored like an untapped dual in `suggest --lands` (11.5, no `·tapped`). A fetch
        # land that ALSO taps for mana (the Landscapes, Urza's Cave) keeps its own untapped
        # mana and stays None; Fabled Passage's "untap that land" if you control four
        # lands is a board condition, so it reads "conditional".
        if (_FETCH_TAPPED_RE.search(text or "") and not _OWN_MANA_RE.search(text or "")):
            return "conditional" if _FETCH_UNTAP_RE.search(text) else "unconditional"
        return None
    if _TAPLAND_SHOCK_RE.search(text):
        return "shock"
    if _TAPLAND_FAST_RE.search(text):
        return "fast"
    if _TAPLAND_CHECK_RE.search(text):
        need = tapland_check_types(text)
        if need and basic_types is not None and not (need & set(basic_types)):
            return "unconditional"
        return "check"
    return "conditional" if _TAPLAND_COND_RE.search(text) else "unconditional"


def land_production(text, colors_cell=None, commander=None):
    """What a LAND produces, from its oracle text plus its identity cell.

    Returns a dict with four sets of WUBRG letters and two booleans:
      free         colours it can add with no extra mana cost and no spending restriction
                   (identity colours are included — a land's identity IS its mana
                   symbols — plus any `Add {W}`-style clause, plus all five for an
                   unconditional any-colour ability)
      restricted   colours added only under "Spend this mana only …" (a Village-cycle
                   land, Castle Doom) and not also added freely
      conditional  colours added only by an ability with an extra MANA cost or a
                   sacrifice in it ("{1}, {T}: Add one mana of any color" — Capital City,
                   Captivating Cave; "{T}, Sacrifice this land: Add …") and not also free
      any          True when some ability reads "mana of any color" (or "the chosen
                   color"), whatever its cost or restriction
      board        colours added only by a clause whose colour depends on the BOARD or
                   exile (Vivid's "for each color among permanents you control", Meteor
                   Crater, Chrome Mox) — never folded into `free`, so no count moves;
                   the nonland disclosure reports it
      entry        colours added only by an ability usable on the turn the land ENTERS
                   ("Activate only if this land entered this turn" — Mirrex). Never in
                   `free`: from the next turn the land makes {C} alone, so a deck count
                   must not treat it as a source of those colours; `deck_source_profile`
                   leaves it out and labels it
      fetch        True when it searches for a BASIC land (Evolving Wilds, Fabled
                   Passage, the Halflingcycling-style riders excluded because they need
                   a creature type)
      fetch_types  None when the fetch may find ANY basic ("a basic land card"); else a
                   frozenset of WUBRG letters for the basic types it names ("a basic
                   Forest, Plains, or Island card" -> {"G", "W", "U"}). Callers credit a
                   fetch only with the deck's basics of those types (2026-10-23).
      fetch_land   the land TYPES a nonbasic typed fetch names, as WUBRG letters ("a Swamp
                   or Forest card" -> {"B", "G"}), else None. Not folded into `fetch`: it
                   finds typed duals as well as basics, so only a caller holding the whole
                   manabase can say which colours it reaches (`deck_source_profile`).
      gated        {colour: frozenset of WUBRG letters} for a colour in `free` that the
                   land adds ONLY while you control a land of a named basic TYPE — the
                   Verge cycle's second colour ("Activate only if you control a Mountain
                   or a Plains" -> {"R", "W"}). An EMPTY frozenset means the gate is "a
                   basic land" of any type (the MSH cycle). Like `chosen`, it is a subset
                   of `free` rather than a separate bucket, so a caller that only asks
                   "can this land ever make R" is unaffected; a caller that COUNTS a
                   deck's sources prices it against the deck's own lands
                   (`gated_source_credit`, G-87). A colour also added ungated on another
                   line is not gated.

    Rules, and why: reminder text is stripped first (a Treasure reminder quotes "Add one
    mana of any color" — every Treasure maker would read as a rainbow land); each
    ability owns its LINE, so the cost before the colon and the "spend only" rider after
    the Add sentence are read per line, which is how Magic prints them; a paying-life
    cost (Mana Confluence) is NOT conditional — it is a real source every turn; an extra
    mana symbol in the cost IS, because the land is then a filter, not a source on the
    turn you need the colour. A colour that is free on one line is free, whatever other
    lines say. Pure (regex only), so the counters and the recommender share it.

    `commander` (BS11-17): the deck's commander colour identity, for "Add one mana of any
    color in your commander's color identity" (Command Tower, Arcane Signet). None means
    UNKNOWN (a deckless caller) and keeps the old all-five reading; a set — empty for a
    deck with no commander — is what the card really adds there. Without it a G/W/U Brawl
    deck read Command Tower as a black and red source and printed a "B (2), R (2)" splash.
    """
    txt = _LAND_REMINDER_RE.sub(" ", text or "")
    free, restricted, conditional, chosen, board = set(), set(), set(), set(), set()
    entry = set()
    gated, ungated = {}, set()
    any_color = fetch = False
    saw_mana_ability = False
    for line in txt.splitlines():
        # Production you can only reach by transforming the card is not production you
        # have as a LAND. Skipped whole: the clause is inside a triggered ability whose
        # trigger cannot fire while the permanent is the land you played.
        if _TRANSFORM_GATED_RE.search(line) or _GRANTED_ABILITY_RE.search(line):
            continue
        low = line.lower()
        cost = line.split(":", 1)[0] if ":" in line else ""
        extra_cost = (bool(_EXTRA_MANA_COST_RE.search(cost))
                      or bool(_EXTRA_TAP_COST_RE.search(cost))
                      or bool(_EXTRA_RESOURCE_COST_RE.search(cost))
                      or "sacrifice" in cost.lower())
        limited = "spend this mana only" in low
        cols = set()
        printed = set()     # colours this line names as a mana SYMBOL — fixed, never chosen
        line_chosen = False
        if ((_BOARD_COLOR_RE.search(line) or _GATE_ONLY_RE.search(line))
                and _ADD_CLAUSE_RE.search(line)):
            if not limited:
                board |= set("WUBRG")
            continue
        if _CHOOSE_THEN_THAT_COLOR_RE.search(line):
            any_color = True
            cols |= set("WUBRG")
        for m in _ADD_CLAUSE_RE.finditer(line):
            clause = m.group(0)
            if "{" in clause or re.search(r"\bmana\b", clause, re.I):
                saw_mana_ability = True
            if _COMMANDER_IDENTITY_RE.search(clause):
                if commander is None:
                    any_color = True
                    cols |= set("WUBRG")
                else:
                    cols |= set(commander) & set("WUBRG")
                continue
            printed |= {c for c in "WUBRG" if "{" + c + "}" in clause}
            cols |= printed
            if _ANY_COLOR_RE.search(clause):
                any_color = True
                cols |= set("WUBRG")
                if _CHOSEN_COLOR_RE.search(clause):
                    line_chosen = True
        if not cols:
            continue
        if _ENTRY_TURN_ONLY_RE.search(line):
            entry |= cols
            continue
        if limited:
            restricted |= cols
        elif extra_cost:
            conditional |= cols
        else:
            free |= cols
            need = land_gate_types(line)
            if need is None:
                ungated |= cols
            else:
                for col in cols:
                    gated[col] = need
            if line_chosen:
                # A Thriving land's "Add {B} or one mana of the chosen color": the {B} is
                # fixed. Identity used to strip it back out below; now that identity is
                # only a fallback for a text with no mana ability, the line says so itself.
                chosen |= cols - printed
    fetch_types = None
    if _FETCH_BASIC_RE.search(txt):
        fetch = True
        named, anybasic = set(), False
        for m in _FETCH_TYPES_RE.finditer(txt):
            for w in re.findall(r"land|plains|island|swamp|mountain|forest", m.group(1), re.I):
                if w.lower() == "land":
                    anybasic = True
                else:
                    named.add(_BASIC_TYPE_COLOR[w.lower()])
        if named and not anybasic:
            fetch_types = frozenset(named)
    restricted -= free
    conditional -= free | restricted
    # Identity LAST, and only where the text did not already file the colour under a
    # restriction: a land's identity is its mana symbols, so it is the right fallback for
    # a row whose text is blank (K-11) or unusual, but Mudflat Village's {B} is
    # "spend only to cast a creature spell" and identity must not launder it into free.
    # And only where the text printed NO mana ability at all: a land whose own Add clause
    # makes {C} has told us what it makes, and identity from an ACTIVATION cost is not
    # production — Duskmantle, House of Shadow ("{T}: Add {C}." / "{U}{B}, {T}: … mills")
    # read as an untapped U/B dual and topped `suggest --lands` (2026-10-25).
    ident = card_colors(colors_cell) if colors_cell and not saw_mana_ability else set()
    free |= ident - restricted - conditional
    # A colour reachable by a route OTHER than the choose-once clause is not choose-once.
    chosen &= free - (ident - restricted - conditional)
    gated = {c: need for c, need in gated.items() if c in free and c not in ungated}
    return {"free": free, "restricted": restricted, "conditional": conditional,
            "chosen": chosen, "any": any_color, "fetch": fetch,
            "fetch_types": fetch_types, "gated": gated,
            "fetch_land": (typed_fetch(txt) or (None,))[0],
            "board": board - free - restricted - conditional,
            "entry": entry - free - restricted - conditional}


def land_gate_types(line):
    """The basic TYPES a land's mana-ability gate names, as WUBRG letters.

    None when the line carries no such gate; an EMPTY frozenset for "you control a basic
    land" (any basic satisfies it); otherwise the named types ("a Mountain or a Plains" ->
    {"R", "W"}). The same return convention as `tapland_check_types`, which answers the
    checkland version of this question."""
    m = _LAND_GATE_RE.search(line or "")
    if not m:
        return None
    if m.group("basic"):
        return frozenset()
    return frozenset(BASIC_TYPE_COLORS[g.lower()]
                     for g in (m.group("g1"), m.group("g2")) if g)


def land_basic_types(type_line):
    """The basic land TYPES a land carries on its FRONT face, as WUBRG letters —
    "Land — Mountain Forest" -> {"R", "G"}; a basic Forest -> {"G"}; a Verge -> empty.
    What satisfies a type-named gate is the TYPE, not the name, so a shockland enables
    a Verge exactly as a basic of that type does."""
    front = (type_line or "").split("//")[0]
    return frozenset(col for t, col in BASIC_TYPE_COLORS.items()
                     if re.search(rf"\b{t}\b", front, re.I))


# How many OTHER lands a gated land is assumed to be checked against: "the chance at
# least one of the two lands you already control on turn three" satisfies it. It is the
# framing `wishlist._CHECKLAND_BASIC_FLOOR` already rests on for the checkland version of
# the same question ("do I control a land of this type yet"), so the two cannot disagree
# about what "met" means. Turn three rather than later because a source count feeds the
# cast-on-curve table, and a colour you only have from turn six is not a curve source.
GATE_LANDS_IN_PLAY = 2


def gated_source_credit(enablers, nlands):
    """0.0–1.0 — how much of a SOURCE a type-gated colour is in a deck.

    P(at least one of the GATE_LANDS_IN_PLAY other lands you control satisfies the gate),
    hypergeometric over the deck's OTHER lands: `enablers` of them qualify, out of
    `nlands - 1`. At 12 enablers in a 24-land deck it reads 0.78 (the checkland floor's
    76% figure); at 5 it reads 0.40; with none it is 0 — the colour cannot be made."""
    others = nlands - 1
    if enablers <= 0 or others <= 0:
        return 0.0
    k = min(GATE_LANDS_IN_PLAY, others)
    e = min(enablers, others)
    return 1.0 - math.comb(others - e, k) / math.comb(others, k)


class WrongSchema(Exception):
    """Refused to write a CSV that isn't the card library (see ``csv_schema_error``)."""


def csv_schema_error(path, header=None):
    """Why ``path`` must NOT be written with the canonical library ``header``, or None.

    ``write_rows`` emits exactly ``HEADER``, so pointing a library writer at a DERIVED
    file silently drops every extra column. ``tag_synergies.py`` / ``enrich.py`` take a
    ``path`` argument, and CLAUDE.md tells you to re-tag ``card-pool.csv`` — which used
    to rewrite the pool with the 8 library columns, destroying ``Rarity`` /
    ``Legalities`` / ``Released`` and silently breaking every format filter, rotation
    flag and wildcard price (audit F-02). ``check_all`` couldn't catch it: INV-03 only
    checks that the derived files EXIST.

    A missing or empty file is fine (a fresh temp, or a first write); a file whose
    header already matches is fine. Anything else is refused by name.
    """
    header = header or HEADER
    if not os.path.exists(path) or os.path.getsize(path) == 0:
        return None
    try:
        with open(path, newline="", encoding="utf-8") as fh:
            existing = next(csv.reader(fh), None)
    except OSError as e:
        return f"could not read the existing header of {os.path.basename(path)}: {e}"
    if existing is None or existing == header:
        return None
    # An OLDER version of this writer's own schema is not a different schema. Every
    # derived file here grew by APPENDING columns (the pool gained Legalities/Released,
    # then Power/Toughness), so a header that is a PREFIX of the one being written loses
    # nothing — and refusing it blocked exactly the rebuild G-21 and INV-03 prescribe for
    # a pre-column pool ("would DROP columns", with nothing to drop; broad-scan BS11-21).
    # Prefix, not subset, and at least half the columns: a file that merely shares a few
    # leading names (a 1-column list, or the library beside the pool, which diverge at
    # column 8) is still refused.
    if (len(existing) >= max(2, len(header) // 2)
            and existing == header[:len(existing)]):
        return None
    lost = [c for c in existing if c not in header]
    # Direction-NEUTRAL wording. F-02 was "a library writer pointed at a derived
    # file", and the message said so literally — which read backwards the moment the
    # MIRROR guard landed (build_pool/build_mana/parse_matches `--out`): it called
    # card-library.csv "not the card library" and advised rebuilding it with a
    # derived builder, i.e. the very thing being refused (broad-scan Batch G). State
    # the mismatch and name the owning tool instead of assuming which side is which.
    return (f"{os.path.basename(path)} already holds a DIFFERENT schema: its header is "
            f"{existing}, but this writer emits {header}. Writing it would DROP "
            f"{lost or 'columns'}. Refusing (audit F-02 and its mirror) — each file is "
            f"written by the tool that OWNS it: card-library.csv by the ingest/enrich "
            f"writers, card-pool.csv by build_pool.py, card-mana.csv by build_mana.py.")


def write_rows(rows, path=DEFAULT_CSV, *, backup=True):
    """Write rows (list of dicts) back to the CSV using the canonical header.

    Uses QUOTE_MINIMAL so fields containing commas/quotes/newlines are escaped
    per standard CSV rules, matching the formatting the header established. The
    write goes through ``atomic_write`` (temp file + timestamped ``.bak`` + atomic
    replace), so an interrupted write can't truncate the canonical inventory. Pass
    ``backup=False`` when writing to a scratch temp the caller will promote itself.

    Raises ``WrongSchema`` if ``path`` is an existing CSV with a DIFFERENT header —
    the writer emits only ``HEADER``, so that would silently destroy a derived file's
    extra columns (audit F-02). See ``csv_schema_error``.
    """
    problem = csv_schema_error(path)
    if problem:
        raise WrongSchema(problem)

    def _write(fh):
        writer = csv.DictWriter(fh, fieldnames=HEADER, quoting=csv.QUOTE_MINIMAL)
        writer.writeheader()
        for row in rows:
            # Only emit known columns, in canonical order; ignore stray keys.
            writer.writerow({col: (row.get(col, "") or "") for col in HEADER})

    atomic_write(path, _write, backup=backup)


_POOL_CSV = os.path.join(REPO_ROOT, "card-pool.csv")


# ── Card ability-distinctiveness ────────────────────────────────────────────
# The deck theme model already weights how RARE a theme is across DECKS (idf) — but
# nothing measured how generic a CARD's own abilities are, so a body carrying five
# common tags (etb; tokens; sacrifice; lifegain; pump) tripped broad synergy-overlap
# checks everywhere, indistinguishable from a card with a genuinely distinctive
# mechanic. This model supplies the missing CARD-level signal: the pool-rarity of a
# card's own ability tags. Evergreen combat keywords + broad role descriptors are
# incidental to a card (a trample body isn't "distinctive"), so they're excluded —
# the same low-signal set wishlist.NON_SIGNAL_TAGS / deck.GENERIC_THEMES intend, kept
# local so lib has no import cycle.
_EVERGREEN_TAGS = frozenset({
    "flying", "trample", "menace", "deathtouch", "lifelink", "vigilance", "haste",
    "reach", "first strike", "double strike", "ward", "hexproof", "shroud", "prowess",
    "defender", "indestructible", "protection", "intimidate", "fear", "evasion",
    "combat", "aggro", "tempo", "pump", "defense", "resilience", "selection", "value",
})


def _creature_subtypes(tline):
    """Subtypes after the em-dash on a CREATURE face ('Creature — Human Warrior' ->
    {'Human','Warrior'}). CREATURE-only on purpose: creature subtypes are tribes
    (identity, handled by the tribal model), whereas noncreature subtypes are often
    mechanics we DO want to score (Equipment, Aura, Saga, Vehicle, Food, Clue). DFC-aware."""
    out = set()
    for face in (tline or "").split(" // "):
        if "—" not in face:
            continue
        pre, post = face.split("—", 1)
        if "Creature" not in pre:
            continue
        out.update(post.split())
    return out


def pool_ability_model(_cache={}):
    """Pool ability-rarity model, memoized on the pool file's (mtime_ns, size).
    Returns (idf, tribe_tags, n):
      idf         {tag: log(N/(1+df))} over the full pool — a tag on FEW cards scores high.
      tribe_tags  capitalized creature SUBTYPES seen anywhere in the pool (Human, Ape,
                  Otter, …) — identity, not ability, so a niche tribe doesn't read as a
                  distinctive MECHANIC.
      n           pool card count.
    Empty model ({}, set(), 0) if the pool is missing — callers degrade to a neutral 0.0.

    KEYED, not held forever (broad-scan BS6-08). It used to memoize on a bare `if
    _cache:`, so the FIRST call won permanently: a `build_pool.py` run inside a
    long-lived process served the old model afterwards, and — worse — a first call made
    before the pool existed pinned the empty model for the life of the process, which is
    a SILENT degradation rather than a visible one. `card_distinctiveness` then returns
    the structural term alone and `cuts`' `Uq` co-signal quietly flattens, with nothing
    printed. Every other reference-table loader here keys on (mtime_ns, size) — the same
    reasoning `deck._file_memo` documents, including why ns beats getmtime's float
    seconds — and this was the one that did not.

    `cache_clear()` is exposed for the same reason `_file_memo` exposes it: a test that
    repoints `_POOL_CSV` needs to invalidate deterministically rather than hope the
    stat key differs.
    """
    try:
        st = os.stat(_POOL_CSV)
        key = (_POOL_CSV, st.st_mtime_ns, st.st_size)
    except OSError:
        key = (_POOL_CSV, None, None)
    if _cache.get("key") == key:
        return _cache["idf"], _cache["tribes"], _cache["n"]
    import math
    df, tribes, n = {}, set(), 0
    if os.path.exists(_POOL_CSV):
        with open(_POOL_CSV, newline="", encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
                n += 1
                for t in (r.get("Synergies") or "").split(";"):
                    t = t.strip()
                    if t:
                        df[t] = df.get(t, 0) + 1
                tribes |= _creature_subtypes(r.get("Type") or "")
    idf = {t: math.log(n / (1 + c)) for t, c in df.items()} if n else {}
    _cache.update(key=key, idf=idf, tribes=tribes, n=n)
    return idf, tribes, n


def _pool_model_cache_clear(_cache=None):
    """Drop the memoized pool ability model (see `pool_ability_model`)."""
    pool_ability_model.__defaults__[0].clear()


pool_ability_model.cache_clear = _pool_model_cache_clear


def distinctiveness_score(tags, idf, tribe_tags, n, *, k=2):
    """Pure 0–10 score of how distinctive a card's ABILITIES are, from the pool-rarity
    of its own synergy tags. Evergreen keywords and bare creature TRIBES are dropped
    (incidental / identity, not ability); the score is the mean of the card's k RAREST
    remaining tags' idf, normalized by the pool's max idf (log N) — so a standout
    mechanic isn't diluted by also carrying etb/tokens. A vanilla or purely-generic-
    ability card scores ~0. Pure (no I/O) so it's unit-testable with a hand-built model."""
    if not n or not idf:
        return 0.0
    import math
    ability = [t for t in tags
               if t.lower() not in _EVERGREEN_TAGS and t not in tribe_tags and t in idf]
    if not ability:
        return 0.0
    ceil = math.log(n) or 1.0
    top = sorted((idf[t] for t in ability), reverse=True)[:k]
    return round(min(10.0, 10.0 * (sum(top) / len(top)) / ceil), 1)


# ── Structural distinctiveness (oracle-text shape) ──────────────────────────
# The tag-rarity metric above is bounded by tag QUALITY: a distinctive card mis-tagged
# etb/tokens still reads generic (Ragnarok's dies-trigger, Thousand-Year Storm's copy
# payoff). This complementary signal reads the oracle TEXT's STRUCTURE — an unusual
# (non-ETB) trigger, an activated ability, rule-bending / replacement language,
# modality — to catch "this card does something the tags didn't capture," with NO
# corpus / build artifact / normalization pipeline (the cheap alternative to a text
# TF-IDF model). card_distinctiveness takes the MAX of the two signals, so a
# mis-calibration here can RESCUE a mis-tagged card but never scramble the ranking.
_STRUCT_REMINDER_RE = REMINDER_RE  # parenthetical reminder text — not an ability
# A triggered ability on an event OTHER than a plain ETB — the distinctive shape a
# generic "when this enters" token/lifegain body lacks. (Conservative: a combined
# "enters or attacks" trigger is skipped by the enters-lookahead — safe, it only
# under-fires, and the metric only ever RAISES.)
_STRUCT_NONETB_TRIGGER_RE = re.compile(
    r"when(?:ever)?\b(?![^.]*\benters\b)[^.]*?\b("
    r"dies|attacks?|blocks?|deals? (?:combat )?damage|leaves the battlefield|"
    r"you (?:cast|draw|gain|sacrifice|discard|cycle)|is (?:dealt|put into)|"
    r"an? (?:opponent|player)|beginning of|end step|upkeep|becomes)\b", re.I)
# An activated ability whose effect is NOT a bare mana ability ("{T}: Add …", generic).
_STRUCT_ACTIVATED_RE = re.compile(r"(?mi)^\s*[^:\n]{1,60}:\s*(?!add\b)\S")
# Rule-bending / replacement / asymmetric / recursion / free-cast language.
_STRUCT_RULEBEND_RE = re.compile(
    r"\b(instead|rather than|if you would|as though|can't be|without paying|"
    r"any number of|additional|extra turn|double|for each|as long as|"
    r"each (?:opponent|player)|from (?:your |a )?(?:graveyard|exile)|"
    r"search your library|copy)\b", re.I)
_STRUCT_MODAL_RE = re.compile(
    r"(choose (?:one|two|up to)|\bkicker\b|•|escape|adventure|foretell|"
    r"\bmodal\b|\bconvoke\b)", re.I)


def structural_distinctiveness(text):
    """0–10 heuristic for how much a card's oracle TEXT does BEYOND a plain body, from
    structural cues (an unusual non-ETB trigger, a non-mana activated ability, rule-
    bending / replacement language, modality, clause depth). Complements the tag-rarity
    metric for cards whose distinctive ability was tagged generically. Pure (regex only)
    — no corpus, no I/O, no normalization pipeline. A vanilla / french-vanilla / plain-
    ETB body reads low; a dies-trigger-that-recurs or a copy engine reads high."""
    t = _STRUCT_REMINDER_RE.sub(" ", text or "")
    if not t.strip():
        return 0.0
    score = 0.0
    if _STRUCT_NONETB_TRIGGER_RE.search(t):
        score += 4.0
    if _STRUCT_ACTIVATED_RE.search(t):
        score += 3.0
    if _STRUCT_RULEBEND_RE.search(t):
        score += 3.0
    if _STRUCT_MODAL_RE.search(t):
        score += 2.0
    # Clause depth, LIGHTLY: extra sentences beyond the first, capped low — a wordy
    # card isn't thereby distinctive, so verbosity can never carry the score alone.
    clauses = [c for c in re.split(r"[.\n]", t) if c.strip()]
    score += min(max(len(clauses) - 1, 0), 2) * 0.5
    return round(min(10.0, score), 1)


def card_distinctiveness(tags, text=""):
    """0–10 ability-distinctiveness for a card — the MAX of two complementary signals:
    tag-rarity (pool tag-idf) and structural (oracle-text shape). A distinctive card
    mis-tagged generically is still caught by its text structure, while a truly generic
    card (low on both) stays ~0. Structural only ever RAISES the score, so it can
    rescue a mis-tag but never scramble the ranking. Pool unavailable → tag term 0;
    text omitted → tag-only (backward-compatible with the tag-only call)."""
    idf, tribes, n = pool_ability_model()
    tag_score = distinctiveness_score(tags, idf, tribes, n)
    return max(tag_score, structural_distinctiveness(text))


def eprint(*args, **kwargs):
    """Print to stderr (keeps machine-readable output clean on stdout)."""
    print(*args, file=sys.stderr, **kwargs)


# ── Collection freshness (G-10's premise, made visible) ──────────────────────────────
# `import_collection.py` is the ONLY writer that sets owned counts EXACTLY (including
# down); everything else is a lower bound by construction. That fact lived only in
# prose, so every craft-cost surface quoted `Quantity Owned` as if it were current —
# and in one 2026-08-26 session a card the user owned read OWNED: 0 and was excluded
# from a recommendation on a wildcard cost they did not owe, while a deck's craft list
# read 19 missing against a real 4. The stamp records the one fact the CSVs cannot:
# WHEN the counts were last exact. A sidecar is justified here for the same reason the
# match watermark rejected one is inverted — matches.csv already stored its dates; the
# library stores no reconcile date anywhere, and mtime is not one (F-04: backups copy
# the source's mtime; git checkouts rewrite it).
COLLECTION_STAMP = os.path.join(REPO_ROOT, "collection-stamp.json")


def write_collection_stamp(rows, tool="import_collection", path=None):
    """Record an EXACT reconcile. Called only by writers whose counts are
    authoritative — a deck-dump import or a craft reconcile is a lower bound and must
    NOT advance this (the watermark's hand-row rule, one subsystem over)."""
    import datetime as _dt
    import json as _json
    with open(path or COLLECTION_STAMP, "w", encoding="utf-8") as fh:
        _json.dump({"reconciled": _dt.date.today().isoformat(),
                    "rows": int(rows), "tool": tool}, fh, indent=1)
        fh.write("\n")


def collection_stamp_note(max_age_days=30, path=None):
    """One-line ⓘ note when owned counts are not trustworthy, else None.

    Three states: no stamp (never exactly reconciled — the current repo's real state),
    a stamp older than `max_age_days`, or fresh (None). Report-only; callers print it
    beside a craft cost or an OWNED figure, never gate on it."""
    import datetime as _dt
    import json as _json
    p = path or COLLECTION_STAMP
    try:
        with open(p, encoding="utf-8") as fh:
            stamp = _json.load(fh)
        # A stamp that is valid JSON but not an OBJECT (a bare list, a string) raised
        # AttributeError on `.get` — past the except below and into every craft-cost
        # surface that prints this note (broad-scan BS11-30). It is unreadable, so it
        # reads as "never reconciled", the conservative state.
        if not isinstance(stamp, dict):
            raise ValueError("collection stamp is not a JSON object")
        when = _dt.date.fromisoformat(str(stamp.get("reconciled", "")))
        # A FUTURE date (a hand edit, a clock error) gave a negative age and read as
        # fresh forever. Nothing reconciles in the future, so it cannot vouch either.
        if when > _dt.date.today():
            raise ValueError("collection stamp is dated in the future")
    except (OSError, ValueError):
        return ("ⓘ owned counts are LOWER BOUNDS — the collection has never been "
                "exactly reconciled (run import_collection.py with a tracker export; "
                "deck-dump imports only ever raise counts, G-10)")
    age = (_dt.date.today() - when).days
    if age > max_age_days:
        return (f"ⓘ owned counts last exactly reconciled {age} days ago "
                f"({when.isoformat()}) — consider a fresh import_collection.py run "
                f"before spending wildcards on them")
    return None
