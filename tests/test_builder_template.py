"""The Builder page template (scripts/builder_template.html): markup contracts and the
page's arithmetic, checked against the Python model.

The template is generated output's source, so the same two gates the dashboard and the
editor pages carry apply here: every `var(--x)` the page consumes is defined, and both dark
blocks redefine the same theme tokens (a token defined in one mode only keeps the other
mode's value — G-72's colour half). The JS half runs the template's own functions under
Node, like test_dashboard_js.py: the page projects a pick's effect on interaction / card
advantage / tier floor by adding per-card counts, and its own text says "these match
deck.py" — so this test makes that a measurement rather than a claim.
"""
import json
import os
import re
import shutil
import subprocess
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(REPO, "scripts"))
import builder as B  # noqa: E402
import deck as D  # noqa: E402

SRC = open(B.TEMPLATE, encoding="utf-8").read()
STYLE = SRC[SRC.index("<style>"):SRC.index("</style>")]


def _tokens(block):
    return set(re.findall(r"(--[A-Za-z0-9-]+)\s*:", block))


class TestTokens:
    def test_every_consumed_token_is_defined_on_root(self):
        root = re.search(r":root\{(.*?)\n\}", STYLE, re.S).group(1)
        used = set(re.findall(r"var\((--[A-Za-z0-9-]+)(?![\w$])", SRC))   # skip var(--id${x}) built names
        # tokens set inline per element (deck colour, stripe, quick-pick colour, tab colour…)
        inline = set(re.findall(r"(--[a-z]+):", SRC[SRC.index("<script>", SRC.index("</style>")):]))
        assert used <= _tokens(root) | inline | {"--dc", "--qc", "--tc", "--pct", "--stripe", "--qn"}, \
            sorted(used - _tokens(root) - inline)

    def test_both_dark_blocks_define_the_same_tokens(self):
        media = re.search(r'@media \(prefers-color-scheme: dark\)\{ :root:not\(\[data-theme="light"\]\)\{(.*?)\} \}', STYLE, re.S)
        attr = re.search(r':root\[data-theme="dark"\]\{(.*?)\}', STYLE, re.S)
        assert media and attr
        assert _tokens(media.group(1)) == _tokens(attr.group(1))


class TestMarkup:
    def test_no_inline_event_handlers(self):
        assert not re.search(r"\son[a-z]+=", SRC), "use delegated listeners, not inline handlers"

    def test_every_static_button_has_a_type(self):
        for b in re.findall(r"<button[^>]*>", SRC):
            assert 'type="button"' in b or "type=\\\"button\\\"" in b, b

    def test_theme_toggle_merges_into_the_shared_prefs(self):
        """The dashboard stores several prefs in one mtga-prefs object; overwriting it would
        wipe them, so the toggle must read, update `theme`, and write back."""
        fn = SRC[SRC.index("function toggleTheme"):SRC.index("function toggleTheme") + 400]
        assert 'readJSON("mtga-prefs")' in fn and "p.theme=next" in fn

    def test_keys_are_ignored_while_typing(self):
        k = SRC[SRC.index('document.addEventListener("keydown"'):]
        assert '["input","textarea","select"].includes(tag)' in k


# ---------------------------------------------------------------- Node: the page's own JS
_NODE = shutil.which("node")


def _extract(names):
    out = []
    for name in names:
        marker = f"function {name}("
        assert marker in SRC, f"{name} is no longer in the template"
        i = SRC.index(marker)
        depth, start = 0, SRC.index("{", i)
        for k in range(start, len(SRC)):
            if SRC[k] == "{":
                depth += 1
            elif SRC[k] == "}":
                depth -= 1
                if depth == 0:
                    out.append(SRC[i:k + 1])
                    break
    return "\n".join(out)


_HARNESS = """
const fs = require('fs');
const input = JSON.parse(fs.readFileSync(process.argv[3], 'utf8'));
const slug = n => String(n||"").toLowerCase().normalize("NFKD").replace(/[^a-z0-9]+/g,"-").replace(/^-|-$/g,"").slice(0,180) || "card";
const LIVE = input.live, CARDS = input.cards; CARDS.forEach(c => c.id = slug(c.n));
const BYID = Object.fromEntries(CARDS.map(c => [c.id, c]));
let picks = input.picks;
eval(fs.readFileSync(process.argv[2], 'utf8'));
console.log(JSON.stringify({proj: project(input.key), names: parseNames(input.paste)}));
"""


@pytest.mark.skipif(not _NODE, reason="node not installed (CI sets PYTEST_NO_SKIPS, so CI cannot skip)")
class TestPageArithmeticMatchesTheModel:
    def test_projection_and_name_parser(self, tmp_path, monkeypatch):
        monkeypatch.setattr(B, "BUILDS_DIR", str(tmp_path / "builds"))
        src = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures", "builder-glarb.txt")
        deck_path = tmp_path / "deck96.txt"
        shutil.copy(src, deck_path)
        text = deck_path.read_text(encoding="utf-8")
        # The cut is any non-commander card deck 96 protects, so a live-deck trim cannot
        # take it away (it used to be Counterspell, which the owner cut on 2026-11-03).
        meta, held = D.parse_deck_file(str(deck_path))
        held = {n for _q, n, _s, _c in held}
        prot = [n.strip() for n in (meta.get("protect") or "").split(";")]
        cut = next(n for n in prot if n in held and n != (meta.get("commander") or "").strip())
        add = "Murder"                                          # Murder is not in deck 96
        assert add not in held
        b = B.new_build("t", [str(deck_path)], keys=["G"])
        B.add_cards(b, [add, cut], pile="G")
        data = B.derive(b, tempo=False)
        picks = {B.image_slug(add): {"picks": ["addG"], "note": "", "pair": {"G": cut}}}
        paste = "Deck\n1 Murder (M21) 109\n2x Opt\nCounterspell (MAR) 52\n\nSideboard\nMurder"
        fx = tmp_path / "in.json"
        fx.write_text(json.dumps({"live": data["meta"]["live"], "cards": data["cards"], "picks": picks,
                                  "key": "G", "paste": paste}))
        js = tmp_path / "fns.js"
        js.write_text(_extract_consts(["hidOf", "hidBonus"]) + "\n" + _extract(["bandOf", "project", "parseNames"]))
        h = tmp_path / "h.js"
        h.write_text(_HARNESS)
        out = json.loads(subprocess.run([_NODE, str(h), str(js), str(fx)], capture_output=True,
                                        text=True, check=True).stdout)
        # the model's answer: the same swap applied to a scratch copy of the deck file
        lines = text.splitlines()
        i = next(n for n, ln in enumerate(lines) if re.match(rf"^\d+ {re.escape(cut)}\b", ln))
        lines[i] = f"1 {add}"
        after = tmp_path / "after.txt"
        after.write_text("\n".join(lines) + "\n", encoding="utf-8")
        vec = D.deck_quality_vector(D.find_deck(str(after), allow_path=True))
        p = out["proj"]
        assert (p["i1"], p["c1"]) == (vec["interaction"], vec["card_advantage"])
        assert p["f1"] == D.tier_band(vec)
        assert p["size1"] == p["size0"]
        # the page's name parser and the CLI's --file reader agree on an Arena export
        args = type("A", (), {"names": [], "file": str(tmp_path / "paste.txt")})
        (tmp_path / "paste.txt").write_text(paste)
        assert out["names"] == list(dict.fromkeys(B._read_names(args)))


