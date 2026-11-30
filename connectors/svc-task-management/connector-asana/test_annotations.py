"""Tests for the Asana effect and scope annotations."""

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
    assert [r["name"] for r in SCOPE_ROLES] == ["workspace", "project"]
    assert not any(r["case_insensitive"] for r in SCOPE_ROLES)


def test_workspace_and_project_gids_are_scoped():
    for cap in CAPABILITIES:
        props = cap["parameter_schema"].get("properties", {})
        if "workspace_gid" in props:
            assert props["workspace_gid"].get("x-scope") == "workspace", cap["capability_id"]
        if "project_gid" in props:
            assert props["project_gid"].get("x-scope") == "project", cap["capability_id"]


def test_get_project_scopes_workspace_and_project():
    assert _scopes("asana.get_project") == {
        "workspace_gid": "workspace",
        "project_gid": "project",
    }


def test_user_to_add_or_remove_is_not_a_scope():
    for cap_id in ("asana.add_user_to_team", "asana.remove_user_from_workspace"):
        assert "user" not in _scopes(cap_id)
        assert _scopes(cap_id) == {"workspace_gid": "workspace"}


def test_token_owner_lookups_are_unscoped():
    assert BY_ID["asana.get_me"].get("unscoped") is True
    assert BY_ID["asana.list_workspaces"].get("unscoped") is True


def test_search_is_scoped_by_workspace_not_unscoped():
    for cap_id in ("asana.search_tasks", "asana.typeahead"):
        assert not BY_ID[cap_id].get("unscoped")
        assert _scopes(cap_id) == {"workspace_gid": "workspace"}


def test_deletes_removals_and_replacements_are_destructive():
    for cap_id in (
        "asana.delete_task",
        "asana.delete_project",
        "asana.remove_project_members",
        "asana.remove_user_from_workspace",
        "asana.reject_access_request",
        "asana.update_webhook",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id


def test_creates_and_updates_are_write():
    for cap_id in ("asana.create_task", "asana.update_task", "asana.add_comment"):
        assert BY_ID[cap_id]["effect"] == "write", cap_id
        assert "destructive" not in BY_ID[cap_id]


def test_servicer_accepts_annotations_and_roles():
    ConnectorServicer(object(), CAPABILITIES, scope_roles=SCOPE_ROLES)
