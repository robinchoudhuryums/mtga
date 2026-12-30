"""Builder projects (scripts/builder.py): the data model, its derivation and its CLI.

Every test works on a scratch `builds/` directory and a scratch COPY of a deck file, so the
repo's own builds and decks are never written (G-88). The source deck is a frozen copy of deck
96 in tests/fixtures/ — a real, legal 100-card list that the Builder board cannot edit.
"""
import glob
import json
import re
import os
import shutil
import subprocess
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(REPO, "scripts"))
import builder as B  # noqa: E402
import deck as D  # noqa: E402

FIXTURE_DECK = os.path.join(HERE, "fixtures", "builder-glarb.txt")


@pytest.fixture
def scratch(tmp_path, monkeypatch):
    """A scratch builds/ dir plus a scratch copy of the FIXTURE deck; returns (deck_path, tmp_path).

    The fixture (tests/fixtures/builder-glarb.txt) is a frozen copy of deck 96. Until
    2026-11-05 this copied the LIVE deck 96 and patched it into shape, and the live deck is
    edited from the Builder board: an owner trim broke 35 tests one day and two the next."""
    monkeypatch.setattr(B, "BUILDS_DIR", str(tmp_path / "builds"))
    monkeypatch.setattr(D, "RECS_CSV", str(tmp_path / "recommendations.csv"))
    dst = tmp_path / "deck96.txt"
    shutil.copy(FIXTURE_DECK, dst)
    return str(dst), tmp_path


def _one_less_island(text):
    """A list change that touches no reason's card: one Island fewer, whatever the count is
    today. The owner's 2026-11-03 land package halved deck 96's Islands, and three tests that
    edited a literal Island count failed on a sound check_build."""
    m = re.search(r"^(\d+) Island \(", text, re.M)
    assert m and int(m.group(1)) > 1, "the fixture deck no longer runs two or more Islands"
    return text[:m.start(1)] + str(int(m.group(1)) - 1) + text[m.end(1):]


def _new(deck_path):
    return B.new_build("t", [deck_path], keys=["G"], title="Test")


class TestBuildFile:
    def test_new_writes_decks_and_default_piles(self, scratch):
        deck_path, _ = scratch
        b = _new(deck_path)
        assert [d["key"] for d in b["decks"]] == ["G"]
        assert [p["key"] for p in b["piles"]] == ["G", "N"]   # one deck: no "either" pile
        assert os.path.exists(B.build_path("t"))
        with pytest.raises(B.BuildError):
            _new(deck_path)                                     # never overwrites

    def test_two_decks_get_an_either_pile_and_distinct_keys(self, scratch):
        deck_path, tmp = scratch
        other = tmp / "deck75.txt"
        shutil.copy(D.find_deck("75-brawl")["path"], other)
        b = B.new_build("two", [deck_path, str(other)])
        keys = [d["key"] for d in b["decks"]]
        assert len(set(keys)) == 2
        assert "B" in [p["key"] for p in b["piles"]]

    def test_add_resolves_names_and_refuses_unknown_before_writing(self, scratch):
        deck_path, _ = scratch
        b = _new(deck_path)
        added, present = B.add_cards(b, ["krang, the all-powerful", "Counterspell"], pile="G")
        assert added == ["Krang, the All-Powerful", "Counterspell"] and present == []
        assert B.add_cards(b, ["Counterspell"], pile="G") == ([], ["Counterspell"])
        before = list(b["cards"])
        with pytest.raises(B.BuildError, match="not a known Arena card"):
            B.add_cards(b, ["Opt", "Hedron Crab"], pile="G")   # Hedron Crab is not on Arena
        assert b["cards"] == before                              # nothing half-added

    def test_two_faced_cards_have_one_name(self, scratch):
        """A card filed under its front in the library resolved to the front and an unowned
        one to the full name, so one card could sit on a board twice (2026-12-29)."""
        full = "Jin-Gitaxias // The Great Synthesis"
        assert B.resolve_name("Jin-Gitaxias") == B.resolve_name(full) == full
        assert B.resolve_name("Glamdring") == "Glamdring"       # a different card's whole name
        deck_path, _ = scratch
        b = _new(deck_path)
        assert B.add_cards(b, ["Jin-Gitaxias"], pile="G") == ([full], [])
        assert B.add_cards(b, [full, "Jin-Gitaxias"], pile="G") == ([], [full, full])

    def test_a_record_stored_under_its_front_name_is_still_that_card(self, scratch):
        full, front = "Jin-Gitaxias // The Great Synthesis", "Jin-Gitaxias"
        deck_path, _ = scratch
        b = _new(deck_path)
        b["cards"].append({"name": front, "pile": "G", "src": "added"})
        B.set_reason(b, full, "Draws seven.")
        B.set_verdict(b, full, "G", "★★")
        B.set_hidden(b, full, "interaction")
        assert B.place_card(b, full, "N") == front
        assert set(b["reasons"]) == set(b["verdicts"]) == set(b["hidden"]) == {front}
        assert B.add_cards(b, [full], pile="G") == ([], [front])
        # A mark on the page's spelling is settled whichever spelling the deck file uses.
        parsed = B.picks_from_db(b, [{"card": front, "picks": ["addG"]}])
        assert (front, "addG", False) in B.plan_apply(b, parsed, "t")[deck_path]["consume"]

    def test_the_page_draws_it_once(self, scratch):
        full, front = "Jin-Gitaxias // The Great Synthesis", "Jin-Gitaxias"
        deck_path, _ = scratch
        text = open(deck_path, encoding="utf-8").read()
        if front not in text:
            text = text.replace("# Lands", f"1 {full} (MOM) 65\n\n# Lands", 1)
        with open(deck_path, "w", encoding="utf-8") as fh:
            fh.write(text)
        b = _new(deck_path)
        b["cards"].append({"name": front, "pile": "G", "src": "added"})
        data = B.derive(b, tempo=False)
        assert [c["n"] for c in data["cards"] if c["n"].startswith(front)] == [front]
        assert [x["n"] for x in data["meta"]["live"]["G"]["list"]
                if x["n"].startswith(front)] == [front]

    def test_the_deck_figures_say_which_spells_are_also_lands(self, scratch):
        deck_path, _ = scratch
        with open(deck_path, encoding="utf-8") as fh:
            text = fh.read()
        with open(deck_path, "w", encoding="utf-8") as fh:
            fh.write(text + "\n1 Fell the Profane // Fell Mire (MH3) 244\n")
        live = B.derive(_new(deck_path), tempo=False)["meta"]["live"]["G"]
        want = D.also_land_cards(D.parse_deck_file(deck_path)[1], D.load_card_data())
        assert live["also_lands"] == len(want) and "Fell the Profane" in str(want)
        assert isinstance(live["floor_note"], str)

    def test_check_names_a_card_listed_twice(self, scratch):
        deck_path, _ = scratch
        b = _new(deck_path)
        for n in ("Jin-Gitaxias", "Jin-Gitaxias // The Great Synthesis"):
            b["cards"].append({"name": n, "pile": "G", "src": "added"})
        assert [m for s, m in B.check_build(b) if s == "duplicate"] == [
            "one card is on the build 2 times: Jin-Gitaxias; Jin-Gitaxias // The Great Synthesis"]

    def test_place_and_reason_validate_their_inputs(self, scratch):
        deck_path, _ = scratch
        b = _new(deck_path)
        B.add_cards(b, ["Opt"], pile="G")
        with pytest.raises(B.BuildError, match="no pile"):
            B.place_card(b, "Opt", "Z")
        with pytest.raises(B.BuildError, match="not in this build"):
            B.set_reason(b, "Counterspell", "x")
        B.set_reason(b, "Opt", "Scry then draw; Matoya draws again.", group="Draw")
        r = b["reasons"]["Opt"]
        assert r["group"] == "Draw" and set(r["graded_at"]) == {deck_path}


class TestReasonAdd:
    def test_reason_add_puts_the_card_on_the_build_first(self, scratch, capsys):
        """B3 (2026-11-29): a reason for a card not on the build failed and needed a separate
        `add` pass; --add (and --pile) does both in one write."""
        deck_path, _ = scratch
        _new(deck_path)
        assert B.main(["reason", "t", "Counterspell", "--text", "x"]) != 0          # unchanged default
        assert B.main(["reason", "t", "Counterspell", "--text", "x", "--pile", "G"]) != 0
        assert "--pile goes with --add" in capsys.readouterr().err
        assert B.main(["reason", "t", "counterspell", "--text", "Hard counter.", "--add", "--pile", "G"]) == 0
        b = B.load_build("t")
        assert B._card_entry(b, "Counterspell")["pile"] == "G"
        assert b["reasons"]["Counterspell"]["text"] == "Hard counter."
        assert B.main(["reason", "t", "Counterspell", "--text", "Again.", "--add"]) == 0   # already on: fine
        assert B._card_entry(B.load_build("t"), "Counterspell")["pile"] == "G"


