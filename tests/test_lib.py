"""Unit tests for scripts/lib.py — the shared primitives every tool routes through.

These pin the exact edge cases behind the F1/F2 (color parsing) and F6 (DFC
ownership) fixes, plus the atomic-write safety net, so a refactor can't regress them
without a red test (the static/behavioural check_* gates cover the same ground at
the integration level; this is the fast, isolated layer)."""
import csv
import json
import os

import pytest

import lib


class TestCardColors:
    def test_colorless_is_empty(self):
        # The F1 trap: "Colorless" contains an R, so a naive parse read it as {'R'}.
        assert lib.card_colors("Colorless") == set()

    def test_slash_gold(self):
        assert lib.card_colors("B/G") == {"B", "G"}

    def test_five_color(self):
        assert lib.card_colors("W/U/B/R/G") == set("WUBRG")

    def test_mono(self):
        assert lib.card_colors("U") == {"U"}

    def test_blank_and_none(self):
        assert lib.card_colors("") == set()
        assert lib.card_colors(None) == set()


class TestColorMatches:
    """The --color FILTER primitive (broad-scan BS-10). Its predecessor was a raw
    substring test in query/pool/wishlist, so `--color R` matched every Colorless
    card ("r" in "colorless" — the F1 trap as a filter)."""

    def test_colorless_card_does_not_match_R(self):
        assert not lib.color_matches("Colorless", "R")

    def test_gold_card_matches_either_color(self):
        assert lib.color_matches("B/R", "R")
        assert lib.color_matches("B/R", "B")

    def test_multi_letter_needle_requires_all(self):
        assert lib.color_matches("B/R", "BR")
        assert not lib.color_matches("B/R", "BRW")

    def test_colorless_needle_matches_only_colorless(self):
        assert lib.color_matches("Colorless", "colorless")
        assert not lib.color_matches("B", "colorless")

    def test_no_needle_is_no_filter(self):
        assert lib.color_matches("B", None)
        assert lib.color_matches("Colorless", "")

    def test_colorless_is_subset_of_everything(self):
        # A colorless identity must be castable in every deck.
        assert lib.card_colors("Colorless").issubset(set())
        assert lib.card_colors("Colorless").issubset({"W", "U"})


class TestColorWithin:
    """The --within SUBSET filter (DD-4) — "castable in a deck of these colors", the
    from-scratch draft survey question color_matches' superset semantics cannot ask:
    `--color WRG` returned five-color cards on both 2026-08-21 drafts."""

    def test_five_color_card_does_not_fit_naya(self):
        assert not lib.color_within("W/U/B/R/G", "WRG")

    def test_mono_and_guild_cards_fit_their_shard(self):
        assert lib.color_within("R", "WRG")
        assert lib.color_within("W/R", "WRG")
        assert lib.color_within("W/R/G", "WRG")

    def test_off_color_card_does_not_fit(self):
        assert not lib.color_within("U", "WRG")
        assert not lib.color_within("B/G", "WRG")

    def test_colorless_fits_any_deck(self):
        assert lib.color_within("Colorless", "WRG")
        assert lib.color_within("Colorless", "U")

    def test_the_naive_substring_trap_stays_dead(self):
        # "colorless" contains the letter r — set semantics, never substring (BS-10).
        assert lib.color_within("Colorless", "R")
        assert not lib.color_within("R", "colorless")

    def test_no_needle_is_no_filter(self):
        assert lib.color_within("B/R", None)
        assert lib.color_within("B/R", "")


class TestOwnedQty:
    IDX = {"fable of the mirror-breaker": 2, "llanowar elves": 4}

    def test_dfc_resolves_by_front_face(self):
        # Library keys a DFC under its front name; the pool/wishlist pass the full name.
        assert lib.owned_qty(self.IDX, "Fable of the Mirror-Breaker // Reflection of Kiki-Rikki") == 2

    def test_plain_front_name(self):
        assert lib.owned_qty(self.IDX, "Llanowar Elves") == 4

    def test_unowned_is_zero_not_none(self):
        assert lib.owned_qty(self.IDX, "Nonexistent Card") == 0

    def test_case_insensitive(self):
        assert lib.owned_qty(self.IDX, "LLANOWAR ELVES") == 4

    def test_deck_owned_helper_resolves_a_dfc_by_front_face(self):
        """deck.owned() must resolve a FULL `A // B` deck line to the library's front name.

        Regression: deck.owned() did a bare dict lookup and returned "not in library",
        allow-listed in check_dfc.py on the claim that deck-file names are always
        front-face. `deck.py resolve` falsifies that — it emits the full name, because
        that is how the pool keys a DFC and how Arena exports one — so a deck built by
        resolve reported its own OWNED double-faced card as missing (deck 45a said it
        about Norman Osborn) while lib.owned_qty had it right all along.
        """
        import deck
        qty, found = deck.owned(self.IDX, "Fable of the Mirror-Breaker // Reflection of Kiki-Rikki")
        assert (qty, found) == (2, True)
        # and the plain / unowned paths still behave
        assert deck.owned(self.IDX, "Llanowar Elves") == (4, True)
        assert deck.owned(self.IDX, "Nonexistent Card") == (0, False)


class TestBackupPath:
    def test_sortable_and_unique(self):
        a = lib.backup_path("/tmp/x.csv")
        assert a.startswith("/tmp/x.csv.") and a.endswith(".bak")

    def test_collision_suffix_sorts_after(self, tmp_path):
        # A same-timestamp collision must get a suffix that sorts AFTER the base name
        # (audit F22), so "newest by name" stays correct.
        target = str(tmp_path / "x")
        base = lib.backup_path(target)
        open(base, "w").close()
        # Force the collision path by reusing the same stamp portion.
        stamp = base[len(target) + 1:-4]
        collide = f"{target}.{stamp}.bak"
        assert collide == base  # sanity: we reconstructed the exact name
        nxt = lib.backup_path(target)
        # a fresh call returns a name >= the existing one lexically (monotonic)
        assert nxt >= base


class TestAtomicWrite:
    def test_writes_and_backs_up(self, tmp_path):
        p = tmp_path / "data.csv"
        p.write_text("original\n", encoding="utf-8")
        lib.atomic_write(str(p), lambda fh: fh.write("new\n"))
        assert p.read_text(encoding="utf-8") == "new\n"
        baks = list(tmp_path.glob("data.csv.*.bak"))
        assert len(baks) == 1 and baks[0].read_text(encoding="utf-8") == "original\n"

    def test_no_backup_flag(self, tmp_path):
        p = tmp_path / "data.csv"
        p.write_text("original\n", encoding="utf-8")
        lib.atomic_write(str(p), lambda fh: fh.write("new\n"), backup=False)
        assert not list(tmp_path.glob("data.csv.*.bak"))

    def test_failed_write_leaves_original(self, tmp_path):
        p = tmp_path / "data.csv"
        p.write_text("original\n", encoding="utf-8")

        def boom(fh):
            raise RuntimeError("mid-write failure")

        try:
            lib.atomic_write(str(p), boom)
        except RuntimeError:
            pass
        assert p.read_text(encoding="utf-8") == "original\n"  # untouched
        assert not list(tmp_path.glob("*.tmp"))  # temp cleaned up


