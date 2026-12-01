"""Tests for the Linear effect and scope annotations."""

from annotations import ANNOTATIONS, SCOPE_ROLES
from capabilities import CAPABILITIES
from constellation_connector.servicer import ConnectorServicer

BY_ID = {cap["capability_id"]: cap for cap in CAPABILITIES}


def test_every_capability_is_annotated():
    assert set(ANNOTATIONS) == set(BY_ID)
    for cap in CAPABILITIES:
        assert cap["effect"] in ("read", "write", "destructive"), cap["capability_id"]


def test_legacy_destructive_stays_destructive():
    for cap in CAPABILITIES:
        if cap.get("destructive") is True:
            assert cap["effect"] == "destructive", cap["capability_id"]


def _scopes(cap_id):
    props = BY_ID[cap_id]["parameter_schema"].get("properties", {})
    return {name: p["x-scope"] for name, p in props.items() if "x-scope" in p}


def test_scope_roles():
    assert [r["name"] for r in SCOPE_ROLES] == ["team"]
    assert not any(r["case_insensitive"] for r in SCOPE_ROLES)


def test_team_the_call_acts_in_is_scoped():
    for cap_id in (
        "linear.create_issue",
        "linear.list_issues",
        "linear.search_issues",
        "linear.list_workflow_states",
        "linear.get_team",
        "linear.add_team_member",
    ):
        assert _scopes(cap_id) == {"team_id": "team"}, cap_id


def test_new_team_value_and_other_targets_are_not_scopes():
    for cap_id in (
        "linear.update_issue",
        "linear.update_custom_view",
        "linear.update_agent_skill",
        "linear.create_webhook",
        "linear.create_notification_subscription",
        "linear.create_integration_settings",
    ):
        assert _scopes(cap_id) == {}, cap_id


def test_rate_limit_and_viewer_are_unscoped():
    for cap_id in ("linear.get_rate_limit_status", "linear.viewer"):
        assert BY_ID[cap_id].get("unscoped") is True, cap_id


def test_search_is_read_and_not_unscoped():
    for cap_id in ("linear.search_issues", "linear.semantic_search"):
        assert BY_ID[cap_id]["effect"] == "read", cap_id
        assert not BY_ID[cap_id].get("unscoped"), cap_id


def test_deletes_and_revocations_are_destructive():
    for cap_id in (
        "linear.delete_issue",
        "linear.delete_team",
        "linear.remove_team_member",
        "linear.revoke_all_user_sessions",
        "linear.suspend_user",
        "linear.unshare_issue",
        "linear.merge_customers",
        "linear.rotate_gitlab_token",
        "linear.update_time_schedule",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id


def test_reversible_changes_are_write():
    for cap_id in (
        "linear.create_issue",
        "linear.update_issue",
        "linear.archive_issue",
        "linear.unarchive_issue",
        "linear.create_organization_invite",
        "linear.export_workspace_csv",
    ):
        assert BY_ID[cap_id]["effect"] == "write", cap_id
        assert "destructive" not in BY_ID[cap_id], cap_id


def test_servicer_accepts_annotations_and_roles():
    ConnectorServicer(object(), CAPABILITIES, scope_roles=SCOPE_ROLES)
