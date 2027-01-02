"""Pins the land planner's roster half (2026-12-28): `deck.py lands --decks/--all/--craft`,
`suggest-homes` for a land, and what Command Tower makes in each deck.

Figures are Monte Carlo on a roster that changes, so what is pinned is structure: every cut
named for a land is a land, a stopped run carries on, workers do not change an answer, and no
reader counts a "commander's color identity" land as five colours."""
import ast
import json
import os
import subprocess
import sys
from types import SimpleNamespace as NS

import pytest

import deck as D
import wishlist

SCRIPTS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts")
TOWER = "{T}: Add one mana of any color in your commander's color identity."


@pytest.fixture
def quick(monkeypatch, tmp_path):
    for k, v in (("_LP_SCREEN", 40), ("_LP_CROSS", 60), ("_LP_FINAL", 80),
                 ("LAND_FIT_GAMES", 60), ("LAND_PLAN_RETEST_GAMES", 60), ("LAND_JOBS", 1)):
        monkeypatch.setattr(D, k, v)
    monkeypatch.setattr(D, "LAND_PLAN_CACHE", str(tmp_path / "plans.json"))


def _only(monkeypatch, *ids):
    few = [d for d in D.roster_decks() if d["id"] in ids]
    assert len(few) == len(ids)
    monkeypatch.setattr(D, "roster_decks", lambda: few)


def _lands_args(**kw):
    base = dict(id=None, decks=None, all=False, craft=None, owned=False, unowned=False,
                keep=None, allow_cut=None, max=1)
    return NS(**{**base, **kw})


class TestCommandTower:
    CARDS = [(1, "Command Tower", "", ""), (20, "Plains", "", "")]
    CD = {"command tower": {"name": "Command Tower", "type": "Land", "text": TOWER, "colors": ""},
          "white legend": {"name": "White Legend", "type": "Legendary Creature — Human",
                           "text": "", "colors": "W"}}
    META = {"format": "Brawl", "commander": "White Legend"}

    def test_sources_follow_the_commander(self):
        src = D.deck_color_sources(self.CARDS, {}, self.CD, deck_meta=self.META)
        assert src == {"W": 21, "U": 0, "B": 0, "R": 0, "G": 0}
        # Outside a commander format the ability makes no mana at all.
        assert D.deck_color_sources(self.CARDS, {}, self.CD, deck_meta={"format": "Standard"}) \
            == {"W": 20, "U": 0, "B": 0, "R": 0, "G": 0}

    def test_a_phantom_black_source_hid_a_double_pip(self):
        """`{W/B}` is a white pip in a deck with no black: one invented black source made it
        'either half', and the depth warning went quiet."""
        few = [(1, "Command Tower", "", ""), (7, "Plains", "", "")]
        right = D.deck_color_sources(few, {}, self.CD, deck_meta=self.META)
        wrong = D.deck_color_sources(few, {}, self.CD)
        assert D.pip_depth_warning("{W/B}{W/B}{W/B}", right, total=60)
        assert D.pip_depth_warning("{W/B}{W/B}{W/B}", wrong, total=60) is None

    def test_land_value_reads_it_as_a_perfect_fit(self):
        row = {"Card Text": TOWER, "Color(s)": ""}
        three = set("WUB")
        real = wishlist._land_value({"Card Text": "{T}: Add {W}, {U}, or {B}."}, three)
        assert wishlist._land_value(row, three, commander=three) == real
        assert wishlist._land_value(row, three) < real              # unknown: five colours
        assert wishlist._land_value(row, three, commander=set()) == 3.5     # makes nothing

    def test_the_wishlist_knows_each_decks_commander(self):
        got = wishlist._deck_commander_map()
        assert got["78-brawl"] == set("GWU") and got["1"] == set()

    @pytest.mark.parametrize("fn, kw", [("deck_color_sources", "deck_meta"),
                                        ("_figure_lookup", "deck_meta")])
    def test_every_caller_passes_the_deck_header(self, fn, kw):
        """The default is the wrong answer in a Brawl deck, so no caller may rely on it."""
        seen = 0
        for f in ("deck.py", "builder.py", "wishlist.py", "build_dashboard.py"):
            with open(os.path.join(SCRIPTS, f), encoding="utf-8") as fh:
                tree = ast.parse(fh.read())
            for n in ast.walk(tree):
                if isinstance(n, ast.Call) and fn == getattr(n.func, "id",
                                                             getattr(n.func, "attr", "")):
                    seen += 1
                    assert kw in {k.arg for k in n.keywords}, f"{f}:{n.lineno}"
        assert seen >= 2


