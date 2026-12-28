"""Unit tests for the Arena match-log parser.

Pinned against a REAL log sample rather than a shape invented to match the regex — the
lesson from this project's dead-pattern bugs, where every pattern passed a test written by
its own author and only real card text disproved it. The fixture below is the structure
Arena actually emitted for one completed match, with the identifying fields replaced.

The load-bearing fact these tests exist to protect: the JSON carries the result and both
seats but NOT which seat is yours. That is only in the `Match to <userId>:` header prefix.
If the parser ever "recovers" from a missing header by guessing, every result becomes a
coin flip and the record silently becomes noise — so the skip-and-warn path is tested as
carefully as the happy one."""
import json

import pytest

import parse_matches as pm

ME = "AAAABBBBCCCCDDDDEEEEFFFFGG"
OPP = "ZZZZYYYYXXXXWWWWVVVVUUUUTT"


def _event(match_id="m-1", my_team=2, winner=1, games=((1,),), timestamp="1785197326489",
           my_course="Avatar_Basic_BlackPanther_MSH", opp_course="Avatar_Basic_Slimefoot_DMU",
           reason="MatchCompletedReasonType_Success", ended_by="ResultReason_Game"):
    """One finalMatchResult line, in Arena's real nesting.

    `reason` and `ended_by` are DIFFERENT fields and the distinction is the point:
    `reason` is `matchCompletedReason` (Success for every completed match, hence the
    column that carried no information), `ended_by` is the match-scope result's own
    reason (Game vs Concede, the half that varies)."""
    results = [{"scope": "MatchScope_Game", "result": "ResultType_WinLoss",
                "winningTeamId": g[0], "reason": ended_by} for g in games]
    results.append({"scope": "MatchScope_Match", "result": "ResultType_WinLoss",
                    "winningTeamId": winner, "reason": ended_by})
    payload = {
        "transactionId": "t-1", "requestId": 332, "timestamp": timestamp,
        "matchGameRoomStateChangedEvent": {"gameRoomInfo": {
            "gameRoomConfig": {
                "reservedPlayers": [
                    {"userId": OPP, "playerName": "SomeOpponent", "systemSeatId": 1,
                     "teamId": 3 - my_team, "courseId": opp_course,
                     "platformId": "AndroidPhone", "eventId": "Play"},
                    {"userId": ME, "playerName": "SomePlayer", "systemSeatId": 2,
                     "teamId": my_team, "courseId": my_course,
                     "platformId": "SteamMac", "eventId": "Play"},
                ],
                "matchId": match_id,
            },
            "stateType": "MatchGameRoomStateType_MatchCompleted",
            "finalMatchResult": {
                "matchId": match_id, "matchCompletedReason": reason,
                "resultList": results,
            },
        }},
    }
    return json.dumps(payload)


def _header(date="7/27/2026", time="7:08:46 PM", user=ME):
    return (f"[UnityCrossThreadLogger]{date} {time}: Match to {user}: "
            f"MatchGameRoomStateChangedEvent")


def _setdeck(name="07 Earth’s Mightiest", guid="e3a6c595-914d-4809-bd6d-630b3758ca89",
             when="2026-08-07T07:33:23.850462-05:00", event="Play", cut=600):
    """One EventSetDeckV3 line in Arena's real nesting — JSON inside a JSON string, with
    the timestamp attributes double-encoded on top of that.

    Built by SERIALIZING the structure rather than by typing the escaped text, so the
    escaping is Arena's rather than the test author's, and truncated at 600 chars because
    that is what the documented `cut -c1-600` extraction produces — neither `json.loads`
    survives it, which is exactly the case the regex path exists for."""
    inner = {
        "EventName": event,
        "Summary": {
            "DeckId": guid, "Mana": "", "Name": name,
            "Attributes": [
                {"name": "Version", "value": "11"},
                {"name": "TileID", "value": "104895"},
                {"name": "LastPlayed", "value": json.dumps(when)},
                {"name": "LastUpdated",
                 "value": json.dumps("2026-07-21T08:41:23.805305-05:00")},
                {"name": "IsFavorite", "value": "false"},
                {"name": "Format", "value": "Standard"},
            ],
            "Description": None,
        },
    }
    def _j(obj):
        # Arena emits compact, non-ASCII-escaped JSON: no spaces after `:` or `,`, and a
        # curly apostrophe stays a curly apostrophe. Both matter — the extraction regexes
        # read the raw line, so a prettified fixture would be testing a shape the client
        # never writes.
        return json.dumps(obj, separators=(",", ":"), ensure_ascii=False)

    line = ("[UnityCrossThreadLogger]==> EventSetDeckV3 "
            + _j({"id": "634cfd01-d7f2-4012-8355-411362deb142", "request": _j(inner)}))
    return line[:cut] if cut else line


def _log(*events, header=True):
    lines = []
    for e in events:
        if header:
            lines.append(_header())
        lines.append(e)
    return "\n".join(lines)


class TestTheRealSample:
    """The exact shape the user's log produced: seat 2, match won by team 1 -> LOSS."""

    def test_a_loss_is_derived_from_the_seat_not_guessed(self):
        rows, warns = pm.parse_log(_log(_event(my_team=2, winner=1)))
        assert warns == []
        assert len(rows) == 1
        assert rows[0]["Result"] == "L"

    def test_the_mirror_case_is_a_win(self):
        """Proves the derivation reads the seat rather than hardcoding an outcome."""
        rows, _ = pm.parse_log(_log(_event(my_team=1, winner=1)))
        assert rows[0]["Result"] == "W"

    def test_it_records_both_avatars_and_the_reason(self):
        rows, _ = pm.parse_log(_log(_event()))
        r = rows[0]
        # `courseId` is the AVATAR cosmetic, not a deck — the columns say so.
        assert r["My Avatar"] == "Avatar_Basic_BlackPanther_MSH"
        assert r["Opponent Avatar"] == "Avatar_Basic_Slimefoot_DMU"
        assert r["Reason"] == "Success"        # the enum prefix is stripped
        assert r["Event"] == "Play"

    def test_ended_by_separates_a_concede_from_a_played_out_game(self):
        """The half of the reason data that VARIES. `matchCompletedReason` is Success for
        every completed match — all 15 rows of the first real record read `Success`, i.e.
        the stored column carried zero bits, while this one distinguished 2 of 3."""
        played, _ = pm.parse_log(_log(_event(match_id="m-a")))
        scooped, _ = pm.parse_log(_log(_event(match_id="m-b",
                                              ended_by="ResultReason_Concede")))
        assert played[0]["Ended By"] == "Game"
        assert scooped[0]["Ended By"] == "Concede"
        # Both still complete normally, so the OLD column cannot tell them apart.
        assert played[0]["Reason"] == scooped[0]["Reason"] == "Success"

    def test_a_missing_result_reason_is_blank_not_guessed(self):
        raw = json.loads(_event())
        fin = (raw["matchGameRoomStateChangedEvent"]["gameRoomInfo"]["finalMatchResult"])
        for r in fin["resultList"]:
            r.pop("reason", None)
        rows, _ = pm.parse_log(_log(json.dumps(raw)))
        assert rows[0]["Ended By"] == ""

    def test_the_result_evidence_is_carried_but_never_written(self):
        """G-52 — the dry run prints the two integers the W/L verdict came from. They ride
        on the row as underscore keys; `write_matches` emits only HEADER, so they must not
        reach the CSV (and must not appear as columns)."""
        rows, _ = pm.parse_log(_log(_event(my_team=2, winner=1)))
        assert (rows[0]["_my_team"], rows[0]["_win_team"]) == (2, 1)
        assert "my team 2" in pm._result_evidence(rows[0])
        assert "winner 1" in pm._result_evidence(rows[0])
        assert not [k for k in pm.HEADER if k.startswith("_")]

    def test_the_evidence_names_a_draw_rather_than_printing_team_zero(self):
        rows, _ = pm.parse_log(_log(_event(winner=0)))
        assert rows[0]["Result"] == "D"
        assert "winner none" in pm._result_evidence(rows[0])

    def test_evidence_is_empty_for_a_row_that_came_back_from_csv(self):
        """`report` runs over rows loaded from disk, which never carry the fields."""
        assert pm._result_evidence({"Date": "2026-08-14", "Result": "W"}) == ""

    def test_a_seat_with_no_team_prints_a_question_mark_not_nothing(self):
        """The distinction the presence check buys. A parsed row whose seat carries no
        `teamId` still derives a W/L — and that is the LEAST trustworthy verdict there is,
        so it must not fall into the same silent-empty branch as a CSV row."""
        assert pm._result_evidence({"_my_team": None, "_win_team": 1}) == \
            "[my team ? · winner 1]"

    def test_game_scores_are_counted_per_team(self):
        rows, _ = pm.parse_log(_log(_event(my_team=2, winner=2, games=((2,), (1,), (2,)))))
        assert (rows[0]["Games Won"], rows[0]["Games Lost"]) == (2, 1)


class TestDeckSelection:
    """`courseId` on a seat is the AVATAR cosmetic, not a deck — nine matches were
    recorded against it before anyone read the values. The deck actually played is in
    EventSetDeckV3, which Arena writes seconds before the match starts."""

    def test_it_reads_name_guid_and_time_from_a_truncated_line(self):
        name, guid, when = pm.parse_deck_selection(_setdeck())
        assert name == "07 Earth’s Mightiest"
        assert guid == "e3a6c595-914d-4809-bd6d-630b3758ca89"
        assert (when.year, when.month, when.day, when.hour) == (2026, 8, 7, 7)

    def test_the_double_encoded_timestamp_survives_the_offset(self):
        """`LastPlayed` is a JSON string inside a JSON string inside a JSON string, and
        carries a -05:00 offset the match headers do not. Both end up on one clock."""
        _, _, when = pm.parse_deck_selection(
            _setdeck(when="2026-08-09T18:15:50.315752-05:00"))
        assert when == __import__("datetime").datetime(2026, 8, 9, 18, 15, 50, 315752)

    def test_the_neighbouring_lastupdated_is_not_mistaken_for_it(self):
        _, _, when = pm.parse_deck_selection(_setdeck())
        assert when.month == 8            # LastUpdated in the fixture is 2026-07-21

    def test_the_response_line_carries_the_marker_and_no_payload(self):
        assert pm.parse_deck_selection(
            "<== EventSetDeckV3(634cfd01-d7f2-4012-8355-411362deb142)") is None

    def test_an_unrelated_line_is_not_a_selection(self):
        assert pm.parse_deck_selection(_header()) is None
        assert pm.parse_deck_selection(_event()) is None
        assert pm.parse_deck_selection("") is None
        assert pm.parse_deck_selection(None) is None

    def test_the_event_name_key_is_not_read_as_the_deck_name(self):
        """`"EventName":"Play"` ends in `Name":"Play"`; only a quote-anchored `"Name":"`
        may match, or every deck would be called Play."""
        assert pm.parse_deck_selection(_setdeck(event="Ladder"))[0] == "07 Earth’s Mightiest"


class TestAttribution:
    """The join that makes the record useful: which deck was each match played with."""

    def _session(self):
        """The real 8/7 session: two matches on deck 07, then two on deck 19."""
        return "\n".join([
            _setdeck(name="07 Earth’s Mightiest", guid="g7",
                     when="2026-08-07T07:33:23.850462-05:00"),
            _header(date="8/7/2026", time="7:33:25 AM"),
            _header(date="8/7/2026", time="7:39:28 AM"), _event(match_id="m-a"),
            _setdeck(name="19 Bird Brain- Bant", guid="g19",
                     when="2026-08-07T07:46:08.103602-05:00"),
            _header(date="8/7/2026", time="7:46:15 AM"),
            _header(date="8/7/2026", time="7:46:35 AM"), _event(match_id="m-b"),
        ])

    def test_each_match_gets_the_deck_selected_before_it(self):
        rows, warns = pm.parse_log(self._session())
        assert warns == []
        assert [(r["Match ID"], r["Arena Deck"]) for r in rows] == [
            ("m-a", "07 Earth’s Mightiest"), ("m-b", "19 Bird Brain- Bant")]
        assert [r["Arena Deck ID"] for r in rows] == ["g7", "g19"]

    def test_two_separate_greps_concatenated_still_attribute_by_TIME(self):
        """The realistic mis-ordering, and the one that produced this feature: the user
        runs the match grep and the EventSetDeckV3 grep as SEPARATE commands and pastes
        both, so every selection lands in one block and every match in another. A log-ORDER
        walk then hands the single last selection to every match — one deck for the whole
        session, which reads as data. The timestamps still separate them."""
        lines = self._session().splitlines()
        sels = [ln for ln in lines if "EventSetDeckV3" in ln]
        rest = [ln for ln in lines if "EventSetDeckV3" not in ln]
        rows, _ = pm.parse_log("\n".join(sels + rest))
        assert {r["Match ID"]: r["Arena Deck"] for r in rows} == {
            "m-a": "07 Earth’s Mightiest", "m-b": "19 Bird Brain- Bant"}

    def test_a_match_before_every_selection_stays_blank(self):
        """The 7/27 row in the real record: the log holding its selection had rotated.
        Blank is the only safe answer — borrowing a LATER session's deck would invent a
        record that reads exactly like data."""
        log = "\n".join([_header(date="7/27/2026", time="7:08:46 PM"), _event(),
                         _setdeck(when="2026-08-07T07:33:23.850462-05:00")])
        rows, warns = pm.parse_log(log)
        assert rows[0]["Arena Deck"] == "" and rows[0]["Arena Deck ID"] == ""
        assert warns == []

    def test_a_selection_past_the_gap_bound_is_refused_and_reported(self):
        """A rotated log leaves an ancient selection as the nearest one. Arena re-submits
        the deck on every event join — the whole real sample sits 2–20 SECONDS before its
        match — so anything hours old is not a deck choice."""
        log = "\n".join([_setdeck(when="2026-08-01T09:00:00.000000-05:00"),
                         _header(date="8/7/2026", time="7:33:25 AM"),
                         _header(date="8/7/2026", time="7:39:28 AM"), _event()])
        rows, warns = pm.parse_log(log)
        assert rows[0]["Arena Deck"] == ""
        assert any("rotated log" in w for w in warns)

    def test_a_paste_with_no_timestamps_falls_back_to_log_order(self):
        log = "\n".join([_setdeck(when="not-a-timestamp"), _header(date="", time=""),
                         _event()])
        rows, _ = pm.parse_log(log, me=ME)
        assert rows[0]["Arena Deck"] == "07 Earth’s Mightiest"

    def test_the_avatar_is_never_used_as_the_deck(self):
        """The whole point of the rewrite. Both seats' cosmetics are recorded, and
        neither may leak into a deck field."""
        rows, _ = pm.parse_log(self._session())
        for r in rows:
            assert "Avatar_" not in r["Arena Deck"]
            assert "Avatar_" not in r["Arena Deck ID"]
            assert "Avatar_" not in r["Deck"]


class TestIdentityIsNeverStored:
    """A design promise, not an implementation detail: neither field is needed to compute
    a win rate, and a match log is not a place to accumulate identity."""

    def test_no_userid_or_playername_reaches_a_row(self):
        rows, _ = pm.parse_log(_log(_event()))
        blob = json.dumps(rows[0])
        assert ME not in blob and OPP not in blob
        assert "SomePlayer" not in blob and "SomeOpponent" not in blob

    def test_the_csv_header_has_no_identity_column(self):
        for col in pm.HEADER:
            assert "user" not in col.lower() and "player" not in col.lower()


class TestTheHeaderIsLoadBearing:
    """Without it, which seat is yours is unknowable — so the parser must SKIP, never
    guess. A 50%-accurate record is worse than an empty one: it looks like data."""

    def test_json_alone_is_skipped_with_an_actionable_warning(self):
        rows, warns = pm.parse_log(_event())
        assert rows == []
        assert len(warns) == 1
        assert "--me" in warns[0]

    def test_the_me_override_recovers_it(self):
        rows, warns = pm.parse_log(_event(), me=ME)
        assert warns == [] and len(rows) == 1

    def test_a_seat_that_matches_nobody_is_skipped(self):
        rows, warns = pm.parse_log(_event(), me="NOTAPLAYERINTHISMATCH")
        assert rows == []
        assert "no seat matches" in warns[0]


class TestDates:
    def test_the_local_header_date_wins_over_the_utc_epoch(self):
        """The sample's own discrepancy: the header said 7/27, the epoch resolves to
        7/28. An evening session must not file under the next day."""
        assert pm._utc_date("1785197326489") == "2026-07-28"
        rows, _ = pm.parse_log(_log(_event(timestamp="1785197326489")))
        assert rows[0]["Date"] == "2026-07-27"

    def test_the_epoch_is_the_fallback_when_no_header_date_exists(self):
        """Occasionally a day off still beats blank — a blank sorts to the top of
        matches.csv and can't be scoped in time."""
        rows, _ = pm.parse_log(_event(timestamp="1785197326489"), me=ME)
        assert rows[0]["Date"] == "2026-07-28"

    def test_a_junk_timestamp_yields_a_blank_not_a_crash(self):
        for bad in ("", None, "not-a-number", "0", "-5"):
            assert pm._utc_date(bad) == ""
        rows, _ = pm.parse_log(_event(timestamp="banana"), me=ME)
        assert rows[0]["Date"] == ""

    def test_single_digit_month_and_day_are_zero_padded(self):
        line = _header(date="1/2/2026")
        assert pm._local_date(line) == "2026-01-02"

    def test_a_line_with_no_timestamp_reads_blank(self):
        assert pm._local_date("Match to SOMEONE: MatchGameRoomStateChangedEvent") == ""
        assert pm._local_date(None) == ""


