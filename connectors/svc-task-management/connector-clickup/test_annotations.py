"""Tests for the ClickUp effect and scope annotations."""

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
    assert [r["name"] for r in SCOPE_ROLES] == [
        "workspace",
        "space",
        "folder",
        "list",
        "channel",
    ]
    assert not any(r["case_insensitive"] for r in SCOPE_ROLES)


def test_hierarchy_ids_are_scoped_where_the_call_uses_them():
    assert _scopes("clickup.list_spaces") == {"team_id": "workspace"}
    assert _scopes("clickup.list_folders") == {"space_id": "space"}
    assert _scopes("clickup.create_list") == {"folder_id": "folder"}
    assert _scopes("clickup.move_task_home_list") == {
        "team_id": "workspace",
        "list_id": "list",
    }


def test_picker_hints_are_not_scopes():
    assert _scopes("clickup.create_task") == {"list_id": "list"}
    assert _scopes("clickup.get_folder") == {"folder_id": "folder"}
    assert _scopes("clickup.get_space") == {"space_id": "space"}
    for cap_id in (
        "clickup.get_task",
        "clickup.get_goal",
        "clickup.delete_goal",
        "clickup.update_user_group",
        "clickup.update_webhook",
    ):
        assert _scopes(cap_id) == {}, cap_id


def test_members_and_guests_are_not_scopes():
    assert _scopes("clickup.remove_workspace_user") == {"team_id": "workspace"}
    assert _scopes("clickup.add_guest_to_list") == {"list_id": "list"}
    assert _scopes("clickup.add_assignee") == {}


def test_only_own_profile_is_unscoped():
    unscoped = {cap_id for cap_id, cap in BY_ID.items() if cap.get("unscoped")}
    assert unscoped == {"clickup.get_authorized_user"}


def test_search_docs_is_scoped():
    assert not BY_ID["clickup.search_docs"].get("unscoped")
    assert _scopes("clickup.search_docs") == {"team_id": "workspace"}


def test_deletes_removals_and_overwrites_are_destructive():
    for cap_id in (
        "clickup.delete_task",
        "clickup.remove_workspace_user",
        "clickup.remove_guest_from_task",
        "clickup.merge_tasks",
        "clickup.replace_time_estimates_by_user",
        "clickup.update_object_access",
        "clickup.update_doc_page",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id


def test_reversible_changes_are_write():
    for cap_id in (
        "clickup.create_task",
        "clickup.update_task",
        "clickup.send_chat_message",
        "clickup.invite_workspace_user",
        "clickup.stop_time_entry",
    ):
        assert BY_ID[cap_id]["effect"] == "write", cap_id


def test_servicer_accepts_annotations_and_roles():
    ConnectorServicer(object(), CAPABILITIES, scope_roles=SCOPE_ROLES)
