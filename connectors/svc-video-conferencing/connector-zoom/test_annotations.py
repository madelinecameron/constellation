"""Tests for the Zoom effect and scope annotations."""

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
    assert [r["name"] for r in SCOPE_ROLES] == ["user", "channel", "calendar"]


def test_user_meetings_and_mailbox_are_scoped_by_user():
    assert _scopes("zoom.list_meetings") == {"user_id": "user"}
    assert _scopes("zoom.create_meeting") == {"user_id": "user"}
    assert _scopes("zoom.send_mail_message") == {"email": "user"}


def test_chat_message_scopes_user_and_channel():
    assert _scopes("zoom.send_chat_message") == {
        "to_channel": "channel",
        "user_id": "user",
    }
    assert _scopes("zoom.get_user_chat_channel") == {
        "channel_id": "channel",
        "user_id": "user",
    }


def test_move_calendar_event_scopes_both_calendars():
    assert _scopes("zoom.move_calendar_event") == {
        "calendar_id": "calendar",
        "destination": "calendar",
    }


def test_admin_targets_are_not_scopes():
    for cap_id in ("zoom.delete_user", "zoom.update_user_status", "zoom.share_clip"):
        assert _scopes(cap_id) == {}, cap_id
    assert _scopes("zoom.add_mail_delegate") == {"email": "user"}


def test_search_is_not_unscoped():
    assert not any(c.get("unscoped") for c in CAPABILITIES)


def test_endings_transfers_and_replacements_are_destructive():
    for cap_id in (
        "zoom.update_meeting_status",
        "zoom.end_webinar",
        "zoom.update_account_owner",
        "zoom.transfer_clips",
        "zoom.update_chat_channel_retention",
        "zoom.update_meeting_registration_questions",
        "zoom.delete_meeting",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id


def test_scheduling_and_sending_are_write():
    for cap_id in (
        "zoom.create_meeting",
        "zoom.update_meeting",
        "zoom.send_chat_message",
        "zoom.trash_mail_message",
    ):
        assert BY_ID[cap_id]["effect"] == "write", cap_id


def test_servicer_accepts_annotations_and_roles():
    ConnectorServicer(object(), CAPABILITIES, scope_roles=SCOPE_ROLES)