def _extract_consts(names):
    """One-line `const NAME = …;` helpers, lifted like the functions above."""
    out = []
    for name in names:
        m = re.search(rf"^const {name} = .*$", SRC, re.M)
        assert m, f"const {name} is no longer in the template"
        out.append(m.group(0))
    return "\n".join(out)


_HARNESS_2B = """
const fs = require('fs');
const input = JSON.parse(fs.readFileSync(process.argv[3], 'utf8'));
const slug = n => String(n||"").toLowerCase().normalize("NFKD").replace(/[^a-z0-9]+/g,"-").replace(/^-|-$/g,"").slice(0,180) || "card";
const LIVE = input.live, CARDS = input.cards; CARDS.forEach(c => c.id = slug(c.n));
const BYID = Object.fromEntries(CARDS.map(c => [c.id, c]));
const DK = Object.keys(LIVE), DECKS = Object.fromEntries(DK.map(k=>[k,{label:k, list:LIVE[k].list}]));
const PROT = Object.fromEntries(DK.map(k=>[k,new Set(LIVE[k].protect||[])]));
const nameOf = id => (BYID[id]&&BYID[id].n) || "";
let picks = input.picks;
eval(fs.readFileSync(process.argv[2], 'utf8'));
console.log(JSON.stringify({
  applied: input.ask.map(([id,v]) => isApplied(id,v)),
  conflicts: conflicts().map(x => x.msg),
  next: nextBand("G", 3, 2), top: nextBand("G", 99, 99)}));
"""


@pytest.mark.skipif(not _NODE, reason="node not installed (CI sets PYTEST_NO_SKIPS, so CI cannot skip)")
class TestAppliedAndConflicts:
    def test_applied_conflicts_and_next_band(self, tmp_path):
        """Synthetic deck G: In1 and In2 are in it, In2 protected; Out is not. The page must
        call an add of a card now IN the deck applied, a cut of a card now OUT applied, and
        flag a cut chosen twice, a protected cut, and a cut that has left the deck."""
        cards = [{"n": "In1", "iG": True, "pG": False}, {"n": "In2", "iG": True, "pG": True},
                 {"n": "Out", "iG": False, "pG": False}, {"n": "A1", "iG": False}, {"n": "A2", "iG": False},
                 {"n": "A3", "iG": False}]
        live = {"G": {"list": [{"n": "In1"}, {"n": "In2", "prot": True}], "protect": ["In2"],
                      "req": {"A": [7, 11], "B": [4, 7], "C": [0, 2]}}}
        picks = {"in1": {"picks": ["addG"]}, "out": {"picks": ["cutG"]},
                 "a1": {"picks": ["addG"], "pair": {"G": "In1"}}, "a2": {"picks": ["addG"], "pair": {"G": "In1"}},
                 "a3": {"picks": ["addG"], "pair": {"G": "In2"}}, "a1x": {"picks": []}}
        picks["out2"] = {"picks": []}
        fx = tmp_path / "in.json"
        fx.write_text(json.dumps({"live": live, "cards": cards, "picks": picks,
                                  "ask": [["in1", "addG"], ["out", "cutG"], ["a1", "addG"], ["in1", "cutG"]]}))
        js = tmp_path / "fns.js"
        js.write_text(_extract_consts(["KINDS", "deckOfPick", "hasPick"]) + "\n"
                      + _extract(["isApplied", "conflicts", "bandOf", "nextBand"]))
        h = tmp_path / "h.js"
        h.write_text(_HARNESS_2B)
        out = json.loads(subprocess.run([_NODE, str(h), str(js), str(fx)], capture_output=True,
                                        text=True, check=True).stdout)
        assert out["applied"] == [True, True, False, False]
        assert any("In1 is the cut for 2 adds" in m for m in out["conflicts"])
        assert any("In2, a protected card" in m for m in out["conflicts"])
        assert out["next"] == {"b": "B", "parts": ["+1 interaction", "+1 more interaction or card advantage"]}  # the +1 interaction also counts toward the sum
        assert out["top"] is None


_HARNESS_BENCH = """
const fs = require('fs');
const input = JSON.parse(fs.readFileSync(process.argv[3], 'utf8'));
const CARDS = input.cards, BYID = Object.fromEntries(CARDS.map(c => [c.id, c]));
const DK = ["T","G"], DECKS = {T:{label:"Thranduil"}, G:{label:"Glarb"}};
const PILEDEFS = [{k:"T",deck:"T"},{k:"G",deck:"G"},{k:"B",deck:null}];
const PICKLAB = {}; DK.forEach(k=>["add","cut","bench","out","prot","unprot"].forEach(x=>PICKLAB[x+k]=x+k));
const nameOf = id => (BYID[id]&&BYID[id].n) || "";
let picks = {}, toasts = [];
const canWrite = true, snapshot = () => {}, persist = () => {}, banner = () => {}, toast = m => toasts.push(m);
let GESTURE = null; const gesture = (label, fn) => fn();       // toggleScoped's one-undo wrapper
eval(fs.readFileSync(process.argv[2], 'utf8'));
const res = {};
res.legacy = input.legacy.map(([id, list]) => upgradeLegacy(id, list).sort());
res.scope = CARDS.map(c => pileScope(c));
picks = {a: {picks: ["addT", "benchG"]}};
togglePick("a", "outT"); res.afterOut = [...picks.a.picks].sort();
togglePick("a", "benchT"); res.afterBench = [...picks.a.picks].sort();
toggleScoped("b", "out"); res.scopedOn = [...picks.b.picks].sort();
toggleScoped("b", "out"); res.scopedOff = [...picks.b.picks].sort();
res.toasts = toasts.length;
console.log(JSON.stringify(res));
"""


@pytest.mark.skipif(not _NODE, reason="node not installed (CI sets PYTEST_NO_SKIPS, so CI cannot skip)")
class TestPerDeckBenchAndKeepOut:
    def test_exclusion_scope_and_legacy_upgrade(self, tmp_path):
        """Within one deck Add, Bench and Keep out exclude each other (and the page says what it
        cleared); the other deck's mark is untouched; a deck's own pile scopes b/o to that deck,
        a shared pile to every deck; a legacy deck-less mark spreads over the decks it covered."""
        cards = [{"id": "a", "n": "A", "p": "T"}, {"id": "b", "n": "B", "p": "B"},
                 {"id": "c", "n": "C", "p": "T", "iT": True}]
        legacy = [["a", ["addT", "bench"]], ["b", ["out"]], ["c", ["bench"]], ["a", ["addG", "addT", "bench"]]]
        fx = tmp_path / "in.json"
        fx.write_text(json.dumps({"cards": cards, "legacy": legacy}))
        js = tmp_path / "fns.js"
        js.write_text(_extract_consts(["slug", "KINDS", "deckOfPick", "kindOf", "pileScope", "hasPick", "sugOf"]) + "\n"
                      + "let SETTLING=false;\n"
                      + _extract(["upgradeLegacy", "sugPartnerName", "sugPartner", "settleSwap", "togglePick", "toggleScoped"])
                      + "\nglobalThis.pileScope = pileScope;")   # an eval'd const is not visible outside it
        h = tmp_path / "h.js"
        h.write_text(_HARNESS_BENCH)
        out = json.loads(subprocess.run([_NODE, str(h), str(js), str(fx)], capture_output=True,
                                        text=True, check=True).stdout)
        assert out["legacy"] == [["addT", "benchG"], ["outG", "outT"], ["benchG"], ["addG", "addT"]]
        assert out["scope"] == [["T"], ["T", "G"], ["T"]]
        assert out["afterOut"] == ["benchG", "outT"]          # Keep out of T cleared + T only
        assert out["afterBench"] == ["benchG", "benchT"]      # Bench in T cleared Keep out of T
        assert out["scopedOn"] == ["outG", "outT"] and out["scopedOff"] == []
        assert out["toasts"] == 2                              # each clearing said so