class TestSuggest:
    """B1 (2026-11-29): a suggested swap is written as BOTH halves, each naming the other in
    `pair`, so the page's paired accept never depends on parsing the reason's wording."""

    def _dump(self, tmp, docs):
        d = tmp / "db" / "picks"
        d.mkdir(parents=True)
        for did, version, data in docs:
            (d / f"{did}.json").write_text(json.dumps({"id": did, "version": version, "data": data}))
        return str(tmp / "db")

    def test_swap_writes_both_halves_with_pair(self, scratch):
        deck_path, tmp = scratch
        b = _new(deck_path)
        B.add_cards(b, ["Negate"], pile="G")
        db = self._dump(tmp, [("fraying-sanity", "v7", {"card": "Fraying Sanity", "picks": ["protG"],
                                                        "sug": [{"v": "protG", "why": "keep"}]})])
        ops = B.suggest_ops(b, B.read_db_dump(db), [("Negate", "Fraying Sanity", "Counter.", "Weakest mill.")],
                            versions=B.db_versions(db))
        by = {o["doc_id"]: o for o in ops}
        add, cut = by["negate"], by["fraying-sanity"]
        assert add["op"] == "set" and add["data"]["picks"] == [] and add["data"]["card"] == "Negate"
        assert add["data"]["sug"] == [{"v": "addG", "why": "Counter.", "pair": "Fraying Sanity"}]
        assert cut["op"] == "update" and cut["if_version"] == "v7" and set(cut["data"]) == {"sug"}
        assert cut["data"]["sug"] == [{"v": "protG", "why": "keep"},
                                      {"v": "cutG", "why": "Weakest mill.", "pair": "Negate"}]

    def _bare_dump(self, tmp, docs, listing=None):
        """The dump ArtifactData `list` + out_dir REALLY writes: bare records, versions only
        in the tool result (optionally saved as versions.txt)."""
        d = tmp / "bare" / "picks"
        d.mkdir(parents=True)
        for did, data in docs:
            (d / f"{did}.json").write_text(json.dumps(data))
        if listing is not None:
            (tmp / "bare" / "versions.txt").write_text(listing)
        return str(tmp / "bare")

    def test_a_bare_dump_without_versions_is_refused_before_writing(self, scratch):
        """2026-12-14: two board batches failed because the dump carried no versions and
        `suggest` emitted unpinned updates. It must refuse offline, naming the fix."""
        deck_path, tmp = scratch
        b = _new(deck_path)
        B.add_cards(b, ["Negate"], pile="G")
        db = self._bare_dump(tmp, [("fraying-sanity", {"card": "Fraying Sanity", "picks": []})])
        with pytest.raises(B.BuildError, match="versions.txt"):
            B.suggest_ops(b, B.read_db_dump(db), [("Negate", "Fraying Sanity", "", "")],
                          versions=B.db_versions(db), dump=db)

    def test_versions_come_from_the_pasted_list_result(self, scratch):
        deck_path, tmp = scratch
        b = _new(deck_path)
        B.add_cards(b, ["Negate"], pile="G")
        listing = ('2 documents from collection "picks" saved as JSON files under "/x/picks":\n'
                   '- "fraying-sanity"  74 bytes  version 3  "/x/picks/fraying-sanity.json"\n'
                   '- "opt"  66 bytes  version 1  "/x/picks/opt.json"\n')
        db = self._bare_dump(tmp, [("fraying-sanity", {"card": "Fraying Sanity", "picks": []})],
                             listing)
        assert B.db_versions(db) == {"fraying-sanity": 3, "opt": 1}
        ops = B.suggest_ops(b, B.read_db_dump(db), [("Negate", "Fraying Sanity", "", "")],
                            versions=B.db_versions(db), dump=db)
        cut = next(o for o in ops if o["doc_id"] == "fraying-sanity")
        assert cut["if_version"] == 3

    def test_lone_cut_has_no_pair_and_bad_names_write_nothing(self, scratch):
        deck_path, tmp = scratch
        b = _new(deck_path)
        db = self._dump(tmp, [])
        ops = B.suggest_ops(b, [], [("", "Fraying Sanity", "", "Weak.")])
        assert ops[0]["data"]["sug"] == [{"v": "cutG", "why": "Weak."}]
        with pytest.raises(B.BuildError, match="not on the build"):
            B.suggest_ops(b, [], [("Negate", "Fraying Sanity", "", "")])
        B.add_cards(b, ["Negate"], pile="G")
        with pytest.raises(B.BuildError, match="not in deck G"):
            B.suggest_ops(b, [], [("Negate", "Opt", "", "")])
        with pytest.raises(B.BuildError, match="already in deck G"):
            B.suggest_ops(b, [], [("Fraying Sanity", "", "", "")])

    def test_cli_writes_the_batch_file(self, scratch, capsys):
        deck_path, tmp = scratch
        b = _new(deck_path)
        B.add_cards(b, ["Negate"], pile="G")
        B.save_build("t", b)
        db = self._dump(tmp, [])
        assert B.main(["suggest", "t", "--db", db, "--swap", "Negate=Fraying Sanity",
                       "--why-add", "a", "--why-cut", "c"]) == 0
        ops = json.loads((tmp / "db" / "suggest.json").read_text())
        assert sorted(o["doc_id"] for o in ops) == ["fraying-sanity", "negate"]
        assert "cutG ⇄ Negate" in capsys.readouterr().out
        rows = tmp / "rows.tsv"
        rows.write_text("# add\tcut\nNegate\tFraying Sanity\tx\ty\n")
        assert B._read_suggest_rows(str(rows)) == [("Negate", "Fraying Sanity", "x", "y")]


class TestCheck:
    def test_clean_build_reports_only_work_in_progress(self, scratch):
        deck_path, _ = scratch
        b = _new(deck_path)
        B.add_cards(b, ["Opt"], pile="G")
        B.add_cards(b, ["Preordain"])                    # no pile yet
        sev = {s for s, _ in B.check_build(b)}
        assert "stale" not in sev and "unknown" not in sev
        assert "unplaced" in sev and "reasonless" in sev

    def test_a_deck_change_marks_only_the_reasons_it_touches_stale(self, scratch):
        # Since 2026-11-03 a reason is stale only when a card that entered or left the deck is
        # its own card or named in its text; one fewer Island touches neither reason here.
        deck_path, _ = scratch
        b = _new(deck_path)
        B.add_cards(b, ["Opt", "Murder"], pile="G")
        B.set_reason(b, "Opt", "fine")
        B.set_reason(b, "Murder", "better than Dictate of Kruphix here")
        assert not [m for s, m in B.check_build(b) if s == "stale"]
        text = open(deck_path, encoding="utf-8").read()
        open(deck_path, "w", encoding="utf-8").write(_one_less_island(text))
        assert not [m for s, m in B.check_build(b) if s == "stale"]
        text = open(deck_path, encoding="utf-8").read()
        open(deck_path, "w", encoding="utf-8").write(
            "\n".join(l for l in text.split("\n") if not l.startswith("1 Dictate of Kruphix (")) + "\n")
        stale = [m for s, m in B.check_build(b) if s == "stale"]
        assert len(stale) == 1 and stale[0].startswith("Murder:")

    def test_a_notes_edit_does_not_mark_reasons_stale(self, scratch):
        deck_path, _ = scratch
        b = _new(deck_path)
        B.add_cards(b, ["Opt"], pile="G")
        B.set_reason(b, "Opt", "fine")
        with open(deck_path, "a", encoding="utf-8") as fh:
            fh.write("#: notes: an extra line of prose\n")
        assert not [m for s, m in B.check_build(b) if s == "stale"]

    def test_stale_summary_is_none_when_clean_and_names_the_command_when_not(self, scratch):
        deck_path, _ = scratch
        b = _new(deck_path)
        B.add_cards(b, ["Opt"], pile="G")
        B.set_reason(b, "Opt", "beside Counterspell")
        B.save_build("t", b)
        assert B.stale_summary("t") is None
        text = open(deck_path, encoding="utf-8").read()
        open(deck_path, "w", encoding="utf-8").write(
            "\n".join(l for l in text.split("\n") if not l.startswith("1 Counterspell (")) + "\n")
        line = B.stale_summary("t")
        assert line and "builder.py check t" in line
        # The roster sweep folds every open board's stale reasons into ONE line…
        lines = B.roster_stale_lines(["t"])
        assert len(lines) == 1 and lines[0].startswith("builder: 1 reason(s) on 1 open board(s)")
        # …and a CLOSED board drops out of both (2026-12-14: 17 lines, 690 reasons).
        b = B.load_build("t")
        B.set_status(b, True)
        B.save_build("t", b)
        assert B.stale_summary("t") is None and B.roster_stale_lines(["t"]) == []
        B.set_status(b, False)
        assert "status" not in b and "closed_at" not in b

    def test_save_build_keeps_a_bounded_number_of_backups(self, scratch, monkeypatch):
        """Every `place` / `reason` call rewrites build.json; 626 backups piled up for one
        board. `save_build` keeps the newest BUILD_BACKUPS_KEPT."""
        deck_path, _ = scratch
        monkeypatch.setattr(B, "BUILD_BACKUPS_KEPT", 3)
        b = _new(deck_path)
        for i in range(6):
            b["title"] = f"t{i}"
            B.save_build("t", b)
        baks = [f for f in os.listdir(os.path.dirname(B.build_path("t"))) if f.endswith(".bak")]
        assert len(baks) == 3


class TestPicks:
    COPY = (
        "Notes:\n  - Krang, the All-Powerful — check with Bruvac\n"
        "Add to Glarb:\n  - Krang, the All-Powerful\n\n"
        "Glarb ({deck}):\n"
        '  python3 scripts/deck.py swap {deck} --package "Dictate of Kruphix=Krang, the All-Powerful" '
        '"Opt=Visions of Beyond"\n'
        "  adds with no cut chosen: Drowned Secrets\n"
    )

    def test_parse_reads_pairs_loose_adds_and_notes(self):
        p = B.parse_picks(self.COPY.format(deck="96"))
        assert p["decks"]["96"]["pairs"] == [("Dictate of Kruphix", "Krang, the All-Powerful"),
                                             ("Opt", "Visions of Beyond")]
        assert p["decks"]["96"]["adds"] == ["Drowned Secrets"]
        assert p["notes"] == ["Krang, the All-Powerful — check with Bruvac"]

    def test_report_keeps_valid_pairs_and_explains_the_rest(self, scratch):
        deck_path, _ = scratch
        b = _new(deck_path)
        lines = B.picks_report(b, self.COPY.format(deck=deck_path))
        swap = [ln for ln in lines if ln.startswith("python3 scripts/deck.py swap")]
        assert len(swap) == 1 and '"Dictate of Kruphix=Krang, the All-Powerful"' in swap[0]
        assert any("Opt is not in" in ln for ln in lines)       # cut must be in the deck
        assert any("Drowned Secrets" in ln for ln in lines)


class TestDerive:
    def test_derive_fills_the_fields_the_board_reads(self, scratch):
        deck_path, _ = scratch
        b = _new(deck_path)
        B.add_cards(b, ["Counterspell", "Opt"], pile="G")
        B.set_reason(b, "Opt", "fine", group="Draw")
        data = B.derive(b, tempo=False)
        cs = next(c for c in data["cards"] if c["n"] == "Counterspell")
        opt = next(c for c in data["cards"] if c["n"] == "Opt")
        for f in ("c", "mv", "t", "r", "o", "p", "x", "ro", "ri", "rc", "mf", "land", "iG", "pG"):
            assert f in cs, f
        assert cs["iG"] is True and opt["iG"] is False           # deck 96 runs Counterspell
        assert cs["ri"] == 1 and "Interaction" in cs["ro"]
        assert opt["w"] == "fine" and opt["g"] == "Draw"
        live = data["meta"]["live"]["G"]
        assert live["floor"] in "ABCD" and live["req"]["A"][0] >= live["req"]["B"][0]
        assert live["list"] and all("r" in x for x in live["list"])
        assert "W" not in live["sources"]                        # declared colours only


class TestRepoBuilds:
    def test_every_repo_build_is_well_formed(self):
        """Structure only — staleness is a soft warning by design, so it is not asserted."""
        for slug in B.all_builds():
            b = B.load_build(slug)
            piles = {p["key"] for p in b["piles"]}
            assert b["decks"] and all(D.find_deck(d["id"]) for d in b["decks"]), slug
            assert all(c["pile"] in piles for c in b["cards"]), slug
            assert set(b["reasons"]) <= {c["name"] for c in b["cards"]}, slug
            keys = [D._ms_key(c["name"]) for c in b["cards"]]
            assert len(keys) == len(set(keys)), f"{slug}: one card listed under two names"
            assert all("graded_at" in r for r in b["reasons"].values()), slug


class TestCli:
    def _run(self, *args):
        p = subprocess.run([sys.executable, os.path.join(REPO, "scripts", "builder.py"), *args],
                           capture_output=True, text=True, cwd=REPO)
        return p.returncode, p.stdout + p.stderr

    def test_unknown_build_exits_2_with_a_message(self):
        rc, out = self._run("check", "no-such-build")
        assert rc == 2 and "no build" in out

    def test_bad_build_name_is_refused(self):
        rc, out = self._run("check", "Bad Name")
        assert rc == 2 and "bad build name" in out


