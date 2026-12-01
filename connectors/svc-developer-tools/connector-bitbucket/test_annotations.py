"""Tests for the Bitbucket effect and scope annotations."""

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
    assert [r["name"] for r in SCOPE_ROLES] == ["workspace", "repository", "project"]
    by_name = {r["name"]: r for r in SCOPE_ROLES}
    assert by_name["workspace"]["case_insensitive"] is True
    assert by_name["repository"]["case_insensitive"] is True
    assert by_name["project"]["case_insensitive"] is False


def test_workspace_repo_and_project_params_are_scoped():
    expected = {"workspace": "workspace", "repo_slug": "repository", "project_key": "project"}
    for cap in CAPABILITIES:
        props = cap["parameter_schema"].get("properties", {})
        for name, role in expected.items():
            if name in props:
                assert props[name].get("x-scope") == role, cap["capability_id"]


def test_shared_property_fragments_are_not_mutated():
    import capabilities

    assert "x-scope" not in capabilities._WORKSPACE
    assert "x-scope" not in capabilities._REPO_SLUG


def test_get_repo_scopes_workspace_and_repo():
    assert _scopes("bitbucket.repos.get") == {
        "workspace": "workspace",
        "repo_slug": "repository",
    }


def test_fork_target_workspace_and_project_are_scoped():
    assert _scopes("bitbucket.repos.forks.create") == {
        "workspace": "workspace",
        "repo_slug": "repository",
        "target_workspace": "workspace",
        "project": "project",
    }


def test_reviewer_and_permission_targets_are_not_scopes():
    assert "target_username" not in _scopes("bitbucket.default_reviewers.add")
    assert "selected_user_id" not in _scopes("bitbucket.repos.permissions.users.set")
    assert "selected_user" not in _scopes("bitbucket.pullrequests.for_user")


def test_static_catalogs_and_own_profile_are_unscoped():
    for cap_id in (
        "bitbucket.user.get",
        "bitbucket.hook_events.list",
        "bitbucket.hook_events.types",
    ):
        assert BY_ID[cap_id].get("unscoped") is True, cap_id


def test_code_search_is_scoped_by_workspace():
    assert not BY_ID["bitbucket.workspaces.code_search"].get("unscoped")
    assert _scopes("bitbucket.workspaces.code_search") == {"workspace": "workspace"}


def test_deletes_and_irreversible_changes_are_destructive():
    for cap_id in (
        "bitbucket.repos.delete",
        "bitbucket.branches.delete",
        "bitbucket.repos.permissions.users.delete",
        "bitbucket.default_reviewers.remove",
        "bitbucket.pullrequests.decline",
        "bitbucket.downloads.upload",
        "bitbucket.pipelines.ssh.key_pair.update",
        "bitbucket.deploy_keys.update",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id


def test_reversible_changes_are_write():
    for cap_id in (
        "bitbucket.pullrequests.merge",
        "bitbucket.pullrequests.unapprove",
        "bitbucket.source.write",
        "bitbucket.pipelines.stop",
        "bitbucket.snippets.unwatch",
    ):
        assert BY_ID[cap_id]["effect"] == "write", cap_id
        assert "destructive" not in BY_ID[cap_id], cap_id


def test_servicer_accepts_annotations_and_roles():
    ConnectorServicer(object(), CAPABILITIES, scope_roles=SCOPE_ROLES)
