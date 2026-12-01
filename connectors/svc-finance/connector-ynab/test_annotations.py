"""Tests for the YNAB effect and scope annotations."""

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
    assert [r["name"] for r in SCOPE_ROLES] == ["budget"]
    assert SCOPE_ROLES[0]["case_insensitive"] is False


def test_budget_id_is_scoped_everywhere():
    for cap in CAPABILITIES:
        props = cap["parameter_schema"].get("properties", {})
        if "budget_id" in props:
            assert props["budget_id"].get("x-scope") == "budget", cap["capability_id"]


def test_account_inside_budget_is_not_a_scope():
    assert _scopes("ynab.create_transaction") == {"budget_id": "budget"}


def test_token_owner_is_unscoped():
    assert BY_ID["ynab.get_user"].get("unscoped") is True
    assert not BY_ID["ynab.list_budgets"].get("unscoped")


def test_deletes_are_destructive_and_edits_are_write():
    assert BY_ID["ynab.delete_transaction"]["effect"] == "destructive"
    assert BY_ID["ynab.delete_scheduled_transaction"]["effect"] == "destructive"
    assert BY_ID["ynab.update_transaction"]["effect"] == "write"
    assert BY_ID["ynab.import_transactions"]["effect"] == "write"
