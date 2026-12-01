"""Tests for the FreshBooks effect and scope annotations."""

from annotations import ANNOTATIONS, SCOPE_ROLES
from capabilities import CAPABILITIES
from constellation_connector.servicer import ConnectorServicer

BY_ID = {cap["capability_id"]: cap for cap in CAPABILITIES}

LOCATION_ROLES = {
    "account_id": "account",
    "business_id": "business",
    "business_uuid": "business_uuid",
}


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


def test_scope_roles():
    assert [r["name"] for r in SCOPE_ROLES] == ["account", "business", "business_uuid"]


def test_location_params_are_scoped_everywhere():
    for cap in CAPABILITIES:
        props = cap["parameter_schema"].get("properties", {})
        for param, role in LOCATION_ROLES.items():
            if param in props:
                assert props[param].get("x-scope") == role, cap["capability_id"]


def test_records_inside_a_business_are_not_scopes():
    assert _scopes("freshbooks.get_client") == {"account_id": "account"}
    assert _scopes("freshbooks.update_project") == {"business_id": "business"}
    assert _scopes("freshbooks.get_ledger_account") == {
        "business_uuid": "business_uuid"
    }


def test_get_me_is_the_only_unscoped_tool():
    assert [c for c in BY_ID if BY_ID[c].get("unscoped")] == ["freshbooks.get_me"]


def test_recording_and_sending_are_write():
    for cap_id in (
        "freshbooks.create_payment",
        "freshbooks.create_bill_payment",
        "freshbooks.send_invoice",
        "freshbooks.update_expense",
    ):
        assert BY_ID[cap_id]["effect"] == "write", cap_id


def test_deletes_and_line_replacement_are_destructive():
    for cap_id in (
        "freshbooks.delete_invoice",
        "freshbooks.delete_gateway",
        "freshbooks.update_invoice",
        "freshbooks.update_client",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id