class TestProtectPicks:
    COPY = ("Glarb ({deck}):\n"
            "  protect: Counterspell; Murder\n"
            "  unprotect: Counterspell\n")

    def test_parse_reads_protect_and_unprotect(self):
        p = B.parse_picks(self.COPY.format(deck="96"))["decks"]["96"]
        assert p["protect"] == ["Counterspell", "Murder"] and p["unprotect"] == ["Counterspell"]

    def test_report_checks_requests_against_the_header(self, scratch):
        deck_path, _ = scratch
        b = _new(deck_path)
        lines = B.picks_report(b, self.COPY.format(deck=deck_path))
        assert any(ln.startswith("#   protect (header edit): Counterspell") for ln in lines)
        assert any("Murder is not in" in ln for ln in lines)               # not run by the deck
        assert any("Counterspell is not protected" in ln for ln in lines)  # cannot unprotect it


class TestVerdicts:
    """A verdict is one card's hand grade for one deck, stamped with that deck's list hash."""

    def test_aliases_normalise_and_unknown_marks_are_refused(self):
        assert [B.norm_verdict(x) for x in ("3", "strong", "*", "s", "m", "out")] == \
            ["★★★", "★★", "★", "◇", "△", "✗"]
        with pytest.raises(B.BuildError):
            B.norm_verdict("A+")

    def test_set_clear_and_pre_draft(self, scratch):
        deck_path, _ = scratch
        b = _new(deck_path)
        B.add_cards(b, ["Opt", "Murder"], pile="G")
        B.set_verdict(b, "Opt", "G", "2")
        B.set_verdict(b, "Murder", "g", "◇", pre=True)                 # key match is case-insensitive
        assert b["verdicts"]["Opt"]["G"]["m"] == "★★" and b["verdicts"]["Opt"]["G"]["graded_at"]
        assert b["verdicts"]["Murder"]["G"]["graded_at"] is None
        B.set_verdict(b, "Murder", "G", "-")
        assert "Murder" not in b["verdicts"]
        with pytest.raises(B.BuildError):
            B.set_verdict(b, "Opt", "Nope", "★")

    def test_derive_and_check_report_pre_draft_and_stale(self, scratch):
        deck_path, _ = scratch
        b = _new(deck_path)
        B.add_cards(b, ["Opt", "Murder", "Counterspell"], pile="G")
        B.set_verdict(b, "Opt", "G", "★★")
        B.set_verdict(b, "Murder", "G", "★", pre=True)
        B.set_reason(b, "Opt", "a cheap draw beside Counterspell")
        text = open(deck_path, encoding="utf-8").read()
        open(deck_path, "w", encoding="utf-8").write(_one_less_island(text))
        cards = {c["n"]: c for c in B.derive(b, tempo=False)["cards"]}
        assert cards["Opt"]["vs"] == {"G": ""}             # a basic count moved: nothing it concerns
        text = open(deck_path, encoding="utf-8").read()
        open(deck_path, "w", encoding="utf-8").write(
            "\n".join(l for l in text.split("\n") if not l.startswith("1 Counterspell (")) + "\n")
        cards = {c["n"]: c for c in B.derive(b, tempo=False)["cards"]}
        assert cards["Opt"]["vd"] == {"G": "★★"} and cards["Opt"]["vs"] == {"G": "stale"}
        assert cards["Murder"]["vs"] == {"G": "pre"} and cards["Counterspell"]["vd"] == {}
        line = next(m for s, m in B.check_build(b) if s == "verdicts")
        assert "1 with no verdict" in line and "1 pre-draft" in line and "1 graded before" in line

    def test_cli_file_validates_every_line_before_writing(self, scratch):
        deck_path, tmp = scratch
        B.save_build("t", _new(deck_path))
        b = B.load_build("t")
        B.add_cards(b, ["Opt"], pile="G")
        B.save_build("t", b)
        bad = tmp / "v.tsv"
        bad.write_text("Opt\tG\t★★\nOpt\tG\tA+\n", encoding="utf-8")
        assert B.main(["verdict", "t", "--file", str(bad)]) == 2
        assert "verdicts" not in B.load_build("t")                       # nothing half-written
        bad.write_text("# a comment\nOpt\tG\tstrong\n", encoding="utf-8")
        assert B.main(["verdict", "t", "--file", str(bad)]) == 0
        assert B.load_build("t")["verdicts"]["Opt"]["G"]["m"] == "★★"


class TestBenchAndKeepOutPicks:
    """Bench and Keep out are per deck: they sit in that deck's block of the copied text and
    are checked against the deck. A bench becomes a `deck.py flex --add` command (the deck
    file's #~ block); Keep out stays a no-edit note."""
    COPY = ("Glarb ({deck}):\n"
            "  bench: Murder; Counterspell\n"
            "  keep out: Krang, the All-Powerful\n")

    def test_parse_reads_bench_and_keep_out_per_deck(self):
        p = B.parse_picks(self.COPY.format(deck="96"))["decks"]["96"]
        assert p["bench"] == ["Murder", "Counterspell"] and p["out"] == ["Krang, the All-Powerful"]

    def test_report_lists_them_without_an_edit(self, scratch):
        deck_path, _ = scratch
        lines = B.picks_report(_new(deck_path), self.COPY.format(deck=deck_path))
        assert any(ln.startswith('python3 scripts/deck.py flex') and '"+Murder | BENCH (builder' in ln
                   and "--apply" not in ln for ln in lines)                # a dry-run command per card
        assert any(ln.startswith("#   keep out (no edit): Krang") for ln in lines)
        assert any("Counterspell is in" in ln and "cut it instead" in ln for ln in lines)
        assert not any(ln.startswith("python3 scripts/deck.py swap") for ln in lines)


class TestRender:
    URL = "https://cards.scryfall.io/normal/front/a/b/{}.jpg"

    def _fake_urls(self, monkeypatch):
        monkeypatch.setattr(B, "image_urls",
                            lambda slug, names, fetch=True: {n: self.URL.format(i) for i, n in enumerate(names)})

    def _data(self, path):
        import re
        s = open(path, encoding="utf-8").read()
        m = re.search(r'<script type="application/json" id="data">(.*?)</script>', s, re.S)
        return s, json.loads(m.group(1).replace("<\\/", "</"))

    def test_pages_render_is_a_whole_document_with_remote_images(self, scratch, monkeypatch):
        deck_path, tmp = scratch
        self._fake_urls(monkeypatch)
        b = B.new_build("t", [deck_path], keys=["G"], title="Test <&> build")
        B.add_cards(b, ["Counterspell"], pile="G")
        B.save_build("t", b)
        r = B.render("t", "pages", str(tmp / "out"), tempo=False)
        s, data = self._data(r["page"])
        assert s.startswith("<!doctype html>") and "__DATA__" not in s and "__TITLE__" not in s
        assert "<title>Test &lt;&amp;&gt; build</title>" in s
        assert data["meta"]["img"] == "remote" and data["meta"]["target"] == "pages"
        assert data["cards"][0]["im"].startswith("https://cards.scryfall.io/normal/")

    def test_page_carries_each_decks_arena_block_and_its_copy_button(self, scratch, monkeypatch):
        deck_path, tmp = scratch
        self._fake_urls(monkeypatch)
        B.save_build("t", _new(deck_path))
        r = B.render("t", "pages", str(tmp / "out"), tempo=False, images=False)
        s, data = self._data(r["page"])
        assert data["meta"]["live"]["G"]["arena"] == B._deck().arena_block(deck_path)
        assert "data-arena=" in s and "Copy Arena import" in s

    def test_artifact_render_uses_local_files(self, scratch, monkeypatch):
        deck_path, tmp = scratch
        self._fake_urls(monkeypatch)
        b = _new(deck_path)
        B.add_cards(b, ["Counterspell"], pile="G")
        B.save_build("t", b)
        r = B.render("t", "artifact", str(tmp / "out"), tempo=False, images=False)
        s, data = self._data(r["page"])
        assert not s.startswith("<!doctype") and data["meta"]["img"] == "local"
        assert "im" not in data["cards"][0]
        assert not os.path.exists(tmp / "out" / "img")                   # images=False fetches nothing

    def test_unknown_target_is_refused(self, scratch):
        deck_path, tmp = scratch
        _new(deck_path)
        with pytest.raises(B.BuildError, match="unknown target"):
            B.render("t", "pdf", str(tmp / "out"), tempo=False, images=False)


class TestBatch2b:
    def test_hidden_roles_are_recorded_validated_and_removable(self, scratch):
        deck_path, _ = scratch
        b = _new(deck_path)
        B.add_cards(b, ["Opt"], pile="G")
        B.set_hidden(b, "opt", "card-advantage")
        assert b["hidden"] == {"Opt": ["card advantage"]}
        with pytest.raises(B.BuildError, match="unknown role"):
            B.set_hidden(b, "Opt", "ramp")
        with pytest.raises(B.BuildError, match="not in this build"):
            B.set_hidden(b, "Counterspell", "interaction")
        B.set_hidden(b, "Opt", "card advantage", remove=True)
        assert b["hidden"] == {}

    def test_derive_adds_deck_only_cards_and_the_2b_fields(self, scratch):
        deck_path, _ = scratch
        b = _new(deck_path)
        B.add_cards(b, ["Opt"], pile="G")
        B.set_hidden(b, "Opt", "card advantage")
        data = B.derive(b, tempo=False)
        opt = next(c for c in data["cards"] if c["n"] == "Opt")
        assert opt["hc"] == ["card advantage"] and isinstance(opt["hr"], list)
        assert re.fullmatch(r"[A-Z0-9]{2,6} \S+", opt["pr"])            # a printing for /ingest
        listed = {x["n"] for x in data["meta"]["live"]["G"]["list"]}
        deck_only = [c for c in data["cards"] if c["p"] is None]
        assert {c["n"] for c in deck_only} == listed - {"Opt"}          # every list card has a record
        assert all(c["iG"] for c in deck_only)

    def test_ownership_and_hidden_lines_round_trip_through_picks(self, scratch):
        deck_path, _ = scratch
        b = _new(deck_path)
        text = ("Ownership (I own exactly — /ingest it with reconcile_crafts --set-exact):\n"
                "  3 Deathrite Shaman (EA3) 15\n  0 Opt\n"
                "Counts as interaction:\n  - Deathrite Shaman\n")
        p = B.parse_picks(text)
        assert p["own"] == [(3, "Deathrite Shaman", "EA3", "15"), (0, "Opt", None, None)]
        assert p["hidden"] == [("Deathrite Shaman", "interaction")]
        lines = B.picks_report(b, text, "t")
        assert "3 Deathrite Shaman (EA3) 15" in lines
        assert any(ln.startswith("0 Opt") and "no printing" in ln for ln in lines)
        assert any("reconcile_crafts.py <file> --set-exact" in ln for ln in lines)
        assert 'python3 scripts/builder.py hidden t "Deathrite Shaman" --role interaction' in lines


