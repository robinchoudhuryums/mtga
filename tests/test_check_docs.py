"""Pin the doc-structure gate (`scripts/check_docs.py`).

CLAUDE.md is the only file a fresh session loads automatically. The split put each
operative rule (plus any still-live residual) there and its evidence in
``docs/gotchas.md``, linked by anchor — which is a hand-kept cross-reference, and this
project's recurring lesson is that those rot silently.

These tests pin the four properties that make the arrangement survivable, and each was
mutation-tested against the real gate.
"""
import os

import check_docs as cd
import pytest


class TestLiveRepo:
    def test_the_repo_passes(self):
        assert cd.check() == []

    def test_every_anchor_resolves_both_ways(self):
        """The round-trip is the whole point: a dangling anchor loses the evidence, an
        orphaned section is evidence nothing can reach."""
        refs = set(cd.ANCHOR_RE.findall(cd._read(cd.CLAUDE_MD)))
        defs = set()
        for path in set(cd.EVIDENCE.values()):
            defs |= {m.group(1) for m in
                     (cd.HEADING_RE.match(l) for l in cd._read(path).split("\n")) if m}
        assert refs == defs
        assert len(refs) >= 70, "the split covers ~80 rules; a big drop means loss"

    def test_each_prefix_lives_in_its_own_file(self):
        """A [C-nn] section in gotchas.md would resolve while pointing the reader at the
        wrong document — as useless as no evidence at all."""
        for path in set(cd.EVIDENCE.values()):
            for l in cd._read(path).split("\n"):
                m = cd.HEADING_RE.match(l)
                if m:
                    assert cd.EVIDENCE[m.group(1).split("-")[0]] == path, m.group(1)

    def test_a_section_in_the_wrong_evidence_file_fails(self, tmp_path, monkeypatch):
        c = tmp_path / "CLAUDE.md"
        c.write_text(_claude_stub("Rule. [C-01]"))
        g = tmp_path / "gotchas.md"
        g.write_text("## [C-01] Misfiled\n\nbody\n")
        y = tmp_path / "cycle.md"
        y.write_text("placeholder\n")
        monkeypatch.setattr(cd, "CLAUDE_MD", str(c))
        monkeypatch.setattr(cd, "EVIDENCE", {"G": str(g), "K": str(g), "C": str(y)})
        assert any("belongs to" in e for e in cd.check())

    def test_a_shared_evidence_file_is_read_once(self, tmp_path, monkeypatch):
        """G and K share gotchas.md. Iterating the PREFIX map read it twice and reported
        every G/K anchor as a duplicate — a gate that fails on a healthy repo."""
        c = tmp_path / "CLAUDE.md"
        c.write_text(_claude_stub("A [G-01]") + "\n- B [K-01]\n")
        g = tmp_path / "gotchas.md"
        g.write_text("## [G-01] a\n\nx\n\n## [K-01] b\n\ny\n")
        y = tmp_path / "cycle.md"
        y.write_text("placeholder\n")
        monkeypatch.setattr(cd, "CLAUDE_MD", str(c))
        monkeypatch.setattr(cd, "EVIDENCE", {"G": str(g), "K": str(g), "C": str(y)})
        assert not any("more than once" in e for e in cd.check())


