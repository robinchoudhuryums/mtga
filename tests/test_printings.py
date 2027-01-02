"""Choosing a card's Arena printing: the stored list (build_printings.py) and the two deck
commands that read it (`deck.py printings`, `set-printing`), plus the integrity half (G-65)."""

import argparse
import datetime
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
import build_printings as BP  # noqa: E402
import deck  # noqa: E402

HEAD = ",".join(BP.PRINTINGS_HEADER)
ROWS = """Shock,M21,159,Core Set 2021,Common,2020-07-03,Ann,,aaaa
Shock,STA,44,Mystical Archive,Rare,2021-04-23,Bob,borderless; showcase,bbbb
Shock,STA,107,Mystical Archive,Rare,2021-04-23,Cat,,cccc
Shock,FDN,9,Foundations,Common,2024-11-15,Ann,,aaaa
Shock,FDN,310,Foundations,Common,2024-11-15,Ann,,aaaa
Shock,FDN,400,Foundations,Rare,2024-11-15,Ann,borderless,aaaa
Fable // Mirror,NEO,141,Neon,Rare,2022-02-18,Joe,,dddd
Fable // Mirror,NEO,357,Neon,Rare,2022-02-18,Aki,showcase,eeee
Bind // Liberate,MH2,1,MH2,Rare,2021-06-18,Zed,,
Bind,INV,2,Invasion,Rare,2000-10-02,Yan,,
Forest,HOB,193,The Hobbit,Common,2026-08-14,Tom,,
"""


@pytest.fixture
def listed(tmp_path, monkeypatch):
    p = tmp_path / "card-printings.csv"
    p.write_text(HEAD + "\n" + ROWS, encoding="utf-8")
    monkeypatch.setattr(deck, "PRINTINGS_CSV", str(p))
    return p


@pytest.fixture
def a_deck(tmp_path, monkeypatch, listed):
    p = tmp_path / "deck.txt"
    p.write_text("#: name: T\n\n# Burn\n  4 Shock (M21) 159   # the good one\n1 Fable // Mirror (NEO) 141\n"
                 "20 Forest (HOB) 193\n1 Opt (XLN) 65\n1 Opt (ELD) 59\n", encoding="utf-8")
    monkeypatch.setattr(deck, "find_deck", lambda t, **kw: {"id": "T", "name": "T", "path": str(p)} if t == "T" else None)
    idx = {"shock": ("Shock", "M21", "159"), "fable // mirror": ("Fable // Mirror", "NEO", "141"),
           "fable": ("Fable // Mirror", "NEO", "141"), "forest": ("Forest", "HOB", "193"), "opt": ("Opt", "XLN", "65")}
    monkeypatch.setattr(deck, "_printing_index", lambda: idx)
    return p


def _set(*choices, apply=False, did="T"):
    return deck.cmd_set_printing(argparse.Namespace(id=did, choices=list(choices), apply=apply))


