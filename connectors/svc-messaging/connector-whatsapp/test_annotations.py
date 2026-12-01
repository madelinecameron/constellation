"""Tests for the WhatsApp effect and scope annotations."""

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


def test_scope_roles():
    assert [r["name"] for r in SCOPE_ROLES] == ["business_account", "phone_number"]
    assert not any(r["case_insensitive"] for r in SCOPE_ROLES)


def test_waba_and_phone_number_are_scoped_everywhere():
    for cap in CAPABILITIES:
        props = cap["parameter_schema"].get("properties", {})
        if "waba_id" in props:
            assert props["waba_id"].get("x-scope") == "business_account", cap[
                "capability_id"
            ]
        if "phone_number_id" in props:
            assert props["phone_number_id"].get("x-scope") == "phone_number", cap[
                "capability_id"
            ]


def test_recipient_is_not_a_scope():
    assert _scopes("whatsapp.send_text") == {"phone_number_id": "phone_number"}
    assert _scopes("whatsapp.block_users") == {"phone_number_id": "phone_number"}


def test_migration_source_is_mapped_too():
    assert _scopes("whatsapp.migrate_templates") == {
        "source_waba_id": "business_account",
        "waba_id": "business_account",
    }


def test_template_library_is_the_only_unscoped_tool():
    assert [c for c in BY_ID if BY_ID[c].get("unscoped")] == [
        "whatsapp.list_template_library"
    ]


def test_messages_and_settings_are_write():
    for cap_id in (
        "whatsapp.send_text",
        "whatsapp.send_template",
        "whatsapp.mark_read",
        "whatsapp.block_users",
        "whatsapp.archive_templates",
        "whatsapp.publish_flow",
    ):
        assert BY_ID[cap_id]["effect"] == "write", cap_id


def test_deletes_refunds_and_revocations_are_destructive():
    for cap_id in (
        "whatsapp.delete_template",
        "whatsapp.refund_payment",
        "whatsapp.remove_group_participants",
        "whatsapp.reset_group_invite_link",
        "whatsapp.deregister_phone_number",
        "whatsapp.deprecate_flow",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id
