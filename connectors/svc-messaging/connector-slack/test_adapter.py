"""Tests for the Slack adapter."""

import base64
import json

import pytest
import requests
from constellation_connector import (
    BAD_REQUEST,
    INVALID_TOKEN,
    NETWORK_ERROR,
    NOT_FOUND,
    RATE_LIMITED,
    UPSTREAM_ERROR,
    ExecutionError,
)
from constellation_connector.testing import FakeResponse, fake_session

from adapter import API_BASE, SlackAdapter
from capabilities import CAPABILITIES

_MUTATING = {
    "slack.create_channel",
    "slack.add_reaction",
    "slack.send_message",
    "slack.upload_file",
    "slack.update_message",
    "slack.delete_message",
    "slack.send_ephemeral",
    "slack.send_me_message",
    "slack.schedule_message",
    "slack.delete_scheduled_message",
    "slack.join_channel",
    "slack.leave_channel",
    "slack.invite_to_channel",
    "slack.remove_from_channel",
    "slack.archive_channel",
    "slack.unarchive_channel",
    "slack.rename_channel",
    "slack.set_channel_topic",
    "slack.set_channel_purpose",
    "slack.open_conversation",
    "slack.close_conversation",
    "slack.mark_read",
    "slack.remove_reaction",
    "slack.pin_message",
    "slack.unpin_message",
    "slack.add_bookmark",
    "slack.edit_bookmark",
    "slack.remove_bookmark",
    "slack.set_presence",
    "slack.delete_file",
    "slack.create_usergroup",
    "slack.update_usergroup",
    "slack.disable_usergroup",
    "slack.enable_usergroup",
    "slack.set_usergroup_members",
    "slack.publish_home_view",
    "slack.create_canvas",
    "slack.create_channel_canvas",
    "slack.edit_canvas",
    "slack.delete_canvas",
    "slack.set_canvas_access",
    "slack.remove_canvas_access",
    "slack.start_stream",
    "slack.append_stream",
    "slack.stop_stream",
    "slack.unfurl_links",
    "slack.set_assistant_status",
    "slack.set_assistant_prompts",
    "slack.set_assistant_title",
    "slack.open_view",
    "slack.push_view",
    "slack.update_view",
    "slack.add_call",
    "slack.update_call",
    "slack.end_call",
    "slack.add_call_participants",
    "slack.remove_call_participants",
    "slack.add_remote_file",
    "slack.update_remote_file",
    "slack.remove_remote_file",
    "slack.share_remote_file",
    "slack.disconnect_external_team",
    "slack.create_list",
    "slack.update_list",
    "slack.create_list_item",
    "slack.update_list_items",
    "slack.delete_list_item",
    "slack.delete_list_items",
    "slack.set_list_access",
    "slack.remove_list_access",
    "slack.send_connect_invite",
    "slack.accept_connect_invite",
    "slack.approve_connect_invite",
    "slack.decline_connect_invite",
    "slack.set_external_invite_permissions",
    "slack.approve_connect_invite_request",
    "slack.deny_connect_invite_request",
    "slack.complete_workflow_step",
    "slack.fail_workflow_step",
    "slack.export_form_responses",
    "slack.add_featured_workflows",
    "slack.remove_featured_workflows",
    "slack.set_featured_workflows",
    "slack.set_agent_session_status",
    "slack.rename_agent_session",
    "slack.create_code_channel",
    "slack.archive_code_channel",
    "slack.set_code_channel_canvas_content",
    "slack.set_code_channel_view",
    "slack.remove_code_channel_view",
    "slack.set_code_channel_commands",
    "slack.set_code_channel_properties",
    "slack.present_work_object_details",
    "slack.present_work_object_comments",
    "slack.acknowledge_work_object_comment",
    "slack.start_list_export",
}
_UPLOAD_URL = "https://files.slack.com/upload/v1/ABC123"


def _adapter_with(session) -> SlackAdapter:
    return SlackAdapter(session=session)


@pytest.fixture(autouse=True)
def _no_sleep(monkeypatch):
    def fail(seconds):
        raise AssertionError(f"adapter slept {seconds}s")

    monkeypatch.setattr("time.sleep", fail)


def _creds(**overrides) -> dict:
    return {"access_token": "test-token", "token_type": "bot", **overrides}


def _ok(**body) -> FakeResponse:
    return FakeResponse(200, json_body={"ok": True, **body})


def _err(code: str, **extra) -> FakeResponse:
    return FakeResponse(200, json_body={"ok": False, "error": code, **extra})


def _call(session, index: int = 0):
    args, kwargs = session.request.call_args_list[index]
    return args[0], args[1], kwargs


def _json_body(session, index: int = 0) -> dict:
    _, _, kwargs = _call(session, index)
    assert kwargs["headers"]["Content-Type"] == "application/json; charset=utf-8"
    return json.loads(kwargs["data"])


# ---- capability declarations ------------------------------------------------


class TestDeclarations:
    def test_mutating_tools_are_not_read(self):
        for cap in CAPABILITIES:
            expected = cap["capability_id"] in _MUTATING
            assert (cap["effect"] != "read") is expected, cap["capability_id"]

    def test_ids_and_provider(self):
        ids = [c["capability_id"] for c in CAPABILITIES]
        assert len(ids) == len(set(ids))
        for cap in CAPABILITIES:
            assert cap["provider"] == "slack"
            assert cap["capability_id"].startswith("slack.")

    def test_every_capability_has_a_handler(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("slack.nope", {}, _creds())
        assert exc.value.code == BAD_REQUEST
        for cap in CAPABILITIES:
            try:
                adapter.execute(cap["capability_id"], {}, {})
            except ExecutionError as e:
                assert "unknown capability" not in e.message

    def test_required_scopes_are_requested_by_scope_options(self):
        for cap in CAPABILITIES:
            offered = {
                opt["scope"]
                for opt in cap["scope_options"]
                if cap["capability_id"] in opt["capabilities"]
            }
            for scope in cap["required_scopes"]:
                assert scope in offered, (cap["capability_id"], scope)

    def test_scope_options_reference_known_capabilities(self):
        known = {c["capability_id"] for c in CAPABILITIES}
        for cap in CAPABILITIES:
            for opt in cap["scope_options"]:
                assert set(opt["capabilities"]) <= known

    def test_x_enum_from_targets_known(self):
        known = {c["capability_id"] for c in CAPABILITIES}

        def walk(node):
            if isinstance(node, dict):
                target = node.get("x-enum-from")
                if isinstance(target, str):
                    assert target in known, target
                for v in node.values():
                    walk(v)
            elif isinstance(node, list):
                for item in node:
                    walk(item)

        for cap in CAPABILITIES:
            walk(cap["parameter_schema"])

    def test_list_cells_declare_value_keys(self):
        caps = {c["capability_id"]: c for c in CAPABILITIES}
        create = caps["slack.create_list_item"]["parameter_schema"]["properties"]
        update = caps["slack.update_list_items"]["parameter_schema"]["properties"]
        for cell in (create["initial_fields"]["items"], update["cells"]["items"]):
            assert {"column_id", "rich_text", "select", "user", "date"} <= set(
                cell["properties"]
            )
            for prop in cell["properties"].values():
                assert prop["description"]
                assert len(prop["description"]) <= 100

    def test_parameter_descriptions_follow_conventions(self):
        for cap in CAPABILITIES:
            props = cap["parameter_schema"].get("properties", {})
            for name, prop in props.items():
                desc = prop.get("description", "")
                assert desc, (cap["capability_id"], name)
                assert "—" not in desc and "–" not in desc
                assert len(desc) <= 100, (cap["capability_id"], name)


# ---- auth -------------------------------------------------------------------


class TestAuth:
    def test_uses_per_request_bearer_token(self, monkeypatch):
        monkeypatch.setenv("SLACK_BOT_TOKEN", "env-token")
        session = fake_session([_ok(team_id="T1"), _ok(team_id="T2")])
        adapter = _adapter_with(session)

        adapter.execute("slack.get_me", {}, _creds(access_token="token-one"))
        adapter.execute("slack.get_me", {}, _creds(access_token="token-two"))

        _, _, first = _call(session, 0)
        _, _, second = _call(session, 1)
        assert first["headers"]["Authorization"] == "Bearer token-one"
        assert second["headers"]["Authorization"] == "Bearer token-two"

    def test_missing_token(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("slack.get_me", {}, {"token_type": "bot"})
        assert exc.value.code == BAD_REQUEST


# ---- capabilities -----------------------------------------------------------


class TestGetMe:
    def test_returns_identity(self):
        session = fake_session(
            [
                _ok(
                    url="https://acme.slack.com/",
                    team="Acme",
                    user="constellation",
                    team_id="T123",
                    user_id="U123",
                    bot_id="B123",
                    is_enterprise_install=False,
                )
            ]
        )
        result = _adapter_with(session).execute("slack.get_me", {}, _creds())
        method, url, _ = _call(session)
        assert (method, url) == ("POST", f"{API_BASE}/auth.test")
        assert result == {
            "team_id": "T123",
            "team": "Acme",
            "url": "https://acme.slack.com/",
            "user_id": "U123",
            "user": "constellation",
            "bot_id": "B123",
            "is_enterprise_install": False,
        }


_CHANNEL = {
    "id": "C123",
    "name": "general",
    "is_private": False,
    "is_archived": False,
    "is_member": True,
    "topic": {"value": "Company news", "creator": "U1", "last_set": 0},
    "purpose": {"value": "Everyone", "creator": "U1", "last_set": 0},
    "num_members": 42,
    "created": 1600000000,
}


class TestListChannels:
    def test_first_page(self):
        session = fake_session(
            [
                _ok(
                    channels=[_CHANNEL],
                    response_metadata={"next_cursor": "dXNlcjpVMEc5V0ZYTlo="},
                )
            ]
        )
        result = _adapter_with(session).execute("slack.list_channels", {}, _creds())

        method, url, kwargs = _call(session)
        assert (method, url) == ("POST", f"{API_BASE}/conversations.list")
        assert kwargs["data"] == {
            "types": "public_channel",
            "exclude_archived": "true",
            "limit": "100",
        }
        assert result["next_cursor"] == "dXNlcjpVMEc5V0ZYTlo="
        assert result["channels"] == [
            {
                "id": "C123",
                "name": "general",
                "is_private": False,
                "is_archived": False,
                "is_member": True,
                "topic": "Company news",
                "purpose": "Everyone",
                "num_members": 42,
                "created": 1600000000,
            }
        ]

    def test_next_page_and_options(self):
        session = fake_session(
            [_ok(channels=[], response_metadata={"next_cursor": ""})]
        )
        result = _adapter_with(session).execute(
            "slack.list_channels",
            {
                "types": ["public_channel", "private_channel"],
                "exclude_archived": False,
                "limit": 5000,
                "cursor": "abc",
            },
            _creds(),
        )
        _, _, kwargs = _call(session)
        assert kwargs["data"] == {
            "types": "public_channel,private_channel",
            "exclude_archived": "false",
            "limit": "200",
            "cursor": "abc",
        }
        assert result == {"channels": [], "next_cursor": None}

    def test_types_as_comma_string(self):
        session = fake_session([_ok(channels=[])])
        _adapter_with(session).execute(
            "slack.list_channels", {"types": "private_channel"}, _creds()
        )
        _, _, kwargs = _call(session)
        assert kwargs["data"]["types"] == "private_channel"

    def test_bad_limit(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("slack.list_channels", {"limit": "lots"}, _creds())
        assert exc.value.code == BAD_REQUEST


class TestGetChannel:
    def test_returns_channel(self):
        session = fake_session([_ok(channel=_CHANNEL)])
        result = _adapter_with(session).execute(
            "slack.get_channel", {"channel_id": "C123"}, _creds()
        )
        _, url, kwargs = _call(session)
        assert url == f"{API_BASE}/conversations.info"
        assert kwargs["data"] == {"channel": "C123", "include_num_members": "true"}
        assert result["channel"]["name"] == "general"
        assert result["channel"]["topic"] == "Company news"

    def test_requires_channel_id(self):
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(fake_session([])).execute("slack.get_channel", {}, _creds())
        assert exc.value.code == BAD_REQUEST


class TestCreateChannel:
    def test_public(self):
        session = fake_session([_ok(channel={**_CHANNEL, "name": "apollo"})])
        result = _adapter_with(session).execute(
            "slack.create_channel", {"name": "apollo"}, _creds()
        )
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/conversations.create"
        assert _json_body(session) == {"name": "apollo", "is_private": False}
        assert result["channel"]["name"] == "apollo"

    def test_private(self):
        session = fake_session([_ok(channel={**_CHANNEL, "is_private": True})])
        _adapter_with(session).execute(
            "slack.create_channel", {"name": "secret", "is_private": True}, _creds()
        )
        assert _json_body(session) == {"name": "secret", "is_private": True}

    def test_name_taken(self):
        session = fake_session([_err("name_taken")])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "slack.create_channel", {"name": "general"}, _creds()
            )
        assert exc.value.code == BAD_REQUEST
        assert "name_taken" in exc.value.message


_MESSAGE = {
    "type": "message",
    "user": "U1",
    "text": "hello",
    "ts": "1718000000.000100",
    "thread_ts": "1718000000.000100",
    "reply_count": 2,
    "reactions": [{"name": "thumbsup", "users": ["U2"], "count": 1}],
    "files": [
        {
            "id": "F1",
            "name": "a.txt",
            "title": "a",
            "url_private": "https://files.slack.com/files-pri/T1-F1/a.txt",
        }
    ],
}


class TestListMessages:
    def test_page(self):
        session = fake_session(
            [
                _ok(
                    messages=[_MESSAGE],
                    has_more=True,
                    response_metadata={"next_cursor": "bmV4dA=="},
                )
            ]
        )
        result = _adapter_with(session).execute(
            "slack.list_messages",
            {"channel_id": "C123", "oldest": "1718000000", "limit": 10, "cursor": "c1"},
            _creds(),
        )
        _, url, kwargs = _call(session)
        assert url == f"{API_BASE}/conversations.history"
        assert kwargs["data"] == {
            "channel": "C123",
            "limit": "10",
            "oldest": "1718000000",
            "cursor": "c1",
        }
        assert result["has_more"] is True
        assert result["next_cursor"] == "bmV4dA=="
        assert result["messages"] == [
            {
                "ts": "1718000000.000100",
                "user": "U1",
                "bot_id": None,
                "subtype": None,
                "text": "hello",
                "thread_ts": "1718000000.000100",
                "reply_count": 2,
                "reactions": [{"name": "thumbsup", "count": 1}],
                "files": [{"id": "F1", "name": "a.txt", "title": "a"}],
            }
        ]

    def test_last_page(self):
        session = fake_session([_ok(messages=[], has_more=False)])
        result = _adapter_with(session).execute(
            "slack.list_messages", {"channel_id": "C123"}, _creds()
        )
        assert result == {"messages": [], "has_more": False, "next_cursor": None}


class TestSendMessage:
    def test_text(self):
        session = fake_session(
            [_ok(channel="C123", ts="1718000000.000200", message=_MESSAGE)]
        )
        result = _adapter_with(session).execute(
            "slack.send_message", {"channel_id": "C123", "text": "hello"}, _creds()
        )
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/chat.postMessage"
        assert _json_body(session) == {"channel": "C123", "text": "hello"}
        assert result["ts"] == "1718000000.000200"
        assert result["channel"] == "C123"
        assert result["message"]["text"] == "hello"

    def test_thread_reply_with_blocks(self):
        blocks = [{"type": "section", "text": {"type": "mrkdwn", "text": "*hi*"}}]
        session = fake_session([_ok(channel="C123", ts="2", message={})])
        _adapter_with(session).execute(
            "slack.send_message",
            {
                "channel_id": "C123",
                "text": "hi",
                "blocks": blocks,
                "thread_ts": "1718000000.000100",
                "reply_broadcast": True,
                "unfurl_links": False,
            },
            _creds(),
        )
        assert _json_body(session) == {
            "channel": "C123",
            "text": "hi",
            "blocks": blocks,
            "thread_ts": "1718000000.000100",
            "reply_broadcast": True,
            "unfurl_links": False,
        }

    def test_requires_text_or_blocks(self):
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(fake_session([])).execute(
                "slack.send_message", {"channel_id": "C123"}, _creds()
            )
        assert exc.value.code == BAD_REQUEST


class TestAddReaction:
    def test_strips_colons(self):
        session = fake_session([_ok()])
        result = _adapter_with(session).execute(
            "slack.add_reaction",
            {"channel_id": "C123", "timestamp": "1718000000.000100", "name": ":tada:"},
            _creds(),
        )
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/reactions.add"
        assert _json_body(session) == {
            "channel": "C123",
            "timestamp": "1718000000.000100",
            "name": "tada",
        }
        assert result == {"ok": True}

    def test_already_reacted(self):
        session = fake_session([_err("already_reacted")])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "slack.add_reaction",
                {"channel_id": "C1", "timestamp": "1.2", "name": "tada"},
                _creds(),
            )
        assert exc.value.code == BAD_REQUEST


_USER = {
    "id": "U1",
    "name": "ada",
    "real_name": "Ada Lovelace",
    "tz": "Europe/London",
    "is_bot": False,
    "is_admin": True,
    "deleted": False,
    "profile": {
        "display_name": "ada",
        "real_name": "Ada Lovelace",
        "email": "ada@example.com",
        "title": "Engineer",
    },
}


class TestUsers:
    def test_list_users_paginates(self):
        session = fake_session(
            [_ok(members=[_USER], response_metadata={"next_cursor": "dXNlcg=="})]
        )
        result = _adapter_with(session).execute(
            "slack.list_users", {"limit": 50, "cursor": "prev"}, _creds()
        )
        _, url, kwargs = _call(session)
        assert url == f"{API_BASE}/users.list"
        assert kwargs["data"] == {"limit": "50", "cursor": "prev"}
        assert result["next_cursor"] == "dXNlcg=="
        assert result["users"] == [
            {
                "id": "U1",
                "name": "ada",
                "real_name": "Ada Lovelace",
                "display_name": "ada",
                "email": "ada@example.com",
                "title": "Engineer",
                "tz": "Europe/London",
                "is_bot": False,
                "is_admin": True,
                "deleted": False,
            }
        ]

    def test_get_user(self):
        session = fake_session([_ok(user=_USER)])
        result = _adapter_with(session).execute(
            "slack.get_user", {"user_id": "U1"}, _creds()
        )
        _, url, kwargs = _call(session)
        assert url == f"{API_BASE}/users.info"
        assert kwargs["data"] == {"user": "U1"}
        assert result["user"]["real_name"] == "Ada Lovelace"

    def test_get_user_not_found(self):
        session = fake_session([_err("user_not_found")])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "slack.get_user", {"user_id": "U404"}, _creds()
            )
        assert exc.value.code == NOT_FOUND


