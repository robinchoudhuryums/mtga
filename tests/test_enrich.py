"""Behavioral coverage for scripts/enrich.py — a canonical-library WRITER that was
untested beyond --help (BS-20/batch 6). Scryfall is faked at `resolve_cards`; the
schema guard, the needs() queueing rules, the write path, and the clean-abort
contract are the real code."""
import csv
import sys
import os

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts"))
import enrich as en  # noqa: E402
from lib import HEADER  # noqa: E402
from scryfall import ScryfallUnavailable  # noqa: E402


def _write_lib(tmp_path, rows, header=None):
    p = tmp_path / "lib.csv"
    with open(p, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=header or HEADER)
        w.writeheader()
        for r in rows:
            w.writerow({c: r.get(c, "") for c in (header or HEADER)})
    return str(p)


def _read(path):
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def _card(name, type_line="Instant", text="Card text.", colors=None):
    return {"name": name, "type_line": type_line, "oracle_text": text,
            "colors": colors or ["R"], "set": "m21", "collector_number": "9"}


class TestSchemaGuard:
    def test_refuses_a_derived_file(self, tmp_path, capsys):
        """The F-02 pin: pointing a library writer at a pool-shaped file would
        rewrite it with the 8 library columns, destroying Rarity/Legalities —
        enrich must refuse BEFORE any Scryfall traffic."""
        pool_hdr = HEADER[:-1] + ["Rarity", "Legalities"]
        p = _write_lib(tmp_path, [], header=pool_hdr)
        assert en.enrich(p) == 1
        assert "Refusing" in capsys.readouterr().err
        assert [r for r in _read(p)] == []          # untouched


class TestQueueing:
    def test_blank_fields_are_filled_from_the_resolver(self, tmp_path, monkeypatch):
        p = _write_lib(tmp_path, [{"Card Name": "Shock", "Set Code": "M21",
                                   "Quantity Owned": "1"}])
        monkeypatch.setattr(en, "resolve_cards",
                            lambda names: {"shock": _card("Shock")})
        assert en.enrich(p) == 0
        row = _read(p)[0]
        assert row["Type"] == "Instant" and row["Card Text"] == "Card text."

    def test_an_enriched_vanilla_is_not_requeued_forever(self, tmp_path, monkeypatch, capsys):
        """The F-11 pin: blank Card Text with Type AND Color(s) present is a
        genuine vanilla (Aegis Turtle) — requeueing it meant 'Nothing to enrich'
        was permanently unreachable."""
        p = _write_lib(tmp_path, [{"Card Name": "Aegis Turtle",
                                   "Type": "Creature — Turtle", "Color(s)": "U",
                                   "Set Code": "M21", "Collector #": "1",
                                   "Quantity Owned": "1"}])
        called = []
        monkeypatch.setattr(en, "resolve_cards", lambda names: called.append(names) or {})
        assert en.enrich(p) == 0
        assert called == []                          # nothing queued at all
        assert "Nothing to enrich" in capsys.readouterr().out

    def test_a_run_that_changes_nothing_writes_nothing(self, tmp_path, monkeypatch):
        """BS11-29: a 0-change run rewrote the file and left a .bak of identical bytes."""
        import glob
        p = _write_lib(tmp_path, [{"Card Name": "Shock", "Type": "Instant",
                                   "Card Text": "Card text.", "Color(s)": "R",
                                   "Set Code": "M21", "Collector #": "9",
                                   "Quantity Owned": "1"}])
        monkeypatch.setattr(en, "resolve_cards",
                            lambda names: {"shock": {**_card("Shock"),
                                                     "color_identity": ["R"]}})
        # --force queues every row; the resolver agrees with every stored field.
        assert en.enrich(p, force=True) == 0
        assert glob.glob(str(p) + ".*bak*") == []

    def test_hand_curated_synergies_survive(self, tmp_path, monkeypatch):
        """Synergies is not a FILLABLE column — an enrich pass must never clobber
        hand-curated tags (the --merge/--force discipline lives in tag_synergies)."""
        p = _write_lib(tmp_path, [{"Card Name": "Shock", "Synergies": "burn;spice",
                                   "Set Code": "M21", "Quantity Owned": "1"}])
        monkeypatch.setattr(en, "resolve_cards", lambda names: {"shock": _card("Shock")})
        en.enrich(p)
        assert _read(p)[0]["Synergies"] == "burn;spice"


