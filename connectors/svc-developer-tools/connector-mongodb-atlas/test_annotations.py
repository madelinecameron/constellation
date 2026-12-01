"""Tests for the MongoDB Atlas effect and scope annotations."""

from annotations import ANNOTATIONS, SCOPE_ROLES
from capabilities import CAPABILITIES
from constellation_connector.servicer import ConnectorServicer

BY_ID = {cap["capability_id"]: cap for cap in CAPABILITIES}


def _scopes(cap_id):
    props = BY_ID[cap_id]["parameter_schema"].get("properties", {})
    return {name: p["x-scope"] for name, p in props.items() if "x-scope" in p}


def _effects(effect):
    return {cid for cid, cap in BY_ID.items() if cap["effect"] == effect}


def test_every_capability_is_annotated():
    assert set(ANNOTATIONS) == set(BY_ID)
    assert list(ANNOTATIONS) == sorted(ANNOTATIONS)
    for cap in CAPABILITIES:
        assert cap["effect"] in ("read", "write", "destructive"), cap["capability_id"]


def test_legacy_destructive_stays_destructive():
    for cap in CAPABILITIES:
        if cap.get("destructive") is True:
            assert cap["effect"] == "destructive", cap["capability_id"]


def test_servicer_accepts_annotations_and_roles():
    ConnectorServicer(object(), CAPABILITIES, scope_roles=SCOPE_ROLES)


def test_scope_roles():
    assert [r["name"] for r in SCOPE_ROLES] == ["organization", "project", "cluster"]
    assert not any(r["case_insensitive"] for r in SCOPE_ROLES)


def test_org_project_and_cluster_params_are_scoped():
    roles = {"org_id": "organization", "group_id": "project", "cluster_name": "cluster"}
    for cap in CAPABILITIES:
        props = cap["parameter_schema"].get("properties", {})
        for name, role in roles.items():
            if name in props:
                assert props[name].get("x-scope") == role, cap["capability_id"]


def test_flex_cluster_name_is_scoped_except_on_create():
    assert _scopes("mongodb_atlas.delete_flex_cluster") == {
        "group_id": "project",
        "name": "cluster",
    }
    assert _scopes("mongodb_atlas.create_flex_cluster") == {"group_id": "project"}


def test_restore_scopes_source_and_target():
    assert _scopes("mongodb_atlas.restore_snapshot") == {
        "cluster_name": "cluster",
        "group_id": "project",
        "target_cluster_name": "cluster",
        "target_group_id": "project",
    }


def test_users_are_targets_not_scopes():
    assert _scopes("mongodb_atlas.remove_org_user") == {"org_id": "organization"}
    assert _scopes("mongodb_atlas.delete_database_user") == {"group_id": "project"}


def test_unscoped_tools():
    assert BY_ID["mongodb_atlas.get_system_status"].get("unscoped") is True
    assert not BY_ID["mongodb_atlas.list_all_clusters"].get("unscoped")
    assert not BY_ID["mongodb_atlas.list_organizations"].get("unscoped")
    assert not BY_ID["mongodb_atlas.get_authenticated_user"].get("unscoped")


def test_data_loss_and_access_changes_are_destructive():
    for cap_id in (
        "mongodb_atlas.delete_cluster",
        "mongodb_atlas.restore_snapshot",
        "mongodb_atlas.cutover_live_migration",
        "mongodb_atlas.migrate_project",
        "mongodb_atlas.update_database_user",
        "mongodb_atlas.update_org_user",
        "mongodb_atlas.revoke_mongodb_employee_access",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id


def test_reversible_operations_are_write():
    for cap_id in (
        "mongodb_atlas.pause_cluster",
        "mongodb_atlas.resume_cluster",
        "mongodb_atlas.take_snapshot",
        "mongodb_atlas.create_invoice_report",
        "mongodb_atlas.revoke_identity_provider_jwks",
    ):
        assert BY_ID[cap_id]["effect"] == "write", cap_id
        assert "destructive" not in BY_ID[cap_id], cap_id