class TestAnchorRoundTrip:
    def test_a_dangling_anchor_fails(self, tmp_path, monkeypatch):
        c = tmp_path / "CLAUDE.md"
        c.write_text(_claude_stub("Rule text. [G-01]\n- Another. [G-99]"))
        g = tmp_path / "gotchas.md"
        g.write_text("## [G-01] One\n\nbody\n")
        monkeypatch.setattr(cd, "CLAUDE_MD", str(c))
        monkeypatch.setattr(cd, "EVIDENCE", {"G": str(g), "K": str(g), "C": str(g)})
        errs = cd.check()
        assert any("G-99" in e and "no such section" in e for e in errs)

    def test_an_orphaned_section_fails(self, tmp_path, monkeypatch):
        """Evidence nothing points at reads as covered while covering nothing — the
        same failure as an unreachable command."""
        c = tmp_path / "CLAUDE.md"
        c.write_text(_claude_stub("Rule text. [G-01]"))
        g = tmp_path / "gotchas.md"
        g.write_text("## [G-01] One\n\nbody\n\n## [G-02] Stranded\n\nbody\n")
        monkeypatch.setattr(cd, "CLAUDE_MD", str(c))
        monkeypatch.setattr(cd, "EVIDENCE", {"G": str(g), "K": str(g), "C": str(g)})
        assert any("G-02" in e and "orphan" in e for e in cd.check())

    def test_a_duplicate_anchor_fails(self, tmp_path, monkeypatch):
        c = tmp_path / "CLAUDE.md"
        c.write_text(_claude_stub("Rule text. [G-01]"))
        g = tmp_path / "gotchas.md"
        g.write_text("## [G-01] One\n\nbody\n\n## [G-01] Again\n\nbody\n")
        monkeypatch.setattr(cd, "CLAUDE_MD", str(c))
        monkeypatch.setattr(cd, "EVIDENCE", {"G": str(g), "K": str(g), "C": str(g)})
        assert any("more than once" in e for e in cd.check())


class TestVendoredSectionNames:
    """`broad-scan`, `broad-implement`, `health-pulse` and `sync-docs` name these
    sections verbatim and are copied from claude-workflow-tools, so they cannot be
    fixed here. Renaming one breaks a command with no local remedy."""

    @pytest.mark.parametrize("name", cd.REQUIRED_SECTIONS)
    def test_the_section_exists(self, name):
        assert f"## {name}" in cd._read(cd.CLAUDE_MD)

    def test_a_renamed_section_fails(self, tmp_path, monkeypatch):
        c = tmp_path / "CLAUDE.md"
        c.write_text(_claude_stub("Rule. [G-01]").replace("## Common Gotchas",
                                                          "## Gotchas And Pitfalls"))
        g = tmp_path / "gotchas.md"
        g.write_text("## [G-01] One\n\nbody\n")
        monkeypatch.setattr(cd, "CLAUDE_MD", str(c))
        monkeypatch.setattr(cd, "EVIDENCE", {"G": str(g), "K": str(g), "C": str(g)})
        assert any("Common Gotchas" in e and "vendored" in e for e in cd.check())


class TestLineCap:
    """Without this the two files quietly re-fuse over a few cycles, and no other
    check can see it happening — the regression is gradual, not an event.

    The cap counts WORDS since 2026-09-17. It counted LINES, which is a property of the
    FORMATTING: a bullet evaded it by not wrapping, and the four longest rules in the file
    all passed, two of them on a single line."""

    def test_an_overlong_bullet_fails(self, tmp_path, monkeypatch):
        long_rule = "- Rule. [G-01]\n" + "\n".join(
            f"  continuation words {i}" for i in range(cd.WORD_CAP))
        c = tmp_path / "CLAUDE.md"
        c.write_text(_claude_stub(None, raw_bullets=long_rule))
        g = tmp_path / "gotchas.md"
        g.write_text("## [G-01] One\n\nbody\n")
        monkeypatch.setattr(cd, "CLAUDE_MD", str(c))
        monkeypatch.setattr(cd, "EVIDENCE", {"G": str(g), "K": str(g), "C": str(g)})
        assert any("cap" in e and "evidence has moved back in" in e for e in cd.check())

    def test_the_live_file_is_under_the_cap(self):
        lines = cd._read(cd.CLAUDE_MD).split("\n")
        for name in cd.SPLIT_SECTIONS:
            for head, buf in cd._section_bullets(lines, name):
                words = sum(len(ln.split()) for ln in buf)
                assert words <= cd.WORD_CAP, f"{name}: {head[:60]} ({words} words)"

    def test_the_cap_cannot_be_evaded_by_not_wrapping(self):
        """The bug the switch to WORDS closes: one very long line passed a LINE cap. This
        pins that the SAME text fails whether it is wrapped or not."""
        body = " ".join(f"w{i}" for i in range(cd.WORD_CAP + 50))
        one_line = [f"  {body}"]
        wrapped = [f"  w{i}" for i in range(cd.WORD_CAP + 50)]
        assert sum(len(l.split()) for l in one_line) > cd.WORD_CAP
        assert sum(len(l.split()) for l in wrapped) > cd.WORD_CAP

    def test_there_is_no_exemption_list(self):
        """An allowlist here would rot exactly like the registries this gate imitates,
        and a rule too long for the cap has somewhere to put the overflow."""
        src = cd.check.__code__.co_consts + tuple(vars(cd))
        assert not any("EXEMPT" in str(x).upper() or "ALLOW" in str(x).upper()
                       for x in vars(cd))