class TestUploadFile:
    def _session(self):
        return fake_session(
            [
                _ok(upload_url=_UPLOAD_URL, file_id="F123"),
                FakeResponse(200, text="OK - 11"),
                _ok(
                    files=[
                        {
                            "id": "F123",
                            "title": "Notes",
                            "name": "notes.txt",
                            "permalink": "https://acme.slack.com/files/U1/F123/notes.txt",
                        }
                    ]
                ),
            ]
        )

    def test_text_upload(self):
        session = self._session()
        result = _adapter_with(session).execute(
            "slack.upload_file",
            {
                "channel_id": "C123",
                "filename": "notes.txt",
                "content": "hello world",
                "title": "Notes",
                "initial_comment": "see attached",
                "thread_ts": "1718000000.000100",
            },
            _creds(),
        )

        _, url, kwargs = _call(session, 0)
        assert url == f"{API_BASE}/files.getUploadURLExternal"
        assert kwargs["data"] == {"filename": "notes.txt", "length": "11"}

        method, url, kwargs = _call(session, 1)
        assert (method, url) == ("POST", _UPLOAD_URL)
        assert kwargs["data"] == b"hello world"
        assert "Authorization" not in kwargs["headers"]

        _, url, kwargs = _call(session, 2)
        assert url == f"{API_BASE}/files.completeUploadExternal"
        assert json.loads(kwargs["data"]["files"]) == [{"id": "F123", "title": "Notes"}]
        assert kwargs["data"]["channel_id"] == "C123"
        assert kwargs["data"]["initial_comment"] == "see attached"
        assert kwargs["data"]["thread_ts"] == "1718000000.000100"
        assert kwargs["headers"]["Authorization"] == "Bearer test-token"

        assert result == {
            "files": [
                {
                    "id": "F123",
                    "title": "Notes",
                    "name": "notes.txt",
                    "permalink": "https://acme.slack.com/files/U1/F123/notes.txt",
                }
            ]
        }

    def test_base64_upload_uses_byte_length(self):
        raw = bytes(range(256))
        session = self._session()
        _adapter_with(session).execute(
            "slack.upload_file",
            {
                "channel_id": "C123",
                "filename": "blob.bin",
                "content_base64": base64.b64encode(raw).decode(),
            },
            _creds(),
        )
        _, _, kwargs = _call(session, 0)
        assert kwargs["data"]["length"] == "256"
        _, _, kwargs = _call(session, 1)
        assert kwargs["data"] == raw
        _, _, kwargs = _call(session, 2)
        assert json.loads(kwargs["data"]["files"]) == [
            {"id": "F123", "title": "blob.bin"}
        ]

    @pytest.mark.parametrize(
        "params",
        [
            {"channel_id": "C1", "filename": "a.txt"},
            {"channel_id": "C1", "filename": "a.txt", "content_base64": "%%%"},
            {
                "channel_id": "C1",
                "filename": "a.txt",
                "content": "x",
                "content_base64": "eA==",
            },
        ],
    )
    def test_bad_content(self, params):
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(fake_session([])).execute(
                "slack.upload_file", params, _creds()
            )
        assert exc.value.code == BAD_REQUEST

    def test_upload_url_failure(self):
        session = fake_session(
            [
                _ok(upload_url=_UPLOAD_URL, file_id="F123"),
                FakeResponse(500, text="boom"),
            ]
        )
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "slack.upload_file",
                {"channel_id": "C1", "filename": "a.txt", "content": "x"},
                _creds(),
            )
        assert exc.value.code == UPSTREAM_ERROR
        assert session.request.call_count == 2


# ---- message lifecycle ------------------------------------------------------


