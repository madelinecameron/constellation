"""Tests for the Jira effect and scope annotations."""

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
    assert [r["name"] for r in SCOPE_ROLES] == ["project"]
    assert SCOPE_ROLES[0]["case_insensitive"] is True


SITE_WIDE_WITH_OPTIONAL_PROJECT_FILTER = {"jira.list_boards"}


def test_project_id_or_key_is_always_scoped():
    for cap in CAPABILITIES:
        if cap["capability_id"] in SITE_WIDE_WITH_OPTIONAL_PROJECT_FILTER:
            continue
        props = cap["parameter_schema"].get("properties", {})
        if "project_id_or_key" in props:
            assert props["project_id_or_key"].get("x-scope") == "project", cap[
                "capability_id"
            ]


def test_site_wide_searches_with_optional_project_filter_are_not_scoped():
    assert _scopes("jira.list_boards") == {}
    assert _scopes("jira.get_issue_picker_suggestions") == {}


def test_create_issue_is_scoped_to_project():
    assert _scopes("jira.create_issue") == {"project_id_or_key": "project"}


def test_create_project_scopes_new_key():
    assert _scopes("jira.create_project") == {"key": "project"}
    assert _scopes("jira.update_project") == {"project_id_or_key": "project"}


def test_get_my_permissions_maps_alternatives():
    assert _scopes("jira.get_my_permissions") == {
        "project_id": "project",
        "project_key": "project",
    }


def test_targets_are_not_scoped():
    assert _scopes("jira.add_filter_share_permission") == {}
    assert _scopes("jira.search_filters") == {}
    assert "account_id" not in _scopes("jira.find_assignable_users")
    assert _scopes("jira.find_assignable_users") == {"project": "project"}
    assert _scopes("jira.get_issue") == {}


def test_own_profile_and_catalogs_are_unscoped():
    for cap_id in ("jira.get_myself", "jira.get_server_info", "jira.parse_jql"):
        assert BY_ID[cap_id].get("unscoped") is True, cap_id


def test_search_is_not_unscoped():
    for cap_id in ("jira.search_issues", "jira.search_users", "jira.match_issues_jql"):
        assert not BY_ID[cap_id].get("unscoped"), cap_id


def test_deletes_and_overwrites_are_destructive():
    for cap_id in (
        "jira.delete_project",
        "jira.archive_project",
        "jira.bulk_edit_issues",
        "jira.bulk_move_issues",
        "jira.merge_versions",
        "jira.change_filter_owner",
        "jira.set_project_role_actors",
        "jira.replace_custom_field_option",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id


def test_undoable_changes_are_write():
    for cap_id in ("jira.update_issue", "jira.archive_issues", "jira.restore_project"):
        assert BY_ID[cap_id]["effect"] == "write", cap_id


def test_servicer_accepts_annotations_and_roles():
    ConnectorServicer(object(), CAPABILITIES, scope_roles=SCOPE_ROLES)
