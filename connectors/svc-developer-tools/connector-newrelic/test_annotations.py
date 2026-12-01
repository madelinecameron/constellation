"""Tests for the New Relic effect and scope annotations."""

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


def test_no_scope_roles_because_account_ids_are_integers():
    assert SCOPE_ROLES == []
    assert BY_ID["newrelic.dashboards.list"]["parameter_schema"]["properties"][
        "account_id"
    ]["type"] == "integer"
    for cap_id in BY_ID:
        assert _scopes(cap_id) == {}, cap_id


def test_own_user_and_grok_test_are_unscoped():
    assert BY_ID["newrelic.get_user"].get("unscoped") is True
    assert BY_ID["newrelic.logs.test_grok"].get("unscoped") is True
    assert not BY_ID["newrelic.entities.search"].get("unscoped")


def test_queries_are_read():
    for cap_id in ("newrelic.nrql.query", "newrelic.logs.test_grok"):
        assert BY_ID[cap_id]["effect"] == "read", cap_id


def test_deletes_replacements_and_revocations_are_destructive():
    for cap_id in (
        "newrelic.dashboards.delete",
        "newrelic.dashboards.update",
        "newrelic.pathpoint.update_flow",
        "newrelic.entities.replace_tags",
        "newrelic.users.revoke_access",
        "newrelic.accounts.cancel",
        "newrelic.cloud.unlink_account",
        "newrelic.synthetics.purge_private_location_queue",
        "newrelic.data_management.create_pipeline_cloud_rule",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id


def test_reversible_changes_are_write():
    for cap_id in (
        "newrelic.dashboards.create",
        "newrelic.alerts.resolve_issue",
        "newrelic.dashboards.undelete",
        "newrelic.collections.remove_members",
        "newrelic.users.grant_access",
    ):
        assert BY_ID[cap_id]["effect"] == "write", cap_id


def test_servicer_accepts_annotations_and_roles():
    ConnectorServicer(object(), CAPABILITIES, scope_roles=SCOPE_ROLES)