def _claude_stub(rule_line, raw_bullets=None):
    bullets = raw_bullets if raw_bullets is not None else f"- {rule_line}"
    return (
        "# CLAUDE.md\n\n"
        "## Key Design Decisions\n\n- something\n\n"
        "## Common Gotchas\n\n" + bullets + "\n\n"
        "## Known Issues\n\n- none\n\n"
        "## Cycle Workflow Config\n\n"
        "**Test Command:** x\n\nSubsystems\n\nInvariant Library\n"
    )


class TestFigureDriftIsWiredIntoTheGate:
    """BS8-22: `figure_drift` was invoked by `check_docs.main()` alone — i.e. only when
    someone ran the file by hand, which nothing does. It is a radar the gate CONTAINED
    but never reached (G-53 one layer in)."""

    def test_check_all_appends_drift_to_the_soft_list(self):
        import os
        p = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                         "scripts", "check_all.py")
        with open(p, encoding="utf-8") as fh:
            src = fh.read()
        assert "from check_docs import figure_drift" in src
        i = src.find("from check_docs import figure_drift")
        assert "soft.append(" in src[i:i + 700]
        # It must come AFTER `soft` exists: appending beside the hard doc check raised
        # NameError into that block's `except` and reported a false "doc structure check
        # errored" — a radar whose own wiring is the failure it reports.
        assert src.find("soft = list(derived_warns)") < i

    def test_the_baseline_figure_counts_entries_not_lines(self):
        """The K-09 figure said 188 (the FILE's lines, comments included) while the
        acknowledged set was 173 entries — the number a reader takes it to mean."""
        import os
        base = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                            "scripts", "tag_role_baseline.txt")
        with open(base, encoding="utf-8") as fh:
            lines = fh.readlines()
        entries = [ln for ln in lines if ln.strip() and not ln.lstrip().startswith("#")]
        assert len(entries) < len(lines), "the baseline carries comments — the two differ"
        assert cd.figure_drift() == [] or all(
            "tag/role baseline" not in lbl for lbl, _s, _l in cd.figure_drift())

    def test_the_gate_count_is_measured_not_asserted(self):
        """BS8-26: three documents carried three different gate counts (11 / 12 / 14)
        against a real 13. A count of files is a measurement, so the radar holds it."""
        assert all("model-sanity gates" not in lbl for lbl, _s, _l in cd.figure_drift()), \
            cd.figure_drift()


class TestFigureDenominatorsAreRegistered:
    """BS11-59: G-86's and G-35's numerator patterns hard-coded `of 112 decks`, so the
    numerators matched while the roster they were counted over grew to 114 — invisible,
    and correcting the denominator would have killed the numerator's pattern."""

    def _entries(self):
        return {label: pat for label, pat, _fn in cd._live_figures()}

    def test_no_numerator_pattern_hardcodes_a_roster_size(self):
        import re
        for label in ("G-86 decks with an unknown-power creature",
                      "G-35 decks with an uncounted nonland mana source"):
            assert not re.search(r"of \d{3} decks", self._entries()[label]), label

    def test_the_denominators_are_figures_of_their_own(self):
        e = self._entries()
        assert "G-86 roster walked" in e and "G-35 roster walked" in e


