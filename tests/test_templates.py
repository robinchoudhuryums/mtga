"""Markup-contract tests for the Flask editor's templates.

Scope note: these are NOT browser tests. Regression Scenarios 5-8 are deliberately
"a person at a browser" because rendering and perception can't be asserted from a file,
and check_all stays zero-dependency. What CAN be asserted from the file is the part that
regressed silently: whether a control is a control at all. A `<div>` with a click handler
and no role, no tabindex and no key handler is invisible to a keyboard and to assistive
tech, and nothing in this repo would have noticed — the collection editor's six colour
pips sat that way through six deferrals of the I-01 fix.

Stdlib `html.parser` only, so this runs in the existing pytest layer with no new
dependency. The behaviour behind these attributes (Enter/Space actually toggling, the
focus ring being visible, the grid re-filtering) was verified in a real browser when the
fix landed; this pins the contract that verification rested on.

Scope widened (broad-scan S2-01): the last class here also checks the GENERATED pages
(dashboard.html, gallery.html) and the generator that emits the dashboard's CSS. Pinning
only `templates/` is what let three undefined design tokens ship to the deployed page —
the four hand-written templates had zero, and the file could not see the other three."""
import html.parser
import os
import re

import pytest

TEMPLATES = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                         "templates")


def _read(name):
    with open(os.path.join(TEMPLATES, name), encoding="utf-8") as fh:
        return fh.read()


class _Collector(html.parser.HTMLParser):
    """Every start tag as (tag, attrs-dict)."""

    def __init__(self):
        super().__init__()
        self.tags = []

    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, dict(attrs)))

    handle_startendtag = handle_starttag


def _parse(name):
    p = _Collector()
    p.feed(_read(name))
    return p.tags


def _by_class(tags, cls):
    return [a for _, a in tags if cls in (a.get("class") or "").split()]


class TestColorPipsAreRealControls:
    """The I-01 fix. Before it, all six pips were bare `<div>`s: not focusable, not
    announced, and unreachable without a mouse."""

    def setup_method(self):
        self.tags = _parse("collection.html")
        self.pips = _by_class(self.tags, "pip")

    def test_all_six_pips_are_present(self):
        assert [p["data-c"] for p in self.pips] == ["W", "U", "B", "R", "G", "C"]

    def test_each_pip_is_focusable(self):
        """tabindex=0 is the whole difference between 'reachable by Tab' and 'mouse
        only' for a div."""
        for p in self.pips:
            assert p.get("tabindex") == "0", p.get("data-c")

    def test_each_pip_announces_a_role(self):
        """role="button" + aria-pressed mirrors build_dashboard.py's a11y() helper —
        the dashboard's colour chips are the same control, so the two must not drift
        into two different interaction contracts."""
        for p in self.pips:
            assert p.get("role") == "button", p.get("data-c")

    def test_each_pip_starts_unpressed(self):
        """The toggle state has to be exposed, not just painted: an assistive user has
        no access to the `.on` class or the opacity change that signals it visually."""
        for p in self.pips:
            assert p.get("aria-pressed") == "false", p.get("data-c")

    def test_each_pip_has_a_real_accessible_name(self):
        """A pip's visible text is one letter, and content wins over `title` in the
        accessible-name computation — so without aria-label a screen reader announces
        "W", not "White"."""
        want = ["White", "Blue", "Black", "Red", "Green", "Colorless"]
        assert [p.get("aria-label") for p in self.pips] == [f"Filter by {c}" for c in want]

    def test_the_group_is_named(self):
        grp = next(a for _, a in self.tags if a.get("id") == "pips")
        assert grp.get("role") == "group"
        assert grp.get("aria-label")


class TestPipKeyboardAndFocusWiring:
    """Attributes alone are a promise; these pin the code that keeps it."""

    def setup_method(self):
        self.src = _read("collection.html")

    def test_a_keydown_handler_exists(self):
        assert re.search(r"pipsEl\.addEventListener\('keydown'", self.src)

    def test_enter_and_space_both_activate(self):
        """Space is the one people forget — a real <button> responds to both."""
        block = self.src.split("addEventListener('keydown'")[1][:400]
        assert "'Enter'" in block
        assert "' '" in block or "'Spacebar'" in block

    def test_space_does_not_scroll_the_page(self):
        block = self.src.split("addEventListener('keydown'")[1][:400]
        assert "preventDefault" in block

    def test_the_key_path_routes_through_click(self):
        """Not a second copy of the toggle logic — two definitions of what a pip does
        is exactly how a keyboard path and a mouse path drift apart."""
        block = self.src.split("addEventListener('keydown'")[1][:400]
        assert "pip.click()" in block

    def test_aria_pressed_is_kept_in_sync_on_toggle(self):
        """A state attribute that is set once at render and never updated is worse than
        none: it actively reports the wrong state after the first click."""
        block = self.src.split("addEventListener('click'")[1][:500]
        assert "setAttribute('aria-pressed'" in block

    def test_there_is_a_visible_focus_ring(self):
        m = re.search(r"\.pip:focus-visible\s*\{([^}]*)\}", self.src)
        assert m, "no focus style for .pip"
        assert "outline" in m.group(1)

    def test_focus_uses_outline_not_border(self):
        """`.pip.on` marks the ACTIVE state with border-color, so reusing the border for
        focus would make focused and selected indistinguishable."""
        m = re.search(r"\.pip:focus-visible\s*\{([^}]*)\}", self.src)
        assert "border" not in m.group(1)

    def test_a_focused_pip_is_not_left_dimmed(self):
        """`.pip` sits at opacity .45; a focus ring around a dimmed circle reads as
        disabled."""
        m = re.search(r"\.pip:focus-visible\s*\{([^}]*)\}", self.src)
        assert "opacity: 1" in m.group(1)


