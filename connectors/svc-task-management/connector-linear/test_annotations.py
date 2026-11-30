"""Tests for the Linear effect annotations."""

from annotations import ANNOTATIONS, SCOPE_ROLES
from capabilities import CAPABILITIES
from clawband_connector.servicer import ConnectorServicer

BY_ID = {cap["capability_id"]: cap for cap in CAPABILITIES}


def test_every_capability_is_annotated():
    assert set(ANNOTATIONS) == set(BY_ID)
    for cap in CAPABILITIES:
        assert cap["effect"] in ("read", "write", "destructive"), cap["capability_id"]


def test_legacy_destructive_stays_destructive():
    for cap in CAPABILITIES:
        if cap.get("destructive") is True:
            assert cap["effect"] == "destructive", cap["capability_id"]


def test_no_scope_roles_or_scoped_params():
    assert SCOPE_ROLES == []
    for cap in CAPABILITIES:
        props = cap["parameter_schema"].get("properties", {})
        assert not any("x-scope" in p for p in props.values()), cap["capability_id"]


def test_team_id_is_not_a_scope():
    props = BY_ID["linear.create_issue"]["parameter_schema"]["properties"]
    assert "team_id" in props
    assert "x-scope" not in props["team_id"]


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