class TestTheList:
    CARD = {"name": "Shock", "set": "sta", "collector_number": "44", "set_name": "Mystical Archive", "rarity": "rare",
            "released_at": "2021-04-23", "artist": "Bob", "frame_effects": ["showcase", "legendary"],
            "border_color": "borderless", "full_art": True}

    def test_a_row_keeps_the_looks_a_reader_would_notice(self):
        r = BP.row_for(self.CARD)
        assert list(r) == BP.PRINTINGS_HEADER and (r["Set Code"], r["Rarity"]) == ("STA", "Rare")
        assert r["Look"] == "borderless; full art; showcase"          # `legendary` says nothing
        assert BP.look_of({"border_color": "black"}) == []

    def test_the_slices_cover_every_date_once_and_never_an_unreleased_set(self):
        assert BP.SLICES[0].split("<")[1] == BP.SLICES[1].split(">=")[1].split()[0]
        assert BP.SLICES[1].split("<")[1] == BP.SLICES[2].split(">=")[1].split()[0]
        assert BP.SLICES[2].endswith("date<=now")

    def _main(self, monkeypatch, out, *argv):
        monkeypatch.setattr(BP, "PRINTINGS_PATH", str(out))
        monkeypatch.setattr(BP, "PRINTINGS_STAMP", str(out) + ".build")
        monkeypatch.setattr(BP, "POOL_PATH", str(out) + ".pool")
        monkeypatch.setattr(sys, "argv", ["build_printings.py", "--out", str(out), *argv])
        return BP.main()

    def test_builds_drops_star_numbers_then_reuses(self, tmp_path, monkeypatch):
        out, calls = tmp_path / "p.csv", []
        star = dict(self.CARD, collector_number="184★")
        monkeypatch.setattr(BP, "fetch_slice", lambda q: calls.append(q) or [self.CARD, star])
        assert self._main(monkeypatch, out) == 0 and len(calls) == 3
        text = out.read_text(encoding="utf-8")
        assert text.count("\n") == 2 and "★" not in text              # one row, whatever slice repeated it
        assert self._main(monkeypatch, out) == 0 and len(calls) == 3    # fresh: no network
        assert self._main(monkeypatch, out, "--refetch") == 0 and len(calls) == 6

    def test_art_is_the_front_faces_illustration_and_a_list_without_it_is_rebuilt(self, tmp_path, monkeypatch):
        assert BP.art_of({"illustration_id": "0123456789ab"}) == "01234567"
        assert BP.art_of({"card_faces": [{"illustration_id": "fedcba9876"}, {}]}) == "fedcba98" and BP.art_of({}) == ""
        out, calls = tmp_path / "p.csv", []
        monkeypatch.setattr(BP, "fetch_slice", lambda q: calls.append(q) or [self.CARD])
        self._main(monkeypatch, out)
        out.write_text("\n".join(ln.rpartition(",")[0] for ln in out.read_text(encoding="utf-8").split("\n") if ln) + "\n", encoding="utf-8")
        assert self._main(monkeypatch, out) == 0 and len(calls) == 6
        assert out.read_text(encoding="utf-8").startswith(HEAD + "\n")

    def test_an_old_stamp_or_a_newer_pool_refetches(self, tmp_path, monkeypatch):
        out, calls = tmp_path / "p.csv", []
        monkeypatch.setattr(BP, "fetch_slice", lambda q: calls.append(q) or [self.CARD])
        self._main(monkeypatch, out)
        stamp = tmp_path / "p.csv.build"
        good = stamp.read_text(encoding="utf-8")
        old = (datetime.date.today() - datetime.timedelta(days=BP.FRESH_DAYS + 1)).isoformat()
        stamp.write_text(old + good[10:], encoding="utf-8")
        self._main(monkeypatch, out)
        assert len(calls) == 6
        (tmp_path / "p.csv.pool").write_text("Card Name,Released\nNew Card,2099-01-01\n", encoding="utf-8")
        self._main(monkeypatch, out)                                    # a set the list predates
        assert len(calls) == 9

    def test_refuses_an_empty_result_a_big_shrink_and_another_files_schema(self, tmp_path, monkeypatch):
        out = tmp_path / "p.csv"
        body = HEAD + "\n" + ROWS
        out.write_text(body, encoding="utf-8")
        monkeypatch.setattr(BP, "fetch_slice", lambda q: [])
        assert self._main(monkeypatch, out, "--refetch") != 0
        monkeypatch.setattr(BP, "fetch_slice", lambda q: [self.CARD])   # 1 row against 11
        assert self._main(monkeypatch, out, "--refetch") != 0
        assert out.read_text(encoding="utf-8") == body
        lib = tmp_path / "card-library.csv"
        lib.write_text("Card Name,Type\nShock,Instant\n", encoding="utf-8")
        assert self._main(monkeypatch, lib, "--refetch") != 0
        assert lib.read_text(encoding="utf-8").startswith("Card Name,Type\n")

    def test_the_committed_list_holds_every_pool_printing(self):
        """The list's own check: a slice that silently came back short would drop pool rows."""
        import csv
        if not os.path.exists(deck.PRINTINGS_CSV):
            pytest.fail("card-printings.csv is committed data; run build_printings.py")
        with open(deck.PRINTINGS_CSV, newline="", encoding="utf-8") as fh:
            have = {(r["Card Name"], r["Set Code"], r["Collector #"]) for r in csv.DictReader(fh)}
        with open(deck.POOL_CSV, newline="", encoding="utf-8") as fh:
            pool = {(r["Card Name"], r["Set Code"].upper(), r["Collector #"]) for r in csv.DictReader(fh)}
        assert len(pool - have) < 0.02 * len(pool)


