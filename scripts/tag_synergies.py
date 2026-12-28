#!/usr/bin/env python3
"""Populate the Synergies column with baseline deck-building tags.

Tags are derived heuristically from each card's Type line and Card Text:
  * Tribal / type tags   — creature subtypes and key card types (Equipment,
    Saga, Vehicle, Planeswalker, ...), taken from the type line.
  * Mechanic tags        — counters, graveyard, reanimator, lifegain, card
    draw, sacrifice, tokens, removal, burn, mill, ramp, ETB, tokens like Food/
    Treasure, and evergreen keywords (flying, deathtouch, ...).

These are a starting point, not gospel — they make query.py / the gallery
filters immediately useful, and you can hand-edit any Synergies cell afterward.
By default only BLANK Synergies cells are filled (your own tags are preserved);
pass --force to regenerate every row.

Usage:
    python3 scripts/tag_synergies.py --dry-run     # preview a sample
    python3 scripts/tag_synergies.py               # fill blank Synergies
    python3 scripts/tag_synergies.py --force        # regenerate all rows
"""

import argparse
import csv
import os
import re
import sys

from lib import (DEFAULT_CSV, REPO_ROOT, load_rows, write_rows, csv_schema_error,
                 eprint, REMINDER_RE)

MANA_CSV = os.path.join(REPO_ROOT, "card-mana.csv")

# Keyword -> deck-building themes. Keyword presence comes from Scryfall's
# authoritative per-card `keywords` list (via card-mana.csv), so we don't rely on
# scanning oracle text with a hand-maintained list. Each keyword is tagged
# verbatim AND expanded to the themes it implies, so e.g. Surveil surfaces
# "graveyard" and Convoke surfaces "go-wide".
KEYWORD_THEMES = {
    # Evasion
    "flying": ["evasion"], "menace": ["evasion"], "trample": ["evasion"],
    "fear": ["evasion"], "intimidate": ["evasion"], "shadow": ["evasion"],
    "skulk": ["evasion"], "horsemanship": ["evasion"], "ninjutsu": ["evasion", "tempo"],
    "web-slinging": ["evasion", "tempo"],
    # Combat / resilience
    "first strike": ["combat"], "double strike": ["combat", "aggro"],
    "deathtouch": ["combat", "removal"], "vigilance": ["combat"],
    "reach": ["defense"], "defender": ["defense"], "indestructible": ["resilience"],
    "enrage": ["combat"], "fight": ["removal", "combat"], "valiant": ["combat", "counters"],
    "immune": ["protection"], "wither": ["combat", "counters"],
    # Aggro / tempo
    "haste": ["aggro"], "flash": ["tempo"], "prowess": ["spellslinger", "tempo"],
    "exalted": ["aggro"], "dash": ["aggro"], "riot": ["aggro"], "raid": ["aggro"],
    "battle cry": ["go-wide", "aggro"],
    # Battalion — "whenever this creature and at least two other creatures attack": a
    # go-wide attack payoff, battle cry's shape (2026-11-02, K-01 triage; 2 pool cards).
    "battalion": ["go-wide", "aggro"], "training": ["counters", "aggro"],
    "mobilize": ["go-wide", "aggro"], "alliance": ["aggro", "value"],
    # Speed (Aetherdrift)
    "start your engines!": ["speed"], "max speed": ["speed", "aggro"],
    "mayhem": ["graveyard", "aggro"],
    # Lifegain / drain
    "lifelink": ["lifegain"], "extort": ["lifegain", "drain"],
    # Graveyard / recursion
    "surveil": ["graveyard"], "mill": ["graveyard", "mill"],
    "delve": ["graveyard", "cost-reduction"], "descend": ["graveyard"],
    "fathomless descent": ["graveyard"], "threshold": ["graveyard"],
    "delirium": ["graveyard"], "morbid": ["sacrifice", "aristocrats"],
    "collect evidence": ["graveyard"], "void": ["graveyard", "payoff"],
    "flashback": ["graveyard", "recursion", "spellslinger"],
    "escape": ["graveyard", "recursion"], "disturb": ["graveyard", "recursion"],
    # Harmonize ("cast this from your graveyard for its harmonize cost") is graveyard
    # self-recursion like flashback/escape — deck.py's engine classifier already counts
    # it as a graveyard ENABLER. It was wrongly in FLAVOR_KEYWORDS because the collection
    # holds a single Harmonize card, which made the card-uniqueness test read it as a
    # one-off flavor name (broad-scan follow-on).
    "harmonize": ["graveyard", "recursion"],
    "unearth": ["graveyard", "recursion"], "embalm": ["graveyard", "tokens"],
    "eternalize": ["graveyard", "tokens"], "jump-start": ["graveyard", "spellslinger"],
    "aftermath": ["graveyard", "recursion"], "dredge": ["graveyard", "self-mill"],
    "scavenge": ["graveyard", "counters"], "exploit": ["sacrifice"],
    "blight": ["graveyard", "counters"],
    # Forage is a COST — "exile three cards from your graveyard or sacrifice a Food" —
    # so it consumes exactly two resources and a forage deck is built around both.
    # NOT tagged `sacrifice`: 7 of the 9 forage cards already earn that from their own
    # text, and the two that don't (Traverse Valley, a kicked land fetch; Euru) aren't
    # sacrifice cards — the keyword only means they MAY pay with a Food. Note the
    # graveyard side EMPTIES the yard, which the tag can't express in either direction;
    # that asymmetry is the zone-conflict detector's job (_GY_HATE_* / _GY_NEED_*), not
    # the tag model's, which has always read `graveyard` as "interacts with" and left
    # direction to the reader.
    "forage": ["graveyard", "food"],
    # `renew` (Tarkir: Dragonstorm) is a COST + EFFECT like forage, and maps to the two
    # resources it touches: it is activated FROM YOUR GRAVEYARD (exiling the card) and it
    # puts COUNTERS on a creature — "Renew — {1}{G}, Exile this card from your graveyard:
    # Put a +1/+1 counter on target creature." 14 pool cards, every one on that template,
    # so this is a real mechanic rather than flavor: it sat unindexed and warned on every
    # `check_all` run for several cycles, which is the saturation failure the radar exists
    # to avoid. Deliberately NOT `sacrifice` (nothing is sacrificed) and NOT `recursion`
    # (the card never returns — it is exiled to pay for the counters, so a renew card is a
    # graveyard RESOURCE, not a rebuy).
    "renew": ["graveyard", "counters"],
    # Tokens / go-wide / sacrifice
    "convoke": ["go-wide"], "amass": ["tokens", "go-wide"],
    "populate": ["tokens", "go-wide"], "fabricate": ["tokens", "counters"],
    "afterlife": ["tokens", "sacrifice"], "devour": ["sacrifice", "tokens"],
    "offspring": ["tokens", "go-wide"], "role token": ["tokens", "auras"],
    "manifest": ["tokens"], "manifest dread": ["tokens", "graveyard"],
    "teamwork": ["go-wide", "combat"], "saddle": ["go-wide", "combat"],
    # Counters
    "proliferate": ["counters"], "bolster": ["counters"], "adapt": ["counters"],
    "mentor": ["counters", "aggro"], "outlast": ["counters"], "graft": ["counters"],
    "evolve": ["counters"], "modular": ["counters", "artifacts"],
    "endure": ["counters", "tokens"], "power-up": ["counters", "payoff"],
    # Backup puts +1/+1 counters on a creature as it enters. The counters are named only in
    # its reminder text, which 1 of its 21 cards (Doomskar Warrior) prints without.
    "backup": ["counters"],
    # Artifacts / cost
    "affinity": ["artifacts", "cost-reduction"], "improvise": ["artifacts", "ramp"],
    "station": ["counters", "artifacts"], "prototype": ["artifacts"],
    "craft": ["artifacts", "graveyard"], "reconfigure": ["equipment"],
    # Constellation — "whenever an enchantment you control enters": an enchantments payoff
    # (the theme `_ENCHANTMENT_MATTERS_RE` defines; 2026-11-02, K-01 triage).
    "constellation": ["enchantments", "payoff"],
    # Seek — put a random matching card from your library into your hand. The role
    # classifier already reads it as card advantage (K-12, 2026-10-25); this is the tag
    # side of the same fact, so the two agree (K-09). 54 pool cards.
    "seek": ["card draw"],
    # Card advantage / selection
    "cycling": ["card draw"], "learn": ["card draw"], "channel": ["card advantage"],
    "investigate": ["tokens", "card draw"], "scry": ["selection"],
    "connive": ["card draw", "counters", "graveyard"], "discover": ["value", "spellslinger"],
    "landcycling": ["card draw", "lands"], "typecycling": ["card draw"],
    "basic landcycling": ["card draw", "lands"], "plainscycling": ["card draw", "lands"],
    "islandcycling": ["card draw", "lands"], "swampcycling": ["card draw", "lands"],
    "mountaincycling": ["card draw", "lands"], "forestcycling": ["card draw", "lands"],
    "behold": ["dragons"], "explore": ["counters", "selection"],
    # Protection
    "ward": ["protection"], "hexproof": ["protection"], "shroud": ["protection"],
    "protection": ["protection"], "changeling": ["tribal"],
    # Ramp / lands / spellslinger / modal
    # `ramp` dropped from landfall and convoke (BS8-31): a landfall card is a PAYOFF and
    # convoke a DISCOUNT — together 196 of the `ramp` tag's 477 cards were neither.
    "landfall": ["lands"], "domain": ["lands"], "converge": ["multicolor"],
    "cascade": ["value", "spellslinger"], "storm": ["spellslinger"],
    "replicate": ["spellslinger"], "buyback": ["spellslinger", "recursion"],
    "overload": ["spellslinger"], "flurry": ["spellslinger"], "prepared": ["spellslinger", "tempo"],
    "repartee": ["spellslinger"], "magecraft": ["spellslinger"],
    # Alternative / additional cost & tempo
    "warp": ["tempo", "cost-reduction"], "sneak": ["tempo", "cost-reduction"],
    "plot": ["tempo", "cost-reduction"], "evoke": ["value", "sacrifice"],
    # Impending (Duskmourn): cast for a cheaper impending cost, enters with time
    # counters and isn't a creature until the last is removed — a discounted early
    # drop with a delay, like warp/sneak/plot.
    "impending": ["tempo", "cost-reduction"],
    "kicker": ["value"], "multikicker": ["value"], "bargain": ["sacrifice", "value"],
    "gift": ["value"], "spree": ["value"], "disguise": ["tempo"], "boast": ["payoff"],
    "exhaust": ["payoff"], "suspect": ["aristocrats"], "gates": ["lands"],
    # Universe-of-Beyond flavor mechanics
    "waterbend": ["bending"], "earthbend": ["bending"], "airbend": ["bending"],
    "firebending": ["bending"],
    # Vehicles / equipment
    "crew": ["vehicles"], "equip": ["equipment"],
    # ── The Universe-Beyond mechanics K-01 carried as "acknowledged but unindexed",
    # triaged PER KEYWORD (never in bulk — that rule exists because `renew` and
    # `triple` came out opposite). Each is a recurring template across 5–17 pool
    # cards, and each maps to the RESOURCE it turns on, per K-02. The measured
    # delta is recorded because it is the only way to see what a mapping buys: most
    # of these cards quote reminder text the TEXT rules already read, so the map
    # earns its keep on the tail that states the keyword BARE.
    #
    # Vivid — "X = the number of colors among permanents you control". The same
    # family as `converge` (colors of mana SPENT), hence the same theme. 17/17 gain
    # both tags: nothing in the text rules reads a colour COUNT, which is why K-04's
    # two best fixers (Bloom Tender keys off Vivid) read as non-fixers for so long.
    "vivid": ["multicolor", "payoff"],
    # Job select — "When this Equipment enters, create a 1/1 Hero token, then attach
    # this to it." Both halves are literal. Only 2 of 16 gain anything: the other 14
    # print the reminder text, which the tokens rule already reads. The two that
    # don't (Ninja's Blades, Summoner's Grimoire) state it bare — exactly K-02's
    # invisible tail.
    "job select": ["equipment", "tokens"],
    # Opus — "Whenever you cast an instant or sorcery spell … if five or more mana
    # was spent". A spellslinger PAYOFF that additionally rewards expensive spells.
    # All 11 already read as spellslinger from text; the mapping's contribution is
    # `payoff`, which is what distinguishes them from the cheap spells they want.
    "opus": ["spellslinger", "payoff"],
    # Increment — "Whenever you cast a spell, if the mana spent is greater than this
    # creature's power or toughness, put a +1/+1 counter on it." 10/10 gain
    # spellslinger; Scalar Scholar states Increment bare and gains `counters` too.
    "increment": ["counters", "spellslinger"],
    # Infusion — "if you gained life this turn". A lifegain payoff, the lifegain
    # analogue of `morbid`. 13/13 gain `payoff`, 5 gain `lifegain`.
    "infusion": ["lifegain", "payoff"],
    # Recruit (HOB) — "Draw a card, then discard a card. If you discarded a nonland
    # card, create a 1/1 white Human Soldier creature token." 10 cards, all genuinely
    # carrying the mechanic (no `Jump`-style name artifact, K-01).
    #
    # THE MAPPING GAINS NOTHING TODAY — 10/10 already carry `tokens`, because every one
    # prints the reminder and the tokens rule reads "create … token" straight out of it.
    # That is K-02's exact situation, and the reason to index it anyway: the map exists
    # for the card that states the keyword BARE, and that tail is invisible until a set
    # prints one. Recorded here so the zero is read as expected, not as a broken mapping.
    #
    # THREE THEMES WERE CONSIDERED AND REJECTED, each for a rule this file already states:
    #   `card advantage` — a loot is card-NEUTRAL (K-14's `_LOOT_RE` excludes rummaging
    #      from the role for the same reason). It would have gained 10/10, which is what
    #      makes it tempting and wrong.
    #   `discard` — that theme means HAND ATTACK ("target player discards"), the opposite
    #      card. Tagging a self-loot with it is K-05's drain-vs-pay-life inversion.
    #   `selection` — operationally "look at the top" to 936 cards. A loot filters your
    #      draw, but widening an idf theme to a second mechanic destroys the specificity
    #      that makes it useful (K-06, where `heist` was nearly folded into `theft`).
    # `graveyard` is the near miss: recruit COSTS a discard, and K-02 says a keyword maps
    # to what it costs. Left out because ONE card to the yard does not make ten white
    # token-makers graveyard cards, and it would have gained 9/10 — a big silent re-route.
    "recruit": ["tokens"],
    # Storied (HOB) — "If you control three or more artifacts, legendaries, and/or Sagas,
    # you have an enduring story for the rest of the game." 9 cards, all Dwarf legends.
    # Unlike recruit this mapping is the ONLY thing that reaches them: the reminder holds
    # no rule-triggering words, so 9/9 gain both themes and carried neither before.
    #
    # A THRESHOLD IS MAPPED TO WHAT IT COUNTS — the same treatment `delirium`, `descend`
    # and `threshold` get for the graveyard. `payoff` is the half that says what the
    # keyword IS (a bonus you unlock), matching `vivid` / `opus` / `infusion` / `void`.
    #
    # `saga` is deliberately NOT included even though the threshold names Sagas: that
    # theme is TYPE-LINE sourced and means "this card is a Saga". Nine Dwarf creatures
    # are not, and unioning the two would be K-06 exactly. `legendary` is not a theme
    # here at all (0 pool cards), and inventing one for nine cards is the fix K-09's
    # residual already rejects.
    "storied": ["artifacts", "payoff"],
    # Disappear — "if a permanent left the battlefield under your control this turn".
    # Deliberately given morbid's exact pair: a disappear deck is built with sac
    # outlets and expiring tokens. KNOWN ADJACENCY, not tagged: blink also satisfies
    # it, but several disappear cards accumulate +1/+1 counters, which blink ERASES
    # (G-42) — so `blink` would recommend a package that fights half these cards.
    "disappear": ["sacrifice", "aristocrats"],
    # Paradigm — "exile this spell; after you first resolve a spell with this name,
    # cast a copy from exile for free each first main phase." Casting your OWN
    # exiled cards is exactly K-07's `exile cast`, and a free recurring copy is
    # repeatable card advantage. 5 cards, all on one template.
    "paradigm": ["exile cast", "card advantage"],
    # Hideaway — "look at the top N, exile one FACE DOWN, then you may play THAT card
    # (without paying its cost) once the card's condition is met." Casting your own
    # exiled card is K-07's `exile cast` exactly, same as paradigm/plot/foretell, and
    # the free cast is card advantage. Arrived on an OWNED card with the 2026-08-22
    # ingest (Collector's Cage) and the count is honest — 8 cards in card-mana.csv,
    # all carrying the real mechanic, not the Scryfall source artifact K-01 warns
    # about with `jump`.
    "hideaway": ["exile cast", "card advantage"],
    # NOT MAPPED, and the reasons are the point of triaging one at a time:
    #   * `tiered` (6) — a COST SHAPE ("choose one additional cost"), not a resource.
    #     Its six cards span burn / bounce / lifegain / pump / protection and the
    #     text rules already tag each correctly; any single theme would be wrong for
    #     five of them, and a new theme for six cards is the fix K-09 warns off.
    #   * `jump` (13 reported, 2 real) — a SOURCE artifact, and the most interesting
    #     of the three. Scryfall lists "Jump" alongside "Jump-start" on all 11
    #     jump-start cards, so the apparent population is mostly a different, already
    #     mapped keyword. Only Freya Crescent and Kain genuinely have Jump ("during
    #     your turn, this has flying"). Mapping it to `evasion` would put that theme
    #     on 11 unrelated graveyard spells. A keyword's COUNT is not its population.
    #   * `triple` (3) — already triaged out once (K-01). Two damage triplers, which
    #     `doubler_axis` reads structurally, plus a Tiered mode NAME. Tiered cards
    #     also emit "Double", "Final Heaven", "Somersault" as keywords, which is the
    #     same source artifact as `jump`.
}