class TestAnalysisTabsAreRealControls:
    """The same defect the pips had, one template over: four `<span class="tab">`s with a
    click handler on the container, so the whole analysis strip (Stats / Mana / Tribes /
    Suggestions) was mouse-only. Found by auditing the sibling templates after the pip
    fix — which is the argument for auditing siblings rather than the reported file."""

    def setup_method(self):
        self.src = _read("deck.html")

    def test_each_tab_is_focusable_and_role_bearing(self):
        m = re.search(r"KINDS\.map\(.*?\)\.join\('' *\)", self.src, re.S)
        assert m, "tab construction not found"
        for attr in ('role="tab"', 'tabindex="0"', 'aria-selected="false"'):
            assert attr in m.group(0), attr

    def test_the_strip_is_a_tablist(self):
        """`role="tab"` outside a tablist is invalid ARIA — the container role is what
        makes the individual roles mean anything."""
        assert 'role="tablist"' in self.src
        assert re.search(r'id="tabs"[^>]*aria-label=', self.src)

    def test_the_output_is_the_tab_panel(self):
        assert 'role="tabpanel"' in self.src

    def test_the_scrollable_output_is_reachable(self):
        """`pre.out` has overflow-x:auto; a scrollable region a keyboard can't focus
        can't be scrolled without a mouse."""
        m = re.search(r'id="out"[^>]*>', self.src)
        assert m and 'tabindex="0"' in m.group(0)

    def test_aria_selected_moves_with_the_active_tab(self):
        block = self.src.split("function showKind")[1][:700]
        assert "setAttribute('aria-selected'" in block

    def test_enter_and_space_activate_a_tab(self):
        block = self.src.split("tabs.addEventListener('keydown'")[1][:400]
        assert "'Enter'" in block
        assert "' '" in block or "'Spacebar'" in block
        assert "preventDefault" in block
        assert "t.click()" in block


class TestToastIsAnnounced:
    """The toast is the ONLY report that a save succeeded or failed. Without a live
    region it is a purely visual event: nothing announces it, so a screen-reader user
    gets no confirmation that their deck saved."""

    def test_every_toast_is_a_live_region(self):
        # collection.html joined at Batch E (S-4): its toast is the sole reporting
        # channel for FIVE actions, two destructive, and it announced nothing — the
        # pin covered deck.html only, a hole shaped exactly like the file it missed.
        for name in ("deck.html", "collection.html"):
            m = re.search(r'<div class="toast" id="toast"[^>]*>', _read(name))
            assert m, f"toast not found in {name}"
            assert 'role="status"' in m.group(0), name
            assert 'aria-live="polite"' in m.group(0), name

    def test_the_dashboard_toast_is_a_live_region(self):
        """BS11-45: the dashboard's toast reports every copy, sync and filter result and
        was visual-only for 1.7s. It is GENERATED, so it is pinned at its source — the
        pin above reads templates/ only and could not see it."""
        src = open(os.path.join(os.path.dirname(TEMPLATES), "scripts", "build_dashboard.py"),
                   encoding="utf-8").read()
        m = re.search(r'<div class="toast" id="toast"[^>]*>', src)
        assert m, "dashboard toast not found (or its attribute order changed)"
        assert 'role="status"' in m.group(0) and 'aria-live="polite"' in m.group(0)


class TestFocusIsVisibleWhereverHoverIs:
    """A control that styles :hover and nothing else gives a keyboard user a weaker
    signal than a mouse user for the same control."""

    def test_deck_editor_controls_have_a_focus_ring(self):
        src = _read("deck.html")
        m = re.search(r"([^{}]*):focus-visible[^{]*\{([^}]*)\}", src)
        assert m and "outline" in m.group(2)
        for sel in (".rm", ".tab", "a.tool", "button.tool"):
            assert f"{sel}:focus-visible" in src, sel

    def test_deck_list_controls_have_a_focus_ring(self):
        src = _read("decks.html")
        for sel in ("a.tool", ".deck"):
            assert f"{sel}:focus-visible" in src, sel


class TestLandmarks:
    """Without a <main>, "skip to content" and landmark navigation have nothing to aim
    at — the whole page is one undifferentiated region."""

    def test_each_page_has_a_main_landmark(self):
        # collection.html joined at Batch E (S-5): it was the only one of the three
        # with NO <main> — and the one this module's own docstring is about. A
        # landmark assertion written to exclude the failing page asserts nothing.
        for name in ("deck.html", "decks.html", "collection.html"):
            assert any(t == "main" for t, _ in _parse(name)), name


class TestNoControlSilentlyLosesItsName:
    """The editor's other controls were already accessible (real <button>/<input>
    elements, or labelled). Pin that, so a future markup edit can't quietly turn one
    back into an unnamed div the way the pips were."""

    def test_every_bare_input_has_a_label(self):
        for tag, a in _parse("collection.html"):
            if tag != "input" or a.get("type") == "hidden":
                continue
            assert a.get("aria-label") or a.get("id") in ("",), a

    def test_every_select_has_a_label(self):
        for tag, a in _parse("collection.html"):
            if tag == "select":
                assert a.get("aria-label"), a


