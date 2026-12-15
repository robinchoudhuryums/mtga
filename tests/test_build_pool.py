"""Pin `build_pool.py`'s freshness skip.

This step was 99% of `make refresh` — measured 222.5s of a 224.3s run, 91 paginated pages
at ~2.4s each, against 1.8s to derive every row. So the only lever is not fetching.

Skipping is CORRECT, not just fast: card-pool.csv is the whole Arena card pool and is
INDEPENDENT of what you own, so the motivating case (`make refresh` after an ingest, which
changes the LIBRARY) cannot change it. What genuinely goes stale is `Legalities` (rotation,
bans, Alchemy rebalances) and the arrival of a new set — hence a time WINDOW rather than a
blanket reuse, plus `--refetch`.

The query has to match too. `--all` and the Standard-only default produce different files,
and reusing a Standard-scoped pool for an `--all` request would freeze the wrong scope —
the shrink guard catches a shrink but cannot see that the file answers a different question.
"""
import csv
import datetime
import os
import re

import build_pool
import pytest


def _pool(path, n=100):
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=build_pool.POOL_HEADER)
        w.writeheader()
        for i in range(n):
            w.writerow({k: "" for k in build_pool.POOL_HEADER}
                       | {"Card Name": f"Card {i}"})


def _stamp(path, days_ago, query, tags="current"):
    """Write a build stamp. `tags` defaults to the tagger's CURRENT fingerprint, which
    is what a stamp written by this version of build_pool holds — pass None for the
    pre-BS2-23 two-line shape, which now means "unknown, rebuild once" (BS3-02)."""
    if tags == "current":
        tags = build_pool.tagger_fingerprint()
    d = (datetime.date.today() - datetime.timedelta(days=days_ago)).isoformat()
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(d + "\n" + (query + "\n" if query is not None else "")
                 + (tags + "\n" if query is not None and tags is not None else ""))


@pytest.fixture
def env(tmp_path, monkeypatch):
    out = tmp_path / "card-pool.csv"
    stamp = tmp_path / "card-pool.build"
    _pool(out)
    monkeypatch.setattr(build_pool, "POOL_PATH", str(out))
    monkeypatch.setattr(build_pool, "POOL_BUILD_STAMP", str(stamp))
    calls = []
    monkeypatch.setattr(build_pool, "fetch_all",
                        lambda q: calls.append(q) or [])
    return {"out": out, "stamp": stamp, "calls": calls, "mp": monkeypatch}


def _run(env, *extra):
    env["mp"].setattr("sys.argv",
                      ["build_pool.py", "--all", "--out", str(env["out"]), *extra])
    return build_pool.main()


class TestReadStamp:
    def test_a_missing_stamp_yields_nothing(self, tmp_path, monkeypatch):
        monkeypatch.setattr(build_pool, "POOL_BUILD_STAMP", str(tmp_path / "absent"))
        assert build_pool.read_stamp() == (None, None, None)

    def test_a_legacy_date_only_stamp_has_no_query(self, tmp_path, monkeypatch):
        p = tmp_path / "s"
        p.write_text("2026-07-01\n")
        monkeypatch.setattr(build_pool, "POOL_BUILD_STAMP", str(p))
        assert build_pool.read_stamp() == ("2026-07-01", None, None)

    def test_a_two_line_stamp_yields_date_and_query(self, tmp_path, monkeypatch):
        """A pre-BS2-23 stamp has no tag fingerprint — it must read as UNKNOWN (None),
        which the freshness check treats as "cannot tell, do not force a rebuild",
        rather than as a mismatch that rebuilds the 15.9k-card pool on every run."""
        p = tmp_path / "s"
        p.write_text("2026-07-01\ngame:arena\n")
        monkeypatch.setattr(build_pool, "POOL_BUILD_STAMP", str(p))
        assert build_pool.read_stamp() == ("2026-07-01", "game:arena", None)

    def test_a_three_line_stamp_yields_the_tag_fingerprint(self, tmp_path, monkeypatch):
        """BS2-23: the third line records tag_synergies.py's content hash, so a
        tag-pattern edit defeats the freshness reuse — K-10 mandates
        `build_pool.py --all` after one, and the reuse made it a silent no-op."""
        p = tmp_path / "s"
        p.write_text("2026-07-01\ngame:arena\nabc123def456\n")
        monkeypatch.setattr(build_pool, "POOL_BUILD_STAMP", str(p))
        assert build_pool.read_stamp() == ("2026-07-01", "game:arena", "abc123def456")

    def test_the_fingerprint_is_content_not_mtime(self, monkeypatch):
        """Stable across calls, and it changes when the tagger's BYTES change. mtime
        would force a full rebuild after every fresh clone, since git stamps all
        files at checkout time in arbitrary order (the F-04 content-not-mtime rule)."""
        a = build_pool.tagger_fingerprint()
        assert a and a == build_pool.tagger_fingerprint()

    def test_a_blank_fingerprint_line_is_unknown_not_a_match(self, tmp_path, monkeypatch):
        """BS11-26: a failed fingerprint was stamped as "", which then compared equal to
        the next failure's "" and reused the pool indefinitely."""
        p = tmp_path / "s"
        p.write_text("2026-07-01\ngame:arena\n\n")
        monkeypatch.setattr(build_pool, "POOL_BUILD_STAMP", str(p))
        assert build_pool.read_stamp() == ("2026-07-01", "game:arena", None)

    def test_the_fingerprint_covers_the_reminder_regex(self, monkeypatch):
        """BS11-26: `tags_for` strips reminder text with lib.REMINDER_RE, which lives in
        lib.py — an edit there re-tags the pool and must defeat the reuse."""
        import re
        import lib
        before = build_pool.tagger_fingerprint()
        monkeypatch.setattr(lib, "REMINDER_RE", re.compile(r"\[[^]]*\]"))
        assert build_pool.tagger_fingerprint() != before

    def test_age_is_computed_from_the_date(self):
        y = (datetime.date.today() - datetime.timedelta(days=3)).isoformat()
        assert build_pool.stamp_age_days(y) == 3
        assert build_pool.stamp_age_days(None) is None
        assert build_pool.stamp_age_days("not-a-date") is None