class TestSite:
    """Batch 3: every build rendered for GitHub Pages, plus the picker and the index."""

    def test_site_writes_picker_index_and_one_page_per_build(self, scratch, monkeypatch):
        deck_path, tmp = scratch
        monkeypatch.setattr(B, "image_urls", lambda slug, names, fetch=True: {
            n: f"https://cards.scryfall.io/normal/front/a/b/{i}.jpg" for i, n in enumerate(names)})
        b = B.new_build("t", [deck_path], keys=["G"], title="Test <pile>")
        B.add_cards(b, ["Opt"], pile="G")
        B.save_build("t", b)
        out = tmp / "site"
        projects, failures = B.site(str(out), tempo=False)
        assert failures == [] and [p["slug"] for p in projects] == ["t"]
        idx = json.load(open(out / "builds" / "index.json"))
        assert idx["projects"][0]["page"] == "builds/t.html" and idx["projects"][0]["cards"] == 1
        picker = (out / "builder.html").read_text()
        assert 'href="builds/t.html"' in picker and "Test &lt;pile&gt;" in picker
        assert picker.startswith("<!doctype html>") and 'href="index.html"' in picker
        page = (out / "builds" / "t.html").read_text()
        import re as _re
        data = json.loads(_re.search(r'id="data">(.*?)</script>', page, _re.S).group(1).replace("<\\/", "</"))
        assert data["meta"]["target"] == "pages" and data["meta"]["home"] == "../index.html"

    def test_one_broken_build_is_reported_not_fatal(self, scratch, monkeypatch):
        deck_path, tmp = scratch
        monkeypatch.setattr(B, "image_urls", lambda slug, names, fetch=True: {})
        B.save_build("good", {**B.new_build("good", [deck_path], keys=["G"])})
        os.makedirs(os.path.join(B.BUILDS_DIR, "bad"))
        with open(os.path.join(B.BUILDS_DIR, "bad", "build.json"), "w") as fh:
            fh.write('{"decks": [{"key": "G", "id": "no-such-deck"}], "cards": [], "reasons": {}}')
        projects, failures = B.site(str(tmp / "site"), tempo=False)
        assert [p["slug"] for p in projects] == ["good"]
        assert len(failures) == 1 and failures[0].startswith("bad:")

    def test_summaries_feed_the_dashboard(self, scratch):
        deck_path, _ = scratch
        b = _new(deck_path)
        B.add_cards(b, ["Opt", "Counterspell"], pile="G")
        B.save_build("t", b)
        s = B.summaries()
        assert s == [{"slug": "t", "title": "Test", "decks": [{"id": deck_path, "label": b["decks"][0]["label"]}],
                      "cards": 2, "reasons": 0, "page": "builds/t.html"}]

    def test_a_closed_board_leaves_the_dashboard_and_folds_on_the_picker(self, scratch, tmp_path, monkeypatch):
        deck_path, _ = scratch
        for slug, closed in (("live", False), ("done", True)):
            b = B.new_build(slug, [deck_path], keys=["G"], title=slug.title())
            B.set_status(b, closed)
            B.save_build(slug, b)
        assert [p["slug"] for p in B.summaries()] == ["live"]
        monkeypatch.setattr(B, "_offline", lambda: None)
        projects, failures = B.site(str(tmp_path / "site"), tempo=False)
        assert not failures and {p["slug"]: p["closed"] for p in projects} == {"live": False, "done": True}
        page = (tmp_path / "site" / "builder.html").read_text()
        head, tail = page.split("<details>")
        assert "builds/live.html" in head and "builds/done.html" not in head
        assert "Closed projects (1)" in tail and "builds/done.html" in tail


class TestDashboardAndDeploy:
    def test_dashboard_has_the_builder_link_section_and_payload(self):
        import build_dashboard as bd
        t = bd.TEMPLATE
        assert 'id="btnbuilder"' in t and 'id="sec-builder"' in t and "['sec-builder','Builder'" in t
        assert "renderBuilder()" in t
        assert set(bd._builds()) >= {"projects"}

    def test_pages_workflow_builds_and_verifies_the_builder(self):
        y = open(os.path.join(REPO, ".github", "workflows", "pages.yml"), encoding="utf-8").read()
        assert "python3 scripts/builder.py site --out _site" in y
        assert "_site/builder.html is missing" in y and "has no data island" in y


class TestAddDeck:
    def test_a_deck_joins_with_its_own_pile_before_the_shared_ones(self, scratch):
        deck_path, tmp = scratch
        other = tmp / "deck75.txt"
        shutil.copy(D.find_deck("75-brawl")["path"], other)
        b = _new(deck_path)
        B.add_cards(b, ["Opt"], pile="G")
        B.set_reason(b, "Opt", "fine")
        k = B.add_deck(b, str(other), key="T", label="Thranduil")
        assert k == "T" and [d["key"] for d in b["decks"]] == ["G", "T"]
        # a second deck brings the shared pile, and "Doesn't fit" (one deck) becomes "Fits neither"
        assert [(p["key"], p["label"]) for p in b["piles"]][1:] == \
            [("T", "Thranduil's pile"), ("B", "Either deck"), ("N", "Fits neither")]
        assert set(b["reasons"]["Opt"]["graded_at"]) == {deck_path}       # not re-stamped
        with pytest.raises(B.BuildError, match="already in this build"):
            B.add_deck(b, str(other))
        with pytest.raises(B.BuildError, match="already used"):
            B.add_deck(b, FIXTURE_DECK, key="N")



class TestSeedDeck:
    """F1 (2026-11-29, option 1): a pile-first board starts on a SEED deck under
    builds/<slug>/, and `attach` swaps the real deck in under the same key."""

    def _seed(self, **kw):
        return B.new_build("s", [], title="Seed", seed={"format": "Brawl",
                           "colors": "WUB", "commander": "Locutus of Borg", **kw})

    def test_new_seed_writes_a_placeholder_deck_with_a_resolved_commander(self, scratch):
        b = self._seed()
        (d,) = b["decks"]
        assert d["key"] == "S" and d["seed"] and d["label"] == "Locutus"
        text = open(os.path.join(B.REPO_ROOT, d["id"]), encoding="utf-8").read()
        assert "#: status: placeholder" in text and "#: commander: Locutus of Borg" in text
        assert re.search(r"^1 Locutus of Borg \([A-Z0-9]+\) \S+$", text, re.M)   # resolver line
        assert B.seed_ids(b) == {d["id"]}
        assert [p["key"] for p in b["piles"]] == ["S", "N"]

    def test_a_build_with_no_deck_and_no_seed_is_refused(self, scratch):
        with pytest.raises(B.BuildError, match="--seed"):
            B.new_build("s", [])

    def test_the_seed_derives_and_says_so(self, scratch):
        b = self._seed()
        B.add_cards(b, ["Counterspell"], pile="S")
        blob = json.dumps(B.derive(b, tempo=False))
        assert '"seed": true' in blob

    def test_picks_report_skips_a_seed(self, scratch):
        b = self._seed()
        sid = b["decks"][0]["id"]
        lines = B.picks_report(b, f"Locutus ({sid}):\n  adds with no cut chosen: Counterspell\n")
        assert any("SEED deck" in ln for ln in lines)
        assert not any(ln.startswith("python3 scripts/deck.py") for ln in lines)

    def test_attach_keeps_the_key_and_removes_the_seed_file(self, scratch):
        b = self._seed()
        sid = b["decks"][0]["id"]
        B.add_cards(b, ["Counterspell"], pile="S")
        B.set_reason(b, "Counterspell", "draft pick")
        old, new = B.attach_deck(b, "s", "S", "96")
        assert (old, new) == (sid, "96")
        assert b["decks"][0] == {"key": "S", "id": "96", "label": "Locutus"}
        assert not os.path.exists(os.path.join(B.REPO_ROOT, sid))
        assert set(b["reasons"]["Counterspell"]["graded_at"]) == {sid}   # graded on the seed
        with pytest.raises(B.BuildError, match="not a seed deck"):
            B.attach_deck(b, "s", "S", "95")

    def test_attach_wants_a_roster_deck_and_a_seed_key(self, scratch):
        deck_path, _ = scratch
        b = self._seed()
        with pytest.raises(B.BuildError, match="not a roster deck"):
            B.attach_deck(b, "s", "S", deck_path)
        with pytest.raises(B.BuildError, match="no deck key"):
            B.attach_deck(b, "s", "Q", "96")

    def test_seed_flags_need_seed_on_the_cli(self, scratch, capsys):
        assert B.main(["new", "x", "--commander", "Locutus of Borg"]) != 0
        assert "need --seed" in capsys.readouterr().err


class TestPrintingArts:
    """View-only alternate Arena printings: one entry per ILLUSTRATION (Scryfall unique:art),
    cached per build; a card with one art is cached as [] and never returned."""

    def _fake_scryfall(self, monkeypatch, calls):
        import scryfall
        def post_collection(names, **kw):
            calls.append(("collection", tuple(names)))
            return {"data": [{"name": n, "oracle_id": f"oid-{n}"} for n in names]}
        def get_json(url, **kw):
            calls.append(("search", url))
            data = [{"oracle_id": "oid-Opt", "set": "xln", "collector_number": "65", "rarity": "common",
                     "released_at": "2017-09-29", "artist": "A", "set_name": "Ixalan",
                     "image_uris": {"art_crop": "https://x/art_crop/a.jpg", "normal": "https://x/normal/a.jpg"},
                     "frame_effects": ["legendary"], "border_color": "black"},
                    {"oracle_id": "oid-Opt", "set": "sta", "collector_number": "82", "rarity": "uncommon",
                     "released_at": "2021-04-23", "artist": "B", "set_name": "Mystical Archive",
                     "image_uris": {"art_crop": "https://x/art_crop/b.jpg", "normal": "https://x/normal/b.jpg"},
                     "frame_effects": ["showcase"], "border_color": "borderless"},
                    {"oracle_id": "oid-Counterspell", "set": "mar", "collector_number": "52", "rarity": "uncommon",
                     "released_at": "2025-01-01", "artist": "C", "set_name": "X",
                     "image_uris": {"art_crop": "https://x/art_crop/c.jpg", "normal": "https://x/normal/c.jpg"}}]
            return {"data": data, "has_more": False}
        monkeypatch.setattr(scryfall, "post_collection", post_collection)
        monkeypatch.setattr(scryfall, "get_json", get_json)

    def test_arts_are_fetched_once_cached_and_single_art_cards_dropped(self, scratch, monkeypatch):
        deck_path, _ = scratch
        _new(deck_path)
        calls = []
        self._fake_scryfall(monkeypatch, calls)
        arts = B.printing_arts("t", ["Opt", "Counterspell"])
        assert list(arts) == ["Opt"]                                  # Counterspell has one art
        assert [p["set"] for p in arts["Opt"]] == ["XLN", "STA"]
        assert arts["Opt"][0]["fx"] == [] and arts["Opt"][1]["fx"] == ["borderless", "showcase"]
        assert "unique%3Aart" in next(u for k, u in calls if k == "search")
        cache = json.load(open(os.path.join(B.BUILDS_DIR, "t", "printings.json")))
        assert cache["Counterspell"] == [] and len(cache["Opt"]) == 2
        calls.clear()
        assert B.printing_arts("t", ["Opt", "Counterspell"]) == arts and calls == []   # cache only

    def test_offline_render_reads_the_cache_and_attaches_al(self, scratch, monkeypatch):
        deck_path, tmp = scratch
        b = _new(deck_path)
        B.add_cards(b, ["Opt", "Counterspell"], pile="G")
        B.save_build("t", b)
        calls = []
        self._fake_scryfall(monkeypatch, calls)
        B.printing_arts("t", ["Opt", "Counterspell"])
        monkeypatch.setattr(B, "image_urls", lambda slug, names, fetch=True: {})
        import scryfall
        monkeypatch.setattr(scryfall, "get_json", lambda *a, **k: (_ for _ in ()).throw(AssertionError("network")))
        r = B.render("t", "pages", str(tmp / "out"), tempo=False, fetch=False)
        import re as _re
        s = open(r["page"], encoding="utf-8").read()
        data = json.loads(_re.search(r'id="data">(.*?)</script>', s, _re.S).group(1).replace("<\\/", "</"))
        by = {c["n"]: c for c in data["cards"]}
        assert len(by["Opt"]["al"]) == 2 and "al" not in by["Counterspell"]