class TestMessageLifecycle:
    def test_update_message(self):
        session = fake_session([_ok(channel="C1", ts="1.2", text="edited")])
        result = _adapter_with(session).execute(
            "slack.update_message",
            {
                "channel_id": "C1",
                "ts": "1.2",
                "text": "edited",
                "reply_broadcast": False,
            },
            _creds(),
        )
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/chat.update"
        assert _json_body(session) == {
            "channel": "C1",
            "ts": "1.2",
            "text": "edited",
            "reply_broadcast": False,
        }
        assert result == {"channel": "C1", "ts": "1.2", "text": "edited"}

    def test_update_message_needs_content(self):
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(fake_session([])).execute(
                "slack.update_message", {"channel_id": "C1", "ts": "1.2"}, _creds()
            )
        assert exc.value.code == BAD_REQUEST

    def test_delete_message(self):
        session = fake_session([_ok(channel="C1", ts="1.2")])
        result = _adapter_with(session).execute(
            "slack.delete_message", {"channel_id": "C1", "ts": "1.2"}, _creds()
        )
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/chat.delete"
        assert _json_body(session) == {"channel": "C1", "ts": "1.2"}
        assert result == {"channel": "C1", "ts": "1.2"}

    def test_delete_message_cant_delete(self):
        session = fake_session([_err("cant_delete_message")])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "slack.delete_message", {"channel_id": "C1", "ts": "1.2"}, _creds()
            )
        assert exc.value.code == BAD_REQUEST
        assert "cant_delete_message" in exc.value.message

    def test_get_permalink(self):
        link = "https://acme.slack.com/archives/C1/p1718000000000100"
        session = fake_session([_ok(channel="C1", permalink=link)])
        result = _adapter_with(session).execute(
            "slack.get_permalink", {"channel_id": "C1", "ts": "1.2"}, _creds()
        )
        _, url, kwargs = _call(session)
        assert url == f"{API_BASE}/chat.getPermalink"
        assert kwargs["data"] == {"channel": "C1", "message_ts": "1.2"}
        assert result == {"channel": "C1", "permalink": link}

    def test_send_ephemeral(self):
        session = fake_session([_ok(message_ts="1.3")])
        result = _adapter_with(session).execute(
            "slack.send_ephemeral",
            {"channel_id": "C1", "user_id": "U1", "text": "psst", "thread_ts": "1.2"},
            _creds(),
        )
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/chat.postEphemeral"
        assert _json_body(session) == {
            "channel": "C1",
            "user": "U1",
            "text": "psst",
            "thread_ts": "1.2",
        }
        assert result == {"message_ts": "1.3"}

    def test_send_me_message(self):
        session = fake_session([_ok(channel="C1", ts="1.4")])
        result = _adapter_with(session).execute(
            "slack.send_me_message", {"channel_id": "C1", "text": "waves"}, _creds()
        )
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/chat.meMessage"
        assert _json_body(session) == {"channel": "C1", "text": "waves"}
        assert result == {"channel": "C1", "ts": "1.4"}

    def test_schedule_message(self):
        session = fake_session(
            [_ok(channel="C1", scheduled_message_id="Q123", post_at=1900000000)]
        )
        result = _adapter_with(session).execute(
            "slack.schedule_message",
            {"channel_id": "C1", "post_at": "1900000000", "text": "later"},
            _creds(),
        )
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/chat.scheduleMessage"
        assert _json_body(session) == {
            "channel": "C1",
            "post_at": 1900000000,
            "text": "later",
        }
        assert result == {
            "channel": "C1",
            "scheduled_message_id": "Q123",
            "post_at": 1900000000,
        }

    @pytest.mark.parametrize("post_at", [None, "soon", True])
    def test_schedule_message_bad_post_at(self, post_at):
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(fake_session([])).execute(
                "slack.schedule_message",
                {"channel_id": "C1", "post_at": post_at, "text": "x"},
                _creds(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_list_scheduled_messages(self):
        session = fake_session(
            [
                _ok(
                    scheduled_messages=[
                        {
                            "id": "Q1",
                            "channel_id": "C1",
                            "post_at": 1900000000,
                            "date_created": 1800000000,
                            "text": "later",
                        }
                    ],
                    response_metadata={"next_cursor": "n"},
                )
            ]
        )
        result = _adapter_with(session).execute(
            "slack.list_scheduled_messages",
            {"channel_id": "C1", "oldest": "1", "limit": 5},
            _creds(),
        )
        _, url, kwargs = _call(session)
        assert url == f"{API_BASE}/chat.scheduledMessages.list"
        assert kwargs["data"] == {"limit": "5", "channel": "C1", "oldest": "1"}
        assert result == {
            "scheduled_messages": [
                {
                    "id": "Q1",
                    "channel_id": "C1",
                    "post_at": 1900000000,
                    "date_created": 1800000000,
                    "text": "later",
                }
            ],
            "next_cursor": "n",
        }

    def test_delete_scheduled_message(self):
        session = fake_session([_ok()])
        result = _adapter_with(session).execute(
            "slack.delete_scheduled_message",
            {"channel_id": "C1", "scheduled_message_id": "Q1"},
            _creds(),
        )
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/chat.deleteScheduledMessage"
        assert _json_body(session) == {"channel": "C1", "scheduled_message_id": "Q1"}
        assert result == {"ok": True}

    def test_delete_scheduled_message_not_found(self):
        session = fake_session([_err("invalid_scheduled_message_id")])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "slack.delete_scheduled_message",
                {"channel_id": "C1", "scheduled_message_id": "Q404"},
                _creds(),
            )
        assert exc.value.code == NOT_FOUND

    def test_list_replies(self):
        session = fake_session(
            [_ok(messages=[_MESSAGE], has_more=False, response_metadata={})]
        )
        result = _adapter_with(session).execute(
            "slack.list_replies",
            {"channel_id": "C1", "ts": "1718000000.000100", "cursor": "c"},
            _creds(),
        )
        _, url, kwargs = _call(session)
        assert url == f"{API_BASE}/conversations.replies"
        assert kwargs["data"] == {
            "channel": "C1",
            "ts": "1718000000.000100",
            "limit": "100",
            "cursor": "c",
        }
        assert result["messages"][0]["text"] == "hello"
        assert result["has_more"] is False
        assert result["next_cursor"] is None


# ---- channel management -----------------------------------------------------


class TestChannelManagement:
    def test_list_channel_members(self):
        session = fake_session(
            [_ok(members=["U1", "U2"], response_metadata={"next_cursor": "m"})]
        )
        result = _adapter_with(session).execute(
            "slack.list_channel_members", {"channel_id": "C1", "limit": 2}, _creds()
        )
        _, url, kwargs = _call(session)
        assert url == f"{API_BASE}/conversations.members"
        assert kwargs["data"] == {"channel": "C1", "limit": "2"}
        assert result == {"members": ["U1", "U2"], "next_cursor": "m"}

    def test_join_channel(self):
        session = fake_session([_ok(channel=_CHANNEL)])
        result = _adapter_with(session).execute(
            "slack.join_channel", {"channel_id": "C123"}, _creds()
        )
        _, url, kwargs = _call(session)
        assert url == f"{API_BASE}/conversations.join"
        assert kwargs["data"] == {"channel": "C123"}
        assert result["channel"]["id"] == "C123"

    def test_leave_channel(self):
        session = fake_session([_ok(not_in_channel=True)])
        result = _adapter_with(session).execute(
            "slack.leave_channel", {"channel_id": "C1"}, _creds()
        )
        _, url, kwargs = _call(session)
        assert url == f"{API_BASE}/conversations.leave"
        assert kwargs["data"] == {"channel": "C1"}
        assert result == {"ok": True, "not_in_channel": True}

    def test_invite_to_channel(self):
        session = fake_session([_ok(channel=_CHANNEL)])
        result = _adapter_with(session).execute(
            "slack.invite_to_channel",
            {"channel_id": "C123", "user_ids": ["U1", " U2 "], "force": True},
            _creds(),
        )
        _, url, kwargs = _call(session)
        assert url == f"{API_BASE}/conversations.invite"
        assert kwargs["data"] == {"channel": "C123", "users": "U1,U2", "force": "true"}
        assert result["channel"]["name"] == "general"

    def test_invite_requires_users(self):
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(fake_session([])).execute(
                "slack.invite_to_channel",
                {"channel_id": "C1", "user_ids": []},
                _creds(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_remove_from_channel(self):
        session = fake_session([_ok()])
        result = _adapter_with(session).execute(
            "slack.remove_from_channel",
            {"channel_id": "C1", "user_id": "U1"},
            _creds(),
        )
        _, url, kwargs = _call(session)
        assert url == f"{API_BASE}/conversations.kick"
        assert kwargs["data"] == {"channel": "C1", "user": "U1"}
        assert result == {"ok": True}

    @pytest.mark.parametrize(
        "capability,method",
        [
            ("slack.archive_channel", "conversations.archive"),
            ("slack.unarchive_channel", "conversations.unarchive"),
            ("slack.close_conversation", "conversations.close"),
        ],
    )
    def test_channel_only_calls(self, capability, method):
        session = fake_session([_ok()])
        result = _adapter_with(session).execute(
            capability, {"channel_id": "C1"}, _creds()
        )
        _, url, kwargs = _call(session)
        assert url == f"{API_BASE}/{method}"
        assert kwargs["data"] == {"channel": "C1"}
        assert result["ok"] is True

    def test_close_conversation_already_closed(self):
        session = fake_session([_ok(already_closed=True)])
        result = _adapter_with(session).execute(
            "slack.close_conversation", {"channel_id": "D1"}, _creds()
        )
        assert result == {"ok": True, "already_closed": True}

    def test_rename_channel(self):
        session = fake_session([_ok(channel={**_CHANNEL, "name": "news"})])
        result = _adapter_with(session).execute(
            "slack.rename_channel", {"channel_id": "C123", "name": "news"}, _creds()
        )
        _, url, kwargs = _call(session)
        assert url == f"{API_BASE}/conversations.rename"
        assert kwargs["data"] == {"channel": "C123", "name": "news"}
        assert result["channel"]["name"] == "news"

    def test_set_topic_allows_clearing(self):
        session = fake_session([_ok(channel={**_CHANNEL, "topic": {"value": ""}})])
        result = _adapter_with(session).execute(
            "slack.set_channel_topic", {"channel_id": "C123", "topic": ""}, _creds()
        )
        _, url, kwargs = _call(session)
        assert url == f"{API_BASE}/conversations.setTopic"
        assert kwargs["data"] == {"channel": "C123", "topic": ""}
        assert result["channel"]["topic"] == ""

    def test_set_topic_requires_topic(self):
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(fake_session([])).execute(
                "slack.set_channel_topic", {"channel_id": "C1"}, _creds()
            )
        assert exc.value.code == BAD_REQUEST

    def test_set_purpose(self):
        session = fake_session(
            [_ok(channel={**_CHANNEL, "purpose": {"value": "Releases"}})]
        )
        result = _adapter_with(session).execute(
            "slack.set_channel_purpose",
            {"channel_id": "C123", "purpose": "Releases"},
            _creds(),
        )
        _, url, kwargs = _call(session)
        assert url == f"{API_BASE}/conversations.setPurpose"
        assert kwargs["data"] == {"channel": "C123", "purpose": "Releases"}
        assert result["channel"]["purpose"] == "Releases"

    def test_open_conversation(self):
        session = fake_session([_ok(channel={"id": "D1"}, already_open=True)])
        result = _adapter_with(session).execute(
            "slack.open_conversation", {"user_ids": ["U1"]}, _creds()
        )
        _, url, kwargs = _call(session)
        assert url == f"{API_BASE}/conversations.open"
        assert kwargs["data"] == {"users": "U1", "return_im": "true"}
        assert result == {"channel_id": "D1", "already_open": True}

    def test_open_conversation_too_many_users(self):
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(fake_session([])).execute(
                "slack.open_conversation",
                {"user_ids": [f"U{i}" for i in range(9)]},
                _creds(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_mark_read(self):
        session = fake_session([_ok()])
        result = _adapter_with(session).execute(
            "slack.mark_read", {"channel_id": "C1", "ts": "1.2"}, _creds()
        )
        _, url, kwargs = _call(session)
        assert url == f"{API_BASE}/conversations.mark"
        assert kwargs["data"] == {"channel": "C1", "ts": "1.2"}
        assert result == {"ok": True}


# ---- reactions and pins -----------------------------------------------------


class TestReactionsAndPins:
    def test_remove_reaction(self):
        session = fake_session([_ok()])
        result = _adapter_with(session).execute(
            "slack.remove_reaction",
            {"channel_id": "C1", "timestamp": "1.2", "name": ":tada:"},
            _creds(),
        )
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/reactions.remove"
        assert _json_body(session) == {
            "channel": "C1",
            "timestamp": "1.2",
            "name": "tada",
        }
        assert result == {"ok": True}

    def test_remove_reaction_missing(self):
        session = fake_session([_err("no_reaction")])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "slack.remove_reaction",
                {"channel_id": "C1", "timestamp": "1.2", "name": "tada"},
                _creds(),
            )
        assert exc.value.code == NOT_FOUND

    def test_get_reactions(self):
        session = fake_session([_ok(type="message", channel="C1", message=_MESSAGE)])
        result = _adapter_with(session).execute(
            "slack.get_reactions",
            {"channel_id": "C1", "timestamp": "1718000000.000100"},
            _creds(),
        )
        _, url, kwargs = _call(session)
        assert url == f"{API_BASE}/reactions.get"
        assert kwargs["data"] == {
            "channel": "C1",
            "timestamp": "1718000000.000100",
            "full": "true",
        }
        assert result == {
            "channel": "C1",
            "ts": "1718000000.000100",
            "reactions": [{"name": "thumbsup", "count": 1, "users": ["U2"]}],
        }

    def test_list_reactions(self):
        session = fake_session(
            [
                _ok(
                    items=[{"type": "message", "channel": "C1", "message": _MESSAGE}],
                    response_metadata={"next_cursor": "r"},
                )
            ]
        )
        result = _adapter_with(session).execute(
            "slack.list_reactions", {"user_id": "U2", "limit": 10}, _creds()
        )
        _, url, kwargs = _call(session)
        assert url == f"{API_BASE}/reactions.list"
        assert kwargs["data"] == {"limit": "10", "full": "true", "user": "U2"}
        assert result == {
            "items": [
                {
                    "type": "message",
                    "channel": "C1",
                    "ts": "1718000000.000100",
                    "text": "hello",
                    "reactions": [{"name": "thumbsup", "count": 1, "users": ["U2"]}],
                }
            ],
            "next_cursor": "r",
        }

    @pytest.mark.parametrize(
        "capability,method",
        [("slack.pin_message", "pins.add"), ("slack.unpin_message", "pins.remove")],
    )
    def test_pin_and_unpin(self, capability, method):
        session = fake_session([_ok()])
        result = _adapter_with(session).execute(
            capability, {"channel_id": "C1", "timestamp": "1.2"}, _creds()
        )
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/{method}"
        assert _json_body(session) == {"channel": "C1", "timestamp": "1.2"}
        assert result == {"ok": True}

    def test_list_pins(self):
        session = fake_session(
            [
                _ok(
                    items=[
                        {
                            "type": "message",
                            "created": 1718000001,
                            "created_by": "U1",
                            "channel": "C1",
                            "message": _MESSAGE,
                        },
                        {
                            "type": "file",
                            "created": 1718000002,
                            "created_by": "U2",
                            "file": {"id": "F1", "name": "a.txt", "title": "a"},
                        },
                    ]
                )
            ]
        )
        result = _adapter_with(session).execute(
            "slack.list_pins", {"channel_id": "C1"}, _creds()
        )
        _, url, kwargs = _call(session)
        assert url == f"{API_BASE}/pins.list"
        assert kwargs["data"] == {"channel": "C1"}
        first, second = result["items"]
        assert first["message"]["text"] == "hello"
        assert first["file"] is None
        assert second["message"] is None
        assert second["file"] == {
            "id": "F1",
            "title": "a",
            "name": "a.txt",
            "permalink": None,
        }


# ---- bookmarks --------------------------------------------------------------

_BOOKMARK = {
    "id": "Bk1",
    "channel_id": "C1",
    "title": "Plan",
    "link": "https://example.com/plan",
    "emoji": ":books:",
    "type": "link",
    "date_created": 1718000000,
    "date_updated": 0,
    "rank": "U",
    "last_updated_by_user_id": "U1",
}


class TestBookmarks:
    def test_list(self):
        session = fake_session([_ok(bookmarks=[_BOOKMARK])])
        result = _adapter_with(session).execute(
            "slack.list_bookmarks", {"channel_id": "C1"}, _creds()
        )
        _, url, kwargs = _call(session)
        assert url == f"{API_BASE}/bookmarks.list"
        assert kwargs["data"] == {"channel_id": "C1"}
        assert result == {
            "bookmarks": [
                {
                    "id": "Bk1",
                    "channel_id": "C1",
                    "title": "Plan",
                    "link": "https://example.com/plan",
                    "emoji": ":books:",
                    "type": "link",
                    "date_created": 1718000000,
                    "date_updated": 0,
                }
            ]
        }

    def test_add(self):
        session = fake_session([_ok(bookmark=_BOOKMARK)])
        result = _adapter_with(session).execute(
            "slack.add_bookmark",
            {
                "channel_id": "C1",
                "title": "Plan",
                "link": "https://example.com/plan",
                "emoji": ":books:",
            },
            _creds(),
        )
        _, url, kwargs = _call(session)
        assert url == f"{API_BASE}/bookmarks.add"
        assert kwargs["data"] == {
            "channel_id": "C1",
            "title": "Plan",
            "type": "link",
            "link": "https://example.com/plan",
            "emoji": ":books:",
        }
        assert result["bookmark"]["id"] == "Bk1"

    def test_edit(self):
        session = fake_session([_ok(bookmark={**_BOOKMARK, "title": "New"})])
        result = _adapter_with(session).execute(
            "slack.edit_bookmark",
            {"channel_id": "C1", "bookmark_id": "Bk1", "title": "New"},
            _creds(),
        )
        _, url, kwargs = _call(session)
        assert url == f"{API_BASE}/bookmarks.edit"
        assert kwargs["data"] == {
            "channel_id": "C1",
            "bookmark_id": "Bk1",
            "title": "New",
        }
        assert result["bookmark"]["title"] == "New"

    def test_remove(self):
        session = fake_session([_ok()])
        result = _adapter_with(session).execute(
            "slack.remove_bookmark",
            {"channel_id": "C1", "bookmark_id": "Bk1"},
            _creds(),
        )
        _, url, kwargs = _call(session)
        assert url == f"{API_BASE}/bookmarks.remove"
        assert kwargs["data"] == {"channel_id": "C1", "bookmark_id": "Bk1"}
        assert result == {"ok": True}

    def test_remove_not_found(self):
        session = fake_session([_err("bookmark_not_found")])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "slack.remove_bookmark",
                {"channel_id": "C1", "bookmark_id": "Bk404"},
                _creds(),
            )
        assert exc.value.code == NOT_FOUND


# ---- people -----------------------------------------------------------------


class TestPeople:
    def test_lookup_by_email(self):
        session = fake_session([_ok(user=_USER)])
        result = _adapter_with(session).execute(
            "slack.lookup_user_by_email", {"email": "ada@example.com"}, _creds()
        )
        _, url, kwargs = _call(session)
        assert url == f"{API_BASE}/users.lookupByEmail"
        assert kwargs["data"] == {"email": "ada@example.com"}
        assert result["user"]["id"] == "U1"

    def test_lookup_by_email_not_found(self):
        session = fake_session([_err("users_not_found")])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "slack.lookup_user_by_email", {"email": "x@example.com"}, _creds()
            )
        assert exc.value.code == NOT_FOUND

    def test_presence(self):
        session = fake_session([_ok(presence="active")])
        result = _adapter_with(session).execute(
            "slack.get_user_presence", {"user_id": "U1"}, _creds()
        )
        _, url, kwargs = _call(session)
        assert url == f"{API_BASE}/users.getPresence"
        assert kwargs["data"] == {"user": "U1"}
        assert result == {
            "presence": "active",
            "online": None,
            "auto_away": None,
            "manual_away": None,
            "last_activity": None,
        }

    def test_profile(self):
        profile = {
            "real_name": "Ada Lovelace",
            "display_name": "ada",
            "email": "ada@example.com",
            "phone": "",
            "title": "Engineer",
            "pronouns": "she/her",
            "status_text": "Riding a train",
            "status_emoji": ":train:",
            "status_expiration": 0,
            "image_192": "https://avatars.slack-edge.com/ada_192.png",
            "fields": {"Xf1": {"value": "Ops", "alt": "", "label": "Team"}},
        }
        session = fake_session([_ok(profile=profile)])
        result = _adapter_with(session).execute(
            "slack.get_user_profile", {"user_id": "U1"}, _creds()
        )
        _, url, kwargs = _call(session)
        assert url == f"{API_BASE}/users.profile.get"
        assert kwargs["data"] == {"include_labels": "true", "user": "U1"}
        assert result["profile"]["status_text"] == "Riding a train"
        assert result["profile"]["image"].endswith("ada_192.png")
        assert result["profile"]["fields"] == {"Xf1": {"value": "Ops", "label": "Team"}}

    def test_user_conversations(self):
        session = fake_session([_ok(channels=[_CHANNEL])])
        result = _adapter_with(session).execute(
            "slack.list_user_conversations",
            {"user_id": "U1", "types": ["public_channel", "im"]},
            _creds(),
        )
        _, url, kwargs = _call(session)
        assert url == f"{API_BASE}/users.conversations"
        assert kwargs["data"] == {
            "types": "public_channel,im",
            "exclude_archived": "true",
            "limit": "100",
            "user": "U1",
        }
        assert result["channels"][0]["id"] == "C123"
        assert result["next_cursor"] is None

    def test_set_presence(self):
        session = fake_session([_ok()])
        result = _adapter_with(session).execute(
            "slack.set_presence", {"presence": "away"}, _creds()
        )
        _, url, kwargs = _call(session)
        assert url == f"{API_BASE}/users.setPresence"
        assert kwargs["data"] == {"presence": "away"}
        assert result == {"ok": True}

    def test_set_presence_rejects_other_values(self):
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(fake_session([])).execute(
                "slack.set_presence", {"presence": "busy"}, _creds()
            )
        assert exc.value.code == BAD_REQUEST


# ---- workspace --------------------------------------------------------------


class TestWorkspace:
    def test_get_team(self):
        session = fake_session(
            [
                _ok(
                    team={
                        "id": "T1",
                        "name": "Acme",
                        "domain": "acme",
                        "email_domain": "acme.com",
                        "url": "https://acme.slack.com/",
                        "icon": {"image_132": "https://a/132.png", "image_34": "x"},
                        "enterprise_id": "E1",
                        "enterprise_name": "Acme Corp",
                    }
                )
            ]
        )
        result = _adapter_with(session).execute(
            "slack.get_team", {"team_id": "T1"}, _creds()
        )
        _, url, kwargs = _call(session)
        assert url == f"{API_BASE}/team.info"
        assert kwargs["data"] == {"team": "T1"}
        assert result == {
            "team": {
                "id": "T1",
                "name": "Acme",
                "domain": "acme",
                "email_domain": "acme.com",
                "url": "https://acme.slack.com/",
                "icon": "https://a/132.png",
                "enterprise_id": "E1",
                "enterprise_name": "Acme Corp",
            }
        }

    def test_get_team_profile(self):
        field = {
            "id": "Xf1",
            "ordering": 0,
            "label": "Team",
            "hint": "Your team",
            "type": "options_list",
            "possible_values": ["Ops", "Eng"],
            "options": None,
            "is_hidden": True,
        }
        session = fake_session([_ok(profile={"fields": [field], "sections": []})])
        result = _adapter_with(session).execute(
            "slack.get_team_profile", {"visibility": "hidden"}, _creds()
        )
        _, url, kwargs = _call(session)
        assert url == f"{API_BASE}/team.profile.get"
        assert kwargs["data"] == {"visibility": "hidden"}
        assert result == {
            "fields": [
                {
                    "id": "Xf1",
                    "label": "Team",
                    "hint": "Your team",
                    "type": "options_list",
                    "ordering": 0,
                    "is_hidden": True,
                    "possible_values": ["Ops", "Eng"],
                }
            ]
        }

    def test_list_teams(self):
        session = fake_session(
            [
                _ok(
                    teams=[{"id": "T1", "name": "Acme", "icon": {}}],
                    response_metadata={"next_cursor": ""},
                )
            ]
        )
        result = _adapter_with(session).execute(
            "slack.list_teams", {"limit": 10}, _creds()
        )
        _, url, kwargs = _call(session)
        assert url == f"{API_BASE}/auth.teams.list"
        assert kwargs["data"] == {"limit": "10"}
        assert result == {"teams": [{"id": "T1", "name": "Acme"}], "next_cursor": None}

    def test_get_bot(self):
        session = fake_session(
            [
                _ok(
                    bot={
                        "id": "B1",
                        "name": "deploybot",
                        "app_id": "A1",
                        "user_id": "U9",
                        "deleted": False,
                        "updated": 1718000000,
                        "icons": {"image_72": "https://a/72.png"},
                    }
                )
            ]
        )
        result = _adapter_with(session).execute(
            "slack.get_bot", {"bot_id": "B1"}, _creds()
        )
        _, url, kwargs = _call(session)
        assert url == f"{API_BASE}/bots.info"
        assert kwargs["data"] == {"bot": "B1"}
        assert result["bot"] == {
            "id": "B1",
            "name": "deploybot",
            "app_id": "A1",
            "user_id": "U9",
            "deleted": False,
            "updated": 1718000000,
            "icon": "https://a/72.png",
        }

    def test_get_bot_not_found(self):
        session = fake_session([_err("bot_not_found")])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute("slack.get_bot", {"bot_id": "B0"}, _creds())
        assert exc.value.code == NOT_FOUND

    def test_list_emoji_splits_aliases(self):
        session = fake_session(
            [
                _ok(
                    emoji={
                        "shipit": "https://emoji.slack-edge.com/T1/shipit/abc.png",
                        "squirrel": "alias:shipit",
                    }
                )
            ]
        )
        result = _adapter_with(session).execute("slack.list_emoji", {}, _creds())
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/emoji.list"
        assert result == {
            "emoji": [
                {
                    "name": "shipit",
                    "url": "https://emoji.slack-edge.com/T1/shipit/abc.png",
                    "alias_for": None,
                },
                {"name": "squirrel", "url": None, "alias_for": "shipit"},
            ]
        }

    def test_dnd_info(self):
        session = fake_session(
            [
                _ok(
                    dnd_enabled=True,
                    next_dnd_start_ts=1718000000,
                    next_dnd_end_ts=1718030000,
                    snooze_enabled=False,
                )
            ]
        )
        result = _adapter_with(session).execute(
            "slack.get_dnd_status", {"user_id": "U1"}, _creds()
        )
        _, url, kwargs = _call(session)
        assert url == f"{API_BASE}/dnd.info"
        assert kwargs["data"] == {"user": "U1"}
        assert result == {
            "dnd_enabled": True,
            "next_dnd_start_ts": 1718000000,
            "next_dnd_end_ts": 1718030000,
            "snooze_enabled": False,
            "snooze_endtime": None,
        }

    def test_team_dnd_info(self):
        session = fake_session(
            [_ok(users={"U1": {"dnd_enabled": True}, "U2": {"dnd_enabled": False}})]
        )
        result = _adapter_with(session).execute(
            "slack.get_team_dnd_status", {"user_ids": ["U1", "U2"]}, _creds()
        )
        _, url, kwargs = _call(session)
        assert url == f"{API_BASE}/dnd.teamInfo"
        assert kwargs["data"] == {"users": "U1,U2"}
        assert result["users"]["U1"]["dnd_enabled"] is True
        assert result["users"]["U2"]["dnd_enabled"] is False


# ---- files ------------------------------------------------------------------

_FILE = {
    "id": "F1",
    "name": "report.pdf",
    "title": "Report",
    "filetype": "pdf",
    "mimetype": "application/pdf",
    "size": 1024,
    "user": "U1",
    "created": 1718000000,
    "permalink": "https://acme.slack.com/files/U1/F1/report.pdf",
    "permalink_public": "https://slack-files.com/T1-F1-abcdef0123",
    "url_private": "https://files.slack.com/files-pri/T1-F1/report.pdf",
    "url_private_download": "https://files.slack.com/files-pri/T1-F1/download/report.pdf",
    "is_public": True,
    "channels": ["C1"],
    "groups": [],
    "ims": [],
}


class TestFiles:
    def test_list(self):
        session = fake_session(
            [
                _ok(
                    files=[_FILE],
                    paging={"count": 20, "total": 41, "page": 2, "pages": 3},
                )
            ]
        )
        result = _adapter_with(session).execute(
            "slack.list_files",
            {
                "channel_id": "C1",
                "user_id": "U1",
                "types": ["pdfs", "images"],
                "ts_from": "1700000000",
                "limit": 20,
                "page": 2,
            },
            _creds(),
        )
        _, url, kwargs = _call(session)
        assert url == f"{API_BASE}/files.list"
        assert kwargs["data"] == {
            "count": "20",
            "channel": "C1",
            "user": "U1",
            "types": "pdfs,images",
            "ts_from": "1700000000",
            "page": "2",
        }
        assert result["page"] == 2
        assert result["pages"] == 3
        assert result["total"] == 41
        assert result["files"][0]["id"] == "F1"

    def test_get_file_drops_public_link(self):
        session = fake_session([_ok(file=_FILE, comments=[])])
        result = _adapter_with(session).execute(
            "slack.get_file", {"file_id": "F1"}, _creds()
        )
        _, url, kwargs = _call(session)
        assert url == f"{API_BASE}/files.info"
        assert kwargs["data"] == {"file": "F1"}
        assert "permalink_public" not in result["file"]
        assert "abcdef0123" not in json.dumps(result)
        assert result["file"]["url_private"] == _FILE["url_private"]
        assert result["file"]["channels"] == ["C1"]

    def test_delete(self):
        session = fake_session([_ok()])
        result = _adapter_with(session).execute(
            "slack.delete_file", {"file_id": "F1"}, _creds()
        )
        _, url, kwargs = _call(session)
        assert url == f"{API_BASE}/files.delete"
        assert kwargs["data"] == {"file": "F1"}
        assert result == {"ok": True}

    def test_delete_not_found(self):
        session = fake_session([_err("file_not_found")])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "slack.delete_file", {"file_id": "F404"}, _creds()
            )
        assert exc.value.code == NOT_FOUND


# ---- user groups ------------------------------------------------------------

_USERGROUP = {
    "id": "S1",
    "team_id": "T1",
    "is_usergroup": True,
    "name": "Design",
    "description": "Designers",
    "handle": "design",
    "date_delete": 0,
    "prefs": {"channels": ["C1"], "groups": []},
    "users": ["U1", "U2"],
    "user_count": 2,
}

_USERGROUP_OUT = {
    "id": "S1",
    "team_id": "T1",
    "name": "Design",
    "handle": "design",
    "description": "Designers",
    "is_disabled": False,
    "user_count": 2,
    "users": ["U1", "U2"],
    "channels": ["C1"],
}


class TestUsergroups:
    def test_list(self):
        session = fake_session([_ok(usergroups=[_USERGROUP])])
        result = _adapter_with(session).execute(
            "slack.list_usergroups", {"include_users": True}, _creds()
        )
        _, url, kwargs = _call(session)
        assert url == f"{API_BASE}/usergroups.list"
        assert kwargs["data"] == {
            "include_users": "true",
            "include_disabled": "false",
            "include_count": "true",
        }
        assert result == {"usergroups": [_USERGROUP_OUT]}

    def test_members(self):
        session = fake_session([_ok(users=["U1", "U2"])])
        result = _adapter_with(session).execute(
            "slack.list_usergroup_members", {"usergroup_id": "S1"}, _creds()
        )
        _, url, kwargs = _call(session)
        assert url == f"{API_BASE}/usergroups.users.list"
        assert kwargs["data"] == {"usergroup": "S1", "include_disabled": "false"}
        assert result == {"users": ["U1", "U2"]}

    def test_create(self):
        session = fake_session([_ok(usergroup=_USERGROUP)])
        result = _adapter_with(session).execute(
            "slack.create_usergroup",
            {
                "name": "Design",
                "handle": "design",
                "description": "Designers",
                "channel_ids": ["C1"],
            },
            _creds(),
        )
        _, url, kwargs = _call(session)
        assert url == f"{API_BASE}/usergroups.create"
        assert kwargs["data"] == {
            "name": "Design",
            "include_count": "true",
            "handle": "design",
            "description": "Designers",
            "channels": "C1",
        }
        assert result == {"usergroup": _USERGROUP_OUT}

    def test_update_can_clear_channels(self):
        session = fake_session([_ok(usergroup=_USERGROUP)])
        _adapter_with(session).execute(
            "slack.update_usergroup",
            {"usergroup_id": "S1", "name": "Design 2", "channel_ids": []},
            _creds(),
        )
        _, url, kwargs = _call(session)
        assert url == f"{API_BASE}/usergroups.update"
        assert kwargs["data"] == {
            "usergroup": "S1",
            "include_count": "true",
            "name": "Design 2",
            "channels": "",
        }

    @pytest.mark.parametrize(
        "capability,method",
        [
            ("slack.disable_usergroup", "usergroups.disable"),
            ("slack.enable_usergroup", "usergroups.enable"),
        ],
    )
    def test_disable_enable(self, capability, method):
        session = fake_session([_ok(usergroup={**_USERGROUP, "date_delete": 17})])
        result = _adapter_with(session).execute(
            capability, {"usergroup_id": "S1"}, _creds()
        )
        _, url, kwargs = _call(session)
        assert url == f"{API_BASE}/{method}"
        assert kwargs["data"] == {"usergroup": "S1", "include_count": "true"}
        assert result["usergroup"]["is_disabled"] is True

    def test_set_members(self):
        session = fake_session([_ok(usergroup=_USERGROUP)])
        _adapter_with(session).execute(
            "slack.set_usergroup_members",
            {"usergroup_id": "S1", "user_ids": "U1, U2"},
            _creds(),
        )
        _, url, kwargs = _call(session)
        assert url == f"{API_BASE}/usergroups.users.update"
        assert kwargs["data"] == {
            "usergroup": "S1",
            "users": "U1,U2",
            "include_count": "true",
        }

    def test_unknown_group(self):
        session = fake_session([_err("no_such_subteam")])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "slack.disable_usergroup", {"usergroup_id": "S0"}, _creds()
            )
        assert exc.value.code == NOT_FOUND


# ---- app home ---------------------------------------------------------------


class TestHomeView:
    def test_publish(self):
        blocks = [{"type": "section", "text": {"type": "mrkdwn", "text": "Hi"}}]
        session = fake_session(
            [_ok(view={"id": "V1", "hash": "h2", "blocks": blocks, "team_id": "T1"})]
        )
        result = _adapter_with(session).execute(
            "slack.publish_home_view",
            {"user_id": "U1", "blocks": blocks, "callback_id": "home", "hash": "h1"},
            _creds(),
        )
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/views.publish"
        assert _json_body(session) == {
            "user_id": "U1",
            "view": {"type": "home", "blocks": blocks, "callback_id": "home"},
            "hash": "h1",
        }
        assert result == {"view": {"id": "V1", "hash": "h2"}}

    def test_publish_requires_blocks(self):
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(fake_session([])).execute(
                "slack.publish_home_view", {"user_id": "U1", "blocks": []}, _creds()
            )
        assert exc.value.code == BAD_REQUEST


# ---- canvases ---------------------------------------------------------------


class TestCanvases:
    def test_create(self):
        session = fake_session([_ok(canvas_id="F9")])
        result = _adapter_with(session).execute(
            "slack.create_canvas",
            {"title": "Plan", "markdown": "# Goals", "channel_id": "C1"},
            _creds(),
        )
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/canvases.create"
        assert _json_body(session) == {
            "title": "Plan",
            "document_content": {"type": "markdown", "markdown": "# Goals"},
            "channel_id": "C1",
        }
        assert result == {"canvas_id": "F9"}

    def test_create_channel_canvas(self):
        session = fake_session([_ok(canvas_id="F8")])
        result = _adapter_with(session).execute(
            "slack.create_channel_canvas",
            {"channel_id": "C1", "title": "Start here", "markdown": "Welcome"},
            _creds(),
        )
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/conversations.canvases.create"
        assert _json_body(session) == {
            "channel_id": "C1",
            "title": "Start here",
            "document_content": {"type": "markdown", "markdown": "Welcome"},
        }
        assert result == {"canvas_id": "F8"}

    def test_edit_insert_after(self):
        session = fake_session([_ok()])
        result = _adapter_with(session).execute(
            "slack.edit_canvas",
            {
                "canvas_id": "F9",
                "operation": "insert_after",
                "section_id": "temp:C:abc",
                "markdown": "- [ ] coffee",
            },
            _creds(),
        )
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/canvases.edit"
        assert _json_body(session) == {
            "canvas_id": "F9",
            "changes": [
                {
                    "operation": "insert_after",
                    "section_id": "temp:C:abc",
                    "document_content": {
                        "type": "markdown",
                        "markdown": "- [ ] coffee",
                    },
                }
            ],
        }
        assert result == {"ok": True}

    def test_edit_rename_uses_title_content(self):
        session = fake_session([_ok()])
        _adapter_with(session).execute(
            "slack.edit_canvas",
            {"canvas_id": "F9", "operation": "rename", "markdown": "New title"},
            _creds(),
        )
        assert _json_body(session)["changes"] == [
            {
                "operation": "rename",
                "title_content": {"type": "markdown", "markdown": "New title"},
            }
        ]

    def test_edit_delete_section(self):
        session = fake_session([_ok()])
        _adapter_with(session).execute(
            "slack.edit_canvas",
            {"canvas_id": "F9", "operation": "delete", "section_id": "temp:C:abc"},
            _creds(),
        )
        assert _json_body(session)["changes"] == [
            {"operation": "delete", "section_id": "temp:C:abc"}
        ]

    @pytest.mark.parametrize(
        "params",
        [
            {"canvas_id": "F9", "operation": "explode", "markdown": "x"},
            {"canvas_id": "F9", "operation": "delete"},
            {"canvas_id": "F9", "operation": "insert_before", "markdown": "x"},
            {"canvas_id": "F9", "operation": "insert_at_end"},
        ],
    )
    def test_edit_bad_params(self, params):
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(fake_session([])).execute(
                "slack.edit_canvas", params, _creds()
            )
        assert exc.value.code == BAD_REQUEST

    def test_delete(self):
        session = fake_session([_ok()])
        result = _adapter_with(session).execute(
            "slack.delete_canvas", {"canvas_id": "F9"}, _creds()
        )
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/canvases.delete"
        assert _json_body(session) == {"canvas_id": "F9"}
        assert result == {"ok": True}

    def test_delete_not_found(self):
        session = fake_session([_err("canvas_not_found")])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "slack.delete_canvas", {"canvas_id": "F0"}, _creds()
            )
        assert exc.value.code == NOT_FOUND

    def test_lookup_sections(self):
        session = fake_session([_ok(sections=[{"id": "temp:C:abc"}])])
        result = _adapter_with(session).execute(
            "slack.lookup_canvas_sections",
            {"canvas_id": "F9", "section_types": ["h1"], "contains_text": "Goals"},
            _creds(),
        )
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/canvases.sections.lookup"
        assert _json_body(session) == {
            "canvas_id": "F9",
            "criteria": {"section_types": ["h1"], "contains_text": "Goals"},
        }
        assert result == {"sections": [{"id": "temp:C:abc"}]}

    def test_lookup_needs_criteria(self):
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(fake_session([])).execute(
                "slack.lookup_canvas_sections", {"canvas_id": "F9"}, _creds()
            )
        assert exc.value.code == BAD_REQUEST

    def test_set_access(self):
        session = fake_session([_ok()])
        result = _adapter_with(session).execute(
            "slack.set_canvas_access",
            {"canvas_id": "F9", "access_level": "write", "user_ids": ["U1", "U2"]},
            _creds(),
        )
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/canvases.access.set"
        assert _json_body(session) == {
            "canvas_id": "F9",
            "user_ids": ["U1", "U2"],
            "access_level": "write",
        }
        assert result == {"ok": True}

    @pytest.mark.parametrize(
        "params",
        [
            {"canvas_id": "F9", "access_level": "admin", "user_ids": ["U1"]},
            {"canvas_id": "F9", "access_level": "read"},
            {
                "canvas_id": "F9",
                "access_level": "read",
                "user_ids": ["U1"],
                "channel_ids": ["C1"],
            },
        ],
    )
    def test_set_access_bad_params(self, params):
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(fake_session([])).execute(
                "slack.set_canvas_access", params, _creds()
            )
        assert exc.value.code == BAD_REQUEST

    def test_remove_access(self):
        session = fake_session([_ok()])
        _adapter_with(session).execute(
            "slack.remove_canvas_access",
            {"canvas_id": "F9", "channel_ids": ["C1"]},
            _creds(),
        )
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/canvases.access.delete"
        assert _json_body(session) == {"canvas_id": "F9", "channel_ids": ["C1"]}


# ---- canvas content ---------------------------------------------------------


class TestCanvasContent:
    def test_get_content_markdown_default(self):
        session = fake_session([_ok(content="# Plan\n- one\n")])
        result = _adapter_with(session).execute(
            "slack.get_canvas_content", {"canvas_id": "F9"}, _creds()
        )
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/canvases.getContent"
        assert _json_body(session) == {"canvas_id": "F9", "content_type": "markdown"}
        assert result == {
            "canvas_id": "F9",
            "content_type": "markdown",
            "content": "# Plan\n- one\n",
        }

    def test_get_content_html(self):
        session = fake_session([_ok(content="<h1>Plan</h1>")])
        result = _adapter_with(session).execute(
            "slack.get_canvas_content",
            {"canvas_id": "F9", "content_type": "html"},
            _creds(),
        )
        assert _json_body(session)["content_type"] == "html"
        assert result["content"] == "<h1>Plan</h1>"

    def test_rejects_unknown_content_type(self):
        session = fake_session([])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "slack.get_canvas_content",
                {"canvas_id": "F9", "content_type": "pdf"},
                _creds(),
            )
        assert exc.value.code == BAD_REQUEST
        assert session.request.call_count == 0

    def test_not_found(self):
        session = fake_session([_err("canvas_not_found")])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "slack.get_canvas_content", {"canvas_id": "F0"}, _creds()
            )
        assert exc.value.code == NOT_FOUND


# ---- message streaming ------------------------------------------------------


