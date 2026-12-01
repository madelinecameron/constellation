"""Tests for the Binance effect and scope annotations."""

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


def test_no_legacy_flags_remain():
    assert not [c["capability_id"] for c in CAPABILITIES if "destructive" in c]


def test_scope_roles():
    assert [r["name"] for r in SCOPE_ROLES] == ["sub_account"]
    assert all(r["case_insensitive"] for r in SCOPE_ROLES)


def test_environment_is_not_a_scope():
    # environment is optional and falls back to the credential's endpoint.
    for cap in CAPABILITIES:
        props = cap["parameter_schema"].get("properties", {})
        if "environment" in props:
            assert "x-scope" not in props["environment"], cap["capability_id"]


def test_sub_account_transfers_scope_both_sides():
    assert _scopes("binance.sub_account_universal_transfer") == {
        "from_email": "sub_account",
        "to_email": "sub_account",
    }
    assert _scopes("binance.get_sub_account_assets") == {"email": "sub_account"}


def test_symbol_and_address_are_not_scopes():
    assert _scopes("binance.create_order") == {}
    assert _scopes("binance.withdraw") == {}


def test_public_catalogs_are_unscoped():
    assert BY_ID["binance.get_system_status"].get("unscoped") is True
    assert BY_ID["binance.list_travel_rule_countries"].get("unscoped") is True
    assert not BY_ID["binance.get_ticker"].get("unscoped")
    assert not BY_ID["binance.get_deposit_history"].get("unscoped")


def test_money_movement_is_destructive():
    for cap_id in (
        "binance.create_order",
        "binance.cancel_order",
        "binance.withdraw",
        "binance.universal_transfer",
        "binance.create_fiat_withdrawal",
        "binance.create_gift_card",
        "binance.liquidate_margin_account",
        "binance.subscribe_earn_locked",
        "binance.transfer_sub_to_sub",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id


def test_toggles_and_dry_runs():
    assert BY_ID["binance.toggle_bnb_burn"]["effect"] == "write"
    assert BY_ID["binance.set_soft_staking"]["effect"] == "write"
    assert BY_ID["binance.test_create_order"]["effect"] == "read"


def test_servicer_accepts_annotations_and_roles():
    ConnectorServicer(object(), CAPABILITIES, scope_roles=SCOPE_ROLES)
