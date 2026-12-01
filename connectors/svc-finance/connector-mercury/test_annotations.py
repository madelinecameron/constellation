"""Tests for the Mercury effect and scope annotations."""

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


def test_every_account_id_is_scoped():
    for cap in CAPABILITIES:
        props = cap["parameter_schema"].get("properties", {})
        if "account_id" in props:
            assert props["account_id"].get("x-scope") == "account", cap["capability_id"]


def test_internal_transfer_scopes_both_accounts():
    assert _scopes("mercury.create_internal_transfer") == {
        "source_account_id": "account",
        "destination_account_id": "account",
    }


def test_recipient_is_not_a_scope():
    assert _scopes("mercury.send_money") == {"account_id": "account"}


def test_card_holder_is_not_a_scope():
    assert _scopes("mercury.create_card") == {"account_id": "account"}


def test_nothing_is_unscoped():
    assert not any(cap.get("unscoped") for cap in CAPABILITIES)


def test_search_is_not_unscoped():
    assert not BY_ID["mercury.list_all_transactions"].get("unscoped")
    assert _scopes("mercury.list_all_transactions") == {}


def test_servicer_accepts_annotations_and_roles():
    ConnectorServicer(object(), CAPABILITIES, scope_roles=SCOPE_ROLES)


def test_money_movement_and_deletes_are_destructive():
    for cap_id in (
        "mercury.send_money",
        "mercury.create_internal_transfer",
        "mercury.cancel_card",
        "mercury.cancel_invoice",
        "mercury.delete_recipient",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id


def test_approval_requests_are_write():
    for cap_id in ("mercury.request_send_money", "mercury.request_transfer"):
        assert BY_ID[cap_id]["effect"] == "write", cap_id