class TestStreaming:
    def test_start_stream(self):
        session = fake_session([_ok(channel="D1", ts="1.000100")])
        result = _adapter_with(session).execute(
            "slack.start_stream",
            {
                "channel_id": "C1",
                "thread_ts": "1.000001",
                "markdown_text": "Working",
                "recipient_user_id": "U1",
                "recipient_team_id": "T1",
            },
            _creds(),
        )
        method, url, _ = _call(session)
        assert method == "POST"
        assert url == f"{API_BASE}/chat.startStream"
        assert _json_body(session) == {
            "channel": "C1",
            "thread_ts": "1.000001",
            "recipient_user_id": "U1",
            "recipient_team_id": "T1",
            "markdown_text": "Working",
        }
        assert result == {"channel": "D1", "ts": "1.000100"}

    def test_append_stream_with_chunks(self):
        chunks = [{"type": "markdown_text", "text": " more"}]
        session = fake_session([_ok(channel="C1", ts="1.000100")])
        _adapter_with(session).execute(
            "slack.append_stream",
            {"channel_id": "C1", "ts": "1.000100", "chunks": chunks},
            _creds(),
        )
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/chat.appendStream"
        assert _json_body(session) == {
            "channel": "C1",
            "ts": "1.000100",
            "chunks": chunks,
        }

    def test_append_stream_needs_content(self):
        session = fake_session([])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "slack.append_stream", {"channel_id": "C1", "ts": "1.0"}, _creds()
            )
        assert exc.value.code == BAD_REQUEST

    def test_append_stream_rejects_text_and_chunks(self):
        session = fake_session([])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "slack.append_stream",
                {"channel_id": "C1", "ts": "1.0", "markdown_text": "a", "chunks": [{}]},
                _creds(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_stop_stream(self):
        session = fake_session(
            [
                _ok(
                    channel="C1",
                    ts="1.000100",
                    message={"ts": "1.000100", "text": "Done", "bot_id": "B1"},
                )
            ]
        )
        result = _adapter_with(session).execute(
            "slack.stop_stream",
            {
                "channel_id": "C1",
                "ts": "1.000100",
                "markdown_text": " Done",
                "blocks": [{"type": "divider"}],
                "metadata": {"event_type": "done", "event_payload": {"id": 1}},
            },
            _creds(),
        )
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/chat.stopStream"
        assert _json_body(session) == {
            "channel": "C1",
            "ts": "1.000100",
            "markdown_text": " Done",
            "blocks": [{"type": "divider"}],
            "metadata": {"event_type": "done", "event_payload": {"id": 1}},
        }
        assert result["ts"] == "1.000100"
        assert result["message"]["text"] == "Done"
        assert result["message"]["bot_id"] == "B1"


# ---- link unfurls -----------------------------------------------------------


class TestUnfurl:
    def test_by_message(self):
        unfurls = {"https://x.test/1": {"blocks": [{"type": "divider"}]}}
        session = fake_session([_ok()])
        result = _adapter_with(session).execute(
            "slack.unfurl_links",
            {"channel_id": "C1", "ts": "1.0", "unfurls": unfurls},
            _creds(),
        )
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/chat.unfurl"
        assert _json_body(session) == {
            "channel": "C1",
            "ts": "1.0",
            "unfurls": unfurls,
        }
        assert result == {"ok": True}

    def test_by_unfurl_id_with_auth_prompt(self):
        session = fake_session([_ok()])
        _adapter_with(session).execute(
            "slack.unfurl_links",
            {
                "unfurl_id": "Uf1",
                "source": "composer",
                "user_auth_required": True,
                "user_auth_url": "https://x.test/connect",
            },
            _creds(),
        )
        assert _json_body(session) == {
            "unfurl_id": "Uf1",
            "source": "composer",
            "user_auth_url": "https://x.test/connect",
            "user_auth_required": True,
        }

    @pytest.mark.parametrize(
        "params",
        [
            {"channel_id": "C1", "ts": "1.0", "unfurl_id": "Uf1", "source": "composer"},
            {"channel_id": "C1", "unfurls": {}},
            {"channel_id": "C1", "ts": "1.0"},
            {"channel_id": "C1", "ts": "1.0", "unfurls": ["x"]},
        ],
    )
    def test_rejects_bad_params(self, params):
        session = fake_session([])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute("slack.unfurl_links", params, _creds())
        assert exc.value.code == BAD_REQUEST
        assert session.request.call_count == 0


# ---- AI assistant threads ---------------------------------------------------


class TestAssistantThreads:
    def test_set_status(self):
        session = fake_session([_ok()])
        result = _adapter_with(session).execute(
            "slack.set_assistant_status",
            {
                "channel_id": "D1",
                "thread_ts": "1.0",
                "status": "is thinking...",
                "loading_messages": ["Reading", "Writing"],
            },
            _creds(),
        )
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/assistant.threads.setStatus"
        assert _json_body(session) == {
            "channel_id": "D1",
            "thread_ts": "1.0",
            "status": "is thinking...",
            "loading_messages": ["Reading", "Writing"],
        }
        assert result == {"ok": True}

    def test_clear_status_with_empty_string(self):
        session = fake_session([_ok()])
        _adapter_with(session).execute(
            "slack.set_assistant_status",
            {"channel_id": "D1", "thread_ts": "1.0", "status": ""},
            _creds(),
        )
        assert _json_body(session)["status"] == ""

    def test_set_prompts(self):
        session = fake_session([_ok()])
        _adapter_with(session).execute(
            "slack.set_assistant_prompts",
            {
                "channel_id": "D1",
                "thread_ts": "1.0",
                "title": "Try",
                "prompts": [{"title": "Summarize", "message": "Summarize this"}],
            },
            _creds(),
        )
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/assistant.threads.setSuggestedPrompts"
        assert _json_body(session) == {
            "channel_id": "D1",
            "prompts": [{"title": "Summarize", "message": "Summarize this"}],
            "thread_ts": "1.0",
            "title": "Try",
        }

    @pytest.mark.parametrize(
        "prompts",
        [[], [{"title": "a"}], [{"title": "a", "message": "b"}] * 5, "x"],
    )
    def test_set_prompts_validation(self, prompts):
        session = fake_session([])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "slack.set_assistant_prompts",
                {"channel_id": "D1", "prompts": prompts},
                _creds(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_set_title(self):
        session = fake_session([_ok()])
        _adapter_with(session).execute(
            "slack.set_assistant_title",
            {"channel_id": "D1", "thread_ts": "1.0", "title": "Q3 plan"},
            _creds(),
        )
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/assistant.threads.setTitle"
        assert _json_body(session) == {
            "channel_id": "D1",
            "thread_ts": "1.0",
            "title": "Q3 plan",
        }


# ---- modals -----------------------------------------------------------------

_MODAL = {
    "type": "modal",
    "title": {"type": "plain_text", "text": "Hi"},
    "blocks": [],
}
_VIEW_RESPONSE = {
    "id": "V1",
    "type": "modal",
    "hash": "h1",
    "root_view_id": "V1",
    "previous_view_id": None,
    "external_id": "",
    "callback_id": "cb",
    "state": {"values": {"b1": {"a1": {"value": "x"}}}},
    "private_metadata": "secret-ish",
    "app_id": "A1",
}


class TestViews:
    def test_open(self):
        session = fake_session([_ok(view=_VIEW_RESPONSE)])
        result = _adapter_with(session).execute(
            "slack.open_view", {"view": _MODAL, "trigger_id": "1.2.abc"}, _creds()
        )
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/views.open"
        assert _json_body(session) == {"view": _MODAL, "trigger_id": "1.2.abc"}
        assert result == {
            "view": {
                "id": "V1",
                "type": "modal",
                "external_id": None,
                "callback_id": "cb",
                "hash": "h1",
                "root_view_id": "V1",
                "previous_view_id": None,
                "state": {"b1": {"a1": {"value": "x"}}},
            }
        }

    def test_push_with_interactivity_pointer(self):
        session = fake_session([_ok(view=_VIEW_RESPONSE)])
        _adapter_with(session).execute(
            "slack.push_view",
            {"view": _MODAL, "interactivity_pointer": "p1"},
            _creds(),
        )
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/views.push"
        assert _json_body(session) == {"view": _MODAL, "interactivity_pointer": "p1"}

    @pytest.mark.parametrize(
        "params",
        [
            {"view": _MODAL},
            {"view": _MODAL, "trigger_id": "t", "interactivity_pointer": "p"},
            {"trigger_id": "t"},
        ],
    )
    def test_open_validation(self, params):
        session = fake_session([])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute("slack.open_view", params, _creds())
        assert exc.value.code == BAD_REQUEST

    def test_update_by_external_id(self):
        session = fake_session([_ok(view=_VIEW_RESPONSE)])
        _adapter_with(session).execute(
            "slack.update_view",
            {"view": _MODAL, "external_id": "order-1", "hash": "h1"},
            _creds(),
        )
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/views.update"
        assert _json_body(session) == {
            "view": _MODAL,
            "external_id": "order-1",
            "hash": "h1",
        }

    def test_update_needs_one_id(self):
        session = fake_session([])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "slack.update_view", {"view": _MODAL}, _creds()
            )
        assert exc.value.code == BAD_REQUEST

    def test_update_hash_conflict(self):
        session = fake_session([_err("hash_conflict")])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "slack.update_view", {"view": _MODAL, "view_id": "V1"}, _creds()
            )
        assert exc.value.code == BAD_REQUEST
        assert "hash_conflict" in exc.value.message


# ---- calls ------------------------------------------------------------------

_CALL = {
    "id": "R1",
    "title": "Sync",
    "external_unique_id": "ext-1",
    "external_display_id": "705-292",
    "join_url": "https://call.test/1",
    "desktop_app_join_url": "callapp://1",
    "date_start": 1718000000,
    "users": [{"slack_id": "U1"}],
}


class TestCalls:
    def test_add(self):
        session = fake_session([_ok(call=_CALL)])
        result = _adapter_with(session).execute(
            "slack.add_call",
            {
                "external_unique_id": "ext-1",
                "join_url": "https://call.test/1",
                "created_by": "U1",
                "title": "Sync",
                "date_start": "1718000000",
                "users": [
                    {"slack_id": "U1"},
                    {"external_id": "e2", "display_name": "Kim", "extra": "x"},
                ],
            },
            _creds(),
        )
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/calls.add"
        assert _json_body(session) == {
            "external_unique_id": "ext-1",
            "join_url": "https://call.test/1",
            "created_by": "U1",
            "title": "Sync",
            "date_start": 1718000000,
            "users": [
                {"slack_id": "U1"},
                {"external_id": "e2", "display_name": "Kim"},
            ],
        }
        assert result["call"]["id"] == "R1"
        assert result["call"]["users"] == [{"slack_id": "U1"}]
        assert result["call"]["date_end"] is None

    def test_add_needs_created_by(self):
        session = fake_session([])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "slack.add_call",
                {"external_unique_id": "e", "join_url": "https://call.test"},
                _creds(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_get(self):
        session = fake_session([_ok(call={**_CALL, "date_end": 1718003600})])
        result = _adapter_with(session).execute(
            "slack.get_call", {"call_id": "R1"}, _creds()
        )
        _, url, kwargs = _call(session)
        assert url == f"{API_BASE}/calls.info"
        assert kwargs["data"] == {"id": "R1"}
        assert result["call"]["date_end"] == 1718003600

    def test_get_unknown_call(self):
        session = fake_session([_err("invalid_call_id")])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "slack.get_call", {"call_id": "R0"}, _creds()
            )
        assert exc.value.code == NOT_FOUND

    def test_update(self):
        session = fake_session([_ok(call={**_CALL, "title": "Retro"})])
        result = _adapter_with(session).execute(
            "slack.update_call", {"call_id": "R1", "title": "Retro"}, _creds()
        )
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/calls.update"
        assert _json_body(session) == {"id": "R1", "title": "Retro"}
        assert result["call"]["title"] == "Retro"

    def test_update_needs_a_change(self):
        session = fake_session([])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "slack.update_call", {"call_id": "R1"}, _creds()
            )
        assert exc.value.code == BAD_REQUEST

    def test_end_reports_warning(self):
        session = fake_session([_ok(error="inactive_call")])
        result = _adapter_with(session).execute(
            "slack.end_call", {"call_id": "R1", "duration": 1800}, _creds()
        )
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/calls.end"
        assert _json_body(session) == {"id": "R1", "duration": 1800}
        assert result == {"ok": True, "warning": "inactive_call"}

    @pytest.mark.parametrize(
        "capability,method",
        [
            ("slack.add_call_participants", "calls.participants.add"),
            ("slack.remove_call_participants", "calls.participants.remove"),
        ],
    )
    def test_participants(self, capability, method):
        session = fake_session([_ok()])
        result = _adapter_with(session).execute(
            capability, {"call_id": "R1", "users": [{"slack_id": "U2"}]}, _creds()
        )
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/{method}"
        assert _json_body(session) == {"id": "R1", "users": [{"slack_id": "U2"}]}
        assert result == {"ok": True, "warning": None}

    def test_participants_need_an_id(self):
        session = fake_session([])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "slack.add_call_participants",
                {"call_id": "R1", "users": [{"display_name": "Kim"}]},
                _creds(),
            )
        assert exc.value.code == BAD_REQUEST


# ---- remote files -----------------------------------------------------------

_REMOTE = {
    "id": "F1",
    "external_id": "doc-1",
    "external_url": "https://docs.test/1",
    "title": "Spec",
    "name": "Spec",
    "filetype": "remote",
    "user": "U1",
    "created": 1718000000,
    "permalink": "https://acme.slack.com/files/U1/F1/spec",
    "permalink_public": "https://slack-files.com/T1-F1-secret",
    "channels": ["C1"],
}


class TestRemoteFiles:
    def test_list(self):
        session = fake_session(
            [_ok(files=[_REMOTE], response_metadata={"next_cursor": "c2"})]
        )
        result = _adapter_with(session).execute(
            "slack.list_remote_files",
            {"channel_id": "C1", "ts_from": 1718000000, "limit": 10},
            _creds(),
        )
        _, url, kwargs = _call(session)
        assert url == f"{API_BASE}/files.remote.list"
        assert kwargs["data"] == {
            "limit": "10",
            "channel": "C1",
            "ts_from": "1718000000",
        }
        assert result["next_cursor"] == "c2"
        assert result["files"][0]["id"] == "F1"
        assert "permalink_public" not in result["files"][0]

    def test_get_by_external_id(self):
        session = fake_session([_ok(file=_REMOTE)])
        result = _adapter_with(session).execute(
            "slack.get_remote_file", {"external_id": "doc-1"}, _creds()
        )
        _, url, kwargs = _call(session)
        assert url == f"{API_BASE}/files.remote.info"
        assert kwargs["data"] == {"external_id": "doc-1"}
        assert result["file"]["external_url"] == "https://docs.test/1"
        assert "permalink_public" not in result["file"]

    def test_add(self):
        session = fake_session([_ok(file=_REMOTE)])
        result = _adapter_with(session).execute(
            "slack.add_remote_file",
            {
                "external_id": "doc-1",
                "external_url": "https://docs.test/1",
                "title": "Spec",
                "filetype": "gdoc",
            },
            _creds(),
        )
        _, url, kwargs = _call(session)
        assert url == f"{API_BASE}/files.remote.add"
        assert kwargs["data"] == {
            "external_id": "doc-1",
            "external_url": "https://docs.test/1",
            "title": "Spec",
            "filetype": "gdoc",
        }
        assert result["file"]["id"] == "F1"

    def test_update(self):
        session = fake_session([_ok(file={**_REMOTE, "title": "Spec v2"})])
        result = _adapter_with(session).execute(
            "slack.update_remote_file", {"file_id": "F1", "title": "Spec v2"}, _creds()
        )
        _, url, kwargs = _call(session)
        assert url == f"{API_BASE}/files.remote.update"
        assert kwargs["data"] == {"file": "F1", "title": "Spec v2"}
        assert result["file"]["title"] == "Spec v2"

    def test_update_needs_a_change(self):
        session = fake_session([])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "slack.update_remote_file", {"file_id": "F1"}, _creds()
            )
        assert exc.value.code == BAD_REQUEST

    def test_remove(self):
        session = fake_session([_ok()])
        result = _adapter_with(session).execute(
            "slack.remove_remote_file", {"file_id": "F1"}, _creds()
        )
        _, url, kwargs = _call(session)
        assert url == f"{API_BASE}/files.remote.remove"
        assert kwargs["data"] == {"file": "F1"}
        assert result == {"ok": True}

    def test_share(self):
        session = fake_session([_ok(file=_REMOTE)])
        _adapter_with(session).execute(
            "slack.share_remote_file",
            {"file_id": "F1", "channel_ids": ["C1", "C2"]},
            _creds(),
        )
        _, url, kwargs = _call(session)
        assert url == f"{API_BASE}/files.remote.share"
        assert kwargs["data"] == {"file": "F1", "channels": "C1,C2"}

    @pytest.mark.parametrize("params", [{}, {"file_id": "F1", "external_id": "doc-1"}])
    def test_ref_validation(self, params):
        session = fake_session([])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute("slack.get_remote_file", params, _creds())
        assert exc.value.code == BAD_REQUEST


