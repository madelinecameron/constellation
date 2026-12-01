"""Tests for the Strava adapter."""

import pytest
from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    INVALID_TOKEN,
    NOT_FOUND,
    RATE_LIMITED,
    UPSTREAM_ERROR,
)
from constellation_connector.testing import FakeResponse, fake_session

from adapter import API_BASE, StravaAdapter
from capabilities import CAPABILITIES


def _adapter_with(session) -> StravaAdapter:
    adapter = StravaAdapter()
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
            adapter.execute("strava.get_athlete", {}, {})
        assert exc.value.code == BAD_REQUEST

    def test_unknown_capability(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("strava.nonexistent", {}, _credentials())
        assert exc.value.code == BAD_REQUEST


class TestVerify:
    def test_success_makes_one_request(self):
        session = fake_session([FakeResponse(200, json_body={"id": 7})])
        adapter = _adapter_with(session)
        result = adapter.verify(_credentials())
        assert result["verified"] is True
        assert result["verified_capability_id"] == "strava.get_athlete"
        session.request.assert_called_once()
        assert session.request.call_args.args == ("GET", f"{API_BASE}/athlete")

    def test_401_is_invalid_token_without_fallback(self):
        session = fake_session([FakeResponse(401, json_body={"message": "bad token"})])
        adapter = _adapter_with(session)
        result = adapter.verify(_credentials())
        assert result["verified"] is False
        assert result["error_code"] == INVALID_TOKEN
        session.request.assert_called_once()

    def test_probe_is_declared_and_not_destructive(self):
        cap = next(
            c for c in CAPABILITIES if c["capability_id"] == "strava.get_athlete"
        )
        assert not cap.get("destructive")


class TestErrorMapping:
    def test_401_invalid_token(self):
        session = fake_session([FakeResponse(401, json_body={"message": "bad token"})])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("strava.get_athlete", {}, _credentials())
        assert exc.value.code == INVALID_TOKEN

    def test_404_not_found(self):
        session = fake_session([FakeResponse(404, json_body={"message": "missing"})])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "strava.get_activity", {"activity_id": "999"}, _credentials()
            )
        assert exc.value.code == NOT_FOUND

    def test_429_rate_limited(self):
        session = fake_session([FakeResponse(429) for _ in range(4)])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("strava.get_athlete", {}, _credentials())
        assert exc.value.code == RATE_LIMITED


class TestAthlete:
    def test_get(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"id": 123, "username": "racer", "firstname": "Pat"},
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("strava.get_athlete", {}, _credentials())
        assert result["athlete"]["id"] == 123
        headers = session.request.call_args.kwargs["headers"]
        assert headers["Authorization"] == "Bearer TOK"


