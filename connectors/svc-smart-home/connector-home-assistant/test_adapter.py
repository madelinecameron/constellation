"""Tests for the Home Assistant adapter."""

import socket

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

from adapter import API_PATH, HomeAssistantAdapter
from capabilities import CAPABILITIES

INSTANCE = "https://homeassistant.example.com"
API_BASE = f"{INSTANCE}{API_PATH}"
CREDS = {"instance_url": INSTANCE, "long_lived_access_token": "TOKEN"}


def _fake_resolve(host, _port):
    return [(socket.AF_INET, socket.SOCK_STREAM, 0, "", ("93.184.216.34", 0))]


def _adapter_with(session) -> HomeAssistantAdapter:
    adapter = HomeAssistantAdapter()
    bound = session
    adapter._http_factory = lambda base_url, session=None: HTTPClient(
        base_url=base_url, session=bound, backoff_base=0, backoff_max=0
    )
    adapter._resolve_host = _fake_resolve
    return adapter


# ---- Auth / routing --------------------------------------------------------


class TestAuthRouting:
    def test_missing_instance_url(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "home_assistant.api_status", {}, {"long_lived_access_token": "T"}
            )
        assert exc.value.code == BAD_REQUEST

    def test_missing_token(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("home_assistant.api_status", {}, {"instance_url": INSTANCE})
        assert exc.value.code == BAD_REQUEST

    def test_accepts_access_token_alias(self):
        session = fake_session(
            [FakeResponse(200, json_body={"message": "API running."})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "home_assistant.api_status",
            {},
            {"instance_url": INSTANCE, "access_token": "TOK"},
        )
        headers = session.request.call_args.kwargs["headers"]
        assert headers["Authorization"] == "Bearer TOK"

    def test_unknown_capability(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("home_assistant.nonexistent", {}, CREDS)
        assert exc.value.code == BAD_REQUEST

    def test_sends_bearer_llat(self):
        session = fake_session(
            [FakeResponse(200, json_body={"message": "API running."})]
        )
        adapter = _adapter_with(session)
        adapter.execute("home_assistant.api_status", {}, CREDS)
        call = session.request.call_args
        assert call.args[0] == "GET"
        assert call.args[1] == f"{API_BASE}/"
        assert call.kwargs["headers"]["Authorization"] == "Bearer TOKEN"


# ---- Error mapping ---------------------------------------------------------


class TestErrorMapping:
    def test_401_invalid_token(self):
        session = fake_session([FakeResponse(401, json_body={"message": "nope"})])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("home_assistant.api_status", {}, CREDS)
        assert exc.value.code == INVALID_TOKEN

    def test_404_not_found(self):
        session = fake_session([FakeResponse(404, json_body={"message": "nope"})])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("home_assistant.get_state", {"entity_id": "light.x"}, CREDS)
        assert exc.value.code == NOT_FOUND

    def test_429_rate_limited(self):
        session = fake_session([FakeResponse(429) for _ in range(4)])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("home_assistant.list_states", {}, CREDS)
        assert exc.value.code == RATE_LIMITED


# ---- verify ----------------------------------------------------------------


class TestVerify:
    def test_verify_issues_one_get_config_request(self):
        session = fake_session([FakeResponse(200, json_body={"version": "2026.10"})])
        adapter = _adapter_with(session)

        result = adapter.verify(CREDS)

        assert result["verified"] is True
        assert result["verified_capability_id"] == "home_assistant.get_config"
        assert session.request.call_count == 1
        assert session.request.call_args.args == ("GET", f"{API_BASE}/config")

    def test_verify_401_is_invalid_token_without_fallback(self):
        session = fake_session([FakeResponse(401, json_body={"message": "nope"})])
        adapter = _adapter_with(session)

        result = adapter.verify(CREDS)

        assert result["verified"] is False
        assert result["error_code"] == INVALID_TOKEN
        assert session.request.call_count == 1

    def test_probe_capability_is_declared_and_not_destructive(self):
        cap = next(
            c for c in CAPABILITIES if c["capability_id"] == "home_assistant.get_config"
        )
        assert not cap.get("destructive", False)


# ---- SSRF / instance URL validation ----------------------------------------


class TestInstanceURL:
    def test_rejects_http_scheme(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "home_assistant.api_status",
                {},
                {
                    "instance_url": "http://homeassistant.example.com",
                    "long_lived_access_token": "T",
                },
            )
        assert exc.value.code == BAD_REQUEST
        assert "https" in exc.value.message

    def test_rejects_metadata_google_hostname(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "home_assistant.api_status",
                {},
                {
                    "instance_url": "https://metadata.google.internal",
                    "long_lived_access_token": "T",
                },
            )
        assert exc.value.code == BAD_REQUEST

    def test_rejects_metadata_goog_hostname(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "home_assistant.api_status",
                {},
                {
                    "instance_url": "https://metadata.goog",
                    "long_lived_access_token": "T",
                },
            )
        assert exc.value.code == BAD_REQUEST

    def test_rejects_localhost_hostname(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "home_assistant.api_status",
                {},
                {
                    "instance_url": "https://localhost:8123",
                    "long_lived_access_token": "T",
                },
            )
        assert exc.value.code == BAD_REQUEST

    def test_rejects_when_dns_resolves_to_link_local(self):
        # Defeats DNS rebinding: the hostname looks fine, but it resolves
        # to the AWS/GCP metadata IP.
        session = fake_session([])
        adapter = _adapter_with(session)
        adapter._resolve_host = lambda host, port: [
            (socket.AF_INET, socket.SOCK_STREAM, 0, "", ("169.254.169.254", 0))
        ]
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "home_assistant.api_status",
                {},
                {
                    "instance_url": "https://sneaky.example.com",
                    "long_lived_access_token": "T",
                },
            )
        assert exc.value.code == BAD_REQUEST
        assert "169.254.169.254" in exc.value.message

    def test_rejects_when_dns_resolves_to_loopback(self):
        adapter = _adapter_with(fake_session([]))
        adapter._resolve_host = lambda host, port: [
            (socket.AF_INET, socket.SOCK_STREAM, 0, "", ("127.0.0.1", 0))
        ]
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "home_assistant.api_status",
                {},
                {
                    "instance_url": "https://rebind.example.com",
                    "long_lived_access_token": "T",
                },
            )
        assert exc.value.code == BAD_REQUEST

    def test_rejects_when_dns_resolves_to_zero(self):
        adapter = _adapter_with(fake_session([]))
        adapter._resolve_host = lambda host, port: [
            (socket.AF_INET, socket.SOCK_STREAM, 0, "", ("0.0.0.0", 0))
        ]
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "home_assistant.api_status",
                {},
                {
                    "instance_url": "https://zero.example.com",
                    "long_lived_access_token": "T",
                },
            )
        assert exc.value.code == BAD_REQUEST

    def test_rejects_when_dns_resolves_to_ipv6_loopback(self):
        adapter = _adapter_with(fake_session([]))
        adapter._resolve_host = lambda host, port: [
            (socket.AF_INET6, socket.SOCK_STREAM, 0, "", ("::1", 0, 0, 0))
        ]
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "home_assistant.api_status",
                {},
                {
                    "instance_url": "https://v6.example.com",
                    "long_lived_access_token": "T",
                },
            )
        assert exc.value.code == BAD_REQUEST

    def test_rejects_when_dns_resolves_to_ipv6_ula(self):
        adapter = _adapter_with(fake_session([]))
        adapter._resolve_host = lambda host, port: [
            (socket.AF_INET6, socket.SOCK_STREAM, 0, "", ("fc00::1", 0, 0, 0))
        ]
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "home_assistant.api_status",
                {},
                {
                    "instance_url": "https://ula.example.com",
                    "long_lived_access_token": "T",
                },
            )
        assert exc.value.code == BAD_REQUEST

    def test_rejects_when_dns_resolves_to_ipv6_link_local(self):
        adapter = _adapter_with(fake_session([]))
        adapter._resolve_host = lambda host, port: [
            (socket.AF_INET6, socket.SOCK_STREAM, 0, "", ("fe80::1", 0, 0, 0))
        ]
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "home_assistant.api_status",
                {},
                {
                    "instance_url": "https://v6ll.example.com",
                    "long_lived_access_token": "T",
                },
            )
        assert exc.value.code == BAD_REQUEST

    def test_disables_http_redirects(self):
        # If HA bounces us via 30x to a metadata host, we must not follow.
        # Belt-and-braces alongside DNS validation.
        session = fake_session(
            [FakeResponse(200, json_body={"message": "API running."})]
        )
        adapter = _adapter_with(session)
        adapter.execute("home_assistant.api_status", {}, CREDS)
        assert session.request.call_args.kwargs["allow_redirects"] is False

    def test_strips_trailing_slash(self):
        session = fake_session(
            [FakeResponse(200, json_body={"message": "API running."})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "home_assistant.api_status",
            {},
            {
                "instance_url": f"{INSTANCE}/",
                "long_lived_access_token": "TOKEN",
            },
        )
        # base_url got normalized; the issued URL still matches API_BASE
        assert session.request.call_args.args[1] == f"{API_BASE}/"


# ---- Core read endpoints ---------------------------------------------------


class TestApiStatus:
    def test_returns_message(self):
        session = fake_session(
            [FakeResponse(200, json_body={"message": "API running."})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("home_assistant.api_status", {}, CREDS)
        assert result["message"] == "API running."


class TestGetConfig:
    def test_returns_config(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "location_name": "Home",
                        "version": "2026.5.0",
                        "components": ["light", "switch"],
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("home_assistant.get_config", {}, CREDS)
        assert result["version"] == "2026.5.0"


class TestListStates:
    def test_returns_states(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body=[
                        {"entity_id": "light.kitchen", "state": "on"},
                        {"entity_id": "switch.x", "state": "off"},
                    ],
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("home_assistant.list_states", {}, CREDS)
        assert len(result["states"]) == 2
        assert result["states"][0]["entity_id"] == "light.kitchen"


class TestListEntities:
    def test_projects_entities(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body=[
                        {
                            "entity_id": "light.kitchen",
                            "state": "on",
                            "attributes": {"friendly_name": "Kitchen"},
                        },
                        {
                            "entity_id": "switch.porch",
                            "state": "off",
                            "attributes": {"friendly_name": "Porch"},
                        },
                    ],
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("home_assistant.list_entities", {}, CREDS)
        assert result["entities"] == [
            {
                "entity_id": "light.kitchen",
                "friendly_name": "Kitchen",
                "domain": "light",
            },
            {
                "entity_id": "switch.porch",
                "friendly_name": "Porch",
                "domain": "switch",
            },
        ]

    def test_domain_filter(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body=[
                        {
                            "entity_id": "light.kitchen",
                            "attributes": {"friendly_name": "Kitchen"},
                        },
                        {
                            "entity_id": "switch.porch",
                            "attributes": {"friendly_name": "Porch"},
                        },
                    ],
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "home_assistant.list_entities", {"domain": "light"}, CREDS
        )
        assert len(result["entities"]) == 1
        assert result["entities"][0]["domain"] == "light"

    def test_falls_back_to_entity_id_when_no_friendly_name(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body=[{"entity_id": "light.kitchen", "attributes": {}}],
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("home_assistant.list_entities", {}, CREDS)
        assert result["entities"][0]["friendly_name"] == "light.kitchen"


class TestGetState:
    def test_fetches_one_entity(self):
        session = fake_session(
            [FakeResponse(200, json_body={"entity_id": "light.kitchen", "state": "on"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "home_assistant.get_state", {"entity_id": "light.kitchen"}, CREDS
        )
        assert result["state"] == "on"
        assert session.request.call_args.args[1] == f"{API_BASE}/states/light.kitchen"

    def test_requires_entity_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("home_assistant.get_state", {}, CREDS)
        assert exc.value.code == BAD_REQUEST


class TestSetState:
    def test_posts_state(self):
        session = fake_session(
            [FakeResponse(200, json_body={"entity_id": "light.kitchen", "state": "on"})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "home_assistant.set_state",
            {
                "entity_id": "light.kitchen",
                "state": "on",
                "attributes": {"brightness": 200},
            },
            CREDS,
        )
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.args[1] == f"{API_BASE}/states/light.kitchen"
        assert call.kwargs["json"] == {
            "state": "on",
            "attributes": {"brightness": 200},
        }


# ---- Services --------------------------------------------------------------


class TestListServices:
    def test_wraps_in_domains(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body=[
                        {"domain": "light", "services": {"turn_on": {}, "turn_off": {}}}
                    ],
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("home_assistant.list_services", {}, CREDS)
        assert result["domains"][0]["domain"] == "light"


class TestCallService:
    def test_basic_call(self):
        session = fake_session(
            [FakeResponse(200, json_body=[{"entity_id": "light.kitchen"}])]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "home_assistant.call_service",
            {
                "domain": "light",
                "service": "turn_on",
                "target": {"entity_id": "light.kitchen"},
                "service_data": {"brightness": 200},
            },
            CREDS,
        )
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.args[1] == f"{API_BASE}/services/light/turn_on"
        body = call.kwargs["json"]
        assert body["target"] == {"entity_id": "light.kitchen"}
        assert body["brightness"] == 200
        assert result["changed_states"][0]["entity_id"] == "light.kitchen"

    def test_requires_domain_and_service(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "home_assistant.call_service",
                {"service": "turn_on"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_rejects_path_traversal_in_domain(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "home_assistant.call_service",
                {"domain": "light/x", "service": "turn_on"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_rejects_non_object_target(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "home_assistant.call_service",
                {
                    "domain": "light",
                    "service": "turn_on",
                    "target": "x",
                },
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


# ---- Registries ------------------------------------------------------------


class TestRegistries:
    def test_list_areas(self):
        session = fake_session(
            [FakeResponse(200, json_body=[{"area_id": "kitchen", "name": "Kitchen"}])]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("home_assistant.list_areas", {}, CREDS)
        assert result["areas"][0]["area_id"] == "kitchen"

    def test_list_areas_404_surfaces_upgrade_hint(self):
        session = fake_session([FakeResponse(404, json_body={"message": "nope"})])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("home_assistant.list_areas", {}, CREDS)
        assert exc.value.code == BAD_REQUEST
        assert "2024.4" in exc.value.message

    def test_list_devices(self):
        session = fake_session(
            [FakeResponse(200, json_body=[{"id": "dev-1", "name": "Bridge"}])]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("home_assistant.list_devices", {}, CREDS)
        assert result["devices"][0]["id"] == "dev-1"

    def test_list_devices_404_surfaces_upgrade_hint(self):
        session = fake_session([FakeResponse(404, json_body={"message": "nope"})])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("home_assistant.list_devices", {}, CREDS)
        assert exc.value.code == BAD_REQUEST
        assert "2024.4" in exc.value.message


# ---- History / Logbook -----------------------------------------------------


class TestHistory:
    def test_get_history(self):
        session = fake_session(
            [FakeResponse(200, json_body=[[{"entity_id": "light.kitchen"}]])]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "home_assistant.get_history",
            {
                "entity_ids": ["light.kitchen", "switch.x"],
                "start": "2026-01-01T00:00:00Z",
                "end": "2026-01-02T00:00:00Z",
            },
            CREDS,
        )
        call = session.request.call_args
        assert "history/period/2026-01-01T00:00:00Z" in call.args[1]
        params = call.kwargs["params"]
        assert params["filter_entity_id"] == "light.kitchen,switch.x"
        assert params["end_time"] == "2026-01-02T00:00:00Z"

    @pytest.mark.parametrize("capability", ["get_history", "get_logbook"])
    @pytest.mark.parametrize(
        "start", ["..", "2026-01-01T00:00:00Z/../../states", "yesterday"]
    )
    def test_start_must_be_a_datetime(self, capability, start):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                f"home_assistant.{capability}",
                {"entity_ids": ["light.kitchen"], "start": start},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST
        assert session.request.call_count == 0

    def test_get_history_requires_entity_ids(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "home_assistant.get_history",
                {"entity_ids": [], "start": "2026-01-01T00:00:00Z"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


class TestLogbook:
    def test_get_logbook(self):
        session = fake_session(
            [FakeResponse(200, json_body=[{"when": "2026-01-01T00:00:00Z"}])]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "home_assistant.get_logbook",
            {
                "start": "2026-01-01T00:00:00Z",
                "entity_id": "light.kitchen",
            },
            CREDS,
        )
        call = session.request.call_args
        assert "logbook/2026-01-01T00:00:00Z" in call.args[1]
        assert call.kwargs["params"]["entity"] == "light.kitchen"

    def test_get_logbook_rejects_context_id_with_entity(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "home_assistant.get_logbook",
                {
                    "start": "2026-01-01T00:00:00Z",
                    "entity_id": "light.kitchen",
                    "context_id": "ctx1",
                },
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST
        assert session.request.call_count == 0


# ---- Events ----------------------------------------------------------------


class TestEvents:
    def test_list_events(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body=[{"event": "state_changed", "listener_count": 5}],
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("home_assistant.list_events", {}, CREDS)
        assert result["events"][0]["event"] == "state_changed"

    def test_fire_event(self):
        session = fake_session(
            [FakeResponse(200, json_body={"message": "Event fired."})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "home_assistant.fire_event",
            {"event_type": "my_app.ping", "event_data": {"x": 1}},
            CREDS,
        )
        assert result["message"] == "Event fired."
        call = session.request.call_args
        assert call.args[1] == f"{API_BASE}/events/my_app.ping"
        assert call.kwargs["json"] == {"x": 1}

    def test_fire_event_rejects_path_traversal(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "home_assistant.fire_event",
                {"event_type": "foo/bar"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_fire_event_escapes_event_type(self):
        session = fake_session([FakeResponse(200, json_body={})])
        _adapter_with(session).execute(
            "home_assistant.fire_event", {"event_type": "%2e%2e?x=1#y"}, CREDS
        )
        assert session.request.call_args.args[1] == (
            f"{API_BASE}/events/%252e%252e%3Fx%3D1%23y"
        )


# ---- Templates / Config ----------------------------------------------------


class TestTemplate:
    def test_render_template_returns_rendered_text(self):
        session = fake_session([FakeResponse(200, text="on")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "home_assistant.render_template",
            {"template": "{{ states('light.kitchen') }}"},
            CREDS,
        )
        assert result["rendered"] == "on"


class TestConfigOps:
    def test_check_config(self):
        session = fake_session(
            [FakeResponse(200, json_body={"result": "valid", "errors": None})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("home_assistant.check_config", {}, CREDS)
        assert result["result"] == "valid"

    def test_reload_core_config(self):
        session = fake_session([FakeResponse(200, json_body=[])])
        adapter = _adapter_with(session)
        result = adapter.execute("home_assistant.reload_core_config", {}, CREDS)
        assert result == {"changed_states": []}


class TestRestart:
    def test_restart_routes_to_service(self):
        session = fake_session([FakeResponse(200, json_body=[])])
        adapter = _adapter_with(session)
        result = adapter.execute("home_assistant.restart", {}, CREDS)
        assert result == {"changed_states": []}
        call = session.request.call_args
        assert call.args[1] == f"{API_BASE}/services/homeassistant/restart"

    def test_transport_error_after_restart_is_benign(self):
        # Restart kills the connection. A retryable upstream error within
        # the request window should be reported as "restart issued".
        session = fake_session([FakeResponse(500) for _ in range(4)])
        adapter = _adapter_with(session)
        result = adapter.execute("home_assistant.restart", {}, CREDS)
        assert "restart issued" in result["note"]


# ---- Calendars -------------------------------------------------------------


class TestCalendars:
    def test_list_calendars(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body=[
                        {"entity_id": "calendar.family", "name": "Family"},
                    ],
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("home_assistant.list_calendars", {}, CREDS)
        assert result["calendars"][0]["entity_id"] == "calendar.family"

    def test_list_calendar_events(self):
        session = fake_session([FakeResponse(200, json_body=[{"summary": "Dinner"}])])
        adapter = _adapter_with(session)
        adapter.execute(
            "home_assistant.list_calendar_events",
            {
                "entity_id": "calendar.family",
                "start": "2026-01-01T00:00:00Z",
                "end": "2026-01-02T00:00:00Z",
            },
            CREDS,
        )
        call = session.request.call_args
        assert call.args[1] == f"{API_BASE}/calendars/calendar.family"
        assert call.kwargs["params"] == {
            "start": "2026-01-01T00:00:00Z",
            "end": "2026-01-02T00:00:00Z",
        }


# ---- Logs ------------------------------------------------------------------


class TestErrorLog:
    def test_returns_text(self):
        session = fake_session([FakeResponse(200, text="ERROR: something")])
        adapter = _adapter_with(session)
        result = adapter.execute("home_assistant.get_error_log", {}, CREDS)
        assert result["log"] == "ERROR: something"


# ---- Scenes / Automations / Scripts ----------------------------------------


_STATES_FIXTURE = [
    {
        "entity_id": "scene.movie_night",
        "state": "scening",
        "attributes": {"friendly_name": "Movie Night"},
    },
    {
        "entity_id": "automation.morning_lights",
        "state": "on",
        "attributes": {
            "friendly_name": "Morning Lights",
            "last_triggered": "2026-01-01T06:00:00Z",
        },
    },
    {
        "entity_id": "script.bedtime",
        "state": "off",
        "attributes": {"friendly_name": "Bedtime"},
    },
    {
        "entity_id": "light.kitchen",
        "state": "on",
        "attributes": {"friendly_name": "Kitchen"},
    },
]


class TestScenes:
    def test_list_scenes_filters_states(self):
        session = fake_session([FakeResponse(200, json_body=_STATES_FIXTURE)])
        adapter = _adapter_with(session)
        result = adapter.execute("home_assistant.list_scenes", {}, CREDS)
        assert result["scenes"] == [
            {"entity_id": "scene.movie_night", "friendly_name": "Movie Night"}
        ]

    def test_activate_scene(self):
        session = fake_session(
            [FakeResponse(200, json_body=[{"entity_id": "light.x"}])]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "home_assistant.activate_scene",
            {"entity_id": "scene.movie_night"},
            CREDS,
        )
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.args[1] == f"{API_BASE}/services/scene/turn_on"
        assert call.kwargs["json"] == {"entity_id": "scene.movie_night"}
        assert result["changed_states"][0]["entity_id"] == "light.x"


class TestAutomations:
    def test_list_automations_filters_states(self):
        session = fake_session([FakeResponse(200, json_body=_STATES_FIXTURE)])
        adapter = _adapter_with(session)
        result = adapter.execute("home_assistant.list_automations", {}, CREDS)
        assert result["automations"] == [
            {
                "entity_id": "automation.morning_lights",
                "friendly_name": "Morning Lights",
                "state": "on",
                "last_triggered": "2026-01-01T06:00:00Z",
            }
        ]

    def test_trigger_automation(self):
        session = fake_session([FakeResponse(200, json_body=[])])
        adapter = _adapter_with(session)
        adapter.execute(
            "home_assistant.trigger_automation",
            {
                "entity_id": "automation.morning_lights",
                "skip_condition": False,
            },
            CREDS,
        )
        call = session.request.call_args
        assert call.args[1] == f"{API_BASE}/services/automation/trigger"
        assert call.kwargs["json"] == {
            "entity_id": "automation.morning_lights",
            "skip_condition": False,
        }


class TestScripts:
    def test_list_scripts_filters_states(self):
        session = fake_session([FakeResponse(200, json_body=_STATES_FIXTURE)])
        adapter = _adapter_with(session)
        result = adapter.execute("home_assistant.list_scripts", {}, CREDS)
        assert result["scripts"] == [
            {"entity_id": "script.bedtime", "friendly_name": "Bedtime"}
        ]

    def test_run_script_with_variables(self):
        session = fake_session([FakeResponse(200, json_body=[])])
        adapter = _adapter_with(session)
        adapter.execute(
            "home_assistant.run_script",
            {
                "entity_id": "script.bedtime",
                "variables": {"dim_to": 20},
            },
            CREDS,
        )
        call = session.request.call_args
        assert call.args[1] == f"{API_BASE}/services/script/turn_on"
        assert call.kwargs["json"] == {
            "entity_id": "script.bedtime",
            "variables": {"dim_to": 20},
        }


# ---- Additive params on existing capabilities -----------------------------


class TestAdditiveParams:
    def test_set_state_force_update(self):
        session = fake_session([FakeResponse(200, json_body={"state": "on"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "home_assistant.set_state",
            {"entity_id": "sensor.x", "state": "on", "force_update": True},
            CREDS,
        )
        assert session.request.call_args.kwargs["json"] == {
            "state": "on",
            "force_update": True,
        }

    def test_call_service_return_response(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "changed_states": [],
                        "service_response": {"weather.home": {"forecast": []}},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "home_assistant.call_service",
            {
                "domain": "weather",
                "service": "get_forecasts",
                "service_data": {"type": "daily"},
                "return_response": True,
            },
            CREDS,
        )
        call = session.request.call_args
        assert call.kwargs["params"] == {"return_response": ""}
        assert "weather.home" in result["service_response"]

    def test_call_service_omits_return_response_by_default(self):
        session = fake_session([FakeResponse(200, json_body=[])])
        adapter = _adapter_with(session)
        adapter.execute(
            "home_assistant.call_service",
            {"domain": "light", "service": "turn_on"},
            CREDS,
        )
        assert "params" not in session.request.call_args.kwargs

    def test_call_service_escapes_domain_and_service(self):
        session = fake_session([FakeResponse(200, json_body=[])])
        _adapter_with(session).execute(
            "home_assistant.call_service",
            {"domain": "%2e%2e", "service": "template?x=1"},
            CREDS,
        )
        assert session.request.call_args.args[1] == (
            f"{API_BASE}/services/%252e%252e/template%3Fx%3D1"
        )

    def test_history_significant_changes_and_skip_initial(self):
        session = fake_session([FakeResponse(200, json_body=[])])
        adapter = _adapter_with(session)
        adapter.execute(
            "home_assistant.get_history",
            {
                "entity_ids": ["sensor.t"],
                "start": "2026-01-01T00:00:00Z",
                "significant_changes_only": False,
                "skip_initial_state": True,
            },
            CREDS,
        )
        params = session.request.call_args.kwargs["params"]
        assert params["significant_changes_only"] == "0"
        assert params["skip_initial_state"] == ""

    def test_logbook_period_and_context(self):
        session = fake_session([FakeResponse(200, json_body=[])])
        adapter = _adapter_with(session)
        adapter.execute(
            "home_assistant.get_logbook",
            {"start": "2026-01-01T00:00:00Z", "period": 3, "context_id": "ctx1"},
            CREDS,
        )
        params = session.request.call_args.kwargs["params"]
        assert params == {"period": 3, "context_id": "ctx1"}

    def test_list_automations_projects_config_id(self):
        states = [
            {
                "entity_id": "automation.a",
                "state": "on",
                "attributes": {"friendly_name": "A", "id": "1700000000"},
            }
        ]
        session = fake_session([FakeResponse(200, json_body=states)])
        adapter = _adapter_with(session)
        result = adapter.execute("home_assistant.list_automations", {}, CREDS)
        assert result["automations"][0]["id"] == "1700000000"


# ---- Core extras -----------------------------------------------------------


class TestCoreExtras:
    def test_get_core_state(self):
        session = fake_session(
            [FakeResponse(200, json_body={"state": "RUNNING", "recorder_state": {}})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("home_assistant.get_core_state", {}, CREDS)
        call = session.request.call_args
        assert call.args == ("GET", f"{API_BASE}/core/state")
        assert result["state"] == "RUNNING"

    def test_list_components(self):
        session = fake_session([FakeResponse(200, json_body=["light", "hue"])])
        adapter = _adapter_with(session)
        result = adapter.execute("home_assistant.list_components", {}, CREDS)
        assert session.request.call_args.args[1] == f"{API_BASE}/components"
        assert result == {"components": ["light", "hue"]}

    def test_delete_state(self):
        session = fake_session(
            [FakeResponse(200, json_body={"message": "Entity removed."})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "home_assistant.delete_state", {"entity_id": "sensor.old"}, CREDS
        )
        call = session.request.call_args
        assert call.args == ("DELETE", f"{API_BASE}/states/sensor.old")
        assert call.kwargs["allow_redirects"] is False
        assert result["message"] == "Entity removed."

    @pytest.mark.parametrize("entity_id", ["..", ".", "a/../../services"])
    def test_delete_state_rejects_path_escape(self, entity_id):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "home_assistant.delete_state", {"entity_id": entity_id}, CREDS
            )
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()

    def test_delete_state_404(self):
        session = fake_session([FakeResponse(404, json_body={"message": "nope"})])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "home_assistant.delete_state", {"entity_id": "sensor.old"}, CREDS
            )
        assert exc.value.code == NOT_FOUND


# ---- Intents / Conversation / TTS / Webhook --------------------------------


class TestAssist:
    def test_handle_intent(self):
        session = fake_session(
            [FakeResponse(200, json_body={"speech": {"plain": {"speech": "Done"}}})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "home_assistant.handle_intent",
            {"name": "HassTurnOn", "data": {"name": "Kitchen"}, "language": "en"},
            CREDS,
        )
        call = session.request.call_args
        assert call.args == ("POST", f"{API_BASE}/intent/handle")
        assert call.kwargs["json"] == {
            "name": "HassTurnOn",
            "data": {"name": "Kitchen"},
            "language": "en",
        }
        assert result["speech"]["plain"]["speech"] == "Done"

    def test_handle_intent_rejects_non_object_data(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "home_assistant.handle_intent", {"name": "X", "data": "y"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    def test_process_conversation(self):
        session = fake_session(
            [FakeResponse(200, json_body={"conversation_id": "c1", "response": {}})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "home_assistant.process_conversation",
            {"text": "turn on the lights", "conversation_id": "c0"},
            CREDS,
        )
        call = session.request.call_args
        assert call.args == ("POST", f"{API_BASE}/conversation/process")
        assert call.kwargs["json"] == {
            "text": "turn on the lights",
            "conversation_id": "c0",
        }
        assert result["conversation_id"] == "c1"

    def test_get_tts_url(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "url": f"{INSTANCE}/api/tts_proxy/abc.mp3",
                        "path": "/api/tts_proxy/abc.mp3",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "home_assistant.get_tts_url",
            {"engine_id": "tts.google", "message": "Hello", "cache": False},
            CREDS,
        )
        call = session.request.call_args
        assert call.args == ("POST", f"{API_BASE}/tts_get_url")
        assert call.kwargs["json"] == {
            "engine_id": "tts.google",
            "message": "Hello",
            "cache": False,
        }
        assert result["path"] == "/api/tts_proxy/abc.mp3"

    def test_trigger_webhook_empty_response(self):
        session = fake_session([FakeResponse(200, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "home_assistant.trigger_webhook",
            {"webhook_id": "doorbell-abc_1", "payload": {"who": "mail"}},
            CREDS,
        )
        call = session.request.call_args
        assert call.args == ("POST", f"{API_BASE}/webhook/doorbell-abc_1")
        assert call.kwargs["json"] == {"who": "mail"}
        assert result == {}

    def test_trigger_webhook_rejects_traversal(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "home_assistant.trigger_webhook", {"webhook_id": "../states"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST


# ---- Shopping list ---------------------------------------------------------


class TestShoppingList:
    def test_list_items(self):
        session = fake_session(
            [FakeResponse(200, json_body=[{"id": "i1", "name": "Milk"}])]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("home_assistant.list_shopping_list_items", {}, CREDS)
        assert session.request.call_args.args == ("GET", f"{API_BASE}/shopping_list")
        assert result["items"][0]["name"] == "Milk"

    def test_add_item(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "i2", "name": "Eggs"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "home_assistant.add_shopping_list_item", {"name": "Eggs"}, CREDS
        )
        call = session.request.call_args
        assert call.args == ("POST", f"{API_BASE}/shopping_list/item")
        assert call.kwargs["json"] == {"name": "Eggs"}
        assert result["id"] == "i2"

    def test_update_item(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "i1", "complete": True})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "home_assistant.update_shopping_list_item",
            {"item_id": "i1", "complete": True},
            CREDS,
        )
        call = session.request.call_args
        assert call.args == ("POST", f"{API_BASE}/shopping_list/item/i1")
        assert call.kwargs["json"] == {"complete": True}

    def test_update_item_requires_a_field(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "home_assistant.update_shopping_list_item", {"item_id": "i1"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    def test_clear_completed(self):
        session = fake_session(
            [FakeResponse(200, json_body={"message": "Cleared completed items."})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "home_assistant.clear_completed_shopping_list_items", {}, CREDS
        )
        assert session.request.call_args.args == (
            "POST",
            f"{API_BASE}/shopping_list/clear_completed",
        )
        assert result["message"] == "Cleared completed items."


# ---- To-do / Weather / Calendar / Notify -----------------------------------


class TestTodo:
    def test_list_todo_lists(self):
        states = [
            {
                "entity_id": "todo.shopping",
                "state": "3",
                "attributes": {"friendly_name": "Shopping"},
            },
            {"entity_id": "light.x", "state": "on", "attributes": {}},
        ]
        session = fake_session([FakeResponse(200, json_body=states)])
        adapter = _adapter_with(session)
        result = adapter.execute("home_assistant.list_todo_lists", {}, CREDS)
        assert result["todo_lists"] == [
            {"entity_id": "todo.shopping", "friendly_name": "Shopping", "state": "3"}
        ]

    def test_list_todo_items(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "changed_states": [],
                        "service_response": {
                            "todo.shopping": {
                                "items": [{"summary": "Milk", "uid": "u1"}]
                            }
                        },
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "home_assistant.list_todo_items",
            {"entity_id": "todo.shopping", "status": ["needs_action"]},
            CREDS,
        )
        call = session.request.call_args
        assert call.args == ("POST", f"{API_BASE}/services/todo/get_items")
        assert call.kwargs["params"] == {"return_response": ""}
        assert call.kwargs["json"] == {
            "entity_id": "todo.shopping",
            "status": ["needs_action"],
        }
        assert result == {
            "entity_id": "todo.shopping",
            "items": [{"summary": "Milk", "uid": "u1"}],
        }

    def test_add_todo_item(self):
        session = fake_session([FakeResponse(200, json_body=[])])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "home_assistant.add_todo_item",
            {"entity_id": "todo.shopping", "item": "Milk", "due_date": "2026-11-01"},
            CREDS,
        )
        call = session.request.call_args
        assert call.args[1] == f"{API_BASE}/services/todo/add_item"
        assert call.kwargs["json"] == {
            "entity_id": "todo.shopping",
            "item": "Milk",
            "due_date": "2026-11-01",
        }
        assert result == {"changed_states": []}

    def test_update_todo_item(self):
        session = fake_session([FakeResponse(200, json_body=[])])
        adapter = _adapter_with(session)
        adapter.execute(
            "home_assistant.update_todo_item",
            {"entity_id": "todo.shopping", "item": "Milk", "status": "completed"},
            CREDS,
        )
        call = session.request.call_args
        assert call.args[1] == f"{API_BASE}/services/todo/update_item"
        assert call.kwargs["json"]["status"] == "completed"

    def test_update_todo_item_requires_change(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "home_assistant.update_todo_item",
                {"entity_id": "todo.shopping", "item": "Milk"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_remove_todo_item(self):
        session = fake_session([FakeResponse(200, json_body=[])])
        adapter = _adapter_with(session)
        adapter.execute(
            "home_assistant.remove_todo_item",
            {"entity_id": "todo.shopping", "items": ["Milk", "u2"]},
            CREDS,
        )
        call = session.request.call_args
        assert call.args[1] == f"{API_BASE}/services/todo/remove_item"
        assert call.kwargs["json"] == {
            "entity_id": "todo.shopping",
            "item": ["Milk", "u2"],
        }

    def test_remove_completed_todo_items(self):
        session = fake_session([FakeResponse(200, json_body=[])])
        adapter = _adapter_with(session)
        adapter.execute(
            "home_assistant.remove_completed_todo_items",
            {"entity_id": "todo.shopping"},
            CREDS,
        )
        call = session.request.call_args
        assert call.args[1] == f"{API_BASE}/services/todo/remove_completed_items"
        assert call.kwargs["json"] == {"entity_id": "todo.shopping"}


class TestWeather:
    def test_get_weather_forecast(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "changed_states": [],
                        "service_response": {
                            "weather.home": {"forecast": [{"temperature": 12}]}
                        },
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "home_assistant.get_weather_forecast",
            {"entity_id": "weather.home", "type": "daily"},
            CREDS,
        )
        call = session.request.call_args
        assert call.args[1] == f"{API_BASE}/services/weather/get_forecasts"
        assert call.kwargs["params"] == {"return_response": ""}
        assert call.kwargs["json"] == {"entity_id": "weather.home", "type": "daily"}
        assert result == {
            "entity_id": "weather.home",
            "type": "daily",
            "forecast": [{"temperature": 12}],
        }


class TestCalendarCreate:
    def test_timed_event(self):
        session = fake_session([FakeResponse(200, json_body=[])])
        adapter = _adapter_with(session)
        adapter.execute(
            "home_assistant.create_calendar_event",
            {
                "entity_id": "calendar.family",
                "summary": "Dinner",
                "start_date_time": "2026-11-01T18:00:00",
                "end_date_time": "2026-11-01T19:00:00",
                "location": "Home",
            },
            CREDS,
        )
        call = session.request.call_args
        assert call.args[1] == f"{API_BASE}/services/calendar/create_event"
        assert call.kwargs["json"] == {
            "entity_id": "calendar.family",
            "summary": "Dinner",
            "start_date_time": "2026-11-01T18:00:00",
            "end_date_time": "2026-11-01T19:00:00",
            "location": "Home",
        }

    def test_all_day_event(self):
        session = fake_session([FakeResponse(200, json_body=[])])
        adapter = _adapter_with(session)
        adapter.execute(
            "home_assistant.create_calendar_event",
            {
                "entity_id": "calendar.family",
                "summary": "Trip",
                "start_date": "2026-11-01",
                "end_date": "2026-11-03",
            },
            CREDS,
        )
        body = session.request.call_args.kwargs["json"]
        assert body["start_date"] == "2026-11-01"
        assert "start_date_time" not in body

    def test_rejects_mixed_time_shapes(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "home_assistant.create_calendar_event",
                {
                    "entity_id": "calendar.family",
                    "summary": "X",
                    "start_date": "2026-11-01",
                    "end_date_time": "2026-11-01T19:00:00",
                },
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_requires_times(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "home_assistant.create_calendar_event",
                {"entity_id": "calendar.family", "summary": "X"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


class TestNotify:
    def test_send_notification(self):
        session = fake_session([FakeResponse(200, json_body=[])])
        adapter = _adapter_with(session)
        adapter.execute(
            "home_assistant.send_notification",
            {
                "service": "mobile_app_pixel",
                "message": "Door open",
                "title": "Alert",
                "data": {"priority": "high"},
            },
            CREDS,
        )
        call = session.request.call_args
        assert call.args[1] == f"{API_BASE}/services/notify/mobile_app_pixel"
        assert call.kwargs["json"] == {
            "message": "Door open",
            "title": "Alert",
            "data": {"priority": "high"},
        }

    def test_rejects_traversal_in_service(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "home_assistant.send_notification",
                {"service": "x/../../states", "message": "m"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_service_is_escaped(self):
        session = fake_session([FakeResponse(200, json_body=[])])
        adapter = _adapter_with(session)
        adapter.execute(
            "home_assistant.send_notification",
            {"service": "mobile_app_x?return_response#f", "message": "m"},
            CREDS,
        )
        assert session.request.call_args.args[1] == (
            f"{API_BASE}/services/notify/mobile_app_x%3Freturn_response%23f"
        )


# ---- Config entries / flows / diagnostics ----------------------------------


class TestConfigEntries:
    def test_list_config_entries(self):
        session = fake_session(
            [FakeResponse(200, json_body=[{"entry_id": "e1", "domain": "hue"}])]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "home_assistant.list_config_entries", {"domain": "hue"}, CREDS
        )
        call = session.request.call_args
        assert call.args == ("GET", f"{API_BASE}/config/config_entries/entry")
        assert call.kwargs["params"] == {"domain": "hue"}
        assert result["entries"][0]["entry_id"] == "e1"

    def test_reload_config_entry(self):
        session = fake_session(
            [FakeResponse(200, json_body={"require_restart": False})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "home_assistant.reload_config_entry", {"entry_id": "e1"}, CREDS
        )
        assert session.request.call_args.args == (
            "POST",
            f"{API_BASE}/config/config_entries/entry/e1/reload",
        )
        assert result == {"require_restart": False}

    def test_delete_config_entry(self):
        session = fake_session([FakeResponse(200, json_body={"require_restart": True})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "home_assistant.delete_config_entry", {"entry_id": "e1"}, CREDS
        )
        assert session.request.call_args.args == (
            "DELETE",
            f"{API_BASE}/config/config_entries/entry/e1",
        )
        assert result["require_restart"] is True

    def test_entry_id_rejects_traversal(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "home_assistant.delete_config_entry", {"entry_id": "../x"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST

    def test_list_config_flow_handlers(self):
        session = fake_session([FakeResponse(200, json_body=["hue", "zha"])])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "home_assistant.list_config_flow_handlers", {"type": "integration"}, CREDS
        )
        call = session.request.call_args
        assert call.args[1] == f"{API_BASE}/config/config_entries/flow_handlers"
        assert call.kwargs["params"] == {"type": "integration"}
        assert result == {"handlers": ["hue", "zha"]}

    def test_get_diagnostics_for_device(self):
        session = fake_session([FakeResponse(200, json_body={"data": {"k": 1}})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "home_assistant.get_diagnostics",
            {"entry_id": "e1", "device_id": "d1"},
            CREDS,
        )
        assert session.request.call_args.args == (
            "GET",
            f"{API_BASE}/diagnostics/config_entry/e1/device/d1",
        )
        assert result["data"] == {"k": 1}

    def test_get_diagnostics_for_entry(self):
        session = fake_session([FakeResponse(200, json_body={"data": {}})])
        adapter = _adapter_with(session)
        adapter.execute("home_assistant.get_diagnostics", {"entry_id": "e1"}, CREDS)
        assert session.request.call_args.args[1] == (
            f"{API_BASE}/diagnostics/config_entry/e1"
        )


class TestFlows:
    def test_start_config_flow(self):
        session = fake_session(
            [FakeResponse(200, json_body={"flow_id": "f1", "type": "form"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "home_assistant.start_config_flow",
            {"handler": "hue"},
            CREDS,
        )
        call = session.request.call_args
        assert call.args == ("POST", f"{API_BASE}/config/config_entries/flow")
        assert call.kwargs["json"] == {"handler": "hue"}
        assert result["flow_id"] == "f1"

    def test_start_config_flow_reconfigure_passes_entry_id(self):
        session = fake_session([FakeResponse(200, json_body={"flow_id": "f5"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "home_assistant.start_config_flow",
            {"handler": "hue", "entry_id": "e1"},
            CREDS,
        )
        assert session.request.call_args.kwargs["json"] == {
            "handler": "hue",
            "entry_id": "e1",
        }

    def test_start_options_flow_uses_entry_id_as_handler(self):
        session = fake_session([FakeResponse(200, json_body={"flow_id": "f2"})])
        adapter = _adapter_with(session)
        adapter.execute("home_assistant.start_options_flow", {"entry_id": "e1"}, CREDS)
        call = session.request.call_args
        assert call.args[1] == f"{API_BASE}/config/config_entries/options/flow"
        assert call.kwargs["json"] == {"handler": "e1"}

    def test_get_config_flow(self):
        session = fake_session([FakeResponse(200, json_body={"step_id": "user"})])
        adapter = _adapter_with(session)
        adapter.execute("home_assistant.get_config_flow", {"flow_id": "f1"}, CREDS)
        assert session.request.call_args.args == (
            "GET",
            f"{API_BASE}/config/config_entries/flow/f1",
        )

    def test_submit_options_flow_step(self):
        session = fake_session([FakeResponse(200, json_body={"type": "create_entry"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "home_assistant.submit_options_flow_step",
            {"flow_id": "f2", "user_input": {"scan_interval": 30}},
            CREDS,
        )
        call = session.request.call_args
        assert call.args == (
            "POST",
            f"{API_BASE}/config/config_entries/options/flow/f2",
        )
        assert call.kwargs["json"] == {"scan_interval": 30}
        assert result["type"] == "create_entry"

    def test_abort_config_flow(self):
        session = fake_session(
            [FakeResponse(200, json_body={"message": "Flow aborted"})]
        )
        adapter = _adapter_with(session)
        adapter.execute("home_assistant.abort_config_flow", {"flow_id": "f1"}, CREDS)
        assert session.request.call_args.args == (
            "DELETE",
            f"{API_BASE}/config/config_entries/flow/f1",
        )

    def test_start_subentry_flow_sends_entry_and_type_handler(self):
        session = fake_session(
            [FakeResponse(200, json_body={"flow_id": "f3", "type": "form"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "home_assistant.start_subentry_flow",
            {"entry_id": "e1", "subentry_type": "conversation"},
            CREDS,
        )
        call = session.request.call_args
        assert call.args == (
            "POST",
            f"{API_BASE}/config/config_entries/subentries/flow",
        )
        assert call.kwargs["json"] == {"handler": ["e1", "conversation"]}
        assert result["flow_id"] == "f3"

    def test_start_subentry_flow_reconfigure_passes_subentry_id(self):
        session = fake_session([FakeResponse(200, json_body={"flow_id": "f4"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "home_assistant.start_subentry_flow",
            {
                "entry_id": "e1",
                "subentry_type": "conversation",
                "subentry_id": "s1",
            },
            CREDS,
        )
        assert session.request.call_args.kwargs["json"] == {
            "handler": ["e1", "conversation"],
            "subentry_id": "s1",
        }

    def test_start_subentry_flow_requires_type(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "home_assistant.start_subentry_flow", {"entry_id": "e1"}, CREDS
            )
        assert "subentry_type" in str(exc.value)

    def test_get_subentry_flow(self):
        session = fake_session([FakeResponse(200, json_body={"step_id": "user"})])
        adapter = _adapter_with(session)
        adapter.execute("home_assistant.get_subentry_flow", {"flow_id": "f3"}, CREDS)
        assert session.request.call_args.args == (
            "GET",
            f"{API_BASE}/config/config_entries/subentries/flow/f3",
        )

    def test_submit_subentry_flow_step(self):
        session = fake_session(
            [FakeResponse(200, json_body={"type": "create_entry", "title": "Chat"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "home_assistant.submit_subentry_flow_step",
            {"flow_id": "f3", "user_input": {"name": "Chat"}},
            CREDS,
        )
        call = session.request.call_args
        assert call.args == (
            "POST",
            f"{API_BASE}/config/config_entries/subentries/flow/f3",
        )
        assert call.kwargs["json"] == {"name": "Chat"}
        assert result["type"] == "create_entry"

    def test_abort_subentry_flow_rejects_path_traversal(self):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "home_assistant.abort_subentry_flow", {"flow_id": "../x"}, CREDS
            )
        assert exc.value.code == BAD_REQUEST
        assert session.request.call_count == 0

    def test_abort_subentry_flow(self):
        session = fake_session([FakeResponse(200, json_body={"message": "ok"})])
        adapter = _adapter_with(session)
        adapter.execute("home_assistant.abort_subentry_flow", {"flow_id": "f3"}, CREDS)
        assert session.request.call_args.args == (
            "DELETE",
            f"{API_BASE}/config/config_entries/subentries/flow/f3",
        )

    def test_start_repair_flow(self):
        session = fake_session(
            [FakeResponse(200, json_body={"flow_id": "r1", "type": "form"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "home_assistant.start_repair_flow",
            {"handler": "homeassistant", "issue_id": "deprecated_yaml"},
            CREDS,
        )
        call = session.request.call_args
        assert call.args == ("POST", f"{API_BASE}/repairs/issues/fix")
        assert call.kwargs["json"] == {
            "handler": "homeassistant",
            "issue_id": "deprecated_yaml",
        }
        assert result["flow_id"] == "r1"

    def test_start_repair_flow_requires_issue_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "home_assistant.start_repair_flow", {"handler": "hue"}, CREDS
            )
        assert "issue_id" in str(exc.value)

    def test_get_submit_abort_repair_flow(self):
        session = fake_session(
            [
                FakeResponse(200, json_body={"step_id": "confirm"}),
                FakeResponse(200, json_body={"type": "create_entry"}),
                FakeResponse(200, json_body={"message": "ok"}),
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute("home_assistant.get_repair_flow", {"flow_id": "r1"}, CREDS)
        result = adapter.execute(
            "home_assistant.submit_repair_flow_step",
            {"flow_id": "r1", "user_input": {}},
            CREDS,
        )
        adapter.execute("home_assistant.abort_repair_flow", {"flow_id": "r1"}, CREDS)
        calls = session.request.call_args_list
        url = f"{API_BASE}/repairs/issues/fix/r1"
        assert [c.args for c in calls] == [
            ("GET", url),
            ("POST", url),
            ("DELETE", url),
        ]
        assert calls[1].kwargs["json"] == {}
        assert result["type"] == "create_entry"


# ---- Automation / script / scene config editor -----------------------------


class TestConfigEditor:
    @pytest.mark.parametrize(
        "kind,id_name",
        [
            ("automation", "automation_id"),
            ("script", "script_id"),
            ("scene", "scene_id"),
        ],
    )
    def test_get_config(self, kind, id_name):
        session = fake_session([FakeResponse(200, json_body={"alias": "X"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            f"home_assistant.get_{kind}_config", {id_name: "abc"}, CREDS
        )
        assert session.request.call_args.args == (
            "GET",
            f"{API_BASE}/config/{kind}/config/abc",
        )
        assert result == {id_name: "abc", "config": {"alias": "X"}}

    def test_save_automation_config(self):
        session = fake_session([FakeResponse(200, json_body={"result": "ok"})])
        adapter = _adapter_with(session)
        config = {"alias": "Lights", "triggers": [], "actions": []}
        result = adapter.execute(
            "home_assistant.save_automation_config",
            {"automation_id": "170", "config": config},
            CREDS,
        )
        call = session.request.call_args
        assert call.args == ("POST", f"{API_BASE}/config/automation/config/170")
        assert call.kwargs["json"] == config
        assert result == {"result": "ok"}

    def test_save_rejects_non_object_config(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "home_assistant.save_script_config",
                {"script_id": "bedtime", "config": "x"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST

    def test_delete_scene_config(self):
        session = fake_session([FakeResponse(200, json_body={"result": "ok"})])
        adapter = _adapter_with(session)
        adapter.execute("home_assistant.delete_scene_config", {"scene_id": "s1"}, CREDS)
        assert session.request.call_args.args == (
            "DELETE",
            f"{API_BASE}/config/scene/config/s1",
        )

    def test_config_id_is_escaped(self):
        session = fake_session([FakeResponse(200, json_body={})])
        adapter = _adapter_with(session)
        adapter.execute(
            "home_assistant.get_automation_config", {"automation_id": "a?b#c"}, CREDS
        )
        assert session.request.call_args.args[1] == (
            f"{API_BASE}/config/automation/config/a%3Fb%23c"
        )

    def test_config_id_rejects_traversal(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "home_assistant.delete_automation_config",
                {"automation_id": "../../states"},
                CREDS,
            )
        assert exc.value.code == BAD_REQUEST


class TestCapabilityDeclarations:
    def test_save_config_id_has_no_resolver(self):
        from capabilities import CAPABILITIES

        by_id = {cap["capability_id"]: cap for cap in CAPABILITIES}
        for kind, id_name in (("automation", "automation_id"), ("scene", "scene_id")):
            props = by_id[f"home_assistant.save_{kind}_config"]["parameter_schema"]
            assert "x-enum-from" not in props["properties"][id_name]
            get_props = by_id[f"home_assistant.get_{kind}_config"]["parameter_schema"]
            assert "x-enum-from" in get_props["properties"][id_name]

    def test_every_capability_has_a_handler(self):
        from capabilities import CAPABILITIES

        adapter = _adapter_with(fake_session([]))
        for cap in CAPABILITIES:
            try:
                adapter.execute(cap["capability_id"], {}, {})
            except ExecutionError as exc:
                assert "unknown capability" not in exc.message
