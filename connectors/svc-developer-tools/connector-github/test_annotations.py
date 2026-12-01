"""Tests for the GitHub effect and scope annotations."""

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


def test_scope_roles_are_case_insensitive():
    assert [r["name"] for r in SCOPE_ROLES] == ["account", "repository"]
    assert all(r["case_insensitive"] for r in SCOPE_ROLES)


def test_owner_and_repo_params_are_scoped():
    for cap in CAPABILITIES:
        props = cap["parameter_schema"].get("properties", {})
        if "owner" in props:
            assert props["owner"].get("x-scope") == "account", cap["capability_id"]
        if "repo" in props:
            assert props["repo"].get("x-scope") == "repository", cap["capability_id"]


def test_shared_property_fragments_are_not_mutated():
    import capabilities

    assert "x-scope" not in capabilities._OWNER
    assert "x-scope" not in capabilities._REPO


def test_rate_limit_is_unscoped():
    assert BY_ID["github.get_rate_limit"].get("unscoped") is True


def test_search_issues_is_scoped_but_has_no_scope_param():
    assert not BY_ID["github.search_issues"].get("unscoped")
    assert _scopes("github.search_issues") == {}


def test_list_repos_scopes_org_and_username_as_account():
    assert _scopes("github.list_repos") == {"org": "account", "username": "account"}


def test_collaborator_username_is_not_a_scope():
    for cap_id in ("github.check_collaborator", "github.add_collaborator"):
        assert "username" not in _scopes(cap_id)
        assert _scopes(cap_id) == {"owner": "account", "repo": "repository"}


def test_servicer_accepts_annotations_and_roles():
    ConnectorServicer(object(), CAPABILITIES, scope_roles=SCOPE_ROLES)


def test_ref_rewrites_and_revocations_are_destructive():
    for cap_id in (
        "github.update_refs",
        "github.update_git_ref",
        "github.cancel_copilot_seat_assignment_for_users",
        "github.cancel_copilot_seat_assignment_for_teams",
        "github.cancel_org_invitation",
        "github.cancel_sponsorship",
        "github.disable_deployment_protection_rule",
        "github.convert_org_member_to_outside_collaborator",
        "github.set_issue_labels",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id


def test_user_billing_summary_scopes_only_username():
    assert _scopes("github.get_user_billing_usage_summary") == {"username": "account"}


def test_search_topics_is_unscoped():
    assert BY_ID["github.search_topics"].get("unscoped") is True
    assert _scopes("github.search_topics") == {}
