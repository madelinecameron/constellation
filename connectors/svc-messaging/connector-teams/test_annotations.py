"""Tests for the Microsoft Teams effect and scope annotations."""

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
    assert [r["name"] for r in SCOPE_ROLES] == ["team", "channel", "chat"]


def test_team_channel_and_chat_ids_are_scoped():
    roles = {"team_id": "team", "channel_id": "channel", "chat_id": "chat"}
    for cap in CAPABILITIES:
        props = cap["parameter_schema"].get("properties", {})
        for arg, role in roles.items():
            if arg in props:
                assert props[arg].get("x-scope") == role, cap["capability_id"]


def test_shared_property_fragments_are_not_mutated():
    import capabilities

    for fragment in (
        capabilities._TEAM_ID,
        capabilities._CHANNEL_ID,
        capabilities._CHAT_ID,
    ):
        assert "x-scope" not in fragment


def test_channel_message_scopes_team_and_channel():
    assert _scopes("teams.send_channel_message") == {
        "team_id": "team",
        "channel_id": "channel",
    }


def test_member_to_add_is_not_a_scope():
    assert _scopes("teams.add_channel_member") == {
        "team_id": "team",
        "channel_id": "channel",
    }
    assert _scopes("teams.add_chat_member") == {"chat_id": "chat"}
    assert _scopes("teams.remove_chat_access_for_user") == {"chat_id": "chat"}


def test_own_profile_is_unscoped():
    for cap_id in ("teams.get_me", "teams.get_my_presence", "teams.set_status_message"):
        assert BY_ID[cap_id].get("unscoped") is True, cap_id
        assert _scopes(cap_id) == {}


def test_org_wide_listings_are_not_unscoped():
    for cap_id in ("teams.list_all_teams", "teams.list_chats", "teams.get_presences"):
        assert not BY_ID[cap_id].get("unscoped"), cap_id


def test_deletes_removals_and_cancellations_are_destructive():
    for cap_id in (
        "teams.delete_team",
        "teams.delete_chat",
        "teams.remove_team_member",
        "teams.remove_chat_access_for_user",
        "teams.unshare_channel",
        "teams.uninstall_team_app",
        "teams.cancel_webinar",
        "teams.update_shift_preferences",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id


def test_reversible_changes_are_write():
    for cap_id in (
        "teams.send_channel_message",
        "teams.archive_team",
        "teams.soft_delete_chat_message",
        "teams.unpin_chat_message",
        "teams.approve_time_off_request",
    ):
        assert BY_ID[cap_id]["effect"] == "write", cap_id


def test_servicer_accepts_annotations_and_roles():
    ConnectorServicer(object(), CAPABILITIES, scope_roles=SCOPE_ROLES)