class TestDeckCount:
    """The deck-less piles are named for the number of decks, and a build of one or of three
    decks renders like a build of two (Batch C)."""

    def _copies(self, tmp, deck_path, n):
        out = []
        for i in range(n):
            p = tmp / f"copy{i}.txt"
            shutil.copy(deck_path, p)
            out.append(str(p))
        return out

    def test_pile_labels_follow_the_deck_count(self, scratch):
        deck_path, tmp = scratch
        paths = self._copies(tmp, deck_path, 3)
        assert [p["label"] for p in B.new_build("one", paths[:1])["piles"]][1:] == ["Doesn't fit"]
        assert [p["label"] for p in B.new_build("two", paths[:2])["piles"]][2:] == ["Either deck", "Fits neither"]
        three = B.new_build("three", paths)
        assert [p["label"] for p in three["piles"]][3:] == ["More than one deck", "Fits none"]
        assert len({d["key"] for d in three["decks"]}) == 3            # three Glarbs, three keys

    def test_add_deck_retitles_default_labels_and_keeps_renamed_ones(self, scratch):
        deck_path, tmp = scratch
        paths = self._copies(tmp, deck_path, 3)
        b = B.new_build("grow", paths[:1])
        B.add_deck(b, paths[1])                                         # 1 → 2: the shared pile appears
        assert [(p["key"], p["label"]) for p in b["piles"] if p["deck"] is None] == \
            [("B", "Either deck"), ("N", "Fits neither")]
        next(p for p in b["piles"] if p["key"] == "N")["label"] = "Bin"  # the owner renamed it
        B.add_deck(b, paths[2])                                         # 2 → 3
        assert [(p["key"], p["label"]) for p in b["piles"] if p["deck"] is None] == \
            [("B", "More than one deck"), ("N", "Bin")]

    @pytest.mark.parametrize("n", [1, 3])
    def test_one_and_three_deck_builds_render(self, scratch, monkeypatch, n):
        deck_path, tmp = scratch
        monkeypatch.setattr(B, "image_urls",
                            lambda slug, names, fetch=True: {x: "https://cards.scryfall.io/normal/front/a/b/x.jpg" for x in names})
        paths = self._copies(tmp, deck_path, n)
        b = B.new_build(f"r{n}", paths)
        B.add_cards(b, ["Murder"], pile=b["piles"][0]["key"])
        B.save_build(f"r{n}", b)
        r = B.render(f"r{n}", "pages", str(tmp / f"out{n}"), tempo=False, fetch=False)
        s = open(r["page"], encoding="utf-8").read()
        data = json.loads(re.search(r'<script type="application/json" id="data">(.*?)</script>', s, re.S)
                          .group(1).replace("<\\/", "</"))
        assert len(data["meta"]["decks"]) == n == len(data["meta"]["live"])
        assert [p["label"] for p in data["meta"]["piles"]][n:] == \
            ([B.shared_pile_labels(n)[0]] if n > 1 else []) + [B.shared_pile_labels(n)[1]]
        assert any(c["n"] == "Murder" for c in data["cards"])


class TestSharedPileKeys:
    """A deck key is its pile's key, so it can never be a shared pile's key: a Bruvac deck used to
    get "B" and collide with the "Either deck" pile."""

    def test_derived_key_steps_aside_and_explicit_one_is_refused(self, scratch, monkeypatch):
        deck_path, tmp = scratch
        monkeypatch.setattr(B, "deck_ref", lambda ref: {"id": ref, "path": deck_path, "name": ref})
        monkeypatch.setattr(B._deck(), "parse_deck_file",
                            lambda path: ({"commander": "Bruvac the Grandiloquent"}, []))
        b = B.new_build("bb", ["d1", "d2"])
        keys = [p["key"] for p in b["piles"]]
        assert len(keys) == len(set(keys)) and b["decks"][0]["key"] != "B"
        with pytest.raises(B.BuildError, match="shared piles' keys"):
            B.new_build("bb2", ["d1", "d2"], keys=["B", "G"])
        one = B.new_build("bb3", ["d1"])
        with pytest.raises(B.BuildError, match="already used"):
            B.add_deck(one, "d2", key="B")                  # reserved even before the pile exists
        k = B.add_deck(one, "d2")
        assert k not in ("B", "N") and "B" in [p["key"] for p in one["piles"]]


class TestBackFaces:
    """A transform or modal DFC keeps each face's image under `card_faces`; the board
    used to show only the front (2026-11-02)."""

    def _fake(self, monkeypatch, calls):
        import scryfall

        def post_collection(names, **kw):
            calls.append(list(names))
            return {"data": [
                {"name": "Rona, Herald of Invasion // Rona, Tolarian Obliterator",
                 "card_faces": [{"image_uris": {"normal": "https://x/normal/front/r.jpg"}},
                                {"image_uris": {"normal": "https://x/normal/back/r.jpg"}}]},
                {"name": "Failure // Comply", "image_uris": {"normal": "https://x/normal/front/f.jpg"},
                 "card_faces": [{}, {}]}]}
        monkeypatch.setattr(scryfall, "post_collection", post_collection)

    NAMES = ["Rona, Herald of Invasion // Rona, Tolarian Obliterator", "Failure // Comply", "Opt"]

    def test_a_dfc_gets_its_back_and_a_split_card_is_cached_as_none(self, scratch, monkeypatch):
        deck_path, _ = scratch
        _new(deck_path)
        calls = []
        self._fake(monkeypatch, calls)
        got = B.back_image_urls("t", self.NAMES)
        assert got == {self.NAMES[0]: "https://x/normal/back/r.jpg"}
        assert calls == [["Rona, Herald of Invasion", "Failure"]]      # "Opt" is not a candidate
        cache = json.load(open(os.path.join(B.BUILDS_DIR, "t", "images.json")))
        assert cache["back:Failure // Comply"] == ""                    # one image, both halves
        calls.clear()
        assert B.back_image_urls("t", self.NAMES) == got and calls == []   # cache only

    def test_a_card_stored_under_its_front_name_is_still_a_candidate(self, scratch, monkeypatch):
        """The build may store a DFC under its FRONT name only ("Rona, Herald of Invasion"),
        which has no " // " to mark it; the caller passes such names as `two_faced` (render
        reads them off the type line). Trystan and Ultimecia were missing their backs on the
        board because of this (2026-11-03)."""
        deck_path, _ = scratch
        _new(deck_path)
        calls = []
        self._fake(monkeypatch, calls)
        front = "Rona, Herald of Invasion"
        assert B.back_image_urls("t", [front, "Opt"]) == {}                 # not a candidate
        assert calls == []
        got = B.back_image_urls("t", [front, "Opt"], two_faced=[front])
        assert got == {front: "https://x/normal/back/r.jpg"} and calls == [[front]]

    def test_a_pages_render_carries_the_back_url(self, scratch, monkeypatch):
        deck_path, tmp = scratch
        b = _new(deck_path)
        B.add_cards(b, [self.NAMES[0], "Opt"], pile="G")
        B.save_build("t", b)
        self._fake(monkeypatch, [])
        B.back_image_urls("t", self.NAMES)
        monkeypatch.setattr(B, "image_urls", lambda slug, names, fetch=True: {})
        r = B.render("t", "pages", str(tmp / "out"), tempo=False, fetch=False)
        import re as _re
        s = open(r["page"], encoding="utf-8").read()
        data = json.loads(_re.search(r'id="data">(.*?)</script>', s, _re.S).group(1).replace("<\\/", "</"))
        by = {c["n"]: c for c in data["cards"]}
        assert by[self.NAMES[0]]["im2"] == "https://x/normal/back/r.jpg"
        assert "im2" not in by["Opt"]