_HARNESS_VERDICT = """
const fs = require('fs');
const input = JSON.parse(fs.readFileSync(process.argv[3], 'utf8'));
const META = {verdicts: input.legend};
eval(fs.readFileSync(process.argv[2], 'utf8'));
console.log(JSON.stringify({
  ranks: input.cards.map(c => vrank(c, "T")),
  match: input.filters.map(f => input.cards.filter(c => vfMatch(c, f)).map(c => c.n))}));
"""


@pytest.mark.skipif(not _NODE, reason="node not installed (CI sets PYTEST_NO_SKIPS, so CI cannot skip)")
class TestVerdictFilter:
    def test_rank_and_filter_bands(self, tmp_path):
        """The page's verdict filter reads the same legend builder.py writes (best first), and an
        ungraded card sorts after every graded one."""
        legend = [[m, B.VERDICT_LABEL[m]] for m in B.VERDICTS]
        cards = [{"n": n, "vd": ({"T": m} if m else {})} for n, m in
                 (("a", "★★★"), ("b", "★★"), ("c", "★"), ("d", "◇"), ("e", "✗"), ("f", None))]
        fx = tmp_path / "in.json"
        fx.write_text(json.dumps({"legend": legend, "cards": cards,
                                  "filters": ["T|top2", "T|top3", "T|low", "T|none", "all"]}))
        js = tmp_path / "fns.js"
        js.write_text(_extract_consts(["VORDER", "vrank"]) + "\n" + _extract(["vfMatch"])
                      + "\nglobalThis.vrank = vrank;")        # an eval'd const is not visible outside it
        h = tmp_path / "h.js"
        h.write_text(_HARNESS_VERDICT)
        out = json.loads(subprocess.run([_NODE, str(h), str(js), str(fx)], capture_output=True,
                                        text=True, check=True).stdout)
        assert out["ranks"] == [0, 1, 2, 3, 5, 99]
        assert out["match"] == [["a", "b"], ["a", "b", "c"], ["d", "e"], ["f"], list("abcdef")]


_HARNESS_SYM = """
const fs = require('fs');
const esc = s => String(s).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'})[c]);
eval(fs.readFileSync(process.argv[2], 'utf8'));
const t = "{T}: Add {G}{G}. {2}{B/P}, {Q}: draw. Keep {braces} and {10} words {X}.";
console.log(JSON.stringify({out: sym(esc(t))}));
"""


@pytest.mark.skipif(not _NODE, reason="node not installed (CI sets PYTEST_NO_SKIPS, so CI cannot skip)")
class TestSymbolsInText:
    def test_symbols_become_pips_and_prose_braces_stay(self, tmp_path):
        js = tmp_path / "fns.js"
        js.write_text(_extract_consts(["SYMWORD", "sym"]) + "\n" + _extract(["pip1"])
                      + "\nglobalThis.sym = sym;")
        h = tmp_path / "h.js"
        h.write_text(_HARNESS_SYM)
        out = json.loads(subprocess.run([_NODE, str(h), str(js), "-"], capture_output=True,
                                        text=True, check=True).stdout)["out"]
        assert out.count('class="pip in') == 8                  # T, G, G, 2, B/P, Q, 10, X
        assert 'aria-label="tap"' in out and 'aria-label="untap"' in out
        assert "{braces}" in out                                  # prose in braces is left alone
        assert "{T}" not in out.replace('title="{T}', "")


_HARNESS_PKG = """
const fs = require('fs');
const input = JSON.parse(fs.readFileSync(process.argv[3], 'utf8'));
const slug = n => String(n||"").toLowerCase().normalize("NFKD").replace(/[^a-z0-9]+/g,"-").replace(/^-|-$/g,"").slice(0,180) || "card";
const CARDS = input.cards; CARDS.forEach(c => c.id = slug(c.n));
const BYID = Object.fromEntries(CARDS.map(c => [c.id, c]));
const DK = ["T"], PROT = {T: new Set()};
const nameOf = id => (BYID[id]&&BYID[id].n) || "";
let picks = input.picks;
eval(fs.readFileSync(process.argv[2], 'utf8'));
globalThis.r = {pkg: packageOf("T"), need: CARDS.map(c => needsCut(c.id, "T"))};
console.log(JSON.stringify(globalThis.r));
"""


@pytest.mark.skipif(not _NODE, reason="node not installed (CI sets PYTEST_NO_SKIPS, so CI cannot skip)")
class TestSwapPackage:
    def test_package_splits_paired_unpaired_and_lone_cuts(self, tmp_path):
        """One deck's pending package: an add with a cut is paired, an add without one needs a
        cut, a marked cut nobody replaces is a lone cut — and an add that already landed (the card
        is in the deck) is none of these."""
        cards = [{"n": "A1", "iT": False}, {"n": "A2", "iT": False}, {"n": "In1", "iT": True},
                 {"n": "In2", "iT": True}, {"n": "Landed", "iT": True}]
        picks = {"a1": {"picks": ["addT"], "pair": {"T": "In1"}}, "a2": {"picks": ["addT", "benchT"]},
                 "in2": {"picks": ["cutT"]}, "landed": {"picks": ["addT"]}}
        fx = tmp_path / "in.json"
        fx.write_text(json.dumps({"cards": cards, "picks": picks}))
        js = tmp_path / "fns.js"
        js.write_text(_extract_consts(["KINDS", "deckOfPick", "hasPick", "pending", "needsCut"]) + "\n"
                      + _extract(["isApplied", "packageOf"])
                      + "\nglobalThis.needsCut = needsCut;")      # an eval'd const is not visible outside it
        h = tmp_path / "h.js"
        h.write_text(_HARNESS_PKG)
        out = json.loads(subprocess.run([_NODE, str(h), str(js), str(fx)], capture_output=True,
                                        text=True, check=True).stdout)
        assert out["pkg"] == {"paired": [["a1", "In1"]], "unpaired": ["a2"], "cutsOnly": ["in2"]}
        assert out["need"] == [False, True, False, False, False]


_HARNESS_DECIDE = """
const fs = require('fs');
const input = JSON.parse(fs.readFileSync(process.argv[3], 'utf8'));
const CARDS = input.cards, BYID = Object.fromEntries(CARDS.map(c => [c.id, c]));
const DK = ["T","G"], DECKS = {T:{label:"Thranduil"}, G:{label:"Glarb"}};
const PILEDEFS = [{k:"T",deck:"T"},{k:"G",deck:"G"},{k:"B",deck:null}];
const PICKLAB = {}; DK.forEach(k=>["add","cut","bench","out","prot","unprot"].forEach(x=>PICKLAB[x+k]=x+k));
const nameOf = id => (BYID[id]&&BYID[id].n) || "";
let picks = input.picks, toasts = [], canWrite = true;
const persist = () => {}, banner = () => {}, toast = m => toasts.push(m), paintUndo = () => {},
      render = () => {}, renderDecks = () => {}, rerenderAfterPick = () => {};
eval(fs.readFileSync(process.argv[2], 'utf8'));
const res = {decided: CARDS.map(c => [decided(c,"T"), decided(c,"G"), decidedInPile(c)])};
toggleScoped("b", "bench"); res.afterB = [...picks.b.picks].sort(); res.undoDepth = UNDO.length;
undo(); res.afterU = picks.b ? picks.b.picks : null; res.toasts = toasts;
console.log(JSON.stringify(res));
"""