class TestDashboardA11yRoleDiscipline:
    """BS2-16: a11y()'s unconditional role='button' default erased load-bearing
    semantics — the nine <h2> section headers left the heading tree (heading-jump
    navigation found nothing) and the sort <th>s lost columnheader, making the
    re-applied aria-sort invalid. The dashboard's markup is built at runtime by JS,
    so these pin the SOURCE: the role:null escape hatch must exist and the three
    semantic call sites must use it."""

    def _src(self):
        import os
        p = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                         "scripts", "build_dashboard.py")
        with open(p, encoding="utf-8") as fh:
            return fh.read()

    def test_a11y_honors_a_null_role(self):
        assert "if (o.role !== null) node.setAttribute('role'" in self._src()

    def test_section_headings_keep_their_heading_role(self):
        src = self._src()
        i = src.find("label:label + ' section'")
        assert i != -1 and "role:null" in src[i:i + 120]

    def test_sort_headers_keep_columnheader(self):
        src = self._src()
        i = src.find("label:'Sort by ' + c.label")
        assert i != -1 and "role:null" in src[i:i + 80]


class TestDashboardDelegatedControlsAreControls:
    """BS5-02 / BS5-03: two of the dashboard's most-used lookup surfaces were
    mouse-only. The roster-triage Deck cell is an `<a>` with NO href — not a link, not
    focusable — and the card finder's deck chips are bare `<span>`s; both had a click
    handler and nothing else, so neither was reachable by keyboard or announced by
    assistive tech. This is the third and fourth instance of the defect the collection
    pips (I-01) and the deck editor's analysis tabs (S-2) each had, and it survived those
    passes because they fixed `templates/` while these two are built by JS in
    build_dashboard.py, where the only pins were on named controls.

    The a11y() call for the triage anchor must sit in `onRowExtra`, not after the table is
    appended: sortableTable's internal redraw() rebuilds <tbody> on every sort click, so
    attributes applied once would be discarded by the first sort."""

    def _src(self):
        p = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                         "scripts", "build_dashboard.py")
        with open(p, encoding="utf-8") as fh:
            return fh.read()

    def test_triage_deck_link_is_made_a_control_on_every_redraw(self):
        src = self._src()
        i = src.find("host.appendChild(sortableTable('at'")
        assert i != -1, "the audit table's construction moved — re-point this pin"
        block = src[i:i + 400]
        assert "a11y(a," in block and "querySelector('a.goto')" in block, (
            "the triage table's Deck cell must go through a11y() inside onRowExtra, "
            "or it is an href-less <a>: unfocusable and unannounced (BS5-02)")

    def test_card_finder_chips_are_made_controls(self):
        src = self._src()
        i = src.find("querySelectorAll('.deckchip')")
        assert i != -1, "the card finder's chip wiring moved — re-point this pin"
        assert "a11y(ch," in src[i:i + 200], (
            "a .deckchip is a bare <span>; without a11y() it has no role, no tabindex "
            "and no Enter/Space handler (BS5-03)")


class TestCollectionRemoveButtonsAreNamed:
    """Batch E (S-10): every card's ✕ fell back to the shared title, so ~2k remove
    buttons announced identically ("Remove this printing") and nothing said WHICH
    card was about to be deleted until the confirm() fired. The button is built in
    a JS template literal, so the pin is on the source string."""

    def test_the_rm_button_names_its_card(self):
        src = _read("collection.html")
        assert 'aria-label="Remove ${esc(c.name)}' in src

    def test_the_add_toggle_exposes_its_state(self):
        src = _read("collection.html")
        m = re.search(r'<button id="addToggle"[^>]*>', src, re.S)
        assert m and 'aria-expanded' in m.group(0) and 'aria-controls="addPanel"' in m.group(0)


class TestDashboardTablists:
    """Batch E (S-2): the dashboard's two tab strips carried role="tab" with no
    tablist, no tabpanel, and no aria-controls — the exact invalid-ARIA shape this
    file pins the EDITOR against, on the side with no test. The markup is JS-built,
    so the pin is on the builder source (the test_check-style source pin the
    a11y-role tests below already use)."""

    def _src(self):
        p = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                         "scripts", "build_dashboard.py")
        with open(p, encoding="utf-8") as fh:
            return fh.read()

    def test_the_tablist_completer_exists_and_sets_the_container_roles(self):
        src = self._src()
        assert "function tablist(strip, panel, label, pid)" in src
        assert "setAttribute('role','tablist')" in src
        assert "setAttribute('role','tabpanel')" in src
        assert "aria-controls" in src

    def test_both_strips_are_completed(self):
        src = self._src()
        assert src.count("tablist(tabs,") >= 2, "deck-card and modal strips must both call tablist()"


# --- Batch F: one theme vocabulary, and no mode with gaps ---------------------
# The three editor pages are siblings of one app that had drifted into three
# incompatible status vocabularies (deck.html: --ok/--short/--missing;
# collection.html: none at all; decks.html: --ok/--warn/--bad) and no light mode,
# while Regression Scenario 5 exercises light mode and Scenario 7 walks a person
# straight from the light dashboard into these pages (broad-scan S-8).

_EDITOR_PAGES = ("collection.html", "deck.html", "decks.html")

# Tokens that are theme-INVARIANT on purpose, so the "light redefines everything"
# rule below must not demand them: the colour pips are card-identity swatches, and
# the scrim pair overlays card ART (dark in either theme, so its ink stays light).
_THEME_INVARIANT = {"--pip-ink", "--scrim", "--scrim-ink",
                    "--W", "--U", "--B", "--R", "--G", "--C"}


