"""Tests for the Sentry effect and scope annotations."""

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


def test_scope_role_is_the_project():
    assert [r["name"] for r in SCOPE_ROLES] == ["project"]


def test_project_slug_is_scoped_everywhere():
    for cap_id, cap in BY_ID.items():
        if "project_slug" in cap["parameter_schema"].get("properties", {}):
            assert _scopes(cap_id).get("project_slug") == "project", cap_id


def test_release_file_changes_require_the_pinned_project():
    for cap_id in ("sentry.update_release_file", "sentry.delete_release_file"):
        schema = BY_ID[cap_id]["parameter_schema"]
        assert "project_slug" in schema["required"], cap_id
        assert schema["properties"]["project_slug"]["x-scope"] == "project", cap_id


def test_project_filter_args_are_scoped():
    assert _scopes("sentry.list_releases") == {"project": "project"}
    assert _scopes("sentry.create_monitor") == {"project": "project"}


def test_numeric_project_id_is_not_scoped():
    assert _scopes("sentry.get_profiling_chunks") == {}


def test_team_and_member_targets_are_not_scopes():
    assert _scopes("sentry.add_member_to_team") == {}
    assert _scopes("sentry.remove_project_team") == {"project_slug": "project"}


def test_unscoped_tools():
    assert BY_ID["sentry.list_seer_models"].get("unscoped") is True
    for cap_id in ("sentry.search_events", "sentry.list_organization_issues"):
        assert not BY_ID[cap_id].get("unscoped"), cap_id


def test_deletes_and_overwrites_are_destructive():
    for cap_id in (
        "sentry.delete_project",
        "sentry.delete_issue",
        "sentry.remove_member_from_team",
        "sentry.update_dashboard",
        "sentry.create_replay_deletion_job",
        "sentry.update_organization",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id


def test_reversible_changes_are_write():
    for cap_id in (
        "sentry.update_issue",
        "sentry.add_issue_comment",
        "sentry.create_project",
        "sentry.disable_spike_protection",
    ):
        assert BY_ID[cap_id]["effect"] == "write", cap_id
