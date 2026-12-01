"""Tests for the ngrok effect and scope annotations."""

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


def test_no_roles_and_no_scopes():
    assert SCOPE_ROLES == []
    for cap in CAPABILITIES:
        props = cap["parameter_schema"].get("properties", {})
        assert not any("x-scope" in p for p in props.values()), cap["capability_id"]
        assert not cap.get("unscoped"), cap["capability_id"]


def test_reversible_changes_are_write():
    for cap_id in (
        "ngrok.create_reserved_domain",
        "ngrok.update_endpoint",
        "ngrok.add_ip_policy_rule",
        "ngrok.restart_agent",
        "ngrok.update_service_user",
    ):
        assert BY_ID[cap_id]["effect"] == "write", cap_id


def test_deletes_revocations_and_lockouts_are_destructive():
    for cap_id in (
        "ngrok.delete_api_key",
        "ngrok.delete_authtoken",
        "ngrok.stop_agent",
        "ngrok.update_secret",
        "ngrok.update_event_destination",
        "ngrok.create_ip_restriction",
        "ngrok.update_ip_restriction",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id


def test_servicer_accepts_annotations_and_roles():
    ConnectorServicer(object(), CAPABILITIES, scope_roles=SCOPE_ROLES)