# ---- workspace administration -----------------------------------------------


class TestWorkspaceAdmin:
    def test_billing(self):
        session = fake_session([_ok(plan="plus")])
        result = _adapter_with(session).execute("slack.get_team_billing", {}, _creds())
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/team.billing.info"
        assert result == {"plan": "plus"}

    def test_preferences_keep_scalars_only(self):
        session = fake_session(
            [
                _ok(
                    display_real_names=False,
                    msg_edit_window_mins=25,
                    who_can_post_general="everyone",
                    warning="superfluous_charset",
                    response_metadata={"warnings": ["superfluous_charset"]},
                )
            ]
        )
        result = _adapter_with(session).execute(
            "slack.get_team_preferences", {}, _creds()
        )
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/team.preferences.list"
        assert result == {
            "preferences": {
                "display_real_names": False,
                "msg_edit_window_mins": 25,
                "who_can_post_general": "everyone",
            }
        }

    def test_list_external_teams(self):
        org = {
            "team_id": "T9",
            "team_name": "Partner",
            "team_domain": "partner",
            "connection_status": "CONNECTED",
            "last_active_timestamp": 1718000000,
            "is_sponsored": False,
            "public_channel_count": 2,
            "connected_workspaces": [{"workspace_id": "T1", "workspace_name": "Acme"}],
            "slack_connect_prefs": {"allow_sc_file_uploads": {"value": True}},
        }
        session = fake_session(
            [
                _ok(
                    organizations=[org],
                    total_count=1,
                    response_metadata={"next_cursor": ""},
                )
            ]
        )
        result = _adapter_with(session).execute(
            "slack.list_external_teams",
            {
                "connection_status": "CONNECTED",
                "workspace_ids": ["T1"],
                "sort_field": "last_active_timestamp",
                "sort_direction": "desc",
                "limit": 50,
            },
            _creds(),
        )
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/team.externalTeams.list"
        assert _json_body(session) == {
            "limit": 50,
            "sort_field": "last_active_timestamp",
            "sort_direction": "desc",
            "connection_status_filter": "CONNECTED",
            "workspace_filter": ["T1"],
        }
        assert result["total_count"] == 1
        assert result["next_cursor"] is None
        assert result["organizations"][0]["team_id"] == "T9"
        assert result["organizations"][0]["connected_workspaces"] == [
            {"id": "T1", "name": "Acme"}
        ]

    def test_disconnect_external_team(self):
        session = fake_session([_ok()])
        result = _adapter_with(session).execute(
            "slack.disconnect_external_team", {"team_id": "T9"}, _creds()
        )
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/team.externalTeams.disconnect"
        assert _json_body(session) == {"target_team": "T9"}
        assert result == {"ok": True}

    def test_missing_scope_names_the_scope(self):
        session = fake_session(
            [_err("missing_scope", needed="conversations.connect:manage")]
        )
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "slack.disconnect_external_team", {"team_id": "T9"}, _creds()
            )
        assert exc.value.code == BAD_REQUEST
        assert "conversations.connect:manage" in exc.value.message


# ---- lists ------------------------------------------------------------------

_LIST_ITEM = {
    "id": "Rec1",
    "list_id": "F5",
    "date_created": 1718000000,
    "created_by": "U1",
    "updated_by": "U1",
    "updated_timestamp": "1718000001",
    "fields": [{"key": "name", "column_id": "Col1", "value": "Ship", "text": "Ship"}],
}
_LIST_COLUMN = {
    "key": "name",
    "name": "Name",
    "is_primary_column": True,
    "type": "text",
    "id": "Col1",
}


class TestLists:
    def test_create(self):
        schema = [{"key": "name", "name": "Name", "type": "text"}]
        session = fake_session(
            [_ok(list_id="F5", list_metadata={"schema": [_LIST_COLUMN]})]
        )
        result = _adapter_with(session).execute(
            "slack.create_list",
            {"name": "Launch", "schema": schema, "todo_mode": True},
            _creds(),
        )
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/slackLists.create"
        assert _json_body(session) == {
            "name": "Launch",
            "schema": schema,
            "todo_mode": True,
        }
        assert result == {
            "list_id": "F5",
            "columns": [
                {
                    "id": "Col1",
                    "key": "name",
                    "name": "Name",
                    "type": "text",
                    "is_primary_column": True,
                    "options": None,
                }
            ],
        }

    def test_create_rejects_schema_with_copy(self):
        session = fake_session([])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "slack.create_list",
                {"name": "x", "schema": [{}], "copy_from_list_id": "F1"},
                _creds(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_update(self):
        session = fake_session([_ok()])
        result = _adapter_with(session).execute(
            "slack.update_list",
            {"list_id": "F5", "name": "Launch v2", "todo_mode": False},
            _creds(),
        )
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/slackLists.update"
        assert _json_body(session) == {
            "id": "F5",
            "name": "Launch v2",
            "todo_mode": False,
        }
        assert result == {"ok": True}

    def test_update_needs_a_change(self):
        session = fake_session([])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "slack.update_list", {"list_id": "F5"}, _creds()
            )
        assert exc.value.code == BAD_REQUEST

    def test_list_items(self):
        session = fake_session(
            [
                _ok(
                    items=[_LIST_ITEM],
                    list={
                        "id": "F5",
                        "title": "Launch",
                        "list_metadata": {"schema": [_LIST_COLUMN]},
                        "list_limits": {"row_count": 1},
                    },
                    response_metadata={"next_cursor": "n2"},
                )
            ]
        )
        result = _adapter_with(session).execute(
            "slack.list_list_items",
            {"list_id": "F5", "include_list": True, "limit": 25},
            _creds(),
        )
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/slackLists.items.list"
        assert _json_body(session) == {
            "list_id": "F5",
            "limit": 25,
            "include_list": True,
        }
        assert result["next_cursor"] == "n2"
        assert result["items"][0]["id"] == "Rec1"
        assert result["items"][0]["fields"] == _LIST_ITEM["fields"]
        assert result["list"]["title"] == "Launch"
        assert result["list"]["row_count"] == 1

    def test_get_item(self):
        session = fake_session(
            [
                _ok(
                    record=_LIST_ITEM,
                    subtasks=[{**_LIST_ITEM, "id": "Rec2", "parent_record_id": "Rec1"}],
                    list={"id": "F5", "title": "Launch"},
                )
            ]
        )
        result = _adapter_with(session).execute(
            "slack.get_list_item", {"list_id": "F5", "item_id": "Rec1"}, _creds()
        )
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/slackLists.items.info"
        assert _json_body(session) == {"list_id": "F5", "id": "Rec1"}
        assert result["item"]["id"] == "Rec1"
        assert result["subtasks"][0]["parent_item_id"] == "Rec1"

    def test_get_item_not_found(self):
        session = fake_session([_err("record_not_found")])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "slack.get_list_item", {"list_id": "F5", "item_id": "Rec0"}, _creds()
            )
        assert exc.value.code == NOT_FOUND

    def test_create_item(self):
        fields = [{"column_id": "Col1", "rich_text": [{"type": "rich_text"}]}]
        session = fake_session([_ok(item=_LIST_ITEM)])
        result = _adapter_with(session).execute(
            "slack.create_list_item",
            {"list_id": "F5", "initial_fields": fields, "parent_item_id": "Rec0"},
            _creds(),
        )
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/slackLists.items.create"
        assert _json_body(session) == {
            "list_id": "F5",
            "initial_fields": fields,
            "parent_item_id": "Rec0",
        }
        assert result["item"]["id"] == "Rec1"

    def test_update_items(self):
        cells = [
            {"row_id": "Rec1", "column_id": "Col2", "user": ["U1"]},
            {"row_id_to_create": True, "column_id": "Col1", "rich_text": []},
        ]
        session = fake_session([_ok()])
        _adapter_with(session).execute(
            "slack.update_list_items", {"list_id": "F5", "cells": cells}, _creds()
        )
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/slackLists.items.update"
        assert _json_body(session) == {"list_id": "F5", "cells": cells}

    @pytest.mark.parametrize(
        "cells",
        [[], [{"row_id": "Rec1"}], [{"column_id": "Col1"}], [{}] * 101],
    )
    def test_update_items_validation(self, cells):
        session = fake_session([])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "slack.update_list_items", {"list_id": "F5", "cells": cells}, _creds()
            )
        assert exc.value.code == BAD_REQUEST

    def test_delete_item(self):
        session = fake_session([_ok()])
        _adapter_with(session).execute(
            "slack.delete_list_item", {"list_id": "F5", "item_id": "Rec1"}, _creds()
        )
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/slackLists.items.delete"
        assert _json_body(session) == {"list_id": "F5", "id": "Rec1"}

    def test_delete_items(self):
        session = fake_session([_ok()])
        _adapter_with(session).execute(
            "slack.delete_list_items",
            {"list_id": "F5", "item_ids": ["Rec1", "Rec2"]},
            _creds(),
        )
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/slackLists.items.deleteMultiple"
        assert _json_body(session) == {"list_id": "F5", "ids": ["Rec1", "Rec2"]}

    def test_set_access(self):
        session = fake_session([_ok()])
        _adapter_with(session).execute(
            "slack.set_list_access",
            {"list_id": "F5", "access_level": "write", "channel_ids": ["C1"]},
            _creds(),
        )
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/slackLists.access.set"
        assert _json_body(session) == {
            "list_id": "F5",
            "access_level": "write",
            "channel_ids": ["C1"],
        }

    def test_set_access_needs_targets(self):
        session = fake_session([])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "slack.set_list_access",
                {"list_id": "F5", "access_level": "read"},
                _creds(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_remove_access_reports_failures(self):
        session = fake_session([_ok(failed_to_update_user_ids=["U2"])])
        result = _adapter_with(session).execute(
            "slack.remove_list_access",
            {"list_id": "F5", "user_ids": ["U1", "U2"]},
            _creds(),
        )
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/slackLists.access.delete"
        assert _json_body(session) == {"list_id": "F5", "user_ids": ["U1", "U2"]}
        assert result == {"failed_channel_ids": [], "failed_user_ids": ["U2"]}

    def test_export(self):
        session = fake_session(
            [
                _ok(job_id="Le1"),
                _ok(status="COMPLETED", download_url="https://files.slack.com/x"),
            ]
        )
        adapter = _adapter_with(session)
        started = adapter.execute(
            "slack.start_list_export",
            {"list_id": "F5", "format": "json", "include_threads": True},
            _creds(),
        )
        done = adapter.execute(
            "slack.get_list_export",
            {
                "list_id": "F5",
                "job_id": "Le1",
                "format": "json",
                "include_threads": True,
            },
            _creds(),
        )
        _, start_url, _ = _call(session, 0)
        _, get_url, _ = _call(session, 1)
        assert start_url == f"{API_BASE}/slackLists.download.start"
        assert get_url == f"{API_BASE}/slackLists.download.get"
        assert _json_body(session, 0) == {
            "list_id": "F5",
            "format": "json",
            "include_threads": True,
        }
        assert _json_body(session, 1) == {
            "list_id": "F5",
            "format": "json",
            "include_threads": True,
            "job_id": "Le1",
        }
        assert started == {"job_id": "Le1"}
        assert done == {
            "status": "COMPLETED",
            "download_url": "https://files.slack.com/x",
        }

    def test_export_rejects_unknown_format(self):
        session = fake_session([])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "slack.start_list_export", {"list_id": "F5", "format": "xlsx"}, _creds()
            )
        assert exc.value.code == BAD_REQUEST


# ---- Slack Connect ----------------------------------------------------------


class TestSlackConnect:
    def test_send_invite_by_email(self):
        session = fake_session([_ok(invite_id="I1", is_legacy_shared_channel=False)])
        result = _adapter_with(session).execute(
            "slack.send_connect_invite",
            {
                "channel_id": "C1",
                "email": "kim@partner.test",
                "external_limited": False,
            },
            _creds(),
        )
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/conversations.inviteShared"
        assert _json_body(session) == {
            "channel": "C1",
            "emails": ["kim@partner.test"],
            "external_limited": False,
        }
        assert result == {"invite_id": "I1", "is_legacy_shared_channel": False}

    def test_send_invite_needs_one_recipient(self):
        session = fake_session([])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "slack.send_connect_invite",
                {"channel_id": "C1", "email": "a@b.test", "user_id": "U9"},
                _creds(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_accept_invite(self):
        session = fake_session(
            [_ok(channel_id="C9", invite_id="I1", implicit_approval=True)]
        )
        result = _adapter_with(session).execute(
            "slack.accept_connect_invite",
            {"channel_name": "partner-acme", "invite_id": "I1", "is_private": True},
            _creds(),
        )
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/conversations.acceptSharedInvite"
        assert _json_body(session) == {
            "channel_name": "partner-acme",
            "invite_id": "I1",
            "is_private": True,
        }
        assert result == {
            "channel_id": "C9",
            "invite_id": "I1",
            "implicit_approval": True,
        }

    def test_accept_needs_invite_or_channel(self):
        session = fake_session([])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "slack.accept_connect_invite", {"channel_name": "x"}, _creds()
            )
        assert exc.value.code == BAD_REQUEST

    @pytest.mark.parametrize(
        "capability,method",
        [
            ("slack.approve_connect_invite", "conversations.approveSharedInvite"),
            ("slack.decline_connect_invite", "conversations.declineSharedInvite"),
        ],
    )
    def test_review_invite(self, capability, method):
        session = fake_session([_ok()])
        result = _adapter_with(session).execute(
            capability, {"invite_id": "I1", "team_id": "T9"}, _creds()
        )
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/{method}"
        assert _json_body(session) == {"invite_id": "I1", "target_team": "T9"}
        assert result == {"ok": True}

    def test_list_invites_drops_profiles(self):
        invite = {
            "direction": "incoming",
            "status": "sent",
            "invite_type": "channel",
            "date_last_updated": 1718000001,
            "invite": {
                "id": "I1",
                "date_created": 1718000000,
                "link": "https://join.slack.com/share/secret-link",
                "inviting_team": {"id": "T9", "name": "Partner", "domain": "p"},
                "inviting_user": {
                    "id": "U9",
                    "team_id": "T9",
                    "name": "kim",
                    "profile": {"email": "kim@partner.test"},
                },
            },
            "channel": {"id": "C9", "name": "partner-acme", "is_private": False},
            "acceptances": [
                {
                    "approval_status": "pending_approval",
                    "accepting_team": {"id": "T1", "name": "Acme"},
                    "accepting_user": {"id": "U1", "team_id": "T1", "name": "sam"},
                }
            ],
        }
        session = fake_session(
            [_ok(invites=[invite], response_metadata={"next_cursor": "n1"})]
        )
        result = _adapter_with(session).execute(
            "slack.list_connect_invites", {"limit": 10}, _creds()
        )
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/conversations.listConnectInvites"
        assert _json_body(session) == {"count": 10}
        got = result["invites"][0]
        assert got["id"] == "I1"
        assert got["inviting_user"] == {"id": "U9", "team_id": "T9", "name": "kim"}
        assert got["acceptances"][0]["approval_status"] == "pending_approval"
        assert "link" not in got
        assert result["next_cursor"] == "n1"

    def test_set_external_invite_permissions(self):
        session = fake_session([_ok()])
        _adapter_with(session).execute(
            "slack.set_external_invite_permissions",
            {"channel_id": "C9", "team_id": "T9", "action": "upgrade"},
            _creds(),
        )
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/conversations.externalInvitePermissions.set"
        assert _json_body(session) == {
            "channel": "C9",
            "target_team": "T9",
            "action": "upgrade",
        }

    def test_set_external_invite_permissions_rejects_action(self):
        session = fake_session([])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "slack.set_external_invite_permissions",
                {"channel_id": "C9", "team_id": "T9", "action": "grant"},
                _creds(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_list_invite_requests(self):
        request = {
            "id": "I2",
            "date_created": 1718000000,
            "expires_at": 1719000000,
            "is_external_limited": True,
            "target_user": {"recipient_email": "kim@partner.test"},
            "inviting_team": {"id": "T1", "name": "Acme"},
            "inviting_user": {"id": "U1", "team_id": "T1", "name": "sam"},
            "channel": {"id": "C1", "name": "deals", "is_private": True},
        }
        session = fake_session([_ok(invite_requests=[request])])
        result = _adapter_with(session).execute(
            "slack.list_connect_invite_requests",
            {"user_id": "U1", "include_denied": True, "limit": 5000},
            _creds(),
        )
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/conversations.requestSharedInvite.list"
        assert _json_body(session) == {
            "limit": 1000,
            "user_id": "U1",
            "include_denied": True,
        }
        got = result["invite_requests"][0]
        assert got["id"] == "I2"
        assert got["recipient_email"] == "kim@partner.test"
        assert got["channel"] == {"id": "C1", "name": "deals", "is_private": True}
        assert result["next_cursor"] is None

    def test_approve_invite_request(self):
        session = fake_session([_ok(invite_id="I2")])
        result = _adapter_with(session).execute(
            "slack.approve_connect_invite_request",
            {"invite_id": "I2", "message": "Welcome", "replace_message": True},
            _creds(),
        )
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/conversations.requestSharedInvite.approve"
        assert _json_body(session) == {
            "invite_id": "I2",
            "message": {"text": "Welcome", "is_override": True},
        }
        assert result == {"invite_id": "I2"}

    def test_deny_invite_request(self):
        session = fake_session([_ok(invite_id="I2")])
        _adapter_with(session).execute(
            "slack.deny_connect_invite_request",
            {"invite_id": "I2", "message": "Not a customer"},
            _creds(),
        )
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/conversations.requestSharedInvite.deny"
        assert _json_body(session) == {"invite_id": "I2", "message": "Not a customer"}

    def test_restricted_action(self):
        session = fake_session([_err("restricted_action")])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "slack.deny_connect_invite_request", {"invite_id": "I2"}, _creds()
            )
        assert exc.value.code == BAD_REQUEST
        assert "restricted_action" in exc.value.message


