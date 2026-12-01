"""Tests for the Google Drive effect and scope annotations."""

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
    assert [r["name"] for r in SCOPE_ROLES] == ["drive", "folder"]


def test_drive_ids_are_scoped():
    for cap in CAPABILITIES:
        props = cap["parameter_schema"].get("properties", {})
        if "drive_id" in props:
            assert props["drive_id"].get("x-scope") == "drive", cap["capability_id"]


def test_move_scopes_both_folders():
    assert _scopes("google_drive.move_file") == {
        "parent_id": "folder",
        "current_parent_id": "folder",
    }


def test_shared_fragments_are_not_mutated():
    import capabilities

    raw = capabilities._file_ref("Parent folder ID from list_files.")
    assert "x-scope" not in raw


def test_share_recipient_is_not_a_scope():
    assert _scopes("google_drive.share") == {}


def test_account_info_is_unscoped():
    assert BY_ID["google_drive.get_about"].get("unscoped") is True


def test_listing_files_is_not_unscoped():
    assert not BY_ID["google_drive.list_files"].get("unscoped")
    assert _scopes("google_drive.list_files") == {"drive_id": "drive"}


def test_trash_is_write_and_permanent_removal_is_destructive():
    assert BY_ID["google_drive.trash_file"]["effect"] == "write"
    for cap_id in (
        "google_drive.delete_file",
        "google_drive.empty_trash",
        "google_drive.delete_permission",
        "google_drive.update_file_content",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id


def test_servicer_accepts_annotations_and_roles():
    ConnectorServicer(object(), CAPABILITIES, scope_roles=SCOPE_ROLES)