# Scryfall records Universe-Beyond *flavor* ability names in each card's
# `keywords` list — Final Fantasy spells/commands (Firaga, Blue Magic, Item, …),
# Marvel/Avatar signature moves (Wave Cannon, Angelo Cannon, Particle Beam, …),
# and one-off named actions (Take the Elevator, The Allagan Eye, …). These are
# card-unique flavor, not deck-building mechanics, so they're dropped from tags
# rather than polluting the Synergies vocabulary. Recurring UB *mechanics* are
# intentionally kept — seven of them (Vivid, Opus, Job select, Infusion, Paradigm,
# Increment, Disappear) are now THEMED in KEYWORD_THEMES above, and Tiered is
# deliberately left unthemed with its reason recorded there — as are
# genuine keywords that merely look unusual (Eerie, Survival). This is a
# denylist so new *real* keywords still tag automatically; extend it as new
# flavor-heavy sets land. Compare against the keyword lowercased.
#
# The Marvel (MSH) block below was the second lapse of exactly this kind (audit
# F-05): the set shipped and its signature moves went unindexed, so check_all
# emitted 27 soft warnings on EVERY run — burying the one signal the radar
# exists to raise — and 11 of them leaked into the Synergies vocabulary as
# one-card tags, which the pool tag-rarity model then scored as near-maximally
# distinctive. Each entry below was verified to sit on exactly ONE owned card;
# `check_keywords.flavor_overreach()` guards the reverse mistake, flagging any
# denylisted word that later turns up on >=3 owned cards (a real mechanic).
FLAVOR_KEYWORDS = {
    "ability", "angelo cannon", "animal may-ham", "attack", "blue magic", "bring down",
    "death gigas", "dinosaur formula", "double overdrive", "dragonfire dive",
    "echo of the lost", "find new host", "fira", "firaga", "fire", "fire cross",
    "galian beast", "heal", "hellmasker", "item", "look around",
    "magic", "murasame", "particle beam", "rat tail", "stagger", "starfall", "super nova",
    "take 59 flights of stairs", "take the elevator", "the allagan eye",
    "trance", "wave cannon",
    # Final Fantasy — a remaining card-unique weapon name. ("Jump" is deliberately NOT
    # here: Scryfall lists it as a keyword on one card, but it's a real recurring FF
    # ability — Kain and Freya both read "Jump — During your turn, ~ has flying" — so it
    # belongs in keyword_baseline.txt as an unindexed MECHANIC to theme, not suppressed.)
    "gae bolg",
    # Marvel (MSH) signature moves — each on a single card (Hawkeye's four arrow
    # types, The Vision's three abilities, Reptil's two dino forms, …).
    "avian telepathy", "boomerang", "brontosaurus", "cosmic awareness",
    "cybernetic senses", "density control", "embiggen fist", "explosive",
    "i love squirrels!", "intangibility", "legal justice", "mental organism",
    "net", "no one dies!", "photographic reflexes", "radar sense",
    "seismic takedown", "solar beam", "sonic attack", "street justice",
    "technopathy", "trick arrows", "tyrannosaurus rex", "unbreakable skin",
    "wasp's sting",
}