class TestActivities:
    def test_list(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body=[
                        {"id": 1, "name": "Morning ride"},
                        {"id": 2, "name": "Evening run"},
                    ],
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "strava.list_activities",
            {"before": 1700000000, "after": 1600000000, "page": 2, "per_page": 50},
            _credentials(),
        )
        assert len(result["activities"]) == 2
        params = session.request.call_args.kwargs["params"]
        assert params["before"] == "1700000000"
        assert params["after"] == "1600000000"
        assert params["page"] == "2"
        assert params["per_page"] == "50"

    def test_per_page_clamped(self):
        session = fake_session([FakeResponse(200, json_body=[])])
        adapter = _adapter_with(session)
        adapter.execute("strava.list_activities", {"per_page": 500}, _credentials())
        params = session.request.call_args.kwargs["params"]
        assert params["per_page"] == "200"

    def test_get_requires_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("strava.get_activity", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_get(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": 42, "name": "Climb"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "strava.get_activity",
            {"activity_id": "42", "include_all_efforts": True},
            _credentials(),
        )
        assert result["activity"]["id"] == 42
        params = session.request.call_args.kwargs["params"]
        assert params["include_all_efforts"] == "true"

    def test_update_requires_field(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "strava.update_activity",
                {"activity_id": "42"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_update(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"id": 42, "name": "Renamed", "commute": True},
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "strava.update_activity",
            {
                "activity_id": "42",
                "name": "Renamed",
                "commute": True,
                "description": "felt great",
                "sport_type": "Ride",
                "gear_id": "g123",
            },
            _credentials(),
        )
        assert result["activity"]["name"] == "Renamed"
        call = session.request.call_args
        assert call.args[0] == "PUT"
        body = call.kwargs["json"]
        assert body["name"] == "Renamed"
        assert body["commute"] is True
        assert body["description"] == "felt great"
        assert body["sport_type"] == "Ride"
        assert body["gear_id"] == "g123"


class TestSegments:
    def test_list(self):
        session = fake_session(
            [FakeResponse(200, json_body=[{"id": 7, "name": "Big Climb"}])]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "strava.list_segments", {"per_page": 10}, _credentials()
        )
        assert result["segments"][0]["id"] == 7
        params = session.request.call_args.kwargs["params"]
        assert params["per_page"] == "10"

    def test_get_requires_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("strava.get_segment", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_get(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": 7, "name": "Big Climb"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "strava.get_segment", {"segment_id": "7"}, _credentials()
        )
        assert result["segment"]["name"] == "Big Climb"


class TestRoutes:
    def test_list_requires_athlete(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("strava.list_routes", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_list(self):
        session = fake_session(
            [FakeResponse(200, json_body=[{"id": "r1", "name": "Loop"}])]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "strava.list_routes",
            {"athlete_id": "123", "page": 1, "per_page": 20},
            _credentials(),
        )
        assert result["routes"][0]["id"] == "r1"
        url = session.request.call_args.args[1]
        assert "/athletes/123/routes" in url


class TestClubs:
    def test_list(self):
        session = fake_session(
            [FakeResponse(200, json_body=[{"id": 9, "name": "Trail Club"}])]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("strava.list_clubs", {"per_page": 10}, _credentials())
        assert result["clubs"][0]["id"] == 9
        params = session.request.call_args.kwargs["params"]
        assert params["per_page"] == "10"


def _call(session):
    call = session.request.call_args
    return call.args[0], call.args[1], call.kwargs


class TestPathValidation:
    @pytest.mark.parametrize(
        "capability,params",
        [
            ("strava.get_activity", {"activity_id": "../athlete"}),
            ("strava.get_segment", {"segment_id": "7?x=1"}),
            ("strava.list_routes", {"athlete_id": "1/2"}),
            ("strava.get_gear", {"gear_id": "b1 2"}),
        ],
    )
    def test_rejects_unsafe_ids(self, capability, params):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(capability, params, _credentials())
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()


class TestScopeOptions:
    def test_every_capability_listed(self):
        from capabilities import CAPABILITIES

        ids = {c["capability_id"] for c in CAPABILITIES}
        listed = {
            cap
            for opt in CAPABILITIES[0]["scope_options"]
            for cap in opt["capabilities"]
        }
        assert ids == listed

    def test_writes_are_annotated_write(self):
        from capabilities import CAPABILITIES

        writes = {c["capability_id"] for c in CAPABILITIES if c["effect"] == "write"}
        assert writes == {
            "strava.update_activity",
            "strava.update_athlete",
            "strava.create_activity",
            "strava.star_segment",
        }


class TestAthleteExtras:
    def test_stats(self):
        session = fake_session(
            [FakeResponse(200, json_body={"biggest_ride_distance": 1000.0})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "strava.get_athlete_stats", {"athlete_id": "123"}, _credentials()
        )
        assert result["stats"]["biggest_ride_distance"] == 1000.0
        method, url, _ = _call(session)
        assert method == "GET"
        assert url == f"{API_BASE}/athletes/123/stats"

    def test_stats_requires_athlete(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("strava.get_athlete_stats", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_zones(self):
        session = fake_session(
            [FakeResponse(200, json_body={"heart_rate": {"zones": [{"min": 0}]}})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("strava.get_athlete_zones", {}, _credentials())
        assert result["zones"]["heart_rate"]["zones"][0]["min"] == 0
        method, url, _ = _call(session)
        assert method == "GET"
        assert url == f"{API_BASE}/athlete/zones"

    def test_update_weight(self):
        session = fake_session([FakeResponse(200, json_body={"id": 1, "weight": 70.5})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "strava.update_athlete", {"weight": 70.5}, _credentials()
        )
        assert result["athlete"]["weight"] == 70.5
        method, url, kwargs = _call(session)
        assert method == "PUT"
        assert url == f"{API_BASE}/athlete"
        assert kwargs["params"] == {"weight": "70.5"}
        assert "data" not in kwargs

    def test_update_weight_rejects_non_positive(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("strava.update_athlete", {"weight": 0}, _credentials())
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()

    @pytest.mark.parametrize(
        "capability,params",
        [
            ("strava.update_athlete", {"weight": "abc"}),
            ("strava.update_athlete", {"weight": "nan"}),
            ("strava.update_athlete", {"weight": True}),
            ("strava.list_activities", {"before": "yesterday"}),
            (
                "strava.create_activity",
                {
                    "name": "x",
                    "sport_type": "Run",
                    "start_date_local": "2026-05-01T07:30:00Z",
                    "elapsed_time": "an hour",
                },
            ),
            (
                "strava.create_activity",
                {
                    "name": "x",
                    "sport_type": "Run",
                    "start_date_local": "2026-05-01T07:30:00Z",
                    "elapsed_time": 60,
                    "distance": "far",
                },
            ),
            ("strava.explore_segments", {"bounds": [1, 2, "north", 4]}),
        ],
    )
    def test_bad_numbers_are_bad_request(self, capability, params):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(capability, params, _credentials())
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()


class TestActivityExtras:
    def test_update_new_fields(self):
        session = fake_session([FakeResponse(200, json_body={"id": 42})])
        adapter = _adapter_with(session)
        adapter.execute(
            "strava.update_activity",
            {
                "activity_id": "42",
                "trainer": True,
                "hide_from_home": False,
                "tags": {"WithPet": True, "Recovery": False},
            },
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body == {
            "trainer": True,
            "hide_from_home": False,
            "tags": {"WithPet": True, "Recovery": False},
        }

    def test_update_allows_commute_with_tags(self):
        session = fake_session([FakeResponse(200, json_body={"id": 42})])
        adapter = _adapter_with(session)
        adapter.execute(
            "strava.update_activity",
            {"activity_id": "42", "commute": True, "tags": {"WithPet": True}},
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body == {"commute": True, "tags": {"WithPet": True}}

    def test_update_rejects_unknown_tag(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "strava.update_activity",
                {"activity_id": "42", "tags": {"Bogus": True}},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_create(self):
        session = fake_session(
            [FakeResponse(201, json_body={"id": 77, "name": "Lift"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "strava.create_activity",
            {
                "name": "Lift",
                "sport_type": "WeightTraining",
                "start_date_local": "2026-05-01T07:30:00Z",
                "elapsed_time": 3600,
                "description": "legs",
                "distance": 0,
                "trainer": True,
                "tags": {"Recovery": True},
            },
            _credentials(),
        )
        assert result["activity"]["id"] == 77
        method, url, kwargs = _call(session)
        assert method == "POST"
        assert url == f"{API_BASE}/activities"
        assert kwargs["data"] == {
            "name": "Lift",
            "sport_type": "WeightTraining",
            "start_date_local": "2026-05-01T07:30:00Z",
            "elapsed_time": "3600",
            "description": "legs",
            "distance": "0.0",
            "trainer": "1",
            "tags[Recovery]": "true",
        }

    def test_create_does_not_retry(self):
        session = fake_session(
            [FakeResponse(502), FakeResponse(201, json_body={"id": 1})]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "strava.create_activity",
                {
                    "name": "Lift",
                    "sport_type": "WeightTraining",
                    "start_date_local": "2026-05-01T07:30:00Z",
                    "elapsed_time": 3600,
                },
                _credentials(),
            )
        assert exc.value.code == UPSTREAM_ERROR
        assert session.request.call_count == 1

    def test_create_requires_fields(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("strava.create_activity", {"name": "x"}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_create_rejects_tags_with_commute(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "strava.create_activity",
                {
                    "name": "Ride in",
                    "sport_type": "Ride",
                    "start_date_local": "2026-05-01T07:30:00Z",
                    "elapsed_time": 600,
                    "commute": True,
                    "tags": {"WithPet": True},
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()

    def test_comments(self):
        session = fake_session(
            [FakeResponse(200, json_body=[{"id": 5, "text": "nice", "cursor": "c5"}])]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "strava.list_activity_comments",
            {"activity_id": "42", "page_size": 500, "after_cursor": "c4"},
            _credentials(),
        )
        assert result["comments"][0]["text"] == "nice"
        method, url, kwargs = _call(session)
        assert method == "GET"
        assert url == f"{API_BASE}/activities/42/comments"
        assert kwargs["params"] == {"page_size": "200", "after_cursor": "c4"}

    def test_kudoers(self):
        session = fake_session([FakeResponse(200, json_body=[{"firstname": "Ann"}])])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "strava.list_activity_kudoers",
            {"activity_id": "42", "page": 2, "per_page": 10},
            _credentials(),
        )
        assert result["athletes"][0]["firstname"] == "Ann"
        _, url, kwargs = _call(session)
        assert url == f"{API_BASE}/activities/42/kudos"
        assert kwargs["params"] == {"page": "2", "per_page": "10"}

    def test_laps(self):
        session = fake_session([FakeResponse(200, json_body=[{"lap_index": 1}])])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "strava.list_activity_laps", {"activity_id": "42"}, _credentials()
        )
        assert result["laps"][0]["lap_index"] == 1
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/activities/42/laps"

    def test_zones(self):
        session = fake_session([FakeResponse(200, json_body=[{"type": "heartrate"}])])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "strava.get_activity_zones", {"activity_id": "42"}, _credentials()
        )
        assert result["zones"][0]["type"] == "heartrate"
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/activities/42/zones"


class TestStreams:
    def test_activity_streams(self):
        session = fake_session(
            [FakeResponse(200, json_body={"heartrate": {"data": [120, 121]}})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "strava.get_activity_streams",
            {"activity_id": "42", "keys": ["heartrate", "time", "heartrate"]},
            _credentials(),
        )
        assert result["streams"]["heartrate"]["data"] == [120, 121]
        method, url, kwargs = _call(session)
        assert method == "GET"
        assert url == f"{API_BASE}/activities/42/streams"
        assert kwargs["params"] == {"keys": "heartrate,time", "key_by_type": "true"}

    def test_activity_streams_default_keys(self):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)
        adapter.execute(
            "strava.get_activity_streams", {"activity_id": "42"}, _credentials()
        )
        keys = session.request.call_args.kwargs["params"]["keys"].split(",")
        assert "latlng" in keys and "watts" in keys

    def test_activity_streams_reject_unknown_key(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "strava.get_activity_streams",
                {"activity_id": "42", "keys": ["bogus"]},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_segment_effort_streams(self):
        session = fake_session([FakeResponse(200, json_body={"time": {"data": [0]}})])
        adapter = _adapter_with(session)
        adapter.execute(
            "strava.get_segment_effort_streams",
            {"effort_id": "900", "keys": ["time"]},
            _credentials(),
        )
        _, url, kwargs = _call(session)
        assert url == f"{API_BASE}/segment_efforts/900/streams"
        assert kwargs["params"]["keys"] == "time"

    def test_segment_streams_limit_keys(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "strava.get_segment_streams",
                {"segment_id": "7", "keys": ["heartrate"]},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_segment_streams(self):
        session = fake_session([FakeResponse(200, json_body={"altitude": {}})])
        adapter = _adapter_with(session)
        adapter.execute(
            "strava.get_segment_streams", {"segment_id": "7"}, _credentials()
        )
        _, url, kwargs = _call(session)
        assert url == f"{API_BASE}/segments/7/streams"
        assert kwargs["params"] == {
            "keys": "distance,latlng,altitude",
            "key_by_type": "true",
        }

    def test_route_streams(self):
        session = fake_session([FakeResponse(200, json_body=[{"type": "latlng"}])])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "strava.get_route_streams", {"route_id": "3344"}, _credentials()
        )
        assert result["streams"][0]["type"] == "latlng"
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/routes/3344/streams"


class TestResources:
    def test_club(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": 9, "name": "Trail"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("strava.get_club", {"club_id": "9"}, _credentials())
        assert result["club"]["name"] == "Trail"
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/clubs/9"

    def test_gear(self):
        session = fake_session([FakeResponse(200, json_body={"id": "b123"})])
        adapter = _adapter_with(session)
        result = adapter.execute("strava.get_gear", {"gear_id": "b123"}, _credentials())
        assert result["gear"]["id"] == "b123"
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/gear/b123"

    def test_route(self):
        session = fake_session([FakeResponse(200, json_body={"id_str": "3344"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "strava.get_route", {"route_id": "3344"}, _credentials()
        )
        assert result["route"]["id_str"] == "3344"
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/routes/3344"

    def test_upload(self):
        session = fake_session(
            [
                FakeResponse(
                    200, json_body={"id": 55, "status": "Ready", "activity_id": 1}
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "strava.get_upload", {"upload_id": "55"}, _credentials()
        )
        assert result["upload"]["status"] == "Ready"
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/uploads/55"


class TestSegmentExtras:
    def test_efforts(self):
        session = fake_session([FakeResponse(200, json_body=[{"id": 900}])])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "strava.list_segment_efforts",
            {
                "segment_id": "7",
                "start_date_local": "2026-01-01T00:00:00Z",
                "end_date_local": "2026-02-01T00:00:00Z",
                "per_page": 5,
            },
            _credentials(),
        )
        assert result["segment_efforts"][0]["id"] == 900
        _, url, kwargs = _call(session)
        assert url == f"{API_BASE}/segment_efforts"
        assert kwargs["params"] == {
            "segment_id": "7",
            "per_page": "5",
            "start_date_local": "2026-01-01T00:00:00Z",
            "end_date_local": "2026-02-01T00:00:00Z",
        }

    def test_effort(self):
        session = fake_session([FakeResponse(200, json_body={"id": 900})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "strava.get_segment_effort", {"effort_id": "900"}, _credentials()
        )
        assert result["segment_effort"]["id"] == 900
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/segment_efforts/900"

    def test_explore(self):
        session = fake_session(
            [FakeResponse(200, json_body={"segments": [{"id": 7, "name": "Hill"}]})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "strava.explore_segments",
            {
                "bounds": [37.7, -122.5, 37.8, -122.4],
                "activity_type": "riding",
                "min_cat": 1,
                "max_cat": 9,
            },
            _credentials(),
        )
        assert result["segments"][0]["name"] == "Hill"
        _, url, kwargs = _call(session)
        assert url == f"{API_BASE}/segments/explore"
        assert kwargs["params"] == {
            "bounds": "37.7,-122.5,37.8,-122.4",
            "activity_type": "riding",
            "min_cat": "1",
            "max_cat": "5",
        }

    def test_explore_bad_bounds(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "strava.explore_segments", {"bounds": [1, 2]}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST

    def test_star(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": 7, "starred": False})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "strava.star_segment",
            {"segment_id": "7", "starred": False},
            _credentials(),
        )
        assert result["segment"]["starred"] is False
        method, url, kwargs = _call(session)
        assert method == "PUT"
        assert url == f"{API_BASE}/segments/7/starred"
        assert kwargs["data"] == {"starred": "false"}

    def test_star_requires_bool(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("strava.star_segment", {"segment_id": "7"}, _credentials())
        assert exc.value.code == BAD_REQUEST
