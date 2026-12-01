"""Tests for the GitLab effect and scope annotations."""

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
    assert [r["name"] for r in SCOPE_ROLES] == ["group", "project"]
    assert all(r["case_insensitive"] for r in SCOPE_ROLES)


def test_project_and_group_ids_are_scoped():
    for cap in CAPABILITIES:
        props = cap["parameter_schema"].get("properties", {})
        if props.get("project_id", {}).get("type") == "string":
            assert props["project_id"].get("x-scope") == "project", cap["capability_id"]
        if props.get("group_id", {}).get("type") == "string":
            assert props["group_id"].get("x-scope") == "group", cap["capability_id"]


def test_group_to_share_with_is_not_a_scope():
    assert _scopes("gitlab.share_project_with_group") == {"project_id": "project"}


def test_member_to_add_is_not_a_scope():
    assert _scopes("gitlab.add_project_member") == {"project_id": "project"}
    assert _scopes("gitlab.add_group_member") == {"group_id": "group"}


def test_fork_target_namespace_is_not_a_scope():
    assert _scopes("gitlab.fork_project") == {"project_id": "project"}


def test_history_rewrites_and_overwrites_are_destructive():
    for cap_id in ("gitlab.create_commit", "gitlab.import_project_from_url"):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id


def test_token_owner_tools_are_unscoped():
    for cap_id in (
        "gitlab.get_current_user",
        "gitlab.get_metadata",
        "gitlab.list_topics",
    ):
        assert BY_ID[cap_id].get("unscoped") is True, cap_id


def test_global_search_is_not_unscoped():
    assert not BY_ID["gitlab.search_global"].get("unscoped")
    assert _scopes("gitlab.search_global") == {}


def test_history_rewrites_and_revocations_are_destructive():
    for cap_id in (
        "gitlab.delete_project",
        "gitlab.rebase_merge_request",
        "gitlab.transfer_project",
        "gitlab.revoke_project_access_token",
        "gitlab.unprotect_branch",
        "gitlab.erase_job",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id


def test_reversible_changes_are_write():
    for cap_id in (
        "gitlab.archive_project",
        "gitlab.merge_merge_request",
        "gitlab.cancel_pipeline",
    ):
        assert BY_ID[cap_id]["effect"] == "write", cap_id
