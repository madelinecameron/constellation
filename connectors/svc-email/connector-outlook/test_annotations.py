"""Tests for the Outlook mail effect and scope annotations."""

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


def test_scope_role_is_the_shared_mailbox():
    assert [r["name"] for r in SCOPE_ROLES] == ["mailbox"]
    assert SCOPE_ROLES[0]["case_insensitive"]


def test_mailbox_is_scoped_on_every_shared_mailbox_tool():
    for cap_id, cap in BY_ID.items():
        if "mailbox" in cap["parameter_schema"].get("properties", {}):
            assert _scopes(cap_id) == {"mailbox": "mailbox"}, cap_id


def test_recipients_and_folders_are_not_scopes():
    assert "to" not in _scopes("outlook.send_shared_message")
    assert _scopes("outlook.list_messages") == {}
    assert _scopes("outlook.list_shared_messages") == {"mailbox": "mailbox"}


def test_unscoped_tools():
    for cap_id in ("outlook.get_me", "outlook.list_supported_time_zones"):
        assert BY_ID[cap_id].get("unscoped") is True, cap_id
    assert not BY_ID["outlook.get_mail_tips"].get("unscoped")


def test_deletes_are_destructive():
    for cap_id in (
        "outlook.delete_message",
        "outlook.purge_message",
        "outlook.purge_folder",
        "outlook.delete_shared_message",
        "outlook.delete_rule",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id


def test_sending_and_updates_are_write():
    for cap_id in (
        "outlook.send_message",
        "outlook.send_shared_message",
        "outlook.update_message",
        "outlook.move_message",
        "outlook.update_mailbox_settings",
    ):
        assert BY_ID[cap_id]["effect"] == "write", cap_id
