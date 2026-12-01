"""Tests for the Anthropic effect and scope annotations."""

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


def test_servicer_accepts_annotations_and_roles():
    ConnectorServicer(object(), CAPABILITIES, scope_roles=SCOPE_ROLES)


def test_no_scope_roles_and_no_x_scope():
    assert SCOPE_ROLES == []
    for cap_id in BY_ID:
        assert _scopes(cap_id) == {}, cap_id


def test_agent_environment_id_is_not_a_scope():
    assert _scopes("anthropic.create_session") == {}


def test_model_catalog_and_token_count_are_unscoped():
    for cap_id in (
        "anthropic.list_models",
        "anthropic.get_model",
        "anthropic.count_tokens",
    ):
        assert BY_ID[cap_id].get("unscoped") is True, cap_id
        assert BY_ID[cap_id]["effect"] == "read", cap_id
    assert not BY_ID["anthropic.create_message"].get("unscoped")
    assert not BY_ID["anthropic.list_files"].get("unscoped")


def test_generation_and_sessions_are_write():
    for cap_id in (
        "anthropic.create_message",
        "anthropic.create_message_batch",
        "anthropic.create_session",
        "anthropic.send_session_events",
        "anthropic.pause_deployment",
        "anthropic.update_memory",
    ):
        assert BY_ID[cap_id]["effect"] == "write", cap_id
    assert BY_ID["anthropic.validate_vault_credential"]["effect"] == "read"


def test_permanent_archives_and_secret_changes_are_destructive():
    for cap_id in (
        "anthropic.delete_file",
        "anthropic.cancel_message_batch",
        "anthropic.archive_agent",
        "anthropic.archive_tunnel",
        "anthropic.rotate_tunnel_token",
        "anthropic.update_vault_credential",
        "anthropic.redact_memory_version",
        "anthropic.stop_environment_work",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id
