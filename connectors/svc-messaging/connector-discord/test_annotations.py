"""Tests for the Discord effect and scope annotations."""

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
    assert [r["name"] for r in SCOPE_ROLES] == ["guild", "channel"]
    assert not any(r["case_insensitive"] for r in SCOPE_ROLES)


def test_guild_id_is_always_scoped():
    for cap in CAPABILITIES:
        prop = cap["parameter_schema"].get("properties", {}).get("guild_id")
        if prop is not None:
            assert prop.get("x-scope") == "guild", cap["capability_id"]


def test_send_message_is_scoped_to_channel():
    assert BY_ID["discord.send_message"]["effect"] == "write"
    assert _scopes("discord.send_message") == {"channel_id": "channel"}


def test_member_targets_are_not_scoped():
    for cap_id in ("discord.kick_member", "discord.add_role", "discord.modify_member"):
        assert _scopes(cap_id) == {"guild_id": "guild"}, cap_id


def test_follow_announcement_channel_scopes_both_channels():
    assert _scopes("discord.follow_announcement_channel") == {
        "channel_id": "channel",
        "webhook_channel_id": "channel",
    }


def test_bot_profile_is_unscoped_but_search_is_not():
    assert BY_ID["discord.get_me"].get("unscoped") is True
    assert BY_ID["discord.list_voice_regions"].get("unscoped") is True
    assert not BY_ID["discord.search_guild_messages"].get("unscoped")
    assert not BY_ID["discord.list_guilds"].get("unscoped")


def test_moderation_and_deletes_are_destructive():
    for cap_id in (
        "discord.ban_member",
        "discord.kick_member",
        "discord.begin_prune",
        "discord.delete_channel",
        "discord.bulk_delete_messages",
        "discord.leave_guild",
        "discord.modify_onboarding",
        "discord.bulk_overwrite_application_commands",
    ):
        assert BY_ID[cap_id]["effect"] == "destructive", cap_id


def test_servicer_accepts_annotations_and_roles():
    ConnectorServicer(object(), CAPABILITIES, scope_roles=SCOPE_ROLES)
