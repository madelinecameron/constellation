"""Tests for the Discord adapter."""

import base64

import pytest
from clawband_connector import (
    BAD_REQUEST,
    INVALID_TOKEN,
    UPSTREAM_ERROR,
    ExecutionError,
    HTTPClient,
)
from clawband_connector.testing import FakeResponse, fake_session

from adapter import API_BASE, DiscordAdapter
from capabilities import CAPABILITIES


def _adapter_with(session) -> DiscordAdapter:
    adapter = DiscordAdapter()
    bound = session
    adapter._http_factory = lambda session=None: HTTPClient(
        base_url=API_BASE, session=bound, backoff_base=0, backoff_max=0
    )
    return adapter


def _credentials(**overrides) -> dict:
    base = {"access_token": "BOT_TOKEN"}
    base.update(overrides)
    return base


# ---- auth -------------------------------------------------------------------


class TestAuth:
    def test_bot_default(self):
        session = fake_session([FakeResponse(200, json_body=[])])
        adapter = _adapter_with(session)
        adapter.execute("discord.list_guilds", {}, _credentials())
        headers = session.request.call_args.kwargs["headers"]
        assert headers["Authorization"] == "Bot BOT_TOKEN"

    def test_bearer_user_token(self):
        session = fake_session([FakeResponse(200, json_body=[])])
        adapter = _adapter_with(session)
        adapter.execute(
            "discord.list_guilds",
            {},
            _credentials(token_type="Bearer", access_token="USER"),
        )
        headers = session.request.call_args.kwargs["headers"]
        assert headers["Authorization"] == "Bearer USER"

    def test_missing_token(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("discord.list_guilds", {}, {})
        assert exc.value.code == BAD_REQUEST


class TestErrors:
    def test_missing_access_is_not_reported_as_expired(self):
        session = fake_session(
            [FakeResponse(403, json_body={"message": "Missing Access", "code": 50001})]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "discord.list_messages", {"channel_id": "c1"}, _credentials()
            )
        assert exc.value.code == UPSTREAM_ERROR
        assert "Missing Access" in exc.value.message

    def test_bad_token_stays_invalid_token(self):
        session = fake_session(
            [FakeResponse(401, json_body={"message": "401: Unauthorized", "code": 0})]
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("discord.get_me", {}, _credentials())
        assert exc.value.code == INVALID_TOKEN


# ---- guilds / channels -----------------------------------------------------


class TestVerify:
    def test_verify_runs_get_me_once(self):
        session = fake_session([FakeResponse(200, json_body={"id": "1"})])
        result = _adapter_with(session).verify(_credentials())
        assert result["verified"] is True
        assert result["verified_capability_id"] == "discord.get_me"
        assert session.request.call_count == 1
        call = session.request.call_args
        assert call.args[0] == "GET"
        assert call.args[1] == f"{API_BASE}/users/@me"

    def test_verify_401_does_not_fall_back(self):
        session = fake_session(
            [FakeResponse(401, json_body={"message": "401: Unauthorized", "code": 0})]
        )
        result = _adapter_with(session).verify(_credentials())
        assert result["verified"] is False
        assert result["error_code"] == INVALID_TOKEN
        assert session.request.call_count == 1

    def test_probe_is_a_safe_capability(self):
        cap = next(c for c in CAPABILITIES if c["capability_id"] == "discord.get_me")
        assert not cap.get("destructive")


class TestGuildsAndChannels:
    def test_list_guilds(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body=[{"id": "g1", "name": "Server", "owner": True}],
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("discord.list_guilds", {}, _credentials())
        assert result["guilds"][0]["name"] == "Server"

    def test_list_channels(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body=[
                        {"id": "c1", "type": 0, "guild_id": "g1", "name": "general"}
                    ],
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "discord.list_channels", {"guild_id": "g1"}, _credentials()
        )
        assert result["channels"][0]["name"] == "general"

    def test_get_channel(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"id": "c1", "type": 1, "name": None, "recipients": []},
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "discord.get_channel", {"channel_id": "c1"}, _credentials()
        )
        assert result["channel"]["id"] == "c1"


# ---- messages --------------------------------------------------------------


class TestMessages:
    def test_list(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body=[
                        {
                            "id": "m1",
                            "channel_id": "c1",
                            "content": "hi",
                            "author": {"id": "u1", "username": "alice", "bot": False},
                            "tts": False,
                            "attachments": [],
                            "embeds": [],
                            "reactions": [],
                        }
                    ],
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "discord.list_messages",
            {"channel_id": "c1", "limit": 25},
            _credentials(),
        )
        assert result["messages"][0]["content"] == "hi"
        params = session.request.call_args.kwargs["params"]
        assert params["limit"] == "25"

    def test_send_minimal(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "m2",
                        "channel_id": "c1",
                        "content": "hi",
                        "author": {"id": "bot1", "username": "bot", "bot": True},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "discord.send_message",
            {"channel_id": "c1", "content": "hi"},
            _credentials(),
        )
        assert result["message"]["id"] == "m2"
        body = session.request.call_args.kwargs["json"]
        assert body == {"content": "hi"}

    def test_send_requires_content_or_embed(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "discord.send_message",
                {"channel_id": "c1"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_edit(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "m1", "content": "fixed"})]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "discord.edit_message",
            {"channel_id": "c1", "message_id": "m1", "content": "fixed"},
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body == {"content": "fixed"}

    def test_delete(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "discord.delete_message",
            {"channel_id": "c1", "message_id": "m1"},
            _credentials(),
        )
        assert result == {"deleted": True, "message_id": "m1"}


class TestSpecAudit:
    """Spec-audit: destructive flag + confirm gate + enum-from resolvers."""

    DESTRUCTIVE_IDS = {
        "discord.send_message",
        "discord.edit_message",
        "discord.delete_message",
        "discord.bulk_delete_messages",
        "discord.add_reaction",
        "discord.remove_own_reaction",
        "discord.pin_message",
        "discord.unpin_message",
        "discord.create_thread_from_message",
        "discord.create_thread",
        "discord.add_role",
        "discord.remove_role",
        "discord.modify_self_member",
        "discord.create_scheduled_event",
        "discord.modify_scheduled_event",
        "discord.delete_scheduled_event",
        "discord.create_webhook",
        "discord.delete_webhook",
        "discord.execute_webhook",
        "discord.crosspost_message",
        "discord.remove_user_reaction",
        "discord.remove_all_reactions",
        "discord.end_poll",
        "discord.create_channel",
        "discord.modify_channel",
        "discord.delete_channel",
        "discord.modify_channel_positions",
        "discord.edit_channel_permissions",
        "discord.delete_channel_permission",
        "discord.create_channel_invite",
        "discord.follow_announcement_channel",
        "discord.set_voice_channel_status",
        "discord.add_thread_member",
        "discord.remove_thread_member",
        "discord.modify_guild",
        "discord.leave_guild",
        "discord.begin_prune",
        "discord.delete_integration",
        "discord.modify_widget",
        "discord.modify_welcome_screen",
        "discord.modify_onboarding",
        "discord.modify_incident_actions",
        "discord.modify_voice_state",
        "discord.create_guild_template",
        "discord.sync_guild_template",
        "discord.modify_guild_template",
        "discord.delete_guild_template",
        "discord.modify_member",
        "discord.kick_member",
        "discord.ban_member",
        "discord.unban_member",
        "discord.bulk_ban",
        "discord.create_role",
        "discord.modify_role",
        "discord.delete_role",
        "discord.modify_role_positions",
        "discord.create_emoji",
        "discord.modify_emoji",
        "discord.delete_emoji",
        "discord.create_guild_sticker",
        "discord.modify_guild_sticker",
        "discord.delete_guild_sticker",
        "discord.create_guild_soundboard_sound",
        "discord.modify_guild_soundboard_sound",
        "discord.delete_guild_soundboard_sound",
        "discord.send_soundboard_sound",
        "discord.create_stage_instance",
        "discord.modify_stage_instance",
        "discord.delete_stage_instance",
        "discord.create_auto_moderation_rule",
        "discord.modify_auto_moderation_rule",
        "discord.delete_auto_moderation_rule",
        "discord.delete_invite",
        "discord.add_invite_target_user",
        "discord.remove_invite_target_user",
        "discord.bulk_add_invite_target_users",
        "discord.bulk_remove_invite_target_users",
        "discord.modify_webhook",
        "discord.edit_webhook_message",
        "discord.delete_webhook_message",
        "discord.modify_current_user",
        "discord.modify_application",
        "discord.create_application_command",
        "discord.modify_application_command",
        "discord.delete_application_command",
        "discord.bulk_overwrite_application_commands",
        "discord.create_application_emoji",
        "discord.modify_application_emoji",
        "discord.delete_application_emoji",
        "discord.consume_entitlement",
        "discord.create_test_entitlement",
        "discord.delete_test_entitlement",
        "discord.update_role_connection_metadata",
        "discord.create_lobby",
        "discord.modify_lobby",
        "discord.delete_lobby",
        "discord.add_lobby_member",
        "discord.remove_lobby_member",
        "discord.bulk_update_lobby_members",
        "discord.set_lobby_message_moderation_metadata",
        "discord.create_lobby_invite",
    }

    def _by_id(self):
        return {cap["capability_id"]: cap for cap in CAPABILITIES}

    def test_destructive_flag_matches_spec(self):
        caps = self._by_id()
        for cid, cap in caps.items():
            expected = cid in self.DESTRUCTIVE_IDS
            assert bool(cap.get("destructive")) is expected, (
                f"{cid}: destructive={cap.get('destructive')}, expected {expected}"
            )

    CONFIRM_IDS = {
        "discord.ban_member": {"guild_id": "g1", "user_id": "u1"},
        "discord.unban_member": {"guild_id": "g1", "user_id": "u1"},
        "discord.kick_member": {"guild_id": "g1", "user_id": "u1"},
        "discord.bulk_ban": {"guild_id": "g1", "user_ids": ["u1"]},
        "discord.begin_prune": {"guild_id": "g1"},
        "discord.delete_channel": {"channel_id": "c1"},
        "discord.delete_role": {"guild_id": "g1", "role_id": "r1"},
        "discord.leave_guild": {"guild_id": "g1"},
        "discord.delete_guild_template": {"guild_id": "g1", "template_code": "a"},
        "discord.bulk_overwrite_application_commands": {"commands": []},
    }

    def test_confirm_is_required_in_schema(self):
        caps = self._by_id()
        for cid in self.CONFIRM_IDS:
            schema = caps[cid]["parameter_schema"]
            assert schema["properties"]["confirm"]["type"] == "boolean", cid
            assert "confirm" in schema["required"], cid

    @pytest.mark.parametrize("confirm", [None, False, "true", 1])
    def test_confirm_gate_blocks_request(self, confirm):
        for cid, params in self.CONFIRM_IDS.items():
            session = fake_session([])
            args = dict(params) if confirm is None else {**params, "confirm": confirm}
            with pytest.raises(ExecutionError) as exc:
                _adapter_with(session).execute(cid, args, _credentials())
            assert exc.value.code == BAD_REQUEST, cid
            assert "confirm" in exc.value.message, cid
            session.request.assert_not_called()

    def test_enum_from_references_exist(self):
        known = {cap["capability_id"] for cap in CAPABILITIES}

        def walk(node):
            if isinstance(node, dict):
                target = node.get("x-enum-from")
                if isinstance(target, str):
                    assert target in known, f"unknown x-enum-from target: {target}"
                for v in node.values():
                    walk(v)
            elif isinstance(node, list):
                for item in node:
                    walk(item)

        for cap in CAPABILITIES:
            walk(cap.get("parameter_schema", {}))


class TestDM:
    def test_create_dm(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"id": "dm1", "type": 1, "recipients": [{"id": "u1"}]},
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "discord.create_dm", {"recipient_id": "u1"}, _credentials()
        )
        assert result["channel"]["id"] == "dm1"
        body = session.request.call_args.kwargs["json"]
        assert body == {"recipient_id": "u1"}


# ---- identity ---------------------------------------------------------------


class TestIdentity:
    def test_get_me(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "bot1",
                        "username": "clawband",
                        "bot": True,
                        "global_name": "Clawband",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("discord.get_me", {}, _credentials())
        assert result["user"]["id"] == "bot1"
        assert result["user"]["bot"] is True


# ---- bulk delete ------------------------------------------------------------


class TestBulkDelete:
    def test_bulk_delete(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "discord.bulk_delete_messages",
            {"channel_id": "c1", "message_ids": ["m1", "m2", "m3"]},
            _credentials(),
        )
        assert result == {"deleted": True, "count": 3}
        body = session.request.call_args.kwargs["json"]
        assert body == {"messages": ["m1", "m2", "m3"]}

    def test_bulk_delete_rejects_short_list(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "discord.bulk_delete_messages",
                {"channel_id": "c1", "message_ids": ["m1"]},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


# ---- reactions --------------------------------------------------------------


class TestReactions:
    def test_add_reaction(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "discord.add_reaction",
            {"channel_id": "c1", "message_id": "m1", "emoji": "👍"},
            _credentials(),
        )
        assert result["added"] is True
        url = session.request.call_args.args[1]
        assert "/reactions/" in url
        assert url.endswith("/@me")

    def test_remove_own_reaction(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "discord.remove_own_reaction",
            {"channel_id": "c1", "message_id": "m1", "emoji": "fire:123"},
            _credentials(),
        )
        assert result["removed"] is True

    def test_list_reactions(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body=[{"id": "u1", "username": "alice"}],
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "discord.list_reactions",
            {"channel_id": "c1", "message_id": "m1", "emoji": "👍"},
            _credentials(),
        )
        assert result["users"][0]["username"] == "alice"

    def test_add_reaction_missing_emoji(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "discord.add_reaction",
                {"channel_id": "c1", "message_id": "m1"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


# ---- pins -------------------------------------------------------------------


class TestPins:
    def test_list_pins(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "items": [
                            {
                                "pinned_at": "2026-01-01T00:00:00Z",
                                "message": {"id": "m1", "content": "pinned"},
                            }
                        ],
                        "has_more": True,
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "discord.list_pins",
            {"channel_id": "c1", "limit": 10, "before": "2026-02-01T00:00:00Z"},
            _credentials(),
        )
        assert result["messages"][0]["content"] == "pinned"
        assert result["messages"][0]["pinned_at"] == "2026-01-01T00:00:00Z"
        assert result["has_more"] is True
        url = session.request.call_args.args[1]
        assert url.endswith("/channels/c1/messages/pins")
        params = session.request.call_args.kwargs["params"]
        assert params == {"limit": "10", "before": "2026-02-01T00:00:00Z"}

    def test_pin_message(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "discord.pin_message",
            {"channel_id": "c1", "message_id": "m1"},
            _credentials(),
        )
        assert result == {"pinned": True, "message_id": "m1"}
        method, url = session.request.call_args.args[:2]
        assert method == "PUT"
        assert url.endswith("/channels/c1/messages/pins/m1")

    def test_unpin_message(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "discord.unpin_message",
            {"channel_id": "c1", "message_id": "m1"},
            _credentials(),
        )
        assert result == {"unpinned": True, "message_id": "m1"}

    def test_pin_missing_message(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("discord.pin_message", {"channel_id": "c1"}, _credentials())
        assert exc.value.code == BAD_REQUEST


# ---- typing -----------------------------------------------------------------


class TestTyping:
    def test_trigger_typing(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "discord.trigger_typing", {"channel_id": "c1"}, _credentials()
        )
        assert result["typing"] is True

    def test_trigger_typing_missing_channel(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("discord.trigger_typing", {}, _credentials())
        assert exc.value.code == BAD_REQUEST


# ---- threads ----------------------------------------------------------------


class TestThreads:
    def test_create_thread_from_message(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"id": "t1", "type": 11, "name": "discussion"},
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "discord.create_thread_from_message",
            {
                "channel_id": "c1",
                "message_id": "m1",
                "name": "discussion",
                "auto_archive_duration": 1440,
            },
            _credentials(),
        )
        assert result["thread"]["id"] == "t1"
        body = session.request.call_args.kwargs["json"]
        assert body == {"name": "discussion", "auto_archive_duration": 1440}

    def test_create_thread(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "t2", "type": 12, "name": "side"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "discord.create_thread",
            {"channel_id": "c1", "name": "side", "type": 12},
            _credentials(),
        )
        assert result["thread"]["id"] == "t2"

    def test_join_thread(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "discord.join_thread", {"channel_id": "t1"}, _credentials()
        )
        assert result == {"joined": True, "channel_id": "t1"}

    def test_leave_thread(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "discord.leave_thread", {"channel_id": "t1"}, _credentials()
        )
        assert result == {"left": True, "channel_id": "t1"}

    def test_list_thread_members(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body=[{"id": "tm1", "user_id": "u1", "flags": 0}],
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "discord.list_thread_members", {"channel_id": "t1"}, _credentials()
        )
        assert result["members"][0]["user_id"] == "u1"

    def test_list_active_threads(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "threads": [{"id": "t1", "name": "x"}],
                        "members": [],
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "discord.list_active_threads", {"guild_id": "g1"}, _credentials()
        )
        assert result["threads"][0]["id"] == "t1"

    def test_list_archived_threads(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "threads": [{"id": "t9", "name": "old"}],
                        "members": [],
                        "has_more": False,
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "discord.list_archived_threads",
            {"channel_id": "c1", "visibility": "public", "limit": 50},
            _credentials(),
        )
        assert result["threads"][0]["id"] == "t9"
        url = session.request.call_args.args[1]
        assert url.endswith("/threads/archived/public")

    def test_list_archived_threads_bad_visibility(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "discord.list_archived_threads",
                {"channel_id": "c1", "visibility": "secret"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


# ---- members / roles --------------------------------------------------------


class TestMembersAndRoles:
    def test_list_members(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body=[
                        {
                            "user": {"id": "u1", "username": "alice"},
                            "roles": ["r1"],
                            "joined_at": "2025-01-01T00:00:00Z",
                        }
                    ],
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "discord.list_members",
            {"guild_id": "g1", "limit": 50},
            _credentials(),
        )
        assert result["members"][0]["user_id"] == "u1"
        params = session.request.call_args.kwargs["params"]
        assert params["limit"] == "50"

    def test_get_member(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "user": {"id": "u1", "username": "alice"},
                        "roles": [],
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "discord.get_member",
            {"guild_id": "g1", "user_id": "u1"},
            _credentials(),
        )
        assert result["member"]["username"] == "alice"

    def test_list_roles(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body=[{"id": "r1", "name": "admin", "position": 5}],
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "discord.list_roles", {"guild_id": "g1"}, _credentials()
        )
        assert result["roles"][0]["name"] == "admin"

    def test_add_role(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "discord.add_role",
            {"guild_id": "g1", "user_id": "u1", "role_id": "r1"},
            _credentials(),
        )
        assert result == {"added": True, "user_id": "u1", "role_id": "r1"}

    def test_remove_role(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "discord.remove_role",
            {"guild_id": "g1", "user_id": "u1", "role_id": "r1"},
            _credentials(),
        )
        assert result == {"removed": True, "user_id": "u1", "role_id": "r1"}

    def test_modify_self_member(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "user": {"id": "bot1", "username": "clawband"},
                        "nick": "Claw",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "discord.modify_self_member",
            {"guild_id": "g1", "nick": "Claw"},
            _credentials(),
        )
        assert result["member"]["nick"] == "Claw"
        body = session.request.call_args.kwargs["json"]
        assert body == {"nick": "Claw"}

    def test_modify_self_member_requires_field(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "discord.modify_self_member", {"guild_id": "g1"}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST

    def test_add_role_missing_role(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "discord.add_role",
                {"guild_id": "g1", "user_id": "u1"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


# ---- emojis -----------------------------------------------------------------


class TestEmojis:
    def test_list_emojis(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body=[{"id": "e1", "name": "wave", "animated": False}],
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "discord.list_emojis", {"guild_id": "g1"}, _credentials()
        )
        assert result["emojis"][0]["name"] == "wave"


# ---- scheduled events -------------------------------------------------------


class TestScheduledEvents:
    def test_list_events(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body=[{"id": "e1", "name": "Demo"}],
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "discord.list_scheduled_events",
            {"guild_id": "g1", "with_user_count": True},
            _credentials(),
        )
        assert result["events"][0]["name"] == "Demo"
        params = session.request.call_args.kwargs["params"]
        assert params["with_user_count"] == "true"

    def test_get_event(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "e1", "name": "Demo"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "discord.get_scheduled_event",
            {"guild_id": "g1", "event_id": "e1"},
            _credentials(),
        )
        assert result["event"]["id"] == "e1"

    def test_create_event(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"id": "e2", "name": "Launch", "entity_type": 2},
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "discord.create_scheduled_event",
            {
                "guild_id": "g1",
                "name": "Launch",
                "scheduled_start_time": "2026-06-01T00:00:00Z",
                "entity_type": 2,
                "channel_id": "c1",
            },
            _credentials(),
        )
        assert result["event"]["id"] == "e2"
        body = session.request.call_args.kwargs["json"]
        assert body["entity_type"] == 2
        assert body["privacy_level"] == 2

    def test_modify_event(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "e1", "name": "Renamed"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "discord.modify_scheduled_event",
            {"guild_id": "g1", "event_id": "e1", "name": "Renamed"},
            _credentials(),
        )
        assert result["event"]["name"] == "Renamed"

    def test_modify_event_requires_field(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "discord.modify_scheduled_event",
                {"guild_id": "g1", "event_id": "e1"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_delete_event(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "discord.delete_scheduled_event",
            {"guild_id": "g1", "event_id": "e1"},
            _credentials(),
        )
        assert result == {"deleted": True, "event_id": "e1"}


# ---- webhooks ---------------------------------------------------------------


class TestWebhooks:
    def test_list_channel_webhooks(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body=[{"id": "w1", "name": "alerts", "channel_id": "c1"}],
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "discord.list_channel_webhooks",
            {"channel_id": "c1"},
            _credentials(),
        )
        assert result["webhooks"][0]["name"] == "alerts"

    def test_create_webhook(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"id": "w2", "name": "bridge", "channel_id": "c1"},
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "discord.create_webhook",
            {"channel_id": "c1", "name": "bridge"},
            _credentials(),
        )
        assert result["webhook"]["id"] == "w2"
        body = session.request.call_args.kwargs["json"]
        assert body == {"name": "bridge"}

    def test_delete_webhook(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "discord.delete_webhook",
            {"webhook_id": "w1"},
            _credentials(),
        )
        assert result == {"deleted": True, "webhook_id": "w1"}

    def test_execute_webhook(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "m1",
                        "channel_id": "c1",
                        "content": "hi",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "discord.execute_webhook",
            {
                "webhook_id": "w1",
                "webhook_token": "tok",
                "content": "hi",
                "username": "Override",
            },
            _credentials(),
        )
        assert result["message"]["id"] == "m1"
        body = session.request.call_args.kwargs["json"]
        assert body["content"] == "hi"
        assert body["username"] == "Override"

    def test_execute_webhook_requires_content(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "discord.execute_webhook",
                {"webhook_id": "w1", "webhook_token": "tok"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


# ---- shared helpers for the coverage table ----------------------------------


def _run(capability, params, status=200, body=None, credentials=None):
    response = (
        FakeResponse(status, json_body=body)
        if body is not None
        else FakeResponse(status, text="")
    )
    session = fake_session([response])
    adapter = _adapter_with(session)
    result = adapter.execute(capability, params, credentials or _credentials())
    call = session.request.call_args
    return result, call


def _assert_call(call, method, path, query=None, body=None):
    assert call.args[0] == method
    assert call.args[1] == f"{API_BASE}{path}"
    if query is not None:
        assert call.kwargs.get("params") == query
    if body is not None:
        assert call.kwargs.get("json") == body


# ---- messages (extended) ----------------------------------------------------


class TestMessagesExtended:
    def test_get_message(self):
        result, call = _run(
            "discord.get_message",
            {"channel_id": "c1", "message_id": "m1"},
            body={"id": "m1", "content": "hi"},
        )
        _assert_call(call, "GET", "/channels/c1/messages/m1")
        assert result["message"]["content"] == "hi"

    def test_send_poll_only(self):
        poll = {"question": {"text": "Lunch?"}, "answers": [], "duration": 1}
        result, call = _run(
            "discord.send_message",
            {"channel_id": "c1", "poll": poll, "flags": 4},
            body={"id": "m3"},
        )
        _assert_call(
            call, "POST", "/channels/c1/messages", body={"poll": poll, "flags": 4}
        )
        assert result["message"]["id"] == "m3"

    def test_send_forward_only(self):
        reference = {"type": 1, "message_id": "m9", "channel_id": "c9"}
        result, call = _run(
            "discord.send_message",
            {"channel_id": "c1", "message_reference": reference},
            body={"id": "m4"},
        )
        _assert_call(
            call,
            "POST",
            "/channels/c1/messages",
            body={"message_reference": reference},
        )
        assert result["message"]["id"] == "m4"

    def test_send_reply_without_content_is_rejected(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "discord.send_message",
                {"channel_id": "c1", "message_reference": {"message_id": "m9"}},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_edit_message_components(self):
        _, call = _run(
            "discord.edit_message",
            {"channel_id": "c1", "message_id": "m1", "components": []},
            body={"id": "m1"},
        )
        _assert_call(call, "PATCH", "/channels/c1/messages/m1", body={"components": []})

    def test_search_guild_messages(self):
        result, call = _run(
            "discord.search_guild_messages",
            {
                "guild_id": "g1",
                "content": "deploy",
                "author_id": ["u1", "u2"],
                "pinned": False,
                "limit": 50,
                "offset": 25,
                "slop": 500,
                "mentions_role_id": ["r1"],
                "replied_to_user_id": ["u3"],
                "replied_to_message_id": ["m0"],
                "embed_provider": ["Tenor"],
                "attachment_filename": ["report.pdf"],
            },
            body={
                "total_results": 2,
                "messages": [[{"id": "m1"}], [{"id": "m2"}]],
                "threads": [{"id": "t1"}],
            },
        )
        _assert_call(
            call,
            "GET",
            "/guilds/g1/messages/search",
            query={
                "limit": "25",
                "content": "deploy",
                "offset": "25",
                "slop": "100",
                "pinned": "false",
                "author_id": ["u1", "u2"],
                "attachment_filename": ["report.pdf"],
                "embed_provider": ["Tenor"],
                "mentions_role_id": ["r1"],
                "replied_to_user_id": ["u3"],
                "replied_to_message_id": ["m0"],
            },
        )
        assert [m["id"] for m in result["messages"]] == ["m1", "m2"]
        assert result["threads"][0]["id"] == "t1"
        assert result["indexing"] is False

    def test_search_guild_messages_indexing(self):
        result, _ = _run(
            "discord.search_guild_messages",
            {"guild_id": "g1"},
            status=202,
            body={"code": 110000, "retry_after": 2, "documents_indexed": 0},
        )
        assert result == {
            "indexing": True,
            "retry_after": 2,
            "total_results": 0,
            "messages": [],
        }

    def test_crosspost(self):
        result, call = _run(
            "discord.crosspost_message",
            {"channel_id": "c1", "message_id": "m1"},
            body={"id": "m1"},
        )
        _assert_call(call, "POST", "/channels/c1/messages/m1/crosspost")
        assert result["message"]["id"] == "m1"

    def test_remove_user_reaction(self):
        result, call = _run(
            "discord.remove_user_reaction",
            {"channel_id": "c1", "message_id": "m1", "emoji": "👍", "user_id": "u1"},
            status=204,
        )
        _assert_call(
            call, "DELETE", "/channels/c1/messages/m1/reactions/%F0%9F%91%8D/u1"
        )
        assert result["removed"] is True

    def test_remove_all_reactions(self):
        _, call = _run(
            "discord.remove_all_reactions",
            {"channel_id": "c1", "message_id": "m1"},
            status=204,
        )
        _assert_call(call, "DELETE", "/channels/c1/messages/m1/reactions")

    def test_remove_all_reactions_for_emoji(self):
        _, call = _run(
            "discord.remove_all_reactions",
            {"channel_id": "c1", "message_id": "m1", "emoji": "party:123"},
            status=204,
        )
        _assert_call(call, "DELETE", "/channels/c1/messages/m1/reactions/party:123")

    def test_list_reactions_type(self):
        _, call = _run(
            "discord.list_reactions",
            {"channel_id": "c1", "message_id": "m1", "emoji": "x", "type": 1},
            body=[],
        )
        assert call.kwargs["params"]["type"] == "1"

    def test_poll_voters(self):
        result, call = _run(
            "discord.list_poll_answer_voters",
            {"channel_id": "c1", "message_id": "m1", "answer_id": "2", "limit": 5},
            body={"users": [{"id": "u1", "username": "alice"}]},
        )
        _assert_call(
            call, "GET", "/channels/c1/polls/m1/answers/2", query={"limit": "5"}
        )
        assert result["users"][0]["username"] == "alice"

    def test_end_poll(self):
        result, call = _run(
            "discord.end_poll",
            {"channel_id": "c1", "message_id": "m1"},
            body={"id": "m1"},
        )
        _assert_call(call, "POST", "/channels/c1/polls/m1/expire")
        assert result["message"]["id"] == "m1"

    def test_path_segments_are_escaped(self):
        _, call = _run(
            "discord.get_message",
            {"channel_id": "../guilds/1", "message_id": "m1"},
            body={"id": "m1"},
        )
        assert call.args[1] == f"{API_BASE}/channels/..%2Fguilds%2F1/messages/m1"

    @pytest.mark.parametrize(
        "capability,params",
        [
            (
                "discord.remove_role",
                {"guild_id": "g1", "user_id": "u1", "role_id": ".."},
            ),
            (
                "discord.delete_channel_permission",
                {"channel_id": "c1", "overwrite_id": "."},
            ),
            ("discord.remove_thread_member", {"channel_id": "c1", "user_id": ".."}),
            (
                "discord.remove_all_reactions",
                {"channel_id": "c1", "message_id": "m1", "emoji": ".."},
            ),
            ("discord.list_channel_webhooks", {"channel_id": ".."}),
        ],
    )
    def test_dot_segment_ids_are_rejected(self, capability, params):
        session = fake_session([])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(capability, params, _credentials())
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()

    def test_pin_reason_header(self):
        _, call = _run(
            "discord.pin_message",
            {"channel_id": "c1", "message_id": "m1", "reason": "keep this"},
            status=204,
        )
        assert call.kwargs["headers"]["X-Audit-Log-Reason"] == "keep%20this"

    @pytest.mark.parametrize(
        "capability,params,sends_reason",
        [
            ("discord.create_channel", {"guild_id": "g1", "name": "n"}, True),
            ("discord.modify_channel", {"channel_id": "c1", "name": "n"}, True),
            (
                "discord.edit_channel_permissions",
                {"channel_id": "c1", "overwrite_id": "r1", "type": 0},
                True,
            ),
            ("discord.create_channel_invite", {"channel_id": "c1"}, True),
            (
                "discord.follow_announcement_channel",
                {"channel_id": "c1", "webhook_channel_id": "c2"},
                True,
            ),
            ("discord.set_voice_channel_status", {"channel_id": "c1"}, True),
            (
                "discord.crosspost_message",
                {"channel_id": "c1", "message_id": "m1"},
                False,
            ),
            ("discord.add_thread_member", {"channel_id": "c1", "user_id": "u1"}, False),
            (
                "discord.sync_guild_template",
                {"guild_id": "g1", "template_code": "a"},
                False,
            ),
        ],
    )
    def test_reason_header_only_where_declared(self, capability, params, sends_reason):
        declared = "reason" in next(
            c for c in CAPABILITIES if c["capability_id"] == capability
        )["parameter_schema"].get("properties", {})
        assert declared is sends_reason
        _, call = _run(capability, {**params, "reason": "why"}, body={"id": "x"})
        assert ("X-Audit-Log-Reason" in call.kwargs["headers"]) is sends_reason


class TestCapabilityCatalog:
    def test_every_capability_has_a_handler(self):
        adapter = _adapter_with(fake_session([]))
        for cap in CAPABILITIES:
            try:
                adapter.execute(cap["capability_id"], {}, {})
            except ExecutionError as e:
                assert "unknown capability" not in e.message, cap["capability_id"]

    def test_every_capability_is_in_a_scope_option(self):
        covered = set()
        for cap in CAPABILITIES:
            for option in cap["scope_options"]:
                covered.update(option["capabilities"])
        for cap in CAPABILITIES:
            assert cap["capability_id"] in covered, cap["capability_id"]

    def test_parameter_descriptions_are_short_ui_copy(self):
        for cap in CAPABILITIES:
            for name, prop in cap["parameter_schema"].get("properties", {}).items():
                text = prop.get("description")
                if text is None:
                    continue
                where = f"{cap['capability_id']}.{name}"
                assert len(text) <= 100, where
                assert "\u2013" not in text and "\u2014" not in text, where


# ---- channel management -----------------------------------------------------


class TestChannelManagement:
    def test_create_channel(self):
        result, call = _run(
            "discord.create_channel",
            {"guild_id": "g1", "name": "ops", "type": 0, "topic": "", "reason": "new"},
            body={"id": "c9", "name": "ops"},
        )
        _assert_call(
            call,
            "POST",
            "/guilds/g1/channels",
            body={"name": "ops", "type": 0, "topic": ""},
        )
        assert call.kwargs["headers"]["X-Audit-Log-Reason"] == "new"
        assert result["channel"]["id"] == "c9"

    def test_modify_channel(self):
        result, call = _run(
            "discord.modify_channel",
            {"channel_id": "t1", "archived": True, "locked": False},
            body={"id": "t1", "name": "thread"},
        )
        _assert_call(
            call, "PATCH", "/channels/t1", body={"archived": True, "locked": False}
        )
        assert result["channel"]["id"] == "t1"

    def test_modify_channel_requires_field(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "discord.modify_channel", {"channel_id": "c1"}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST

    def test_delete_channel(self):
        result, call = _run(
            "discord.delete_channel",
            {"channel_id": "c1", "confirm": True},
            body={"id": "c1"},
        )
        _assert_call(call, "DELETE", "/channels/c1")
        assert result["deleted"] is True
        assert result["channel"]["id"] == "c1"

    def test_modify_channel_positions(self):
        positions = [{"id": "c1", "position": 2}]
        result, call = _run(
            "discord.modify_channel_positions",
            {"guild_id": "g1", "positions": positions},
            status=204,
        )
        _assert_call(call, "PATCH", "/guilds/g1/channels", body=positions)
        assert result == {"updated": True, "count": 1}

    def test_edit_channel_permissions(self):
        result, call = _run(
            "discord.edit_channel_permissions",
            {"channel_id": "c1", "overwrite_id": "r1", "type": 0, "allow": "1024"},
            status=204,
        )
        _assert_call(
            call,
            "PUT",
            "/channels/c1/permissions/r1",
            body={"type": 0, "allow": "1024"},
        )
        assert result["updated"] is True

    def test_delete_channel_permission(self):
        _, call = _run(
            "discord.delete_channel_permission",
            {"channel_id": "c1", "overwrite_id": "r1"},
            status=204,
        )
        _assert_call(call, "DELETE", "/channels/c1/permissions/r1")

    def test_list_channel_invites(self):
        result, call = _run(
            "discord.list_channel_invites",
            {"channel_id": "c1"},
            body=[{"code": "abc", "uses": 3, "inviter": {"id": "u1"}}],
        )
        _assert_call(call, "GET", "/channels/c1/invites")
        assert result["invites"][0]["code"] == "abc"
        assert result["invites"][0]["inviter"]["id"] == "u1"

    def test_create_channel_invite(self):
        result, call = _run(
            "discord.create_channel_invite",
            {"channel_id": "c1", "max_age": 0, "unique": True},
            body={"code": "xyz"},
        )
        _assert_call(
            call, "POST", "/channels/c1/invites", body={"max_age": 0, "unique": True}
        )
        assert result["invite"]["code"] == "xyz"

    def test_create_channel_invite_for_target_users(self):
        _, call = _run(
            "discord.create_channel_invite",
            {"channel_id": "c1", "target_user_ids": ["u1", "u2"], "role_ids": ["r1"]},
            body={"code": "xyz"},
        )
        _assert_call(
            call,
            "POST",
            "/channels/c1/invites",
            body={"role_ids": ["r1"], "target_user_ids": ["u1", "u2"]},
        )

    def test_follow_announcement_channel(self):
        result, call = _run(
            "discord.follow_announcement_channel",
            {"channel_id": "news", "webhook_channel_id": "c2"},
            body={"channel_id": "news", "webhook_id": "w1"},
        )
        _assert_call(
            call, "POST", "/channels/news/followers", body={"webhook_channel_id": "c2"}
        )
        assert result["webhook_id"] == "w1"

    def test_set_voice_channel_status(self):
        result, call = _run(
            "discord.set_voice_channel_status",
            {"channel_id": "v1", "status": "Standup"},
            status=204,
        )
        _assert_call(
            call, "PUT", "/channels/v1/voice-status", body={"status": "Standup"}
        )
        assert result["status"] == "Standup"


class TestThreadMembers:
    def test_get_thread_member(self):
        result, call = _run(
            "discord.get_thread_member",
            {"channel_id": "t1", "user_id": "u1", "with_member": True},
            body={"id": "t1", "user_id": "u1", "member": {"user": {"id": "u1"}}},
        )
        _assert_call(
            call,
            "GET",
            "/channels/t1/thread-members/u1",
            query={"with_member": "true"},
        )
        assert result["member"]["member"]["user_id"] == "u1"

    def test_add_thread_member(self):
        result, call = _run(
            "discord.add_thread_member",
            {"channel_id": "t1", "user_id": "u1"},
            status=204,
        )
        _assert_call(call, "PUT", "/channels/t1/thread-members/u1")
        assert result["added"] is True

    def test_remove_thread_member(self):
        result, call = _run(
            "discord.remove_thread_member",
            {"channel_id": "t1", "user_id": "u1"},
            status=204,
        )
        _assert_call(call, "DELETE", "/channels/t1/thread-members/u1")
        assert result["removed"] is True

    def test_list_joined_private_archived_threads(self):
        result, call = _run(
            "discord.list_joined_private_archived_threads",
            {"channel_id": "c1", "limit": 500},
            body={"threads": [{"id": "t5"}], "members": [], "has_more": False},
        )
        _assert_call(
            call,
            "GET",
            "/channels/c1/users/@me/threads/archived/private",
            query={"limit": "100"},
        )
        assert result["threads"][0]["id"] == "t5"


# ---- guild ------------------------------------------------------------------


class TestGuild:
    def test_get_guild(self):
        result, call = _run(
            "discord.get_guild",
            {"guild_id": "g1"},
            body={
                "id": "g1",
                "name": "S",
                "roles": [{"id": "r1", "name": "@everyone"}],
            },
        )
        _assert_call(call, "GET", "/guilds/g1", query={"with_counts": "true"})
        assert result["guild"]["roles"][0]["id"] == "r1"

    def test_get_guild_preview(self):
        result, call = _run(
            "discord.get_guild_preview",
            {"guild_id": "g1"},
            body={"id": "g1", "emojis": [{"id": "e1", "name": "x"}], "stickers": []},
        )
        _assert_call(call, "GET", "/guilds/g1/preview")
        assert result["preview"]["emojis"][0]["id"] == "e1"

    def test_modify_guild(self):
        result, call = _run(
            "discord.modify_guild",
            {"guild_id": "g1", "name": "New", "afk_timeout": 300, "reason": "r"},
            body={"id": "g1", "name": "New"},
        )
        _assert_call(
            call, "PATCH", "/guilds/g1", body={"name": "New", "afk_timeout": 300}
        )
        assert call.kwargs["headers"]["X-Audit-Log-Reason"] == "r"
        assert result["guild"]["name"] == "New"

    def test_modify_guild_requires_field(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("discord.modify_guild", {"guild_id": "g1"}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_leave_guild(self):
        result, call = _run(
            "discord.leave_guild", {"guild_id": "g1", "confirm": True}, status=204
        )
        _assert_call(call, "DELETE", "/users/@me/guilds/g1")
        assert result == {"left": True, "guild_id": "g1"}

    def test_get_audit_log_scrubs_webhook_token(self):
        result, call = _run(
            "discord.get_audit_log",
            {"guild_id": "g1", "action_type": 22, "limit": 500},
            body={
                "audit_log_entries": [{"id": "a1", "action_type": 22}],
                "users": [{"id": "u1"}],
                "webhooks": [{"id": "w1", "token": "SECRET"}],
            },
        )
        _assert_call(
            call,
            "GET",
            "/guilds/g1/audit-logs",
            query={"limit": "100", "action_type": "22"},
        )
        assert result["entries"][0]["id"] == "a1"
        assert "token" not in result["webhooks"][0]

    def test_voice_regions(self):
        result, call = _run("discord.list_voice_regions", {}, body=[{"id": "us-east"}])
        _assert_call(call, "GET", "/voice/regions")
        assert result["regions"][0]["id"] == "us-east"
        _, call = _run("discord.list_guild_voice_regions", {"guild_id": "g1"}, body=[])
        _assert_call(call, "GET", "/guilds/g1/regions")

    def test_get_prune_count(self):
        result, call = _run(
            "discord.get_prune_count",
            {"guild_id": "g1", "days": 14, "include_roles": ["r1", "r2"]},
            body={"pruned": 3},
        )
        _assert_call(
            call,
            "GET",
            "/guilds/g1/prune",
            query={"days": "14", "include_roles": "r1,r2"},
        )
        assert result["pruned"] == 3

    def test_begin_prune(self):
        result, call = _run(
            "discord.begin_prune",
            {
                "guild_id": "g1",
                "days": 60,
                "compute_prune_count": False,
                "confirm": True,
            },
            body={"pruned": None},
        )
        _assert_call(
            call,
            "POST",
            "/guilds/g1/prune",
            body={"days": 30, "compute_prune_count": False},
        )
        assert result["pruned"] is None

    def test_list_guild_invites(self):
        result, call = _run(
            "discord.list_guild_invites", {"guild_id": "g1"}, body=[{"code": "a"}]
        )
        _assert_call(call, "GET", "/guilds/g1/invites")
        assert result["invites"][0]["code"] == "a"

    def test_integrations(self):
        result, call = _run(
            "discord.list_integrations",
            {"guild_id": "g1"},
            body=[{"id": "i1", "type": "discord", "account": {"id": "a", "name": "n"}}],
        )
        _assert_call(call, "GET", "/guilds/g1/integrations")
        assert result["integrations"][0]["account"]["name"] == "n"
        result, call = _run(
            "discord.delete_integration",
            {"guild_id": "g1", "integration_id": "i1"},
            status=204,
        )
        _assert_call(call, "DELETE", "/guilds/g1/integrations/i1")
        assert result["deleted"] is True

    def test_widget(self):
        result, call = _run(
            "discord.get_widget_settings",
            {"guild_id": "g1"},
            body={"enabled": True, "channel_id": "c1"},
        )
        _assert_call(call, "GET", "/guilds/g1/widget")
        assert result == {"enabled": True, "channel_id": "c1"}
        result, call = _run(
            "discord.modify_widget",
            {"guild_id": "g1", "channel_id": ""},
            body={"enabled": True, "channel_id": None},
        )
        _assert_call(call, "PATCH", "/guilds/g1/widget", body={"channel_id": None})
        result, call = _run(
            "discord.get_widget",
            {"guild_id": "g1"},
            body={"id": "g1", "presence_count": 4},
        )
        _assert_call(call, "GET", "/guilds/g1/widget.json")
        assert result["widget"]["presence_count"] == 4

    def test_get_vanity_url(self):
        result, call = _run(
            "discord.get_vanity_url", {"guild_id": "g1"}, body={"code": "x", "uses": 2}
        )
        _assert_call(call, "GET", "/guilds/g1/vanity-url")
        assert result == {"code": "x", "uses": 2}

    def test_welcome_screen(self):
        _, call = _run("discord.get_welcome_screen", {"guild_id": "g1"}, body={})
        _assert_call(call, "GET", "/guilds/g1/welcome-screen")
        result, call = _run(
            "discord.modify_welcome_screen",
            {"guild_id": "g1", "enabled": True},
            body={"enabled": True, "welcome_channels": []},
        )
        _assert_call(call, "PATCH", "/guilds/g1/welcome-screen", body={"enabled": True})
        assert result["welcome_screen"]["enabled"] is True

    def test_onboarding(self):
        _, call = _run("discord.get_onboarding", {"guild_id": "g1"}, body={})
        _assert_call(call, "GET", "/guilds/g1/onboarding")
        result, call = _run(
            "discord.modify_onboarding",
            {"guild_id": "g1", "enabled": False, "mode": 0},
            body={"guild_id": "g1", "enabled": False, "mode": 0},
        )
        _assert_call(
            call, "PUT", "/guilds/g1/onboarding", body={"enabled": False, "mode": 0}
        )
        assert result["onboarding"]["enabled"] is False

    def test_modify_incident_actions(self):
        result, call = _run(
            "discord.modify_incident_actions",
            {
                "guild_id": "g1",
                "invites_disabled_until": "2026-10-29T00:00:00Z",
                "dms_disabled_until": "",
            },
            body={"invites_disabled_until": "2026-10-29T00:00:00Z"},
        )
        _assert_call(
            call,
            "PUT",
            "/guilds/g1/incident-actions",
            body={
                "invites_disabled_until": "2026-10-29T00:00:00Z",
                "dms_disabled_until": None,
            },
        )
        assert result["dms_disabled_until"] is None

    def test_voice_state(self):
        result, call = _run(
            "discord.get_voice_state",
            {"guild_id": "g1"},
            body={"user_id": "bot", "channel_id": "v1"},
        )
        _assert_call(call, "GET", "/guilds/g1/voice-states/@me")
        assert result["voice_state"]["channel_id"] == "v1"
        result, call = _run(
            "discord.modify_voice_state",
            {
                "guild_id": "g1",
                "user_id": "u1",
                "channel_id": "s1",
                "suppress": True,
                "request_to_speak_timestamp": "x",
            },
            status=204,
        )
        _assert_call(
            call,
            "PATCH",
            "/guilds/g1/voice-states/u1",
            body={"channel_id": "s1", "suppress": True},
        )
        assert result["updated"] is True


class TestGuildTemplates:
    def test_get_template(self):
        result, call = _run(
            "discord.get_guild_template",
            {"template_code": "abc"},
            body={"code": "abc", "creator": {"id": "u1"}},
        )
        _assert_call(call, "GET", "/guilds/templates/abc")
        assert result["template"]["creator"]["id"] == "u1"

    def test_list_and_create(self):
        result, call = _run(
            "discord.list_guild_templates", {"guild_id": "g1"}, body=[{"code": "a"}]
        )
        _assert_call(call, "GET", "/guilds/g1/templates")
        assert result["templates"][0]["code"] == "a"
        result, call = _run(
            "discord.create_guild_template",
            {"guild_id": "g1", "name": "T", "description": "d"},
            body={"code": "b"},
        )
        _assert_call(
            call, "POST", "/guilds/g1/templates", body={"name": "T", "description": "d"}
        )

    def test_sync_modify_delete(self):
        _, call = _run(
            "discord.sync_guild_template",
            {"guild_id": "g1", "template_code": "a"},
            body={"code": "a"},
        )
        _assert_call(call, "PUT", "/guilds/g1/templates/a")
        _, call = _run(
            "discord.modify_guild_template",
            {"guild_id": "g1", "template_code": "a", "name": "N"},
            body={"code": "a"},
        )
        _assert_call(call, "PATCH", "/guilds/g1/templates/a", body={"name": "N"})
        result, call = _run(
            "discord.delete_guild_template",
            {"guild_id": "g1", "template_code": "a", "confirm": True},
            body={"code": "a"},
        )
        _assert_call(call, "DELETE", "/guilds/g1/templates/a")
        assert result["deleted"] is True


# ---- members / bans / roles -------------------------------------------------


class TestMemberModeration:
    def test_search_members(self):
        result, call = _run(
            "discord.search_members",
            {"guild_id": "g1", "query": "ali", "limit": 5},
            body=[{"user": {"id": "u1", "username": "alice"}}],
        )
        _assert_call(
            call,
            "GET",
            "/guilds/g1/members/search",
            query={"query": "ali", "limit": "5"},
        )
        assert result["members"][0]["username"] == "alice"

    def test_modify_member_clears_timeout(self):
        result, call = _run(
            "discord.modify_member",
            {
                "guild_id": "g1",
                "user_id": "u1",
                "nick": "Al",
                "communication_disabled_until": "",
                "reason": "calm",
            },
            body={"user": {"id": "u1"}, "nick": "Al"},
        )
        _assert_call(
            call,
            "PATCH",
            "/guilds/g1/members/u1",
            body={"nick": "Al", "communication_disabled_until": None},
        )
        assert call.kwargs["headers"]["X-Audit-Log-Reason"] == "calm"
        assert result["member"]["nick"] == "Al"

    def test_modify_member_requires_field(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "discord.modify_member",
                {"guild_id": "g1", "user_id": "u1"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_modify_self_member_bio(self):
        _, call = _run(
            "discord.modify_self_member",
            {"guild_id": "g1", "bio": ""},
            body={"user": {"id": "bot"}},
        )
        _assert_call(call, "PATCH", "/guilds/g1/members/@me", body={"bio": None})

    def test_kick_member(self):
        result, call = _run(
            "discord.kick_member",
            {"guild_id": "g1", "user_id": "u1", "confirm": True},
            status=204,
        )
        _assert_call(call, "DELETE", "/guilds/g1/members/u1")
        assert result == {"kicked": True, "user_id": "u1"}

    def test_list_and_get_bans(self):
        result, call = _run(
            "discord.list_bans",
            {"guild_id": "g1", "after": "u0"},
            body=[{"user": {"id": "u1"}, "reason": "spam"}],
        )
        _assert_call(
            call, "GET", "/guilds/g1/bans", query={"limit": "1000", "after": "u0"}
        )
        assert result["bans"][0] == {
            "user": {
                "id": "u1",
                "username": None,
                "discriminator": None,
                "global_name": None,
                "bot": None,
                "avatar": None,
            },
            "reason": "spam",
        }
        result, call = _run(
            "discord.get_ban",
            {"guild_id": "g1", "user_id": "u1"},
            body={"user": {"id": "u1"}, "reason": None},
        )
        _assert_call(call, "GET", "/guilds/g1/bans/u1")

    def test_ban_member(self):
        result, call = _run(
            "discord.ban_member",
            {
                "guild_id": "g1",
                "user_id": "u1",
                "delete_message_seconds": 3600,
                "confirm": True,
            },
            status=204,
        )
        _assert_call(
            call,
            "PUT",
            "/guilds/g1/bans/u1",
            body={"delete_message_seconds": 3600},
        )
        assert result["banned"] is True

    def test_unban_member(self):
        result, call = _run(
            "discord.unban_member",
            {"guild_id": "g1", "user_id": "u1", "confirm": True},
            status=204,
        )
        _assert_call(call, "DELETE", "/guilds/g1/bans/u1")
        assert result["unbanned"] is True

    def test_bulk_ban(self):
        result, call = _run(
            "discord.bulk_ban",
            {"guild_id": "g1", "user_ids": ["u1", "u2"], "confirm": True},
            body={"banned_users": ["u1"], "failed_users": ["u2"]},
        )
        _assert_call(
            call, "POST", "/guilds/g1/bulk-ban", body={"user_ids": ["u1", "u2"]}
        )
        assert result["failed_users"] == ["u2"]

    def test_bulk_ban_rejects_too_many(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "discord.bulk_ban",
                {
                    "guild_id": "g1",
                    "user_ids": [str(i) for i in range(201)],
                    "confirm": True,
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


class TestRoles:
    def test_get_role(self):
        result, call = _run(
            "discord.get_role",
            {"guild_id": "g1", "role_id": "r1"},
            body={"id": "r1", "name": "Mod"},
        )
        _assert_call(call, "GET", "/guilds/g1/roles/r1")
        assert result["role"]["name"] == "Mod"

    def test_create_role(self):
        result, call = _run(
            "discord.create_role",
            {"guild_id": "g1", "name": "Mod", "permissions": "8", "hoist": True},
            body={"id": "r2", "name": "Mod"},
        )
        _assert_call(
            call,
            "POST",
            "/guilds/g1/roles",
            body={"name": "Mod", "permissions": "8", "hoist": True},
        )
        assert result["role"]["id"] == "r2"

    def test_modify_and_delete_role(self):
        _, call = _run(
            "discord.modify_role",
            {"guild_id": "g1", "role_id": "r1", "color": 255},
            body={"id": "r1"},
        )
        _assert_call(call, "PATCH", "/guilds/g1/roles/r1", body={"color": 255})
        result, call = _run(
            "discord.delete_role",
            {"guild_id": "g1", "role_id": "r1", "confirm": True},
            status=204,
        )
        _assert_call(call, "DELETE", "/guilds/g1/roles/r1")
        assert result["deleted"] is True

    def test_modify_role_positions(self):
        positions = [{"id": "r1", "position": 3}]
        result, call = _run(
            "discord.modify_role_positions",
            {"guild_id": "g1", "positions": positions},
            body=[{"id": "r1", "position": 3}],
        )
        _assert_call(call, "PATCH", "/guilds/g1/roles", body=positions)
        assert result["roles"][0]["position"] == 3

    def test_role_member_counts(self):
        result, call = _run(
            "discord.get_role_member_counts", {"guild_id": "g1"}, body={"r1": 4}
        )
        _assert_call(call, "GET", "/guilds/g1/roles/member-counts")
        assert result["counts"] == {"r1": 4}


# ---- emoji / stickers / soundboard ------------------------------------------


class TestEmoji:
    def test_get_emoji(self):
        result, call = _run(
            "discord.get_emoji",
            {"guild_id": "g1", "emoji_id": "e1"},
            body={"id": "e1", "name": "party", "user": {"id": "u1"}},
        )
        _assert_call(call, "GET", "/guilds/g1/emojis/e1")
        assert result["emoji"]["user"]["id"] == "u1"

    def test_create_emoji(self):
        result, call = _run(
            "discord.create_emoji",
            {"guild_id": "g1", "name": "party", "image": "data:image/png;base64,AA"},
            body={"id": "e2", "name": "party"},
        )
        _assert_call(
            call,
            "POST",
            "/guilds/g1/emojis",
            body={"name": "party", "image": "data:image/png;base64,AA"},
        )
        assert result["emoji"]["id"] == "e2"

    def test_create_emoji_requires_image(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "discord.create_emoji", {"guild_id": "g1", "name": "x"}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST

    def test_modify_and_delete_emoji(self):
        _, call = _run(
            "discord.modify_emoji",
            {"guild_id": "g1", "emoji_id": "e1", "roles": ["r1"]},
            body={"id": "e1"},
        )
        _assert_call(call, "PATCH", "/guilds/g1/emojis/e1", body={"roles": ["r1"]})
        result, call = _run(
            "discord.delete_emoji", {"guild_id": "g1", "emoji_id": "e1"}, status=204
        )
        _assert_call(call, "DELETE", "/guilds/g1/emojis/e1")
        assert result["deleted"] is True


class TestStickers:
    def test_guild_stickers(self):
        result, call = _run(
            "discord.list_guild_stickers",
            {"guild_id": "g1"},
            body=[{"id": "s1", "name": "wave", "format_type": 1}],
        )
        _assert_call(call, "GET", "/guilds/g1/stickers")
        assert result["stickers"][0]["format_type"] == 1
        _, call = _run(
            "discord.get_guild_sticker",
            {"guild_id": "g1", "sticker_id": "s1"},
            body={"id": "s1"},
        )
        _assert_call(call, "GET", "/guilds/g1/stickers/s1")
        _, call = _run(
            "discord.modify_guild_sticker",
            {"guild_id": "g1", "sticker_id": "s1", "tags": "wave"},
            body={"id": "s1"},
        )
        _assert_call(call, "PATCH", "/guilds/g1/stickers/s1", body={"tags": "wave"})
        result, call = _run(
            "discord.delete_guild_sticker",
            {"guild_id": "g1", "sticker_id": "s1"},
            status=204,
        )
        _assert_call(call, "DELETE", "/guilds/g1/stickers/s1")
        assert result["deleted"] is True

    def test_create_guild_sticker_uploads_multipart(self):
        png = b"\x89PNG\r\n\x1a\nfake"
        uri = "data:image/png;base64," + base64.b64encode(png).decode()
        result, call = _run(
            "discord.create_guild_sticker",
            {
                "guild_id": "g1",
                "name": "wave",
                "tags": "wave",
                "file": uri,
                "reason": "new sticker",
            },
            body={"id": "s2", "name": "wave", "format_type": 1},
        )
        _assert_call(call, "POST", "/guilds/g1/stickers")
        assert call.kwargs["data"] == {
            "name": "wave",
            "tags": "wave",
            "description": "",
        }
        assert call.kwargs["files"] == {"file": ("sticker.png", png, "image/png")}
        assert "json" not in call.kwargs
        assert "Content-Type" not in call.kwargs["headers"]
        assert call.kwargs["headers"]["X-Audit-Log-Reason"] == "new%20sticker"
        assert result["sticker"]["id"] == "s2"

    @pytest.mark.parametrize(
        "file",
        [
            "not-a-data-uri",
            "data:image/jpeg;base64,AAAA",
            "data:image/png;base64,***",
            "data:image/png;base64,"
            + base64.b64encode(b"x" * (512 * 1024 + 1)).decode(),
        ],
    )
    def test_create_guild_sticker_rejects_bad_file(self, file):
        session = fake_session([])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "discord.create_guild_sticker",
                {"guild_id": "g1", "name": "wave", "tags": "wave", "file": file},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()

    def test_standard_stickers(self):
        _, call = _run("discord.get_sticker", {"sticker_id": "s9"}, body={"id": "s9"})
        _assert_call(call, "GET", "/stickers/s9")
        result, call = _run(
            "discord.list_sticker_packs",
            {},
            body={"sticker_packs": [{"id": "p1", "stickers": [{"id": "s9"}]}]},
        )
        _assert_call(call, "GET", "/sticker-packs")
        assert result["sticker_packs"][0]["stickers"][0]["id"] == "s9"
        _, call = _run("discord.get_sticker_pack", {"pack_id": "p1"}, body={"id": "p1"})
        _assert_call(call, "GET", "/sticker-packs/p1")


class TestSoundboard:
    def test_list_sounds(self):
        result, call = _run(
            "discord.list_default_soundboard_sounds",
            {},
            body=[{"sound_id": "1", "name": "quack"}],
        )
        _assert_call(call, "GET", "/soundboard-default-sounds")
        assert result["sounds"][0]["name"] == "quack"
        result, call = _run(
            "discord.list_guild_soundboard_sounds",
            {"guild_id": "g1"},
            body={"items": [{"sound_id": "s1", "guild_id": "g1"}]},
        )
        _assert_call(call, "GET", "/guilds/g1/soundboard-sounds")
        assert result["sounds"][0]["sound_id"] == "s1"

    def test_get_create_modify_delete(self):
        _, call = _run(
            "discord.get_guild_soundboard_sound",
            {"guild_id": "g1", "sound_id": "s1"},
            body={"sound_id": "s1"},
        )
        _assert_call(call, "GET", "/guilds/g1/soundboard-sounds/s1")
        result, call = _run(
            "discord.create_guild_soundboard_sound",
            {
                "guild_id": "g1",
                "name": "horn",
                "sound": "data:audio/mpeg;base64,AA",
                "volume": 0.5,
            },
            body={"sound_id": "s2", "name": "horn"},
        )
        _assert_call(
            call,
            "POST",
            "/guilds/g1/soundboard-sounds",
            body={"name": "horn", "sound": "data:audio/mpeg;base64,AA", "volume": 0.5},
        )
        assert result["sound"]["sound_id"] == "s2"
        _, call = _run(
            "discord.modify_guild_soundboard_sound",
            {"guild_id": "g1", "sound_id": "s2", "emoji_name": ""},
            body={"sound_id": "s2"},
        )
        _assert_call(
            call,
            "PATCH",
            "/guilds/g1/soundboard-sounds/s2",
            body={"emoji_name": None},
        )
        result, call = _run(
            "discord.delete_guild_soundboard_sound",
            {"guild_id": "g1", "sound_id": "s2"},
            status=204,
        )
        _assert_call(call, "DELETE", "/guilds/g1/soundboard-sounds/s2")
        assert result["deleted"] is True

    def test_send_soundboard_sound(self):
        result, call = _run(
            "discord.send_soundboard_sound",
            {"channel_id": "v1", "sound_id": "1", "source_guild_id": "g2"},
            status=204,
        )
        _assert_call(
            call,
            "POST",
            "/channels/v1/send-soundboard-sound",
            body={"sound_id": "1", "source_guild_id": "g2"},
        )
        assert result["sent"] is True


# ---- events / stage / automod / invites -------------------------------------


class TestScheduledEventsExtended:
    def test_list_event_users(self):
        result, call = _run(
            "discord.list_scheduled_event_users",
            {"guild_id": "g1", "event_id": "e1", "with_member": True},
            body=[
                {"user": {"id": "u1"}, "member": {"user": {"id": "u1"}, "nick": "A"}}
            ],
        )
        _assert_call(
            call,
            "GET",
            "/guilds/g1/scheduled-events/e1/users",
            query={"limit": "100", "with_member": "true"},
        )
        assert result["users"][0]["member"]["nick"] == "A"

    def test_modify_event_to_external(self):
        _, call = _run(
            "discord.modify_scheduled_event",
            {
                "guild_id": "g1",
                "event_id": "e1",
                "entity_type": 3,
                "channel_id": "",
                "entity_metadata": {"location": "Park"},
                "scheduled_end_time": "2026-11-01T12:00:00Z",
            },
            body={"id": "e1"},
        )
        _assert_call(
            call,
            "PATCH",
            "/guilds/g1/scheduled-events/e1",
            body={
                "entity_type": 3,
                "entity_metadata": {"location": "Park"},
                "channel_id": None,
                "scheduled_end_time": "2026-11-01T12:00:00Z",
            },
        )


class TestStageInstances:
    def test_create(self):
        result, call = _run(
            "discord.create_stage_instance",
            {"channel_id": "s1", "topic": "AMA", "send_start_notification": True},
            body={"id": "i1", "channel_id": "s1", "topic": "AMA"},
        )
        _assert_call(
            call,
            "POST",
            "/stage-instances",
            body={"channel_id": "s1", "topic": "AMA", "send_start_notification": True},
        )
        assert result["stage_instance"]["topic"] == "AMA"

    def test_get_modify_delete(self):
        _, call = _run("discord.get_stage_instance", {"channel_id": "s1"}, body={})
        _assert_call(call, "GET", "/stage-instances/s1")
        _, call = _run(
            "discord.modify_stage_instance",
            {"channel_id": "s1", "topic": "Q&A"},
            body={"topic": "Q&A"},
        )
        _assert_call(call, "PATCH", "/stage-instances/s1", body={"topic": "Q&A"})
        result, call = _run(
            "discord.delete_stage_instance", {"channel_id": "s1"}, status=204
        )
        _assert_call(call, "DELETE", "/stage-instances/s1")
        assert result["deleted"] is True


class TestAutoModeration:
    def test_list_and_get(self):
        result, call = _run(
            "discord.list_auto_moderation_rules",
            {"guild_id": "g1"},
            body=[{"id": "r1", "name": "Words", "trigger_type": 1}],
        )
        _assert_call(call, "GET", "/guilds/g1/auto-moderation/rules")
        assert result["rules"][0]["trigger_type"] == 1
        _, call = _run(
            "discord.get_auto_moderation_rule",
            {"guild_id": "g1", "rule_id": "r1"},
            body={"id": "r1"},
        )
        _assert_call(call, "GET", "/guilds/g1/auto-moderation/rules/r1")

    def test_create(self):
        actions = [{"type": 1}]
        result, call = _run(
            "discord.create_auto_moderation_rule",
            {
                "guild_id": "g1",
                "name": "Words",
                "event_type": 1,
                "trigger_type": 1,
                "trigger_metadata": {"keyword_filter": ["bad"]},
                "actions": actions,
                "enabled": True,
            },
            body={"id": "r2", "name": "Words"},
        )
        _assert_call(
            call,
            "POST",
            "/guilds/g1/auto-moderation/rules",
            body={
                "name": "Words",
                "event_type": 1,
                "trigger_type": 1,
                "actions": actions,
                "trigger_metadata": {"keyword_filter": ["bad"]},
                "enabled": True,
            },
        )
        assert result["rule"]["id"] == "r2"

    def test_modify_and_delete(self):
        _, call = _run(
            "discord.modify_auto_moderation_rule",
            {"guild_id": "g1", "rule_id": "r1", "enabled": False},
            body={"id": "r1"},
        )
        _assert_call(
            call,
            "PATCH",
            "/guilds/g1/auto-moderation/rules/r1",
            body={"enabled": False},
        )
        result, call = _run(
            "discord.delete_auto_moderation_rule",
            {"guild_id": "g1", "rule_id": "r1"},
            status=204,
        )
        _assert_call(call, "DELETE", "/guilds/g1/auto-moderation/rules/r1")
        assert result["deleted"] is True


class TestInvites:
    def test_get_invite(self):
        result, call = _run(
            "discord.get_invite",
            {"invite_code": "abc", "with_counts": True},
            body={"code": "abc", "approximate_member_count": 10},
        )
        _assert_call(call, "GET", "/invites/abc", query={"with_counts": "true"})
        assert result["invite"]["approximate_member_count"] == 10

    def test_delete_invite(self):
        result, call = _run(
            "discord.delete_invite", {"invite_code": "abc"}, body={"code": "abc"}
        )
        _assert_call(call, "DELETE", "/invites/abc")
        assert result["invite"]["code"] == "abc"

    def test_list_target_users_parses_csv(self):
        result, call = _run(
            "discord.list_invite_target_users",
            {"invite_code": "abc"},
            body=None,
            status=200,
        )
        _assert_call(call, "GET", "/invites/abc/target-users")
        assert result == {"user_ids": []}
        session = fake_session([FakeResponse(200, text="user_id\n111\n222\n")])
        result = _adapter_with(session).execute(
            "discord.list_invite_target_users", {"invite_code": "abc"}, _credentials()
        )
        assert result == {"user_ids": ["111", "222"]}

    def test_target_user_writes(self):
        _, call = _run(
            "discord.add_invite_target_user",
            {"invite_code": "abc", "user_id": "u1"},
            status=204,
        )
        _assert_call(call, "PUT", "/invites/abc/target-users/u1")
        _, call = _run(
            "discord.remove_invite_target_user",
            {"invite_code": "abc", "user_id": "u1"},
            status=204,
        )
        _assert_call(call, "DELETE", "/invites/abc/target-users/u1")
        result, call = _run(
            "discord.bulk_add_invite_target_users",
            {"invite_code": "abc", "user_ids": ["u1", "u2"]},
            status=204,
        )
        _assert_call(
            call,
            "POST",
            "/invites/abc/target-users/bulk-add",
            body={"user_ids": ["u1", "u2"]},
        )
        assert result["count"] == 2
        _, call = _run(
            "discord.bulk_remove_invite_target_users",
            {"invite_code": "abc", "user_ids": ["u1"]},
            status=204,
        )
        _assert_call(call, "POST", "/invites/abc/target-users/bulk-delete")

    def test_job_status(self):
        result, call = _run(
            "discord.get_invite_target_users_job_status",
            {"invite_code": "abc"},
            body={"status": 2, "total_users": 5, "processed_users": 5},
        )
        _assert_call(call, "GET", "/invites/abc/target-users/job-status")
        assert result["status"] == 2


# ---- webhooks (extended) / users --------------------------------------------


class TestWebhooksExtended:
    def test_list_guild_webhooks_drops_token(self):
        result, call = _run(
            "discord.list_guild_webhooks",
            {"guild_id": "g1"},
            body=[{"id": "w1", "token": "SECRET", "name": "CI"}],
        )
        _assert_call(call, "GET", "/guilds/g1/webhooks")
        assert result["webhooks"][0]["name"] == "CI"
        assert "SECRET" not in str(result)

    def test_get_webhook_drops_token(self):
        result, call = _run(
            "discord.get_webhook",
            {"webhook_id": "w1"},
            body={
                "id": "w1",
                "token": "SECRET",
                "url": "https://discord.com/api/webhooks/w1/SECRET",
            },
        )
        _assert_call(call, "GET", "/webhooks/w1")
        assert "token" not in result["webhook"]
        assert "url" not in result["webhook"]
        assert "SECRET" not in str(result)

    def test_create_webhook_drops_execute_url(self):
        result, _ = _run(
            "discord.create_webhook",
            {"channel_id": "c1", "name": "CI"},
            body={
                "id": "w1",
                "type": 1,
                "token": "SECRET",
                "url": "https://discord.com/api/webhooks/w1/SECRET",
            },
        )
        assert result["webhook"]["id"] == "w1"
        assert "SECRET" not in str(result)

    def test_modify_webhook(self):
        _, call = _run(
            "discord.modify_webhook",
            {"webhook_id": "w1", "name": "Bot", "avatar": ""},
            body={"id": "w1"},
        )
        _assert_call(
            call, "PATCH", "/webhooks/w1", body={"name": "Bot", "avatar": None}
        )

    def test_webhook_messages(self):
        base = {"webhook_id": "w1", "webhook_token": "tok", "message_id": "m1"}
        result, call = _run(
            "discord.get_webhook_message",
            {**base, "thread_id": "t1"},
            body={"id": "m1", "content": "hi"},
        )
        _assert_call(
            call, "GET", "/webhooks/w1/tok/messages/m1", query={"thread_id": "t1"}
        )
        assert result["message"]["content"] == "hi"
        _, call = _run(
            "discord.edit_webhook_message",
            {**base, "content": "edited"},
            body={"id": "m1"},
        )
        _assert_call(
            call, "PATCH", "/webhooks/w1/tok/messages/m1", body={"content": "edited"}
        )
        result, call = _run("discord.delete_webhook_message", base, status=204)
        _assert_call(call, "DELETE", "/webhooks/w1/tok/messages/m1")
        assert result["deleted"] is True

    def test_webhook_components_send_with_components(self):
        components = [{"type": 1, "components": []}]
        _, call = _run(
            "discord.execute_webhook",
            {"webhook_id": "w1", "webhook_token": "tok", "components": components},
            body={"id": "m1"},
        )
        _assert_call(
            call,
            "POST",
            "/webhooks/w1/tok",
            query={"wait": "true", "with_components": "true"},
            body={"components": components},
        )
        _, call = _run(
            "discord.edit_webhook_message",
            {
                "webhook_id": "w1",
                "webhook_token": "tok",
                "message_id": "m1",
                "thread_id": "t1",
                "components": components,
            },
            body={"id": "m1"},
        )
        _assert_call(
            call,
            "PATCH",
            "/webhooks/w1/tok/messages/m1",
            query={"thread_id": "t1", "with_components": "true"},
            body={"components": components},
        )

    def test_execute_webhook_into_forum(self):
        _, call = _run(
            "discord.execute_webhook",
            {
                "webhook_id": "w1",
                "webhook_token": "tok",
                "content": "hi",
                "thread_name": "New post",
            },
            body={"id": "m1"},
        )
        _assert_call(
            call,
            "POST",
            "/webhooks/w1/tok",
            query={"wait": "true"},
            body={"content": "hi", "thread_name": "New post"},
        )

    def test_execute_webhook_in_thread(self):
        _, call = _run(
            "discord.execute_webhook",
            {
                "webhook_id": "w1",
                "webhook_token": "tok",
                "content": "hi",
                "thread_id": "t1",
            },
            body={"id": "m1"},
        )
        _assert_call(
            call, "POST", "/webhooks/w1/tok", query={"wait": "true", "thread_id": "t1"}
        )


class TestUsers:
    def test_get_user(self):
        result, call = _run(
            "discord.get_user",
            {"user_id": "u1"},
            body={"id": "u1", "username": "al", "banner": "b"},
        )
        _assert_call(call, "GET", "/users/u1")
        assert result["user"]["banner"] == "b"

    def test_modify_current_user(self):
        result, call = _run(
            "discord.modify_current_user",
            {"username": "helper", "banner": ""},
            body={"id": "bot", "username": "helper"},
        )
        _assert_call(
            call, "PATCH", "/users/@me", body={"username": "helper", "banner": None}
        )
        assert result["user"]["username"] == "helper"

    def test_modify_current_user_requires_field(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("discord.modify_current_user", {}, _credentials())
        assert exc.value.code == BAD_REQUEST


# ---- application / commands / monetization ----------------------------------


def _run_app(capability, params, body=None, status=200):
    """Run with application_id resolved from GET /applications/@me first."""
    second = (
        FakeResponse(status, json_body=body)
        if body is not None
        else FakeResponse(status, text="")
    )
    session = fake_session([FakeResponse(200, json_body={"id": "app1"}), second])
    result = _adapter_with(session).execute(capability, params, _credentials())
    first, last = session.request.call_args_list
    _assert_call(first, "GET", "/applications/@me")
    return result, last


class TestApplication:
    def test_get_application(self):
        result, call = _run(
            "discord.get_application",
            {},
            body={"id": "app1", "name": "Bot", "bot": {"id": "b1"}, "team": None},
        )
        _assert_call(call, "GET", "/applications/@me")
        assert result["application"]["bot"]["id"] == "b1"

    def test_modify_application(self):
        _, call = _run(
            "discord.modify_application",
            {"description": "hi", "interactions_endpoint_url": ""},
            body={"id": "app1"},
        )
        _assert_call(
            call,
            "PATCH",
            "/applications/@me",
            body={"description": "hi", "interactions_endpoint_url": None},
        )

    def test_modify_application_requires_field(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("discord.modify_application", {}, _credentials())
        assert exc.value.code == BAD_REQUEST


class TestApplicationCommands:
    def test_list_global_resolves_application(self):
        result, call = _run_app(
            "discord.list_application_commands",
            {"with_localizations": True},
            body=[{"id": "c1", "name": "ping"}],
        )
        _assert_call(
            call,
            "GET",
            "/applications/app1/commands",
            query={"with_localizations": "true"},
        )
        assert result["commands"][0]["name"] == "ping"

    def test_guild_commands_with_explicit_application(self):
        result, call = _run(
            "discord.get_application_command",
            {"application_id": "a2", "guild_id": "g1", "command_id": "c1"},
            body={"id": "c1"},
        )
        _assert_call(call, "GET", "/applications/a2/guilds/g1/commands/c1")
        assert result["command"]["id"] == "c1"

    def test_create_modify_delete(self):
        _, call = _run(
            "discord.create_application_command",
            {"application_id": "a2", "name": "ping", "description": "Pong"},
            body={"id": "c1"},
        )
        _assert_call(
            call,
            "POST",
            "/applications/a2/commands",
            body={"name": "ping", "description": "Pong"},
        )
        _, call = _run(
            "discord.modify_application_command",
            {"application_id": "a2", "command_id": "c1", "nsfw": False},
            body={"id": "c1"},
        )
        _assert_call(
            call, "PATCH", "/applications/a2/commands/c1", body={"nsfw": False}
        )
        result, call = _run(
            "discord.delete_application_command",
            {"application_id": "a2", "command_id": "c1"},
            status=204,
        )
        _assert_call(call, "DELETE", "/applications/a2/commands/c1")
        assert result["deleted"] is True

    def test_bulk_overwrite(self):
        commands = [{"name": "ping", "description": "Pong"}]
        result, call = _run(
            "discord.bulk_overwrite_application_commands",
            {
                "application_id": "a2",
                "guild_id": "g1",
                "commands": commands,
                "confirm": True,
            },
            body=[{"id": "c1", "name": "ping"}],
        )
        _assert_call(call, "PUT", "/applications/a2/guilds/g1/commands", body=commands)
        assert result["commands"][0]["id"] == "c1"

    def test_command_permissions(self):
        result, call = _run(
            "discord.list_command_permissions",
            {"application_id": "a2", "guild_id": "g1"},
            body=[{"id": "c1", "permissions": []}],
        )
        _assert_call(call, "GET", "/applications/a2/guilds/g1/commands/permissions")
        assert result["permissions"][0]["id"] == "c1"
        result, call = _run(
            "discord.list_command_permissions",
            {"application_id": "a2", "guild_id": "g1", "command_id": "c1"},
            body={"id": "c1", "permissions": []},
        )
        _assert_call(call, "GET", "/applications/a2/guilds/g1/commands/c1/permissions")
        assert len(result["permissions"]) == 1


class TestApplicationEmoji:
    def test_list(self):
        result, call = _run_app(
            "discord.list_application_emojis",
            {},
            body={"items": [{"id": "e1", "name": "logo"}]},
        )
        _assert_call(call, "GET", "/applications/app1/emojis")
        assert result["emojis"][0]["name"] == "logo"

    def test_crud(self):
        _, call = _run(
            "discord.get_application_emoji",
            {"application_id": "a2", "emoji_id": "e1"},
            body={"id": "e1"},
        )
        _assert_call(call, "GET", "/applications/a2/emojis/e1")
        _, call = _run(
            "discord.create_application_emoji",
            {"application_id": "a2", "name": "logo", "image": "data:x"},
            body={"id": "e2"},
        )
        _assert_call(
            call,
            "POST",
            "/applications/a2/emojis",
            body={"name": "logo", "image": "data:x"},
        )
        _, call = _run(
            "discord.modify_application_emoji",
            {"application_id": "a2", "emoji_id": "e2", "name": "logo2"},
            body={"id": "e2"},
        )
        _assert_call(
            call, "PATCH", "/applications/a2/emojis/e2", body={"name": "logo2"}
        )
        _, call = _run(
            "discord.delete_application_emoji",
            {"application_id": "a2", "emoji_id": "e2"},
            status=204,
        )
        _assert_call(call, "DELETE", "/applications/a2/emojis/e2")


class TestMonetization:
    def test_list_entitlements(self):
        result, call = _run(
            "discord.list_entitlements",
            {
                "application_id": "a2",
                "sku_ids": ["s1", "s2"],
                "exclude_ended": True,
                "user_id": "u1",
            },
            body=[{"id": "en1", "sku_id": "s1", "consumed": False}],
        )
        _assert_call(
            call,
            "GET",
            "/applications/a2/entitlements",
            query={
                "limit": "100",
                "user_id": "u1",
                "sku_ids": "s1,s2",
                "exclude_ended": "true",
            },
        )
        assert result["entitlements"][0]["consumed"] is False

    def test_get_consume_delete(self):
        _, call = _run(
            "discord.get_entitlement",
            {"application_id": "a2", "entitlement_id": "en1"},
            body={"id": "en1"},
        )
        _assert_call(call, "GET", "/applications/a2/entitlements/en1")
        result, call = _run(
            "discord.consume_entitlement",
            {"application_id": "a2", "entitlement_id": "en1"},
            status=204,
        )
        _assert_call(call, "POST", "/applications/a2/entitlements/en1/consume")
        assert result["consumed"] is True
        _, call = _run(
            "discord.delete_test_entitlement",
            {"application_id": "a2", "entitlement_id": "en1"},
            status=204,
        )
        _assert_call(call, "DELETE", "/applications/a2/entitlements/en1")

    def test_create_test_entitlement(self):
        result, call = _run_app(
            "discord.create_test_entitlement",
            {"sku_id": "s1", "owner_id": "u1", "owner_type": 2},
            body={"id": "en2", "sku_id": "s1", "user_id": "u1"},
        )
        _assert_call(
            call,
            "POST",
            "/applications/app1/entitlements",
            body={"sku_id": "s1", "owner_id": "u1", "owner_type": 2},
        )
        assert result["entitlement"]["user_id"] == "u1"

    def test_skus_and_subscriptions(self):
        result, call = _run(
            "discord.list_skus",
            {"application_id": "a2"},
            body=[{"id": "s1", "type": 5, "name": "Pro"}],
        )
        _assert_call(call, "GET", "/applications/a2/skus")
        assert result["skus"][0]["name"] == "Pro"
        result, call = _run(
            "discord.list_sku_subscriptions",
            {"sku_id": "s1", "user_id": "u1"},
            body=[{"id": "sub1", "status": 0}],
        )
        _assert_call(
            call,
            "GET",
            "/skus/s1/subscriptions",
            query={"user_id": "u1", "limit": "50"},
        )
        assert result["subscriptions"][0]["id"] == "sub1"
        _, call = _run(
            "discord.get_sku_subscription",
            {"sku_id": "s1", "subscription_id": "sub1"},
            body={"id": "sub1"},
        )
        _assert_call(call, "GET", "/skus/s1/subscriptions/sub1")


class TestRoleConnectionsAndActivities:
    def test_role_connection_metadata(self):
        result, call = _run(
            "discord.get_role_connection_metadata",
            {"application_id": "a2"},
            body=[{"key": "level"}],
        )
        _assert_call(call, "GET", "/applications/a2/role-connections/metadata")
        assert result["records"][0]["key"] == "level"
        records = [{"type": 2, "key": "level", "name": "Level", "description": "d"}]
        _, call = _run(
            "discord.update_role_connection_metadata",
            {"application_id": "a2", "records": records},
            body=records,
        )
        _assert_call(
            call, "PUT", "/applications/a2/role-connections/metadata", body=records
        )

    def test_update_role_connection_metadata_limit(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "discord.update_role_connection_metadata",
                {"application_id": "a2", "records": [{}] * 6},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_activity_instance(self):
        result, call = _run(
            "discord.get_activity_instance",
            {"application_id": "a2", "instance_id": "i-1"},
            body={"instance_id": "i-1", "users": ["u1"]},
        )
        _assert_call(call, "GET", "/applications/a2/activity-instances/i-1")
        assert result["instance"]["users"] == ["u1"]


# ---- lobbies ----------------------------------------------------------------


class TestLobbies:
    def test_create_and_get(self):
        result, call = _run(
            "discord.create_lobby",
            {"metadata": {"mode": "duo"}, "idle_timeout_seconds": 60},
            body={"id": "l1", "members": [], "linked_channel": None},
        )
        _assert_call(
            call,
            "POST",
            "/lobbies",
            body={"metadata": {"mode": "duo"}, "idle_timeout_seconds": 60},
        )
        assert result["lobby"]["id"] == "l1"
        result, call = _run(
            "discord.get_lobby",
            {"lobby_id": "l1"},
            body={"id": "l1", "linked_channel": {"id": "c1"}},
        )
        _assert_call(call, "GET", "/lobbies/l1")
        assert result["lobby"]["linked_channel"]["id"] == "c1"

    def test_modify_and_delete(self):
        _, call = _run(
            "discord.modify_lobby",
            {"lobby_id": "l1", "metadata": {"a": "b"}},
            body={"id": "l1"},
        )
        _assert_call(call, "PATCH", "/lobbies/l1", body={"metadata": {"a": "b"}})
        _, call = _run(
            "discord.modify_lobby",
            {"lobby_id": "l1", "metadata": None},
            body={"id": "l1"},
        )
        _assert_call(call, "PATCH", "/lobbies/l1", body={"metadata": None})
        result, call = _run("discord.delete_lobby", {"lobby_id": "l1"}, status=204)
        _assert_call(call, "DELETE", "/lobbies/l1")
        assert result["deleted"] is True

    def test_members(self):
        result, call = _run(
            "discord.add_lobby_member",
            {"lobby_id": "l1", "user_id": "u1", "flags": 1},
            body={"id": "u1", "flags": 1},
        )
        _assert_call(call, "PUT", "/lobbies/l1/members/u1", body={"flags": 1})
        assert result["member"]["flags"] == 1
        _, call = _run(
            "discord.add_lobby_member",
            {
                "lobby_id": "l1",
                "user_id": "u1",
                "additional_name": "",
                "metadata": None,
            },
            body={"id": "u1"},
        )
        _assert_call(
            call,
            "PUT",
            "/lobbies/l1/members/u1",
            body={"metadata": None, "additional_name": None},
        )
        _, call = _run(
            "discord.remove_lobby_member",
            {"lobby_id": "l1", "user_id": "u1"},
            status=204,
        )
        _assert_call(call, "DELETE", "/lobbies/l1/members/u1")
        members = [{"id": "u2"}, {"id": "u3", "remove_member": True}]
        result, call = _run(
            "discord.bulk_update_lobby_members",
            {"lobby_id": "l1", "members": members},
            body=[{"id": "u2"}],
        )
        _assert_call(call, "POST", "/lobbies/l1/members/bulk", body=members)
        assert result["members"] == [{"id": "u2"}]

    def test_moderation_metadata_and_invite(self):
        _, call = _run(
            "discord.set_lobby_message_moderation_metadata",
            {"lobby_id": "l1", "message_id": "m1", "metadata": {"flag": "ok"}},
            status=204,
        )
        _assert_call(
            call,
            "PUT",
            "/lobbies/l1/messages/m1/moderation-metadata",
            body={"flag": "ok"},
        )
        result, call = _run(
            "discord.create_lobby_invite",
            {"lobby_id": "l1", "user_id": "u1"},
            body={"code": "inv"},
        )
        _assert_call(call, "POST", "/lobbies/l1/members/u1/invites")
        assert result == {"code": "inv"}

    def test_moderation_metadata_key_limit(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "discord.set_lobby_message_moderation_metadata",
                {
                    "lobby_id": "l1",
                    "message_id": "m1",
                    "metadata": {str(i): "x" for i in range(6)},
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST
