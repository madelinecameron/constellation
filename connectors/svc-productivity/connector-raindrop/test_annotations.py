"""Tests for the Raindrop.io effect and scope annotations."""

from annotations import ANNOTATIONS, SCOPE_ROLES
from capabilities import CAPABILITIES
from constellation_connector.servicer import ConnectorServicer

BY_ID = {cap["capability_id"]: cap for cap in CAPABILITIES}


def test_every_capability_is_annotated():
    assert set(ANNOTATIONS) == set(BY_ID)
    for cap in CAPABILITIES:
        assert cap["effect"] in ("read", "write", "destructive"), cap["capability_id"]


def test_legacy_destructive_stays_destructive():
    for cap in CAPABILITIES:
        if cap.get("destructive") is True:
            assert cap["effect"] == "destructive", cap["capability_id"]


def test_no_scope_roles_and_no_scoped_params():
    assert SCOPE_ROLES == []
    for cap in CAPABILITIES:
        props = cap["parameter_schema"].get("properties", {})
        assert not any("x-scope" in p for p in props.values()), cap["capability_id"]


def test_own_profile_and_cover_library_are_unscoped():
    for cap_id in ("raindrop.get_user", "raindrop.list_featured_covers"):
        assert BY_ID[cap_id].get("unscoped") is True, cap_id


def test_bookmark_search_is_not_unscoped():
    assert not BY_ID["raindrop.search"].get("unscoped")


def test_deletes_and_bulk_rewrites_are_destructive():
    for cap_id in (
        "raindrop.delete_collection",
        "raindrop.empty_trash",
        "raindrop.merge_collections",
        "raindrop.update_raindrops_bulk",
        "raindrop.remove_collaborator",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id


def test_reversible_changes_are_write():
    for cap_id in (
        "raindrop.create_raindrop",
        "raindrop.update_raindrop",
        "raindrop.rename_tag",
    ):
        assert BY_ID[cap_id]["effect"] == "write", cap_id


def test_servicer_accepts_annotations_and_roles():
    ConnectorServicer(object(), CAPABILITIES, scope_roles=SCOPE_ROLES)