class TestDistinctiveness:
    # A small hand-built pool model: idf per tag, the tribe-tag set, and pool size.
    IDF = {"etb": 1.6, "tokens": 1.7, "sacrifice": 2.0, "landcycling": 7.0,
           "Case": 7.2, "Human": 1.9, "Bear": 6.0}
    TRIBES = {"Human", "Bear"}
    N = 15000

    def score(self, tags):
        return lib.distinctiveness_score(tags, self.IDF, self.TRIBES, self.N)

    def test_vanilla_tribe_only_is_zero(self):
        # Grizzly Bears: a bare creature type is identity, not a distinctive ability.
        assert self.score(["Bear"]) == 0.0

    def test_evergreen_only_is_zero(self):
        # A french-vanilla body (only an evergreen keyword) has no distinctive ability.
        assert self.score(["flying", "trample"]) == 0.0

    def test_empty_is_zero(self):
        assert self.score([]) == 0.0

    def test_rare_mechanic_outscores_generic(self):
        generic = self.score(["etb", "tokens"])
        rare = self.score(["landcycling", "etb"])
        assert 0.0 < generic < rare <= 10.0

    def test_rarest_two_drive_the_score(self):
        # Adding a common tag to a card that already has a rare one shouldn't dilute it
        # much — the top-2 mean is driven by the rarest abilities, not the average.
        just_rare = self.score(["landcycling", "Case"])
        with_filler = self.score(["landcycling", "Case", "etb", "tokens", "sacrifice"])
        assert with_filler == just_rare  # top-2 unchanged by generic filler

    def test_tribe_excluded_from_ability_score(self):
        # A rare TRIBE (Bear idf 6.0) must NOT count as a distinctive ability — only the
        # mechanic tags do, so this scores off 'etb' alone, not off 'Bear'.
        assert self.score(["Bear", "etb"]) == self.score(["etb"])

    def test_bounds_and_empty_model(self):
        for tags in (["landcycling"], ["Case", "etb"], ["etb"]):
            assert 0.0 <= self.score(tags) <= 10.0
        # No pool model → neutral 0.0, never a crash.
        assert lib.distinctiveness_score(["landcycling"], {}, set(), 0) == 0.0


class TestStructuralDistinctiveness:
    """The oracle-text-shape signal that rescues cards the tag metric mis-reads."""

    def test_vanilla_and_keyword_only_low(self):
        assert lib.structural_distinctiveness("") == 0.0
        assert lib.structural_distinctiveness("Trample") <= 1.0

    def test_plain_etb_stays_low(self):
        # A plain ETB token/lifegain body is generic — the enters-lookahead skips it.
        assert lib.structural_distinctiveness(
            "When this creature enters, create a 1/1 white Soldier creature token.") <= 2.0
        assert lib.structural_distinctiveness(
            "When this creature enters, you gain 3 life.") <= 2.0

    def test_bare_mana_ability_excluded(self):
        # A mana dork's "{T}: Add {G}" is generic, not a distinctive activated ability.
        assert lib.structural_distinctiveness("{T}: Add {G}.") <= 1.0

    def test_unusual_trigger_scores_high(self):
        rich = lib.structural_distinctiveness(
            "When this creature dies, destroy target permanent and return target "
            "nonlegendary permanent card from your graveyard to the battlefield.")
        plain = lib.structural_distinctiveness(
            "When this creature enters, create a 1/1 token.")
        assert rich > plain and rich >= 4.0

    def test_copy_engine_scores_high(self):
        # Thousand-Year Storm's shape: a "whenever you cast" trigger + a copy effect.
        assert lib.structural_distinctiveness(
            "Whenever you cast an instant or sorcery spell, copy it for each spell "
            "cast before it this turn.") >= 4.0

    def test_real_activated_ability_counts(self):
        assert lib.structural_distinctiveness(
            "{2}, {T}, Sacrifice this artifact: Draw a card.") >= 3.0

    def test_bounds(self):
        for txt in ("", "Flying", "{T}: Add {C}.",
                    "Whenever you cast a spell, draw a card. Choose one — instead you may "
                    "search your library. As long as you control it, spells cost less."):
            assert 0.0 <= lib.structural_distinctiveness(txt) <= 10.0


class TestCardDistinctivenessMax:
    """card_distinctiveness takes the MAX of tag-rarity and structural — only RAISES."""

    def test_text_omitted_is_tag_only(self):
        # Backward-compatible: no text → tag-only score (structural term is 0).
        assert lib.card_distinctiveness(["Bear"]) == lib.card_distinctiveness(["Bear"], "")

    def test_structural_rescues_mistagged(self):
        rescue_text = ("When this creature dies, destroy target permanent and return "
                       "target card from your graveyard to the battlefield.")
        tag_only = lib.card_distinctiveness(["etb", "tokens"], "")
        combined = lib.card_distinctiveness(["etb", "tokens"], rescue_text)
        assert combined >= 4.0 and combined >= tag_only

    def test_never_lowers(self):
        # Whatever the structure, the combined score is >= the tag-only score.
        for text in ("", "Flying", "{T}: Add {G}."):
            assert (lib.card_distinctiveness(["landcycling", "etb"], text)
                    >= lib.card_distinctiveness(["landcycling", "etb"], ""))


class TestCreatureSubtypes:
    def test_creature_line_yields_tribes(self):
        assert lib._creature_subtypes("Creature — Human Warrior") == {"Human", "Warrior"}

    def test_noncreature_subtype_excluded(self):
        # Equipment/Aura are mechanics we WANT to keep as ability tags, so the tribe set
        # must not swallow them (only Creature-line subtypes are tribes).
        assert lib._creature_subtypes("Artifact — Equipment") == set()
        assert lib._creature_subtypes("Enchantment — Aura") == set()

    def test_dfc_both_faces(self):
        got = lib._creature_subtypes("Creature — Elf Druid // Creature — Beast")
        assert got == {"Elf", "Druid", "Beast"}