# ---- workflows --------------------------------------------------------------


class TestWorkflows:
    def test_complete_step(self):
        session = fake_session([_ok()])
        result = _adapter_with(session).execute(
            "slack.complete_workflow_step",
            {"function_execution_id": "Fx1", "outputs": {"ticket_id": "T-9"}},
            _creds(),
        )
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/functions.completeSuccess"
        assert _json_body(session) == {
            "function_execution_id": "Fx1",
            "outputs": {"ticket_id": "T-9"},
        }
        assert result == {"ok": True}

    def test_complete_step_needs_outputs(self):
        session = fake_session([])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "slack.complete_workflow_step",
                {"function_execution_id": "Fx1"},
                _creds(),
            )
        assert exc.value.code == BAD_REQUEST
        assert session.request.call_count == 0

    def test_fail_step(self):
        session = fake_session([_ok()])
        _adapter_with(session).execute(
            "slack.fail_workflow_step",
            {"function_execution_id": "Fx1", "error": "ticket system is down"},
            _creds(),
        )
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/functions.completeError"
        assert _json_body(session) == {
            "function_execution_id": "Fx1",
            "error": "ticket system is down",
        }

    def test_fail_step_execution_not_found(self):
        session = fake_session([_err("function_execution_not_found")])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "slack.fail_workflow_step",
                {"function_execution_id": "Fx1", "error": "x"},
                _creds(),
            )
        assert exc.value.code == NOT_FOUND

    def test_list_steps_by_reference(self):
        session = fake_session(
            [
                _ok(
                    steps_versions=[
                        {
                            "title": "Intake form",
                            "workflow_id": "Wf1",
                            "step_id": "0",
                            "is_deleted": False,
                            "workflow_version_created": "1677282339978193",
                        }
                    ]
                )
            ]
        )
        result = _adapter_with(session).execute(
            "slack.list_workflow_steps",
            {
                "function_id": "Fn010N",
                "workflow": "#/workflows/intake",
                "workflow_app_id": "A1",
            },
            _creds(),
        )
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/functions.workflows.steps.list"
        assert _json_body(session) == {
            "function_id": "Fn010N",
            "workflow": "#/workflows/intake",
            "workflow_app_id": "A1",
        }
        assert result == {
            "steps": [
                {
                    "step_id": "0",
                    "title": "Intake form",
                    "workflow_id": "Wf1",
                    "is_deleted": False,
                    "workflow_version_created": "1677282339978193",
                }
            ]
        }

    @pytest.mark.parametrize(
        "ref",
        [
            {},
            {"workflow_id": "Wf1", "workflow": "#/workflows/x"},
            {"workflow": "#/workflows/x"},
        ],
    )
    def test_workflow_ref_validation(self, ref):
        session = fake_session([])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "slack.list_workflow_steps", {"function_id": "Fn010N", **ref}, _creds()
            )
        assert exc.value.code == BAD_REQUEST

    def test_export_form_responses(self):
        session = fake_session([_ok()])
        result = _adapter_with(session).execute(
            "slack.export_form_responses",
            {"step_id": "0", "workflow_id": "Wf1"},
            _creds(),
        )
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/functions.workflows.steps.responses.export"
        assert _json_body(session) == {"step_id": "0", "workflow_id": "Wf1"}
        assert result == {"ok": True}

    def test_list_featured(self):
        session = fake_session(
            [
                _ok(
                    featured_workflows=[
                        {
                            "channel_id": "C1",
                            "triggers": [{"id": "Ft1", "title": "Request access"}],
                        }
                    ]
                )
            ]
        )
        result = _adapter_with(session).execute(
            "slack.list_featured_workflows", {"channel_ids": ["C1", "C2"]}, _creds()
        )
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/workflows.featured.list"
        assert _json_body(session) == {"channel_ids": ["C1", "C2"]}
        assert result == {
            "channels": [
                {
                    "channel_id": "C1",
                    "triggers": [{"id": "Ft1", "title": "Request access"}],
                }
            ]
        }

    @pytest.mark.parametrize(
        "capability,method",
        [
            ("slack.add_featured_workflows", "workflows.featured.add"),
            ("slack.remove_featured_workflows", "workflows.featured.remove"),
            ("slack.set_featured_workflows", "workflows.featured.set"),
        ],
    )
    def test_change_featured(self, capability, method):
        session = fake_session([_ok()])
        result = _adapter_with(session).execute(
            capability, {"channel_id": "C1", "trigger_ids": ["Ft1", "Ft2"]}, _creds()
        )
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/{method}"
        assert _json_body(session) == {
            "channel_id": "C1",
            "trigger_ids": ["Ft1", "Ft2"],
        }
        assert result == {"ok": True}

    def test_set_featured_accepts_empty_list(self):
        session = fake_session([_ok()])
        _adapter_with(session).execute(
            "slack.set_featured_workflows",
            {"channel_id": "C1", "trigger_ids": []},
            _creds(),
        )
        assert _json_body(session) == {"channel_id": "C1", "trigger_ids": []}

    def test_add_featured_needs_triggers(self):
        session = fake_session([])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "slack.add_featured_workflows",
                {"channel_id": "C1", "trigger_ids": []},
                _creds(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_featured_limit(self):
        session = fake_session([])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "slack.set_featured_workflows",
                {"channel_id": "C1", "trigger_ids": [f"Ft{i}" for i in range(16)]},
                _creds(),
            )
        assert exc.value.code == BAD_REQUEST


# ---- agent sessions and code channels ---------------------------------------


class TestAgentSessions:
    def test_set_status(self):
        session = fake_session(
            [_ok(status="processing", agent_status="processing", title="Trip prep")]
        )
        result = _adapter_with(session).execute(
            "slack.set_agent_session_status",
            {
                "status": "processing",
                "channel_id": "C1",
                "thread_ts": "1717171717.123456",
                "title": "Trip prep",
            },
            _creds(),
        )
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/agents.sessions.setStatus"
        assert _json_body(session) == {
            "status": "processing",
            "channel_id": "C1",
            "thread_ts": "1717171717.123456",
            "title": "Trip prep",
        }
        assert result == {
            "status": "processing",
            "agent_status": "processing",
            "title": "Trip prep",
        }

    def test_set_status_rejects_unknown_status(self):
        session = fake_session([])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "slack.set_agent_session_status",
                {"status": "busy", "channel_id": "C1"},
                _creds(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_set_status_needs_session(self):
        session = fake_session([])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "slack.set_agent_session_status", {"status": "active"}, _creds()
            )
        assert exc.value.code == BAD_REQUEST

    def test_rename(self):
        session = fake_session([_ok(title="Scuba research")])
        result = _adapter_with(session).execute(
            "slack.rename_agent_session",
            {"title": "Scuba research", "channel_id": "C1"},
            _creds(),
        )
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/agents.sessions.rename"
        assert _json_body(session) == {"title": "Scuba research", "channel_id": "C1"}
        assert result == {"title": "Scuba research"}

    def test_rename_session_not_found(self):
        session = fake_session([_err("session_not_found")])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "slack.rename_agent_session",
                {"title": "x", "channel_id": "C1", "thread_ts": "1.2"},
                _creds(),
            )
        assert exc.value.code == NOT_FOUND


