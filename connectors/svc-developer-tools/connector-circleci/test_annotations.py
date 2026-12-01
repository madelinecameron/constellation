"""Tests for the CircleCI effect and scope annotations."""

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
    assert [r["name"] for r in SCOPE_ROLES] == ["organization", "project"]
    assert all(r["case_insensitive"] for r in SCOPE_ROLES)


def test_project_slug_is_scoped_where_the_call_acts():
    assert _scopes("circleci.list_pipelines") == {"project_slug": "project"}
    assert _scopes("circleci.set_project_env_var") == {"project_slug": "project"}
    assert _scopes("circleci.list_url_orb_allow_list") == {"org_slug": "organization"}
    for cap_id in ("circleci.list_contexts", "circleci.create_context"):
        assert _scopes(cap_id) == {
            "owner_id": "organization",
            "owner_slug": "organization",
        }, cap_id


def test_schedule_lookup_helper_slug_is_not_a_scope():
    for cap_id in ("circleci.get_schedule", "circleci.delete_schedule"):
        assert _scopes(cap_id) == {}


def test_targets_are_not_scoped():
    assert "user_id" not in _scopes("circleci.get_user")
    assert _scopes("circleci.set_context_env_var") == {}


def test_me_is_unscoped():
    assert BY_ID["circleci.get_me"].get("unscoped") is True
    assert not BY_ID["circleci.list_followed_projects"].get("unscoped")


def test_overwrites_and_deletes_are_destructive():
    for cap_id in (
        "circleci.delete_project",
        "circleci.delete_organization",
        "circleci.set_project_env_var",
        "circleci.set_context_env_var",
        "circleci.create_policy_bundle",
        "circleci.update_webhook",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id


def test_run_control_is_write():
    for cap_id in (
        "circleci.trigger_pipeline",
        "circleci.rerun_workflow",
        "circleci.cancel_workflow",
        "circleci.cancel_job",
        "circleci.approve_job",
        "circleci.rollback_project",
    ):
        assert BY_ID[cap_id]["effect"] == "write", cap_id
    assert BY_ID["circleci.make_policy_decision"]["effect"] == "read"


def test_servicer_accepts_annotations_and_roles():
    ConnectorServicer(object(), CAPABILITIES, scope_roles=SCOPE_ROLES)