class TestMalformedInput:
    """A log paste is hand-extracted, so truncation is the expected failure — it must
    warn, not raise."""

    def test_truncated_json_warns_and_continues(self):
        good = _event(match_id="m-good")
        bad = _event(match_id="m-bad")[:120]
        rows, warns = pm.parse_log(_log(bad, good))
        assert [r["Match ID"] for r in rows] == ["m-good"]
        assert any("TRUNCATED" in w for w in warns)

    def test_a_cut_before_the_result_marker_is_still_reported(self):
        """The realistic cut point, and the one that used to be SILENT. `finalMatchResult`
        sits late in the line — after both seats — so a width cap removes it, and keying
        the scan on that marker meant the line matched nothing and the match vanished with
        the run still reporting success. The scan keys on the event instead."""
        bad = _event(match_id="m-bad")[:120]
        assert '"finalMatchResult"' not in bad          # the cut really does remove it
        assert '"matchGameRoomStateChangedEvent"' in bad
        rows, warns = pm.parse_log(_log(bad))
        assert rows == []
        assert len(warns) == 1 and "missing" in warns[0]

    def test_a_state_change_that_is_not_a_completed_match_is_ignored(self):
        """`finalMatchResult` appears on lines whose gameRoomInfo lacks the config."""
        line = json.dumps({"matchGameRoomStateChangedEvent": {"gameRoomInfo": {
            "finalMatchResult": {"matchId": "m-x"}}}})
        rows, warns = pm.parse_log(_log(line))
        assert rows == [] and warns == []

    def test_a_result_list_with_no_match_scope_is_reported(self):
        payload = json.loads(_event())
        fin = payload["matchGameRoomStateChangedEvent"]["gameRoomInfo"]["finalMatchResult"]
        fin["resultList"] = [r for r in fin["resultList"] if r["scope"] != "MatchScope_Match"]
        rows, warns = pm.parse_log(_log(json.dumps(payload)))
        assert rows == []
        assert "no match-scope result" in warns[0]

    def test_empty_input_is_empty_output(self):
        assert pm.parse_log("") == ([], [])
        assert pm.parse_log(None) == ([], [])

    def test_a_draw_is_neither_a_win_nor_a_loss(self):
        rows, _ = pm.parse_log(_log(_event(winner=0)))
        assert rows[0]["Result"] == "D"


class TestPersistence:
    def test_a_roundtrip_preserves_every_column(self, tmp_path):
        rows, _ = pm.parse_log(_log(_event()))
        out = str(tmp_path / "matches.csv")
        pm.write_matches(rows, out)
        back = pm.load_matches(out)
        assert len(back) == 1
        for col in pm.HEADER:
            assert str(back[0][col]) == str(rows[0].get(col, ""))

    def test_a_missing_file_reads_as_empty(self, tmp_path):
        assert pm.load_matches(str(tmp_path / "nope.csv")) == []

    def test_a_pre_attribution_csv_keeps_its_avatar_columns(self, tmp_path):
        """`write_matches` emits only HEADER, so a CSV still carrying `Course ID` would be
        rewritten with those cells BLANK — silently losing the one field the old rows had.
        Renaming on READ makes the migration happen on the next write instead."""
        out = tmp_path / "m.csv"
        out.write_text("Date,Match ID,Deck,Course ID,Event,Result,Games Won,Games Lost,"
                       "Opponent Course,Reason\n"
                       "2026-07-27,m1,,Avatar_Basic_BlackPanther_MSH,Play,L,0,1,"
                       "Avatar_Basic_Slimefoot_DMU,Success\n", encoding="utf-8")
        rows = pm.load_matches(str(out))
        assert rows[0]["My Avatar"] == "Avatar_Basic_BlackPanther_MSH"
        assert rows[0]["Opponent Avatar"] == "Avatar_Basic_Slimefoot_DMU"
        pm.write_matches(rows, str(out))
        assert pm.load_matches(str(out))[0]["My Avatar"] == "Avatar_Basic_BlackPanther_MSH"

    def test_the_previous_schema_migrates_when_a_column_is_added(self, tmp_path):
        """The regression that generalized `_is_own_earlier_schema`. It used to compare
        against the ONE header remembered from the avatar rename, which worked exactly
        once: adding `Ended By` made the then-current file an "earlier schema" too, and an
        exact match cannot see that — so the guard would refuse the very write that
        performs the upgrade, which is the bug it exists to prevent."""
        out = tmp_path / "m.csv"
        prev = [c for c in pm.HEADER if c != "Ended By"]
        out.write_text(",".join(prev) + "\n"
                       + "2026-08-14,m1,15,15 Air Nomads,g-1,Avatar_Basic_ShangChi_MSH,"
                         "Play,W,1,0,Avatar_Basic_ScarletWitch_MSH,Success\n",
                       encoding="utf-8")
        rows = pm.load_matches(str(out))
        pm.write_matches(rows, str(out))       # must not raise
        back = pm.load_matches(str(out))
        assert back[0]["Result"] == "W"
        assert back[0]["Deck"] == "15"
        assert back[0]["Ended By"] == ""       # unknown, not invented

    def test_a_reordered_header_is_refused(self, tmp_path):
        """Every column is one of mine — but not in my order, so it is not my file."""
        out = tmp_path / "m.csv"
        swapped = list(pm.HEADER)
        swapped[0], swapped[1] = swapped[1], swapped[0]
        out.write_text(",".join(swapped) + "\n", encoding="utf-8")
        assert pm._is_own_earlier_schema(str(out)) is False

    def test_a_schema_missing_the_core_columns_is_refused(self, tmp_path):
        """An ordered subset of my names is not enough: without Match ID there is no
        identity to dedup on, so it cannot be a matches.csv."""
        out = tmp_path / "m.csv"
        out.write_text("Date,Deck,Event\n", encoding="utf-8")
        assert pm._is_own_earlier_schema(str(out)) is False

    def test_a_foreign_csv_is_still_refused(self, tmp_path):
        """The migration allowance accepts only headers built from THIS module's own
        column names in their own order, so the F-02 mirror guard still stops this writer
        overwriting a file it does not own."""
        out = tmp_path / "card-library.csv"
        out.write_text("Card Name,Set Code,Collector #,Quantity Owned,Color(s),"
                       "Card Type,Card Text,Synergies\nShock,M21,159,4,R,Instant,,burn\n",
                       encoding="utf-8")
        try:
            pm.write_matches([{"Date": "2026-07-27"}], str(out))
        except ValueError as e:
            assert "DIFFERENT schema" in str(e)
        else:
            raise AssertionError("the mirror guard did not fire")

    def test_rows_are_written_in_date_order(self, tmp_path):
        rows = [{"Date": "2026-07-28", "Match ID": "b"},
                {"Date": "2026-07-01", "Match ID": "a"}]
        out = str(tmp_path / "m.csv")
        pm.write_matches(rows, out)
        assert [r["Match ID"] for r in pm.load_matches(out)] == ["a", "b"]


class TestDedup:
    """Re-pasting an overlapping log has to be safe — Player.log is overwritten on every
    launch, so the natural extraction habit produces overlapping pastes."""

    def test_the_same_match_id_appears_once_across_two_pastes(self):
        first, _ = pm.parse_log(_log(_event(match_id="m-1")))
        second, _ = pm.parse_log(_log(_event(match_id="m-1"), _event(match_id="m-2")))
        assert [r["Match ID"] for r in pm.fresh_rows(second, first)] == ["m-2"]

    def test_a_duplicate_WITHIN_one_paste_is_recorded_once(self):
        """BS4-15: concatenating two overlapping extracts puts the same match in ONE
        paste. The filter only compared against the CSV, so both copies were written and
        the match was double-counted in `--report` forever — while the docstring and the
        truncation warning both told the user re-pasting was safe."""
        rows, _ = pm.parse_log(_log(_event(match_id="m-1"), _event(match_id="m-2"),
                                    _event(match_id="m-1")))
        assert len(rows) == 3                       # the parser reports what it saw
        assert [r["Match ID"] for r in pm.fresh_rows(rows, [])] == ["m-1", "m-2"]

    def test_id_less_rows_are_never_deduped_against_each_other(self):
        """"" is not an identity. Deduping on it dropped every id-less match after the
        first as 'already recorded' — a silent loss that reads as data (batch 5)."""
        rows = [{"Match ID": "", "Result": "W"}, {"Match ID": "", "Result": "L"}]
        assert len(pm.fresh_rows(rows, [])) == 2
        assert len(pm.fresh_rows(rows, [{"Match ID": ""}])) == 2


class TestUnreadableResults:
    """BS4-24: `b[r.get("Result", "L")]` only defaulted when the KEY was absent, so a row
    with `Result=""` incremented a `b[""]` bucket printed in no column and excluded from
    n = W+L. The header count and the per-deck totals then disagreed with nothing said —
    the 'reads as data, not as a gap' failure this module is otherwise built to avoid."""

    def _rows(self):
        return [{"Deck": "5", "Result": "W", "Course ID": "c"},
                {"Deck": "5", "Result": "", "Course ID": "c"},
                {"Deck": "5", "Result": "?", "Course ID": "c"}]

    def test_the_bad_rows_are_reported_not_silently_dropped(self, capsys):
        pm.report(self._rows())
        out = capsys.readouterr().out
        assert "unreadable Result" in out
        assert "do not sum to 3" in out

    def test_good_rows_still_count(self, capsys):
        pm.report(self._rows())
        out = capsys.readouterr().out
        assert "3 match(es) recorded" in out      # the header still counts every row

    def test_a_clean_record_says_nothing_extra(self, capsys):
        pm.report([{"Deck": "5", "Result": "W", "Course ID": "c"},
                   {"Deck": "5", "Result": "L", "Course ID": "c"}])
        assert "unreadable Result" not in capsys.readouterr().out

    def test_case_and_whitespace_are_tolerated(self, capsys):
        pm.report([{"Deck": "5", "Result": " w ", "Course ID": "c"}])
        assert "unreadable Result" not in capsys.readouterr().out


class TestWilson:
    """The naive normal approximation is wrong at exactly the sample sizes this record
    will live at, which is the whole reason a CI is printed instead of a bare rate."""

    def test_the_interval_brackets_the_point_estimate(self):
        lo, hi = pm._wilson(6, 10)
        assert lo < 60 < hi

    def test_it_stays_inside_zero_and_one_hundred(self):
        for wins, n in ((0, 1), (1, 1), (0, 5), (5, 5), (13, 40)):
            lo, hi = pm._wilson(wins, n)
            assert 0 <= lo <= hi <= 100

    def test_more_games_narrow_it(self):
        lo_small, hi_small = pm._wilson(5, 10)
        lo_big, hi_big = pm._wilson(50, 100)
        assert (hi_big - lo_big) < (hi_small - lo_small)

    def test_zero_games_does_not_divide_by_zero(self):
        assert pm._wilson(0, 0) == (0.0, 0.0)


class TestReportRestraint:
    """`57%` off 7 games invites a tuning decision the data cannot support. Same restraint
    `count_conf` shows for role counts: a number that looks certain when it isn't is the
    expensive kind of wrong."""

    def test_a_small_sample_prints_no_percentage(self, capsys):
        rows = [{"Date": "2026-07-27", "Match ID": f"m{i}", "Deck": "12",
                 "Course ID": "c", "Result": "W" if i % 2 else "L"} for i in range(5)]
        pm.report(rows)
        out = capsys.readouterr().out
        assert "too few to read" in out
        assert "%" not in out.split("too few")[0].split("Read")[-1]

    def test_a_large_enough_sample_prints_a_rate_with_its_interval(self, capsys):
        rows = [{"Date": "2026-07-27", "Match ID": f"m{i}", "Deck": "12",
                 "Course ID": "c", "Result": "W" if i % 2 else "L"}
                for i in range(pm._MIN_SAMPLE + 4)]
        pm.report(rows)
        out = capsys.readouterr().out
        assert "95% CI" in out and "too few to read" not in out

    def test_unmapped_matches_are_surfaced_never_dropped(self, capsys):
        rows = [{"Date": "2026-07-27", "Match ID": "m1", "Deck": "",
                 "Arena Deck": "07 Earth's Mightiest", "Result": "L"}]
        pm.report(rows)
        out = capsys.readouterr().out
        assert "07 Earth's Mightiest" in out
        assert "#: arena:" in out          # tells you how to fix it

    def test_a_match_with_no_deck_selection_is_reported_as_a_gap(self, capsys):
        """The 7/27 row in the real record: its log had rotated, so no EventSetDeckV3
        survives. It must read as an unattributed gap with a route to fixing it."""
        rows = [{"Date": "2026-07-27", "Match ID": "m1", "Deck": "", "Arena Deck": "",
                 "My Avatar": "Avatar_Basic_BlackPanther_MSH", "Result": "L"}]
        pm.report(rows)
        out = capsys.readouterr().out
        assert "no Arena deck at all" in out
        assert "EventSetDeckV3" in out

    def test_an_empty_record_says_so(self, capsys):
        pm.report([])
        assert "No matches recorded" in capsys.readouterr().out


class TestDeckMapping:
    def test_the_map_is_learned_from_arena_headers(self, tmp_path, monkeypatch):
        import deck as dk
        d = tmp_path / "decks"
        (d / "90-test").mkdir(parents=True)
        (d / "90-test" / "deck.txt").write_text(
            "#: name: Test\n#: arena: 90 Some Arena Name, dead-beef-guid\n"
            "4 Shock (M21) 159\n")
        monkeypatch.setattr(dk, "DECKS_DIR", str(d))
        m = pm.arena_deck_map()
        # Either key resolves: the GUID survives an Arena rename, the name is typable.
        assert m.get("90 some arena name") == "90"
        assert m.get("dead-beef-guid") == "90"

    def test_it_degrades_to_empty_rather_than_raising(self, monkeypatch):
        """The parser is usable standalone; a broken deck dir must not take it down."""
        import deck as dk
        monkeypatch.setattr(dk, "discover_decks", lambda: (_ for _ in ()).throw(OSError()))
        assert pm.arena_deck_map() == {}


class TestDeckNameHarvest:
    """`--map-decks` learns a `#: arena:` header per deck from one paste. Every message
    type that mentions a deck nests the same {"DeckId":…,"Name":…} object, so ONE pattern
    reads EventSetDeckV3, DeckUpsertDeckV3 and a whole DeckGetDeckSummariesV3 response."""

    def test_it_harvests_from_an_event_set_deck_line(self):
        assert pm.parse_deck_names(_setdeck()) == {
            "e3a6c595-914d-4809-bd6d-630b3758ca89": "07 Earth’s Mightiest"}

    def test_several_summaries_on_one_line_all_come_back(self):
        """Shape-generality pin: the harvest is per-OBJECT, not per-line, so a message
        that packs several summaries into one line yields them all. (No live Arena
        message is known to do this — DeckGetDeckSummariesV3 was assumed to and measured
        to log NO payload at all — but the property is what makes the scan robust to a
        message layout nobody anticipated.)"""
        line = ('{"Summaries":['
                '{"DeckId":"g-a","Mana":"","Name":"07 Earth’s Mightiest"},'
                '{"DeckId":"g-b","Mana":"","Name":"45 The Exiles"}]}')
        assert pm.parse_deck_names(line) == {"g-a": "07 Earth’s Mightiest",
                                            "g-b": "45 The Exiles"}

    def test_a_rename_takes_the_LATER_name(self):
        """A deck renamed in the client appears under both names; the later line is the
        current one. `setdefault` here would be the G-63 first-writer-wins trap."""
        log = "\n".join([_setdeck(guid="g-1", name="19 Old Name"),
                         _setdeck(guid="g-1", name="19 Bird Brain- Bant")])
        assert pm.parse_deck_names(log) == {"g-1": "19 Bird Brain- Bant"}

    def test_a_nameless_summary_cannot_steal_the_next_ones_name(self):
        """The bounded window is the whole guard: without it a summary missing a Name
        reaches forward and labels itself with its neighbour's deck."""
        line = ('{"Summaries":[{"DeckId":"g-a"},' + '{"Pad":"' + "x" * 400 + '"},'
                '{"DeckId":"g-b","Name":"45 The Exiles"}]}')
        assert pm.parse_deck_names(line) == {"g-b": "45 The Exiles"}

    def test_a_log_with_no_summaries_is_empty_not_a_crash(self):
        assert pm.parse_deck_names(_log(_event())) == {}
        assert pm.parse_deck_names("") == {} and pm.parse_deck_names(None) == {}


