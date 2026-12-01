"""Tests for the Revolut effect and scope annotations."""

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
    assert not SCOPE_ROLES[0]["case_insensitive"]


def test_source_account_is_scoped():
    assert _scopes("revolut.create_payment") == {"account_id": "account"}
    assert _scopes("revolut.list_transactions") == {"account_id": "account"}


def test_transfer_between_own_accounts_scopes_both_sides():
    assert _scopes("revolut.create_transfer") == {
        "source_account_id": "account",
        "target_account_id": "account",
    }
    assert _scopes("revolut.exchange_currency") == {
        "from_account_id": "account",
        "to_account_id": "account",
    }


def test_counterparty_account_is_a_target_not_a_scope():
    assert "receiver_account_id" not in _scopes("revolut.create_payment")
    assert "counterparty_id" not in _scopes("revolut.create_payment")


def test_reference_catalogs_are_unscoped():
    for cap_id in (
        "revolut.get_exchange_rate",
        "revolut.list_counterparty_countries",
        "revolut.get_counterparty_fields",
        "revolut.list_transfer_reasons",
        "revolut.list_exchange_reasons",
    ):
        assert BY_ID[cap_id].get("unscoped") is True, cap_id
    assert not BY_ID["revolut.list_accounts"].get("unscoped")
    assert not BY_ID["revolut.list_counterparties"].get("unscoped")


def test_money_movement_is_destructive():
    for cap_id in (
        "revolut.create_payment",
        "revolut.create_transfer",
        "revolut.exchange_currency",
        "revolut.create_payout_link",
        "revolut.terminate_card",
        "revolut.update_card_contacts",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id


def test_reversible_card_and_draft_changes_are_write():
    for cap_id in (
        "revolut.freeze_card",
        "revolut.unfreeze_card",
        "revolut.create_payment_draft",
        "revolut.suspend_team_member",
    ):
        assert BY_ID[cap_id]["effect"] == "write", cap_id


def test_servicer_accepts_annotations_and_roles():
    ConnectorServicer(object(), CAPABILITIES, scope_roles=SCOPE_ROLES)