class TestWriteRows:
    def test_roundtrip_canonical_header(self, tmp_path):
        p = tmp_path / "lib.csv"
        rows = [{"Card Name": "Shock", "Type": "Instant", "Card Text": "Deal 2",
                 "Color(s)": "R", "Synergies": "burn", "Set Code": "M19",
                 "Collector #": "156", "Quantity Owned": "4", "StrayKey": "ignored"}]
        lib.write_rows(rows, str(p))
        with open(p, newline="", encoding="utf-8") as fh:
            got = list(csv.DictReader(fh))
        assert got[0]["Card Name"] == "Shock"
        assert "StrayKey" not in got[0]  # only canonical columns emitted
        assert list(got[0].keys()) == lib.HEADER

    def test_refuses_a_derived_file(self, tmp_path):
        # A pool-shaped CSV must not be rewritten with the 8 library columns — that
        # silently drops Rarity / Legalities / Released (audit F-02).
        p = tmp_path / "card-pool.csv"
        p.write_text("Card Name,Type,Card Text,Color(s),Synergies,Set Code,"
                     "Collector #,Rarity,Legalities,Released\nShock,Instant,,R,burn,"
                     "M19,156,Common,standard,2018-07-13\n", encoding="utf-8")
        assert lib.csv_schema_error(str(p))
        with pytest.raises(lib.WrongSchema):
            lib.write_rows([{"Card Name": "Shock"}], str(p))
        # ...and the file is untouched.
        assert "Legalities" in p.read_text(encoding="utf-8").splitlines()[0]

    def test_an_older_prefix_of_the_same_schema_may_be_rebuilt(self, tmp_path):
        """BS11-21: a pool built before Power/Toughness existed was refused by its own
        builder ("would DROP columns") — the rebuild G-21 tells you to run."""
        pool_header = ["Card Name", "Type", "Card Text", "Color(s)", "Synergies",
                       "Set Code", "Collector #", "Rarity", "Legalities", "Released",
                       "Power", "Toughness"]
        old = tmp_path / "card-pool.csv"
        old.write_text(",".join(pool_header[:10]) + "\n", encoding="utf-8")
        assert lib.csv_schema_error(str(old), pool_header) is None
        # ...but the library beside it is still refused by the pool writer, and the
        # pool by a library writer (they diverge at column 8).
        library = tmp_path / "card-library.csv"
        library.write_text(",".join(lib.HEADER) + "\n", encoding="utf-8")
        assert lib.csv_schema_error(str(library), pool_header)
        assert lib.csv_schema_error(str(old))
        # ...and a one-column file that happens to share the first name.
        stub = tmp_path / "stub.csv"
        stub.write_text("Card Name\n", encoding="utf-8")
        assert lib.csv_schema_error(str(stub), pool_header)

    def test_allows_missing_empty_and_matching_targets(self, tmp_path):
        missing = tmp_path / "new.csv"
        assert lib.csv_schema_error(str(missing)) is None
        empty = tmp_path / "empty.csv"
        empty.write_text("", encoding="utf-8")
        assert lib.csv_schema_error(str(empty)) is None      # a fresh mkstemp target
        matching = tmp_path / "lib.csv"
        matching.write_text(",".join(lib.HEADER) + "\n", encoding="utf-8")
        assert lib.csv_schema_error(str(matching)) is None


class TestCardPower:
    """Magic prints `*`, `1+*`, `X` as often as `4`; coercing those would invent facts."""

    def test_numeric(self):
        assert lib.card_power("4") == 4
        assert lib.card_power(0) == 0
        assert lib.card_power(" 7 ") == 7

    def test_non_numeric_is_none(self):
        for v in ("*", "1+*", "X", "∞", "*+1", ""):
            assert lib.card_power(v) is None, v

    def test_none_and_missing(self):
        assert lib.card_power(None) is None


class TestPrimaryTypeHasOneDefinition:
    """`build_gallery.py` carried its own copy of `_primary_type` with the identical
    back-face bug, and it went on mis-typing the gallery's breakdown for as long as the
    copy existed — a fix applied to one definition cannot reach the other. The wiring is
    the half a pure-function test structurally cannot see (the recurring failure shape
    here), so this asserts both callers resolve to lib's object, not merely that they
    agree today."""

    def test_deck_and_gallery_both_use_libs_definition(self):
        import deck
        import build_gallery
        assert deck._primary_type is lib.primary_type
        assert build_gallery._primary_type is lib.primary_type

    def test_the_back_face_never_decides_the_type(self):
        assert lib.primary_type("Legendary Creature — God // Land") == "Creature"
        assert lib.primary_type("Legendary Artifact // Legendary Artifact Land") == "Artifact"

    def test_a_real_land_front_is_still_a_land(self):
        assert lib.primary_type("Land — Town // Sorcery — Adventure") == "Land"

    def test_missing_and_empty(self):
        assert lib.primary_type("") == "Other"
        assert lib.primary_type(None) == "Other"


class TestBackupSelection:
    """`backup_path` writes a creation-ordered name; `latest_backup` reads it back.

    They are two halves of one scheme and must agree, because the obvious reader —
    `max(..., key=getmtime)` — is WRONG for a file made by `shutil.copy2`: copy2 copies
    the SOURCE's mtime, so a `.bak`'s mtime is when its contents were written, not when
    the backup was taken. The two orders diverge the moment anything restores an old
    file, which is exactly what `app.py`'s revert does (broad-scan F-04)."""

    def test_stamp_parses_with_and_without_the_collision_counter(self):
        assert lib.backup_stamp("card-library.csv.20260731-225802-123456.bak") == \
            ("20260731-225802-123456", "")
        assert lib.backup_stamp("card-library.csv.20260731-225802-1234560001.bak") == \
            ("20260731-225802-123456", "0001")

    def test_a_name_outside_the_scheme_has_no_stamp(self):
        assert lib.backup_stamp("card-library.csv.2026-07-31.bak") is None
        assert lib.backup_stamp("") is None

    def test_newest_is_by_creation_stamp(self):
        assert lib.latest_backup([
            "x.20260731-225802-000001.bak",
            "x.20260731-225802-000002.bak",
            "x.20260731-225801-999999.bak"]) == "x.20260731-225802-000002.bak"

    def test_the_collision_counter_sorts_after_its_base(self):
        # backup_path places the counter so it still sorts AFTER the collision-free name.
        assert lib.latest_backup([
            "x.20260731-225802-000001.bak",
            "x.20260731-225802-0000010001.bak"]) == "x.20260731-225802-0000010001.bak"

    def test_a_stamped_name_beats_an_unstamped_one(self):
        assert lib.latest_backup(
            ["x.legacy.bak", "x.20260731-225802-000001.bak"]) == "x.20260731-225802-000001.bak"

    def test_empty_returns_none(self):
        assert lib.latest_backup([]) is None
        assert lib.latest_backup(None) is None

    def test_prune_keeps_the_newest_by_stamp_and_ignores_unstamped(self, tmp_path):
        """`prune_backups` (Builder project files only, 2026-12-14) reads the same stamp
        `latest_backup` does, so the one it keeps last is the one a revert would pick."""
        t = tmp_path / "build.json"
        t.write_text("{}")
        names = [f"build.json.20261214-0000{i:02d}-000000.bak" for i in range(5)]
        for n in names:
            (tmp_path / n).write_text("x")
        (tmp_path / "build.json.legacy.bak").write_text("x")
        assert lib.prune_backups(str(t), 2) == 3
        left = sorted(p.name for p in tmp_path.glob("*.bak"))
        assert left == ["build.json.20261214-000003-000000.bak",
                        "build.json.20261214-000004-000000.bak", "build.json.legacy.bak"]
        with pytest.raises(ValueError):
            lib.prune_backups(str(t), 0)

    def test_revert_save_revert_restores_the_pre_save_state(self, tmp_path):
        """The end-to-end sequence that made mtime selection wrong. Under the old
        `max(..., key=getmtime)` the second revert restored the state the FIRST revert had
        already discarded — silently re-applying the change the user just undid."""
        import os
        import shutil
        target = tmp_path / "lib.csv"
        target.write_text("v0\n")

        def save(v):
            shutil.copy2(target, lib.backup_path(str(target)))
            target.write_text(f"v{v}\n")

        def revert():
            baks = [str(p) for p in tmp_path.iterdir() if p.name.endswith(".bak")]
            newest = lib.latest_backup(baks)
            shutil.copy2(target, lib.backup_path(str(target)))   # revert is itself undoable
            shutil.copy2(newest, target)

        save(1)
        save(2)
        revert()
        assert target.read_text() == "v1\n"
        save(3)
        revert()
        assert target.read_text() == "v1\n"      # the pre-save-3 state, not the discarded v2
        assert os.path.exists(target)