class TestArenaHeaderWriting:
    """Writing 60-odd headers by hand is where a wrong one hides, so the plan is printed
    before anything is written and every write re-parses the file."""

    def _roster(self, tmp_path, monkeypatch, **decks):
        import deck as dk
        d = tmp_path / "decks"
        for name, body in decks.items():
            (d / name).mkdir(parents=True)
            (d / name / "deck.txt").write_text(body, encoding="utf-8")
        monkeypatch.setattr(dk, "DECKS_DIR", str(d))
        return d

    PLAIN = "#: name: Earth's Mightiest\n#: format: Standard\n4 Shock (M21) 159\n"

    def test_a_dry_run_writes_nothing(self, tmp_path, monkeypatch):
        d = self._roster(tmp_path, monkeypatch, **{"07-earths": self.PLAIN})
        before = (d / "07-earths" / "deck.txt").read_text(encoding="utf-8")
        written, plan = pm.map_decks(_setdeck(), apply=False, out=lambda *_a: None)
        assert written == 0
        assert [p[3] for p in plan] == ["add"]
        assert (d / "07-earths" / "deck.txt").read_text(encoding="utf-8") == before

    def test_apply_inserts_after_the_format_header(self, tmp_path, monkeypatch):
        d = self._roster(tmp_path, monkeypatch, **{"07-earths": self.PLAIN})
        written, _ = pm.map_decks(_setdeck(), apply=True, out=lambda *_a: None)
        assert written == 1
        lines = (d / "07-earths" / "deck.txt").read_text(encoding="utf-8").splitlines()
        assert lines[1].startswith("#: format:")
        assert lines[2] == ("#: arena: 07 Earth’s Mightiest, "
                            "e3a6c595-914d-4809-bd6d-630b3758ca89")
        assert "4 Shock (M21) 159" in lines          # card lines untouched

    def test_a_second_run_is_a_no_op(self, tmp_path, monkeypatch):
        self._roster(tmp_path, monkeypatch, **{"07-earths": self.PLAIN})
        pm.map_decks(_setdeck(), apply=True, out=lambda *_a: None)
        written, plan = pm.map_decks(_setdeck(), apply=True, out=lambda *_a: None)
        assert written == 0 and [p[3] for p in plan] == ["unchanged"]

    def test_a_renamed_deck_REPLACES_the_old_header_rather_than_stacking(
            self, tmp_path, monkeypatch):
        d = self._roster(tmp_path, monkeypatch, **{"07-earths": self.PLAIN})
        pm.map_decks(_setdeck(name="07 Old Name"), apply=True, out=lambda *_a: None)
        written, plan = pm.map_decks(_setdeck(), apply=True, out=lambda *_a: None)
        assert written == 1 and [p[3] for p in plan] == ["update"]
        body = (d / "07-earths" / "deck.txt").read_text(encoding="utf-8")
        assert body.count("#: arena:") == 1
        assert "07 Old Name" not in body

    def test_a_paste_of_an_OLDER_copy_does_not_move_the_header_back(
            self, tmp_path, monkeypatch):
        """One claimant means nothing to compare inside the paste, so the header used to
        follow whichever copy the paste happened to cover. The record decides now: the
        copy the header names played later, so it stays (2026-10-06)."""
        new_g, old_g = ("aaaaaaaa-1111-2222-3333-444444444444",
                        "bbbbbbbb-1111-2222-3333-444444444444")
        d = self._roster(tmp_path, monkeypatch, **{"07-earths": self.PLAIN})
        pm.map_decks(_setdeck(guid=new_g), apply=True, out=lambda *_a: None)
        m = tmp_path / "matches.csv"
        m.write_text("Date,Match ID,Arena Deck ID\n2026-10-05,x1," + new_g + "\n"
                     "2026-09-01,x2," + old_g + "\n", encoding="utf-8")
        monkeypatch.setattr(pm, "MATCHES_CSV", str(m))
        written, plan = pm.map_decks(_setdeck(guid=old_g), apply=True, out=lambda *_a: None)
        assert written == 0 and [p[3] for p in plan] == ["older"]
        assert new_g in (d / "07-earths" / "deck.txt").read_text(encoding="utf-8")

    def test_two_arena_decks_claiming_one_repo_deck_write_NOTHING(
            self, tmp_path, monkeypatch):
        """An old copy left in the client looks exactly like this. A header naming the
        wrong one of two decks is worse than no header — the parser would then attribute
        matches to it with full confidence."""
        d = self._roster(tmp_path, monkeypatch, **{"07-earths": self.PLAIN})
        log = "\n".join([_setdeck(guid="g-a", name="07 Earth’s Mightiest"),
                         _setdeck(guid="g-b", name="07 Earth’s Mightiest (old)")])
        written, plan = pm.map_decks(log, apply=True, out=lambda *_a: None)
        assert written == 0 and [p[3] for p in plan] == ["conflict"]
        assert "#: arena:" not in (d / "07-earths" / "deck.txt").read_text(encoding="utf-8")

    def test_an_arena_deck_matching_no_repo_deck_is_reported_not_forced(
            self, tmp_path, monkeypatch, capsys):
        self._roster(tmp_path, monkeypatch, **{"07-earths": self.PLAIN})
        written, plan = pm.map_decks(_setdeck(name="Some Precon", guid="g-x"),
                                     apply=True)
        assert written == 0 and plan == []
        assert "Some Precon" in capsys.readouterr().out

    def test_the_header_lands_even_with_no_format_line(self, tmp_path, monkeypatch):
        d = self._roster(tmp_path, monkeypatch,
                         **{"07-earths": "#: name: X\n4 Shock (M21) 159\n"})
        pm.map_decks(_setdeck(), apply=True, out=lambda *_a: None)
        lines = (d / "07-earths" / "deck.txt").read_text(encoding="utf-8").splitlines()
        assert lines[1].startswith("#: arena:")

    def test_a_backup_is_written(self, tmp_path, monkeypatch):
        d = self._roster(tmp_path, monkeypatch, **{"07-earths": self.PLAIN})
        pm.map_decks(_setdeck(), apply=True, out=lambda *_a: None)
        assert list((d / "07-earths").glob("*.bak"))


class TestNamePrefixGuessIsDisclosed:
    """The prefix route validates the leading NUMBER and nothing else — "15 Anything At
    All" resolves to deck 15 — and `--apply` then writes that guess into the deck file as
    a permanent `#: arena:` header, after which every later match resolves to it with
    full confidence. So the run must SHOW which repo deck it landed on.

    Deliberately not a name-agreement GATE. Measured over the 22 correct `#: arena:`
    mappings on the roster, 8 disagree with the repo name ("49 Big Draco" is Scaleforge,
    "58 Treasure Planet" is Gold Standard): the Arena names are flavour names. A gate
    would block a correct attribution better than a third of the time.

    Driven through `main()` on purpose. `deck_names` is a working primitive, and G-40 is
    the recurring failure here — a primitive nothing calls is invisible to every gate, so
    the assertion has to run the path a user runs."""

    PLAIN = "#: name: Air Nomads\n#: format: Standard\n4 Shock (M21) 159\n"

    def _run(self, tmp_path, monkeypatch, capsys, arena_name):
        d = TestArenaHeaderWriting._roster(self, tmp_path, monkeypatch,
                                           **{"15-air-nomads": self.PLAIN})
        log = "\n".join([_setdeck(name=arena_name, guid="g-15"),
                         _header(date="8/7/2026", time="7:33:25 AM"), _event()])
        src = tmp_path / "s.log"
        src.write_text(log, encoding="utf-8")
        monkeypatch.setattr("sys.argv", ["parse_matches.py", str(src),
                                         "--out", str(tmp_path / "m.csv")])
        pm.main()
        return d, capsys.readouterr().out

    def test_the_repo_deck_name_is_printed_next_to_the_guess(
            self, tmp_path, monkeypatch, capsys):
        _d, out = self._run(tmp_path, monkeypatch, capsys, "15 Air Nomads")
        assert "name prefix" in out
        assert "'Air Nomads'" in out            # the REPO deck's name, to confirm against
        assert "LEADING NUMBER only" in out     # and the warning that it is a guess

    def test_a_flavour_name_still_resolves_rather_than_being_blocked(
            self, tmp_path, monkeypatch, capsys):
        """The 8-of-22 case. `15 Sky Bison` is a legitimate Arena name for deck 15; a
        name-agreement gate would refuse it and lose the attribution."""
        _d, out = self._run(tmp_path, monkeypatch, capsys, "15 Sky Bison")
        assert "deck 15" in out and "UNRESOLVED" not in out
        assert "'Air Nomads'" in out            # …and the disagreement is visible

    def test_the_explicit_header_route_is_not_nagged(
            self, tmp_path, monkeypatch, capsys):
        """A header a human wrote needs no confirming — only the guess does."""
        body = self.PLAIN.replace("#: format: Standard\n",
                                  "#: format: Standard\n#: arena: 15 Sky Bison, g-15\n")
        TestArenaHeaderWriting._roster(self, tmp_path, monkeypatch,
                                       **{"15-air-nomads": body})
        log = "\n".join([_setdeck(name="15 Sky Bison", guid="g-15"),
                         _header(date="8/7/2026", time="7:33:25 AM"), _event()])
        src = tmp_path / "s.log"
        src.write_text(log, encoding="utf-8")
        monkeypatch.setattr("sys.argv", ["parse_matches.py", str(src),
                                         "--out", str(tmp_path / "m.csv")])
        pm.main()
        out = capsys.readouterr().out
        assert "#: arena: header" in out
        assert "LEADING NUMBER only" not in out


class TestResultEvidenceIsPrinted:
    """G-52 — the surface that decides W/L must show what it decided from. A single
    inverted seat read flips every row in a paste the same way, which reads as a losing
    streak rather than as a bug; the first fifteen matches were checked by re-reading the
    JSON by hand, which is the cost this removes."""

    def _run(self, tmp_path, monkeypatch, capsys, **ev):
        src = tmp_path / "s.log"
        src.write_text("\n".join([_header(), _event(**ev)]), encoding="utf-8")
        monkeypatch.setattr("sys.argv", ["parse_matches.py", str(src),
                                         "--out", str(tmp_path / "m.csv")])
        pm.main()
        return capsys.readouterr().out

    def test_the_dry_run_prints_the_two_integers_behind_the_verdict(
            self, tmp_path, monkeypatch, capsys):
        out = self._run(tmp_path, monkeypatch, capsys, my_team=2, winner=2)
        assert "[my team 2 · winner 2]" in out
        assert "finalMatchResult read" in out    # and how to read it

    def test_a_loss_shows_the_mismatching_pair(self, tmp_path, monkeypatch, capsys):
        out = self._run(tmp_path, monkeypatch, capsys, my_team=2, winner=1)
        assert "[my team 2 · winner 1]" in out

    def test_the_concede_shows_in_the_line(self, tmp_path, monkeypatch, capsys):
        out = self._run(tmp_path, monkeypatch, capsys,
                        ended_by="ResultReason_Concede")
        assert "by concede" in out


class TestAdoptingArenaDeckNames:
    """Arena is allowed to be the source of truth for a deck's NAME — but only where the
    pairing is proven, and only where the difference is real."""

    def _roster(self, tmp_path, monkeypatch, **decks):
        return TestArenaHeaderWriting._roster(self, tmp_path, monkeypatch, **decks)

    GUID = "e3a6c595-914d-4809-bd6d-630b3758ca89"

    def _cored(self, name, arena=None, extra="", guid=None):
        """`guid` defaults to this class's GUID. Every deck in a fixture roster needs its
        OWN — `arena_deck_map` keys on the GUID, so two decks sharing one silently make
        the map resolve to whichever was read last."""
        head = f"#: name: {name}\n#: format: Standard\n"
        if arena:
            head += f"#: arena: {arena}, {guid or self.GUID}\n"
        return head + extra + "4 Shock (M21) 159\n"

    def test_a_guid_matched_rename_is_adopted(self, tmp_path, monkeypatch):
        d = self._roster(tmp_path, monkeypatch,
                         **{"45-exile": self._cored("Exile Dividend", "45 Old Name")})
        written, plan = pm.sync_deck_names(_setdeck(name="45 The Exiles", guid=self.GUID),
                                           apply=True, out=lambda *_a: None)
        assert written == 1
        assert [(p[0], p[2], p[3]) for p in plan] == [("45", "Exile Dividend",
                                                       "The Exiles")]
        assert "#: name: The Exiles" in (d / "45-exile" / "deck.txt").read_text(
            encoding="utf-8")

    def test_a_name_prefix_match_NEVER_adopts(self, tmp_path, monkeypatch):
        """The deck resolves for ATTRIBUTION on the number alone, which is not proof of
        identity — so it must not be allowed to rewrite the deck's name."""
        self._roster(tmp_path, monkeypatch,
                     **{"45-exile": self._cored("Exile Dividend")})   # no #: arena:
        written, plan = pm.sync_deck_names(_setdeck(name="45 The Exiles", guid="g-new"),
                                           apply=True, out=lambda *_a: None)
        assert (written, plan) == (0, [])

    def test_typography_alone_is_not_a_rename(self, tmp_path, monkeypatch):
        """Arena writes a curly apostrophe, a doubled space and a hyphen for an em dash.
        Adopting those would churn the repo every run and import the degradation."""
        self._roster(tmp_path, monkeypatch,
                     **{"07-e": self._cored("Earth's Mightiest", "07 X")})
        _w, plan = pm.sync_deck_names(_setdeck(name="07  Earth’s Mightiest",
                                               guid=self.GUID), out=lambda *_a: None)
        assert plan == []

    def test_a_variant_keeps_its_parent_prefix(self, tmp_path, monkeypatch):
        """G-27's rationale audit leans on the "<parent> — <variant>" convention, so a
        variant adopting "Ancient Decay" must not become a bare orphaned name."""
        self._roster(tmp_path, monkeypatch, **{
            "26-iron-forge": self._cored("Iron Forge", "26 Iron Forge", guid="g-parent"),
        })
        (tmp_path / "decks" / "26-iron-forge" / "26b-scrap.txt").write_text(
            self._cored("Iron Forge — Scrapyard Tithe", "26b Old"), encoding="utf-8")
        _w, plan = pm.sync_deck_names(_setdeck(name="26b Ancient Decay", guid=self.GUID),
                                      out=lambda *_a: None)
        assert [(p[0], p[3]) for p in plan] == [("26b", "Iron Forge — Ancient Decay")]

    def test_a_variant_whose_arena_name_repeats_the_parent_is_not_doubled(
            self, tmp_path, monkeypatch):
        """"54b Grand Lotus- Comet" already carries the parent; adopting it naively gives
        "Grand Lotus — Grand Lotus- Comet". Here it should be a no-op entirely."""
        self._roster(tmp_path, monkeypatch, **{
            "54-lotus": self._cored("Grand Lotus", "54 Grand Lotus", guid="g-parent"),
        })
        (tmp_path / "decks" / "54-lotus" / "54b-comet.txt").write_text(
            self._cored("Grand Lotus — Comet", "54b Old"), encoding="utf-8")
        _w, plan = pm.sync_deck_names(_setdeck(name="54b Grand Lotus- Comet",
                                               guid=self.GUID), out=lambda *_a: None)
        assert plan == []

    def test_a_gloss_does_not_break_the_containment_suppressions(self):
        """THE load-bearing half of the `_name_key` change, and the only one: G-73
        suppresses the stranded-citation and orphaned-variant warnings when the new name
        still CONTAINS the old one ("Unlock" -> "Unlocked", so every citation still
        reads). A gloss sits BETWEEN the two names in the raw string, so an un-stripped
        key breaks containment and puts a false warning on every glossed rename.

        Measured on the real roster, the strip changes the divergence report NOT AT ALL —
        `_adopted_name` carrying the gloss through is what keeps the 49 glossed decks out
        of it. So this, not the report, is what the strip is for."""
        old, new = "Pox (Elves or poison)", "Poxwalkers (Elves or poison)"
        assert pm._name_key(old) in pm._name_key(new), (
            "an un-stripped key reads 'poxelvesorpoison' against 'poxwalkerselvesorpoison'"
            " — not a substring, so the suppression that makes a rename safe stops firing")
        assert pm._name_key("Pox") in pm._name_key(new), "the unglossed case still holds"

    def test_a_repo_side_gloss_is_not_a_rename(self, tmp_path, monkeypatch):
        """A `#: name:` may carry a trailing "(...)" premise so a creative name still says
        how the deck works. It exists only on this side — Arena holds the short name and
        nothing here writes to Arena — so it must not read as a rename. Delivered by
        `_adopted_name` carrying the gloss through, which the next test pins from the
        other side. Measured before the change: 49 glosses would have taken the standing
        divergence report from 8 lines to 57, burying the 8 real ones."""
        self._roster(tmp_path, monkeypatch, **{
            "50-hoof": self._cored("Hoofprint (creatures are the mana)", "50 Hoofprint")})
        _w, plan = pm.sync_deck_names(_setdeck(name="50 Hoofprint", guid=self.GUID),
                                      out=lambda *_a: None)
        assert plan == []

    def test_a_real_rename_still_fires_through_a_gloss(self, tmp_path, monkeypatch):
        """The other half: ignoring the gloss must not blind the comparison to the NAME."""
        self._roster(tmp_path, monkeypatch, **{
            "26-iron": self._cored("Iron Forge (ramp into artifact bombs)", "26 Old")})
        _w, plan = pm.sync_deck_names(_setdeck(name="26 Iron Colossi", guid=self.GUID),
                                      out=lambda *_a: None)
        assert [(x[0], x[3]) for x in plan] == [
            ("26", "Iron Colossi (ramp into artifact bombs)")], (
            "adopting Arena's name must CARRY the gloss through — Arena never had it to "
            "offer, so dropping it would make --sync-names --apply silently strip every "
            "premise line on the roster")

    def test_a_variant_prefix_is_composed_from_the_bare_parent(self, tmp_path, monkeypatch):
        """The parent's gloss must not be inherited into the child's prefix, or a variant
        adopts "Iron Forge (ramp into artifact bombs) — Ancient Decay"."""
        self._roster(tmp_path, monkeypatch, **{
            "26-iron-forge": self._cored("Iron Forge (ramp into artifact bombs)",
                                         "26 Iron Forge", guid="g-parent")})
        (tmp_path / "decks" / "26-iron-forge" / "26b-scrap.txt").write_text(
            self._cored("Iron Forge — Scrapyard Tithe", "26b Old"), encoding="utf-8")
        _w, plan = pm.sync_deck_names(_setdeck(name="26b Ancient Decay", guid=self.GUID),
                                      out=lambda *_a: None)
        assert [(x[0], x[3]) for x in plan] == [("26b", "Iron Forge — Ancient Decay")]

    def test_it_reports_without_the_flag_and_writes_nothing(self, tmp_path, monkeypatch):
        """G-53 — a capability behind a flag nobody runs is invisible, so the run says a
        rename is available even when it will not make one."""
        d = self._roster(tmp_path, monkeypatch,
                         **{"45-exile": self._cored("Exile Dividend", "45 Old")})
        said = []
        written, plan = pm.sync_deck_names(_setdeck(name="45 The Exiles", guid=self.GUID),
                                           apply=False, out=said.append)
        assert written == 0 and len(plan) == 1
        # The hint names the FULL invocation, since this same line prints both when no
        # flag was given (this case) and when `--sync-names` was given without --apply.
        assert "--sync-names --apply" in "\n".join(said)
        assert "#: name: Exile Dividend" in (d / "45-exile" / "deck.txt").read_text(
            encoding="utf-8")

    def test_card_lines_survive_the_rename(self, tmp_path, monkeypatch):
        d = self._roster(tmp_path, monkeypatch,
                         **{"45-exile": self._cored("Exile Dividend", "45 Old")})
        pm.sync_deck_names(_setdeck(name="45 The Exiles", guid=self.GUID),
                           apply=True, out=lambda *_a: None)
        body = (d / "45-exile" / "deck.txt").read_text(encoding="utf-8")
        assert "4 Shock (M21) 159" in body                      # INV-04 content intact
        assert body.count("#: name:") == 1                      # replaced, not stacked
        assert list((d / "45-exile").glob("*.bak"))              # and a backup exists

    def test_a_stranded_citation_is_flagged(self, tmp_path, monkeypatch):
        """A rename can orphan a reference in ANOTHER deck's prose; nothing rewrites those
        and the rationale audit reads card names, not deck names."""
        self._roster(tmp_path, monkeypatch, **{
            "45-exile": self._cored("Exile Dividend", "45 Old"),
            "54-lotus": self._cored("Grand Lotus", "54 GL", guid="g-other",
                                    extra="#: notes: splits the role with Exile "
                                          "Dividend\n"),
        })
        said = []
        pm.sync_deck_names(_setdeck(name="45 The Exiles", guid=self.GUID), out=said.append)
        assert "old name cited in 1 other deck file(s): 54" in "\n".join(said)

    def test_renaming_a_parent_flags_the_variants_it_orphans(self, tmp_path, monkeypatch):
        """The mirror of the convention `_adopted_name` protects. Renaming a VARIANT keeps
        its "<parent> — <variant>" shape; renaming the PARENT breaks that shape for every
        variant beneath it, and those have no Arena GUID of their own so nothing can
        rename them from evidence. The real sync orphaned four decks this way."""
        self._roster(tmp_path, monkeypatch, **{
            "28-dinos": self._cored("Dino Stampede", "28 Old", guid="g-parent"),
        })
        (tmp_path / "decks" / "28-dinos" / "28a-owned.txt").write_text(
            self._cored("Dino Stampede — Owned Build"), encoding="utf-8")
        said = []
        pm.sync_deck_names(_setdeck(name="28 Triceraton", guid="g-parent"), out=said.append)
        out = "\n".join(said)
        assert "VARIANT(S) carry the old parent name" in out
        assert "28a 'Dino Stampede — Owned Build'" in out

    def test_renaming_a_VARIANT_flags_no_orphans(self, tmp_path, monkeypatch):
        """Only a parent rename can orphan anything — a variant has nothing beneath it."""
        self._roster(tmp_path, monkeypatch, **{
            "28-dinos": self._cored("Dino Stampede", "28 Dino Stampede", guid="g-parent"),
        })
        (tmp_path / "decks" / "28-dinos" / "28a-owned.txt").write_text(
            self._cored("Dino Stampede — Owned Build", "28a Old"), encoding="utf-8")
        said = []
        pm.sync_deck_names(_setdeck(name="28a Raptor Pack", guid=self.GUID),
                           out=said.append)
        assert "VARIANT(S)" not in "\n".join(said)

    def test_a_citation_that_still_reads_correctly_is_not_flagged(
            self, tmp_path, monkeypatch):
        """"Unlock" -> "Unlocked" keeps every citation valid. Flagging it would bury the
        real cases in noise."""
        self._roster(tmp_path, monkeypatch, **{
            "51-unlock": self._cored("Unlock", "51 Old"),
            "54-lotus": self._cored("Grand Lotus", "54 GL", guid="g-other",
                                    extra="#: notes: the Unlock shell does this too\n"),
        })
        said = []
        pm.sync_deck_names(_setdeck(name="51 Unlocked", guid=self.GUID), out=said.append)
        assert "cited in" not in "\n".join(said)


