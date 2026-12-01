"""Tests for the n8n effect and scope annotations."""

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
    assert [r["name"] for r in SCOPE_ROLES] == ["project", "workflow", "data_table"]
    assert not any(r["case_insensitive"] for r in SCOPE_ROLES)


def test_workflow_project_and_table_params_are_scoped():
    expected = {
        "workflow_id": "workflow",
        "workflowId": "workflow",
        "project_id": "project",
        "projectId": "project",
        "data_table_id": "data_table",
    }
    for cap in CAPABILITIES:
        props = cap["parameter_schema"].get("properties", {})
        for name, role in expected.items():
            if name in props:
                assert props[name].get("x-scope") == role, (cap["capability_id"], name)


def test_transfer_scopes_destination_project():
    assert _scopes("n8n.transfer_workflow") == {
        "workflow_id": "workflow",
        "destinationProjectId": "project",
    }


def test_project_member_is_not_a_scope():
    for cap_id in ("n8n.change_project_user_role", "n8n.remove_project_user"):
        assert _scopes(cap_id) == {"project_id": "project"}


def test_static_catalogs_are_unscoped():
    unscoped = {c["capability_id"] for c in CAPABILITIES if c.get("unscoped")}
    assert unscoped == {
        "n8n.list_credentials_schemas",
        "n8n.discover_api",
        "n8n.list_log_streaming_event_types",
    }


def test_data_table_row_search_is_not_unscoped():
    assert not BY_ID["n8n.list_data_table_rows"].get("unscoped")
    assert _scopes("n8n.list_data_table_rows") == {"data_table_id": "data_table"}


def test_deletes_overwrites_and_git_pushes_are_destructive():
    for cap_id in (
        "n8n.delete_workflow",
        "n8n.transfer_workflow",
        "n8n.update_workflow_tags",
        "n8n.clear_data_table_rows",
        "n8n.update_data_table_rows",
        "n8n.push_source_control",
        "n8n.install_community_package",
        "n8n.update_ldap_config",
        "n8n.update_saml_config",
        "n8n.update_oidc_config",
        "n8n.update_credential",
        "n8n.replace_node_type_policy_attachments",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id


def test_reversible_changes_are_write():
    for cap_id in (
        "n8n.activate_workflow",
        "n8n.deactivate_workflow",
        "n8n.archive_workflow",
        "n8n.update_otel_settings",
        "n8n.upsert_data_table_row",
    ):
        assert BY_ID[cap_id]["effect"] == "write", cap_id
        assert "destructive" not in BY_ID[cap_id]


def test_servicer_accepts_annotations_and_roles():
    ConnectorServicer(object(), CAPABILITIES, scope_roles=SCOPE_ROLES)