def _tokens(block):
    # Case-INSENSITIVE: the colour-pip tokens are uppercase (--W, --U, …), and a
    # lowercase-only class made them invisible to every assertion below — which
    # would also have left dead entries in _THEME_INVARIANT, the "registry that
    # looks considered while covering nothing" shape check_patterns gates against.
    return set(re.findall(r"(--[A-Za-z0-9-]+)\s*:", block))


def _root_and_light(src):
    """(dark tokens, light tokens) from the :root block and the light-mode block."""
    light_m = re.search(r"@media \(prefers-color-scheme: light\)\s*\{(.*?)\n  \}",
                        src, re.S)
    root_m = re.search(r":root \{(.*?)\}", src, re.S)
    assert root_m and light_m, "missing :root or light block"
    return _tokens(root_m.group(1)), _tokens(light_m.group(1))


class TestOneStatusVocabulary:
    def test_every_page_defines_the_shared_status_tokens(self):
        for name in _EDITOR_PAGES:
            defined, _ = _root_and_light(_read(name))
            for tok in ("--ok", "--warn", "--bad"):
                assert tok in defined, f"{name} is missing {tok}"

    def test_the_old_private_vocabulary_is_gone(self):
        """--short/--missing were deck.html's private names for --warn/--bad."""
        for name in _EDITOR_PAGES:
            src = _read(name)
            assert "var(--short)" not in src, name
            assert "var(--missing)" not in src, name


class TestNoThemeInheritsGaps:
    """'Does every declared mode supply a value for every token it consumes, or
    does one mode inherit gaps?' — the rubric question S-8 came from. A token
    defined only in the dark block silently keeps its dark value in light mode."""

    def test_light_redefines_every_theme_dependent_token(self):
        for name in _EDITOR_PAGES:
            dark, light = _root_and_light(_read(name))
            missing = (dark - light) - _THEME_INVARIANT
            assert not missing, f"{name}: light mode inherits {sorted(missing)}"

    def test_light_introduces_no_token_the_dark_root_lacks(self):
        for name in _EDITOR_PAGES:
            dark, light = _root_and_light(_read(name))
            assert not (light - dark), f"{name}: {sorted(light - dark)} only in light"

    def test_every_consumed_token_is_defined(self):
        """A var(--x) with no definition falls back to nothing — an invisible
        control, not a styled one."""
        for name in _EDITOR_PAGES:
            src = _read(name)
            dark, _ = _root_and_light(src)
            used = set(re.findall(r"var\((--[A-Za-z0-9-]+)\)", src))
            assert used <= dark, f"{name}: undefined {sorted(used - dark)}"


class TestPhoneBreakpoints:
    """S-3: templates/ had no breakpoints at all, so deck.html's card rows —
    52+140+64+56+96+24 plus five 8px gaps, all fixed but the name — needed 472px
    inside the 350px a 390px viewport leaves, and the BODY scrolled sideways."""

    def test_every_page_has_a_width_breakpoint(self):
        for name in _EDITOR_PAGES:
            assert re.search(r"@media \(max-width:\s*\d+px\)", _read(name)), name

    def test_the_deck_row_can_wrap_at_phone_width(self):
        src = _read("deck.html")
        bp = src[src.index("@media (max-width:"):]
        assert "flex-wrap:wrap" in bp.replace(" ", "")
        assert "flex:1 1 100%" in bp.replace("  ", " ") or "flex:1 1 100%" in bp


class TestBatch5InterfaceContracts:
    """Batch 5 (the interface-polish slice of broad-scan-3). Each of these is a contract a
    file CAN prove — an attribute present, an escape applied, a key handled — with the
    perceptual half left to Regression Scenarios 5-8, as this module's header explains."""

    def test_the_set_dropdown_escapes_the_free_text_set_code(self):
        """BS4-43: `Set Code` is free text that /api/add stores unvalidated, and this
        interpolation was the one site the BS2-17 escaping pass missed. A code containing
        a quote breaks out of value="..."."""
        src = _read("collection.html")
        assert 'value="${esc(s)}">${esc(s)}' in src
        assert 'value="${s}">${s}' not in src

    def test_the_save_button_exposes_its_disabled_state(self):
        """S-6: the not-allowed cursor and the click handler's early return are both
        invisible to a screen reader, which announced an ordinary actionable button that
        then silently did nothing."""
        tags = _parse("collection.html")
        save = [a for t, a in tags if a.get("id") == "save"]
        assert save and save[0].get("aria-disabled") == "true"

    def test_the_save_button_stays_focusable(self):
        """`aria-disabled`, NOT the `disabled` property: a control that drops out of the
        tab order as you fix the last edit moves focus out from under the user."""
        tags = _parse("collection.html")
        save = [a for t, a in tags if a.get("id") == "save"]
        assert "disabled" not in save[0]

    def test_the_disabled_state_is_kept_in_sync(self):
        """A state attribute set once at render and never updated is worse than none —
        the same rule this file already pins for `aria-pressed` on the colour pips."""
        src = _read("collection.html")
        assert src.count("setAttribute('aria-disabled'") >= 2

    def test_the_analysis_tab_strip_handles_arrow_keys(self):
        """S-1: the strip's own comment claimed it shares one interaction contract with
        the dashboard's `tablist()`, which installs ArrowLeft/ArrowRight — while this half
        had Enter/Space only, so the ← / → that Regression Scenario 7 asks for worked on
        one strip and silently did nothing on the other."""
        src = _read("deck.html")
        assert "ArrowRight" in src and "ArrowLeft" in src

    def test_arrow_navigation_routes_through_click(self):
        """One definition of what a tab does — the same reason Enter is routed that way."""
        src = _read("deck.html")
        i = src.find("ArrowRight")
        assert "n.focus(); n.click();" in src[i:i + 500]