class TestOwnedQtyExplicitZero:
    """BS4-19: `index.get(nl) or index.get(front, 0)` treated a stored count of a real 0
    as ABSENT and fell through to the front-face key. `import_collection --zero-missing`
    writes exactly that, and INV-01 permits it. `card_power` in the same file documents
    this trap for a printed power of 0; quantity had not had the lesson applied."""

    def test_an_explicit_zero_is_returned_not_treated_as_missing(self):
        idx = {"life // death": 0, "life": 4}
        # The full name says you own NONE. Falling through would answer 4 — a different
        # card's count.
        assert lib.owned_qty(idx, "Life // Death") == 0

    def test_the_front_fallback_still_works_when_the_full_name_is_absent(self):
        assert lib.owned_qty({"life": 3}, "Life // Death") == 3

    def test_a_missing_card_is_zero(self):
        assert lib.owned_qty({}, "Nonesuch") == 0

    def test_a_real_count_is_unchanged(self):
        assert lib.owned_qty({"shock": 4}, "Shock") == 4


class TestPoolAbilityModelCacheIsKeyed:
    """BS6-08. It memoized on a bare `if _cache:`, so the FIRST call won permanently —
    a pool rebuilt inside a long-lived process served the old model, and a first call
    made before the pool existed pinned the EMPTY model for the life of the process.
    That second case is a silent degradation: `card_distinctiveness` falls back to the
    structural term alone and `cuts`' Uq co-signal flattens with nothing printed."""

    def test_the_live_model_is_populated(self):
        _idf, _tribes, n = lib.pool_ability_model()
        assert n > 0, "no pool — the rest of this class cannot distinguish cache from data"

    def test_repointing_the_pool_invalidates(self, monkeypatch):
        before = lib.pool_ability_model()[2]
        monkeypatch.setattr(lib, "_POOL_CSV", "/nonexistent/card-pool.csv")
        assert lib.pool_ability_model()[2] == 0, "stale model served after the file moved"
        monkeypatch.undo()
        assert lib.pool_ability_model()[2] == before

    def test_cache_clear_is_exposed(self):
        lib.pool_ability_model.cache_clear()
        assert lib.pool_ability_model()[2] > 0

class TestCollectionStamp:
    """The freshness stamp behind `lib.collection_stamp_note` — the fact the CSVs
    cannot hold (WHEN counts were last exact; mtime lies per F-04). Three states:
    never reconciled, stale, fresh."""

    def test_absent_stamp_says_never_reconciled(self, tmp_path):
        note = lib.collection_stamp_note(path=str(tmp_path / "none.json"))
        assert note and "never been exactly reconciled" in note

    def test_fresh_stamp_is_silent(self, tmp_path):
        p = str(tmp_path / "s.json")
        lib.write_collection_stamp(2500, path=p)
        assert lib.collection_stamp_note(path=p) is None

    def test_old_stamp_names_its_age(self, tmp_path):
        import datetime as dt, json
        p = tmp_path / "s.json"
        old = (dt.date.today() - dt.timedelta(days=45)).isoformat()
        p.write_text(json.dumps({"reconciled": old, "rows": 1, "tool": "t"}),
                     encoding="utf-8")
        note = lib.collection_stamp_note(path=str(p))
        assert note and "45 days ago" in note

    def test_a_non_object_stamp_degrades_to_never_not_a_crash(self, tmp_path):
        """BS11-30: valid JSON that is not an object raised AttributeError past the
        except — into every craft-cost surface that prints this note."""
        p = tmp_path / "s.json"
        p.write_text('["2026-01-01"]', encoding="utf-8")
        note = lib.collection_stamp_note(path=str(p))
        assert note and "never been exactly reconciled" in note

    def test_a_future_dated_stamp_does_not_read_fresh(self, tmp_path):
        """BS11-30: a negative age read as fresh forever."""
        import datetime as dt, json
        p = tmp_path / "s.json"
        future = (dt.date.today() + dt.timedelta(days=400)).isoformat()
        p.write_text(json.dumps({"reconciled": future}), encoding="utf-8")
        assert lib.collection_stamp_note(path=str(p))

    def test_a_corrupt_stamp_degrades_to_never(self, tmp_path):
        p = tmp_path / "s.json"
        p.write_text("{not json", encoding="utf-8")
        note = lib.collection_stamp_note(path=str(p))
        assert note and "never been exactly reconciled" in note



class TestLandProduction:
    """`lib.land_production` (BS8-01/02): what a land PRODUCES, from its text — the one
    reader behind every colour-source count and the manabase recommender."""


    def test_any_combination_and_different_colors_are_any_colour(self):
        """Until 2026-10-06 these spellings produced NOTHING (the plural has no "any"
        after "of"), so Key to the Archive and Firemind Vessel read as colourless."""
        for t in ("{T}: Add two mana in any combination of colors.",
                  "{T}: Add two mana of different colors.",
                  "{2}, {T}: Choose a color. Add an amount of mana of that color equal to "
                  "your devotion to that color."):
            p = lib.land_production(t)
            assert (p["free"] | p["conditional"]) == set("WUBRG"), t

    def test_a_chosen_color_is_choose_once(self):
        p = lib.land_production("As this land enters, choose up to two colors.\n"
                                "{T}: Add one mana of a chosen color.")
        assert p["chosen"] == set("WUBRG")

    def test_board_dependent_colour_is_not_free(self):
        """Plaza of Heroes / Mox Amber / Vivid read as free rainbow sources (or nothing);
        what they make depends on the battlefield, so they go to `board`, never `free`."""
        for t in ("{T}: For each color among permanents you control, add one mana of that "
                  "color.",
                  "{T}: Add one mana of any color among legendary creatures you control."):
            p = lib.land_production(t)
            assert p["free"] == set() and p["board"] == set("WUBRG"), t
    def test_any_colour_no_extra_cost_is_free_in_all_five(self):
        p = lib.land_production("{T}: Add one mana of any color.", "Colorless")
        assert p["free"] == set("WUBRG") and p["any"] and not p["conditional"]

    def test_extra_mana_cost_is_conditional_not_free(self):
        p = lib.land_production("{T}: Add {C}.\n{1}, {T}: Add one mana of any color.",
                                "Colorless")
        assert p["free"] == set() and p["conditional"] == set("WUBRG") and p["any"]

    def test_spend_only_is_restricted_and_identity_cannot_launder_it(self):
        p = lib.land_production(
            "{T}: Add {C}.\n{T}: Add {B}. Spend this mana only to cast a creature spell.", "B")
        assert p["restricted"] == {"B"} and "B" not in p["free"]

    def test_paying_life_is_a_real_source(self):
        p = lib.land_production("{T}, Pay 1 life: Add one mana of any color.", "Colorless")
        assert p["free"] == set("WUBRG")

    def test_basic_fetch_is_flagged_and_produces_nothing_itself(self):
        p = lib.land_production("{T}, Sacrifice this land: Search your library for a basic "
                                "land card, put it onto the battlefield tapped, then shuffle.",
                                "Colorless")
        assert p["fetch"] and p["free"] == set() and not p["any"]

    def test_reminder_text_does_not_make_a_treasure_maker_a_rainbow_land(self):
        p = lib.land_production("{T}: Add {G}.\n{2}, {T}: Create a Treasure token. (It's an "
                                "artifact with \"{T}, Sacrifice this artifact: Add one mana "
                                "of any color.\")", "G")
        assert p["free"] == {"G"} and not p["any"]

    def test_identity_is_the_fallback_for_blank_text(self):
        assert lib.land_production("", "R/G")["free"] == {"R", "G"}

