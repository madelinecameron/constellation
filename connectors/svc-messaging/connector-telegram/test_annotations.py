"""Tests for the Telegram effect and scope annotations."""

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
    assert [r["name"] for r in SCOPE_ROLES] == ["chat"]


def test_string_chat_ids_are_scoped():
    for cap in CAPABILITIES:
        props = cap["parameter_schema"].get("properties", {})
        for name in ("chat_id", "from_chat_id"):
            if props.get(name, {}).get("type") == "string":
                assert props[name].get("x-scope") == "chat", cap["capability_id"]


def test_forward_scopes_source_and_destination_chat():
    assert _scopes("telegram.forward_message") == {
        "chat_id": "chat",
        "from_chat_id": "chat",
    }


def test_member_is_not_a_scope():
    assert _scopes("telegram.ban_chat_member") == {"chat_id": "chat"}
    assert _scopes("telegram.promote_chat_member") == {"chat_id": "chat"}


def test_bot_profile_reads_are_unscoped():
    for cap_id in ("telegram.get_me", "telegram.get_my_commands"):
        assert BY_ID[cap_id].get("unscoped") is True, cap_id


def test_updates_are_not_unscoped():
    assert not BY_ID["telegram.get_updates"].get("unscoped")


def test_sends_are_write():
    for cap_id in ("telegram.send_message", "telegram.send_photo", "telegram.copy_message"):
        assert BY_ID[cap_id]["effect"] == "write", cap_id


def test_deletes_and_star_movements_are_destructive():
    for cap_id in (
        "telegram.delete_message",
        "telegram.ban_chat_member",
        "telegram.revoke_chat_invite_link",
        "telegram.export_chat_invite_link",
        "telegram.refund_star_payment",
        "telegram.transfer_business_account_stars",
        "telegram.send_gift",
        "telegram.leave_chat",
        "telegram.set_webhook",
        "telegram.delete_webhook",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id


def test_servicer_accepts_annotations_and_roles():
    ConnectorServicer(object(), CAPABILITIES, scope_roles=SCOPE_ROLES)


def test_scoped_chat_ids_are_strings():
    for cap in CAPABILITIES:
        for name, prop in cap["parameter_schema"].get("properties", {}).items():
            if "x-scope" in prop:
                assert prop["type"] == "string", (cap["capability_id"], name)
