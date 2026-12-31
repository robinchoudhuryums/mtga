#!/usr/bin/env python3
"""Builder projects — a deck-building pile kept as data, with everything else derived.

A Builder project is one JSON file, `builds/<slug>/build.json`, holding ONLY what a person
(or Claude) decided by hand:

  * which decks the project builds (ids, in display order, each with a short key),
  * which piles exist (label, intro, the deck a pile favours),
  * which cards are in the project and on which pile,
  * the REASON written for each card, and the version of each deck it was written against.

Everything else — oracle text, cost, type, rarity, owned count, roles, whether a deck runs
the card, whether it is protected, each deck's live stats, its nonland list with `cuts`
ranks — is DERIVED at read time from the repo, by calling the deck model (never by
re-implementing it). That split is the lesson of the Sultai pile board: stats typed into a
page went stale at the first swap, and the reason is the only part worth storing.

A reason records `graded_at`: a hash of each deck's card list when the reason was written.
`check` reports a reason whose deck has changed since, because a placement can go stale when
a deck changes plan (three "fits neither" cards on the Sultai board had been graded for a
plan the deck no longer had). The theme-fit grade is deliberately NOT stored or shown as a
verdict here — it misreads graveyard polarity and interaction (G-42).

Subcommands:
  new <slug> --decks ID [ID …] [--keys K …] [--title T]
  new <slug> --seed [--format F] [--colors C] [--commander NAME] [--seed-key K] [--seed-label L]
                                     a PILE-FIRST board: a placeholder deck (builds/<slug>/seed.txt,
                                     the commander only) stands in until the deck is drafted
  attach <slug> KEY ID               replace the seed deck under KEY with the real deck; every
                                     pick and verdict on KEY carries over
  add <slug> NAME … [--file F] [--pile P] [--src S]
  add-deck <slug> ID [--key K] [--label L]   a deck joins an existing build, with its own pile
  place <slug> CARD PILE
  reason <slug> CARD --text "…" [--group G]
  hidden <slug> CARD --role interaction|card-advantage [--remove]
                                     a role the classifier misses but the card really plays
  check <slug>                       stale reasons, unresolved names, unplaced cards
  picks <slug> [FILE|-]              the board's "Copy as text" block → swap --package lines
  derive <slug> [--out FILE] [--no-tempo]   the page's data (cards + live deck stats)
  site --out DIR [--no-tempo]       every build for GitHub Pages, offline: DIR/builder.html,
                                     DIR/builds/<slug>.html and DIR/builds/index.json
  render <slug> --target pages|artifact --out DIR [--no-tempo] [--no-images]
                                     the page: scripts/builder_template.html + the derived
                                     data (PAGE = TEMPLATE + DATA). `artifact` also writes
                                     img/lg/ (672 px) and img/thumbs.jpg next to it; `pages`
                                     hot-links Scryfall and needs no image files.

Run from the repo root, e.g. `python3 scripts/builder.py check sultai`.
"""
import argparse
import datetime
import hashlib
import json
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import REPO_ROOT, alias_front, atomic_write, prune_backups  # noqa: E402

BUILDS_DIR = os.path.join(REPO_ROOT, "builds")
SCHEMA = 1
DEFAULT_GROUPS = {}
ROLE_GROUP = [("Interaction", ("Removal", "Sweeper", "Counter")),
              ("Card advantage", ("Card advantage",)),
              ("Ramp", ("Ramp",)),
              ("Recursion", ("Recursion", "Reanimation")),
              ("Payoff / engine", ("Payoff",))]


class BuildError(Exception):
    """A request the build cannot satisfy (unknown slug, card, pile or deck)."""


# ---------------------------------------------------------------- deck model access
def _deck():
    import deck as D  # imported lazily: deck.py is large and `--help` should stay fast
    return D


def deck_ref(ref):
    """The deck record for an id or a path (scratch decks in tests use paths)."""
    if (isinstance(ref, str) and ref.endswith(".txt") and not os.path.isabs(ref)
            and os.path.isfile(os.path.join(REPO_ROOT, ref))):
        ref = os.path.join(REPO_ROOT, ref)       # a seed deck, stored repo-relative
    d = _deck().find_deck(ref, allow_path=True)
    if not d:
        raise BuildError(f"no deck {ref!r} (try: python3 scripts/deck.py list)")
    return d


def deck_hash(ref):
    """A short hash of the deck's CARD LIST — quantities and names, not headers or prose,
    so editing `#: notes:` does not mark every reason stale while any swap does."""
    D = _deck()
    _meta, cards = D.parse_deck_file(deck_ref(ref)["path"])
    return _cards_hash(cards)


def _cards_hash(cards):
    D = _deck()
    tally = {}
    for q, n, _s, _c in cards:
        k = D._ms_key(n)
        tally[k] = tally.get(k, 0) + q
    blob = "\n".join(f"{q} {k}" for k, q in sorted(tally.items()))
    return hashlib.sha1(blob.encode("utf-8")).hexdigest()[:12]


def _name_index():
    D = _deck()
    cd = D.load_card_data()
    disp = lambda k: cd[k].get("name") or k  # noqa: E731
    return cd, disp, D._squash_index(cd, disp)


def _full_name(name):
    """`Front // Back` for a two-faced card given by its front face, else `name`. The library
    files a crafted two-faced card under its front, so the resolver answered "Jin-Gitaxias"
    for an owned card and the full name for an unowned one: two names for one card. A front
    that is ALSO some other card's whole name keeps its bare spelling."""
    if " // " in name:
        return name
    full = {disp for disp, *_ in _deck()._pool_printings().get(name.lower(), ())}
    return full.pop() if len(full) == 1 else name


def resolve_name(name, _idx=None):
    """The canonical card name for `name`, or BuildError. A name not on Arena (absent from
    the pool and the library) is refused rather than stored, since nothing could be
    derived for it."""
    D = _deck()
    cd, disp, sq = _idx or _name_index()
    key, cands = D._resolve_card_name(name.strip(), cd, disp, sq)
    if key:
        return _full_name(disp(key))
    if cands:
        raise BuildError(f"{name!r} is ambiguous: {'; '.join(cands[:5])}")
    raise BuildError(f"{name!r} is not a known Arena card (not in card-pool.csv or the library)")


def role_groups(roles):
    return [g for g, keys in ROLE_GROUP if any(r.startswith(k) for r in roles for k in keys)]


# ---------------------------------------------------------------- file I/O
def build_path(slug):
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,63}", slug or ""):
        raise BuildError(f"bad build name {slug!r}: use lowercase letters, digits and hyphens")
    return os.path.join(BUILDS_DIR, slug, "build.json")


def load_build(slug):
    p = build_path(slug)
    if not os.path.exists(p):
        raise BuildError(f"no build {slug!r} (expected {os.path.relpath(p, REPO_ROOT)})")
    with open(p, encoding="utf-8") as fh:
        return json.load(fh)


# A project file is rewritten once per `place` / `reason` / `verdict` call, so its backups
# grew without bound (626 for one board by 2026-12-14). Keep the newest few; the project is
# also in git, which is its real history.
BUILD_BACKUPS_KEPT = 20


def save_build(slug, build):
    p = build_path(slug)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    text = json.dumps(build, indent=1, ensure_ascii=False, sort_keys=False) + "\n"
    atomic_write(p, lambda fh: fh.write(text), backup=os.path.exists(p))
    prune_backups(p, BUILD_BACKUPS_KEPT)


def _card_entry(build, name):
    """The build's record for a card, whichever face spelling either side uses (G-63): an
    exact match first, then the front face."""
    k = _deck()._ms_key(name)
    hit = None
    for c in build["cards"]:
        if c["name"] == name:
            return c
        if hit is None and _deck()._ms_key(c["name"]) == k:
            hit = c
    return hit


def _on_build(build, name, _idx=None):
    """The name this build STORES `name` under, or BuildError when the card is not on it.
    Reasons, verdicts and hidden roles are keyed on that spelling, never on the typed one."""
    n = resolve_name(name, _idx)
    c = _card_entry(build, n)
    if not c:
        raise BuildError(f"{n!r} is not in this build; add it first")
    return c["name"]


def page_names(build, lists=None):
    """{card key: the one spelling the page shows for it}: the build's own record first, then
    the first deck list that runs it. `lists` is [[names]] per deck when the caller has them."""
    D = _deck()
    out = {}
    for c in build["cards"]:
        out.setdefault(D._ms_key(c["name"]), c["name"])
    if lists is None:
        lists = [[n for _q, n, _s, _c in D.parse_deck_file(deck_ref(d["id"])["path"])[1]]
                 for d in build["decks"]]
    for names in lists:
        for n in names:
            out.setdefault(D._ms_key(n), n)
    return out


def _pile_keys(build):
    return [p["key"] for p in build.get("piles", [])]


def _deck_keys(build):
    return [d["key"] for d in build["decks"]]


def current_hashes(build):
    return {d["id"]: deck_hash(d["id"]) for d in build["decks"]}


# ---------------------------------------------------------------- mutations
SHARED_PILE_KEYS = ("B", "N")         # the "more than one deck" and "no deck" piles


def shared_pile_labels(n):
    """The default labels of the two deck-less piles for a build of `n` decks: (the "fits more
    than one deck" pile, or None when there is only one deck; the "fits no deck" pile)."""
    if n <= 1:
        return None, "Doesn't fit"
    return ("Either deck", "Fits neither") if n == 2 else ("More than one deck", "Fits none")


def seed_path(slug):
    """The repo-relative path of a build's SEED deck (`builds/<slug>/seed.txt`)."""
    return os.path.relpath(os.path.join(os.path.dirname(build_path(slug)), "seed.txt"), REPO_ROOT)


def seed_ids(build):
    """Ids of the build's seed decks — placeholders a pile is graded against before the real
    deck exists. Nothing is ever applied to one (`apply`/`picks` skip it)."""
    return {d["id"] for d in build.get("decks", []) if d.get("seed")}


def write_seed(slug, fmt=None, colors=None, commander=None, title=None):
    """Write `builds/<slug>/seed.txt`: a placeholder deck holding the commander (if any), so a
    pile can be boarded before its deck is drafted (deck 110 had to exist before the Vraska
    board could). `#: status: placeholder` keeps it out of every roster view (it is not under
    decks/ anyway). The commander's line comes from the resolver, never typed (G-65)."""
    D = _deck()
    lines = [f"#: name: {title or slug} (seed)", "#: status: placeholder — a Builder seed deck; "
             "`builder.py attach` replaces it with the real deck"]
    if fmt:
        lines.append(f"#: format: {fmt}")
    if colors:
        lines.append(f"#: colors: {colors}")
    if commander:
        name = resolve_name(commander)
        lines.append(f"#: commander: {name}")
        line = _resolved_line(name)
        lines += ["", "# Commander", line]
    path = os.path.join(REPO_ROOT, seed_path(slug))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    text = "\n".join(lines) + "\n"
    atomic_write(path, lambda fh: fh.write(text), backup=False)
    return seed_path(slug)


def _resolved_line(name):
    """`1 <name> (SET) N` from `deck.py resolve`'s own code path."""
    out = subprocess.run([sys.executable, os.path.join(REPO_ROOT, "scripts", "deck.py"),
                          "resolve", name], capture_output=True, text=True, cwd=REPO_ROOT)
    for ln in out.stdout.splitlines():
        if re.match(r"^1 .+\([A-Z0-9]+\) \S+$", ln.strip()):
            return ln.strip()
    raise BuildError(f"could not resolve a printing for {name!r}: {out.stdout.strip() or out.stderr.strip()}")


def attach_deck(build, slug, key, did, label=None):
    """Replace the SEED deck under `key` with the real deck `did`. The key stays, so every
    pick, verdict and pile the board holds for the seed now reads against the real deck;
    reasons keep their `graded_at`, so `check` reports them as graded before the deck existed.
    The seed file is removed (git keeps it)."""
    d = next((x for x in build["decks"] if x["key"] == key), None)
    if d is None:
        raise BuildError(f"no deck key {key!r} (keys: {', '.join(_deck_keys(build))})")
    if not d.get("seed"):
        raise BuildError(f"deck {key!r} is not a seed deck ({d['id']}); use add-deck for another deck")
    real = deck_ref(did)
    if real.get("scratch"):
        raise BuildError(f"{did!r} is not a roster deck — attach the drafted deck by its id")
    if any(x["id"] == real["id"] for x in build["decks"]):
        raise BuildError(f"deck {real['id']!r} is already in this build")
    old = d["id"]
    meta, _ = _deck().parse_deck_file(real["path"])
    d["id"] = real["id"]
    d.pop("seed", None)
    if label:
        d["label"] = label
    seed_file = os.path.join(REPO_ROOT, old)
    if os.path.isfile(seed_file) and os.path.dirname(os.path.abspath(seed_file)) == \
            os.path.dirname(build_path(slug)):
        os.remove(seed_file)
    return old, real["id"]


def new_build(slug, deck_ids, keys=None, title=None, seed=None):
    """`seed` = {"format", "colors", "commander", "key", "label"} starts the build on a SEED
    deck instead of (or as well as) real ones — a pile-first board (tooling plan F1)."""
    if os.path.exists(build_path(slug)):
        raise BuildError(f"build {slug!r} already exists")
    if not deck_ids and seed is None:
        raise BuildError("a build needs at least one deck (or --seed)")
    deck_ids = list(deck_ids or [])
    # A deck's key is also its pile's key, so it must not be one of the deck-less piles'
    # keys: a Bruvac or Nashi deck used to get "B" / "N" and share a key with the shared or
    # the no-fit pile. A derived key steps aside (B → B1); an explicit one is refused.
    reserved = set(SHARED_PILE_KEYS)
    bad = [x for x in (keys or []) if x in reserved]
    if bad:
        raise BuildError(f"deck key(s) {', '.join(bad)} are the shared piles' keys — pick others")
    decks, used = [], set(reserved)
    for i, did in enumerate(deck_ids):
        d = deck_ref(did)
        meta, _ = _deck().parse_deck_file(d["path"])
        label = (meta.get("commander") or d.get("name") or did).split(",")[0].split(" ")[0]
        k = (keys[i] if keys and i < len(keys) else label[:1].upper()) or "D"
        while k in used:
            k = k + str(i + 1)
        used.add(k)
        decks.append({"key": k, "id": did, "label": label})
    if seed is not None:
        k = seed.get("key") or "S"
        if k in used:
            raise BuildError(f"seed key {k!r} is already used — pass --seed-key")
        label = seed.get("label") or ((seed.get("commander") or "").split(",")[0].split(" ")[0]
                                      or "Seed")
        sp = write_seed(slug, seed.get("format"), seed.get("colors"), seed.get("commander"),
                        title=title)
        decks.append({"key": k, "id": sp, "label": label, "seed": True})
    piles = [{"key": d["key"], "label": f"{d['label']}'s pile", "deck": d["key"], "intro": ""}
             for d in decks]
    shared, none = shared_pile_labels(len(decks))
    if shared:
        piles.append({"key": "B", "label": shared, "deck": None, "intro": ""})
    piles.append({"key": "N", "label": none, "deck": None, "intro": ""})
    build = {"schema": SCHEMA, "title": title or slug.replace("-", " ").title(),
             "decks": decks, "piles": piles, "groups": dict(DEFAULT_GROUPS),
             "cards": [], "reasons": {}}
    save_build(slug, build)
    return build


def add_deck(build, did, key=None, label=None):
    """Add a deck to an existing build (a variant drafted from the pile, say), with its own
    pile. Existing reasons keep their `graded_at`, so `check` reads them as written before
    this deck joined — a reason never claims to have been graded against a list it predates."""
    d = deck_ref(did)
    if any(x["id"] == d["id"] for x in build["decks"]):
        raise BuildError(f"deck {did!r} is already in this build")
    meta, _ = _deck().parse_deck_file(d["path"])
    label = label or (meta.get("commander") or d.get("name") or did).split(",")[0].split(" ")[0]
    used = set(_deck_keys(build)) | set(_pile_keys(build)) | set(SHARED_PILE_KEYS)  # B/N even before they exist
    k = key or label[:1].upper() or "D"
    if k in used:
        if key:
            raise BuildError(f"key {k!r} is already used by a deck or pile")
        k = next(f"{k}{i}" for i in range(2, 99) if f"{k}{i}" not in used)
    old_n = len(build["decks"])
    build["decks"].append({"key": k, "id": d["id"], "label": label})
    piles = build.setdefault("piles", [])
    at = next((i for i, p in enumerate(piles) if p.get("deck") is None), len(piles))
    piles.insert(at, {"key": k, "label": f"{label}'s pile", "deck": k, "intro": ""})
    # A deck count change changes what the deck-less piles mean. A label still at the OLD
    # default follows the new count; one the owner renamed is left alone. Going from one deck
    # to two adds the shared pile a one-deck build has no use for.
    (o_sh, o_no), (n_sh, n_no) = shared_pile_labels(old_n), shared_pile_labels(old_n + 1)
    shared = next((p for p in piles if p.get("deck") is None and p["key"] != "N"), None)
    if shared is None and n_sh and "B" not in {p["key"] for p in piles} and "B" not in _deck_keys(build):
        piles.insert(next((i for i, p in enumerate(piles) if p["key"] == "N"), len(piles)),
                     {"key": "B", "label": n_sh, "deck": None, "intro": ""})
    elif shared is not None and shared.get("label") == o_sh:
        shared["label"] = n_sh
    none = next((p for p in piles if p["key"] == "N" and p.get("deck") is None), None)
    if none is not None and none.get("label") == o_no:
        none["label"] = n_no
    return k


def add_cards(build, names, pile=None, src="added"):
    """Add resolved names; returns (added, already_present). Raises on the first name that
    does not resolve, before anything is written, so a typo never leaves half a batch."""
    if pile is not None and pile not in _pile_keys(build):
        raise BuildError(f"no pile {pile!r} (piles: {', '.join(_pile_keys(build))})")
    idx = _name_index()
    resolved = [resolve_name(n, idx) for n in names if n.strip()]
    added, present = [], []
    for n in resolved:
        have = _card_entry(build, n)
        if have:
            present.append(have["name"])
            continue
        build["cards"].append({"name": n, "pile": pile, "src": src})
        added.append(n)
    return added, present


def place_card(build, name, pile):
    if pile not in _pile_keys(build):
        raise BuildError(f"no pile {pile!r} (piles: {', '.join(_pile_keys(build))})")
    n = _on_build(build, name)
    _card_entry(build, n)["pile"] = pile
    return n