class TestResourceCostAndGateBoundLands:
    """2026-10-25: three lands `suggest --lands` ranked as free rainbow sources. Energy
    and counter costs are extra costs (conditional); a Gate-bounded colour is board."""

    def test_energy_and_counter_costs_are_conditional(self):
        for text in ("When this land enters, you get {E} (an energy counter).\n{T}: Add {C}.\n"
                     "{T}, Pay {E}: Add one mana of any color.",
                     "{T}: Add {C}.\n{T}: Put a charge counter on this land.\n"
                     "{T}, Remove a charge counter from this land: Add one mana of any color."):
            p = lib.land_production(text, "Colorless")
            assert p["free"] == set() and p["conditional"] == set("WUBRG"), text

    def test_gate_bounded_colour_is_board_not_free(self):
        p = lib.land_production("{T}: Add {C}.\n{T}: Add one mana of any type that a Gate "
                                "you control could produce.", "Colorless")
        assert p["free"] == set() and p["board"] == set("WUBRG")

    def test_reflecting_pool_and_a_life_cost_stay_free(self):
        assert lib.land_production("{T}: Add one mana of any type that a land you control "
                                   "could produce.", "Colorless")["free"] == set("WUBRG")
        assert lib.land_production("{T}, Pay 1 life: Add one mana of any color.",
                                   "Colorless")["free"] == set("WUBRG")


class TestLandProductionExclusions:
    """Four shapes that reported FIVE FREE COLOURS for a land producing little or nothing.
    All four surfaced on 2026-09-04 when a breadth-aware term was added to
    `wishlist._land_value`: the term is correct, and it promoted these lands to the top of
    dozens of decks' suggestions because the primitive underneath was wrong. `free` feeds
    `deck_source_profile` as well as the recommender, so each of these was also a latent
    over-count of a deck's colour sources."""

    def test_choose_once_on_entry_is_marked_but_still_counted(self):
        """"As it enters, choose a color" supplies exactly ONE colour per game. It stays in
        `free` because for ACCESS it really is a source of whichever colour you name — the
        same generosity a fetch gets — but `chosen` lets a breadth score decline to credit
        colours it can never produce simultaneously."""
        p = lib.land_production(
            "This land enters tapped. As it enters, choose a color.\n"
            "{T}: Add one mana of the chosen color.", "Colorless")
        assert p["free"] == set("WUBRG")
        assert p["chosen"] == set("WUBRG")

    def test_a_true_any_colour_land_is_not_marked_chosen(self):
        """Starting Town produces any colour on EVERY tap; it must keep full breadth."""
        p = lib.land_production("{T}: Add {C}.\n{T}, Pay 1 life: Add one mana of any color.",
                                "Colorless")
        assert p["free"] == set("WUBRG") and p["chosen"] == set()

    def test_production_reachable_only_by_transforming_is_not_production(self):
        """Branch of Vitu-Ghazi taps for {C}; its "add two mana of any one color" line
        fires only when the card is turned face up via Disguise. It scored the maximum
        10.0 in `suggest --lands` and rose to #1 in dozens of decks."""
        p = lib.land_production(
            "{T}: Add {C}.\n"
            "When this land is turned face up, add two mana of any one color.", "Colorless")
        assert p["free"] == set() and p["chosen"] == set()

    def test_an_ability_granted_to_other_permanents_is_not_this_lands_production(self):
        """Forgotten Monument gives the any-colour ability to OTHER Caves. Whether those
        are in the deck is a different question this function is not asked."""
        p = lib.land_production(
            '{T}: Add {C}.\n'
            'Other Caves you control have "{T}, Pay 1 life: Add one mana of any color."',
            "Colorless")
        assert p["free"] == set()

    def test_an_extra_non_mana_tap_cost_is_conditional_not_free(self):
        """Scene of the Crime's any-colour ability costs "Tap an untapped creature you
        control" — an extra body, the non-mana sibling of an extra mana symbol."""
        p = lib.land_production(
            "This land enters tapped.\n{T}: Add {C}.\n"
            "{T}, Tap an untapped creature you control: Add one mana of any color.",
            "Colorless")
        assert p["free"] == set() and p["conditional"] == set("WUBRG")

    def test_a_colour_usable_only_on_the_turn_it_enters_is_not_free(self):
        """Mirrex makes any colour only the turn it enters and {C} after that. It read as
        a free five-colour source, so deck 97's W/R/G counts were one too high each
        (2026-11-06). It lands in `entry`, which `deck_source_profile` does not count."""
        p = lib.land_production(
            "{T}: Add {C}.\n"
            "{T}: Add one mana of any color. Activate only if this land entered this turn.\n"
            "{3}, {T}: Create a 1/1 colorless Phyrexian Mite artifact creature token with "
            "toxic 1 and \"This token can't block.\"", "Colorless")
        assert p["free"] == set() and p["entry"] == set("WUBRG")
        assert p["conditional"] == set() and p["restricted"] == set()

    def test_entered_this_turn_or_a_basic_is_still_a_gated_source(self):
        """The MSH cycle's "entered this turn OR if you control a basic land" is a standing
        gate (G-87), not an entry-turn-only colour: it must stay free and gated."""
        p = lib.land_production(
            "{T}: Add {C}.\n{T}: Add {G} or {W}. Activate only if this land entered this "
            "turn or if you control a basic land.", "G/W")
        assert p["free"] == set("GW") and p["entry"] == set()
        assert set(p["gated"]) == set("GW")

    def test_the_ordinary_cases_are_untouched(self):
        """The guard rails: a plain tri-land, a dual and a fetch must read as before."""
        tri = lib.land_production("This land enters tapped.\n{T}: Add {U}, {R}, or {W}.", "")
        assert tri["free"] == {"U", "R", "W"} and tri["chosen"] == set()
        fetch = lib.land_production(
            "{T}, Sacrifice this land: Search your library for a basic land card, put it "
            "onto the battlefield tapped, then shuffle.", "")
        assert fetch["fetch"] is True