class TestKnownPrintings:
    def test_a_changed_list_is_read_even_after_an_earlier_call(self, tmp_path, monkeypatch):
        """A second memo stacked on the first was keyed without PRINTINGS_CSV, so a changed list
        was served stale; the tests below then failed only when another test had called first."""
        deck.known_printings()
        p = tmp_path / "card-printings.csv"
        p.write_text(HEAD + "\nShock,STA,9999,Mystical Archive,Rare,2021-04-23,Bob,,bbbb\n", encoding="utf-8")
        monkeypatch.setattr(deck, "PRINTINGS_CSV", str(p))
        assert ("sta", "9999") in deck.known_printings()[0]["shock"]

    def test_no_loader_stacks_two_memos(self):
        with open(deck.__file__, encoding="utf-8") as fh:
            lines = fh.read().splitlines()
        assert not [i + 1 for i, (a, b) in enumerate(zip(lines, lines[1:]))
                    if a.startswith("@_file_memo(") and b.startswith("@_file_memo(")]

    def test_a_listed_alternate_is_verified_and_a_typo_is_not(self, listed):
        assert deck.printing_problems([(1, "Shock", "STA", "44")]) == ([], [])
        _bad, soft = deck.printing_problems([(1, "Shock", "STA", "45")])
        assert [n for n, *_ in soft] == ["Shock"]

    def test_without_the_list_the_pool_alone_answers(self, monkeypatch, tmp_path):
        monkeypatch.setattr(deck, "PRINTINGS_CSV", str(tmp_path / "none.csv"))
        by_name, sets = deck.known_printings()
        assert by_name and sets and deck._arena_printings() == {}

    def test_a_front_face_never_borrows_another_cards_printings(self, listed):
        assert [r["Set Code"] for r in deck.card_printings("Bind")] == ["INV"]
        assert [r["Set Code"] for r in deck.card_printings("Bind // Liberate")] == ["MH2"]
        assert len(deck.card_printings("Fable")) == 2                  # no card of its own: the DFC


class TestPrintingFor:
    @pytest.mark.parametrize("spec", ["(STA) 44", "STA 44", "sta:44", "STA #44", " ( sta ) 44 "])
    def test_every_way_of_writing_it(self, a_deck, spec):
        assert deck.printing_for("Shock", spec) == ("STA", "44")

    def test_a_bare_set_works_only_when_it_is_unambiguous(self, a_deck):
        assert deck.printing_for("Shock", "M21") == ("M21", "159")
        assert deck.printing_for("Fable // Mirror", "NEO 357") == ("NEO", "357")
        with pytest.raises(ValueError, match=r"2 artworks in FDN — name one: \(FDN\) 9, \(FDN\) 400"):
            deck.printing_for("Shock", "FDN")                          # 9 and 310 are one painting
        with pytest.raises(ValueError, match=r"2 artworks in STA.*\(STA\) 107"):
            deck.printing_for("Shock", "STA")

    def test_default_and_refusals(self, a_deck):
        assert deck.printing_for("Shock", "default") == ("M21", "159")
        with pytest.raises(ValueError, match="not an Arena printing"):
            deck.printing_for("Shock", "(ZZZ) 1")
        with pytest.raises(ValueError, match="could not read"):
            deck.printing_for("Shock", "the pretty one")