@pytest.mark.skipif(not _NODE, reason="node not installed (CI sets PYTEST_NO_SKIPS, so CI cannot skip)")
class TestDecidedAndGestureUndo:
    def test_decided_rule_and_one_undo_per_gesture(self, tmp_path):
        """Decided for a deck = in it, or Add/Cut/Bench/Keep out for it; a shared pile counts a
        card decided only when every deck is. `b` on a shared pile marks both decks as ONE undo
        entry, and one undo reverses both."""
        cards = [{"id": "a", "n": "A", "p": "T", "iT": True}, {"id": "b", "n": "B", "p": "B"},
                 {"id": "c", "n": "C", "p": "B"}]
        picks = {"c": {"picks": ["outT", "benchG"]}}
        fx = tmp_path / "in.json"
        fx.write_text(json.dumps({"cards": cards, "picks": picks}))
        js = tmp_path / "fns.js"
        js.write_text(_extract_consts(["slug", "KINDS", "deckOfPick", "kindOf", "pileScope", "hasPick", "decided",
                                       "decidedInPile", "pushUndo", "sugOf"]) + "\n"
                      + "const UNDO=[]; let GESTURE=null; let SETTLING=false;\n"
                      + _extract(["snapshot", "gesture", "undo", "sugPartnerName", "sugPartner", "settleSwap",
                                  "togglePick", "toggleScoped"])
                      + "\nObject.assign(globalThis, {decided, decidedInPile, UNDO});")
        h = tmp_path / "h.js"
        h.write_text(_HARNESS_DECIDE)
        out = json.loads(subprocess.run([_NODE, str(h), str(js), str(fx)], capture_output=True,
                                        text=True, check=True).stdout)
        assert out["decided"] == [[True, False, True], [False, False, False], [True, True, True]]
        assert out["afterB"] == ["benchG", "benchT"] and out["undoDepth"] == 1
        assert out["afterU"] is None and out["toasts"][-1].startswith("Undid: Bench: B")   # it had no picks before


_HARNESS_SWAP = """
const fs = require('fs');
const input = JSON.parse(fs.readFileSync(process.argv[3], 'utf8'));
const CARDS = input.cards, BYID = Object.fromEntries(CARDS.map(c => [c.id, c]));
const DK = ["G"], DECKS = {G:{label:"Glarb"}}, ONE = true;
const PICKLAB = {}; DK.forEach(k=>["add","cut","bench","out","prot","unprot"].forEach(x=>PICKLAB[x+k]=x+k));
const nameOf = id => (BYID[id]&&BYID[id].n) || "";
let picks, toasts = [], canWrite = true, refreshed = [];
const persist = () => {}, banner = () => {}, toast = m => toasts.push(m), paintUndo = () => {},
      render = () => {}, renderDecks = () => {}, rerenderAfterPick = () => {}, refreshView = id => refreshed.push(id),
      holdScroll = (_, f) => f();
eval(fs.readFileSync(process.argv[2], 'utf8'));
const snap = () => JSON.parse(JSON.stringify(picks));
const res = {};
for (const [name, start, act] of input.cases) {
  picks = JSON.parse(JSON.stringify(start)); UNDO.length = 0;
  const [fn, id, v] = act; (fn === "mark" ? togglePick : dismissSug)(id, v);
  const after = snap(), depth = UNDO.length, items = depth ? UNDO[depth-1].items.length : 0; undo();
  res[name] = {after, depth, items, restored: JSON.stringify(picks) === JSON.stringify(start)};
}
console.log(JSON.stringify(res));
"""


@pytest.mark.skipif(not _NODE, reason="node not installed (CI sets PYTEST_NO_SKIPS, so CI cannot skip)")
class TestSuggestedSwap:
    def test_accept_or_dismiss_settles_both_halves_as_one_undo(self, tmp_path):
        """A suggested swap is an add on one card and a cut on another. Marking either half
        (or pressing Accept) marks both and pairs the add with its cut; Dismiss clears both;
        one undo reverses the whole thing. The partner is read from an explicit `pair`, from
        the older "(pair: X)" / "Proposed for X." text, or from the half that names this card."""
        cards = [{"id": "tannuk", "n": "Tannuk"}, {"id": "unstable-amulet", "n": "Unstable Amulet", "iG": True},
                 {"id": "lone-add", "n": "Lone Add"}, {"id": "other", "n": "Other"}]
        text = {"tannuk": {"picks": [], "sug": [{"v": "addG", "why": "Proposed for Unstable Amulet."}]},
                "unstable-amulet": {"picks": [], "sug": [{"v": "cutG", "why": "Weak payoff. (pair: Tannuk)"}]}}
        explicit = {"tannuk": {"picks": [], "sug": [{"v": "addG", "why": "Better engine.", "pair": "Unstable Amulet"}]},
                    "unstable-amulet": {"picks": [], "sug": [{"v": "cutG", "why": "Weakest payoff."}]}}
        lone = {"lone-add": {"picks": [], "sug": [{"v": "addG", "why": "Good card."}]}}
        cases = [["accept_from_add", text, ["mark", "tannuk", "addG"]],
                 ["accept_from_cut", text, ["mark", "unstable-amulet", "cutG"]],
                 ["accept_explicit_from_cut", explicit, ["mark", "unstable-amulet", "cutG"]],
                 ["dismiss_from_cut", text, ["dismiss", "unstable-amulet", "cutG"]],
                 ["lone_accept", lone, ["mark", "lone-add", "addG"]]]
        fx = tmp_path / "in.json"
        fx.write_text(json.dumps({"cards": cards, "cases": cases}))
        js = tmp_path / "fns.js"
        js.write_text(_extract_consts(["slug", "KINDS", "deckOfPick", "kindOf", "hasPick", "pushUndo", "sugOf"]) + "\n"
                      + "const UNDO=[]; let GESTURE=null; let SETTLING=false;\n"
                      + _extract(["snapshot", "gesture", "undo", "sugPartnerName", "sugPartner", "settleSwap",
                                  "togglePick", "dismissSug"])
                      + "\nObject.assign(globalThis, {UNDO});")
        h = tmp_path / "h.js"
        h.write_text(_HARNESS_SWAP)
        out = json.loads(subprocess.run([_NODE, str(h), str(js), str(fx)], capture_output=True,
                                        text=True, check=True).stdout)
        for name in ("accept_from_add", "accept_from_cut", "accept_explicit_from_cut"):
            a = out[name]["after"]
            assert a["tannuk"]["picks"] == ["addG"] and a["unstable-amulet"]["picks"] == ["cutG"], name
            assert a["tannuk"]["sug"] == [] and a["unstable-amulet"]["sug"] == [], name
            assert a["tannuk"]["pair"] == {"G": "Unstable Amulet"}, name
            assert out[name]["depth"] == 1 and out[name]["items"] == 2, name
            assert out[name]["restored"], f"{name}: one undo did not restore both cards"
        d = out["dismiss_from_cut"]["after"]
        assert d["tannuk"]["sug"] == [] and d["unstable-amulet"]["sug"] == []
        assert d["tannuk"]["picks"] == [] and d["unstable-amulet"]["picks"] == []
        assert out["dismiss_from_cut"]["restored"]
        assert out["lone_accept"]["after"]["lone-add"]["picks"] == ["addG"]
        assert "pair" not in out["lone_accept"]["after"]["lone-add"]


