"""Tests for the Philips Hue effect annotations."""

from annotations import ANNOTATIONS, SCOPE_ROLES
from capabilities import CAPABILITIES
from constellation_connector.servicer import ConnectorServicer

BY_ID = {cap["capability_id"]: cap for cap in CAPABILITIES}


def test_every_capability_is_annotated():
    assert set(ANNOTATIONS) == set(BY_ID)
    for cap in CAPABILITIES:
        assert cap["effect"] in ("read", "write", "destructive"), cap["capability_id"]


def test_no_legacy_destructive_flag_remains():
    assert not any(cap.get("destructive") for cap in CAPABILITIES)


def test_one_bridge_has_no_scope_roles():
    assert SCOPE_ROLES == []
    for cap in CAPABILITIES:
        assert not cap.get("unscoped"), cap["capability_id"]
        for prop in cap["parameter_schema"].get("properties", {}).values():
            assert "x-scope" not in prop, cap["capability_id"]


def test_light_control_is_write():
    for cap_id in (
        "hue.set_light_state",
        "hue.set_group_state",
        "hue.activate_scene",
        "hue.update_motion_sensor",
        "hue.set_zigbee_channel",
    ):
        assert BY_ID[cap_id]["effect"] == "write", cap_id


def test_deletes_resets_and_firmware_installs_are_destructive():
    for cap_id in (
        "hue.delete_scene",
        "hue.delete_device",
        "hue.reset_homekit",
        "hue.reset_matter",
        "hue.delete_matter_fabric",
        "hue.install_software_update",
        "hue.update_service_group",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id


def test_servicer_accepts_annotations_and_roles():
    ConnectorServicer(object(), CAPABILITIES, scope_roles=SCOPE_ROLES)
