"""Tests for the Alpaca effect and scope annotations."""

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


def test_environment_is_the_only_role():
    assert [r["name"] for r in SCOPE_ROLES] == ["environment"]
    for cap in CAPABILITIES:
        props = cap["parameter_schema"].get("properties", {})
        if "environment" in props:
            assert _scopes(cap["capability_id"]) == {"environment": "environment"}
        else:
            assert cap.get("unscoped") is True, cap["capability_id"]


def test_symbol_is_not_a_scope():
    assert _scopes("alpaca.place_order") == {"environment": "environment"}
    assert _scopes("alpaca.add_watchlist_symbol") == {"environment": "environment"}


def test_market_data_is_unscoped():
    assert BY_ID["alpaca.get_stock_bars"].get("unscoped") is True
    assert not BY_ID["alpaca.search_vasps"].get("unscoped")


def test_money_movement_is_destructive():
    for cap_id in (
        "alpaca.place_order",
        "alpaca.place_multi_leg_order",
        "alpaca.replace_order",
        "alpaca.cancel_all_orders",
        "alpaca.close_all_positions",
        "alpaca.exercise_option",
        "alpaca.create_locate",
        "alpaca.create_whitelisted_address",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id


def test_watchlist_add_is_write():
    assert BY_ID["alpaca.create_watchlist"]["effect"] == "write"
    assert BY_ID["alpaca.add_watchlist_symbol"]["effect"] == "write"


def test_servicer_accepts_annotations_and_roles():
    ConnectorServicer(object(), CAPABILITIES, scope_roles=SCOPE_ROLES)
