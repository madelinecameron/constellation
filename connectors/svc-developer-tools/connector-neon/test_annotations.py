"""Tests for the Neon effect and scope annotations."""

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
    assert [r["name"] for r in SCOPE_ROLES] == ["organization", "project", "branch"]
    assert not any(r["case_insensitive"] for r in SCOPE_ROLES)


def test_project_branch_and_org_params_are_scoped():
    expected = {"project_id": "project", "branch_id": "branch", "org_id": "organization"}
    for cap in CAPABILITIES:
        props = cap["parameter_schema"].get("properties", {})
        for name, role in expected.items():
            if name in props:
                assert props[name].get("x-scope") == role, (cap["capability_id"], name)


def test_connection_uri_requires_the_pinned_branch():
    schema = BY_ID["neon.get_connection_uri"]["parameter_schema"]
    assert "branch_id" in schema["required"]
    assert schema["properties"]["branch_id"]["x-scope"] == "branch"


def test_shared_property_fragments_are_not_mutated():
    import capabilities

    assert "x-scope" not in capabilities._PROJECT_ID


def test_second_branch_and_org_args_are_scoped():
    assert _scopes("neon.restore_branch") == {
        "project_id": "project",
        "branch_id": "branch",
        "source_branch_id": "branch",
    }
    assert _scopes("neon.transfer_projects") == {
        "source_org_id": "organization",
        "destination_org_id": "organization",
    }


def test_member_and_email_targets_are_not_scoped():
    assert _scopes("neon.remove_org_member") == {"org_id": "organization"}
    assert _scopes("neon.grant_project_permission") == {"project_id": "project"}


def test_token_owner_lookups_are_unscoped():
    unscoped = {c["capability_id"] for c in CAPABILITIES if c.get("unscoped")}
    assert unscoped == {"neon.get_current_user", "neon.get_auth_details"}


def test_shared_projects_listing_is_not_unscoped():
    assert not BY_ID["neon.list_shared_projects"].get("unscoped")


def test_deletes_rewinds_and_revocations_are_destructive():
    for cap_id in (
        "neon.delete_project",
        "neon.restore_branch",
        "neon.reset_role_password",
        "neon.revoke_api_key",
        "neon.transfer_projects",
        "neon.rotate_credential",
        "neon.delete_spending_limit",
        "neon.set_neon_auth_user_roles",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id


def test_reversible_changes_are_write():
    for cap_id in (
        "neon.create_branch",
        "neon.set_default_branch",
        "neon.suspend_endpoint",
        "neon.recover_project",
    ):
        assert BY_ID[cap_id]["effect"] == "write", cap_id
        assert "destructive" not in BY_ID[cap_id]


def test_servicer_accepts_annotations_and_roles():
    ConnectorServicer(object(), CAPABILITIES, scope_roles=SCOPE_ROLES)