def set_reason(build, name, text, group=None):
    n = _on_build(build, name)
    if not (text or "").strip():
        raise BuildError("a reason needs text")
    hashes = current_hashes(build)
    build["reasons"][n] = {"group": group or "", "text": text.strip(), "graded_at": hashes}
    record_snapshots(build, hashes)
    return n


HIDDEN_ROLES = ("interaction", "card advantage")


def set_hidden(build, name, role, remove=False):
    """Record (or drop) a role the card really plays that the role classifier does not
    count. Report-only: it feeds the page's "incl. hidden roles" line and is a lead for a
    pattern fix (G-67), never a change to deck.py's counts or the tier floor."""
    role = role.replace("-", " ").lower()
    if role not in HIDDEN_ROLES:
        raise BuildError(f"unknown role {role!r} — use interaction or card-advantage")
    n = _on_build(build, name)
    h = build.setdefault("hidden", {})
    cur = [r for r in h.get(n, []) if r != role]
    if not remove:
        cur.append(role)
    if cur:
        h[n] = sorted(cur)
    else:
        h.pop(n, None)
    return n


# The pile-analysis legend, best first. A verdict is a hand grade of one card for one deck.
VERDICTS = ("★★★", "★★", "★", "◇", "△", "✗")
VERDICT_LABEL = {"★★★": "take", "★★": "strong", "★": "real", "◇": "situational",
                 "△": "marginal", "✗": "out"}
_VERDICT_ALIAS = {"3": "★★★", "2": "★★", "1": "★", "s": "◇", "m": "△", "x": "✗",
                  **{v: k for k, v in VERDICT_LABEL.items()}}


def norm_verdict(mark):
    m = (mark or "").strip()
    m = _VERDICT_ALIAS.get(m.lower(), m).replace("*", "★")
    if m not in VERDICTS:
        raise BuildError(f"unknown verdict {mark!r} — use one of {' '.join(VERDICTS)} "
                         f"(or 3/2/1/s/m/x, or take/strong/real/situational/marginal/out)")
    return m


def deck_key_of(build, ref):
    """A deck of the build by key, label or id (case-insensitive)."""
    r = (ref or "").strip().lower()
    for d in build["decks"]:
        if r in (d["key"].lower(), (d.get("label") or "").lower(), str(d["id"]).lower()):
            return d["key"]
    raise BuildError(f"{ref!r} is not a deck of this build "
                     f"({', '.join(d['key'] + '=' + (d.get('label') or d['id']) for d in build['decks'])})")


def set_verdict(build, name, deck, mark, pre=False, _idx=None, _hashes=None):
    """Record (or, with mark '-', drop) one card's verdict for one deck. `graded_at` is that
    deck's list hash, so a swap marks the verdict stale; `pre` records a grade written before
    the deck existed in its current form (an import from an analysis doc) — graded_at None,
    which the page shows as "pre-draft" until someone re-grades it."""
    n = _on_build(build, name, _idx)
    k = deck_key_of(build, deck)
    allv = build.setdefault("verdicts", {})
    cur = allv.setdefault(n, {})
    if (mark or "").strip() in ("-", ""):
        cur.pop(k, None)
    else:
        did = next(d["id"] for d in build["decks"] if d["key"] == k)
        h = (_hashes or {}).get(did) or deck_hash(did)
        cur[k] = {"m": norm_verdict(mark), "graded_at": None if pre else h}
        if not pre:
            snaps = build.setdefault("snapshots", {}).setdefault(did, {})
            if h not in snaps:
                _m, cards = _deck().parse_deck_file(deck_ref(did)["path"])
                snaps[h] = _names_of(cards)
    if not cur:
        allv.pop(n, None)
    return n, k


def read_verdict_file(text):
    """Lines of `card<TAB>deck<TAB>mark` (blank lines and # comments skipped)."""
    out = []
    for i, raw in enumerate((text or "").splitlines(), 1):
        line = raw.rstrip("\n")
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        parts = line.split("\t")
        if len(parts) != 3:
            raise BuildError(f"line {i}: expected card<TAB>deck<TAB>mark, got {line!r}")
        out.append(tuple(p.strip() for p in parts))
    return out


def verdict_status(build, hashes=None):
    """{deck_key: {"missing": [...], "pre": [...], "stale": [...]}} over the build's cards."""
    hashes = hashes or current_hashes(build)
    current = current_names(build)
    out = {}
    allv = build.get("verdicts", {})
    for d in build["decks"]:
        k, did = d["key"], d["id"]
        st = {"missing": [], "pre": [], "stale": []}
        for c in build["cards"]:
            v = allv.get(c["name"], {}).get(k)
            if not v:
                st["missing"].append(c["name"])
            elif v.get("graded_at") is None:
                st["pre"].append(c["name"])
            elif verdict_stale(build, c["name"], did, v["graded_at"], hashes, current):
                st["stale"].append(c["name"])
        out[k] = st
    return out


def current_names(build):
    D = _deck()
    out = {}
    for d in build["decks"]:
        _m, cards = D.parse_deck_file(deck_ref(d["id"])["path"])
        out[d["id"]] = _names_of(cards)
    return out


def verdict_stale(build, name, did, graded, hashes, current):
    """A verdict is out of date when its deck's list changed since it was given AND the change
    touches it: the card itself entered or left, or the card's reason names a card that did
    (the reason rule, applied per deck). An earlier list that cannot be found counts as stale."""
    if hashes.get(did) == graded:
        return False
    changed = _list_changes(build, did, graded, current)
    if changed is None:
        return True
    D = _deck()
    r = build["reasons"].get(name) or {}
    return (any(D._ms_key(n) == D._ms_key(name) for n in changed)
            or bool(mentioned(r.get("text", ""), changed, _build_shared_heads(build, current))))


# ---------------------------------------------------------------- check
# ---------------------------------------------------------------- reason staleness
# A reason used to go stale when ANY card in its deck changed, so one round of swaps flagged
# every reason on the board (426 after the Glarb trim) and the warning stopped meaning
# anything. A reason is now stale only when a card that ENTERED or LEFT the deck since it was
# written is the reason's own card or is named in its text. That needs the list as it was:
# `snapshots` in build.json keeps it per graded hash, and for a reason written before
# snapshots existed the deck file's git history is searched for the version with that hash.
_HISTORY = {}


def _names_of(cards):
    seen, out = set(), []
    for _q, n, _s, _c in cards:
        k = _deck()._ms_key(n)
        if k not in seen:
            seen.add(k)
            out.append(n)
    return sorted(out)


def record_snapshots(build, hashes):
    """Store each deck's card names under its current hash, and drop snapshots nothing
    refers to any more (no reason or verdict graded against them, and not current)."""
    D = _deck()
    snaps = build.setdefault("snapshots", {})
    for did, h in hashes.items():
        s = snaps.setdefault(did, {})
        if h not in s:
            _m, cards = D.parse_deck_file(deck_ref(did)["path"])
            s[h] = _names_of(cards)
    used = {(i, h) for r in build["reasons"].values() for i, h in (r.get("graded_at") or {}).items()}
    ids = {d["key"]: d["id"] for d in build["decks"]}
    used |= {(ids[k], x["graded_at"]) for vv in build.get("verdicts", {}).values()
             for k, x in vv.items() if k in ids and x.get("graded_at")}
    used |= {(i, h) for i, h in hashes.items()}
    for did, s in snaps.items():
        for h in [h for h in s if (did, h) not in used]:
            del s[h]


def _history_names(did, h, limit=400):
    """The deck's card names at the commit whose list hashes to `h`, from git, or None."""
    key = (did, h)
    if key in _HISTORY:
        return _HISTORY[key]
    _HISTORY[key] = None
    path = deck_ref(did)["path"]
    rel = os.path.relpath(path, REPO_ROOT)
    try:
        revs = subprocess.run(["git", "log", f"-n{limit}", "--format=%H", "--", rel], cwd=REPO_ROOT,
                              capture_output=True, text=True, timeout=60).stdout.split()
    except (OSError, subprocess.SubprocessError):
        return None
    D = _deck()
    import tempfile
    for rev in revs:
        try:
            text = subprocess.run(["git", "show", f"{rev}:{rel}"], cwd=REPO_ROOT, capture_output=True,
                                  text=True, timeout=30).stdout
        except (OSError, subprocess.SubprocessError):
            continue
        if not text:
            continue
        fd, tmp = tempfile.mkstemp(suffix=".txt")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as fh:
                fh.write(text)
            _m, cards = D.parse_deck_file(tmp)
        except Exception:
            continue
        finally:
            os.remove(tmp)
        hv = _cards_hash(cards)
        _HISTORY.setdefault((did, hv), _names_of(cards))
        if hv == h:
            _HISTORY[key] = _names_of(cards)
            return _HISTORY[key]
    return None


def _legend_head(name):
    return name.split(" // ")[0].split(",")[0].strip()


def _name_forms(name, shared=frozenset()):
    """The spellings a reason uses for a card: the full name, a split card's front, and a
    legend's short name before the comma (four letters or more, so "Ob" is never a match).

    The short name is dropped when it is in `shared`, the heads two different cards the build
    knows have in common: "Urza" could be Urza, Lord High Artificer or Urza, Lord Protector,
    so a reason about one was flagged stale when the other entered (6 false alarms in one
    deck-110 round, 2026-11-30). Such a card is matched by its full name only."""
    forms = {name, name.split(" // ")[0]}
    head = _legend_head(name)
    if len(head) >= 4 and head.lower() not in shared:
        forms.add(head)
    return forms


def shared_heads(names):
    """Lower-cased legend short names that two or more DIFFERENT cards in `names` share."""
    D = _deck()
    by_head = {}
    for n in names:
        h = _legend_head(n)
        if len(h) >= 4 and h != n.split(" // ")[0]:
            by_head.setdefault(h.lower(), set()).add(D._ms_key(n))
    return frozenset(h for h, ks in by_head.items() if len(ks) > 1)


def _build_shared_heads(build, current):
    """`shared_heads` over every name the build knows: its cards and its decks' lists."""
    names = [c["name"] for c in build.get("cards", [])]
    for lst in (current or {}).values():
        names.extend(lst)
    return shared_heads(names)


def mentioned(text, names, shared=frozenset()):
    """The names in `names` that `text` mentions, by any of their forms, as whole words.
    `shared` is `shared_heads` of the names the caller knows, so an ambiguous short name
    ("Urza") does not count as a mention of every card that carries it."""
    out = []
    for n in names:
        for f in _name_forms(n, shared):
            if re.search(r"(?<![A-Za-z])" + re.escape(f) + r"(?![A-Za-z])", text or "", re.I):
                out.append(n)
                break
    return out


def _list_changes(build, did, h, current):
    """Card names that entered or left deck `did` since its list hashed to `h`, or None when
    that list is not on record (no snapshot, and not in the deck file's git history)."""
    D = _deck()
    old = (build.get("snapshots", {}).get(did, {}) or {}).get(h) or _history_names(did, h)
    if old is None:
        return None
    ok, nk = {D._ms_key(n): n for n in old}, {D._ms_key(n): n for n in current[did]}
    return [ok[k] for k in ok.keys() - nk.keys()] + [nk[k] for k in nk.keys() - ok.keys()]


def reason_changes(build, name, reason, hashes, current):
    """For one reason: [(deck id, changed names it concerns)] for each deck whose list
    changed since it was written in a way that touches it, or [(deck id, None)] when the
    deck's earlier list cannot be found (a stale reason, as before snapshots existed)."""
    D = _deck()
    out = []
    for did, h in (reason.get("graded_at") or {}).items():
        if did not in hashes or hashes[did] == h:
            continue
        changed = _list_changes(build, did, h, current)
        if changed is None:
            out.append((did, None))
            continue
        hit = ([n for n in changed if D._ms_key(n) == D._ms_key(name)]
               + mentioned(reason.get("text", ""), changed, _build_shared_heads(build, current)))
        if hit:
            out.append((did, sorted(set(hit))))
    return out


def check_build(build):
    """[(severity, message)] — 'stale' (a card the reason concerns entered or left a deck since
    it was written),
    'unknown' (a name no longer resolves), 'unplaced' (no pile or an unknown pile),
    'reasonless' (in no deck of the build and carries no reason). Never raises on a card."""
    out = []
    try:
        hashes = current_hashes(build)
    except BuildError as e:
        return [("deck", str(e))]
    piles = set(_pile_keys(build))
    labels = {d["id"]: d.get("label") or d["id"] for d in build["decks"]}
    in_any, current = set(), {}
    D = _deck()
    for d in build["decks"]:
        _m, cards = D.parse_deck_file(deck_ref(d["id"])["path"])
        in_any |= {D._ms_key(n) for _q, n, _s, _c in cards}
        current[d["id"]] = _names_of(cards)
    idx = _name_index()
    spelt = {}
    for c in build["cards"]:
        spelt.setdefault(D._ms_key(c["name"]), []).append(c["name"])
    for names in spelt.values():
        if len(names) > 1:
            out.append(("duplicate", f"one card is on the build {len(names)} times: {'; '.join(names)}"))
    for c in build["cards"]:
        try:
            resolve_name(c["name"], idx)
        except BuildError as e:
            out.append(("unknown", str(e)))
            continue
        if c.get("pile") not in piles:
            out.append(("unplaced", f"{c['name']} is on no pile"))
        r = build["reasons"].get(c["name"])
        if r:
            for did, hit in reason_changes(build, c["name"], r, hashes, current):
                if hit is None:
                    out.append(("stale", f"{c['name']}: reason written before {labels[did]}'s list "
                                         f"changed, and that list is not on record — re-read it"))
                else:
                    out.append(("stale", f"{c['name']}: reason concerns {', '.join(hit)}, which "
                                         f"entered or left {labels[did]} since — re-read it"))
        elif D._ms_key(c["name"]) not in in_any:
            out.append(("reasonless", f"{c['name']} is in no deck and has no reason yet"))
    for n in build["reasons"]:
        if not _card_entry(build, n):
            out.append(("orphan", f"reason for {n}, which is not in the build"))
    for n in build.get("verdicts", {}):
        if not _card_entry(build, n):
            out.append(("orphan", f"verdict for {n}, which is not in the build"))
    # Verdicts are work in progress, so one summary line per deck, never a strict failure.
    for k, st in verdict_status(build, hashes).items():
        parts = [f"{len(st[x])} {lab}" for x, lab in (("missing", "with no verdict"),
                 ("pre", "pre-draft"), ("stale", "graded before the list changed")) if st[x]]
        if parts:
            lab = next(d.get("label") or d["id"] for d in build["decks"] if d["key"] == k)
            out.append(("verdicts", f"{lab}: " + ", ".join(parts)))
    return out


def is_closed(build):
    """A CLOSED board is finished: its deck has been tuned past it, so its reasons are history.
    Closed boards still render and still answer `check`; the roster sweep skips them."""
    return (build.get("status") or "open") == "closed"


def set_status(build, closed):
    if closed:
        build["status"] = "closed"
        build["closed_at"] = datetime.date.today().isoformat()
    else:
        build.pop("status", None)
        build.pop("closed_at", None)


def stale_counts(slug):
    """(stale, unresolved) for an OPEN board, None for a closed or clean one, or an error
    string when the project file cannot be read."""
    try:
        b = load_build(slug)
        if is_closed(b):
            return None
        issues = check_build(b)
    except (BuildError, OSError, ValueError) as e:
        return f"could not be checked ({e})"
    st = sum(1 for s, _ in issues if s == "stale")
    un = sum(1 for s, _ in issues if s in ("unknown", "deck"))
    return (st, un) if (st or un) else None


def roster_stale_lines(slugs):
    """The check_all soft lines for every board: ONE line for stale reasons across all open
    boards (total, board count, the three largest), plus one per board with unresolved names
    or an unreadable file. It printed one line PER board until 2026-12-14 — 17 lines, 690
    stale reasons, 394 of them on one finished board — which is the G-07 saturation shape:
    a warning that never shrinks is a warning nobody reads. `builder.py close <slug>`
    retires a finished board from the count."""
    stale, other = [], []
    for slug in slugs:
        c = stale_counts(slug)
        if c is None:
            continue
        if isinstance(c, str):
            other.append(f"builder {slug}: {c}")
            continue
        st, un = c
        if st:
            stale.append((st, slug))
        if un:
            other.append(f"builder {slug}: {un} unresolved name(s) or deck(s) — "
                         f"python3 scripts/builder.py check {slug}")
    out = []
    if stale:
        stale.sort(key=lambda t: (-t[0], t[1]))
        top = ", ".join(f"{sl} {n}" for n, sl in stale[:3])
        out.append(f"builder: {sum(n for n, _ in stale)} reason(s) on {len(stale)} open board(s) name "
                   f"a card that entered or left a deck since (largest: {top}) — "
                   "python3 scripts/builder.py check <slug>; close a finished board with "
                   "python3 scripts/builder.py close <slug>")
    return out + other


def stale_summary(slug):
    """One soft line for one board, or None. Counts only what drifts on its own (stale and
    unknown); reasonless/unplaced cards are work in progress, not decay. A closed board
    reports nothing."""
    c = stale_counts(slug)
    if c is None:
        return None
    if isinstance(c, str):
        return f"builder {slug}: {c}"
    st, un = c
    parts = ([f"{st} reason(s) name a card that entered or left a deck since"] if st else []) + \
            ([f"{un} unresolved name(s) or deck(s)"] if un else [])
    return f"builder {slug}: {', '.join(parts)} — python3 scripts/builder.py check {slug}"


def all_builds():
    if not os.path.isdir(BUILDS_DIR):
        return []
    return sorted(s for s in os.listdir(BUILDS_DIR)
                  if os.path.exists(os.path.join(BUILDS_DIR, s, "build.json")))


# ---------------------------------------------------------------- picks
_SWAP_LINE = re.compile(r"deck\.py swap\s+(\S+)\s+--package\s+(.+)$")
_PAIR = re.compile(r'"([^"=]+)=([^"]+)"')


def _empty_deck_picks():
    return {"pairs": [], "adds": [], "cuts": [], "protect": [], "unprotect": [], "bench": [], "out": [],
            "art": []}


_ART_PICK = re.compile(r"^(.+?) = \(([A-Za-z0-9]+)\) (\S+)$")      # one `art:` entry of the copied text


