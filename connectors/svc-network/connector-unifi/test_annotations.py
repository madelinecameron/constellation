"""Tests for the UniFi effect and scope annotations."""

from annotations import ANNOTATIONS, SCOPE_ROLES
from capabilities import CAPABILITIES
from constellation_connector.servicer import ConnectorServicer
from operations import OPS

BY_ID = {cap["capability_id"]: cap for cap in CAPABILITIES}


def _scopes(cap_id):
    props = BY_ID[cap_id]["parameter_schema"].get("properties", {})
    return {name: p["x-scope"] for name, p in props.items() if "x-scope" in p}


def test_every_capability_is_annotated_and_routed():
    assert set(ANNOTATIONS) == set(BY_ID) == set(OPS)
    for cap in CAPABILITIES:
        assert cap["effect"] in ("read", "write", "destructive"), cap["capability_id"]


def test_names_agree_with_effects():
    for cap_id, cap in BY_ID.items():
        name = cap_id.split(".", 1)[1]
        if name.startswith(("list_", "get_")):
            assert cap["effect"] == "read", cap_id
        if name.startswith(("delete_", "remove_")):
            assert cap["effect"] == "destructive", cap_id


def test_proxied_calls_are_scoped_to_the_console():
    for cap_id, op in OPS.items():
        if op.app in ("net", "pro"):
            assert _scopes(cap_id).get("console_id") == "console", cap_id
            assert "console_id" in BY_ID[cap_id]["parameter_schema"]["required"]


def test_site_id_is_scoped_to_the_site():
    assert _scopes("unifi.list_devices") == {"console_id": "console", "site_id": "site"}
    assert _scopes("unifi.get_host") == {"host_id": "console"}


def test_fleet_listings_are_not_unscoped():
    for cap_id in ("unifi.list_hosts", "unifi.list_fleet_devices"):
        assert _scopes(cap_id) == {}
        assert not BY_ID[cap_id].get("unscoped"), cap_id


def test_targets_are_not_scopes():
    assert "client_id" not in _scopes("unifi.authorize_guest_access")
    assert "user_id" not in _scopes("unifi.get_protect_user")


def test_irreversible_actions_are_destructive():
    for cap_id in (
        "unifi.remove_device",
        "unifi.delete_vouchers",
        "unifi.delete_rtsps_streams",
        "unifi.disable_camera_mic_permanently",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id


def test_reversible_actions_are_write():
    for cap_id in (
        "unifi.restart_device",
        "unifi.power_cycle_port",
        "unifi.unauthorize_guest_access",
        "unifi.disarm_alarm",
        "unifi.update_firewall_policy",
    ):
        assert BY_ID[cap_id]["effect"] == "write", cap_id


def test_no_capability_names_a_url():
    import json

    assert "://" not in json.dumps(CAPABILITIES)


def test_servicer_accepts_annotations_and_roles():
    ConnectorServicer(object(), CAPABILITIES, scope_roles=SCOPE_ROLES)
