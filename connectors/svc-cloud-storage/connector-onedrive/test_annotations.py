"""Tests for the OneDrive effect annotations."""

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


def test_no_scope_roles_or_scoped_args():
    assert SCOPE_ROLES == []
    for cap_id in BY_ID:
        assert _scopes(cap_id) == {}, cap_id


def test_optional_drive_id_is_not_a_scope():
    assert _scopes("onedrive.list_children") == {}
    assert _scopes("onedrive.invite") == {}


def test_nothing_is_unscoped():
    for cap_id in ("onedrive.search", "onedrive.search_all", "onedrive.list_drives"):
        assert not BY_ID[cap_id].get("unscoped"), cap_id


def test_deletes_overwrites_and_revocations_are_destructive():
    for cap_id in (
        "onedrive.delete_item",
        "onedrive.upload_small",
        "onedrive.update_content",
        "onedrive.create_folder",
        "onedrive.copy_item",
        "onedrive.discard_checkout",
        "onedrive.delete_permission",
        "onedrive.revoke_grants",
        "onedrive.update_permission",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id


def test_reversible_changes_are_write():
    for cap_id in (
        "onedrive.move_item",
        "onedrive.update_item",
        "onedrive.restore_item",
        "onedrive.restore_version",
        "onedrive.invite",
        "onedrive.create_share_link",
        "onedrive.upload_chunk",
    ):
        assert BY_ID[cap_id]["effect"] == "write", cap_id


def test_shared_item_lookup_is_read():
    assert BY_ID["onedrive.get_shared_item"]["effect"] == "read"


def test_servicer_accepts_annotations_and_roles():
    ConnectorServicer(object(), CAPABILITIES, scope_roles=SCOPE_ROLES)