def parse_picks(text):
    """Read the board's "Copy as text" block. Returns {deck_id: {"pairs": [(cut, add)],
    "adds": [...], "cuts": [...], "protect": [...], "unprotect": [...], "bench": [...],
    "out": [...], "art": [(name, set, collector)]}} plus "notes",
    "own" [(qty, name, set, collector)] and "hidden" [(name, role)]. Unknown lines are
    ignored."""
    out, notes, cur, section = {}, [], None, None
    own, hidden = [], []
    for raw in (text or "").splitlines():
        line = raw.strip()
        if not line:
            continue
        m = _SWAP_LINE.search(line)
        if m:
            d = out.setdefault(m.group(1), _empty_deck_picks())
            d["pairs"].extend(_PAIR.findall(m.group(2)))
            cur = m.group(1)
            continue
        m = re.match(r"^.+\((\S+)\):$", line)
        if m and not line.startswith("-"):
            cur = m.group(1)
            out.setdefault(cur, _empty_deck_picks())
            section = None
            continue
        if line.startswith("adds with no cut chosen:") and cur:
            out[cur]["adds"] += [x.strip() for x in line.split(":", 1)[1].split(";") if x.strip()]
            continue
        if line.startswith("cuts with no add:") and cur:
            out[cur]["cuts"] += [x.strip() for x in line.split(":", 1)[1].split(";") if x.strip()]
            continue
        m = re.match(r"^(protect|unprotect|bench|keep out):\s*(.*)$", line)
        if m and cur:
            key = "out" if m.group(1) == "keep out" else m.group(1)
            out[cur][key] += [x.strip() for x in m.group(2).split(";") if x.strip()]
            continue
        if line.startswith("art:") and cur:
            out[cur]["art"] += [m.groups() for x in line[4:].split(";") if (m := _ART_PICK.match(x.strip()))]
            continue
        if line == "Notes:":
            section = "notes"
            continue
        if line.startswith("Ownership (I own exactly"):
            section = "own"
            continue
        m = re.match(r"^Counts as (interaction|card advantage):$", line)
        if m:
            section = "hid:" + m.group(1)
            continue
        if section == "own":
            m = re.match(r"^(\d+)\s+(.+?)(?:\s+\(([A-Z0-9]{2,6})\)\s*(\S+))?$", line)
            if m:
                own.append((int(m.group(1)), m.group(2), m.group(3), m.group(4)))
                continue
        if section and section.startswith("hid:") and line.startswith("- "):
            hidden.append((line[2:], section[4:]))
            continue
        if line.endswith(":"):
            section = None
            continue
        if section == "notes" and line.startswith("- "):
            notes.append(line[2:])
    return {"decks": out, "notes": notes, "own": own, "hidden": hidden}


def picks_report(build, text, slug=None):
    """Validated `swap --package` commands for each deck in the build, plus warnings."""
    parsed = parse_picks(text)
    D = _deck()
    lines, ids = [], {d["id"]: d for d in build["decks"]}
    idx = _name_index()
    for did, p in parsed["decks"].items():
        if did not in ids:
            lines.append(f"# {did}: not a deck of this build — skipped")
            continue
        if ids[did].get("seed"):
            lines.append(f"# {did}: a SEED deck — no commands until the real deck is attached "
                         "(`builder.py attach`)")
            continue
        _m, cards = D.parse_deck_file(deck_ref(did)["path"])
        runs = {D._ms_key(n) for _q, n, _s, _c in cards}
        good, warn = [], []
        for cut, add in p["pairs"]:
            try:
                cut_n, add_n = resolve_name(cut, idx), resolve_name(add, idx)
            except BuildError as e:
                warn.append(str(e))
                continue
            if D._ms_key(cut_n) not in runs:
                warn.append(f"{cut_n} is not in {did}, so it cannot be cut")
            elif D._ms_key(add_n) in runs:
                warn.append(f"{add_n} is already in {did}")
            else:
                good.append(f'"{cut_n}={add_n}"')
        lines.append(f"# {ids[did].get('label') or did} ({did})")
        if good:
            lines.append(f"python3 scripts/deck.py swap {did} --package {' '.join(good)}")
        for w in warn:
            lines.append(f"#   skipped: {w}")
        art = []
        for n, st, cn in p["art"]:
            try:
                n = resolve_name(n, idx)
                art.append(f'"{n}=({st}) {D.printing_for(n, f"({st}) {cn}")[1]}"')
            except (BuildError, ValueError) as e:
                lines.append(f"#   skipped: {e}")
        if art:
            lines.append(f"python3 scripts/deck.py set-printing {did} {' '.join(art)}")
        if p["adds"]:
            lines.append(f"#   adds with no cut chosen: {'; '.join(p['adds'])}")
        if p["cuts"]:
            lines.append(f"#   cuts with no add: {'; '.join(p['cuts'])}")
        # protect requests are a `#: protect:` HEADER edit, not a swap: report them checked
        # against the deck's current header so a stale request (already protected, or no
        # longer in the deck) is named rather than applied.
        protected = D._protected(_m)
        for kind in ("protect", "unprotect"):
            ok, bad = [], []
            for n in p[kind]:
                try:
                    rn = resolve_name(n, idx)
                except BuildError as e:
                    bad.append(str(e))
                    continue
                k = D._ms_key(rn)
                if k not in runs:
                    bad.append(f"{rn} is not in {did}")
                elif (kind == "protect") == (k in protected):
                    bad.append(f"{rn} is {'already' if kind == 'protect' else 'not'} protected in {did}")
                else:
                    ok.append(rn)
            if ok:
                lines.append(f"#   {kind} (header edit): {'; '.join(ok)}")
            lines += [f"#   skipped {kind}: {b}" for b in bad]
        # A benched card becomes a `#~` flex line in the deck file, so the next tune reads the
        # bench (deck.py flex --add refuses a card the deck runs or another flex line names).
        # Keep out changes no file: it is a decision recorded for the next pass.
        for kind, label in (("bench", "bench"), ("out", "keep out (no edit)")):
            ok, bad = [], []
            for n in p[kind]:
                try:
                    rn = resolve_name(n, idx)
                except BuildError as e:
                    bad.append(str(e))
                    continue
                (bad.append(f"{rn} is in {did} — cut it instead") if D._ms_key(rn) in runs else ok.append(rn))
            if ok and kind == "bench":
                lines.append(f"#   bench → #~ flex lines (add --apply to write each):")
                lines += [f'python3 scripts/deck.py flex {did} --add "+{n} | BENCH (builder {slug or "?"}): '
                          f'benched on the board"' for n in ok]
            elif ok:
                lines.append(f"#   {label}: {'; '.join(ok)}")
            lines += [f"#   skipped {kind}: {b}" for b in bad]
    if parsed["own"]:
        # Ownership corrections are an /ingest batch, never applied from here: an exact
        # count goes through reconcile_crafts --set-exact (it can LOWER a count), and a
        # card owned across two printings sums them — read the dry run (G-10).
        lines.append("# ownership — save these lines to a file, then /ingest (dry run first):")
        for q, n, st, cn in parsed["own"]:
            lines.append(f"{q} {n}" + (f" ({st}) {cn}" if st else "") + ("" if st else "   # no printing: add (SET) #"))
        lines.append("#   python3 scripts/reconcile_crafts.py <file> --set-exact      # then --apply")
    for n, role in parsed["hidden"]:
        lines.append(f"python3 scripts/builder.py hidden {slug or '<slug>'} "
                     f"\"{n}\" --role {role.replace(' ', '-')}")
    if parsed["notes"]:
        lines.append("# notes:")
        lines += [f"#   {n}" for n in parsed["notes"]]
    return lines


# ---------------------------------------------------------------- apply
# `apply` turns the board's picks into deck-file edits in one checked run, so a round of picks
# no longer goes through hand-run swaps, flex lines and header edits (where a short card name
# once added a duplicate Jin-Gitaxias). The picks come from the board's DATABASE (read with the
# ArtifactData tool into a folder, then `--db <folder>`), or from a copied "Copy as text" block
# when the board was a GitHub Pages copy, which keeps its picks in the browser only.
_PICK_RE = re.compile(r"^(add|cut|bench|out|prot|unprot)(.+)$")
_BENCH_LINE = re.compile(r"^#~\s*\+(.+?)\s*\|\s*BENCH \(builder (\S+?)\)")


def read_db_dump(path):
    """The board's `picks` documents from a database dump: the folder the ArtifactData tool
    writes with `out_dir` (`<dir>/picks/<doc id>.json`), the `picks` folder itself, or one
    JSON file holding a list of documents. Each document is {card, picks, pair, note, own, hid}."""
    if os.path.isfile(path):
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
        return data if isinstance(data, list) else [data]
    folder = os.path.join(path, "picks") if os.path.isdir(os.path.join(path, "picks")) else path
    if not os.path.isdir(folder):
        raise BuildError(f"no database dump at {path!r}")
    docs = []
    for fn in sorted(os.listdir(folder)):
        if fn.endswith(".json"):
            with open(os.path.join(folder, fn), encoding="utf-8") as fh:
                doc = json.load(fh)
            if isinstance(doc, dict) and isinstance(doc.get("data"), dict) and "card" not in doc:
                doc = doc["data"]                      # a wrapped {id, version, data} record
            docs.append(doc)
    return docs


_VERSION_LINE = re.compile(r'"([^"]+)"\s+\d+\s+bytes\s+version\s+(\d+)')
VERSIONS_FILE = "versions.txt"


def db_versions(path):
    """{doc id: version} for a database dump, so a write can carry `if_version`.

    Two sources. The wrapped records ({id, version, data}) a dump may hold; and
    `versions.txt` beside the dump — the ArtifactData `list` RESULT pasted as text, whose
    file listing ends each line `version N`. The second is the one that matters: `list` with
    `out_dir` writes BARE records ({card, picks, …}) and puts the versions only in the tool
    result, so before 2026-12-14 this function found none, `suggest` emitted updates without
    `if_version`, and the board refused the batch (twice that week). A bare record with no
    listing line is simply absent; `require_versions` turns that into a refusal."""
    out = {}
    base = path if os.path.isdir(path) else os.path.dirname(path)
    vfile = os.path.join(base, VERSIONS_FILE)
    if os.path.isfile(vfile):
        with open(vfile, encoding="utf-8") as fh:
            for m in _VERSION_LINE.finditer(fh.read()):
                out[m.group(1)] = int(m.group(2))
    folder = os.path.join(path, "picks") if os.path.isdir(os.path.join(path, "picks")) else path
    if not os.path.isdir(folder):
        return out
    for fn in sorted(os.listdir(folder)):
        if not fn.endswith(".json"):
            continue
        with open(os.path.join(folder, fn), encoding="utf-8") as fh:
            doc = json.load(fh)
        if isinstance(doc, dict) and "version" in doc and isinstance(doc.get("data"), dict):
            did = doc.get("id") or image_slug(doc["data"].get("card") or fn[:-5])
            out[did] = doc["version"]
    return out


def require_versions(ids, versions, dump):
    """Raise BuildError, before anything is written, when a board record that EXISTS (its id
    is in `ids`) has no known version. The board refuses an unpinned write to an existing
    record, so emitting one only moves the failure to the write; here it comes with the fix."""
    missing = sorted(i for i in ids if i not in versions)
    if missing:
        base = dump if os.path.isdir(dump) else os.path.dirname(dump)
        raise BuildError(
            f"{len(missing)} board record(s) exist but the dump carries no version for them "
            f"({', '.join(missing[:5])}{' …' if len(missing) > 5 else ''}). Save the ArtifactData "
            f"`list` result — its lines ending 'version N' — as {os.path.join(base, VERSIONS_FILE)} "
            "and run this again.")


# A suggestion is not a pick: the page draws it dashed and counts nothing until the owner
# accepts it. A suggested SWAP is two halves — an add on the incoming card and a cut on the card
# it replaces — and the page settles both when either is accepted or dismissed, finding the
# partner from each half's `pair` (2026-11-29). Writing the halves by hand left `pair` to the
# writer's memory; `suggest_ops` always writes it on both.
def suggest_ops(build, docs, rows, key=None, versions=None, dump=None):
    """ArtifactData batch operations for `rows` = [(add, cut, why_add, why_cut)]; an empty `add`
    or `cut` is a lone suggestion. A card with a board record gets an `update` of `sug` only
    (merged over its other suggestions, with `if_version` when the dump carried one); a card
    with none gets a `set` of a new record. Raises BuildError, writing nothing, when a name is
    unknown, the add is not on the build or already in the deck, or the cut is not in it."""
    D = _deck()
    keys = [d["key"] for d in build["decks"]]
    key = key or (keys[0] if len(keys) == 1 else None)
    if key not in keys:
        raise BuildError(f"name the deck with --key (keys: {', '.join(keys)})")
    ref = next(d for d in build["decks"] if d["key"] == key)
    _m, cards = D.parse_deck_file(deck_ref(ref["id"])["path"])
    in_deck = {D._ms_key(n) for _q, n, _s, _c in cards}
    idx = _name_index()
    by_id = {image_slug(d["card"]): d for d in docs if (d.get("card") or "").strip()}
    # The page keys a record on ITS spelling of the card, so a suggestion must use that one.
    shown = page_names(build)
    versions = versions or {}
    sugs = {}            # doc id → (card, {v: entry})
    for add, cut, why_add, why_cut in rows:
        add = resolve_name(add, idx) if (add or "").strip() else ""
        cut = resolve_name(cut, idx) if (cut or "").strip() else ""
        add, cut = (shown.get(D._ms_key(n), n) if n else "" for n in (add, cut))
        if not add and not cut:
            raise BuildError("a suggestion needs an add, a cut, or both")
        if add:
            if D._ms_key(add) in in_deck:
                raise BuildError(f"{add!r} is already in deck {key}")
            if not _card_entry(build, add):
                raise BuildError(f"{add!r} is not on the build; add it first (builder.py add)")
        if cut and D._ms_key(cut) not in in_deck:
            raise BuildError(f"{cut!r} is not in deck {key}, so it cannot be cut")
        for name, v, why, other in ((add, "add" + key, why_add, cut), (cut, "cut" + key, why_cut, add)):
            if not name:
                continue
            e = {"v": v, "why": (why or "").strip()}
            if other:
                e["pair"] = other
            sugs.setdefault(image_slug(name), (name, {}))[1][v] = e
    ops, unversioned = [], []
    for did, (name, new) in sorted(sugs.items()):
        doc = by_id.get(did)
        if doc:
            merged = [g for g in (doc.get("sug") or []) if g.get("v") not in new] + list(new.values())
            op = {"op": "update", "collection": "picks", "doc_id": did, "data": {"sug": merged}}
            if did in versions:
                op["if_version"] = versions[did]
            else:
                unversioned.append(did)
        else:
            op = {"op": "set", "collection": "picks", "doc_id": did,
                  "data": {"card": name, "picks": [], "note": "", "sug": list(new.values())}}
        ops.append(op)
    if unversioned and dump is not None:
        require_versions(unversioned, versions, dump)
    return ops


def _read_suggest_rows(path):
    """Rows from a TSV file (or - for stdin): add<TAB>cut<TAB>why for the add<TAB>why for the
    cut. Blank lines and # comments are skipped; a short row is padded with empty fields."""
    fh = sys.stdin if path == "-" else open(path, encoding="utf-8")
    try:
        rows = []
        for line in fh:
            if not line.strip() or line.lstrip().startswith("#"):
                continue
            f = (line.rstrip("\n").split("\t") + ["", "", "", ""])[:4]
            rows.append(tuple(x.strip() for x in f))
        return rows
    finally:
        if fh is not sys.stdin:
            fh.close()


def picks_from_db(build, docs):
    """The database documents in `parse_picks`' shape, so `apply` and `picks` read one model
    whichever surface the owner marked on. A legacy deck-less `bench` / `out` (before
    2026-11-02) reads as every deck of the build the card is not being added to."""
    keys = {d["key"]: d["id"] for d in build["decks"]}
    out, notes, own, hidden = {}, [], [], []
    for doc in docs:
        name = (doc.get("card") or "").strip()
        if not name:
            continue
        codes = [c for c in (doc.get("picks") or []) if isinstance(c, str)]
        adds = {c[3:] for c in codes if c.startswith("add")}
        for code in codes:
            if code in ("bench", "out"):
                targets = [k for k in keys if k not in adds]
                kind = code
            else:
                m = _PICK_RE.match(code)
                if not m or m.group(2) not in keys:
                    continue
                kind, targets = m.group(1), [m.group(2)]
            for k in targets:
                d = out.setdefault(keys[k], _empty_deck_picks())
                if kind == "add":
                    cut = (doc.get("pair") or {}).get(k)
                    (d["pairs"].append((cut, name)) if cut else d["adds"].append(name))
                elif kind == "cut":
                    d["cuts"].append(name)
                else:
                    d[{"prot": "protect", "unprot": "unprotect"}.get(kind, kind)].append(name)
        note = (doc.get("note") or "").strip()
        if note and (doc.get("replyTo") or "").strip() != note:      # unanswered, or edited since
            notes.append(f"{name} — {note}")
        if isinstance(doc.get("own"), int) and doc["own"] >= 0:
            own.append((doc["own"], name, None, None))
        hidden += [(name, r) for r in (doc.get("hid") or []) if r in ("interaction", "card advantage")]
        for k, v in (doc.get("art") or {}).items():
            st, _sp, cn = v.partition(" ") if isinstance(v, str) else ("", "", "")
            if k in keys and st and cn:
                out.setdefault(keys[k], _empty_deck_picks())["art"].append((name, st, cn))
    # A cut that is also some add's pair is the swap's cut, not a second "cut with no add".
    for d in out.values():
        paired = {c for c, _a in d["pairs"]}
        d["cuts"] = [c for c in d["cuts"] if c not in paired]
    return {"decks": out, "notes": notes, "own": own, "hidden": hidden}


def _builder_bench_lines(path, slug):
    """`#~` bench lines this build wrote into the deck file, as {card key: line text}. Only
    lines tagged `BENCH (builder <slug>)` belong to the board; a hand-written bench line is
    never reconciled away."""
    D = _deck()
    found = {}
    with open(path, encoding="utf-8") as fh:
        for ln in fh.read().split("\n"):
            m = _BENCH_LINE.match(ln)
            if m and m.group(2) == slug:
                found[D._ms_key(m.group(1))] = ln
    return found