class TestCodeChannels:
    def test_create_from_origin(self):
        session = fake_session([_ok(channel_id="C9")])
        result = _adapter_with(session).execute(
            "slack.create_code_channel",
            {
                "origin_channel_id": "C1",
                "origin_message_ts": "1717171717.123456",
                "session_id": "ses_1",
                "is_private": False,
            },
            _creds(),
        )
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/agents.conversations.create"
        assert _json_body(session) == {
            "origin_channel_id": "C1",
            "origin_message_ts": "1717171717.123456",
            "session_id": "ses_1",
            "is_private": False,
        }
        assert result == {"channel_id": "C9"}

    @pytest.mark.parametrize(
        "params",
        [{}, {"name": "x", "origin_channel_id": "C1"}],
    )
    def test_create_validation(self, params):
        session = fake_session([])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "slack.create_code_channel", params, _creds()
            )
        assert exc.value.code == BAD_REQUEST

    def test_archive(self):
        session = fake_session([_ok()])
        result = _adapter_with(session).execute(
            "slack.archive_code_channel",
            {"channel_id": "C9", "summary_message_ts": "1717182000.456789"},
            _creds(),
        )
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/agents.conversations.archive"
        assert _json_body(session) == {
            "channel_id": "C9",
            "summary_message_ts": "1717182000.456789",
        }
        assert result == {"ok": True}

    def test_get_canvas(self):
        session = fake_session(
            [
                _ok(
                    canvas_id="F1",
                    title="Plan",
                    content="# Plan",
                    comments=[
                        {
                            "id": "An1",
                            "ts": "1.1",
                            "user_id": "U2",
                            "text": "Billing last?",
                            "quoted_text": "1. Inventory",
                            "is_resolved": False,
                            "replies": [{"ts": "1.2", "user_id": "U3", "text": "+1"}],
                            "has_more_replies": False,
                        }
                    ],
                    has_more_comments=False,
                )
            ]
        )
        result = _adapter_with(session).execute(
            "slack.get_code_channel_canvas",
            {"channel_id": "C9", "canvas_id": "F1", "include_resolved": True},
            _creds(),
        )
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/agents.conversations.getCanvas"
        assert _json_body(session) == {
            "channel": "C9",
            "canvas_id": "F1",
            "include_resolved": True,
        }
        assert result["content"] == "# Plan"
        assert result["comments"][0]["replies"] == [
            {"ts": "1.2", "user_id": "U3", "text": "+1"}
        ]
        assert result["has_more_comments"] is False

    def test_set_canvas_content(self):
        session = fake_session([_ok(canvas_id="F1", sections_changed_count=2)])
        result = _adapter_with(session).execute(
            "slack.set_code_channel_canvas_content",
            {"channel_id": "C9", "canvas_id": "F1", "content": "# Plan v2"},
            _creds(),
        )
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/agents.conversations.setCanvasContent"
        assert _json_body(session) == {
            "channel": "C9",
            "canvas_id": "F1",
            "content": "# Plan v2",
        }
        assert result == {"canvas_id": "F1", "sections_changed_count": 2}

    def test_list_views(self):
        view = {
            "view_id": "T1",
            "view_key": "reports/coverage.html",
            "file_id": "F1",
            "label": "Coverage",
            "content_version": 3,
            "date_added": 1717171717,
        }
        session = fake_session([_ok(views=[view])])
        result = _adapter_with(session).execute(
            "slack.list_code_channel_views", {"channel_id": "C9"}, _creds()
        )
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/agents.conversations.listViews"
        assert _json_body(session) == {"channel_id": "C9"}
        assert result == {"views": [view]}

    def test_set_html_view(self):
        session = fake_session(
            [
                _ok(
                    channel_id="C9",
                    view_id="Ct1",
                    file_id="F1",
                    content_version=1,
                    type="html",
                )
            ]
        )
        result = _adapter_with(session).execute(
            "slack.set_code_channel_view",
            {
                "channel_id": "C9",
                "view_key": "reports/coverage.html",
                "content": "<!doctype html><html></html>",
                "name": "Coverage",
                "csp_resource_domains": ["https://cdn.jsdelivr.net"],
                "pr_url": "https://ignored.test/pr/1",
            },
            _creds(),
        )
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/agents.conversations.setView"
        assert _json_body(session) == {
            "channel_id": "C9",
            "type": "html",
            "view_key": "reports/coverage.html",
            "content": "<!doctype html><html></html>",
            "name": "Coverage",
            "csp": {"resource_domains": ["https://cdn.jsdelivr.net"]},
        }
        assert result["view_id"] == "Ct1"
        assert result["content_version"] == 1

    @pytest.mark.parametrize(
        "params",
        [
            {"type": "html", "content": "<html></html>"},
            {"type": "block_kit", "view_key": "k"},
            {"type": "canvas", "view_key": "plan"},
            {"type": "pull_request"},
            {"type": "diff"},
            {"type": "video", "content": "x"},
        ],
    )
    def test_set_view_requires_type_fields(self, params):
        session = fake_session([])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "slack.set_code_channel_view", {"channel_id": "C9", **params}, _creds()
            )
        assert exc.value.code == BAD_REQUEST

    def test_set_canvas_view(self):
        session = fake_session([_ok(view_id="Ct2", canvas_id="F2", type="canvas")])
        _adapter_with(session).execute(
            "slack.set_code_channel_view",
            {
                "channel_id": "C9",
                "type": "canvas",
                "view_key": "plan",
                "canvas_id": "F2",
                "access_level": "comment",
            },
            _creds(),
        )
        assert _json_body(session) == {
            "channel_id": "C9",
            "type": "canvas",
            "view_key": "plan",
            "canvas_id": "F2",
            "access_level": "comment",
        }

    def test_remove_view(self):
        session = fake_session([_ok(channel_id="C9", view_id="T1")])
        result = _adapter_with(session).execute(
            "slack.remove_code_channel_view",
            {"channel_id": "C9", "view_key": "reports/coverage.html"},
            _creds(),
        )
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/agents.conversations.removeView"
        assert _json_body(session) == {
            "channel_id": "C9",
            "view_key": "reports/coverage.html",
        }
        assert result == {"channel_id": "C9", "view_id": "T1"}

    def test_remove_view_needs_one_key(self):
        session = fake_session([])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "slack.remove_code_channel_view",
                {"channel_id": "C9", "view_key": "a", "view_id": "T1"},
                _creds(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_set_commands(self):
        session = fake_session([_ok(channel_id="C9", command_count=2)])
        result = _adapter_with(session).execute(
            "slack.set_code_channel_commands",
            {
                "channel_id": "C9",
                "commands": [
                    {"name": "create-pr", "argument_hint": "[title]", "extra": 1},
                    {"name": "run-tests", "description": "Run the tests"},
                ],
            },
            _creds(),
        )
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/agents.conversations.setCommands"
        assert _json_body(session) == {
            "channel_id": "C9",
            "commands": [
                {"name": "create-pr", "argument_hint": "[title]"},
                {"name": "run-tests", "description": "Run the tests"},
            ],
        }
        assert result == {"channel_id": "C9", "command_count": 2}

    def test_set_commands_rejects_too_many(self):
        session = fake_session([])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "slack.set_code_channel_commands",
                {
                    "channel_id": "C9",
                    "commands": [{"name": f"c{i}"} for i in range(11)],
                },
                _creds(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_set_properties(self):
        session = fake_session(
            [_ok(channel_id="C9", warning="too_many_context_bar_items")]
        )
        items = [{"key": "repo", "label": "acme/billing", "icon": "folder"}]
        result = _adapter_with(session).execute(
            "slack.set_code_channel_properties",
            {"channel_id": "C9", "context_bar_items": items},
            _creds(),
        )
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/agents.conversations.setProperties"
        assert _json_body(session) == {
            "channel_id": "C9",
            "code_channel": {"context_bar_items": items},
        }
        assert result == {"channel_id": "C9", "warning": "too_many_context_bar_items"}

    def test_set_properties_needs_a_property(self):
        session = fake_session([])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "slack.set_code_channel_properties", {"channel_id": "C9"}, _creds()
            )
        assert exc.value.code == BAD_REQUEST


# ---- Work Objects -----------------------------------------------------------


class TestWorkObjects:
    def test_present_details(self):
        metadata = {
            "entity_type": "slack#/entities/file",
            "url": "https://example.test/doc/1",
            "external_ref": {"id": "doc-1"},
            "entity_payload": {"attributes": {"title": {"text": "Q3 plan"}}},
        }
        session = fake_session([_ok()])
        result = _adapter_with(session).execute(
            "slack.present_work_object_details",
            {"trigger_id": "123.456", "metadata": metadata},
            _creds(),
        )
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/entity.presentDetails"
        assert _json_body(session) == {"trigger_id": "123.456", "metadata": metadata}
        assert result == {"ok": True}

    def test_present_details_auth_needs_url(self):
        session = fake_session([])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "slack.present_work_object_details",
                {"trigger_id": "123.456", "user_auth_required": True},
                _creds(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_present_details_error(self):
        session = fake_session([_ok()])
        _adapter_with(session).execute(
            "slack.present_work_object_details",
            {"trigger_id": "123.456", "error": {"status": "not_found"}},
            _creds(),
        )
        assert _json_body(session) == {
            "trigger_id": "123.456",
            "error": {"status": "not_found"},
        }

    @pytest.mark.parametrize(
        "params",
        [{}, {"error": {"status": "broken"}}, {"metadata": "x"}],
    )
    def test_present_details_validation(self, params):
        session = fake_session([])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "slack.present_work_object_details",
                {"trigger_id": "123.456", **params},
                _creds(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_present_comments(self):
        comment = {
            "id": "c-1",
            "sender": {"user_id": "U1"},
            "timestamp": 1741164235,
            "comment": {"value": "Looks good", "format": "markdown"},
        }
        session = fake_session([_ok()])
        _adapter_with(session).execute(
            "slack.present_work_object_comments",
            {
                "trigger_id": "123.456",
                "comments": [comment],
                "cursor": "page-2",
                "can_post_comment": True,
                "user_auth_required": True,
                "user_auth_url": "https://example.test/login",
            },
            _creds(),
        )
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/entity.presentComments"
        assert _json_body(session) == {
            "trigger_id": "123.456",
            "comments": [comment],
            "cursor": "page-2",
            "can_post_comment": True,
            "user_auth_required": True,
            "user_auth_url": "https://example.test/login",
        }

    def test_present_comments_limit(self):
        session = fake_session([])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "slack.present_work_object_comments",
                {"trigger_id": "1", "comments": [{"id": str(i)} for i in range(101)]},
                _creds(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_acknowledge_comment(self):
        session = fake_session([_ok()])
        _adapter_with(session).execute(
            "slack.acknowledge_work_object_comment",
            {"trigger_id": "1", "comment": {"id": "c-2", "comment": {"value": "Hi"}}},
            _creds(),
        )
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/entity.acknowledgeCommentAction"
        assert _json_body(session) == {
            "trigger_id": "1",
            "comment": {"id": "c-2", "comment": {"value": "Hi"}},
        }

    def test_acknowledge_comment_error(self):
        session = fake_session([_ok()])
        _adapter_with(session).execute(
            "slack.acknowledge_work_object_comment",
            {"trigger_id": "1", "error": "comment is locked"},
            _creds(),
        )
        assert _json_body(session) == {"trigger_id": "1", "error": "comment is locked"}

    def test_acknowledge_comment_not_both(self):
        session = fake_session([])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "slack.acknowledge_work_object_comment",
                {"trigger_id": "1", "comment": {"id": "c"}, "error": "x"},
                _creds(),
            )
        assert exc.value.code == BAD_REQUEST


# ---- search -----------------------------------------------------------------


class TestSearch:
    def test_search(self):
        session = fake_session(
            [
                _ok(
                    results={
                        "messages": [
                            {
                                "author_name": "Kim",
                                "author_user_id": "U1",
                                "team_id": "T1",
                                "channel_id": "C1",
                                "message_ts": "1.2",
                                "content": "Gizmo kicks off Monday",
                                "is_author_bot": False,
                                "permalink": "https://x.slack.com/archives/C1/p12",
                                "context_messages": {
                                    "before": [
                                        {
                                            "text": "Agenda?",
                                            "user_id:": "U2",
                                            "ts": "1.1",
                                        }
                                    ],
                                    "after": [],
                                },
                                "unexpected": "dropped",
                            }
                        ],
                        "files": [{"file_id": "F1", "title": "Tracker", "extra": 1}],
                    },
                    response_metadata={"next_cursor": "Q1"},
                )
            ]
        )
        result = _adapter_with(session).execute(
            "slack.search_workspace",
            {
                "query": "What is project gizmo?",
                "action_token": "12345.98765.abcd",
                "content_types": ["messages", "files"],
                "channel_types": ["public_channel"],
                "term_clauses": ["gizmo"],
                "after": 1752512713,
                "limit": 50,
                "sort": "timestamp",
                "include_context_messages": True,
            },
            _creds(),
        )
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/assistant.search.context"
        assert _json_body(session) == {
            "query": "What is project gizmo?",
            "action_token": "12345.98765.abcd",
            "content_types": ["messages", "files"],
            "channel_types": ["public_channel"],
            "term_clauses": ["gizmo"],
            "after": 1752512713,
            "limit": 20,
            "sort": "timestamp",
            "include_context_messages": True,
        }
        message = result["messages"][0]
        assert "unexpected" not in message
        assert message["context_messages"] == {
            "before": [{"ts": "1.1", "user_id": "U2", "text": "Agenda?"}],
            "after": [],
        }
        assert result["files"] == [{"file_id": "F1", "title": "Tracker"}]
        assert result["channels"] == [] and result["users"] == []
        assert result["next_cursor"] == "Q1"

    def test_search_needs_action_token(self):
        session = fake_session([])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "slack.search_workspace", {"query": "gizmo"}, _creds()
            )
        assert exc.value.code == BAD_REQUEST

    @pytest.mark.parametrize(
        "params",
        [
            {"content_types": ["reactions"]},
            {"term_clauses": ["a", "b", "c", "d", "e", "f"]},
            {"sort": "newest"},
        ],
    )
    def test_search_validation(self, params):
        session = fake_session([])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "slack.search_workspace",
                {"query": "gizmo", "action_token": "t", **params},
                _creds(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_search_info(self):
        session = fake_session([_ok(is_ai_search_enabled=True)])
        result = _adapter_with(session).execute("slack.get_search_info", {}, _creds())
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/assistant.search.info"
        assert result == {"is_ai_search_enabled": True}


# ---- utilities --------------------------------------------------------------


class TestUtilities:
    def test_check_contact_discoverable(self):
        session = fake_session([_ok(is_discoverable=True)])
        result = _adapter_with(session).execute(
            "slack.check_contact_discoverable", {"email": "kim@partner.test"}, _creds()
        )
        _, url, _ = _call(session)
        assert url == f"{API_BASE}/users.discoverableContacts.lookup"
        assert _json_body(session) == {"email": "kim@partner.test"}
        assert result == {"is_discoverable": True}

    def test_map_user_ids(self):
        session = fake_session(
            [
                _ok(
                    team_id="T1",
                    enterprise_id="E1",
                    user_id_map={"U1": "W1"},
                    invalid_user_ids=["U9"],
                )
            ]
        )
        result = _adapter_with(session).execute(
            "slack.map_enterprise_user_ids", {"user_ids": ["U1", "U9"]}, _creds()
        )
        _, url, kwargs = _call(session)
        assert url == f"{API_BASE}/migration.exchange"
        assert kwargs["data"] == {"users": "U1,U9", "to_old": "false"}
        assert result == {
            "team_id": "T1",
            "enterprise_id": "E1",
            "user_id_map": {"U1": "W1"},
            "invalid_user_ids": ["U9"],
        }

    def test_map_user_ids_limit(self):
        session = fake_session([])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "slack.map_enterprise_user_ids",
                {"user_ids": [f"U{i}" for i in range(401)]},
                _creds(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_validate_blocks_ok(self):
        blocks = [{"type": "section", "text": {"type": "mrkdwn", "text": "Hi"}}]
        session = fake_session([_ok()])
        result = _adapter_with(session).execute(
            "slack.validate_blocks", {"blocks": blocks}, _creds()
        )
        _, url, kwargs = _call(session)
        assert url == f"{API_BASE}/blocks.validate"
        assert json.loads(kwargs["data"]["blocks"]) == blocks
        assert result == {"valid": True, "errors": []}

    def test_validate_blocks_reports_errors(self):
        error = {
            "code": "failed_constraint",
            "message": "unsupported type: invalid",
            "pointer": "/0/text/type",
            "constraint": {"type": "enum", "expected": ["plain_text", "mrkdwn"]},
        }
        session = fake_session([_err("invalid_blocks", errors=[error])])
        result = _adapter_with(session).execute(
            "slack.validate_blocks",
            {"blocks": [{"type": "section", "text": {"type": "invalid"}}]},
            _creds(),
        )
        assert result == {"valid": False, "errors": [error]}

    @pytest.mark.parametrize(
        "key,value,slack_error",
        [
            ("message", {"blocks": [{"type": "nope"}]}, "invalid_message"),
            ("view", {"type": "modal", "blocks": []}, "invalid_view"),
        ],
    )
    def test_validate_message_and_view_report_errors(self, key, value, slack_error):
        error = {
            "code": "failed_constraint",
            "message": "missing required field: title",
            "pointer": "/title",
            "constraint": {"type": "required"},
        }
        session = fake_session([_err(slack_error, errors=[error])])
        result = _adapter_with(session).execute(
            "slack.validate_blocks", {key: value}, _creds()
        )
        _, _, kwargs = _call(session)
        assert json.loads(kwargs["data"][key]) == value
        assert result == {"valid": False, "errors": [error]}

    @pytest.mark.parametrize(
        "params",
        [{}, {"blocks": [{}], "view": {"type": "modal"}}, {"message": [1]}],
    )
    def test_validate_blocks_needs_one_payload(self, params):
        session = fake_session([])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute("slack.validate_blocks", params, _creds())
        assert exc.value.code == BAD_REQUEST

    def test_validate_blocks_other_errors_raise(self):
        session = fake_session([_err("invalid_arguments")])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "slack.validate_blocks", {"blocks": [{"type": "divider"}]}, _creds()
            )
        assert exc.value.code == BAD_REQUEST


# ---- error mapping ----------------------------------------------------------


class TestErrorMapping:
    @pytest.mark.parametrize(
        "slack_error,code,retryable",
        [
            ("invalid_auth", INVALID_TOKEN, False),
            ("not_authed", INVALID_TOKEN, False),
            ("token_revoked", INVALID_TOKEN, False),
            ("token_expired", INVALID_TOKEN, False),
            ("account_inactive", INVALID_TOKEN, False),
            ("ratelimited", RATE_LIMITED, True),
            ("channel_not_found", NOT_FOUND, False),
            ("message_not_found", NOT_FOUND, False),
            ("internal_error", UPSTREAM_ERROR, True),
            ("fatal_error", UPSTREAM_ERROR, True),
            ("invalid_arguments", BAD_REQUEST, False),
            ("no_item_specified", BAD_REQUEST, False),
        ],
    )
    def test_ok_false(self, slack_error, code, retryable):
        session = fake_session([_err(slack_error)])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "slack.get_channel", {"channel_id": "C1"}, _creds()
            )
        assert exc.value.code == code
        assert exc.value.retryable is retryable
        assert slack_error in exc.value.message

    def test_missing_scope_names_needed_scope(self):
        session = fake_session(
            [_err("missing_scope", needed="groups:read", provided="channels:read")]
        )
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "slack.list_channels", {"types": ["private_channel"]}, _creds()
            )
        assert exc.value.code == BAD_REQUEST
        assert "groups:read" in exc.value.message

    def test_not_in_channel_hint(self):
        session = fake_session([_err("not_in_channel")])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "slack.list_messages", {"channel_id": "C1"}, _creds()
            )
        assert exc.value.code == BAD_REQUEST
        assert "invite the app" in exc.value.message

    def test_http_429_returns_rate_limited_without_waiting(self):
        session = fake_session(
            [FakeResponse(429, text="", headers={"Retry-After": "60"})]
        )
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute("slack.get_me", {}, _creds())
        assert exc.value.code == RATE_LIMITED
        assert exc.value.retryable is True
        assert "retry after 60s" in exc.value.message
        assert session.request.call_count == 1

    @pytest.mark.parametrize(
        "failure",
        [
            FakeResponse(500, text="boom"),
            requests.ReadTimeout("slow"),
            requests.ConnectionError("reset"),
        ],
    )
    def test_send_message_is_not_retried(self, failure):
        if isinstance(failure, Exception):
            session = fake_session([])
            session.request.side_effect = failure
        else:
            session = fake_session([failure])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "slack.send_message", {"channel_id": "C1", "text": "hi"}, _creds()
            )
        assert exc.value.code == UPSTREAM_ERROR
        assert session.request.call_count == 1

    def test_requests_share_the_call_budget(self, monkeypatch):
        ticks = [100.0, 100.0, 104.5, 107.5]
        monkeypatch.setattr(
            "adapter.time.monotonic",
            lambda: ticks.pop(0) if len(ticks) > 1 else ticks[0],
        )
        session = fake_session([_ok(upload_url=_UPLOAD_URL, file_id="F123"), _ok()])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute(
                "slack.upload_file",
                {"channel_id": "C1", "filename": "a.txt", "content": "x"},
                _creds(),
            )
        assert exc.value.code == UPSTREAM_ERROR
        timeouts = [kw["timeout"] for _, kw in session.request.call_args_list]
        assert timeouts == [7.0, 2.5]

    def test_http_401(self):
        session = fake_session([FakeResponse(401, text="unauthorized")])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute("slack.get_me", {}, _creds())
        assert exc.value.code == INVALID_TOKEN

    def test_non_json_response(self):
        session = fake_session([FakeResponse(200, text="<html>oops</html>")])
        with pytest.raises(ExecutionError) as exc:
            _adapter_with(session).execute("slack.get_me", {}, _creds())
        assert exc.value.code == UPSTREAM_ERROR


# ---- verify -----------------------------------------------------------------


class TestVerify:
    def test_verified(self):
        session = fake_session([_ok(team_id="T1", user_id="U1")])
        result = _adapter_with(session).verify(_creds())
        assert session.request.call_count == 1
        _, url, kwargs = _call(session)
        assert url == f"{API_BASE}/auth.test"
        assert kwargs["headers"]["Authorization"] == "Bearer test-token"
        assert result == {
            "verified": True,
            "upstream_error": "",
            "verified_capability_id": "slack.get_me",
            "error_code": "",
        }

    @pytest.mark.parametrize(
        "response,code",
        [
            (_err("invalid_auth"), INVALID_TOKEN),
            (_err("token_revoked"), INVALID_TOKEN),
            (_err("ratelimited"), RATE_LIMITED),
            (_err("internal_error"), UPSTREAM_ERROR),
            (_err("team_access_not_granted"), UPSTREAM_ERROR),
        ],
    )
    def test_not_verified(self, response, code):
        result = _adapter_with(fake_session([response])).verify(_creds())
        assert result["verified"] is False
        assert result["error_code"] == code
        assert result["verified_capability_id"] == "slack.get_me"
        assert result["upstream_error"]

    def test_http_401_has_no_fallback(self):
        session = fake_session([FakeResponse(401, json_body={"ok": False})])
        result = _adapter_with(session).verify(_creds())
        assert result["verified"] is False
        assert result["error_code"] == INVALID_TOKEN
        assert session.request.call_count == 1

    def test_probe_is_declared_read_only(self):
        from capabilities import CAPABILITIES

        cap = next(c for c in CAPABILITIES if c["capability_id"] == "slack.get_me")
        assert not cap.get("destructive")

    def test_network_error(self):
        session = fake_session([])
        session.request.side_effect = requests.ConnectionError("dns failure")
        result = _adapter_with(session).verify(_creds())
        assert result["verified"] is False
        assert result["error_code"] == NETWORK_ERROR

    def test_missing_token(self):
        session = fake_session([])
        result = _adapter_with(session).verify({})
        assert result["verified"] is False
        assert result["error_code"] == INVALID_TOKEN
        assert session.request.call_count == 0
