"""Tests for the Fitbit adapter."""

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

from adapter import API_BASE, FitbitAdapter
from capabilities import CAPABILITIES


def _adapter_with(session) -> FitbitAdapter:
    adapter = FitbitAdapter()
    bound = session
    adapter._http_factory = lambda session=None: HTTPClient(
        base_url=API_BASE, session=bound, backoff_base=0, backoff_max=0
    )
    return adapter


def _credentials() -> dict:
    return {"access_token": "TOK"}


class TestAuth:
    def test_missing_token(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("fitbit.get_profile", {}, {})
        assert exc.value.code == BAD_REQUEST

    def test_unknown_capability(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("fitbit.nonexistent", {}, _credentials())
        assert exc.value.code == BAD_REQUEST


class TestVerify:
    def test_verify_probes_profile_once(self):
        session = fake_session(
            [FakeResponse(200, json_body={"user": {"encodedId": "A"}})]
        )
        result = _adapter_with(session).verify(_credentials())
        assert result["verified"] is True
        assert result["verified_capability_id"] == "fitbit.get_profile"
        assert session.request.call_count == 1
        assert session.request.call_args.args[:2] == (
            "GET",
            f"{API_BASE}/profile.json",
        )

    def test_verify_401_no_fallback(self):
        session = fake_session(
            [FakeResponse(401, json_body={"errors": [{"errorType": "invalid_token"}]})]
        )
        result = _adapter_with(session).verify(_credentials())
        assert result["verified"] is False
        assert result["error_code"] == INVALID_TOKEN
        assert session.request.call_count == 1

    def test_probe_is_read_only(self):
        cap = next(
            c for c in CAPABILITIES if c["capability_id"] == "fitbit.get_profile"
        )
        assert not cap.get("destructive")


class TestErrorMapping:
    def test_401_invalid_token(self):
        session = fake_session(
            [FakeResponse(401, json_body={"errors": [{"errorType": "invalid_token"}]})]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("fitbit.get_profile", {}, _credentials())
        assert exc.value.code == INVALID_TOKEN

    def test_404_not_found(self):
        session = fake_session(
            [FakeResponse(404, json_body={"errors": [{"errorType": "not_found"}]})]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "fitbit.get_daily_activity_summary",
                {"date": "2026-05-19"},
                _credentials(),
            )
        assert exc.value.code == NOT_FOUND

    def test_429_rate_limited(self):
        # Four 429s: initial + 3 retries
        session = fake_session([FakeResponse(429) for _ in range(4)])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("fitbit.get_profile", {}, _credentials())
        assert exc.value.code == RATE_LIMITED


class TestProfile:
    def test_get(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"user": {"encodedId": "ABC123", "displayName": "Pat"}},
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("fitbit.get_profile", {}, _credentials())
        assert result["user"]["encodedId"] == "ABC123"
        headers = session.request.call_args.kwargs["headers"]
        assert headers["Authorization"] == "Bearer TOK"


class TestActivity:
    def test_daily_summary_requires_date(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("fitbit.get_daily_activity_summary", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_daily_summary_validates_date(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "fitbit.get_daily_activity_summary",
                {"date": "05/19/2026"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_daily_summary(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "summary": {"steps": 10523, "caloriesOut": 2200},
                        "goals": {"steps": 10000},
                        "activities": [],
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "fitbit.get_daily_activity_summary",
            {"date": "2026-05-19"},
            _credentials(),
        )
        assert result["summary"]["steps"] == 10523
        assert result["goals"]["steps"] == 10000
        call = session.request.call_args
        assert call.args[0] == "GET"
        assert call.args[1].endswith("/activities/date/2026-05-19.json")

    def test_list_activity_logs_requires_range(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("fitbit.list_activity_logs", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_list_activity_logs(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "activities": [{"logId": 1, "activityName": "Run"}],
                        "pagination": {"next": ""},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "fitbit.list_activity_logs",
            {"before_date": "2026-05-19", "limit": 5},
            _credentials(),
        )
        assert result["activities"][0]["logId"] == 1
        params = session.request.call_args.kwargs["params"]
        assert params["beforeDate"] == "2026-05-19"
        assert params["sort"] == "desc"
        assert params["limit"] == "5"

    def test_list_activity_logs_rejects_nonzero_offset(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "fitbit.list_activity_logs",
                {"before_date": "2026-05-19", "offset": 20},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_list_activity_logs_cursor(self):
        session = fake_session(
            [FakeResponse(200, json_body={"activities": [], "pagination": {}})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "fitbit.list_activity_logs",
            {
                "cursor": f"{API_BASE}/activities/list.json"
                "?beforeDate=2026-05-19&sort=desc&limit=5&offset=5",
                "before_date": "2020-01-01",
            },
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[1] == f"{API_BASE}/activities/list.json"
        assert call.kwargs["params"] == {
            "beforeDate": "2026-05-19",
            "sort": "desc",
            "limit": "5",
            "offset": "5",
        }

    def test_list_activity_logs_cursor_rejects_other_host(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "fitbit.list_activity_logs",
                {"cursor": "https://evil.example/1/user/-/activities/list.json"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_list_activity_logs_cursor_rejects_unknown_params(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "fitbit.list_activity_logs",
                {"cursor": f"{API_BASE}/activities/list.json?foo=bar"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_list_activity_logs_rejects_bad_sort(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "fitbit.list_activity_logs",
                {"after_date": "2026-05-01", "sort": "sideways"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_steps_time_series(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "activities-steps": [
                            {"dateTime": "2026-05-18", "value": "9000"},
                            {"dateTime": "2026-05-19", "value": "10500"},
                        ]
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "fitbit.get_steps_time_series",
            {"base_date": "2026-05-18", "end_date": "2026-05-19"},
            _credentials(),
        )
        assert len(result["steps"]) == 2
        path = session.request.call_args.args[1]
        assert path.endswith("/activities/steps/date/2026-05-18/2026-05-19.json")


class TestSleep:
    def test_get_log(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "sleep": [{"logId": 1, "duration": 28800000}],
                        "summary": {"totalMinutesAsleep": 420},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "fitbit.get_sleep_log", {"date": "2026-05-19"}, _credentials()
        )
        assert result["sleep"][0]["logId"] == 1
        assert result["summary"]["totalMinutesAsleep"] == 420
        assert (
            session.request.call_args.args[1]
            == "https://api.fitbit.com/1.2/user/-/sleep/date/2026-05-19.json"
        )

    def test_list_requires_range(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("fitbit.list_sleep_logs", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_list(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "sleep": [{"logId": 7}],
                        "pagination": {"next": ""},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "fitbit.list_sleep_logs",
            {"after_date": "2026-05-01", "limit": 10},
            _credentials(),
        )
        assert result["sleep"][0]["logId"] == 7
        params = session.request.call_args.kwargs["params"]
        assert params["afterDate"] == "2026-05-01"
        assert params["sort"] == "asc"
        assert params["offset"] == "0"
        assert (
            session.request.call_args.args[1]
            == "https://api.fitbit.com/1.2/user/-/sleep/list.json"
        )

    def test_list_cursor(self):
        session = fake_session(
            [FakeResponse(200, json_body={"sleep": [], "pagination": {}})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "fitbit.list_sleep_logs",
            {
                "cursor": "https://api.fitbit.com/1.2/user/-/sleep/list.json"
                "?offset=1&limit=1&sort=asc&afterDate=2020-05-01"
            },
            _credentials(),
        )
        params = session.request.call_args.kwargs["params"]
        assert params == {
            "offset": "1",
            "limit": "1",
            "sort": "asc",
            "afterDate": "2020-05-01",
        }

    def test_list_cursor_rejects_v1_path(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "fitbit.list_sleep_logs",
                {"cursor": f"{API_BASE}/sleep/list.json?offset=1"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


class TestHeartRate:
    def test_intraday_rejects_bad_detail_level(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "fitbit.get_heart_rate_intraday",
                {"date": "2026-05-19", "detail_level": "30sec"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_intraday(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "activities-heart": [{"dateTime": "2026-05-19"}],
                        "activities-heart-intraday": {
                            "dataset": [{"time": "00:00:00", "value": 62}],
                            "datasetInterval": 1,
                            "datasetType": "minute",
                        },
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "fitbit.get_heart_rate_intraday",
            {"date": "2026-05-19", "detail_level": "1min"},
            _credentials(),
        )
        assert result["activities_heart_intraday"]["datasetType"] == "minute"
        path = session.request.call_args.args[1]
        assert path.endswith("/activities/heart/date/2026-05-19/1d/1min.json")

    def test_intraday_time_window(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "activities-heart": [],
                        "activities-heart-intraday": {"dataset": []},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "fitbit.get_heart_rate_intraday",
            {
                "date": "2026-05-19",
                "detail_level": "5min",
                "start_time": "08:00",
                "end_time": "09:30",
            },
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "GET"
        assert call.args[1] == (
            f"{API_BASE}/activities/heart/date/2026-05-19/1d/5min/time/08:00/09:30.json"
        )
        assert not call.kwargs.get("params")

    @pytest.mark.parametrize(
        "window",
        [
            {"start_time": "08:00"},
            {"end_time": "09:00"},
            {"start_time": "8:00", "end_time": "09:00"},
            {"start_time": "08:00", "end_time": "24:00"},
            {"start_time": "../x", "end_time": "09:00"},
        ],
    )
    def test_intraday_rejects_bad_window(self, window):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "fitbit.get_heart_rate_intraday",
                {"date": "2026-05-19", **window},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


class TestBody:
    def test_get_weight(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "weight": [{"date": "2026-05-19", "weight": 73.5, "bmi": 22.4}]
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "fitbit.get_body_weight", {"date": "2026-05-19"}, _credentials()
        )
        assert result["weight"][0]["bmi"] == 22.4


class TestWaterLog:
    def test_requires_amount(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "fitbit.log_water",
                {"date": "2026-05-19"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_rejects_negative(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "fitbit.log_water",
                {"date": "2026-05-19", "amount": -10},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_rejects_bad_unit(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "fitbit.log_water",
                {
                    "date": "2026-05-19",
                    "amount": 250,
                    "unit": "gallon",
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_post(self):
        session = fake_session(
            [
                FakeResponse(
                    201,
                    json_body={"waterLog": {"logId": 99, "amount": 250.0}},
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "fitbit.log_water",
            {
                "date": "2026-05-19",
                "amount": 250,
                "unit": "ml",
            },
            _credentials(),
        )
        assert result["water_log"]["logId"] == 99
        call = session.request.call_args
        assert call.args[0] == "POST"
        params = call.kwargs["params"]
        assert params["date"] == "2026-05-19"
        assert params["amount"] == "250"
        assert params["unit"] == "ml"


class TestDevices:
    def test_list(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body=[
                        {"id": "d1", "deviceVersion": "Charge 6"},
                        {"id": "d2", "deviceVersion": "Aria Air"},
                    ],
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("fitbit.list_devices", {}, _credentials())
        assert [d["id"] for d in result["devices"]] == ["d1", "d2"]


class TestLifetimeStats:
    def test_returns_best_and_lifetime(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "best": {
                            "total": {"steps": {"date": "2024-01-01", "value": 30000}}
                        },
                        "lifetime": {"total": {"steps": 12345678}},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("fitbit.get_lifetime_stats", {}, _credentials())
        assert result["best"]["total"]["steps"]["value"] == 30000
        assert result["lifetime"]["total"]["steps"] == 12345678


class TestHeartRateTimeSeries:
    def test_returns_series(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "activities-heart": [
                            {
                                "dateTime": "2026-05-19",
                                "value": {"restingHeartRate": 58},
                            }
                        ]
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "fitbit.get_heart_rate_time_series",
            {"base_date": "2026-05-13", "end_date": "2026-05-19"},
            _credentials(),
        )
        assert result["activities_heart"][0]["value"]["restingHeartRate"] == 58
        url = session.request.call_args.args[1]
        assert "/activities/heart/date/2026-05-13/2026-05-19.json" in url
