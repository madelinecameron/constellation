"""Tests for the PayPal effect and scope annotations."""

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


def test_servicer_accepts_annotations_and_roles():
    ConnectorServicer(object(), CAPABILITIES, scope_roles=SCOPE_ROLES)


def test_scope_roles():
    assert [r["name"] for r in SCOPE_ROLES] == ["environment"]
    assert SCOPE_ROLES[0]["case_insensitive"] is True


def test_every_tool_scopes_environment():
    for cap_id in BY_ID:
        assert _scopes(cap_id) == {"environment": "environment"}, cap_id
        assert not BY_ID[cap_id].get("unscoped"), cap_id


def test_payout_recipients_and_invoice_recipients_are_not_scopes():
    assert _scopes("paypal.create_payout") == {"environment": "environment"}
    assert _scopes("paypal.search_invoices") == {"environment": "environment"}


def test_money_movement_is_destructive():
    for cap_id in (
        "paypal.capture_order",
        "paypal.capture_authorization",
        "paypal.capture_subscription",
        "paypal.create_payout",
        "paypal.refund_capture",
        "paypal.accept_dispute_claim",
        "paypal.void_authorization",
        "paypal.cancel_subscription",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id


def test_drafts_sends_and_records_are_write():
    for cap_id in (
        "paypal.create_order",
        "paypal.authorize_order",
        "paypal.send_invoice",
        "paypal.record_invoice_payment",
        "paypal.suspend_subscription",
    ):
        assert BY_ID[cap_id]["effect"] == "write", cap_id
    assert BY_ID["paypal.verify_webhook_signature"]["effect"] == "read"