_HARNESS_TELL = """
const fs = require('fs');
const input = JSON.parse(fs.readFileSync(process.argv[3], 'utf8'));
const CARDS = input.cards, BYID = Object.fromEntries(CARDS.map(c => [c.id, c]));
const DK = ["V"];
const FULLLAB = {addV: "Add to Stone Fleet", cutV: "Cut from Stone Fleet", benchV: "Bench in Stone Fleet",
                 outV: "Keep out of Stone Fleet", protV: "Protect in Stone Fleet", unprotV: "Unprotect in Stone Fleet"};
const PICKLAB = FULLLAB;
const nameOf = id => (BYID[id]&&BYID[id].n) || "";
eval(fs.readFileSync(process.argv[2], 'utf8'));
const first = tellText(input.picks, {}, "Vraska", "");
const again = tellText(input.picks, tellSnapshot(input.picks), "Vraska", "then");
const later = tellText(input.later, tellSnapshot(input.picks), "Vraska", "then");
const big = {}; for (let i = 0; i < 400; i++) big["c" + i] = {picks: ["benchV"], note: "x".repeat(150)};
const huge = tellText(big, {}, "Vraska", "");
console.log(JSON.stringify({first, again, later, hugeBytes: new TextEncoder().encode(huge.text).length,
                            hugeTail: huge.text.split("\\n").slice(-1)[0]}));
"""


@pytest.mark.skipif(not _NODE, reason="node not installed (CI sets PYTEST_NO_SKIPS, so CI cannot skip)")
class TestTellClaude:
    def test_summary_names_the_cards_and_only_what_is_new(self, tmp_path):
        """B2 (2026-11-29): the Tell Claude comment names the cards involved, grouped by pick,
        an add with its chosen cut, notes, and marks taken back; a second send with nothing
        new is empty; and the text stays under the 4 KiB comment limit."""
        cards = [{"id": "mentor", "n": "Monastery Mentor"}, {"id": "seer", "n": "Prophetic Seer"},
                 {"id": "exemplars", "n": "Ojutai Exemplars"}]
        picks = {"mentor": {"picks": ["addV"], "note": "", "pair": {"V": "Prophetic Seer"}},
                 "seer": {"picks": ["cutV"], "note": "Too slow here."},
                 "exemplars": {"picks": ["benchV"], "note": ""}}
        later = {"mentor": {"picks": ["addV"], "note": "", "pair": {"V": "Prophetic Seer"}},
                 "seer": {"picks": [], "note": "Too slow here."},
                 "exemplars": {"picks": ["benchV", "protV"], "note": "keep"}}
        fx = tmp_path / "in.json"
        fx.write_text(json.dumps({"cards": cards, "picks": picks, "later": later}))
        js = tmp_path / "fns.js"
        js.write_text(_extract_consts(["KINDS", "deckOfPick", "kindOf", "TELL_MAX"]) + "\n"
                      + _extract(["tellSnapshot", "tellText"]))
        h = tmp_path / "h.js"
        h.write_text(_HARNESS_TELL)
        out = json.loads(subprocess.run([_NODE, str(h), str(js), str(fx)], capture_output=True,
                                        text=True, check=True).stdout)
        t = out["first"]["text"]
        assert out["first"]["n"] == 4
        assert "Add to Stone Fleet: Monastery Mentor (for Prophetic Seer)" in t
        assert "Cut from Stone Fleet: Prophetic Seer" in t and "Bench in Stone Fleet: Ojutai Exemplars" in t
        assert 'Prophetic Seer: "Too slow here."' in t
        assert out["again"] == {"text": "", "n": 0}
        lt = out["later"]["text"]
        assert "Protect in Stone Fleet: Ojutai Exemplars" in lt and "Taken back — Cut from Stone Fleet: Prophetic Seer" in lt
        assert "Monastery Mentor" not in lt                       # unchanged since the last send
        assert out["hugeBytes"] <= 3900 and "more line(s)" in out["hugeTail"]


_HARNESS_QUICK = """
const fs = require('fs');
const input = JSON.parse(fs.readFileSync(process.argv[3], 'utf8'));
const esc = s => String(s).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'})[c]);
const DK = input.keys, DECKS = Object.fromEntries(DK.map(k => [k, {label: "Glarb", dc: "var(--idU)"}]));
const ONE = DK.length === 1, K1 = DK[0];
const PILEDEFS = [{k:"P", deck: DK[0]}, {k:"B", deck: null}];
const PICKLAB = {}; DK.forEach(k=>["add","cut","bench","out","prot","unprot"].forEach(x=>PICKLAB[x+k]=x+k));
const ICON = {bench: "|", out: "o"};
let picks = {};
eval(fs.readFileSync(process.argv[2], 'utf8'));
const own = quick({id:"a", n:"A", p:"P"}), shared = quick({id:"b", n:"B", p:"B"});
const count = (h, re) => (h.match(re) || []).length;
console.log(JSON.stringify({
  ownBench: count(own, /data-v="bench/g), sharedBench: count(shared, /data-v="bench/g),
  sharedOut: count(shared, /data-v="out/g), menu: shared.includes('class="qmore"'),
  letters: [...shared.matchAll(/>\\+([^<]+)</g)].map(m => m[1]),
  colours: assignColours(input.srcs)}));
"""


@pytest.mark.skipif(not _NODE, reason="node not installed (CI sets PYTEST_NO_SKIPS, so CI cannot skip)")
class TestManyDecks:
    @pytest.mark.parametrize("keys,menu", [(["G", "G2", "G3"], False), (["G", "G2", "G3", "G4", "G5"], True)])
    def test_row_buttons_and_accents(self, tmp_path, keys, menu):
        """Row buttons name decks by their unique KEY (three Glarbs read +G +G2 +G3, not +G +G +G);
        a shared pile offers Bench and Keep out per deck, folded into a menu past three decks;
        two decks of one colour identity get different accents."""
        fx = tmp_path / "in.json"
        fx.write_text(json.dumps({"keys": keys, "srcs": ["U24 · B20 · G15", "U22 · G15", "U10"]}))
        js = tmp_path / "fns.js"
        js.write_text(_extract_consts(["KINDS", "deckOfPick", "kindOf", "pileScope", "sugOf", "sugA"]) + "\n"
                      + _extract(["pickColour", "quick", "colourRank", "assignColours"]))
        h = tmp_path / "h.js"
        h.write_text(_HARNESS_QUICK)
        out = json.loads(subprocess.run([_NODE, str(h), str(js), str(fx)], capture_output=True,
                                        text=True, check=True).stdout)
        assert out["letters"] == keys
        assert out["ownBench"] == 1 and out["sharedBench"] == out["sharedOut"] == len(keys)
        assert out["menu"] is menu
        assert out["colours"] == ["U", "G", "U"]          # deck 2 avoids U; deck 3 has only U


_HARNESS_FACE = """
const fs = require('fs');
let META = {img: "remote"};
eval(fs.readFileSync(process.argv[2], 'utf8'));
const dfc = {id: "rona", im: "https://x/normal/front/r.jpg", im2: "https://x/normal/back/r.jpg", b2: 1};
const one = {id: "opt", im: "https://x/normal/front/o.jpg"};
const out = {};
out.remote = [imgSrc(dfc, "l", true), imgSrc(dfc, "l", false), imgSrc(one, "l", true), hasBack(one)];
META = {img: "local"};
out.local = [imgSrc(dfc, "l", true), imgSrc(one, "l", true), hasBack(dfc), showBack(dfc)];
FLIP.add("rona");
out.flipped = showBack(dfc);
console.log(JSON.stringify(out));
"""


