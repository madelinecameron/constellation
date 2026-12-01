"""Tests for the Twitch effect and scope annotations."""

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
    assert [r["name"] for r in SCOPE_ROLES] == ["channel"]
    assert SCOPE_ROLES[0]["case_insensitive"] is False


def test_broadcaster_is_scoped_and_moderated_user_is_not():
    for cap_id in ("twitch.ban_user", "twitch.warn_chat_user", "twitch.get_chat_settings"):
        assert _scopes(cap_id) == {"broadcaster_id": "channel"}, cap_id


def test_raid_target_is_not_a_scope():
    assert _scopes("twitch.start_raid") == {}
    assert _scopes("twitch.send_shoutout") == {}


def test_followed_channel_filter_is_not_a_scope():
    assert _scopes("twitch.list_followed_channels") == {}


def test_channel_user_id_is_scoped_on_channel_reads():
    assert _scopes("twitch.list_videos") == {"user_id": "channel"}
    assert _scopes("twitch.get_stream") == {"user_id": "channel"}


def test_static_catalogs_are_unscoped():
    for cap_id in ("twitch.get_me", "twitch.get_global_emotes"):
        assert BY_ID[cap_id].get("unscoped") is True, cap_id


def test_search_is_not_unscoped():
    for cap_id in ("twitch.search_channels", "twitch.search_categories"):
        assert not BY_ID[cap_id].get("unscoped"), cap_id


def test_deletions_and_removals_are_destructive():
    for cap_id in (
        "twitch.delete_videos",
        "twitch.delete_chat_message",
        "twitch.remove_moderator",
        "twitch.end_prediction",
        "twitch.update_redemption_status",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id


def test_reversible_moderation_is_write():
    for cap_id in ("twitch.ban_user", "twitch.unban_user", "twitch.add_moderator"):
        assert BY_ID[cap_id]["effect"] == "write", cap_id


def test_servicer_accepts_annotations_and_roles():
    ConnectorServicer(object(), CAPABILITIES, scope_roles=SCOPE_ROLES)
