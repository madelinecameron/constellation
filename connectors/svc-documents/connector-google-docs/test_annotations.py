"""Tests for the Google Docs effect and scope annotations."""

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
    assert [r["name"] for r in SCOPE_ROLES] == ["document"]
    assert SCOPE_ROLES[0]["case_insensitive"] is False


def test_document_id_is_scoped_everywhere():
    for cap in CAPABILITIES:
        props = cap["parameter_schema"].get("properties", {})
        if "document_id" in props:
            assert props["document_id"].get("x-scope") == "document", cap[
                "capability_id"
            ]


def test_people_inside_a_document_are_not_scopes():
    assert _scopes("google_docs.insert_person") == {"document_id": "document"}
    assert _scopes("google_docs.insert_comment") == {"document_id": "document"}


def test_token_info_is_unscoped_and_create_is_not():
    assert BY_ID["google_docs.get_token_info"].get("unscoped") is True
    assert not BY_ID["google_docs.create_document"].get("unscoped")
    assert _scopes("google_docs.create_document") == {}


def test_edits_are_write():
    for cap_id in (
        "google_docs.append_text",
        "google_docs.replace_text",
        "google_docs.insert_text",
        "google_docs.accept_suggestion",
        "google_docs.update_text_style",
    ):
        assert BY_ID[cap_id]["effect"] == "write", cap_id


def test_deletes_and_overwrites_are_destructive():
    for cap_id in (
        "google_docs.batch_update",
        "google_docs.delete_content_range",
        "google_docs.delete_tab",
        "google_docs.reject_suggestion",
        "google_docs.replace_image",
        "google_docs.replace_named_range_content",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id
