"""Tests for the Okta effect and scope annotations."""

import re

from annotations import ANNOTATIONS, SCOPE_ROLES
from capabilities import CAPABILITIES
from constellation_connector.servicer import ConnectorServicer

BY_ID = {cap["capability_id"]: cap for cap in CAPABILITIES}

ROLE_TARGET_APP = re.compile(
    r"okta\.(un)?assign_(user|group|client)_role_app_instance_target$"
)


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


def test_scope_roles_are_case_sensitive():
    assert [r["name"] for r in SCOPE_ROLES] == [
        "application",
        "group",
        "authorization_server",
    ]
    assert not any(r["case_insensitive"] for r in SCOPE_ROLES)


def test_place_arguments_are_scoped_everywhere():
    expected = {
        "app_id": "application",
        "directory_app_id": "application",
        "group_id": "group",
        "sourceGroupId": "group",
        "auth_server_id": "authorization_server",
    }
    for cap in CAPABILITIES:
        cap_id = cap["capability_id"]
        props = cap["parameter_schema"].get("properties", {})
        for arg, role in expected.items():
            if arg not in props:
                continue
            if arg == "app_id" and ROLE_TARGET_APP.match(cap_id):
                assert "x-scope" not in props[arg], cap_id
            else:
                assert props[arg].get("x-scope") == role, (cap_id, arg)


def test_app_group_assignment_scopes_both():
    assert _scopes("okta.assign_group_to_application") == {
        "app_id": "application",
        "group_id": "group",
    }


def test_key_clone_scopes_source_and_target_app():
    assert _scopes("okta.clone_application_key") == {
        "app_id": "application",
        "targetAid": "application",
    }


def test_users_and_role_targets_are_not_scoped():
    assert _scopes("okta.add_user_to_group") == {"group_id": "group"}
    assert _scopes("okta.get_user") == {}
    assert _scopes("okta.assign_user_role_app_instance_target") == {}
    assert _scopes("okta.assign_group_role_group_target") == {"group_id": "group"}


def test_only_public_metadata_and_own_profile_are_unscoped():
    unscoped = {cap_id for cap_id, cap in BY_ID.items() if cap.get("unscoped")}
    assert unscoped == {
        "okta.get_me",
        "okta.get_org_metadata",
        "okta.get_ssf_configuration",
        "okta.get_well_known_apple_app_site_association",
        "okta.get_well_known_assetlinks",
        "okta.get_well_known_webauthn",
    }


def test_org_wide_lists_and_search_are_not_unscoped():
    for cap_id in ("okta.list_users", "okta.list_applications", "okta.search_applications"):
        assert not BY_ID[cap_id].get("unscoped"), cap_id
        assert _scopes(cap_id) == {}, cap_id


def test_irreversible_calls_are_destructive():
    for cap_id in (
        "okta.deactivate_user",
        "okta.deactivate_device",
        "okta.delete_user",
        "okta.reset_user_factors",
        "okta.rotate_authorization_server_keys",
        "okta.revoke_user_sessions",
        "okta.replace_user",
        "okta.invoke_directory_remote_script",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id


def test_reversible_deactivation_is_write():
    for cap_id in ("okta.deactivate_application", "okta.deactivate_policy"):
        assert BY_ID[cap_id]["effect"] == "write", cap_id
        assert "destructive" not in BY_ID[cap_id], cap_id


def test_servicer_accepts_annotations_and_roles():
    ConnectorServicer(object(), CAPABILITIES, scope_roles=SCOPE_ROLES)
