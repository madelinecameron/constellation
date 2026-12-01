"""Tests for the RescueTime adapter."""

from datetime import datetime, timezone

import pytest
from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    INVALID_TOKEN,
    NOT_FOUND,
    RATE_LIMITED,
)
from constellation_connector.testing import FakeResponse, fake_session

from adapter import API_BASE, RescueTimeAdapter


def _adapter_with(session) -> RescueTimeAdapter:
    adapter = RescueTimeAdapter()
    bound = session
    adapter._http_factory = lambda session=None: HTTPClient(
        base_url=API_BASE, session=bound, backoff_base=0, backoff_max=0
    )
    return adapter


def _credentials() -> dict:
    return {"api_key": "RT_KEY"}


def _query(session) -> dict:
    return session.request.call_args.kwargs.get("params") or {}


def _url(session) -> str:
    return session.request.call_args.args[1]


class TestAuth:
    def test_missing_api_key(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("rescuetime.get_summary", {}, {})
        assert exc.value.code == BAD_REQUEST

    def test_unknown_capability(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("rescuetime.nonexistent", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_key_and_format_in_query(self):
        # RescueTime requires ?key=...&format=json on every call. The key
        # MUST be a query parameter (the API ignores Authorization headers)
        # and ``format=json`` overrides the default XML response.
        session = fake_session([FakeResponse(200, json_body=[])])
        adapter = _adapter_with(session)
        adapter.execute("rescuetime.get_summary", {}, _credentials())
        q = _query(session)
        assert q.get("key") == "RT_KEY"
        assert q.get("format") == "json"

    def test_key_not_embedded_in_path(self):
        # Defence-in-depth: the URL path itself must not embed the API key.
        session = fake_session([FakeResponse(200, json_body=[])])
        adapter = _adapter_with(session)
        adapter.execute("rescuetime.get_summary", {}, _credentials())
        assert "RT_KEY" not in _url(session)


class TestVerify:
    def test_verify_success_issues_one_request(self):
        session = fake_session([FakeResponse(200, json_body=[{"date": "2026-01-01"}])])
        result = _adapter_with(session).verify(_credentials())
        assert result["verified"] is True
        assert result["verified_capability_id"] == "rescuetime.get_summary"
        assert session.request.call_count == 1
        assert session.request.call_args.args[0] == "GET"
        assert _url(session) == f"{API_BASE}/daily_summary_feed"

    def test_verify_401_is_invalid_token_without_fallback(self):
        session = fake_session([FakeResponse(401, text="bad key")])
        result = _adapter_with(session).verify(_credentials())
        assert result["verified"] is False
        assert result["error_code"] == INVALID_TOKEN
        assert session.request.call_count == 1

    def test_verify_probe_is_read_only_capability(self):
        from capabilities import CAPABILITIES

        cap = next(
            c for c in CAPABILITIES if c["capability_id"] == "rescuetime.get_summary"
        )
        assert not cap.get("destructive")


class TestErrorMapping:
    def test_401_invalid_token(self):
        session = fake_session([FakeResponse(401, json_body={"error": "bad"})])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("rescuetime.get_summary", {}, _credentials())
        assert exc.value.code == INVALID_TOKEN

    def test_403_insufficient_permission(self):
        # A Data Access key calling a write endpoint surfaces as 403. The
        # shared client maps that to INVALID_TOKEN — surfaced upstream as
        # "wrong key type, regenerate with Full Access".
        session = fake_session([FakeResponse(403)])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "rescuetime.start_focustime",
                {"duration": 60},
                _credentials(),
            )
        assert exc.value.code == INVALID_TOKEN

    def test_429_rate_limited(self):
        session = fake_session([FakeResponse(429) for _ in range(4)])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("rescuetime.get_summary", {}, _credentials())
        assert exc.value.code == RATE_LIMITED


class TestSummary:
    def test_get_summary(self):
        session = fake_session(
            [
                FakeResponse(
                    200, json_body=[{"date": "2026-05-29", "productivity_pulse": 72}]
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("rescuetime.get_summary", {}, _credentials())
        assert result["days"][0]["productivity_pulse"] == 72
        assert _url(session).endswith("/daily_summary_feed")


class TestData:
    def _data_payload(self):
        return {
            "row_headers": ["Rank", "Time Spent (seconds)", "Category", "Productivity"],
            "rows": [
                [1, 3600, "Software Development", 2],
                [2, 600, "Communication", 1],
            ],
        }

    def test_reshape_rows_to_objects(self):
        session = fake_session([FakeResponse(200, json_body=self._data_payload())])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "rescuetime.get_categories_breakdown",
            {"begin": "2026-05-01", "end": "2026-05-29"},
            _credentials(),
        )
        assert result["rows"][0]["Category"] == "Software Development"
        assert result["rows"][0]["Time Spent (seconds)"] == 3600
        q = _query(session)
        assert q["restrict_kind"] == "category"
        assert q["restrict_begin"] == "2026-05-01"
        assert q["restrict_end"] == "2026-05-29"

    def test_list_activities_passes_through(self):
        session = fake_session([FakeResponse(200, json_body=self._data_payload())])
        adapter = _adapter_with(session)
        adapter.execute(
            "rescuetime.list_activities",
            {
                "perspective": "interval",
                "resolution_time": "hour",
                "restrict_kind": "activity",
                "restrict_begin": "2026-05-01",
                "restrict_end": "2026-05-02",
                "restrict_thing": "github.com",
            },
            _credentials(),
        )
        q = _query(session)
        assert q["perspective"] == "interval"
        assert q["resolution_time"] == "hour"
        assert q["restrict_kind"] == "activity"
        assert q["restrict_thing"] == "github.com"

    def test_productivity_breakdown_sets_restrict_kind(self):
        session = fake_session([FakeResponse(200, json_body=self._data_payload())])
        adapter = _adapter_with(session)
        adapter.execute(
            "rescuetime.get_productivity_breakdown",
            {"begin": "2026-05-01", "end": "2026-05-02"},
            _credentials(),
        )
        assert _query(session)["restrict_kind"] == "productivity"

    def test_efficiency_uses_resolution(self):
        session = fake_session([FakeResponse(200, json_body=self._data_payload())])
        adapter = _adapter_with(session)
        adapter.execute(
            "rescuetime.get_efficiency",
            {"begin": "2026-05-01", "end": "2026-05-02", "resolution_time": "day"},
            _credentials(),
        )
        q = _query(session)
        assert q["restrict_kind"] == "efficiency"
        assert q["resolution_time"] == "day"
        assert q["perspective"] == "interval"

    def test_overview_breakdown(self):
        payload = {
            "row_headers": ["Rank", "Time Spent (seconds)", "Category"],
            "rows": [[1, 7200, "Software Development"]],
        }
        session = fake_session([FakeResponse(200, json_body=payload)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "rescuetime.get_overview_breakdown",
            {
                "begin": "2026-05-01",
                "end": "2026-05-07",
                "perspective": "interval",
                "resolution_time": "day",
                "restrict_thing": "Software Development",
            },
            _credentials(),
        )
        assert session.request.call_args.args[0] == "GET"
        assert _url(session).endswith("/data")
        q = _query(session)
        assert q["restrict_kind"] == "overview"
        assert q["restrict_begin"] == "2026-05-01"
        assert q["restrict_end"] == "2026-05-07"
        assert q["perspective"] == "interval"
        assert q["resolution_time"] == "day"
        assert q["restrict_thing"] == "Software Development"
        assert result["rows"] == [
            {
                "Rank": 1,
                "Time Spent (seconds)": 7200,
                "Category": "Software Development",
            }
        ]


class TestFeeds:
    def test_list_alerts(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body=[
                        {
                            "id": 1,
                            "alert_id": 3,
                            "description": "2h social",
                            "created_at": "2026-05-29T10:00:00",
                        }
                    ],
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("rescuetime.list_alerts", {}, _credentials())
        assert result["alerts"][0]["id"] == 1
        assert result["alerts"][0]["alert_id"] == 3
        assert _url(session).endswith("/alerts_feed")
        assert _query(session)["op"] == "status"
        assert "alert_id" not in _query(session)

    def test_list_alerts_filters_by_alert_id(self):
        session = fake_session([FakeResponse(200, json_body=[])])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "rescuetime.list_alerts", {"alert_id": "7"}, _credentials()
        )
        assert result == {"alerts": []}
        assert _query(session)["alert_id"] == 7

    def test_list_alert_definitions(self):
        session = fake_session(
            [FakeResponse(200, json_body=[{"id": 3, "description": "2h social"}])]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "rescuetime.list_alert_definitions", {"alert_id": 3}, _credentials()
        )
        assert session.request.call_args.args[0] == "GET"
        assert _url(session).endswith("/alerts_feed")
        q = _query(session)
        assert q["op"] == "list"
        assert q["alert_id"] == 3
        assert result["alerts"][0]["id"] == 3

    def test_list_alert_definitions_rejects_non_integer_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "rescuetime.list_alert_definitions",
                {"alert_id": "abc"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_list_highlights(self):
        session = fake_session(
            [FakeResponse(200, json_body=[{"id": 1, "description": "shipped"}])]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("rescuetime.list_highlights", {}, _credentials())
        assert result["highlights"][0]["description"] == "shipped"

    def test_list_offline_time(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body=[{"id": 1, "activity_name": "meeting"}],
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "rescuetime.list_offline_time",
            {"start_time": "2026-05-29T09:00:00Z", "end_time": "2026-05-29T17:00:00Z"},
            _credentials(),
        )
        assert result["offline_time"][0]["activity_name"] == "meeting"
        q = _query(session)
        assert q["start_time"] == "2026-05-29T09:00:00Z"

    def test_list_offline_time_404_points_to_replacement(self):
        session = fake_session([FakeResponse(404, json_body={"error": "missing"})])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("rescuetime.list_offline_time", {}, _credentials())
        assert exc.value.code == NOT_FOUND
        assert "restrict_source_type=offline" in exc.value.message


class TestWrites:
    def test_create_highlight_requires_description(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("rescuetime.create_highlight", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_create_highlight_sends_query_params(self):
        session = fake_session([FakeResponse(200, json_body={"ok": True})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "rescuetime.create_highlight",
            {"description": "shipped rescuetime", "date": "2026-05-29"},
            _credentials(),
        )
        assert result["ok"] is True
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert _url(session).endswith("/highlights_post")
        q = _query(session)
        assert q["description"] == "shipped rescuetime"
        assert q["highlight_date"] == "2026-05-29"
        assert "date" not in q
        assert q["source"] == "constellation"
        assert q["key"] == "RT_KEY"
        assert not call.kwargs.get("data")
        assert not call.kwargs.get("json")

    def test_create_highlight_truncates_to_255(self):
        session = fake_session([FakeResponse(200, json_body={"ok": True})])
        adapter = _adapter_with(session)
        adapter.execute(
            "rescuetime.create_highlight",
            {"description": "x" * 1000},
            _credentials(),
        )
        assert len(_query(session)["description"]) == 255

    def test_log_offline_time_required_fields(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "rescuetime.log_offline_time",
                {"start_time": "2026-05-29T09:00:00Z"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_log_offline_time(self):
        session = fake_session([FakeResponse(200, json_body={"ok": True})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "rescuetime.log_offline_time",
            {
                "start_time": "2026-05-29T09:00:00Z",
                "end_time": "2026-05-29T10:00:00Z",
                "activity_name": "standup",
                "activity_details": "team sync",
            },
            _credentials(),
        )
        assert result["ok"] is True
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert _url(session).endswith("/offline_time_post")
        body = call.kwargs["json"]
        assert body["activity_name"] == "standup"
        assert body["activity_details"] == "team sync"
        assert body["start_time"] == "2026-05-29 09:00:00"
        assert body["end_time"] == "2026-05-29 10:00:00"
        assert "duration" not in body
        assert "data" not in call.kwargs

    @pytest.mark.parametrize(
        "given, sent",
        [
            ("2026-05-29 09:00:00", "2026-05-29 09:00:00"),
            ("2026-05-29T09:00", "2026-05-29 09:00:00"),
            ("2026-05-29T09:00:15.250+02:00", "2026-05-29 09:00:15"),
        ],
    )
    def test_log_offline_time_wire_format(self, given, sent):
        session = fake_session([FakeResponse(200, text="")])
        adapter = _adapter_with(session)
        adapter.execute(
            "rescuetime.log_offline_time",
            {"start_time": given, "duration": 30, "activity_name": "x"},
            _credentials(),
        )
        assert session.request.call_args.kwargs["json"]["start_time"] == sent

    @pytest.mark.parametrize("field", ["start_time", "end_time"])
    def test_log_offline_time_rejects_bad_timestamp(self, field):
        adapter = _adapter_with(fake_session([]))
        params = {
            "start_time": "2026-05-29 09:00:00",
            "end_time": "2026-05-29 10:00:00",
            "activity_name": "x",
        }
        params[field] = "yesterday"
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("rescuetime.log_offline_time", params, _credentials())
        assert exc.value.code == BAD_REQUEST
        assert field in exc.value.message

    def test_create_highlight_defaults_date_to_today(self):
        session = fake_session([FakeResponse(200, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "rescuetime.create_highlight", {"description": "x"}, _credentials()
        )
        today = datetime.now(timezone.utc).date().isoformat()
        assert _query(session)["highlight_date"] == today
        assert result["highlight"]["highlight_date"] == today

    def test_log_offline_time_with_duration(self):
        session = fake_session([FakeResponse(200, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "rescuetime.log_offline_time",
            {
                "start_time": "2026-05-29 09:00:00",
                "duration": 45,
                "activity_name": "reading",
            },
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body == {
            "start_time": "2026-05-29 09:00:00",
            "activity_name": "reading",
            "duration": 45,
        }
        assert result["offline_time"] == body

    def test_log_offline_time_needs_end_or_duration(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "rescuetime.log_offline_time",
                {"start_time": "2026-05-29 09:00:00", "activity_name": "x"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    @pytest.mark.parametrize("duration", [0, 241, "abc"])
    def test_log_offline_time_rejects_bad_duration(self, duration):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "rescuetime.log_offline_time",
                {
                    "start_time": "2026-05-29 09:00:00",
                    "activity_name": "x",
                    "duration": duration,
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


class TestFocusTime:
    def test_start_requires_duration(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("rescuetime.start_focustime", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_start_validates_duration_enum(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "rescuetime.start_focustime",
                {"duration": 17},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_start_focustime(self):
        session = fake_session(
            [FakeResponse(200, json_body={"started_at": "2026-05-29T10:00:00Z"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "rescuetime.start_focustime",
            {"duration": 60},
            _credentials(),
        )
        assert result["ok"] is True
        assert result["started_at"] == "2026-05-29T10:00:00Z"
        q = _query(session)
        assert q["duration"] == "60"

    def test_start_focustime_until_eod(self):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "rescuetime.start_focustime",
            {"duration": -1},
            _credentials(),
        )
        assert result["ok"] is True
        assert _query(session)["duration"] == "-1"

    def test_end_focustime(self):
        session = fake_session([FakeResponse(200, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute("rescuetime.end_focustime", {}, _credentials())
        assert result["ok"] is True
        assert _url(session).endswith("/end_focustime")

    def test_list_sessions_pairs_feeds(self):
        # Adapter fetches the started + ended feeds and pairs them by order.
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body=[
                        {"created_at": "2026-05-29T09:00:00Z", "duration": 60},
                        {"created_at": "2026-05-29T11:00:00Z", "duration": 30},
                    ],
                ),
                FakeResponse(
                    200,
                    json_body=[{"created_at": "2026-05-29T10:00:00Z"}],
                ),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "rescuetime.list_focustime_sessions", {}, _credentials()
        )
        assert len(result["sessions"]) == 2
        assert result["sessions"][0]["started_at"] == "2026-05-29T09:00:00Z"
        assert result["sessions"][0]["ended_at"] == "2026-05-29T10:00:00Z"
        assert result["sessions"][0]["duration_minutes"] == 60
        # Second session has no matching ended row.
        assert result["sessions"][1]["ended_at"] is None

    @pytest.mark.parametrize(
        "capability,path",
        [
            ("rescuetime.list_focustime_started", "/focustime_started_feed"),
            ("rescuetime.list_focustime_ended", "/focustime_ended_feed"),
        ],
    )
    def test_raw_focustime_feeds(self, capability, path):
        session = fake_session(
            [FakeResponse(200, json_body=[{"created_at": "2026-05-29T09:00:00Z"}])]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(capability, {}, _credentials())
        assert session.request.call_args.args[0] == "GET"
        assert _url(session).endswith(path)
        assert _query(session)["key"] == "RT_KEY"
        assert result == {"events": [{"created_at": "2026-05-29T09:00:00Z"}]}

    def test_raw_focustime_feed_empty(self):
        session = fake_session([FakeResponse(200, json_body=[])])
        adapter = _adapter_with(session)
        result = adapter.execute("rescuetime.list_focustime_ended", {}, _credentials())
        assert result == {"events": []}


class TestCapabilities:
    def test_every_capability_has_handler(self):
        from capabilities import CAPABILITIES

        adapter = _adapter_with(fake_session([]))
        for cap in CAPABILITIES:
            try:
                adapter.execute(cap["capability_id"], {}, {})
            except ExecutionError as exc:
                assert "unknown capability" not in exc.message

    def test_writes_are_not_read_only(self):
        from capabilities import CAPABILITIES

        by_id = {c["capability_id"]: c for c in CAPABILITIES}
        for cid in (
            "rescuetime.create_highlight",
            "rescuetime.log_offline_time",
            "rescuetime.start_focustime",
            "rescuetime.end_focustime",
        ):
            assert by_id[cid]["effect"] == "write"
            assert "Destructive: " in by_id[cid]["description"]