class TestLandFit:
    def test_the_cut_is_a_land_the_planner_would_cut(self, quick):
        d = D.find_deck("96")
        f = D.land_fit(d, "Flooded Strand")
        meta, cards = D.parse_deck_file(d["path"])
        cd = D.load_card_data()
        assert set(f) == {"gain", "err", "cut"}
        assert f["cut"].lower() in D.BASICS or "Land" in cd[f["cut"].lower()]["type"]
        names, models = D._land_slots(cards, cd, D.deck_commander_colors(meta, cd))
        slots, _k = D.cuttable_lands(names, models, cd, D.land_keep_context(meta, cards, cd))
        assert f["cut"] in slots.values()

    def test_a_land_that_makes_no_colour_is_priced_as_a_cost(self, quick, monkeypatch):
        monkeypatch.setattr(D, "_LP_CROSS", 1500)
        f = D.land_fit(D.find_deck("96"), "Rogue's Passage")
        assert f["gain"] < 0 < f["err"]

    def test_mana_it_cannot_price_is_not_guessed(self, quick):
        assert D.land_fit(D.find_deck("96"), "Lotus Field") == {}


class TestSuggestHomesForALand:
    def test_a_pure_mana_land_is_placed_by_measurement_alone(self, quick, monkeypatch, capsys):
        # Several decks the land helps by half a point, not one: these are live lists, and on
        # 2027-01-02 one land swap each in 88 and 96 left the old list with no helped deck.
        _only(monkeypatch, "88", "90", "91", "96", "98", "122", "124", "1")
        monkeypatch.setattr(D, "LAND_FIT_GAMES", 1500)       # enough to clear its own error
        assert D.cmd_suggest_homes(NS(card="Flooded Strand", any_format=False)) == 0
        out = capsys.readouterr().out
        assert "Where it helps the mana" in out and "strength" not in out
        assert "Already in: 98" in out
        assert "Not legal in the format of 1 other deck" in out       # deck 1 is Standard
        cd = D.load_card_data()
        cuts = [ln.split("−")[1].split("   ")[0].strip() for ln in out.splitlines() if "−" in ln]
        assert cuts and all(c.lower() in D.BASICS or "Land" in cd[c.lower()]["type"]
                            for c in cuts)

    def test_a_land_with_an_ability_keeps_the_theme_rows_with_a_land_cut(
            self, quick, monkeypatch, capsys):
        _only(monkeypatch, "101", "42", "96")
        assert D.cmd_suggest_homes(NS(card="Hobbit Hole", any_format=False)) == 0
        theme = capsys.readouterr().out.split("By what else it does")[1]
        cuts = [ln.split("cut ~ ")[1].split(" (")[0] for ln in theme.splitlines() if "cut ~ " in ln]
        cd = D.load_card_data()
        assert cuts and all(c.lower() in D.BASICS or "Land" in cd[c.lower()]["type"]
                            for c in cuts)
        assert "on curve)" in theme

    def test_a_nonland_still_takes_the_theme_path(self, monkeypatch, capsys):
        _only(monkeypatch, "101", "42")
        monkeypatch.setattr(D, "_print_land_homes", lambda *a: pytest.fail("not a land"))
        assert D.cmd_suggest_homes(NS(card="Sheoldred's Edict", any_format=False)) == 0
        assert "strength" in capsys.readouterr().out


class TestDeckList:
    def test_a_range_takes_the_variants_and_an_id_takes_one(self):
        got, bad = D.expand_deck_ids(["55-56", "78-brawl,55"])
        ids = [d["id"] for d in got]
        assert {"55", "55a", "56", "56-brawl", "78-brawl"} <= set(ids) and "78" not in ids
        assert len(ids) == len(set(ids)) and not bad

    def test_unknown_ids_are_named(self):
        assert D.expand_deck_ids(["9999", "700-710"])[1] == ["9999", "700-710"]