class TestLandTypeGates:
    """G-87: a colour a land adds only while you control a land of a named TYPE. The
    Verge cycle and the MSH basic-gated cycle both read as FREE until 2026-09-26, so every
    source count treated them as always on. Real oracle text throughout."""

    SUNBILLOW = ("{T}: Add {W}.\n{T}: Add {R}. Activate only if you control a Mountain "
                 "or a Plains.")
    GATHERING = ("{T}: Add {C}.\n{T}: Add {G} or {W}. Activate only if this land entered "
                 "this turn or if you control a basic land.")

    def test_a_verge_gates_only_its_second_colour_on_the_named_types(self):
        p = lib.land_production(self.SUNBILLOW, "W/R")
        assert p["free"] == {"W", "R"}, "both stay in free: the land CAN make R"
        assert p["gated"] == {"R": frozenset({"R", "W"})}, "Mountain -> R, Plains -> W"

    def test_the_basic_land_gate_names_no_type(self):
        p = lib.land_production(self.GATHERING, "G/W")
        assert p["gated"] == {"G": frozenset(), "W": frozenset()}

    def test_ungated_lands_carry_no_gate(self):
        """A shockland, an any-colour land and the ARTIFACT-gated Spire (a board state,
        out of scope) must not be read as type-gated."""
        shock = lib.land_production("({T}: Add {R} or {W}.)\nAs this land enters, you may "
                                    "pay 2 life. If you don't, it enters tapped.", "R/W")
        spire = lib.land_production("{T}: Add {C}.\n{T}, Pay 1 life: Add one mana of any "
                                    "color. Activate only if you control an artifact.", "")
        assert shock["gated"] == {} and spire["gated"] == {}

    def test_a_colour_also_added_ungated_is_not_gated(self):
        p = lib.land_production("{T}: Add {R}.\n{T}: Add {R}. Activate only if you control "
                                "a Mountain or a Plains.", "R")
        assert p["gated"] == {}

    def test_land_basic_types_reads_the_front_type_line(self):
        assert lib.land_basic_types("Land — Mountain Forest") == {"R", "G"}
        assert lib.land_basic_types("Basic Land — Forest") == {"G"}
        assert lib.land_basic_types("Land") == frozenset()

    def test_credit_is_the_turn_three_chance_an_enabler_is_out(self):
        """Pinned to the checkland floor's framing: 12 enablers in 24 lands is ~78%."""
        assert lib.gated_source_credit(0, 24) == 0.0
        assert round(lib.gated_source_credit(5, 24), 2) == 0.40
        assert round(lib.gated_source_credit(12, 24), 2) == 0.78
        assert lib.gated_source_credit(23, 24) == 1.0


class TestAtomicWriteForensicLog:
    """`atomic_write` records WHO wrote, because on 2026-09-09 nothing did.

    Three writes stripped freshly-merged synergy tags off card-library.csv at 22:35:01,
    22:59:13 and 23:02:44. The `.bak` timeline proved they happened — a backup holds the
    PRE-write state, and each of those held the tagged version while the file afterwards
    did not — but no caller was recorded anywhere, so the hunt proceeded by elimination
    (pytest, build_pool, check_all, make postedit, a scratch tag_synergies run, the
    SessionStart hook) and never reached an answer. Reconstructing a writer from backup
    mtimes is the wrong tool; this makes the writer name itself.
    """

    @pytest.fixture
    def logged(self, tmp_path, monkeypatch):
        """Treat tmp_path AS the repo, so a write into it is 'inside' and gets logged to
        a temp log — the real one stays untouched."""
        log = tmp_path / "writes.log"
        monkeypatch.setattr(lib, "REPO_ROOT", str(tmp_path))
        monkeypatch.setattr(lib, "_WRITE_LOG", str(log))
        monkeypatch.delenv("MTGA_NO_WRITE_LOG", raising=False)
        return {"root": tmp_path, "log": log}

    def _records(self, log):
        return [json.loads(l) for l in log.read_text(encoding="utf-8").splitlines() if l]

    def test_a_write_records_its_caller_and_target(self, logged):
        target = logged["root"] / "card-library.csv"
        lib.atomic_write(str(target), lambda fh: fh.write("a,b\n1,2\n"))
        rec, = self._records(logged["log"])
        assert rec["target"] == "card-library.csv"
        assert rec["bytes"] == len("a,b\n1,2\n")
        assert rec["pid"] == os.getpid()
        assert any("test_lib.py" in f for f in rec["stack"]), rec["stack"]
        assert not any(f.startswith("lib.py:") for f in rec["stack"]), (
            "lib's own frames are noise — the point is the CALLER")

    def test_the_hash_is_of_the_NEW_content(self, logged):
        """Logged AFTER the replace (G-10). Recording before the write is what let a
        broken pipe report a write that never happened; here it would also mean the hash
        described the file the writer was about to destroy, not the one it left."""
        import hashlib
        target = logged["root"] / "x.csv"
        target.write_text("OLD", encoding="utf-8")
        lib.atomic_write(str(target), lambda fh: fh.write("NEW"))
        rec, = self._records(logged["log"])
        assert rec["md5"] == hashlib.md5(b"NEW").hexdigest()[:12]
        assert rec["bak"] and rec["bak"].startswith("x.csv."), rec

    def test_a_write_OUTSIDE_the_repo_is_not_logged(self, logged, tmp_path):
        """Scoped to the repo so a 1,789-test run cannot bury the handful of real writes
        this exists to catch."""
        outside = tmp_path.parent / "elsewhere.csv"
        lib.atomic_write(str(outside), lambda fh: fh.write("x"))
        assert not logged["log"].exists()

    def test_the_opt_out_env_var_silences_it(self, logged, monkeypatch):
        monkeypatch.setenv("MTGA_NO_WRITE_LOG", "1")
        lib.atomic_write(str(logged["root"] / "y.csv"), lambda fh: fh.write("x"))
        assert not logged["log"].exists()

    def test_a_BROKEN_logger_still_writes_the_file(self, logged, monkeypatch):
        """The load-bearing property. A diagnostic that can break the thing it observes is
        worse than no diagnostic — the rule `_do_swap` follows for its ledger. Proven by
        making the logger itself raise, rather than by reading the try/except."""
        def boom(*a, **k):
            raise RuntimeError("logger exploded")
        monkeypatch.setattr(lib, "_log_atomic_write", boom)
        target = logged["root"] / "z.csv"
        lib.atomic_write(str(target), lambda fh: fh.write("payload"))
        assert target.read_text(encoding="utf-8") == "payload"

    def test_an_UNWRITABLE_log_still_writes_the_file(self, logged):
        """The same property one layer down: the logger runs but cannot append."""
        logged["log"].mkdir()          # a directory where a file is expected
        target = logged["root"] / "w.csv"
        lib.atomic_write(str(target), lambda fh: fh.write("payload"))
        assert target.read_text(encoding="utf-8") == "payload"

    def test_the_log_rotates_so_it_cannot_grow_without_bound(self, logged, monkeypatch):
        monkeypatch.setattr(lib, "_WRITE_LOG_MAX", 200)
        target = logged["root"] / "r.csv"
        for i in range(6):
            lib.atomic_write(str(target), lambda fh, i=i: fh.write("x" * i))
        assert os.path.exists(str(logged["log"]) + ".1"), "expected one rotation"
        assert logged["log"].stat().st_size <= 200 + 4096


