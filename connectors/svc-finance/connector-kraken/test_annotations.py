"""Tests for the Kraken effect annotations."""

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


def test_no_scope_roles_or_scoped_params():
    assert SCOPE_ROLES == []
    for cap in CAPABILITIES:
        for prop in cap["parameter_schema"].get("properties", {}).values():
            assert "x-scope" not in prop, cap["capability_id"]


def test_public_market_data_is_unscoped():
    for cap_id in (
        "kraken.get_ticker",
        "kraken.get_orderbook",
        "kraken.get_asset_pairs",
        "kraken.get_server_time",
    ):
        assert BY_ID[cap_id].get("unscoped") is True, cap_id


def test_account_data_is_not_unscoped():
    for cap_id in (
        "kraken.get_account_balance",
        "kraken.get_trade_history",
        "kraken.list_withdrawals",
    ):
        assert not BY_ID[cap_id].get("unscoped"), cap_id


def test_money_movement_is_destructive():
    for cap_id in (
        "kraken.place_order",
        "kraken.add_order_batch",
        "kraken.edit_order",
        "kraken.withdraw",
        "kraken.account_transfer",
        "kraken.allocate_earn_funds",
        "kraken.cancel_all_orders",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id


def test_address_book_changes_are_write():
    for cap_id in (
        "kraken.create_withdrawal_address",
        "kraken.update_withdrawal_address",
        "kraken.claim_deposit_address",
    ):
        assert BY_ID[cap_id]["effect"] == "write", cap_id
    assert BY_ID["kraken.delete_withdrawal_address"]["effect"] == "destructive"


def test_servicer_accepts_annotations_and_roles():
    ConnectorServicer(object(), CAPABILITIES, scope_roles=SCOPE_ROLES)
