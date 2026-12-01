"""Tests for the Square effect and scope annotations."""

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


def test_scope_roles():
    assert [r["name"] for r in SCOPE_ROLES] == ["location"]


LOCATION_NOT_SCOPED = {
    "square.refund_payment",
    "square.batch_get_orders",
    "square.list_orders",
}


def test_location_id_is_scoped_everywhere_else():
    for cap in CAPABILITIES:
        cap_id = cap["capability_id"]
        props = cap["parameter_schema"].get("properties", {})
        if "location_id" in props and cap_id not in LOCATION_NOT_SCOPED:
            assert props["location_id"].get("x-scope") == "location", cap_id


def test_shared_location_fragment_is_not_mutated():
    import capabilities

    assert "x-scope" not in capabilities._LOCATION_ID


def test_customer_is_not_a_scope():
    assert "customer_id" not in _scopes("square.refund_payment")


def test_optional_location_on_tools_keyed_elsewhere_is_not_a_scope():
    for cap_id in LOCATION_NOT_SCOPED:
        assert _scopes(cap_id) == {}, cap_id
        assert not BY_ID[cap_id].get("unscoped"), cap_id


def test_create_payment_requires_its_scoped_location():
    schema = BY_ID["square.create_payment"]["parameter_schema"]
    assert _scopes("square.create_payment") == {"location_id": "location"}
    assert "location_id" in schema["required"]


def test_token_status_is_unscoped():
    assert BY_ID["square.get_token_status"].get("unscoped") is True
    assert not BY_ID["square.search_customers"].get("unscoped")


def test_money_movement_is_destructive():
    for cap_id in (
        "square.create_payment",
        "square.complete_payment",
        "square.refund_payment",
        "square.pay_order",
        "square.accept_dispute",
        "square.create_terminal_checkout",
        "square.create_subscription",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id


def test_record_edits_are_write():
    for cap_id in (
        "square.create_customer",
        "square.update_order",
        "square.create_invoice",
    ):
        assert BY_ID[cap_id]["effect"] == "write", cap_id
    assert BY_ID["square.batch_get_orders"]["effect"] == "read"