def plan_apply(build, parsed, slug, retire_bench=False):
    """What `apply` would do to each deck, checked against the deck file as it is NOW:
    {deck id: {"swaps", "adds", "cuts", "protect", "unprotect", "bench_add", "bench_retire",
    "unprotect_cut", "out", "skipped"}}. A pick the deck already shows (an add it runs, a cut
    it no longer runs) is skipped as applied, so running `apply` twice changes nothing.

    BENCH RECONCILE: the board's bench marks are the whole bench, because the board never
    counts a bench mark as applied and "Clear applied marks" leaves them. So a builder-tagged
    `#~` line whose card is no longer benched (or is now in the deck) is retired, and a
    benched card with no `#~` line gets one. The retirement half only runs with
    `retire_bench`: the owner marks on two surfaces (the claude.ai board keeps its picks in
    its database, a GitHub Pages copy in the browser), and a bench set on one is absent from
    the other — a dry run against the board's database on 2026-11-03 would have pruned nine
    bench lines set on Pages that day. Without the flag the stale lines are only LISTED.

    `consume` lists the board marks this plan settles, as (card, pick code, clears a pair):
    a planned edit, or a pick the deck already shows. `apply --db` turns them into a cleanup
    file so the board stops carrying them. A mark the board never clears outlives its edit,
    and once the deck changes again off the board (a cut made in chat) the old add mark reads
    as pending: the same dry run proposed adding back 25 cards the owner had since cut."""
    D = _deck()
    idx = _name_index()
    carddata = idx[0]
    shown = page_names(build)          # a settled mark is found by the page's spelling
    plans = {}
    for b in build["decks"]:
        did, K = b["id"], b["key"]
        p = parsed["decks"].get(did, _empty_deck_picks())
        ref = deck_ref(did)
        meta, cards = D.parse_deck_file(ref["path"])
        runs = {D._ms_key(n) for _q, n, _s, _c in cards}
        protected = D._protected(meta)
        lock = D.commander_identity_lock(meta, carddata)
        plan = {"label": b.get("label") or did, "swaps": [], "adds": [], "cuts": [], "protect": [],
                "unprotect": [], "unprotect_cut": [], "bench_add": [], "bench_retire": [],
                "out": [], "skipped": [], "bench_stale": [], "art": [], "consume": []}

        def res(n):
            try:
                n = resolve_name(n, idx)
                return shown.get(D._ms_key(n), n)
            except BuildError as e:
                plan["skipped"].append(str(e))
                return None

        def off_identity(name):
            if lock is None:
                return False
            cd = carddata.get(D._ms_key(name)) or carddata.get(name.lower())
            ident = D.card_colors(cd.get("colors", "")) if cd else None
            return ident is not None and not ident <= lock

        for cut, add in p["pairs"]:
            c, a = res(cut), res(add)
            if not c or not a:
                continue
            if D._ms_key(a) in runs and D._ms_key(c) not in runs:
                plan["skipped"].append(f"{c} → {a} is already applied")
                plan["consume"] += [(a, "add" + K, True), (c, "cut" + K, False)]
            elif D._ms_key(c) not in runs:
                plan["skipped"].append(f"{c} is not in {did}, so it cannot be cut for {a}")
            elif D._ms_key(a) in runs:
                plan["skipped"].append(f"{a} is already in {did}")
            elif off_identity(a):
                plan["skipped"].append(f"{a} is outside the commander's colour identity")
            else:
                plan["swaps"].append((c, a))
                runs.discard(D._ms_key(c)); runs.add(D._ms_key(a))
                plan["consume"] += [(a, "add" + K, True), (c, "cut" + K, False)]
        for n in p["adds"]:
            a = res(n)
            if not a:
                continue
            if D._ms_key(a) in runs:
                plan["skipped"].append(f"{a} is already in {did} (applied)")
                plan["consume"].append((a, "add" + K, False))
            elif off_identity(a):
                plan["skipped"].append(f"{a} is outside the commander's colour identity")
            else:
                plan["adds"].append(a)
                runs.add(D._ms_key(a))
                plan["consume"].append((a, "add" + K, False))
        for n in p["cuts"]:
            c = res(n)
            if not c:
                continue
            plan["consume"].append((c, "cut" + K, False))
            if D._ms_key(c) not in runs:
                plan["skipped"].append(f"{c} is not in {did} (already cut)")
            else:
                plan["cuts"].append(c)
                runs.discard(D._ms_key(c))
        # A cut card leaves the protect line too: the owner's cut decides, and a stale protect
        # entry is a silent no-op that check_all then flags (G-68).
        for c in [c for c, _a in plan["swaps"]] + plan["cuts"]:
            if D._ms_key(c) in protected:
                plan["unprotect_cut"].append(c)
        for kind in ("protect", "unprotect"):
            for n in p[kind]:
                c = res(n)
                if not c:
                    continue
                k = D._ms_key(c)
                if k not in runs:
                    plan["skipped"].append(f"{kind} {c}: not in {did}")
                elif (kind == "protect") == (k in protected):
                    plan["skipped"].append(f"{c} is {'already' if kind == 'protect' else 'not'} protected")
                    plan["consume"].append((c, ("prot" if kind == "protect" else "unprot") + K, False))
                else:
                    plan[kind].append(c)
                    plan["consume"].append((c, ("prot" if kind == "protect" else "unprot") + K, False))
        bench = []
        for n in p["bench"]:
            c = res(n)
            if not c:
                continue
            if D._ms_key(c) in runs:
                plan["skipped"].append(f"bench {c}: it is in {did} now (cut it first to bench it)")
            else:
                bench.append(c)
        have_flex = {D._ms_key(f["in"]) for f in D.parse_flex(ref["path"]) if f.get("in")}
        plan["bench_add"] = [c for c in bench if D._ms_key(c) not in have_flex]
        want = {D._ms_key(c) for c in bench}
        # A bench line for a card the deck now RUNS is stale on every surface (the G-04 +In
        # rot), so it always goes; one the board merely no longer marks waits for the flag.
        for k, ln in sorted(_builder_bench_lines(ref["path"], slug).items()):
            if k in runs:
                plan["bench_retire"].append(ln)
            elif k not in want:
                plan["bench_retire" if retire_bench else "bench_stale"].append(ln)
        plan["out"] = [x for x in (res(n) for n in p["out"]) if x]
        # The artwork, checked last: a swap planned above decides whether the card is in the deck.
        stated = {D._ms_key(n): (st.upper(), cn.lower()) for _q, n, st, cn in cards}
        for n, st, cn in p["art"]:
            c = res(n)
            if not c:
                continue
            if D._ms_key(c) not in runs:
                plan["skipped"].append(f"artwork for {c}: it is not in {did}")
                continue
            try:
                st, cn = D.printing_for(c, f"({st}) {cn}")
            except ValueError as e:
                plan["skipped"].append(str(e))
                continue
            plan["consume"].append((c, "art" + K, False))
            if stated.get(D._ms_key(c)) == (st.upper(), cn.lower()):
                plan["skipped"].append(f"{c} already uses ({st}) {cn} in {did}")
            else:
                plan["art"].append((c, st, cn))
        plans[did] = plan
    return plans


def _plan_lines(plans, parsed, slug):
    lines = []
    for did, pl in plans.items():
        acts = sum(len(pl[k]) for k in ("swaps", "adds", "cuts", "protect", "unprotect",
                                         "bench_add", "bench_retire", "art"))
        lines.append(f"# {pl['label']} ({did}) — {acts} change(s)")
        lines += [f"  swap   −{c}  +{a}" for c, a in pl["swaps"]]
        lines += [f"  add    +{a}   (no cut chosen)" for a in pl["adds"]]
        lines += [f"  cut    −{c}   (no add)" for c in pl["cuts"]]
        lines += [f"  protect     {c}" for c in pl["protect"]]
        lines += [f"  unprotect   {c}" for c in pl["unprotect"]]
        lines += [f"  unprotect   {c}   (cut, so it leaves the protect line)" for c in pl["unprotect_cut"]]
        lines += [f"  art    {c} → ({st}) {cn}" for c, st, cn in pl["art"]]
        lines += [f"  bench  +{c}   (new #~ line)" for c in pl["bench_add"]]
        lines += [f"  bench  retire: {ln}" for ln in pl["bench_retire"]]
        lines += [f"  bench  not on the board (kept; --retire-bench removes it): {ln}" for ln in pl["bench_stale"]]
        if pl["out"]:
            lines.append(f"  keep out (no edit): {'; '.join(pl['out'])}")
        lines += [f"  skipped: {s}" for s in pl["skipped"]]
    if parsed.get("own"):
        lines.append("# ownership — not applied here; save the lines to a file, then /ingest (dry run first):")
        lines += [f"  {q} {n}" + (f" ({st}) {cn}" if st else "") for q, n, st, cn in parsed["own"]]
    for n, role in parsed.get("hidden", []):
        lines.append(f"# hidden role — python3 scripts/builder.py hidden {slug} \"{n}\" --role {role.replace(' ', '-')}")
    if parsed.get("notes"):
        lines.append("# notes waiting for a reply (write it to the card's record: reply, replyTo = the note):")
        lines += [f"#   {n}" for n in parsed["notes"]]
    return lines


def _section_header_index(lines):
    """The index of the deck's board-picks section header (`# … board picks …`), or None."""
    for i, ln in enumerate(lines):
        if ln.startswith("# ") and not ln.startswith(("#:", "#~")) and "board picks" in ln.lower():
            return i
    return None


def _edit_deck_lines(lines, plan, slug, printing):
    """The deck file's lines with `plan`'s unpaired cuts, unpaired adds, protect changes and
    bench retirements applied. Swaps and new bench lines are written by deck.py itself."""
    D = _deck()
    out = list(lines)
    for c in plan["cuts"]:
        k = D._ms_key(c)
        for i, ln in enumerate(out):
            m = re.match(r"^(\d+)\s+(.+?)\s+\(", ln)
            if m and D._ms_key(m.group(2)) == k:
                q = int(m.group(1))
                if q > 1:
                    out[i] = f"{q - 1}" + ln[len(m.group(1)):]
                else:
                    del out[i]
                break
    if plan["adds"]:
        new = [printing(a) for a in plan["adds"]]
        h = _section_header_index(out)
        if h is not None:
            j = h + 1
            while j < len(out) and out[j].strip() and not (out[j].startswith("# ") or out[j].startswith("#~")):
                j += 1
            out[j:j] = new
        else:
            at = next((i for i, ln in enumerate(out) if ln.startswith("# ") and "land" in ln.lower()), None)
            if at is None:
                at = next((i for i, ln in enumerate(out) if ln.startswith("#~")), len(out))
            out[at:at] = [f"# Board picks (builder {slug})"] + new + [""]
    drop = {D._ms_key(c) for c in plan["unprotect"] + plan["unprotect_cut"]}
    if drop or plan["protect"]:
        pidx = [i for i, ln in enumerate(out) if re.match(r"^#:\s*protect:", ln)]
        for i in pidx:
            names = [x.strip() for x in out[i].split(":", 2)[2].split(";") if x.strip()]
            keep = [n for n in names if D._ms_key(n) not in drop]
            out[i] = "#: protect: " + "; ".join(keep) if keep else None
        if plan["protect"]:
            live = [i for i in pidx if out[i] is not None]
            if live:
                out[live[-1]] = out[live[-1]] + "; " + "; ".join(plan["protect"])
            else:
                at = next((i for i, ln in enumerate(out) if ln.startswith("#: notes:")), None)
                if at is None:
                    at = max((i for i, ln in enumerate(out) if ln.startswith("#:")), default=-1) + 1
                out.insert(at, "#: protect: " + "; ".join(plan["protect"]))
        out = [ln for ln in out if ln is not None]
    retire = set(plan["bench_retire"])
    return [ln for ln in out if ln not in retire]


def _run_swap(did, cut, add):
    """One swap through deck.py itself, so its section placement, flex retirement, identity
    refusal, .bak and recommendations.csv row all apply exactly as for a hand-run swap."""
    r = subprocess.run([sys.executable, os.path.join(REPO_ROOT, "scripts", "deck.py"), "swap", did,
                        "--cut", cut, "--add", add, "--apply"], capture_output=True, text=True, cwd=REPO_ROOT)
    return r.returncode == 0 and "Applied." in r.stdout, (r.stdout + r.stderr).strip()


def _ledger_rows(ref, plan):
    """recommendations.csv rows for the plan's unpaired adds and cuts, scored against the deck
    BEFORE the write, as `swap --apply` scores a swap. Swaps record their own rows through
    deck.py. Telemetry never costs an edit: any failure here records nothing."""
    D = _deck()
    cache, rows = {}, []
    try:
        for a in plan["adds"]:
            r = D.recommendation_row(ref, "", a, "builder", cache=cache)
            if r:
                rows.append(r)
        for c in plan["cuts"]:
            r = D.recommendation_row(ref, c, "", "builder", cache=cache)
            if r:
                rows.append(r)
    except Exception:
        return []
    return rows


def _append_ledger(rows):
    D = _deck()
    done = 0
    for r in rows:
        try:
            D.append_recommendation(r)
            done += 1
        except Exception:
            break
    return done


def execute_apply(build, plans, slug, run_swap=None):
    """Write each deck's plan: swaps first (deck.py swap), then one checked write for the
    unpaired cuts and adds, protect changes and bench retirements (deck.py's INV-04 write:
    the copy count must come out as planned or nothing is saved), then the new bench lines
    (deck.py's flex writer). Returns log lines. A failed swap stops that deck's remaining
    steps, so a half-applied deck is never followed by edits that assumed the swap.
    Returns (log lines, consumed marks): only a deck whose run finished settles its marks."""
    D = _deck()
    run_swap = run_swap or _run_swap
    idx = D._printing_index()
    sq = D._squash_index(idx, lambda k: idx[k][0])

    def printing(name):
        key, _c = D._resolve_card_name(name, idx, lambda k: idx[k][0], sq)
        if not key:
            raise BuildError(f"no printing found for {name!r}")
        disp, setc, coll = idx[key]
        return f"1 {disp} ({setc}) {coll}"

    log, consumed = [], []
    for did, pl in plans.items():
        ref = deck_ref(did)
        ok = True
        for c, a in pl["swaps"]:
            good, out = run_swap(did, c, a)
            log.append(f"{did}: swap −{c} +{a} — {'done' if good else 'FAILED'}")
            if not good:
                log.append("  " + out.splitlines()[-1] if out else "  (no output)")
                ok = False
                break
        if not ok:
            log.append(f"{did}: stopped — the remaining picks for this deck were not applied")
            continue
        if any(pl[k] for k in ("adds", "cuts", "protect", "unprotect", "unprotect_cut", "bench_retire")):
            with open(ref["path"], encoding="utf-8") as fh:
                lines = fh.read().rstrip("\n").split("\n")
            _m, cards = D.parse_deck_file(ref["path"])
            total = sum(q for q, *_ in cards) + len(pl["adds"]) - len(pl["cuts"])
            recs = _ledger_rows(ref, pl)
            D._safe_write_lines(ref["path"], _edit_deck_lines(lines, pl, slug, printing), total)
            n = _append_ledger(recs)
            if n:
                log.append(f"{did}: {n} unpaired pick(s) recorded in recommendations.csv")
            log.append(f"{did}: +{len(pl['adds'])} add(s), −{len(pl['cuts'])} cut(s), "
                       f"{len(pl['protect'])} protect, {len(pl['unprotect']) + len(pl['unprotect_cut'])} unprotect, "
                       f"{len(pl['bench_retire'])} bench line(s) retired")
        if pl["art"]:
            with open(ref["path"], encoding="utf-8") as fh:
                lines, changed = D.set_printing_lines(fh.read().split("\n"), pl["art"])
            D._safe_write_lines(ref["path"], lines, sum(q for q, *_ in D.parse_deck_file(ref["path"])[1]))
            log += [f"{did}: art — {new}" for _old, new in changed]
        for c in pl["bench_add"]:
            line, _bak = D._flex_add(ref, f"+{c} | BENCH (builder {slug}): benched on the board", True)
            log.append(f"{did}: bench line written — {line}")
        consumed += pl["consume"]
    return log, consumed


def cleanup_ops(docs, consumed, at=None):
    """The board-database writes that settle marks: one entry per affected document,
    {id, card, picks, pair, art, done}, where `picks`, `pair` and `art` are the values AFTER the cleanup
    and `done` is the document's history with each settled mark appended as {v, at}. A
    settled mark moves to `done` rather than vanishing, so a mark that leaves `picks` with no
    `done` entry is one the owner took back, and the two stay distinguishable. Bench and Keep
    out marks are never consumed: they are standing state."""
    at = at or datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
    by_id = {}
    for doc in docs:
        if (doc.get("card") or "").strip():
            by_id[image_slug(doc["card"])] = doc
    changed = {}
    for name, code, clear_pair in consumed:
        did = image_slug(name)
        doc = by_id.get(did)
        if not doc:
            continue
        e = changed.setdefault(did, {"id": did, "card": doc["card"], "picks": list(doc.get("picks") or []),
                                     "pair": dict(doc.get("pair") or {}), "done": list(doc.get("done") or []),
                                     "art": dict(doc.get("art") or {})})
        if code.startswith("art"):
            if e["art"].pop(code[3:], None):
                e["done"].append({"v": code, "at": at})
            continue
        if code in e["picks"]:
            e["picks"].remove(code)
            e["done"].append({"v": code, "at": at})
        if clear_pair:
            e["pair"].pop(code[3:], None)
    out = []
    for did, e in sorted(changed.items()):
        before = dict(by_id[did].get("pair") or {})
        art0 = dict(by_id[did].get("art") or {})
        if e["picks"] == list(by_id[did].get("picks") or []) and e["pair"] == before and e["art"] == art0:
            continue
        # `data` is the exact `update` body. The board's `update` merges nested objects
        # RECURSIVELY, so writing the smaller `pair` map clears nothing — a cleared key must be
        # sent as the delete sentinel (measured 2026-12-20: `pair: {}` left the old key in place,
        # which is how four "cleared" pairs came back on deck 122's board).
        e["data"] = {"picks": e["picks"], "done": e["done"]}
        gone = {k: {"__delete__": True} for k in before if k not in e["pair"]}
        if gone:
            e["data"]["pair"] = gone
        gone = {k: {"__delete__": True} for k in art0 if k not in e["art"]}
        if gone:
            e["data"]["art"] = gone
        out.append(e)
    return out


