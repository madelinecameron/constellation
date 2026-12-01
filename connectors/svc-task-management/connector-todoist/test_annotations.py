"""Tests for the Todoist effect and scope annotations."""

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


def test_legacy_destructive_matches_effect():
    for cap in CAPABILITIES:
        assert bool(cap.get("destructive")) == (cap["effect"] == "destructive"), cap[
            "capability_id"
        ]


def test_project_role():
    assert [r["name"] for r in SCOPE_ROLES] == ["project"]
    assert SCOPE_ROLES[0]["case_insensitive"] is False


def test_project_id_is_scoped():
    assert _scopes("todoist.list_tasks") == {"project_id": "project"}
    assert _scopes("todoist.create_task") == {"project_id": "project"}
    assert _scopes("todoist.delete_project") == {"project_id": "project"}


def test_targets_and_destinations_are_not_scoped():
    assert _scopes("todoist.share_project") == {"project_id": "project"}
    assert _scopes("todoist.change_project_role") == {"project_id": "project"}
    assert _scopes("todoist.move_task") == {}
    assert _scopes("todoist.move_section") == {}


def test_own_profile_is_unscoped_and_search_is_not():
    assert BY_ID["todoist.get_user"].get("unscoped") is True
    assert not BY_ID["todoist.search_projects"].get("unscoped")
    assert not BY_ID["todoist.list_activities"].get("unscoped")


def test_irreversible_changes_are_destructive():
    for cap_id in (
        "todoist.delete_task",
        "todoist.remove_workspace_user",
        "todoist.leave_project",
        "todoist.reject_project_invitation",
        "todoist.update_user_template",
        "todoist.clear_locations",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id


def test_reversible_changes_are_write():
    for cap_id in (
        "todoist.archive_project",
        "todoist.complete_task",
        "todoist.move_task",
        "todoist.remove_comment_reaction",
        "todoist.share_project",
    ):
        assert BY_ID[cap_id]["effect"] == "write", cap_id


def test_servicer_accepts_annotations_and_roles():
    ConnectorServicer(object(), CAPABILITIES, scope_roles=SCOPE_ROLES)