class TestRosterRun:
    JOBS = [("plan", i, {"owned": True}) for i in ("1", "2", "4", "5")]

    def test_a_stopped_run_carries_on(self, quick, monkeypatch, capsys):
        ran = []

        def job(j):
            if len(ran) == 2:
                raise KeyboardInterrupt
            ran.append(j[1])
            return {"deck": j[1]}
        monkeypatch.setattr(D, "_land_job", job)
        with pytest.raises(KeyboardInterrupt):
            D.run_land_jobs(self.JOBS, "planned")
        monkeypatch.setattr(D, "_land_job", lambda j: ran.append(j[1]) or {"deck": j[1]})
        out = D.run_land_jobs(self.JOBS, "planned")
        assert ran == ["1", "2", "4", "5"]
        assert [out[i]["deck"] for i in range(4)] == ran
        assert "2 of 4 already saved" in capsys.readouterr().err

    def test_new_data_or_options_are_planned_again(self, quick, monkeypatch):
        ran = []
        monkeypatch.setattr(D, "_land_job", lambda j: ran.append(j) or {})
        D.run_land_jobs(self.JOBS[:1], "x")
        D.run_land_jobs(self.JOBS[:1], "x")
        assert len(ran) == 1
        D.run_land_jobs([("plan", "1", {"owned": False})], "x")
        assert len(ran) == 2
        monkeypatch.setattr(D, "_land_plan_signature", lambda: "changed")
        D.run_land_jobs(self.JOBS[:1], "x")
        assert len(ran) == 3
        with open(D.LAND_PLAN_CACHE) as fh:
            assert len(json.load(fh)["rows"]) == 1          # stale entries are dropped

    def test_a_damaged_save_file_is_ignored(self, quick, monkeypatch):
        with open(D.LAND_PLAN_CACHE, "w") as fh:
            fh.write('["not", "a", "store"]')
        monkeypatch.setattr(D, "_land_job", lambda j: {"ok": 1})
        assert D.run_land_jobs(self.JOBS[:1], "x") == {0: {"ok": 1}}

    def test_workers_do_not_change_the_answer(self):
        """In its own process: the test runner is threaded, and forking that is unsafe."""
        code = ("import sys; sys.path.insert(0, 'scripts'); import deck as D\n"
                "D._LP_CROSS = D.LAND_FIT_GAMES = 80\n"
                "jobs = [('fit', i, {'card': 'Flooded Strand'}) for i in ('96', '56-brawl')]\n"
                "D.LAND_JOBS = 1; one = D.run_land_jobs(jobs, 'x', save=False)\n"
                "D.LAND_JOBS = 2; two = D.run_land_jobs(jobs, 'x', save=False)\n"
                "assert one[0] and one == two; print('same')")
        r = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True,
                           cwd=os.path.dirname(SCRIPTS), timeout=120)
        assert r.stdout.strip() == "same", r.stderr

    @pytest.mark.parametrize("kw, said", [
        ({"id": "1", "decks": ["2"]}, "no single deck id"),
        ({"decks": ["2"], "keep": ["Forest"]}, "--keep"),
        ({"decks": ["2"], "all": True}, "pick one"),
        ({"decks": ["9999"]}, "No roster deck for: 9999"),
        ({"decks": ["2"], "craft": 0}, "at least 1"),
        ({"decks": ["2"], "craft": 3, "owned": True}, "owned lands first"),
        ({"id": "1", "craft": 3}, "looks across decks"),
        ({}, "Name a deck id")])
    def test_bad_input_is_refused(self, kw, said, capsys):
        assert D.cmd_lands(_lands_args(**kw)) == 1
        assert said in capsys.readouterr().err

    def test_the_roster_table_sorts_by_gain(self, quick, monkeypatch, capsys):
        plans = {"1": (1.0, [["Swamp", "Blood Crypt", 1.0, 0.1]]), "2": (0.0, []),
                 "4": (3.0, [["Island", "Watery Grave", 3.0, 0.1]])}
        monkeypatch.setattr(D, "_land_job", lambda j: {
            "ok": True, "before": 50.0, "gain": plans[j[1]][0], "err": 0.1, "more": False,
            "swaps": plans[j[1]][1], "lands": {}})
        assert D.cmd_lands(_lands_args(decks=["1", "2", "4"])) == 0
        out = capsys.readouterr().out
        assert out.index("Watery Grave") < out.index("Blood Crypt")
        assert "Nothing worth swapping in 1: 2" in out

    def test_craft_ranks_on_the_measured_set_over_the_owned_plan(self, quick, monkeypatch, capsys):
        """`Twin` looks best alone but does the same job as `Wide`; measured together it adds
        nothing, so it must not take a craft slot."""
        asked = []

        def job(j):
            kind, _did, opt = j
            asked.append((kind, opt))
            if kind == "singles":
                return {"Twin": 0.9, "Wide": 0.8, "Small": 0.4}
            adds = [("Owned", 1.0)] if kind == "plan" else [
                (n, g) for n, g in (("Wide", 0.8), ("Small", 0.4)) if n in opt["only"]]
            return {"ok": True, "before": 50.0, "gain": sum(g for _n, g in adds), "err": 0.1,
                    "more": False, "swaps": [["Forest", n, g, 0.1] for n, g in adds],
                    "lands": {n: [0, "Rare", ""] for n, _g in adds}}
        monkeypatch.setattr(D, "_land_job", job)
        assert D.cmd_lands(_lands_args(decks=["1", "2"], craft=2)) == 0
        out = capsys.readouterr().out
        assert out.index("Wide") < out.index("Small") and "Twin" not in out
        assert all(o["base"] == [["Forest", "Owned"]] for k, o in asked if k != "plan")
        assert asked[-1][1]["only"] == ["Small", "Wide"]           # the final set, on its own