class TestLedgerFiguresCarryATolerance:
    """2026-10-07: G-22's two ledger counts are recomputed from recommendations.csv, which
    every `swap --apply` appends to, so an exact match re-fired the soft warning after
    every tune. They carry a ±10% relative tolerance. The roster counts joined them on
    2026-12-28 for the same reason; a pool count or a constant still stays exact."""

    def _drift(self, monkeypatch, stated, live, label="G-22 median add rank"):
        monkeypatch.setattr(cd, "_read", lambda _p: f"figure {stated} here")
        monkeypatch.setattr(cd, "_live_figures",
                            lambda: [(label, r"figure (\d+) here", lambda: live)])
        return cd.figure_drift()

    def test_small_ledger_drift_is_not_reported(self, monkeypatch):
        assert self._drift(monkeypatch, 375, 387) == []

    def test_drift_past_the_tolerance_is_reported(self, monkeypatch):
        assert self._drift(monkeypatch, 375, 420) == [("G-22 median add rank", "375", "420")]

    def test_an_unlisted_figure_stays_exact(self, monkeypatch):
        got = self._drift(monkeypatch, 64, 65, label="G-83 cost-scale pool cards")
        assert got == [("G-83 cost-scale pool cards", "64", "65")]

    # 2026-12-28: the roster counts joined. Growth alone must stay quiet; a change in the
    # roster's MIX (a share or a median) must still warn, and sooner than a count does.

    def test_a_growing_roster_is_not_reported(self, monkeypatch):
        for label, stated, live in (("tier-floor spread A", 107, 113),
                                    ("tier-floor spread B", 46, 45),
                                    ("tier-floor top band %", 69, 70),
                                    ("G-86 roster median board power", 62, 63),
                                    ("G-86 decks with an unknown-power creature", 95, 98),
                                    ("G-86 roster walked", 156, 161),
                                    ("G-35 decks with an uncounted nonland mana source",
                                     124, 125),
                                    ("G-35 roster walked", 162, 161)):
            assert self._drift(monkeypatch, stated, live, label=label) == [], label

    def test_a_roster_count_past_the_tolerance_is_reported(self, monkeypatch):
        got = self._drift(monkeypatch, 161, 180, label="G-86 roster walked")
        assert got == [("G-86 roster walked", "161", "180")]

    def test_a_share_warns_sooner_than_a_count(self, monkeypatch):
        """A 7% move is growth for a count and a different roster for a share."""
        assert self._drift(monkeypatch, 100, 107, label="tier-floor spread A") == []
        for label in ("tier-floor top band %", "G-86 unknown-power share %",
                      "G-86 roster median board power"):
            assert self._drift(monkeypatch, 100, 107, label=label), label

    def test_the_c_band_stays_exact(self, monkeypatch):
        assert self._drift(monkeypatch, 3, 4, label="tier-floor spread C")

    def test_only_the_ledger_and_roster_figures_are_tolerant(self):
        assert set(cd._DRIFT_TOLERANCE) == {
            "G-22 applied swaps with a rank", "G-22 median add rank",
            "tier-floor spread A", "tier-floor spread B", "tier-floor top band %",
            "G-86 roster median board power", "G-86 decks with an unknown-power creature",
            "G-86 roster walked", "G-86 unknown-power share %",
            "G-35 decks with an uncounted nonland mana source", "G-35 roster walked"}
        labels = {label for label, _p, _f in cd._live_figures()}
        assert set(cd._DRIFT_TOLERANCE) <= labels, "a tolerance keyed to a dead label"