def cleanup_batches(ops, entry, log_id, size=50):
    """The cleanup as ready ArtifactData `batch` bodies: one pinned `update` per record (its
    `data`, with `if_version` when the dump had one) and the log entry's `set`, at most `size`
    writes per batch."""
    writes = []
    for e in ops:
        w = {"op": "update", "collection": "picks", "doc_id": e["id"], "data": e["data"]}
        if e.get("if_version"):
            w["if_version"] = e["if_version"]
        writes.append(w)
    writes.append({"op": "set", "collection": "log", "doc_id": log_id, "data": entry})
    return [writes[i:i + size] for i in range(0, len(writes), size)]


def hold_picks(parsed, names):
    """Drop every pick naming a HELD card (`apply --hold`), so a partial apply needs no edit of the
    dump. Holding either half of a paired swap holds the whole swap: the owner is saying "not this
    change yet", and applying the other half alone would be a different change. Returns the
    (deck, what) pairs held, for the plan to print."""
    want = {n.strip().lower() for n in names if n and n.strip()}
    held = []
    if not want:
        return held
    hit = lambda n: _hold_match(n, want)
    for did, d in parsed["decks"].items():
        keep = []
        for cut, add in d["pairs"]:
            if hit(cut) or hit(add):
                held.append((did, f"swap −{cut} +{add}"))
            else:
                keep.append((cut, add))
        d["pairs"] = keep
        for kind in ("adds", "cuts", "protect", "unprotect", "bench", "out"):
            gone = [n for n in d[kind] if hit(n)]
            held += [(did, f"{kind} {n}") for n in gone]
            d[kind] = [n for n in d[kind] if not hit(n)]
        held += [(did, f"art {n}") for n, _s, _c in d["art"] if hit(n)]
        d["art"] = [a for a in d["art"] if not hit(a[0])]
    return held


def _hold_match(name, want):
    """A held name matches the card's full name or its short name (before the first comma), so
    `--hold "Don & Raph"` holds Don & Raph, Hard Science."""
    n = name.strip().lower()
    return n in want or n.split(",")[0].strip() in want


def apply_log_entry(plans, log, at=None):
    """The record of one `apply --apply` run for the board's `log` collection: when, and what
    landed in each deck, so the owner reads on the board what changed and when."""
    at = at or datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
    lines = []
    for did, pl in plans.items():
        lines += [f"{pl['label']}: −{c} +{a}" for c, a in pl["swaps"]]
        lines += [f"{pl['label']}: +{a}" for a in pl["adds"]] + [f"{pl['label']}: −{c}" for c in pl["cuts"]]
        lines += [f"{pl['label']}: protect {c}" for c in pl["protect"]]
        lines += [f"{pl['label']}: unprotect {c}" for c in pl["unprotect"] + pl["unprotect_cut"]]
        lines += [f"{pl['label']}: {c} uses ({st}) {cn}" for c, st, cn in pl["art"]]
        lines += [f"{pl['label']}: bench {c}" for c in pl["bench_add"]]
        lines += [f"{pl['label']}: bench line retired — " + ln.split("|")[0].replace("#~", "").strip()
                  for ln in pl["bench_retire"]]
    failed = [ln for ln in log if "FAILED" in ln or "stopped" in ln]
    return {"at": at, "lines": lines, "failed": failed}


def _post_checks(did):
    """One line each from the checks a hand-applied round ran: size and legality, printings,
    and the rationale audit."""
    def run(*a):
        r = subprocess.run([sys.executable, os.path.join(REPO_ROOT, "scripts", "deck.py"), *a],
                           capture_output=True, text=True, cwd=REPO_ROOT)
        return (r.stdout or "") + (r.stderr or "")
    legal = run("legal", did)
    size = next((ln.strip() for ln in legal.splitlines() if ln.startswith("Deck size")), "")
    issues = next((ln.strip() for ln in legal.splitlines() if "construction issue" in ln), "")
    printing = (run("resolve", "--check", did).strip().splitlines() or [""])[-1].strip()
    audit = [ln.strip() for ln in run("tier", did, "--audit-rationale").splitlines() if "⚠" in ln or "✓" in ln]
    return [f"{did}: {size}" + (f" · {issues}" if issues else ""), f"{did}: {printing}"] + \
           [f"{did}: {a}" for a in audit]


# ---------------------------------------------------------------- derive
def _tapped_cost(did):
    o = subprocess.run([sys.executable, os.path.join(REPO_ROOT, "scripts", "deck.py"),
                        "consistency", did, "--tempo"], capture_output=True, text=True,
                       cwd=REPO_ROOT).stdout
    m = re.search(r"Tapped lands cost ([\d.]+) point", o)
    return m.group(1) if m else "?"


def deck_live(did, tempo=True):
    """Live figures for one deck, from the model: floor, interaction, card advantage,
    sources, tapped-land cost, crafts, avg MV, protect list, nonland list with `cuts`
    ranks, and the scaled floor thresholds the page uses to project a pick's effect."""
    D = _deck()
    carddata = D.load_card_data()
    d = deck_ref(did)
    meta, cards = D.parse_deck_file(d["path"])
    vec = D.deck_quality_vector(d)
    src = D.deck_color_sources(cards, D.load_card_meta(), carddata, deck_meta=meta)
    rows, _central, prot, _ = D.rank_cut_candidates(d)
    rank = {r[1]: i + 1 for i, r in enumerate(rows)}
    mvs = {r[1]: r[2] for r in rows}
    nonland, lands = [], 0
    for q, n, _s, _c in cards:
        cd = carddata.get(n.lower()) or {}
        if "Land" in (cd.get("type") or "").split(" // ")[0]:
            lands += q
            continue
        if meta.get("commander") and n == meta.get("commander"):
            continue
        nonland.append({"n": n, "mv": mvs.get(n), "r": rank.get(n), "prot": n in prot,
                        "roles": role_groups(sorted(D.classify_roles(cd.get("text") or "")))})
    nonland.sort(key=lambda c: (c["r"] is None, c["r"] or 0, c["n"]))
    cfmt = D.normalize_format(meta.get("format"))
    return {"id": did, "name": d["name"], "cmd": meta.get("commander"), "size": vec.get("size"),
            # the format's size: exact for a singleton (Brawl) deck, a minimum otherwise —
            # the deck panel counts the cuts still to make against it
            "target": 100 if cfmt in D.BIG_DECK_FORMATS else 60, "exact": cfmt in D.SINGLETON_FORMATS,
            "floor": D.tier_band(vec), "interaction": vec["interaction"], "ca": vec["card_advantage"],
            # the deck's own colours only: a commander-identity land reads as five colours
            # in deck_color_sources (G-37 residual), which put a phantom "W1 · R1" on a UBG deck
            "sources": " · ".join(f"{c}{src.get(c, 0)}" for c in "WUBRG"
                                  if c in (set(D._declared_colors(meta) or "") or set("WUBRG"))
                                  and src.get(c)),
            "tapped": _tapped_cost(did) if tempo else "?", "crafts": vec.get("missing", 0),
            "avg_mv": vec.get("avg_mv"), "avg_mv_n": vec.get("avg_mv_n"), "lands": lands,
            # spells you can also play as lands: in `list` as spells, and a land drop too
            "also_lands": sum(q for q, _n in D.also_land_cards(cards, carddata)),
            "floor_note": D.also_land_floor_note(vec) or "",
            "list": nonland, "protect": sorted(prot),
            "req": {b: list(D.floor_requirements(vec, b)) for b in ("A", "B", "C")},
            "keys": sorted({D._ms_key(n) for _q, n, _s, _c in cards}),
            # the deck file's Arena import block, for the panel's copy button — the list as
            # it stands when the page was built, never the page's pending picks
            "arena": D.arena_block(d["path"]),
            # a SEED deck (`new --seed`): a placeholder until the deck is drafted, so the page
            # shows no floor, tier gap or Arena import for it — only what the picks build
            "seed": D.deck_status(meta) == "placeholder" and os.path.basename(d["path"]) == "seed.txt"}


def _printings():
    """{lowercased name: "SET CN"} — the printing an ownership correction names. An owned
    card uses a library row (the printing you hold); otherwise the pool's one printing."""
    import csv
    out = {}
    for path in ("card-pool.csv", "card-library.csv"):          # library last: it wins
        try:
            with open(os.path.join(REPO_ROOT, path), encoding="utf-8") as fh:
                for r in csv.DictReader(fh):
                    if r.get("Set Code") and r.get("Collector #"):
                        out[r["Card Name"].lower()] = f"{r['Set Code'].upper()} {r['Collector #']}"
        except OSError:
            pass
    alias_front(out)            # second pass, never in-pass setdefault (G-63)
    return out


def derive(build, tempo=True):
    """The page's data: one record per card (facts, flags, reason) and `meta.live` per deck.
    Field names match the board template (n, c, mv, t, r, o, p, x, ro, ri, rc, mf, land,
    i<KEY>, p<KEY>, g, w)."""
    D = _deck()
    carddata, mana = D.load_card_data(), D.load_mana()
    rar = D.load_rarities()
    _, _, qty = D.load_collection()
    live = {d["key"]: deck_live(d["id"], tempo=tempo) for d in build["decks"]}
    keysets = {k: set(v.pop("keys")) for k, v in live.items()}
    prots = {k: {D._ms_key(n) for n in v["protect"]} for k, v in live.items()}
    printing = _printings()
    hidden = build.get("hidden", {})
    verdicts, hashes = build.get("verdicts", {}), current_hashes(build)
    names_now = current_names(build)
    ids = {d["key"]: d["id"] for d in build["decks"]}
    # ONE spelling per card across the page, which joins its records and the deck lists by
    # name: a deck line saying `Front // Back` beside a board card saying `Front` drew the
    # card twice (Jin-Gitaxias, 2026-12-20).
    shown = page_names(build, [[x["n"] for x in v["list"]] for v in live.values()])
    for v in live.values():
        for x in v["list"]:
            x["n"] = shown.get(D._ms_key(x["n"]), x["n"])
        v["protect"] = [shown.get(D._ms_key(n), n) for n in v["protect"]]
    on_board = {D._ms_key(c["name"]) for c in build["cards"]}
    # Deck-list cards that are on no pile still get a record (pile None), so the page can
    # show them in the Compare view and the card pane like any other card.
    extra = [{"name": x["n"], "pile": None, "src": "deck"} for v in live.values() for x in v["list"]
             if D._ms_key(x["n"]) not in on_board]
    extra = list({e["name"]: e for e in extra}.values())
    out = []
    for c in build["cards"] + extra:
        n = c["name"]
        nl = n.lower()
        cd = carddata.get(nl) or carddata.get(nl.split(" // ")[0]) or {}
        me = mana.get(nl) or mana.get(nl.split(" // ")[0])
        text = cd.get("text") or ""
        rec = {"n": n, "c": (me[0] if me else "") or "", "mv": me[1] if me else None,
               "mf": me[1] if me else None, "t": cd.get("type") or "",
               "r": (rar.get(nl) or rar.get(nl.split(" // ")[0]) or "?")[:1].upper(),
               "o": D.owned_qty(qty, n), "p": c.get("pile"), "src": c.get("src", ""), "x": text,
               "ro": role_groups(sorted(D.classify_roles(text))),
               "land": "Land" in (cd.get("type") or "").split(" // ")[0]}
        rec["ri"], rec["rc"] = D.deck_role_counts([(1, n, None, None)], carddata)
        _u, under, _nd = D.role_coverage_flags([(1, n, None, None)], carddata)
        rec["hr"] = under[0][1].split("/") if under else []      # suspected: the classifier missed it
        rec["hc"] = list(hidden.get(n, []))                       # confirmed by hand (build.json)
        rec["pr"] = printing.get(nl) or printing.get(nl.split(" // ")[0]) or ""
        for k in live:
            rec["i" + k] = D._ms_key(n) in keysets[k]
            rec["p" + k] = D._ms_key(n) in prots[k]
        r = build["reasons"].get(n)
        if r:
            rec["g"], rec["w"] = r.get("group", ""), r.get("text", "")
        vv = verdicts.get(n, {})
        rec["vd"] = {k: x["m"] for k, x in vv.items() if k in live}
        rec["vs"] = {k: ("pre" if x.get("graded_at") is None else
                         "stale" if verdict_stale(build, n, ids[k], x["graded_at"], hashes, names_now) else "")
                     for k, x in vv.items() if k in live}
        out.append(rec)
    return {"cards": out,
            "meta": {"title": build.get("title"), "groups": build.get("groups", {}),
                     "verdicts": [[m, VERDICT_LABEL[m]] for m in VERDICTS],
                     "decks": build["decks"], "piles": build.get("piles", []),
                     "live": live, "refreshed": datetime.date.today().isoformat()}}


# ---------------------------------------------------------------- render
TEMPLATE = os.path.join(REPO_ROOT, "scripts", "builder_template.html")
TARGETS = ("pages", "artifact")
LARGE = (672, 940)


def image_slug(name):
    """The file name the page uses for a card's image (mirrors the template's slug())."""
    import unicodedata
    n = unicodedata.normalize("NFKD", (name or "").lower())
    n = re.sub(r"[^a-z0-9]+", "-", n).strip("-")
    return n[:180] or "card"


def image_urls(slug, names, fetch=True):
    """{name: Scryfall `normal` image URL} for `names`. Reads, in order, the build's own
    cache (`builds/<slug>/images.json`, committed so an offline Pages build has them),
    the gallery's image-manifest.json, then Scryfall for whatever is still missing, and
    writes any new URLs back to the cache. A name with no image is simply absent."""
    cache_path = os.path.join(os.path.dirname(build_path(slug)), "images.json")
    try:
        cache = json.load(open(cache_path, encoding="utf-8"))
    except (OSError, ValueError):
        cache = {}
    try:
        man = json.load(open(os.path.join(REPO_ROOT, "image-manifest.json"), encoding="utf-8"))
    except (OSError, ValueError):
        man = {}
    out, need = {}, []
    for n in dict.fromkeys(names):
        k = n.lower()
        u = cache.get(n) or man.get(k) or man.get(k.split(" // ")[0])
        if u:
            out[n] = u
        else:
            need.append(n)
    if need and fetch:
        try:
            import scryfall
            for i in range(0, len(need), 70):
                batch = need[i:i + 70]
                res = scryfall.post_collection([n.split(" // ")[0] for n in batch])
                got = {}
                for d in res.get("data", []):
                    iu = d.get("image_uris") or ((d.get("card_faces") or [{}])[0].get("image_uris")) or {}
                    if iu.get("normal"):
                        got[d["name"].lower()] = got[d["name"].lower().split(" // ")[0]] = iu["normal"]
                for n in batch:
                    u = got.get(n.lower()) or got.get(n.lower().split(" // ")[0])
                    if u:
                        out[n] = u
        except Exception as e:  # an outage degrades to missing images, never a failed render
            print(f"builder: Scryfall image lookup skipped ({e})", file=sys.stderr)
    new = {n: u for n, u in out.items() if cache.get(n) != u}
    if new:
        cache.update(new)
        atomic_write(cache_path, lambda fh: fh.write(json.dumps(cache, indent=1, sort_keys=True) + "\n"),
                     backup=False)
    return out


BACK_KEY = "back:"   # images.json key prefix for a two-faced card's back face


def back_image_urls(slug, names, fetch=True, two_faced=()):
    """{name: Scryfall `normal` URL of the BACK face} for the two-faced cards among `names`.

    `image_urls` keeps only the front face: Scryfall puts a transform or modal DFC's
    images under `card_faces`, and the front is all a row thumbnail needs. The back is
    a different card face, so the pane and the zoom view need it too. A split, Adventure
    or Room card shares one image with both halves on it, and is cached as "" (no separate
    back) so it is not looked up again. Candidates are names with " // " plus `two_faced`:
    a card the build stores under its FRONT name only ("Trystan, Callous Cultivator") has no
    " // " in its name, so the caller passes the names whose TYPE line has one (2026-11-03 —
    the owner found Trystan's and Ultimecia's backs missing on the board). Cached in
    the same images.json under `back:<name>`; an outage leaves the cache as it was."""
    cache_path = os.path.join(os.path.dirname(build_path(slug)), "images.json")
    try:
        cache = json.load(open(cache_path, encoding="utf-8"))
    except (OSError, ValueError):
        cache = {}
    two = set(two_faced)
    cand = [n for n in dict.fromkeys(names) if " // " in n or n in two]
    need = [n for n in cand if BACK_KEY + n not in cache]
    if need and fetch:
        try:
            import scryfall
            for i in range(0, len(need), 70):
                batch = need[i:i + 70]
                got = {}
                for d in scryfall.post_collection([n.split(" // ")[0] for n in batch]).get("data", []):
                    faces = d.get("card_faces") or []
                    back = ""
                    if not d.get("image_uris") and len(faces) > 1:
                        back = (faces[1].get("image_uris") or {}).get("normal", "")
                    got[d["name"].lower()] = got[d["name"].lower().split(" // ")[0]] = back
                for n in batch:
                    k = n.lower()
                    if k in got or k.split(" // ")[0] in got:
                        cache[BACK_KEY + n] = got.get(k, got.get(k.split(" // ")[0], ""))
            atomic_write(cache_path, lambda fh: fh.write(json.dumps(cache, indent=1, sort_keys=True) + "\n"),
                         backup=False)
        except Exception as e:  # an outage degrades to a front-only card, never a failed render
            print(f"builder: Scryfall back-face lookup skipped ({e})", file=sys.stderr)
    return {n: cache[BACK_KEY + n] for n in cand if cache.get(BACK_KEY + n)}


ART = (366, 267)            # an art-crop cell: 3x the pane's 122 x 89 thumbnail, 1x when enlarged
ART_COLS, ART_PER_SHEET = 6, 60


