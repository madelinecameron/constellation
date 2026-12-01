"""Tests for the Pinecone effect and scope annotations."""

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
    assert [r["name"] for r in SCOPE_ROLES] == ["index", "assistant", "workspace"]


def test_place_params_are_scoped():
    roles = {"index_name": "index", "assistant_name": "assistant", "workspace_name": "workspace"}
    for cap in CAPABILITIES:
        props = cap["parameter_schema"].get("properties", {})
        for arg, role in roles.items():
            if arg in props:
                assert props[arg].get("x-scope") == role, cap["capability_id"]


def test_shared_property_fragments_are_not_mutated():
    import capabilities

    assert "x-scope" not in capabilities._INDEX_NAME
    assert "x-scope" not in capabilities._WORKSPACE_NAME


def test_create_scopes_the_new_name():
    assert _scopes("pinecone.create_index") == {"name": "index"}
    assert _scopes("pinecone.create_assistant") == {"name": "assistant"}
    assert _scopes("pinecone.create_collection") == {"source": "index"}


def test_namespace_and_ids_are_not_scopes():
    assert _scopes("pinecone.query_vectors") == {"index_name": "index"}
    assert _scopes("pinecone.delete_assistant_file") == {"assistant_name": "assistant"}


def test_inference_catalog_is_unscoped():
    for cap_id in ("pinecone.list_models", "pinecone.embed", "pinecone.rerank"):
        assert BY_ID[cap_id].get("unscoped") is True, cap_id
        assert _scopes(cap_id) == {}


def test_search_is_not_unscoped():
    for cap_id in ("pinecone.search_records", "pinecone.search_documents", "pinecone.query_nexus"):
        assert not BY_ID[cap_id].get("unscoped"), cap_id


def test_deletes_and_overwrites_are_destructive():
    for cap_id in (
        "pinecone.delete_index",
        "pinecone.delete_namespace",
        "pinecone.cancel_import",
        "pinecone.upsert_vectors",
        "pinecone.update_documents",
        "pinecone.delete_curated_sources",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id


def test_creates_are_write():
    for cap_id in ("pinecone.create_index", "pinecone.configure_index", "pinecone.create_backup"):
        assert BY_ID[cap_id]["effect"] == "write", cap_id


def test_servicer_accepts_annotations_and_roles():
    ConnectorServicer(object(), CAPABILITIES, scope_roles=SCOPE_ROLES)
