"""Tests for the SmartThings effect and scope annotations."""

from annotations import ANNOTATIONS, SCOPE_ROLES
from capabilities import CAPABILITIES
from clawband_connector.servicer import ConnectorServicer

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


def test_scope_roles():
    assert [r["name"] for r in SCOPE_ROLES] == ["location"]
    assert not SCOPE_ROLES[0]["case_insensitive"]


def test_location_id_is_scoped_everywhere():
    for cap in CAPABILITIES:
        props = cap["parameter_schema"].get("properties", {})
        if "location_id" in props:
            assert props["location_id"].get("x-scope") == "location", cap["capability_id"]


def test_rooms_and_modes_inside_a_location_are_not_scopes():
    assert _scopes("smartthings.delete_room") == {"location_id": "location"}
    assert _scopes("smartthings.set_current_mode") == {"location_id": "location"}


def test_device_ids_are_not_scopes():
    assert _scopes("smartthings.execute_device_command") == {}
    assert not BY_ID["smartthings.execute_device_command"].get("unscoped")


def test_catalogs_and_location_list_are_unscoped():
    unscoped = {cap_id for cap_id, cap in BY_ID.items() if cap.get("unscoped")}
    assert unscoped == {
        "smartthings.list_locations",
        "smartthings.list_capabilities",
        "smartthings.list_default_drivers",
    }


def test_actuation_and_deletes_are_destructive():
    for cap_id in (
        "smartthings.execute_device_command",
        "smartthings.execute_scene",
        "smartthings.execute_rule",
        "smartthings.set_current_mode",
        "smartthings.delete_location",
        "smartthings.uninstall_hub_driver",
        "smartthings.replace_smart_app_tags",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id


def test_reversible_changes_are_write():
    for cap_id in (
        "smartthings.create_room",
        "smartthings.update_device",
        "smartthings.enroll_hub",
        "smartthings.update_smart_app_tags",
    ):
        assert BY_ID[cap_id]["effect"] == "write", cap_id


def test_servicer_accepts_annotations_and_roles():
    ConnectorServicer(object(), CAPABILITIES, scope_roles=SCOPE_ROLES)
