"""Tests for the Samsung SmartThings adapter."""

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

from adapter import API_BASE, SmartThingsAdapter


def _adapter_with(session) -> SmartThingsAdapter:
    adapter = SmartThingsAdapter()
    bound = session
    adapter._http_factory = lambda session=None: HTTPClient(
        base_url=API_BASE, session=bound, backoff_base=0, backoff_max=0
    )
    return adapter


def _credentials() -> dict:
    return {"personal_access_token": "PAT"}


class TestAuthRouting:
    def test_missing_credentials(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("smartthings.list_locations", {}, {})
        assert exc.value.code == BAD_REQUEST

    def test_accepts_access_token_alias(self):
        session = fake_session([FakeResponse(200, json_body={"items": []})])
        adapter = _adapter_with(session)
        adapter.execute("smartthings.list_locations", {}, {"access_token": "TOK"})
        headers = session.request.call_args.kwargs["headers"]
        assert headers["Authorization"] == "Bearer TOK"

    def test_unknown_capability(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("smartthings.nonexistent", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_sends_bearer_pat(self):
        session = fake_session([FakeResponse(200, json_body={"items": []})])
        adapter = _adapter_with(session)
        adapter.execute("smartthings.list_locations", {}, _credentials())
        call = session.request.call_args
        assert call.args[0] == "GET"
        assert call.args[1] == f"{API_BASE}/locations"
        assert call.kwargs["headers"]["Authorization"] == "Bearer PAT"


class TestErrorMapping:
    def test_401_invalid_token(self):
        session = fake_session([FakeResponse(401, json_body={"error": {}})])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("smartthings.list_locations", {}, _credentials())
        assert exc.value.code == INVALID_TOKEN

    def test_403_invalid_token(self):
        # 403 typically means PAT is missing scope; HTTPClient surfaces it as
        # INVALID_TOKEN — the spec says callers can treat this as "regenerate
        # the token with the right boxes checked".
        session = fake_session([FakeResponse(403, json_body={"error": {}})])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("smartthings.list_locations", {}, _credentials())
        assert exc.value.code == INVALID_TOKEN

    def test_404_not_found(self):
        session = fake_session([FakeResponse(404, json_body={"error": {}})])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "smartthings.get_device", {"device_id": "dev-1"}, _credentials()
            )
        assert exc.value.code == NOT_FOUND

    def test_429_rate_limited(self):
        session = fake_session([FakeResponse(429) for _ in range(4)])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("smartthings.list_locations", {}, _credentials())
        assert exc.value.code == RATE_LIMITED


class TestLocations:
    def test_list(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "items": [
                            {"locationId": "loc-1", "name": "Home"},
                            {"locationId": "loc-2", "name": "Cabin"},
                        ]
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("smartthings.list_locations", {}, _credentials())
        assert result["items"][0]["locationId"] == "loc-1"

    def test_get_requires_location_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("smartthings.get_location", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_get(self):
        session = fake_session(
            [FakeResponse(200, json_body={"locationId": "loc-1", "name": "Home"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "smartthings.get_location", {"location_id": "loc-1"}, _credentials()
        )
        assert result["locationId"] == "loc-1"
        url = session.request.call_args.args[1]
        assert url == f"{API_BASE}/locations/loc-1"


class TestRooms:
    def test_list(self):
        session = fake_session(
            [FakeResponse(200, json_body={"items": [{"roomId": "r-1"}]})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "smartthings.list_rooms", {"location_id": "loc-1"}, _credentials()
        )
        assert result["items"][0]["roomId"] == "r-1"
        url = session.request.call_args.args[1]
        assert url == f"{API_BASE}/locations/loc-1/rooms"


class TestDevices:
    def test_list_with_filters(self):
        session = fake_session(
            [FakeResponse(200, json_body={"items": [{"deviceId": "d-1"}]})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "smartthings.list_devices",
            {
                "location_id": "loc-1",
                "capability": "switch",
                "device_type": "ZIGBEE",
            },
            _credentials(),
        )
        call = session.request.call_args
        assert call.kwargs["params"] == {
            "locationId": "loc-1",
            "capability": "switch",
            "type": "ZIGBEE",
        }

    def test_list_drops_app_block(self):
        # SmartApp-installed devices carry an ``app`` block referencing the
        # OAuth client id; the adapter strips it. Identity fields stay.
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "items": [
                            {
                                "deviceId": "d-1",
                                "label": "Lamp",
                                "app": {
                                    "installedAppId": "iapp-1",
                                    "externalId": "ext-1",
                                },
                            }
                        ]
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("smartthings.list_devices", {}, _credentials())
        device = result["items"][0]
        assert device["deviceId"] == "d-1"
        assert device["label"] == "Lamp"
        assert "app" not in device

    def test_get_drops_app_block(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "deviceId": "d-1",
                        "label": "Lamp",
                        "app": {"installedAppId": "iapp-1"},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "smartthings.get_device", {"device_id": "d-1"}, _credentials()
        )
        assert result["deviceId"] == "d-1"
        assert "app" not in result

    def test_get_requires_device_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("smartthings.get_device", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_get_status(self):
        session = fake_session(
            [FakeResponse(200, json_body={"components": {"main": {}}})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "smartthings.get_device_status", {"device_id": "d-1"}, _credentials()
        )
        url = session.request.call_args.args[1]
        assert url == f"{API_BASE}/devices/d-1/status"

    def test_get_component_status_defaults_to_main(self):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)
        adapter.execute(
            "smartthings.get_component_status",
            {"device_id": "d-1"},
            _credentials(),
        )
        url = session.request.call_args.args[1]
        assert url == f"{API_BASE}/devices/d-1/components/main/status"

    def test_get_component_status_custom_component(self):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)
        adapter.execute(
            "smartthings.get_component_status",
            {"device_id": "d-1", "component_id": "button1"},
            _credentials(),
        )
        url = session.request.call_args.args[1]
        assert url == f"{API_BASE}/devices/d-1/components/button1/status"

    def test_get_capability_status(self):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)
        adapter.execute(
            "smartthings.get_capability_status",
            {"device_id": "d-1", "capability_id": "switch"},
            _credentials(),
        )
        url = session.request.call_args.args[1]
        assert (
            url == f"{API_BASE}/devices/d-1/components/main/capabilities/switch/status"
        )

    def test_get_device_health(self):
        session = fake_session(
            [FakeResponse(200, json_body={"deviceId": "d-1", "state": "ONLINE"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "smartthings.get_device_health", {"device_id": "d-1"}, _credentials()
        )
        assert result["state"] == "ONLINE"


class TestExecuteDeviceCommand:
    def test_basic_command(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"results": [{"id": "x", "status": "ACCEPTED"}]},
                )
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "smartthings.execute_device_command",
            {
                "device_id": "d-1",
                "commands": [{"capability": "switch", "command": "on"}],
            },
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.args[1] == f"{API_BASE}/devices/d-1/commands"
        body = call.kwargs["json"]
        assert body == {
            "commands": [
                {
                    "component": "main",
                    "capability": "switch",
                    "command": "on",
                    "arguments": [],
                }
            ]
        }

    def test_command_with_arguments_and_component(self):
        session = fake_session([FakeResponse(200, json_body={"results": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "smartthings.execute_device_command",
            {
                "device_id": "d-1",
                "commands": [
                    {
                        "component": "button1",
                        "capability": "switchLevel",
                        "command": "setLevel",
                        "arguments": [80],
                    }
                ],
            },
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body["commands"][0]["component"] == "button1"
        assert body["commands"][0]["arguments"] == [80]

    def test_requires_commands(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "smartthings.execute_device_command",
                {"device_id": "d-1"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_rejects_empty_commands(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "smartthings.execute_device_command",
                {"device_id": "d-1", "commands": []},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_rejects_command_missing_fields(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "smartthings.execute_device_command",
                {
                    "device_id": "d-1",
                    "commands": [{"capability": "switch"}],
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


class TestScenes:
    def test_list(self):
        session = fake_session(
            [
                FakeResponse(
                    200, json_body={"items": [{"sceneId": "s-1", "sceneName": "Night"}]}
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("smartthings.list_scenes", {}, _credentials())
        assert result["items"][0]["sceneId"] == "s-1"

    def test_list_with_location_filter(self):
        session = fake_session([FakeResponse(200, json_body={"items": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "smartthings.list_scenes", {"location_id": "loc-1"}, _credentials()
        )
        params = session.request.call_args.kwargs["params"]
        assert params == {"locationId": "loc-1"}

    def test_execute(self):
        session = fake_session([FakeResponse(200, json_body={"status": "success"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "smartthings.execute_scene",
            {"scene_id": "s-1"},
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.args[1] == f"{API_BASE}/scenes/s-1/execute"


class TestCapabilityCatalog:
    def test_list(self):
        session = fake_session(
            [FakeResponse(200, json_body={"items": [{"id": "switch", "version": 1}]})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("smartthings.list_capabilities", {}, _credentials())
        assert result["items"][0]["id"] == "switch"

    def test_get_default_version(self):
        session = fake_session([FakeResponse(200, json_body={"id": "switch"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "smartthings.get_capability",
            {"capability_id": "switch"},
            _credentials(),
        )
        url = session.request.call_args.args[1]
        assert url == f"{API_BASE}/capabilities/switch/1"

    def test_get_explicit_version(self):
        session = fake_session([FakeResponse(200, json_body={"id": "switch"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "smartthings.get_capability",
            {"capability_id": "switch", "version": 2},
            _credentials(),
        )
        url = session.request.call_args.args[1]
        assert url == f"{API_BASE}/capabilities/switch/2"


class TestDeviceHistory:
    def test_list(self):
        session = fake_session(
            [FakeResponse(200, json_body={"items": [{"value": "on"}]})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "smartthings.list_device_history",
            {"device_id": "d-1", "limit": 10},
            _credentials(),
        )
        assert result["items"][0]["value"] == "on"
        params = session.request.call_args.kwargs["params"]
        assert params == {"limit": 10}

    def test_404_surfaces_as_bad_request_with_upgrade_hint(self):
        # History API is gated to Plus/Pro tiers; spec says map 404 to
        # BAD_REQUEST with a hint rather than NOT_FOUND.
        session = fake_session([FakeResponse(404, json_body={"error": {}})])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "smartthings.list_device_history",
                {"device_id": "d-1"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST
        assert "Plus/Pro" in exc.value.message


class TestRules:
    def test_list(self):
        session = fake_session(
            [FakeResponse(200, json_body={"items": [{"id": "rule-1"}]})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "smartthings.list_rules", {"location_id": "loc-1"}, _credentials()
        )
        assert result["items"][0]["id"] == "rule-1"
        params = session.request.call_args.kwargs["params"]
        assert params == {"locationId": "loc-1"}

    def test_list_requires_location(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("smartthings.list_rules", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_execute(self):
        session = fake_session([FakeResponse(200, json_body={"executionId": "e-1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "smartthings.execute_rule",
            {"rule_id": "rule-1", "location_id": "loc-1"},
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.args[1] == f"{API_BASE}/rules/execute/rule-1"
        assert call.kwargs["params"] == {"locationId": "loc-1"}


class TestVerify:
    def test_success_issues_one_request(self):
        session = fake_session([FakeResponse(200, json_body={"items": []})])
        result = _adapter_with(session).verify(_credentials())
        assert result["verified"] is True
        assert result["verified_capability_id"] == "smartthings.list_locations"
        assert session.request.call_count == 1
        call = session.request.call_args
        assert call.args[0] == "GET"
        assert call.args[1] == f"{API_BASE}/locations"

    def test_401_no_fallback(self):
        session = fake_session([FakeResponse(401, json_body={"error": {}})])
        result = _adapter_with(session).verify(_credentials())
        assert result["verified"] is False
        assert result["error_code"] == INVALID_TOKEN
        assert session.request.call_count == 1

    def test_probe_is_declared_and_not_destructive(self):
        from capabilities import CAPABILITIES

        cap = next(
            c
            for c in CAPABILITIES
            if c["capability_id"] == "smartthings.list_locations"
        )
        assert not cap.get("destructive")


class TestCapabilityDeclarations:
    def test_every_capability_has_a_handler(self):
        from capabilities import CAPABILITIES

        adapter = _adapter_with(fake_session([]))
        for cap in CAPABILITIES:
            with pytest.raises(ExecutionError) as exc:
                adapter.execute(cap["capability_id"], {}, {})
            assert "unknown capability" not in exc.value.message

    def test_enum_from_references_resolve(self):
        from capabilities import CAPABILITIES
        from constellation_connector.servicer import _validate_enum_from_references

        _validate_enum_from_references(CAPABILITIES)


class TestPathSegments:
    def test_ids_are_url_encoded(self):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)
        adapter.execute(
            "smartthings.get_device", {"device_id": "a/../b?x=1"}, _credentials()
        )
        url = session.request.call_args.args[1]
        assert url == f"{API_BASE}/devices/a%2F..%2Fb%3Fx%3D1"

    def test_dot_segments_rejected(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "smartthings.get_driver", {"driver_id": ".."}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST


# (capability, params, method, path, query, body)
ROUTES = [
    (
        "smartthings.create_location",
        {"name": "Cabin", "country_code": "USA", "time_zone_id": "America/Denver"},
        "POST",
        "/locations",
        None,
        {"name": "Cabin", "countryCode": "USA", "timeZoneId": "America/Denver"},
    ),
    (
        "smartthings.update_location",
        {"location_id": "loc-1", "name": "Home", "temperature_scale": "C"},
        "PUT",
        "/locations/loc-1",
        None,
        {"name": "Home", "temperatureScale": "C"},
    ),
    (
        "smartthings.delete_location",
        {"location_id": "loc-1"},
        "DELETE",
        "/locations/loc-1",
        None,
        None,
    ),
    (
        "smartthings.get_room",
        {"location_id": "loc-1", "room_id": "r-1"},
        "GET",
        "/locations/loc-1/rooms/r-1",
        None,
        None,
    ),
    (
        "smartthings.create_room",
        {"location_id": "loc-1", "name": "Kitchen"},
        "POST",
        "/locations/loc-1/rooms",
        None,
        {"name": "Kitchen"},
    ),
    (
        "smartthings.update_room",
        {"location_id": "loc-1", "room_id": "r-1", "name": "Den"},
        "PUT",
        "/locations/loc-1/rooms/r-1",
        None,
        {"name": "Den"},
    ),
    (
        "smartthings.delete_room",
        {"location_id": "loc-1", "room_id": "r-1"},
        "DELETE",
        "/locations/loc-1/rooms/r-1",
        None,
        None,
    ),
    (
        "smartthings.get_mode",
        {"location_id": "loc-1", "mode_id": "m-1"},
        "GET",
        "/locations/loc-1/modes/m-1",
        None,
        None,
    ),
    (
        "smartthings.get_current_mode",
        {"location_id": "loc-1"},
        "GET",
        "/locations/loc-1/modes/current",
        None,
        None,
    ),
    (
        "smartthings.set_current_mode",
        {"location_id": "loc-1", "mode_id": "m-2"},
        "PUT",
        "/locations/loc-1/modes/current",
        None,
        {"modeId": "m-2"},
    ),
    (
        "smartthings.create_mode",
        {"location_id": "loc-1", "label": "Vacation"},
        "POST",
        "/locations/loc-1/modes",
        None,
        {"label": "Vacation"},
    ),
    (
        "smartthings.update_mode",
        {"location_id": "loc-1", "mode_id": "m-1", "label": "Party"},
        "PUT",
        "/locations/loc-1/modes/m-1",
        None,
        {"label": "Party"},
    ),
    (
        "smartthings.delete_mode",
        {
            "location_id": "loc-1",
            "mode_id": "m-1",
            "confirmation_request_id": "req-9",
        },
        "DELETE",
        "/locations/loc-1/modes/m-1",
        {"requestId": "req-9"},
        None,
    ),
    (
        "smartthings.delete_device",
        {"device_id": "d-1"},
        "DELETE",
        "/devices/d-1",
        None,
        None,
    ),
    (
        "smartthings.get_device_preferences",
        {"device_id": "d-1"},
        "GET",
        "/devices/d-1/preferences",
        None,
        None,
    ),
    (
        "smartthings.get_device_presentation",
        {"device_id": "d-1"},
        "GET",
        "/presentation",
        {"deviceId": "d-1"},
        None,
    ),
    (
        "smartthings.get_capability_presentation",
        {"capability_id": "acme.fan", "version": 2},
        "GET",
        "/capabilities/acme.fan/2/presentation",
        None,
        None,
    ),
    (
        "smartthings.get_capability_localization",
        {"capability_id": "switch", "locale": "ko"},
        "GET",
        "/capabilities/switch/1/i18n/ko",
        None,
        None,
    ),
    (
        "smartthings.get_rule",
        {"location_id": "loc-1", "rule_id": "rule-1"},
        "GET",
        "/rules/rule-1",
        {"locationId": "loc-1"},
        None,
    ),
    (
        "smartthings.delete_rule",
        {"location_id": "loc-1", "rule_id": "rule-1"},
        "DELETE",
        "/rules/rule-1",
        {"locationId": "loc-1"},
        None,
    ),
    (
        "smartthings.get_installed_app",
        {"installed_app_id": "ia-1"},
        "GET",
        "/installedapps/ia-1",
        None,
        None,
    ),
    (
        "smartthings.delete_installed_app",
        {"installed_app_id": "ia-1"},
        "DELETE",
        "/installedapps/ia-1",
        None,
        None,
    ),
    (
        "smartthings.get_installed_app_config",
        {"installed_app_id": "ia-1", "configuration_id": "cfg-1"},
        "GET",
        "/installedapps/ia-1/configs/cfg-1",
        None,
        None,
    ),
    (
        "smartthings.get_device_profile",
        {"device_profile_id": "dp-1"},
        "GET",
        "/deviceprofiles/dp-1",
        None,
        None,
    ),
    (
        "smartthings.delete_device_profile",
        {"device_profile_id": "dp-1"},
        "DELETE",
        "/deviceprofiles/dp-1",
        None,
        None,
    ),
    (
        "smartthings.get_driver",
        {"driver_id": "drv-1"},
        "GET",
        "/drivers/drv-1",
        None,
        None,
    ),
    (
        "smartthings.get_driver_revision",
        {"driver_id": "drv-1", "version": "2024-01-01T00:00:00"},
        "GET",
        "/drivers/drv-1/versions/2024-01-01T00%3A00%3A00",
        None,
        None,
    ),
    (
        "smartthings.delete_driver",
        {"driver_id": "drv-1"},
        "DELETE",
        "/drivers/drv-1",
        None,
        None,
    ),
    (
        "smartthings.get_channel",
        {"channel_id": "ch-1"},
        "GET",
        "/distchannels/ch-1",
        None,
        None,
    ),
    (
        "smartthings.create_channel",
        {"name": "Mine", "description": "Beta drivers"},
        "POST",
        "/distchannels",
        None,
        {"name": "Mine", "type": "DRIVER", "description": "Beta drivers"},
    ),
    (
        "smartthings.update_channel",
        {"channel_id": "ch-1", "name": "Renamed"},
        "PUT",
        "/distchannels/ch-1",
        None,
        {"name": "Renamed"},
    ),
    (
        "smartthings.delete_channel",
        {"channel_id": "ch-1"},
        "DELETE",
        "/distchannels/ch-1",
        None,
        None,
    ),
    (
        "smartthings.get_channel_driver",
        {"channel_id": "ch-1", "driver_id": "drv-1"},
        "GET",
        "/distchannels/ch-1/drivers/drv-1",
        None,
        None,
    ),
    (
        "smartthings.assign_channel_driver",
        {"channel_id": "ch-1", "driver_id": "drv-1", "version": "v1"},
        "POST",
        "/distchannels/ch-1/drivers",
        None,
        {"driverId": "drv-1", "version": "v1"},
    ),
    (
        "smartthings.update_channel_driver",
        {"channel_id": "ch-1", "driver_id": "drv-1", "version": "v2"},
        "PUT",
        "/distchannels/ch-1/drivers/drv-1",
        None,
        {"version": "v2"},
    ),
    (
        "smartthings.remove_channel_driver",
        {"channel_id": "ch-1", "driver_id": "drv-1"},
        "DELETE",
        "/distchannels/ch-1/drivers/drv-1",
        None,
        None,
    ),
    (
        "smartthings.enroll_hub",
        {"channel_id": "ch-1", "hub_id": "hub-1"},
        "POST",
        "/distchannels/ch-1/hubs/hub-1",
        None,
        {},
    ),
    (
        "smartthings.unenroll_hub",
        {"channel_id": "ch-1", "hub_id": "hub-1"},
        "DELETE",
        "/distchannels/ch-1/hubs/hub-1",
        None,
        None,
    ),
    (
        "smartthings.get_hub",
        {"hub_id": "hub-1"},
        "GET",
        "/hubdevices/hub-1",
        None,
        None,
    ),
    (
        "smartthings.get_hub_characteristics",
        {"hub_id": "hub-1"},
        "GET",
        "/hubdevices/hub-1/characteristics",
        None,
        None,
    ),
    (
        "smartthings.get_hub_driver",
        {"hub_id": "hub-1", "driver_id": "drv-1"},
        "GET",
        "/hubdevices/hub-1/drivers/drv-1",
        None,
        None,
    ),
    (
        "smartthings.install_hub_driver",
        {"hub_id": "hub-1", "driver_id": "drv-1", "channel_id": "ch-1"},
        "PUT",
        "/hubdevices/hub-1/drivers/drv-1",
        None,
        {"channelId": "ch-1"},
    ),
    (
        "smartthings.uninstall_hub_driver",
        {"hub_id": "hub-1", "driver_id": "drv-1"},
        "DELETE",
        "/hubdevices/hub-1/drivers/drv-1",
        None,
        None,
    ),
    (
        "smartthings.switch_device_driver",
        {
            "hub_id": "hub-1",
            "device_id": "d-1",
            "driver_id": "drv-2",
            "force_update": True,
        },
        "PATCH",
        "/hubdevices/hub-1/childdevice/d-1",
        {"forceUpdate": "true"},
        {"driverId": "drv-2"},
    ),
    (
        "smartthings.get_smart_app",
        {"app_id": "app-1"},
        "GET",
        "/apps/app-1",
        None,
        None,
    ),
    (
        "smartthings.update_smart_app",
        {
            "app_id": "app-1",
            "display_name": "Hook",
            "description": "Webhook app",
            "app_type": "WEBHOOK_SMART_APP",
            "classifications": ["AUTOMATION"],
            "target_url": "https://example.com/hook",
            "signature_type": "ST_PADLOCK",
            "require_confirmation": True,
        },
        "PUT",
        "/apps/app-1",
        {"signatureType": "ST_PADLOCK", "requireConfirmation": "true"},
        {
            "appType": "WEBHOOK_SMART_APP",
            "displayName": "Hook",
            "description": "Webhook app",
            "classifications": ["AUTOMATION"],
            "webhookSmartApp": {"targetUrl": "https://example.com/hook"},
        },
    ),
    (
        "smartthings.delete_smart_app",
        {"app_id": "app-1"},
        "DELETE",
        "/apps/app-1",
        None,
        None,
    ),
    (
        "smartthings.get_smart_app_oauth",
        {"app_id": "app-1"},
        "GET",
        "/apps/app-1/oauth",
        None,
        None,
    ),
    (
        "smartthings.update_smart_app_oauth",
        {
            "app_id": "app-1",
            "client_name": "Client",
            "scopes": ["r:devices:*"],
            "redirect_uris": ["https://example.com/cb"],
        },
        "PUT",
        "/apps/app-1/oauth",
        None,
        {
            "clientName": "Client",
            "scope": ["r:devices:*"],
            "redirectUris": ["https://example.com/cb"],
        },
    ),
    (
        "smartthings.get_smart_app_tags",
        {"app_id": "app-1"},
        "GET",
        "/apps/app-1/tags",
        None,
        None,
    ),
    (
        "smartthings.replace_smart_app_tags",
        {"app_id": "app-1", "tags": {"env": "prod"}},
        "PUT",
        "/apps/app-1/tags",
        None,
        {"tags": {"env": "prod"}},
    ),
    (
        "smartthings.update_smart_app_tags",
        {"app_id": "app-1", "upserts": {"env": "dev"}, "removals": ["old"]},
        "PATCH",
        "/apps/app-1/tags",
        None,
        {"upserts": {"env": "dev"}, "removals": ["old"]},
    ),
    (
        "smartthings.register_smart_app",
        {"app_id": "app-1"},
        "PUT",
        "/apps/app-1/register",
        None,
        {},
    ),
    (
        "smartthings.update_smart_app_signature_type",
        {"app_id": "app-1", "signature_type": "APP_RSA"},
        "PUT",
        "/apps/app-1/signature-type",
        None,
        {"signatureType": "APP_RSA"},
    ),
    (
        "smartthings.get_custom_preference",
        {"preference_id": "acme.speed"},
        "GET",
        "/devicepreferences/acme.speed",
        None,
        None,
    ),
    (
        "smartthings.create_custom_preference",
        {
            "name": "speed",
            "title": "Speed",
            "preference_type": "integer",
            "definition": {"minimum": 1, "maximum": 5},
            "required": False,
        },
        "POST",
        "/devicepreferences",
        None,
        {
            "name": "speed",
            "title": "Speed",
            "preferenceType": "integer",
            "definition": {"minimum": 1, "maximum": 5},
            "required": False,
        },
    ),
    (
        "smartthings.update_custom_preference",
        {
            "preference_id": "acme.speed",
            "name": "speed",
            "title": "Fan speed",
            "preference_type": "integer",
            "definition": {"minimum": 1},
            "description": "How fast",
        },
        "PUT",
        "/devicepreferences/acme.speed",
        None,
        {
            "name": "speed",
            "title": "Fan speed",
            "preferenceType": "integer",
            "definition": {"minimum": 1},
            "description": "How fast",
        },
    ),
    (
        "smartthings.get_custom_preference_localization",
        {"preference_id": "acme.speed", "locale": "ko"},
        "GET",
        "/devicepreferences/acme.speed/i18n/ko",
        None,
        None,
    ),
    (
        "smartthings.create_custom_preference_localization",
        {
            "preference_id": "acme.speed",
            "locale": "fr",
            "label": "Vitesse",
            "options": {"low": "Lent"},
        },
        "POST",
        "/devicepreferences/acme.speed/i18n",
        None,
        {"tag": "fr", "label": "Vitesse", "options": {"low": "Lent"}},
    ),
    (
        "smartthings.update_custom_preference_localization",
        {
            "preference_id": "acme.speed",
            "locale": "fr",
            "label": "Vitesse",
            "description": "Rapidite",
        },
        "PUT",
        "/devicepreferences/acme.speed/i18n/fr",
        None,
        {"tag": "fr", "label": "Vitesse", "description": "Rapidite"},
    ),
    (
        "smartthings.create_capability",
        {
            "name": "Fan Speed",
            "namespace": "acme",
            "attributes": {"speed": {"schema": {}}},
        },
        "POST",
        "/capabilities",
        {"namespace": "acme"},
        {"name": "Fan Speed", "attributes": {"speed": {"schema": {}}}},
    ),
    (
        "smartthings.update_capability",
        {"capability_id": "acme.fanSpeed", "version": 1, "commands": {"set": {}}},
        "PUT",
        "/capabilities/acme.fanSpeed/1",
        None,
        {"commands": {"set": {}}},
    ),
    (
        "smartthings.delete_capability",
        {"capability_id": "acme.fanSpeed", "version": 2},
        "DELETE",
        "/capabilities/acme.fanSpeed/2",
        None,
        None,
    ),
    (
        "smartthings.create_capability_localization",
        {"capability_id": "acme.fanSpeed", "locale": "de", "label": "Lüfter"},
        "POST",
        "/capabilities/acme.fanSpeed/1/i18n",
        None,
        {"tag": "de", "label": "Lüfter"},
    ),
    (
        "smartthings.update_capability_localization",
        {
            "capability_id": "acme.fanSpeed",
            "locale": "de",
            "label": "Lüfter",
            "attributes": {"speed": {"label": "Stufe"}},
        },
        "PUT",
        "/capabilities/acme.fanSpeed/1/i18n/de",
        None,
        {"tag": "de", "label": "Lüfter", "attributes": {"speed": {"label": "Stufe"}}},
    ),
    (
        "smartthings.merge_capability_localization",
        {"capability_id": "acme.fanSpeed", "locale": "de", "description": "Neu"},
        "PATCH",
        "/capabilities/acme.fanSpeed/1/i18n/de",
        None,
        {"tag": "de", "description": "Neu"},
    ),
    (
        "smartthings.create_capability_presentation",
        {
            "capability_id": "acme.fanSpeed",
            "version": 1,
            "dashboard": {"states": []},
            "detail_view": [{"label": "Speed"}],
        },
        "POST",
        "/capabilities/acme.fanSpeed/1/presentation",
        None,
        {
            "id": "acme.fanSpeed",
            "version": 1,
            "dashboard": {"states": []},
            "detailView": [{"label": "Speed"}],
        },
    ),
    (
        "smartthings.update_capability_presentation",
        {
            "capability_id": "acme.fanSpeed",
            "automation": {"conditions": []},
            "presentation_settings": {"temperatureConversions": []},
        },
        "PUT",
        "/capabilities/acme.fanSpeed/1/presentation",
        None,
        {
            "automation": {"conditions": []},
            "presentationSettings": {"temperatureConversions": []},
        },
    ),
    (
        "smartthings.get_presentation",
        {"presentation_id": "vid-1", "manufacturer_name": "acme"},
        "GET",
        "/presentation",
        {"presentationId": "vid-1", "manufacturerName": "acme"},
        None,
    ),
    (
        "smartthings.get_device_config",
        {"presentation_id": "vid-1"},
        "GET",
        "/presentation/deviceconfig",
        {"presentationId": "vid-1"},
        None,
    ),
    (
        "smartthings.create_device_config",
        {"device_profile_id": "dp-1", "detail_view": [{"component": "main"}]},
        "POST",
        "/presentation/deviceconfig",
        None,
        {
            "type": "profile",
            "deviceProfileId": "dp-1",
            "detailView": [{"component": "main"}],
        },
    ),
]


class TestRoutes:
    @pytest.mark.parametrize(
        "capability,params,method,path,query,body",
        ROUTES,
        ids=[r[0] for r in ROUTES],
    )
    def test_route(self, capability, params, method, path, query, body):
        session = fake_session([FakeResponse(200, json_body={"id": "x"})])
        adapter = _adapter_with(session)
        result = adapter.execute(capability, params, _credentials())
        call = session.request.call_args
        assert call.args[0] == method
        assert call.args[1] == f"{API_BASE}{path}"
        assert call.kwargs.get("params") == query
        assert call.kwargs.get("json") == body
        if body is not None:
            assert call.kwargs["headers"]["Content-Type"] == "application/json"
        assert result == {"id": "x"}

    def test_empty_delete_reports_deleted(self):
        session = fake_session([FakeResponse(204)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "smartthings.delete_room",
            {"location_id": "loc-1", "room_id": "r-1"},
            _credentials(),
        )
        assert result == {"deleted": True}

    def test_delete_mode_without_confirmation_sends_no_query(self):
        session = fake_session([FakeResponse(204)])
        adapter = _adapter_with(session)
        adapter.execute(
            "smartthings.delete_mode",
            {"location_id": "loc-1", "mode_id": "m-1"},
            _credentials(),
        )
        assert not session.request.call_args.kwargs.get("params")

    def test_create_location_requires_country(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "smartthings.create_location", {"name": "Cabin"}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST


# (capability, params, path, query, upstream payload)
LIST_ROUTES = [
    (
        "smartthings.list_modes",
        {"location_id": "loc-1"},
        "/locations/loc-1/modes",
        None,
        {"items": [{"id": "m-1", "label": "Home"}]},
    ),
    (
        "smartthings.list_namespaced_capabilities",
        {"namespace": "acme"},
        "/capabilities/namespaces/acme",
        None,
        {"items": [{"id": "acme.fan"}], "_links": {}},
    ),
    (
        "smartthings.list_capability_versions",
        {"capability_id": "switch"},
        "/capabilities/switch",
        None,
        {"items": [{"id": "switch", "version": 1}], "_links": {}},
    ),
    (
        "smartthings.list_capability_localizations",
        {"capability_id": "switch", "version": 1},
        "/capabilities/switch/1/i18n",
        None,
        {"items": [{"tag": "en"}]},
    ),
    (
        "smartthings.list_installed_apps",
        {"location_id": "loc-1", "status": "AUTHORIZED"},
        "/installedapps",
        {"locationId": "loc-1", "installedAppStatus": "AUTHORIZED"},
        {"items": [{"installedAppId": "ia-1"}], "_links": {}},
    ),
    (
        "smartthings.list_installed_app_configs",
        {"installed_app_id": "ia-1", "status": "DONE"},
        "/installedapps/ia-1/configs",
        {"configurationStatus": "DONE"},
        {"items": [{"configurationId": "cfg-1"}]},
    ),
    (
        "smartthings.list_device_profiles",
        {},
        "/deviceprofiles",
        None,
        {"items": [{"id": "dp-1"}], "_links": {}},
    ),
    (
        "smartthings.list_drivers",
        {},
        "/drivers",
        None,
        {"items": [{"driverId": "drv-1"}], "_links": {}},
    ),
    (
        "smartthings.list_default_drivers",
        {},
        "/drivers/default",
        None,
        {"items": [{"driverId": "drv-0"}]},
    ),
    (
        "smartthings.list_channels",
        {"hub_id": "hub-1", "include_read_only": True},
        "/distchannels",
        {"type": "HUB", "subscriberId": "hub-1", "includeReadOnly": "true"},
        {"items": [{"channelId": "ch-1"}], "_links": {}},
    ),
    (
        "smartthings.list_channel_drivers",
        {"channel_id": "ch-1"},
        "/distchannels/ch-1/drivers",
        None,
        {"items": [{"driverId": "drv-1"}]},
    ),
    (
        "smartthings.list_hub_channels",
        {"hub_id": "hub-1"},
        "/hubdevices/hub-1/channels",
        {"channelType": "DRIVERS"},
        [{"channelId": "ch-1"}],
    ),
    (
        "smartthings.list_hub_drivers",
        {"hub_id": "hub-1", "device_id": "d-1"},
        "/hubdevices/hub-1/drivers",
        {"deviceId": "d-1"},
        [{"driverId": "drv-1"}],
    ),
    (
        "smartthings.list_smart_apps",
        {"app_type": "WEBHOOK_SMART_APP", "classification": "AUTOMATION"},
        "/apps",
        {"appType": "WEBHOOK_SMART_APP", "classification": "AUTOMATION"},
        {"items": [{"appId": "app-1"}], "_links": {}},
    ),
    (
        "smartthings.list_custom_preference_localizations",
        {"preference_id": "acme.speed"},
        "/devicepreferences/acme.speed/i18n",
        None,
        {"items": [{"tag": "en"}]},
    ),
]


class TestListRoutes:
    @pytest.mark.parametrize(
        "capability,params,path,query,payload",
        LIST_ROUTES,
        ids=[r[0] for r in LIST_ROUTES],
    )
    def test_list(self, capability, params, path, query, payload):
        session = fake_session([FakeResponse(200, json_body=payload)])
        adapter = _adapter_with(session)
        result = adapter.execute(capability, params, _credentials())
        call = session.request.call_args
        assert call.args[0] == "GET"
        assert call.args[1] == f"{API_BASE}{path}"
        assert call.kwargs.get("params") == query
        expected = payload if isinstance(payload, list) else payload["items"]
        assert result == {"items": expected}


class TestDeviceWrites:
    def test_update_device_drops_app_block(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "deviceId": "d-1",
                        "label": "Desk Lamp",
                        "app": {"installedAppId": "ia-1"},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "smartthings.update_device",
            {
                "device_id": "d-1",
                "label": "Desk Lamp",
                "location_id": "loc-1",
                "room_id": "r-2",
            },
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "PUT"
        assert call.args[1] == f"{API_BASE}/devices/d-1"
        assert call.kwargs["json"] == {"label": "Desk Lamp", "roomId": "r-2"}
        assert result == {"deviceId": "d-1", "label": "Desk Lamp"}

    def test_update_device_requires_a_change(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "smartthings.update_device", {"device_id": "d-1"}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST


class TestVirtualDevices:
    def test_list_drops_app_block(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"items": [{"deviceId": "v-1", "app": {"x": 1}}]},
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "smartthings.list_virtual_devices",
            {"location_id": "loc-1"},
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[1] == f"{API_BASE}/virtualdevices"
        assert call.kwargs["params"] == {"locationId": "loc-1"}
        assert result == {"items": [{"deviceId": "v-1"}]}

    def test_create_from_prototype(self):
        session = fake_session([FakeResponse(200, json_body={"deviceId": "v-1"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "smartthings.create_virtual_device",
            {
                "name": "Fake Switch",
                "location_id": "loc-1",
                "room_id": "r-1",
                "prototype": "VIRTUAL_SWITCH",
            },
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.args[1] == f"{API_BASE}/virtualdevices/prototypes"
        assert call.kwargs["json"] == {
            "name": "Fake Switch",
            "owner": {"ownerType": "LOCATION", "ownerId": "loc-1"},
            "roomId": "r-1",
            "prototype": "VIRTUAL_SWITCH",
        }
        assert result == {"deviceId": "v-1"}

    def test_create_from_profile(self):
        session = fake_session([FakeResponse(200, json_body={"deviceId": "v-2"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "smartthings.create_virtual_device_from_profile",
            {
                "name": "Custom",
                "location_id": "loc-1",
                "device_profile_id": "dp-1",
                "execution_target": "LOCAL",
                "hub_id": "hub-1",
            },
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[1] == f"{API_BASE}/virtualdevices"
        assert call.kwargs["json"]["deviceProfileId"] == "dp-1"
        assert call.kwargs["json"]["executionTarget"] == "LOCAL"
        assert call.kwargs["json"]["hubId"] == "hub-1"

    def test_create_events(self):
        session = fake_session([FakeResponse(200, json_body={"stateChanges": [True]})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "smartthings.create_virtual_device_events",
            {
                "device_id": "v-1",
                "events": [
                    {"capability": "switch", "attribute": "switch", "value": "on"},
                    {
                        "component": "main",
                        "capability": "temperatureMeasurement",
                        "attribute": "temperature",
                        "value": 70,
                        "unit": "F",
                    },
                ],
            },
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.args[1] == f"{API_BASE}/virtualdevices/v-1/events"
        assert call.kwargs["json"] == {
            "deviceEvents": [
                {
                    "component": "main",
                    "capability": "switch",
                    "attribute": "switch",
                    "value": "on",
                },
                {
                    "component": "main",
                    "capability": "temperatureMeasurement",
                    "attribute": "temperature",
                    "value": 70,
                    "unit": "F",
                },
            ]
        }
        assert result == {"stateChanges": [True]}

    def test_events_require_attribute(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "smartthings.create_virtual_device_events",
                {"device_id": "v-1", "events": [{"capability": "switch"}]},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


class TestRuleWrites:
    ACTIONS = [
        {
            "if": {
                "equals": {
                    "left": {"location": {"attribute": "Mode"}},
                    "right": {"string": "m-1"},
                },
                "then": [],
            }
        }
    ]

    def test_create(self):
        session = fake_session([FakeResponse(200, json_body={"id": "rule-9"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "smartthings.create_rule",
            {
                "location_id": "loc-1",
                "name": "Night lights",
                "actions": self.ACTIONS,
                "time_zone_id": "Europe/Berlin",
            },
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.args[1] == f"{API_BASE}/rules"
        assert call.kwargs["params"] == {"locationId": "loc-1"}
        assert call.kwargs["json"] == {
            "name": "Night lights",
            "actions": self.ACTIONS,
            "timeZoneId": "Europe/Berlin",
        }
        assert result == {"id": "rule-9"}

    def test_update(self):
        session = fake_session([FakeResponse(200, json_body={"id": "rule-1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "smartthings.update_rule",
            {
                "location_id": "loc-1",
                "rule_id": "rule-1",
                "name": "Renamed",
                "actions": self.ACTIONS,
            },
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "PUT"
        assert call.args[1] == f"{API_BASE}/rules/rule-1"
        assert call.kwargs["params"] == {"locationId": "loc-1"}
        assert call.kwargs["json"] == {"name": "Renamed", "actions": self.ACTIONS}

    def test_requires_actions(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "smartthings.create_rule",
                {"location_id": "loc-1", "name": "x", "actions": []},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


class TestDeviceProfileWrites:
    COMPONENTS = [
        {"id": "main", "capabilities": [{"id": "switch", "version": 1}]},
    ]

    def test_create(self):
        session = fake_session([FakeResponse(200, json_body={"id": "dp-9"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "smartthings.create_device_profile",
            {
                "name": "simple-switch",
                "components": self.COMPONENTS,
                "metadata": {"deviceType": "Switch"},
            },
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.args[1] == f"{API_BASE}/deviceprofiles"
        assert call.kwargs["json"] == {
            "name": "simple-switch",
            "components": self.COMPONENTS,
            "metadata": {"deviceType": "Switch"},
        }
        assert result == {"id": "dp-9"}

    def test_update(self):
        session = fake_session([FakeResponse(200, json_body={"id": "dp-1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "smartthings.update_device_profile",
            {
                "device_profile_id": "dp-1",
                "components": self.COMPONENTS,
                "presentation_id": "vid-1",
            },
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "PUT"
        assert call.args[1] == f"{API_BASE}/deviceprofiles/dp-1"
        assert call.kwargs["json"] == {
            "components": self.COMPONENTS,
            "presentationId": "vid-1",
        }

    def test_requires_components(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "smartthings.create_device_profile",
                {"name": "x"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


class TestChannelWrites:
    def test_update_requires_a_field(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "smartthings.update_channel", {"channel_id": "ch-1"}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST


class TestListFilters:
    def test_list_devices_extra_filters(self):
        session = fake_session([FakeResponse(200, json_body={"items": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "smartthings.list_devices",
            {
                "device_ids": ["d-1", "d-2"],
                "include_status": True,
                "include_health": False,
            },
            _credentials(),
        )
        assert session.request.call_args.kwargs["params"] == {
            "deviceId": ["d-1", "d-2"],
            "includeStatus": "true",
            "includeHealth": "false",
        }

    def test_list_rules_paging(self):
        session = fake_session([FakeResponse(200, json_body={"items": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "smartthings.list_rules",
            {"location_id": "loc-1", "max": 10, "offset": 20},
            _credentials(),
        )
        assert session.request.call_args.kwargs["params"] == {
            "locationId": "loc-1",
            "max": 10,
            "offset": 20,
        }


class TestPagination:
    def _page(self, items, next_href=None):
        links = {"next": {"href": next_href}} if next_href else {}
        return FakeResponse(200, json_body={"items": items, "_links": links})

    def test_follows_next_links(self):
        session = fake_session(
            [
                self._page(
                    [{"appId": "a-1"}],
                    "https://api.smartthings.com/v1/apps?appType=WEBHOOK_SMART_APP&page=2",
                ),
                self._page([{"appId": "a-2"}]),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "smartthings.list_smart_apps",
            {"app_type": "WEBHOOK_SMART_APP"},
            _credentials(),
        )
        first, second = session.request.call_args_list
        assert first.args[1] == f"{API_BASE}/apps"
        assert first.kwargs["params"] == {"appType": "WEBHOOK_SMART_APP"}
        assert second.args[1] == f"{API_BASE}/apps?appType=WEBHOOK_SMART_APP&page=2"
        assert not second.kwargs.get("params")
        assert result == {"items": [{"appId": "a-1"}, {"appId": "a-2"}]}

    def test_ignores_next_link_on_other_host(self):
        session = fake_session(
            [self._page([{"id": "dp-1"}], "https://evil.example/v1/deviceprofiles")]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("smartthings.list_device_profiles", {}, _credentials())
        assert session.request.call_count == 1
        assert result == {"items": [{"id": "dp-1"}]}

    def test_marks_truncated_after_page_cap(self):
        href = "https://api.smartthings.com/v1/drivers?page=next"
        session = fake_session(
            [self._page([{"driverId": f"d-{i}"}], href) for i in range(20)]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("smartthings.list_drivers", {}, _credentials())
        assert session.request.call_count == 20
        assert len(result["items"]) == 20
        assert result["truncated"] is True

    def test_virtual_devices_scrub_every_page(self):
        session = fake_session(
            [
                self._page(
                    [{"deviceId": "v-1", "app": {"installedAppId": "x"}}],
                    "https://api.smartthings.com/v1/virtualdevices?page=2",
                ),
                self._page([{"deviceId": "v-2", "app": {"installedAppId": "y"}}]),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("smartthings.list_virtual_devices", {}, _credentials())
        assert result == {"items": [{"deviceId": "v-1"}, {"deviceId": "v-2"}]}

    def test_list_rules_returns_next_offset(self):
        payload = {
            "items": [{"id": "r-1"}],
            "_links": {
                "next": {
                    "href": "https://api.smartthings.com/v1/rules?locationId=loc-1&max=1&offset=1"
                }
            },
        }
        session = fake_session([FakeResponse(200, json_body=payload)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "smartthings.list_rules",
            {"location_id": "loc-1", "max": 1},
            _credentials(),
        )
        assert session.request.call_count == 1
        assert result == {"items": [{"id": "r-1"}], "next_offset": 1}


class TestDevicePreferences:
    def test_sends_versioned_accept_header(self):
        session = fake_session([FakeResponse(200, json_body={"values": {}})])
        adapter = _adapter_with(session)
        adapter.execute(
            "smartthings.get_device_preferences", {"device_id": "d-1"}, _credentials()
        )
        headers = session.request.call_args.kwargs["headers"]
        assert headers["Accept"] == "application/vnd.smartthings+json;v=20170916"
        assert headers["Authorization"] == "Bearer PAT"


class TestLocationHistory:
    def test_list_returns_next_cursor(self):
        payload = {
            "items": [{"deviceId": "d-1", "value": "on", "epoch": 1700}],
            "_links": {
                "next": {
                    "href": (
                        "https://api.smartthings.com/v1/history/devices"
                        "?locationId=loc-1&pagingBeforeEpoch=1700"
                        "&pagingBeforeHash=-42&limit=1"
                    )
                }
            },
        }
        session = fake_session([FakeResponse(200, json_body=payload)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "smartthings.list_location_history",
            {
                "location_id": "loc-1",
                "device_ids": ["d-1"],
                "limit": 1,
                "before_epoch": 1800,
                "before_hash": 7,
            },
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "GET"
        assert call.args[1] == f"{API_BASE}/history/devices"
        assert call.kwargs["params"] == {
            "locationId": "loc-1",
            "deviceId": ["d-1"],
            "limit": 1,
            "pagingBeforeEpoch": 1800,
            "pagingBeforeHash": 7,
        }
        assert result == {
            "items": payload["items"],
            "next": {"before_epoch": 1700, "before_hash": -42},
        }

    def test_last_page_has_no_next(self):
        session = fake_session(
            [FakeResponse(200, json_body={"items": [], "_links": {}})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "smartthings.list_location_history",
            {"location_id": "loc-1", "oldest_first": True},
            _credentials(),
        )
        assert session.request.call_args.kwargs["params"] == {
            "locationId": "loc-1",
            "oldestFirst": "true",
        }
        assert result == {"items": []}

    def test_404_surfaces_upgrade_hint(self):
        session = fake_session([FakeResponse(404, json_body={"error": {}})])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "smartthings.list_location_history",
                {"location_id": "loc-1"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST
        assert "Plus/Pro" in exc.value.message

    def test_requires_location(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("smartthings.list_location_history", {}, _credentials())
        assert exc.value.code == BAD_REQUEST


class TestSmartApps:
    def test_create_scrubs_client_secret(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "app": {"appId": "app-1", "appName": "my-app"},
                        "oauthClientId": "client-1",
                        "oauthClientSecret": "s3cret",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "smartthings.create_smart_app",
            {
                "app_name": "my-app",
                "display_name": "My App",
                "description": "Does things",
                "app_type": "API_ONLY",
                "classifications": ["CONNECTED_SERVICE"],
                "target_url": "https://example.com/events",
                "icon_image_url": "https://example.com/icon.png",
                "principal_type": "LOCATION",
                "oauth_client_name": "My App",
                "oauth_scopes": ["r:devices:*"],
                "redirect_uris": ["https://example.com/cb"],
            },
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.args[1] == f"{API_BASE}/apps"
        assert call.kwargs["json"] == {
            "appName": "my-app",
            "appType": "API_ONLY",
            "displayName": "My App",
            "description": "Does things",
            "classifications": ["CONNECTED_SERVICE"],
            "iconImage": {"url": "https://example.com/icon.png"},
            "apiOnly": {"targetUrl": "https://example.com/events"},
            "principalType": "LOCATION",
            "oauth": {
                "clientName": "My App",
                "scope": ["r:devices:*"],
                "redirectUris": ["https://example.com/cb"],
            },
        }
        assert "oauthClientSecret" not in result
        assert result["oauthClientId"] == "client-1"

    def test_lambda_app_requires_functions(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "smartthings.create_smart_app",
                {
                    "app_name": "fn",
                    "display_name": "Fn",
                    "description": "Lambda",
                    "app_type": "LAMBDA_SMART_APP",
                    "classifications": ["AUTOMATION"],
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_lambda_app_body(self):
        session = fake_session([FakeResponse(200, json_body={"appId": "app-2"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "smartthings.update_smart_app",
            {
                "app_id": "app-2",
                "display_name": "Fn",
                "description": "Lambda",
                "app_type": "LAMBDA_SMART_APP",
                "classifications": ["AUTOMATION"],
                "lambda_functions": ["arn:aws:lambda:us-east-1:1:function:x"],
                "single_instance": True,
            },
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body["lambdaSmartApp"] == {
            "functions": ["arn:aws:lambda:us-east-1:1:function:x"]
        }
        assert body["singleInstance"] is True
        assert not session.request.call_args.kwargs.get("params")

    def test_update_tags_requires_a_change(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "smartthings.update_smart_app_tags", {"app_id": "a"}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST

    def test_app_id_is_url_encoded(self):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)
        adapter.execute("smartthings.get_smart_app", {"app_id": "a/b"}, _credentials())
        assert session.request.call_args.args[1] == f"{API_BASE}/apps/a%2Fb"


class TestCustomPreferences:
    def test_list_returns_next_start_key(self):
        payload = {
            "items": [{"preferenceId": "acme.speed", "title": "Speed"}],
            "_links": {
                "next": {
                    "href": "https://api.smartthings.com/v1/devicepreferences"
                    "?pageSize=1&startKey=acme.speed"
                }
            },
        }
        session = fake_session([FakeResponse(200, json_body=payload)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "smartthings.list_custom_preferences",
            {"namespace": "acme", "page_size": 1},
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[1] == f"{API_BASE}/devicepreferences"
        assert call.kwargs["params"] == {"namespace": "acme", "pageSize": 1}
        assert result == {"items": payload["items"], "next_start_key": "acme.speed"}

    def test_create_requires_definition_object(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "smartthings.create_custom_preference",
                {"name": "x", "title": "X", "preference_type": "boolean"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


class TestCustomCapabilities:
    def test_update_requires_a_change(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "smartthings.update_capability",
                {"capability_id": "acme.fan"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_presentation_requires_a_section(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "smartthings.update_capability_presentation",
                {"capability_id": "acme.fan"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_localization_requires_locale(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "smartthings.create_capability_localization",
                {"capability_id": "acme.fan", "label": "Fan"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


class TestDeviceConfig:
    def test_create_requires_content(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("smartthings.create_device_config", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_get_requires_presentation_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("smartthings.get_device_config", {}, _credentials())
        assert exc.value.code == BAD_REQUEST