@pytest.mark.skipif(not _NODE, reason="node not installed (CI sets PYTEST_NO_SKIPS, so CI cannot skip)")
class TestBackFaces:
    def test_the_back_face_source_and_the_flip_state(self, tmp_path):
        js = tmp_path / "fns.js"
        js.write_text(_extract_consts(["FLIP", "hasBack", "showBack"]) + "\n" + _extract(["imgSrc"])
                      + "\nglobalThis.FLIP = FLIP; globalThis.hasBack = hasBack; globalThis.showBack = showBack;")
        h = tmp_path / "h.js"
        h.write_text(_HARNESS_FACE)
        out = json.loads(subprocess.run([_NODE, str(h), str(js)], capture_output=True,
                                        text=True, check=True).stdout)
        assert out["remote"] == ["https://x/large/back/r.jpg", "https://x/large/front/r.jpg",
                                 "https://x/large/front/o.jpg", False]
        assert out["local"] == ["img/lg/rona--back.jpg", "img/lg/opt.jpg", True, False]
        assert out["flipped"] is True


_HARNESS_ONE = """
const fs = require('fs');
const esc = s => String(s).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'})[c]);
const DK = ["G"], DECKS = {G: {label: "Glarb", dc: "var(--idU)"}}, ONE = true, K1 = "G";
const PILEDEFS = [{k:"G", deck: "G"}, {k:"N", deck: null}];
const PICKLAB = {addG:"Add to the deck", cutG:"Cut from the deck", benchG:"Bench", outG:"Keep out"};
const ICON = {bench: "|", out: "o"};
let picks = {};
eval(fs.readFileSync(process.argv[2], 'utf8'));
const cand = quick({id:"a", n:"A", p:"N"}), inDeck = quick({id:"b", n:"B", p:"G", iG: 1});
const words = h => [...h.matchAll(/<button[^>]*>(.*?)<\\/button>/g)].map(m => m[1].replace(/<[^>]+>/g, "").replace(/[|o](?=Bench|Keep)/, "").trim());
console.log(JSON.stringify({cand: words(cand), inDeck: words(inDeck),
  values: [...cand.matchAll(/data-v="([^"]+)"/g)].map(m => m[1]),
  labels: [...cand.matchAll(/aria-label="([^"]+)"/g)].map(m => m[1])}));
"""


@pytest.mark.skipif(not _NODE, reason="node not installed (CI sets PYTEST_NO_SKIPS, so CI cannot skip)")
class TestOneDeck:
    def test_row_buttons_say_what_they_do_without_a_deck_letter(self, tmp_path):
        """A one-deck build has nothing to tell apart, so a candidate reads + Add / Bench /
        Keep out and a card in the list reads − Cut — while the values stay per deck, so the
        picks, the copy and builder.py picks read exactly what a two-deck board writes."""
        js = tmp_path / "fns.js"
        js.write_text(_extract_consts(["KINDS", "deckOfPick", "kindOf", "pileScope", "sugOf", "sugA"]) + "\n"
                      + _extract(["pickColour", "quick"]))
        h = tmp_path / "h.js"
        h.write_text(_HARNESS_ONE)
        out = json.loads(subprocess.run([_NODE, str(h), str(js)], capture_output=True,
                                        text=True, check=True).stdout)
        assert out["cand"] == ["+ Add", "Bench", "Keep out"]
        assert out["inDeck"] == ["− Cut"]
        assert out["values"] == ["addG", "benchG", "outG"]
        assert out["labels"] == ["Add to the deck: A", "Bench: A", "Keep out: A"]


class TestOneDeckMarkup:
    """The one-deck switches the browser walk exercises, pinned where a refactor would drop them."""

    def test_copy_as_text_keeps_the_deck_named_labels(self):
        # PICKLAB is the shown label and leaves the deck out on one deck; the copied block is
        # read back by `builder.py picks` and by a person, so it keeps FULLLAB.
        fn = SRC[SRC.index("function copyText"):SRC.index("function copyText") + 900]
        assert "FULLLAB[v]" in fn and "PICKLAB[v]" not in fn

    def test_compare_is_home_and_the_piles_lose_their_tabs(self):
        assert "const PILES = [...(ONE?[]:PILEDEFS), CMPTAB," in SRC

    def test_an_old_pile_link_lands_on_compare_with_that_pile(self):
        fn = SRC[SRC.index("function fromHash"):SRC.index("function fromHash") + 300]
        assert "if(!p&&ONE)" in fn and "CMP.pile=pd.k" in fn

    def test_the_curve_moves_to_the_deck_panel(self):
        fn = SRC[SRC.index("function cmpSummaryHTML"):SRC.index("function cmpSummaryHTML") + 300]
        assert "if(ONE) return `${packageHTML(k)}${confHTML(k)}`" in fn
        assert "${ONE?`</div>${curveHTML(k)}</div>`" in SRC


_HARNESS_SECTIONS = """
const fs = require('fs');
const VORDER = ["★★★","★★","★","◇","△","✗"];
eval(fs.readFileSync(process.argv[2], 'utf8'));
const xs = [{n:"a", vd:{G:"✗"}}, {n:"b"}, {n:"c", vd:{G:"★★"}}, {n:"d", vd:{G:"★★★"}},
            {n:"e", vd:{G:"★★"}}, {n:"f", vd:{T:"★★★"}}, {n:"g", vd:{G:"?"}}];
console.log(JSON.stringify(verdictSections(xs, "G").map(s => [s.m, s.cards.map(c => c.n)])));
"""


@pytest.mark.skipif(not _NODE, reason="node not installed (CI sets PYTEST_NO_SKIPS, so CI cannot skip)")
class TestVerdictSections:
    def test_best_first_ungraded_before_out_and_order_kept_inside(self):
        """One deck: the candidate column is grouped by THIS deck's verdict, best first. A card
        with no verdict (or another deck's, or an unknown mark) sits before ✗, so the reject
        pile is last; inside a section the toolbar's sort order is kept; empty sections are
        dropped."""
        import tempfile
        with tempfile.TemporaryDirectory() as td:
            js = os.path.join(td, "fns.js")
            with open(js, "w", encoding="utf-8") as f:
                f.write(_extract_consts(["VNONE", "vBand"]) + "\n" + _extract(["verdictSections"]))
            h = os.path.join(td, "h.js")
            with open(h, "w", encoding="utf-8") as f:
                f.write(_HARNESS_SECTIONS)
            out = json.loads(subprocess.run([_NODE, h, js], capture_output=True, text=True,
                                            check=True).stdout)
        assert out == [["★★★", ["d"]], ["★★", ["c", "e"]], ["–", ["b", "f", "g"]], ["✗", ["a"]]]


class TestVerdictSectionMarkup:
    def test_out_starts_collapsed_and_the_choice_is_remembered(self):
        assert 'let VCOLL = new Set(Array.isArray(PREFS.vcoll) ? PREFS.vcoll : ["✗"]);' in SRC
        fn = SRC[SRC.index("function savePrefs"):SRC.index("function savePrefs") + 200]
        assert "vcoll:[...VCOLL]" in fn

    def test_a_collapsed_section_is_not_shown_so_keys_and_bulk_marks_skip_it(self):
        # COLIDS.L is what j/k walk and what a bulk mark covers; it must leave collapsed cards out
        assert "L=grouped?secs.flatMap(s=>VCOLL.has(s.m)?[]:s.cards):all" in SRC

    def test_jumps_open_the_section_first(self):
        assert SRC.count("revealCand(") >= 3      # the definition, the package link, Your picks