class TestRenameWarningsSeeThroughGlossCaseAndCards:
    """The three faults the 2026-09-25 rename pass hit, each reproduced on the real roster
    shape that exposed it. That pass adopted Arena names for ten decks and had to find
    every orphaned variant and stranded citation by hand, because the warnings meant to
    find them compared the gloss-bearing `#: name:` and matched plain English."""

    GUID = TestAdoptingArenaDeckNames.GUID

    def _roster(self, tmp_path, monkeypatch, **decks):
        return TestArenaHeaderWriting._roster(self, tmp_path, monkeypatch, **decks)

    def _cored(self, *a, **k):
        return TestAdoptingArenaDeckNames._cored(self, *a, **k)

    def _variant(self, tmp_path, folder, fname, body):
        (tmp_path / "decks" / folder / fname).write_text(body, encoding="utf-8")

    def _said(self, paste):
        said = []
        pm.sync_deck_names(paste, out=said.append)
        return "\n".join(said)

    # ---- 1. the gloss --------------------------------------------------------------

    def test_a_glossed_parent_rename_flags_its_orphaned_variants(self, tmp_path,
                                                                 monkeypatch):
        """26 "Iron Forge (ramp into artifact bombs)" -> "Iron Colossi". No variant
        repeats the parent's premise line, so a raw-name substring test flagged neither
        26a nor 26b."""
        self._roster(tmp_path, monkeypatch, **{
            "26-iron-forge": self._cored("Iron Forge (ramp into artifact bombs)",
                                         "26 Iron Forge")})
        self._variant(tmp_path, "26-iron-forge", "26a-virulent.txt",
                      self._cored("Iron Forge — Virulent"))
        self._variant(tmp_path, "26-iron-forge", "26b-ancient-decay.txt",
                      self._cored("Iron Forge — Ancient Decay"))
        out = self._said(_setdeck(name="26 Iron Colossi", guid=self.GUID))
        assert "VARIANT(S) carry the old parent name" in out, out
        assert "26a 'Iron Forge — Virulent'" in out
        assert "26b 'Iron Forge — Ancient Decay'" in out

    def test_a_glossed_parent_cited_by_id_elsewhere_is_flagged(self, tmp_path,
                                                               monkeypatch):
        """41 "Darkforce Inversion (gain, drain, swap totals)" is cited in deck 42's prose
        as "41 Darkforce Inversion" — the premise line never travels with a citation."""
        self._roster(tmp_path, monkeypatch, **{
            "41-darkforce": self._cored("Darkforce Inversion (gain, drain, swap totals)",
                                        "41 Darkforce Inversion"),
            "42-blood-price": self._cored(
                "Blood Price (pay life, get paid)", "42 Blood Price", guid="g-42",
                extra="#: archetype: a fair deck. DISTINCTNESS vs 41 Darkforce Inversion, "
                      "the other Mister Negative\n"),
        })
        out = self._said(_setdeck(name="41 Soul Inversion", guid=self.GUID))
        assert "old name cited in 1 other deck file(s): 42" in out, out

    def test_a_name_wrapped_across_two_header_lines_is_still_a_citation(
            self, tmp_path, monkeypatch):
        """Deck 43 cites "12 Drawn / Conclusions" across a line break. Joining the prose
        lines line-by-line with "\\n" kept the name in two halves no test could match."""
        self._roster(tmp_path, monkeypatch, **{
            "12-drawn": self._cored("Drawn Conclusions", "12 Drawn Conclusions"),
            "43-uatu": self._cored(
                "Uatu The Watcher", "43 Uatu", guid="g-43",
                extra="#: archetype: Against the Dimir draw decks: 12 Drawn\n"
                      "#: archetype: Conclusions is a UB control deck that draws.\n"),
        })
        out = self._said(_setdeck(name="12 Foregone", guid=self.GUID))
        assert "old name cited in 1 other deck file(s): 43" in out, out

    # ---- 2. plain English and card names -------------------------------------------

    def test_a_plain_english_name_is_not_a_citation(self, tmp_path, monkeypatch):
        """79 "Second Draw" was reported as cited in four decks whose prose only said
        "second draw". A deck name is a proper noun, so the match is case-sensitive."""
        self._roster(tmp_path, monkeypatch, **{
            "79-second-draw": self._cored("Second Draw", "79 Second Draw"),
            "12-drawn": self._cored(
                "Drawn Conclusions", "12 Drawn Conclusions", guid="g-12",
                extra="#: notes: it skips the second draw of the turn on purpose.\n"),
            "08-sac": self._cored(
                "Sacrifices", "08 Sacrifices", guid="g-08",
                extra="#: notes: each player sacrifices two creatures.\n"),
        })
        assert "cited in" not in self._said(_setdeck(name="79 Gambit's Draw",
                                                     guid=self.GUID))

    def test_a_card_name_containing_the_deck_name_is_not_a_citation(
            self, tmp_path, monkeypatch):
        """"Herd Heirloom" and "Web of Life and Destiny" are CARDS. Deck 69's tier line
        wraps "Herd / Heirloom", so the mask only sees the card once lines are joined."""
        import deck as dk
        monkeypatch.setattr(dk, "load_card_data", lambda: {
            "herd heirloom": {"name": "Herd Heirloom"},
            "web of life and destiny": {"name": "Web of Life and Destiny"}})
        self._roster(tmp_path, monkeypatch, **{
            "63-heirloom": self._cored("Heirloom", "63 Heirloom"),
            "69-bear-wolf": self._cored(
                "Bear-Wolf", "69 Bear-Wolf", guid="g-69",
                extra="#: tier: recovered, mostly by Herd\n"
                      "#: tier: Heirloom and Twitching Doll.\n"),
        })
        assert "cited in" not in self._said(_setdeck(name="63 Keepsake", guid=self.GUID))

    def test_the_id_beside_a_card_shaped_name_makes_it_a_citation(self, tmp_path,
                                                                  monkeypatch):
        """Deck 23 is named "Avengers Assemble!", which is also a card. Deck 7's prose
        about the CARD must stay quiet; deck 46's "23 Avengers Assemble!" cites the DECK."""
        import deck as dk
        monkeypatch.setattr(dk, "load_card_data", lambda: {
            "avengers assemble!": {"name": "Avengers Assemble!"}})
        self._roster(tmp_path, monkeypatch, **{
            "23-avengers": self._cored("Avengers Assemble!", "23 Avengers Assemble!"),
            "07-earths": self._cored(
                "Earth's Mightiest", "07 Earth's Mightiest", guid="g-07",
                extra="#: tier: Avengers Assemble! had been read as ZERO card draw.\n"),
            "46-lightwing": self._cored(
                "Lightwing", "46 Lightwing", guid="g-46",
                extra="#: archetype: (3 Knight's Edge, 23 Avengers Assemble!) go WIDE\n"),
        })
        out = self._said(_setdeck(name="23 Heroes", guid=self.GUID))
        assert "old name cited in 1 other deck file(s): 46" in out, out

    def test_a_variant_is_cited_by_its_own_half_beside_its_id(self, tmp_path,
                                                              monkeypatch):
        """Prose cites "48a Motor Pool", never "Doombots — Motor Pool": the 2026-09-25
        rename of 48a had three such citations and none was reported. The half is
        matched only beside the id, since a variant half is often a common word."""
        self._roster(tmp_path, monkeypatch, **{
            "48-doombots": self._cored("Doombots", "48 Doombots", guid="g-48"),
            "61-pony": self._cored(
                "Pony Express", "61 Pony Express", guid="g-61",
                extra="#: archetype: Distinct from 48a Motor Pool (UR Vehicles).\n"),
            "74-forge": self._cored(
                "Iron Hills Forge", "74 IHF", guid="g-74",
                extra="#: notes: the Motor Pool of a dwarf hold is its forge.\n"),
        })
        self._variant(tmp_path, "48-doombots", "48a-motor-pool.txt",
                      self._cored("Doombots — Motor Pool", "48a Motor Pool"))
        out = self._said(_setdeck(name="48a Autopilot", guid=self.GUID))
        assert "old name cited in 1 other deck file(s): 61" in out, out

    # ---- 3. the colon --------------------------------------------------------------

    def test_a_colon_separated_variant_name_leaves_no_stray_colon(self, tmp_path,
                                                                  monkeypatch):
        """Arena writes "69a Bear-Wolf: Ursa Major", repeating the parent with a colon.
        Only " —-" were stripped, so the adopted name was "Bear-Wolf — : Ursa Major"."""
        self._roster(tmp_path, monkeypatch, **{
            "69-bear-wolf": self._cored("Bear-Wolf (payoffs gated on power 4)",
                                        "69 Bear-Wolf", guid="g-69")})
        self._variant(tmp_path, "69-bear-wolf", "69a-beorn.txt",
                      self._cored("Warg and Woodland — Bear-Wolf: Ursa Major", "69a Old"))
        _w, plan = pm.sync_deck_names(_setdeck(name="69a Bear-Wolf: Ursa Major",
                                               guid=self.GUID), out=lambda *_a: None)
        assert [(p[0], p[3]) for p in plan] == [("69a", "Bear-Wolf — Ursa Major")]

    def test_the_colon_fix_at_the_primitive(self):
        rec = {"name": "Warg and Woodland — Bear-Wolf: Ursa Major", "variant": True}
        assert pm._adopted_name("69a Bear-Wolf: Ursa Major", rec,
                                "Bear-Wolf") == "Bear-Wolf — Ursa Major"
        # The em-dash form Arena cannot type still resolves as before.
        assert pm._adopted_name("54b Grand Lotus- Comet", {"variant": True},
                                "Grand Lotus") == "Grand Lotus — Comet"


class TestSourcelessNameReconcile:
    """`--sync-names` with no log. The repo already holds Arena's name for every
    GUID-paired deck, so reconciling a months-old divergence must not require a paste
    covering all 106 decks — that is a capability nobody reaches (G-53)."""

    def _roster(self, tmp_path, monkeypatch, **decks):
        return TestArenaHeaderWriting._roster(self, tmp_path, monkeypatch, **decks)

    def test_it_reads_arena_names_back_out_of_the_headers(self, tmp_path, monkeypatch):
        self._roster(tmp_path, monkeypatch, **{
            "45-exile": TestAdoptingArenaDeckNames._cored(
                TestAdoptingArenaDeckNames, "Exile Dividend", "45 The Exiles",
                guid="aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee"),
        })
        assert pm.stored_arena_names() == {
            "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee": "45 The Exiles"}
        _w, plan = pm.sync_deck_names_from_headers(out=lambda *_a: None)
        assert [(p[0], p[3]) for p in plan] == [("45", "The Exiles")]

    def test_the_guid_is_found_by_SHAPE_not_by_position(self, tmp_path, monkeypatch):
        """A deck NAME can look like anything, including something comma-ish, so the two
        header fields cannot be told apart by order."""
        self._roster(tmp_path, monkeypatch, **{
            "45-exile": "#: name: Exile Dividend\n#: format: Standard\n"
                        "#: arena: aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee, 45 The Exiles\n"
                        "4 Shock (M21) 159\n",
        })
        assert pm.stored_arena_names() == {
            "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee": "45 The Exiles"}

    def test_a_header_with_no_guid_is_skipped(self, tmp_path, monkeypatch):
        """Only a GUID is proof of identity, so a name-only header cannot drive a
        rename."""
        self._roster(tmp_path, monkeypatch, **{
            "45-exile": "#: name: Exile Dividend\n#: format: Standard\n"
                        "#: arena: 45 The Exiles\n4 Shock (M21) 159\n",
        })
        assert pm.stored_arena_names() == {}
        assert pm.sync_deck_names_from_headers(out=lambda *_a: None) == (0, [])


class TestSyncNamesIsADryRunWithoutApply:
    """`--sync-names` SELECTS the rename; `--apply` WRITES it.

    Every assertion here drives `main()`, not the helper, because the helper was never
    the problem: `sync_deck_names(text, apply=…)` has taken the flag since it was
    written and `TestAdoptingArenaDeckNames` proves both sides of it. What was wrong was
    what `main()` PASSED — `apply=args.sync_names` on the paste path (the only writer in
    the file ignoring --apply) and a hardcoded `apply=True` on the sourceless one, which
    could therefore not be previewed at all. It rewrote ten `#: name:` headers in one
    2026-08-25 session when two had been shown to the user.

    That is the G-40 shape one layer up, and it is why these live at the CLI: a
    parameterized primitive tells you nothing about whether its caller asks."""

    GUID = "e3a6c595-914d-4809-bd6d-630b3758ca89"

    def _roster(self, tmp_path, monkeypatch):
        return TestArenaHeaderWriting._roster(self, tmp_path, monkeypatch, **{
            "45-exile": TestAdoptingArenaDeckNames._cored(
                TestAdoptingArenaDeckNames, "Exile Dividend", "45 The Exiles",
                guid=self.GUID)})

    def _name(self, d):
        return [ln for ln in (d / "45-exile" / "deck.txt").read_text(
            encoding="utf-8").splitlines() if ln.startswith("#: name:")][0]

    def _run(self, tmp_path, monkeypatch, *argv):
        monkeypatch.setattr("sys.argv", ["parse_matches.py", *argv,
                                         "--out", str(tmp_path / "m.csv")])
        return pm.main()

    # ---- sourceless reconcile: the path that could not be previewed at all -------

    def test_sourceless_sync_names_alone_writes_nothing(
            self, tmp_path, monkeypatch, capsys):
        d = self._roster(tmp_path, monkeypatch)
        self._run(tmp_path, monkeypatch, "--sync-names")
        out = capsys.readouterr().out
        assert "'The Exiles'" in out                       # the plan IS shown…
        assert "--apply" in out                            # …with how to take it
        assert self._name(d) == "#: name: Exile Dividend"  # …and nothing was written
        assert not list((d / "45-exile").glob("*.bak"))

    def test_sourceless_sync_names_with_apply_writes(self, tmp_path, monkeypatch):
        d = self._roster(tmp_path, monkeypatch)
        self._run(tmp_path, monkeypatch, "--sync-names", "--apply")
        assert self._name(d) == "#: name: The Exiles"
        assert list((d / "45-exile").glob("*.bak"))

    # ---- paste path -------------------------------------------------------------

    def _log(self, tmp_path):
        src = tmp_path / "s.log"
        src.write_text("\n".join([_setdeck(name="45 The Exiles", guid=self.GUID),
                                  _header(date="8/7/2026", time="7:33:25 AM"),
                                  _event()]), encoding="utf-8")
        return str(src)

    def test_paste_sync_names_alone_writes_nothing(self, tmp_path, monkeypatch):
        d = self._roster(tmp_path, monkeypatch)
        self._run(tmp_path, monkeypatch, self._log(tmp_path), "--sync-names")
        assert self._name(d) == "#: name: Exile Dividend"

    def test_paste_sync_names_with_apply_writes(self, tmp_path, monkeypatch):
        d = self._roster(tmp_path, monkeypatch)
        self._run(tmp_path, monkeypatch, self._log(tmp_path), "--sync-names", "--apply")
        assert self._name(d) == "#: name: The Exiles"

    def test_a_routine_apply_ingest_never_renames_a_deck(self, tmp_path, monkeypatch):
        """The other half of the conjunction, and the one a user hits by accident.
        `session.log --apply` is the ordinary ingest; it must not rewrite a deck's name
        as a side effect of recording a match, even though the paste contains the
        Arena name that would drive the rename."""
        d = self._roster(tmp_path, monkeypatch)
        self._run(tmp_path, monkeypatch, self._log(tmp_path), "--apply")
        assert self._name(d) == "#: name: Exile Dividend"


