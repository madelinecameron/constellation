"""Tests for the Coinbase effect and scope annotations."""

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
    assert [r["name"] for r in SCOPE_ROLES] == ["account", "portfolio", "product"]
    assert not any(r["case_insensitive"] for r in SCOPE_ROLES)


def test_wallet_account_is_scoped():
    for cap_id in (
        "coinbase.send_money",
        "coinbase.withdraw_funds",
        "coinbase.list_transactions",
    ):
        assert _scopes(cap_id) == {"account_id": "account"}, cap_id
    assert _scopes("coinbase.get_account") == {"account_uuid": "account"}


def test_send_recipient_is_not_a_scope():
    assert "to" not in _scopes("coinbase.send_money")
    assert "payment_method" not in _scopes("coinbase.withdraw_funds")


def test_both_sides_of_a_move_are_scoped():
    assert _scopes("coinbase.commit_convert_trade") == {
        "from_account": "account",
        "to_account": "account",
    }
    assert _scopes("coinbase.move_portfolio_funds") == {
        "source_portfolio_uuid": "portfolio",
        "target_portfolio_uuid": "portfolio",
    }


def test_orders_are_scoped_by_product():
    assert _scopes("coinbase.create_order") == {"product_id": "product"}
    assert _scopes("coinbase.close_position") == {"product_id": "product"}


def test_list_orders_product_filter_is_not_a_scope():
    assert _scopes("coinbase.list_orders") == {}
    assert not BY_ID["coinbase.list_orders"].get("unscoped")


def test_public_market_data_is_unscoped():
    for cap_id in (
        "coinbase.get_product",
        "coinbase.get_product_candles",
        "coinbase.get_spot_price",
        "coinbase.list_crypto_currencies",
        "coinbase.get_server_time",
    ):
        assert BY_ID[cap_id].get("unscoped") is True, cap_id
        assert _scopes(cap_id) == {}, cap_id


def test_fee_summary_is_not_unscoped():
    assert not BY_ID["coinbase.get_transaction_summary"].get("unscoped")


def test_money_movement_is_destructive():
    for cap_id in (
        "coinbase.create_order",
        "coinbase.edit_order",
        "coinbase.cancel_orders",
        "coinbase.close_position",
        "coinbase.commit_convert_trade",
        "coinbase.move_portfolio_funds",
        "coinbase.schedule_futures_sweep",
        "coinbase.send_money",
        "coinbase.deposit_funds",
        "coinbase.withdraw_funds",
        "coinbase.delete_portfolio",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id


def test_quotes_and_previews():
    assert BY_ID["coinbase.create_convert_quote"]["effect"] == "write"
    assert BY_ID["coinbase.preview_order"]["effect"] == "read"


def test_servicer_accepts_annotations_and_roles():
    ConnectorServicer(object(), CAPABILITIES, scope_roles=SCOPE_ROLES)
