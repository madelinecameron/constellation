"""Tests for the Tesla Fleet API adapter."""

import base64

import pytest
from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    INVALID_TOKEN,
    NOT_FOUND,
)
from constellation_connector.testing import FakeResponse, fake_session

from adapter import DEFAULT_FLEET_API_BASE, TeslaAdapter
from capabilities import CAPABILITIES


# ---- Fixtures --------------------------------------------------------------


def _adapter_with(session) -> TeslaAdapter:
    adapter = TeslaAdapter()
    bound = session
    adapter._http_factory = lambda base, session=None: HTTPClient(
        base_url=base, session=bound, backoff_base=0, backoff_max=0
    )
    return adapter


def _credentials(**overrides) -> dict:
    creds = {"access_token": "tk_abc"}
    creds.update(overrides)
    return creds


@pytest.fixture(autouse=True)
def _clear_proxy_env(monkeypatch):
    # Default: proxy unconfigured. Tests opt in by setting the env var.
    monkeypatch.delenv("TESLA_COMMAND_PROXY_URL", raising=False)


# ---- Reads ----------------------------------------------------------------


class TestListVehicles:
    def test_happy_path(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "response": [{"id": 1, "vin": "5YJ3", "display_name": "Tess"}],
                        "count": 1,
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("tesla.list_vehicles", {}, _credentials())
        assert result["count"] == 1
        assert result["vehicles"][0]["display_name"] == "Tess"
        kwargs = session.request.call_args.kwargs
        assert kwargs["headers"]["Authorization"] == "Bearer tk_abc"
        # Default base URL is NA when fleet_api_base_url is unset.
        assert (
            session.request.call_args.args[1]
            == f"{DEFAULT_FLEET_API_BASE}/api/1/vehicles"
        )

    def test_uses_regional_base_url(self):
        session = fake_session(
            [FakeResponse(200, json_body={"response": [], "count": 0})]
        )
        adapter = _adapter_with(session)
        eu = "https://fleet-api.prd.eu.vn.cloud.tesla.com"
        adapter.execute("tesla.list_vehicles", {}, _credentials(fleet_api_base_url=eu))
        assert session.request.call_args.args[1] == f"{eu}/api/1/vehicles"

    def test_401_maps_to_invalid_token(self):
        session = fake_session([FakeResponse(401, text="unauthorized")])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("tesla.list_vehicles", {}, _credentials())
        assert exc.value.code == INVALID_TOKEN

    def test_missing_token_rejected(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("tesla.list_vehicles", {}, {})
        assert exc.value.code == BAD_REQUEST


class TestVehicleData:
    def test_get_vehicle_data(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "response": {
                            "id": 1,
                            "vin": "5YJ3",
                            "charge_state": {"battery_level": 80},
                        }
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "tesla.get_vehicle_data",
            {"vehicle_tag": "5YJ3", "endpoints": "charge_state"},
            _credentials(),
        )
        assert result["vehicle_data"]["charge_state"]["battery_level"] == 80
        kwargs = session.request.call_args.kwargs
        assert kwargs["params"] == {"endpoints": "charge_state"}
        assert kwargs["headers"]["Authorization"] == "Bearer tk_abc"

    def test_get_charge_state_forces_endpoints(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"response": {"charge_state": {"battery_level": 42}}},
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "tesla.get_charge_state", {"vehicle_tag": "5YJ3"}, _credentials()
        )
        assert result["vehicle_data"]["charge_state"]["battery_level"] == 42
        assert session.request.call_args.kwargs["params"]["endpoints"] == "charge_state"

    def test_get_climate_state(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"response": {"climate_state": {"inside_temp": 21}}},
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "tesla.get_climate_state", {"vehicle_tag": "1"}, _credentials()
        )
        assert result["vehicle_data"]["climate_state"]["inside_temp"] == 21

    def test_missing_vehicle_tag(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("tesla.get_charge_state", {}, _credentials())
        assert exc.value.code == BAD_REQUEST


class TestUserAndProducts:
    def test_user(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"response": {"email": "x@y.com", "full_name": "T"}},
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("tesla.get_user_profile", {}, _credentials())
        assert result["user"]["email"] == "x@y.com"

    def test_list_products(self):
        session = fake_session(
            [FakeResponse(200, json_body={"response": [{"id": 1}, {"id": 2}]})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("tesla.list_products", {}, _credentials())
        assert len(result["products"]) == 2


class TestVerify:
    def test_success_makes_one_request(self):
        session = fake_session(
            [FakeResponse(200, json_body={"response": {"email": "x@y.com"}})]
        )
        adapter = _adapter_with(session)
        result = adapter.verify(_credentials())
        assert result["verified"] is True
        assert result["verified_capability_id"] == "tesla.get_user_profile"
        assert session.request.call_count == 1
        assert session.request.call_args.args[0] == "GET"
        assert (
            session.request.call_args.args[1]
            == f"{DEFAULT_FLEET_API_BASE}/api/1/users/me"
        )

    def test_401_is_invalid_token_without_fallback(self):
        session = fake_session([FakeResponse(401, text="unauthorized")])
        adapter = _adapter_with(session)
        result = adapter.verify(_credentials())
        assert result["verified"] is False
        assert result["error_code"] == INVALID_TOKEN
        assert session.request.call_count == 1

    def test_probe_is_declared_and_not_destructive(self):
        cap = next(
            c for c in CAPABILITIES if c["capability_id"] == "tesla.get_user_profile"
        )
        assert not cap.get("destructive")


# ---- Writes ---------------------------------------------------------------


class TestProxyUnconfigured:
    """Write capabilities without TESLA_COMMAND_PROXY_URL must fail loudly."""

    def test_charge_start_returns_proxy_unconfigured_error(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "tesla.charge_start", {"vehicle_tag": "5YJ3"}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST
        assert "tesla_command_proxy_unconfigured" in exc.value.message

    def test_set_backup_reserve_proxy_required(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "tesla.set_backup_reserve",
                {"site_id": "1", "backup_reserve_percent": 30},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST
        assert "tesla_command_proxy_unconfigured" in exc.value.message


class TestProxyWrites:
    """When TESLA_COMMAND_PROXY_URL is set, writes flow through the proxy."""

    def test_charge_start_routes_to_proxy(self, monkeypatch):
        monkeypatch.setenv("TESLA_COMMAND_PROXY_URL", "http://tesla-proxy:4443")
        session = fake_session(
            [FakeResponse(200, json_body={"response": {"result": True}})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "tesla.charge_start", {"vehicle_tag": "5YJ3"}, _credentials()
        )
        assert result["result"]["result"] is True
        url = session.request.call_args.args[1]
        assert url == "http://tesla-proxy:4443/api/1/vehicles/5YJ3/command/charge_start"

    def test_set_charge_limit_sends_percent(self, monkeypatch):
        monkeypatch.setenv("TESLA_COMMAND_PROXY_URL", "http://tesla-proxy:4443")
        session = fake_session(
            [FakeResponse(200, json_body={"response": {"result": True}})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "tesla.set_charge_limit",
            {"vehicle_tag": "5YJ3", "percent": 80},
            _credentials(),
        )
        kwargs = session.request.call_args.kwargs
        assert kwargs["json"] == {"percent": 80}

    def test_actuate_trunk_validates_arg(self, monkeypatch):
        monkeypatch.setenv("TESLA_COMMAND_PROXY_URL", "http://tesla-proxy:4443")
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "tesla.actuate_trunk",
                {"vehicle_tag": "5YJ3", "which_trunk": "side"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_navigation_gps_parses_pair(self):
        # Navigation commands bypass the proxy (the proxy doesn't implement
        # them) and go straight to the regional Fleet API. navigation_gps_request
        # is signing-exempt and works direct.
        session = fake_session(
            [FakeResponse(200, json_body={"response": {"result": True}})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "tesla.set_navigation_gps",
            {"vehicle_tag": "5YJ3", "gps_destination": "37.7749,-122.4194"},
            _credentials(),
        )
        url = session.request.call_args.args[1]
        assert url.startswith(DEFAULT_FLEET_API_BASE)
        assert url.endswith("/api/1/vehicles/5YJ3/command/navigation_gps_request")
        body = session.request.call_args.kwargs["json"]
        assert body["lat"] == pytest.approx(37.7749)
        assert body["lon"] == pytest.approx(-122.4194)

    def test_navigation_destination_freetext_bypasses_proxy(self):
        session = fake_session(
            [FakeResponse(200, json_body={"response": {"result": True}})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "tesla.set_navigation_destination",
            {"vehicle_tag": "5YJ3", "destination": "1 Main St"},
            _credentials(),
        )
        url = session.request.call_args.args[1]
        assert url == (
            f"{DEFAULT_FLEET_API_BASE}/api/1/vehicles/5YJ3/command/navigation_request"
        )
        assert session.request.call_args.kwargs["json"] == {"destination": "1 Main St"}

    def test_navigation_destination_coords_use_gps_endpoint(self):
        # When the destination is already 'lat,lon', prefer the reliable
        # signing-exempt GPS endpoint over the flaky free-text one.
        session = fake_session(
            [FakeResponse(200, json_body={"response": {"result": True}})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "tesla.set_navigation_destination",
            {"vehicle_tag": "5YJ3", "destination": "40.6629,-75.2579"},
            _credentials(),
        )
        url = session.request.call_args.args[1]
        assert url.endswith("/api/1/vehicles/5YJ3/command/navigation_gps_request")
        body = session.request.call_args.kwargs["json"]
        assert body["lat"] == pytest.approx(40.6629)
        assert body["lon"] == pytest.approx(-75.2579)

    def test_navigation_403_is_not_invalid_token(self):
        # A command-level 403 must NOT masquerade as a revoked credential.
        session = fake_session(
            [
                FakeResponse(
                    403,
                    json_body={
                        "response": None,
                        "error": "Vehicle requires Tesla Vehicle Command protocol.",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "tesla.set_navigation_gps",
                {"vehicle_tag": "5YJ3", "gps_destination": "37.7,-122.4"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST
        assert exc.value.code != INVALID_TOKEN

    def test_navigation_route_coords_fan_out_to_gps(self):
        session = fake_session(
            [
                FakeResponse(200, json_body={"response": {"result": True}}),
                FakeResponse(200, json_body={"response": {"result": True}}),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "tesla.set_navigation_route",
            {
                "vehicle_tag": "5YJ3",
                "waypoints": [
                    {"destination": "37.7,-122.4", "order": 0},
                    {"destination": "37.8,-122.3", "order": 1},
                ],
            },
            _credentials(),
        )
        assert len(result["result"]) == 2
        assert session.request.call_count == 2
        assert session.request.call_args.args[1].endswith("navigation_gps_request")

    def test_navigation_route_address_waypoint_rejected(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "tesla.set_navigation_route",
                {"vehicle_tag": "5YJ3", "waypoints": [{"destination": "1 Main St"}]},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_navigation_waypoints_sends_place_ids_direct(self):
        session = fake_session(
            [FakeResponse(200, json_body={"response": {"result": True}})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "tesla.set_navigation_waypoints",
            {"vehicle_tag": "5YJ3", "waypoints": ["ChIJAAA", "ChIJBBB"]},
            _credentials(),
        )
        url = session.request.call_args.args[1]
        assert url == (
            f"{DEFAULT_FLEET_API_BASE}/api/1/vehicles/5YJ3/command/"
            "navigation_waypoints_request"
        )
        assert session.request.call_args.kwargs["json"] == {
            "waypoints": "refId:ChIJAAA,refId:ChIJBBB"
        }

    def test_navigation_waypoints_403_is_bad_request(self):
        session = fake_session(
            [
                FakeResponse(
                    403,
                    json_body={
                        "response": None,
                        "error": "Vehicle requires Tesla Vehicle Command protocol.",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "tesla.set_navigation_waypoints",
                {"vehicle_tag": "5YJ3", "waypoints": ["ChIJAAA"]},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST
        assert "set_navigation_route" in str(exc.value)

    @pytest.mark.parametrize("waypoints", [[], ["a,b"], [""], "ChIJAAA"])
    def test_navigation_waypoints_rejects_bad_input(self, waypoints):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "tesla.set_navigation_waypoints",
                {"vehicle_tag": "5YJ3", "waypoints": waypoints},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


class TestSignedCommand:
    def test_posts_routable_message_direct(self, monkeypatch):
        monkeypatch.setenv("TESLA_COMMAND_PROXY_URL", "http://tesla-proxy:4443")
        message = base64.b64encode(b"\x32\x12signed").decode()
        session = fake_session([FakeResponse(200, json_body={"response": "AAEC"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "tesla.send_signed_command",
            {"vehicle_tag": "5YJ3", "routable_message": message},
            _credentials(),
        )
        assert result == {"response": "AAEC"}
        url = session.request.call_args.args[1]
        assert url == f"{DEFAULT_FLEET_API_BASE}/api/1/vehicles/5YJ3/signed_command"
        kwargs = session.request.call_args.kwargs
        assert kwargs["json"] == {"routable_message": message}
        assert kwargs["headers"]["Authorization"] == "Bearer tk_abc"

    def test_rejects_non_base64(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "tesla.send_signed_command",
                {"vehicle_tag": "5YJ3", "routable_message": "not base64!"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


class TestDestructiveProxy:
    """Destructive commands still route to the signing proxy."""

    def test_lock_routes_to_proxy(self, monkeypatch):
        monkeypatch.setenv("TESLA_COMMAND_PROXY_URL", "http://tesla-proxy:4443")
        session = fake_session(
            [FakeResponse(200, json_body={"response": {"result": True}})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "tesla.lock",
            {"vehicle_tag": "5YJ3"},
            _credentials(),
        )
        url = session.request.call_args.args[1]
        assert url == "http://tesla-proxy:4443/api/1/vehicles/5YJ3/command/door_lock"


class TestValetMode:
    def test_set_valet_mode_sends_payload(self, monkeypatch):
        monkeypatch.setenv("TESLA_COMMAND_PROXY_URL", "http://tesla-proxy:4443")
        session = fake_session(
            [FakeResponse(200, json_body={"response": {"result": True}})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "tesla.set_valet_mode",
            {
                "vehicle_tag": "5YJ3",
                "on": True,
                "password": "1234",
            },
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body == {"on": True, "password": "1234"}
        url = session.request.call_args.args[1]
        assert (
            url == "http://tesla-proxy:4443/api/1/vehicles/5YJ3/command/set_valet_mode"
        )

    def test_set_valet_mode_rejects_bad_pin(self, monkeypatch):
        monkeypatch.setenv("TESLA_COMMAND_PROXY_URL", "http://tesla-proxy:4443")
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "tesla.set_valet_mode",
                {
                    "vehicle_tag": "5YJ3",
                    "on": True,
                    "password": "12",
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_reset_valet_pin_routes_to_proxy(self, monkeypatch):
        monkeypatch.setenv("TESLA_COMMAND_PROXY_URL", "http://tesla-proxy:4443")
        session = fake_session(
            [FakeResponse(200, json_body={"response": {"result": True}})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "tesla.reset_valet_pin",
            {"vehicle_tag": "5YJ3"},
            _credentials(),
        )
        url = session.request.call_args.args[1]
        assert (
            url == "http://tesla-proxy:4443/api/1/vehicles/5YJ3/command/reset_valet_pin"
        )


class TestWakeUp:
    """wake_up is exempt from signing — must hit the Fleet API, not the proxy."""

    def test_wake_up_does_not_require_proxy(self):
        # No TESLA_COMMAND_PROXY_URL set; should still succeed.
        session = fake_session(
            [FakeResponse(200, json_body={"response": {"state": "online"}})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "tesla.wake_up", {"vehicle_tag": "5YJ3"}, _credentials()
        )
        assert result["result"]["state"] == "online"
        url = session.request.call_args.args[1]
        assert url == f"{DEFAULT_FLEET_API_BASE}/api/1/vehicles/5YJ3/wake_up"


# ---- Error / dispatch -----------------------------------------------------


class TestDispatch:
    def test_unknown_capability(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("tesla.bogus", {}, _credentials())
        assert exc.value.code == BAD_REQUEST


# ---- Migrated paths -------------------------------------------------------


class TestMigratedPaths:
    """Two paths Tesla retired in 2024 and we updated to the new forms."""

    def test_eligible_upgrades_uses_dx_eligibility_path(self):
        session = fake_session([FakeResponse(200, json_body={"response": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "tesla.get_eligible_upgrades",
            {"vehicle_tag": "5YJ3E1EB8SF902088"},
            _credentials(),
        )
        url = session.request.call_args.args[1]
        kwargs = session.request.call_args.kwargs
        assert url == f"{DEFAULT_FLEET_API_BASE}/api/1/dx/vehicles/upgrades/eligibility"
        assert kwargs["params"] == {"vin": "5YJ3E1EB8SF902088"}

    def test_energy_history_uses_calendar_history_path(self):
        session = fake_session([FakeResponse(200, json_body={"response": {}})])
        adapter = _adapter_with(session)
        adapter.execute("tesla.energy_history", {"site_id": "site42"}, _credentials())
        url = session.request.call_args.args[1]
        assert (
            url
            == f"{DEFAULT_FLEET_API_BASE}/api/1/energy_sites/site42/calendar_history"
        )


# ---- New reads ------------------------------------------------------------


class TestNewReads:
    def test_user_region(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "response": {
                            "region": "NA",
                            "fleet_api_base_url": "https://fleet-api.prd.na.vn.cloud.tesla.com",
                        }
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("tesla.get_user_region", {}, _credentials())
        assert result["region"]["region"] == "NA"
        url = session.request.call_args.args[1]
        assert url == f"{DEFAULT_FLEET_API_BASE}/api/1/users/region"

    def test_list_drivers(self):
        session = fake_session(
            [FakeResponse(200, json_body={"response": [{"share_user_id": 7}]})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "tesla.list_drivers", {"vehicle_tag": "5YJ3"}, _credentials()
        )
        assert result["drivers"][0]["share_user_id"] == 7
        url = session.request.call_args.args[1]
        assert url == f"{DEFAULT_FLEET_API_BASE}/api/1/vehicles/5YJ3/drivers"

    def test_list_charging_history_passes_query_params(self):
        session = fake_session([FakeResponse(200, json_body={"response": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "tesla.list_charging_history",
            {"vin": "5YJ3", "pageSize": 50, "sortOrder": "desc"},
            _credentials(),
        )
        kwargs = session.request.call_args.kwargs
        assert kwargs["params"] == {
            "vin": "5YJ3",
            "pageSize": "50",
            "sortOrder": "desc",
        }


# ---- New commands ---------------------------------------------------------


class TestNewCommands:
    """Validation + proxy-routing for a representative subset of the new
    commands. Not every command gets its own test — the dispatch table is
    covered by the handler/capability alignment check at import time."""

    def test_trigger_homelink_requires_lat_lon(self, monkeypatch):
        monkeypatch.setenv("TESLA_COMMAND_PROXY_URL", "http://tesla-proxy:4443")
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "tesla.trigger_homelink", {"vehicle_tag": "5YJ3"}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST

    def test_set_climate_keeper_mode_validates_enum(self, monkeypatch):
        monkeypatch.setenv("TESLA_COMMAND_PROXY_URL", "http://tesla-proxy:4443")
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "tesla.set_climate_keeper_mode",
                {"vehicle_tag": "5YJ3", "climate_keeper_mode": 9},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST
        assert "0 (off)" in exc.value.message

    def test_speed_limit_activate_rejects_non_4_digit_pin(self, monkeypatch):
        monkeypatch.setenv("TESLA_COMMAND_PROXY_URL", "http://tesla-proxy:4443")
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "tesla.speed_limit_activate",
                {"vehicle_tag": "5YJ3", "pin": "abc"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST
        assert "4-digit" in exc.value.message

    def test_set_pin_to_drive_requires_4_digit_pin(self, monkeypatch):
        monkeypatch.setenv("TESLA_COMMAND_PROXY_URL", "http://tesla-proxy:4443")
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "tesla.set_pin_to_drive",
                {"vehicle_tag": "5YJ3", "on": True, "pin": "12"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_navigation_supercharger_bypasses_proxy(self):
        # Like the other nav commands, navigation_sc_request goes direct to the
        # Fleet REST API — the proxy doesn't implement it.
        session = fake_session(
            [FakeResponse(200, json_body={"response": {"result": True}})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "tesla.set_navigation_supercharger",
            {"vehicle_tag": "5YJ3", "id": "sc-123", "order": 1},
            _credentials(),
        )
        url = session.request.call_args.args[1]
        assert url == (
            f"{DEFAULT_FLEET_API_BASE}/api/1/vehicles/5YJ3/command/navigation_sc_request"
        )
        body = session.request.call_args.kwargs["json"]
        assert body == {"id": "sc-123", "order": 1}

    def test_remote_start_drive_requires_confirm(self, monkeypatch):
        monkeypatch.setenv("TESLA_COMMAND_PROXY_URL", "http://tesla-proxy:4443")
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "tesla.remote_start_drive",
                {"vehicle_tag": "5YJ3"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST
        assert "confirm must be true" in exc.value.message

    def test_erase_user_data_requires_confirm(self, monkeypatch):
        monkeypatch.setenv("TESLA_COMMAND_PROXY_URL", "http://tesla-proxy:4443")
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "tesla.erase_user_data",
                {"vehicle_tag": "5YJ3"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


# ---- New energy ----------------------------------------------------------


class TestNewEnergy:
    def test_site_info(self):
        session = fake_session(
            [FakeResponse(200, json_body={"response": {"name": "Home"}})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "tesla.energy_site_info", {"site_id": "site42"}, _credentials()
        )
        assert result["site_info"]["name"] == "Home"

    def test_charge_history_uses_telemetry_history(self):
        session = fake_session(
            [FakeResponse(200, json_body={"response": {"charge_history": []}})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "tesla.energy_charge_history",
            {
                "site_id": "site42",
                "start_date": "2026-01-01",
                "end_date": "2026-01-31",
                "time_zone": "America/Denver",
                "period": "month",
            },
            _credentials(),
        )
        url = session.request.call_args.args[1]
        kwargs = session.request.call_args.kwargs
        assert (
            url
            == f"{DEFAULT_FLEET_API_BASE}/api/1/energy_sites/site42/telemetry_history"
        )
        assert kwargs["params"] == {
            "kind": "charge",
            "start_date": "2026-01-01",
            "end_date": "2026-01-31",
            "time_zone": "America/Denver",
        }
        assert result["history"] == {"charge_history": []}

    def test_grid_import_export_rejects_empty_body(self, monkeypatch):
        monkeypatch.setenv("TESLA_COMMAND_PROXY_URL", "http://tesla-proxy:4443")
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "tesla.set_grid_import_export",
                {"site_id": "site42"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST
        assert "at least one" in exc.value.message

    def test_time_of_use_settings_validates_tariff(self, monkeypatch):
        monkeypatch.setenv("TESLA_COMMAND_PROXY_URL", "http://tesla-proxy:4443")
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "tesla.set_time_of_use_settings",
                {"site_id": "site42", "tariff_content_v2": "not-an-object"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


# ---- Fleet status / cached data / telemetry config -----------------------

PROXY = "https://tesla-proxy:4443"


def _ok(body=None):
    return FakeResponse(200, json_body={"response": body or {"result": True}})


class TestVehicleReadsExtra:
    def test_list_vehicles_pagination(self):
        session = fake_session(
            [FakeResponse(200, json_body={"response": [], "count": 0})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "tesla.list_vehicles", {"page": 2, "per_page": 50}, _credentials()
        )
        assert session.request.call_args.kwargs["params"] == {
            "page": "2",
            "per_page": "50",
        }

    def test_list_vehicles_without_pagination_sends_no_params(self):
        session = fake_session(
            [FakeResponse(200, json_body={"response": [], "count": 0})]
        )
        adapter = _adapter_with(session)
        adapter.execute("tesla.list_vehicles", {}, _credentials())
        assert session.request.call_args.kwargs["params"] is None

    def test_vehicle_data_cached(self):
        session = fake_session(
            [_ok({"charge_state": {"battery_level": 61, "timestamp": 1}})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "tesla.get_vehicle_data_cached", {"vehicle_tag": "5YJ3"}, _credentials()
        )
        assert result["vehicle_data"]["charge_state"]["battery_level"] == 61
        assert session.request.call_args.args[0] == "GET"
        assert session.request.call_args.args[1] == (
            f"{DEFAULT_FLEET_API_BASE}/api/1/vehicles/5YJ3/vehicle_data_cached"
        )

    def test_vehicle_data_cached_404_is_not_found(self):
        session = fake_session([FakeResponse(404, text="no cached data")])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "tesla.get_vehicle_data_cached",
                {"vehicle_tag": "5YJ3"},
                _credentials(),
            )
        assert exc.value.code == NOT_FOUND

    def test_fleet_status_posts_vins(self):
        session = fake_session(
            [_ok({"key_paired_vins": ["5YJ3"], "unpaired_vins": []})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "tesla.get_fleet_status", {"vins": ["5YJ3"]}, _credentials()
        )
        assert result["fleet_status"]["key_paired_vins"] == ["5YJ3"]
        args, kwargs = session.request.call_args
        assert args[0] == "POST"
        assert args[1] == f"{DEFAULT_FLEET_API_BASE}/api/1/vehicles/fleet_status"
        assert kwargs["json"] == {"vins": ["5YJ3"]}

    def test_fleet_status_rejects_bad_vins(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("tesla.get_fleet_status", {"vins": "5YJ3"}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_get_fleet_telemetry_config(self):
        session = fake_session([_ok({"synced": True, "config": {"port": 443}})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "tesla.get_fleet_telemetry_config", {"vehicle_tag": "5YJ3"}, _credentials()
        )
        assert result["telemetry_config"]["synced"] is True
        assert session.request.call_args.args[1] == (
            f"{DEFAULT_FLEET_API_BASE}/api/1/vehicles/5YJ3/fleet_telemetry_config"
        )

    def test_get_fleet_telemetry_errors(self):
        session = fake_session(
            [_ok({"fleet_telemetry_errors": [{"error": "unable to connect"}]})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "tesla.get_fleet_telemetry_errors", {"vehicle_tag": "5YJ3"}, _credentials()
        )
        assert result["telemetry_errors"]["fleet_telemetry_errors"][0]["error"]
        assert session.request.call_args.args[1].endswith(
            "/api/1/vehicles/5YJ3/fleet_telemetry_errors"
        )

    def test_delete_fleet_telemetry_config(self):
        session = fake_session([_ok({"updated_vehicles": 1})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "tesla.delete_fleet_telemetry_config",
            {"vehicle_tag": "5YJ3", "confirm": True},
            _credentials(),
        )
        assert result["result"] == {"updated_vehicles": 1}
        args = session.request.call_args.args
        assert args[0] == "DELETE"
        assert args[1] == (
            f"{DEFAULT_FLEET_API_BASE}/api/1/vehicles/5YJ3/fleet_telemetry_config"
        )

    def test_delete_fleet_telemetry_config_requires_confirm(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "tesla.delete_fleet_telemetry_config",
                {"vehicle_tag": "5YJ3"},
                _credentials(),
            )
        assert "confirm must be true" in exc.value.message

    def test_vehicle_tag_with_path_characters_rejected(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "tesla.get_vehicle", {"vehicle_tag": "../users/me"}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()

    @pytest.mark.parametrize(
        "params",
        [
            {"vehicle_tag": "OTHERVIN", "vin": "5YJ3PINNED"},
            {"vin": "5YJ3PINNED", "id_s": "123"},
            {"id": "123", "vehicle_id": "999"},
            {"vehicle_tag": "5YJ3PINNED", "vehicle_id": "999"},
        ],
    )
    def test_conflicting_vehicle_identifiers_rejected(self, params):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("tesla.get_vehicle", params, _credentials())
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()

    def test_matching_vehicle_identifiers_accepted(self):
        session = fake_session(
            [FakeResponse(200, json_body={"response": {"id": 1, "vin": "5YJ3"}})]
        )
        adapter = _adapter_with(session)
        adapter.execute("tesla.get_vehicle", {"id": 1, "id_s": "1"}, _credentials())
        assert session.request.call_args.args[1].endswith("/vehicles/1")


# ---- Extra vehicle commands ----------------------------------------------


class TestVehicleCommandsExtra:
    @pytest.mark.parametrize(
        "capability,command,params,body",
        [
            ("tesla.media_volume_up", "media_volume_up", {}, {}),
            ("tesla.open_tonneau", "open_tonneau", {}, {}),
            ("tesla.close_tonneau", "close_tonneau", {}, {}),
            ("tesla.stop_tonneau", "stop_tonneau", {}, {}),
            (
                "tesla.set_low_power_mode",
                "set_low_power_mode",
                {"enable": True},
                {"enable": True},
            ),
            (
                "tesla.keep_accessory_power_mode",
                "keep_accessory_power_mode",
                {"enable": False},
                {"enable": False},
            ),
            (
                "tesla.parental_controls_activate",
                "parental_controls_activate",
                {"pin": "1234"},
                {"pin": "1234"},
            ),
            (
                "tesla.parental_controls_deactivate",
                "parental_controls_deactivate",
                {"pin": "1234"},
                {"pin": "1234"},
            ),
            (
                "tesla.parental_controls_enable_setting",
                "parental_controls_enable_setting",
                {"setting": "Curfew", "enable": True},
                {"setting": "Curfew", "enable": True},
            ),
            (
                "tesla.parental_controls_set_speed_limit",
                "parental_controls_set_speed_limit",
                {"limit_mph": 65},
                {"limit_mph": 65.0},
            ),
            (
                "tesla.parental_controls_clear_pin_admin",
                "parental_controls_clear_pin_admin",
                {"confirm": True},
                {},
            ),
            (
                "tesla.set_scheduled_charging",
                "set_scheduled_charging",
                {"enable": True, "time": 120},
                {"enable": True, "time": 120},
            ),
            (
                "tesla.set_scheduled_charging",
                "set_scheduled_charging",
                {"enable": False},
                {"enable": False},
            ),
            (
                "tesla.set_scheduled_departure",
                "set_scheduled_departure",
                {
                    "enable": True,
                    "departure_time": 450,
                    "end_off_peak_time": 360,
                    "preconditioning_enabled": True,
                    "off_peak_charging_weekdays_only": True,
                },
                {
                    "enable": True,
                    "departure_time": 450,
                    "end_off_peak_time": 360,
                    "preconditioning_enabled": True,
                    "off_peak_charging_weekdays_only": True,
                },
            ),
            (
                "tesla.set_scheduled_departure",
                "set_scheduled_departure",
                {"enable": False},
                {"enable": False},
            ),
        ],
    )
    def test_routes_through_proxy(self, monkeypatch, capability, command, params, body):
        monkeypatch.setenv("TESLA_COMMAND_PROXY_URL", PROXY)
        session = fake_session([_ok()])
        adapter = _adapter_with(session)
        result = adapter.execute(
            capability, {"vehicle_tag": "5YJ3", **params}, _credentials()
        )
        assert result["result"] == {"result": True}
        args, kwargs = session.request.call_args
        assert args[0] == "POST"
        assert args[1] == f"{PROXY}/api/1/vehicles/5YJ3/command/{command}"
        assert kwargs["json"] == body

    def test_parental_controls_rejects_bad_pin(self, monkeypatch):
        monkeypatch.setenv("TESLA_COMMAND_PROXY_URL", PROXY)
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "tesla.parental_controls_activate",
                {"vehicle_tag": "5YJ3", "pin": "12a4"},
                _credentials(),
            )
        assert "4-digit" in exc.value.message

    def test_parental_controls_rejects_unknown_setting(self, monkeypatch):
        monkeypatch.setenv("TESLA_COMMAND_PROXY_URL", PROXY)
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "tesla.parental_controls_enable_setting",
                {"vehicle_tag": "5YJ3", "setting": "Radio", "enable": True},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST
        assert "SpeedLimit" in exc.value.message

    def test_parental_controls_clear_pin_admin_requires_confirm(self, monkeypatch):
        monkeypatch.setenv("TESLA_COMMAND_PROXY_URL", PROXY)
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "tesla.parental_controls_clear_pin_admin",
                {"vehicle_tag": "5YJ3"},
                _credentials(),
            )
        assert "confirm must be true" in exc.value.message

    def test_scheduled_charging_enable_requires_time(self, monkeypatch):
        monkeypatch.setenv("TESLA_COMMAND_PROXY_URL", PROXY)
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "tesla.set_scheduled_charging",
                {"vehicle_tag": "5YJ3", "enable": True},
                _credentials(),
            )
        assert "time" in exc.value.message

    def test_scheduled_departure_enable_requires_departure_time(self, monkeypatch):
        monkeypatch.setenv("TESLA_COMMAND_PROXY_URL", PROXY)
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "tesla.set_scheduled_departure",
                {"vehicle_tag": "5YJ3", "enable": True},
                _credentials(),
            )
        assert "departure_time" in exc.value.message


class TestDirectRestCommands:
    """Commands the proxy answers with invalid_command go direct to Fleet API."""

    @pytest.mark.parametrize(
        "capability,command,params,body",
        [
            (
                "tesla.sunroof_control",
                "sun_roof_control",
                {"state": "stop"},
                {"state": "stop"},
            ),
            (
                "tesla.steering_wheel_heat_level_request",
                "remote_steering_wheel_heat_level_request",
                {"level": 2},
                {"level": 2},
            ),
            (
                "tesla.auto_steering_wheel_heat_climate_request",
                "remote_auto_steering_wheel_heat_climate_request",
                {"on": True},
                {"on": True},
            ),
            (
                "tesla.upcoming_calendar_entries",
                "upcoming_calendar_entries",
                {"calendar_data": "payload"},
                {"calendar_data": "payload"},
            ),
        ],
    )
    def test_bypasses_proxy(self, monkeypatch, capability, command, params, body):
        monkeypatch.setenv("TESLA_COMMAND_PROXY_URL", PROXY)
        session = fake_session([_ok()])
        adapter = _adapter_with(session)
        result = adapter.execute(
            capability, {"vehicle_tag": "5YJ3", **params}, _credentials()
        )
        assert result["result"] == {"result": True}
        args, kwargs = session.request.call_args
        assert args[0] == "POST"
        assert args[1] == (
            f"{DEFAULT_FLEET_API_BASE}/api/1/vehicles/5YJ3/command/{command}"
        )
        assert kwargs["json"] == body
        assert kwargs["headers"]["Authorization"] == "Bearer tk_abc"

    def test_works_without_proxy(self):
        session = fake_session([_ok()])
        adapter = _adapter_with(session)
        adapter.execute(
            "tesla.sunroof_control",
            {"vehicle_tag": "5YJ3", "state": "vent"},
            _credentials(),
        )
        assert session.request.call_args.args[1].startswith(DEFAULT_FLEET_API_BASE)

    def test_403_is_command_rejection(self):
        session = fake_session(
            [
                FakeResponse(
                    403,
                    json_body={
                        "response": None,
                        "error": "Vehicle requires Tesla Vehicle Command protocol.",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "tesla.upcoming_calendar_entries",
                {"vehicle_tag": "5YJ3", "calendar_data": "payload"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST
        assert "upcoming_calendar_entries" in exc.value.message

    def test_sunroof_rejects_unknown_state(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "tesla.sunroof_control",
                {"vehicle_tag": "5YJ3", "state": "open"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()


class TestChargingInvoice:
    def test_pdf_is_returned_as_base64(self):
        pdf = b"%PDF-1.4 invoice"
        session = fake_session(
            [
                FakeResponse(
                    200, content=pdf, headers={"Content-Type": "application/pdf"}
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "tesla.get_charging_invoice", {"invoice_id": "abc-123"}, _credentials()
        )
        args, kwargs = session.request.call_args
        assert args[0] == "GET"
        assert args[1] == f"{DEFAULT_FLEET_API_BASE}/api/1/dx/charging/invoice/abc-123"
        assert "application/pdf" in kwargs["headers"]["Accept"]
        invoice = result["invoice"]
        assert invoice["invoice_id"] == "abc-123"
        assert invoice["content_type"] == "application/pdf"
        assert invoice["size_bytes"] == len(pdf)
        assert base64.b64decode(invoice["content_base64"]) == pdf

    def test_largest_invoice_fits_grpc_message_limit(self):
        from adapter import MAX_INVOICE_BYTES

        encoded = len(base64.b64encode(b"\0" * MAX_INVOICE_BYTES))
        assert encoded + 64 * 1024 < 4 * 1024 * 1024

    def test_json_body_passes_through(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"response": {"status": "pending"}},
                    headers={"Content-Type": "application/json; charset=utf-8"},
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "tesla.get_charging_invoice", {"invoice_id": "abc"}, _credentials()
        )
        assert result["invoice"] == {"status": "pending"}

    def test_oversized_pdf_rejected(self, monkeypatch):
        import adapter as adapter_module

        monkeypatch.setattr(adapter_module, "MAX_INVOICE_BYTES", 4)
        session = fake_session(
            [
                FakeResponse(
                    200,
                    content=b"%PDF-1.4",
                    headers={"Content-Type": "application/pdf"},
                )
            ]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "tesla.get_charging_invoice", {"invoice_id": "abc"}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST
        assert "limit" in exc.value.message


class TestPathIdValidation:
    @pytest.mark.parametrize(
        "capability,params",
        [
            ("tesla.get_charging_invoice", {"invoice_id": "../users/me"}),
            ("tesla.energy_site_info", {"site_id": "1/../../users"}),
            ("tesla.energy_live_status", {"site_id": "1?x=y"}),
            (
                "tesla.revoke_invitation",
                {"vehicle_tag": "5YJ3", "invitation_id": "1/x", "confirm": True},
            ),
        ],
    )
    def test_rejects_path_characters(self, capability, params):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(capability, params, _credentials())
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()

    def test_numeric_site_id_accepted(self):
        session = fake_session([_ok({"name": "Home"})])
        adapter = _adapter_with(session)
        adapter.execute("tesla.energy_site_info", {"site_id": 12345}, _credentials())
        assert session.request.call_args.args[1] == (
            f"{DEFAULT_FLEET_API_BASE}/api/1/energy_sites/12345/site_info"
        )


class TestScopeCoverage:
    def test_every_capability_is_under_a_scope_option(self):
        from capabilities import CAPABILITIES, _SCOPE_OPTIONS

        covered = {c for so in _SCOPE_OPTIONS for c in so["capabilities"]}
        missing = {c["capability_id"] for c in CAPABILITIES} - covered
        assert not missing, f"capabilities without a scope option: {missing}"


# ---- Handler/capability alignment ----------------------------------------


class TestCapabilityAlignment:
    """Every dispatch-table entry needs a matching capability declaration
    so the catalog the agent loads is the catalog the adapter accepts."""

    def test_handlers_match_capabilities(self):
        from adapter import _HANDLERS
        from capabilities import CAPABILITIES

        handler_ids = set(_HANDLERS.keys())
        capability_ids = {c["capability_id"] for c in CAPABILITIES}
        only_handlers = handler_ids - capability_ids
        only_capabilities = capability_ids - handler_ids
        assert not only_handlers, f"handlers without capability: {only_handlers}"
        assert not only_capabilities, (
            f"capabilities without handler: {only_capabilities}"
        )