class TestPooledReads:
    """The per-deck split cannot reach the sample floor at this roster size, so the
    record needs a denominator that can."""

    def _rows(self, spec):
        return [{"Deck": d, "Result": r, "Event": e} for d, r, e in spec]

    def test_all_decks_pools_across_the_roster(self, capsys):
        pm.report(self._rows([("7", "W", "Play"), ("7", "L", "Play"),
                              ("45", "W", "Ladder")]))
        out = capsys.readouterr().out
        assert "ALL DECKS" in out
        assert "n=3 — 17 more for a read" in out

    def test_the_event_split_appears_only_when_there_is_more_than_one(self, capsys):
        pm.report(self._rows([("7", "W", "Play"), ("7", "L", "Play")]))
        one = capsys.readouterr().out
        assert "Ladder" not in one and "  Play" not in one
        pm.report(self._rows([("7", "W", "Play"), ("7", "L", "Ladder")]))
        assert "Ladder" in capsys.readouterr().out

    def test_pooling_still_refuses_a_small_sample(self, capsys):
        pm.report(self._rows([("7", "W", "Play")] * 5))
        out = capsys.readouterr().out
        assert "%" not in out.split("Pooled")[1].split("A pooled rate")[0]

    def test_a_reachable_sample_does_print_a_rate_and_interval(self, capsys):
        pm.report(self._rows([("7", "W", "Play")] * 12 + [("45", "L", "Play")] * 8))
        pooled = capsys.readouterr().out.split("Pooled")[1]
        assert "60%" in pooled and "95% CI" in pooled

    def test_the_pooled_caveat_is_always_printed(self, capsys):
        pm.report(self._rows([("7", "W", "Play")]))
        assert "never whether a deck is good" in capsys.readouterr().out


class TestHeaderSyncRidesAlong:
    """Header upkeep as a separate command is upkeep nobody runs (the G-53 shape), so
    the normal match flow performs it — quietly, and only when something changes."""

    PLAIN = TestArenaHeaderWriting.PLAIN

    def _roster(self, tmp_path, monkeypatch):
        return TestArenaHeaderWriting._roster(self, tmp_path, monkeypatch,
                                              **{"07-earths": self.PLAIN})

    def test_apply_writes_the_header_a_dry_run_does_not(self, tmp_path, monkeypatch):
        d = self._roster(tmp_path, monkeypatch)
        f = d / "07-earths" / "deck.txt"
        written, _ = pm.sync_headers(_setdeck(), apply=False, out=lambda *_a: None)
        assert written == 0 and "#: arena:" not in f.read_text(encoding="utf-8")
        written, _ = pm.sync_headers(_setdeck(), apply=True, out=lambda *_a: None)
        assert written == 1 and "#: arena:" in f.read_text(encoding="utf-8")

    def test_an_all_unchanged_roster_says_nothing(self, tmp_path, monkeypatch):
        """A routine re-ingest must not bury the match report under header noise."""
        self._roster(tmp_path, monkeypatch)
        pm.sync_headers(_setdeck(), apply=True, out=lambda *_a: None)
        said = []
        written, _ = pm.sync_headers(_setdeck(), apply=True, out=said.append)
        assert written == 0 and said == []

    def test_a_header_written_from_the_paste_resolves_that_pastes_matches(
            self, tmp_path, monkeypatch):
        """The ordering promise in main(): sync BEFORE the mapping is built. An Arena
        name with NO deck-number prefix is resolvable only through its header — via the
        GUID here, exactly a client-side rename's shape — so if the header landed after
        the mapping was read, this paste's own match would stay unattributed."""
        self._roster(tmp_path, monkeypatch)
        renamed = _setdeck(name="Earth's Finest")             # no leading number
        pm.sync_headers(_setdeck(), apply=True, out=lambda *_a: None)   # learn the GUID
        pm.sync_headers(renamed, apply=True, out=lambda *_a: None)      # then the rename
        assert pm.resolve_deck("Earth's Finest",
                               "e3a6c595-914d-4809-bd6d-630b3758ca89",
                               pm.arena_deck_map(), pm.deck_ids())[0] == "7"

    def test_a_conflict_is_reported_and_nothing_written(self, tmp_path, monkeypatch):
        d = self._roster(tmp_path, monkeypatch)
        log = "\n".join([_setdeck(guid="g-a", name="07 Earth’s Mightiest"),
                         _setdeck(guid="g-b", name="07 Earth’s Mightiest (old)")])
        said = []
        written, _ = pm.sync_headers(log, apply=True, out=said.append)
        assert written == 0
        assert any("resolve by hand" in s for s in said)
        assert "#: arena:" not in (d / "07-earths" / "deck.txt").read_text(encoding="utf-8")

    def test_a_summaries_only_paste_syncs_headers_and_exits_cleanly(
            self, tmp_path, monkeypatch, capsys):
        """The --map-decks extraction shape fed to the NORMAL command: no matches at all.
        The first integration ran the no-matches bailout before the sync, so this exact
        paste died with 'check that Detailed Logs is enabled' — a misleading error about
        a setting that was fine — and the headers it carried were never written."""
        import sys as _sys
        d = self._roster(tmp_path, monkeypatch)
        log_file = tmp_path / "summaries.log"
        log_file.write_text(_setdeck() + "\n", encoding="utf-8")
        monkeypatch.setattr(_sys, "argv",
                            ["parse_matches.py", str(log_file), "--apply",
                             "--out", str(tmp_path / "m.csv")])
        assert pm.main() == 0
        assert "#: arena:" in (d / "07-earths" / "deck.txt").read_text(encoding="utf-8")
        assert "deck summaries only" in capsys.readouterr().out


class TestResolveDeck:
    """Arena deck name -> repo deck id. The name-prefix step ASSIGNS data from a naming
    convention, so its bounds are the load-bearing part."""

    KNOWN = {"7", "19", "19b", "45"}

    def test_the_arena_header_wins_over_the_prefix(self):
        mapping = {"07 earth’s mightiest": "45"}      # deliberately contradictory
        assert pm.resolve_deck("07 Earth’s Mightiest", "", mapping, self.KNOWN) == \
            ("45", "#: arena: header")

    def test_the_guid_resolves_even_when_the_deck_was_renamed_in_arena(self):
        mapping = {"e3a6c595": "7"}
        assert pm.resolve_deck("Totally Different Name", "E3A6C595",
                               mapping, self.KNOWN)[0] == "7"

    def test_a_zero_padded_prefix_resolves_to_the_unpadded_deck_id(self):
        assert pm.resolve_deck("07 Earth’s Mightiest", "", {}, self.KNOWN) == \
            ("7", "name prefix")

    def test_the_prefix_does_not_swallow_the_first_word_as_a_variant_letter(self):
        """`^\\s*0*(\\d+)\\s*([a-z]?)` with re.I read "07 Earth’s…" as deck "7e" — the
        letter has to be case-sensitive AND adjacent to the number."""
        assert pm.resolve_deck("07 Earth’s Mightiest", "", {}, self.KNOWN | {"7e"})[0] == "7"

    def test_a_variant_letter_is_kept_when_it_really_is_adjacent(self):
        assert pm.resolve_deck("19b GW Chocobo", "", {}, self.KNOWN) == ("19b", "name prefix")

    def test_a_prefix_naming_no_real_deck_resolves_to_nothing(self):
        """An unattributed match is a visible gap; a wrongly attributed one is a
        fabricated win rate. Blank is the only safe direction."""
        assert pm.resolve_deck("88 Not A Deck", "", {}, self.KNOWN) == ("", "")
        assert pm.resolve_deck("Some Precon", "", {}, self.KNOWN) == ("", "")

    def test_a_leading_year_is_not_a_deck_id(self):
        assert pm.resolve_deck("2026 Ladder Pile", "", {}, self.KNOWN) == ("", "")


class TestManualEntry:
    """`--add`: the hand-entered path for matches Player.log cannot see — a phone game,
    the opponent's archetype, play/draw, why a loss happened."""

    def test_the_minimal_line_is_deck_and_result(self):
        rows, warns = pm.parse_manual("49 W", deck_ids={"49"}, today="2026-08-20")
        assert warns == []
        assert rows[0]["Deck"] == "49" and rows[0]["Result"] == "W"
        assert rows[0]["Date"] == "2026-08-20"
        assert rows[0]["Event"] == "Play"

    def test_every_optional_field_round_trips(self):
        rows, warns = pm.parse_manual(
            '19 L opp="Azorius Control" why=slow play=draw note="kept a 2-lander"',
            deck_ids={"19"}, today="2026-08-20")
        assert warns == []
        r = rows[0]
        assert r["Opponent Archetype"] == "azorius-control"
        assert r["Loss Reason"] == "slow"
        assert r["On Play"] == "draw"
        assert r["Note"] == "kept a 2-lander"

    def test_archetype_spellings_collapse_to_one_key(self):
        """The whole reason to normalize: three spellings of one deck must COUNT as one,
        or each lands under the read floor and the breakdown says nothing."""
        rows, _ = pm.parse_manual("49 W opp='Mono Red'\n49 L opp=mono-red\n49 W opp='MONO  RED'",
                                  deck_ids={"49"}, today="2026-08-20")
        assert {r["Opponent Archetype"] for r in rows} == {"mono-red"}

    def test_an_unknown_deck_is_refused(self):
        """A phantom deck id would appear in --report as a deck no file backs."""
        rows, warns = pm.parse_manual("99 W", deck_ids={"49"}, today="2026-08-20")
        assert rows == []
        assert any("no deck '99'" in w for w in warns)

    def test_a_loss_reason_on_a_win_is_refused(self):
        rows, warns = pm.parse_manual("49 W why=flood", deck_ids={"49"}, today="2026-08-20")
        assert rows == []
        assert any("has no reading" in w for w in warns)

    def test_an_unknown_reason_is_warned_but_still_recorded(self):
        """Asymmetric on purpose: the vocabulary is a guess, and losing a real match to
        protect it is the worse trade."""
        rows, warns = pm.parse_manual("49 L why=banana", deck_ids={"49"}, today="2026-08-20")
        assert len(rows) == 1 and rows[0]["Loss Reason"] == "banana"
        assert any("not in the vocabulary" in w for w in warns)

    def test_ids_are_unique_against_the_existing_record(self):
        """Dedup for the LOG path is by Arena matchId; a hand row has none, so the
        generated id must not collide with one already stored."""
        rows, _ = pm.parse_manual("49 W\n49 L", deck_ids={"49"}, today="2026-08-20",
                                  existing_ids={"manual-20260820-01"})
        ids = [r["Match ID"] for r in rows]
        assert ids == ["manual-20260820-02", "manual-20260820-03"]
        assert len(set(ids)) == 2

    def test_blank_lines_and_comments_are_skipped(self):
        rows, warns = pm.parse_manual("\n# a session\n\n49 W\n", deck_ids={"49"},
                                      today="2026-08-20")
        assert len(rows) == 1 and warns == []

    def test_a_manual_row_fills_only_columns_the_log_cannot(self):
        """The four hand columns must never masquerade as log-derived data: a manual row
        leaves the Arena-sourced cells BLANK rather than inventing them."""
        rows, _ = pm.parse_manual("49 W opp=mono-red", deck_ids={"49"}, today="2026-08-20")
        r = rows[0]
        for col in ("Arena Deck", "Arena Deck ID", "My Avatar", "Opponent Avatar",
                    "Games Won", "Games Lost", "Reason", "Ended By",
                    *pm.LOG_DETAIL_COLUMNS):
            assert r[col] == "", f"{col} should be blank on a hand-entered row"
        assert set(r) == set(pm.HEADER)


class TestTheDashboardFormAndTheCliAgree:
    """The published page emits `--add` lines and the CLI parses them. Nothing else
    connects the two, so the SHAPE of that line is a contract — and it is exactly the
    kind that rots silently, because the page is built by a different module and a
    malformed line only shows up as a warning on someone's next paste."""

    def test_the_line_the_form_builds_parses_with_no_warnings(self):
        """Byte-for-byte the string `logLine()` produces for a fully-populated match."""
        line = ('49 L opp="Mono Red" why=flood play=draw date=2026-08-20 '
                'note="kept a greedy 3-lander"')
        rows, warns = pm.parse_manual(line, deck_ids={"49"})
        assert warns == []
        r = rows[0]
        assert (r["Deck"], r["Result"], r["Opponent Archetype"], r["Loss Reason"],
                r["On Play"], r["Date"]) == ("49", "L", "mono-red", "flood", "draw",
                                             "2026-08-20")
        assert r["Note"] == "kept a greedy 3-lander"

    def test_the_forms_dropdown_reads_the_cli_vocabulary_not_a_copy(self):
        import build_dashboard
        assert build_dashboard._loss_reasons() == pm.LOSS_REASONS
        assert "flood" in build_dashboard._loss_reasons()


class TestAnnotation:
    """`--annotate`: fill the hand-only columns on matches the LOG already recorded.

    The reason this exists rather than reusing `--add`: a match Arena logged already has
    a row. Adding it again would DOUBLE-COUNT exactly the matches you cared enough to
    annotate, and `--add` cannot dedupe because a hand row has no Arena matchId."""

    def _rows(self):
        return [dict(zip(pm.HEADER, ["2026-08-20", "abc123", "49", "", "", "", "Play",
                                     "L", "", "", "", "", "", "", "", "", ""]))]

    def test_it_updates_in_place_and_never_appends(self, tmp_path):
        csvp = tmp_path / "m.csv"
        pm.write_matches(self._rows(), str(csvp))
        pm.annotate('abc123 opp="Mono Red" why=flood play=draw', str(csvp), apply=True)
        out = pm.load_matches(str(csvp))
        assert len(out) == 1, "annotate must UPDATE the row, not add a second one"
        assert out[0]["Opponent Archetype"] == "mono-red"
        assert out[0]["Loss Reason"] == "flood"
        assert out[0]["On Play"] == "draw"

    def test_it_leaves_every_log_sourced_column_alone(self, tmp_path):
        csvp = tmp_path / "m.csv"
        pm.write_matches(self._rows(), str(csvp))
        pm.annotate("abc123 opp=mono-red", str(csvp), apply=True)
        r = pm.load_matches(str(csvp))[0]
        assert (r["Deck"], r["Result"], r["Date"], r["Event"]) == ("49", "L", "2026-08-20", "Play")

    def test_it_is_idempotent(self, tmp_path):
        csvp = tmp_path / "m.csv"
        pm.write_matches(self._rows(), str(csvp))
        pm.annotate("abc123 why=flood", str(csvp), apply=True)
        first = pm.load_matches(str(csvp))
        pm.annotate("abc123 why=flood", str(csvp), apply=True)
        assert pm.load_matches(str(csvp)) == first

    def test_an_unknown_id_changes_nothing(self, tmp_path):
        """A mistyped id must not report success having done nothing."""
        csvp = tmp_path / "m.csv"
        pm.write_matches(self._rows(), str(csvp))
        pm.annotate("nope opp=mono-red", str(csvp), apply=True)
        assert pm.load_matches(str(csvp))[0]["Opponent Archetype"] == ""

    def test_a_why_on_a_non_loss_is_dropped_but_the_rest_lands(self, tmp_path):
        csvp = tmp_path / "m.csv"
        rows = self._rows()
        rows[0]["Result"] = "W"
        pm.write_matches(rows, str(csvp))
        pm.annotate("abc123 opp=mono-red why=flood", str(csvp), apply=True)
        r = pm.load_matches(str(csvp))[0]
        assert r["Loss Reason"] == "" and r["Opponent Archetype"] == "mono-red"

    def test_an_empty_value_clears_the_field(self, tmp_path):
        """Correcting a wrong annotation must be possible without editing the CSV."""
        csvp = tmp_path / "m.csv"
        pm.write_matches(self._rows(), str(csvp))
        pm.annotate("abc123 opp=mono-red why=flood", str(csvp), apply=True)
        pm.annotate("abc123 opp= why=", str(csvp), apply=True)
        r = pm.load_matches(str(csvp))[0]
        assert r["Opponent Archetype"] == "" and r["Loss Reason"] == ""

    def test_deck_result_and_date_are_not_annotatable(self, tmp_path):
        """They come from the log. Accepting them here would create a second, silent
        way to state a result — two writers for one fact."""
        pairs, warns = pm.parse_annotations("abc123 deck=12 result=W")
        assert pairs == []
        assert any("not editable here" in w for w in warns)

    def test_the_line_the_page_emits_parses_exactly(self):
        """Byte-for-byte what `annoLine()` produces. Nothing else connects the published
        page to this parser, so the line's SHAPE is a contract that rots silently."""
        line = 'b48ecdfd-60a1-49a2-940b-96e673182aa5 opp="Mono Red" why=flood play=draw'
        pairs, warns = pm.parse_annotations(line)
        assert warns == []
        mid, fields = pairs[0]
        assert mid == "b48ecdfd-60a1-49a2-940b-96e673182aa5"
        assert fields == {"Opponent Archetype": "mono-red", "Loss Reason": "flood",
                          "On Play": "draw"}


