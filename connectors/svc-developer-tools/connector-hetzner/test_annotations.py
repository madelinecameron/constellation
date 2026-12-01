"""Tests for the Hetzner effect and scope annotations."""

from annotations import ANNOTATIONS, SCOPE_ROLES
from capabilities import CAPABILITIES
from constellation_connector.servicer import ConnectorServicer

BY_ID = {cap["capability_id"]: cap for cap in CAPABILITIES}


def _scopes(cap_id):
    props = BY_ID[cap_id]["parameter_schema"].get("properties", {})
    return {name: p["x-scope"] for name, p in props.items() if "x-scope" in p}


def test_every_capability_is_annotated():
    assert set(ANNOTATIONS) == set(BY_ID)
    for cap in CAPABILITIES:
        assert cap["effect"] in ("read", "write", "destructive"), cap["capability_id"]


def test_legacy_destructive_stays_destructive():
    for cap in CAPABILITIES:
        if cap.get("destructive") is True:
            assert cap["effect"] == "destructive", cap["capability_id"]


def test_servicer_accepts_annotations_and_roles():
    ConnectorServicer(object(), CAPABILITIES, scope_roles=SCOPE_ROLES)


def test_no_scope_roles():
    assert SCOPE_ROLES == []
    for cap_id in BY_ID:
        assert _scopes(cap_id) == {}, cap_id


def test_catalog_tools_are_unscoped():
    for cap_id in (
        "hetzner.list_locations",
        "hetzner.list_server_types",
        "hetzner.get_pricing",
    ):
        assert BY_ID[cap_id].get("unscoped") is True, cap_id
    assert not BY_ID["hetzner.list_servers"].get("unscoped")


def test_data_loss_is_destructive():
    for cap_id in (
        "hetzner.delete_server",
        "hetzner.rebuild_server",
        "hetzner.power_off_server",
        "hetzner.disable_server_backup",
        "hetzner.import_zone_file",
        "hetzner.set_firewall_rules",
        "hetzner.rollback_storage_box_snapshot",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id


def test_reversible_changes_are_write():
    for cap_id in (
        "hetzner.create_server",
        "hetzner.attach_volume",
        "hetzner.reboot_server",
    ):
        assert BY_ID[cap_id]["effect"] == "write", cap_id
    assert BY_ID["hetzner.export_zone_file"]["effect"] == "read"