class TestApply:
    """`builder.py apply`: the board's picks become deck-file edits in one checked run, and the
    marks a run settles are cleared from the board so they cannot come back as pending picks
    (a dry run against the live board on 2026-11-03 proposed re-adding 25 cut cards)."""

    @staticmethod
    def _deck(deck_path):
        import deck as Dm
        meta, cards = Dm.parse_deck_file(deck_path)
        return meta, {Dm._ms_key(n): q for q, n, _s, _c in cards}, open(deck_path, encoding="utf-8").read()

    def test_db_documents_read_in_the_picks_shape(self, scratch):
        deck_path, _ = scratch
        b = _new(deck_path)
        docs = [{"card": "Murder", "picks": ["addG"], "pair": {"G": "Counterspell"}},
                {"card": "Counterspell", "picks": ["cutG"]},
                {"card": "Opt", "picks": ["addG"], "note": "cheap cantrip"},
                {"card": "Duress", "picks": ["bench"], "own": 2},
                {"card": "Consider", "picks": ["protG", "unknownX"], "hid": ["card advantage"]}]
        p = B.picks_from_db(b, docs)
        d = p["decks"][deck_path]
        assert d["pairs"] == [("Counterspell", "Murder")]
        assert d["cuts"] == []                       # the swap's cut is not a second unpaired cut
        assert d["adds"] == ["Opt"] and d["bench"] == ["Duress"] and d["protect"] == ["Consider"]
        assert p["notes"] == ["Opt — cheap cantrip"]
        assert p["own"] == [(2, "Duress", None, None)]
        assert p["hidden"] == [("Consider", "card advantage")]

    def test_dump_folder_and_wrapped_records_both_read(self, tmp_path):
        d = tmp_path / "dump" / "picks"
        d.mkdir(parents=True)
        (d / "opt.json").write_text(json.dumps({"card": "Opt", "picks": ["addG"]}))
        (d / "murder.json").write_text(json.dumps({"id": "murder", "version": 3,
                                                   "data": {"card": "Murder", "picks": ["cutG"]}}))
        docs = B.read_db_dump(str(tmp_path / "dump"))
        assert sorted(x["card"] for x in docs) == ["Murder", "Opt"]

    def test_plan_skips_what_the_deck_already_shows_and_still_consumes_it(self, scratch):
        deck_path, _ = scratch
        b = _new(deck_path)
        parsed = B.picks_from_db(b, [{"card": "Counterspell", "picks": ["addG"]},   # already in
                                     {"card": "Murder", "picks": ["cutG"]},         # already out
                                     {"card": "Opt", "picks": ["addG"]},
                                     {"card": "Lightning Bolt", "picks": ["addG"]}])  # off identity
        pl = B.plan_apply(b, parsed, "t")[deck_path]
        assert pl["adds"] == ["Opt"] and pl["cuts"] == []
        assert any("Counterspell is already in" in s for s in pl["skipped"])
        assert any("Murder is not in" in s for s in pl["skipped"])
        assert any("Lightning Bolt is outside" in s for s in pl["skipped"])
        consumed = {(n, c) for n, c, _p in pl["consume"]}
        assert {("Counterspell", "addG"), ("Murder", "cutG"), ("Opt", "addG")} <= consumed
        assert ("Lightning Bolt", "addG") not in consumed          # refused, so the mark stays

    def test_execute_writes_unpaired_adds_cuts_and_protect_with_resolver_printings(self, scratch):
        deck_path, _ = scratch
        b = _new(deck_path)
        meta0, before, _t = self._deck(deck_path)
        parsed = B.picks_from_db(b, [{"card": "Opt", "picks": ["addG"]},
                                     {"card": "Dictate of Kruphix", "picks": ["cutG"]},
                                     {"card": "Counterspell", "picks": ["protG"]}])
        plans = B.plan_apply(b, parsed, "t")
        log, consumed = B.execute_apply(b, plans, "t", run_swap=lambda *a: (_ for _ in ()).throw(AssertionError))
        meta, after, text = self._deck(deck_path)
        import deck as Dm
        assert Dm._ms_key("Opt") in after and Dm._ms_key("Dictate of Kruphix") not in after
        assert sum(after.values()) == sum(before.values())
        assert re.search(r"^1 Opt \([A-Z0-9]+\) \S+$", text, re.M)     # a resolver printing, not a typed one
        assert Dm._ms_key("Counterspell") in Dm._protected(meta)
        assert {(n, c) for n, c, _p in consumed} >= {("Opt", "addG"), ("Counterspell", "protG")}
        recs = Dm.load_recommendations()                                 # the scratch ledger
        assert [(r["Source"], r["Cut"], r["Add"]) for r in recs] == \
            [("builder", "", "Opt"), ("builder", "Dictate of Kruphix", "")]
        assert recs[0]["Cut Rank"] == recs[0]["Cut Of"] == "" and recs[0]["Add Of"]
        assert recs[1]["Add Surfaced"] == recs[1]["Add Of"] == "" and recs[1]["Cut Rank"]
        assert any("2 unpaired pick(s) recorded" in ln for ln in log)
        # running it again changes nothing: every pick is now applied
        again = B.plan_apply(b, parsed, "t")[deck_path]
        assert not (again["adds"] or again["cuts"] or again["protect"])

    def test_a_cut_card_leaves_the_protect_line(self, scratch):
        deck_path, _ = scratch
        b = _new(deck_path)
        meta, _c, _t = self._deck(deck_path)
        import deck as Dm
        prot = next(n.strip() for n in meta["protect"].split(";")
                    if n.strip() and n.strip() != meta["commander"].strip())
        pl = B.plan_apply(b, B.picks_from_db(b, [{"card": prot, "picks": ["cutG"]}]), "t")
        assert pl[deck_path]["unprotect_cut"] == [prot]
        B.execute_apply(b, pl, "t")
        meta2, after, _t = self._deck(deck_path)
        assert Dm._ms_key(prot) not in after and Dm._ms_key(prot) not in Dm._protected(meta2)

    def test_a_failed_swap_stops_the_deck_and_settles_nothing(self, scratch):
        deck_path, _ = scratch
        b = _new(deck_path)
        _m, before, text0 = self._deck(deck_path)
        parsed = B.picks_from_db(b, [{"card": "Murder", "picks": ["addG"], "pair": {"G": "Counterspell"}},
                                     {"card": "Opt", "picks": ["addG"]}])
        plans = B.plan_apply(b, parsed, "t")
        calls = []
        log, consumed = B.execute_apply(b, plans, "t", run_swap=lambda *a: (calls.append(a) or (False, "boom")))
        assert calls == [(deck_path, "Counterspell", "Murder")]
        assert any("FAILED" in ln for ln in log) and any("stopped" in ln for ln in log)
        assert consumed == [] and open(deck_path, encoding="utf-8").read() == text0

    def test_bench_reconcile_adds_missing_keeps_unmarked_and_retires_only_with_the_flag(self, scratch):
        deck_path, _ = scratch
        with open(deck_path, "a", encoding="utf-8") as fh:
            fh.write("#~ +Duress | BENCH (builder t): benched on the board\n"
                     "#~ +Counterspell | BENCH (builder t): benched on the board\n"   # now in the deck
                     "#~ +Negate | BENCH (owner): a hand-written bench line\n")
        b = _new(deck_path)
        parsed = B.picks_from_db(b, [{"card": "Murder", "picks": ["benchG"]}])
        pl = B.plan_apply(b, parsed, "t")[deck_path]
        assert pl["bench_add"] == ["Murder"]
        assert [ln for ln in pl["bench_retire"]] == ["#~ +Counterspell | BENCH (builder t): benched on the board"]
        assert pl["bench_stale"] == ["#~ +Duress | BENCH (builder t): benched on the board"]
        pl2 = B.plan_apply(b, parsed, "t", retire_bench=True)[deck_path]
        assert len(pl2["bench_retire"]) == 2 and not any("Negate" in ln for ln in pl2["bench_retire"])
        B.execute_apply(b, {deck_path: pl2}, "t")
        text = open(deck_path, encoding="utf-8").read()
        assert "#~ +Murder | BENCH (builder t)" in text and "+Duress" not in text
        assert "#~ +Negate | BENCH (owner)" in text

    def test_cleanup_moves_settled_marks_to_history_and_never_touches_a_bench(self):
        docs = [{"card": "Murder", "picks": ["addG", "benchT"], "pair": {"G": "Counterspell"}},
                {"card": "Counterspell", "picks": ["cutG"], "done": [{"v": "protG", "at": "2026-11-01"}]},
                {"card": "Opt", "picks": ["addG"], "note": "keep this"}]
        ops = B.cleanup_ops(docs, [("Murder", "addG", True), ("Counterspell", "cutG", False),
                                   ("Opt", "addG", False), ("Not On Board", "addG", False)], at="T")
        by = {o["card"]: o for o in ops}
        assert by["Murder"]["picks"] == ["benchT"] and by["Murder"]["pair"] == {}
        assert by["Murder"]["done"] == [{"v": "addG", "at": "T"}]
        # a settled mark is history, not a deletion — earlier history is kept
        assert by["Counterspell"]["picks"] == [] and by["Counterspell"]["done"][-1] == {"v": "cutG", "at": "T"}
        assert len(by["Counterspell"]["done"]) == 2 and "delete" not in by["Counterspell"]
        assert by["Murder"]["id"] == "murder" and "Not On Board" not in by

    def test_cleanup_sends_a_cleared_pair_key_as_the_delete_sentinel(self):
        """The board's `update` merges nested objects recursively, so writing the smaller `pair`
        map cleared nothing: four "cleared" pairs came back on deck 122's board (2026-12-20)."""
        docs = [{"card": "Murder", "picks": ["addG", "addT"], "pair": {"G": "Counterspell", "T": "Opt"}},
                {"card": "Duress", "picks": ["cutG"], "pair": {}}]
        ops = B.cleanup_ops(docs, [("Murder", "addG", True), ("Duress", "cutG", False)], at="T")
        by = {o["card"]: o for o in ops}
        assert by["Murder"]["pair"] == {"T": "Opt"}
        assert by["Murder"]["data"] == {"picks": ["addT"], "done": [{"v": "addG", "at": "T"}],
                                        "pair": {"G": {"__delete__": True}}}
        assert "pair" not in by["Duress"]["data"]                     # nothing cleared, so nothing sent
        by["Murder"]["if_version"] = 7
        batches = B.cleanup_batches(ops, {"at": "T", "lines": []}, "apply-x", size=2)
        assert [len(x) for x in batches] == [2, 1]
        assert batches[0][0] == {"op": "update", "collection": "picks", "doc_id": "duress",
                                 "data": by["Duress"]["data"]}
        assert batches[0][1]["if_version"] == 7
        assert batches[1] == [{"op": "set", "collection": "log", "doc_id": "apply-x",
                               "data": {"at": "T", "lines": []}}]

    def test_hold_drops_a_whole_swap_and_named_picks_only(self, scratch):
        deck_path, _ = scratch
        b = _new(deck_path)
        docs = [{"card": "Murder", "picks": ["addG"], "pair": {"G": "Counterspell"}},
                {"card": "Opt", "picks": ["addG"], "pair": {"G": "Duress"}},
                {"card": "Negate", "picks": ["addG"]},
                {"card": "Shock", "picks": ["protG"]}]
        parsed = B.picks_from_db(b, docs)
        held = B.hold_picks(parsed, ["counterspell", "Shock "])       # the CUT half holds the swap too
        d = next(iter(parsed["decks"].values()))
        assert d["pairs"] == [("Duress", "Opt")] and d["adds"] == ["Negate"] and d["protect"] == []
        assert sorted(w for _k, w in held) == ["protect Shock", "swap −Counterspell +Murder"]
        assert B.hold_picks(parsed, []) == []
        assert B._hold_match("Don & Raph, Hard Science", {"don & raph"})

    def test_a_chosen_artwork_goes_from_the_board_into_the_deck_line_and_off_the_board(self, scratch, monkeypatch):
        """`art: {G: "SET NUMBER"}` is a request like any mark: checked against the real
        printings, written over the `(SET) #` span alone, then moved to the card's history."""
        deck_path, tmp = scratch
        b = _new(deck_path)
        csvp = tmp / "p.csv"
        csvp.write_text("Card Name,Set Code,Collector #,Set Name,Rarity,Released,Artist,Look\n"
                        "Counterspell,ZZA,7,Test Set,Rare,2024-01-01,A,showcase\n")
        monkeypatch.setattr(D, "PRINTINGS_CSV", str(csvp))
        docs = [{"card": "Counterspell", "picks": [], "art": {"G": "ZZA 7", "T": "ZZA 7"}},
                {"card": "Murder", "picks": [], "art": {"G": "ZZA 7"}},               # not in the deck
                {"card": "Dictate of Kruphix", "picks": [], "art": {"G": "ZZQ 1"}}]   # no such printing
        parsed = B.picks_from_db(b, docs)
        plans = B.plan_apply(b, parsed, "t")
        pl = plans[deck_path]
        assert pl["art"] == [("Counterspell", "ZZA", "7")]
        assert any("Murder: it is not in" in s for s in pl["skipped"])
        assert any("(ZZQ) 1 is not an Arena printing" in s for s in pl["skipped"])
        before = open(deck_path, encoding="utf-8").read()
        log, consumed = B.execute_apply(b, plans, "t")
        after = open(deck_path, encoding="utf-8").read()
        diff = [(x, y) for x, y in zip(before.split("\n"), after.split("\n")) if x != y]
        assert len(diff) == 1 and diff[0][1].startswith("1 Counterspell (ZZA) 7")
        assert any("art —" in ln for ln in log)
        ops = {o["card"]: o for o in B.cleanup_ops(docs, consumed, at="T")}
        assert ops["Counterspell"]["art"] == {"T": "ZZA 7"}
        assert ops["Counterspell"]["data"]["art"] == {"G": {"__delete__": True}}
        assert ops["Counterspell"]["done"] == [{"v": "artG", "at": "T"}]
        assert "Dictate of Kruphix" not in ops                                         # refused, so the choice stays
        again = B.plan_apply(b, B.picks_from_db(b, docs[:1]), "t")[deck_path]
        assert again["art"] == [] and any("already uses (ZZA) 7" in s for s in again["skipped"])

    def test_the_copied_art_line_reads_back_and_a_held_card_keeps_its_choice(self, scratch):
        deck_path, _ = scratch
        b = _new(deck_path)
        label = b["decks"][0].get("label") or "G"
        text = f"{label} ({deck_path}):\n  art: Counterspell = (ZZA) 7; Jace, the Mind Sculptor = (WWK) 31\n"
        p = B.parse_picks(text)
        d = next(iter(p["decks"].values()))
        assert d["art"] == [("Counterspell", "ZZA", "7"), ("Jace, the Mind Sculptor", "WWK", "31")]
        held = B.hold_picks(p, ["counterspell"])
        assert [w for _k, w in held] == ["art Counterspell"] and len(d["art"]) == 1

    def test_apply_log_entry_names_what_landed(self):
        plans = {"96": {"label": "Glarb", "swaps": [("Counterspell", "Murder")], "adds": ["Opt"], "cuts": [],
                        "protect": [], "unprotect": [], "unprotect_cut": ["Counterspell"], "bench_add": ["Duress"],
                        "bench_retire": ["#~ +Negate | BENCH (builder t): x"], "art": []}}
        e = B.apply_log_entry(plans, ["96: swap −a +b — FAILED"], at="T")
        assert e["at"] == "T" and "Glarb: −Counterspell +Murder" in e["lines"] and "Glarb: +Opt" in e["lines"]
        assert "Glarb: unprotect Counterspell" in e["lines"] and "Glarb: bench Duress" in e["lines"]
        assert any("retired — +Negate" in x for x in e["lines"]) and e["failed"]

    def test_a_note_with_a_current_reply_is_not_listed_again(self, scratch):
        deck_path, _ = scratch
        b = _new(deck_path)
        p = B.picks_from_db(b, [{"card": "Opt", "picks": [], "note": "why?", "reply": "because", "replyTo": "why?"},
                                {"card": "Murder", "picks": [], "note": "and this?", "reply": "x", "replyTo": "older"},
                                {"card": "Duress", "picks": [], "note": "new one"}])
        assert p["notes"] == ["Murder — and this?", "Duress — new one"]

    def test_cli_needs_exactly_one_source(self, scratch, capsys):
        deck_path, _ = scratch
        _new(deck_path)
        assert B.main(["apply", "t"]) == 2
        assert "give the picks one way" in capsys.readouterr().err


