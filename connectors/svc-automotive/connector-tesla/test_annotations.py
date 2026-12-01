"""Tests for the Tesla effect and scope annotations."""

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


def test_scope_roles():
    assert [r["name"] for r in SCOPE_ROLES] == ["vehicle", "energy_site"]


def test_vehicle_and_site_params_are_scoped():
    for cap in CAPABILITIES:
        props = cap["parameter_schema"].get("properties", {})
        if "vehicle_tag" in props:
            assert props["vehicle_tag"].get("x-scope") == "vehicle", cap[
                "capability_id"
            ]
        if "site_id" in props:
            assert props["site_id"].get("x-scope") == "energy_site", cap[
                "capability_id"
            ]
    assert _scopes("tesla.list_charging_history") == {"vin": "vehicle"}


def test_driver_to_remove_is_not_scoped():
    assert _scopes("tesla.remove_driver") == {"vehicle_tag": "vehicle"}
    assert _scopes("tesla.revoke_invitation") == {"vehicle_tag": "vehicle"}


def test_own_profile_is_unscoped_and_vehicle_lists_are_not():
    assert BY_ID["tesla.get_user_profile"].get("unscoped") is True
    assert not BY_ID["tesla.list_vehicles"].get("unscoped")
    assert not BY_ID["tesla.get_fleet_status"].get("unscoped")


def test_physical_access_and_pin_clears_are_destructive():
    for cap_id in (
        "tesla.unlock",
        "tesla.remote_start_drive",
        "tesla.create_invitation",
        "tesla.trigger_homelink",
        "tesla.window_control",
        "tesla.erase_user_data",
        "tesla.clear_pin_to_drive_admin",
        "tesla.send_signed_command",
        "tesla.schedule_software_update",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id


def test_comfort_and_charging_commands_are_write():
    for cap_id in (
        "tesla.lock",
        "tesla.charge_stop",
        "tesla.climate_stop",
        "tesla.set_charge_limit",
        "tesla.honk_horn",
        "tesla.set_valet_mode",
        "tesla.set_backup_reserve",
    ):
        assert BY_ID[cap_id]["effect"] == "write", cap_id
    assert BY_ID["tesla.energy_live_status"]["effect"] == "read"


def test_servicer_accepts_annotations_and_roles():
    ConnectorServicer(object(), CAPABILITIES, scope_roles=SCOPE_ROLES)
