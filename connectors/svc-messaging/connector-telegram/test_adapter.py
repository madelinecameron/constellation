"""Tests for the Telegram Bot adapter."""

import pytest
import requests
from clawband_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    INVALID_TOKEN,
    UPSTREAM_ERROR,
)
from clawband_connector.testing import FakeResponse, fake_session

from adapter import API_BASE, TelegramAdapter
from capabilities import CAPABILITIES


_TELEGRAM_DESTRUCTIVE = {
    "telegram.send_message",
    "telegram.send_photo",
    "telegram.send_document",
    "telegram.send_audio",
    "telegram.send_video",
    "telegram.send_voice",
    "telegram.send_animation",
    "telegram.send_media_group",
    "telegram.send_location",
    "telegram.send_contact",
    "telegram.send_poll",
    "telegram.send_dice",
    "telegram.forward_message",
    "telegram.copy_message",
    "telegram.edit_message_text",
    "telegram.edit_message_caption",
    "telegram.edit_message_reply_markup",
    "telegram.delete_message",
    "telegram.pin_chat_message",
    "telegram.unpin_chat_message",
    "telegram.create_forum_topic",
    "telegram.edit_forum_topic",
    "telegram.close_forum_topic",
    "telegram.leave_chat",
    "telegram.stop_poll",
    "telegram.set_my_commands",
    "telegram.set_webhook",
    "telegram.delete_webhook",
    "telegram.ban_chat_member",
    "telegram.restrict_chat_member",
    "telegram.promote_chat_member",
    "telegram.forward_messages",
    "telegram.copy_messages",
    "telegram.send_live_photo",
    "telegram.send_video_note",
    "telegram.send_venue",
    "telegram.send_sticker",
    "telegram.send_rich_message",
    "telegram.send_message_draft",
    "telegram.send_rich_message_draft",
    "telegram.set_message_reaction",
    "telegram.delete_messages",
    "telegram.unpin_all_chat_messages",
    "telegram.edit_message_media",
    "telegram.edit_message_live_location",
    "telegram.stop_message_live_location",
    "telegram.edit_ephemeral_message_text",
    "telegram.edit_ephemeral_message_media",
    "telegram.edit_ephemeral_message_caption",
    "telegram.edit_ephemeral_message_reply_markup",
    "telegram.delete_ephemeral_message",
    "telegram.approve_suggested_post",
    "telegram.decline_suggested_post",
    "telegram.answer_guest_query",
    "telegram.answer_web_app_query",
    "telegram.save_prepared_inline_message",
    "telegram.save_prepared_keyboard_button",
    "telegram.send_game",
    "telegram.set_game_score",
    "telegram.reopen_forum_topic",
    "telegram.delete_forum_topic",
    "telegram.unpin_all_forum_topic_messages",
    "telegram.edit_general_forum_topic",
    "telegram.close_general_forum_topic",
    "telegram.reopen_general_forum_topic",
    "telegram.hide_general_forum_topic",
    "telegram.unhide_general_forum_topic",
    "telegram.unpin_all_general_forum_topic_messages",
    "telegram.unban_chat_member",
    "telegram.set_chat_administrator_custom_title",
    "telegram.set_chat_member_tag",
    "telegram.ban_chat_sender_chat",
    "telegram.unban_chat_sender_chat",
    "telegram.set_chat_permissions",
    "telegram.export_chat_invite_link",
    "telegram.create_chat_invite_link",
    "telegram.edit_chat_invite_link",
    "telegram.create_chat_subscription_invite_link",
    "telegram.edit_chat_subscription_invite_link",
    "telegram.revoke_chat_invite_link",
    "telegram.approve_chat_join_request",
    "telegram.decline_chat_join_request",
    "telegram.answer_chat_join_request_query",
    "telegram.send_chat_join_request_web_app",
    "telegram.delete_chat_photo",
    "telegram.set_chat_title",
    "telegram.set_chat_description",
    "telegram.set_chat_sticker_set",
    "telegram.delete_chat_sticker_set",
    "telegram.delete_message_reaction",
    "telegram.delete_all_message_reactions",
    "telegram.set_user_emoji_status",
    "telegram.delete_my_commands",
    "telegram.set_my_name",
    "telegram.set_my_description",
    "telegram.set_my_short_description",
    "telegram.remove_my_profile_photo",
    "telegram.set_chat_menu_button",
    "telegram.set_my_default_administrator_rights",
    "telegram.set_managed_bot_access_settings",
    "telegram.set_passport_data_errors",
    "telegram.send_checklist",
    "telegram.edit_message_checklist",
    "telegram.read_business_message",
    "telegram.delete_business_messages",
    "telegram.set_business_account_name",
    "telegram.set_business_account_username",
    "telegram.set_business_account_bio",
    "telegram.remove_business_account_profile_photo",
    "telegram.set_business_account_gift_settings",
    "telegram.transfer_business_account_stars",
    "telegram.convert_gift_to_stars",
    "telegram.upgrade_gift",
    "telegram.transfer_gift",
    "telegram.repost_story",
    "telegram.delete_story",
    "telegram.send_gift",
    "telegram.gift_premium_subscription",
    "telegram.send_paid_media",
    "telegram.send_invoice",
    "telegram.create_invoice_link",
    "telegram.answer_shipping_query",
    "telegram.answer_pre_checkout_query",
    "telegram.refund_star_payment",
    "telegram.edit_user_star_subscription",
    "telegram.create_new_sticker_set",
    "telegram.add_sticker_to_set",
    "telegram.set_sticker_position_in_set",
    "telegram.delete_sticker_from_set",
    "telegram.replace_sticker_in_set",
    "telegram.set_sticker_emoji_list",
    "telegram.set_sticker_keywords",
    "telegram.set_sticker_mask_position",
    "telegram.set_sticker_set_title",
    "telegram.set_sticker_set_thumbnail",
    "telegram.set_custom_emoji_sticker_set_thumbnail",
    "telegram.delete_sticker_set",
}


class TestSpecAudit:
    """Spec-audit: destructive flag + confirm gate."""

    def test_destructive_flag_matches_spec(self):
        for cap in CAPABILITIES:
            expected = cap["capability_id"] in _TELEGRAM_DESTRUCTIVE
            assert bool(cap.get("destructive")) is expected, (
                f"{cap['capability_id']}: destructive mismatch"
            )

    def test_scope_options_cover_every_capability(self):
        cap_ids = {cap["capability_id"] for cap in CAPABILITIES}
        # _SCOPE_OPTIONS is duplicated onto every cap; pick the first one.
        scoped: set[str] = set()
        for scope in CAPABILITIES[0]["scope_options"]:
            scoped.update(scope["capabilities"])
        missing = cap_ids - scoped
        assert not missing, f"capabilities missing from scope_options: {missing}"


def _adapter_with(session) -> TelegramAdapter:
    adapter = TelegramAdapter()
    bound = session
    adapter._http_factory = lambda session=None, **kw: HTTPClient(
        base_url=API_BASE, session=bound, backoff_base=0, backoff_max=0, **kw
    )
    return adapter