class TestIngestWatermark:
    """The transport problem, not a data problem.

    `Player.log` and the rolling `arena.log` archive are never consumed — deliberately,
    because they are what makes re-ingest and `--annotate` possible — so every extraction
    re-emits the whole history. Measured: a 280-line paste whose large majority was
    already-recorded matches from 08/07-08/23, and a 6-match paste of which 2 were
    already in. The parser deduped correctly both times; the cost is that the lines are
    carried, read and discarded."""

    def _csv(self, tmp_path, rows):
        p = tmp_path / "m.csv"
        with open(p, "w", newline="", encoding="utf-8") as fh:
            fh.write(",".join(pm.HEADER) + "\n")
            for r in rows:
                fh.write(",".join((r.get(c) or "") for c in pm.HEADER) + "\n")
        return str(p)

    def test_the_watermark_is_the_newest_logged_date(self, tmp_path):
        p = self._csv(tmp_path, [{"Date": "2026-08-07", "Match ID": "a", "Result": "W"},
                                 {"Date": "2026-08-25", "Match ID": "b", "Result": "L"},
                                 {"Date": "2026-08-19", "Match ID": "c", "Result": "W"}])
        assert pm.ingest_watermark(p) == ("2026-08-25", 3)

    def test_a_HAND_row_can_never_advance_the_watermark(self, tmp_path):
        """A `--add` row (a phone game the desktop log never saw) carries the id
        `parse_manual` stamps (`manual-YYYYMMDD-NN`) and a user-supplied date. Letting one
        set the watermark would filter out LOG matches that were never ingested —
        silently, and forever. The fixture uses the WRITER's real id shape: the old one
        used a blank id, which the writer never produces, so the guard it pinned never
        fired on a real row (BS8-03)."""
        p = self._csv(tmp_path, [{"Date": "2026-08-07", "Match ID": "a", "Result": "W"},
                                 {"Date": "2026-12-31", "Match ID": "manual-20261231-01",
                                  "Result": "L"}])
        assert pm.ingest_watermark(p) == ("2026-08-07", 1)

    def test_the_fixture_uses_the_id_shape_the_writer_stamps(self):
        """Pins the fixture to the writer: if `parse_manual`'s prefix ever changes, this
        fails rather than letting the watermark test go vacuous again."""
        assert pm.is_manual_id(f"{pm.MANUAL_ID_PREFIX}20261231-01")
        assert not pm.is_manual_id("a1b2c3")
        assert not pm.is_manual_id("")

    def test_no_logged_rows_yet_reports_no_watermark(self, tmp_path):
        assert pm.ingest_watermark(self._csv(tmp_path, [])) == ("", 0)


class TestFilterSince:
    def test_it_keeps_the_cutoff_DAY(self):
        """Inclusive on purpose: a day routinely holds both ingested and un-ingested
        matches, so `> cutoff` would drop a real match whose neighbours happened to be
        recorded first. The overlap costs nothing — dedup is on matchId."""
        text = "\n".join([_header(date="8/24/2026"), _event(match_id="old"),
                          _header(date="8/25/2026"), _event(match_id="new")])
        kept, dropped = pm.filter_since(text, "2026-08-25")
        assert "new" in kept and "old" not in kept
        assert dropped == 2

    def test_the_undated_JSON_blob_follows_its_header(self):
        """The `{...finalMatchResult...}` line carries no date prefix. It must inherit the
        `Match to` header above it — the header it belongs to — or a kept match loses its
        result and a dropped one keeps it."""
        text = "\n".join([_header(date="8/24/2026"), _event(match_id="old")])
        kept, _ = pm.filter_since(text, "2026-08-25")
        assert "old" not in kept and kept.strip() == ""

    def test_a_setdeck_line_is_dated_by_its_OWN_LastPlayed(self):
        """EventSetDeckV3 PRECEDES the matches it explains, so inheriting a neighbour's
        date would misfile it by a whole session — and losing it un-attributes every
        match in that session."""
        old = _setdeck(name="07 Old", when="2026-08-07T07:33:23.850462-05:00")
        new = _setdeck(name="31 New", when="2026-08-25T07:43:01.617881-05:00")
        kept, _ = pm.filter_since(old + "\n" + new, "2026-08-25")
        assert "31 New" in kept and "07 Old" not in kept

    def test_order_is_preserved_and_never_sorted(self):
        """`resolve_matches` walks the log IN ORDER and pairs each result with the most
        recent `Match to` header — the only place the seat appears. Re-ordering would
        mis-attribute every W/L, so this filters lines out and never moves one."""
        lines = [_header(date="8/25/2026"), _event(match_id="m1"),
                 _header(date="8/25/2026"), _event(match_id="m2")]
        kept, dropped = pm.filter_since("\n".join(lines), "2026-08-25")
        assert dropped == 0
        assert kept.splitlines() == lines

    def test_an_undatable_line_before_any_date_is_KEPT(self):
        """Dropping what cannot be dated would be guessing in the destructive direction,
        and this is a convenience over a record that is already correct."""
        kept, dropped = pm.filter_since("some preamble\n" + _header(date="8/25/2026"),
                                        "2026-08-25")
        assert "some preamble" in kept and dropped == 0

    def test_filtering_does_not_change_what_survives(self):
        """The whole safety claim: a filtered paste parses to the SAME matches as the
        unfiltered one, minus the ones already recorded."""
        text = "\n".join([_header(date="8/25/2026"), _event(match_id="keep", my_team=2,
                                                            winner=1)])
        kept, _ = pm.filter_since(text, "2026-08-25")
        a, _wa = pm.parse_log(text)
        b, _wb = pm.parse_log(kept)
        assert [r["Match ID"] for r in a] == [r["Match ID"] for r in b] == ["keep"]
        assert a[0]["Result"] == b[0]["Result"]


class TestManualDeckIdIsNormalized:
    def test_a_zero_padded_id_is_accepted(self):
        """BS8-17 / G-82: `06 L` was refused while `deck.py stats 06` worked."""
        rows, warnings = pm.parse_manual("06 L", deck_ids={"6", "19b"})
        assert warnings == []

    def test_a_padded_id_is_STORED_canonical(self):
        """BS11-33: accepting `06` and then writing it verbatim split one deck across two
        `report` rows ("06" and "6") and made `load_match_counts` miss it entirely."""
        rows, _w = pm.parse_manual("06 L\n19B W", deck_ids={"6", "19b"})
        assert [r["Deck"] for r in rows] == ["6", "19b"]

    def test_an_unknown_id_is_still_refused(self):
        rows, warnings = pm.parse_manual("999 L", deck_ids={"6"})
        assert rows == [] and "no deck" in warnings[0]


class TestLogDeckFlagIsValidated:
    """BS8-23: `--deck <id>` tags the WHOLE paste, and an unknown id would appear in
    `--report` as a deck nobody can open. `--add` / `--annotate` refuse one for exactly
    that reason (G-74); the log path that tags every row did not."""

    def test_an_unknown_id_exits_nonzero_before_parsing(self, tmp_path):
        import subprocess
        import sys
        empty = tmp_path / "log.txt"
        empty.write_text("", encoding="utf-8")
        r = subprocess.run([sys.executable, "scripts/parse_matches.py", "--deck", "999",
                            str(empty)], capture_output=True, text=True, timeout=120)
        assert r.returncode == 1
        assert "no deck with that id" in (r.stdout + r.stderr)

    def test_a_padded_real_id_is_accepted(self, tmp_path):
        import subprocess
        import sys
        empty = tmp_path / "log.txt"
        empty.write_text("", encoding="utf-8")
        r = subprocess.run([sys.executable, "scripts/parse_matches.py", "--deck", "06",
                            str(empty)], capture_output=True, text=True, timeout=120)
        assert "no deck with that id" not in (r.stdout + r.stderr)


# ── The play-by-play (2026-09-27): `scripts/mtga_extract.sh` + `[MTGA-GAME]` lines ──
#
# The fixtures below are built from the shapes Arena actually wrote, read off a real
# Player.log on 2026-09-27 (key order, spacing, `systemSeatIds`, a `mulliganCount` that
# is ABSENT rather than 0 when nobody mulliganed, `name` as a numeric localisation id).
# The grpIds are real Arena ids so a live Scryfall lookup would name them; the tests
# never make one.

import os as _os
import subprocess as _sp

_EXTRACT = _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))),
                         "scripts", "mtga_extract.sh")


def _gre(seats, gsm):
    return json.dumps({"transactionId": "t", "requestId": 1, "timestamp": "1790520582977",
                       "greToClientEvent": {"greToClientMessages": [
                           {"type": "GREMessageType_GameStateMessage", "systemSeatIds": seats,
                            "msgId": 1, "gameStateId": 1, "gameStateMessage": gsm}]}},
                      separators=(", ", ": "))


def _obj(iid, grp, owner, types, colours=(), vis="Visibility_Public"):
    o = {"instanceId": iid, "grpId": grp, "type": "GameObjectType_Card", "zoneId": 28,
         "visibility": vis, "ownerSeatId": owner, "controllerSeatId": owner,
         "cardTypes": list(types)}
    if colours:
        o["color"] = list(colours)
    o.update({"name": 1000 + iid, "overlayGrpId": grp})
    if "CardType_Creature" in types:
        o.update({"power": {"value": 2}, "toughness": {"value": 2}})
    o["uniqueAbilities"] = [{"id": 1, "grpId": 1001}]
    return o


def _players(mull=None, life=(20, 20)):
    out = []
    for s in (1, 2):
        p = {"lifeTotal": life[s - 1], "systemSeatNumber": s,
             "status": "PlayerStatus_InGame", "maxHandSize": 7}
        if mull and mull.get(s):
            p["mulliganCount"] = mull[s]
        p.update({"teamId": s, "timerIds": [1, 2], "controllerSeatId": s,
                  "controllerType": "ControllerType_Player", "startingLifeTotal": 20})
        out.append(p)
    return out


def _ginfo(mid, results=None):
    g = {"matchID": mid, "gameNumber": 1, "stage": "GameStage_Play",
         "type": "GameType_Duel", "mulliganType": "MulliganType_London",
         "deckConstraintInfo": {"minDeckSize": 60}}
    if results:
        g["results"] = results
    return g


RED_GREEN = ["CardColor_Red", "CardColor_Green"]
OPP_CARDS = [(95779, ["CardType_Land"], []),                 # Blossoming Sands
             (97950, ["CardType_Creature"], RED_GREEN),      # Kraven, Proud Predator
             (88001, ["CardType_Instant"], ["CardColor_Blue"])]


def _played(mid="m-1", my_seat=2, first=1, last_turn=14, winner=2, mull=None,
            finished=True, opp_cards=OPP_CARDS):
    """One match as the log holds it: header, play-by-play, result."""
    opp = 3 - my_seat
    lines = [_header(date="9/27/2026", time="9:50:18 AM"),
             _gre([my_seat], {"type": "GameStateType_Full", "gameInfo": _ginfo(mid),
                              "players": _players(), "turnInfo": {"decisionPlayer": first},
                              "gameObjects": [_obj(160, 105179, my_seat, ["CardType_Land"],
                                                   vis="Visibility_Private")]}),
             _gre([1, 2], {"type": "GameStateType_Diff", "players": _players(mull),
                           "turnInfo": {"phase": "Phase_Beginning", "step": "Step_Upkeep",
                                        "turnNumber": 1, "activePlayer": first,
                                        "priorityPlayer": first, "decisionPlayer": first}}),
             _gre([my_seat], {"type": "GameStateType_Diff",
                              "turnInfo": {"turnNumber": last_turn - 1, "activePlayer": opp},
                              "gameObjects": [_obj(200 + i, g, opp, t, c)
                                              for i, (g, t, c) in enumerate(opp_cards)]})]
    if finished:
        res = [{"scope": "MatchScope_Game", "result": "ResultType_WinLoss",
                "winningTeamId": winner, "reason": "ResultReason_Concede"}]
        lines.append(_gre([my_seat], {"type": "GameStateType_Full",
                                      "gameInfo": _ginfo(mid, res),
                                      "players": _players(mull, (20, 7)),
                                      "turnInfo": {"turnNumber": last_turn,
                                                   "activePlayer": opp}}))
        lines += [_header(date="9/27/2026", time="9:55:50 AM"),
                  _event(match_id=mid, my_team=my_seat, winner=winner,
                         games=((winner,),), ended_by="ResultReason_Concede")]
    return lines