# --------------------------------------------------------------------------- #
# Design-token completeness — the GENERATED pages too, not just templates/
# --------------------------------------------------------------------------- #
REPO_ROOT = os.path.dirname(TEMPLATES)

# Every page this project ships, plus the GENERATOR whose Python source carries the
# dashboard's CSS verbatim. Both halves matter and they fail at different times: the
# generator catches a bad token the moment it is typed, the committed artifact catches
# a page that was never rebuilt after the fix.
_TOKEN_TARGETS = [
    os.path.join(REPO_ROOT, "scripts", "build_dashboard.py"),
    os.path.join(REPO_ROOT, "dashboard.html"),
    os.path.join(REPO_ROOT, "gallery.html"),
    os.path.join(TEMPLATES, "collection.html"),
    os.path.join(TEMPLATES, "deck.html"),
    os.path.join(TEMPLATES, "decks.html"),
]

_TOKEN_USE = re.compile(r"var\((--[A-Za-z0-9-]+)")
_TOKEN_DEF = re.compile(r"(--[A-Za-z0-9-]+)\s*:")


def _undefined_tokens(path):
    """CSS custom properties a page READS but never DEFINES, anywhere in the file."""
    with open(path, encoding="utf-8") as fh:
        src = fh.read()
    return sorted(set(_TOKEN_USE.findall(src)) - set(_TOKEN_DEF.findall(src)))


class TestGeneratedPagesDefineEveryTokenTheyUse:
    """Broad-scan S2-01. The dashboard's "Log a match" panel read `var(--acc)`,
    `var(--dim)` and `var(--fg)`; the design system's names are `--accent`, `--ink2`
    and `--ink`, and no `:root` block in either theme defined the three it used.

    Nothing errored, because an undefined custom property is invalid at computed-value
    time rather than a parse error — so each of the three failed differently and
    silently. `.segbtn.on`'s `color-mix(in srgb, var(--acc) 18%, transparent)` was an
    invalid VALUE, so the whole `background` declaration was dropped and the SELECTED
    W/L/D button lost its fill; four `outline:2px solid var(--acc)` rules fell back to
    `currentColor` and, being more specific than the page's global `:focus-visible`,
    OVERRODE a working rule with a broken one.

    It reached the deployed page: `pages.yml` publishes on every push to main and its
    pre-publish check verifies byte size and the `#data` island, neither of which a
    token gap touches. `tests/test_templates.py` pinned `templates/` — where there are
    ZERO undefined tokens — and could not see the generated page at all.

    WHY THIS CHECK IS SAFE WHERE G-72's IS NOT. G-72 records that a static a11y gate was
    measured UNBUILDABLE: three designs, every flag false. That conclusion is about
    BEHAVIOUR ("is this node really a control"), which a file cannot answer. This asks a
    REFERENTIAL question — does the page define the variable it reads — and that has no
    legitimate negative form, so it cannot false-positive. Different question, different
    verdict; do not read G-72 as closing this one too."""

    @pytest.mark.parametrize("path", _TOKEN_TARGETS, ids=os.path.basename)
    def test_no_page_reads_a_token_it_never_defines(self, path):
        missing = _undefined_tokens(path)
        assert not missing, (
            f"{os.path.basename(path)} reads CSS custom propert(ies) that NOTHING in the "
            f"file defines: {', '.join(missing)}. An undefined var() is invalid at "
            f"computed-value time — it does not error, it silently drops the declaration "
            f"(or the whole value, inside color-mix()). Use the page's own tokens: "
            f"--accent / --accent-ink / --ink / --ink2 / --ink3 (broad-scan S2-01)."
        )

    def test_the_check_can_actually_fail(self, tmp_path):
        """A completeness check that cannot fail reads as coverage. Prove the comparison
        is real against the exact shape that shipped, so a future refactor of the regexes
        is caught here rather than by the next person looking at the page."""
        bad = tmp_path / "bad.html"
        bad.write_text(":root { --accent:#fff; }\n"
                       ".segbtn.on { background:color-mix(in srgb, var(--acc) 18%, transparent); }\n",
                       encoding="utf-8")
        assert _undefined_tokens(str(bad)) == ["--acc"]

    def test_it_does_not_flag_a_var_fallback_chain(self):
        """`var(--panel2, var(--panel))` reads TWO tokens and the regex must see both as
        uses, not treat the fallback as a definition — otherwise a real miss inside a
        fallback would pass."""
        assert _TOKEN_USE.findall("background:var(--panel2, var(--panel));") == \
            ["--panel2", "--panel"]


