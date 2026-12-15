"""Pins scripts/cycle_docs.py — the working-doc lifecycle check (2026-12-14).

34 `.cycle/*-analysis.md` docs had accumulated: the fold-and-delete step lived only in skill
prose, the status line was free text, and CLAUDE.md's hand-kept list no longer matched the
folder. The sweep is the gate that would have fired."""
import datetime

import cycle_docs

TODAY = datetime.date(2026, 12, 14)


def _doc(d, name, first):
    (d / f"{name}-analysis.md").write_text(first + "\n# title\n\nbody\n", encoding="utf-8")


def test_status_line_parses_with_and_without_decks(tmp_path):
    _doc(tmp_path, "a", "<!-- status: DRAFTED deck=115,96 since=2026-12-09 -->")
    _doc(tmp_path, "b", "<!-- status: AWAITING-OWNER since=2026-11-20 -->")
    st = {n: s for n, s, _ in cycle_docs.rows(str(tmp_path), TODAY)}
    assert st["a-analysis.md"] == {"state": "DRAFTED", "decks": ["115", "96"], "since": "2026-12-09"}
    assert st["b-analysis.md"]["decks"] == []


def test_an_unknown_state_or_a_prose_first_line_is_unreadable(tmp_path):
    _doc(tmp_path, "a", "<!-- status: FINISHED deck=1 since=2026-12-09 -->")
    _doc(tmp_path, "b", "# a doc with only the old **Status:** prose")
    assert all(s is None for _n, s, _a in cycle_docs.rows(str(tmp_path), TODAY))
    lines = cycle_docs.sweep(str(tmp_path), TODAY)
    assert any("no readable status line" in ln for ln in lines)


def test_done_is_due_at_once_and_drafted_after_fourteen_days(tmp_path):
    _doc(tmp_path, "done", "<!-- status: DONE deck=1 since=2026-12-14 -->")
    _doc(tmp_path, "old", "<!-- status: DRAFTED deck=2 since=2026-11-01 -->")
    _doc(tmp_path, "new", "<!-- status: DRAFTED deck=3 since=2026-12-10 -->")
    _doc(tmp_path, "open", "<!-- status: OPEN deck=4 since=2026-01-01 -->")
    due = {n for n, s, a in cycle_docs.rows(str(tmp_path), TODAY) if cycle_docs.is_due(s, a)}
    assert due == {"done-analysis.md", "old-analysis.md"}
    line = cycle_docs.sweep(str(tmp_path), TODAY)[0]
    assert line.startswith("working docs: 2 DONE or DRAFTED")


def test_an_overgrown_next_session_file_is_reported(tmp_path, monkeypatch):
    monkeypatch.setattr(cycle_docs, "NEXT_SESSION_MAX_LINES", 3)
    (tmp_path / "NEXT-SESSION.md").write_text("a\nb\nc\nd\n", encoding="utf-8")
    assert any("NEXT-SESSION.md is 4 lines" in ln for ln in cycle_docs.sweep(str(tmp_path), TODAY))


def test_a_clean_folder_is_quiet(tmp_path):
    _doc(tmp_path, "a", "<!-- status: OPEN deck=1 since=2026-12-01 -->")
    (tmp_path / "NEXT-SESSION.md").write_text("short\n", encoding="utf-8")
    assert cycle_docs.sweep(str(tmp_path), TODAY) == []


def test_every_live_working_doc_carries_a_readable_status():
    """The repo's own docs, not a fixture: a new doc written without the first line fails
    here, not just as a soft line nobody reads."""
    missing = [n for n, s, _a in cycle_docs.rows() if s is None]
    assert not missing, missing
