"""Tests for the Philips Hue adapter (cloud transport only)."""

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

from adapter import (
    _ENABLE_RESOURCES,
    _GET_RESOURCES,
    _LIST_RESOURCES,
    CLOUD_BASE,
    HueAdapter,
)
from capabilities import CAPABILITIES

RESOURCE_URL = f"{CLOUD_BASE}/route/clip/v2/resource"


def _adapter_with(session) -> HueAdapter:
    adapter = HueAdapter()
    bound = session
    adapter._http_factory = lambda base_url, session=None: HTTPClient(
        base_url=base_url, session=bound, backoff_base=0, backoff_max=0
    )
    return adapter


def _credentials() -> dict:
    return {"access_token": "TOK", "application_key": "APPKEY"}


class TestAuthRouting:
    def test_missing_credentials(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("hue.list_lights", {}, {})
        assert exc.value.code == BAD_REQUEST

    def test_missing_access_token(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("hue.list_lights", {}, {"application_key": "APPKEY"})
        assert exc.value.code == BAD_REQUEST

    def test_missing_application_key(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("hue.list_lights", {}, {"access_token": "TOK"})
        assert exc.value.code == BAD_REQUEST

    def test_unknown_capability(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("hue.nonexistent", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_cloud_mode_uses_remote_base_and_bearer(self):
        session = fake_session([FakeResponse(200, json_body={"data": []})])
        adapter = _adapter_with(session)
        adapter.execute("hue.list_lights", {}, _credentials())
        call = session.request.call_args
        assert call.args[0] == "GET"
        assert call.args[1].startswith(f"{CLOUD_BASE}/route/clip/v2/resource/light")
        headers = call.kwargs["headers"]
        assert headers["Authorization"] == "Bearer TOK"
        assert headers["hue-application-key"] == "APPKEY"
        # Cloud uses public Hue Remote API with a real cert — never disable verify.
        assert "verify" not in call.kwargs


class TestErrorMapping:
    def test_401_invalid_token(self):
        session = fake_session([FakeResponse(401, json_body={"errors": []})])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("hue.list_lights", {}, _credentials())
        assert exc.value.code == INVALID_TOKEN

    def test_404_not_found(self):
        session = fake_session([FakeResponse(404, json_body={"errors": []})])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("hue.get_light", {"rid": "deadbeef"}, _credentials())
        assert exc.value.code == NOT_FOUND

    def test_429_rate_limited(self):
        session = fake_session([FakeResponse(429) for _ in range(4)])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("hue.list_lights", {}, _credentials())
        assert exc.value.code == RATE_LIMITED


class TestLights:
    def test_list(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "data": [
                            {
                                "id": "light-1",
                                "type": "light",
                                "metadata": {"name": "Desk"},
                            }
                        ]
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("hue.list_lights", {}, _credentials())
        assert result["lights"][0]["id"] == "light-1"

    def test_get(self):
        session = fake_session(
            [FakeResponse(200, json_body={"data": [{"id": "light-1"}]})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("hue.get_light", {"rid": "light-1"}, _credentials())
        assert result["light"]["id"] == "light-1"

    def test_get_requires_rid(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("hue.get_light", {}, _credentials())
        assert exc.value.code == BAD_REQUEST


class TestSetLightState:
    def test_on_off_brightness(self):
        session = fake_session(
            [FakeResponse(200, json_body={"data": [{"rid": "light-1"}]})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "hue.set_light_state",
            {"rid": "light-1", "on": True, "brightness": 75},
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "PUT"
        assert call.args[1].startswith(
            f"{CLOUD_BASE}/route/clip/v2/resource/light/light-1"
        )
        body = call.kwargs["json"]
        assert body["on"] == {"on": True}
        assert body["dimming"] == {"brightness": 75.0}

    def test_color_xy(self):
        session = fake_session([FakeResponse(200, json_body={"data": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "hue.set_light_state",
            {
                "rid": "light-1",
                "color": {"xy": {"x": 0.3, "y": 0.4}},
            },
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body["color"] == {"xy": {"x": 0.3, "y": 0.4}}

    def test_mirek(self):
        session = fake_session([FakeResponse(200, json_body={"data": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "hue.set_light_state",
            {"rid": "light-1", "mirek": 250},
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body["color_temperature"] == {"mirek": 250}

    def test_transition_ms(self):
        session = fake_session([FakeResponse(200, json_body={"data": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "hue.set_light_state",
            {"rid": "light-1", "on": False, "transition_ms": 500},
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body["dynamics"]["duration"] == 500

    def test_requires_some_field(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "hue.set_light_state",
                {"rid": "light-1"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_brightness_range_validation(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "hue.set_light_state",
                {"rid": "light-1", "brightness": 150},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_color_shape_validation(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "hue.set_light_state",
                {"rid": "light-1", "color": {"name": "red"}},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


class TestGroups:
    def test_list(self):
        session = fake_session([FakeResponse(200, json_body={"data": [{"id": "g1"}]})])
        adapter = _adapter_with(session)
        result = adapter.execute("hue.list_groups", {}, _credentials())
        assert result["groups"][0]["id"] == "g1"

    def test_set_state_uses_grouped_light_endpoint(self):
        session = fake_session([FakeResponse(200, json_body={"data": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "hue.set_group_state",
            {"rid": "g1", "on": True},
            _credentials(),
        )
        url = session.request.call_args.args[1]
        assert "/route/clip/v2/resource/grouped_light/g1" in url


class TestRoomsZonesDevices:
    def test_list_rooms(self):
        session = fake_session([FakeResponse(200, json_body={"data": [{"id": "r1"}]})])
        adapter = _adapter_with(session)
        result = adapter.execute("hue.list_rooms", {}, _credentials())
        assert result["rooms"][0]["id"] == "r1"

    def test_list_zones(self):
        session = fake_session([FakeResponse(200, json_body={"data": [{"id": "z1"}]})])
        adapter = _adapter_with(session)
        result = adapter.execute("hue.list_zones", {}, _credentials())
        assert result["zones"][0]["id"] == "z1"

    def test_list_devices(self):
        session = fake_session([FakeResponse(200, json_body={"data": [{"id": "d1"}]})])
        adapter = _adapter_with(session)
        result = adapter.execute("hue.list_devices", {}, _credentials())
        assert result["devices"][0]["id"] == "d1"


class TestScenes:
    def test_list(self):
        session = fake_session([FakeResponse(200, json_body={"data": [{"id": "s1"}]})])
        adapter = _adapter_with(session)
        result = adapter.execute("hue.list_scenes", {}, _credentials())
        assert result["scenes"][0]["id"] == "s1"

    def test_activate(self):
        session = fake_session([FakeResponse(200, json_body={"data": []})])
        adapter = _adapter_with(session)
        adapter.execute("hue.activate_scene", {"rid": "s1"}, _credentials())
        call = session.request.call_args
        assert call.args[0] == "PUT"
        assert "/route/clip/v2/resource/scene/s1" in call.args[1]
        assert call.kwargs["json"] == {"recall": {"action": "active"}}

    def test_activate_with_duration(self):
        session = fake_session([FakeResponse(200, json_body={"data": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "hue.activate_scene",
            {
                "rid": "s1",
                "action": "dynamic_palette",
                "duration_ms": 3000,
            },
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body == {"recall": {"action": "dynamic_palette", "duration": 3000}}


class TestResourceReads:
    @pytest.mark.parametrize("capability", sorted(_LIST_RESOURCES))
    def test_list(self, capability):
        resource, key = _LIST_RESOURCES[capability]
        session = fake_session([FakeResponse(200, json_body={"data": [{"id": "x1"}]})])
        adapter = _adapter_with(session)
        result = adapter.execute(capability, {}, _credentials())
        call = session.request.call_args
        assert call.args[0] == "GET"
        assert call.args[1] == f"{RESOURCE_URL}/{resource}"
        assert result == {key: [{"id": "x1"}]}

    @pytest.mark.parametrize("capability", sorted(_GET_RESOURCES))
    def test_get(self, capability):
        resource, key = _GET_RESOURCES[capability]
        session = fake_session([FakeResponse(200, json_body={"data": [{"id": "x1"}]})])
        adapter = _adapter_with(session)
        result = adapter.execute(capability, {"rid": "x1"}, _credentials())
        call = session.request.call_args
        assert call.args[0] == "GET"
        assert call.args[1] == f"{RESOURCE_URL}/{resource}/x1"
        assert result == {key: {"id": "x1"}}

    def test_get_empty_data(self):
        session = fake_session([FakeResponse(200, json_body={"data": []})])
        adapter = _adapter_with(session)
        result = adapter.execute("hue.get_room", {"rid": "r1"}, _credentials())
        assert result == {"room": {}}

    @pytest.mark.parametrize("rid", ["../bridge", "a/b", "x?y=1", "", 5])
    def test_rejects_unsafe_rid(self, rid):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("hue.get_motion_sensor", {"rid": rid}, _credentials())
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()

    def test_list_resources(self):
        session = fake_session(
            [FakeResponse(200, json_body={"data": [{"id": "a", "type": "light"}]})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("hue.list_resources", {}, _credentials())
        assert session.request.call_args.args[1] == RESOURCE_URL
        assert result == {"resources": [{"id": "a", "type": "light"}]}

    def test_get_bridge(self):
        session = fake_session(
            [FakeResponse(200, json_body={"data": [{"id": "b1", "bridge_id": "ec"}]})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("hue.get_bridge", {}, _credentials())
        assert session.request.call_args.args[1] == f"{RESOURCE_URL}/bridge"
        assert result == {"bridge": {"id": "b1", "bridge_id": "ec"}}


class TestVerify:
    def test_success_issues_one_request(self):
        session = fake_session([FakeResponse(200, json_body={"data": [{"id": "b"}]})])
        adapter = _adapter_with(session)
        result = adapter.verify(_credentials())

        assert result["verified"] is True
        assert result["verified_capability_id"] == "hue.get_bridge"
        assert session.request.call_count == 1
        call = session.request.call_args
        assert call.args[0] == "GET"
        assert call.args[1] == f"{RESOURCE_URL}/bridge"

    def test_401_is_invalid_token_without_fallback(self):
        session = fake_session([FakeResponse(401, text="unauthorized")])
        adapter = _adapter_with(session)
        result = adapter.verify(_credentials())

        assert result["verified"] is False
        assert result["error_code"] == INVALID_TOKEN
        assert session.request.call_count == 1

    def test_probe_capability_is_declared_and_safe(self):
        cap = next(c for c in CAPABILITIES if c["capability_id"] == "hue.get_bridge")
        assert not cap.get("destructive")


class TestCapabilityDeclarations:
    def test_ids_unique(self):
        ids = [c["capability_id"] for c in CAPABILITIES]
        assert len(ids) == len(set(ids))

    @pytest.mark.parametrize("cap", CAPABILITIES, ids=lambda c: c["capability_id"])
    def test_every_capability_is_routed(self, cap):
        adapter = _adapter_with(fake_session([]))
        try:
            adapter.execute(cap["capability_id"], {}, {})
        except ExecutionError as exc:
            assert "unknown capability" not in exc.message

    @pytest.mark.parametrize("cap", CAPABILITIES, ids=lambda c: c["capability_id"])
    def test_param_descriptions(self, cap):
        for name, prop in cap["parameter_schema"]["properties"].items():
            desc = prop.get("description", "")
            assert desc, f"{name} has no description"
            assert len(desc) <= 100
            assert "\u2014" not in desc and "\u2013" not in desc


def _ok(data=None):
    return FakeResponse(200, json_body={"data": data or [{"rid": "new-1"}]})


def _run(capability, params, response=None):
    session = fake_session([response or _ok()])
    adapter = _adapter_with(session)
    result = adapter.execute(capability, params, _credentials())
    return session.request.call_args, result


class TestLightStateExtensions:
    def test_steps_effect_alert_signal(self):
        call, _ = _run(
            "hue.set_light_state",
            {
                "rid": "l1",
                "brightness_step": -20,
                "mirek_step": 50,
                "effect": "candle",
                "alert": True,
                "signal": "on_off",
                "signal_duration_ms": 5000,
            },
        )
        assert call.kwargs["json"] == {
            "dimming_delta": {"action": "down", "brightness_delta": 20.0},
            "color_temperature_delta": {"action": "up", "mirek_delta": 50},
            "effects": {"effect": "candle"},
            "alert": {"action": "breathe"},
            "signaling": {"signal": "on_off", "duration": 5000},
        }

    def test_group_alert(self):
        call, _ = _run("hue.set_group_state", {"rid": "g1", "alert": True})
        assert call.args[1] == f"{RESOURCE_URL}/grouped_light/g1"
        assert call.kwargs["json"] == {"alert": {"action": "breathe"}}

    def test_brightness_step_range(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "hue.set_light_state",
                {"rid": "l1", "brightness_step": 150},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


class TestRoomsZonesWrites:
    def test_create_room(self):
        call, result = _run(
            "hue.create_room",
            {"name": "Den", "archetype": "lounge", "device_rids": ["d1", "d2"]},
        )
        assert call.args[0] == "POST"
        assert call.args[1] == f"{RESOURCE_URL}/room"
        assert call.kwargs["json"] == {
            "metadata": {"name": "Den", "archetype": "lounge"},
            "children": [
                {"rid": "d1", "rtype": "device"},
                {"rid": "d2", "rtype": "device"},
            ],
        }
        assert result == {"result": [{"rid": "new-1"}], "errors": []}

    def test_create_room_without_devices_sends_empty_children(self):
        call, _ = _run("hue.create_room", {"name": "Den", "archetype": "lounge"})
        assert call.kwargs["json"]["children"] == []

    def test_create_room_requires_archetype(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError):
            adapter.execute("hue.create_room", {"name": "Den"}, _credentials())

    def test_update_room(self):
        call, _ = _run("hue.update_room", {"rid": "r1", "name": "Study"})
        assert call.args[0] == "PUT"
        assert call.args[1] == f"{RESOURCE_URL}/room/r1"
        assert call.kwargs["json"] == {"metadata": {"name": "Study"}}

    def test_update_room_requires_change(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("hue.update_room", {"rid": "r1"}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_update_room_rejects_bad_child_rid(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError):
            adapter.execute(
                "hue.update_room",
                {"rid": "r1", "device_rids": ["../x"]},
                _credentials(),
            )

    def test_delete_room(self):
        call, result = _run("hue.delete_room", {"rid": "r1"})
        assert call.args[0] == "DELETE"
        assert call.args[1] == f"{RESOURCE_URL}/room/r1"
        assert "json" not in call.kwargs
        assert result["result"] == [{"rid": "new-1"}]

    def test_create_zone_uses_light_children(self):
        call, _ = _run(
            "hue.create_zone",
            {"name": "Upstairs", "archetype": "upstairs", "light_rids": ["l1"]},
        )
        assert call.args[1] == f"{RESOURCE_URL}/zone"
        assert call.kwargs["json"]["children"] == [{"rid": "l1", "rtype": "light"}]

    def test_update_zone(self):
        call, _ = _run("hue.update_zone", {"rid": "z1", "light_rids": []})
        assert call.args[1] == f"{RESOURCE_URL}/zone/z1"
        assert call.kwargs["json"] == {"children": []}

    def test_delete_zone(self):
        call, _ = _run("hue.delete_zone", {"rid": "z1"})
        assert (call.args[0], call.args[1]) == ("DELETE", f"{RESOURCE_URL}/zone/z1")


class TestSceneWrites:
    def test_create_scene(self):
        call, _ = _run(
            "hue.create_scene",
            {
                "name": "Movie",
                "group_rid": "r1",
                "group_type": "room",
                "actions": [
                    {"light_rid": "l1", "on": True, "brightness": 30, "mirek": 400}
                ],
                "speed": 0.5,
            },
        )
        assert call.args[0] == "POST"
        assert call.args[1] == f"{RESOURCE_URL}/scene"
        assert call.kwargs["json"] == {
            "type": "scene",
            "metadata": {"name": "Movie"},
            "actions": [
                {
                    "target": {"rid": "l1", "rtype": "light"},
                    "action": {
                        "on": {"on": True},
                        "dimming": {"brightness": 30.0},
                        "color_temperature": {"mirek": 400},
                    },
                }
            ],
            "speed": 0.5,
            "group": {"rid": "r1", "rtype": "room"},
        }

    def test_create_scene_rejects_bad_group_type(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError):
            adapter.execute(
                "hue.create_scene",
                {
                    "name": "X",
                    "group_rid": "r1",
                    "group_type": "light",
                    "actions": [{"light_rid": "l1", "on": True}],
                },
                _credentials(),
            )

    def test_update_scene(self):
        call, _ = _run(
            "hue.update_scene", {"rid": "s1", "name": "Late", "auto_dynamic": True}
        )
        assert call.args[0] == "PUT"
        assert call.args[1] == f"{RESOURCE_URL}/scene/s1"
        assert call.kwargs["json"] == {
            "metadata": {"name": "Late"},
            "auto_dynamic": True,
        }

    def test_update_scene_speed_range(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError):
            adapter.execute(
                "hue.update_scene", {"rid": "s1", "speed": 2}, _credentials()
            )

    def test_delete_scene(self):
        call, _ = _run("hue.delete_scene", {"rid": "s1"})
        assert (call.args[0], call.args[1]) == ("DELETE", f"{RESOURCE_URL}/scene/s1")


class TestSmartSceneWrites:
    def test_create_smart_scene(self):
        call, _ = _run(
            "hue.create_smart_scene",
            {
                "name": "Natural light",
                "group_rid": "z1",
                "group_type": "zone",
                "activate": True,
                "transition_duration_ms": 60000,
                "week_timeslots": [
                    {
                        "recurrence": ["monday", "tuesday"],
                        "timeslots": [
                            {"hour": 7, "minute": 30, "scene_rid": "s1"},
                            {"start_kind": "sunset", "scene_rid": "s2"},
                        ],
                    }
                ],
            },
        )
        assert call.args[0] == "POST"
        assert call.args[1] == f"{RESOURCE_URL}/smart_scene"
        assert call.kwargs["json"] == {
            "type": "smart_scene",
            "metadata": {"name": "Natural light"},
            "week_timeslots": [
                {
                    "timeslots": [
                        {
                            "start_time": {
                                "kind": "time",
                                "time": {"hour": 7, "minute": 30, "second": 0},
                            },
                            "target": {"rid": "s1", "rtype": "scene"},
                        },
                        {
                            "start_time": {"kind": "sunset"},
                            "target": {"rid": "s2", "rtype": "scene"},
                        },
                    ],
                    "recurrence": ["monday", "tuesday"],
                }
            ],
            "transition_duration": 60000,
            "group": {"rid": "z1", "rtype": "zone"},
            "recall": {"action": "activate"},
        }

    def test_time_slot_requires_hour(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError):
            adapter.execute(
                "hue.update_smart_scene",
                {
                    "rid": "ss1",
                    "week_timeslots": [
                        {"recurrence": ["monday"], "timeslots": [{"scene_rid": "s1"}]}
                    ],
                },
                _credentials(),
            )

    def test_update_smart_scene(self):
        call, _ = _run("hue.update_smart_scene", {"rid": "ss1", "name": "Wake"})
        assert call.args[1] == f"{RESOURCE_URL}/smart_scene/ss1"
        assert call.kwargs["json"] == {"metadata": {"name": "Wake"}}

    @pytest.mark.parametrize("action", ["activate", "deactivate"])
    def test_activate_smart_scene(self, action):
        call, _ = _run("hue.activate_smart_scene", {"rid": "ss1", "action": action})
        assert call.args[0] == "PUT"
        assert call.args[1] == f"{RESOURCE_URL}/smart_scene/ss1"
        assert call.kwargs["json"] == {"recall": {"action": action}}

    def test_activate_smart_scene_rejects_unknown_action(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError):
            adapter.execute(
                "hue.activate_smart_scene",
                {"rid": "ss1", "action": "pause"},
                _credentials(),
            )

    def test_delete_smart_scene(self):
        call, _ = _run("hue.delete_smart_scene", {"rid": "ss1"})
        assert (call.args[0], call.args[1]) == (
            "DELETE",
            f"{RESOURCE_URL}/smart_scene/ss1",
        )

    def test_write_surfaces_hue_errors(self):
        response = FakeResponse(
            200, json_body={"data": [], "errors": [{"description": "bad"}]}
        )
        _, result = _run("hue.delete_smart_scene", {"rid": "ss1"}, response)
        assert result == {"result": [], "errors": [{"description": "bad"}]}


class TestDeviceWrites:
    def test_update_device(self):
        call, _ = _run(
            "hue.update_device", {"rid": "d1", "name": "Lamp", "archetype": "hue_go"}
        )
        assert call.args[0] == "PUT"
        assert call.args[1] == f"{RESOURCE_URL}/device/d1"
        assert call.kwargs["json"] == {
            "metadata": {"name": "Lamp", "archetype": "hue_go"}
        }

    def test_update_device_requires_change(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("hue.update_device", {"rid": "d1"}, _credentials())
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()

    def test_identify_device(self):
        call, _ = _run("hue.identify_device", {"rid": "d1"})
        assert call.args[1] == f"{RESOURCE_URL}/device/d1"
        assert call.kwargs["json"] == {"identify": {"action": "identify"}}

    def test_delete_device(self):
        call, result = _run("hue.delete_device", {"rid": "d1"})
        assert (call.args[0], call.args[1]) == ("DELETE", f"{RESOURCE_URL}/device/d1")
        assert result["errors"] == []

    def test_install_software_update(self):
        call, _ = _run("hue.install_software_update", {"rid": "u1"})
        assert call.args[0] == "PUT"
        assert call.args[1] == f"{RESOURCE_URL}/device_software_update/u1"
        assert call.kwargs["json"] == {"install": {"install_state": "install"}}


class TestSensorWrites:
    @pytest.mark.parametrize("capability", sorted(_ENABLE_RESOURCES))
    def test_enable(self, capability):
        call, result = _run(capability, {"rid": "s1", "enabled": False})
        assert call.args[0] == "PUT"
        assert call.args[1] == f"{RESOURCE_URL}/{_ENABLE_RESOURCES[capability]}/s1"
        assert call.kwargs["json"] == {"enabled": False}
        assert result == {"result": [{"rid": "new-1"}], "errors": []}

    def test_motion_sensitivity(self):
        call, _ = _run("hue.update_motion_sensor", {"rid": "m1", "sensitivity": 3})
        assert call.kwargs["json"] == {"sensitivity": {"sensitivity": 3}}

    def test_requires_change(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("hue.update_contact_sensor", {"rid": "c1"}, _credentials())
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()

    def test_enabled_must_be_bool(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError):
            adapter.execute(
                "hue.update_contact_sensor",
                {"rid": "c1", "enabled": "no"},
                _credentials(),
            )

    def test_update_button(self):
        call, _ = _run("hue.update_button", {"rid": "b1", "repeat_interval_ms": 800})
        assert call.args[1] == f"{RESOURCE_URL}/button/b1"
        assert call.kwargs["json"] == {"button": {"repeat_interval": 800}}


class TestAutomationWrites:
    def test_create_behavior_instance(self):
        call, _ = _run(
            "hue.create_behavior_instance",
            {
                "script_id": "sc1",
                "name": "Wake up",
                "configuration": {"when": {"time_point": {"type": "time"}}},
            },
        )
        assert call.args[0] == "POST"
        assert call.args[1] == f"{RESOURCE_URL}/behavior_instance"
        assert call.kwargs["json"] == {
            "type": "behavior_instance",
            "script_id": "sc1",
            "enabled": True,
            "metadata": {"name": "Wake up"},
            "configuration": {"when": {"time_point": {"type": "time"}}},
        }

    def test_create_behavior_instance_requires_object_configuration(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError):
            adapter.execute(
                "hue.create_behavior_instance",
                {"script_id": "sc1", "configuration": "x"},
                _credentials(),
            )

    def test_update_behavior_instance(self):
        call, _ = _run("hue.update_behavior_instance", {"rid": "bi1", "enabled": False})
        assert call.args[1] == f"{RESOURCE_URL}/behavior_instance/bi1"
        assert call.kwargs["json"] == {"enabled": False}

    def test_delete_behavior_instance(self):
        call, _ = _run("hue.delete_behavior_instance", {"rid": "bi1"})
        assert (call.args[0], call.args[1]) == (
            "DELETE",
            f"{RESOURCE_URL}/behavior_instance/bi1",
        )


class TestGeofenceAndLocation:
    def test_create_geofence_client(self):
        call, _ = _run("hue.create_geofence_client", {"name": "Phone"})
        assert call.args[0] == "POST"
        assert call.args[1] == f"{RESOURCE_URL}/geofence_client"
        assert call.kwargs["json"] == {"type": "geofence_client", "name": "Phone"}

    def test_update_geofence_client(self):
        call, _ = _run("hue.update_geofence_client", {"rid": "gc1", "is_at_home": True})
        assert call.args[1] == f"{RESOURCE_URL}/geofence_client/gc1"
        assert call.kwargs["json"] == {"is_at_home": True}

    def test_delete_geofence_client(self):
        call, _ = _run("hue.delete_geofence_client", {"rid": "gc1"})
        assert call.args[0] == "DELETE"
        assert call.args[1] == f"{RESOURCE_URL}/geofence_client/gc1"

    def test_update_geolocation(self):
        call, _ = _run(
            "hue.update_geolocation",
            {"rid": "geo1", "latitude": 52.37, "longitude": 4.89},
        )
        assert call.args[1] == f"{RESOURCE_URL}/geolocation/geo1"
        assert call.kwargs["json"] == {"latitude": 52.37, "longitude": 4.89}

    def test_update_geolocation_range(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError):
            adapter.execute(
                "hue.update_geolocation",
                {"rid": "geo1", "latitude": 95, "longitude": 0},
                _credentials(),
            )


class TestBridgeSystemWrites:
    def test_search_zigbee_devices(self):
        call, _ = _run("hue.search_zigbee_devices", {"rid": "zd1"})
        assert call.args[1] == f"{RESOURCE_URL}/zigbee_device_discovery/zd1"
        assert call.kwargs["json"] == {"action": {"action_type": "search"}}

    def test_set_zigbee_channel(self):
        call, _ = _run(
            "hue.set_zigbee_channel", {"rid": "zc1", "channel": "channel_15"}
        )
        assert call.args[1] == f"{RESOURCE_URL}/zigbee_connectivity/zc1"
        assert call.kwargs["json"] == {"channel": {"value": "channel_15"}}

    def test_set_zigbee_channel_rejects_unknown(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError):
            adapter.execute(
                "hue.set_zigbee_channel",
                {"rid": "zc1", "channel": "channel_12"},
                _credentials(),
            )

    def test_reset_homekit(self):
        call, _ = _run("hue.reset_homekit", {"rid": "hk1"})
        assert call.args[1] == f"{RESOURCE_URL}/homekit/hk1"
        assert call.kwargs["json"] == {"action": "homekit_reset"}

    def test_reset_matter(self):
        call, _ = _run("hue.reset_matter", {"rid": "mt1"})
        assert call.args[1] == f"{RESOURCE_URL}/matter/mt1"
        assert call.kwargs["json"] == {"action": "matter_reset"}

    def test_delete_matter_fabric(self):
        call, _ = _run("hue.delete_matter_fabric", {"rid": "mf1"})
        assert (call.args[0], call.args[1]) == (
            "DELETE",
            f"{RESOURCE_URL}/matter_fabric/mf1",
        )


class TestLightAdvanced:
    def test_gradient_and_timed_effect(self):
        call, result = _run(
            "hue.set_light_state",
            {
                "rid": "l1",
                "gradient_points": [{"x": 0.6, "y": 0.3}, {"x": 0.2, "y": 0.1}],
                "gradient_mode": "random_pixelated",
                "timed_effect": "sunrise",
                "timed_effect_duration_ms": 600000,
            },
        )
        assert (call.args[0], call.args[1]) == ("PUT", f"{RESOURCE_URL}/light/l1")
        assert call.kwargs["json"] == {
            "gradient": {
                "points": [
                    {"color": {"xy": {"x": 0.6, "y": 0.3}}},
                    {"color": {"xy": {"x": 0.2, "y": 0.1}}},
                ],
                "mode": "random_pixelated",
            },
            "timed_effects": {"effect": "sunrise", "duration": 600000},
        }
        assert result["result"] == [{"rid": "new-1"}]

    def test_effect_speed_uses_effects_v2(self):
        call, _ = _run(
            "hue.set_light_state",
            {"rid": "l1", "effect": "fire", "effect_speed": 0.3},
        )
        assert call.kwargs["json"] == {
            "effects_v2": {"action": {"effect": "fire", "parameters": {"speed": 0.3}}}
        }

    def test_timed_effect_needs_duration(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "hue.set_light_state",
                {"rid": "l1", "timed_effect": "sunset"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_timed_effect_stop_needs_no_duration(self):
        call, _ = _run(
            "hue.set_light_state", {"rid": "l1", "timed_effect": "no_effect"}
        )
        assert call.kwargs["json"] == {"timed_effects": {"effect": "no_effect"}}

    def test_gradient_needs_two_points(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError):
            adapter.execute(
                "hue.set_light_state",
                {"rid": "l1", "gradient_points": [{"x": 0.1, "y": 0.1}]},
                _credentials(),
            )

    def test_scene_action_gradient(self):
        call, _ = _run(
            "hue.update_scene",
            {
                "rid": "s1",
                "actions": [
                    {
                        "light_rid": "l1",
                        "gradient_points": [
                            {"x": 0.1, "y": 0.2},
                            {"x": 0.3, "y": 0.4},
                        ],
                    }
                ],
            },
        )
        action = call.kwargs["json"]["actions"][0]["action"]
        assert action == {
            "gradient": {
                "points": [
                    {"color": {"xy": {"x": 0.1, "y": 0.2}}},
                    {"color": {"xy": {"x": 0.3, "y": 0.4}}},
                ]
            }
        }

    def test_powerup_preset(self):
        call, _ = _run("hue.set_light_powerup", {"rid": "l1", "preset": "safety"})
        assert (call.args[0], call.args[1]) == ("PUT", f"{RESOURCE_URL}/light/l1")
        assert call.kwargs["json"] == {"powerup": {"preset": "safety"}}

    def test_powerup_custom(self):
        call, _ = _run(
            "hue.set_light_powerup",
            {
                "rid": "l1",
                "preset": "custom",
                "on_mode": "on",
                "on": True,
                "dimming_mode": "dimming",
                "brightness": 40,
                "color_mode": "color_temperature",
                "mirek": 366,
            },
        )
        assert call.kwargs["json"] == {
            "powerup": {
                "preset": "custom",
                "on": {"mode": "on", "on": {"on": True}},
                "dimming": {"mode": "dimming", "dimming": {"brightness": 40.0}},
                "color": {
                    "mode": "color_temperature",
                    "color_temperature": {"mirek": 366},
                },
            }
        }

    def test_powerup_custom_color(self):
        call, _ = _run(
            "hue.set_light_powerup",
            {
                "rid": "l1",
                "preset": "custom",
                "on_mode": "previous",
                "color_mode": "color",
                "color": {"xy": {"x": 0.5, "y": 0.4}},
            },
        )
        assert call.kwargs["json"]["powerup"] == {
            "preset": "custom",
            "on": {"mode": "previous"},
            "color": {"mode": "color", "color": {"xy": {"x": 0.5, "y": 0.4}}},
        }

    @pytest.mark.parametrize(
        "params",
        [
            {"rid": "l1", "preset": "bogus"},
            {"rid": "l1", "preset": "safety", "on_mode": "on"},
            {"rid": "l1", "preset": "custom"},
            {"rid": "l1", "preset": "custom", "on_mode": "on"},
        ],
    )
    def test_powerup_rejects(self, params):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("hue.set_light_powerup", params, _credentials())
        assert exc.value.code == BAD_REQUEST


class TestScenePalette:
    def test_palette(self):
        call, _ = _run(
            "hue.update_scene",
            {
                "rid": "s1",
                "palette_colors": [{"x": 0.6, "y": 0.3, "brightness": 80}],
                "palette_mirek": 300,
                "palette_brightness": 50,
                "palette_effects": ["candle"],
            },
        )
        assert call.args[1] == f"{RESOURCE_URL}/scene/s1"
        assert call.kwargs["json"] == {
            "palette": {
                "color": [
                    {
                        "color": {"xy": {"x": 0.6, "y": 0.3}},
                        "dimming": {"brightness": 80.0},
                    }
                ],
                "color_temperature": [
                    {
                        "color_temperature": {"mirek": 300},
                        "dimming": {"brightness": 50.0},
                    }
                ],
                "dimming": [{"brightness": 50.0}],
                "effects": [{"effect": "candle"}],
            }
        }

    def test_palette_too_many_effects(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError):
            adapter.execute(
                "hue.update_scene",
                {"rid": "s1", "palette_effects": ["fire", "candle", "opal", "prism"]},
                _credentials(),
            )


class TestDeviceAndServiceGroupWrites:
    def test_set_device_usertest(self):
        call, _ = _run("hue.set_device_usertest", {"rid": "d1", "enabled": True})
        assert (call.args[0], call.args[1]) == ("PUT", f"{RESOURCE_URL}/device/d1")
        assert call.kwargs["json"] == {"usertest": {"usertest": True}}

    def test_set_device_usertest_needs_bool(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError):
            adapter.execute(
                "hue.set_device_usertest",
                {"rid": "d1", "enabled": "yes"},
                _credentials(),
            )

    def test_update_service_group(self):
        call, result = _run(
            "hue.update_service_group",
            {
                "rid": "sg1",
                "services": [
                    {"rid": "m1", "rtype": "motion"},
                    {"rid": "c1", "rtype": "contact"},
                ],
            },
        )
        assert (call.args[0], call.args[1]) == (
            "PUT",
            f"{RESOURCE_URL}/service_group/sg1",
        )
        assert call.kwargs["json"] == {
            "services": [
                {"rid": "m1", "rtype": "motion"},
                {"rid": "c1", "rtype": "contact"},
            ]
        }
        assert result["errors"] == []

    @pytest.mark.parametrize(
        "service",
        [{"rid": "m1", "rtype": "../light"}, {"rid": "../x", "rtype": "motion"}],
    )
    def test_update_service_group_validates(self, service):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError):
            adapter.execute(
                "hue.update_service_group",
                {"rid": "sg1", "services": [service]},
                _credentials(),
            )


def test_only_lists_and_gets_are_reads():
    for cap in CAPABILITIES:
        cid = cap["capability_id"].split(".", 1)[1]
        if not cid.startswith(("list_", "get_")):
            assert cap["effect"] in ("write", "destructive"), cap["capability_id"]
        else:
            assert cap["effect"] == "read", cap["capability_id"]


def _rejects(capability, params):
    session = fake_session([])
    adapter = _adapter_with(session)
    with pytest.raises(ExecutionError) as exc:
        adapter.execute(capability, params, _credentials())
    assert exc.value.code == BAD_REQUEST
    session.request.assert_not_called()
    return exc.value


class TestSignalColors:
    def test_on_off_color(self):
        call, _ = _run(
            "hue.set_light_state",
            {
                "rid": "l1",
                "signal": "on_off_color",
                "signal_duration_ms": 3000,
                "signal_colors": [{"x": 0.6, "y": 0.3}],
            },
        )
        assert call.kwargs["json"] == {
            "signaling": {
                "signal": "on_off_color",
                "duration": 3000,
                "color": [{"xy": {"x": 0.6, "y": 0.3}}],
            }
        }

    def test_alternating_on_group(self):
        call, _ = _run(
            "hue.set_group_state",
            {
                "rid": "g1",
                "signal": "alternating",
                "signal_colors": [{"x": 0.6, "y": 0.3}, {"x": 0.15, "y": 0.06}],
            },
        )
        assert call.args[1] == f"{RESOURCE_URL}/grouped_light/g1"
        assert call.kwargs["json"] == {
            "signaling": {
                "signal": "alternating",
                "color": [
                    {"xy": {"x": 0.6, "y": 0.3}},
                    {"xy": {"x": 0.15, "y": 0.06}},
                ],
            }
        }

    @pytest.mark.parametrize(
        "params",
        [
            {"signal": "on_off_color"},
            {"signal": "alternating", "signal_colors": [{"x": 0.6, "y": 0.3}]},
            {"signal": "on_off", "signal_colors": [{"x": 0.6, "y": 0.3}]},
            {"signal_colors": [{"x": 0.6, "y": 0.3}]},
            {"signal": "on_off_color", "signal_colors": [{"x": 0.6}]},
        ],
    )
    def test_rejects(self, params):
        _rejects("hue.set_light_state", {"rid": "l1", **params})


class TestCreateRetries:
    def test_post_is_not_retried(self):
        session = fake_session([FakeResponse(503), _ok()])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "hue.create_room",
                {"name": "Den", "archetype": "lounge"},
                _credentials(),
            )
        assert exc.value.code == UPSTREAM_ERROR
        assert session.request.call_count == 1

    def test_put_is_still_retried(self):
        session = fake_session([FakeResponse(503), _ok()])
        adapter = _adapter_with(session)
        adapter.execute("hue.update_room", {"rid": "r1", "name": "Den"}, _credentials())
        assert session.request.call_count == 2


class TestStrictBooleans:
    @pytest.mark.parametrize(
        "capability,params",
        [
            ("hue.update_behavior_instance", {"rid": "bi1", "enabled": "false"}),
            (
                "hue.create_behavior_instance",
                {"script_id": "sc1", "configuration": {}, "enabled": "false"},
            ),
            ("hue.create_geofence_client", {"name": "Phone", "is_at_home": "true"}),
            ("hue.update_geofence_client", {"rid": "gc1", "is_at_home": 0}),
            ("hue.update_scene", {"rid": "s1", "auto_dynamic": "false"}),
            ("hue.set_light_state", {"rid": "l1", "alert": "false"}),
            (
                "hue.create_smart_scene",
                {
                    "name": "Day",
                    "group_rid": "r1",
                    "group_type": "room",
                    "week_timeslots": [],
                    "activate": "false",
                },
            ),
        ],
    )
    def test_rejects_non_boolean(self, capability, params):
        exc = _rejects(capability, params)
        assert "must be a boolean" in exc.message

    def test_auto_dynamic_false_is_sent(self):
        call, _ = _run("hue.update_scene", {"rid": "s1", "auto_dynamic": False})
        assert call.kwargs["json"] == {"auto_dynamic": False}


class TestStateFieldScope:
    @pytest.mark.parametrize(
        "field,value",
        [
            ("effect", "candle"),
            ("effect_speed", 0.5),
            ("gradient_points", [{"x": 0.1, "y": 0.1}, {"x": 0.2, "y": 0.2}]),
            ("timed_effect", "sunrise"),
        ],
    )
    def test_group_rejects_light_only_fields(self, field, value):
        exc = _rejects("hue.set_group_state", {"rid": "g1", "on": True, field: value})
        assert field in exc.message

    @pytest.mark.parametrize(
        "field,value",
        [
            ("brightness_step", 10),
            ("mirek_step", 20),
            ("alert", True),
            ("signal", "on_off"),
        ],
    )
    def test_scene_action_rejects_live_only_fields(self, field, value):
        exc = _rejects(
            "hue.create_scene",
            {
                "name": "Movie",
                "group_rid": "r1",
                "group_type": "room",
                "actions": [{"light_rid": "l1", "on": True, field: value}],
            },
        )
        assert field in exc.message

    def test_scene_action_keeps_effect(self):
        call, _ = _run(
            "hue.update_scene",
            {"rid": "s1", "actions": [{"light_rid": "l1", "effect": "candle"}]},
        )
        assert call.kwargs["json"]["actions"][0]["action"] == {
            "effects": {"effect": "candle"}
        }