class TestDashboardInterfaceFixes:
    """Batch 6 of broad-scan #8. The dashboard's markup is built at runtime by JS, so
    these pin the SOURCE — the same approach `TestA11yRoleEscapeHatch` uses."""

    def _src(self):
        import os
        p = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                         "scripts", "build_dashboard.py")
        with open(p, encoding="utf-8") as fh:
            return fh.read()

    def test_global_shortcuts_do_not_fire_inside_a_select(self):
        """BS8-20: `isTyping` checked INPUT/TEXTAREA/contentEditable only, so typing `t`
        to reach "Team Avatar" in the 115-option Log-a-match picker toggled the theme."""
        src = self._src()
        i = src.find("function isTyping(e)")
        assert i != -1 and "'SELECT'" in src[i:i + 260]

    def test_the_section_collapse_control_is_a_real_button(self):
        """BS8 P-07: a focusable <h2> carrying aria-expanded announces as a heading with
        no state — the heading role does not support it. The button carries the state and
        aria-controls; the heading stays a heading (BS2-16) and stops being focusable."""
        src = self._src()
        i = src.find("label:label + ' section'")
        assert i != -1
        window = src[max(0, i - 700):i + 400]
        assert "createElement('button')" in window and "secbtn" in window
        assert "h.tabIndex = -1" in window
        assert "btn.setAttribute('aria-controls'" in window
        assert "native:true" in window, "a real button must not get the synthetic key handler"

    def test_a11y_skips_tabindex_and_keys_for_a_native_control(self):
        src = self._src()
        assert "if (!o.native) node.tabIndex = 0;" in src
        assert "if (!o.native) node.addEventListener('keydown'" in src

    def test_the_palette_options_live_in_a_listbox(self):
        """BS8 P-06: `role="option"` outside a listbox is invalid ARIA and the input's
        ↑↓ selection was announced to nobody."""
        src = self._src()
        assert "body.setAttribute('role', 'listbox')" in src
        assert "aria-activedescendant" in src and "'pitem-' + i" in src
        assert "inp.setAttribute('role', 'combobox')" in src

    def test_both_overlays_are_named(self):
        src = self._src()
        assert "m.setAttribute('aria-label', md ?" in src, "the deck modal announces its deck"
        i = src.find("const p = el('div','palette')")
        assert i != -1 and "aria-label', 'Jump to a deck or section'" in src[i:i + 400]

    def test_sync_stores_before_it_claims_success(self):
        """BS8 P-05: the toast preceded the write, so a storage-blocked browser reloaded
        onto the same stale snapshot behind "Synced live"."""
        src = self._src()
        i = src.find("sessionStorage.setItem('mtga-live'")
        assert i != -1
        window = src[i:i + 420]
        assert "catch(e){ syncing = false; toast('Live sync failed" in window
        assert window.find("return;") < window.find("Synced live")

    def test_the_first_paint_stamps_the_theme_before_the_body(self):
        """BS8 P-04: the light theme was applied by a script after a ~1.9 MB body, so a
        light-OS visit painted dark and flipped; with scripts blocked it stayed dark."""
        src = self._src()
        head = src[src.find("<title>MTGA Roster Dashboard</title>"):]
        assert "prefers-color-scheme: light" in head[:900]
        assert "document.documentElement.setAttribute('data-theme', t)" in head[:900]
        assert "color-scheme: dark light" in src

    def test_the_light_palette_has_a_no_script_fallback_built_from_one_definition(self):
        """The fallback is COPIED from the template's own `[data-theme="light"]` blocks at
        build time — a second hand-kept palette is the drift shape G-72 records."""
        import importlib.util
        import os
        p = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                         "scripts", "build_dashboard.py")
        spec = importlib.util.spec_from_file_location("bd_probe", p)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        out = mod._with_light_scheme_fallback(mod.TEMPLATE)
        blocks = mod._LIGHT_BLOCK_RE.findall(mod.TEMPLATE)
        assert len(blocks) >= 2, "the light palette lives in multi-line token blocks"
        assert out.count("@media (prefers-color-scheme: light)") == len(blocks), (
            "every light token block needs a no-script twin")
        assert ':root:not([data-theme="dark"])' in out
        assert "--bg:#eef0f4" in out.split("@media (prefers-color-scheme: light)")[1]
        # The one-line `color-scheme` rule is deliberately NOT duplicated: the media
        # query cannot set it for a user who has explicitly chosen dark.
        assert "color-scheme: light" not in out.split("@media (prefers-color-scheme: light)")[1][:200]


class TestDeckEditorUnloadGuard:
    """BS8 P-08: a dirty deck edit was lost silently on "← Decks", a reload or a closed
    tab — while the analysis panel's note beside that link says "Save to refresh"."""

    def _src(self):
        import os
        p = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                         "templates", "deck.html")
        with open(p, encoding="utf-8") as fh:
            return fh.read()

    def test_the_guard_exists_and_a_successful_save_bypasses_it(self):
        src = self._src()
        assert "addEventListener('beforeunload'" in src
        assert "bypassUnloadGuard" in src
        i = src.find("if (d.ok) {")
        assert i != -1 and "bypassUnloadGuard = true" in src[i:i + 200]


