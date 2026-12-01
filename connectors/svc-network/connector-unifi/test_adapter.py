"""Tests for the UniFi adapter."""

import pytest
from constellation_connector import (
    BAD_REQUEST,
    INVALID_TOKEN,
    NOT_FOUND,
    ExecutionError,
    HTTPClient,
)
from constellation_connector.testing import FakeResponse, fake_session

from adapter import API_BASE, UnifiAdapter
from capabilities import CAPABILITIES

CREDS = {"access_token": "key-TEST"}
CONSOLE = "942A6F:123"
SITE = "88f7af54-98f8-306a-a1c7-c9349722b1f6"
PROXY = f"{API_BASE}/v1/connector/consoles/942A6F%3A123/proxy"


def _adapter(*responses):
    session = fake_session(list(responses))
    adapter = UnifiAdapter()
    adapter._http_factory = lambda: HTTPClient(
        base_url=API_BASE, session=session, backoff_base=0, backoff_max=0
    )
    return adapter, session


def _sent(session):
    call = session.request.call_args
    return call.args[0], call.args[1], call.kwargs


def test_site_manager_call_sends_api_key_header():
    adapter, session = _adapter(FakeResponse(200, json_body={"data": []}))
    adapter.execute("unifi.list_hosts", {"pageSize": "10"}, CREDS)
    method, url, kwargs = _sent(session)
    assert (method, url) == ("GET", f"{API_BASE}/v1/hosts")
    assert kwargs["headers"]["X-API-KEY"] == "key-TEST"
    assert kwargs["params"] == {"pageSize": "10"}
    assert "json" not in kwargs


def test_api_key_field_is_accepted():
    adapter, session = _adapter(FakeResponse(200, json_body={"data": []}))
    adapter.execute("unifi.list_hosts", {}, {"api_key": "other"})
    assert _sent(session)[2]["headers"]["X-API-KEY"] == "other"


def test_missing_key():
    adapter, _ = _adapter()
    with pytest.raises(ExecutionError) as exc:
        adapter.execute("unifi.list_hosts", {}, {})
    assert exc.value.code == BAD_REQUEST


def test_unknown_capability():
    adapter, _ = _adapter()
    with pytest.raises(ExecutionError) as exc:
        adapter.execute("unifi.nope", {}, CREDS)
    assert exc.value.code == BAD_REQUEST


def test_network_call_is_proxied_to_the_console():
    adapter, session = _adapter(FakeResponse(200, json_body={"data": []}))
    adapter.execute(
        "unifi.list_devices",
        {"console_id": CONSOLE, "site_id": SITE, "limit": 5, "filter": "name.eq('x')"},
        CREDS,
    )
    method, url, kwargs = _sent(session)
    assert method == "GET"
    assert url == f"{PROXY}/network/integration/v1/sites/{SITE}/devices"
    assert kwargs["params"] == {"limit": 5, "filter": "name.eq('x')"}


def test_protect_call_is_proxied_to_the_console():
    adapter, session = _adapter(FakeResponse(200, json_body=[{"id": "c1"}]))
    out = adapter.execute("unifi.list_cameras", {"console_id": CONSOLE}, CREDS)
    assert _sent(session)[1] == f"{PROXY}/protect/integration/v1/cameras"
    assert out == {"data": [{"id": "c1"}]}


def test_body_holds_the_remaining_params():
    adapter, session = _adapter(FakeResponse(200, json_body={"id": "z"}))
    adapter.execute(
        "unifi.create_firewall_zone",
        {"console_id": CONSOLE, "site_id": SITE, "name": "iot", "networkIds": ["n1"]},
        CREDS,
    )
    method, url, kwargs = _sent(session)
    assert method == "POST"
    assert url.endswith(f"/sites/{SITE}/firewall/zones")
    assert kwargs["json"] == {"name": "iot", "networkIds": ["n1"]}


def test_fixed_action_is_merged_into_the_body():
    adapter, session = _adapter(FakeResponse(200, json_body={"action": "RESTART"}))
    adapter.execute(
        "unifi.restart_device",
        {"console_id": CONSOLE, "site_id": SITE, "device_id": "d1"},
        CREDS,
    )
    method, url, kwargs = _sent(session)
    assert url.endswith(f"/sites/{SITE}/devices/d1/actions")
    assert kwargs["json"] == {"action": "RESTART"}


