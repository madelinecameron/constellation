"""Tests for the Octopus Energy effect and scope annotations."""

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
    assert [r["name"] for r in SCOPE_ROLES] == ["account"]


def test_account_number_is_always_scoped():
    for cap in CAPABILITIES:
        props = cap["parameter_schema"].get("properties", {})
        if "account_number" in props:
            assert props["account_number"].get("x-scope") == "account", cap["capability_id"]


def test_meter_and_device_ids_are_not_scopes():
    assert _scopes("octopus.get_electricity_consumption") == {"account_number": "account"}
    assert _scopes("octopus.list_planned_dispatches") == {"account_number": "account"}


def test_public_tariff_data_is_unscoped():
    for cap_id in (
        "octopus.list_products",
        "octopus.get_electricity_standard_unit_rates",
        "octopus.get_rate_limit_info",
    ):
        assert BY_ID[cap_id].get("unscoped") is True, cap_id


def test_list_accounts_is_not_unscoped():
    assert not BY_ID["octopus.list_accounts"].get("unscoped")
    assert _scopes("octopus.list_accounts") == {}


def test_money_movement_is_destructive():
    for cap_id in ("octopus.create_refund_request", "octopus.redeem_loyalty_points"):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id


def test_settings_changes_are_write():
    for cap_id in ("octopus.update_billing_email", "octopus.set_flex_device_preferences"):
        assert BY_ID[cap_id]["effect"] == "write", cap_id


def test_servicer_accepts_annotations_and_roles():
    ConnectorServicer(object(), CAPABILITIES, scope_roles=SCOPE_ROLES)