class TestDashboardSurfacesTheDeckFileProse:
    """The deck modal showed a 140-char label ending in "…" and no flex block at all, so
    a reader took the "…" for a CSS clamp and the flex block for something the page chose
    not to show. Both were facts about the PAYLOAD: `_deck_identity` truncates at build
    time (83 of 109 decks with an `#: archetype:`; p50 981 chars, max 5240 — about 11%
    visible), and `flex` was never emitted at all (84 decks, 935 entries).

    The format shelf is the same class one field over: `#: format:` is free text and the
    roster writes it two ways, so `standard` matched no `FMT_ORDER` entry and four decks
    got a shelf of their own — G-08's rule (read a format through the canonical helper,
    never the raw string) applied to the one surface that still read it raw."""

    def _mod(self):
        import importlib.util
        import os
        p = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                         "scripts", "build_dashboard.py")
        spec = importlib.util.spec_from_file_location("bd_prose_probe", p)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod

    def test_one_format_spelling_makes_one_shelf(self):
        bd = self._mod()
        assert bd._display_format("standard") == bd._display_format("Standard") == "Standard"
        assert bd._display_format("historic-brawl") == bd._display_format("Brawl") == "Brawl"
        # …and the label the shelf sorts on must be one FMT_ORDER knows.
        src = open(bd.__file__, encoding="utf-8").read()
        order = src[src.find("const FMT_ORDER"):].split("]")[0]
        for raw in ("standard", "Brawl", "standard brawl", "alchemy"):
            assert "'%s'" % bd._display_format(raw) in order, raw
        assert bd._display_format("") == "", "an empty header still falls through to Unspecified"

    def test_a_flex_block_reaches_the_payload(self, tmp_path):
        bd = self._mod()
        p = tmp_path / "d.txt"
        p.write_text("#: name: T\n#~ -Stroke of Midnight | +Painful Quandary | slower, bigger\n"
                     "#~ note: a bare note carries no swap\n"
                     "1 Swamp (MSH) 291\n", encoding="utf-8")
        got = bd._flex_entries(str(p))
        assert {"in": "Painful Quandary", "out": "Stroke of Midnight",
                "note": "slower, bigger"} in got
        assert len(got) == 2, got

    def test_a_deck_with_no_flex_block_yields_an_empty_list(self, tmp_path):
        bd = self._mod()
        p = tmp_path / "d.txt"
        p.write_text("#: name: T\n1 Swamp (MSH) 291\n", encoding="utf-8")
        assert bd._flex_entries(str(p)) == []
        assert bd._flex_entries(str(tmp_path / "nope.txt")) == [], (
            "an unreadable file must degrade to no flex, never take the build down")

    def test_the_build_log_is_paragraphed_on_its_own_shouted_leads(self, tmp_path):
        """`parse_deck_file` joins `#: notes:` into ONE string with no newlines (deck 50 is
        16,540 chars), so the only paragraphing the prose has is the shouted lead-ins the
        roster writes it with. Split in PYTHON so the page ships an array and no second
        copy of this regex exists to drift from the first."""
        bd = self._mod()
        txt = ("Drafted from the survey, and it held up. WHY THERE IS NO TRIBE — green's "
               "payoffs are scattered. MV 5 is the cap, so nothing above it. "
               "MULTIPLES OVER SINGLETONS on the load-bearing cards.")
        got = bd._notes_paragraphs({"notes": txt})
        assert len(got) == 3, got
        assert got[0].startswith("Drafted") and got[0].endswith("held up.")
        assert got[1].startswith("WHY THERE IS NO TRIBE")
        assert "MV 5 is the cap" in got[1], (
            "a LONE acronym mid-prose is not a section lead — a lead needs two shouted "
            "tokens, or every 'MV 5' and 'WIP.' would start a paragraph")
        assert got[2].startswith("MULTIPLES OVER SINGLETONS")

    def test_a_deck_with_no_build_log_yields_no_paragraphs(self):
        bd = self._mod()
        assert bd._notes_paragraphs({}) == []
        assert bd._notes_paragraphs({"notes": "   "}) == []

    def test_the_synopsis_is_the_prose_and_the_label_is_the_label(self, tmp_path):
        """Both fields are kept deliberately: the deck CARD wants a one-line label, the
        MODAL wants the prose. Pinning them apart is what stops a future tidy-up from
        collapsing the two back into the truncated one."""
        import sys
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(
            os.path.abspath(__file__))), "scripts"))
        import deck as deckmod
        bd = self._mod()
        prose = "A long synopsis. " * 40
        p = tmp_path / "d.txt"
        p.write_text("#: name: T\n#: archetype: %s\n1 Swamp (MSH) 291\n" % prose,
                     encoding="utf-8")
        meta, _cards = deckmod.parse_deck_file(str(p))
        label = deckmod._deck_identity(meta, width=140)
        synopsis = (meta.get("archetype") or "").strip()
        assert label.endswith("…") and len(label) <= 140
        assert len(synopsis) > len(label) and not synopsis.endswith("…")
        src = open(bd.__file__, encoding="utf-8").read()
        i = src.find("decks.append({")
        assert i != -1
        window = src[i:i + 2200]
        assert '"synopsis"' in window and '"flex"' in window and '"notes"' in window, (
            "the modal reads d.synopsis / d.flex / d.notes — dropping any restores the "
            "'…' or an empty tab")


