"""Tests for the Toggl Track effect annotations."""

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
    assert _scopes("toggl.add_project_user") == {}
    assert _scopes("toggl.remove_workspace_membership") == {}


def test_static_lists_and_own_profile_are_unscoped():
    for cap_id in (
        "toggl.get_me",
        "toggl.get_quota",
        "toggl.list_countries",
        "toggl.list_timezones",
        "toggl.list_webhook_event_filters",
    ):
        assert BY_ID[cap_id].get("unscoped") is True, cap_id


def test_searches_and_workspace_data_are_not_unscoped():
    for cap_id in (
        "toggl.search_report_projects",
        "toggl.list_basic_tasks",
        "toggl.list_workspaces",
        "toggl.get_detailed_report",
    ):
        assert not BY_ID[cap_id].get("unscoped"), cap_id


def test_deletes_and_revocations_are_destructive():
    for cap_id in (
        "toggl.delete_time_entry",
        "toggl.bulk_delete_clients",
        "toggl.remove_project_user",
        "toggl.remove_organization_users",
        "toggl.update_organization_group",
        "toggl.reject_organization_invitation",
        "toggl.update_saved_report",
        "toggl.bulk_update_saved_reports",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id


def test_reversible_changes_are_write():
    for cap_id in (
        "toggl.start_time_entry",
        "toggl.stop_time_entry",
        "toggl.update_time_entry",
        "toggl.archive_client",
        "toggl.restore_client",
        "toggl.create_webhook_subscription",
    ):
        assert BY_ID[cap_id]["effect"] == "write", cap_id


def test_servicer_accepts_annotations_and_roles():
    ConnectorServicer(object(), CAPABILITIES, scope_roles=SCOPE_ROLES)
