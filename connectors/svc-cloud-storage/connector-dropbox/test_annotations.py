"""Tests for the Dropbox effect annotations."""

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


def test_members_are_not_scopes():
    assert _scopes("dropbox.add_folder_member") == {}
    assert _scopes("dropbox.remove_file_member") == {}


def test_only_own_profile_is_unscoped():
    unscoped = {i for i, cap in BY_ID.items() if cap.get("unscoped")}
    assert unscoped == {"dropbox.get_current_account"}
    assert not BY_ID["dropbox.search"].get("unscoped")


def test_deletes_overwrites_and_access_loss_are_destructive():
    for cap_id in (
        "dropbox.delete",
        "dropbox.permanently_delete",
        "dropbox.upload",
        "dropbox.upload_session_finish",
        "dropbox.update_paper_doc",
        "dropbox.overwrite_properties",
        "dropbox.revoke_shared_link",
        "dropbox.transfer_folder",
        "dropbox.unshare_folder",
        "dropbox.remove_folder_member",
        "dropbox.move_batch",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id


def test_reversible_changes_are_write():
    for cap_id in (
        "dropbox.create_folder",
        "dropbox.move",
        "dropbox.copy",
        "dropbox.restore",
        "dropbox.lock_files",
        "dropbox.unlock_files",
        "dropbox.create_shared_link",
        "dropbox.mount_folder",
        "dropbox.unmount_folder",
    ):
        assert BY_ID[cap_id]["effect"] == "write", cap_id


def test_servicer_accepts_annotations_and_roles():
    ConnectorServicer(object(), CAPABILITIES, scope_roles=SCOPE_ROLES)