def printing_arts(slug, names, fetch=True):
    """{name: [printing, …]} — every Arena printing with a DIFFERENT illustration, oldest
    first, for the cards that have more than one. The page offers them as artwork choices; `apply`
    writes the chosen one through `deck.set_printing_lines`, which accepts only a real printing.

    Scryfall's `unique:art` keeps one printing per illustration, so a frame-only variant —
    Arena's borderless "see-through text box" treatment of the same art — collapses into
    the original and is never listed. Cached in `builds/<slug>/printings.json` (committed,
    so the offline Pages job has it); a card with one art is cached as [] so it is not
    looked up again. An outage leaves the cache as it was."""
    path = os.path.join(os.path.dirname(build_path(slug)), "printings.json")
    try:
        cache = json.load(open(path, encoding="utf-8"))
    except (OSError, ValueError):
        cache = {}
    need = [n for n in dict.fromkeys(names) if n not in cache]
    if need and fetch:
        try:
            import urllib.parse
            import scryfall
            from build_printings import look_of
            oid = {}
            for i in range(0, len(need), 70):
                for d in scryfall.post_collection([n.split(" // ")[0] for n in need[i:i + 70]]).get("data", []):
                    oid[d["name"].lower()] = d["oracle_id"]
            alias_front(oid)                       # second pass, never in-pass (G-63)
            want = {n: oid.get(n.lower()) or oid.get(n.lower().split(" // ")[0]) for n in need}
            ids = sorted({v for v in want.values() if v})
            by_oid = {}
            for i in range(0, len(ids), 12):       # a longer OR list overflows the URL (HTTP 400)
                q = "game:arena unique:art (" + " or ".join(f"oracleid:{x}" for x in ids[i:i + 12]) + ")"
                url = "https://api.scryfall.com/cards/search?" + urllib.parse.urlencode({"q": q, "order": "released", "dir": "asc"})
                while url:
                    r = scryfall.get_json(url)
                    for d in r.get("data", []):
                        iu = d.get("image_uris") or ((d.get("card_faces") or [{}])[0].get("image_uris")) or {}
                        by_oid.setdefault(d["oracle_id"], []).append({
                            "set": d["set"].upper(), "cn": d["collector_number"], "sn": d.get("set_name", ""),
                            "r": (d.get("rarity") or "?")[:1].upper(), "y": (d.get("released_at") or "")[:4],
                            "a": d.get("artist", ""), "art": iu.get("art_crop", ""), "im": iu.get("normal", ""),
                            "fx": look_of(d)})
                    url = r.get("next_page")
            for n, o in want.items():
                if o:
                    arts = by_oid.get(o, [])
                    cache[n] = arts if len(arts) > 1 else []
        except Exception as e:  # an outage leaves the cache as it was
            print(f"builder: Scryfall printings lookup skipped ({e})", file=sys.stderr)
        atomic_write(path, lambda fh: fh.write(json.dumps(cache, indent=1, sort_keys=True, ensure_ascii=False) + "\n"),
                     backup=False)
    return {n: cache[n] for n in names if cache.get(n)}


