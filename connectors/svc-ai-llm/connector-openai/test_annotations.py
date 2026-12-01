"""Tests for the OpenAI effect and scope annotations."""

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


def test_no_scope_roles_and_no_scoped_params():
    assert SCOPE_ROLES == []
    for cap_id in BY_ID:
        assert _scopes(cap_id) == {}, cap_id


def test_end_user_and_environment_ids_are_not_scopes():
    assert "user" not in _scopes("openai.list_chatkit_threads")
    assert "environment_id" not in _scopes("openai.get_agent_environment")


def test_static_catalogs_are_unscoped():
    for cap_id in ("openai.list_webhook_event_types", "openai.validate_grader"):
        assert BY_ID[cap_id].get("unscoped") is True, cap_id


def test_search_and_models_are_not_unscoped():
    assert not BY_ID["openai.search_vector_store"].get("unscoped")
    assert not BY_ID["openai.list_models"].get("unscoped")


def test_billable_generation_is_write():
    for cap_id in (
        "openai.chat_completion",
        "openai.create_response",
        "openai.create_embedding",
        "openai.create_image",
    ):
        assert BY_ID[cap_id]["effect"] == "write", cap_id


def test_deletes_cancels_and_secret_changes_are_destructive():
    for cap_id in (
        "openai.delete_file",
        "openai.cancel_fine_tuning_job",
        "openai.cancel_chatkit_session",
        "openai.rotate_webhook_endpoint_secret",
        "openai.update_vault_credential",
        "openai.update_chat_completion",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id


def test_servicer_accepts_annotations_and_roles():
    ConnectorServicer(object(), CAPABILITIES, scope_roles=SCOPE_ROLES)
