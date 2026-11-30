"""Tests for the Postman effect and scope annotations."""

from annotations import ANNOTATIONS, SCOPE_ROLES
from capabilities import CAPABILITIES
from clawband_connector.servicer import ConnectorServicer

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
    assert [r["name"] for r in SCOPE_ROLES] == ["workspace", "collection"]


def test_workspace_and_collection_params_are_scoped():
    for cap in CAPABILITIES:
        props = cap["parameter_schema"].get("properties", {})
        if "workspace_id" in props:
            assert props["workspace_id"].get("x-scope") == "workspace", cap["capability_id"]
        if "collection_uid" in props:
            assert props["collection_uid"].get("x-scope") == "collection", cap[
                "capability_id"
            ]


def test_list_filters_are_scoped():
    assert _scopes("postman.list_collections") == {"workspace": "workspace"}
    assert _scopes("postman.list_apis") == {"workspaceId": "workspace"}


def test_both_sides_of_a_transfer_or_merge_are_scoped():
    assert _scopes("postman.transfer_workspace_element") == {
        "workspace_id": "workspace",
        "target_workspace_id": "workspace",
    }
    assert _scopes("postman.merge_collection_fork") == {
        "source_collection_uid": "collection",
        "destination_collection_uid": "collection",
    }


def test_folders_inside_a_collection_are_not_scopes():
    assert _scopes("postman.delete_collection_folder") == {"collection_uid": "collection"}


def test_metadata_is_unscoped_and_search_is_not():
    assert BY_ID["postman.get_me"].get("unscoped") is True
    assert BY_ID["postman.list_secret_types"].get("unscoped") is True
    assert not BY_ID["postman.search_resources"].get("unscoped")


def test_full_replacements_and_role_changes_are_destructive():
    for cap_id in (
        "postman.update_collection",
        "postman.update_environment",
        "postman.update_workspace_global_variables",
        "postman.update_workspace_roles",
        "postman.update_collection_tags",
        "postman.transfer_workspace_element",
        "postman.remove_team_members",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id


def test_edits_and_comments_are_write():
    for cap_id in (
        "postman.patch_collection",
        "postman.create_collection_comment",
        "postman.run_monitor",
        "postman.resolve_comment_thread",
    ):
        assert BY_ID[cap_id]["effect"] == "write", cap_id


def test_servicer_accepts_annotations_and_roles():
    ConnectorServicer(object(), CAPABILITIES, scope_roles=SCOPE_ROLES)
