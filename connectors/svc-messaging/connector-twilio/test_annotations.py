"""Tests for the Twilio effect and scope annotations."""

from annotations import ANNOTATIONS, SCOPE_ROLES
from capabilities import CAPABILITIES
from constellation_connector.servicer import ConnectorServicer

BY_ID = {cap["capability_id"]: cap for cap in CAPABILITIES}

SERVICE_ARGS = ("service_sid", "chat_service_sid", "messaging_service_sid", "verify_service_sid")

UNPINNABLE_SERVICE_ARGS = {
    "twilio.send_sms",
    "twilio.send_whatsapp",
    "twilio.send_content_message",
    "twilio.list_verification_attempts",
    "twilio.get_verification_attempts_summary",
    "twilio.list_intelligence_transcripts",
    "twilio.create_conversation",
    "twilio.update_conversation",
    "twilio.create_conversation_with_participants",
    "twilio.update_flex_flow",
}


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


def test_scope_roles_are_case_sensitive():
    assert [r["name"] for r in SCOPE_ROLES] == ["service", "workspace"]
    assert not any(r["case_insensitive"] for r in SCOPE_ROLES)


def test_service_and_workspace_params_are_scoped():
    for cap in CAPABILITIES:
        props = cap["parameter_schema"].get("properties", {})
        for name in SERVICE_ARGS:
            if name in props and cap["capability_id"] not in UNPINNABLE_SERVICE_ARGS:
                assert props[name].get("x-scope") == "service", cap["capability_id"]
        if "workspace_sid" in props:
            assert props["workspace_sid"].get("x-scope") == "workspace", cap["capability_id"]


def test_optional_service_args_that_can_be_bypassed_are_not_scopes():
    for cap_id in UNPINNABLE_SERVICE_ARGS:
        assert _scopes(cap_id) == {}, cap_id
    assert BY_ID["twilio.send_sms"]["effect"] == "write"


def test_verify_messaging_configuration_scopes_both_services():
    assert _scopes("twilio.create_verify_messaging_configuration") == {
        "service_sid": "service",
        "messaging_service_sid": "service",
    }


def test_settings_pointing_at_other_services_are_not_scopes():
    assert "whatsapp_msg_service_sid" not in _scopes("twilio.create_verify_service")
    assert "default_chat_service_sid" not in _scopes("twilio.update_conversations_configuration")


def test_account_sid_is_not_a_scope():
    assert _scopes("twilio.update_phone_number") == {}
    assert _scopes("twilio.get_account") == {}


def test_static_catalogs_are_unscoped():
    for cap_id in ("twilio.list_voice_pricing_countries", "twilio.search_available_phone_numbers"):
        assert BY_ID[cap_id].get("unscoped") is True, cap_id


def test_account_reads_and_lookups_are_not_unscoped():
    for cap_id in ("twilio.list_messages", "twilio.lookup_number", "twilio.search_knowledge_base"):
        assert not BY_ID[cap_id].get("unscoped"), cap_id


def test_servicer_accepts_annotations_and_roles():
    ConnectorServicer(object(), CAPABILITIES, scope_roles=SCOPE_ROLES)


def test_money_movement_and_live_session_ends_are_destructive():
    for cap_id in (
        "twilio.purchase_phone_number",
        "twilio.release_phone_number",
        "twilio.start_call_payment",
        "twilio.update_account",
        "twilio.update_call",
        "twilio.update_conference",
        "twilio.update_video_room",
        "twilio.delete_verify_service",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id