def test_port_power_cycle():
    adapter, session = _adapter(FakeResponse(200, json_body={}))
    adapter.execute(
        "unifi.power_cycle_port",
        {"console_id": CONSOLE, "site_id": SITE, "device_id": "d1", "port_idx": 4},
        CREDS,
    )
    _, url, kwargs = _sent(session)
    assert url.endswith("/devices/d1/interfaces/ports/4/actions")
    assert kwargs["json"] == {"action": "POWER_CYCLE"}


def test_list_query_uses_bracketed_wire_name():
    adapter, session = _adapter(FakeResponse(200, json_body={"data": []}))
    adapter.execute("unifi.list_fleet_devices", {"hostIds": ["a", "b"]}, CREDS)
    assert _sent(session)[2]["params"] == {"hostIds[]": ["a", "b"]}


def test_boolean_query_is_lowercase():
    adapter, session = _adapter(FakeResponse(204, text=""))
    out = adapter.execute(
        "unifi.delete_network",
        {"console_id": CONSOLE, "site_id": SITE, "network_id": "n1", "force": True},
        CREDS,
    )
    assert _sent(session)[2]["params"] == {"force": "true"}
    assert out == {"ok": True}


def test_snapshot_is_base64():
    adapter, session = _adapter(
        FakeResponse(
            200, content=b"\xff\xd8jpeg", headers={"Content-Type": "image/jpeg"}
        )
    )
    out = adapter.execute(
        "unifi.get_camera_snapshot", {"console_id": CONSOLE, "camera_id": "c1"}, CREDS
    )
    assert out == {"content_type": "image/jpeg", "data_base64": "/9hqcGVn"}
    assert _sent(session)[2]["headers"]["Accept"] == "image/jpeg"


def test_path_traversal_is_refused():
    adapter, _ = _adapter()
    with pytest.raises(ExecutionError) as exc:
        adapter.execute(
            "unifi.get_device",
            {"console_id": CONSOLE, "site_id": "..", "device_id": "d1"},
            CREDS,
        )
    assert exc.value.code == BAD_REQUEST


def test_slash_in_id_is_escaped():
    adapter, session = _adapter(FakeResponse(200, json_body={}))
    adapter.execute(
        "unifi.get_camera", {"console_id": CONSOLE, "camera_id": "a/../b"}, CREDS
    )
    assert _sent(session)[1].endswith("/v1/cameras/a%2F..%2Fb")


def test_missing_console_id():
    adapter, _ = _adapter()
    with pytest.raises(ExecutionError) as exc:
        adapter.execute("unifi.list_cameras", {}, CREDS)
    assert exc.value.code == BAD_REQUEST


def test_unexpected_param_on_bodyless_call():
    adapter, _ = _adapter()
    with pytest.raises(ExecutionError) as exc:
        adapter.execute("unifi.list_hosts", {"bogus": 1}, CREDS)
    assert exc.value.code == BAD_REQUEST


@pytest.mark.parametrize("status,code", [(401, INVALID_TOKEN), (404, NOT_FOUND)])
def test_errors_map(status, code):
    adapter, _ = _adapter(FakeResponse(status, json_body={"message": "x"}))
    with pytest.raises(ExecutionError) as exc:
        adapter.execute("unifi.list_hosts", {}, CREDS)
    assert exc.value.code == code


def test_verify_probes_list_hosts():
    adapter, session = _adapter(FakeResponse(200, json_body={"data": []}))
    result = adapter.verify(CREDS)
    assert result["verified"] is True
    assert result["verified_capability_id"] == "unifi.list_hosts"
    assert _sent(session)[2]["params"] == {"pageSize": "1"}


def test_verify_reports_bad_key():
    adapter, _ = _adapter(FakeResponse(401, json_body={"message": "bad key"}))
    result = adapter.verify(CREDS)
    assert result["verified"] is False
    assert result["error_code"] == INVALID_TOKEN


def test_every_capability_routes_with_its_required_params():
    for cap in CAPABILITIES:
        schema = cap["parameter_schema"]
        params = {}
        for name in schema.get("required", []):
            kind = schema["properties"][name].get("type")
            params[name] = 1 if kind == "integer" else "x"
        adapter, session = _adapter(FakeResponse(200, json_body={}))
        adapter.execute(cap["capability_id"], params, CREDS)
        assert session.request.call_count == 1, cap["capability_id"]
