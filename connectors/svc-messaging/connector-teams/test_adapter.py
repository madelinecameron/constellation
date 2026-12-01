"""Tests for the Microsoft Teams (Graph) adapter."""

import json
import time

import pytest
from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    INVALID_TOKEN,
    OAuth2Client,
    OAuth2Token,
)
from constellation_connector.microsoft_graph import GRAPH_BASE, GraphClient
from constellation_connector.testing import FakeResponse, fake_session, load_fixture

from adapter import TeamsAdapter
from capabilities import CAPABILITIES


_TEAMS_DESTRUCTIVE = {
    "teams.delete_meeting",
    "teams.set_preferred_presence",
    "teams.clear_preferred_presence",
    "teams.set_status_message",
    "teams.create_team",
    "teams.update_team",
    "teams.archive_team",
    "teams.unarchive_team",
    "teams.clone_team",
    "teams.add_team_member",
    "teams.update_team_member",
    "teams.remove_team_member",
    "teams.create_channel",
    "teams.update_channel",
    "teams.delete_channel",
    "teams.archive_channel",
    "teams.unarchive_channel",
    "teams.add_channel_member",
    "teams.update_channel_member",
    "teams.remove_channel_member",
    "teams.reply_to_channel_message",
    "teams.update_channel_message",
    "teams.soft_delete_channel_message",
    "teams.undo_soft_delete_channel_message",
    "teams.set_channel_message_reaction",
    "teams.unset_channel_message_reaction",
    "teams.update_chat",
    "teams.update_chat_message",
    "teams.soft_delete_chat_message",
    "teams.undo_soft_delete_chat_message",
    "teams.set_chat_message_reaction",
    "teams.unset_chat_message_reaction",
    "teams.pin_chat_message",
    "teams.unpin_chat_message",
    "teams.hide_chat",
    "teams.unhide_chat",
    "teams.mark_chat_read",
    "teams.mark_chat_unread",
    "teams.add_chat_member",
    "teams.remove_chat_member",
    "teams.create_or_get_meeting",
    "teams.send_activity_notification",
    "teams.send_team_activity_notification",
    "teams.send_chat_activity_notification",
    "teams.delete_catalog_app",
    "teams.install_team_app",
    "teams.upgrade_team_app",
    "teams.uninstall_team_app",
    "teams.install_chat_app",
    "teams.upgrade_chat_app",
    "teams.uninstall_chat_app",
    "teams.install_user_app",
    "teams.upgrade_user_app",
    "teams.uninstall_user_app",
    "teams.update_app_settings",
    "teams.create_channel_tab",
    "teams.update_channel_tab",
    "teams.delete_channel_tab",
    "teams.create_chat_tab",
    "teams.update_chat_tab",
    "teams.delete_chat_tab",
    "teams.create_tag",
    "teams.update_tag",
    "teams.delete_tag",
    "teams.add_tag_member",
    "teams.remove_tag_member",
    "teams.provision_channel_email",
    "teams.remove_channel_email",
    "teams.unshare_channel",
    "teams.add_team_members",
    "teams.remove_team_members",
    "teams.delete_team",
    "teams.send_activity_notification_to_recipients",
    "teams.configure_schedule",
    "teams.share_schedule",
    "teams.create_scheduling_group",
    "teams.update_scheduling_group",
    "teams.delete_scheduling_group",
    "teams.create_shift",
    "teams.update_shift",
    "teams.delete_shift",
    "teams.create_open_shift",
    "teams.update_open_shift",
    "teams.delete_open_shift",
    "teams.create_time_off",
    "teams.update_time_off",
    "teams.delete_time_off",
    "teams.create_time_off_reason",
    "teams.update_time_off_reason",
    "teams.delete_time_off_reason",
    "teams.create_time_off_request",
    "teams.approve_time_off_request",
    "teams.decline_time_off_request",
    "teams.delete_time_off_request",
    "teams.create_swap_shift_request",
    "teams.approve_swap_shift_request",
    "teams.decline_swap_shift_request",
    "teams.create_offer_shift_request",
    "teams.approve_offer_shift_request",
    "teams.decline_offer_shift_request",
    "teams.create_open_shift_request",
    "teams.approve_open_shift_request",
    "teams.decline_open_shift_request",
    "teams.create_time_card",
    "teams.update_time_card",
    "teams.delete_time_card",
    "teams.clock_in",
    "teams.clock_out",
    "teams.start_break",
    "teams.end_break",
    "teams.confirm_time_card",
    "teams.create_day_note",
    "teams.update_day_note",
    "teams.delete_day_note",
    "teams.update_shift_preferences",
    "teams.create_workforce_integration",
    "teams.update_workforce_integration",
    "teams.delete_workforce_integration",
    "teams.create_webinar",
    "teams.update_webinar",
    "teams.publish_webinar",
    "teams.cancel_webinar",
    "teams.set_webinar_external_id",
    "teams.add_webinar_presenter",
    "teams.update_webinar_presenter",
    "teams.remove_webinar_presenter",
    "teams.add_webinar_registration_question",
    "teams.delete_webinar_registration_question",
    "teams.register_for_webinar",
    "teams.cancel_webinar_registration",
    "teams.create_townhall",
    "teams.update_townhall",
    "teams.publish_townhall",
    "teams.cancel_townhall",
    "teams.set_townhall_external_id",
    "teams.add_townhall_presenter",
    "teams.remove_townhall_presenter",
    "teams.cancel_townhall_registration",
    "teams.set_work_location",
    "teams.set_automatic_work_location",
    "teams.clear_work_location",
    "teams.clear_automatic_work_location",
    "teams.delete_chat",
    "teams.restore_deleted_chat",
    "teams.remove_chat_access_for_user",
    "teams.reply_with_quote",
    "teams.enable_channel_app",
    "teams.disable_channel_app",
    "teams.remove_incoming_channel",
    "teams.delete_targeted_chat_message",
    "teams.delete_targeted_channel_message",
}


class TestSpecAudit:
    def test_spec_mutations_are_not_read(self):
        for cap in CAPABILITIES:
            if cap["capability_id"] in _TEAMS_DESTRUCTIVE:
                assert cap["effect"] != "read", cap["capability_id"]
            if cap.get("destructive"):
                assert cap["effect"] == "destructive", cap["capability_id"]

    def test_x_enum_from_targets_known(self):
        known = {c["capability_id"] for c in CAPABILITIES}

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
            walk(cap["parameter_schema"])

    def test_every_capability_has_a_scope_option(self):
        covered = {
            cap_id
            for opt in CAPABILITIES[0]["scope_options"]
            for cap_id in opt["capabilities"]
        }
        for cap in CAPABILITIES:
            assert cap["capability_id"] in covered, cap["capability_id"]

    def test_every_capability_has_a_handler(self):
        adapter = _adapter_with(fake_session([]))
        for cap in CAPABILITIES:
            try:
                adapter.execute(cap["capability_id"], {}, _credentials())
            except ExecutionError as e:
                assert "unknown capability" not in str(e), cap["capability_id"]
            except Exception:
                pass

    def test_nested_required_keys_are_declared(self):
        def walk(node, where):
            if not isinstance(node, dict):
                return
            props = node.get("properties")
            if isinstance(props, dict):
                for key in node.get("required", []):
                    assert key in props, f"{where}: required {key} not declared"
                for name, child in props.items():
                    assert isinstance(child, dict) and (
                        {"type", "enum", "anyOf", "oneOf"} & set(child)
                    ), f"{where}.{name}: not a property schema"
                    walk(child, f"{where}.{name}")
            if isinstance(node.get("items"), dict):
                walk(node["items"], f"{where}[]")

        for cap in CAPABILITIES:
            walk(cap["parameter_schema"], cap["capability_id"])

    def test_property_schemas_have_no_stray_keys(self):
        allowed = {
            "type",
            "enum",
            "default",
            "description",
            "items",
            "properties",
            "required",
            "minimum",
            "maximum",
            "minItems",
            "maxItems",
            "format",
            "pattern",
            "additionalProperties",
            "minLength",
            "maxLength",
            "x-enum-from",
            "x-enum-value-path",
            "x-enum-label-path",
            "x-scope",
            "anyOf",
            "oneOf",
        }

        def walk(node, where):
            for name, child in (node.get("properties") or {}).items():
                stray = set(child) - allowed
                assert not stray, f"{where}.{name}: unexpected keys {sorted(stray)}"
                walk(child, f"{where}.{name}")
            if isinstance(node.get("items"), dict):
                walk(node["items"], f"{where}[]")

        for cap in CAPABILITIES:
            walk(cap["parameter_schema"], cap["capability_id"])

    def test_message_extras_are_declared(self):
        caps = {c["capability_id"]: c for c in CAPABILITIES}
        for cap_id in (
            "teams.send_channel_message",
            "teams.reply_to_channel_message",
            "teams.send_chat_message",
        ):
            props = caps[cap_id]["parameter_schema"]["properties"]
            assert "mentions" in props, cap_id
            assert "adaptive_card" in props, cap_id

    def test_param_descriptions_follow_conventions(self):
        for cap in CAPABILITIES:
            for name, prop in cap["parameter_schema"].get("properties", {}).items():
                text = prop.get("description", "")
                assert "\u2014" not in text and "\u2013" not in text, name
                assert len(text) <= 100, f"{cap['capability_id']}.{name}"


def _build_graph(session) -> GraphClient:
    token = OAuth2Token(access_token="tkn", expires_at=time.time() + 3600)
    oauth = OAuth2Client(token=token)
    http = HTTPClient(
        base_url=GRAPH_BASE, session=session, backoff_base=0, backoff_max=0
    )
    return GraphClient(oauth=oauth, http=http)


def _adapter_with(session) -> TeamsAdapter:
    adapter = TeamsAdapter(client_id="cid", client_secret="csec")
    adapter._graph_client_factory = lambda **_kw: _build_graph(session)
    return adapter


def _credentials() -> dict:
    return {"access_token": "tkn", "token_type": "Bearer", "expires_in": 3600}


class TestVerify:
    def test_verify_probes_me_once(self):
        session = fake_session([FakeResponse(200, json_body={"id": "u1"})])
        result = _adapter_with(session).verify(_credentials())
        assert result["verified"] is True
        assert result["verified_capability_id"] == "teams.get_me"
        assert session.request.call_count == 1
        assert session.request.call_args.args[:2] == ("GET", f"{GRAPH_BASE}/me")

    def test_verify_401_no_fallback(self):
        session = fake_session(
            [FakeResponse(401, json_body={"error": {"message": "invalid"}})]
        )
        result = _adapter_with(session).verify(_credentials())
        assert result["verified"] is False
        assert result["error_code"] == INVALID_TOKEN
        assert session.request.call_count == 1

    def test_probe_is_read_only(self):
        cap = next(c for c in CAPABILITIES if c["capability_id"] == "teams.get_me")
        assert not cap.get("destructive")


# ---- list_teams -------------------------------------------------------------