class TestGallerySynergyChipsFilterOnTheTag:
    """BS11-54 / BS11-41: the gallery's synergy chips put the bare word in the free-text
    box, which substring-matched name/type/text too ("mana" 233 → 590 cards), and its
    tags came from the stale LIBRARY store rather than the pool the models read."""

    def _matches_js(self):
        import sys
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(
            os.path.abspath(__file__))), "scripts"))
        import build_gallery
        src = open(build_gallery.__file__, encoding="utf-8").read()
        i = src.index("function matches(c) {")
        depth, start = 0, src.index("{", i)
        for k in range(start, len(src)):
            depth += {"{": 1, "}": -1}.get(src[k], 0)
            if depth == 0:
                return src[i:k + 1]
        raise AssertionError("unbalanced braces in matches()")

    def test_a_tag_search_matches_the_tag_token_only(self, tmp_path):
        import json
        import shutil
        import subprocess
        node = shutil.which("node")
        if not node:
            pytest.skip("node not installed (CI sets PYTEST_NO_SKIPS, which fails on this)")
        cards = [{"name": "A", "type": "Land", "text": "", "synergies": "mana; ramp"},
                 {"name": "B", "type": "Instant", "text": "mana value 3", "synergies": "burn"},
                 {"name": "C", "type": "Creature", "text": "", "synergies": "manaflow"}]
        harness = ("const q = {value: process.argv[2]}; const setSel = {value: ''};"
                   "const activeColors = new Set();\n" + self._matches_js() +
                   "\nconst CARDS = " + json.dumps(cards) + ";"
                   "\nconsole.log(JSON.stringify(CARDS.filter(matches).map(c => c.name)));")
        (tmp_path / "h.js").write_text(harness, encoding="utf-8")
        run = lambda term: json.loads(subprocess.run(
            [node, str(tmp_path / "h.js"), term], capture_output=True, text=True,
            timeout=60).stdout)
        assert run("tag:mana") == ["A"]               # not B (text) nor C (prefix)
        assert run("mana") == ["A", "B", "C"]          # free text is still free text

    def test_build_cards_prefers_the_pools_tags(self):
        import sys
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(
            os.path.abspath(__file__))), "scripts"))
        import build_gallery
        rows = [{"Card Name": "Crumb", "Synergies": "food; sacrifice"},
                {"Card Name": "Blank", "Synergies": "lifegain"}]
        cards = build_gallery.build_cards(rows, {}, {"crumb": "food"})
        assert [c["synergies"] for c in cards] == ["food", "lifegain"]


class TestScan11Batch8Dashboard:
    """BS11-45…52 — dashboard feedback, keyboard and colour fixes, pinned at the source
    (the page is GENERATED, so the template-file pins above cannot see it)."""

    def _src(self):
        p = os.path.join(os.path.dirname(TEMPLATES), "scripts", "build_dashboard.py")
        with open(p, encoding="utf-8") as fh:
            return fh.read()

    def test_a11y_keys_only_fire_for_the_node_itself(self):
        """BS11-47: Enter on the ↗ link inside a leverage card toggled the card."""
        src = self._src()
        i = src.find("if (!o.native) node.addEventListener('keydown'")
        assert "if (e.target !== node) return;" in src[i:i + 400]

    def test_the_variant_row_button_is_native(self):
        src = self._src()
        assert "role:null, native:true});" in src[src.find("const row = el('button','vrow'"):][:900]

    def test_show_all_is_a_button_with_expanded_state(self):
        """BS11-53: the toggle was a focusable <td> with no role and no state."""
        src = self._src()
        j = src.find("const tr = el('tr','morerow')")
        assert j != -1 and "b.setAttribute('aria-expanded'" in src[j:j + 700]
        assert "a11y(el('td'), {role:null})" not in src

    def test_copy_fallback_honours_execCommands_return(self):
        """BS11-46: `false` from execCommand was toasted as a successful copy."""
        src = self._src()
        i = src.find("function fallbackCopy(")
        body = src[i:i + 700]
        assert "ok = document.execCommand('copy')" in body and "if (ok) done();" in body

    def test_js_painted_colours_use_the_theme_tokens(self):
        """BS11-52: hex constants bypassed the light-theme `--W…--Cc` overrides."""
        src = self._src()
        m = re.search(r"const COLBG = \{[^}]*\}", src)
        assert m and "#" not in m.group(0) and "var(--W)" in m.group(0)

    def test_the_curves_keep_an_mv0_bucket(self):
        """BS11-51 / P-10: `Math.max(1, mv)` folded MV 0 into the 1 bar."""
        src = self._src()
        assert "Math.min(6, Math.max(1, mv))" not in src
        assert "function curveBuckets(" in src

    def test_curve_buckets_split_mv0_only_when_present(self, tmp_path):
        import json as _json
        import shutil
        import subprocess
        node = shutil.which("node")
        if not node:
            pytest.skip("node not installed (CI sets PYTEST_NO_SKIPS, which fails on this)")
        src = self._src()
        i = src.find("function curveBuckets(")
        j = src.find("\nfunction miniCurve(", i)
        fn = src[i:j]
        h = tmp_path / "c.js"
        h.write_text(fn + "\nconsole.log(JSON.stringify([curveBuckets([{'0':2,'1':3,'7':1}]),"
                     " curveBuckets([{'1':3,'6':1,'7':1}])]));", encoding="utf-8")
        out = _json.loads(subprocess.run([node, str(h)], capture_output=True, text=True,
                                         timeout=60).stdout)
        assert out[0] == {"b": [2, 3, 0, 0, 0, 0, 1], "labels": ["0", "1", "2", "3", "4", "5", "6+"]}
        assert out[1] == {"b": [3, 0, 0, 0, 0, 2], "labels": ["1", "2", "3", "4", "5", "6+"]}

    def test_a_failed_roster_panel_says_so(self):
        """BS11-49: a failed rotation read "rebuild the pool"; a failed wishlist vanished."""
        src = self._src()
        assert "if (R.error){" in src and "if (D.wishlist_error){" in src
        assert '"wishlist_error": wishlist_error,' in src

    def test_pages_annotates_build_warnings(self):
        """BS11-50: a sub-majority WARN lived only in a log nobody opens on a green deploy."""
        p = os.path.join(os.path.dirname(TEMPLATES), ".github", "workflows", "pages.yml")
        wf = open(p, encoding="utf-8").read()
        assert "::warning title=Dashboard build::" in wf
        assert "exit $rc" in wf and 'blob.count("[analysis error")' in wf