class TestSetPrinting:
    def test_dry_run_writes_nothing(self, a_deck, capsys):
        before = a_deck.read_text(encoding="utf-8")
        assert _set("Shock=(STA) 44") == 0
        assert a_deck.read_text(encoding="utf-8") == before and "dry run" in capsys.readouterr().out

    def test_apply_changes_only_the_printing(self, a_deck, monkeypatch, tmp_path):
        monkeypatch.setattr(deck, "RECS_CSV", str(tmp_path / "recs.csv"))
        before = a_deck.read_text(encoding="utf-8")
        assert _set("Shock=(STA) 44", "Fable=NEO 357", apply=True) == 0
        assert a_deck.read_text(encoding="utf-8") == before.replace(
            "  4 Shock (M21) 159   # the good one", "  4 Shock (STA) 44   # the good one").replace(
            "(NEO) 141", "(NEO) 357")
        assert not (tmp_path / "recs.csv").exists()                    # art is not a decision (G-56)
        assert [f for f in os.listdir(tmp_path) if ".bak" in f]

    def test_a_refusal_writes_none_of_the_batch(self, a_deck):
        before = a_deck.read_text(encoding="utf-8")
        for bad in ("Shock=(ZZZ) 1", "Opt=XLN", "Nothing Like This=(STA) 44", "Shock"):
            assert _set("Fable=NEO 357", bad, apply=True) == 1, bad      # Opt sits on two lines
        assert a_deck.read_text(encoding="utf-8") == before
        assert _set("Shock=(STA) 44", did="nope") == 1

    def test_the_repair_command_leaves_a_chosen_printing_alone(self, a_deck):
        _set("Shock=(STA) 44", apply=True)
        a_deck.write_text(a_deck.read_text(encoding="utf-8").replace("1 Opt (XLN) 65\n1 Opt (ELD) 59\n", ""), encoding="utf-8")
        before = a_deck.read_text(encoding="utf-8")
        assert deck._resolve_fix("T", deck._printing_index(), True) == 0
        assert a_deck.read_text(encoding="utf-8") == before

    def test_a_line_with_no_printing_gains_one_before_its_comment(self):
        out, changed = deck.set_printing_lines(["1 Shock   # note", "1 Opt"], [("Shock", "STA", "44"), ("Opt", "XLN", "65")])
        assert out == ["1 Shock (STA) 44   # note", "1 Opt (XLN) 65"] and len(changed) == 2


class TestListing:
    def test_marks_the_default_and_the_decks_using_each(self, a_deck, monkeypatch, capsys):
        monkeypatch.setattr(deck, "discover_decks", lambda: [{"id": "T", "path": str(a_deck)}])
        monkeypatch.setattr(deck, "_library_printings", lambda: {})
        assert deck.cmd_printings(argparse.Namespace(card="Shock", set=None, limit=30, all=False)) == 0
        out = capsys.readouterr().out
        assert "6 Arena printing(s), 4 different artwork(s)" in out and "[borderless; showcase]" in out
        assert "default · in deck T" in next(ln for ln in out.split("\n") if "(M21) 159" in ln)

    def test_reprints_of_one_painting_share_a_line_named_by_the_one_you_use(self, a_deck, monkeypatch, capsys):
        monkeypatch.setattr(deck, "discover_decks", lambda: [])
        owned = {"shock": [("Shock", "FDN", "310", 2), ("Shock", "M21", "159", 1)]}
        monkeypatch.setattr(deck, "_library_printings", lambda: owned)

        def lines(**kw):
            assert deck.cmd_printings(argparse.Namespace(card="Shock", set=None, limit=30, **kw)) == 0
            return capsys.readouterr().out.split("\n")
        out = lines(all=False)
        i = next(i for i, ln in enumerate(out) if "(FDN) 310" in ln)          # owned beats the default
        assert "default · owned 3" in out[i]
        assert out[i + 1].strip() == "same art: (M21) 159, (FDN) 9"
        assert any("(FDN) 400" in ln and "borderless" in ln for ln in out)     # another frame is another choice
        monkeypatch.setattr(deck, "discover_decks", lambda: [{"id": "T", "path": str(a_deck)}])
        assert any(ln.strip().startswith("(M21) 159") for ln in lines(all=False))   # a deck's own printing leads
        assert sum(ln.startswith("  (") for ln in lines(all=True)) == 6

    def test_rows_without_an_art_id_are_never_merged(self):
        rows = [{"Set Code": "A", "Collector #": n, "Look": "", "Art": ""} for n in "12"]
        assert len(deck.art_groups(rows)) == 2
        for r in rows:
            del r["Art"]
        assert len(deck.art_groups(rows)) == 2

    def test_a_missing_list_names_its_builder(self, a_deck, monkeypatch, tmp_path, capsys):
        monkeypatch.setattr(deck, "PRINTINGS_CSV", str(tmp_path / "none.csv"))
        assert deck.cmd_printings(argparse.Namespace(card="Shock", set=None, limit=30, all=False)) == 1
        assert "build_printings.py" in capsys.readouterr().err