def _credentials() -> dict:
    return {"access_token": "12345:abcdef"}


def _ok(result):
    return FakeResponse(200, json_body={"ok": True, "result": result})


def _err(description="boom"):
    return FakeResponse(200, json_body={"ok": False, "description": description})


# ---- get_me / get_chat -----------------------------------------------------


class TestGetMe:
    def test_returns_bot(self):
        session = fake_session([_ok({"id": 7, "is_bot": True, "username": "mybot"})])
        adapter = _adapter_with(session)
        result = adapter.execute("telegram.get_me", {}, _credentials())
        assert result["bot"]["username"] == "mybot"
        url = session.request.call_args.args[1]
        assert "/bot12345:abcdef/getMe" in url

    def test_ok_false_raises(self):
        session = fake_session([_err("Unauthorized")])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("telegram.get_me", {}, _credentials())
        assert exc.value.code == UPSTREAM_ERROR

    def test_missing_token(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("telegram.get_me", {}, {})
        assert exc.value.code == BAD_REQUEST


class TestVerify:
    def test_success_makes_one_request(self):
        session = fake_session([_ok({"id": 7, "is_bot": True})])
        adapter = _adapter_with(session)
        result = adapter.verify(_credentials())
        assert result["verified"] is True
        assert result["verified_capability_id"] == "telegram.get_me"
        session.request.assert_called_once()
        assert session.request.call_args.args[1] == f"{API_BASE}/bot12345:abcdef/getMe"

    def test_401_is_invalid_token_without_fallback(self):
        session = fake_session(
            [
                FakeResponse(
                    401,
                    json_body={
                        "ok": False,
                        "error_code": 401,
                        "description": "Unauthorized",
                    },
                )
            ]
        )
        adapter = _adapter_with(session)
        result = adapter.verify(_credentials())
        assert result["verified"] is False
        assert result["error_code"] == INVALID_TOKEN
        session.request.assert_called_once()

    def test_probe_is_declared_and_not_destructive(self):
        cap = next(c for c in CAPABILITIES if c["capability_id"] == "telegram.get_me")
        assert not cap.get("destructive")


class TestUnknownCapability:
    def test_unknown_capability_raises(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("telegram.bogus", {}, _credentials())
        assert exc.value.code == BAD_REQUEST


# ---- chat read -------------------------------------------------------------


class TestChatRead:
    def test_get_chat(self):
        session = fake_session([_ok({"id": 100, "type": "private"})])
        adapter = _adapter_with(session)
        result = adapter.execute("telegram.get_chat", {"chat_id": 100}, _credentials())
        assert result["chat"]["id"] == 100

    def test_get_chat_requires_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("telegram.get_chat", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_get_chat_member(self):
        session = fake_session([_ok({"status": "member", "user": {"id": 7}})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "telegram.get_chat_member",
            {"chat_id": 100, "user_id": 7},
            _credentials(),
        )
        assert result["member"]["status"] == "member"
        body = session.request.call_args.kwargs["json"]
        assert body == {"chat_id": 100, "user_id": 7}

    def test_get_chat_member_missing_user(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "telegram.get_chat_member", {"chat_id": 100}, _credentials()
            )
        assert exc.value.code == BAD_REQUEST

    def test_get_chat_member_count(self):
        session = fake_session([_ok(42)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "telegram.get_chat_member_count",
            {"chat_id": 100},
            _credentials(),
        )
        assert result == {"count": 42}

    def test_get_chat_administrators(self):
        session = fake_session([_ok([{"user": {"id": 1}, "status": "creator"}])])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "telegram.get_chat_administrators",
            {"chat_id": 100},
            _credentials(),
        )
        assert result["administrators"][0]["status"] == "creator"

    def test_get_user_profile_photos(self):
        session = fake_session([_ok({"total_count": 1, "photos": []})])
        adapter = _adapter_with(session)
        adapter.execute(
            "telegram.get_user_profile_photos",
            {"user_id": 7, "limit": 5, "offset": 0},
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body == {"user_id": 7, "limit": 5, "offset": 0}

    def test_get_file(self):
        session = fake_session([_ok({"file_id": "F", "file_path": "p"})])
        adapter = _adapter_with(session)
        result = adapter.execute("telegram.get_file", {"file_id": "F"}, _credentials())
        assert result["file"]["file_path"] == "p"

    def test_get_my_commands(self):
        session = fake_session([_ok([{"command": "start", "description": "Begin"}])])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "telegram.get_my_commands",
            {"language_code": "en"},
            _credentials(),
        )
        assert result["commands"][0]["command"] == "start"
        body = session.request.call_args.kwargs["json"]
        assert body == {"language_code": "en"}

    def test_get_my_commands_no_args(self):
        session = fake_session([_ok([])])
        adapter = _adapter_with(session)
        result = adapter.execute("telegram.get_my_commands", {}, _credentials())
        assert result == {"commands": []}

    def test_get_webhook_info(self):
        session = fake_session([_ok({"url": "https://x.example/h"})])
        adapter = _adapter_with(session)
        result = adapter.execute("telegram.get_webhook_info", {}, _credentials())
        assert result["info"]["url"] == "https://x.example/h"


# ---- send_message ----------------------------------------------------------


class TestSendMessage:
    def test_minimal(self):
        session = fake_session([_ok({"message_id": 1, "text": "hi"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "telegram.send_message",
            {"chat_id": 100, "text": "hi"},
            _credentials(),
        )
        assert result["message"]["message_id"] == 1
        body = session.request.call_args.kwargs["json"]
        assert body == {"chat_id": 100, "text": "hi"}

    def test_with_options(self):
        session = fake_session([_ok({"message_id": 1})])
        adapter = _adapter_with(session)
        adapter.execute(
            "telegram.send_message",
            {
                "chat_id": "@channelusername",
                "text": "*bold*",
                "parse_mode": "MarkdownV2",
                "disable_notification": True,
                "reply_to_message_id": 5,
                "message_thread_id": 9,
            },
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body["parse_mode"] == "MarkdownV2"
        assert body["disable_notification"] is True
        assert body["reply_parameters"] == {"message_id": 5}
        assert body["message_thread_id"] == 9


# ---- media -----------------------------------------------------------------


class TestMediaSends:
    def test_send_photo(self):
        session = fake_session([_ok({"message_id": 1})])
        adapter = _adapter_with(session)
        adapter.execute(
            "telegram.send_photo",
            {"chat_id": 100, "photo": "https://x/p.jpg", "caption": "hi"},
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body["photo"] == "https://x/p.jpg"
        assert body["caption"] == "hi"

    def test_send_photo_missing_photo(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "telegram.send_photo",
                {"chat_id": 100},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_send_document(self):
        session = fake_session([_ok({"message_id": 1})])
        adapter = _adapter_with(session)
        adapter.execute(
            "telegram.send_document",
            {"chat_id": 100, "document": "file_id_X", "caption": "doc"},
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body["document"] == "file_id_X"

    def test_send_audio_full(self):
        session = fake_session([_ok({"message_id": 1})])
        adapter = _adapter_with(session)
        adapter.execute(
            "telegram.send_audio",
            {
                "chat_id": 100,
                "audio": "url",
                "performer": "p",
                "title": "t",
                "duration": 60,
            },
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body["performer"] == "p"
        assert body["title"] == "t"
        assert body["duration"] == 60

    def test_send_video(self):
        session = fake_session([_ok({"message_id": 1})])
        adapter = _adapter_with(session)
        adapter.execute(
            "telegram.send_video",
            {"chat_id": 100, "video": "url", "supports_streaming": True},
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body["supports_streaming"] is True

    def test_send_voice(self):
        session = fake_session([_ok({"message_id": 1})])
        adapter = _adapter_with(session)
        adapter.execute(
            "telegram.send_voice",
            {"chat_id": 100, "voice": "url", "duration": 10},
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body["duration"] == 10

    def test_send_animation(self):
        session = fake_session([_ok({"message_id": 1})])
        adapter = _adapter_with(session)
        adapter.execute(
            "telegram.send_animation",
            {"chat_id": 100, "animation": "url", "caption": "gif"},
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body["animation"] == "url"
        assert body["caption"] == "gif"

    def test_send_media_group_ok(self):
        session = fake_session([_ok([{"message_id": 1}, {"message_id": 2}])])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "telegram.send_media_group",
            {
                "chat_id": 100,
                "media": [
                    {"type": "photo", "media": "u1"},
                    {"type": "photo", "media": "u2"},
                ],
            },
            _credentials(),
        )
        assert len(result["messages"]) == 2

    def test_send_media_group_too_few(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "telegram.send_media_group",
                {
                    "chat_id": 100,
                    "media": [{"type": "photo", "media": "u1"}],
                },
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_send_location(self):
        session = fake_session([_ok({"message_id": 1})])
        adapter = _adapter_with(session)
        adapter.execute(
            "telegram.send_location",
            {"chat_id": 100, "latitude": 1.5, "longitude": -2.5},
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body == {"chat_id": 100, "latitude": 1.5, "longitude": -2.5}

    def test_send_contact(self):
        session = fake_session([_ok({"message_id": 1})])
        adapter = _adapter_with(session)
        adapter.execute(
            "telegram.send_contact",
            {
                "chat_id": 100,
                "phone_number": "+15551234567",
                "first_name": "Ada",
                "last_name": "Lovelace",
            },
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body["phone_number"] == "+15551234567"
        assert body["last_name"] == "Lovelace"

    def test_send_poll_ok(self):
        session = fake_session([_ok({"message_id": 1})])
        adapter = _adapter_with(session)
        adapter.execute(
            "telegram.send_poll",
            {
                "chat_id": 100,
                "question": "?",
                "options": ["a", "b"],
                "is_anonymous": False,
                "type": "regular",
            },
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body["options"] == ["a", "b"]
        assert body["is_anonymous"] is False

    def test_send_poll_too_few_options(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "telegram.send_poll",
                {"chat_id": 100, "question": "?", "options": []},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_send_dice(self):
        session = fake_session([_ok({"message_id": 1, "dice": {"value": 4}})])
        adapter = _adapter_with(session)
        adapter.execute(
            "telegram.send_dice",
            {"chat_id": 100, "emoji": "\U0001f3b2"},
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body["emoji"] == "\U0001f3b2"

    def test_send_chat_action(self):
        session = fake_session([_ok(True)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "telegram.send_chat_action",
            {"chat_id": 100, "action": "typing"},
            _credentials(),
        )
        assert result == {"sent": True}

    def test_send_chat_action_requires_action(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "telegram.send_chat_action",
                {"chat_id": 100},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


# ---- forward / copy --------------------------------------------------------


class TestForwardCopy:
    def test_forward(self):
        session = fake_session([_ok({"message_id": 9})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "telegram.forward_message",
            {"chat_id": 200, "from_chat_id": 100, "message_id": 1},
            _credentials(),
        )
        assert result["message"]["message_id"] == 9
        body = session.request.call_args.kwargs["json"]
        assert body == {"chat_id": 200, "from_chat_id": 100, "message_id": 1}

    def test_forward_missing_from(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "telegram.forward_message",
                {"chat_id": 200, "message_id": 1},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_copy_with_caption(self):
        session = fake_session([_ok({"message_id": 9})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "telegram.copy_message",
            {
                "chat_id": 200,
                "from_chat_id": 100,
                "message_id": 1,
                "caption": "copied",
            },
            _credentials(),
        )
        assert result["message_id"]["message_id"] == 9
        body = session.request.call_args.kwargs["json"]
        assert body["caption"] == "copied"


# ---- edits / delete / pins -------------------------------------------------


class TestEditDeletePins:
    def test_edit_text_chat_msg_id(self):
        session = fake_session([_ok({"message_id": 1, "text": "new"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "telegram.edit_message_text",
            {"chat_id": 100, "message_id": 1, "text": "new"},
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body == {"chat_id": 100, "message_id": 1, "text": "new"}

    def test_edit_text_inline_only(self):
        session = fake_session([_ok({})])
        adapter = _adapter_with(session)
        adapter.execute(
            "telegram.edit_message_text",
            {"inline_message_id": "iid", "text": "new"},
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body["inline_message_id"] == "iid"

    def test_edit_text_requires_target(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "telegram.edit_message_text",
                {"text": "x"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_edit_caption(self):
        session = fake_session([_ok({"message_id": 1, "caption": "new"})])
        adapter = _adapter_with(session)
        adapter.execute(
            "telegram.edit_message_caption",
            {"chat_id": 100, "message_id": 1, "caption": "new"},
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body == {"chat_id": 100, "message_id": 1, "caption": "new"}

    def test_edit_caption_requires_target(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "telegram.edit_message_caption",
                {"caption": "x"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_edit_reply_markup_inline(self):
        session = fake_session([_ok({"message_id": 1})])
        adapter = _adapter_with(session)
        adapter.execute(
            "telegram.edit_message_reply_markup",
            {
                "inline_message_id": "iid",
                "reply_markup": {"inline_keyboard": []},
            },
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body["inline_message_id"] == "iid"
        assert body["reply_markup"] == {"inline_keyboard": []}

    def test_delete(self):
        session = fake_session([_ok(True)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "telegram.delete_message",
            {"chat_id": 100, "message_id": 1},
            _credentials(),
        )
        assert result == {"deleted": True, "message_id": 1}

    def test_pin(self):
        session = fake_session([_ok(True)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "telegram.pin_chat_message",
            {"chat_id": 100, "message_id": 1, "disable_notification": True},
            _credentials(),
        )
        assert result == {"pinned": True}
        body = session.request.call_args.kwargs["json"]
        assert body["disable_notification"] is True

    def test_unpin_specific(self):
        session = fake_session([_ok(True)])
        adapter = _adapter_with(session)
        adapter.execute(
            "telegram.unpin_chat_message",
            {"chat_id": 100, "message_id": 1},
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body == {"chat_id": 100, "message_id": 1}

    def test_unpin_latest(self):
        session = fake_session([_ok(True)])
        adapter = _adapter_with(session)
        adapter.execute(
            "telegram.unpin_chat_message",
            {"chat_id": 100},
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body == {"chat_id": 100}


# ---- callbacks / inline ----------------------------------------------------


class TestCallbacksInline:
    def test_answer_callback(self):
        session = fake_session([_ok(True)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "telegram.answer_callback_query",
            {"callback_query_id": "cq1", "text": "ok", "show_alert": False},
            _credentials(),
        )
        assert result == {"answered": True}

    def test_answer_callback_requires_id(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "telegram.answer_callback_query",
                {"text": "ok"},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_answer_inline(self):
        session = fake_session([_ok(True)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "telegram.answer_inline_query",
            {
                "inline_query_id": "iq1",
                "results": [{"type": "article", "id": "1"}],
                "cache_time": 60,
            },
            _credentials(),
        )
        assert result == {"answered": True}


# ---- forum topics ----------------------------------------------------------


class TestForumTopics:
    def test_create(self):
        session = fake_session([_ok({"message_thread_id": 5, "name": "Topic"})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "telegram.create_forum_topic",
            {"chat_id": 100, "name": "Topic"},
            _credentials(),
        )
        assert result["topic"]["message_thread_id"] == 5

    def test_create_missing_name(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "telegram.create_forum_topic",
                {"chat_id": 100},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_edit(self):
        session = fake_session([_ok(True)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "telegram.edit_forum_topic",
            {
                "chat_id": 100,
                "message_thread_id": 5,
                "name": "Renamed",
            },
            _credentials(),
        )
        assert result == {"edited": True}

    def test_close(self):
        session = fake_session([_ok(True)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "telegram.close_forum_topic",
            {"chat_id": 100, "message_thread_id": 5},
            _credentials(),
        )
        assert result == {"closed": True}


# ---- chat membership / polls ----------------------------------------------


class TestChatMembershipPolls:
    def test_leave_chat(self):
        session = fake_session([_ok(True)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "telegram.leave_chat", {"chat_id": 100}, _credentials()
        )
        assert result == {"left": True}

    def test_stop_poll(self):
        session = fake_session([_ok({"id": "p1", "is_closed": True})])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "telegram.stop_poll",
            {"chat_id": 100, "message_id": 1},
            _credentials(),
        )
        assert result["poll"]["is_closed"] is True

    def test_stop_poll_missing_message(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("telegram.stop_poll", {"chat_id": 100}, _credentials())
        assert exc.value.code == BAD_REQUEST


# ---- updates / webhook / commands -----------------------------------------


class TestUpdatesWebhook:
    def test_get_updates(self):
        session = fake_session([_ok([{"update_id": 1}])])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "telegram.get_updates",
            {"offset": 5, "limit": 10},
            _credentials(),
        )
        assert result["updates"] == [{"update_id": 1}]
        body = session.request.call_args.kwargs["json"]
        assert body == {"offset": 5, "limit": 10}

    def test_set_my_commands(self):
        session = fake_session([_ok(True)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "telegram.set_my_commands",
            {
                "commands": [
                    {"command": "start", "description": "Begin"},
                    {"command": "help", "description": "Help"},
                ],
                "language_code": "en",
            },
            _credentials(),
        )
        assert result == {"set": True}
        body = session.request.call_args.kwargs["json"]
        assert len(body["commands"]) == 2

    def test_set_my_commands_missing(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("telegram.set_my_commands", {}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_set_webhook(self):
        session = fake_session([_ok(True)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "telegram.set_webhook",
            {"url": "https://example.com/hook", "secret_token": "S"},
            _credentials(),
        )
        assert result == {"set": True}
        body = session.request.call_args.kwargs["json"]
        assert body["url"] == "https://example.com/hook"
        assert body["secret_token"] == "S"

    def test_delete_webhook(self):
        session = fake_session([_ok(True)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "telegram.delete_webhook",
            {"drop_pending_updates": True},
            _credentials(),
        )
        assert result == {"deleted": True}


# ---- moderation ------------------------------------------------------------


class TestModeration:
    def test_ban(self):
        session = fake_session([_ok(True)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "telegram.ban_chat_member",
            {
                "chat_id": 100,
                "user_id": 7,
                "until_date": 1700000000,
                "revoke_messages": True,
            },
            _credentials(),
        )
        assert result == {"banned": True}
        body = session.request.call_args.kwargs["json"]
        assert body["revoke_messages"] is True

    def test_ban_missing_user(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "telegram.ban_chat_member",
                {"chat_id": 100},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_restrict(self):
        session = fake_session([_ok(True)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "telegram.restrict_chat_member",
            {
                "chat_id": 100,
                "user_id": 7,
                "permissions": {"can_send_messages": False},
            },
            _credentials(),
        )
        assert result == {"restricted": True}

    def test_restrict_missing_permissions(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "telegram.restrict_chat_member",
                {"chat_id": 100, "user_id": 7},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_promote(self):
        session = fake_session([_ok(True)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "telegram.promote_chat_member",
            {
                "chat_id": 100,
                "user_id": 7,
                "can_delete_messages": True,
                "can_restrict_members": True,
            },
            _credentials(),
        )
        assert result == {"promoted": True}
        body = session.request.call_args.kwargs["json"]
        assert body["can_delete_messages"] is True


# ---- table-driven Bot API methods -----------------------------------------

# capability_id -> (Bot API method, result key, result coerced to bool)
_SIMPLE_CASES = {
    # Messages, reactions and edits
    "telegram.forward_messages": ("forwardMessages", "message_ids", False),
    "telegram.copy_messages": ("copyMessages", "message_ids", False),
    "telegram.send_live_photo": ("sendLivePhoto", "message", False),
    "telegram.send_video_note": ("sendVideoNote", "message", False),
    "telegram.send_venue": ("sendVenue", "message", False),
    "telegram.send_sticker": ("sendSticker", "message", False),
    "telegram.send_rich_message": ("sendRichMessage", "message", False),
    "telegram.send_message_draft": ("sendMessageDraft", "sent", True),
    "telegram.send_rich_message_draft": ("sendRichMessageDraft", "sent", True),
    "telegram.set_message_reaction": ("setMessageReaction", "set", True),
    "telegram.delete_messages": ("deleteMessages", "deleted", True),
    "telegram.unpin_all_chat_messages": ("unpinAllChatMessages", "unpinned", True),
    "telegram.edit_message_media": ("editMessageMedia", "message", False),
    "telegram.edit_message_live_location": (
        "editMessageLiveLocation",
        "message",
        False,
    ),
    "telegram.stop_message_live_location": (
        "stopMessageLiveLocation",
        "message",
        False,
    ),
    "telegram.edit_ephemeral_message_text": (
        "editEphemeralMessageText",
        "edited",
        True,
    ),
    "telegram.edit_ephemeral_message_media": (
        "editEphemeralMessageMedia",
        "edited",
        True,
    ),
    "telegram.edit_ephemeral_message_caption": (
        "editEphemeralMessageCaption",
        "edited",
        True,
    ),
    "telegram.edit_ephemeral_message_reply_markup": (
        "editEphemeralMessageReplyMarkup",
        "edited",
        True,
    ),
    "telegram.delete_ephemeral_message": ("deleteEphemeralMessage", "deleted", True),
    "telegram.approve_suggested_post": ("approveSuggestedPost", "approved", True),
    "telegram.decline_suggested_post": ("declineSuggestedPost", "declined", True),
    "telegram.answer_guest_query": ("answerGuestQuery", "message", False),
    "telegram.answer_web_app_query": ("answerWebAppQuery", "message", False),
    "telegram.save_prepared_inline_message": (
        "savePreparedInlineMessage",
        "prepared_message",
        False,
    ),
    "telegram.save_prepared_keyboard_button": (
        "savePreparedKeyboardButton",
        "prepared_button",
        False,
    ),
    "telegram.get_user_profile_audios": ("getUserProfileAudios", "audios", False),
    "telegram.get_user_personal_chat_messages": (
        "getUserPersonalChatMessages",
        "messages",
        False,
    ),
    "telegram.get_user_chat_boosts": ("getUserChatBoosts", "boosts", False),
    "telegram.send_game": ("sendGame", "message", False),
    "telegram.set_game_score": ("setGameScore", "message", False),
    "telegram.get_game_high_scores": ("getGameHighScores", "high_scores", False),
    # Forum topics
    "telegram.get_forum_topic_icon_stickers": (
        "getForumTopicIconStickers",
        "stickers",
        False,
    ),
    "telegram.reopen_forum_topic": ("reopenForumTopic", "reopened", True),
    "telegram.delete_forum_topic": ("deleteForumTopic", "deleted", True),
    "telegram.unpin_all_forum_topic_messages": (
        "unpinAllForumTopicMessages",
        "unpinned",
        True,
    ),
    "telegram.edit_general_forum_topic": ("editGeneralForumTopic", "edited", True),
    "telegram.close_general_forum_topic": ("closeGeneralForumTopic", "closed", True),
    "telegram.reopen_general_forum_topic": (
        "reopenGeneralForumTopic",
        "reopened",
        True,
    ),
    "telegram.hide_general_forum_topic": ("hideGeneralForumTopic", "hidden", True),
    "telegram.unhide_general_forum_topic": (
        "unhideGeneralForumTopic",
        "unhidden",
        True,
    ),
    "telegram.unpin_all_general_forum_topic_messages": (
        "unpinAllGeneralForumTopicMessages",
        "unpinned",
        True,
    ),
    # Chat administration and invite links
    "telegram.unban_chat_member": ("unbanChatMember", "unbanned", True),
    "telegram.set_chat_administrator_custom_title": (
        "setChatAdministratorCustomTitle",
        "set",
        True,
    ),
    "telegram.set_chat_member_tag": ("setChatMemberTag", "set", True),
    "telegram.ban_chat_sender_chat": ("banChatSenderChat", "banned", True),
    "telegram.unban_chat_sender_chat": ("unbanChatSenderChat", "unbanned", True),
    "telegram.set_chat_permissions": ("setChatPermissions", "set", True),
    "telegram.export_chat_invite_link": ("exportChatInviteLink", "invite_link", False),
    "telegram.create_chat_invite_link": ("createChatInviteLink", "invite_link", False),
    "telegram.edit_chat_invite_link": ("editChatInviteLink", "invite_link", False),
    "telegram.create_chat_subscription_invite_link": (
        "createChatSubscriptionInviteLink",
        "invite_link",
        False,
    ),
    "telegram.edit_chat_subscription_invite_link": (
        "editChatSubscriptionInviteLink",
        "invite_link",
        False,
    ),
    "telegram.revoke_chat_invite_link": ("revokeChatInviteLink", "invite_link", False),
    "telegram.approve_chat_join_request": ("approveChatJoinRequest", "approved", True),
    "telegram.decline_chat_join_request": ("declineChatJoinRequest", "declined", True),
    "telegram.answer_chat_join_request_query": (
        "answerChatJoinRequestQuery",
        "answered",
        True,
    ),
    "telegram.send_chat_join_request_web_app": (
        "sendChatJoinRequestWebApp",
        "sent",
        True,
    ),
    "telegram.delete_chat_photo": ("deleteChatPhoto", "deleted", True),
    "telegram.set_chat_title": ("setChatTitle", "set", True),
    "telegram.set_chat_description": ("setChatDescription", "set", True),
    "telegram.set_chat_sticker_set": ("setChatStickerSet", "set", True),
    "telegram.delete_chat_sticker_set": ("deleteChatStickerSet", "deleted", True),
    "telegram.delete_message_reaction": ("deleteMessageReaction", "deleted", True),
    "telegram.delete_all_message_reactions": (
        "deleteAllMessageReactions",
        "deleted",
        True,
    ),
    "telegram.set_user_emoji_status": ("setUserEmojiStatus", "set", True),
    # Bot profile and settings
    "telegram.get_my_name": ("getMyName", "name", False),
    "telegram.get_my_description": ("getMyDescription", "description", False),
    "telegram.get_my_short_description": (
        "getMyShortDescription",
        "short_description",
        False,
    ),
    "telegram.get_chat_menu_button": ("getChatMenuButton", "menu_button", False),
    "telegram.get_my_default_administrator_rights": (
        "getMyDefaultAdministratorRights",
        "rights",
        False,
    ),
    "telegram.get_managed_bot_access_settings": (
        "getManagedBotAccessSettings",
        "settings",
        False,
    ),
    "telegram.delete_my_commands": ("deleteMyCommands", "deleted", True),
    "telegram.set_my_name": ("setMyName", "set", True),
    "telegram.set_my_description": ("setMyDescription", "set", True),
    "telegram.set_my_short_description": ("setMyShortDescription", "set", True),
    "telegram.remove_my_profile_photo": ("removeMyProfilePhoto", "removed", True),
    "telegram.set_chat_menu_button": ("setChatMenuButton", "set", True),
    "telegram.set_my_default_administrator_rights": (
        "setMyDefaultAdministratorRights",
        "set",
        True,
    ),
    "telegram.set_managed_bot_access_settings": (
        "setManagedBotAccessSettings",
        "set",
        True,
    ),
    "telegram.set_passport_data_errors": ("setPassportDataErrors", "set", True),
    # Business accounts
    "telegram.get_business_connection": ("getBusinessConnection", "connection", False),
    "telegram.send_checklist": ("sendChecklist", "message", False),
    "telegram.edit_message_checklist": ("editMessageChecklist", "message", False),
    "telegram.read_business_message": ("readBusinessMessage", "read", True),
    "telegram.delete_business_messages": ("deleteBusinessMessages", "deleted", True),
    "telegram.set_business_account_name": ("setBusinessAccountName", "set", True),
    "telegram.set_business_account_username": (
        "setBusinessAccountUsername",
        "set",
        True,
    ),
    "telegram.set_business_account_bio": ("setBusinessAccountBio", "set", True),
    "telegram.remove_business_account_profile_photo": (
        "removeBusinessAccountProfilePhoto",
        "removed",
        True,
    ),
    "telegram.set_business_account_gift_settings": (
        "setBusinessAccountGiftSettings",
        "set",
        True,
    ),
    "telegram.get_business_account_star_balance": (
        "getBusinessAccountStarBalance",
        "balance",
        False,
    ),
    "telegram.transfer_business_account_stars": (
        "transferBusinessAccountStars",
        "transferred",
        True,
    ),
    "telegram.get_business_account_gifts": ("getBusinessAccountGifts", "gifts", False),
    "telegram.convert_gift_to_stars": ("convertGiftToStars", "converted", True),
    "telegram.upgrade_gift": ("upgradeGift", "upgraded", True),
    "telegram.transfer_gift": ("transferGift", "transferred", True),
    "telegram.repost_story": ("repostStory", "story", False),
    "telegram.delete_story": ("deleteStory", "deleted", True),
    # Payments, Stars and gifts
    "telegram.get_available_gifts": ("getAvailableGifts", "gifts", False),
    "telegram.get_user_gifts": ("getUserGifts", "gifts", False),
    "telegram.get_chat_gifts": ("getChatGifts", "gifts", False),
    "telegram.send_gift": ("sendGift", "sent", True),
    "telegram.gift_premium_subscription": ("giftPremiumSubscription", "gifted", True),
    "telegram.send_paid_media": ("sendPaidMedia", "message", False),
    "telegram.send_invoice": ("sendInvoice", "message", False),
    "telegram.create_invoice_link": ("createInvoiceLink", "invoice_link", False),
    "telegram.answer_shipping_query": ("answerShippingQuery", "answered", True),
    "telegram.answer_pre_checkout_query": ("answerPreCheckoutQuery", "answered", True),
    "telegram.get_my_star_balance": ("getMyStarBalance", "balance", False),
    "telegram.get_star_transactions": ("getStarTransactions", "transactions", False),
    "telegram.refund_star_payment": ("refundStarPayment", "refunded", True),
    "telegram.edit_user_star_subscription": (
        "editUserStarSubscription",
        "edited",
        True,
    ),
    # Stickers
    "telegram.get_sticker_set": ("getStickerSet", "sticker_set", False),
    "telegram.get_custom_emoji_stickers": ("getCustomEmojiStickers", "stickers", False),
    "telegram.create_new_sticker_set": ("createNewStickerSet", "created", True),
    "telegram.add_sticker_to_set": ("addStickerToSet", "added", True),
    "telegram.set_sticker_position_in_set": ("setStickerPositionInSet", "set", True),
    "telegram.delete_sticker_from_set": ("deleteStickerFromSet", "deleted", True),
    "telegram.replace_sticker_in_set": ("replaceStickerInSet", "replaced", True),
    "telegram.set_sticker_emoji_list": ("setStickerEmojiList", "set", True),
    "telegram.set_sticker_keywords": ("setStickerKeywords", "set", True),
    "telegram.set_sticker_mask_position": ("setStickerMaskPosition", "set", True),
    "telegram.set_sticker_set_title": ("setStickerSetTitle", "set", True),
    "telegram.set_sticker_set_thumbnail": ("setStickerSetThumbnail", "set", True),
    "telegram.set_custom_emoji_sticker_set_thumbnail": (
        "setCustomEmojiStickerSetThumbnail",
        "set",
        True,
    ),
    "telegram.delete_sticker_set": ("deleteStickerSet", "deleted", True),
}

_SAMPLES = {
    "integer": 7,
    "number": 1.5,
    "boolean": True,
    "string": "s",
    "object": {"k": "v"},
}

_CAPS_BY_ID = {cap["capability_id"]: cap for cap in CAPABILITIES}


def _sample(schema: dict):
    if "enum" in schema:
        return schema["enum"][0]
    kind = schema["type"]
    if isinstance(kind, list):
        return 100
    if kind == "array":
        inner = schema.get("items", {}).get("type", "object")
        return [_SAMPLES[inner[0] if isinstance(inner, list) else inner]]
    return _SAMPLES[kind]


def _full_params(cap_id: str) -> dict:
    props = _CAPS_BY_ID[cap_id]["parameter_schema"].get("properties", {})
    params = {name: _sample(schema) for name, schema in props.items()}
    if "inline_message_id" in params and "message_id" in params:
        params.pop("inline_message_id")
    if cap_id == "telegram.send_gift":
        params.pop("chat_id")
    return params


class TestSimpleMethods:
    def test_every_case_is_declared(self):
        for cap_id in _SIMPLE_CASES:
            assert cap_id in _CAPS_BY_ID, cap_id

    @pytest.mark.parametrize("cap_id", sorted(_SIMPLE_CASES))
    def test_forwards_params_and_shapes_result(self, cap_id):
        method, key, as_bool = _SIMPLE_CASES[cap_id]
        raw = True if as_bool else {"id": 1}
        session = fake_session([_ok(raw)])
        adapter = _adapter_with(session)
        params = _full_params(cap_id)
        result = adapter.execute(cap_id, params, _credentials())
        assert result == {key: raw}
        http_method, url = session.request.call_args.args[:2]
        assert url.endswith(f"/bot12345:abcdef/{method}")
        if params:
            assert http_method == "POST"
            assert session.request.call_args.kwargs["json"] == params
        else:
            assert http_method == "GET"

    @pytest.mark.parametrize("cap_id", sorted(_SIMPLE_CASES))
    def test_required_params_enforced(self, cap_id):
        required = _CAPS_BY_ID[cap_id]["parameter_schema"].get("required", [])
        if not required:
            pytest.skip("no required params")
        params = _full_params(cap_id)
        params.pop(required[0])
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(cap_id, params, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_unknown_params_are_dropped(self):
        session = fake_session([_ok(True)])
        adapter = _adapter_with(session)
        adapter.execute(
            "telegram.unpin_all_chat_messages",
            {"chat_id": 100, "bogus": 1},
            _credentials(),
        )
        assert session.request.call_args.kwargs["json"] == {"chat_id": 100}

    def test_ok_false_raises(self):
        session = fake_session([_err("Bad Request: chat not found")])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "telegram.unpin_all_chat_messages", {"chat_id": 1}, _credentials()
            )
        assert exc.value.code == UPSTREAM_ERROR
        assert "chat not found" in str(exc.value)


class TestMessageTargets:
    def test_edit_message_media_inline_target(self):
        session = fake_session([_ok(True)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "telegram.edit_message_media",
            {"inline_message_id": "IM", "media": {"type": "photo", "media": "F"}},
            _credentials(),
        )
        assert result == {"message": True}
        body = session.request.call_args.kwargs["json"]
        assert body == {
            "inline_message_id": "IM",
            "media": {"type": "photo", "media": "F"},
        }

    def test_edit_message_live_location_requires_target(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "telegram.edit_message_live_location",
                {"latitude": 1.0, "longitude": 2.0},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    @pytest.mark.parametrize("ids", [[], list(range(101)), "1,2"])
    def test_forward_messages_rejects_bad_id_lists(self, ids):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "telegram.forward_messages",
                {"chat_id": 1, "from_chat_id": 2, "message_ids": ids},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_copy_messages_returns_message_ids(self):
        session = fake_session([_ok([{"message_id": 10}, {"message_id": 11}])])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "telegram.copy_messages",
            {"chat_id": 1, "from_chat_id": 2, "message_ids": [3, 4]},
            _credentials(),
        )
        assert result == {"message_ids": [{"message_id": 10}, {"message_id": 11}]}


class TestInviteLinks:
    def test_export_chat_invite_link_returns_string(self):
        session = fake_session([_ok("https://t.me/+abc")])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "telegram.export_chat_invite_link", {"chat_id": -100}, _credentials()
        )
        assert result == {"invite_link": "https://t.me/+abc"}
        assert session.request.call_args.kwargs["json"] == {"chat_id": -100}


class TestBotProfile:
    def test_remove_my_profile_photo_uses_get(self):
        session = fake_session([_ok(True)])
        adapter = _adapter_with(session)
        result = adapter.execute("telegram.remove_my_profile_photo", {}, _credentials())
        assert result == {"removed": True}
        assert session.request.call_args.args[0] == "GET"


class TestBusiness:
    def test_delete_business_messages_caps_id_count(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "telegram.delete_business_messages",
                {"business_connection_id": "B", "message_ids": list(range(101))},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


class TestGifts:
    def test_send_gift_to_channel(self):
        session = fake_session([_ok(True)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "telegram.send_gift",
            {"chat_id": "@channel", "gift_id": "G1", "text": "thanks"},
            _credentials(),
        )
        assert result == {"sent": True}
        body = session.request.call_args.kwargs["json"]
        assert body == {"chat_id": "@channel", "gift_id": "G1", "text": "thanks"}

    def test_send_gift_requires_recipient(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("telegram.send_gift", {"gift_id": "G1"}, _credentials())
        assert exc.value.code == BAD_REQUEST

    def test_gift_id_resolves_from_available_gifts(self):
        schema = _CAPS_BY_ID["telegram.send_gift"]["parameter_schema"]
        gift_id = schema["properties"]["gift_id"]
        assert gift_id["x-enum-from"] == "telegram.get_available_gifts"
        assert gift_id["x-enum-value-path"] == "$.gifts.gifts[*].id"


_BESPOKE_CASES = {
    "telegram.get_me": ("getMe", "bot", False),
    "telegram.get_chat": ("getChat", "chat", False),
    "telegram.get_chat_member": ("getChatMember", "member", False),
    "telegram.get_chat_member_count": ("getChatMemberCount", "count", False),
    "telegram.get_chat_administrators": (
        "getChatAdministrators",
        "administrators",
        False,
    ),
    "telegram.get_user_profile_photos": ("getUserProfilePhotos", "photos", False),
    "telegram.get_updates": ("getUpdates", "updates", False),
    "telegram.get_file": ("getFile", "file", False),
    "telegram.get_my_commands": ("getMyCommands", "commands", False),
    "telegram.get_webhook_info": ("getWebhookInfo", "info", False),
    "telegram.send_message": ("sendMessage", "message", False),
    "telegram.send_photo": ("sendPhoto", "message", False),
    "telegram.send_document": ("sendDocument", "message", False),
    "telegram.send_audio": ("sendAudio", "message", False),
    "telegram.send_video": ("sendVideo", "message", False),
    "telegram.send_voice": ("sendVoice", "message", False),
    "telegram.send_animation": ("sendAnimation", "message", False),
    "telegram.send_media_group": ("sendMediaGroup", "messages", False),
    "telegram.send_location": ("sendLocation", "message", False),
    "telegram.send_contact": ("sendContact", "message", False),
    "telegram.send_poll": ("sendPoll", "message", False),
    "telegram.send_dice": ("sendDice", "message", False),
    "telegram.send_chat_action": ("sendChatAction", "sent", True),
    "telegram.forward_message": ("forwardMessage", "message", False),
    "telegram.copy_message": ("copyMessage", "message_id", False),
    "telegram.edit_message_text": ("editMessageText", "message", False),
    "telegram.edit_message_caption": ("editMessageCaption", "message", False),
    "telegram.edit_message_reply_markup": (
        "editMessageReplyMarkup",
        "message",
        False,
    ),
    "telegram.pin_chat_message": ("pinChatMessage", "pinned", True),
    "telegram.unpin_chat_message": ("unpinChatMessage", "unpinned", True),
    "telegram.answer_callback_query": ("answerCallbackQuery", "answered", True),
    "telegram.answer_inline_query": ("answerInlineQuery", "answered", True),
    "telegram.create_forum_topic": ("createForumTopic", "topic", False),
    "telegram.edit_forum_topic": ("editForumTopic", "edited", True),
    "telegram.close_forum_topic": ("closeForumTopic", "closed", True),
    "telegram.leave_chat": ("leaveChat", "left", True),
    "telegram.stop_poll": ("stopPoll", "poll", False),
    "telegram.set_my_commands": ("setMyCommands", "set", True),
    "telegram.set_webhook": ("setWebhook", "set", True),
    "telegram.delete_webhook": ("deleteWebhook", "deleted", True),
    "telegram.ban_chat_member": ("banChatMember", "banned", True),
    "telegram.restrict_chat_member": ("restrictChatMember", "restricted", True),
    "telegram.promote_chat_member": ("promoteChatMember", "promoted", True),
}


_LEGACY_ALIASES = (
    "disable_web_page_preview",
    "reply_to_message_id",
    "correct_option_id",
)


class TestBespokeHandlers:
    @pytest.mark.parametrize("cap_id", sorted(_BESPOKE_CASES))
    def test_forwards_every_declared_param(self, cap_id):
        method, key, as_bool = _BESPOKE_CASES[cap_id]
        raw = True if as_bool else {"id": 1}
        session = fake_session([_ok(raw)])
        adapter = _adapter_with(session)
        params = _full_params(cap_id)
        for legacy in _LEGACY_ALIASES:
            params.pop(legacy, None)
        if cap_id == "telegram.send_media_group":
            params["media"] = [{"type": "photo", "media": "A"}] * 2
        result = adapter.execute(cap_id, params, _credentials())
        assert result == {key: raw}
        http_method, url = session.request.call_args.args[:2]
        assert url.endswith(f"/bot12345:abcdef/{method}")
        if params:
            assert http_method == "POST"
            assert session.request.call_args.kwargs["json"] == params
        else:
            assert http_method == "GET"

    def test_every_param_has_ui_description(self):
        for cap in CAPABILITIES:
            props = cap["parameter_schema"].get("properties", {})
            for name, schema in props.items():
                text = schema.get("description", "")
                where = f"{cap['capability_id']}.{name}"
                assert text, f"{where}: missing description"
                assert len(text) <= 100, f"{where}: description too long"
                assert "\u2013" not in text and "\u2014" not in text, where

    def test_edit_message_text_accepts_rich_message(self):
        session = fake_session([_ok({"message_id": 1})])
        adapter = _adapter_with(session)
        rich = {"blocks": [{"type": "paragraph"}]}
        adapter.execute(
            "telegram.edit_message_text",
            {"chat_id": 100, "message_id": 1, "rich_message": rich},
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body == {"chat_id": 100, "message_id": 1, "rich_message": rich}

    def test_edit_message_text_requires_text_or_rich_message(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "telegram.edit_message_text",
                {"chat_id": 100, "message_id": 1},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_send_poll_accepts_single_option_objects(self):
        session = fake_session([_ok({"message_id": 1})])
        adapter = _adapter_with(session)
        adapter.execute(
            "telegram.send_poll",
            {
                "chat_id": 100,
                "question": "?",
                "options": [{"text": "yes"}],
                "correct_option_ids": [0],
                "type": "quiz",
            },
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body["options"] == [{"text": "yes"}]
        assert body["correct_option_ids"] == [0]

    def test_send_poll_rejects_more_than_twelve_options(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "telegram.send_poll",
                {"chat_id": 100, "question": "?", "options": ["o"] * 13},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST

    def test_set_webhook_has_no_certificate_upload(self):
        props = _CAPS_BY_ID["telegram.set_webhook"]["parameter_schema"]["properties"]
        assert "certificate" not in props
        assert "ip_address" in props


class TestLegacyAliases:
    def test_send_message_maps_legacy_params(self):
        session = fake_session([_ok({"message_id": 1})])
        adapter = _adapter_with(session)
        adapter.execute(
            "telegram.send_message",
            {
                "chat_id": 100,
                "text": "hi",
                "disable_web_page_preview": True,
                "reply_to_message_id": 7,
            },
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body == {
            "chat_id": 100,
            "text": "hi",
            "link_preview_options": {"is_disabled": True},
            "reply_parameters": {"message_id": 7},
        }

    def test_new_params_win_over_legacy(self):
        session = fake_session([_ok({"message_id": 1})])
        adapter = _adapter_with(session)
        adapter.execute(
            "telegram.send_message",
            {
                "chat_id": 100,
                "text": "hi",
                "disable_web_page_preview": True,
                "link_preview_options": {"is_disabled": False, "url": "u"},
                "reply_to_message_id": 7,
                "reply_parameters": {"message_id": 9, "chat_id": 5},
            },
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body["link_preview_options"] == {"is_disabled": False, "url": "u"}
        assert body["reply_parameters"] == {"message_id": 9, "chat_id": 5}
        assert "disable_web_page_preview" not in body
        assert "reply_to_message_id" not in body

    def test_edit_message_text_maps_disable_web_page_preview(self):
        session = fake_session([_ok({"message_id": 1})])
        adapter = _adapter_with(session)
        adapter.execute(
            "telegram.edit_message_text",
            {
                "chat_id": 100,
                "message_id": 1,
                "text": "x",
                "disable_web_page_preview": True,
            },
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body["link_preview_options"] == {"is_disabled": True}
        assert "disable_web_page_preview" not in body

    def test_send_poll_maps_correct_option_id(self):
        session = fake_session([_ok({"message_id": 1})])
        adapter = _adapter_with(session)
        adapter.execute(
            "telegram.send_poll",
            {
                "chat_id": 100,
                "question": "?",
                "options": ["a", "b"],
                "type": "quiz",
                "correct_option_id": 1,
            },
            _credentials(),
        )
        body = session.request.call_args.kwargs["json"]
        assert body["correct_option_ids"] == [1]
        assert "correct_option_id" not in body


class TestCustomTitle:
    def test_empty_title_clears_it(self):
        session = fake_session([_ok(True)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "telegram.set_chat_administrator_custom_title",
            {"chat_id": 100, "user_id": 7, "custom_title": ""},
            _credentials(),
        )
        assert result == {"set": True}
        body = session.request.call_args.kwargs["json"]
        assert body == {"chat_id": 100, "user_id": 7, "custom_title": ""}

    def test_missing_title_rejected(self):
        adapter = _adapter_with(fake_session([]))
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(
                "telegram.set_chat_administrator_custom_title",
                {"chat_id": 100, "user_id": 7},
                _credentials(),
            )
        assert exc.value.code == BAD_REQUEST


class TestLivePeriod:
    def test_send_location_accepts_indefinite_and_ephemeral(self):
        schema = _CAPS_BY_ID["telegram.send_location"]["parameter_schema"]
        live_period = schema["properties"]["live_period"]
        assert live_period["minimum"] == 0
        assert live_period["maximum"] == 0x7FFFFFFF


class TestTokenScrub:
    def test_network_error_hides_bot_token(self):
        session = fake_session([])
        session.request.side_effect = requests.ConnectionError(
            "Max retries exceeded with url: /bot12345:abcdef/getMe"
        )
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute("telegram.get_me", {}, _credentials())
        assert exc.value.code == UPSTREAM_ERROR
        assert exc.value.retryable is True
        assert "12345:abcdef" not in str(exc.value)
        assert "12345:abcdef" not in exc.value.message
        assert exc.value.__cause__ is None


_NO_RETRY = (
    "telegram.send_gift",
    "telegram.gift_premium_subscription",
    "telegram.transfer_business_account_stars",
    "telegram.transfer_gift",
    "telegram.upgrade_gift",
    "telegram.convert_gift_to_stars",
    "telegram.send_paid_media",
)


class TestNoRetry:
    @pytest.mark.parametrize("cap_id", _NO_RETRY)
    def test_server_error_is_not_retried(self, cap_id):
        session = fake_session([FakeResponse(502, text="bad gateway"), _ok(True)])
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError) as exc:
            adapter.execute(cap_id, _full_params(cap_id), _credentials())
        assert exc.value.code == UPSTREAM_ERROR
        assert session.request.call_count == 1

    def test_timeout_is_not_retried(self):
        session = fake_session([])
        session.request.side_effect = requests.Timeout("read timed out")
        adapter = _adapter_with(session)
        with pytest.raises(ExecutionError):
            adapter.execute(
                "telegram.transfer_business_account_stars",
                {"business_connection_id": "B1", "star_count": 10},
                _credentials(),
            )
        assert session.request.call_count == 1

    def test_other_calls_still_retry(self):
        session = fake_session([FakeResponse(502, text="bad gateway"), _ok(True)])
        adapter = _adapter_with(session)
        result = adapter.execute(
            "telegram.unpin_all_chat_messages", {"chat_id": 1}, _credentials()
        )
        assert result == {"unpinned": True}
        assert session.request.call_count == 2