class TestStaleReasons:
    """A reason goes stale only when a card that entered or left its deck is its own card or
    is named in its text — before 2026-11-03 any change flagged every reason (426 at once)."""

    def test_only_reasons_touching_a_changed_card_go_stale(self, scratch):
        deck_path, _ = scratch
        b = _new(deck_path)
        B.add_cards(b, ["Opt", "Murder", "Duress"], pile="G")
        B.set_reason(b, "Opt", "a cheap draw beside Counterspell")       # names the card that leaves
        B.set_reason(b, "Murder", "plain removal")                       # names nothing that changes
        B.set_reason(b, "Duress", "the cut itself")
        text = open(deck_path, encoding="utf-8").read()
        open(deck_path, "w", encoding="utf-8").write(
            "\n".join(l for l in text.split("\n") if not l.startswith("1 Counterspell (")) + "\n")
        stale = [m for s, m in B.check_build(b) if s == "stale"]
        assert len(stale) == 1 and stale[0].startswith("Opt:") and "Counterspell" in stale[0]

    def test_a_reason_for_the_card_that_moved_is_stale(self, scratch):
        deck_path, _ = scratch
        b = _new(deck_path)
        B.add_cards(b, ["Counterspell"], pile="G")
        B.set_reason(b, "Counterspell", "the deck's cheapest answer")
        text = open(deck_path, encoding="utf-8").read()
        open(deck_path, "w", encoding="utf-8").write(
            "\n".join(l for l in text.split("\n") if not l.startswith("1 Counterspell (")) + "\n")
        assert any(m.startswith("Counterspell:") for s, m in B.check_build(b) if s == "stale")

    def test_snapshots_keep_only_what_reasons_refer_to(self, scratch):
        deck_path, _ = scratch
        b = _new(deck_path)
        B.add_cards(b, ["Opt"], pile="G")
        B.set_reason(b, "Opt", "x")
        assert list(b["snapshots"][deck_path]) == [B.deck_hash(deck_path)]

    def test_name_forms_match_whole_words_and_legend_short_names(self):
        assert B.mentioned("Glarb casts it off the top", ["Glarb, Calamity's Augur"]) == ["Glarb, Calamity's Augur"]
        assert B.mentioned("an Optimal line", ["Opt"]) == []
        assert B.mentioned("unlike Ob it is cheap", ["Ob Nixilis Reignited"]) == []

    def test_a_short_name_two_cards_share_is_not_a_mention_of_either(self):
        # Deck 110, 2026-11-30: "Urza's mana arrives every turn" meant Urza, Lord High
        # Artificer, and was flagged stale when Urza, Lord Protector entered.
        urzas = ["Urza, Lord High Artificer", "Urza, Lord Protector", "Urza, Prince of Kroog"]
        shared = B.shared_heads(urzas + ["Glarb, Calamity's Augur"])
        assert shared == {"urza"}
        text = "Urza's mana arrives every turn from the tokens."
        assert B.mentioned(text, ["Urza, Lord Protector"], shared) == []
        assert B.mentioned("Urza, Lord Protector discounts it", ["Urza, Lord Protector"], shared) == [
            "Urza, Lord Protector"]
        # An unshared short name still counts, and without `shared` the old behaviour holds.
        assert B.mentioned("Glarb casts it", ["Glarb, Calamity's Augur"], shared) == ["Glarb, Calamity's Augur"]
        assert B.mentioned(text, ["Urza, Lord Protector"]) == ["Urza, Lord Protector"]


class TestDeckTarget:
    def test_live_figures_carry_the_format_size(self, scratch):
        deck_path, _ = scratch
        L = B.deck_live(deck_path, tempo=False)
        assert L["target"] == 100 and L["exact"] is True

    def test_live_figures_carry_the_arena_import_block(self, scratch):
        """The panel's copy button reads `arena`, which is `deck.py arena`'s own text."""
        deck_path, _ = scratch
        L = B.deck_live(deck_path, tempo=False)
        assert L["arena"] == B._deck().arena_block(deck_path)
        assert "\nDeck\n" in "\n" + L["arena"] + "\n"


class TestPublishPlan:
    """A board is a page plus images; republishing index.html alone left new cards blank."""

    def test_lists_changed_and_removed_files_since_the_last_mark(self, tmp_path):
        (tmp_path / "img" / "lg").mkdir(parents=True)
        (tmp_path / "index.html").write_text("a")
        (tmp_path / "img" / "thumbs.jpg").write_bytes(b"t")
        (tmp_path / "img" / "lg" / "opt.jpg").write_bytes(b"o")
        (tmp_path / "img" / "old-loose.jpg").write_bytes(b"x")          # an older layout's leftover
        changed, removed = B.publish_plan(str(tmp_path))
        assert changed == ["img/lg/opt.jpg", "img/thumbs.jpg", "index.html"] and removed == []
        B.publish_plan(str(tmp_path), mark=True)
        assert B.publish_plan(str(tmp_path)) == ([], [])
        (tmp_path / "index.html").write_text("b")
        (tmp_path / "img" / "lg" / "opt.jpg").unlink()
        (tmp_path / "img" / "lg" / "murder.jpg").write_bytes(b"m")
        assert B.publish_plan(str(tmp_path)) == (["img/lg/murder.jpg", "index.html"], ["img/lg/opt.jpg"])

    def test_manifest_drops_cached_images_the_board_no_longer_uses(self, tmp_path):
        # The image folder is a cache: a card that left the pile keeps its file on disk.
        # With the render's manifest, that file is a REMOVAL, not part of the board.
        (tmp_path / "img" / "lg").mkdir(parents=True)
        (tmp_path / "index.html").write_text("a")
        for f in ("opt", "murder"):
            (tmp_path / "img" / "lg" / f"{f}.jpg").write_bytes(f.encode())
        B.publish_plan(str(tmp_path), mark=True)
        data = {"meta": {"decks": [{"key": "A"}], "sprite": None, "arts": None},
                "cards": [{"n": "Opt", "p": "x", "iA": True, "vd": {}}]}
        B.write_manifest(str(tmp_path), data, {"Opt": "u", "Ghost": "u"})   # Ghost: no file
        assert (tmp_path / "img" / "lg" / "murder.jpg").exists()
        assert B.publish_plan(str(tmp_path)) == ([], ["img/lg/murder.jpg"])
        assert B.board_capacity(str(tmp_path))[0] == 2

    def test_prunable_is_settled_out_of_every_deck(self):
        meta = {"decks": [{"key": "A"}, {"key": "B"}]}
        cards = [{"n": "Out", "p": "x", "vd": {"A": "✗", "B": "✗"}},
                 {"n": "Half", "p": "x", "vd": {"A": "✗", "B": "★"}},
                 {"n": "Ungraded", "p": "x", "vd": {"A": "✗"}},
                 {"n": "Run", "p": "x", "iB": True, "vd": {"A": "✗", "B": "✗"}},
                 {"n": "DeckOnly", "p": None, "vd": {"A": "✗", "B": "✗"}}]
        assert B.prunable_cards({"meta": meta, "cards": cards}) == ["Out"]

    def test_cli_refuses_a_board_over_the_cap(self, tmp_path, monkeypatch, capsys):
        (tmp_path / "img" / "lg").mkdir(parents=True)
        (tmp_path / "index.html").write_text("a")
        (tmp_path / "img" / "lg" / "a.jpg").write_bytes(b"a")
        monkeypatch.setattr(B, "ARTIFACT_FILE_CAP", 1)
        assert B.main(["publish-plan", str(tmp_path)]) == 2
        assert "OVER the artifact's file cap" in capsys.readouterr().err
        monkeypatch.setattr(B, "ARTIFACT_FILE_CAP", 2)
        assert B.main(["publish-plan", str(tmp_path)]) == 0
        assert "within 0 file(s)" in capsys.readouterr().err


