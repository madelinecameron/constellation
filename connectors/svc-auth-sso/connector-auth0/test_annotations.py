"""Tests for the Auth0 effect and scope annotations."""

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


def test_scope_roles_are_case_sensitive_ids():
    assert [r["name"] for r in SCOPE_ROLES] == ["organization", "connection"]
    assert not any(r["case_insensitive"] for r in SCOPE_ROLES)


def test_organization_and_connection_ids_are_scoped():
    for cap in CAPABILITIES:
        props = cap["parameter_schema"].get("properties", {})
        if props.get("organization_id", {}).get("type") == "string":
            assert props["organization_id"].get("x-scope") == "organization", cap["capability_id"]
        if props.get("connection_id", {}).get("type") == "string":
            assert props["connection_id"].get("x-scope") == "connection", cap["capability_id"]


def test_organization_connection_tools_carry_both_roles():
    assert _scopes("auth0.add_organization_connection") == {
        "organization_id": "organization",
        "connection_id": "connection",
    }


def test_targets_and_names_are_not_scoped():
    assert _scopes("auth0.remove_organization_members") == {"organization_id": "organization"}
    assert _scopes("auth0.list_users") == {}
    assert _scopes("auth0.get_organization_by_name") == {}
    assert _scopes("auth0.delete_user") == {}


def test_static_catalogs_are_unscoped():
    unscoped = {cap_id for cap_id, cap in BY_ID.items() if cap.get("unscoped")}
    assert unscoped == {
        "auth0.list_action_triggers",
        "auth0.list_connection_profile_templates",
        "auth0.get_connection_profile_template",
        "auth0.list_user_attribute_profile_templates",
        "auth0.get_user_attribute_profile_template",
    }


def test_search_and_tenant_settings_are_not_unscoped():
    for cap_id in ("auth0.list_users", "auth0.search_organizations", "auth0.list_logs"):
        assert not BY_ID[cap_id].get("unscoped"), cap_id


def test_removals_and_replacements_are_destructive():
    for cap_id in (
        "auth0.delete_organization",
        "auth0.remove_organization_members",
        "auth0.rotate_client_secret",
        "auth0.update_trigger_bindings",
        "auth0.update_scim_configuration",
        "auth0.start_directory_synchronization",
        "auth0.set_universal_login_template",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id


def test_grants_and_updates_are_write():
    for cap_id in ("auth0.create_user", "auth0.update_user", "auth0.assign_roles_to_user"):
        assert BY_ID[cap_id]["effect"] == "write", cap_id
        assert "destructive" not in BY_ID[cap_id], cap_id


def test_servicer_accepts_annotations_and_roles():
    ConnectorServicer(object(), CAPABILITIES, scope_roles=SCOPE_ROLES)
