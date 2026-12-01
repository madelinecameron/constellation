"""Tests for the Doppler effect and scope annotations."""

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
    assert [r["name"] for r in SCOPE_ROLES] == ["project", "config"]


def test_project_and_config_params_are_scoped():
    for cap in CAPABILITIES:
        props = cap["parameter_schema"].get("properties", {})
        if "project" in props:
            assert props["project"].get("x-scope") == "project", cap["capability_id"]
        if "config" in props:
            assert props["config"].get("x-scope") == "config", cap["capability_id"]


def test_get_secret_scopes_project_and_config():
    assert _scopes("doppler.get_secret") == {"project": "project", "config": "config"}


def test_project_member_is_a_target_not_a_scope():
    assert _scopes("doppler.add_project_member") == {"project": "project"}
    assert _scopes("doppler.add_group_member") == {}


def test_metadata_and_permission_catalogs_are_unscoped():
    for cap_id in (
        "doppler.get_me",
        "doppler.list_workplace",
        "doppler.list_project_permissions",
        "doppler.list_workplace_permissions",
    ):
        assert BY_ID[cap_id].get("unscoped") is True, cap_id
        assert _scopes(cap_id) == {}
    assert not BY_ID["doppler.list_projects"].get("unscoped")


def test_secret_overwrites_and_revocations_are_destructive():
    for cap_id in (
        "doppler.update_secrets",
        "doppler.change_secrets",
        "doppler.rollback_config_log",
        "doppler.set_config_inherits",
        "doppler.create_sync",
        "doppler.revoke_token",
        "doppler.delete_service_token",
        "doppler.remove_project_member",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id


def test_reversible_changes_are_write():
    for cap_id in ("doppler.lock_config", "doppler.unlock_config", "doppler.disable_webhook"):
        assert BY_ID[cap_id]["effect"] == "write", cap_id


def test_servicer_accepts_annotations_and_roles():
    ConnectorServicer(object(), CAPABILITIES, scope_roles=SCOPE_ROLES)