class TestTaplandKindSplitsByWhenTheConditionIsMet:
    """ONE predicate, and until 2026-09-20 its `conditional` bucket merged four clauses
    with OPPOSITE early-game profiles. Measured over the pool's 676 lands: 11 fast, 35
    check, 41 still plain conditional (slowlands + board states), 27 shock."""

    FAST = "This land enters tapped unless you control two or fewer other lands."
    SLOW = "This land enters tapped unless you control two or more other lands."
    CHECK_TYPE = "This land enters tapped unless you control a Plains or an Island."
    CHECK_ONE = "This land enters tapped unless you control an Island."
    CHECK_BASIC = "This land enters tapped unless you control a basic land."
    CHECK_TWO = "This land enters tapped unless you control two or more basic lands."
    LIFE = "This land enters tapped unless a player has 13 or less life."
    TYPE_GATE = "This land enters tapped unless you control a Mount or Vehicle."
    SHOCK = ("As this land enters, you may pay 2 life. If you don't, it enters tapped.")
    FLAT = "This land enters tapped."
    NONE = "{T}: Add {U}."

    def test_the_fast_and_slow_clauses_differ_by_one_word_and_must_not_merge(self):
        """'two or FEWER' is untapped turns 1-3; 'two or MORE' is tapped turns 1-3. The
        whole point of the split, and the easiest thing to get backwards."""
        assert lib.tapland_kind(self.FAST) == "fast"
        assert lib.tapland_kind(self.SLOW) == "conditional"

    def test_every_basic_gate_spelling_reads_as_check(self):
        for t in (self.CHECK_TYPE, self.CHECK_ONE, self.CHECK_BASIC, self.CHECK_TWO):
            assert lib.tapland_kind(t) == "check", t

    def test_board_states_stay_plain_conditional(self):
        """A life total and a creature-type gate are not facts about the deck LIST, so
        they must keep the conservative score (G-37)."""
        for t in (self.LIFE, self.TYPE_GATE):
            assert lib.tapland_kind(t) == "conditional", t

    def test_the_pre_existing_kinds_are_unchanged(self):
        assert lib.tapland_kind(self.SHOCK) == "shock"
        assert lib.tapland_kind(self.FLAT) == "unconditional"
        assert lib.tapland_kind(self.NONE) is None

    def test_every_kind_but_unconditional_counts_as_conditional_tapping(self):
        """Consumers test membership in TAPLAND_CONDITIONAL_KINDS rather than
        string-matching, so adding a kind cannot silently change what an existing
        `in ("shock", "conditional")` test meant."""
        for t in (self.SHOCK, self.FAST, self.CHECK_BASIC, self.LIFE):
            assert lib.tapland_kind(t) in lib.TAPLAND_CONDITIONAL_KINDS, t
        assert lib.tapland_kind(self.FLAT) not in lib.TAPLAND_CONDITIONAL_KINDS

    # --- the deck-aware half (2026-09-22) ---------------------------------------
    # A TYPE-NAMED gate collapsed to `check` for every deck, and the only thing any
    # consumer knew was the deck's TOTAL basic count — so a 23-Mountain mono-red deck
    # credited Cori Mountain Monastery ("a Plains or an Island") the untapped premium.

    def test_a_named_gate_reports_which_basics_it_wants(self):
        assert lib.tapland_check_types(self.CHECK_TYPE) == frozenset("WU")
        assert lib.tapland_check_types(self.CHECK_ONE) == frozenset("U")

    def test_a_generic_basic_gate_names_no_type_and_a_nonland_gate_is_not_a_check(self):
        """The EMPTY set and None are different answers and must not be conflated: empty
        means 'any basic satisfies it' (the deck's COUNT decides, one layer up), None
        means this is not a checkland at all. `if not types` would merge them."""
        assert lib.tapland_check_types(self.CHECK_BASIC) == frozenset()
        assert lib.tapland_check_types(self.CHECK_TWO) == frozenset()
        assert lib.tapland_check_types(self.LIFE) is None
        assert lib.tapland_check_types(self.FLAT) is None

    def test_a_named_gate_the_deck_cannot_meet_is_unconditional(self):
        """The bug this fixes. Mono-red runs no Plains and no Island, so the land ALWAYS
        enters tapped there — `unconditional` is the literal truth, and it keeps the land
        out of TAPLAND_CONDITIONAL_KINDS so no consumer pays it the untapped premium."""
        assert lib.tapland_kind(self.CHECK_TYPE, {"R"}) == "unconditional"
        assert lib.tapland_kind(self.CHECK_TYPE, {"R"}) not in lib.TAPLAND_CONDITIONAL_KINDS

    def test_a_named_gate_the_deck_CAN_meet_still_reads_check(self):
        """The negative half, and the one that stops the fix over-applying: a deck holding
        either named basic keeps the premium it has earned since 2026-09-20. Without this
        assertion, downgrading every named gate to `unconditional` would also pass."""
        assert lib.tapland_kind(self.CHECK_TYPE, {"W"}) == "check"
        assert lib.tapland_kind(self.CHECK_TYPE, {"U", "R"}) == "check"
        assert lib.tapland_kind(self.CHECK_ONE, {"U"}) == "check"

    def test_a_generic_basic_gate_is_never_downgraded_by_basic_types(self):
        """It names no type, so no set of basics can fail it — Wastes-only decks are the
        `_land_value` basic-COUNT question, not this one."""
        for bt in ({"R"}, {"W", "U"}, set()):
            assert lib.tapland_kind(self.CHECK_BASIC, bt) == "check", bt

    def test_omitting_basic_types_preserves_every_pre_existing_answer(self):
        """`wishlist --rank` has no deck and must score exactly as it did. A default that
        quietly downgraded would re-rank the whole wishlist with nothing reporting it."""
        for t in (self.FAST, self.SLOW, self.CHECK_TYPE, self.CHECK_ONE, self.CHECK_BASIC,
                  self.CHECK_TWO, self.LIFE, self.TYPE_GATE, self.SHOCK, self.FLAT):
            assert lib.tapland_kind(t) == lib.tapland_kind(t, None), t



class TestFetchesWithNoManaOfTheirOwnReadTapped:
    """Batch G (2026-11-02): a land whose only job is to fetch a basic that enters TAPPED
    delivers its mana a turn late, like a tapland. Hobbit Hole scored as an untapped dual
    in `suggest --lands` (11.5, no `·tapped`). Real oracle texts."""

    EVOLVING = ("{T}, Sacrifice this land: Search your library for a basic land card, put it "
                "onto the battlefield tapped, then shuffle.")
    HOBBIT = ("{T}, Sacrifice this land: Search your library for a basic land card, put it "
              "onto the battlefield tapped, then shuffle.\nHalflingcycling {4}")
    FABLED = ("{T}, Sacrifice this land: Search your library for a basic land card, put it "
              "onto the battlefield tapped, then shuffle. Then if you control four or more "
              "lands, untap that land.")
    LANDSCAPE = ("{T}: Add {C}.\n{1}, {T}, Sacrifice this land: Search your library for a "
                 "basic Forest, Plains, or Island card, put it onto the battlefield tapped, "
                 "then shuffle.")

    def test_kinds(self):
        from lib import tapland_kind
        assert tapland_kind(self.EVOLVING) == "unconditional"
        assert tapland_kind(self.HOBBIT) == "unconditional"
        assert tapland_kind(self.FABLED) == "conditional"      # untaps with four lands
        assert tapland_kind(self.LANDSCAPE) is None              # it taps for {C} now