class TestFreshnessSkip:
    def test_a_fresh_pool_for_the_same_query_is_reused(self, env):
        _stamp(env["stamp"], 0, build_pool.QUERY_ALL)
        assert _run(env) == 0
        assert env["calls"] == [], "a fresh pool must not be re-fetched"

    def test_a_stale_pool_is_rebuilt(self, env):
        _stamp(env["stamp"], build_pool.FRESH_DAYS + 1, build_pool.QUERY_ALL)
        _run(env)
        assert env["calls"] == [build_pool.QUERY_ALL]

    def test_a_DIFFERENT_query_is_never_reused(self, env):
        """Reusing a Standard-scoped pool for an --all request would freeze the wrong
        scope, and the shrink guard cannot see that."""
        _stamp(env["stamp"], 0, build_pool.QUERY_STANDARD)
        _run(env)
        assert env["calls"] == [build_pool.QUERY_ALL]

    def test_a_legacy_stamp_with_no_query_is_never_reused(self, env):
        """Without a recorded query the scope cannot be proven, so rebuild."""
        _stamp(env["stamp"], 0, None)
        _run(env)
        assert env["calls"] == [build_pool.QUERY_ALL]

    def test_a_stamp_with_no_tag_fingerprint_rebuilds_once(self, env):
        """BS3-02. A pre-BS2-23 two-line stamp cannot say whether the pool's Synergies
        match the current tags_for(), and the reuse path returns BEFORE writing a
        stamp — so treating unknown as "reuse" meant the fingerprint could never be
        recorded and no tag edit would ever defeat the reuse again. Unknown rebuilds."""
        _stamp(env["stamp"], 0, build_pool.QUERY_ALL, tags=None)
        _run(env)
        assert env["calls"] == [build_pool.QUERY_ALL]

    def test_an_uncomputable_fingerprint_rebuilds(self, env):
        _stamp(env["stamp"], 0, build_pool.QUERY_ALL)
        env["mp"].setattr(build_pool, "tagger_fingerprint", lambda: "")
        _run(env)
        assert env["calls"] == [build_pool.QUERY_ALL]

    def test_a_changed_tag_fingerprint_rebuilds(self, env):
        _stamp(env["stamp"], 0, build_pool.QUERY_ALL, tags="stale00000000000")
        _run(env)
        assert env["calls"] == [build_pool.QUERY_ALL]

    def test_the_rebuild_records_the_fingerprint_so_the_next_run_reuses(self, env):
        """The half that makes it rebuild ONCE rather than every time: after a build
        the stamp carries the fingerprint, and a second run reuses."""
        _stamp(env["stamp"], 0, build_pool.QUERY_ALL, tags=None)
        # --allow-shrink so the stubbed empty fetch is permitted to land; the point
        # here is the STAMP it writes, not the rows.
        assert _run(env, "--allow-shrink") == 0
        assert build_pool.read_stamp()[2] == build_pool.tagger_fingerprint()
        env["calls"].clear()
        assert _run(env) == 0
        assert env["calls"] == [], "the fingerprint was recorded but not honoured"

    def test_refetch_overrides_freshness(self, env):
        _stamp(env["stamp"], 0, build_pool.QUERY_ALL)
        _run(env, "--refetch")
        assert env["calls"] == [build_pool.QUERY_ALL]

    def test_max_age_zero_always_rebuilds(self, env):
        _stamp(env["stamp"], 0, build_pool.QUERY_ALL)
        _run(env, "--max-age", "0")
        assert env["calls"] == [build_pool.QUERY_ALL]

    def test_a_missing_pool_file_is_rebuilt(self, env):
        _stamp(env["stamp"], 0, build_pool.QUERY_ALL)
        os.unlink(env["out"])
        _run(env)
        assert env["calls"] == [build_pool.QUERY_ALL]

    def test_the_skip_leaves_the_file_untouched(self, env):
        _stamp(env["stamp"], 0, build_pool.QUERY_ALL)
        before = os.path.getmtime(env["out"])
        assert _run(env) == 0
        assert os.path.getmtime(env["out"]) == before


