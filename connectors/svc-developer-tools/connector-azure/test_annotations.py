"""Tests for the Azure effect and scope annotations."""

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
    assert [r["name"] for r in SCOPE_ROLES] == [
        "subscription",
        "resource_group",
        "key_vault",
    ]
    assert all(r["case_insensitive"] for r in SCOPE_ROLES)


def test_subscription_resource_group_and_vault_params_are_scoped():
    roles = {
        "subscription_id": "subscription",
        "resource_group": "resource_group",
        "vault_uri": "key_vault",
    }
    for cap in CAPABILITIES:
        cid = cap["capability_id"]
        if cid == "azure.resource_graph.list_resources":
            continue
        props = cap["parameter_schema"].get("properties", {})
        for arg, role in roles.items():
            if arg in props:
                assert props[arg].get("x-scope") == role, (cid, arg)


def test_resource_group_tools_scope_name():
    assert _scopes("azure.resource_groups.delete") == {
        "subscription_id": "subscription",
        "name": "resource_group",
    }


def test_resource_names_inside_a_group_are_not_scopes():
    assert _scopes("azure.virtual_machines.delete") == {
        "subscription_id": "subscription",
        "resource_group": "resource_group",
    }


def test_resource_graph_search_is_not_scoped_or_unscoped():
    assert _scopes("azure.resource_graph.list_resources") == {}
    assert not BY_ID["azure.resource_graph.list_resources"].get("unscoped")


def test_tenant_is_unscoped():
    assert BY_ID["azure.get_tenant"].get("unscoped") is True


def test_deletes_purges_and_rotations_are_destructive():
    for cap_id in (
        "azure.resource_groups.delete",
        "azure.key_vault.purge_deleted_secret",
        "azure.storage_accounts.regenerate_key",
        "azure.rbac.delete_role_assignment",
        "azure.virtual_machines.reimage",
        "azure.resource_groups.update_tags",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id
    for cap_id in ("azure.virtual_machines.start", "azure.key_vault.set_secret"):
        assert BY_ID[cap_id]["effect"] == "write", cap_id


def test_servicer_accepts_annotations_and_roles():
    ConnectorServicer(object(), CAPABILITIES, scope_roles=SCOPE_ROLES)
