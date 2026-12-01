"""Tests for the Shopify effect and scope annotations."""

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


def test_servicer_accepts_annotations_and_roles():
    ConnectorServicer(object(), CAPABILITIES, scope_roles=SCOPE_ROLES)


def test_no_scope_roles_and_no_scoped_args():
    assert SCOPE_ROLES == []
    for cap_id in BY_ID:
        assert _scopes(cap_id) == {}, cap_id


def test_money_movement_and_overwrites_are_destructive():
    for cap_id in (
        "shopify.refund_order",
        "shopify.create_order_transaction",
        "shopify.mark_order_as_paid",
        "shopify.process_return",
        "shopify.update_product",
        "shopify.put_theme_asset",
        "shopify.delete_product",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id


def test_reversible_changes_are_write():
    for cap_id in (
        "shopify.create_product",
        "shopify.fulfill_order",
        "shopify.close_order",
        "shopify.remove_comment",
        "shopify.deactivate_code_discount",
        "shopify.unpublish_resource",
    ):
        assert BY_ID[cap_id]["effect"] == "write", cap_id


def test_unscoped_tools():
    assert BY_ID["shopify.get_current_user"].get("unscoped") is True
    assert BY_ID["shopify.list_access_scopes"].get("unscoped") is True
    assert not BY_ID["shopify.search_customers"].get("unscoped")