class TestStampContract:
    """The sidecar gained a second line. `deck.pool_staleness_days` reads `[:10]` of the
    stripped file, so the DATE must stay first — this is a cross-module contract."""

    def test_deck_still_reads_the_age_from_a_two_line_stamp(self, tmp_path, monkeypatch):
        import deck
        p = tmp_path / "card-pool.build"
        d = (datetime.date.today() - datetime.timedelta(days=5)).isoformat()
        p.write_text(d + "\ngame:arena\n")
        monkeypatch.setattr(deck, "POOL_BUILD_STAMP", str(p))
        assert deck.pool_staleness_days() == 5

    def test_the_stamp_build_pool_ACTUALLY_WRITES_is_readable_by_deck(self, env):
        """Hand-writing the stamp proves nothing about the WRITE ORDER. Verified: with
        the two lines swapped — query first, date second — every other test here still
        passed while `deck.pool_staleness_days` returned None. A contract test has to
        consume the real producer's output."""
        import deck
        env["mp"].setattr(
            build_pool, "fetch_all",
            lambda q: [{"name": f"C{i}", "type_line": "Creature", "oracle_text": "",
                        "set": "tst", "collector_number": str(i), "rarity": "common",
                        "legalities": {}, "released_at": "2026-01-01", "cmc": 1,
                        "colors": [], "keywords": []} for i in range(500)])
        env["mp"].setattr(build_pool, "POOL_PATH", str(env["out"]))
        assert _run(env) == 0
        env["mp"].setattr(deck, "POOL_BUILD_STAMP", str(env["stamp"]))
        assert deck.pool_staleness_days() == 0, \
            "build_pool must write the DATE on line 1 — deck reads stamp[:10]"
        assert build_pool.read_stamp()[1] == build_pool.QUERY_ALL

    def test_the_live_stamp_is_readable_by_both(self):
        """Whatever shape the committed stamp is in, BOTH readers must cope.

        Deliberately does NOT require a query line: a stamp written before this change
        is date-only, and that is a legitimate state the freshness check handles by
        rebuilding. An earlier draft asserted `date and query` and failed the moment the
        committed date-only stamp was restored — coupling the suite to a transient data
        state rather than to a contract."""
        import deck
        if not os.path.exists(deck.POOL_BUILD_STAMP):
            pytest.skip("no pool stamp in this checkout")
        assert deck.pool_staleness_days() is not None
        date, query, _tags = build_pool.read_stamp()
        assert date, "the date must always be readable — deck reads stamp[:10]"
        assert query is None or isinstance(query, str)


