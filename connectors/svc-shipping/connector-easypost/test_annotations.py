"""Tests for the EasyPost effect and scope annotations."""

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


def test_no_scope_roles_or_scopes():
    assert SCOPE_ROLES == []
    for cap_id in BY_ID:
        assert _scopes(cap_id) == {}, cap_id


def test_child_user_id_is_not_a_scope():
    assert _scopes("easypost.update_user") == {}
    assert not BY_ID["easypost.update_user"].get("unscoped")


def test_carrier_catalogs_are_unscoped():
    for cap_id in ("easypost.list_carrier_types", "easypost.get_carrier_metadata"):
        assert BY_ID[cap_id].get("unscoped") is True
    assert not BY_ID["easypost.list_shipments"].get("unscoped")


def test_money_movement_and_deletes_are_destructive():
    for cap_id in (
        "easypost.buy_shipment",
        "easypost.refund_shipment",
        "easypost.refund_insurance",
        "easypost.create_refund",
        "easypost.fund_wallet",
        "easypost.cancel_pickup",
        "easypost.delete_api_key",
        "easypost.submit_usps_claim_evidence",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id


def test_reversible_changes_are_write():
    for cap_id in (
        "easypost.update_webhook",
        "easypost.disable_api_key",
        "easypost.create_claim",
        "easypost.create_shipment",
    ):
        assert BY_ID[cap_id]["effect"] == "write", cap_id
        assert BY_ID[cap_id].get("destructive") is not True, cap_id


def test_servicer_accepts_annotations_and_roles():
    ConnectorServicer(object(), CAPABILITIES, scope_roles=SCOPE_ROLES)
