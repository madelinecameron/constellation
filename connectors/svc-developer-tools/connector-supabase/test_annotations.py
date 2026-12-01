"""Tests for the Supabase effect and scope annotations."""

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
    assert [r["name"] for r in SCOPE_ROLES] == ["table", "bucket"]
    assert not any(r["case_insensitive"] for r in SCOPE_ROLES)


def test_shared_property_fragments_are_not_mutated():
    import capabilities

    assert "x-scope" not in capabilities._TABLE
    assert "x-scope" not in capabilities._BUCKET


def test_row_tools_scope_table():
    for cap_id in (
        "supabase.query_table",
        "supabase.insert_rows",
        "supabase.update_rows",
        "supabase.delete_rows",
        "supabase.count_rows",
    ):
        assert _scopes(cap_id) == {"table": "table"}, cap_id


def test_move_scopes_source_and_destination_bucket():
    assert _scopes("supabase.move_storage_object") == {
        "bucket": "bucket",
        "destination_bucket": "bucket",
    }


def test_iceberg_table_is_not_a_database_table():
    assert _scopes("supabase.get_iceberg_table") == {"bucket": "bucket"}


def test_auth_user_is_a_target_not_a_scope():
    assert _scopes("supabase.delete_auth_user") == {}


def test_health_is_unscoped_but_listings_are_not():
    assert BY_ID["supabase.get_auth_health"].get("unscoped") is True
    assert not BY_ID["supabase.list_buckets"].get("unscoped")
    assert not BY_ID["supabase.list_tables"].get("unscoped")


def test_overwrites_and_arbitrary_code_are_destructive():
    for cap_id in (
        "supabase.update_rows",
        "supabase.call_rpc",
        "supabase.invoke_edge_function",
        "supabase.empty_bucket",
        "supabase.update_storage_object",
        "supabase.generate_link",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id


def test_servicer_accepts_annotations_and_roles():
    ConnectorServicer(object(), CAPABILITIES, scope_roles=SCOPE_ROLES)


def test_upserting_tools_are_destructive():
    for cap_id in (
        "supabase.insert_rows",
        "supabase.upload_storage_object",
        "supabase.create_signed_upload_url",
    ):
        assert "upsert" in BY_ID[cap_id]["parameter_schema"]["properties"], cap_id
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id