# ── One-card keyword suppression (replaces hand-maintaining the denylist) ───────
# FLAVOR_KEYWORDS above is a hand-kept list, and it went stale twice: once when Final
# Fantasy landed, again when Marvel shipped 27 signature moves that spent a cycle
# polluting the tag vocabulary and drowning the keyword radar (audit F-05). Derive the
# rule instead — but state it accurately, because the obvious phrasing is subtly wrong.
#
# The tempting rule is "a keyword on exactly one card is a FLAVOR name". Measured against
# the pool that mostly holds (every Marvel signature move sits at 1; Flashback 110,
# Escape 26, Vivid 17, Jump 13, Harmonize 11), but it also catches `forestwalk`,
# `sunburst`, `melee`, `eminence` — real MTG mechanics that simply appear on one Arena
# card each. So the rule is NOT about flavor. It is:
#
#     a keyword carried by exactly ONE card in the corpus cannot match any other card,
#     so as a tag it carries no cross-card synergy signal — and it actively HURTS,
#     because lib.pool_ability_model scores tag rarity, where a 1-card tag reads as a
#     near-maximally distinctive mechanic and inflates that card's `Uq`.
#
# On that basis suppressing `forestwalk` is as correct as suppressing `Trick Arrows`:
# neither can ever pair with another card. A keyword that DOES carry signal is protected
# by the guards below, since a mapped keyword contributes its THEMES (flashback ->
# graveyard; recursion) even when the verbatim tag would be lonely.
#
# Guards, because suppressing a real mechanic is the expensive mistake:
#   * a keyword mapped in KEYWORD_THEMES is a declared mechanic — never suppressed;
#   * a keyword deck.py names in ENGINE_THEMES is one another subsystem already treats
#     as real (exactly how `harmonize` got mis-filed) — never suppressed;
#   * the heuristic engages only when the corpus is big enough to mean anything.
#     card-mana.csv defaults to LIBRARY-ONLY scope, where a pool-wide mechanic can sit
#     on one owned card — `harmonize` did. Below the floor we fall back to the explicit
#     list, so a small corpus degrades to today's behaviour, never a confident wrong one.
# The explicit list stays as an override for anything the corpus can't settle.
_NOISE_MAX_CARDS = 1         # on exactly one card => no cross-card signal
_NOISE_MIN_CORPUS = 5000     # trust the count only when card-mana.csv covers the pool
_freq_cache = {}


