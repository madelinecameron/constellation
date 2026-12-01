"""Tests for the Splitwise effect annotations."""

from annotations import ANNOTATIONS, SCOPE_ROLES
from capabilities import CAPABILITIES
from constellation_connector.servicer import ConnectorServicer

BY_ID = {cap["capability_id"]: cap for cap in CAPABILITIES}


def _scopes(cap_id):
    props = BY_ID[cap_id]["parameter_schema"].get("properties", {})
    return {name: p["x-scope"] for name, p in props.items() if "x-scope" in p}


def _effects(effect):
    return {cid for cid, cap in BY_ID.items() if cap["effect"] == effect}


def test_every_capability_is_annotated():
    assert set(ANNOTATIONS) == set(BY_ID)
    assert list(ANNOTATIONS) == sorted(ANNOTATIONS)
    for cap in CAPABILITIES:
        assert cap["effect"] in ("read", "write", "destructive"), cap["capability_id"]


def test_legacy_destructive_stays_destructive():
    for cap in CAPABILITIES:
        if cap.get("destructive") is True:
            assert cap["effect"] == "destructive", cap["capability_id"]


def test_servicer_accepts_annotations_and_roles():
    ConnectorServicer(object(), CAPABILITIES, scope_roles=SCOPE_ROLES)


def test_no_scope_roles_and_no_scoped_params():
    assert SCOPE_ROLES == []
    for cap_id in BY_ID:
        assert _scopes(cap_id) == {}, cap_id


def test_identity_and_catalogs_are_unscoped():
    assert {cid for cid, cap in BY_ID.items() if cap.get("unscoped")} == {
        "splitwise.get_current_user",
        "splitwise.list_categories",
        "splitwise.list_currencies",
    }
    assert not BY_ID["splitwise.list_expenses"].get("unscoped")


def test_deletes_and_removals_are_destructive():
    for cap_id in (
        "splitwise.delete_expense",
        "splitwise.delete_group",
        "splitwise.delete_friend",
        "splitwise.remove_user_from_group",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id


def test_restores_and_recorded_payments_are_write():
    for cap_id in (
        "splitwise.undelete_expense",
        "splitwise.undelete_group",
        "splitwise.record_payment",
        "splitwise.add_user_to_group",
    ):
        assert BY_ID[cap_id]["effect"] == "write", cap_id
        assert "destructive" not in BY_ID[cap_id], cap_id
