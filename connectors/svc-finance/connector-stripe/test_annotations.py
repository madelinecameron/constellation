"""Tests for the Stripe effect and scope annotations."""

from annotations import ANNOTATIONS, SCOPE_ROLES
from capabilities import CAPABILITIES
from constellation_connector.servicer import ConnectorServicer

BY_ID = {cap["capability_id"]: cap for cap in CAPABILITIES}


def test_every_capability_is_annotated():
    assert set(ANNOTATIONS) == set(BY_ID)
    for cap in CAPABILITIES:
        assert cap["effect"] in ("read", "write", "destructive"), cap["capability_id"]


def test_legacy_destructive_stays_destructive():
    for cap in CAPABILITIES:
        if cap.get("destructive") is True:
            assert cap["effect"] == "destructive", cap["capability_id"]


def test_one_account_per_key_so_no_scope_roles():
    assert SCOPE_ROLES == []
    for cap in CAPABILITIES:
        props = cap["parameter_schema"].get("properties", {})
        assert not any("x-scope" in p for p in props.values()), cap["capability_id"]


def test_static_catalogs_are_unscoped():
    for cap_id in (
        "stripe.verify_webhook",
        "stripe.list_country_specs",
        "stripe.list_tax_codes",
    ):
        assert BY_ID[cap_id].get("unscoped") is True, cap_id


def test_search_is_not_unscoped():
    assert not BY_ID["stripe.search_customers"].get("unscoped")


def test_money_movement_is_destructive():
    for cap_id in (
        "stripe.create_refund",
        "stripe.create_payout",
        "stripe.create_transfer",
        "stripe.capture_payment_intent",
        "stripe.confirm_payment_intent",
        "stripe.pay_invoice",
        "stripe.create_topup",
        "stripe.refund_terminal_payment",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id


def test_irreversible_state_changes_are_destructive():
    for cap_id in (
        "stripe.cancel_subscription",
        "stripe.void_invoice",
        "stripe.finalize_invoice",
        "stripe.close_dispute",
        "stripe.delete_customer",
        "stripe.redact_identity_verification_session",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id


def test_subscription_changes_that_can_charge_are_destructive():
    for cap_id in (
        "stripe.create_subscription",
        "stripe.update_subscription",
        "stripe.create_subscription_item",
        "stripe.update_subscription_item",
        "stripe.resume_subscription",
        "stripe.update_subscription_schedule",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id


def test_payout_destination_changes_are_destructive():
    for cap_id in (
        "stripe.create_external_account",
        "stripe.update_external_account",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id


def test_reversible_changes_are_write():
    for cap_id in (
        "stripe.create_customer",
        "stripe.pause_subscription",
        "stripe.send_invoice",
        "stripe.report_payment",
    ):
        assert BY_ID[cap_id]["effect"] == "write", cap_id


def test_previews_are_read():
    for cap_id in (
        "stripe.create_invoice_preview",
        "stripe.preview_credit_note",
        "stripe.create_tax_calculation",
    ):
        assert BY_ID[cap_id]["effect"] == "read", cap_id


def test_servicer_accepts_annotations_and_roles():
    ConnectorServicer(object(), CAPABILITIES, scope_roles=SCOPE_ROLES)