def _art_sprites(out_dir, arts):
    """Every alternate art as a cell in a few sheets (`img/arts-<n>.jpg`), so the artifact
    stays under its 511-file ceiling. Returns {"cols", "w", "h", "sheets", "i": {key: [sheet,
    cell]}} with key = "<card slug>|<SET>|<cn>"."""
    import io
    import urllib.request
    from PIL import Image
    w, h = ART
    cells = [(f"{image_slug(n)}|{p['set']}|{p['cn']}", p["art"]) for n, ps in arts.items() for p in ps if p.get("art")]
    cache_dir = os.path.join(out_dir, "img", "art")
    os.makedirs(cache_dir, exist_ok=True)
    out = {"cols": ART_COLS, "w": w, "h": h, "sheets": [], "rows": [], "i": {}}
    for s0 in range(0, len(cells), ART_PER_SHEET):
        chunk = cells[s0:s0 + ART_PER_SHEET]
        rows = -(-len(chunk) // ART_COLS)
        sheet = Image.new("RGB", (w * ART_COLS, h * rows), (40, 40, 40))
        for j, (key, url) in enumerate(chunk):
            f = os.path.join(cache_dir, re.sub(r"[^A-Za-z0-9-]+", "_", key) + ".jpg")
            try:
                if not os.path.exists(f):
                    req = urllib.request.Request(url, headers={"User-Agent": "mtga-card-library/1.0", "Accept": "image/*"})
                    im = Image.open(io.BytesIO(urllib.request.urlopen(req, timeout=30).read())).convert("RGB")
                    im.resize(ART, Image.LANCZOS).save(f, "JPEG", quality=82)
                sheet.paste(Image.open(f).convert("RGB"), ((j % ART_COLS) * w, (j // ART_COLS) * h))
                out["i"][key] = [len(out["sheets"]), j]
            except Exception as e:
                print(f"builder: art for {key} not fetched ({e})", file=sys.stderr)
        name = f"img/arts-{len(out['sheets'])}.jpg"
        sheet.save(os.path.join(out_dir, name), "JPEG", quality=82, optimize=True, progressive=True)
        out["sheets"].append(name)
        out["rows"].append(rows)
    return out


def _fetch_image(url, out, size):
    """Download one image, shrink it to `size`, save a JPEG. Existing files are kept."""
    if os.path.exists(out):
        return True
    import io
    import urllib.request
    from PIL import Image
    req = urllib.request.Request(url, headers={"User-Agent": "mtga-card-library/1.0", "Accept": "image/*"})
    raw = urllib.request.urlopen(req, timeout=30).read()
    im = Image.open(io.BytesIO(raw)).convert("RGB")
    im.thumbnail(size)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    im.save(out, "JPEG", quality=80 if size == LARGE else 78, optimize=True, progressive=True)
    return True


SPRITE_CELL, SPRITE_COLS = (68, 94), 20     # 2x the row thumbnail (34 x 47 css px)


def _sprite(out_dir, slugs):
    """All row thumbnails in ONE image, `img/thumbs.jpg`. An artifact version holds at most
    511 files, so a small AND a large file per card stops fitting at ~250 cards; one sprite
    plus one 672 px file per card fits ~500. Returns {"src", "cols", "rows", "w", "h", "i"}
    (`i`: slug → cell index) or None when no large image is on disk yet."""
    from PIL import Image
    # SORTED, so the sheet changes only when the card SET does: in arrival order a re-render
    # with the same cards re-laid the sheet and forced a re-upload (2026-11-29, Vraska board).
    have = sorted(s for s in set(slugs) if os.path.exists(os.path.join(out_dir, "img", "lg", s + ".jpg")))
    if not have:
        return None
    w, h = SPRITE_CELL
    rows = -(-len(have) // SPRITE_COLS)
    sheet = Image.new("RGB", (w * SPRITE_COLS, h * rows), (40, 40, 40))
    for i, s in enumerate(have):
        im = Image.open(os.path.join(out_dir, "img", "lg", s + ".jpg")).convert("RGB")
        im = im.resize((w, h), Image.LANCZOS)
        sheet.paste(im, ((i % SPRITE_COLS) * w, (i // SPRITE_COLS) * h))
    sheet.save(os.path.join(out_dir, "img", "thumbs.jpg"), "JPEG", quality=82, optimize=True, progressive=True)
    return {"src": "img/thumbs.jpg", "cols": SPRITE_COLS, "rows": rows, "i": {s: i for i, s in enumerate(have)}}


# A board grading a pile against many decks carries every deck card too (2026-11-17: 18 decks,
# 995 cards), and each large image is one file against the 511-file cap. The pile is what the
# page is for, so when everything will not fit the budget ships, in order: the pile, the
# commanders (the deck panels' portraits), the deck cards a reason NAMES (the suggested cuts),
# then the rest by name. A card left out is marked `nl` and shown as text only.
ART_SHEET_RESERVE = 12       # alternate-art sheets (60 cells each) kept free under the cap


def image_budget(data, build, urls, backs, cmds=None, cap=None):
    """The names whose large image (and back face) an artifact render ships, within `cap`
    files (default ARTIFACT_FILE_CAP less the page, the thumbnail sprite and
    ART_SHEET_RESERVE). Everything when it fits."""
    cap = (ARTIFACT_FILE_CAP - 2 - ART_SHEET_RESERVE) if cap is None else cap
    names = [n for n in dict.fromkeys([c["n"] for c in data["cards"]] + list((cmds or {}).values()))
             if n in urls]
    if len(names) + sum(1 for n in names if n in backs) <= cap:
        return set(names)
    text = " ".join((r or {}).get("text", "") for r in (build.get("reasons") or {}).values()).lower()
    pile = {c["n"] for c in data["cards"] if c.get("p") is not None}
    cmd = set((cmds or {}).values())

    def rank(n):
        if n in pile:
            return 0
        if n in cmd:
            return 1
        return 2 if n.split(" // ")[0].lower() in text else 3
    ship, used = set(), 0
    for n in sorted(names, key=lambda n: (rank(n), n)):
        cost = 1 + (1 if n in backs else 0)
        if used + cost <= cap:
            ship.add(n)
            used += cost
    return ship


def render(slug, target, out_dir, tempo=True, images=True, data=None, page_name="index.html",
           fetch=True, home=None):
    """Write `out_dir/index.html` for a build: the template with the derived data inlined.

    `artifact`: images are files next to the page — img/lg/<slug>.jpg (672 px, downloaded
    once and reused) and one thumbnail sprite, img/thumbs.jpg. `pages`: each card carries its Scryfall URL and the
    page hot-links it (small = `normal`, large = `large`). Returns a summary dict."""
    if target not in TARGETS:
        raise BuildError(f"unknown target {target!r} — use one of {', '.join(TARGETS)}")
    b = load_build(slug)
    data = data or derive(b, tempo=tempo)
    meta = data["meta"]
    meta["slug"], meta["target"] = slug, target
    meta["img"] = "remote" if target == "pages" else "local"
    if home:
        meta["home"] = home              # the page's link back (the dashboard, on Pages)
    cmds = {k: v.get("cmd") for k, v in meta["live"].items() if v.get("cmd")}
    urls = image_urls(slug, [c["n"] for c in data["cards"]] + list(cmds.values()),
                      fetch=fetch and (images or target == "pages"))
    backs = back_image_urls(slug, [c["n"] for c in data["cards"]],
                            fetch=fetch and (images or target == "pages"),
                            two_faced=[c["n"] for c in data["cards"] if " // " in (c.get("t") or "")])
    all_urls = dict(urls)
    ship = None
    if target == "artifact" and images:
        ship = image_budget(data, b, urls, backs, cmds)
        if len(ship) < len(urls):
            urls = {n: u for n, u in urls.items() if n in ship}
            backs = {n: u for n, u in backs.items() if n in ship}
            for c in data["cards"]:
                if c["n"] not in ship:
                    c["nl"] = 1         # no large image shipped: the page shows text only
    arts = printing_arts(slug, [c["n"] for c in data["cards"] if ship is None or c["n"] in ship],
                         fetch=fetch)
    if ship is not None:
        room = ART_SHEET_RESERVE * ART_PER_SHEET     # alternate arts are extras: pile first
        pile = {c["n"] for c in data["cards"] if c.get("p") is not None}
        kept = {}
        for n in sorted(arts, key=lambda n: (n not in pile, n)):
            k = sum(1 for p in arts[n] if p.get("art"))
            if k <= room:
                kept[n], room = arts[n], room - k
        arts = kept
    # {deck key: {card key: "SET NUMBER"}} — the printing each deck line names now, so the page can
    # mark the artwork in use and tell an applied choice from a pending one.
    D = _deck()
    stated = {d["key"]: {D._ms_key(n): f"{st.upper()} {cn}" for _q, n, st, cn
                         in D.parse_deck_file(deck_ref(d["id"])["path"])[1] if st and cn} for d in b["decks"]}
    for c in data["cards"]:
        if arts.get(c["n"]):
            c["al"] = arts[c["n"]]          # the Arena artworks to choose from
            c["dp"] = {k: v[nk] for k, v in stated.items() if (nk := D._ms_key(c["n"])) in v}
            # A deck line may name another printing of a listed artwork (the list holds one per
            # illustration): `ds` says which entry that is, so the page shows it as the one in use.
            art = {f'{r["Set Code"]} {r["Collector #"]}'.lower(): r.get("Art") for r in D.card_printings(c["n"])}
            same = {k: e for k, v in c["dp"].items() if art.get(v.lower())
                    for e in (f'{p["set"]} {p["cn"]}' for p in c["al"])
                    if e.lower() != v.lower() and art.get(e.lower()) == art[v.lower()]}
            if same:
                c["ds"] = same
    if target == "pages":
        for c in data["cards"]:
            if urls.get(c["n"]):
                c["im"] = urls[c["n"]]
            if backs.get(c["n"]):
                c["im2"] = backs[c["n"]]        # the back face of a two-faced card
        meta["portraits"] = {k: urls.get(n, "") for k, n in cmds.items()}
    os.makedirs(out_dir, exist_ok=True)
    got = missing = 0
    if target == "artifact" and images:
        for n, u in urls.items():
            base = image_slug(n) + ".jpg"
            try:
                _fetch_image(u.replace("/normal/", "/large/"), os.path.join(out_dir, "img", "lg", base), LARGE)
                got += 1
            except Exception as e:
                missing += 1
                print(f"builder: image for {n} not fetched ({e})", file=sys.stderr)
        for c in data["cards"]:
            u = backs.get(c["n"])
            if not u:
                continue
            try:
                _fetch_image(u.replace("/normal/", "/large/"),
                             os.path.join(out_dir, "img", "lg", image_slug(c["n"]) + "--back.jpg"), LARGE)
                c["b2"] = 1                     # img/lg/<id>--back.jpg is on disk
            except Exception as e:
                print(f"builder: back face for {c['n']} not fetched ({e})", file=sys.stderr)
    if target == "artifact":
        meta["sprite"] = _sprite(out_dir, [image_slug(n) for n in urls]) if images else None
        meta["arts"] = _art_sprites(out_dir, arts) if images and arts else None
    if target == "artifact" and images:
        write_manifest(out_dir, data, urls)
    import html as _html
    title = meta.get("title") or slug
    blob = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    page = open(TEMPLATE, encoding="utf-8").read()
    page = page.replace("__TITLE__", _html.escape(title), 1).replace("__DATA__", blob, 1)
    if target == "pages":
        page = ('<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n'
                '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
                + page + "\n</html>\n")
    out = os.path.join(out_dir, page_name)
    atomic_write(out, lambda fh: fh.write(page), backup=False)
    return {"page": out, "cards": len(data["cards"]), "images": len(urls),
            "fetched": got, "image_errors": missing,
            "no_image": sorted(set(c["n"] for c in data["cards"]) - set(all_urls)),
            "over_budget": sorted(set(all_urls) - set(urls))}


# ---------------------------------------------------------------- swap board
# A pairs-only page (2026-11-17): each candidate beside the ONE deck card it would replace,
# read side by side, instead of whole decklists. `builds/<slug>/swaps.json` stores the pairs
# and their reasons; card text, cost, type and owned counts are derived at render, as on the
# full board. The page keeps picks in the artifact's `swaps` collection (doc id = pair id).
SWAPS_TEMPLATE = os.path.join(REPO_ROOT, "scripts", "builder_swaps_template.html")


def swaps_path(slug):
    return os.path.join(os.path.dirname(build_path(slug)), "swaps.json")


SWAP_ALT_CUTS = 5          # the deck's weakest-fit cards offered as other cuts per pair
_DELTA_KEYS = ("interaction", "card_advantage", "protection", "avg_mv", "board_power",
               "early_drops", "central_themes")


def _swap_delta(D, rec, before, cut, add):
    """What one swap does to the deck: {"floor": [before, after], key: [before, after]} for
    the `_DELTA_KEYS` that changed, from the same primitives `swap --package` previews
    with (`_swap_edit_lines` on the raw lines, `deck_quality_vector` on a temp copy)."""
    import tempfile
    with open(rec["path"], encoding="utf-8") as fh:
        lines = fh.read().rstrip("\n").split("\n")
    disp, st, cn = D._printing_of(add)
    lines = D._swap_edit_lines(lines, cut, disp, (st, cn))
    fd, tmp = tempfile.mkstemp(suffix=".txt")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write("\n".join(lines) + "\n")
        after = D.deck_quality_vector({"id": rec["id"], "path": tmp, "name": rec.get("name")})
    finally:
        os.remove(tmp)
    out = {"floor": [D.tier_band(before), D.tier_band(after)]}
    for k in _DELTA_KEYS:
        if before.get(k) != after.get(k):
            out[k] = [before.get(k), after.get(k)]
    return out


def swap_board_data(slug):
    """The swap page's data: {title, intro, decks, cards, swaps}. Raises BuildError for a
    pair naming a card the deck does not run (the cut) or one with no pool row.

    Each pair also carries `alts` (the deck's `SWAP_ALT_CUTS` weakest-fit cards from
    `rank_cut_candidates`, the ranking `deck.py cuts` prints, minus the pair's own cut and
    add) and `delta` ({cut: what the swap does to the deck}) for its cut and every alt, so
    the page can offer another cut and show each choice's effect without running anything."""
    import deck as D
    try:
        spec = json.load(open(swaps_path(slug), encoding="utf-8"))
    except OSError:
        raise BuildError(f"no {os.path.relpath(swaps_path(slug), REPO_ROOT)}")
    # The shared, front-face-aliased loaders (G-63): keys are LOWERCASED names.
    pool, mana = D.load_card_data(), D.load_mana()
    rar = D.load_rarities()
    printing = _printings()
    _, _, byq = D.load_collection()
    decks, cards, problems, ranked, before = {}, {}, [], {}, {}
    found_decks = {}

    def find_deck(d):
        """One roster scan per deck id, not one per pair (a scan reads every deck file)."""
        if d not in found_decks:
            found_decks[d] = D.find_deck(d)
        return found_decks[d]

    def card_row(n, tag):
        if n in cards:
            return True
        r = pool.get(n.lower())
        if not r:
            problems.append(f"{tag}: {n} has no card data")
            return False
        have, found = D.owned(byq, n)
        cards[n] = {"n": r.get("name") or n, "c": (mana.get(n.lower()) or ("", 0))[0],
                    "t": r.get("type", ""), "o": r.get("text", ""),
                    "own": have if found else 0, "id": image_slug(n),
                    "r": (rar.get(n.lower()) or rar.get(n.split(" // ")[0].lower()) or "")[:1],
                    # the printing an "I own this" mark names in its /ingest line
                    "pr": printing.get(n.lower()) or printing.get(n.split(" // ")[0].lower()) or ""}
        return True

    swaps = []
    for sw in spec["swaps"]:
        sw = dict(sw)
        rec = find_deck(sw["deck"])
        if not rec:
            problems.append(f"{sw['id']}: no deck {sw['deck']}")
            continue
        meta, lines = D.parse_deck_file(rec["path"])
        decks.setdefault(sw["deck"], {"name": meta.get("name") or rec["name"]})
        if sw["cut"] not in {n for _q, n, _s, _c in lines}:
            problems.append(f"{sw['id']}: deck {sw['deck']} does not run {sw['cut']}")
            continue
        if not (card_row(sw["add"], sw["id"]) and card_row(sw["cut"], sw["id"])):
            continue
        if sw["deck"] not in ranked:
            ranked[sw["deck"]] = [row[1] for row in D.rank_cut_candidates(rec)[0]]
            before[sw["deck"]] = D.deck_quality_vector(rec)
        skip = {sw["cut"], sw["add"]}
        sw["alts"] = []
        for n in ranked[sw["deck"]]:
            if len(sw["alts"]) >= SWAP_ALT_CUTS:
                break
            if n not in skip and card_row(n, sw["id"]):
                sw["alts"].append(n)
        sw["delta"] = {c: _swap_delta(D, rec, before[sw["deck"]], c, sw["add"])
                       for c in [sw["cut"], *sw["alts"]]}
        swaps.append(sw)
    # An optional ranked CRAFT ORDER (2026-11-20, the Brawl craft triage): the unowned cards
    # worth crafting, best first, each with the decks it serves, the reason, and the owned
    # stand-ins that exist (the pairs below hold the stand-ins as swaps). Cards are derived like
    # the pairs' cards; a deck id that does not resolve is a problem, as for a pair.
    crafts = []
    for i, cr in enumerate(spec.get("crafts") or []):
        cr = dict(cr)
        tag = f"crafts[{i}]"
        if not card_row(cr["card"], tag):
            continue
        for d in cr.get("decks") or []:
            rec = find_deck(d)
            if not rec:
                problems.append(f"{tag}: no deck {d}")
                continue
            if d not in decks:
                meta, _l = D.parse_deck_file(rec["path"])
                decks[d] = {"name": meta.get("name") or rec["name"]}
        cr["fallbacks"] = [f for f in (cr.get("fallbacks") or []) if card_row(f, tag)]
        crafts.append(cr)
    if problems:
        raise BuildError("swaps.json: " + "; ".join(problems))
    order = sorted(decks, key=lambda d: (int(re.match(r"\d+", d).group()) if re.match(r"\d+", d) else 9999, d))
    return {"title": spec.get("title") or slug, "intro": spec.get("intro", ""),
            "decks": {d: decks[d] for d in order}, "cards": cards, "swaps": swaps,
            "crafts": crafts}


def render_swaps(slug, out_dir, images=True, fetch=True):
    """Write the swap page to `out_dir/index.html`, its card images to `out_dir/img/`.
    Returns {"page", "swaps", "cards", "images"}."""
    data = swap_board_data(slug)
    os.makedirs(out_dir, exist_ok=True)
    got = 0
    if images:
        urls = image_urls(slug, list(data["cards"]), fetch=fetch)
        for n, c in data["cards"].items():
            u = urls.get(n)
            if not u:
                continue
            # One LARGE image per card serves both the thumbnail and the full-size view.
            rel = f"img/lg/{c['id']}.jpg"
            try:
                _fetch_image(u.replace("/normal/", "/large/"), os.path.join(out_dir, rel), LARGE)
                c["img"] = rel
                got += 1
            except Exception as e:
                print(f"builder: image for {n} not fetched ({e})", file=sys.stderr)
    import html as _html
    blob = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    page = open(SWAPS_TEMPLATE, encoding="utf-8").read()
    page = page.replace("__TITLE__", _html.escape(data["title"]), 1).replace("__DATA__", blob, 1)
    out = os.path.join(out_dir, "index.html")
    atomic_write(out, lambda fh: fh.write(page), backup=False)
    return {"page": out, "swaps": len(data["swaps"]), "cards": len(data["cards"]), "images": got}


# ---------------------------------------------------------------- Pages site
# ---------------------------------------------------------------- publish plan
# A claude.ai board is a page plus image files (img/lg/*.jpg, img/thumbs.jpg, img/arts-*.jpg).
# Republishing index.html alone left new cards with no picture and the thumbnail sprite out of
# step with the page's sprite map (found 2026-11-04: 16 new cards had no image, and the sprite
# on the board was the previous layout). `publish_plan` lists exactly what changed since the
# last publish, recorded in <out>/.published.json, so each republish sends those files.
PUBLISHED = ".published.json"


def _file_sig(path):
    with open(path, "rb") as fh:
        return f"{os.path.getsize(path)}:{hashlib.sha1(fh.read()).hexdigest()[:16]}"


_SITE_FILE = re.compile(r"^(index\.html|img/thumbs\.jpg|img/arts-\d+\.jpg|img/lg/[^/]+\.jpg)$")


# The board's own file list, written by every artifact render that ships images. The image
# folder is a CACHE — a card that left the pile keeps its img/lg file on disk — so without
# this list a republish could not tell "no longer used" from "still on the board", and the
# stale files kept their slots in the version (2026-11-05: five such images took the board
# to the 512-entry refusal). `site_files` reads only what the manifest names when it exists.
MANIFEST = ".manifest.json"
# A claude.ai artifact version holds at most 511 files, the page included; one publish
# sends at most 255, so a larger change goes up in several publishes to the same url.
ARTIFACT_FILE_CAP = 511
PUBLISH_BATCH = 255
CAP_WARN = 0.95


def prunable_cards(data):
    """Pile cards settled OUT of every deck: run by no deck and graded ✗ in each. They
    are the cards that can leave the pile (and the board) without losing a live question —
    the pruning rule when a board nears ARTIFACT_FILE_CAP. Deck-list cards (pile None)
    are never prunable: the page shows them because a deck runs them."""
    keys = [d["key"] for d in data["meta"]["decks"]]
    out = []
    for c in data["cards"]:
        if c.get("p") is None or any(c.get("i" + k) for k in keys):
            continue
        vd = c.get("vd") or {}
        if keys and all(vd.get(k) == "✗" for k in keys):
            out.append(c["n"])
    return sorted(out)


def write_manifest(out_dir, data, urls):
    """Record the files this render's page uses: index.html, the sprites, each card's
    large image and its back face where one was shipped (`b2`)."""
    meta = data["meta"]
    files = {"index.html"}
    if meta.get("sprite"):
        files.add(meta["sprite"]["src"])
    files.update((meta.get("arts") or {}).get("sheets") or [])
    for n in urls:
        rel = f"img/lg/{image_slug(n)}.jpg"
        if os.path.exists(os.path.join(out_dir, rel)):
            files.add(rel)
    for c in data["cards"]:
        if c.get("b2"):
            files.add(f"img/lg/{image_slug(c['n'])}--back.jpg")
    with open(os.path.join(out_dir, MANIFEST), "w", encoding="utf-8") as fh:
        json.dump({"files": sorted(files), "prunable": prunable_cards(data)}, fh, indent=0)


def read_manifest(out_dir):
    try:
        with open(os.path.join(out_dir, MANIFEST), encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return None


def site_files(out_dir):
    """{published path: signature} for the files the board uses. With a render manifest,
    exactly the files it names (that exist); without one (an older render), every file
    matching the board's layout — leftovers of an older layout are ignored either way."""
    man = read_manifest(out_dir)
    if man is not None:
        out = {}
        for rel in man.get("files", []):
            full = os.path.join(out_dir, rel)
            if os.path.exists(full):
                out[rel] = _file_sig(full)
        return out
    out = {}
    for root, _dirs, files in os.walk(out_dir):
        for fn in files:
            full = os.path.join(root, fn)
            rel = os.path.relpath(full, out_dir).replace(os.sep, "/")
            if _SITE_FILE.match(rel):
                out[rel] = _file_sig(full)
    return out


def board_capacity(out_dir):
    """(files on the board, cap, prunable card names) for a rendered board."""
    man = read_manifest(out_dir) or {}
    return len(site_files(out_dir)), ARTIFACT_FILE_CAP, list(man.get("prunable", []))


# The files the PAGE indexes by position: the thumbnail sprite and the art sheets. The page
# carries a cell map for exactly the sheets it was rendered with, so recording either side as
# published without the other leaves the board drawing one render's cells from another
# render's sheet (2026-11, the Zuko board: wrong thumbnails after index.html went up alone).
_PAGE_TIED = re.compile(r"^(index\.html|img/thumbs\.jpg|img/arts-\d+\.jpg)$")


def tied_group(changed):
    """The changed files that must be published (and marked) together: the page and the
    sprite sheets it indexes. Empty when at most one of them changed."""
    g = [p for p in changed if _PAGE_TIED.match(p)]
    return g if len(g) > 1 else []


def publish_plan(out_dir, mark=False, only=None):
    """(changed, removed): paths to send and paths to drop since the last recorded publish.

    `mark` records files as published; run it after the publish succeeds. With `only` (a list
    of published paths) it records just those — a partial upload, previously a hand edit of
    .published.json (2026-11-28, done once with the wrong hash format). `only` is refused
    when it names a path the render does not hold, or splits the page from a changed sprite
    sheet (`tied_group`). A removed path in `only` records its removal."""
    now = site_files(out_dir)
    rec = os.path.join(out_dir, PUBLISHED)
    before = {}
    if os.path.exists(rec):
        with open(rec, encoding="utf-8") as fh:
            before = json.load(fh)
    changed = sorted(p for p, s in now.items() if before.get(p) != s)
    removed = sorted(p for p in before if p not in now)
    if mark:
        if only:
            only = list(dict.fromkeys(only))
            unknown = [p for p in only if p not in now and p not in removed]
            if unknown:
                raise ValueError("not a file of this render (or a recorded removal): " + "; ".join(unknown))
            group = tied_group(changed)
            if group and set(group) & set(only) and not set(group) <= set(only):
                missing = [p for p in group if p not in only]
                raise ValueError("the page and the sprite sheets it indexes go together — also mark: "
                                 + "; ".join(missing))
            rec_now = dict(before)
            for p in only:
                if p in now:
                    rec_now[p] = now[p]
                else:
                    rec_now.pop(p, None)
        else:
            rec_now = now
        with open(rec, "w", encoding="utf-8") as fh:
            json.dump(rec_now, fh, indent=0, sort_keys=True)
    return changed, removed


def publish_batches(changed, size=25):
    """The send list in publishes of at most `size` files (never above PUBLISH_BATCH), the
    page and its tied sheets first and together, so batch 1 carries the new page."""
    size = max(1, min(int(size), PUBLISH_BATCH))
    group = tied_group(changed) or [p for p in changed if _PAGE_TIED.match(p)]
    rest = [p for p in changed if p not in group]
    out, first = [], list(group)
    while rest and len(first) < size:
        first.append(rest.pop(0))
    if first:
        out.append(first)
    while rest:
        out.append(rest[:size])
        rest = rest[size:]
    return out


def _offline():
    """No network during a site build: the Pages job runs offline (like build_dashboard's
    `_no_network`), so deck.py's live-Scryfall fallbacks are neutralised and image URLs
    come from each build's committed images.json cache only."""
    D = _deck()
    D.fetch_missing_mana = lambda names, mana: mana
    D.fetch_missing_rarities = lambda names, rar: rar


PICKER = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Deck Builder</title>
<script>(function(){ try{ var p=JSON.parse(localStorage.getItem("mtga-prefs")||"{}")||{}; if(p.theme==="light"||p.theme==="dark") document.documentElement.setAttribute("data-theme",p.theme); }catch(e){} })();</script>
<style>
:root{ --bg:#f2f3f1; --panel:#ffffff; --ink:#161a18; --muted:#5b6660; --line:#dce1dd; --accent:#0e6b62; --brass:#8f7034; color-scheme: light; }
@media (prefers-color-scheme: dark){ :root:not([data-theme="light"]){ --bg:#0e1211; --panel:#151b19; --ink:#e5eae7; --muted:#93a099; --line:#26302c; --accent:#45bcae; --brass:#c8a35a; color-scheme: dark; } }
:root[data-theme="dark"]{ --bg:#0e1211; --panel:#151b19; --ink:#e5eae7; --muted:#93a099; --line:#26302c; --accent:#45bcae; --brass:#c8a35a; color-scheme: dark; }
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.5 system-ui,-apple-system,"Segoe UI",sans-serif}
main{max-width:860px;margin:0 auto;padding:24px 16px 48px}
h1{font:400 1.9rem/1.2 Georgia,serif;letter-spacing:.04em;margin:0 0 4px}
p.sub{color:var(--muted);margin:0 0 18px}
a{color:var(--accent)} a:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
ul{list-style:none;padding:0;margin:0;display:grid;gap:10px}
li{background:var(--panel);border:1px solid var(--line);border-top:2px solid var(--brass);border-radius:6px;padding:12px 14px}
li a.t{font:600 1.1rem/1.3 Georgia,serif;text-decoration:none}
li .m{color:var(--muted);font-size:.9rem;margin-top:2px}
.empty{color:var(--muted);font-style:italic}
details{margin-top:22px} summary{cursor:pointer;color:var(--muted);margin-bottom:10px}
summary:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
</style>
</head>
<body>
<main>
<p><a href="__HOME__">← Dashboard</a></p>
<h1>Deck Builder</h1>
<p class="sub">Each project is a pile of candidate cards beside the decks it is for. Picks and notes stay in this browser; copy them out from <b>Your picks</b> and paste them to Claude.</p>
__LIST__
</main>
</body>
</html>
"""


def site(out_dir, tempo=True, home="index.html"):
    """Render every build for GitHub Pages: `<out>/builds/<slug>.html` (self-contained, data
    inline, images hot-linked from Scryfall), `<out>/builds/index.json` (the project list)
    and `<out>/builder.html` (the picker). Offline. A build that fails to render is left
    out of the index and reported; returns (projects, failures)."""
    import html as _html
    _offline()
    projects, failures = [], []
    bdir = os.path.join(out_dir, "builds")
    for slug in all_builds():
        try:
            b = load_build(slug)
            r = render(slug, "pages", bdir, tempo=tempo, page_name=f"{slug}.html", fetch=False,
                       home="../" + home)
            projects.append({"slug": slug, "title": b.get("title") or slug,
                             "decks": [{"id": d["id"], "label": d.get("label") or d["id"]} for d in b["decks"]],
                             "cards": len(b["cards"]), "reasons": len(b.get("reasons", {})),
                             "page": f"builds/{slug}.html", "no_image": len(r["no_image"]),
                             "closed": is_closed(b),
                             "refreshed": datetime.date.today().isoformat()})
        except Exception as e:  # one bad project must not take the others down
            failures.append(f"{slug}: {type(e).__name__}: {e}")
    os.makedirs(bdir, exist_ok=True)
    atomic_write(os.path.join(bdir, "index.json"),
                 lambda fh: fh.write(json.dumps({"projects": projects}, indent=1) + "\n"), backup=False)
    def cards(ps):
        return "".join(
            f'<li><a class="t" href="{_html.escape(p["page"])}">{_html.escape(p["title"])}</a>'
            f'<div class="m">{" · ".join(_html.escape(d["label"]) + " (deck " + _html.escape(d["id"]) + ")" for d in p["decks"])}'
            f' · {p["cards"]} cards · {p["reasons"]} reasons</div></li>' for p in ps)
    live, done = [p for p in projects if not p["closed"]], [p for p in projects if p["closed"]]
    listing = f"<ul>{cards(live)}</ul>" if live else '<p class="empty">No open builder projects.</p>'
    if done:
        listing += f"<details><summary>Closed projects ({len(done)})</summary><ul>{cards(done)}</ul></details>"
    page = PICKER.replace("__HOME__", _html.escape(home)).replace("__LIST__", listing)
    atomic_write(os.path.join(out_dir, "builder.html"), lambda fh: fh.write(page), backup=False)
    return projects, failures


def summaries():
    """Light per-project facts for the dashboard (no derivation): title, decks, counts.
    OPEN boards only: a closed one is history, and the picker page still lists it."""
    out = []
    for slug in all_builds():
        b = load_build(slug)
        if is_closed(b):
            continue
        out.append({"slug": slug, "title": b.get("title") or slug,
                    "decks": [{"id": d["id"], "label": d.get("label") or d["id"]} for d in b["decks"]],
                    "cards": len(b["cards"]), "reasons": len(b.get("reasons", {})),
                    "page": f"builds/{slug}.html"})
    return out


# ---------------------------------------------------------------- CLI
def _read_names(args):
    names = list(args.names or [])
    if getattr(args, "file", None):
        fh = sys.stdin if args.file == "-" else open(args.file, encoding="utf-8")
        for line in fh:
            line = re.sub(r"^\s*\d+x?\s+", "", line.strip())
            line = re.sub(r"\s+\([A-Z0-9]{2,6}\)\s*\S*\s*$", "", line).strip()
            if line and not re.fullmatch(r"(?i)deck|commander|sideboard|companion", line):
                names.append(line)
    return names


def main(argv=None):
    ap = argparse.ArgumentParser(prog="builder.py", description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("new", help="start a build for one or more decks")
    p.add_argument("slug"); p.add_argument("--decks", nargs="+", default=[])
    p.add_argument("--keys", nargs="+", help="short key per deck (default: commander initial)")
    p.add_argument("--title")
    p.add_argument("--seed", action="store_true",
                   help="start on a placeholder deck (builds/<slug>/seed.txt) — a pile-first board")
    p.add_argument("--format", help="with --seed: the seed deck's #: format:")
    p.add_argument("--colors", help="with --seed: the seed deck's #: colors: (e.g. WUB)")
    p.add_argument("--commander", help="with --seed: the commander, written as the seed's one card")
    p.add_argument("--seed-key", default=None, help="with --seed: the seed deck's key (default S)")
    p.add_argument("--seed-label", default=None, help="with --seed: its label (default: commander's first name)")
    p = sub.add_parser("attach", help="replace a seed deck with the real (drafted) deck")
    p.add_argument("slug"); p.add_argument("key"); p.add_argument("id"); p.add_argument("--label")
    p = sub.add_parser("add", help="add cards by name (refuses names not on Arena)")
    p.add_argument("slug"); p.add_argument("names", nargs="*")
    p.add_argument("--file", help="a file of names, one per line (Arena export lines work); - for stdin")
    p.add_argument("--pile"); p.add_argument("--src", default="added")
    p = sub.add_parser("add-deck", help="add a deck (and its pile) to an existing build")
    p.add_argument("slug"); p.add_argument("id"); p.add_argument("--key"); p.add_argument("--label")
    p = sub.add_parser("place", help="move a card to a pile")
    p.add_argument("slug"); p.add_argument("card"); p.add_argument("pile")
    p = sub.add_parser("reason", help="record why a card is or is not in a deck")
    p.add_argument("slug"); p.add_argument("card"); p.add_argument("--text", required=True)
    p.add_argument("--group", default="")
    p.add_argument("--add", action="store_true",
                   help="add the card to the build first when it is not on it yet")
    p.add_argument("--pile", default=None, help="with --add: the pile the new card goes on")
    p = sub.add_parser("hidden", help="record a role the card plays that the classifier does not count")
    p.add_argument("slug"); p.add_argument("card")
    p.add_argument("--role", required=True, choices=["interaction", "card-advantage"])
    p.add_argument("--remove", action="store_true")
    p = sub.add_parser("verdict", help="record a card's verdict for one deck (★★★ ★★ ★ ◇ △ ✗), or many with --file")
    p.add_argument("slug"); p.add_argument("card", nargs="?"); p.add_argument("deck", nargs="?")
    p.add_argument("mark", nargs="?", help="★★★ ★★ ★ ◇ △ ✗ (or 3 2 1 s m x); - clears it")
    p.add_argument("--file", help="lines of card<TAB>deck<TAB>mark; - for stdin")
    p.add_argument("--pre", action="store_true",
                   help="graded before the deck existed in its current form (an import): shown as pre-draft")
    p = sub.add_parser("close", help="mark a finished board closed (off the dashboard list, skipped by the roster sweep); --reopen undoes")
    p.add_argument("slug")
    p.add_argument("--reopen", action="store_true")
    p = sub.add_parser("check", help="stale reasons, unresolved names, unplaced cards")
    p.add_argument("slug"); p.add_argument("--strict", action="store_true",
                                           help="exit 1 when anything is stale or unresolved")
    p = sub.add_parser("picks", help="turn the board's copied picks into swap --package lines")
    p.add_argument("slug"); p.add_argument("file", nargs="?", default="-")
    p = sub.add_parser("apply", help="apply the board's picks to the deck files (dry run unless --apply)")
    p.add_argument("slug"); p.add_argument("file", nargs="?",
                                           help="a Copy as text block (- for stdin); omit with --db")
    p.add_argument("--db", help="a dump of the board's database (the folder ArtifactData writes with out_dir)")
    p.add_argument("--apply", action="store_true", help="write the edits (default: print the plan)")
    p.add_argument("--retire-bench", action="store_true",
                   help="also remove this build's #~ bench lines whose card is no longer benched on the board")
    p.add_argument("--cleanup", help="with --db: where to write the board cleanup file (default: <dump>/cleanup.json)")
    p.add_argument("--hold", action="append", default=[], metavar="CARD",
                   help="leave this card's picks out of the run (repeatable); holding either half of a "
                        "paired swap holds the swap, and its marks stay pending on the board")
    p = sub.add_parser("suggest", help="write the board-database batch for suggested swaps / cuts "
                                       "(both halves of a swap, each naming the other)")
    p.add_argument("slug")
    p.add_argument("--db", required=True, help="a dump of the board's database (to update existing records)")
    p.add_argument("--key", default=None, help="the deck the suggestion is for (needed on a many-deck build)")
    p.add_argument("--swap", default=None, metavar="ADD=CUT", help="one suggested swap")
    p.add_argument("--cut", default=None, help="one lone cut suggestion")
    p.add_argument("--add", dest="add_only", default=None, help="one lone add suggestion")
    p.add_argument("--why-add", default="", help="the reason shown on the add half")
    p.add_argument("--why-cut", default="", help="the reason shown on the cut half")
    p.add_argument("--file", default=None, help="TSV rows: add, cut, why for the add, why for the cut (- for stdin)")
    p.add_argument("--out", default=None, help="where to write the batch (default: <dump>/suggest.json)")
    p = sub.add_parser("derive", help="print the page data (cards + live deck stats) as JSON")
    p.add_argument("slug"); p.add_argument("--out")
    p.add_argument("--no-tempo", action="store_true", help="skip the tapped-land simulation (faster)")
    p = sub.add_parser("render", help="write the page (template + derived data) for pages or a claude.ai artifact")
    p.add_argument("slug"); p.add_argument("--target", choices=TARGETS, required=True)
    p.add_argument("--out", required=True, help="output directory (index.html, and img/ for artifact)")
    p.add_argument("--no-tempo", action="store_true", help="skip the tapped-land simulation (faster)")
    p.add_argument("--no-images", action="store_true", help="artifact: do not download images")
    p = sub.add_parser("swaps", help="write the pairs-only swap page from builds/<slug>/swaps.json")
    p.add_argument("slug"); p.add_argument("--out", required=True, help="output directory (index.html and img/)")
    p.add_argument("--no-images", action="store_true", help="do not download images")
    p = sub.add_parser("publish-plan", help="list a rendered board's files changed since its last publish")
    p.add_argument("out", help="the render's output directory (e.g. .cycle/board)")
    p.add_argument("--mark", nargs="*", metavar="PATH", default=None,
                   help="record files as published (after publishing): alone, every file; with paths, "
                        "only those (the page and its sprite sheets must be marked together)")
    p.add_argument("--batches", type=int, metavar="N", default=None,
                   help="print the send list as publishes of at most N files, each as a JSON array")
    p = sub.add_parser("site", help="render every build for GitHub Pages (offline): builder.html + builds/")
    p.add_argument("--out", required=True, help="the site directory (e.g. _site)")
    p.add_argument("--no-tempo", action="store_true", help="skip the tapped-land simulation (faster)")
    args = ap.parse_args(argv)
    if args.cmd == "site":
        projects, failures = site(args.out, tempo=not args.no_tempo)
        print(f"Wrote {args.out}/builder.html and {len(projects)} project page(s): "
              + ", ".join(p["slug"] for p in projects))
        for p in projects:
            if p["no_image"]:
                print(f"WARN: builder {p['slug']}: {p['no_image']} card(s) have no cached image URL "
                      f"(run `builder.py render {p['slug']} --target pages` online to fill images.json)",
                      file=sys.stderr)
        for f in failures:
            print(f"WARN: builder project failed to render — {f}", file=sys.stderr)
        return 1 if failures else 0
    if args.cmd == "publish-plan":
        try:
            changed, removed = publish_plan(args.out, mark=args.mark is not None, only=args.mark or None)
        except ValueError as e:
            print(f"✗ nothing recorded — {e}", file=sys.stderr)
            return 2
        if args.mark is not None:
            n_rec = len(args.mark) if args.mark else len(site_files(args.out))
            print(f"Recorded {n_rec} file(s) as published.")
            return 0
        n, cap, prunable = board_capacity(args.out)
        print(f"{len(changed)} file(s) to send" + (f", {len(removed)} to remove" if removed else "")
              + f" — the board holds {n} of {cap} file(s):")
        for x in changed:
            print(f"  {x}")
        for x in removed:
            print(f"  remove {x}")
        group = tied_group(changed)
        if group:
            print("ⓘ send and mark together (the page indexes these sheets): " + "; ".join(group))
        if args.batches and changed:
            bs = publish_batches(changed, args.batches)
            for i, b in enumerate(bs, 1):
                print(f"batch {i}/{len(bs)} ({len(b)} file(s)): {json.dumps(b)}")
        if len(changed) > PUBLISH_BATCH:
            print(f"ⓘ more than {PUBLISH_BATCH} files: send them in several publishes to the same url.")
        if n > cap or n >= cap * CAP_WARN:
            over = n > cap
            print(("✗ OVER the artifact's file cap — the publish will be refused. "
                   if over else f"⚠ within {cap - n} file(s) of the artifact's cap. ")
                  + (f"{len(prunable)} pile card(s) are settled out of every deck (no deck runs them, "
                     f"✗ in each) and can leave the pile: " + "; ".join(prunable)
                     if prunable else "No pile card is settled out of every deck to prune."),
                  file=sys.stderr)
            if over:
                return 2
        return 0
    try:
        if args.cmd == "new":
            if not args.seed and any((args.format, args.colors, args.commander, args.seed_key,
                                      args.seed_label)):
                raise BuildError("--format/--colors/--commander/--seed-key/--seed-label need --seed")
            seed = ({"format": args.format, "colors": args.colors, "commander": args.commander,
                     "key": args.seed_key, "label": args.seed_label} if args.seed else None)
            b = new_build(args.slug, args.decks, args.keys, args.title, seed=seed)
            print(f"Created {os.path.relpath(build_path(args.slug), REPO_ROOT)}: "
                  + ", ".join(f"{d['key']}={d['id']}" for d in b["decks"]))
            return 0
        if args.cmd == "swaps":
            # A swap board needs only builds/<slug>/swaps.json — a standalone board (the Brawl
            # craft order, 2026-11-20) has no pile project behind it.
            r = render_swaps(args.slug, args.out, images=not args.no_images)
            print(f"Wrote {os.path.relpath(r['page'], REPO_ROOT)}: {r['swaps']} swaps, {r['cards']} cards, "
                  f"{r['images']} images")
            return 0
        b = load_build(args.slug)
        if args.cmd == "add":
            added, present = add_cards(b, _read_names(args), args.pile, args.src)
            save_build(args.slug, b)
            print(f"Added {len(added)} card(s)" + (f"; already present: {', '.join(present)}" if present else ""))
        elif args.cmd == "attach":
            old, new_id = attach_deck(b, args.slug, args.key, args.id, args.label)
            save_build(args.slug, b)
            print(f"Deck {args.key}: seed {old} → {new_id}. Picks and verdicts on {args.key} now "
                  f"read against {new_id}; re-read each reason (`check` lists them) and re-render.")
        elif args.cmd == "add-deck":
            k = add_deck(b, args.id, args.key, args.label)
            save_build(args.slug, b)
            print(f"Added deck {args.id} as {k} (pile {k})")
        elif args.cmd == "place":
            n = place_card(b, args.card, args.pile)
            save_build(args.slug, b)
            print(f"{n} → {args.pile}")
        elif args.cmd == "reason":
            if args.pile and not args.add:
                raise BuildError("--pile goes with --add (to move a card already on the build, use place)")
            added = add_cards(b, [args.card], args.pile)[0] if args.add else []
            n = set_reason(b, args.card, args.text, args.group)
            save_build(args.slug, b)
            print(f"Reason recorded for {n}" + (f" (added{' to pile ' + args.pile if args.pile else ''})"
                                                 if added else ""))
        elif args.cmd == "suggest":
            rows = list(_read_suggest_rows(args.file)) if args.file else []
            if args.swap:
                if "=" not in args.swap:
                    raise BuildError("--swap takes ADD=CUT")
                a, c = args.swap.split("=", 1)
                rows.append((a, c, args.why_add, args.why_cut))
            if args.cut:
                rows.append(("", args.cut, "", args.why_cut))
            if args.add_only:
                rows.append((args.add_only, "", args.why_add, ""))
            if not rows:
                raise BuildError("nothing to suggest: give --swap, --cut, --add or --file")
            ops = suggest_ops(b, read_db_dump(args.db), rows, args.key, db_versions(args.db),
                              dump=args.db)
            dest = args.out or os.path.join(args.db if os.path.isdir(args.db) else os.path.dirname(args.db),
                                            "suggest.json")
            with open(dest, "w", encoding="utf-8") as fh:
                json.dump(ops, fh, indent=1, ensure_ascii=False)
            print(f"{len(ops)} board write(s) → {dest}. Send them as ONE ArtifactData `batch` on the "
                  "board's url; an `update` touches only `sug`, so it never erases the owner's marks.")
            for op in ops:
                print(f"  {op['op']:6} {op['doc_id']}: "
                      + "; ".join(f"{g['v']}" + (f" ⇄ {g['pair']}" if g.get("pair") else "")
                                  for g in op["data"]["sug"]))
        elif args.cmd == "hidden":
            n = set_hidden(b, args.card, args.role, args.remove)
            save_build(args.slug, b)
            print(f"{n}: hidden roles now {', '.join(b.get('hidden', {}).get(n, [])) or 'none'}")
        elif args.cmd == "verdict":
            if args.file:
                text = sys.stdin.read() if args.file == "-" else open(args.file, encoding="utf-8").read()
                rows = read_verdict_file(text)
            elif args.card and args.deck and args.mark:
                rows = [(args.card, args.deck, args.mark)]
            else:
                raise BuildError("give CARD DECK MARK, or --file")
            idx, hashes = _name_index(), current_hashes(b)
            for card, deck, mark in rows:          # validate everything before writing anything
                norm_verdict(mark) if mark.strip() not in ("-", "") else None
                deck_key_of(b, deck)
                if not _card_entry(b, resolve_name(card, idx)):
                    raise BuildError(f"{card!r} is not in this build; add it first")
            for card, deck, mark in rows:
                set_verdict(b, card, deck, mark, pre=args.pre, _idx=idx, _hashes=hashes)
            save_build(args.slug, b)
            print(f"Recorded {len(rows)} verdict(s)" + (" (pre-draft)" if args.pre else ""))
        elif args.cmd == "close":
            set_status(b, not args.reopen)
            save_build(args.slug, b)
            print(f"{args.slug}: {'reopened' if args.reopen else 'closed — the roster sweep skips it'}")
        elif args.cmd == "check":
            issues = check_build(b)
            if is_closed(b):
                print(f"{args.slug}: CLOSED {b.get('closed_at', '')} — reasons below are history")
            if not issues:
                print(f"{args.slug}: clean ({len(b['cards'])} cards, {len(b['reasons'])} reasons)")
            for sev, msg in issues:
                print(f"  {sev:10} {msg}")
            bad = any(s in ("stale", "unknown", "deck") for s, _ in issues)
            return 1 if (args.strict and bad) else 0
        elif args.cmd == "apply":
            if bool(args.db) == bool(args.file):
                raise BuildError("give the picks one way: --db <dump folder> or a Copy as text file (- for stdin)")
            docs = None
            if args.db:
                docs = read_db_dump(args.db)
                parsed = picks_from_db(b, docs)
            else:
                text = sys.stdin.read() if args.file == "-" else open(args.file, encoding="utf-8").read()
                parsed = parse_picks(text)
            known = {d["id"] for d in b["decks"]}
            for did in parsed["decks"]:
                if did not in known:
                    print(f"# {did}: not a deck of this build — skipped")
            for did in sorted(seed_ids(b) & set(parsed["decks"])):
                print(f"# {did}: a SEED deck — nothing is applied to it; draft the deck, then "
                      f"`builder.py attach {args.slug} <key> <id>` and apply again")
                del parsed["decks"][did]
            if args.hold:
                cards = [n for d in parsed["decks"].values()
                         for n in [x for pr in d["pairs"] for x in pr] + sum((d[k] for k in d if k != "pairs"), [])]
                for n in args.hold:
                    if not any(_hold_match(c, {n.strip().lower()}) for c in cards):
                        print(f"# --hold {n}: no pick names this card — nothing held")
                for did, what in hold_picks(parsed, args.hold):
                    print(f"# {did}: HELD — {what}")
            plans = plan_apply(b, parsed, args.slug, retire_bench=args.retire_bench)
            for line in _plan_lines(plans, parsed, args.slug):
                print(line)
            if not args.apply:
                if docs is not None:
                    n = len(cleanup_ops(docs, [c for pl in plans.values() for c in pl["consume"]]))
                    print(f"\n{n} board record(s) would have their settled marks cleared after --apply.")
                print("\n(dry run — pass --apply to write; each deck file gets a .bak)")
                return 0
            versions = {}
            if docs is not None:
                versions = db_versions(args.db)
                would = cleanup_ops(docs, [c for pl in plans.values() for c in pl["consume"]])
                require_versions([e["id"] for e in would], versions, args.db)
            print()
            log, consumed = execute_apply(b, plans, args.slug)
            for line in log:
                print(line)
            if docs is not None:
                ops = cleanup_ops(docs, consumed)
                for e in ops:
                    if e["id"] in versions:
                        e["if_version"] = versions[e["id"]]
                entry = apply_log_entry(plans, log)
                dest = args.cleanup or os.path.join(args.db if os.path.isdir(args.db) else os.path.dirname(args.db),
                                                    "cleanup.json")
                log_id = "apply-" + (entry.get("at") or "")[:19].replace(":", "").replace("T", "-")
                batches = cleanup_batches(ops, entry, log_id)
                with open(dest, "w", encoding="utf-8") as fh:
                    json.dump({"picks": ops, "log": entry, "batches": batches}, fh, indent=1, ensure_ascii=False)
                print(f"\nBoard cleanup: {len(ops)} record(s) and one log entry → {dest}. Write them to the "
                      f"board now: send each of its {len(batches)} `batches` entry as one ArtifactData `batch` "
                      "(each `update` carries the record's picks, done and any cleared pair key as a delete "
                      "sentinel — a smaller `pair` map clears nothing, since `update` merges nested objects), "
                      "so an applied mark cannot come back as a pending pick.")
            else:
                print("\nThese picks came from copied text: on the page you copied them from, open "
                      "Your picks and press Clear applied marks.")
            for did, pl in plans.items():
                if any(pl[k] for k in ("swaps", "adds", "cuts", "protect", "unprotect", "unprotect_cut",
                                       "bench_add", "bench_retire")):
                    for line in _post_checks(did):
                        print(line)
        elif args.cmd == "picks":
            text = sys.stdin.read() if args.file == "-" else open(args.file, encoding="utf-8").read()
            for line in picks_report(b, text, args.slug):
                print(line)
        elif args.cmd == "render":
            r = render(args.slug, args.target, args.out, tempo=not args.no_tempo,
                       images=not args.no_images)
            shown = os.path.relpath(r["page"], REPO_ROOT)
            print(f"Wrote {r['page'] if shown.startswith('..') else shown}: {r['cards']} cards, "
                  f"{r['images']} image URLs" + (f", {r['fetched']} images on disk" if args.target == "artifact" and not args.no_images else ""))
            if r["no_image"]:
                print(f"  no image found for: {'; '.join(r['no_image'])}")
            if r.get("over_budget"):
                print(f"  {len(r['over_budget'])} deck card(s) shown as text only: the board is at "
                      f"its {ARTIFACT_FILE_CAP}-file cap (pile cards ship first)")
            if r["image_errors"]:
                print(f"  {r['image_errors']} image download(s) failed (see above)")
        elif args.cmd == "derive":
            data = derive(b, tempo=not args.no_tempo)
            s = json.dumps(data, ensure_ascii=False)
            if args.out:
                atomic_write(args.out, lambda fh: fh.write(s), backup=False)
                print(f"Wrote {args.out} ({len(data['cards'])} cards)")
            else:
                print(s)
    except BuildError as e:
        print(f"builder: {e}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