class TestUnreleasedPrintingsStayOutOfThePool:
    """The 2026-08-24 Ingest audit. Scryfall indexes previewed cards immediately and
    `unique=cards` returns the NEWEST printing, so a reprint in a spoiled set became the
    only printing card-pool.csv held — and `deck.py resolve`, the MANDATED source of
    deck-line printings (G-65), emitted it. 114 pool rows carried a future release date;
    109 deck lines across 47 decks named a set three months out; two round-tripped through
    an Arena export into card-library.csv, so ownership recorded it too."""

    def test_both_default_queries_bound_the_release_date(self):
        assert build_pool.RELEASED_ONLY in build_pool.QUERY_ALL
        assert build_pool.RELEASED_ONLY in build_pool.QUERY_STANDARD

    def test_the_bound_is_the_STABLE_now_token_not_a_formatted_date(self):
        """Load-bearing, and the reason the obvious fix is wrong. The freshness reuse
        compares `stamp_query == query`, so a query carrying today's date would differ
        every day and force a full ~4-minute refetch on every `make refresh` — a
        correctness fix turned into a permanent tax, which is how a signal becomes one an
        operator waves through."""
        assert build_pool.RELEASED_ONLY == "date<=now"
        for q in (build_pool.QUERY_ALL, build_pool.QUERY_STANDARD):
            assert not re.search(r"\d{4}-\d{2}-\d{2}", q), q

    def test_a_custom_query_is_NOT_rewritten(self, env, monkeypatch):
        """`--query` is an explicit request for a scope; silently editing it would defeat
        the reason to pass one. Documented at RELEASED_ONLY, pinned here."""
        _stamp(env["stamp"], 0, "whatever")
        _run(env, "--query", "game:arena set:eoe", "--allow-shrink")
        assert env["calls"] == ["game:arena set:eoe"]

    def test_the_default_query_reaching_the_fetcher_carries_the_bound(self, env):
        _stamp(env["stamp"], build_pool.FRESH_DAYS + 1, build_pool.QUERY_ALL)
        _run(env, "--allow-shrink")
        assert env["calls"] == [build_pool.QUERY_ALL]
        assert "date<=now" in env["calls"][0]


class TestNoiseFloorScoresTheCorpusBeingTagged:
    """The pool's keyword noise floor was judged by card-mana.csv — a file `make refresh`
    rebuilds one step LATER.

    `make refresh` runs build_pool at step 2 and build_mana at step 3, and that order is a
    real dependency (build_mana --pool reads card-pool.csv, G-13). But `tags_for` reached
    card-mana.csv through `is_noise_keyword`, so the pool was scored against the PREVIOUS
    cycle's population. The guard is `0 < freq.get(k, 0) <= _NOISE_MAX_CARDS`, so a keyword
    the stale file has never seen reads as frequency 0 — NOT noise — and every keyword
    unique to a card added in that same run earned a bare tag for at least one cycle.

    It did not reliably self-correct: build_pool's reuse guard keys on the tagger
    fingerprint, which deliberately does not hash card-mana.csv (a derived file's hash
    would change on every mana rebuild and the reuse would never fire), so on any cadence
    faster than the freshness window the stale tags persisted until a tagger edit forced a
    rebuild. Measured on the 2026-09-09 refresh: `halflingcycling` and `designed only for
    killing` (0 -> 1) and `undying` (2 -> 1, K-08's DFC double-count) all flipped only on
    the second derive.
    """

    def test_frequencies_count_DISTINCT_CARDS(self):
        """The unit `keyword_frequencies` uses, and K-08's trap in the other direction: a
        per-ROW tally lets one card clear a floor meant to need two."""
        cards = [{"name": "A", "keywords": ["Flying", "Zorp"]},
                 {"name": "B", "keywords": ["Flying"]},
                 {"name": "C // D", "keywords": ["Zorp"]},
                 {"name": "", "keywords": ["Ignored"]}]
        freq, corpus = build_pool.corpus_keyword_frequencies(cards)
        assert freq == {"flying": 2, "zorp": 2}
        assert corpus == 3, "the unnamed entry must not inflate the corpus"

    def test_a_keyword_UNKNOWN_to_card_mana_is_still_scored(self):
        """The bug itself. Under the old path this keyword scored frequency 0 against
        card-mana.csv, which reads as not-noise, and the bare tag shipped."""
        import tag_synergies as ts
        row = {"Type": "Instant", "Card Text": ""}
        big = ts._NOISE_MIN_CORPUS + 1
        assert "zorpcycling" not in ts.tags_for(row, ["Zorpcycling"], {"zorpcycling": 1}, big)
        assert "zorpcycling" in ts.tags_for(row, ["Zorpcycling"], {"zorpcycling": 2}, big)

    def test_a_corpus_too_small_to_judge_does_NOT_suppress(self):
        """`_NOISE_MIN_CORPUS` degrades to emitting rather than to a confident wrong
        answer, which is what makes it safe to hand the floor a narrower corpus. The
        default (Standard-only) build measured 4,887 cards on 2026-09-09 against a 5,000
        floor, so it sits just BELOW and its bare keyword tags are unfiltered."""
        import tag_synergies as ts
        row = {"Type": "Instant", "Card Text": ""}
        small = ts._NOISE_MIN_CORPUS - 1
        assert "zorpcycling" in ts.tags_for(row, ["Zorpcycling"], {"zorpcycling": 1}, small)

    def test_an_INDEXED_keyword_never_consulted_the_corpus_either_way(self):
        """`is_noise_keyword` short-circuits on a declared mechanic before any frequency
        read, which is why the 218 indexed keywords were never exposed to the lag — and
        why `recruit`/`storied` stopped being exposed the moment they were indexed."""
        import tag_synergies as ts
        row = {"Type": "Creature — Bird", "Card Text": ""}
        assert "flying" in ts.tags_for(row, ["Flying"], {"flying": 1},
                                       ts._NOISE_MIN_CORPUS + 1)

    def test_the_defaults_are_UNCHANGED_for_the_single_card_callers(self):
        """`wishlist.py` and `app.py` tag one card with no corpus of their own, and the
        library merge's universe IS card-mana.csv (INV-02). Passing nothing must still
        read the mana file, or this fix silently re-scopes three other callers."""
        import tag_synergies as ts
        assert "evasion" in ts.tags_for({"Type": "Creature — Bird", "Card Text": ""},
                                        ["Flying"])

    def test_the_corpus_REACHES_row_for(self, monkeypatch):
        """The wiring anchor. A pure-function fix nothing calls is the G-40 shape this
        module has paid for repeatedly — `row_for` must actually thread the corpus, or
        every assertion above is true and the pool is still scored by card-mana.csv."""
        import tag_synergies as ts
        seen = {}

        def spy(row, keywords=None, freq=None, corpus=None):
            seen["freq"], seen["corpus"] = freq, corpus
            return []

        monkeypatch.setattr(build_pool, "tags_for", spy)
        build_pool.row_for({"name": "X", "keywords": ["Zorp"], "type_line": "Creature",
                            "oracle_text": ""}, {"zorp": 1}, 9999)
        assert seen == {"freq": {"zorp": 1}, "corpus": 9999}, (
            "row_for dropped the corpus — the pool is still judged by card-mana.csv")