def _extract(tmp_path, lines):
    log = tmp_path / "Player.log"
    log.write_text("\n".join(lines) + "\n", encoding="utf-8")
    r = _sp.run(["sh", _EXTRACT, str(log)], capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr
    return r.stdout


class TestTheExtractor:
    """`scripts/mtga_extract.sh` runs on the Mac, where nothing can be debugged after the
    fact — a wrong summary there is a silent gap in every later paste."""

    def test_one_game_line_per_finished_game_with_the_facts(self, tmp_path):
        out = _extract(tmp_path, _played(my_seat=2, first=1, mull={2: 1}))
        games = [ln for ln in out.splitlines() if ln.startswith(pm.GAME_FACT_PREFIX)]
        assert len(games) == 1
        fact = pm.parse_game_facts(out)[0]["m-1"][0]
        assert (fact["seat"], fact["first"], fact["turns"]) == (2, 1, 14)
        assert fact["mulligans"] == {"1": 0, "2": 1}       # absent in the log = 0
        assert (fact["winner"], fact["reason"]) == (2, "Concede")
        assert fact["cards"] == ["2:105179:L", "1:95779:L", "1:97950:RG", "1:88001:U"]
        assert games[0].startswith("[MTGA-GAME]9/27/2026 9:50:18 AM: ")

    def test_the_match_lines_pass_through_and_the_play_by_play_does_not(self, tmp_path):
        out = _extract(tmp_path, [_setdeck(when="2026-09-27T09:50:10.66422-05:00")]
                       + _played())
        assert "GREMessageType_GameStateMessage" not in out
        assert "EventSetDeckV3" in out and '"finalMatchResult"' in out
        rows, warnings = pm.parse_log(out)
        assert warnings == [] and [r["Result"] for r in rows] == ["W"]

    def test_an_unfinished_game_writes_no_line(self, tmp_path):
        """A game still in progress when the 15-minute snapshot runs must not leave a
        half-summary in the archive — the finished one would then be a second line."""
        out = _extract(tmp_path, _played(finished=False))
        assert pm.GAME_FACT_PREFIX not in out

    def test_two_matches_keep_their_own_seats_and_cards(self, tmp_path):
        out = _extract(tmp_path, _played("m-1", my_seat=2, first=1)
                       + _played("m-2", my_seat=1, first=1,
                                 opp_cards=[(77001, ["CardType_Creature"], ["CardColor_White"])]))
        facts, _w = pm.parse_game_facts(out)
        assert (facts["m-1"][0]["seat"], facts["m-2"][0]["seat"]) == (2, 1)
        assert facts["m-2"][0]["cards"][-1] == "2:77001:W"


class TestGameDetails:
    GAME = {"matchId": "m-1", "game": 1, "seat": 2, "first": 1, "turns": 14, "winner": 2,
            "mulligans": {"1": 0, "2": 1}, "teams": {"1": 1, "2": 2},
            "cards": ["2:105179:L", "1:95779:L", "1:97950:RG", "1:88001:U"]}

    def test_seat_two_after_seat_one_went_first_is_the_draw(self):
        f, problem = pm.match_details([self.GAME], {97950: "Kraven, Proud Predator"})
        assert problem is None
        assert f["On Play"] == "draw"
        assert (f["My Mulligans"], f["Opp Mulligans"], f["Turns"]) == ("1", "0", "14")
        # Colours come from NONLAND cards only, in WUBRG order; lands carry none.
        assert f["Opponent Colors"] == "URG"
        # Only the OPPONENT's cards, first-seen order, unnamed ones kept as #<id>.
        assert f["Opponent Cards"] == "#95779; Kraven, Proud Predator; #88001"

    def test_a_face_down_object_is_not_a_card(self):
        """Seen in the first real log: an opponent object with grpId 3 (face-down)."""
        f, _p = pm.match_details([dict(self.GAME, cards=self.GAME["cards"] + ["1:3:"])])
        assert "#3" not in f["Opponent Cards"]

    def test_no_seat_means_no_details_rather_than_a_guess(self):
        f, problem = pm.match_details([dict(self.GAME, seat=0)])
        assert f == {} and "seat" in problem

    def test_several_games_join_per_game(self):
        g2 = dict(self.GAME, game=2, first=2, turns=9, mulligans={"1": 1, "2": 0})
        f, _p = pm.match_details([self.GAME, g2])
        assert (f["My Mulligans"], f["Opp Mulligans"], f["Turns"]) == ("1/0", "0/1", "14/9")
        assert f["On Play"] == "draw"                 # game 1's die roll

    def test_a_repeated_line_counts_once_and_a_cut_line_warns(self):
        line = "[MTGA-GAME]9/27/2026 9:50:18 AM: " + json.dumps(self.GAME)
        facts, warnings = pm.parse_game_facts("\n".join([line, line, line[:60]]))
        assert len(facts["m-1"]) == 1
        assert len(warnings) == 1 and "truncated" in warnings[0]

    def test_on_play_typed_by_hand_is_kept_and_the_disagreement_reported(self):
        row = {"Match ID": "m-1", "On Play": "play", "Opponent Cards": "#97950"}
        changes, orphans, notes = pm.apply_game_details(
            {"m-1": row}, {"m-1": [self.GAME]}, {97950: "Kraven, Proud Predator"})
        assert row["On Play"] == "play"
        assert "kept yours" in notes[0]
        # The derived columns ARE recomputed — a placeholder becomes the name.
        assert "Kraven, Proud Predator" in row["Opponent Cards"]
        assert orphans == 0 and changes and "On Play" not in changes[0][2]

    def test_a_game_with_no_recorded_match_waits(self):
        _c, orphans, _n = pm.apply_game_details({}, {"m-1": [self.GAME]}, {})
        assert orphans == 1


class TestGameDetailsThroughMain:
    """Driven through `main()` (G-40): the fill has to happen on the path a user runs,
    including for a match an EARLIER run already recorded — that is the backfill."""

    def _run(self, tmp_path, monkeypatch, capsys, lines, *flags, lookup=None):
        calls = []

        def fake(grp):
            calls.append(grp)
            if lookup == "down":
                import scryfall
                raise scryfall.ScryfallUnavailable("offline")
            return {95779: "Blossoming Sands", 97950: "Kraven, Proud Predator"}.get(grp)
        monkeypatch.setattr(pm, "_scryfall_arena_name", fake)
        src = tmp_path / "s.log"
        src.write_text(_extract(tmp_path, lines), encoding="utf-8")
        monkeypatch.setattr("sys.argv", ["parse_matches.py", str(src),
                                         "--out", str(tmp_path / "m.csv"), *flags])
        assert pm.main() == 0
        return capsys.readouterr().out, calls

    def test_a_new_match_is_written_with_its_details(self, tmp_path, monkeypatch, capsys):
        out, _c = self._run(tmp_path, monkeypatch, capsys, _played(), "--apply")
        row = pm.load_matches(str(tmp_path / "m.csv"))[0]
        assert row["On Play"] == "draw" and row["Turns"] == "14"
        assert row["Opponent Cards"] == "Blossoming Sands; Kraven, Proud Predator; #88001"
        assert "on the draw" in out and "Kraven" in out
        cache = (tmp_path / "arena-cards.csv").read_text(encoding="utf-8")
        assert "97950" in cache and "88001" not in cache     # a miss is not cached

    def test_the_dry_run_writes_neither_file(self, tmp_path, monkeypatch, capsys):
        self._run(tmp_path, monkeypatch, capsys, _played())
        assert not (tmp_path / "m.csv").exists()
        assert not (tmp_path / "arena-cards.csv").exists()

    def test_a_recorded_match_is_backfilled(self, tmp_path, monkeypatch, capsys):
        csvp = tmp_path / "m.csv"
        pm.write_matches([{"Date": "2026-09-27", "Match ID": "m-1", "Deck": "21",
                           "Result": "W"}], str(csvp))
        out, _c = self._run(tmp_path, monkeypatch, capsys, _played(), "--apply")
        rows = pm.load_matches(str(csvp))
        assert len(rows) == 1 and rows[0]["Opponent Colors"] == "URG"
        assert "filled on 1 match(es) already recorded" in out

    def test_the_cache_is_read_before_scryfall(self, tmp_path, monkeypatch, capsys):
        pm.write_arena_cards({95779: "Blossoming Sands", 97950: "Kraven, Proud Predator"},
                             str(tmp_path / "arena-cards.csv"))
        _out, calls = self._run(tmp_path, monkeypatch, capsys, _played())
        assert calls == [88001]

    def test_an_outage_writes_placeholders_and_says_so(self, tmp_path, monkeypatch, capsys):
        out, _c = self._run(tmp_path, monkeypatch, capsys, _played(), "--apply",
                            lookup="down")
        row = pm.load_matches(str(tmp_path / "m.csv"))[0]
        assert row["Opponent Cards"] == "#95779; #97950; #88001"
        assert "Scryfall unavailable" in out


class TestGameLinesAndTheRestOfTheParser:
    def test_the_since_filter_dates_a_game_line_by_its_own_stamp(self):
        old = '[MTGA-GAME]9/20/2026 9:00:00 AM: {"matchId": "old"}'
        new = '[MTGA-GAME]9/27/2026 9:00:00 AM: {"matchId": "new"}'
        kept, dropped = pm.filter_since("\n".join([old, new]), "2026-09-25")
        assert dropped == 1 and "new" in kept and "old" not in kept

    def test_the_previous_header_still_migrates(self, tmp_path):
        """Five columns were appended; a matches.csv written before them must be
        rewritten, not refused as a foreign schema."""
        csvp = tmp_path / "m.csv"
        old = pm.HEADER[:pm.HEADER.index("Note") + 1]
        csvp.write_text(",".join(old) + "\n2026-09-27,m-1" + "," * (len(old) - 2) + "\n",
                        encoding="utf-8")
        pm.write_matches(pm.load_matches(str(csvp)), str(csvp))
        assert csvp.read_text(encoding="utf-8").splitlines()[0] == ",".join(pm.HEADER)


class TestTheSkillCarriesTheExtractorVerbatim:
    """The Mac has no checkout, so /log-matches ships the extractor as a paste-in block.
    Two copies of one program is the drift shape this repo keeps paying for (K-09,
    G-70) — so the copy is pinned byte-for-byte to the file the tests exercise."""

    def test_the_embedded_copy_matches_the_script(self):
        root = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
        doc = open(_os.path.join(root, ".claude", "commands", "log-matches.md"),
                   encoding="utf-8").read()
        start = "cat > ~/mtga-logs/extract.sh <<'EXTRACT_EOF'\n"
        assert start in doc, "the install block for extract.sh is missing"
        body = doc.split(start, 1)[1].split("\nEXTRACT_EOF\n", 1)[0] + "\n"
        assert body == open(_EXTRACT, encoding="utf-8").read()


# ── 2026-09-27 follow-ups from the first real play-by-play run (items 1, 4, 5, 6) ──

def _copy(guid, updated, name="07 Earth’s Mightiest", played="2026-08-07T07:33:23.850462-05:00"):
    """A full (uncut) deck selection whose LastUpdated is `updated`."""
    return _setdeck(name=name, guid=guid, when=played, cut=0).replace(
        "2026-07-21T08:41:23.805305-05:00", updated)


class TestTheNewestSameNamedCopyWins:
    """Item 6. The owner replaces a deck by deleting it in Arena and importing the new
    version as a NEW deck, so the client can hold several same-named copies and the newest
    is the correct one. Deck 58 carried three and warned on every ingest."""

    def _roster(self, tmp_path, monkeypatch, **decks):
        return TestArenaHeaderWriting._roster(self, tmp_path, monkeypatch, **decks)

    PLAIN = TestArenaHeaderWriting.PLAIN

    def test_the_most_recently_updated_copy_is_written(self, tmp_path, monkeypatch):
        d = self._roster(tmp_path, monkeypatch, **{"07-earths": self.PLAIN})
        log = "\n".join([_copy("g-old", "2026-09-11T18:04:56.659224-05:00"),
                         _copy("g-new", "2026-09-21T18:34:05.386356-05:00"),
                         _copy("g-mid", "2026-09-20T16:03:47.72441-05:00")])
        said = []
        written, plan = pm.map_decks(log, apply=True, out=said.append)
        assert written == 1 and [p[3] for p in plan] == ["add"]
        body = (d / "07-earths" / "deck.txt").read_text(encoding="utf-8")
        assert "#: arena: 07 Earth’s Mightiest, g-new" in body
        assert any("using the newest" in s for s in said)

    def test_the_timestamps_are_read_per_deck(self):
        times = pm.parse_deck_times(_copy("g-a", "2026-09-21T18:34:05.386356-05:00"))
        assert times["g-a"][0].isoformat().startswith("2026-09-21T18:34:05")

    def test_differently_named_decks_are_still_a_conflict(self, tmp_path, monkeypatch):
        """Not copies of one deck — a wrong header is worse than none."""
        d = self._roster(tmp_path, monkeypatch, **{"07-earths": self.PLAIN})
        log = "\n".join([_copy("g-a", "2026-09-21T18:34:05-05:00"),
                         _copy("g-b", "2026-09-11T18:34:05-05:00",
                               name="07 Earth’s Mightiest (old)")])
        written, plan = pm.map_decks(log, apply=True, out=lambda *_a: None)
        assert written == 0 and [p[3] for p in plan] == ["conflict"]
        assert "#: arena:" not in (d / "07-earths" / "deck.txt").read_text(encoding="utf-8")

    def test_copies_with_no_timestamp_stay_a_conflict(self, tmp_path, monkeypatch):
        self._roster(tmp_path, monkeypatch, **{"07-earths": self.PLAIN})
        bare = ('[UnityCrossThreadLogger]==> EventSetDeckV3 {"id":"x","request":'
                '"{\\"Summary\\":{\\"DeckId\\":\\"%s\\",\\"Name\\":\\"07 Earth’s Mightiest\\"}}"}')
        written, plan = pm.map_decks("\n".join([bare % "g-a", bare % "g-b"]), apply=True,
                                     out=lambda *_a: None)
        assert written == 0 and [p[3] for p in plan] == ["conflict"]

    def test_the_note_prints_once_then_the_ingest_is_quiet(self, tmp_path, monkeypatch):
        self._roster(tmp_path, monkeypatch, **{"07-earths": self.PLAIN})
        log = "\n".join([_copy("g-old", "2026-09-11T18:04:56-05:00"),
                         _copy("g-new", "2026-09-21T18:34:05-05:00")])
        first, second = [], []
        pm.sync_headers(log, apply=True, out=first.append)
        pm.sync_headers(log, apply=True, out=second.append)
        assert any("using the newest" in s for s in first)
        assert second == []


class TestTheFollowUpsPrintedByAnIngest:
    """Items 1 and 5, driven through main() (G-40)."""

    def _run(self, tmp_path, monkeypatch, capsys, text, *flags):
        monkeypatch.setattr(pm, "_scryfall_arena_name",
                            lambda grp: {97950: "Kraven, Proud Predator"}.get(grp))
        src = tmp_path / "s.log"
        src.write_text(text, encoding="utf-8")
        monkeypatch.setattr("sys.argv", ["parse_matches.py", str(src),
                                         "--out", str(tmp_path / "m.csv"), *flags])
        assert pm.main() == 0
        return capsys.readouterr().out

    def test_a_new_loss_gets_a_ready_to_fill_annotate_line(self, tmp_path, monkeypatch,
                                                           capsys):
        out = self._run(tmp_path, monkeypatch, capsys,
                        _extract(tmp_path, _played(winner=1)), "--apply")
        assert "Why did the 1 new loss(es) happen?" in out
        assert "on the draw · turn 14 · vs URG: Kraven, Proud Predator; #88001" in out
        line = next(ln.strip() for ln in out.splitlines() if ln.strip().startswith("m-1 "))
        assert line == "m-1 why= opp="
        pm.annotate(line.replace("why=", "why=flood"), str(tmp_path / "m.csv"), apply=True)
        assert pm.load_matches(str(tmp_path / "m.csv"))[0]["Loss Reason"] == "flood"

    def test_the_prompt_waits_for_the_write(self, tmp_path, monkeypatch, capsys):
        """--annotate refuses an id matches.csv does not hold, so a dry run must not
        hand out lines that cannot be used yet."""
        out = self._run(tmp_path, monkeypatch, capsys, _extract(tmp_path, _played(winner=1)))
        assert "Why did" not in out

    def test_a_win_is_not_asked_about(self, tmp_path, monkeypatch, capsys):
        out = self._run(tmp_path, monkeypatch, capsys,
                        _extract(tmp_path, _played(winner=2)), "--apply")
        assert "Why did" not in out

    def test_a_new_match_without_a_game_line_is_named(self, tmp_path, monkeypatch, capsys):
        text = _extract(tmp_path, _played("m-1")) + "\n".join(
            [_header(date="9/27/2026", time="11:00:00 AM"), _event(match_id="m-2")]) + "\n"
        out = self._run(tmp_path, monkeypatch, capsys, text)
        assert "1 new match(es) have no play-by-play line" in out
        assert "m-2" in out.split("no play-by-play line")[1]

    def test_a_paste_with_no_game_lines_points_at_the_extractor(self, tmp_path,
                                                                monkeypatch, capsys):
        out = self._run(tmp_path, monkeypatch, capsys, _log(_event()))
        assert "extract.sh` is not installed" in out


class TestVoidingAMatch:
    """`--annotate <id> void=<why>`: the owner throws a match out (stepped away, 2026-09-27).

    Deleting the row does not remove the match. Dedup keys on the row, and the next paste
    starts from the last copy's day, so the match would come straight back as a loss; the
    row is kept with Result VOID, which every tally already skips as not W/L/D."""

    def _rows(self, note=""):
        r = dict.fromkeys(pm.HEADER, "")
        r.update({"Date": "2026-09-27", "Match ID": "abc123", "Deck": "17", "Event": "Play",
                  "Result": "L", "Games Won": "0", "Games Lost": "1", "Note": note})
        return [r]

    def test_void_keeps_the_row_and_stops_it_counting(self, tmp_path):
        csvp = tmp_path / "m.csv"
        pm.write_matches(self._rows(), str(csvp))
        pm.annotate("abc123 void=afk", str(csvp), apply=True)
        rows = pm.load_matches(str(csvp))
        assert len(rows) == 1 and rows[0]["Result"] == pm.VOID
        assert rows[0]["Note"] == "void (was L): afk"
        assert pm._tally(rows) == {"W": 0, "L": 0, "D": 0}

    def test_void_no_restores_the_recorded_result(self, tmp_path):
        csvp = tmp_path / "m.csv"
        pm.write_matches(self._rows(note="bad keep"), str(csvp))
        pm.annotate("abc123 void=afk", str(csvp), apply=True)
        assert pm.load_matches(str(csvp))[0]["Note"] == "void (was L): afk · bad keep"
        pm.annotate("abc123 void=no", str(csvp), apply=True)
        r = pm.load_matches(str(csvp))[0]
        assert (r["Result"], r["Note"]) == ("L", "bad keep")

    def test_restore_survives_a_blank_game_score(self, tmp_path):
        """BS11-32: a hand row has BLANK Games Won/Lost, so W → void → restore read D."""
        csvp = tmp_path / "m.csv"
        rows = self._rows()
        rows[0].update({"Result": "W", "Games Won": "", "Games Lost": ""})
        pm.write_matches(rows, str(csvp))
        pm.annotate("abc123 void=afk", str(csvp), apply=True)
        pm.annotate("abc123 void=no", str(csvp), apply=True)
        assert pm.load_matches(str(csvp))[0]["Result"] == "W"

    def test_void_no_on_a_live_row_is_refused(self, tmp_path, capsys):
        csvp = tmp_path / "m.csv"
        rows = self._rows()
        rows[0].update({"Result": "W", "Games Won": "0", "Games Lost": "0"})
        pm.write_matches(rows, str(csvp))
        pm.annotate("abc123 void=no", str(csvp), apply=True)
        assert pm.load_matches(str(csvp))[0]["Result"] == "W"
        assert "refused" in capsys.readouterr().err

    def test_a_legacy_void_with_a_tied_score_is_not_guessed(self, tmp_path):
        csvp = tmp_path / "m.csv"
        rows = self._rows(note="void: afk")
        rows[0].update({"Result": pm.VOID, "Games Won": "0", "Games Lost": "0"})
        pm.write_matches(rows, str(csvp))
        pm.annotate("abc123 void=no", str(csvp), apply=True)
        assert pm.load_matches(str(csvp))[0]["Result"] == pm.VOID

    def test_a_void_needs_a_reason(self):
        pairs, warns = pm.parse_annotations("abc123 void=")
        assert pairs == [] and any("needs a reason" in w for w in warns)

    def test_report_names_it_and_does_not_call_it_unreadable(self, capsys):
        rows = self._rows()
        rows[0].update({"Result": pm.VOID, "Note": "void: afk"})
        pm.report(rows)
        said = capsys.readouterr().out
        assert "1 voided match(es)" in said and "void: afk" in said
        assert "unreadable" not in said

    def test_deck_history_leaves_it_out_of_the_count(self):
        rows = self._rows() + self._rows()
        rows[0].update({"Result": pm.VOID})
        rows[1].update({"Match ID": "def456", "Result": "W"})
        said = []
        pm.deck_history(rows, "17", out=said.append)
        assert "1 match(es) (+1 voided, not counted), 1-0-0" in said[0]

    def test_a_re_paste_does_not_bring_it_back(self, tmp_path, monkeypatch, capsys):
        """The reason the row is kept at all, driven through main() (G-40)."""
        monkeypatch.setattr(pm, "_scryfall_arena_name", lambda grp: None)
        src, csvp = tmp_path / "s.log", tmp_path / "m.csv"
        src.write_text(_extract(tmp_path, _played(winner=1)), encoding="utf-8")
        run = ["parse_matches.py", str(src), "--out", str(csvp), "--apply"]
        monkeypatch.setattr("sys.argv", run)
        assert pm.main() == 0
        pm.annotate("m-1 void=afk", str(csvp), apply=True)
        monkeypatch.setattr("sys.argv", run)
        assert pm.main() == 0
        rows = pm.load_matches(str(csvp))
        assert [(r["Match ID"], r["Result"]) for r in rows] == [("m-1", pm.VOID)]


class TestDeckHistory:
    """Item 4: `--report --deck <id>`."""

    ROWS = [
        {"Date": "2026-09-27", "Match ID": "b", "Deck": "21", "Result": "L", "On Play": "play",
         "Turns": "16", "Opponent Colors": "WB", "Loss Reason": "outclassed",
         "Opponent Cards": "Plains; Ajani's Pridemate; Swamp; Vampire Nighthawk"},
        {"Date": "2026-09-26", "Match ID": "a", "Deck": "21", "Result": "W", "On Play": "draw",
         "Turns": "14", "Opponent Colors": "UR", "Opponent Cards": "Island; Opt"},
        {"Date": "2026-09-27", "Match ID": "c", "Deck": "41", "Result": "L"},
    ]

    def test_it_lists_only_that_deck_oldest_first(self):
        said = []
        pm.deck_history(self.ROWS, "21", out=said.append)
        body = "\n".join(said)
        assert "2 match(es), 1-1-0" in body and "too few to read" in body
        rows = [ln for ln in said if ln.startswith("  2026")]
        assert [r.split()[0] for r in rows] == ["2026-09-26", "2026-09-27"]
        assert "Ajani's Pridemate; Vampire Nighthawk" in rows[1]     # basics dropped
        assert "Plains" not in rows[1]
        assert "COUNTS, not rates: WB 1" in body and "outclassed 1" in body
        assert "never as a reason to cut a card" in body

    def test_a_padded_id_matches(self):
        said = []
        pm.deck_history(self.ROWS, "021", out=said.append)
        assert "2 match(es)" in said[0]

    def test_report_with_deck_routes_to_the_history(self, tmp_path, monkeypatch, capsys):
        csvp = tmp_path / "m.csv"
        pm.write_matches(self.ROWS, str(csvp))
        monkeypatch.setattr("sys.argv", ["parse_matches.py", "--report", "--deck", "21",
                                         "--out", str(csvp)])
        assert pm.main() == 0
        assert capsys.readouterr().out.startswith("Deck 21 — 2 match(es)")


class TestTheMacFunction:
    """Items 2 and 3 — the `mtga-matches` function /log-matches installs, run from the
    skill's OWN text under bash (zsh is not in CI; the function is written to run in
    both). The Mac cannot be debugged after the fact, so the copy in the doc is the thing
    under test, not a re-typed twin of it."""

    def _setup(self, tmp_path, lines):
        import shutil
        root = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
        doc = open(_os.path.join(root, ".claude", "commands", "log-matches.md"),
                   encoding="utf-8").read()
        body = doc.split("cat > ~/mtga-logs/mtga-matches.zsh <<'MTGA_EOF'\n", 1)[1]
        body = body.split("\nMTGA_EOF\n", 1)[0]
        home = tmp_path / "home"
        logs = home / "Library" / "Logs" / "Wizards Of The Coast" / "MTGA"
        logs.mkdir(parents=True)
        (home / "mtga-logs").mkdir()
        shutil.copy(_EXTRACT, home / "mtga-logs" / "extract.sh")
        (logs / "Player.log").write_text("\n".join(lines) + "\n", encoding="utf-8")
        bindir = tmp_path / "bin"
        bindir.mkdir()
        (bindir / "pbcopy").write_text(f"#!/bin/sh\ncat > '{tmp_path}/clip.txt'\n")
        (bindir / "pbcopy").chmod(0o755)
        func = tmp_path / "mtga-matches.sh"
        func.write_text(body + "\n", encoding="utf-8")
        return home, func, bindir

    def _run(self, tmp_path, home, func, bindir, *args):
        env = dict(_os.environ, HOME=str(home), PATH=f"{bindir}:{_os.environ['PATH']}")
        r = _sp.run(["bash", "-c", f'source "{func}"; mtga-matches {" ".join(args)}'],
                    env=env, capture_output=True, text=True, timeout=120)
        clip = tmp_path / "clip.txt"
        return r, (clip.read_text(encoding="utf-8") if clip.exists() else "")

    def test_the_paste_carries_no_arena_user_id_and_still_parses(self, tmp_path):
        home, func, bindir = self._setup(tmp_path, _played(winner=1))
        r, clip = self._run(tmp_path, home, func, bindir, "all")
        assert r.returncode == 0, r.stderr
        assert ME not in clip and OPP not in clip
        assert "Match to ME:" in clip and '"userId": "OPP"' in clip
        rows, warnings = pm.parse_log(clip)
        assert warnings == [] and [r_["Result"] for r_ in rows] == ["L"]
        assert pm.GAME_FACT_PREFIX in clip

    def test_no_argument_resumes_from_the_last_copy(self, tmp_path):
        import datetime as _dt
        home, func, bindir = self._setup(tmp_path, _played())
        stamp = home / "mtga-logs" / ".last-copy"
        r, clip = self._run(tmp_path, home, func, bindir)
        assert r.returncode == 0 and clip.strip()                # first run: everything
        assert stamp.read_text().strip() == _dt.date.today().isoformat()
        stamp.write_text("2026-09-27\n")
        r, _clip = self._run(tmp_path, home, func, bindir)
        assert "since 2026-09-27 (since your last copy" in r.stdout
        assert "mtga-matches all" in r.stdout

    def test_an_empty_copy_does_not_advance_the_stamp(self, tmp_path):
        home, func, bindir = self._setup(tmp_path, _played())       # dated 9/27
        stamp = home / "mtga-logs" / ".last-copy"
        stamp.write_text("2026-09-28\n")
        r, _clip = self._run(tmp_path, home, func, bindir)
        assert "copied 0 lines" in r.stdout
        assert stamp.read_text().strip() == "2026-09-28"

    def test_all_and_a_bad_date(self, tmp_path):
        home, func, bindir = self._setup(tmp_path, _played())
        r, _clip = self._run(tmp_path, home, func, bindir, "all")
        assert "(everything)" in r.stdout
        r, _clip = self._run(tmp_path, home, func, bindir, "2026-9-2")
        assert r.returncode == 2 and "YYYY-MM-DD or 'all'" in r.stderr


class TestBatch7MatchRecordFixes:
    """BS11-36 / 37 / 38 — the report, the rename test and the variant adoption."""

    def test_a_voided_only_deck_gets_no_zero_row(self, capsys):
        """BS11-36: the bucket was created before the VOID skip, so a deck whose only
        match was voided printed 0-0-0 in a table that counts matches played."""
        rows = [{"Date": "2026-09-01", "Match ID": "m1", "Deck": "17", "Result": pm.VOID,
                 "Note": "void (was L): afk"},
                {"Date": "2026-09-01", "Match ID": "m2", "Deck": "12", "Result": "W"}]
        pm.report(rows)
        table = capsys.readouterr().out.split("voided match")[0]
        assert "  17 " not in table and "12" in table

    def test_a_voided_loss_does_not_reach_the_loss_reason_tally(self, capsys):
        rows = [{"Date": "2026-09-01", "Match ID": "m1", "Deck": "17", "Result": pm.VOID,
                 "Loss Reason": "flood"},
                {"Date": "2026-09-02", "Match ID": "m2", "Deck": "17", "Result": "L",
                 "Loss Reason": "screw"}]
        pm.report(rows)
        out = capsys.readouterr().out
        assert "Why 1 loss(es)" in out and "flood" not in out.split("Why")[1]

    def test_swap_outcomes_excludes_a_voided_match(self):
        import deck
        recs = [{"Deck": "17", "Date": "2026-08-01"}]
        ms = [{"Deck": "17", "Date": "2026-08-02", "Result": "W"},
              {"Deck": "17", "Date": "2026-08-03", "Result": pm.VOID}]
        (j,) = deck.swap_outcomes(recs, ms)
        assert j["matches"] == 1

    def test_an_arena_parenthetical_rename_is_seen(self):
        """BS11-37: `_name_key` drops ANY trailing "(...)", so "Foo (old)" → "Foo (new)"
        keyed "foo" on both sides and the rename was invisible."""
        assert pm._rename_key("Foo (new)", "Foo (old)") != pm._rename_key("Foo (old)",
                                                                           "Foo (old)")

    def test_the_repos_own_gloss_still_does_not_read_as_a_rename(self):
        cur = "Hoofprint (go-wide tokens)"
        adopted = pm._adopted_name("50 Hoofprint", {"name": cur}, "")
        assert pm._rename_key(adopted, cur) == pm._rename_key(cur, cur)

    def test_a_parent_that_prefixes_a_WORD_is_not_a_repeated_parent(self):
        """BS11-38: parent "Dino" matched the front of "Dinosaur Party" and the adoption
        read "Dino — saur Party"."""
        rec = {"name": "Dino — x", "variant": "a"}
        assert pm._adopted_name("12a Dinosaur Party", rec, "Dino") == "Dino — Dinosaur Party"

    def test_a_real_repeated_parent_is_still_stripped(self):
        rec = {"name": "Iron Forge — x", "variant": "a"}
        assert (pm._adopted_name("40a Iron Forge - Ancient Decay", rec, "Iron Forge")
                == "Iron Forge — Ancient Decay")
        rec = {"name": "Bear-Wolf — x", "variant": "a"}
        assert (pm._adopted_name("69a Bear-Wolf: Ursa Major", rec, "Bear-Wolf")
                == "Bear-Wolf — Ursa Major")


# ── Suggested loss reasons (Batch D, 2026-11-02) ─────────────────────────────────────
#
# Match-digest decision 2: a heuristic `Suggested Why` that reaches `Loss Reason` only
# when the owner accepts it. The three rules were registered on 2026-09-25, before any
# data, and each is pinned at, under and over its threshold.

def _zone(zid, ty, ids, owner=None):
    z = {"zoneId": zid, "type": ty, "visibility": "Visibility_Public"}
    if owner:
        z["ownerSeatId"] = owner
    if ids:
        z["objectInstanceIds"] = list(ids)
    z["viewers"] = [1, 2]
    return z


def _land_game(mid="m-z", plays=(2, 4), last_turn=8, winner=1):
    """Seat 2 on the draw (seat 1 first), 4 lands and 3 spells in hand. `plays` names the
    global turn numbers on which seat 2 plays its next land. Returns the log lines."""
    me, opp = 2, 1
    land = lambda i: _obj(i, 105179, me, ["CardType_Land"])          # noqa: E731
    spell = lambda i: _obj(i, 97950, me, ["CardType_Creature"], RED_GREEN)  # noqa: E731
    hand = [100, 101, 102, 103, 104, 105, 106]
    lands = [100, 101, 102, 103]
    lines = [_header(date="9/27/2026", time="9:50:18 AM"),
             _gre([me], {"type": "GameStateType_Full", "gameInfo": _ginfo(mid),
                         "players": _players(), "turnInfo": {"decisionPlayer": 1},
                         "zones": [_zone(28, "ZoneType_Battlefield", []),
                                   _zone(31, "ZoneType_Hand", hand, me)],
                         "gameObjects": [land(i) for i in lands]
                         + [spell(i) for i in (104, 105, 106)]})]
    bf = []
    for n in range(1, last_turn + 1):
        zones = []
        if n in plays and lands:
            nxt = lands.pop(0)
            bf.append(nxt)
            hand.remove(nxt)
            zones = [_zone(28, "ZoneType_Battlefield", bf), _zone(31, "ZoneType_Hand", hand, me)]
        lines.append(_gre([me], {"type": "GameStateType_Diff", "players": _players(),
                                 "turnInfo": {"turnNumber": n,
                                              "activePlayer": opp if n % 2 else me},
                                 "zones": zones}))
    res = [{"scope": "MatchScope_Game", "result": "ResultType_WinLoss",
            "winningTeamId": winner, "reason": "ResultReason_Concede"}]
    lines.append(_gre([me], {"type": "GameStateType_Full", "gameInfo": _ginfo(mid, res),
                             "players": _players(None, (7, 20)),
                             "turnInfo": {"turnNumber": last_turn, "activePlayer": me}}))
    return lines


class TestTheExtractorCountsLands:
    def test_lands_per_turn_and_cards_seen_read_zone_membership(self, tmp_path):
        """Four copies of one land are four lands here, where the card list keeps one
        entry per grpId — which is why the land counts cannot come from "cards"."""
        fact = pm.parse_game_facts(_extract(tmp_path, _land_game()))[0]["m-z"][0]
        assert fact["lands"]["2"] == "0,1,1,2,2,2,2,2"
        assert fact["seen"]["2"] == "4/7"
        assert fact["cards"] == ["2:105179:L", "2:97950:RG"]   # still one per grpId


def _g(seat=2, first=1, turns=8, winner=1, mull=0, lands="0,1,1,2,2,2,2,2", seen="4/7"):
    g = {"matchId": "m-1", "game": 1, "seat": seat, "first": first, "turns": turns,
         "winner": winner, "mulligans": {"1": 0, str(seat): mull},
         "teams": {"1": 1, "2": 2}, "cards": []}
    if lands is not None:
        g["lands"] = {str(seat): lands}
    if seen is not None:
        g["seen"] = {str(seat): seen}
    return g


class TestSuggestionRules:
    def test_keep_fires_at_five_cards_and_not_at_six(self):
        assert pm.suggest_loss_reason([_g(mull=2, lands=None, seen=None)]).startswith(
            "keep (mulliganed to 5")
        assert pm.suggested_word(pm.suggest_loss_reason(
            [_g(mull=1, lands=None, seen=None)])) == "none"

    def test_screw_reads_my_fourth_turn_on_the_draw_and_on_the_play(self):
        # On the draw my 4th turn is global turn 8: 2 lands there is screw, 3 is not.
        assert pm.suggest_loss_reason([_g()]).startswith("screw (2 land(s)")
        assert pm.suggested_word(pm.suggest_loss_reason(
            [_g(lands="0,1,1,2,2,2,2,3")])) == "none"
        # On the play it is global turn 7.
        assert pm.suggested_word(pm.suggest_loss_reason(
            [_g(first=2, lands="1,1,2,2,2,2,2,3")])) == "screw"

    def test_screw_needs_the_game_to_reach_my_fourth_turn(self):
        assert pm.suggested_word(pm.suggest_loss_reason(
            [_g(turns=7, lands="0,1,1,2,2,2,2")])) == "none"

    def test_flood_at_sixty_percent_over_seven_of_my_turns(self):
        lands = ",".join(str(min(n, 9)) for n in range(1, 17))
        assert pm.suggest_loss_reason([_g(turns=16, lands=lands, seen="9/15")]).startswith(
            "flood (9 of 15")
        assert pm.suggested_word(pm.suggest_loss_reason(
            [_g(turns=16, lands=lands, seen="8/15")])) == "none"       # 53%
        assert pm.suggested_word(pm.suggest_loss_reason(
            [_g(turns=13, lands=lands[:26], seen="9/15")])) == "none"  # 6 of my turns

    def test_a_win_gets_no_suggestion(self):
        assert pm.suggest_loss_reason([_g(winner=2)]) == ""

    def test_an_old_game_line_says_what_it_could_not_read(self):
        cell = pm.suggest_loss_reason([_g(lands=None, seen=None)])
        assert cell.startswith("none (") and "screw and flood not readable" in cell


class TestSuggestionsAreWrittenButNeverConfirmed:
    def _row(self, result="L", why="", sug=""):
        r = {c: "" for c in pm.HEADER}
        r.update({"Date": "2026-11-01", "Match ID": "m-1", "Deck": "7", "Result": result,
                  "Loss Reason": why, "Suggested Why": sug})
        return r

    def test_a_loss_gets_a_suggestion_and_its_loss_reason_stays_blank(self):
        row = self._row()
        pm.apply_game_details({"m-1": row}, {"m-1": [_g()]}, {})
        assert pm.suggested_word(row["Suggested Why"]) == "screw"
        assert row["Loss Reason"] == ""

    def test_a_win_and_an_existing_suggestion_are_left_alone(self):
        win, kept = self._row(result="W"), self._row(sug="flood (by hand)")
        pm.apply_game_details({"m-1": win}, {"m-1": [_g(winner=2)]}, {})
        pm.apply_game_details({"m-1": kept}, {"m-1": [_g()]}, {})
        assert win["Suggested Why"] == "" and kept["Suggested Why"] == "flood (by hand)"

    def test_accept_is_a_dry_run_then_writes_through_annotate(self, tmp_path):
        csvp = str(tmp_path / "m.csv")
        rows = [self._row(sug="screw (2 land(s) in play at the end of my turn 4)")]
        rows.append(dict(self._row(sug="none (no rule fired)"), **{"Match ID": "m-2"}))
        pm.write_matches(rows, csvp)
        pm.accept([], csvp, apply=False)
        assert pm.load_matches(csvp)[0]["Loss Reason"] == ""
        pm.accept([], csvp, apply=True)
        got = {r["Match ID"]: r["Loss Reason"] for r in pm.load_matches(csvp)}
        assert got == {"m-1": "screw", "m-2": ""}       # "none" is never accepted

    def test_agreement_counts_hits_and_misses(self):
        rows = [self._row(why="screw", sug="screw (x)"),
                self._row(why="flood", sug="screw (x)"),
                self._row(why="keep", sug="none (no rule fired)"),
                self._row(why="screw")]                       # never evaluated: excluded
        stats, n = pm.suggestion_agreement(rows)
        assert n == 3
        assert stats["screw"] == (2, 1, 0) and stats["keep"] == (0, 0, 1)

    def test_an_earlier_matches_csv_without_the_column_still_writes(self, tmp_path):
        csvp = tmp_path / "m.csv"
        old = [c for c in pm.HEADER if c != "Suggested Why"]
        csvp.write_text(",".join(old) + "\n", encoding="utf-8")
        pm.write_matches([self._row()], str(csvp))
        assert csvp.read_text(encoding="utf-8").splitlines()[0].endswith("Suggested Why")


class TestNoZonesMeansNoLandCounts:
    def test_a_log_without_zone_lists_records_blanks_not_zeroes(self, tmp_path):
        """If Arena's zone lists ever stop parsing, a 0 would make every loss read as
        `screw`; a blank reads as "not recorded" and the rule stays silent."""
        fact = pm.parse_game_facts(_extract(tmp_path, _played(mull={2: 0})))[0]["m-1"][0]
        assert set(fact["lands"]["2"]) <= {","} and fact["seen"]["2"] == ""
        cell = pm.suggest_loss_reason([dict(fact, winner=1)])
        assert cell.startswith("none (") and "not readable" in cell


class TestEveryRateTableSurvivesTheReadFloor:
    """`--report` printed its per-deck table and then died with a ValueError on the
    play/draw one (2026-12-28). Four tables built the rate as an f-string and then
    `%`-formatted it, so the literal `%` after the rate was read as a format code. The
    branch runs only from `_MIN_SAMPLE` games up, so every small fixture passed."""

    def _rows(self, n, **cols):
        return [{"Match ID": f"m{i}", "Date": "2026-12-01", "Deck": "7",
                 "Result": "W" if i % 2 else "L", **cols} for i in range(n)]

    @pytest.mark.parametrize("cols,label", [
        ({"On Play": "play"}, "play"),
        ({"On Play": "draw"}, "draw"),
        ({"Opponent Archetype": "mono-red"}, "mono-red"),
        ({"Opponent Colors": "UB"}, "UB"),
        ({"My Mulligans": "0"}, "kept 7"),
        ({"My Mulligans": "1"}, "mulliganed"),
    ])
    @pytest.mark.parametrize("extra,readable", [(-1, False), (0, True)])
    def test_the_table_row(self, capsys, cols, label, extra, readable):
        n = pm._MIN_SAMPLE + extra
        assert pm.report(self._rows(n, **cols)) == 0
        row = [ln for ln in capsys.readouterr().out.splitlines()
               if ln.strip().startswith(label + " ")]
        assert len(row) == 1, row
        if readable:
            assert "50%  (95% CI 30–70%)" in row[0]
        else:
            assert f"n={n} — too few to read" in row[0] and "%" not in row[0]

    def test_one_decks_history(self):
        out = []
        assert pm.deck_history(self._rows(pm._MIN_SAMPLE), "7", out=out.append) == 0
        assert "50%  (95% CI 30–70%)" in "\n".join(out)
