"""Tests for the Airtable effect and scope annotations."""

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
    assert [r["name"] for r in SCOPE_ROLES] == ["base", "table"]


def test_base_and_table_params_are_scoped():
    for cap in CAPABILITIES:
        props = cap["parameter_schema"].get("properties", {})
        if "base_id" in props:
            assert props["base_id"].get("x-scope") == "base", cap["capability_id"]
        if "table_id" in props:
            assert props["table_id"].get("x-scope") == "table", cap["capability_id"]


def test_record_and_comment_ids_are_not_scopes():
    assert _scopes("airtable.delete_record_comment") == {
        "base_id": "base",
        "table_id": "table",
    }


def test_current_user_is_unscoped():
    assert BY_ID["airtable.get_current_user"].get("unscoped") is True


def test_search_records_is_not_unscoped():
    assert not BY_ID["airtable.search_records"].get("unscoped")


def test_overwrites_and_deletes_are_destructive():
    for cap_id in (
        "airtable.replace_record",
        "airtable.replace_records",
        "airtable.delete_records",
        "airtable.sync_csv",
        "airtable.delete_webhook",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id
    assert BY_ID["airtable.update_record"]["effect"] == "write"


def test_servicer_accepts_annotations_and_roles():
    ConnectorServicer(object(), CAPABILITIES, scope_roles=SCOPE_ROLES)