class TestOrphanReport:
    """A refetch that MOVES an owned printing used to land silently and leave INV-01b red
    with no hint why (G-79, 2026-12-01, MBC). `orphan_report` names each library row and
    deck line the new pool no longer carries, with the repair commands."""

    def _lib(self, tmp_path, set_code):
        p = tmp_path / "lib.csv"
        p.write_text("Card Name,Type,Card Text,Color(s),Synergies,Set Code,Collector #,Quantity Owned\n"
                     f"Oracle of the Alpha,,,,,{set_code},64,1\n", encoding="utf-8")
        return str(p)

    def _decks(self, tmp_path, line):
        d = tmp_path / "decks" / "103-x"
        d.mkdir(parents=True)
        (d / "deck.txt").write_text(f"#: name: X\n{line}\n", encoding="utf-8")
        return str(tmp_path / "decks")

    CARDS = [{"name": "Oracle of the Alpha", "set": "ydmu", "collector_number": "4"}]

    def test_names_library_row_and_deck_line(self, tmp_path):
        out = build_pool.orphan_report(self.CARDS, self._lib(tmp_path, "MBC"),
                                       self._decks(tmp_path, "1 Oracle of the Alpha (MBC) 64"))
        text = "\n".join(out)
        assert "Oracle of the Alpha (MBC) 64 -> (YDMU) 4" in text
        assert "deck:" in text and "(MBC) 64" in text
        assert "enrich.py --repoint" in text and "resolve --fix" in text

    def test_quiet_when_every_printing_is_held(self, tmp_path):
        assert build_pool.orphan_report(self.CARDS, self._lib(tmp_path, "YDMU"),
                                        self._decks(tmp_path, "1 Oracle of the Alpha (YDMU) 4")) == []


class TestRefetchStalenessWarning:
    """G-79: on a set's release day Scryfall's search cache served a pre-release copy and the
    refetch silently rebuilt the OLD pool. The signature is a refetch whose card set and
    newest release date are unchanged (2026-12-14)."""

    def test_an_identical_refetch_warns(self):
        lines = build_pool.refetch_staleness_warning(True, {"A", "B"}, {"A", "B"},
                                                     "2026-12-01", "2026-12-01")
        assert lines and "G-79" in lines[0]

    def test_a_refetch_with_anything_new_is_quiet(self):
        assert build_pool.refetch_staleness_warning(True, {"A"}, {"A", "B"}, "x", "x") == []
        assert build_pool.refetch_staleness_warning(True, {"A"}, {"A"},
                                                    "2026-12-01", "2026-12-14") == []

    def test_an_ordinary_reuse_or_first_build_is_quiet(self):
        assert build_pool.refetch_staleness_warning(False, {"A"}, {"A"}, "x", "x") == []
        assert build_pool.refetch_staleness_warning(True, set(), {"A"}, "", "x") == []