_HARNESS_PERSIST = """
const fs = require('fs');
const store = {"opt": {card: "Opt", picks: ["addG"], note: "why this?", pair: {}, own: null, hid: [],
                       pile: "G", done: [], sug: [], reply: "Claude's answer", replyTo: "why this?"}};
const calls = [];
const err = code => Object.assign(new Error(code), {code});
const db = {collection: () => ({doc: id => ({
  update: async d => { calls.push(["update", id, Object.keys(d).sort()]);
                       if (!store[id]) throw err("invalid_argument"); Object.assign(store[id], d); },
  set: async d => { calls.push(["set", id, Object.keys(d).sort()]); store[id] = d; },
  delete: async () => { calls.push(["delete", id]); delete store[id]; }})})};
let canWrite = true; const writing = {}; const BYID = {opt: {p: "G"}, murder: {p: "G"}};
const nameOf = id => ({opt: "Opt", murder: "Murder"})[id];
const banner = () => {}, saveLocal = () => {}, flashSaved = () => {};
eval(fs.readFileSync(process.argv[2], 'utf8'));
SERVER.opt = JSON.parse(JSON.stringify(store.opt));           // what the snapshot listener holds
// the page's copy is older: it has the note but not Claude's reply
let picks = {opt: {picks: ["addG", "protG"], note: "why this?", pair: {}, own: null, hid: [], done: [], sug: []},
             murder: {picks: ["cutG"], note: "", pair: {}, own: null, hid: [], done: [], sug: []}};
(async () => {
  await persist("opt"); await persist("opt"); await persist("murder");
  console.log(JSON.stringify({calls, opt: store.opt, murder: store.murder}));
})();
"""


def _persist_js():
    return (_extract_consts(["SERVER", "PFIELDS", "livePair"]) + "\n"
            + _extract(["pairPatch", "changedFields"]) + "\nasync " + _extract(["persist"])
            + "\nglobalThis.SERVER = SERVER;")


# The real board's `update` merges nested objects RECURSIVELY (measured 2026-12-20: an update of
# `pair: {}` left `{"O": "Some Card"}` in place), so this store does the same.
_HARNESS_MERGE = """
const fs = require('fs');
const merge = (a, b) => { for (const k of Object.keys(b)) {
  const v = b[k]; if (v && typeof v === "object" && !Array.isArray(v) && a[k] && typeof a[k] === "object" && !Array.isArray(a[k]))
    merge(a[k], v); else a[k] = v; } return a; };
const base = {own: null, hid: [], pile: "G", done: [], note: ""};
const store = {
  krang:   Object.assign({card: "Krang", picks: ["addG"], pair: {G: "Opt"}, sug: []}, base),
  torment: Object.assign({card: "Torment", picks: [], pair: {}, sug: [{v: "addG", why: "x"}],
                          reply: "Claude's answer", replyTo: "why?"}, base),
  plain:   Object.assign({card: "Plain", picks: [], pair: {}, sug: [{v: "cutG", why: "y"}]}, base)};
const calls = [];
const err = code => Object.assign(new Error(code), {code});
const db = {collection: () => ({doc: id => ({
  update: async d => { calls.push(["update", id, JSON.parse(JSON.stringify(d.pair === undefined ? null : d.pair))]);
                       if (!store[id]) throw err("invalid_argument"); merge(store[id], JSON.parse(JSON.stringify(d))); },
  set: async d => { calls.push(["set", id]); store[id] = d; },
  delete: async () => { calls.push(["delete", id]); delete store[id]; }})})};
let canWrite = true; const writing = {}; const BYID = {krang: {p: "G"}, torment: {p: "G"}, plain: {p: "G"}};
const nameOf = id => ({krang: "Krang", torment: "Torment", plain: "Plain"})[id];
const banner = () => {}, saveLocal = () => {}, flashSaved = () => {};
eval(fs.readFileSync(process.argv[2], 'utf8'));
Object.keys(store).forEach(id => SERVER[id] = JSON.parse(JSON.stringify(store[id])));
let picks = {krang:   {picks: ["addG"], note: "", pair: {}, own: null, hid: [], done: [], sug: []},   // owner cleared the cut
             torment: {picks: [], note: "", pair: {}, own: null, hid: [], done: [], sug: []},         // dismissed the last suggestion
             plain:   {picks: [], note: "", pair: {}, own: null, hid: [], done: [], sug: []}};
(async () => {
  await persist("krang"); await persist("krang"); await persist("torment"); await persist("plain");
  console.log(JSON.stringify({calls, store}));
})();
"""


@pytest.mark.skipif(not _NODE, reason="node not installed (CI sets PYTEST_NO_SKIPS, so CI cannot skip)")
class TestPersistUnderDeepMerge:
    def test_a_cleared_pair_is_sent_as_null_and_a_reply_keeps_the_record(self, tmp_path):
        """Deck 122 (2026-12-20): a cleared `pair` came back after a save, and dismissing the
        last suggestion on a card deleted its record and Claude's reply with it."""
        js = tmp_path / "fns.js"
        js.write_text(_persist_js())
        h = tmp_path / "h.js"
        h.write_text(_HARNESS_MERGE)
        out = json.loads(subprocess.run([_NODE, str(h), str(js)], capture_output=True,
                                        text=True, check=True).stdout)
        krang = [c for c in out["calls"] if c[1] == "krang"]
        assert krang == [["update", "krang", {"G": None}]]          # one write; the second had nothing new
        assert out["store"]["krang"]["pair"] == {"G": None}          # null, which every reader treats as unpaired
        assert ["delete", "torment"] not in out["calls"]
        assert out["store"]["torment"]["reply"] == "Claude's answer" and out["store"]["torment"]["sug"] == []
        assert ["delete", "plain"] in out["calls"]                    # nothing worth keeping: still deleted

    def test_a_snapshot_never_replaces_a_record_with_a_write_in_flight(self):
        """An accepted swap is two writes to the add; a snapshot landing between them replaced the
        record with the server's copy, so the queued second write lost the pair."""
        assert "if(writing[d.id]&&picks[d.id]){ next[d.id]=picks[d.id]; return; }" in SRC
        assert "Object.keys(writing).forEach(id=>{ if(!next[id]&&picks[id]&&nameOf(id)) next[id]=picks[id]; });" in SRC


@pytest.mark.skipif(not _NODE, reason="node not installed (CI sets PYTEST_NO_SKIPS, so CI cannot skip)")
class TestPersistKeepsReplies:
    def test_save_sends_changed_fields_only_and_never_the_reply(self, tmp_path):
        """A whole-document set from a page holding an older copy erased a reply Claude had
        just written (2026-11-04). The page now updates only the fields the owner changed."""
        js = tmp_path / "fns.js"
        js.write_text(_persist_js())
        h = tmp_path / "h.js"
        h.write_text(_HARNESS_PERSIST)
        out = json.loads(subprocess.run([_NODE, str(h), str(js)], capture_output=True,
                                        text=True, check=True).stdout)
        assert out["calls"][0] == ["update", "opt", ["at", "picks"]]
        assert out["opt"]["reply"] == "Claude's answer" and out["opt"]["picks"] == ["addG", "protG"]
        assert len([c for c in out["calls"] if c[1] == "opt"]) == 1      # the second save had nothing to send
        assert out["calls"][1:] == [["update", "murder", ["art", "at", "card", "done", "hid", "note", "own", "pair", "picks", "pile", "sug"]],
                                    ["set", "murder", ["art", "at", "card", "done", "hid", "note", "own", "pair", "picks", "pile", "sug"]]]
        assert "reply" not in out["murder"]


