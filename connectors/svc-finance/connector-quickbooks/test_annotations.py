"""Tests for the QuickBooks Online effect and scope annotations."""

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
    assert [r["name"] for r in SCOPE_ROLES] == ["company"]


def test_realm_id_is_scoped_everywhere():
    for cap in CAPABILITIES:
        props = cap["parameter_schema"].get("properties", {})
        if "realm_id" in props:
            assert props["realm_id"].get("x-scope") == "company", cap["capability_id"]


def test_ledger_account_and_customer_are_targets_not_scopes():
    assert _scopes("quickbooks.get_account") == {"realm_id": "company"}
    assert _scopes("quickbooks.create_invoice") == {"realm_id": "company"}


def test_user_info_is_unscoped_and_query_is_not():
    assert BY_ID["quickbooks.get_user_info"].get("unscoped") is True
    assert not BY_ID["quickbooks.run_query"].get("unscoped")
    assert _scopes("quickbooks.run_query") == {"realm_id": "company"}


def test_card_payments_deletes_and_voids_are_destructive():
    for cap_id in (
        "quickbooks.create_charge",
        "quickbooks.capture_charge",
        "quickbooks.refund_charge",
        "quickbooks.void_charge",
        "quickbooks.create_echeck",
        "quickbooks.refund_echeck",
        "quickbooks.delete_invoice",
        "quickbooks.void_invoice",
        "quickbooks.delete_customer_card",
        "quickbooks.delete_recurring_transaction",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id


def test_bookkeeping_entries_and_sends_are_write():
    for cap_id in (
        "quickbooks.create_payment",
        "quickbooks.create_transfer",
        "quickbooks.update_invoice",
        "quickbooks.send_invoice",
        "quickbooks.update_preferences",
        "quickbooks.create_customer_card",
    ):
        assert BY_ID[cap_id]["effect"] == "write", cap_id


def test_servicer_accepts_annotations_and_roles():
    ConnectorServicer(object(), CAPABILITIES, scope_roles=SCOPE_ROLES)