class TestPartialPublish:
    """A1/A2/A4 (2026-11-29): a partial upload is recorded by naming its files; the page and
    the sprite sheets it indexes are marked together or not at all; batches put them first."""

    def _board(self, tmp_path):
        (tmp_path / "img" / "lg").mkdir(parents=True)
        (tmp_path / "index.html").write_text("a")
        (tmp_path / "img" / "thumbs.jpg").write_bytes(b"t")
        for f in ("opt", "murder", "shock"):
            (tmp_path / "img" / "lg" / f"{f}.jpg").write_bytes(f.encode())
        B.publish_plan(str(tmp_path), mark=True)

    def test_mark_only_the_files_sent(self, tmp_path):
        self._board(tmp_path)
        for f in ("opt", "murder"):
            (tmp_path / "img" / "lg" / f"{f}.jpg").write_bytes(b"new " + f.encode())
        B.publish_plan(str(tmp_path), mark=True, only=["img/lg/opt.jpg"])
        assert B.publish_plan(str(tmp_path))[0] == ["img/lg/murder.jpg"]
        rec = json.loads((tmp_path / B.PUBLISHED).read_text())
        assert rec["img/lg/opt.jpg"] == B._file_sig(str(tmp_path / "img" / "lg" / "opt.jpg"))

    def test_unknown_path_records_nothing(self, tmp_path):
        self._board(tmp_path)
        before = (tmp_path / B.PUBLISHED).read_text()
        with pytest.raises(ValueError, match="not a file of this render"):
            B.publish_plan(str(tmp_path), mark=True, only=["img/lg/ghost.jpg"])
        assert (tmp_path / B.PUBLISHED).read_text() == before

    def test_page_and_sheet_are_marked_together(self, tmp_path, capsys):
        self._board(tmp_path)
        (tmp_path / "index.html").write_text("b")
        (tmp_path / "img" / "thumbs.jpg").write_bytes(b"t2")
        assert B.tied_group(B.publish_plan(str(tmp_path))[0]) == ["img/thumbs.jpg", "index.html"]
        with pytest.raises(ValueError, match="also mark: img/thumbs.jpg"):
            B.publish_plan(str(tmp_path), mark=True, only=["index.html"])
        assert B.main(["publish-plan", str(tmp_path), "--mark", "img/thumbs.jpg"]) == 2
        assert "also mark: index.html" in capsys.readouterr().err
        assert B.main(["publish-plan", str(tmp_path), "--mark", "index.html", "img/thumbs.jpg"]) == 0
        assert B.publish_plan(str(tmp_path)) == ([], [])

    def test_page_alone_is_fine_when_the_sheet_did_not_change(self, tmp_path):
        self._board(tmp_path)
        (tmp_path / "index.html").write_text("b")
        B.publish_plan(str(tmp_path), mark=True, only=["index.html"])
        assert B.publish_plan(str(tmp_path)) == ([], [])

    def test_removed_path_can_be_marked(self, tmp_path):
        self._board(tmp_path)
        (tmp_path / "img" / "lg" / "shock.jpg").unlink()
        assert B.publish_plan(str(tmp_path))[1] == ["img/lg/shock.jpg"]
        B.publish_plan(str(tmp_path), mark=True, only=["img/lg/shock.jpg"])
        assert B.publish_plan(str(tmp_path)) == ([], [])

    def test_batches_put_the_page_and_sheet_first(self, tmp_path, capsys):
        changed = sorted([f"img/lg/c{i:02d}.jpg" for i in range(7)] + ["index.html", "img/thumbs.jpg"])
        bs = B.publish_batches(changed, 4)
        assert bs[0][:2] == ["img/thumbs.jpg", "index.html"] and [len(b) for b in bs] == [4, 4, 1]
        assert sorted(sum(bs, [])) == changed
        assert all(len(b) <= B.PUBLISH_BATCH for b in B.publish_batches(changed * 40, 999))
        self._board(tmp_path)
        (tmp_path / "img" / "lg" / "opt.jpg").write_bytes(b"x")
        B.main(["publish-plan", str(tmp_path), "--batches", "25"])
        assert 'batch 1/1 (1 file(s)): ["img/lg/opt.jpg"]' in capsys.readouterr().out


class TestSpriteOrder:
    def test_sheet_bytes_do_not_depend_on_arrival_order(self, tmp_path):
        pytest.importorskip("PIL")
        from PIL import Image
        (tmp_path / "img" / "lg").mkdir(parents=True)
        for i, col in enumerate([(200, 0, 0), (0, 200, 0), (0, 0, 200)]):
            Image.new("RGB", (60, 84), col).save(tmp_path / "img" / "lg" / f"c{i}.jpg")
        a = B._sprite(str(tmp_path), ["c2", "c0", "c1"])
        bytes_a = (tmp_path / "img" / "thumbs.jpg").read_bytes()
        b = B._sprite(str(tmp_path), ["c1", "c2", "c0", "c1"])
        assert (tmp_path / "img" / "thumbs.jpg").read_bytes() == bytes_a and a["i"] == b["i"]
        assert a["i"] == {"c0": 0, "c1": 1, "c2": 2}


class TestImageBudget:
    """A many-deck board cannot ship one large image per card under the 511-file cap, so the
    budget keeps the pile, then commanders, then deck cards a reason names (2026-11-17)."""

    def _data(self, n_deck):
        cards = [{"n": f"Pile {i}", "p": "A"} for i in range(3)]
        cards += [{"n": f"Deck {i:03d}", "p": None} for i in range(n_deck)]
        return {"cards": cards}

    def test_everything_ships_when_it_fits(self):
        data = self._data(5)
        urls = {c["n"]: "u" for c in data["cards"]}
        assert B.image_budget(data, {}, urls, {}, cap=20) == set(urls)

    def test_pile_then_commander_then_named_cut_then_the_rest(self):
        data = self._data(10)
        urls = {c["n"]: "u" for c in data["cards"]}
        urls["Boss"] = "u"
        build = {"reasons": {"Pile 0": {"text": "Cut: Deck 007 (weaker)."}}}
        ship = B.image_budget(data, build, urls, {}, cmds={"A": "Boss"}, cap=6)
        assert ship == {"Pile 0", "Pile 1", "Pile 2", "Boss", "Deck 007", "Deck 000"}

    def test_a_back_face_costs_a_second_file(self):
        data = self._data(4)
        urls = {c["n"]: "u" for c in data["cards"]}
        ship = B.image_budget(data, {}, urls, {"Pile 0": "b"}, cap=4)
        assert ship == {"Pile 0", "Pile 1", "Pile 2"}


class TestSwapBoard:
    """The pairs-only page (`builder.py swaps`): each candidate beside the one deck card it
    would replace, derived from builds/<slug>/swaps.json (2026-11-17)."""

    # EVERY committed swap page, not just `packs` (2026-12-03): the brawl-crafts page sat
    # broken on main with 16 pairs whose cut had left its deck, because only `packs` was
    # rendered here — and the published site skips a broken page with a warning.
    @pytest.mark.parametrize("slug", sorted(
        os.path.basename(os.path.dirname(p))
        for p in glob.glob(os.path.join(B.REPO_ROOT, "builds", "*", "swaps.json"))) or ["packs"])
    def test_repo_swap_board_renders_offline(self, tmp_path, slug):
        if not os.path.exists(B.swaps_path(slug)):
            pytest.skip(f"no {slug} swap board")
        r = B.render_swaps(slug, str(tmp_path), images=False)
        page = open(r["page"], encoding="utf-8").read()
        assert r["swaps"] >= 1 and '"swaps"' in page and "__DATA__" not in page
        # Read what the PAGE carries: building the data again doubled the slowest test here.
        data = json.loads(re.search(r'<script[^>]*id="data"[^>]*>(.*?)</script>', page, re.S)
                          .group(1).replace("<\\/", "</"))
        for s in data["swaps"]:
            assert s["add"] in data["cards"] and s["cut"] in data["cards"]
            assert s["deck"] in data["decks"]

    def test_a_cut_the_deck_does_not_run_is_refused(self, tmp_path, monkeypatch):
        spec = {"swaps": [{"id": "x", "deck": "100", "add": "Bronze Walrus",
                           "cut": "Lightning Bolt", "verdict": "upgrade", "why": "", "cut_note": "",
                           "confirmed": True}]}
        p = tmp_path / "swaps.json"
        p.write_text(json.dumps(spec), encoding="utf-8")
        monkeypatch.setattr(B, "swaps_path", lambda slug: str(p))
        with pytest.raises(B.BuildError, match="does not run Lightning Bolt"):
            B.swap_board_data("whatever")

    def test_a_craft_order_derives_its_cards_and_refuses_an_unknown_deck(self, tmp_path, monkeypatch):
        """The optional ranked craft list (2026-11-20): each craft and its owned stand-ins
        become card rows (with rarity), its decks join the deck list, and an unknown deck id
        is refused like an unknown pair deck."""
        spec = {"crafts": [{"tier": "1", "card": "Embercleave", "decks": ["92"],
                            "why": "w", "fallbacks": ["Genji Glove"]}], "swaps": []}
        p = tmp_path / "swaps.json"
        p.write_text(json.dumps(spec), encoding="utf-8")
        monkeypatch.setattr(B, "swaps_path", lambda slug: str(p))
        d = B.swap_board_data("t")
        assert [c["card"] for c in d["crafts"]] == ["Embercleave"]
        assert d["cards"]["Embercleave"]["r"] == "M" and "Genji Glove" in d["cards"]
        assert "92" in d["decks"]
        spec["crafts"][0]["decks"] = ["no-such-deck"]
        p.write_text(json.dumps(spec), encoding="utf-8")
        with pytest.raises(B.BuildError, match="no deck no-such-deck"):
            B.swap_board_data("t")

    def test_each_pair_offers_other_cuts_with_their_effect(self, scratch, monkeypatch):
        """Pick a different cut (2026-11-17): every pair carries the deck's weakest-fit cards
        from the `deck.py cuts` ranking (never its own cut or add) and, for its cut and each
        of those, what the swap does to the deck — so the page shows each choice's effect."""
        deck_path, tmp = scratch
        real = D.find_deck
        monkeypatch.setattr(D, "find_deck", lambda i, **k: {"id": "96", "path": deck_path,
                            "name": "Glarb"} if i == "96" else real(i, **k))
        spec = {"swaps": [{"id": "96-x", "deck": "96", "add": "Lightning Bolt",
                           "cut": "Bruvac the Grandiloquent", "verdict": "spice", "why": "",
                           "cut_note": "", "confirmed": False}]}
        p = tmp / "swaps.json"
        p.write_text(json.dumps(spec), encoding="utf-8")
        monkeypatch.setattr(B, "swaps_path", lambda slug: str(p))
        sw = B.swap_board_data("t")["swaps"][0]
        ranked = [r[1] for r in D.rank_cut_candidates({"id": "96", "path": deck_path})[0]]
        want = [n for n in ranked if n not in ("Bruvac the Grandiloquent", "Lightning Bolt")]
        assert sw["alts"] == want[:B.SWAP_ALT_CUTS]
        assert set(sw["delta"]) == {"Bruvac the Grandiloquent", *sw["alts"]}
        for d in sw["delta"].values():
            assert len(d["floor"]) == 2 and all(b in "SABCD" for b in d["floor"])
            assert all(k == "floor" or (k in B._DELTA_KEYS and d[k][0] != d[k][1]) for k in d)