class TestListTeams:
    def test_returns_teams(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "value": [
                            {
                                "id": "t1",
                                "displayName": "Engineering",
                                "description": "Eng team",
                                "isArchived": False,
                                "visibility": "private",
                                "webUrl": "https://teams.example.com/t1",
                            }
                        ]
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("teams.list_teams", {}, _credentials())
        assert result["teams"][0]["display_name"] == "Engineering"
        url = session.request.call_args.args[1]
        assert "/me/joinedTeams" in url


# ---- list_channels ----------------------------------------------------------


class TestListChannels:
    def test_returns_channels(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "value": [
                            {
                                "id": "c1",
                                "displayName": "general",
                                "description": "",
                                "membershipType": "standard",
                                "webUrl": "https://teams.example.com/c1",
                                "email": "general@team.example.com",
                            }
                        ]
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.list_channels", {"team_id": "t1"}, _credentials()
        )
        assert result["channels"][0]["display_name"] == "general"
        url = session.request.call_args.args[1]
        assert "/teams/t1/channels" in url

    def test_missing_team_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("teams.list_channels", {}, _credentials())
        assert exc.value.code == BAD_REQUEST


# ---- list_channel_messages --------------------------------------------------


class TestListChannelMessages:
    def test_returns_messages(self):
        body = load_fixture(__file__, "list_channel_messages.json")
        session = fake_session([FakeResponse(200, json_body=body)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.list_channel_messages",
            {"team_id": "t1", "channel_id": "c1"},
            _credentials(),
        )
        assert len(result["messages"]) == 2
        assert result["messages"][0]["from"]["display_name"] == "Alice"
        assert result["messages"][1]["reply_to_id"] == "1696000000000"
        url = session.request.call_args.args[1]
        assert "/teams/t1/channels/c1/messages" in url

    def test_top_clamped_to_50(self):
        session = fake_session([FakeResponse(200, json_body={"value": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "teams.list_channel_messages",
            {"team_id": "t1", "channel_id": "c1", "top": 9999},
            _credentials(),
        )
        assert session.request.call_args.kwargs["params"]["$top"] == "50"


# ---- send_channel_message ---------------------------------------------------


class TestSendChannelMessage:
    def test_minimal(self):
        session = fake_session(
            [
                FakeResponse(
                    201,
                    json_body={
                        "id": "newid",
                        "body": {"contentType": "text", "content": "hi"},
                        "from": {"user": {"id": "u1", "displayName": "Me"}},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.send_channel_message",
            {"team_id": "t1", "channel_id": "c1", "body": "hi"},
            _credentials(),
        )
        assert result["message"]["id"] == "newid"
        body = session.request.call_args.kwargs["json"]
        assert body["body"] == {"contentType": "text", "content": "hi"}

    def test_subject_and_importance(self):
        session = fake_session(
            [
                FakeResponse(
                    201,
                    json_body={
                        "id": "newid",
                        "subject": "FYI",
                        "body": {"contentType": "html", "content": "<b>x</b>"},
                        "importance": "high",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "teams.send_channel_message",
            {
                "team_id": "t1",
                "channel_id": "c1",
                "body": "<b>x</b>",
                "body_type": "html",
                "subject": "FYI",
                "importance": "high",
            },
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body["subject"] == "FYI"
        assert body["importance"] == "high"
        assert body["body"]["contentType"] == "html"

    def test_bad_body_type(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "teams.send_channel_message",
                {
                    "team_id": "t1",
                    "channel_id": "c1",
                    "body": "x",
                    "body_type": "markdown",
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


# ---- list_chats / list_chat_messages ---------------------------------------


class TestChats:
    def test_list_chats(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "value": [
                            {
                                "id": "ch1",
                                "topic": None,
                                "chatType": "oneOnOne",
                                "lastUpdatedDateTime": "2026-04-23T14:00:00Z",
                                "webUrl": "https://teams.example.com/ch1",
                            }
                        ]
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("teams.list_chats", {}, _credentials())
        assert result["chats"][0]["chat_type"] == "oneOnOne"

    def test_list_chat_messages(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "value": [
                            {
                                "id": "m1",
                                "body": {"contentType": "text", "content": "hi"},
                                "from": {"user": {"id": "u1", "displayName": "Alice"}},
                                "messageType": "message",
                            }
                        ]
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.list_chat_messages", {"chat_id": "ch1"}, _credentials()
        )
        assert result["messages"][0]["body"]["content"] == "hi"


# ---- send_chat_message ------------------------------------------------------


class TestSendChatMessage:
    def test_send(self):
        session = fake_session(
            [
                FakeResponse(
                    201,
                    json_body={
                        "id": "m1",
                        "body": {"contentType": "text", "content": "yo"},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.send_chat_message",
            {"chat_id": "ch1", "body": "yo"},
            _credentials(),
        )
        assert result["message"]["id"] == "m1"


# ---- create_chat ------------------------------------------------------------


class TestCreateChat:
    def test_one_on_one(self):
        session = fake_session(
            [
                FakeResponse(
                    201,
                    json_body={
                        "id": "ch1",
                        "topic": None,
                        "chatType": "oneOnOne",
                        "webUrl": "https://teams.example.com/ch1",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.create_chat",
            {"members": ["user-id-bob"]},
            _credentials(),
        )
        assert result["chat"]["chat_type"] == "oneOnOne"
        body = session.request.call_args.kwargs["json"]
        assert body["chatType"] == "oneOnOne"
        assert body["members"][0]["user@odata.bind"].endswith("users('user-id-bob')")

    def test_group(self):
        session = fake_session(
            [
                FakeResponse(
                    201,
                    json_body={
                        "id": "ch2",
                        "topic": "Project X",
                        "chatType": "group",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "teams.create_chat",
            {
                "members": ["alice@example.com", "bob@example.com"],
                "topic": "Project X",
            },
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body["chatType"] == "group"
        assert body["topic"] == "Project X"
        assert len(body["members"]) == 2

    def test_no_members(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("teams.create_chat", {"members": []}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_member_id_is_escaped_in_bind(self):
        session = fake_session([FakeResponse(201, json_body={"id": "ch1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "teams.create_chat",
            {"members": ["u1')/../../groups('g1"]},
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body["members"][0]["user@odata.bind"] == (
            f"{GRAPH_BASE}/users('u1''%29%2F..%2F..%2Fgroups%28''g1')"
        )

    def test_bad_chat_type(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "teams.create_chat",
                {"members": ["a"], "chat_type": "channel"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


# ---- Meetings ---------------------------------------------------------------


_MEETING_SAMPLE = {
    "id": "MSPNAEYAHQHALMEEPwEAAA",
    "creationDateTime": "2026-04-23T10:00:00Z",
    "subject": "Sync",
    "startDateTime": "2026-04-24T15:00:00Z",
    "endDateTime": "2026-04-24T15:30:00Z",
    "joinUrl": "https://teams.microsoft.com/l/meetup-join/19%3a...",
    "videoTeleconferenceId": "1234567",
    "externalId": "ext-1",
    "allowedPresenters": "everyone",
    "allowMeetingChat": "enabled",
    "isEntryExitAnnounced": False,
    "audioConferencing": {"tollNumber": "+1-555-0123"},
}


class TestCreateMeeting:
    def test_minimal(self):
        session = fake_session([FakeResponse(201, json_body=_MEETING_SAMPLE)])
        adapter = _adapter_with(session)
        result = adapter.execute("teams.create_meeting", {}, _credentials())
        assert result["meeting"]["id"] == "MSPNAEYAHQHALMEEPwEAAA"
        assert result["meeting"]["join_url"].startswith("https://teams.microsoft.com")
        url = session.request.call_args.args[1]
        assert url.endswith("/me/onlineMeetings")

    def test_full_payload(self):
        session = fake_session([FakeResponse(201, json_body=_MEETING_SAMPLE)])
        adapter = _adapter_with(session)
        adapter.execute(
            "teams.create_meeting",
            {
                "subject": "Sync",
                "start_datetime": "2026-04-24T15:00:00Z",
                "end_datetime": "2026-04-24T15:30:00Z",
                "external_id": "ext-1",
                "allowed_presenters": "organization",
                "allow_meeting_chat": "limited",
                "is_entry_exit_announced": True,
                "record_automatically": False,
                "lobby_bypass_settings": {"scope": "organization"},
                "participants": {
                    "organizer": "alice@example.com",
                    "attendees": [
                        "bob@example.com",
                        {"upn": "carol@example.com", "role": "attendee"},
                    ],
                },
            },
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body["subject"] == "Sync"
        assert body["startDateTime"] == "2026-04-24T15:00:00Z"
        assert body["allowedPresenters"] == "organization"
        assert body["allowMeetingChat"] == "limited"
        assert body["isEntryExitAnnounced"] is True
        assert body["lobbyBypassSettings"] == {"scope": "organization"}
        # Friendly participants get expanded into Graph's MeetingParticipants shape.
        assert body["participants"]["organizer"]["upn"] == "alice@example.com"
        assert body["participants"]["attendees"][0]["upn"] == "bob@example.com"
        assert body["participants"]["attendees"][1]["upn"] == "carol@example.com"
        assert body["participants"]["attendees"][1]["role"] == "attendee"

    def test_participants_invalid_type(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "teams.create_meeting",
                {"participants": ["just a list"]},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


class TestGetMeeting:
    def test_get(self):
        session = fake_session([FakeResponse(200, json_body=_MEETING_SAMPLE)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.get_meeting", {"meeting_id": "MID"}, _credentials()
        )
        assert result["meeting"]["external_id"] == "ext-1"
        url = session.request.call_args.args[1]
        assert url.endswith("/me/onlineMeetings/MID")

    def test_missing_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("teams.get_meeting", {}, _credentials())
        assert exc.value.code == BAD_REQUEST


class TestUpdateMeeting:
    def test_partial_patch(self):
        updated = {**_MEETING_SAMPLE, "subject": "Renamed"}
        session = fake_session([FakeResponse(200, json_body=updated)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.update_meeting",
            {"meeting_id": "MID", "subject": "Renamed"},
            _credentials(),
        )
        assert result["meeting"]["subject"] == "Renamed"
        body = session.request.call_args.kwargs["json"]
        assert body == {"subject": "Renamed"}

    def test_no_fields(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "teams.update_meeting",
                {"meeting_id": "MID"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


class TestDeleteMeeting:
    def test_delete(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.delete_meeting", {"meeting_id": "MID"}, _credentials()
        )
        assert result == {"deleted": True, "meeting_id": "MID"}


class TestAttendance:
    def test_list(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "value": [
                            {
                                "id": "report-1",
                                "totalParticipantCount": 7,
                                "meetingStartDateTime": "2026-04-23T15:00:00Z",
                                "meetingEndDateTime": "2026-04-23T15:30:00Z",
                            }
                        ]
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.list_attendance_reports",
            {"meeting_id": "MID"},
            _credentials(),
        )
        assert result["reports"][0]["total_participant_count"] == 7
        url = session.request.call_args.args[1]
        assert "/me/onlineMeetings/MID/attendanceReports" in url

    def test_get_with_records(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "report-1",
                        "totalParticipantCount": 2,
                        "meetingStartDateTime": "2026-04-23T15:00:00Z",
                        "meetingEndDateTime": "2026-04-23T15:30:00Z",
                        "attendanceRecords": [
                            {
                                "id": "rec-1",
                                "identity": {
                                    "displayName": "Alice",
                                    "upn": "alice@example.com",
                                },
                                "totalAttendanceInSeconds": 1800,
                                "role": "Organizer",
                                "attendanceIntervals": [
                                    {
                                        "joinDateTime": "2026-04-23T15:00:00Z",
                                        "leaveDateTime": "2026-04-23T15:30:00Z",
                                        "durationInSeconds": 1800,
                                    }
                                ],
                            }
                        ],
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.get_attendance_report",
            {"meeting_id": "MID", "report_id": "report-1"},
            _credentials(),
        )
        records = result["report"]["attendance_records"]
        assert records[0]["display_name"] == "Alice"
        assert records[0]["email"] == "alice@example.com"
        assert records[0]["total_attendance_in_seconds"] == 1800
        params = session.request.call_args.kwargs["params"]
        assert params["$expand"] == "attendanceRecords"

    def test_get_with_string_email_address(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "report-1",
                        "attendanceRecords": [
                            {"id": "rec-2", "emailAddress": "bob@example.com"}
                        ],
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.get_attendance_report",
            {"meeting_id": "MID", "report_id": "report-1"},
            _credentials(),
        )
        assert result["report"]["attendance_records"][0]["email"] == "bob@example.com"

    def test_get_requires_both_ids(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "teams.get_attendance_report",
                {"meeting_id": "MID"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


# ---- Members ---------------------------------------------------------------


class TestListTeamMembers:
    def test_returns_members(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "value": [
                            {
                                "id": "m1",
                                "userId": "u1",
                                "displayName": "Alice",
                                "email": "alice@example.com",
                                "roles": ["owner"],
                                "tenantId": "tnt-1",
                            }
                        ]
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.list_team_members",
            {"team_id": "t1"},
            _credentials(),
        )
        assert result["members"][0]["display_name"] == "Alice"
        assert result["members"][0]["roles"] == ["owner"]
        url = session.request.call_args.args[1]
        assert "/teams/t1/members" in url

    def test_missing_team_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("teams.list_team_members", {}, _credentials())
        assert exc.value.code == BAD_REQUEST


class TestListChatMembers:
    def test_returns_members(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "value": [
                            {
                                "id": "cm1",
                                "userId": "u2",
                                "displayName": "Bob",
                                "email": "bob@example.com",
                                "roles": ["guest"],
                            }
                        ],
                        "@odata.nextLink": "https://graph.microsoft.com/v1.0/chats/c1/members?$skiptoken=X",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.list_chat_members",
            {"chat_id": "c1"},
            _credentials(),
        )
        assert result["members"][0]["display_name"] == "Bob"
        assert "skiptoken" in result["next_link"]
        url = session.request.call_args.args[1]
        assert "/chats/c1/members" in url

    def test_missing_chat_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("teams.list_chat_members", {}, _credentials())
        assert exc.value.code == BAD_REQUEST


# ---- Path safety -------------------------------------------------------------


class TestPathSegments:
    def test_ids_are_percent_encoded(self):
        session = fake_session([FakeResponse(200, json_body={"value": []})])
        adapter = _adapter_with(session)
        adapter.execute("teams.list_channels", {"team_id": "a/../b?x"}, _credentials())
        url = session.request.call_args.args[1]
        assert url == f"{GRAPH_BASE}/teams/a%2F..%2Fb%3Fx/channels"

    def test_thread_ids_keep_colon_and_at(self):
        session = fake_session([FakeResponse(200, json_body={"value": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "teams.list_chat_messages",
            {"chat_id": "19:abc@thread.v2"},
            _credentials(),
        )
        url = session.request.call_args.args[1]
        assert url.endswith("/me/chats/19:abc@thread.v2/messages")

    def test_dot_segment_rejected(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("teams.list_channels", {"team_id": ".."}, _credentials())
        assert exc.value.code == BAD_REQUEST


# ---- User and presence -------------------------------------------------------


class TestUserAndPresence:
    def test_get_me(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "u1",
                        "displayName": "Alice",
                        "mail": "alice@example.com",
                        "userPrincipalName": "alice@example.com",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("teams.get_me", {}, _credentials())
        assert result["user"]["display_name"] == "Alice"
        call = session.request.call_args
        assert call.args[0] == "GET"
        assert call.args[1].endswith("/me")
        assert "userPrincipalName" in call.kwargs["params"]["$select"]

    def test_get_my_presence(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "u1",
                        "availability": "Busy",
                        "activity": "InACall",
                        "statusMessage": {
                            "message": {"content": "Heads down"},
                            "expiryDateTime": {"dateTime": "2026-11-01T17:00:00"},
                        },
                        "outOfOfficeSettings": {"isOutOfOffice": False},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("teams.get_my_presence", {}, _credentials())
        assert result["presence"]["availability"] == "Busy"
        assert result["presence"]["status_message"] == "Heads down"
        assert result["presence"]["out_of_office"] is False
        assert session.request.call_args.args[1].endswith("/me/presence")

    def test_get_user_presence(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "u2", "availability": "Away"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.get_user_presence", {"user_id": "u2"}, _credentials()
        )
        assert result["presence"]["availability"] == "Away"
        assert session.request.call_args.args[1].endswith("/users/u2/presence")

    def test_get_presences(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "value": [
                            {"id": "u1", "availability": "Available"},
                            {"id": "u2", "availability": "Offline"},
                        ]
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.get_presences", {"user_ids": ["u1", "u2"]}, _credentials()
        )
        assert [p["availability"] for p in result["presences"]] == [
            "Available",
            "Offline",
        ]
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.args[1].endswith("/communications/getPresencesByUserId")
        assert call.kwargs["json"] == {"ids": ["u1", "u2"]}

    def test_get_presences_requires_ids(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("teams.get_presences", {"user_ids": []}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_set_preferred_presence_maps_offline_activity(self):
        session = fake_session([FakeResponse(200, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.set_preferred_presence",
            {"availability": "Offline", "expiration_duration": "PT2H"},
            _credentials(),
        )
        assert result == {"updated": True, "availability": "Offline"}
        call = session.request.call_args
        assert call.args[1].endswith("/me/presence/setUserPreferredPresence")
        assert call.kwargs["json"] == {
            "availability": "Offline",
            "activity": "OffWork",
            "expirationDuration": "PT2H",
        }

    def test_set_preferred_presence_rejects_unknown(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "teams.set_preferred_presence",
                {"availability": "Sleeping"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_clear_preferred_presence(self):
        session = fake_session([FakeResponse(200, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute("teams.clear_preferred_presence", {}, _credentials())
        assert result == {"cleared": True}
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.args[1].endswith("/me/presence/clearUserPreferredPresence")

    def test_set_status_message(self):
        session = fake_session([FakeResponse(200, text="")])
        adapter = _adapter_with(session)
        adapter.execute(
            "teams.set_status_message",
            {"message": "Out at lunch", "expires_at": "2026-11-01T13:00:00"},
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[1].endswith("/me/presence/setStatusMessage")
        status = call.kwargs["json"]["statusMessage"]
        assert status["message"] == {"content": "Out at lunch", "contentType": "text"}
        assert status["expiryDateTime"] == {
            "dateTime": "2026-11-01T13:00:00",
            "timeZone": "UTC",
        }


# ---- Team management ---------------------------------------------------------


class TestTeamManagement:
    def test_get_team(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "t1",
                        "displayName": "Engineering",
                        "isArchived": False,
                        "memberSettings": {"allowCreateUpdateChannels": True},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("teams.get_team", {"team_id": "t1"}, _credentials())
        assert result["team"]["display_name"] == "Engineering"
        assert result["team"]["member_settings"] == {"allowCreateUpdateChannels": True}
        assert session.request.call_args.args[1] == f"{GRAPH_BASE}/teams/t1"

    def test_list_all_teams(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "value": [{"id": "t1", "displayName": "Eng"}],
                        "@odata.nextLink": "https://graph.microsoft.com/v1.0/teams?$skiptoken=Y",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.list_all_teams",
            {"top": 500, "filter": "startswith(displayName, 'E')"},
            _credentials(),
        )
        assert result["teams"][0]["id"] == "t1"
        assert "skiptoken" in result["next_link"]
        call = session.request.call_args
        assert call.args[1] == f"{GRAPH_BASE}/teams"
        assert call.kwargs["params"] == {
            "$top": "100",
            "$filter": "startswith(displayName, 'E')",
        }

    def test_list_associated_teams(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "value": [
                            {"id": "t9", "displayName": "Partner", "tenantId": "x"}
                        ]
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("teams.list_associated_teams", {}, _credentials())
        assert result["teams"] == [
            {"id": "t9", "display_name": "Partner", "tenant_id": "x"}
        ]
        assert session.request.call_args.args[1].endswith(
            "/me/teamwork/associatedTeams"
        )

    def test_create_team_returns_operation(self):
        session = fake_session(
            [
                FakeResponse(
                    202,
                    text="",
                    headers={
                        "Location": "/teams('t-new')/operations('op-1')",
                        "Content-Location": "/teams('t-new')",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.create_team",
            {
                "display_name": "Launch",
                "description": "Launch crew",
                "visibility": "private",
                "first_channel_name": "Kickoff",
            },
            _credentials(),
        )
        assert result == {
            "accepted": True,
            "team_id": "t-new",
            "operation_id": "op-1",
            "operation_location": "/teams('t-new')/operations('op-1')",
        }
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.args[1] == f"{GRAPH_BASE}/teams"
        body = call.kwargs["json"]
        assert body["template@odata.bind"].endswith("teamsTemplates('standard')")
        assert body["displayName"] == "Launch"
        assert body["visibility"] == "private"
        assert body["firstChannelName"] == "Kickoff"
        assert call.kwargs["headers"]["Authorization"] == "Bearer tkn"

    def test_create_team_rejects_bad_template(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "teams.create_team",
                {"display_name": "X", "template": "x')/evil"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_update_team(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.update_team",
            {"team_id": "t1", "fun_settings": {"allowGiphy": False}},
            _credentials(),
        )
        assert result == {"updated": True, "team_id": "t1"}
        call = session.request.call_args
        assert call.args[0] == "PATCH"
        assert call.kwargs["json"] == {"funSettings": {"allowGiphy": False}}

    def test_update_team_needs_fields(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("teams.update_team", {"team_id": "t1"}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_archive_team(self):
        session = fake_session(
            [
                FakeResponse(
                    202, text="", headers={"Location": "/teams/t1/operations/op-2"}
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.archive_team",
            {"team_id": "t1", "set_site_read_only": True},
            _credentials(),
        )
        assert result["operation_id"] == "op-2"
        assert result["team_id"] == "t1"
        call = session.request.call_args
        assert call.args[1].endswith("/teams/t1/archive")
        assert call.kwargs["json"] == {"shouldSetSpoSiteReadOnlyForMembers": True}

    def test_unarchive_team(self):
        session = fake_session(
            [
                FakeResponse(
                    202, text="", headers={"Location": "/teams/t1/operations/op-3"}
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.unarchive_team", {"team_id": "t1"}, _credentials()
        )
        assert result["operation_id"] == "op-3"
        assert session.request.call_args.args[1].endswith("/teams/t1/unarchive")

    def test_clone_team(self):
        session = fake_session(
            [
                FakeResponse(
                    202,
                    text="",
                    headers={"Location": "/teams('t2')/operations('op-4')"},
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.clone_team",
            {
                "team_id": "t1",
                "display_name": "Copy",
                "mail_nickname": "copy",
                "parts_to_clone": ["apps", "channels"],
            },
            _credentials(),
        )
        assert result["team_id"] == "t2"
        call = session.request.call_args
        assert call.args[1].endswith("/teams/t1/clone")
        assert call.kwargs["json"] == {
            "displayName": "Copy",
            "mailNickname": "copy",
            "partsToClone": "apps,channels",
        }

    def test_clone_team_rejects_unknown_part(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "teams.clone_team",
                {
                    "team_id": "t1",
                    "display_name": "Copy",
                    "mail_nickname": "copy",
                    "parts_to_clone": ["files"],
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_get_team_operation(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "op-1",
                        "operationType": "createTeam",
                        "status": "succeeded",
                        "targetResourceId": "t-new",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.get_team_operation",
            {"team_id": "t-new", "operation_id": "op-1"},
            _credentials(),
        )
        assert result["operation"]["status"] == "succeeded"
        assert result["operation"]["target_resource_id"] == "t-new"
        assert session.request.call_args.args[1].endswith(
            "/teams/t-new/operations/op-1"
        )


class TestTeamMemberWrites:
    def test_get_team_member(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "m1", "displayName": "Alice"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.get_team_member",
            {"team_id": "t1", "membership_id": "m1"},
            _credentials(),
        )
        assert result["member"]["display_name"] == "Alice"
        assert session.request.call_args.args[1].endswith("/teams/t1/members/m1")

    def test_add_team_member_as_owner(self):
        session = fake_session(
            [
                FakeResponse(
                    201,
                    json_body={"id": "m2", "userId": "u2", "roles": ["owner"]},
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.add_team_member",
            {"team_id": "t1", "user_id": "o'neil@example.com", "role": "owner"},
            _credentials(),
        )
        assert result["member"]["roles"] == ["owner"]
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.args[1].endswith("/teams/t1/members")
        assert call.kwargs["json"] == {
            "@odata.type": "#microsoft.graph.aadUserConversationMember",
            "roles": ["owner"],
            "user@odata.bind": f"{GRAPH_BASE}/users('o''neil@example.com')",
        }

    def test_update_team_member_role(self):
        session = fake_session([FakeResponse(200, json_body={"id": "m2", "roles": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "teams.update_team_member",
            {"team_id": "t1", "membership_id": "m2", "role": "member"},
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[0] == "PATCH"
        assert call.args[1].endswith("/teams/t1/members/m2")
        assert call.kwargs["json"]["roles"] == []

    def test_update_team_member_rejects_bad_role(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "teams.update_team_member",
                {"team_id": "t1", "membership_id": "m2", "role": "admin"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_remove_team_member(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.remove_team_member",
            {"team_id": "t1", "membership_id": "m2"},
            _credentials(),
        )
        assert result == {"removed": True, "membership_id": "m2"}
        assert session.request.call_args.args[0] == "DELETE"


# ---- Channels ----------------------------------------------------------------


_CH = {"team_id": "t1", "channel_id": "19:c1@thread.tacv2"}
_CH_PATH = "/teams/t1/channels/19:c1@thread.tacv2"


class TestChannels:
    def test_get_channel(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "19:c1@thread.tacv2",
                        "displayName": "general",
                        "membershipType": "standard",
                        "isArchived": False,
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("teams.get_channel", dict(_CH), _credentials())
        assert result["channel"]["display_name"] == "general"
        assert result["channel"]["is_archived"] is False
        assert session.request.call_args.args[1] == f"{GRAPH_BASE}{_CH_PATH}"

    def test_get_primary_channel(self):
        session = fake_session([FakeResponse(200, json_body={"id": "c0"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.get_primary_channel", {"team_id": "t1"}, _credentials()
        )
        assert result["channel"]["id"] == "c0"
        assert session.request.call_args.args[1].endswith("/teams/t1/primaryChannel")

    def test_list_all_channels_with_filter(self):
        session = fake_session(
            [FakeResponse(200, json_body={"value": [{"id": "c1"}, {"id": "c2"}]})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.list_all_channels",
            {"team_id": "t1", "filter": "membershipType eq 'shared'"},
            _credentials(),
        )
        assert [c["id"] for c in result["channels"]] == ["c1", "c2"]
        call = session.request.call_args
        assert call.args[1].endswith("/teams/t1/allChannels")
        assert call.kwargs["params"] == {"$filter": "membershipType eq 'shared'"}

    def test_list_incoming_channels(self):
        session = fake_session([FakeResponse(200, json_body={"value": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "teams.list_incoming_channels", {"team_id": "t1"}, _credentials()
        )
        call = session.request.call_args
        assert call.args[1].endswith("/teams/t1/incomingChannels")
        assert call.kwargs["params"] is None

    def test_create_private_channel_with_owner(self):
        session = fake_session(
            [
                FakeResponse(
                    201,
                    json_body={
                        "id": "c9",
                        "displayName": "Secret",
                        "membershipType": "private",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.create_channel",
            {
                "team_id": "t1",
                "display_name": "Secret",
                "membership_type": "private",
                "owner_user_id": "u1",
            },
            _credentials(),
        )
        assert result["channel"]["membership_type"] == "private"
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.args[1].endswith("/teams/t1/channels")
        body = call.kwargs["json"]
        assert body["displayName"] == "Secret"
        assert body["membershipType"] == "private"
        assert body["members"][0]["roles"] == ["owner"]
        assert body["members"][0]["user@odata.bind"].endswith("users('u1')")

    def test_create_channel_rejects_bad_type(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "teams.create_channel",
                {"team_id": "t1", "display_name": "X", "membership_type": "secret"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_update_channel(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.update_channel", {**_CH, "display_name": "renamed"}, _credentials()
        )
        assert result["updated"] is True
        call = session.request.call_args
        assert call.args[0] == "PATCH"
        assert call.args[1].endswith(_CH_PATH)
        assert call.kwargs["json"] == {"displayName": "renamed"}

    def test_update_channel_needs_fields(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("teams.update_channel", dict(_CH), _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_delete_channel(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute("teams.delete_channel", dict(_CH), _credentials())
        assert result == {"deleted": True, "channel_id": "19:c1@thread.tacv2"}
        assert session.request.call_args.args[0] == "DELETE"

    def test_archive_and_unarchive_channel(self):
        session = fake_session(
            [
                FakeResponse(
                    202, text="", headers={"Location": "/teams/t1/operations/a1"}
                ),
                FakeResponse(
                    202, text="", headers={"Location": "/teams/t1/operations/a2"}
                ),
            ]
        )
        adapter = _adapter_with(session)
        archived = adapter.execute(
            "teams.archive_channel",
            {**_CH, "set_site_read_only": False},
            _credentials(),
        )
        restored = adapter.execute("teams.unarchive_channel", dict(_CH), _credentials())
        assert archived["operation_id"] == "a1"
        assert restored["operation_id"] == "a2"
        first, second = session.request.call_args_list
        assert first.args[1].endswith(f"{_CH_PATH}/archive")
        assert first.kwargs["json"] == {"shouldSetSpoSiteReadOnlyForMembers": False}
        assert second.args[1].endswith(f"{_CH_PATH}/unarchive")

    def test_get_channel_files_folder(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "item1",
                        "name": "General",
                        "webUrl": "https://contoso.sharepoint.com/General",
                        "parentReference": {
                            "driveId": "d1",
                            "driveType": "documentLibrary",
                        },
                        "folder": {"childCount": 3},
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.get_channel_files_folder", dict(_CH), _credentials()
        )
        assert result["folder"]["drive_id"] == "d1"
        assert result["folder"]["child_count"] == 3
        assert session.request.call_args.args[1].endswith(f"{_CH_PATH}/filesFolder")


class TestChannelMembers:
    def test_list(self):
        session = fake_session(
            [
                FakeResponse(
                    200, json_body={"value": [{"id": "cm1", "displayName": "Ann"}]}
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.list_channel_members", dict(_CH), _credentials()
        )
        assert result["members"][0]["display_name"] == "Ann"
        call = session.request.call_args
        assert call.args[1].endswith(f"{_CH_PATH}/members")
        assert call.kwargs["params"]["$top"] == "50"

    def test_get(self):
        session = fake_session([FakeResponse(200, json_body={"id": "cm1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "teams.get_channel_member", {**_CH, "membership_id": "cm1"}, _credentials()
        )
        assert session.request.call_args.args[1].endswith(f"{_CH_PATH}/members/cm1")

    def test_add_external_member(self):
        session = fake_session([FakeResponse(201, json_body={"id": "cm2"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "teams.add_channel_member",
            {**_CH, "user_id": "u9", "tenant_id": "other-tenant"},
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body["roles"] == []
        assert body["tenantId"] == "other-tenant"
        assert body["user@odata.bind"].endswith("users('u9')")

    def test_update_role(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "cm2", "roles": ["owner"]})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.update_channel_member",
            {**_CH, "membership_id": "cm2", "role": "owner"},
            _credentials(),
        )
        assert result["member"]["roles"] == ["owner"]
        assert session.request.call_args.args[0] == "PATCH"

    def test_remove(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.remove_channel_member",
            {**_CH, "membership_id": "cm2"},
            _credentials(),
        )
        assert result == {"removed": True, "membership_id": "cm2"}
        call = session.request.call_args
        assert call.args[0] == "DELETE"
        assert call.args[1].endswith(f"{_CH_PATH}/members/cm2")


# ---- Channel messages ----------------------------------------------------------


_MSG = {**_CH, "message_id": "1700"}
_MSG_PATH = f"{_CH_PATH}/messages/1700"


class TestChannelMessageActions:
    def test_get_message_shapes_reactions(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "1700",
                        "body": {"contentType": "text", "content": "ship it"},
                        "reactions": [
                            {
                                "reactionType": "like",
                                "user": {"user": {"id": "u2"}},
                                "createdDateTime": "2026-10-01T00:00:00Z",
                            }
                        ],
                        "mentions": [
                            {
                                "id": 0,
                                "mentionText": "Bob",
                                "mentioned": {"user": {"id": "u3"}},
                            }
                        ],
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.get_channel_message", dict(_MSG), _credentials()
        )
        msg = result["message"]
        assert msg["reactions"][0] == {
            "reaction_type": "like",
            "display_name": None,
            "user_id": "u2",
            "created_at": "2026-10-01T00:00:00Z",
        }
        assert msg["mentions"][0]["user_id"] == "u3"
        assert session.request.call_args.args[1].endswith(_MSG_PATH)

    def test_list_replies(self):
        session = fake_session(
            [
                FakeResponse(
                    200, json_body={"value": [{"id": "1701", "replyToId": "1700"}]}
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.list_message_replies", {**_MSG, "top": 5}, _credentials()
        )
        assert result["messages"][0]["reply_to_id"] == "1700"
        call = session.request.call_args
        assert call.args[1].endswith(f"{_MSG_PATH}/replies")
        assert call.kwargs["params"] == {"$top": "5"}

    def test_get_reply(self):
        session = fake_session([FakeResponse(200, json_body={"id": "1701"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "teams.get_message_reply", {**_MSG, "reply_id": "1701"}, _credentials()
        )
        assert session.request.call_args.args[1].endswith(f"{_MSG_PATH}/replies/1701")

    def test_get_reply_requires_reply_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("teams.get_message_reply", dict(_MSG), _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_reply(self):
        session = fake_session(
            [FakeResponse(201, json_body={"id": "1702", "replyToId": "1700"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.reply_to_channel_message",
            {**_MSG, "body": "<b>done</b>", "body_type": "html"},
            _credentials(),
        )
        assert result["message"]["id"] == "1702"
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.args[1].endswith(f"{_MSG_PATH}/replies")
        assert call.kwargs["json"] == {
            "body": {"contentType": "html", "content": "<b>done</b>"}
        }

    def test_update_reply_ignores_subject(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.update_channel_message",
            {**_MSG, "reply_id": "1701", "body": "edited", "subject": "x"},
            _credentials(),
        )
        assert result == {"updated": True, "message_id": "1700"}
        call = session.request.call_args
        assert call.args[0] == "PATCH"
        assert call.args[1].endswith(f"{_MSG_PATH}/replies/1701")
        assert call.kwargs["json"] == {
            "body": {"contentType": "text", "content": "edited"}
        }

    def test_update_message_with_subject(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        adapter.execute(
            "teams.update_channel_message",
            {**_MSG, "body": "edited", "subject": "New"},
            _credentials(),
        )
        assert session.request.call_args.kwargs["json"]["subject"] == "New"

    def test_soft_delete_and_undo(self):
        session = fake_session([FakeResponse(204, text=""), FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        deleted = adapter.execute(
            "teams.soft_delete_channel_message", dict(_MSG), _credentials()
        )
        restored = adapter.execute(
            "teams.undo_soft_delete_channel_message", dict(_MSG), _credentials()
        )
        assert deleted == {"deleted": True, "message_id": "1700"}
        assert restored == {"restored": True, "message_id": "1700"}
        first, second = session.request.call_args_list
        assert first.args[1].endswith(f"{_MSG_PATH}/softDelete")
        assert second.args[1].endswith(f"{_MSG_PATH}/undoSoftDelete")

    def test_set_and_unset_reaction(self):
        session = fake_session([FakeResponse(204, text=""), FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        adapter.execute(
            "teams.set_channel_message_reaction",
            {**_MSG, "reply_id": "1701", "reaction": "👍"},
            _credentials(),
        )
        adapter.execute(
            "teams.unset_channel_message_reaction",
            {**_MSG, "reaction": "👍"},
            _credentials(),
        )
        first, second = session.request.call_args_list
        assert first.args[1].endswith(f"{_MSG_PATH}/replies/1701/setReaction")
        assert first.kwargs["json"] == {"reactionType": "👍"}
        assert second.args[1].endswith(f"{_MSG_PATH}/unsetReaction")

    def test_reaction_required(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "teams.set_channel_message_reaction", dict(_MSG), _credentials()
            )
        assert exc.value.code == BAD_REQUEST

    def test_delta_since(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "value": [{"id": "1700"}],
                        "@odata.nextLink": f"{GRAPH_BASE}{_CH_PATH}/messages/delta?$skiptoken=SKIP1",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.list_channel_messages_delta",
            {**_CH, "since": "2026-10-01T00:00:00Z"},
            _credentials(),
        )
        assert result["skip_token"] == "SKIP1"
        assert result["delta_token"] is None
        call = session.request.call_args
        assert call.args[1].endswith(f"{_CH_PATH}/messages/delta")
        assert (
            call.kwargs["params"]["$filter"]
            == "lastModifiedDateTime gt 2026-10-01T00:00:00Z"
        )

    def test_delta_token_round_trip(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "value": [],
                        "@odata.deltaLink": f"{GRAPH_BASE}{_CH_PATH}/messages/delta?$deltatoken=D2",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.list_channel_messages_delta",
            {**_CH, "delta_token": "D1", "since": "ignored"},
            _credentials(),
        )
        assert result["delta_token"] == "D2"
        params = session.request.call_args.kwargs["params"]
        assert params["$deltatoken"] == "D1"
        assert "$filter" not in params


# ---- Chat actions --------------------------------------------------------------


_CHAT = {"chat_id": "19:x@thread.v2"}
_CHAT_MSG = {**_CHAT, "message_id": "1800"}
_CHAT_MSG_PATH = "/chats/19:x@thread.v2/messages/1800"


class TestChatActions:
    def test_get_chat_with_preview(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "19:x@thread.v2",
                        "topic": "Ops",
                        "chatType": "group",
                        "lastMessagePreview": {
                            "id": "1800",
                            "body": {"content": "latest"},
                            "from": {"user": {"displayName": "Ann"}},
                        },
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.get_chat", {**_CHAT, "include_last_message": True}, _credentials()
        )
        assert result["chat"]["last_message_preview"]["content"] == "latest"
        assert result["chat"]["last_message_preview"]["from_display_name"] == "Ann"
        call = session.request.call_args
        assert call.args[1].endswith("/chats/19:x@thread.v2")
        assert call.kwargs["params"] == {"$expand": "lastMessagePreview"}

    def test_update_chat_topic(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "19:x@thread.v2", "topic": "New"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.update_chat", {**_CHAT, "topic": "New"}, _credentials()
        )
        assert result["chat"]["topic"] == "New"
        call = session.request.call_args
        assert call.args[0] == "PATCH"
        assert call.kwargs["json"] == {"topic": "New"}

    def test_get_chat_message(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "1800", "chatId": "c"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.get_chat_message", dict(_CHAT_MSG), _credentials()
        )
        assert result["message"]["chat_id"] == "c"
        assert session.request.call_args.args[1].endswith(_CHAT_MSG_PATH)

    def test_update_chat_message(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.update_chat_message", {**_CHAT_MSG, "body": "fixed"}, _credentials()
        )
        assert result == {"updated": True, "message_id": "1800"}
        call = session.request.call_args
        assert call.args[0] == "PATCH"
        assert call.kwargs["json"] == {
            "body": {"contentType": "text", "content": "fixed"}
        }

    def test_soft_delete_uses_me_path(self):
        session = fake_session([FakeResponse(204, text=""), FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        adapter.execute(
            "teams.soft_delete_chat_message", dict(_CHAT_MSG), _credentials()
        )
        adapter.execute(
            "teams.undo_soft_delete_chat_message", dict(_CHAT_MSG), _credentials()
        )
        first, second = session.request.call_args_list
        assert first.args[1] == f"{GRAPH_BASE}/me{_CHAT_MSG_PATH}/softDelete"
        assert second.args[1] == f"{GRAPH_BASE}/me{_CHAT_MSG_PATH}/undoSoftDelete"

    def test_reactions(self):
        session = fake_session([FakeResponse(204, text=""), FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        adapter.execute(
            "teams.set_chat_message_reaction",
            {**_CHAT_MSG, "reaction": "heart"},
            _credentials(),
        )
        adapter.execute(
            "teams.unset_chat_message_reaction",
            {**_CHAT_MSG, "reaction": "heart"},
            _credentials(),
        )
        first, second = session.request.call_args_list
        assert first.args[1].endswith(f"{_CHAT_MSG_PATH}/setReaction")
        assert first.kwargs["json"] == {"reactionType": "heart"}
        assert second.args[1].endswith(f"{_CHAT_MSG_PATH}/unsetReaction")

    def test_list_pinned_messages(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "value": [
                            {
                                "id": "pin1",
                                "message": {"id": "1800", "body": {"content": "hi"}},
                            }
                        ]
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.list_pinned_messages", dict(_CHAT), _credentials()
        )
        pinned = result["pinned_messages"][0]
        assert pinned["id"] == "pin1"
        assert pinned["message"]["body"]["content"] == "hi"
        call = session.request.call_args
        assert call.args[1].endswith("/chats/19:x@thread.v2/pinnedMessages")
        assert call.kwargs["params"] == {"$expand": "message"}

    def test_pin_and_unpin(self):
        session = fake_session(
            [FakeResponse(201, json_body={"id": "pin2"}), FakeResponse(204, text="")]
        )
        adapter = _adapter_with(session)
        pinned = adapter.execute(
            "teams.pin_chat_message", dict(_CHAT_MSG), _credentials()
        )
        unpinned = adapter.execute(
            "teams.unpin_chat_message",
            {**_CHAT, "pinned_message_id": "pin2"},
            _credentials(),
        )
        assert pinned == {"pinned": True, "pinned_message_id": "pin2"}
        assert unpinned == {"unpinned": True, "pinned_message_id": "pin2"}
        first, second = session.request.call_args_list
        assert first.kwargs["json"] == {
            "message@odata.bind": f"{GRAPH_BASE}{_CHAT_MSG_PATH}"
        }
        assert second.args[0] == "DELETE"
        assert second.args[1].endswith("/chats/19:x@thread.v2/pinnedMessages/pin2")

    def test_hide_chat_with_explicit_identity(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.hide_chat",
            {**_CHAT, "user_id": "u1", "tenant_id": "tn1"},
            _credentials(),
        )
        assert result["action"] == "hideForUser"
        call = session.request.call_args
        assert call.args[1].endswith("/chats/19:x@thread.v2/hideForUser")
        assert call.kwargs["json"] == {"user": {"id": "u1", "tenantId": "tn1"}}

    def test_mark_unread_resolves_identity(self):
        session = fake_session(
            [
                FakeResponse(200, json_body={"id": "u-me"}),
                FakeResponse(200, json_body={"value": [{"id": "tn-me"}]}),
                FakeResponse(204, text=""),
            ]
        )
        adapter = _adapter_with(session)
        adapter.execute(
            "teams.mark_chat_unread",
            {**_CHAT, "last_read_at": "2026-10-01T09:00:00Z"},
            _credentials(),
        )
        me, org, action = session.request.call_args_list
        assert me.args[1].endswith("/me")
        assert org.args[1].endswith("/organization")
        assert action.args[1].endswith("/chats/19:x@thread.v2/markChatUnreadForUser")
        assert action.kwargs["json"] == {
            "user": {"id": "u-me", "tenantId": "tn-me"},
            "lastMessageReadDateTime": "2026-10-01T09:00:00Z",
        }

    def test_unhide_and_mark_read(self):
        session = fake_session([FakeResponse(204, text=""), FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        ident = {**_CHAT, "user_id": "u1", "tenant_id": "tn1"}
        adapter.execute("teams.unhide_chat", dict(ident), _credentials())
        adapter.execute("teams.mark_chat_read", dict(ident), _credentials())
        first, second = session.request.call_args_list
        assert first.args[1].endswith("/unhideForUser")
        assert second.args[1].endswith("/markChatReadForUser")

    def test_chat_members(self):
        session = fake_session(
            [
                FakeResponse(200, json_body={"id": "cm1", "displayName": "Ann"}),
                FakeResponse(201, json_body={"id": "cm2"}),
                FakeResponse(204, text=""),
            ]
        )
        adapter = _adapter_with(session)
        got = adapter.execute(
            "teams.get_chat_member", {**_CHAT, "membership_id": "cm1"}, _credentials()
        )
        adapter.execute(
            "teams.add_chat_member",
            {**_CHAT, "user_id": "u5", "history_since": "2026-10-01T00:00:00Z"},
            _credentials(),
        )
        removed = adapter.execute(
            "teams.remove_chat_member",
            {**_CHAT, "membership_id": "cm2"},
            _credentials(),
        )
        assert got["member"]["display_name"] == "Ann"
        assert removed == {"removed": True, "membership_id": "cm2"}
        get_call, add_call, remove_call = session.request.call_args_list
        assert get_call.args[1].endswith("/chats/19:x@thread.v2/members/cm1")
        assert add_call.args[0] == "POST"
        assert add_call.kwargs["json"]["visibleHistoryStartDateTime"] == (
            "2026-10-01T00:00:00Z"
        )
        assert add_call.kwargs["json"]["user@odata.bind"].endswith("users('u5')")
        assert remove_call.args[0] == "DELETE"


# ---- Meeting artifacts ---------------------------------------------------------


class TestMeetingArtifacts:
    def test_find_by_join_url_escapes_quotes(self):
        session = fake_session(
            [FakeResponse(200, json_body={"value": [_MEETING_SAMPLE]})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.find_meeting_by_join_url",
            {"join_url": "https://teams.microsoft.com/l/meetup-join/a'b"},
            _credentials(),
        )
        assert result["meeting"]["id"] == "MSPNAEYAHQHALMEEPwEAAA"
        call = session.request.call_args
        assert call.args[1].endswith("/me/onlineMeetings")
        assert call.kwargs["params"]["$filter"] == (
            "JoinWebUrl eq 'https://teams.microsoft.com/l/meetup-join/a''b'"
        )

    def test_find_by_join_url_none(self):
        session = fake_session([FakeResponse(200, json_body={"value": []})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.find_meeting_by_join_url", {"join_url": "x"}, _credentials()
        )
        assert result == {"meeting": None}

    def test_create_or_get(self):
        session = fake_session([FakeResponse(200, json_body=_MEETING_SAMPLE)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.create_or_get_meeting",
            {
                "external_id": "ext-1",
                "subject": "Sync",
                "participants": {"attendees": ["bob@example.com"]},
            },
            _credentials(),
        )
        assert result["meeting"]["external_id"] == "ext-1"
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.args[1].endswith("/me/onlineMeetings/createOrGet")
        body = call.kwargs["json"]
        assert body["externalId"] == "ext-1"
        assert body["subject"] == "Sync"
        assert body["participants"]["attendees"][0]["upn"] == "bob@example.com"

    def test_create_or_get_requires_external_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "teams.create_or_get_meeting", {"subject": "x"}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST

    def test_list_attendance_records(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "value": [
                            {
                                "id": "rec-1",
                                "emailAddress": "ann@example.com",
                                "identity": {"displayName": "Ann"},
                                "totalAttendanceInSeconds": 600,
                                "role": "Attendee",
                            }
                        ]
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.list_attendance_records",
            {"meeting_id": "MID", "report_id": "r1"},
            _credentials(),
        )
        assert result["records"][0]["display_name"] == "Ann"
        assert result["records"][0]["total_attendance_in_seconds"] == 600
        assert session.request.call_args.args[1].endswith(
            "/me/onlineMeetings/MID/attendanceReports/r1/attendanceRecords"
        )

    def test_transcripts(self):
        artifact = {
            "id": "tr1",
            "meetingId": "MID",
            "createdDateTime": "2026-10-01T10:00:00Z",
            "meetingOrganizer": {"user": {"id": "u1"}},
            "transcriptContentUrl": "https://graph.microsoft.com/v1.0/x/content",
        }
        session = fake_session(
            [
                FakeResponse(200, json_body={"value": [artifact]}),
                FakeResponse(200, json_body=artifact),
                FakeResponse(200, text="WEBVTT\n\n00:00:00.000 --> 00:00:01.000\nHi"),
            ]
        )
        adapter = _adapter_with(session)
        listed = adapter.execute(
            "teams.list_transcripts", {"meeting_id": "MID"}, _credentials()
        )
        got = adapter.execute(
            "teams.get_transcript",
            {"meeting_id": "MID", "transcript_id": "tr1"},
            _credentials(),
        )
        content = adapter.execute(
            "teams.get_transcript_content",
            {"meeting_id": "MID", "transcript_id": "tr1"},
            _credentials(),
        )
        assert listed["transcripts"][0]["organizer_id"] == "u1"
        assert got["transcript"]["id"] == "tr1"
        assert content["content"].startswith("WEBVTT")
        assert content["format"] == "text/vtt"
        list_call, get_call, content_call = session.request.call_args_list
        assert list_call.args[1].endswith("/me/onlineMeetings/MID/transcripts")
        assert get_call.args[1].endswith("/me/onlineMeetings/MID/transcripts/tr1")
        assert content_call.args[1].endswith("/transcripts/tr1/content")
        assert content_call.kwargs["params"] == {"$format": "text/vtt"}
        assert content_call.kwargs["headers"]["Authorization"] == "Bearer tkn"

    def test_recordings(self):
        rec = {"id": "rc1", "recordingContentUrl": "https://graph.microsoft.com/v1.0/r"}
        session = fake_session(
            [
                FakeResponse(200, json_body={"value": [rec]}),
                FakeResponse(200, json_body=rec),
            ]
        )
        adapter = _adapter_with(session)
        listed = adapter.execute(
            "teams.list_recordings", {"meeting_id": "MID"}, _credentials()
        )
        got = adapter.execute(
            "teams.get_recording",
            {"meeting_id": "MID", "recording_id": "rc1"},
            _credentials(),
        )
        assert listed["recordings"][0]["id"] == "rc1"
        assert got["recording"]["recording_content_url"].endswith("/r")
        list_call, get_call = session.request.call_args_list
        assert list_call.args[1].endswith("/me/onlineMeetings/MID/recordings")
        assert get_call.args[1].endswith("/me/onlineMeetings/MID/recordings/rc1")


# ---- Activity feed -------------------------------------------------------------


_ACTIVITY = {
    "activity_type": "taskCreated",
    "preview_text": "New task",
    "topic_value": "https://graph.microsoft.com/v1.0/teams/t1",
    "template_parameters": {"taskId": 12},
}


class TestActivityNotifications:
    def test_user_notification(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.send_activity_notification",
            {**_ACTIVITY, "user_id": "u1", "teams_app_id": "app-1"},
            _credentials(),
        )
        assert result == {"sent": True, "activity_type": "taskCreated"}
        call = session.request.call_args
        assert call.args[0] == "POST"
        assert call.args[1].endswith("/users/u1/teamwork/sendActivityNotification")
        assert call.kwargs["json"] == {
            "topic": {
                "source": "entityUrl",
                "value": "https://graph.microsoft.com/v1.0/teams/t1",
            },
            "activityType": "taskCreated",
            "previewText": {"content": "New task"},
            "templateParameters": [{"name": "taskId", "value": "12"}],
            "teamsAppId": "app-1",
        }

    def test_text_topic_needs_web_url(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "teams.send_activity_notification",
                {**_ACTIVITY, "user_id": "u1", "topic_source": "text"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_team_notification_to_channel_members(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        adapter.execute(
            "teams.send_team_activity_notification",
            {
                **_ACTIVITY,
                "team_id": "t1",
                "recipient_type": "channel_members",
                "channel_id": "19:c1@thread.tacv2",
                "topic_source": "text",
                "topic_web_url": "https://teams.microsoft.com/l/entity/x",
            },
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[1].endswith("/teams/t1/sendActivityNotification")
        body = call.kwargs["json"]
        assert body["topic"]["webUrl"] == "https://teams.microsoft.com/l/entity/x"
        assert body["recipient"] == {
            "@odata.type": "microsoft.graph.channelMembersNotificationRecipient",
            "teamId": "t1",
            "channelId": "19:c1@thread.tacv2",
        }

    def test_team_notification_to_user(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        adapter.execute(
            "teams.send_team_activity_notification",
            {**_ACTIVITY, "team_id": "t1", "recipient_user_id": "u2"},
            _credentials(),
        )
        recipient = session.request.call_args.kwargs["json"]["recipient"]
        assert recipient == {
            "@odata.type": "microsoft.graph.aadUserNotificationRecipient",
            "userId": "u2",
        }

    def test_chat_notification_to_members(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        adapter.execute(
            "teams.send_chat_activity_notification",
            {
                **_ACTIVITY,
                "chat_id": "19:x@thread.v2",
                "recipient_type": "chat_members",
            },
            _credentials(),
        )
        call = session.request.call_args
        assert call.args[1].endswith("/chats/19:x@thread.v2/sendActivityNotification")
        assert call.kwargs["json"]["recipient"]["chatId"] == "19:x@thread.v2"

    def test_chat_rejects_team_recipient(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "teams.send_chat_activity_notification",
                {**_ACTIVITY, "chat_id": "c1", "recipient_type": "team_members"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


_CATALOG_APP = {
    "id": "app-1",
    "externalId": "ext-1",
    "displayName": "Planner",
    "distributionMethod": "organization",
    "appDefinitions": [
        {
            "id": "def-1",
            "teamsAppId": "app-1",
            "displayName": "Planner",
            "version": "1.2.0",
            "publishingState": "published",
        }
    ],
}

_INSTALLATION = {
    "id": "inst-1",
    "teamsApp": {"id": "app-1", "displayName": "Planner", "externalId": "ext-1"},
    "teamsAppDefinition": {"id": "def-1", "teamsAppId": "app-1", "version": "1.2.0"},
    "consentedPermissionSet": {
        "resourceSpecificPermissions": [
            {
                "permissionValue": "ChannelMessage.Read.Group",
                "permissionType": "application",
            }
        ]
    },
}


class TestAppCatalog:
    def test_list_catalog_apps_with_filters(self):
        session = fake_session([FakeResponse(200, json_body={"value": [_CATALOG_APP]})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.list_catalog_apps",
            {"distribution_method": "organization", "external_id": "o'brien"},
            _credentials(),
        )
        assert result["apps"][0]["id"] == "app-1"
        assert result["apps"][0]["definitions"][0]["version"] == "1.2.0"
        call = session.request.call_args
        assert call.args == ("GET", f"{GRAPH_BASE}/appCatalogs/teamsApps")
        assert call.kwargs["params"] == {
            "$expand": "appDefinitions",
            "$filter": "distributionMethod eq 'organization' and externalId eq 'o''brien'",
        }

    def test_list_catalog_apps_rejects_bad_distribution(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "teams.list_catalog_apps", {"distribution_method": "x"}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST

    def test_get_catalog_app(self):
        session = fake_session([FakeResponse(200, json_body=_CATALOG_APP)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.get_catalog_app", {"app_id": "app-1"}, _credentials()
        )
        assert result["app"]["external_id"] == "ext-1"
        call = session.request.call_args
        assert call.args[1] == f"{GRAPH_BASE}/appCatalogs/teamsApps/app-1"
        assert call.kwargs["params"] == {"$expand": "appDefinitions"}

    def test_delete_catalog_app(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.delete_catalog_app", {"app_id": "app-1"}, _credentials()
        )
        assert result == {"deleted": True, "app_id": "app-1"}
        assert session.request.call_args.args == (
            "DELETE",
            f"{GRAPH_BASE}/appCatalogs/teamsApps/app-1",
        )


class TestInstalledApps:
    def test_list_team_apps(self):
        session = fake_session(
            [FakeResponse(200, json_body={"value": [_INSTALLATION]})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.list_team_apps", {"team_id": "t1"}, _credentials()
        )
        assert result["apps"] == [
            {
                "id": "inst-1",
                "app_id": "app-1",
                "external_id": "ext-1",
                "display_name": "Planner",
                "distribution_method": None,
                "version": "1.2.0",
                "definition_id": "def-1",
                "consented_permissions": [
                    {
                        "permissionValue": "ChannelMessage.Read.Group",
                        "permissionType": "application",
                    }
                ],
            }
        ]
        call = session.request.call_args
        assert call.args[1] == f"{GRAPH_BASE}/teams/t1/installedApps"
        assert call.kwargs["params"] == {"$expand": "teamsApp,teamsAppDefinition"}

    def test_get_team_app(self):
        session = fake_session([FakeResponse(200, json_body=_INSTALLATION)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.get_team_app",
            {"team_id": "t1", "installation_id": "inst-1"},
            _credentials(),
        )
        assert result["app"]["definition_id"] == "def-1"
        assert session.request.call_args.args[1].endswith(
            "/teams/t1/installedApps/inst-1"
        )

    def test_install_team_app_with_consent(self):
        session = fake_session([FakeResponse(201, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.install_team_app",
            {
                "team_id": "t1",
                "app_id": "app-1",
                "rsc_permissions": [
                    {
                        "permission_value": "ChannelMessage.Read.Group",
                        "permission_type": "application",
                    }
                ],
            },
            _credentials(),
        )
        assert result == {"installed": True, "app_id": "app-1"}
        call = session.request.call_args
        assert call.args == ("POST", f"{GRAPH_BASE}/teams/t1/installedApps")
        assert call.kwargs["json"] == {
            "teamsApp@odata.bind": f"{GRAPH_BASE}/appCatalogs/teamsApps/app-1",
            "consentedPermissionSet": {
                "resourceSpecificPermissions": [
                    {
                        "permissionValue": "ChannelMessage.Read.Group",
                        "permissionType": "application",
                    }
                ]
            },
        }

    def test_install_rejects_bad_permission_type(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "teams.install_team_app",
                {
                    "team_id": "t1",
                    "app_id": "app-1",
                    "rsc_permissions": [
                        {"permission_value": "X", "permission_type": "admin"}
                    ],
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_upgrade_team_app_without_consent(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.upgrade_team_app",
            {"team_id": "t1", "installation_id": "inst-1"},
            _credentials(),
        )
        assert result == {"upgraded": True, "installation_id": "inst-1"}
        call = session.request.call_args
        assert call.args == (
            "POST",
            f"{GRAPH_BASE}/teams/t1/installedApps/inst-1/upgrade",
        )
        assert call.kwargs["json"] is None

    def test_uninstall_team_app(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.uninstall_team_app",
            {"team_id": "t1", "installation_id": "inst-1"},
            _credentials(),
        )
        assert result == {"uninstalled": True, "installation_id": "inst-1"}
        assert session.request.call_args.args == (
            "DELETE",
            f"{GRAPH_BASE}/teams/t1/installedApps/inst-1",
        )

    def test_chat_app_lifecycle_paths(self):
        session = fake_session(
            [
                FakeResponse(200, json_body={"value": [_INSTALLATION]}),
                FakeResponse(200, json_body=_INSTALLATION),
                FakeResponse(201, text=""),
                FakeResponse(204, text=""),
                FakeResponse(204, text=""),
            ]
        )
        adapter = _adapter_with(session)
        chat = {"chat_id": "19:c@thread.v2"}
        adapter.execute("teams.list_chat_apps", chat, _credentials())
        adapter.execute(
            "teams.get_chat_app", {**chat, "installation_id": "i1"}, _credentials()
        )
        adapter.execute(
            "teams.install_chat_app", {**chat, "app_id": "app-1"}, _credentials()
        )
        adapter.execute(
            "teams.upgrade_chat_app", {**chat, "installation_id": "i1"}, _credentials()
        )
        adapter.execute(
            "teams.uninstall_chat_app",
            {**chat, "installation_id": "i1"},
            _credentials(),
        )
        calls = [(c.args[0], c.args[1]) for c in session.request.call_args_list]
        base = f"{GRAPH_BASE}/chats/19:c@thread.v2/installedApps"
        assert calls == [
            ("GET", base),
            ("GET", f"{base}/i1"),
            ("POST", base),
            ("POST", f"{base}/i1/upgrade"),
            ("DELETE", f"{base}/i1"),
        ]

    def test_list_user_apps_resolves_me(self):
        session = fake_session(
            [
                FakeResponse(200, json_body={"id": "me-1"}),
                FakeResponse(200, json_body={"value": [_INSTALLATION]}),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("teams.list_user_apps", {}, _credentials())
        assert result["apps"][0]["id"] == "inst-1"
        calls = session.request.call_args_list
        assert calls[0].args[1] == f"{GRAPH_BASE}/me"
        assert calls[1].args[1] == f"{GRAPH_BASE}/users/me-1/teamwork/installedApps"

    def test_user_app_paths_with_explicit_user(self):
        session = fake_session(
            [
                FakeResponse(200, json_body=_INSTALLATION),
                FakeResponse(201, text=""),
                FakeResponse(204, text=""),
                FakeResponse(204, text=""),
            ]
        )
        adapter = _adapter_with(session)
        user = {"user_id": "alice@contoso.com"}
        adapter.execute(
            "teams.get_user_app", {**user, "installation_id": "i1"}, _credentials()
        )
        adapter.execute(
            "teams.install_user_app", {**user, "app_id": "app-1"}, _credentials()
        )
        adapter.execute(
            "teams.upgrade_user_app", {**user, "installation_id": "i1"}, _credentials()
        )
        adapter.execute(
            "teams.uninstall_user_app",
            {**user, "installation_id": "i1"},
            _credentials(),
        )
        base = f"{GRAPH_BASE}/users/alice@contoso.com/teamwork/installedApps"
        calls = [(c.args[0], c.args[1]) for c in session.request.call_args_list]
        assert calls == [
            ("GET", f"{base}/i1"),
            ("POST", base),
            ("POST", f"{base}/i1/upgrade"),
            ("DELETE", f"{base}/i1"),
        ]

    def test_get_user_app_chat(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"id": "19:bot@unq.gbl.spaces", "chatType": "oneOnOne"},
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.get_user_app_chat",
            {"user_id": "u1", "installation_id": "i1"},
            _credentials(),
        )
        assert result["chat"]["id"] == "19:bot@unq.gbl.spaces"
        assert result["chat"]["chat_type"] == "oneOnOne"
        assert session.request.call_args.args[1].endswith(
            "/users/u1/teamwork/installedApps/i1/chat"
        )


class TestAppSettings:
    def test_get_app_settings(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "allowUserRequestsForAppAccess": True,
                        "isUserPersonalScopeResourceSpecificConsentEnabled": False,
                        "isChatResourceSpecificConsentEnabled": True,
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("teams.get_app_settings", {}, _credentials())
        assert result == {
            "settings": {
                "allow_user_requests_for_app_access": True,
                "is_user_personal_scope_rsc_enabled": False,
                "is_chat_rsc_enabled": True,
            }
        }
        assert session.request.call_args.args[1] == (
            f"{GRAPH_BASE}/teamwork/teamsAppSettings"
        )

    def test_update_app_settings(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.update_app_settings", {"is_chat_rsc_enabled": False}, _credentials()
        )
        assert result == {"updated": True}
        call = session.request.call_args
        assert call.args[0] == "PATCH"
        assert call.kwargs["json"] == {
            "isChatResourceSpecificConsentEnabled": False,
            "@odata.type": "#microsoft.graph.teamsAppSettings",
        }

    def test_update_app_settings_needs_a_field(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("teams.update_app_settings", {}, _credentials())
        assert exc.value.code == BAD_REQUEST


_TAB = {
    "id": "tab-1",
    "displayName": "Board",
    "webUrl": "https://teams.microsoft.com/l/channel/x/tab",
    "teamsApp": {"id": "app-1", "displayName": "Planner"},
    "configuration": {
        "entityId": "e1",
        "contentUrl": "https://contoso.com/tab",
        "websiteUrl": "https://contoso.com",
    },
}

_TAG = {
    "id": "dGFn==",
    "teamId": "t1",
    "displayName": "Finance",
    "description": "Money people",
    "memberCount": 2,
    "tagType": "standard",
}


class TestTabs:
    def test_list_channel_tabs(self):
        session = fake_session([FakeResponse(200, json_body={"value": [_TAB]})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.list_channel_tabs",
            {"team_id": "t1", "channel_id": "19:c1@thread.tacv2"},
            _credentials(),
        )
        assert result["tabs"] == [
            {
                "id": "tab-1",
                "display_name": "Board",
                "web_url": "https://teams.microsoft.com/l/channel/x/tab",
                "app_id": "app-1",
                "app_name": "Planner",
                "configuration": {
                    "entity_id": "e1",
                    "content_url": "https://contoso.com/tab",
                    "website_url": "https://contoso.com",
                    "remove_url": None,
                },
            }
        ]
        call = session.request.call_args
        assert call.args[1] == (
            f"{GRAPH_BASE}/teams/t1/channels/19:c1@thread.tacv2/tabs"
        )
        assert call.kwargs["params"] == {"$expand": "teamsApp"}

    def test_get_channel_tab(self):
        session = fake_session([FakeResponse(200, json_body=_TAB)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.get_channel_tab",
            {"team_id": "t1", "channel_id": "c1", "tab_id": "tab-1"},
            _credentials(),
        )
        assert result["tab"]["app_name"] == "Planner"
        assert session.request.call_args.args[1].endswith(
            "/teams/t1/channels/c1/tabs/tab-1"
        )

    def test_create_channel_tab(self):
        session = fake_session([FakeResponse(201, json_body=_TAB)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.create_channel_tab",
            {
                "team_id": "t1",
                "channel_id": "c1",
                "app_id": "app-1",
                "display_name": "Board",
                "entity_id": "e1",
                "content_url": "https://contoso.com/tab",
            },
            _credentials(),
        )
        assert result["tab"]["id"] == "tab-1"
        call = session.request.call_args
        assert call.args == ("POST", f"{GRAPH_BASE}/teams/t1/channels/c1/tabs")
        assert call.kwargs["json"] == {
            "teamsApp@odata.bind": f"{GRAPH_BASE}/appCatalogs/teamsApps/app-1",
            "displayName": "Board",
            "configuration": {
                "entityId": "e1",
                "contentUrl": "https://contoso.com/tab",
            },
        }

    def test_update_channel_tab(self):
        session = fake_session([FakeResponse(200, json_body=_TAB)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.update_channel_tab",
            {
                "team_id": "t1",
                "channel_id": "c1",
                "tab_id": "tab-1",
                "display_name": "Roadmap",
            },
            _credentials(),
        )
        assert result["updated"] is True
        call = session.request.call_args
        assert call.args == ("PATCH", f"{GRAPH_BASE}/teams/t1/channels/c1/tabs/tab-1")
        assert call.kwargs["json"] == {"displayName": "Roadmap"}

    def test_update_tab_needs_a_field(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "teams.update_chat_tab",
                {"chat_id": "c1", "tab_id": "tab-1"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_delete_channel_tab(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.delete_channel_tab",
            {"team_id": "t1", "channel_id": "c1", "tab_id": "tab-1"},
            _credentials(),
        )
        assert result == {"deleted": True, "tab_id": "tab-1"}
        assert session.request.call_args.args[0] == "DELETE"

    def test_chat_tab_paths(self):
        session = fake_session(
            [
                FakeResponse(200, json_body={"value": [_TAB]}),
                FakeResponse(200, json_body=_TAB),
                FakeResponse(201, json_body=_TAB),
                FakeResponse(200, json_body=_TAB),
                FakeResponse(204, text=""),
            ]
        )
        adapter = _adapter_with(session)
        chat = {"chat_id": "19:x@thread.v2"}
        adapter.execute("teams.list_chat_tabs", chat, _credentials())
        adapter.execute("teams.get_chat_tab", {**chat, "tab_id": "t"}, _credentials())
        adapter.execute(
            "teams.create_chat_tab", {**chat, "app_id": "app-1"}, _credentials()
        )
        adapter.execute(
            "teams.update_chat_tab",
            {**chat, "tab_id": "t", "website_url": "https://contoso.com"},
            _credentials(),
        )
        adapter.execute(
            "teams.delete_chat_tab", {**chat, "tab_id": "t"}, _credentials()
        )
        base = f"{GRAPH_BASE}/chats/19:x@thread.v2/tabs"
        calls = [(c.args[0], c.args[1]) for c in session.request.call_args_list]
        assert calls == [
            ("GET", base),
            ("GET", f"{base}/t"),
            ("POST", base),
            ("PATCH", f"{base}/t"),
            ("DELETE", f"{base}/t"),
        ]
        update = session.request.call_args_list[3].kwargs["json"]
        assert update == {"configuration": {"websiteUrl": "https://contoso.com"}}


class TestTags:
    def test_list_tags(self):
        session = fake_session([FakeResponse(200, json_body={"value": [_TAG]})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.list_tags", {"team_id": "t1", "top": 99}, _credentials()
        )
        assert result["tags"][0] == {
            "id": "dGFn==",
            "team_id": "t1",
            "display_name": "Finance",
            "description": "Money people",
            "member_count": 2,
            "tag_type": "standard",
        }
        call = session.request.call_args
        assert call.args[1] == f"{GRAPH_BASE}/teams/t1/tags"
        assert call.kwargs["params"] == {"$top": "50"}

    def test_get_tag_keeps_base64_id(self):
        session = fake_session([FakeResponse(200, json_body=_TAG)])
        adapter = _adapter_with(session)
        adapter.execute(
            "teams.get_tag", {"team_id": "t1", "tag_id": "dGFn=="}, _credentials()
        )
        assert session.request.call_args.args[1] == (
            f"{GRAPH_BASE}/teams/t1/tags/dGFn=="
        )

    def test_create_tag(self):
        session = fake_session([FakeResponse(201, json_body=_TAG)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.create_tag",
            {
                "team_id": "t1",
                "display_name": "Finance",
                "description": "Money people",
                "member_user_ids": ["u1", "u2"],
            },
            _credentials(),
        )
        assert result["tag"]["member_count"] == 2
        call = session.request.call_args
        assert call.args == ("POST", f"{GRAPH_BASE}/teams/t1/tags")
        assert call.kwargs["json"] == {
            "displayName": "Finance",
            "members": [{"userId": "u1"}, {"userId": "u2"}],
            "description": "Money people",
        }

    def test_create_tag_needs_members(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "teams.create_tag",
                {"team_id": "t1", "display_name": "x", "member_user_ids": []},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_update_tag(self):
        session = fake_session([FakeResponse(200, json_body=_TAG)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.update_tag",
            {"team_id": "t1", "tag_id": "g1", "display_name": "Fin"},
            _credentials(),
        )
        assert result["updated"] is True
        call = session.request.call_args
        assert call.args == ("PATCH", f"{GRAPH_BASE}/teams/t1/tags/g1")
        assert call.kwargs["json"] == {"displayName": "Fin"}

    def test_delete_tag(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.delete_tag", {"team_id": "t1", "tag_id": "g1"}, _credentials()
        )
        assert result == {"deleted": True, "tag_id": "g1"}
        assert session.request.call_args.args == (
            "DELETE",
            f"{GRAPH_BASE}/teams/t1/tags/g1",
        )

    def test_tag_members(self):
        member = {"id": "m1", "userId": "u1", "displayName": "Ada", "tenantId": "x"}
        session = fake_session(
            [
                FakeResponse(200, json_body={"value": [member]}),
                FakeResponse(200, json_body=member),
                FakeResponse(201, json_body=member),
                FakeResponse(204, text=""),
            ]
        )
        adapter = _adapter_with(session)
        tag = {"team_id": "t1", "tag_id": "g1"}
        listed = adapter.execute("teams.list_tag_members", tag, _credentials())
        assert listed["members"] == [
            {"id": "m1", "user_id": "u1", "display_name": "Ada", "tenant_id": "x"}
        ]
        adapter.execute(
            "teams.get_tag_member", {**tag, "tag_member_id": "m1"}, _credentials()
        )
        added = adapter.execute(
            "teams.add_tag_member", {**tag, "user_id": "u1"}, _credentials()
        )
        assert added["member"]["id"] == "m1"
        removed = adapter.execute(
            "teams.remove_tag_member", {**tag, "tag_member_id": "m1"}, _credentials()
        )
        assert removed == {"removed": True, "tag_member_id": "m1"}
        base = f"{GRAPH_BASE}/teams/t1/tags/g1/members"
        calls = session.request.call_args_list
        assert [(c.args[0], c.args[1]) for c in calls] == [
            ("GET", base),
            ("GET", f"{base}/m1"),
            ("POST", base),
            ("DELETE", f"{base}/m1"),
        ]
        assert calls[2].kwargs["json"] == {"userId": "u1"}


class TestChannelSharing:
    def test_provision_channel_email(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "@odata.type": "#microsoft.graph.provisionChannelEmailResult",
                        "email": "general@contoso.onmicrosoft.com",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.provision_channel_email",
            {"team_id": "t1", "channel_id": "c1"},
            _credentials(),
        )
        assert result == {
            "email": "general@contoso.onmicrosoft.com",
            "channel_id": "c1",
        }
        assert session.request.call_args.args == (
            "POST",
            f"{GRAPH_BASE}/teams/t1/channels/c1/provisionEmail",
        )

    def test_remove_channel_email(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.remove_channel_email",
            {"team_id": "t1", "channel_id": "c1"},
            _credentials(),
        )
        assert result == {"removed": True, "channel_id": "c1"}
        assert session.request.call_args.args[1].endswith("/channels/c1/removeEmail")

    def test_shared_team_caps(self):
        team = {
            "id": "t2",
            "displayName": "Fabrikam",
            "tenantId": "x",
            "isHostTeam": False,
        }
        member = {"id": "m1", "userId": "u1", "displayName": "Ada", "roles": []}
        session = fake_session(
            [
                FakeResponse(200, json_body={"value": [team]}),
                FakeResponse(200, json_body=team),
                FakeResponse(200, json_body={"value": [member]}),
                FakeResponse(204, text=""),
            ]
        )
        adapter = _adapter_with(session)
        ch = {"team_id": "t1", "channel_id": "c1"}
        listed = adapter.execute("teams.list_channel_shared_teams", ch, _credentials())
        assert listed["teams"] == [
            {
                "id": "t2",
                "display_name": "Fabrikam",
                "tenant_id": "x",
                "is_host_team": False,
            }
        ]
        got = adapter.execute(
            "teams.get_channel_shared_team",
            {**ch, "shared_team_id": "t2"},
            _credentials(),
        )
        assert got["team"]["id"] == "t2"
        allowed = adapter.execute(
            "teams.list_shared_team_allowed_members",
            {**ch, "shared_team_id": "t2"},
            _credentials(),
        )
        assert allowed["members"][0]["user_id"] == "u1"
        unshared = adapter.execute(
            "teams.unshare_channel", {**ch, "shared_team_id": "t2"}, _credentials()
        )
        assert unshared == {"unshared": True, "shared_team_id": "t2"}
        base = f"{GRAPH_BASE}/teams/t1/channels/c1/sharedWithTeams"
        calls = [(c.args[0], c.args[1]) for c in session.request.call_args_list]
        assert calls == [
            ("GET", base),
            ("GET", f"{base}/t2"),
            ("GET", f"{base}/t2/allowedMembers"),
            ("DELETE", f"{base}/t2"),
        ]

    def test_check_channel_access(self):
        session = fake_session([FakeResponse(200, json_body={"value": True})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.check_channel_access",
            {
                "team_id": "t1",
                "channel_id": "c1",
                "user_principal_name": "o'neil@contoso.com",
                "tenant_id": "ten-1",
            },
            _credentials(),
        )
        assert result == {"has_access": True}
        assert session.request.call_args.args[1] == (
            f"{GRAPH_BASE}/teams/t1/channels/c1/doesUserHaveAccess("
            "userPrincipalName='o%27%27neil@contoso.com',tenantId='ten-1')"
        )

    def test_check_channel_access_needs_user(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "teams.check_channel_access",
                {"team_id": "t1", "channel_id": "c1"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


class TestHostedContents:
    def test_channel_reply_hosted_contents(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "value": [
                            {"id": "aWQ=", "contentBytes": None, "contentType": None}
                        ]
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.list_channel_message_hosted_contents",
            {"team_id": "t1", "channel_id": "c1", "message_id": "m1", "reply_id": "r1"},
            _credentials(),
        )
        assert result == {
            "hosted_contents": [{"id": "aWQ=", "content_type": None}],
            "next_link": None,
        }
        assert session.request.call_args.args[1] == (
            f"{GRAPH_BASE}/teams/t1/channels/c1/messages/m1/replies/r1/hostedContents"
        )

    def test_chat_hosted_contents(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={"value": [{"id": "h1", "contentType": "image/png"}]},
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.list_chat_message_hosted_contents",
            {"chat_id": "19:x@thread.v2", "message_id": "m1"},
            _credentials(),
        )
        assert result["hosted_contents"] == [{"id": "h1", "content_type": "image/png"}]
        assert session.request.call_args.args[1] == (
            f"{GRAPH_BASE}/chats/19:x@thread.v2/messages/m1/hostedContents"
        )


class TestBulkMembersAndDeletion:
    def test_add_team_members(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "value": [
                            {"userId": "u1", "error": None},
                            {"userId": "u2", "error": {"code": "NotFound"}},
                        ]
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.add_team_members",
            {"team_id": "t1", "user_ids": ["u1", "u2"], "role": "owner"},
            _credentials(),
        )
        assert result == {
            "results": [
                {"user_id": "u1", "error": None},
                {"user_id": "u2", "error": {"code": "NotFound"}},
            ]
        }
        call = session.request.call_args
        assert call.args == ("POST", f"{GRAPH_BASE}/teams/t1/members/add")
        assert call.kwargs["json"]["values"][0] == {
            "@odata.type": "#microsoft.graph.aadUserConversationMember",
            "roles": ["owner"],
            "user@odata.bind": f"{GRAPH_BASE}/users('u1')",
        }

    def test_add_team_members_limits(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "teams.add_team_members",
                {"team_id": "t1", "user_ids": [f"u{i}" for i in range(201)]},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_remove_team_members(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.remove_team_members",
            {"team_id": "t1", "user_ids": ["u1"]},
            _credentials(),
        )
        assert result == {"results": []}
        call = session.request.call_args
        assert call.args == ("POST", f"{GRAPH_BASE}/teams/t1/members/remove")
        assert call.kwargs["json"] == {
            "values": [
                {
                    "@odata.type": "microsoft.graph.aadUserConversationMember",
                    "userId": "u1",
                }
            ]
        }

    def test_delete_team(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute("teams.delete_team", {"team_id": "t1"}, _credentials())
        assert result == {"deleted": True, "team_id": "t1"}
        assert session.request.call_args.args == ("DELETE", f"{GRAPH_BASE}/groups/t1")


class TestActivityToRecipients:
    def test_send_to_recipients(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.send_activity_notification_to_recipients",
            {**_ACTIVITY, "recipient_user_ids": ["u1", "u2"]},
            _credentials(),
        )
        assert result == {
            "sent": True,
            "activity_type": "taskCreated",
            "recipient_count": 2,
        }
        call = session.request.call_args
        assert call.args == (
            "POST",
            f"{GRAPH_BASE}/teamwork/sendActivityNotificationToRecipients",
        )
        assert call.kwargs["json"]["recipients"] == [
            {
                "@odata.type": "microsoft.graph.aadUserNotificationRecipient",
                "userId": "u1",
            },
            {
                "@odata.type": "microsoft.graph.aadUserNotificationRecipient",
                "userId": "u2",
            },
        ]
        assert call.kwargs["json"]["previewText"] == {"content": "New task"}

    def test_needs_recipients(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "teams.send_activity_notification_to_recipients",
                {**_ACTIVITY, "recipient_user_ids": []},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


class TestTranscriptMetadata:
    def test_get_transcript_metadata(self):
        session = fake_session(
            [FakeResponse(200, text='WEBVTT\n\n{"speakerName":"Ada"}')]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.get_transcript_metadata",
            {"meeting_id": "m1", "transcript_id": "tr1"},
            _credentials(),
        )
        assert result == {
            "transcript_id": "tr1",
            "content": 'WEBVTT\n\n{"speakerName":"Ada"}',
        }
        assert session.request.call_args.args == (
            "GET",
            f"{GRAPH_BASE}/me/onlineMeetings/m1/transcripts/tr1/metadataContent",
        )


_SCHED = f"{GRAPH_BASE}/teams/t1/schedule"

_SHIFT = {
    "id": "SHFT_1",
    "userId": "u1",
    "schedulingGroupId": "TAG_1",
    "sharedShift": {
        "displayName": "Morning",
        "startDateTime": "2026-03-02T09:00:00Z",
        "endDateTime": "2026-03-02T17:00:00Z",
        "notes": None,
        "theme": "blue",
        "activities": [],
    },
    "draftShift": None,
    "isStagedForDeletion": False,
    "lastModifiedDateTime": "2026-03-01T00:00:00Z",
    "createdDateTime": "2026-03-01T00:00:00Z",
    "@odata.etag": "W/1",
}


def _ok(body=None, status=200):
    if body is None:
        return FakeResponse(204, text="")
    return FakeResponse(status, json_body=body)


_SCHEDULE_READS = [
    ("teams.get_schedule", {}, "", {"id": "s1", "enabled": True}, "schedule"),
    (
        "teams.list_scheduling_groups",
        {},
        "/schedulingGroups",
        {"value": [{"id": "TAG_1"}]},
        "groups",
    ),
    (
        "teams.get_scheduling_group",
        {"scheduling_group_id": "TAG_1"},
        "/schedulingGroups/TAG_1",
        {"id": "TAG_1"},
        "group",
    ),
    ("teams.list_shifts", {}, "/shifts", {"value": [_SHIFT]}, "shifts"),
    ("teams.get_shift", {"shift_id": "SHFT_1"}, "/shifts/SHFT_1", _SHIFT, "shift"),
    (
        "teams.list_open_shifts",
        {},
        "/openShifts",
        {"value": [{"id": "OPNSHFT_1"}]},
        "open_shifts",
    ),
    (
        "teams.get_open_shift",
        {"open_shift_id": "OPNSHFT_1"},
        "/openShifts/OPNSHFT_1",
        {"id": "OPNSHFT_1"},
        "open_shift",
    ),
    (
        "teams.list_times_off",
        {},
        "/timesOff",
        {"value": [{"id": "TOFF_1"}]},
        "times_off",
    ),
    (
        "teams.get_time_off",
        {"time_off_id": "TOFF_1"},
        "/timesOff/TOFF_1",
        {"id": "TOFF_1"},
        "time_off",
    ),
    (
        "teams.list_time_off_reasons",
        {},
        "/timeOffReasons",
        {"value": [{"id": "TOR_1"}]},
        "reasons",
    ),
    (
        "teams.get_time_off_reason",
        {"time_off_reason_id": "TOR_1"},
        "/timeOffReasons/TOR_1",
        {"id": "TOR_1"},
        "reason",
    ),
    (
        "teams.list_time_off_requests",
        {},
        "/timeOffRequests",
        {"value": [{"id": "r1"}]},
        "requests",
    ),
    (
        "teams.get_time_off_request",
        {"request_id": "r1"},
        "/timeOffRequests/r1",
        {"id": "r1"},
        "request",
    ),
    (
        "teams.list_swap_shift_requests",
        {},
        "/swapShiftsChangeRequests",
        {"value": [{"id": "r1"}]},
        "requests",
    ),
    (
        "teams.get_swap_shift_request",
        {"request_id": "r1"},
        "/swapShiftsChangeRequests/r1",
        {"id": "r1"},
        "request",
    ),
    (
        "teams.list_offer_shift_requests",
        {},
        "/offerShiftRequests",
        {"value": [{"id": "r1"}]},
        "requests",
    ),
    (
        "teams.get_offer_shift_request",
        {"request_id": "r1"},
        "/offerShiftRequests/r1",
        {"id": "r1"},
        "request",
    ),
    (
        "teams.list_open_shift_requests",
        {},
        "/openShiftChangeRequests",
        {"value": [{"id": "r1"}]},
        "requests",
    ),
    (
        "teams.get_open_shift_request",
        {"request_id": "r1"},
        "/openShiftChangeRequests/r1",
        {"id": "r1"},
        "request",
    ),
    (
        "teams.list_time_cards",
        {},
        "/timeCards",
        {"value": [{"id": "TC_1"}]},
        "time_cards",
    ),
    (
        "teams.get_time_card",
        {"time_card_id": "TC_1"},
        "/timeCards/TC_1",
        {"id": "TC_1"},
        "time_card",
    ),
    (
        "teams.list_day_notes",
        {},
        "/dayNotes",
        {"value": [{"id": "NOTE_1"}]},
        "day_notes",
    ),
    (
        "teams.get_day_note",
        {"day_note_id": "NOTE_1"},
        "/dayNotes/NOTE_1",
        {"id": "NOTE_1"},
        "day_note",
    ),
]

_SCHEDULE_DELETES = [
    (
        "teams.delete_scheduling_group",
        {"scheduling_group_id": "TAG_1"},
        "/schedulingGroups/TAG_1",
    ),
    ("teams.delete_shift", {"shift_id": "SHFT_1"}, "/shifts/SHFT_1"),
    (
        "teams.delete_open_shift",
        {"open_shift_id": "OPNSHFT_1"},
        "/openShifts/OPNSHFT_1",
    ),
    ("teams.delete_time_off", {"time_off_id": "TOFF_1"}, "/timesOff/TOFF_1"),
    (
        "teams.delete_time_off_reason",
        {"time_off_reason_id": "TOR_1"},
        "/timeOffReasons/TOR_1",
    ),
    ("teams.delete_time_off_request", {"request_id": "r1"}, "/timeOffRequests/r1"),
    ("teams.delete_time_card", {"time_card_id": "TC_1"}, "/timeCards/TC_1"),
    ("teams.delete_day_note", {"day_note_id": "NOTE_1"}, "/dayNotes/NOTE_1"),
]

_SCHEDULE_DECISIONS = [
    (f"teams.{action}_{kind}", collection, action)
    for kind, collection in (
        ("time_off_request", "timeOffRequests"),
        ("swap_shift_request", "swapShiftsChangeRequests"),
        ("offer_shift_request", "offerShiftRequests"),
        ("open_shift_request", "openShiftChangeRequests"),
    )
    for action in ("approve", "decline")
]


class TestShiftsReads:
    @pytest.mark.parametrize("cap,params,suffix,body,key", _SCHEDULE_READS)
    def test_read_routes(self, cap, params, suffix, body, key):
        session = fake_session([_ok(body)])
        adapter = _adapter_with(session)
        result = adapter.execute(cap, {"team_id": "t1", **params}, _credentials())
        call = session.request.call_args
        assert call.args == ("GET", f"{_SCHED}{suffix}")
        assert key in result
        if isinstance(result[key], list):
            assert result[key][0]["id"] == body["value"][0]["id"]
        else:
            assert result[key]["id"] == body["id"]

    @pytest.mark.parametrize("cap,params,suffix", _SCHEDULE_DELETES)
    def test_delete_routes(self, cap, params, suffix):
        session = fake_session([_ok()])
        adapter = _adapter_with(session)
        result = adapter.execute(cap, {"team_id": "t1", **params}, _credentials())
        assert session.request.call_args.args == ("DELETE", f"{_SCHED}{suffix}")
        assert result["deleted"] is True

    def test_shift_shape(self):
        session = fake_session([_ok({"value": [_SHIFT]})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.list_shifts",
            {
                "team_id": "t1",
                "start_after": "2026-03-01T00:00:00Z",
                "end_before": "2026-03-08T00:00:00Z",
            },
            _credentials(),
        )
        assert result["shifts"][0] == {
            "id": "SHFT_1",
            "user_id": "u1",
            "scheduling_group_id": "TAG_1",
            "shared": {
                "display_name": "Morning",
                "start_datetime": "2026-03-02T09:00:00Z",
                "end_datetime": "2026-03-02T17:00:00Z",
                "notes": None,
                "theme": "blue",
                "activities": [],
            },
            "draft": None,
            "is_staged_for_deletion": False,
            "last_modified_at": "2026-03-01T00:00:00Z",
        }
        assert session.request.call_args.kwargs["params"] == {
            "$filter": "sharedShift/startDateTime ge 2026-03-01T00:00:00Z"
            " and sharedShift/endDateTime le 2026-03-08T00:00:00Z"
        }

    @pytest.mark.parametrize(
        "cap,param",
        [
            ("teams.list_shifts", "start_after"),
            ("teams.list_shifts", "end_before"),
            ("teams.list_time_cards", "clocked_in_after"),
            ("teams.list_day_notes", "date"),
            ("teams.list_channel_messages_delta", "since"),
        ],
    )
    def test_filter_datetime_is_validated(self, cap, param):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                cap,
                {**_CH, param: "2026-03-01 or userId ne 'x'"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()

    def test_request_state_filter(self):
        session = fake_session(
            [
                _ok(
                    {
                        "value": [
                            {
                                "id": "r1",
                                "state": "pending",
                                "senderUserId": "u1",
                                "timeOffReasonId": "TOR_1",
                            }
                        ]
                    }
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.list_time_off_requests",
            {"team_id": "t1", "state": "pending"},
            _credentials(),
        )
        assert result["requests"] == [
            {
                "id": "r1",
                "state": "pending",
                "sender_user_id": "u1",
                "time_off_reason_id": "TOR_1",
            }
        ]
        assert session.request.call_args.kwargs["params"] == {
            "$filter": "state eq 'pending'"
        }

    def test_request_state_rejected(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "teams.list_swap_shift_requests",
                {"team_id": "t1", "state": "maybe"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_time_card_filters(self):
        session = fake_session(
            [
                _ok(
                    {
                        "value": [
                            {
                                "id": "TC_1",
                                "userId": "u1",
                                "state": "clockedOut",
                                "clockInEvent": {
                                    "dateTime": "2026-03-02T09:00:00Z",
                                    "isAtApprovedLocation": True,
                                    "notes": {"content": "late", "contentType": "text"},
                                },
                                "breaks": [],
                            }
                        ]
                    }
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.list_time_cards",
            {"team_id": "t1", "state": "clockedOut", "clocked_in_after": "2026-03-01"},
            _credentials(),
        )
        card = result["time_cards"][0]
        assert card["clock_in"] == {
            "datetime": "2026-03-02T09:00:00Z",
            "at_approved_location": True,
            "notes": "late",
        }
        assert card["clock_out"] is None
        assert session.request.call_args.kwargs["params"] == {
            "$top": "50",
            "$filter": "clockInEvent/dateTime ge 2026-03-01 and state eq 'clockedOut'",
        }

    def test_day_note_date_filter(self):
        session = fake_session(
            [
                _ok(
                    {
                        "value": [
                            {
                                "id": "NOTE_1",
                                "dayNoteDate": "2026-03-02",
                                "sharedDayNote": {"content": "Truck at 11"},
                            }
                        ]
                    }
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.list_day_notes",
            {"team_id": "t1", "date": "2026-03-02"},
            _credentials(),
        )
        assert result["day_notes"] == [
            {
                "id": "NOTE_1",
                "date": "2026-03-02",
                "shared_note": "Truck at 11",
                "draft_note": None,
            }
        ]
        assert session.request.call_args.kwargs["params"] == {
            "$filter": "dayNoteDate eq 2026-03-02"
        }


class TestShiftsWrites:
    def test_configure_schedule(self):
        session = fake_session(
            [_ok({"id": "s1", "enabled": True, "timeZone": "America/Chicago"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.configure_schedule",
            {
                "team_id": "t1",
                "time_zone": "America/Chicago",
                "open_shifts_enabled": True,
                "start_day_of_week": "monday",
            },
            _credentials(),
        )
        assert result["schedule"]["time_zone"] == "America/Chicago"
        call = session.request.call_args
        assert call.args == ("PUT", _SCHED)
        assert call.kwargs["json"] == {
            "enabled": True,
            "timeZone": "America/Chicago",
            "openShiftsEnabled": True,
            "startDayOfWeek": "monday",
        }
        assert "return=representation" in call.kwargs["headers"]["Prefer"]

    def test_share_schedule(self):
        session = fake_session([FakeResponse(200, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.share_schedule",
            {
                "team_id": "t1",
                "start_datetime": "2026-03-02T00:00:00Z",
                "end_datetime": "2026-03-09T00:00:00Z",
                "notify_team": True,
            },
            _credentials(),
        )
        assert result["shared"] is True
        call = session.request.call_args
        assert call.args == ("POST", f"{_SCHED}/share")
        assert call.kwargs["json"] == {
            "notifyTeam": True,
            "startDateTime": "2026-03-02T00:00:00Z",
            "endDateTime": "2026-03-09T00:00:00Z",
        }

    def test_create_scheduling_group(self):
        session = fake_session(
            [_ok({"id": "TAG_1", "displayName": "Cashiers", "userIds": ["u1"]}, 201)]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.create_scheduling_group",
            {"team_id": "t1", "display_name": "Cashiers", "user_ids": ["u1"]},
            _credentials(),
        )
        assert result["group"]["user_ids"] == ["u1"]
        call = session.request.call_args
        assert call.args == ("POST", f"{_SCHED}/schedulingGroups")
        assert call.kwargs["json"] == {
            "displayName": "Cashiers",
            "isActive": True,
            "userIds": ["u1"],
        }

    def test_update_scheduling_group_merges(self):
        current = {
            "id": "TAG_1",
            "displayName": "Cashiers",
            "isActive": True,
            "userIds": ["u1"],
            "createdDateTime": "x",
            "@odata.etag": "W/1",
        }
        session = fake_session(
            [_ok(current), _ok({**current, "userIds": ["u1", "u2"]})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.update_scheduling_group",
            {"team_id": "t1", "scheduling_group_id": "TAG_1", "user_ids": ["u1", "u2"]},
            _credentials(),
        )
        assert result["group"]["user_ids"] == ["u1", "u2"]
        call = session.request.call_args
        assert call.args == ("PUT", f"{_SCHED}/schedulingGroups/TAG_1")
        assert call.kwargs["json"] == {
            "displayName": "Cashiers",
            "isActive": True,
            "userIds": ["u1", "u2"],
        }

    def test_update_needs_fields(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "teams.update_shift", {"team_id": "t1", "shift_id": "s"}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST

    def test_create_shift(self):
        session = fake_session([_ok(_SHIFT, 201)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.create_shift",
            {
                "team_id": "t1",
                "user_id": "u1",
                "scheduling_group_id": "TAG_1",
                "start_datetime": "2026-03-02T09:00:00Z",
                "end_datetime": "2026-03-02T17:00:00Z",
                "display_name": "Morning",
                "theme": "blue",
                "activities": [
                    {
                        "display_name": "Lunch",
                        "start_datetime": "2026-03-02T12:00:00Z",
                        "end_datetime": "2026-03-02T12:30:00Z",
                        "is_paid": False,
                    }
                ],
            },
            _credentials(),
        )
        assert result["shift"]["id"] == "SHFT_1"
        call = session.request.call_args
        assert call.args == ("POST", f"{_SCHED}/shifts")
        assert call.kwargs["json"] == {
            "userId": "u1",
            "schedulingGroupId": "TAG_1",
            "sharedShift": {
                "startDateTime": "2026-03-02T09:00:00Z",
                "endDateTime": "2026-03-02T17:00:00Z",
                "displayName": "Morning",
                "theme": "blue",
                "activities": [
                    {
                        "displayName": "Lunch",
                        "startDateTime": "2026-03-02T12:00:00Z",
                        "endDateTime": "2026-03-02T12:30:00Z",
                        "isPaid": False,
                        "code": "",
                    }
                ],
            },
        }

    def test_create_shift_bad_theme(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "teams.create_shift",
                {
                    "team_id": "t1",
                    "user_id": "u1",
                    "scheduling_group_id": "TAG_1",
                    "start_datetime": "a",
                    "end_datetime": "b",
                    "theme": "orange",
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_update_shift_as_draft(self):
        session = fake_session([_ok(_SHIFT), _ok()])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.update_shift",
            {
                "team_id": "t1",
                "shift_id": "SHFT_1",
                "end_datetime": "2026-03-02T18:00:00Z",
                "draft": True,
            },
            _credentials(),
        )
        call = session.request.call_args
        assert call.args == ("PUT", f"{_SCHED}/shifts/SHFT_1")
        sent = call.kwargs["json"]
        assert "id" not in sent and "@odata.etag" not in sent
        assert sent["draftShift"]["endDateTime"] == "2026-03-02T18:00:00Z"
        assert sent["draftShift"]["startDateTime"] == "2026-03-02T09:00:00Z"
        assert sent["sharedShift"]["endDateTime"] == "2026-03-02T17:00:00Z"
        assert result["shift"]["draft"]["end_datetime"] == "2026-03-02T18:00:00Z"

    def test_create_open_shift(self):
        session = fake_session([_ok({"id": "OPNSHFT_1"}, 201)])
        adapter = _adapter_with(session)
        adapter.execute(
            "teams.create_open_shift",
            {
                "team_id": "t1",
                "scheduling_group_id": "TAG_1",
                "start_datetime": "2026-03-02T09:00:00Z",
                "end_datetime": "2026-03-02T17:00:00Z",
                "open_slot_count": 3,
                "draft": True,
            },
            _credentials(),
        )
        call = session.request.call_args
        assert call.args == ("POST", f"{_SCHED}/openShifts")
        assert call.kwargs["json"] == {
            "schedulingGroupId": "TAG_1",
            "draftOpenShift": {
                "startDateTime": "2026-03-02T09:00:00Z",
                "endDateTime": "2026-03-02T17:00:00Z",
                "openSlotCount": 3,
            },
        }

    def test_update_open_shift(self):
        current = {
            "id": "OPNSHFT_1",
            "schedulingGroupId": "TAG_1",
            "sharedOpenShift": {"openSlotCount": 1, "startDateTime": "a"},
        }
        session = fake_session([_ok(current), _ok()])
        adapter = _adapter_with(session)
        adapter.execute(
            "teams.update_open_shift",
            {"team_id": "t1", "open_shift_id": "OPNSHFT_1", "open_slot_count": 2},
            _credentials(),
        )
        call = session.request.call_args
        assert call.args == ("PUT", f"{_SCHED}/openShifts/OPNSHFT_1")
        assert call.kwargs["json"]["sharedOpenShift"] == {
            "openSlotCount": 2,
            "startDateTime": "a",
        }

    def test_create_time_off(self):
        session = fake_session([_ok({"id": "TOFF_1", "userId": "u1"}, 201)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.create_time_off",
            {
                "team_id": "t1",
                "user_id": "u1",
                "time_off_reason_id": "TOR_1",
                "start_datetime": "2026-03-02T00:00:00Z",
                "end_datetime": "2026-03-03T00:00:00Z",
            },
            _credentials(),
        )
        assert result["time_off"]["user_id"] == "u1"
        call = session.request.call_args
        assert call.args == ("POST", f"{_SCHED}/timesOff")
        assert call.kwargs["json"] == {
            "userId": "u1",
            "sharedTimeOff": {
                "timeOffReasonId": "TOR_1",
                "startDateTime": "2026-03-02T00:00:00Z",
                "endDateTime": "2026-03-03T00:00:00Z",
            },
        }

    def test_update_time_off(self):
        current = {
            "id": "TOFF_1",
            "userId": "u1",
            "sharedTimeOff": {"timeOffReasonId": "TOR_1", "startDateTime": "a"},
        }
        session = fake_session([_ok(current), _ok()])
        adapter = _adapter_with(session)
        adapter.execute(
            "teams.update_time_off",
            {"team_id": "t1", "time_off_id": "TOFF_1", "time_off_reason_id": "TOR_2"},
            _credentials(),
        )
        call = session.request.call_args
        assert call.args == ("PUT", f"{_SCHED}/timesOff/TOFF_1")
        assert call.kwargs["json"] == {
            "userId": "u1",
            "sharedTimeOff": {"timeOffReasonId": "TOR_2", "startDateTime": "a"},
        }

    def test_create_time_off_reason(self):
        session = fake_session(
            [_ok({"id": "TOR_1", "displayName": "Vacation", "iconType": "plane"}, 201)]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.create_time_off_reason",
            {"team_id": "t1", "display_name": "Vacation", "icon_type": "plane"},
            _credentials(),
        )
        assert result["reason"]["icon_type"] == "plane"
        call = session.request.call_args
        assert call.args == ("POST", f"{_SCHED}/timeOffReasons")
        assert call.kwargs["json"] == {
            "displayName": "Vacation",
            "iconType": "plane",
            "isActive": True,
        }

    def test_update_time_off_reason(self):
        current = {"id": "TOR_1", "displayName": "Vacation", "iconType": "plane"}
        session = fake_session([_ok(current), _ok({**current, "displayName": "PTO"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.update_time_off_reason",
            {"team_id": "t1", "time_off_reason_id": "TOR_1", "display_name": "PTO"},
            _credentials(),
        )
        assert result["reason"]["display_name"] == "PTO"
        call = session.request.call_args
        assert call.args == ("PUT", f"{_SCHED}/timeOffReasons/TOR_1")
        assert call.kwargs["json"] == {"displayName": "PTO", "iconType": "plane"}

    @pytest.mark.parametrize(
        "cap,collection,params,body",
        [
            (
                "teams.create_time_off_request",
                "timeOffRequests",
                {
                    "time_off_reason_id": "TOR_1",
                    "start_datetime": "a",
                    "end_datetime": "b",
                    "sender_message": "Trip",
                },
                {
                    "timeOffReasonId": "TOR_1",
                    "startDateTime": "a",
                    "endDateTime": "b",
                    "senderMessage": "Trip",
                },
            ),
            (
                "teams.create_swap_shift_request",
                "swapShiftsChangeRequests",
                {
                    "sender_shift_id": "s1",
                    "recipient_user_id": "u2",
                    "recipient_shift_id": "s2",
                },
                {
                    "senderShiftId": "s1",
                    "recipientUserId": "u2",
                    "recipientShiftId": "s2",
                },
            ),
            (
                "teams.create_offer_shift_request",
                "offerShiftRequests",
                {"sender_shift_id": "s1", "recipient_user_id": "u2"},
                {"senderShiftId": "s1", "recipientUserId": "u2"},
            ),
            (
                "teams.create_open_shift_request",
                "openShiftChangeRequests",
                {"open_shift_id": "OPNSHFT_1"},
                {"openShiftId": "OPNSHFT_1"},
            ),
        ],
    )
    def test_create_requests(self, cap, collection, params, body):
        session = fake_session([_ok({"id": "r1", "state": "pending"}, 201)])
        adapter = _adapter_with(session)
        result = adapter.execute(cap, {"team_id": "t1", **params}, _credentials())
        assert result["request"] == {"id": "r1", "state": "pending"}
        call = session.request.call_args
        assert call.args == ("POST", f"{_SCHED}/{collection}")
        assert call.kwargs["json"] == body

    def test_create_swap_request_needs_recipient_shift(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "teams.create_swap_shift_request",
                {"team_id": "t1", "sender_shift_id": "s1", "recipient_user_id": "u2"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    @pytest.mark.parametrize("cap,collection,action", _SCHEDULE_DECISIONS)
    def test_decisions(self, cap, collection, action):
        session = fake_session([FakeResponse(200, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            cap, {"team_id": "t1", "request_id": "r1", "message": "OK"}, _credentials()
        )
        key = "approved" if action == "approve" else "declined"
        assert result == {key: True, "request_id": "r1"}
        call = session.request.call_args
        assert call.args == ("POST", f"{_SCHED}/{collection}/r1/{action}")
        assert call.kwargs["json"] == {"message": "OK"}

    def test_create_time_card(self):
        session = fake_session([_ok({"id": "TC_1", "userId": "u1"}, 201)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.create_time_card",
            {
                "team_id": "t1",
                "user_id": "u1",
                "clock_in_datetime": "2026-03-02T09:00:00Z",
                "clock_out_datetime": "2026-03-02T17:00:00Z",
                "at_approved_location": True,
                "notes": "Covered for Bo",
            },
            _credentials(),
        )
        assert result["time_card"]["id"] == "TC_1"
        call = session.request.call_args
        assert call.args == ("POST", f"{_SCHED}/timeCards")
        assert call.kwargs["json"] == {
            "userId": "u1",
            "clockInEvent": {
                "dateTime": "2026-03-02T09:00:00Z",
                "isAtApprovedLocation": True,
            },
            "clockOutEvent": {
                "dateTime": "2026-03-02T17:00:00Z",
                "isAtApprovedLocation": True,
            },
            "notes": {"contentType": "text", "content": "Covered for Bo"},
        }

    def test_update_time_card(self):
        current = {
            "id": "TC_1",
            "userId": "u1",
            "state": "clockedOut",
            "confirmedBy": "none",
            "originalEntry": {},
            "clockInEvent": {"dateTime": "a", "isAtApprovedLocation": True},
            "clockOutEvent": {"dateTime": "b"},
        }
        session = fake_session([_ok(current), _ok()])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.update_time_card",
            {"team_id": "t1", "time_card_id": "TC_1", "clock_out_datetime": "c"},
            _credentials(),
        )
        assert result == {"updated": True, "time_card_id": "TC_1"}
        call = session.request.call_args
        assert call.args == ("PUT", f"{_SCHED}/timeCards/TC_1")
        assert call.kwargs["json"] == {
            "userId": "u1",
            "clockInEvent": {"dateTime": "a", "isAtApprovedLocation": True},
            "clockOutEvent": {"dateTime": "c"},
        }

    def test_clock_in(self):
        session = fake_session(
            [_ok({"id": "TC_1", "state": "clockedIn", "userId": "u1"}, 201)]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.clock_in",
            {
                "team_id": "t1",
                "on_behalf_of_user_id": "u1",
                "at_approved_location": True,
                "notes": "Front desk",
            },
            _credentials(),
        )
        assert result["time_card"]["state"] == "clockedIn"
        call = session.request.call_args
        assert call.args == ("POST", f"{_SCHED}/timeCards/clockIn")
        assert call.kwargs["json"] == {
            "isAtApprovedLocation": True,
            "notes": {"contentType": "text", "content": "Front desk"},
            "onBehalfOfUserId": "u1",
        }

    @pytest.mark.parametrize(
        "cap,action",
        [
            ("teams.clock_out", "clockOut"),
            ("teams.start_break", "startBreak"),
            ("teams.end_break", "endBreak"),
        ],
    )
    def test_time_card_actions(self, cap, action):
        session = fake_session([_ok()])
        adapter = _adapter_with(session)
        result = adapter.execute(
            cap,
            {"team_id": "t1", "time_card_id": "TC_1", "at_approved_location": False},
            _credentials(),
        )
        assert result == {"done": True, "action": action, "time_card_id": "TC_1"}
        call = session.request.call_args
        assert call.args == ("POST", f"{_SCHED}/timeCards/TC_1/{action}")
        assert call.kwargs["json"] == {"isAtApprovedLocation": False}

    def test_confirm_time_card(self):
        session = fake_session([_ok()])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.confirm_time_card",
            {"team_id": "t1", "time_card_id": "TC_1"},
            _credentials(),
        )
        assert result["action"] == "confirm"
        assert session.request.call_args.args == (
            "POST",
            f"{_SCHED}/timeCards/TC_1/confirm",
        )

    def test_create_day_note(self):
        session = fake_session(
            [_ok({"id": "NOTE_1", "dayNoteDate": "2026-03-02"}, 201)]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.create_day_note",
            {
                "team_id": "t1",
                "date": "2026-03-02",
                "text": "Truck at 11",
                "draft": True,
            },
            _credentials(),
        )
        assert result["day_note"]["date"] == "2026-03-02"
        call = session.request.call_args
        assert call.args == ("POST", f"{_SCHED}/dayNotes")
        assert call.kwargs["json"] == {
            "dayNoteDate": "2026-03-02",
            "draftDayNote": {"contentType": "text", "content": "Truck at 11"},
        }

    def test_update_day_note(self):
        session = fake_session([_ok()])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.update_day_note",
            {"team_id": "t1", "day_note_id": "NOTE_1", "text": "Truck at noon"},
            _credentials(),
        )
        assert result == {"updated": True, "day_note_id": "NOTE_1"}
        call = session.request.call_args
        assert call.args == ("PUT", f"{_SCHED}/dayNotes/NOTE_1")
        assert call.kwargs["json"] == {
            "sharedDayNote": {"contentType": "text", "content": "Truck at noon"}
        }


class TestShiftPreferences:
    def test_get_defaults_to_me(self):
        session = fake_session(
            [
                _ok({"id": "me1"}),
                _ok(
                    {
                        "availability": [
                            {
                                "recurrence": {
                                    "pattern": {
                                        "type": "weekly",
                                        "daysOfWeek": ["monday"],
                                    }
                                },
                                "timeSlots": [
                                    {
                                        "startTime": "08:00:00.0000000",
                                        "endTime": "12:00:00.0000000",
                                    }
                                ],
                                "timeZone": "America/Chicago",
                            }
                        ]
                    }
                ),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("teams.get_shift_preferences", {}, _credentials())
        assert result["preferences"]["availability"] == [
            {
                "days_of_week": ["monday"],
                "time_slots": [
                    {"start_time": "08:00:00.0000000", "end_time": "12:00:00.0000000"}
                ],
                "time_zone": "America/Chicago",
            }
        ]
        assert session.request.call_args.args == (
            "GET",
            f"{GRAPH_BASE}/users/me1/settings/shiftPreferences",
        )

    def test_update(self):
        session = fake_session([_ok()])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.update_shift_preferences",
            {
                "user_id": "u1",
                "availability": [
                    {
                        "days_of_week": ["monday", "friday"],
                        "start_time": "08:00:00",
                        "end_time": "12:00:00",
                        "time_zone": "America/Chicago",
                    }
                ],
            },
            _credentials(),
        )
        assert result == {"updated": True, "window_count": 1}
        call = session.request.call_args
        assert call.args == (
            "PATCH",
            f"{GRAPH_BASE}/users/u1/settings/shiftPreferences",
        )
        assert call.kwargs["json"]["availability"] == [
            {
                "recurrence": {
                    "pattern": {
                        "type": "weekly",
                        "daysOfWeek": ["monday", "friday"],
                        "interval": 1,
                    },
                    "range": {"type": "noEnd"},
                },
                "timeSlots": [{"startTime": "08:00:00", "endTime": "12:00:00"}],
                "timeZone": "America/Chicago",
            }
        ]

    def test_update_bad_day(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "teams.update_shift_preferences",
                {
                    "user_id": "u1",
                    "availability": [
                        {"days_of_week": ["funday"], "start_time": "a", "end_time": "b"}
                    ],
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


_WFI_PREFER = "include-unknown-enum-members"
_WFI = {
    "id": "WFI_1",
    "displayName": "Payroll",
    "url": "https://wfm.example.com/hook",
    "apiVersion": 1,
    "isActive": True,
    "supportedEntities": "shift,swapRequest",
    "eligibilityFilteringEnabledEntities": "none",
    "encryption": {"protocol": "sharedSecret", "secret": "s3cret"},
}


class TestWorkforceIntegrations:
    def test_list_scrubs_secret(self):
        session = fake_session([_ok({"value": [_WFI]})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.list_workforce_integrations", {}, _credentials()
        )
        assert result["integrations"] == [
            {
                "id": "WFI_1",
                "display_name": "Payroll",
                "url": "https://wfm.example.com/hook",
                "api_version": 1,
                "is_active": True,
                "supported_entities": ["shift", "swapRequest"],
                "eligibility_filtering_entities": [],
                "encryption_protocol": "sharedSecret",
            }
        ]
        assert "s3cret" not in str(result)
        assert session.request.call_args.args == (
            "GET",
            f"{GRAPH_BASE}/teamwork/workforceIntegrations",
        )
        assert _WFI_PREFER in session.request.call_args.kwargs["headers"]["Prefer"]

    def test_get_reads_evolvable_entities(self):
        wfi = {
            **_WFI,
            "supportedEntities": "timeCard,timeOff",
            "eligibilityFilteringEnabledEntities": "timeOffReason",
        }
        session = fake_session([_ok(wfi)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.get_workforce_integration",
            {"integration_id": "WFI_1"},
            _credentials(),
        )
        assert result["integration"]["supported_entities"] == ["timeCard", "timeOff"]
        assert result["integration"]["eligibility_filtering_entities"] == [
            "timeOffReason"
        ]
        assert _WFI_PREFER in session.request.call_args.kwargs["headers"]["Prefer"]

    def test_get(self):
        session = fake_session([_ok(_WFI)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.get_workforce_integration",
            {"integration_id": "WFI_1"},
            _credentials(),
        )
        assert result["integration"]["id"] == "WFI_1"
        assert "s3cret" not in str(result)
        assert session.request.call_args.args == (
            "GET",
            f"{GRAPH_BASE}/teamwork/workforceIntegrations/WFI_1",
        )

    def test_create(self):
        session = fake_session([_ok(_WFI, 201)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.create_workforce_integration",
            {
                "display_name": "Payroll",
                "url": "https://wfm.example.com/hook",
                "shared_secret": "s3cret",
                "supported_entities": ["shift", "swapRequest"],
            },
            _credentials(),
        )
        assert "s3cret" not in str(result)
        call = session.request.call_args
        assert call.args == ("POST", f"{GRAPH_BASE}/teamwork/workforceIntegrations")
        assert _WFI_PREFER in call.kwargs["headers"]["Prefer"]
        assert call.kwargs["json"] == {
            "displayName": "Payroll",
            "url": "https://wfm.example.com/hook",
            "supportedEntities": "shift,swapRequest",
            "encryption": {"protocol": "sharedSecret", "secret": "s3cret"},
            "apiVersion": 1,
            "isActive": True,
        }

    def test_create_bad_entity(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "teams.create_workforce_integration",
                {
                    "display_name": "x",
                    "url": "https://x",
                    "shared_secret": "s",
                    "supported_entities": ["payroll"],
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_create_eligibility_filtering(self):
        session = fake_session([_ok(_WFI, 201)])
        adapter = _adapter_with(session)
        adapter.execute(
            "teams.create_workforce_integration",
            {
                "display_name": "Payroll",
                "url": "https://wfm.example.com/hook",
                "shared_secret": "s3cret",
                "eligibility_filtering_entities": ["swapRequest", "timeOffReason"],
            },
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert (
            body["eligibilityFilteringEnabledEntities"] == "swapRequest,timeOffReason"
        )

    def test_create_rejects_open_shift_eligibility(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "teams.create_workforce_integration",
                {
                    "display_name": "x",
                    "url": "https://x",
                    "shared_secret": "s",
                    "eligibility_filtering_entities": ["openShift"],
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_update(self):
        session = fake_session([_ok({**_WFI, "isActive": False})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.update_workforce_integration",
            {"integration_id": "WFI_1", "is_active": False},
            _credentials(),
        )
        assert result["integration"]["is_active"] is False
        assert "s3cret" not in str(result)
        call = session.request.call_args
        assert call.args == (
            "PATCH",
            f"{GRAPH_BASE}/teamwork/workforceIntegrations/WFI_1",
        )
        assert call.kwargs["json"] == {"isActive": False}
        assert _WFI_PREFER in call.kwargs["headers"]["Prefer"]

    def test_delete(self):
        session = fake_session([_ok()])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.delete_workforce_integration",
            {"integration_id": "WFI_1"},
            _credentials(),
        )
        assert result == {"deleted": True, "integration_id": "WFI_1"}
        assert session.request.call_args.args == (
            "DELETE",
            f"{GRAPH_BASE}/teamwork/workforceIntegrations/WFI_1",
        )
        assert _WFI_PREFER in session.request.call_args.kwargs["headers"]["Prefer"]


_VE = f"{GRAPH_BASE}/solutions/virtualEvents"

_WEBINAR = {
    "id": "w1@t",
    "displayName": "Launch",
    "status": "draft",
    "description": {"contentType": "text", "content": "Product launch"},
    "startDateTime": {"dateTime": "2026-04-01T10:00:00", "timeZone": "UTC"},
    "endDateTime": {"dateTime": "2026-04-01T11:00:00", "timeZone": "UTC"},
    "audience": "organization",
    "isRegistrationRequired": True,
    "settings": {"isAttendeeEmailNotificationEnabled": False},
    "createdBy": {"user": {"id": "u1", "displayName": "Ada", "tenantId": "t9"}},
    "coOrganizers": [{"id": "u2", "displayName": "Bo", "tenantId": "t9"}],
    "externalEventInformation": [{"applicationId": "a", "externalEventId": "crm-7"}],
}

_EVENT_READS = [
    (cap.format(k=k), extra, suffix.format(b=b), body, key)
    for k, b in (("webinar", "webinars"), ("townhall", "townhalls"))
    for cap, extra, suffix, body, key in (
        ("teams.get_{k}", {}, "/{b}/e1", {"id": "e1"}, None),
        (
            "teams.list_{k}_sessions",
            {},
            "/{b}/e1/sessions",
            {"value": [{"id": "s1"}]},
            "sessions",
        ),
        (
            "teams.get_{k}_session",
            {"session_id": "s1"},
            "/{b}/e1/sessions/s1",
            {"id": "s1"},
            "session",
        ),
        (
            "teams.list_{k}_presenters",
            {},
            "/{b}/e1/presenters",
            {"value": [{"id": "p1"}]},
            "presenters",
        ),
        (
            "teams.get_{k}_presenter",
            {"presenter_id": "p1"},
            "/{b}/e1/presenters/p1",
            {"id": "p1"},
            "presenter",
        ),
        (
            "teams.get_{k}_registration",
            {"registration_id": "r1"},
            "/{b}/e1/registrations/r1",
            {"id": "r1"},
            "registration",
        ),
        (
            "teams.list_{k}_attendance_reports",
            {"session_id": "s1"},
            "/{b}/e1/sessions/s1/attendanceReports",
            {"value": [{"id": "ar1", "totalParticipantCount": 3}]},
            "reports",
        ),
        (
            "teams.get_{k}_attendance_report",
            {"session_id": "s1", "report_id": "ar1"},
            "/{b}/e1/sessions/s1/attendanceReports/ar1",
            {"id": "ar1"},
            "report",
        ),
        (
            "teams.list_{k}_attendance_records",
            {"session_id": "s1", "report_id": "ar1"},
            "/{b}/e1/sessions/s1/attendanceReports/ar1/attendanceRecords",
            {"value": [{"id": "rec1", "totalAttendanceInSeconds": 60}]},
            "records",
        ),
    )
]


class TestVirtualEventReads:
    @pytest.mark.parametrize("cap,extra,suffix,body,key", _EVENT_READS)
    def test_read_routes(self, cap, extra, suffix, body, key):
        kind = "webinar" if "webinar" in cap else "townhall"
        session = fake_session([FakeResponse(200, json_body=body)])
        adapter = _adapter_with(session)
        result = adapter.execute(cap, {f"{kind}_id": "e1", **extra}, _credentials())
        assert session.request.call_args.args == ("GET", f"{_VE}{suffix}")
        value = result[key or kind]
        if isinstance(value, list):
            assert value[0]["id"] == body["value"][0]["id"]
        else:
            assert value["id"] == body["id"]

    def test_list_my_webinars(self):
        session = fake_session([FakeResponse(200, json_body={"value": [_WEBINAR]})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.list_my_webinars", {"role": "coOrganizer"}, _credentials()
        )
        assert session.request.call_args.args == (
            "GET",
            f"{_VE}/webinars/getByUserRole(role='coOrganizer')",
        )
        assert result["webinars"][0] == {
            "id": "w1@t",
            "display_name": "Launch",
            "description": "Product launch",
            "status": "draft",
            "start": {"datetime": "2026-04-01T10:00:00", "time_zone": "UTC"},
            "end": {"datetime": "2026-04-01T11:00:00", "time_zone": "UTC"},
            "audience": "organization",
            "is_registration_required": True,
            "attendee_email_notifications": False,
            "created_by": {"id": "u1", "display_name": "Ada", "tenant_id": "t9"},
            "co_organizers": [{"id": "u2", "display_name": "Bo", "tenant_id": "t9"}],
            "external_event_ids": ["crm-7"],
        }

    def test_list_user_webinars(self):
        session = fake_session([FakeResponse(200, json_body={"value": []})])
        adapter = _adapter_with(session)
        adapter.execute("teams.list_user_webinars", {"user_id": "u'1"}, _credentials())
        assert session.request.call_args.args == (
            "GET",
            f"{_VE}/webinars/getByUserIdAndRole(userId='u%27%271',role='organizer')",
        )

    def test_list_user_webinars_encodes_user_id(self):
        session = fake_session([FakeResponse(200, json_body={"value": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "teams.list_user_webinars",
            {"user_id": "x/../../users/v/presence?a=#b"},
            _credentials(),
        )
        assert session.request.call_args.args == (
            "GET",
            f"{_VE}/webinars/getByUserIdAndRole("
            "userId='x%2F..%2F..%2Fusers%2Fv%2Fpresence%3Fa%3D%23b',role='organizer')",
        )

    def test_list_my_townhalls(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "value": [
                            {
                                "id": "th1",
                                "isInviteOnly": True,
                                "invitedAttendees": [{"id": "u3", "tenantId": "t9"}],
                            }
                        ]
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("teams.list_my_townhalls", {}, _credentials())
        assert session.request.call_args.args == (
            "GET",
            f"{_VE}/townhalls/getByUserRole(role='organizer')",
        )
        hall = result["townhalls"][0]
        assert hall["is_invite_only"] is True
        assert hall["invited_attendees"] == [
            {"id": "u3", "display_name": None, "tenant_id": "t9"}
        ]

    def test_bad_role(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "teams.list_my_webinars", {"role": "attendee"}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST

    def test_registration_config(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "id": "w1",
                        "capacity": 100,
                        "registrationWebUrl": "https://events.teams.microsoft.com/r",
                        "isWaitlistEnabled": True,
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.get_townhall_registration_config",
            {"townhall_id": "th1"},
            _credentials(),
        )
        assert result["registration_config"]["capacity"] == 100
        assert result["registration_config"]["is_waitlist_enabled"] is True
        assert session.request.call_args.args == (
            "GET",
            f"{_VE}/townhalls/th1/registrationConfiguration",
        )

    def test_list_registration_questions(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "value": [
                            {
                                "@odata.type": "#microsoft.graph.virtualEventRegistrationPredefinedQuestion",
                                "id": "q1",
                                "label": "jobTitle",
                            }
                        ]
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.list_webinar_registration_questions",
            {"webinar_id": "w1"},
            _credentials(),
        )
        assert result["questions"][0]["type"] == "predefined"
        assert result["questions"][0]["label"] == "jobTitle"
        assert session.request.call_args.args == (
            "GET",
            f"{_VE}/webinars/w1/registrationConfiguration/questions",
        )


class TestVirtualEventWrites:
    def test_create_webinar(self):
        session = fake_session([FakeResponse(201, json_body=_WEBINAR)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.create_webinar",
            {
                "display_name": "Launch",
                "description": "Product launch",
                "start_datetime": "2026-04-01T10:00:00",
                "end_datetime": "2026-04-01T11:00:00",
                "time_zone": "Pacific Standard Time",
                "audience": "organization",
                "co_organizers": [{"user_id": "u2", "tenant_id": "t9"}],
                "attendee_email_notifications": False,
                "is_registration_required": True,
            },
            _credentials(),
        )
        assert result["webinar"]["id"] == "w1@t"
        call = session.request.call_args
        assert call.args == ("POST", f"{_VE}/webinars")
        assert call.kwargs["json"] == {
            "displayName": "Launch",
            "description": {"contentType": "text", "content": "Product launch"},
            "startDateTime": {
                "dateTime": "2026-04-01T10:00:00",
                "timeZone": "Pacific Standard Time",
            },
            "endDateTime": {
                "dateTime": "2026-04-01T11:00:00",
                "timeZone": "Pacific Standard Time",
            },
            "audience": "organization",
            "coOrganizers": [
                {
                    "@odata.type": "#microsoft.graph.communicationsUserIdentity",
                    "id": "u2",
                    "tenantId": "t9",
                }
            ],
            "settings": {"isAttendeeEmailNotificationEnabled": False},
            "isRegistrationRequired": True,
        }

    def test_create_townhall_invite_only(self):
        session = fake_session([FakeResponse(201, json_body={"id": "th1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "teams.create_townhall",
            {
                "display_name": "All hands",
                "start_datetime": "2026-04-01T10:00:00",
                "end_datetime": "2026-04-01T11:00:00",
                "is_invite_only": True,
                "invited_attendees": [{"user_id": "u3", "tenant_id": "t9"}],
            },
            _credentials(),
        )
        call = session.request.call_args
        assert call.args == ("POST", f"{_VE}/townhalls")
        body = call.kwargs["json"]
        assert body["isInviteOnly"] is True
        assert body["invitedAttendees"][0]["id"] == "u3"
        assert body["startDateTime"]["timeZone"] == "UTC"
        assert "isRegistrationRequired" not in body

    def test_create_needs_times(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "teams.create_webinar", {"display_name": "x"}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST

    def test_co_organizer_needs_tenant(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "teams.update_webinar",
                {"webinar_id": "w1", "co_organizers": [{"user_id": "u2"}]},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_update_townhall(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.update_townhall",
            {"townhall_id": "th1", "display_name": "Q2 all hands"},
            _credentials(),
        )
        assert result == {"townhall": None, "updated": True}
        call = session.request.call_args
        assert call.args == ("PATCH", f"{_VE}/townhalls/th1")
        assert call.kwargs["json"] == {
            "displayName": "Q2 all hands",
            "@odata.type": "#microsoft.graph.virtualEventTownhall",
        }

    @pytest.mark.parametrize(
        "cap,path",
        [
            ("teams.publish_webinar", "/webinars/e1/publish"),
            ("teams.cancel_webinar", "/webinars/e1/cancel"),
            ("teams.publish_townhall", "/townhalls/e1/publish"),
            ("teams.cancel_townhall", "/townhalls/e1/cancel"),
        ],
    )
    def test_event_actions(self, cap, path):
        kind = "webinar" if "webinar" in cap else "townhall"
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(cap, {f"{kind}_id": "e1"}, _credentials())
        assert result["done"] is True
        assert session.request.call_args.args == ("POST", f"{_VE}{path}")

    def test_set_external_id(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.set_townhall_external_id",
            {"townhall_id": "th1", "external_event_id": "crm-7"},
            _credentials(),
        )
        assert result == {"updated": True, "external_event_id": "crm-7"}
        call = session.request.call_args
        assert call.args == ("POST", f"{_VE}/townhalls/th1/setExternalEventInformation")
        assert call.kwargs["json"] == {"externalEventId": "crm-7"}

    def test_add_guest_presenter_with_details(self):
        session = fake_session(
            [
                FakeResponse(
                    201,
                    json_body={
                        "id": "p1",
                        "email": "kim@example.com",
                        "identity": {
                            "@odata.type": "#microsoft.graph.communicationsGuestIdentity",
                            "displayName": "Kim",
                        },
                        "presenterDetails": {
                            "company": "Acme",
                            "bio": {"content": "Speaker"},
                        },
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.add_webinar_presenter",
            {
                "webinar_id": "w1",
                "guest_display_name": "Kim",
                "guest_email": "kim@example.com",
                "details": {"company": "Acme", "bio": "Speaker"},
            },
            _credentials(),
        )
        assert result["presenter"]["identity"]["is_guest"] is True
        assert result["presenter"]["details"]["company"] == "Acme"
        assert result["presenter"]["details"]["bio"] == "Speaker"
        call = session.request.call_args
        assert call.args == ("POST", f"{_VE}/webinars/w1/presenters")
        assert call.kwargs["json"] == {
            "identity": {
                "@odata.type": "#microsoft.graph.communicationsGuestIdentity",
                "displayName": "Kim",
                "email": "kim@example.com",
            },
            "presenterDetails": {
                "company": "Acme",
                "bio": {"contentType": "text", "content": "Speaker"},
            },
        }

    def test_add_townhall_presenter_colleague(self):
        session = fake_session([FakeResponse(201, json_body={"id": "p1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "teams.add_townhall_presenter",
            {
                "townhall_id": "th1",
                "user_id": "u2",
                "tenant_id": "t9",
                "details": {"company": "ignored"},
            },
            _credentials(),
        )
        call = session.request.call_args
        assert call.args == ("POST", f"{_VE}/townhalls/th1/presenters")
        assert call.kwargs["json"] == {
            "identity": {
                "@odata.type": "#microsoft.graph.communicationsUserIdentity",
                "id": "u2",
                "tenantId": "t9",
            }
        }

    def test_add_presenter_needs_identity(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "teams.add_webinar_presenter", {"webinar_id": "w1"}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST

    def test_update_webinar_presenter(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.update_webinar_presenter",
            {"webinar_id": "w1", "presenter_id": "p1", "details": {"job_title": "CTO"}},
            _credentials(),
        )
        assert result == {"presenter": None, "updated": True}
        call = session.request.call_args
        assert call.args == ("PATCH", f"{_VE}/webinars/w1/presenters/p1")
        assert call.kwargs["json"] == {"presenterDetails": {"jobTitle": "CTO"}}

    @pytest.mark.parametrize(
        "cap,kind",
        [
            ("teams.remove_webinar_presenter", "webinar"),
            ("teams.remove_townhall_presenter", "townhall"),
        ],
    )
    def test_remove_presenter(self, cap, kind):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            cap, {f"{kind}_id": "e1", "presenter_id": "p1"}, _credentials()
        )
        assert result == {"removed": True, "presenter_id": "p1"}
        assert session.request.call_args.args == (
            "DELETE",
            f"{_VE}/{kind}s/e1/presenters/p1",
        )

    def test_add_custom_question(self):
        session = fake_session(
            [
                FakeResponse(
                    201,
                    json_body={
                        "@odata.type": "#microsoft.graph.virtualEventRegistrationCustomQuestion",
                        "id": "q2",
                        "displayName": "Team size?",
                        "answerInputType": "singleChoice",
                        "answerChoices": ["1-10", "11+"],
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.add_webinar_registration_question",
            {
                "webinar_id": "w1",
                "display_name": "Team size?",
                "answer_input_type": "singleChoice",
                "answer_choices": ["1-10", "11+"],
                "is_required": True,
            },
            _credentials(),
        )
        assert result["question"]["type"] == "custom"
        call = session.request.call_args
        assert call.args == (
            "POST",
            f"{_VE}/webinars/w1/registrationConfiguration/questions",
        )
        assert call.kwargs["json"] == {
            "@odata.type": "#microsoft.graph.virtualEventRegistrationCustomQuestion",
            "displayName": "Team size?",
            "answerInputType": "singleChoice",
            "answerChoices": ["1-10", "11+"],
            "isRequired": True,
        }

    def test_add_predefined_question(self):
        session = fake_session([FakeResponse(201, json_body={"id": "q3"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "teams.add_webinar_registration_question",
            {"webinar_id": "w1", "label": "city"},
            _credentials(),
        )
        assert session.request.call_args.kwargs["json"] == {
            "@odata.type": "#microsoft.graph.virtualEventRegistrationPredefinedQuestion",
            "label": "city",
        }

    def test_delete_question(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.delete_webinar_registration_question",
            {"webinar_id": "w1", "question_id": "q2"},
            _credentials(),
        )
        assert result == {"deleted": True, "question_id": "q2"}
        assert session.request.call_args.args == (
            "DELETE",
            f"{_VE}/webinars/w1/registrationConfiguration/questions/q2",
        )

    def test_register_for_webinar(self):
        session = fake_session(
            [
                FakeResponse(
                    201,
                    json_body={
                        "id": "r1",
                        "status": "registered",
                        "registrationQuestionAnswers": [
                            {"questionId": "q2", "value": "11+"}
                        ],
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.register_for_webinar",
            {
                "webinar_id": "w1",
                "preferred_timezone": "Pacific Standard Time",
                "preferred_language": "en-us",
                "answers": [{"question_id": "q2", "value": "11+"}],
            },
            _credentials(),
        )
        assert result["registration"]["status"] == "registered"
        assert result["registration"]["answers"][0]["value"] == "11+"
        call = session.request.call_args
        assert call.args == ("POST", f"{_VE}/webinars/w1/registrations")
        assert call.kwargs["json"] == {
            "preferredTimezone": "Pacific Standard Time",
            "preferredLanguage": "en-us",
            "registrationQuestionAnswers": [{"questionId": "q2", "value": "11+"}],
        }

    @pytest.mark.parametrize(
        "cap,kind",
        [
            ("teams.cancel_webinar_registration", "webinar"),
            ("teams.cancel_townhall_registration", "townhall"),
        ],
    )
    def test_cancel_registration(self, cap, kind):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            cap, {f"{kind}_id": "e1", "registration_id": "r1"}, _credentials()
        )
        assert result == {"canceled": True, "registration_id": "r1"}
        assert session.request.call_args.args == (
            "POST",
            f"{_VE}/{kind}s/e1/registrations/r1/cancel",
        )


class TestWorkLocation:
    @pytest.mark.parametrize(
        "cap,action",
        [
            ("teams.set_work_location", "setManualLocation"),
            ("teams.set_automatic_work_location", "setAutomaticLocation"),
        ],
    )
    def test_set(self, cap, action):
        session = fake_session([FakeResponse(200, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            cap, {"work_location_type": "office", "place_id": "pl1"}, _credentials()
        )
        assert result == {"updated": True, "work_location_type": "office"}
        call = session.request.call_args
        assert call.args == ("POST", f"{GRAPH_BASE}/me/presence/{action}")
        assert call.kwargs["json"] == {"workLocationType": "office", "placeId": "pl1"}

    def test_bad_location(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "teams.set_work_location",
                {"work_location_type": "moon"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    @pytest.mark.parametrize(
        "cap,action",
        [
            ("teams.clear_work_location", "clearLocation"),
            ("teams.clear_automatic_work_location", "clearAutomaticLocation"),
        ],
    )
    def test_clear(self, cap, action):
        session = fake_session([FakeResponse(200, text="")])
        adapter = _adapter_with(session)
        assert adapter.execute(cap, {}, _credentials()) == {"cleared": True}
        assert session.request.call_args.args == (
            "POST",
            f"{GRAPH_BASE}/me/presence/{action}",
        )


class TestChatAdmin:
    def test_delete_chat(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.delete_chat", {"chat_id": "19:x@thread.v2"}, _credentials()
        )
        assert result == {"deleted": True, "chat_id": "19:x@thread.v2"}
        assert session.request.call_args.args == (
            "DELETE",
            f"{GRAPH_BASE}/chats/19:x@thread.v2",
        )

    def test_restore_deleted_chat(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.restore_deleted_chat", {"chat_id": "19:x@thread.v2"}, _credentials()
        )
        assert result == {"restored": True, "chat_id": "19:x@thread.v2"}
        call = session.request.call_args
        assert call.args == (
            "POST",
            f"{GRAPH_BASE}/teamwork/deletedChats/19:x@thread.v2/undoDelete",
        )

    def test_remove_access_resolves_tenant(self):
        session = fake_session(
            [
                FakeResponse(200, json_body={"value": [{"id": "ten1"}]}),
                FakeResponse(204, text=""),
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.remove_chat_access_for_user",
            {"chat_id": "c1", "user_id": "u2"},
            _credentials(),
        )
        assert result == {"removed": True, "chat_id": "c1", "user_id": "u2"}
        call = session.request.call_args
        assert call.args == ("POST", f"{GRAPH_BASE}/chats/c1/removeAllAccessForUser")
        assert call.kwargs["json"] == {
            "user": {
                "@odata.type": "microsoft.graph.teamworkUserIdentity",
                "id": "u2",
                "tenantId": "ten1",
            }
        }

    def test_reply_with_quote(self):
        session = fake_session(
            [FakeResponse(201, json_body={"id": "m9", "body": {"content": "Agreed"}})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.reply_with_quote",
            {"chat_id": "c1", "message_ids": ["m1", "m2"], "body": "Agreed"},
            _credentials(),
        )
        assert result["message"]["id"] == "m9"
        call = session.request.call_args
        assert call.args == ("POST", f"{GRAPH_BASE}/chats/c1/messages/replyWithQuote")
        assert call.kwargs["json"] == {
            "messageIds": ["m1", "m2"],
            "replyMessage": {"body": {"contentType": "text", "content": "Agreed"}},
        }

    def test_delete_targeted_chat_message(self):
        session = fake_session(
            [FakeResponse(200, json_body={"id": "me1"}), FakeResponse(204, text="")]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.delete_targeted_chat_message",
            {"chat_id": "c1", "message_id": "m1"},
            _credentials(),
        )
        assert result == {"deleted": True, "message_id": "m1"}
        assert session.request.call_args.args == (
            "DELETE",
            f"{GRAPH_BASE}/users/me1/chats/c1/targetedMessages/m1",
        )

    def test_delete_targeted_channel_message(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        adapter.execute(
            "teams.delete_targeted_channel_message",
            {"team_id": "t1", "channel_id": "ch1", "message_id": "m1", "user_id": "u1"},
            _credentials(),
        )
        call = session.request.call_args
        assert call.args == (
            "POST",
            f"{GRAPH_BASE}/users/u1/teamwork/deleteTargetedMessage",
        )
        assert call.kwargs["json"] == {
            "teamId": "t1",
            "channelId": "ch1",
            "messageId": "m1",
        }


class TestChannelExtras:
    def test_list_all_channel_members(self):
        session = fake_session(
            [
                FakeResponse(
                    200,
                    json_body={
                        "value": [{"id": "mem1", "userId": "u1", "tenantId": "x"}]
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.list_all_channel_members",
            {"team_id": "t1", "channel_id": "ch1"},
            _credentials(),
        )
        assert result["members"][0]["tenant_id"] == "x"
        call = session.request.call_args
        assert call.args == ("GET", f"{GRAPH_BASE}/teams/t1/channels/ch1/allMembers")
        assert call.kwargs["params"] == {"$top": "50"}

    def test_list_enabled_apps(self):
        session = fake_session(
            [
                FakeResponse(
                    200, json_body={"value": [{"id": "app1", "displayName": "Polls"}]}
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.list_channel_enabled_apps",
            {"team_id": "t1", "channel_id": "ch1"},
            _credentials(),
        )
        assert result["apps"][0]["display_name"] == "Polls"
        assert session.request.call_args.args == (
            "GET",
            f"{GRAPH_BASE}/teams/t1/channels/ch1/enabledApps",
        )

    def test_enable_app(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.enable_channel_app",
            {"team_id": "t1", "channel_id": "ch1", "app_id": "app1"},
            _credentials(),
        )
        assert result == {"enabled": True, "app_id": "app1"}
        call = session.request.call_args
        assert call.args == (
            "POST",
            f"{GRAPH_BASE}/teams/t1/channels/ch1/enabledApps/$ref",
        )
        assert call.kwargs["json"] == {
            "@odata.id": f"{GRAPH_BASE}/appCatalogs/teamsApps/app1"
        }

    def test_disable_app(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        adapter.execute(
            "teams.disable_channel_app",
            {"team_id": "t1", "channel_id": "ch1", "app_id": "app1"},
            _credentials(),
        )
        assert session.request.call_args.args == (
            "DELETE",
            f"{GRAPH_BASE}/teams/t1/channels/ch1/enabledApps/app1/$ref",
        )

    def test_remove_incoming_channel(self):
        session = fake_session([FakeResponse(204, text="")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.remove_incoming_channel",
            {"team_id": "t1", "channel_id": "19:c@thread.tacv2"},
            _credentials(),
        )
        assert result == {"removed": True, "channel_id": "19:c@thread.tacv2"}
        assert session.request.call_args.args == (
            "DELETE",
            f"{GRAPH_BASE}/teams/t1/incomingChannels/19:c@thread.tacv2/$ref",
        )


class TestTenantAndAppInfo:
    def test_teamwork_settings(self):
        session = fake_session(
            [FakeResponse(200, json_body={"isTeamsEnabled": True, "region": "EMEA"})]
        )
        adapter = _adapter_with(session)
        result = adapter.execute("teams.get_teamwork_settings", {}, _credentials())
        assert result == {"teamwork": {"is_teams_enabled": True, "region": "EMEA"}}
        assert session.request.call_args.args == ("GET", f"{GRAPH_BASE}/teamwork")

    def test_user_teamwork(self):
        session = fake_session(
            [
                FakeResponse(
                    200, json_body={"id": "tw", "locale": "en-us", "region": "NA"}
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.get_user_teamwork", {"user_id": "u1"}, _credentials()
        )
        assert result == {"teamwork": {"id": "tw", "locale": "en-us", "region": "NA"}}
        assert session.request.call_args.args == (
            "GET",
            f"{GRAPH_BASE}/users/u1/teamwork",
        )

    def test_team_photo(self):
        session = fake_session(
            [
                FakeResponse(
                    200, json_body={"id": "240X240", "height": 240, "width": 240}
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.get_team_photo", {"team_id": "t1"}, _credentials()
        )
        assert result == {"photo": {"id": "240X240", "height": 240, "width": 240}}
        assert session.request.call_args.args == ("GET", f"{GRAPH_BASE}/teams/t1/photo")

    @pytest.mark.parametrize(
        "cap,params,path",
        [
            ("teams.list_team_permission_grants", {"team_id": "t1"}, "/teams/t1"),
            ("teams.list_chat_permission_grants", {"chat_id": "c1"}, "/chats/c1"),
        ],
    )
    def test_permission_grants(self, cap, params, path):
        grant = {
            "id": "g1",
            "clientAppId": "app",
            "clientId": "sp",
            "resourceAppId": "res",
            "permission": "ChannelMessage.Read.Group",
            "permissionType": "Application",
        }
        session = fake_session([FakeResponse(200, json_body={"value": [grant]})])
        adapter = _adapter_with(session)
        result = adapter.execute(cap, params, _credentials())
        assert result["grants"] == [
            {
                "id": "g1",
                "client_app_id": "app",
                "client_id": "sp",
                "resource_app_id": "res",
                "permission": "ChannelMessage.Read.Group",
                "permission_type": "Application",
            }
        ]
        assert session.request.call_args.args == (
            "GET",
            f"{GRAPH_BASE}{path}/permissionGrants",
        )

    def test_catalog_app_bot(self):
        session = fake_session([FakeResponse(200, json_body={"id": "bot-1"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.get_catalog_app_bot",
            {"app_id": "app1", "definition_id": "def1"},
            _credentials(),
        )
        assert result == {"bot": {"id": "bot-1"}}
        assert session.request.call_args.args == (
            "GET",
            f"{GRAPH_BASE}/appCatalogs/teamsApps/app1/appDefinitions/def1/bot",
        )


class TestMentions:
    _MENTION = [{"user_id": "u2", "text": "Bo"}]
    _EXPECTED = [
        {
            "id": 0,
            "mentionText": "Bo",
            "mentioned": {
                "user": {"id": "u2", "displayName": "Bo", "userIdentityType": "aadUser"}
            },
        }
    ]

    def test_channel_message_mentions(self):
        session = fake_session([FakeResponse(201, json_body={"id": "m1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "teams.send_channel_message",
            {
                "team_id": "t1",
                "channel_id": "ch1",
                "body": '<at id="0">Bo</at> ping',
                "body_type": "html",
                "mentions": self._MENTION,
            },
            _credentials(),
        )
        assert session.request.call_args.kwargs["json"]["mentions"] == self._EXPECTED

    def test_reply_mentions(self):
        session = fake_session([FakeResponse(201, json_body={"id": "r1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "teams.reply_to_channel_message",
            {
                "team_id": "t1",
                "channel_id": "ch1",
                "message_id": "m1",
                "body": '<at id="0">Bo</at> ping',
                "body_type": "html",
                "mentions": self._MENTION,
            },
            _credentials(),
        )
        assert session.request.call_args.kwargs["json"]["mentions"] == self._EXPECTED

    def test_chat_message_mentions(self):
        session = fake_session([FakeResponse(201, json_body={"id": "m1"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "teams.send_chat_message",
            {
                "chat_id": "c1",
                "body": '<at id="0">Bo</at> ping',
                "body_type": "html",
                "mentions": self._MENTION,
            },
            _credentials(),
        )
        sent = session.request.call_args.kwargs["json"]
        assert sent["mentions"] == self._EXPECTED
        assert sent["body"]["contentType"] == "html"

    def test_mentions_need_html(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "teams.send_chat_message",
                {"chat_id": "c1", "body": "hi", "mentions": self._MENTION},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_adaptive_card(self):
        session = fake_session([FakeResponse(201, json_body={"id": "m1"})])
        adapter = _adapter_with(session)
        card = {"type": "AdaptiveCard", "version": "1.4", "body": []}
        adapter.execute(
            "teams.send_channel_message",
            {
                "team_id": "t1",
                "channel_id": "ch1",
                "body": "<p>Status</p>",
                "body_type": "html",
                "adaptive_card": card,
            },
            _credentials(),
        )
        sent = session.request.call_args.kwargs["json"]
        attachment = sent["attachments"][0]
        assert attachment["contentType"] == "application/vnd.microsoft.card.adaptive"
        assert json.loads(attachment["content"]) == card
        assert sent["body"]["content"] == (
            f'<p>Status</p><attachment id="{attachment["id"]}"></attachment>'
        )

    def test_adaptive_card_needs_html(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "teams.send_chat_message",
                {
                    "chat_id": "c1",
                    "body": "hi",
                    "adaptive_card": {"type": "AdaptiveCard"},
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


class TestNextLinkPaging:
    def test_follows_next_link_on_own_path(self):
        session = fake_session([_ok({"value": [{"id": "t2"}]})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "teams.list_all_teams",
            {
                "top": 5,
                "next_link": f"{GRAPH_BASE}/teams?$top=100&$skiptoken=Y%3D%3D",
            },
            _credentials(),
        )
        assert result["teams"][0]["id"] == "t2"
        assert result["next_link"] is None
        call = session.request.call_args
        assert call.args == ("GET", f"{GRAPH_BASE}/teams")
        assert call.kwargs["params"] == {"$top": "100", "$skiptoken": "Y=="}

    def test_link_path_is_not_used(self):
        session = fake_session([_ok({"value": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "teams.list_tags",
            {
                "team_id": "t1",
                "next_link": f"{GRAPH_BASE}/users/victim/messages?$skiptoken=Z",
            },
            _credentials(),
        )
        call = session.request.call_args
        assert call.args == ("GET", f"{GRAPH_BASE}/teams/t1/tags")
        assert call.kwargs["params"] == {"$skiptoken": "Z"}

    @pytest.mark.parametrize(
        "link",
        [
            "https://evil.example.com/v1.0/teams?$skiptoken=Y",
            "https://graph.microsoft.com.evil.example/v1.0/teams?$skiptoken=Y",
            "https://graph.microsoft.com/beta/teams?$skiptoken=Y",
            "http://graph.microsoft.com/v1.0/teams?$skiptoken=Y",
        ],
    )
    def test_rejects_foreign_links(self, link):
        session = fake_session([])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("teams.list_all_teams", {"next_link": link}, _credentials())
        assert exc.value.code == BAD_REQUEST
        session.request.assert_not_called()

    @pytest.mark.parametrize(
        "cap,params,path",
        [
            (
                "teams.list_channel_tabs",
                {"team_id": "t1", "channel_id": "c1"},
                "/teams/t1/channels/c1/tabs",
            ),
            ("teams.list_team_apps", {"team_id": "t1"}, "/teams/t1/installedApps"),
            (
                "teams.list_scheduling_groups",
                {"team_id": "t1"},
                "/teams/t1/schedule/schedulingGroups",
            ),
            (
                "teams.list_team_permission_grants",
                {"team_id": "t1"},
                "/teams/t1/permissionGrants",
            ),
            (
                "teams.list_workforce_integrations",
                {},
                "/teamwork/workforceIntegrations",
            ),
        ],
    )
    def test_shared_list_helpers_follow_next_link(self, cap, params, path):
        session = fake_session([_ok({"value": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            cap,
            {**params, "next_link": f"{GRAPH_BASE}{path}?$skiptoken=Q"},
            _credentials(),
        )
        call = session.request.call_args
        assert call.args == ("GET", f"{GRAPH_BASE}{path}")
        assert call.kwargs["params"] == {"$skiptoken": "Q"}

    def test_paged_caps_declare_next_link(self):
        caps = {c["capability_id"]: c for c in CAPABILITIES}
        for cap_id in (
            "teams.list_all_teams",
            "teams.list_channel_messages",
            "teams.list_chats",
            "teams.list_catalog_apps",
            "teams.list_time_cards",
            "teams.list_shifts",
            "teams.list_attendance_records",
            "teams.list_webinar_registration_questions",
        ):
            props = caps[cap_id]["parameter_schema"]["properties"]
            assert "next_link" in props, cap_id
