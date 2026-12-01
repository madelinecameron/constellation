"""Tests for the Plaid effect annotations."""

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


def test_no_scope_roles_or_scoped_args():
    assert SCOPE_ROLES == []
    for cap_id in BY_ID:
        assert _scopes(cap_id) == {}, cap_id


def test_user_and_account_ids_are_not_scopes():
    assert "user_id" not in _scopes("plaid.user_remove")
    assert "account_id" not in _scopes("plaid.transfer_create")


def test_institution_catalog_is_unscoped():
    for cap_id in ("plaid.get_institution_by_id", "plaid.list_institutions"):
        assert BY_ID[cap_id].get("unscoped") is True, cap_id


def test_search_and_item_data_are_not_unscoped():
    for cap_id in (
        "plaid.search_institutions",
        "plaid.issues_search",
        "plaid.get_accounts",
        "plaid.get_transactions",
    ):
        assert not BY_ID[cap_id].get("unscoped"), cap_id


def test_money_movement_and_removals_are_destructive():
    for cap_id in (
        "plaid.transfer_create",
        "plaid.transfer_refund_create",
        "plaid.transfer_ledger_withdraw",
        "plaid.transfer_recurring_create",
        "plaid.payment_initiation_create",
        "plaid.payment_initiation_consent_execute",
        "plaid.wallet_transaction_execute",
        "plaid.remove_item",
        "plaid.user_remove",
        "plaid.payment_initiation_consent_revoke",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id


def test_reversible_changes_are_write():
    for cap_id in (
        "plaid.update_item_webhook",
        "plaid.create_link_token",
        "plaid.transfer_authorization_create",
        "plaid.refresh_transactions",
        "plaid.sandbox_fire_webhook",
    ):
        assert BY_ID[cap_id]["effect"] == "write", cap_id


def test_computations_are_read():
    for cap_id in ("plaid.signal_evaluate", "plaid.enrich_transactions", "plaid.protect_compute"):
        assert BY_ID[cap_id]["effect"] == "read", cap_id


def test_servicer_accepts_annotations_and_roles():
    ConnectorServicer(object(), CAPABILITIES, scope_roles=SCOPE_ROLES)