def keyword_frequencies(path=None):
    """{keyword_lower: number of distinct cards carrying it} from card-mana.csv's
    Keywords column, plus the corpus size. Cached; returns ({}, 0) if unavailable."""
    path = path or MANA_CSV
    if path in _freq_cache:
        return _freq_cache[path]
    # Count DISTINCT CARDS, which for a DFC means collapsing its two rows. card-mana.csv
    # keys a double-faced card BOTH ways — under the front name and under the full
    # `Front // Back` name — so a tally by row reads a card-UNIQUE keyword on a DFC as
    # frequency 2 and it escapes the `<= _NOISE_MAX_CARDS` (1) noise filter. That is
    # exactly how "Goblin Formula" (on Norman Osborn alone) reached the check_keywords
    # radar as an unindexed mechanic: the docstring already said "distinct cards", the
    # implementation counted rows, and only a DFC could show the difference.
    freq, seen, n = {}, {}, 0
    if os.path.exists(path):
        with open(path, newline="", encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
                name = (r.get("Card Name") or "").strip()
                if not name:
                    continue
                card = name.split(" // ")[0].lower()
                if card not in seen:
                    seen[card] = True
                    n += 1
                for k in (r.get("Keywords") or "").split(";"):
                    k = k.strip().lower()
                    if k:
                        freq.setdefault(k, set()).add(card)
    freq = {k: len(v) for k, v in freq.items()}
    _freq_cache[path] = (freq, n)
    return freq, n


def _engine_keywords():
    """Keywords deck.py's ENGINE_THEMES patterns name as real engine mechanics."""
    if "engine" not in _freq_cache:
        words = set()
        try:
            import deck as _dk
            for _t, sides in getattr(_dk, "ENGINE_THEMES", {}).items():
                for _role, pats in sides.items():
                    for p in pats:
                        words |= {m.lower() for m in re.findall(r"\\b([a-z][a-z'\- ]+)\\b", p)}
        except Exception:
            words = set()
        _freq_cache["engine"] = words
    return _freq_cache["engine"]


def is_noise_keyword(kw, freq=None, corpus=None):
    """Should `kw` be dropped as a tag that carries no cross-card synergy signal? See the
    block above — this is one-card suppression, NOT flavor detection, and it deliberately
    catches genuinely rare real mechanics too. Pass `freq`/`corpus` to score against a
    specific corpus (the tests and the keyword radar do); both default to card-mana.csv."""
    k = (kw or "").strip().lower()
    if not k:
        return False
    if k in {x.lower() for x in FLAVOR_KEYWORDS}:
        return True                                   # explicit override
    if k in {x.lower() for x in KEYWORD_THEMES} or k in _engine_keywords():
        return False                                  # a declared/real mechanic
    if freq is None or corpus is None:
        freq, corpus = keyword_frequencies()
    if corpus < _NOISE_MIN_CORPUS:
        return False                                  # corpus too small to judge
    return 0 < freq.get(k, 0) <= _NOISE_MAX_CARDS


# Reminder parentheticals that NAME the graveyard without the card using it (BS11-77).
_GY_INCIDENTAL_REMINDER_RE = re.compile(
    r"\([^()]*(?:\bis a crime\b|\banother role on it\b|\bmadness cost\b)[^()]*\)", re.I)
_BLINK_RETURN_RE = re.compile(r"to the battlefield(?! transformed)")


_BURN_ANY_RE = re.compile(r"deals? (?:\d+|x) damage")
_BURN_NOT_SELF_RE = re.compile(r"deals? (?:\d+|x) damage(?! to you\b)")
_BURN_QUOTE_RE = re.compile(r'"[^"]*"')


def _burn(x):
    unquoted = _BURN_QUOTE_RE.sub(" ", x)
    quoted = " ".join(_BURN_QUOTE_RE.findall(x))
    return (_BURN_NOT_SELF_RE.search(unquoted) is not None
            or _BURN_ANY_RE.search(quoted) is not None)


def _blink(x):
    c = REMINDER_RE.sub(" ", x)
    return ("exile" in c and "return" in c and "graveyard" not in c
            and _BLINK_RETURN_RE.search(c) is not None)


# (tag, predicate(type_line_lower, text_lower)) — order defines output order.
MECHANIC_RULES = [
    # The last alternation is the REPLACEMENT templating (G-33 gap 2, 2026-10-01): a
    # counter doubler names no counter KIND and says "counters on", never "counter on",
    # so Doubling Season carried only `tokens`, and Loading Zone, Doc Samson and Winding
    # Constrictor carried no counters tag at all. 12 pool cards, every one a counters card.
    # The plural "counters on" was measured and NOT used: 90 cards, mostly "remove all
    # counters on" / "the number of counters on" (Chalice of the Void, Grimdancer).
    ("counters", lambda t, x: "+1/+1 counter" in x or "-1/-1 counter" in x
        or "counter on" in x or "stun counter" in x
        or re.search(r"\bone or more counters\b|\bcounters? would be put\b", x) is not None),
    ("counterspell", lambda t, x: "counter target" in x),
    # STRICT since BS8-31: the bag-of-words form ("graveyard" + "battlefield" + return/put
    # + "creature", anywhere in the text) was 36% false (Long Feng, Rancor, a "put into a
    # graveyard from the battlefield" trigger) and MISSED 60 real reanimators that lack the
    # word "creature" (Reassembling Skeleton, Advanced Stitchwing). One clause, graveyard
    # to battlefield, in either templating.
    ("reanimator", lambda t, x: re.search(
        r"(?:from|in) (?:your|a|an|any|each|their|that|target) graveyard[^.]{0,80}?"
        r"(?:on)?to the battlefield"
        r"|return (?:this|it|that card)[^.]{0,20}?from your graveyard to the battlefield"
        r"|\b(?:unearth|embalm|eternalize|encore|disturb|escape—)\b", x) is not None),
    # Reads the text with the INCIDENTAL reminders removed (BS11-77): crime's definition
    # ("…cards in their graveyards is a crime"), a Role token's "put that one into the
    # graveyard" upkeep rule and madness's "…or put it into your graveyard" each name the
    # zone without the card USING it, and minted the theme on ~70 pool cards. NOT a blanket
    # reminder strip: descend / retrace / explore / collect-evidence reminders describe a
    # real graveyard mechanic on cards Scryfall does not keyword, and stripping every
    # reminder dropped those too (measured: 116 cards lost the tag, ~40 of them real).
    ("graveyard", lambda t, x: "graveyard" in _GY_INCIDENTAL_REMINDER_RE.sub(" ", x)),
    ("mill", lambda t, x: "mill" in x),
    ("lifegain", lambda t, x: "lifelink" in x or re.search(
        # `gain life equal to ...` (Exsanguinate) is lifegain by any reading, but the
        # fixed-number alternation missed it and the card carried NO tags at all.
        r"gains? life equal to|"
        r"gain \d+ life|gain x life|gain that much life|"
        # also the PAYOFF side — cards that care about lifegain without gaining it
        # themselves (Ajani's Pridemate, Starscape Cleric) belong to the theme too.
        r"whenever you gain life|(amount of )?life you gained|if you('ve| have)? gained", x)),
    # LIFE AS A COST — the resource axis a whole deck can be built on, and the tag model
    # was blind to it. 351 pool cards (2.2%) spend YOUR life for an effect and none
    # carried a tag for it, so Dark Confidant — the single most on-thesis card for an
    # Orzhov life-as-currency deck — read `tangential / Human` in `suggest-homes`, its
    # only shared theme being a creature type. Deliberately scoped to YOU losing life:
    # "each opponent loses 2 life" is a DRAIN effect, which is the opposite card and
    # already covered by `drain`. The last three alternatives are the PAYOFF side, the
    # same way `lifegain` also tags cards that only CARE about life being gained.
    # COST REDUCTION without a named keyword. `cost-reduction` already exists as a tag
    # (167 pool cards) but only ever arrived via the KEYWORD map (affinity, delve, warp,
    # sneak, plot, impending, …), so a card that plainly says it costs less — Hour of
    # Revelation, Stratadon's domain clause — carried no tag at all. `classify_roles`
    # already read these as "Cost reduction / cheat"; this is the tag model catching up so
    # the two agree on the phrase, the same alignment the `draw cards equal to` and
    # `gain life equal to` fixes made.
    ("cost-reduction", lambda t, x: re.search(
        r"costs? \{[0-9x]+\} less|costs? \{[0-9x]+\} less to cast"
        r"|costs? up to \{[0-9x]+\} less", x) is not None),
    ("pay life", lambda t, x: re.search(
        r"(?:^|[,.:;(]\s*|\byou (?:may )?)pay (?:\d+|x) life"
        r"|\bpay life equal to"
        r"|you lose (?:\d+|x) life|you lose life equal to|you lose that much life"
        r"|\byou [^.]{0,60}?\band lose (?:\d+|x) life"
        r"|whenever you lose life|if you(?:'ve| have) lost life|life you(?:'ve| have) lost",
        x) is not None),
    # EXILE CAST — the card is cast FROM EXILE (warp / plot / foretell / Adventure), or it
    # pays off casting from outside your hand. See `is_exile_cast_text` for why the
    # graveyard half is deliberately excluded.
    ("exile cast", lambda t, x: is_exile_cast_text(t, x)),
    # HEIST — cast an opponent's card yourself (distinct from `theft` = gain control).
    # See `is_heist_text` for the scoping
    # rationale and why the match needs a proximity window rather than one regex.
    ("heist", lambda t, x: is_heist_text(x)),
    # `draw cards equal to ...` is the one phrase where this model and deck.py's
    # `classify_roles` disagreed: the role classifier already read it as Card advantage,
    # the tag model did not, so The Ten Rings ("draw cards equal to the difference") sat
    # in the deck with a COMPLETELY BLANK Synergies cell — invisible to every tag-based
    # recommendation. Eight more pool cards had the same hole.
    ("card draw", lambda t, x: re.search(
        r"draw (a|two|three|four|five|six|seven|x|that many|\d+) cards?"
        r"|draws? cards? equal to", x) is not None),
    # Repeatable topdeck advantage — casting/playing off the top of your library is
    # continuous extra cards, a value engine the earlier "selection" ("look at the top")
    # rule alone under-read (Vizier of the Menagerie, Realmwalker, Bolas's Citadel,
    # Oracle of Mul Daya, Future Sight).
    ("card advantage", lambda t, x: "from the top of your library" in x
        and ("cast" in x or "play" in x)),
    # On the REMINDER- and QUOTE-stripped text (BS8-31): 609 of 2,117 hits were a Blood /
    # Clue / Mutagen token's reminder, a blitz reminder, or every Saga's "(… Sacrifice
    # after III.)" — 125 Sagas tagged `sacrifice`, and 29 decks' central themes with them.
    ("sacrifice", lambda t, x: "sacrifice" in _clean_text(x)),
    ("tokens", lambda t, x: "create" in x and "token" in x),
    # Not graveyard hate ("exile target CARD from a graveyard") and not self-blink ("exile
    # target creature YOU CONTROL, then return it") — the two cue-less classes of the tag's
    # 15.6% false positives (BS8-31), the same guards the role classifier grew at BS8-27.
    ("removal", lambda t, x: re.search(
        r"(?:destroy|exile) target (?![^.]{0,40}?\bcards?\b)(?![^.]{0,25}?\byou (?:control|own)\b)",
        _clean_text(x)) is not None),
    # Not damage to YOURSELF (BS11-79): the Talismans, painlands and Ancient Tomb "deal 1
    # damage to you", which is a cost, not burn — 37 pool cards whose only damage was that.
    # Inside QUOTES "you" is whoever receives the ability (Relic Robber hands the opponent
    # a token that "deals 1 damage to you"), so a quoted damage clause still counts.
    ("burn", lambda t, x: _burn(x)),
    ("ramp", lambda t, x: "search your library for a" in x and "land" in x),
    # Color fixing — "spend mana of any type / as though it were any color" lets a deck
    # cast off-color cards, a ramp-adjacent value that scales with a deck's color count
    # (Vizier of the Menagerie, Fist of Suns, Jodah). Untagged before, so fixing engines
    # read as pure "selection" and hid from ramp/multicolor decks in suggest/suggest-homes.
    ("ramp", lambda t, x: "spend mana of any type" in x
        or "as though it were mana of any color" in x),
    ("mana", lambda t, x: re.search(r"\{t\}: add", x) is not None),
    # Land-token ramp + rainbow fixing — a card that makes a LAND token, or turns lands
    # into "every/all basic land type(s)", is ramp AND color fixing whose value scales with
    # a deck's color count (Overlord of the Hauntwoods' Everywhere token, Energybending).
    # The theme model missed these (tagged only tokens/etb), so rainbow fixers hid from
    # multicolor decks in suggest/suggest-homes/cuts, same blind spot as the Vizier case.
    ("ramp", lambda t, x: re.search(r"create[s]?\b[^.]*\bland tokens?\b", x) is not None),
    ("mana", lambda t, x: re.search(r"(every|all|each) basic land type", x) is not None),
    ("etb", lambda t, x: re.search(r"when [^.]*enters", x) is not None),
    ("landfall", lambda t, x: "landfall" in x or "whenever a land enters" in x),
    ("scry", lambda t, x: "scry" in x),
    ("explore", lambda t, x: "explore" in x),
    ("energy", lambda t, x: "{e}" in x or "energy counter" in x),
    ("food", lambda t, x: "food" in x),
    ("treasure", lambda t, x: "treasure" in x),
    ("clue", lambda t, x: "clue" in x or "investigate" in x),
    ("artifacts", lambda t, x: _ARTIFACT_MATTERS_RE.search(_clean_text(x)) is not None),
    ("enchantments", lambda t, x: _ENCHANTMENT_MATTERS_RE.search(_clean_text(x)) is not None),
    ("equipment", lambda t, x: "equipment" in t or "equip " in x or "equip {" in x),
    ("aura", lambda t, x: "aura" in t or "enchant creature" in x),
    ("vehicle", lambda t, x: "vehicle" in t),
    ("saga", lambda t, x: "saga" in t),
    ("planeswalker", lambda t, x: "planeswalker" in t),
    # Common spell/enchantment effects that otherwise left many
    # instants/sorceries/enchantments untagged: combat tricks & anthems, shrink-
    # based removal / bite, bounce, hand disruption, card selection, impulse
    # draw, theft, blink, and instant/sorcery-matters.
    ("pump", lambda t, x: re.search(r"gets? \+[\dx]+/[+-][\dx]+", x) is not None),
    # `-N/-0` excluded (BS8-31): a power shrink kills nothing.
    ("removal", lambda t, x: re.search(r"gets [+-]?[\dx]+/-(?!0\b)[\dx]+", x) is not None
        or "deals damage equal to its power to target creature" in x),
    ("bounce", lambda t, x: re.search(r"return .*to (its|their) owner", x) is not None
        and "hand" in x),
    ("discard", lambda t, x: re.search(
        r"target (player|opponent)[^.]*discard|discards (a|that|two|their|down)"
        r"|unless (they|that player) discard", x) is not None),
    ("selection", lambda t, x: "look at the top" in x),
    ("impulse", lambda t, x: "exile the top" in x and "may play" in x),
    ("theft", lambda t, x: "gain control of" in x),
    # Reminder-stripped and transform-excluded (BS11-76): "exile it, then return it to the
    # battlefield TRANSFORMED" is a flip, not a blink (34 pool cards), and earthbend's
    # reminder ("…when it dies or is exiled, return it to the battlefield") minted the tag
    # on 28 more — ~37% of the 189 hits. Quoted text is KEPT (a self-blink granted in
    # quotes, Estrid's Invocation, is still a blink), and stripping the reminder also
    # restores the flashback blinks whose reminder said "graveyard" (Momentary Blink).
    ("blink", lambda t, x: _blink(x)),
    ("spellslinger", lambda t, x: "whenever you cast an instant or sorcery" in x
        or "instant and sorcery spell" in x
        # "whenever you cast a NONCREATURE spell" is the same archetype's commonest modern
        # templating (Spellgorger Weird, The Mechanist — 212 pool cards, BS8-31).
        or "whenever you cast a noncreature spell" in x),
    # --- Mechanical-synergy PAYOFFS the tag model missed (tagging-misreads fix) ---
    # Toughness-matters (Doran-style): a card that assigns/deals combat damage by
    # TOUGHNESS instead of power — the payoff a "toughness swap" deck is built on
    # (Kingpin of Crime, Bark of Doran). Tagged so it shares a theme with those decks
    # instead of reading as a bare equipment/pump body (Bark → 20a/20b was invisible).
    ("toughness matters", lambda t, x: re.search(
        r"damage equal to its toughness|toughness rather than (its )?power|"
        r"assigns? combat damage equal to (its|their) toughness", x) is not None),
    # Noncombat-damage payoff/amplifier + repeatable PINGERS. The literal phrase catches
    # the amplifiers (Hawkeye, Ojer Axonil) and the "whenever a source you control deals
    # noncombat damage" draw engine. The second clause tags a repeatable pinger — a
    # PERMANENT (not a one-shot instant/sorcery burn spell) whose ability deals damage to a
    # player / any target / each opponent — so a ping-ENGINE deck reaches critical mass on
    # the theme and its amplifiers read KEY, WITHOUT a couple of burn SPELLS faking the
    # theme into any aggressive deck. Combat-damage triggers ("deals combat damage to a
    # player") don't match: "a player" isn't one of the targeted phrases.
    ("noncombat damage", lambda t, x: "noncombat damage" in x or (
        "instant" not in t and "sorcery" not in t and re.search(
            r"deals?\b[^.]{0,40}\bdamage to (any target|each opponent|target player|"
            r"target opponent|that player|each of (your opponents|them))", x) is not None)),
    # Spell-copy: a mana source / effect that copies an instant or sorcery — a
    # spellslinger payoff (Pyromancer's Goggles) that carried only a "mana" tag before.
    ("spell copy", lambda t, x: "copy that spell" in x
        or re.search(r"copy target (instant|sorcery|instant or sorcery)", x) is not None),
]

# Capitalized nouns that show up in the tribal-payoff templates below but are NOT
# creature types — kept out of the tribal tag so a sentence-initial "Creatures you
# control get…" or "search for a Basic land card" can't mint a bogus tribe tag. (Oracle
# text lower-cases generic "creatures/lands/tokens" mid-sentence, so the Title-case
# requirement already filters most of these; this backstops sentence-initial capitals.)
_NON_TRIBE_WORDS = {
    "Creature", "Creatures", "Land", "Lands", "Card", "Cards", "Basic", "Artifact",
    "Artifacts", "Enchantment", "Enchantments", "Instant", "Sorcery", "Planeswalker",
    "Permanent", "Permanents", "Token", "Tokens", "Spell", "Spells", "Aura", "Auras",
    "Equipment", "Vehicle", "Saga", "Legendary", "Snow", "Attacking", "Blocking",
    "Tapped", "Untapped", "Target", "Nonland", "Colored", "Colorless", "Opponent",
    "Opponents", "Player", "Players", "Modified", "Another", "Other",
    # NOT basic land types. Excluding them was tried and MEASURED WRONG: the widening
    # below mints exactly ZERO new basic-type tags (checked across all 16,067 pool
    # rows), while the exclusion silently dropped the tag from 28 real land-matters
    # payoffs — Corrupt, Tendrils of Corruption, Spitting Earth, Gates Ablaze, Eluge.
    # The reasoning that motivated it ("every landcycling reminder would mint a
    # Mountain theme") was plausible and false; the count is what settled it.
}

# The REAL subtype vocabulary a tribal capture must resolve into (BS11-75). Scryfall's
# catalogs (creature-types / land-types / artifact-types / enchantment-types, fetched
# 2026-10-02; the 21 Star Trek types the TRC ingest surfaced were added 2026-11-20),
# single-word entries only, since the captures below are single words.
# Without it the payoff regexes singularised by chopping an `s`, which INVENTED types —
# Elves -> "Elve" (19 pool tags), Werewolves -> "Werewolve", Heroes -> "Heroe", Allies ->
# "Allie" — 97 tags on 38 non-types, plus junk capitals ("Equipped", "Nontoken", "Then"),
# while the real tribe went untagged on the payoff (Tyvar Kell, Voja, Allied Teamwork,
# Avengers Assemble!). Same bug G-83 fixed in deck.cost_scale_resource, same remedy:
# candidates checked against the real list, so a wrong guess fails to match instead of
# minting a type. A NEW tribe needs adding here; until then its payoffs are simply
# untagged for it, which is the silent-but-honest direction. In this file, not a data
# file, so build_pool's tagger fingerprint (G-18) re-derives the pool when it changes.
_CREATURE_TYPES = frozenset("""
    Advisor Aetherborn Alien Ally Andorian Angel Antelope Ape Archer Archon Armadillo
    Army Artificer Assassin Astartes Atog Aurochs Automaton Avatar Azra Badger Balloon
    Barbarian Bard Basilisk Bat Bear Beast Beaver Beeble Beholder Berserker Bird Bison
    Blinkmoth Boar Borg Brainiac Bringer Brushwagg Caitian Camarid Camel Capybara
    Caribou Carrier Cat Centaur Chicken Child Chimera Citizen Cleric Clown Cockatrice
    Construct Coward Coyote Crab Crocodile Custodes Cyberman Cyclops Dalek Dauthi
    Demigod Demon Deserter Detective Devil Dinosaur Djinn Doctor Dog Dragon Drake
    Dreadnought Drix Drone Druid Dryad Dwarf Echidna Efreet Egg Elder Eldrazi Elemental
    Elephant Elf Elk Employee Eternal Eye Faerie Ferret Fish Flagbearer Fox Fractal Frog
    Fungus Gamer Gamma Gargoyle Germ Giant Giraffe Gith Glimmer Gnoll Gnome Goat Goblin
    God Golem Gorgon Gorn Graveborn Gremlin Griffin Guest Hag Halfling Hamster Harpy
    Head Hedgehog Hellion Hero Hippo Hippogriff Homarid Homunculus Horror Horse Human
    Hydra Hyena Illusion Imp Incarnation Inhuman Inkling Inquisitor Insect Jackal
    Jellyfish Juggernaut Kangaroo Kavu Kelpien Kirin Kithkin Klingon Knight Kobold Kor
    Kraken Kree Lamia Lammasu Lanthanite Leech Lemur Leviathan Lhurgoyf Licid Lizard
    Llama Lobster Manticore Masticore Mercenary Merfolk Metathran Minion Minotaur Mite
    Mole Monger Mongoose Monk Monkey Moogle Moonfolk Mount Mouse Mutant Myr Mystic Naga
    Nautilus Necron Nephilim Nightmare Nightstalker Ninja Noble Noggle Nomad Nymph
    Octopus Officer Ogre Ooze Orb Orc Orgg Orion Otter Ouphe Ox Oyster Pangolin Peasant
    Pegasus Pentavite Performer Pest Phelddagrif Phoenix Phyrexian Pilot Pincher Pirate
    Plant Platypus Porcupine Possum Praetor Primarch Prism Processor Q Qu Rabbit Raccoon
    Ranger Rat Rebel Reflection Reveler Rhino Rigger Robot Rogue Rukh Sable Salamander
    Samurai Sand Saproling Satyr Scarecrow Scientist Scion Scorpion Scout Sculpture Seal
    Serf Serpent Servo Shade Shaman Shapeshifter Shark Sheep Siren Skeleton Skrull Skunk
    Slith Sliver Sloth Slug Snail Snake Soldier Soltari Sorcerer Spawn Specter
    Spellshaper Sphinx Spider Spike Spirit Splinter Sponge Spy Squid Squirrel Starfish
    Surrakar Survivor Symbiote Synth Talosian Teddy Tellarite Tentacle Tetravite
    Thalakos Tholian Thopter Thrull Tiefling Tosk Toy Treefolk Trilobite Triskelavite
    Troll Turtle Tyranid Unicorn Urzan Utrom Vampire Varmint Vedalken Villain Volver
    Vorta Vulcan Wall Walrus Warlock Warrior Weasel Weird Werewolf Whale Wizard Wolf
    Wolverine Wombat Worm Wraith Wurm Xindi Yeti Zombie Zubera
    Aenar Android Bajoran Betazoid Bolian Brikar Cardassian Denobulan Excalbian Ferengi
    Hirogen Illyrian Kwejian Medusan Melkotian Romulan Talaxian Tamarian Tribble Trill
""".split())
_OTHER_SUBTYPES = frozenset("""
    Attraction Aura Background Blood Bobblehead Book Cartouche Case Cave Class Cloud
    Clue Communicator Contraption Curse Desert Equipment Food Forest Fortification Gate Gold
    Incubator Infinity Island Junk Lair Locus Map Mine Mountain Plains Plan Planet
    Powerstone Role Room Rune Saga Shard Shrine Spacecraft Sphere Stone Swamp Terminus
    Tower Town Treasure Vehicle
""".split())
_TRIBE_VOCAB = _CREATURE_TYPES | _OTHER_SUBTYPES
# Types whose plural is NOT the type plus `s`. The "Xs you control" template demanded an
# `s`, so "Merfolk you control" (26 pool cards), "Kithkin you control" and "Mice you
# control" never reached the resolver at all. Invariant plurals are matched as-is; the
# two irregular ones map back to their type in `_resolve_tribe`. Ninja / Phyrexian are
# deliberately absent: their plurals take an `s`, so a bare "Ninja you control" is a
# singular reference, not this template.
_INVARIANT_PLURAL_TRIBES = frozenset({
    "Merfolk", "Kithkin", "Moonfolk", "Treefolk", "Eldrazi", "Samurai", "Kor", "Djinn",
    "Efreet", "Fish", "Sheep", "Jellyfish", "Ferengi", "Hirogen", "Aenar"}) & _TRIBE_VOCAB
_IRREGULAR_PLURALS = {"Mice": "Mouse", "Oxen": "Ox"}


def _resolve_tribe(word):
    """The real subtype a captured Title-case word names, or None.

    Tries the word itself (Merfolk, Plains, Sliver), then singular candidates in the
    order deck._cost_scale_singulars uses — Allies -> Ally, Elves -> Elf, Heroes ->
    Hero, Knights -> Knight — keeping the first that is a real subtype."""
    if not word or word in _NON_TRIBE_WORDS:
        return None
    cands = [word]
    if word in _IRREGULAR_PLURALS:
        cands.append(_IRREGULAR_PLURALS[word])
    if word.endswith("ies"):
        cands.append(word[:-3] + "y")
    if word.endswith("ves"):
        cands += [word[:-3] + "f", word[:-3] + "fe"]
    if word.endswith("es"):
        cands.append(word[:-2])
    if word.endswith("s"):
        cands.append(word[:-1])
    for c in cands:
        if c in _TRIBE_VOCAB and c not in _NON_TRIBE_WORDS:
            return c
    return None

# Card TYPES a deck genuinely builds around, tagged when the card's TEXT names one it
# interacts with. `_NON_TRIBE_WORDS` deliberately excludes these from the tribal path
# (they are types, not tribes) and `TYPE_TAGS` reads only the TYPE LINE — so a card that
# CARES about a type carried no tag for it. That is K-03's stated residual ("Gilgamesh
# digs for Equipment cards" and so never surfaced in the roster's 13-Equipment deck),
# and it is why `deck.py suggest-homes Canyon Vaulter` returned NO DECK AT ALL: its only
# themes were its own subtypes (Kor, Pilot), while "saddles a Mount or crews a Vehicle"
# — the entire card — was invisible. A Mount/Vehicle deck shares no theme with a card
# whose text is exclusively about Mounts and Vehicles.
#
# Scoped to an INTERACTION clause, not a bare mention, so a Vehicle's own crew reminder
# text doesn't retag every Vehicle with what it already is.
_TYPE_MATTERS = ("Mount", "Vehicle", "Equipment", "Saga", "Battle", "Planeswalker")
# ARTIFACTS AS A COUNTED RESOURCE — the theme `_TYPE_MATTERS` above deliberately does NOT
# carry, and the hole that sank an entire deck's recommendations (BS10-04). There was no
# `artifacts` MECHANIC rule at all: the tag came ONLY from the keyword map (affinity /
# improvise / modular / station / prototype / craft / storied), so a card whose whole text
# is "artifacts you control get +1/+1" or "draw a card for each artifact you control"
# carried no artifact theme and sank in every theme-fit ranking. Measured on deck 47
# (mono-blue affinity): of its 24 artifact-referencing nonland cards, the keyword path
# tagged 5 and 10 genuinely artifact-matters cards had NO artifact tag at all — including
# the two artifact-restricted mana sources the deck is built on.
#
# WHY NOT `_TYPE_MATTERS`: its first pattern is `(a|an|target|another|each|any) <TYPE>`,
# which for artifacts matches **427 pool cards** — every "destroy target artifact" printed.
# That is artifact HATE, and tagging it `artifacts` would call a hoser a synergy piece, the
# G-42 shape. The type-matters mechanism is right for Equipment and wrong for Artifact
# because only Artifact has a removal population that large, so this is a separate rule
# with the removal templating left out.
#
# SCOPE, measured against the bands this file already sets. The rule matches **273 pool
# cards, 1.71%** — between `exile cast` (1.68%) and `pay life` (2.2%), and well under the
# **3.86%** that `exile cast` was explicitly capped to avoid as "past the point where it
# still identifies an archetype". Two loosenings were measured and REJECTED for landing
# there: `whenever an artifact ... enters` without the `an|another|one or more` anchor also
# matches "when THIS artifact enters", i.e. every artifact with an ETB (Abzan Monument,
# Adherent's Heirloom); and `artifact or creature` / `creature or artifact` is **236 cards**
# of generic either-type text (Secure Detention enchants either, Compleated Huntmaster sacs
# either) that no artifact deck is specifically served by — hence the `(?<!or )` and
# `(?! or creature)` guards, which are load-bearing, not tidiness.
#
# Read on `_clean_text` (K-09), so affinity's own reminder text — which literally reads
# "for each artifact you control" — cannot mint a hit; those cards already tag via keyword.
_ARTIFACT_MATTERS_RE = re.compile(
    # the card COUNTS them
    r"(?:for each|number of) (?:other )?artifacts?\b"
    # anything about the artifacts YOU CONTROL — anthem, target, tap-for-mana, bounce
    r"|(?<!or )\bartifacts?(?: creatures?)? you control\b(?! or creature)"
    # a COUNT GATE (metalcraft and its longhand)
    r"|(?:if|as long as|whenever) you control [^.]{0,24}?\bartifacts?\b"
    r"|\b(?:two|three|four|five|\d+) or more artifacts\b"
    r"|\bmetalcraft\b"
    # a payoff for PLAYING them
    r"|whenever you cast an artifact|artifact spells? you cast"
    r"|whenever (?:an|another|one or more) artifacts?\b[^.]{0,40}?\benters?\b"
    r"|an artifact entered\b"
    # mana that can ONLY buy artifacts is an artifact-deck card by construction
    r"|only to cast (?:an )?artifact",
    re.I)
# ENCHANTMENTS AS A COUNTED RESOURCE (2026-11-02) — the artifacts rule above, one card type
# over, and for the same reason. There was no enchantments theme at all, so constellation
# (12 pool cards, keyword-baselined since 2026-11-01) had nothing to map onto, and an
# enchantress card ("enchantment spells you cast cost {1} less", "whenever an enchantment
# you control enters, draw a card") shared no theme with the deck built on it. Same guards
# and the same reason for each: no "destroy target enchantment" (HATE, the G-42 shape),
# `(?<!or )` / `(?! or creature)` against generic either-type text, and an
# `an|another|one or more` anchor on the enters trigger so "when THIS enchantment enters"
# — every enchantment with an ETB — stays out. The count gate's span cannot cross a comma:
# without that, "if you control a Planet, this enchantment deals…" (Volatile Orbit) read as
# a count of enchantments. Measured: 101 pool cards, 0.63% — specific, well under the 3.86%
# cap `exile cast` was held to.
_ENCHANTMENT_MATTERS_RE = re.compile(
    r"(?:for each|number of) (?:other )?enchantments?\b"
    r"|(?<!or )\benchantments?(?: creatures?)? you control\b(?! or creature)"
    r"|(?:if|as long as|whenever) you control [^.,]{0,24}?\benchantments?\b"
    r"|\b(?:two|three|four|five|\d+) or more enchantments\b"
    r"|whenever you cast an enchantment|enchantment spells? you cast"
    r"|whenever (?:an|another|one or more) enchantments?\b[^.]{0,40}?\benters?\b"
    r"|only to cast (?:an )?enchantment",
    re.I)
_TYPE_MATTERS_RES = [
    re.compile(r"\b(?:a|an|target|another|each|any) (%s)\b" % "|".join(_TYPE_MATTERS)),
    re.compile(r"\b(%s)s? you control\b" % "|".join(_TYPE_MATTERS)),
    re.compile(r"\b(%s) cards?\b" % "|".join(_TYPE_MATTERS)),
]
# Templates where a SPECIFIC creature type is a payoff subject the card may not itself be
# — a tribal lord / tutor (Huatli searching for and pumping Dinosaurs). Capturing the
# type lets a tribal PAYOFF share its tribe's theme, so it reads KEY in that tribal deck
# instead of merely role-player (Huatli → 28/28a was under-read). Matched on ORIGINAL-case
# text: MTG oracle text capitalizes real tribes ("Dinosaurs you control") but lower-cases
# the generic "creatures you control", so `[A-Z][a-z]+` is itself a strong tribe filter.
# Each capture is the WHOLE word, plural included; `_resolve_tribe` maps it to the real
# subtype. Capturing the stem (`([A-Z][a-z]+)s`) was the BS11-75 bug.
_TRIBAL_PAYOFF_RES = [
    re.compile(r"\b([A-Z][a-z]+s|%s) you control\b" % "|".join(
        sorted(_INVARIANT_PLURAL_TRIBES | set(_IRREGULAR_PLURALS)))),
    # "search your HAND AND/OR library for a Dragon card" (Last Light of Durin's Day)
    # matched nothing while the pattern demanded "search your library for" verbatim —
    # so a Dragon TUTOR carried no Dragon theme and `suggest-homes` never offered it to
    # the roster's 23-Mountain, 18-Dragon deck. One template, one word, one silent miss.
    re.compile(r"\bsearch [^.]{0,40}?\bfor (?:a|an) ([A-Z][a-z]+) card\b"),
    re.compile(r"\bother ([A-Z][a-z]+)\b"),
    re.compile(r"\b([A-Z][a-z]+) creatures you control\b"),
]

# HEIST — casting cards you don't own. A whole archetype (exile an opponent's card, then
# cast or play it yourself) had NO tag: Dream Harvest, Outrageous Robbery, Kotis, Laughing
# Jasper Flint and Rakdos, the Muscle carried a BLANK or near-blank Synergies cell, so the
# spine of a heist deck was invisible to `suggest` / `suggest-homes` / `cuts`. 81 pool cards
# (0.51%), which reads as maximally SPECIFIC to the idf model — correct for a build-around,
# and well clear of the 4-card floor that got a `clone` tag rejected as not-a-theme.
#
# NAMED `heist`, NOT `theft`, because **`theft` was already taken** — see the "gain control
# of" rule in MECHANIC_RULES, which covers stealing a permanent already on the battlefield
# (Act of Treason, Agent of Treachery, Mind Control). Reusing the name silently UNIONED the
# two: 93 gain-control cards merged into this theme, taking it from 81 cards to 174 and
# destroying exactly the specificity that makes an idf theme useful — while `check_all`
# stayed green, because a tag collision breaks no invariant. The two effects are
# mechanically different and a deck built on one is not automatically helped by the other,
# so they stay separate tags. Check MECHANIC_RULES for the name before adding a theme.
#
# Two-part match, because the cast clause and the opponent's zone usually sit in DIFFERENT
# SENTENCES ("…exiles the top card of their library. You may cast it"), so a same-sentence
# test structurally cannot see the most common templating. The loose form therefore gets a
# BACKWARD PROXIMITY window, the technique deck.py's rationale audit already uses. Both
# halves are required so the large self-exile families — impulse draw ("exile the top card
# of YOUR library, you may play it"), foretell, adventure — stay out.
_HEIST_WINDOW = 240
_HEIST_CAST_LOOSE = re.compile(
    r"you may (?:\w+ ){0,3}?\b(?:cast|play)\b "
    r"(?:it|that|those|them|the exiled|spells?|cards?|up to \w+|any number of)", re.I)
_HEIST_CAST_STRICT = re.compile(
    r"you may (?:\w+ ){0,3}?\b(?:cast|play)\b[^.]{0,90}?exiled"
    # \b is load-bearing: without it the `play` inside "each PLAYer … from their graveyard"
    # matched 13 graveyard-HATE cards (Relic of Progenitus, Endurance, Gaea's Blessing) —
    # this project's signature bug, a pattern firing on text nobody meant it to read.
    r"|\b(?:cast|play)\b[^.]{0,70}?from (?:\w+ ){0,2}?(?:opponent|player|their)(?:'s)? graveyard"
    r"|from among (?:them|those cards|cards exiled|the exiled cards)[^.]{0,60}?without paying"
    # reanimating out of THEIR graveyard is theft too (Scion of Darkness, Zareth San)
    r"|(?:card|permanent)[^.]{0,60}?from that player's graveyard onto the battlefield under your control"
    r"|exiled with (?:it|\w+)[^.]{0,60}?onto the battlefield under your control", re.I)
_HEIST_OPP_ZONE = re.compile(
    r"opponent(?:s)?(?:'s)? (?:library|hand|graveyard)"
    # The opponent must be the SUBJECT of the exile ("each opponent chooses a creature they
    # control and exiles it"). Commas are excluded from the gap because a comma means a new
    # clause and the subject has changed: Fireglass Mentor's "if an opponent lost life this
    # turn, exile the top two cards of YOUR library" is self-impulse, and a gap that crossed
    # the comma read it as a heist.
    r"|opponent(?:s)? [^.,]{0,45}?\b(?:exiles?|mills?|reveals?)\b"
    # both word orders: "the top X CARDS OF target opponent's library" (Black Cat) and
    # "cards … from THE TOP OF target player's library" (Rakdos, the Muscle).
    r"|top (?:\w+ |\{?[Xx]\}? )?cards? of (?:the )?(?:their|that|target|an|each) ?(?:player's|opponent's)? ?library"
    r"|top of (?:their|that player's|target player's|target opponent's|an opponent's) library"
    r"|(?:their|that player's|target player's) (?:library|hand|graveyard)"
    r"|put into an opponent's graveyard|defending player", re.I)


# EXILE CAST — the card is cast from EXILE rather than from hand, or it PAYS OFF doing so.
# 266 pool cards (1.68%), in the same band as `pay life` (2.2%).
#
# The gap this closes: warp / plot / foretell / Adventure all put the card in EXILE and cast
# it from there on a later turn, but the keyword map sent them to `tempo` / `cost-reduction`
# — which describe the DISCOUNT and say nothing about the ZONE. So the axis three decks are
# built on (24 Eternal Flame, 45 Exile Dividend, 45a) had no tag, and three cards in a row
# failed to surface for them: Spider-Verse ("whenever you cast a spell from anywhere other
# than your hand, copy it") returned NO fits at all because its only tag was `Spider`;
# Virtue of Loyalty pointed at counters decks instead of 45, whose payoffs its Adventure
# half would trigger; and Norman Osborn read as a generic graveyard card.
#
# ENABLER and PAYOFF share one tag, the way `lifegain` tags both the card that gains life
# and the card that merely cares — a deck wants both halves and the idf model wants them on
# the same axis.
#
# SCOPED TO EXILE. The graveyard half (flashback / escape / disturb / unearth / mayhem …)
# is deliberately NOT included: the keyword map already routes those to `recursion` +
# `graveyard`, so they are covered, and folding them in would take the theme to 613 cards
# (3.86%) — past the point where it still identifies an archetype. `impulse` likewise stays
# separate: that tags exiling from your own library to PLAY the exiled card (Light Up the
# Stage), which is a different action from the card itself being cast out of exile.
_EXILE_CAST_ENABLE = re.compile(r"\bWarp\b|\bPlot\b|\bForetell\b", re.I)
_EXILE_CAST_PAYOFF = re.compile(
    r"whenever you cast[^.]{0,80}?from (?:exile|your graveyard|anywhere other than your hand)"
    r"|spells? you cast from (?:exile|your graveyard)[^.]{0,40}?cost"
    r"|permanent[^.]{0,40}?enters from exile"
    r"|cast a spell from anywhere other than your hand", re.I)


def is_exile_cast_text(type_line, x):
    """True when the card is cast FROM EXILE, or rewards casting from outside your hand."""
    if "adventure" in (type_line or "").lower():
        return True          # the Adventure half exiles, then you cast the creature from exile
    if not x:
        return False
    return bool(_EXILE_CAST_ENABLE.search(x) or _EXILE_CAST_PAYOFF.search(x))


def is_heist_text(x):
    """True when the card lets YOU cast/play a card out of an OPPONENT's zone."""
    if not x:
        return False
    if _HEIST_CAST_STRICT.search(x) and _HEIST_OPP_ZONE.search(x):
        return True
    return any(_HEIST_OPP_ZONE.search(x[max(0, m.start() - _HEIST_WINDOW):m.start()])
               for m in _HEIST_CAST_LOOSE.finditer(x))


# ── GRANTED keywords: a card that GIVES a keyword is a card ABOUT that keyword ──────
#
# The keyword tags below come from Scryfall's `keywords` field, which lists only what a
# card HAS. So a card that GRANTS a keyword carried no tag for it, and the theme model
# could not see the cards a keyword deck is built to find. Measured on the 15,973-row
# pool: 2,269 cards grant one of the twelve evergreen keywords here and were untagged for
# it — deathtouch 121 of 139, indestructible 223 of 229, hexproof 155 of 156. Those last
# two nearly INVERT: the keyword is almost always granted rather than native, so the tag
# was tracking the rare case and missing the common one.
#
# It shipped a live mis-ranking. Deck 31 is a Fynn deathtouch-poison deck. Venom
# Connoisseur ("all creatures you control gain deathtouch") tagged Human/Druid/alliance/
# aggro/value with NO deathtouch and scored `cuts` fit 17; Maximum Overdrive ("gains
# deathtouch and indestructible") tagged `counters` alone and scored fit 4 — so the two
# LOWEST-fit cards in that deck were two of its own engine pieces, and both were proposed
# as cuts. This is K-04 one layer over: that rule says never gate a predicate on a derived
# TAG because it inherits every hole in the tagger, and `cuts`' fit score is exactly such
# a predicate.
#
# SCOPE WAS TRIAGED PER KEYWORD (K-01), not adopted in bulk. Theme frequencies after the
# change: evasion 15.4% -> 19.2%, combat 6.8% -> 9.9%, aggro 3.8% -> 6.4%, everything else
# under 6%. Nothing approaches the band where a theme stops carrying information (G-28's
# saturation rule), so all twelve are in — but re-measure before adding a thirteenth.
# The twelve EVERGREENS this reader shipped with (G-80), plus the NON-evergreen keywords
# the project already tags natively. The original list was the evergreen set, so a card
# that GRANTED any other keyword was invisible to the tagger while a card that HAD it was
# tagged — the same asymmetry G-80 exists to close, one keyword over. Found 2026-09-02 when
# `check_themes` flagged Dazzling Theater ("Creature spells you cast have convoke") and
# `tags_for` returned only ['Room'].
#
# The added five are exactly those that (a) are already live tags on the pool, so this
# introduces no new theme, and (b) have measurable granted instances. `cascade` was
# considered and LEFT OUT: zero pool cards grant it, and an unexercised pattern is a
# whitelist entry nobody can check.
_GRANTED_KEYWORDS = ("deathtouch", "flying", "trample", "lifelink", "menace",
                     "vigilance", "hexproof", "indestructible", "first strike",
                     "double strike", "reach", "haste",
                     "ward", "convoke", "affinity", "prowess", "flash")

# Reminder text is parenthetical and QUOTES the keyword it explains, so a scan over raw
# text would tag every card whose reminder happens to name one. Stripped for THIS pass
# only — every other rule keeps the corpus it was written against.
_GRANT_REMINDER_RE = REMINDER_RE   # one definition, in lib (see its comment)
_QUOTED_TEXT_RE = re.compile(r'"[^"]*"')


def _clean_text(x):
    """Lower-cased text with reminder text and QUOTED text (the ability a token or an
    emblem carries) removed — the form a rule reads when the raw word would count what a
    card merely DESCRIBES (BS8-31)."""
    return _QUOTED_TEXT_RE.sub(" ", _GRANT_REMINDER_RE.sub(" ", x or ""))
# An OPPONENT-facing grant is the opposite card ("creatures your opponents control gain
# haste" is a drawback), and a negation inverts it outright. Both are judged on the CLAUSE
# around the match, not the whole text, so an opponent clause elsewhere on a card cannot
# suppress a real grant.
_GRANT_OPP_RE = re.compile(r"opponent|creatures you don't control", re.I)
_GRANT_NEG_RE = re.compile(r"\b(lose|loses|losing|can't have|don't have|doesn't have)\b",
                           re.I)
_GRANT_RES = {
    kw: re.compile(rf"\b(?:gains?|have|has|gets?)\b[^.;]{{0,40}}?\b{re.escape(kw)}\b", re.I)
    for kw in _GRANTED_KEYWORDS
}
_GRANT_CLAUSE_BACK = 90
_GRANT_CLAUSE_FWD = 40


def granted_keywords(text):
    """Evergreen keywords a card GIVES, read from its oracle text.

    Returned in `_GRANTED_KEYWORDS` order — a TUPLE, so the output is a total order and
    two runs cannot disagree about it (G-54)."""
    stripped = _GRANT_REMINDER_RE.sub(" ", text or "")
    out = []
    for kw in _GRANTED_KEYWORDS:
        m = _GRANT_RES[kw].search(stripped)
        if not m:
            continue
        clause = stripped[max(0, m.start() - _GRANT_CLAUSE_BACK):m.end() + _GRANT_CLAUSE_FWD]
        if _GRANT_OPP_RE.search(clause) or _GRANT_NEG_RE.search(clause):
            continue
        out.append(kw)
    return out


# Card types that make useful tags on their own.
TYPE_TAGS = ["Planeswalker", "Battle", "Saga", "Vehicle", "Equipment"]


def type_subtypes(type_line):
    """Return the subtypes (after the em dash) across all faces of a type line."""
    subs = []
    for face in type_line.split("//"):
        if "—" in face:
            subs += face.split("—", 1)[1].split()
    return subs


def tags_for(row, keywords=None, freq=None, corpus=None):
    """Synergy tags for one card. `freq`/`corpus` score the noise floor against a
    SPECIFIC corpus instead of card-mana.csv — see `is_noise_keyword`, which has always
    accepted them; this is the parameter that lets a CALLER supply the population it is
    actually tagging.

    Why it exists: `build_pool.py` runs at step 2 of `make refresh` and card-mana.csv is
    rebuilt at step 3, so the pool's noise floor was judged against the PREVIOUS cycle's
    mana file — and `0 < freq.get(k, 0)` means an absent keyword reads as freq 0, i.e.
    NOT noise, so every keyword unique to a card added in that same run got a bare tag
    for a cycle. Measured on the 2026-09-09 refresh: `halflingcycling` and `designed only
    for killing` (both 0 -> 1) plus `undying` (2 -> 1, K-08's DFC double-count). The lag
    did not reliably self-correct either, because `build_pool`'s reuse guard keys on the
    tagger fingerprint, which does not hash card-mana.csv — so on any cadence faster than
    weekly the stale tags persisted until a tagger edit forced a rebuild.

    Defaults are None on purpose: `wishlist.py` and `app.py` tag ONE card with no corpus
    of their own, and the library merge's universe IS card-mana.csv (INV-02), so all
    three keep the old behaviour exactly."""
    type_line = (row.get("Type") or "").strip()
    text = (row.get("Card Text") or "").strip()
    t_low, x_low = type_line.lower(), text.lower()

    tags = []
    # Tribal / subtype tags (Merfolk, Wizard, Ninja, ...).
    for sub in type_subtypes(type_line):
        if sub not in tags:
            tags.append(sub)
    # Tribal-matters PAYOFF: add the creature type a lord/tutor REWARDS (which it may not
    # itself be) so it shares that tribe's theme — see _TRIBAL_PAYOFF_RES. Scanned on the
    # original-case text (Title-case = a candidate); _resolve_tribe keeps a real subtype.
    for rx in _TRIBAL_PAYOFF_RES:
        for m in rx.finditer(text):
            typ = _resolve_tribe(m.group(1))
            if typ and typ not in tags:
                tags.append(typ)
    # Card types the card's TEXT builds around (see _TYPE_MATTERS_RES).
    for rx in _TYPE_MATTERS_RES:
        for m in rx.finditer(text):
            tt = m.group(1)
            if tt not in tags:
                tags.append(tt)
    # Notable card types.
    for tt in TYPE_TAGS:
        if tt.lower() in t_low and tt not in tags:
            tags.append(tt)
    # Mechanic heuristics from oracle text.
    for tag, pred in MECHANIC_RULES:
        try:
            if pred(t_low, x_low) and tag not in tags:
                tags.append(tag)
        except re.error:
            pass
    # Scryfall keyword abilities (authoritative) + the themes they imply.
    # Skip Universe-Beyond flavor ability names (see FLAVOR_KEYWORDS).
    for kw in (keywords or []):
        k = kw.strip().lower()
        if not k or is_noise_keyword(k, freq, corpus):
            continue
        if k not in tags:
            tags.append(k)
        for theme in KEYWORD_THEMES.get(k, []):
            if theme not in tags:
                tags.append(theme)
    # A GRANTED keyword tags exactly like a native one — same tag, same implied themes,
    # through the SAME `KEYWORD_THEMES` table, so the two paths cannot drift apart. That
    # drift is the whole bug: `keywords` above is what the card HAS, this is what it
    # GIVES, and a keyword deck wants both. Deliberately NOT filtered by
    # `is_noise_keyword` — that filter exists for artifacts of Scryfall's keyword LIST
    # (Jump reported on every jump-start card, K-01), and a card whose text literally
    # reads "gains flying" is not that.
    for kw in granted_keywords(text):
        if kw not in tags:
            tags.append(kw)
        for theme in KEYWORD_THEMES.get(kw, []):
            if theme not in tags:
                tags.append(theme)
    return canonical_tags(tags)


def _canon_case_map():
    """lower -> the ONE spelling a tag takes (BS11-78). The lowercase THEME vocabulary
    (MECHANIC_RULES names, KEYWORD_THEMES values) wins over a Title-case TYPE tag, so
    `Equipment` (type line) and `equipment` (the theme rule) are one tag, not two."""
    voc = {tag for tag, _ in MECHANIC_RULES}
    voc |= {th for themes in KEYWORD_THEMES.values() for th in themes}
    return {t.lower(): t for t in voc}


def canonical_tags(tags):
    """Case-canonicalise and de-duplicate case-insensitively, keeping first-seen order.

    Every consumer compares tags case-SENSITIVELY, so 1,358 pool cards carrying both
    `Equipment` and `equipment` (likewise Aura, Saga, Vehicle, Planeswalker, Food, Clue,
    Treasure) double-counted that theme's weight — deck 38 read `Equipment 30` beside
    `equipment 23` — while a card holding only ONE spelling shared nothing with a card
    holding only the other. One spelling per theme fixes both."""
    canon = _CANON_CASE
    out, seen = [], set()
    for t in tags:
        t = canon.get(t.lower(), t)
        if t.lower() not in seen:
            seen.add(t.lower())
            out.append(t)
    return out


_CANON_CASE = _canon_case_map()


def load_keywords(path):
    """name_lower -> [keywords] from card-mana.csv, if it's been built."""
    kw = {}
    if not os.path.exists(path):
        return kw
    with open(path, newline="", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            n = (r.get("Card Name") or "").strip().lower()
            raw = (r.get("Keywords") or "").strip()
            if n:
                kw[n] = [k for k in raw.split(";") if k]
    return kw


def main():
    ap = argparse.ArgumentParser(description="Auto-tag the Synergies column.")
    ap.add_argument("path", nargs="?", default=DEFAULT_CSV)
    ap.add_argument("--force", action="store_true",
                    help="REPLACE non-blank cells too (destructive — clobbers hand edits)")
    ap.add_argument("--merge", action="store_true",
                    help="add newly-derived tags to non-blank cells WITHOUT removing "
                         "existing/hand-curated ones — the safe refresh mode (audit F10)")
    ap.add_argument("--dry-run", action="store_true", help="preview a sample, write nothing")
    args = ap.parse_args()

    # This writer emits ONLY the canonical library columns, so it must never be pointed
    # at a derived file (card-pool.csv / card-mana.csv) — that would drop Rarity /
    # Legalities / Released and break every format, rotation and wildcard lookup
    # (audit F-02). Refuse up front, before any work.
    problem = csv_schema_error(args.path)
    if problem:
        eprint(f"ERROR: {problem}\n"
               "       To refresh a DERIVED file's synergy tags, rebuild it with its own "
               "builder (build_pool.py), which re-derives tags via tags_for().")
        return 1

    _, rows = load_rows(args.path)
    kw_map = load_keywords(MANA_CSV)
    if not kw_map:
        print("Note: card-mana.csv not found — tagging without Scryfall keywords. "
              "Run build_mana.py first for keyword-aware tags.")
    elif os.path.exists(args.path) and os.path.getmtime(MANA_CSV) < os.path.getmtime(args.path):
        # A present-but-STALE mana file gives newly-imported cards no keyword tags with
        # no warning (audit F21) — flag it so the operator rebuilds before tagging.
        print("Note: card-mana.csv is OLDER than the library — newly-added cards may lack "
              "keyword-aware tags. Run build_mana.py (--pool) first, then re-tag.")
    changed = 0
    sample = []
    for row in rows:
        name = (row.get("Card Name") or "").strip()
        if not name:
            continue
        existing = (row.get("Synergies") or "").strip()
        if existing and not (args.force or args.merge):
            continue
        derived = tags_for(row, kw_map.get(name.lower()))
        if args.merge and existing:
            # Union: keep every existing tag (incl. hand-curated), append new ones.
            have = [t.strip() for t in existing.split(";") if t.strip()]
            # Canonical case on the kept tags too (BS11-78), or the library keeps
            # `Equipment` where the pool says `equipment` and the two stores disagree.
            merged = canonical_tags(have + derived)
            value = "; ".join(merged)
        else:
            value = "; ".join(derived)
        if value != existing:
            if len(sample) < 15:
                sample.append(f"  {row['Card Name']} -> {value}")
            row["Synergies"] = value
            changed += 1

    if args.dry_run:
        print("\n".join(sample))
        print(f"\n[dry-run] {changed} row(s) would be tagged. Nothing written.")
        return 0

    # Nothing changed => nothing written (no byte-identical rewrite, no .bak; BS11-29).
    if not changed:
        print(f"Tagged 0 row(s). {args.path} left untouched.")
        return 0
    write_rows(rows, args.path)
    print(f"Tagged {changed} row(s). Wrote {args.path}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
