"""Tests for the Datadog effect and scope annotations."""

from annotations import ANNOTATIONS, SCOPE_ROLES
from capabilities import CAPABILITIES
from constellation_connector.servicer import ConnectorServicer

BY_ID = {cap["capability_id"]: cap for cap in CAPABILITIES}


def test_every_capability_is_annotated():
    assert set(ANNOTATIONS) == set(BY_ID)
    for cap in CAPABILITIES:
        assert cap["effect"] in ("read", "write", "destructive"), cap["capability_id"]


def test_legacy_destructive_stays_destructive():
    for cap in CAPABILITIES:
        if cap.get("destructive") is True:
            assert cap["effect"] == "destructive", cap["capability_id"]


def test_one_org_per_key_so_no_scope_roles():
    assert SCOPE_ROLES == []
    for cap in CAPABILITIES:
        props = cap["parameter_schema"].get("properties", {})
        assert not any("x-scope" in p for p in props.values()), cap["capability_id"]


def test_target_ids_are_not_scoped():
    for cap_id, arg in (
        ("datadog.teams.add_member", "user_id"),
        ("datadog.aws_integration.create_aws_event_bridge_source", "account_id"),
    ):
        props = BY_ID[cap_id]["parameter_schema"]["properties"]
        assert arg in props
        assert "x-scope" not in props[arg]


def test_static_catalogs_are_unscoped():
    for cap_id in (
        "datadog.validate",
        "datadog.keys.validate",
        "datadog.ip_ranges.get_ip_ranges",
        "datadog.aws_integration.list_aws_namespaces",
        "datadog.users.get_current",
    ):
        assert BY_ID[cap_id].get("unscoped") is True, cap_id


def test_org_data_is_not_unscoped():
    for cap_id in (
        "datadog.logs.search",
        "datadog.roles.list_all_permissions",
        "datadog.integrations.list_integrations",
        "datadog.product_catalog.list_sk_us",
    ):
        assert not BY_ID[cap_id].get("unscoped"), cap_id


def test_deletes_revocations_and_list_replacements_are_destructive():
    for cap_id in (
        "datadog.monitors.delete",
        "datadog.downtimes.cancel",
        "datadog.keys.revoke_personal_access_token",
        "datadog.restriction_policies.update",
        "datadog.org.update_ip_allowlist",
        "datadog.hosts.update_tags",
        "datadog.users.disable",
        "datadog.data_deletion.create_request",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id


def test_reversible_changes_and_submissions_are_write():
    for cap_id in (
        "datadog.monitors.create",
        "datadog.monitors.update",
        "datadog.hosts.mute",
        "datadog.synthetics.trigger",
        "datadog.metrics.submit",
        "datadog.events.create",
    ):
        assert BY_ID[cap_id]["effect"] == "write", cap_id


def test_queries_and_validations_are_read():
    for cap_id in (
        "datadog.monitors.validate",
        "datadog.ddsql.execute_tabular_query",
        "datadog.reference_tables.batch_rows_query",
    ):
        assert BY_ID[cap_id]["effect"] == "read", cap_id


def test_servicer_accepts_annotations_and_roles():
    ConnectorServicer(object(), CAPABILITIES, scope_roles=SCOPE_ROLES)