class TestFetchDelivery:
    """2026-11-30 (deck 110): `suggest --lands` withheld the untapped premium from every
    basic fetch, so Prismatic Vista tied Terramorphic Expanse and a land paying {1} later for
    a TAPPED basic outranked an untapped painland. Real oracle texts."""

    VISTA = ("{T}, Pay 1 life, Sacrifice this land: Search your library for a basic land "
             "card, put it onto the battlefield, then shuffle.")
    ELVEN = ("{T}, Pay 1 life, Sacrifice this land: Search your library for a basic land "
             "card, put it onto the battlefield tapped, then shuffle. You may behold an Elf. "
             "If you do, untap that land.")
    VEIN = ("{T}: Add {C}.\n{1}, {T}, Sacrifice this land: Search your library for a basic "
            "land card, put it onto the battlefield tapped, then shuffle.")
    HIDEOUT = ("When this land enters, sacrifice it. When you do, search your library for a "
               "basic Plains, Island, or Forest card, put it onto the battlefield tapped, then "
               "shuffle.")

    def test_kinds(self):
        from lib import fetch_delivery
        T = TestFetchesWithNoManaOfTheirOwnReadTapped
        assert fetch_delivery(self.VISTA) == "untapped"
        assert fetch_delivery(T.FABLED) == "partial"          # untapped from turn four
        assert fetch_delivery(T.EVOLVING) == "tapped"
        assert fetch_delivery(self.ELVEN) == "tapped"         # an Elf gate, not a land count
        assert fetch_delivery(self.VEIN) == "delayed"         # {1} on top of the sacrifice
        assert fetch_delivery(self.HIDEOUT) == "tapped"       # an enters trigger, no colon
        assert fetch_delivery("{T}: Add {U} or {R}.") is None
        assert fetch_delivery("{T}, Pay 1 life, Sacrifice this land: Search your library for an "
                              "Island or Mountain card, put it onto the battlefield, then "
                              "shuffle.") == "untapped"          # a land TYPE, not a basic

    def test_the_premium_orders_the_fetches(self):
        import wishlist
        row = lambda txt: {"Card Name": "X", "Card Text": txt, "Type": "Land",
                           "Color(s)": "Colorless"}
        T = TestFetchesWithNoManaOfTheirOwnReadTapped
        cols = {"W", "U", "R"}
        vista, fabled, wilds, vein = (wishlist._land_value(row(t), cols)
                                      for t in (self.VISTA, T.FABLED, T.EVOLVING, self.VEIN))
        assert vista > fabled > wilds > vein
        # Below the 10-point cap (two colours), the steps are the stated premiums.
        two = {"W", "U"}
        v2, f2, w2 = (wishlist._land_value(row(t), two) for t in (self.VISTA, T.FABLED, T.EVOLVING))
        assert abs((v2 - w2) - 1.5) < 0.06 and abs((f2 - w2) - 0.75) < 0.06


class TestOrphanedPrintings:
    """`lib.orphaned_printings` is the one answer to "which owned printings left the pool"
    for build_pool, enrich --repoint and INV-01b (G-79, 2026-12-01)."""

    POOL = [{"Card Name": "Oracle of the Alpha", "Set Code": "YDMU", "Collector #": "4"},
            {"Card Name": "Fire // Ice", "Set Code": "MH2", "Collector #": "290"},
            {"Card Name": "Opt", "Set Code": "M21", "Collector #": "59"}]

    def test_a_dropped_set_is_paired_with_the_pool_printing(self):
        from lib import orphaned_printings
        rows = [{"Card Name": "Oracle of the Alpha", "Set Code": "MBC", "Collector #": "64"},
                {"Card Name": "Opt", "Set Code": "M21", "Collector #": "59"}]
        out = orphaned_printings(self.POOL, rows)
        assert [(o["name"], o["set"], o["cn"], o["pool_set"], o["pool_cn"]) for o in out] == [
            ("Oracle of the Alpha", "MBC", "64", "YDMU", "4")]
        assert out[0]["row"] is rows[0]

    def test_a_front_name_row_finds_its_split_card(self):
        from lib import orphaned_printings
        out = orphaned_printings(self.POOL, [{"Card Name": "Fire", "Set Code": "ZZZ", "Collector #": "1"}])
        assert (out[0]["pool_set"], out[0]["pool_cn"]) == ("MH2", "290")

    def test_a_card_absent_from_the_pool_has_no_target(self):
        from lib import orphaned_printings
        out = orphaned_printings(self.POOL, [{"Card Name": "Zzyzx", "Set Code": "ZZZ", "Collector #": "9"}])
        assert out[0]["pool_set"] == "" and out[0]["pool_cn"] == ""

    def test_a_held_set_code_is_not_an_orphan_whatever_the_number(self):
        from lib import orphaned_printings
        assert orphaned_printings(self.POOL, [
            {"Card Name": "Opt", "Set Code": "m21", "Collector #": "999"}]) == []


class TestPoolMissNotes:
    """A name nothing resolved used to print one `not found`, so a card on Arena that a stale
    pool lacked (Baloth Prime, 2026-12-14) read as a typo. The probe says which it is."""

    def _stub(self, monkeypatch, resp=None, exc=None):
        import scryfall
        monkeypatch.delenv("MTGA_OFFLINE", raising=False)

        def fake(names, **kw):
            if exc:
                raise exc
            return resp
        monkeypatch.setattr(scryfall, "post_collection", fake)

    def test_each_case_gets_its_own_note(self, monkeypatch):
        self._stub(monkeypatch, {"data": [
            {"name": "Baloth Prime", "games": ["arena", "paper"], "released_at": "2026-11-01"},
            {"name": "Black Lotus", "games": ["paper"], "released_at": "1993-08-05"},
            {"name": "Future Card", "games": ["arena"], "released_at": "2999-01-01"},
            {"name": "Front // Back", "games": ["arena"], "released_at": "2026-01-01"}]})
        notes = dict(lib.pool_miss_notes(["Baloth Prime", "Black Lotus", "Future Card",
                                          "Front", "Zzzz"]))
        assert "REFETCH=1" in notes["Baloth Prime"]
        assert "NOT on Arena" in notes["Black Lotus"]
        assert "released 2999-01-01" in notes["Future Card"]
        assert "REFETCH=1" in notes["Front"]                 # a DFC typed by its front face
        assert "spelling" in notes["Zzzz"]

    def test_an_outage_says_could_not_check(self, monkeypatch):
        import scryfall
        self._stub(monkeypatch, exc=scryfall.ScryfallUnavailable("timeout"))
        assert "could not check Scryfall" in lib.pool_miss_notes(["X"])[0][1]

    def test_offline_mode_never_calls_out(self, monkeypatch):
        import scryfall
        monkeypatch.setenv("MTGA_OFFLINE", "1")
        monkeypatch.setattr(scryfall, "post_collection",
                            lambda *a, **k: (_ for _ in ()).throw(AssertionError("network")))
        assert "offline" in lib.pool_miss_notes(["X"])[0][1]
