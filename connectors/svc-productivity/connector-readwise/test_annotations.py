"""Tests for the Readwise effect annotations."""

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


def test_no_scope_roles_and_nothing_unscoped():
    assert SCOPE_ROLES == []
    for cap_id, cap in BY_ID.items():
        assert _scopes(cap_id) == {}, cap_id
        assert not cap.get("unscoped"), cap_id


def test_deletes_and_tag_replacing_updates_are_destructive():
    for cap_id in (
        "readwise.delete_document",
        "readwise.delete_highlight",
        "readwise.update_document",
        "readwise.bulk_update_documents",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id


def test_saves_and_highlight_edits_are_write():
    for cap_id in (
        "readwise.save_document",
        "readwise.create_highlights",
        "readwise.update_highlight",
        "readwise.complete_daily_review",
    ):
        assert BY_ID[cap_id]["effect"] == "write", cap_id
        assert "destructive" not in BY_ID[cap_id], cap_id
