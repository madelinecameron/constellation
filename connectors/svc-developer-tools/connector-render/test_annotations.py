"""Tests for the Render effect and scope annotations."""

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


def test_scope_roles_are_ids_and_case_sensitive():
    assert [r["name"] for r in SCOPE_ROLES] == ["workspace", "service"]
    assert not any(r["case_insensitive"] for r in SCOPE_ROLES)


def test_service_id_params_are_scoped():
    for cap in CAPABILITIES:
        props = cap["parameter_schema"].get("properties", {})
        if "service_id" in props:
            assert props["service_id"].get("x-scope") == "service", cap["capability_id"]


def test_shared_property_fragments_are_not_mutated():
    import capabilities

    assert "x-scope" not in capabilities._SERVICE_REF
    assert "x-scope" not in capabilities._OWNER_REF


def test_workspace_filter_is_scoped():
    assert _scopes("render.list_services") == {"ownerId": "workspace"}
    assert _scopes("render.fetch_logs") == {"owner_id": "workspace"}


def test_metric_resource_cannot_bypass_the_service_pin():
    assert _scopes("render.get_metrics") == {}
    assert _scopes("render.list_metric_filter_values") == {
        "resource": "service",
        "service": "service",
    }


def test_member_to_remove_is_not_a_scope():
    assert _scopes("render.remove_owner_member") == {"owner_id": "workspace"}


def test_token_owner_profile_is_unscoped():
    assert BY_ID["render.get_user"].get("unscoped") is True
    assert not BY_ID["render.list_owners"].get("unscoped")


def test_servicer_accepts_annotations_and_roles():
    ConnectorServicer(object(), CAPABILITIES, scope_roles=SCOPE_ROLES)


def test_deletes_and_full_replacements_are_destructive():
    for cap_id in (
        "render.delete_service",
        "render.update_env_vars",
        "render.update_secret_files",
        "render.replace_routes",
        "render.purge_cache",
        "render.restore_disk_snapshot",
        "render.remove_owner_member",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id


def test_reversible_changes_are_write():
    for cap_id in (
        "render.suspend_service",
        "render.resume_service",
        "render.set_env_var",
        "render.trigger_deploy",
    ):
        assert BY_ID[cap_id]["effect"] == "write", cap_id