class TestOutage:
    def test_unreachable_scryfall_aborts_cleanly(self, tmp_path, monkeypatch, capsys):
        """G-14's contract: a rebuild script fails CLEANLY rather than writing a
        partial-blank file over good data."""
        p = _write_lib(tmp_path, [{"Card Name": "Shock", "Set Code": "M21",
                                   "Quantity Owned": "1"}])
        before = open(p, encoding="utf-8").read()
        def _down(names):
            raise ScryfallUnavailable("timed out")
        monkeypatch.setattr(en, "resolve_cards", _down)
        assert en.enrich(p) == 1
        assert open(p, encoding="utf-8").read() == before
        assert "could not reach Scryfall" in capsys.readouterr().err

    def test_dry_run_writes_nothing(self, tmp_path, monkeypatch):
        p = _write_lib(tmp_path, [{"Card Name": "Shock", "Set Code": "M21",
                                   "Quantity Owned": "1"}])
        before = open(p, encoding="utf-8").read()
        monkeypatch.setattr(en, "resolve_cards", lambda names: {"shock": _card("Shock")})
        en.enrich(p, dry_run=True)
        assert open(p, encoding="utf-8").read() == before


class TestRepoint:
    """`enrich.py --repoint`: re-key a library row whose printing left the pool onto the
    pool's printing, offline (G-79, 2026-12-01: MBC stopped being an Arena printing)."""

    def _pool(self, tmp_path, rows):
        p = tmp_path / "pool.csv"
        hdr = ["Card Name", "Type", "Card Text", "Color(s)", "Synergies", "Set Code",
               "Collector #", "Rarity"]
        with open(p, "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=hdr)
            w.writeheader()
            for r in rows:
                w.writerow({c: r.get(c, "") for c in hdr})
        return str(p)

    def test_moves_the_row_and_keeps_the_count(self, tmp_path):
        lib = _write_lib(tmp_path, [{"Card Name": "Oracle of the Alpha", "Set Code": "MBC",
                                     "Collector #": "64", "Quantity Owned": "2"}])
        pool = self._pool(tmp_path, [{"Card Name": "Oracle of the Alpha", "Set Code": "YDMU",
                                      "Collector #": "4"}])
        assert en.repoint(lib, pool) == 0
        (row,) = _read(lib)
        assert (row["Set Code"], row["Collector #"], row["Quantity Owned"]) == ("YDMU", "4", "2")

    def test_merges_into_an_existing_row_for_the_target_printing(self, tmp_path):
        lib = _write_lib(tmp_path, [
            {"Card Name": "Opt", "Set Code": "ZZZ", "Collector #": "1", "Quantity Owned": "1"},
            {"Card Name": "Opt", "Set Code": "M21", "Collector #": "59", "Quantity Owned": "2"}])
        pool = self._pool(tmp_path, [{"Card Name": "Opt", "Set Code": "M21", "Collector #": "59"}])
        assert en.repoint(lib, pool) == 0
        (row,) = _read(lib)
        assert (row["Set Code"], row["Quantity Owned"]) == ("M21", "3")

    def test_dry_run_writes_nothing(self, tmp_path):
        lib = _write_lib(tmp_path, [{"Card Name": "Opt", "Set Code": "ZZZ", "Collector #": "1",
                                     "Quantity Owned": "1"}])
        pool = self._pool(tmp_path, [{"Card Name": "Opt", "Set Code": "M21", "Collector #": "59"}])
        before = open(lib, encoding="utf-8").read()
        assert en.repoint(lib, pool, dry_run=True) == 0
        assert open(lib, encoding="utf-8").read() == before

    def test_a_card_missing_from_the_pool_is_left_and_reported(self, tmp_path, capsys):
        lib = _write_lib(tmp_path, [{"Card Name": "Zzyzx", "Set Code": "ZZZ", "Collector #": "9",
                                     "Quantity Owned": "1"}])
        pool = self._pool(tmp_path, [{"Card Name": "Opt", "Set Code": "M21", "Collector #": "59"}])
        assert en.repoint(lib, pool) == 1
        assert _read(lib)[0]["Set Code"] == "ZZZ"
        assert "NOT in the pool" in capsys.readouterr().out