_HARNESS_ART = """
const fs = require('fs');
const DK = ["G", "T"], DECKS = {G:{label:"Glarb",dc:"g"}, T:{label:"Teval",dc:"t"}}, ONE = false;
const BYID = {push: {id:"push", n:"Fatal Push", iG:true, dp:{G:"FCA 9"}, al:[
  {set:"KLR",cn:"84",r:"uncommon"}, {set:"FCA",cn:"9",r:"uncommon"}]}};
const nameOf = id => (BYID[id]||{}).n || "";
let picks = {}, canWrite = true, saved = 0, snaps = [];
const hasPick = (id,v) => ((picks[id]||{}).picks||[]).includes(v);
const persist = () => { saved++; }, banner = () => {}, snapshot = (id,l) => snaps.push(l);
const esc = s => String(s), artThumb = () => "", RAR = {};
eval(fs.readFileSync(process.argv[2], 'utf8'));
const c = BYID.push, out = {};
out.decks = artDecks(c); out.before = artsHTML(c);
toggleArt("push","G","KLR 84"); out.chosen = picks.push.art; out.pending = artPending("push"); out.after = artsHTML(c);
BYID.push.dp = {G:"KLR 84"}; out.landed = [artPending("push"), artApplied("push")];
toggleArt("push","G","KLR 84"); out.cleared = picks.push.art;
toggleArt("push","G","KLR 84"); out.current = picks.push.art;            // choosing what the deck uses is no request
picks.push.picks = ["addT"]; out.decks2 = artDecks(c);
canWrite = false; const n = saved; toggleArt("push","G","FCA 9"); out.readonly = saved === n;
BYID.push.dp = {G:"KLR 999"}; BYID.push.ds = {G:"KLR 84"}; picks = {}; out.repeat = artsHTML(c);   // a repeat of a listed art
out.snaps = snaps; console.log(JSON.stringify(out));
"""


@pytest.mark.skipif(not _NODE, reason="node not installed (CI sets PYTEST_NO_SKIPS, so CI cannot skip)")
class TestUseThisArt:
    def test_a_choice_is_a_request_until_the_deck_line_names_it(self, tmp_path):
        js = tmp_path / "fns.js"
        js.write_text("let ARTSOPEN='';\n"
                      + _extract_consts(["artKey", "artTxt", "artOf", "artLine", "artNow", "artApplied", "artPending",
                                         "artDecks", "artLabel"]).replace("\nconst ", "\nvar ").replace("const ", "var ", 1)
                      + "\n" + _extract(["toggleArt", "artsHTML"]))
        h = tmp_path / "h.js"
        h.write_text(_HARNESS_ART)
        out = json.loads(subprocess.run([_NODE, str(h), str(js)], capture_output=True, text=True, check=True).stdout)
        assert out["decks"] == ["G"] and out["decks2"] == ["G", "T"]      # in the deck, or marked to go in
        assert "In use in Glarb" in out["before"] and out["before"].count("data-useart") == 1
        assert out["chosen"] == {"G": "KLR 84"} and out["pending"] == ["G"]
        assert 'data-pv="KLR 84" aria-pressed="true"' in out["after"] and "Keep this art" in out["after"]
        assert out["landed"] == [[], ["G"]] and out["cleared"] == {} and out["current"] == {}
        assert "uses (KLR) 999 now" in out["repeat"] and "In use in Glarb" in out["repeat"]
        assert 'data-pv="KLR 84"' not in out["repeat"] and 'data-pv="FCA 9"' in out["repeat"]
        assert out["readonly"] and out["snaps"][0] == "artwork (KLR) 84: Fatal Push"

    def test_the_choice_reaches_the_copied_text_and_the_message(self):
        assert "lines.push(`  art: ${art.join(\"; \")}`)" in SRC and 'add("Artwork"' in SRC


@pytest.mark.skipif(not _NODE, reason="node not installed (CI sets PYTEST_NO_SKIPS, so CI cannot skip)")
class TestScriptsParse:
    """Every inline script must PARSE. The function-level tests below extract single
    functions, so a duplicate `const` in the big click handler (2026-11-07) blanked the
    whole page with every one of them green."""

    def test_every_inline_script_parses(self, tmp_path):
        bodies = re.findall(r"<script>(.*?)</script>", SRC, re.S)
        assert bodies
        for i, body in enumerate(bodies):
            f = tmp_path / f"s{i}.js"
            f.write_text(body, encoding="utf-8")
            r = subprocess.run([_NODE, "--check", str(f)], capture_output=True, text=True)
            assert r.returncode == 0, r.stderr[-800:]


_HARNESS_HOLD = """
const fs = require('fs');
const els = {"#sheet": {scrollTop: 300, isConnected: true}, "#detail": {scrollTop: 120, isConnected: true}};
const win = {scrollTop: 900};
const frames = [], timers = [];
globalThis.document = {scrollingElement: win, documentElement: win, querySelector: s => els[s] || null};
globalThis.requestAnimationFrame = f => frames.push(f);
globalThis.setTimeout = f => timers.push(f);
eval(fs.readFileSync(process.argv[2], 'utf8'));
const seen = [];
// the re-render drops everything to the top, as WebKit does when the focused button is replaced
holdScroll(["window", "#sheet", "#nothing"], () => { win.scrollTop = 0; els["#sheet"].scrollTop = 0; els["#detail"].scrollTop = 0; });
seen.push([win.scrollTop, els["#sheet"].scrollTop, els["#detail"].scrollTop]);
// a late focus-scroll after the first restore: the next frame and the timer put it back again
els["#sheet"].scrollTop = 0; frames.forEach(f => f()); seen.push(els["#sheet"].scrollTop);
win.scrollTop = 0; timers.forEach(f => f()); seen.push(win.scrollTop);
console.log(JSON.stringify(seen));
"""


@pytest.mark.skipif(not _NODE, reason="node not installed (CI sets PYTEST_NO_SKIPS, so CI cannot skip)")
class TestPicksKeepTheScrollPosition:
    """A pick re-rendered the card sheet / detail pane, and the claude.ai runtime echoes each
    write back as a snapshot that re-renders the page; the reader was dropped back to the top
    (owner report 2026-11-09). holdScroll restores what it was asked to hold, and only that."""

    def test_hold_scroll_restores_now_next_frame_and_after_focus(self, tmp_path):
        js = tmp_path / "fns.js"
        js.write_text(_extract(["holdScroll"]))
        h = tmp_path / "h.js"
        h.write_text(_HARNESS_HOLD)
        out = json.loads(subprocess.run([_NODE, str(h), str(js)], capture_output=True,
                                        text=True, check=True).stdout)
        assert out == [[900, 300, 0], 300, 900]     # #detail was not asked for, so it stays at the top

    def test_every_refresh_path_holds_and_refocus_does_not_scroll(self):
        for call in ('function refreshView(id){ holdScroll(["window"]', 'function rerenderAfterPick(id){ holdScroll(["window"]',
                     'picks=next; holdScroll(["window"]', 'keep.push("#sheet","#sheetbody .cutlist")'):
            assert call in SRC, call
        assert "again.focus();" not in SRC, "refocus with {preventScroll:true}, or the browser scrolls to the button"
