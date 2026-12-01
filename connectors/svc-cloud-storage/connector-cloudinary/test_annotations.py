"""Tests for the Cloudinary effect and scope annotations."""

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


def test_no_scope_roles_and_no_scoped_params():
    assert SCOPE_ROLES == []
    for cap_id in BY_ID:
        assert _scopes(cap_id) == {}, cap_id


def test_folder_and_principal_are_not_scopes():
    assert "folder" not in _scopes("cloudinary.upload")
    assert "principal_id" not in _scopes("cloudinary.update_folder_roles")


def test_ping_is_unscoped():
    assert BY_ID["cloudinary.ping"].get("unscoped") is True


def test_search_is_read_and_not_unscoped():
    for cap_id in ("cloudinary.search", "cloudinary.search_folders"):
        assert BY_ID[cap_id]["effect"] == "read"
        assert not BY_ID[cap_id].get("unscoped")


def test_overwrites_and_revocations_are_destructive():
    for cap_id in (
        "cloudinary.delete_by_tag",
        "cloudinary.upload",
        "cloudinary.rename",
        "cloudinary.update_tags",
        "cloudinary.update_asset",
        "cloudinary.update_folder_roles",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id


def test_reversible_changes_are_write():
    for cap_id in (
        "cloudinary.create_folder",
        "cloudinary.restore_assets",
        "cloudinary.idle_live_stream",
        "cloudinary.update_upload_preset",
    ):
        assert BY_ID[cap_id]["effect"] == "write", cap_id


def test_servicer_accepts_annotations_and_roles():
    ConnectorServicer(object(), CAPABILITIES, scope_roles=SCOPE_ROLES)
