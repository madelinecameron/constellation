"""Tests for the Snyk effect and scope annotations."""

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
    assert [r["name"] for r in SCOPE_ROLES] == ["tenant", "group", "organization"]


def test_org_group_and_tenant_ids_are_scoped():
    roles = {"org_id": "organization", "group_id": "group", "tenant_id": "tenant"}
    for cap in CAPABILITIES:
        props = cap["parameter_schema"].get("properties", {})
        for param, role in roles.items():
            if props.get(param, {}).get("type") == "string":
                assert props[param].get("x-scope") == role, cap["capability_id"]


def test_move_project_scopes_both_orgs():
    assert _scopes("snyk.move_project") == {"org_id": "organization", "target_org_id": "organization"}
    assert BY_ID["snyk.move_project"]["effect"] == "destructive"


def test_member_and_owner_are_targets_not_scopes():
    assert _scopes("snyk.create_org_membership") == {"org_id": "organization"}
    assert _scopes("snyk.update_project") == {"org_id": "organization"}


def test_only_the_caller_identity_is_unscoped():
    assert [c for c, cap in BY_ID.items() if cap.get("unscoped")] == ["snyk.get_self"]
    assert not BY_ID["snyk.search_group_assets"].get("unscoped")
    assert _scopes("snyk.search_group_assets") == {"group_id": "group"}


def test_deletes_moves_and_list_replacements_are_destructive():
    for cap_id in (
        "snyk.delete_org",
        "snyk.bulk_delete_projects",
        "snyk.replace_ignores",
        "snyk.remove_org_member",
        "snyk.revoke_self_app",
        "snyk.switch_integration_broker_token",
        "snyk.update_integration",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id


def test_tests_and_dry_runs_are_reads():
    for cap_id in (
        "snyk.test_manifest",
        "snyk.test_dep_graph",
        "snyk.create_container_import_dry_run",
        "snyk.generate_cloud_permissions",
    ):
        assert BY_ID[cap_id]["effect"] == "read", cap_id
    assert BY_ID["snyk.monitor_dep_graph"]["effect"] == "write"
    assert BY_ID["snyk.update_org_inventory_assets"]["effect"] == "write"


def test_servicer_accepts_annotations_and_roles():
    ConnectorServicer(object(), CAPABILITIES, scope_roles=SCOPE_ROLES)
