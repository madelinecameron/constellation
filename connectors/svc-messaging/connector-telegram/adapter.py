"""Telegram Bot API provider adapter — pure business logic.

Auth: bot token embedded in path. Pass ``access_token`` in credentials.
Every Bot API response is wrapped ``{ok, result, description}``; we surface
``result`` and raise on ``ok: false``.
"""

from typing import Any, NamedTuple, Optional

from constellation_connector import (
    BAD_REQUEST,
    ExecutionError,
    HTTPClient,
    UPSTREAM_ERROR,
    probe_verify,
)

API_BASE = "https://api.telegram.org"


class _Method(NamedTuple):
    name: str
    required: tuple[str, ...]
    optional: tuple[str, ...]
    result_key: str
    as_bool: bool = False
    target: Optional[str] = None
    allow_empty: tuple[str, ...] = ()
    no_retry: bool = False


# Capabilities that forward an allowed set of params to one Bot API method and
# return the result under a single key. ``target`` names a one-of addressing
# rule checked before the call. ``allow_empty`` lists required params where ""
# is a valid value. ``no_retry`` marks calls that spend Stars or move gifts;
# Telegram has no idempotency key, so a blind retry could charge twice.
# Anything with bespoke validation or shaping has its own handler method.
_SIMPLE_METHODS: dict[str, _Method] = {
    # Messages, reactions and edits
    "telegram.forward_messages": _Method(
        "forwardMessages",
        ("chat_id", "from_chat_id", "message_ids"),
        (
            "message_thread_id",
            "direct_messages_topic_id",
            "disable_notification",
            "protect_content",
        ),
        "message_ids",
    ),
    "telegram.copy_messages": _Method(
        "copyMessages",
        ("chat_id", "from_chat_id", "message_ids"),
        (
            "message_thread_id",
            "direct_messages_topic_id",
            "disable_notification",
            "protect_content",
            "remove_caption",
        ),
        "message_ids",
    ),
    "telegram.send_live_photo": _Method(
        "sendLivePhoto",
        ("chat_id", "live_photo", "photo"),
        (
            "business_connection_id",
            "message_thread_id",
            "direct_messages_topic_id",
            "ephemeral_message_parameters",
            "caption",
            "parse_mode",
            "caption_entities",
            "show_caption_above_media",
            "has_spoiler",
            "disable_notification",
            "protect_content",
            "allow_paid_broadcast",
            "message_effect_id",
            "suggested_post_parameters",
            "reply_parameters",
            "reply_markup",
        ),
        "message",
    ),
    "telegram.send_video_note": _Method(
        "sendVideoNote",
        ("chat_id", "video_note"),
        (
            "business_connection_id",
            "message_thread_id",
            "direct_messages_topic_id",
            "ephemeral_message_parameters",
            "duration",
            "length",
            "thumbnail",
            "disable_notification",
            "protect_content",
            "allow_paid_broadcast",
            "message_effect_id",
            "suggested_post_parameters",
            "reply_parameters",
            "reply_markup",
        ),
        "message",
    ),
    "telegram.send_venue": _Method(
        "sendVenue",
        ("chat_id", "latitude", "longitude", "title", "address"),
        (
            "business_connection_id",
            "message_thread_id",
            "direct_messages_topic_id",
            "ephemeral_message_parameters",
            "foursquare_id",
            "foursquare_type",
            "google_place_id",
            "google_place_type",
            "disable_notification",
            "protect_content",
            "allow_paid_broadcast",
            "message_effect_id",
            "suggested_post_parameters",
            "reply_parameters",
            "reply_markup",
        ),
        "message",
    ),
    "telegram.send_sticker": _Method(
        "sendSticker",
        ("chat_id", "sticker"),
        (
            "business_connection_id",
            "message_thread_id",
            "direct_messages_topic_id",
            "ephemeral_message_parameters",
            "emoji",
            "disable_notification",
            "protect_content",
            "allow_paid_broadcast",
            "message_effect_id",
            "suggested_post_parameters",
            "reply_parameters",
            "reply_markup",
        ),
        "message",
    ),
    "telegram.send_rich_message": _Method(
        "sendRichMessage",
        ("chat_id", "rich_message"),
        (
            "business_connection_id",
            "message_thread_id",
            "direct_messages_topic_id",
            "ephemeral_message_parameters",
            "disable_notification",
            "protect_content",
            "allow_paid_broadcast",
            "message_effect_id",
            "suggested_post_parameters",
            "reply_parameters",
            "reply_markup",
        ),
        "message",
    ),
    "telegram.send_message_draft": _Method(
        "sendMessageDraft",
        ("chat_id", "draft_id"),
        (
            "message_thread_id",
            "text",
            "parse_mode",
            "entities",
            "can_stop",
            "keep_on_stop",
        ),
        "sent",
        as_bool=True,
    ),
    "telegram.send_rich_message_draft": _Method(
        "sendRichMessageDraft",
        ("chat_id", "draft_id", "rich_message"),
        ("message_thread_id", "can_stop", "keep_on_stop"),
        "sent",
        as_bool=True,
    ),
    "telegram.set_message_reaction": _Method(
        "setMessageReaction",
        ("chat_id", "message_id"),
        ("reaction", "is_big"),
        "set",
        as_bool=True,
    ),
    "telegram.delete_messages": _Method(
        "deleteMessages", ("chat_id", "message_ids"), (), "deleted", as_bool=True
    ),
    "telegram.unpin_all_chat_messages": _Method(
        "unpinAllChatMessages", ("chat_id",), (), "unpinned", as_bool=True
    ),
    "telegram.edit_message_media": _Method(
        "editMessageMedia",
        ("media",),
        ("business_connection_id", "reply_markup"),
        "message",
        target="message",
    ),
    "telegram.edit_message_live_location": _Method(
        "editMessageLiveLocation",
        ("latitude", "longitude"),
        (
            "business_connection_id",
            "live_period",
            "horizontal_accuracy",
            "heading",
            "proximity_alert_radius",
            "reply_markup",
        ),
        "message",
        target="message",
    ),
    "telegram.stop_message_live_location": _Method(
        "stopMessageLiveLocation",
        (),
        ("business_connection_id", "reply_markup"),
        "message",
        target="message",
    ),
    "telegram.edit_ephemeral_message_text": _Method(
        "editEphemeralMessageText",
        ("chat_id", "receiver_user_id", "ephemeral_message_id"),
        (
            "text",
            "parse_mode",
            "entities",
            "rich_message",
            "link_preview_options",
            "reply_markup",
        ),
        "edited",
        as_bool=True,
    ),
    "telegram.edit_ephemeral_message_media": _Method(
        "editEphemeralMessageMedia",
        ("chat_id", "receiver_user_id", "ephemeral_message_id", "media"),
        ("reply_markup",),
        "edited",
        as_bool=True,
    ),
    "telegram.edit_ephemeral_message_caption": _Method(
        "editEphemeralMessageCaption",
        ("chat_id", "receiver_user_id", "ephemeral_message_id"),
        (
            "caption",
            "parse_mode",
            "caption_entities",
            "show_caption_above_media",
            "reply_markup",
        ),
        "edited",
        as_bool=True,
    ),
    "telegram.edit_ephemeral_message_reply_markup": _Method(
        "editEphemeralMessageReplyMarkup",
        ("chat_id", "receiver_user_id", "ephemeral_message_id"),
        ("reply_markup",),
        "edited",
        as_bool=True,
    ),
    "telegram.delete_ephemeral_message": _Method(
        "deleteEphemeralMessage",
        ("chat_id", "receiver_user_id", "ephemeral_message_id"),
        (),
        "deleted",
        as_bool=True,
    ),
    "telegram.approve_suggested_post": _Method(
        "approveSuggestedPost",
        ("chat_id", "message_id"),
        ("send_date",),
        "approved",
        as_bool=True,
    ),
    "telegram.decline_suggested_post": _Method(
        "declineSuggestedPost",
        ("chat_id", "message_id"),
        ("comment",),
        "declined",
        as_bool=True,
    ),
    "telegram.answer_guest_query": _Method(
        "answerGuestQuery", ("guest_query_id", "result"), (), "message"
    ),
    "telegram.answer_web_app_query": _Method(
        "answerWebAppQuery", ("web_app_query_id", "result"), (), "message"
    ),
    "telegram.save_prepared_inline_message": _Method(
        "savePreparedInlineMessage",
        ("user_id", "result"),
        (
            "allow_user_chats",
            "allow_bot_chats",
            "allow_group_chats",
            "allow_channel_chats",
        ),
        "prepared_message",
    ),
    "telegram.save_prepared_keyboard_button": _Method(
        "savePreparedKeyboardButton", ("user_id", "button"), (), "prepared_button"
    ),
    "telegram.get_user_profile_audios": _Method(
        "getUserProfileAudios", ("user_id",), ("offset", "limit"), "audios"
    ),
    "telegram.get_user_personal_chat_messages": _Method(
        "getUserPersonalChatMessages", ("user_id", "limit"), (), "messages"
    ),
    "telegram.get_user_chat_boosts": _Method(
        "getUserChatBoosts", ("chat_id", "user_id"), (), "boosts"
    ),
    "telegram.send_game": _Method(
        "sendGame",
        ("chat_id", "game_short_name"),
        (
            "business_connection_id",
            "message_thread_id",
            "disable_notification",
            "protect_content",
            "allow_paid_broadcast",
            "message_effect_id",
            "reply_parameters",
            "reply_markup",
        ),
        "message",
    ),
    "telegram.set_game_score": _Method(
        "setGameScore",
        ("user_id", "score"),
        ("force", "disable_edit_message"),
        "message",
        target="message",
    ),
    "telegram.get_game_high_scores": _Method(
        "getGameHighScores", ("user_id",), (), "high_scores", target="message"
    ),
    # Forum topics
    "telegram.get_forum_topic_icon_stickers": _Method(
        "getForumTopicIconStickers", (), (), "stickers"
    ),
    "telegram.reopen_forum_topic": _Method(
        "reopenForumTopic",
        ("chat_id", "message_thread_id"),
        (),
        "reopened",
        as_bool=True,
    ),
    "telegram.delete_forum_topic": _Method(
        "deleteForumTopic",
        ("chat_id", "message_thread_id"),
        (),
        "deleted",
        as_bool=True,
    ),
    "telegram.unpin_all_forum_topic_messages": _Method(
        "unpinAllForumTopicMessages",
        ("chat_id", "message_thread_id"),
        (),
        "unpinned",
        as_bool=True,
    ),
    "telegram.edit_general_forum_topic": _Method(
        "editGeneralForumTopic", ("chat_id", "name"), (), "edited", as_bool=True
    ),
    "telegram.close_general_forum_topic": _Method(
        "closeGeneralForumTopic", ("chat_id",), (), "closed", as_bool=True
    ),
    "telegram.reopen_general_forum_topic": _Method(
        "reopenGeneralForumTopic", ("chat_id",), (), "reopened", as_bool=True
    ),
    "telegram.hide_general_forum_topic": _Method(
        "hideGeneralForumTopic", ("chat_id",), (), "hidden", as_bool=True
    ),
    "telegram.unhide_general_forum_topic": _Method(
        "unhideGeneralForumTopic", ("chat_id",), (), "unhidden", as_bool=True
    ),
    "telegram.unpin_all_general_forum_topic_messages": _Method(
        "unpinAllGeneralForumTopicMessages", ("chat_id",), (), "unpinned", as_bool=True
    ),
    # Chat administration and invite links
    "telegram.unban_chat_member": _Method(
        "unbanChatMember",
        ("chat_id", "user_id"),
        ("only_if_banned",),
        "unbanned",
        as_bool=True,
    ),
    "telegram.set_chat_administrator_custom_title": _Method(
        "setChatAdministratorCustomTitle",
        ("chat_id", "user_id", "custom_title"),
        (),
        "set",
        as_bool=True,
        allow_empty=("custom_title",),
    ),
    "telegram.set_chat_member_tag": _Method(
        "setChatMemberTag", ("chat_id", "user_id"), ("tag",), "set", as_bool=True
    ),
    "telegram.ban_chat_sender_chat": _Method(
        "banChatSenderChat", ("chat_id", "sender_chat_id"), (), "banned", as_bool=True
    ),
    "telegram.unban_chat_sender_chat": _Method(
        "unbanChatSenderChat",
        ("chat_id", "sender_chat_id"),
        (),
        "unbanned",
        as_bool=True,
    ),
    "telegram.set_chat_permissions": _Method(
        "setChatPermissions",
        ("chat_id", "permissions"),
        ("use_independent_chat_permissions",),
        "set",
        as_bool=True,
    ),
    "telegram.export_chat_invite_link": _Method(
        "exportChatInviteLink", ("chat_id",), (), "invite_link"
    ),
    "telegram.create_chat_invite_link": _Method(
        "createChatInviteLink",
        ("chat_id",),
        ("name", "expire_date", "member_limit", "creates_join_request"),
        "invite_link",
    ),
    "telegram.edit_chat_invite_link": _Method(
        "editChatInviteLink",
        ("chat_id", "invite_link"),
        ("name", "expire_date", "member_limit", "creates_join_request"),
        "invite_link",
    ),
    "telegram.create_chat_subscription_invite_link": _Method(
        "createChatSubscriptionInviteLink",
        ("chat_id", "subscription_period", "subscription_price"),
        ("name",),
        "invite_link",
    ),
    "telegram.edit_chat_subscription_invite_link": _Method(
        "editChatSubscriptionInviteLink",
        ("chat_id", "invite_link"),
        ("name",),
        "invite_link",
    ),
    "telegram.revoke_chat_invite_link": _Method(
        "revokeChatInviteLink", ("chat_id", "invite_link"), (), "invite_link"
    ),
    "telegram.approve_chat_join_request": _Method(
        "approveChatJoinRequest", ("chat_id", "user_id"), (), "approved", as_bool=True
    ),
    "telegram.decline_chat_join_request": _Method(
        "declineChatJoinRequest", ("chat_id", "user_id"), (), "declined", as_bool=True
    ),
    "telegram.answer_chat_join_request_query": _Method(
        "answerChatJoinRequestQuery",
        ("chat_join_request_query_id", "result"),
        (),
        "answered",
        as_bool=True,
    ),
    "telegram.send_chat_join_request_web_app": _Method(
        "sendChatJoinRequestWebApp",
        ("chat_join_request_query_id", "web_app_url"),
        (),
        "sent",
        as_bool=True,
    ),
    "telegram.delete_chat_photo": _Method(
        "deleteChatPhoto", ("chat_id",), (), "deleted", as_bool=True
    ),
    "telegram.set_chat_title": _Method(
        "setChatTitle", ("chat_id", "title"), (), "set", as_bool=True
    ),
    "telegram.set_chat_description": _Method(
        "setChatDescription", ("chat_id",), ("description",), "set", as_bool=True
    ),
    "telegram.set_chat_sticker_set": _Method(
        "setChatStickerSet", ("chat_id", "sticker_set_name"), (), "set", as_bool=True
    ),
    "telegram.delete_chat_sticker_set": _Method(
        "deleteChatStickerSet", ("chat_id",), (), "deleted", as_bool=True
    ),
    "telegram.delete_message_reaction": _Method(
        "deleteMessageReaction",
        ("chat_id", "message_id"),
        ("user_id", "actor_chat_id"),
        "deleted",
        as_bool=True,
    ),
    "telegram.delete_all_message_reactions": _Method(
        "deleteAllMessageReactions",
        ("chat_id",),
        ("user_id", "actor_chat_id"),
        "deleted",
        as_bool=True,
    ),
    "telegram.set_user_emoji_status": _Method(
        "setUserEmojiStatus",
        ("user_id",),
        ("emoji_status_custom_emoji_id", "emoji_status_expiration_date"),
        "set",
        as_bool=True,
    ),
    # Bot profile and settings
    "telegram.get_my_name": _Method("getMyName", (), ("language_code",), "name"),
    "telegram.get_my_description": _Method(
        "getMyDescription", (), ("language_code",), "description"
    ),
    "telegram.get_my_short_description": _Method(
        "getMyShortDescription", (), ("language_code",), "short_description"
    ),
    "telegram.get_chat_menu_button": _Method(
        "getChatMenuButton", (), ("chat_id",), "menu_button"
    ),
    "telegram.get_my_default_administrator_rights": _Method(
        "getMyDefaultAdministratorRights", (), ("for_channels",), "rights"
    ),
    "telegram.get_managed_bot_access_settings": _Method(
        "getManagedBotAccessSettings", ("user_id",), (), "settings"
    ),
    "telegram.delete_my_commands": _Method(
        "deleteMyCommands", (), ("scope", "language_code"), "deleted", as_bool=True
    ),
    "telegram.set_my_name": _Method(
        "setMyName", (), ("name", "language_code"), "set", as_bool=True
    ),
    "telegram.set_my_description": _Method(
        "setMyDescription", (), ("description", "language_code"), "set", as_bool=True
    ),
    "telegram.set_my_short_description": _Method(
        "setMyShortDescription",
        (),
        ("short_description", "language_code"),
        "set",
        as_bool=True,
    ),
    "telegram.remove_my_profile_photo": _Method(
        "removeMyProfilePhoto", (), (), "removed", as_bool=True
    ),
    "telegram.set_chat_menu_button": _Method(
        "setChatMenuButton", (), ("chat_id", "menu_button"), "set", as_bool=True
    ),
    "telegram.set_my_default_administrator_rights": _Method(
        "setMyDefaultAdministratorRights",
        (),
        ("rights", "for_channels"),
        "set",
        as_bool=True,
    ),
    "telegram.set_managed_bot_access_settings": _Method(
        "setManagedBotAccessSettings",
        ("user_id", "is_access_restricted"),
        ("added_user_ids",),
        "set",
        as_bool=True,
    ),
    "telegram.set_passport_data_errors": _Method(
        "setPassportDataErrors", ("user_id", "errors"), (), "set", as_bool=True
    ),
    # Business accounts
    "telegram.get_business_connection": _Method(
        "getBusinessConnection", ("business_connection_id",), (), "connection"
    ),
    "telegram.send_checklist": _Method(
        "sendChecklist",
        ("business_connection_id", "chat_id", "checklist"),
        (
            "disable_notification",
            "protect_content",
            "message_effect_id",
            "reply_parameters",
            "reply_markup",
        ),
        "message",
    ),
    "telegram.edit_message_checklist": _Method(
        "editMessageChecklist",
        ("business_connection_id", "chat_id", "message_id", "checklist"),
        ("reply_markup",),
        "message",
    ),
    "telegram.read_business_message": _Method(
        "readBusinessMessage",
        ("business_connection_id", "chat_id", "message_id"),
        (),
        "read",
        as_bool=True,
    ),
    "telegram.delete_business_messages": _Method(
        "deleteBusinessMessages",
        ("business_connection_id", "message_ids"),
        (),
        "deleted",
        as_bool=True,
    ),
    "telegram.set_business_account_name": _Method(
        "setBusinessAccountName",
        ("business_connection_id", "first_name"),
        ("last_name",),
        "set",
        as_bool=True,
    ),
    "telegram.set_business_account_username": _Method(
        "setBusinessAccountUsername",
        ("business_connection_id",),
        ("username",),
        "set",
        as_bool=True,
    ),
    "telegram.set_business_account_bio": _Method(
        "setBusinessAccountBio",
        ("business_connection_id",),
        ("bio",),
        "set",
        as_bool=True,
    ),
    "telegram.remove_business_account_profile_photo": _Method(
        "removeBusinessAccountProfilePhoto",
        ("business_connection_id",),
        ("is_public",),
        "removed",
        as_bool=True,
    ),
    "telegram.set_business_account_gift_settings": _Method(
        "setBusinessAccountGiftSettings",
        ("business_connection_id", "show_gift_button", "accepted_gift_types"),
        (),
        "set",
        as_bool=True,
    ),
    "telegram.get_business_account_star_balance": _Method(
        "getBusinessAccountStarBalance", ("business_connection_id",), (), "balance"
    ),
    "telegram.transfer_business_account_stars": _Method(
        "transferBusinessAccountStars",
        ("business_connection_id", "star_count"),
        (),
        "transferred",
        as_bool=True,
        no_retry=True,
    ),
    "telegram.get_business_account_gifts": _Method(
        "getBusinessAccountGifts",
        ("business_connection_id",),
        (
            "exclude_unsaved",
            "exclude_saved",
            "exclude_unlimited",
            "exclude_limited_upgradable",
            "exclude_limited_non_upgradable",
            "exclude_unique",
            "exclude_from_blockchain",
            "sort_by_price",
            "offset",
            "limit",
        ),
        "gifts",
    ),
    "telegram.convert_gift_to_stars": _Method(
        "convertGiftToStars",
        ("business_connection_id", "owned_gift_id"),
        (),
        "converted",
        as_bool=True,
        no_retry=True,
    ),
    "telegram.upgrade_gift": _Method(
        "upgradeGift",
        ("business_connection_id", "owned_gift_id"),
        ("keep_original_details", "star_count"),
        "upgraded",
        as_bool=True,
        no_retry=True,
    ),
    "telegram.transfer_gift": _Method(
        "transferGift",
        ("business_connection_id", "owned_gift_id", "new_owner_chat_id"),
        ("star_count",),
        "transferred",
        as_bool=True,
        no_retry=True,
    ),
    "telegram.repost_story": _Method(
        "repostStory",
        ("business_connection_id", "from_chat_id", "from_story_id", "active_period"),
        ("post_to_chat_page", "protect_content"),
        "story",
    ),
    "telegram.delete_story": _Method(
        "deleteStory",
        ("business_connection_id", "story_id"),
        (),
        "deleted",
        as_bool=True,
    ),
    # Payments, Stars and gifts
    "telegram.get_available_gifts": _Method("getAvailableGifts", (), (), "gifts"),
    "telegram.get_user_gifts": _Method(
        "getUserGifts",
        ("user_id",),
        (
            "exclude_unlimited",
            "exclude_limited_upgradable",
            "exclude_limited_non_upgradable",
            "exclude_from_blockchain",
            "exclude_unique",
            "sort_by_price",
            "offset",
            "limit",
        ),
        "gifts",
    ),
    "telegram.get_chat_gifts": _Method(
        "getChatGifts",
        ("chat_id",),
        (
            "exclude_unsaved",
            "exclude_saved",
            "exclude_unlimited",
            "exclude_limited_upgradable",
            "exclude_limited_non_upgradable",
            "exclude_from_blockchain",
            "exclude_unique",
            "sort_by_price",
            "offset",
            "limit",
        ),
        "gifts",
    ),
    "telegram.send_gift": _Method(
        "sendGift",
        ("gift_id",),
        ("pay_for_upgrade", "text", "text_parse_mode", "text_entities"),
        "sent",
        as_bool=True,
        target="user_or_chat",
        no_retry=True,
    ),
    "telegram.gift_premium_subscription": _Method(
        "giftPremiumSubscription",
        ("user_id", "month_count", "star_count"),
        ("text", "text_parse_mode", "text_entities"),
        "gifted",
        as_bool=True,
        no_retry=True,
    ),
    "telegram.send_paid_media": _Method(
        "sendPaidMedia",
        ("chat_id", "star_count", "media"),
        (
            "business_connection_id",
            "message_thread_id",
            "direct_messages_topic_id",
            "payload",
            "caption",
            "parse_mode",
            "caption_entities",
            "show_caption_above_media",
            "disable_notification",
            "protect_content",
            "allow_paid_broadcast",
            "suggested_post_parameters",
            "reply_parameters",
            "reply_markup",
        ),
        "message",
        no_retry=True,
    ),
    "telegram.send_invoice": _Method(
        "sendInvoice",
        ("chat_id", "title", "description", "payload", "currency", "prices"),
        (
            "message_thread_id",
            "direct_messages_topic_id",
            "provider_token",
            "max_tip_amount",
            "suggested_tip_amounts",
            "start_parameter",
            "provider_data",
            "photo_url",
            "photo_size",
            "photo_width",
            "photo_height",
            "need_name",
            "need_phone_number",
            "need_email",
            "need_shipping_address",
            "send_phone_number_to_provider",
            "send_email_to_provider",
            "is_flexible",
            "disable_notification",
            "protect_content",
            "allow_paid_broadcast",
            "message_effect_id",
            "suggested_post_parameters",
            "reply_parameters",
            "reply_markup",
        ),
        "message",
    ),
    "telegram.create_invoice_link": _Method(
        "createInvoiceLink",
        ("title", "description", "payload", "currency", "prices"),
        (
            "business_connection_id",
            "provider_token",
            "subscription_period",
            "max_tip_amount",
            "suggested_tip_amounts",
            "provider_data",
            "photo_url",
            "photo_size",
            "photo_width",
            "photo_height",
            "need_name",
            "need_phone_number",
            "need_email",
            "need_shipping_address",
            "send_phone_number_to_provider",
            "send_email_to_provider",
            "is_flexible",
        ),
        "invoice_link",
    ),
    "telegram.answer_shipping_query": _Method(
        "answerShippingQuery",
        ("shipping_query_id", "ok"),
        ("shipping_options", "error_message"),
        "answered",
        as_bool=True,
    ),
    "telegram.answer_pre_checkout_query": _Method(
        "answerPreCheckoutQuery",
        ("pre_checkout_query_id", "ok"),
        ("error_message",),
        "answered",
        as_bool=True,
    ),
    "telegram.get_my_star_balance": _Method("getMyStarBalance", (), (), "balance"),
    "telegram.get_star_transactions": _Method(
        "getStarTransactions", (), ("offset", "limit"), "transactions"
    ),
    "telegram.refund_star_payment": _Method(
        "refundStarPayment",
        ("user_id", "telegram_payment_charge_id"),
        (),
        "refunded",
        as_bool=True,
    ),
    "telegram.edit_user_star_subscription": _Method(
        "editUserStarSubscription",
        ("user_id", "telegram_payment_charge_id", "is_canceled"),
        (),
        "edited",
        as_bool=True,
    ),
    # Stickers
    "telegram.get_sticker_set": _Method("getStickerSet", ("name",), (), "sticker_set"),
    "telegram.get_custom_emoji_stickers": _Method(
        "getCustomEmojiStickers", ("custom_emoji_ids",), (), "stickers"
    ),
    "telegram.create_new_sticker_set": _Method(
        "createNewStickerSet",
        ("user_id", "name", "title", "stickers"),
        ("sticker_type", "needs_repainting"),
        "created",
        as_bool=True,
    ),
    "telegram.add_sticker_to_set": _Method(
        "addStickerToSet", ("user_id", "name", "sticker"), (), "added", as_bool=True
    ),
    "telegram.set_sticker_position_in_set": _Method(
        "setStickerPositionInSet", ("sticker", "position"), (), "set", as_bool=True
    ),
    "telegram.delete_sticker_from_set": _Method(
        "deleteStickerFromSet", ("sticker",), (), "deleted", as_bool=True
    ),
    "telegram.replace_sticker_in_set": _Method(
        "replaceStickerInSet",
        ("user_id", "name", "old_sticker", "sticker"),
        (),
        "replaced",
        as_bool=True,
    ),
    "telegram.set_sticker_emoji_list": _Method(
        "setStickerEmojiList", ("sticker", "emoji_list"), (), "set", as_bool=True
    ),
    "telegram.set_sticker_keywords": _Method(
        "setStickerKeywords", ("sticker",), ("keywords",), "set", as_bool=True
    ),
    "telegram.set_sticker_mask_position": _Method(
        "setStickerMaskPosition", ("sticker",), ("mask_position",), "set", as_bool=True
    ),
    "telegram.set_sticker_set_title": _Method(
        "setStickerSetTitle", ("name", "title"), (), "set", as_bool=True
    ),
    "telegram.set_sticker_set_thumbnail": _Method(
        "setStickerSetThumbnail",
        ("name", "user_id", "format"),
        ("thumbnail",),
        "set",
        as_bool=True,
    ),
    "telegram.set_custom_emoji_sticker_set_thumbnail": _Method(
        "setCustomEmojiStickerSetThumbnail",
        ("name",),
        ("custom_emoji_id",),
        "set",
        as_bool=True,
    ),
    "telegram.delete_sticker_set": _Method(
        "deleteStickerSet", ("name",), (), "deleted", as_bool=True
    ),
}


class TelegramAdapter:
    def __init__(self):
        self._http_factory = lambda session=None, **kw: HTTPClient(
            base_url=API_BASE, session=session, **kw
        )

    def execute(self, capability: str, params: dict, credentials: dict) -> dict:
        handlers = {
            # identity / read
            "telegram.get_me": self._get_me,
            "telegram.get_chat": self._get_chat,
            "telegram.get_chat_member": self._get_chat_member,
            "telegram.get_chat_member_count": self._get_chat_member_count,
            "telegram.get_chat_administrators": self._get_chat_administrators,
            "telegram.get_user_profile_photos": self._get_user_profile_photos,
            "telegram.get_updates": self._get_updates,
            "telegram.get_file": self._get_file,
            "telegram.get_my_commands": self._get_my_commands,
            "telegram.get_webhook_info": self._get_webhook_info,
            # messaging
            "telegram.send_message": self._send_message,
            "telegram.send_photo": self._send_photo,
            "telegram.send_document": self._send_document,
            "telegram.send_audio": self._send_audio,
            "telegram.send_video": self._send_video,
            "telegram.send_voice": self._send_voice,
            "telegram.send_animation": self._send_animation,
            "telegram.send_media_group": self._send_media_group,
            "telegram.send_location": self._send_location,
            "telegram.send_contact": self._send_contact,
            "telegram.send_poll": self._send_poll,
            "telegram.send_dice": self._send_dice,
            "telegram.send_chat_action": self._send_chat_action,
            "telegram.forward_message": self._forward_message,
            "telegram.copy_message": self._copy_message,
            # edits / deletes / pins
            "telegram.edit_message_text": self._edit_message_text,
            "telegram.edit_message_caption": self._edit_message_caption,
            "telegram.edit_message_reply_markup": self._edit_message_reply_markup,
            "telegram.delete_message": self._delete_message,
            "telegram.pin_chat_message": self._pin_chat_message,
            "telegram.unpin_chat_message": self._unpin_chat_message,
            # callbacks / inline
            "telegram.answer_callback_query": self._answer_callback_query,
            "telegram.answer_inline_query": self._answer_inline_query,
            # forum topics
            "telegram.create_forum_topic": self._create_forum_topic,
            "telegram.edit_forum_topic": self._edit_forum_topic,
            "telegram.close_forum_topic": self._close_forum_topic,
            # chat membership / polls
            "telegram.leave_chat": self._leave_chat,
            "telegram.stop_poll": self._stop_poll,
            # commands / webhook
            "telegram.set_my_commands": self._set_my_commands,
            "telegram.set_webhook": self._set_webhook,
            "telegram.delete_webhook": self._delete_webhook,
            # moderation
            "telegram.ban_chat_member": self._ban_chat_member,
            "telegram.restrict_chat_member": self._restrict_chat_member,
            "telegram.promote_chat_member": self._promote_chat_member,
        }
        handler = handlers.get(capability)
        if handler:
            return handler(params, credentials)
        method = _SIMPLE_METHODS.get(capability)
        if method:
            return self._run_simple(method, params, credentials)
        raise ExecutionError(BAD_REQUEST, f"unknown capability: {capability}")

    def verify(self, credentials: dict) -> dict:
        return probe_verify(self, "telegram.get_me", credentials)

    def _http(self, credentials: dict, **kw: Any) -> tuple[HTTPClient, str]:
        token = credentials.get("access_token")
        if not token:
            raise ExecutionError(
                BAD_REQUEST, "missing access_token (bot token) in credentials"
            )
        return self._http_factory(**kw), token

    def _call(
        self,
        http: HTTPClient,
        token: str,
        method_name: str,
        json: Optional[dict] = None,
    ) -> Any:
        path = f"/bot{token}/{method_name}"
        try:
            if json is None:
                payload = http.get_json(path)
            else:
                payload = http.post(
                    path,
                    json=json,
                    headers={"Content-Type": "application/json"},
                ).json()
        except ExecutionError as e:
            # Network errors echo the request URL, which carries the bot token.
            raise ExecutionError(
                e.code, e.message.replace(token, "***"), retryable=e.retryable
            ) from None
        if not payload.get("ok"):
            raise ExecutionError(
                UPSTREAM_ERROR,
                f"telegram error: {payload.get('description', 'unknown')}",
            )
        return payload.get("result")

    def _run_simple(self, method: _Method, params: dict, credentials: dict) -> dict:
        body: dict = {}
        if method.target == "message":
            _add_message_target(params, body)
        elif method.target == "user_or_chat":
            _add_recipient(params, body)
        for name in method.required:
            if name in method.allow_empty:
                body[name] = _present(params, name)
            else:
                body[name] = _required(params, name)
        _copy(params, body, method.optional)
        if "message_ids" in body:
            _check_message_ids(body["message_ids"])
        http, token = self._http(
            credentials, **({"max_retries": 0} if method.no_retry else {})
        )
        result = self._call(http, token, method.name, body or None)
        return {method.result_key: bool(result) if method.as_bool else result}

    # -- Identity / read -----------------------------------------------------

    def _get_me(self, params: dict, credentials: dict) -> dict:
        http, token = self._http(credentials)
        return {"bot": self._call(http, token, "getMe")}

    def _get_chat(self, params: dict, credentials: dict) -> dict:
        chat_id = _required(params, "chat_id")
        http, token = self._http(credentials)
        return {"chat": self._call(http, token, "getChat", {"chat_id": chat_id})}

    def _get_chat_member(self, params: dict, credentials: dict) -> dict:
        chat_id = _required(params, "chat_id")
        user_id = _required(params, "user_id")
        http, token = self._http(credentials)
        return {
            "member": self._call(
                http, token, "getChatMember", {"chat_id": chat_id, "user_id": user_id}
            )
        }

    def _get_chat_member_count(self, params: dict, credentials: dict) -> dict:
        chat_id = _required(params, "chat_id")
        http, token = self._http(credentials)
        return {
            "count": self._call(http, token, "getChatMemberCount", {"chat_id": chat_id})
        }

    def _get_chat_administrators(self, params: dict, credentials: dict) -> dict:
        chat_id = _required(params, "chat_id")
        body: dict = {"chat_id": chat_id}
        _copy(params, body, ("return_bots",))
        http, token = self._http(credentials)
        return {
            "administrators": self._call(http, token, "getChatAdministrators", body)
        }

    def _get_user_profile_photos(self, params: dict, credentials: dict) -> dict:
        user_id = _required(params, "user_id")
        body: dict = {"user_id": user_id}
        for src in ("offset", "limit"):
            if src in params:
                body[src] = params[src]
        http, token = self._http(credentials)
        return {"photos": self._call(http, token, "getUserProfilePhotos", body)}

    def _get_updates(self, params: dict, credentials: dict) -> dict:
        body: dict = {}
        for src in ("offset", "limit", "timeout", "allowed_updates"):
            if src in params:
                body[src] = params[src]
        http, token = self._http(credentials)
        return {"updates": self._call(http, token, "getUpdates", body or None)}

    def _get_file(self, params: dict, credentials: dict) -> dict:
        file_id = _required(params, "file_id")
        http, token = self._http(credentials)
        return {"file": self._call(http, token, "getFile", {"file_id": file_id})}

    def _get_my_commands(self, params: dict, credentials: dict) -> dict:
        body: dict = {}
        for src in ("scope", "language_code"):
            if src in params:
                body[src] = params[src]
        http, token = self._http(credentials)
        return {"commands": self._call(http, token, "getMyCommands", body or None)}

    def _get_webhook_info(self, params: dict, credentials: dict) -> dict:
        http, token = self._http(credentials)
        return {"info": self._call(http, token, "getWebhookInfo")}

    # -- Messaging -----------------------------------------------------------

    def _send_message(self, params: dict, credentials: dict) -> dict:
        chat_id = _required(params, "chat_id")
        text = _required(params, "text")
        body: dict = {"chat_id": chat_id, "text": text}
        _copy(
            params,
            body,
            (
                "business_connection_id",
                "message_thread_id",
                "direct_messages_topic_id",
                "ephemeral_message_parameters",
                "parse_mode",
                "disable_web_page_preview",
                "entities",
                "link_preview_options",
                "disable_notification",
                "protect_content",
                "reply_to_message_id",
                "allow_paid_broadcast",
                "message_effect_id",
                "suggested_post_parameters",
                "reply_parameters",
                "reply_markup",
            ),
        )
        _translate_legacy(body)
        http, token = self._http(credentials)
        return {"message": self._call(http, token, "sendMessage", body)}

    def _send_photo(self, params: dict, credentials: dict) -> dict:
        chat_id = _required(params, "chat_id")
        photo = _required(params, "photo")
        body: dict = {"chat_id": chat_id, "photo": photo}
        _copy(
            params,
            body,
            (
                "business_connection_id",
                "message_thread_id",
                "direct_messages_topic_id",
                "ephemeral_message_parameters",
                "caption",
                "parse_mode",
                "caption_entities",
                "show_caption_above_media",
                "has_spoiler",
                "disable_notification",
                "protect_content",
                "allow_paid_broadcast",
                "message_effect_id",
                "suggested_post_parameters",
                "reply_parameters",
                "reply_markup",
            ),
        )
        http, token = self._http(credentials)
        return {"message": self._call(http, token, "sendPhoto", body)}

    def _send_document(self, params: dict, credentials: dict) -> dict:
        chat_id = _required(params, "chat_id")
        document = _required(params, "document")
        body: dict = {"chat_id": chat_id, "document": document}
        _copy(
            params,
            body,
            (
                "business_connection_id",
                "message_thread_id",
                "direct_messages_topic_id",
                "ephemeral_message_parameters",
                "thumbnail",
                "caption",
                "parse_mode",
                "caption_entities",
                "disable_content_type_detection",
                "disable_notification",
                "protect_content",
                "allow_paid_broadcast",
                "message_effect_id",
                "suggested_post_parameters",
                "reply_parameters",
                "reply_markup",
            ),
        )
        http, token = self._http(credentials)
        return {"message": self._call(http, token, "sendDocument", body)}

    def _send_audio(self, params: dict, credentials: dict) -> dict:
        chat_id = _required(params, "chat_id")
        audio = _required(params, "audio")
        body: dict = {"chat_id": chat_id, "audio": audio}
        _copy(
            params,
            body,
            (
                "business_connection_id",
                "message_thread_id",
                "direct_messages_topic_id",
                "ephemeral_message_parameters",
                "caption",
                "parse_mode",
                "caption_entities",
                "duration",
                "performer",
                "title",
                "thumbnail",
                "disable_notification",
                "protect_content",
                "allow_paid_broadcast",
                "message_effect_id",
                "suggested_post_parameters",
                "reply_parameters",
                "reply_markup",
            ),
        )
        http, token = self._http(credentials)
        return {"message": self._call(http, token, "sendAudio", body)}

    def _send_video(self, params: dict, credentials: dict) -> dict:
        chat_id = _required(params, "chat_id")
        video = _required(params, "video")
        body: dict = {"chat_id": chat_id, "video": video}
        _copy(
            params,
            body,
            (
                "business_connection_id",
                "message_thread_id",
                "direct_messages_topic_id",
                "ephemeral_message_parameters",
                "duration",
                "width",
                "height",
                "thumbnail",
                "cover",
                "start_timestamp",
                "caption",
                "parse_mode",
                "caption_entities",
                "show_caption_above_media",
                "has_spoiler",
                "supports_streaming",
                "disable_notification",
                "protect_content",
                "allow_paid_broadcast",
                "message_effect_id",
                "suggested_post_parameters",
                "reply_parameters",
                "reply_markup",
            ),
        )
        http, token = self._http(credentials)
        return {"message": self._call(http, token, "sendVideo", body)}

    def _send_voice(self, params: dict, credentials: dict) -> dict:
        chat_id = _required(params, "chat_id")
        voice = _required(params, "voice")
        body: dict = {"chat_id": chat_id, "voice": voice}
        _copy(
            params,
            body,
            (
                "business_connection_id",
                "message_thread_id",
                "direct_messages_topic_id",
                "ephemeral_message_parameters",
                "caption",
                "parse_mode",
                "caption_entities",
                "duration",
                "disable_notification",
                "protect_content",
                "allow_paid_broadcast",
                "message_effect_id",
                "suggested_post_parameters",
                "reply_parameters",
                "reply_markup",
            ),
        )
        http, token = self._http(credentials)
        return {"message": self._call(http, token, "sendVoice", body)}

    def _send_animation(self, params: dict, credentials: dict) -> dict:
        chat_id = _required(params, "chat_id")
        animation = _required(params, "animation")
        body: dict = {"chat_id": chat_id, "animation": animation}
        _copy(
            params,
            body,
            (
                "business_connection_id",
                "message_thread_id",
                "direct_messages_topic_id",
                "ephemeral_message_parameters",
                "duration",
                "width",
                "height",
                "thumbnail",
                "caption",
                "parse_mode",
                "caption_entities",
                "show_caption_above_media",
                "has_spoiler",
                "disable_notification",
                "protect_content",
                "allow_paid_broadcast",
                "message_effect_id",
                "suggested_post_parameters",
                "reply_parameters",
                "reply_markup",
            ),
        )
        http, token = self._http(credentials)
        return {"message": self._call(http, token, "sendAnimation", body)}

    def _send_media_group(self, params: dict, credentials: dict) -> dict:
        chat_id = _required(params, "chat_id")
        media = _required(params, "media")
        if not isinstance(media, list) or not (2 <= len(media) <= 10):
            raise ExecutionError(
                BAD_REQUEST, "send_media_group requires 2-10 media items"
            )
        body: dict = {"chat_id": chat_id, "media": media}
        _copy(
            params,
            body,
            (
                "business_connection_id",
                "message_thread_id",
                "direct_messages_topic_id",
                "disable_notification",
                "protect_content",
                "allow_paid_broadcast",
                "message_effect_id",
                "reply_parameters",
            ),
        )
        http, token = self._http(credentials)
        return {"messages": self._call(http, token, "sendMediaGroup", body)}

    def _send_location(self, params: dict, credentials: dict) -> dict:
        chat_id = _required(params, "chat_id")
        latitude = _required(params, "latitude")
        longitude = _required(params, "longitude")
        body: dict = {
            "chat_id": chat_id,
            "latitude": latitude,
            "longitude": longitude,
        }
        _copy(
            params,
            body,
            (
                "business_connection_id",
                "message_thread_id",
                "direct_messages_topic_id",
                "ephemeral_message_parameters",
                "horizontal_accuracy",
                "live_period",
                "heading",
                "proximity_alert_radius",
                "disable_notification",
                "protect_content",
                "allow_paid_broadcast",
                "message_effect_id",
                "suggested_post_parameters",
                "reply_parameters",
                "reply_markup",
            ),
        )
        http, token = self._http(credentials)
        return {"message": self._call(http, token, "sendLocation", body)}

    def _send_contact(self, params: dict, credentials: dict) -> dict:
        chat_id = _required(params, "chat_id")
        phone_number = _required(params, "phone_number")
        first_name = _required(params, "first_name")
        body: dict = {
            "chat_id": chat_id,
            "phone_number": phone_number,
            "first_name": first_name,
        }
        _copy(
            params,
            body,
            (
                "business_connection_id",
                "message_thread_id",
                "direct_messages_topic_id",
                "ephemeral_message_parameters",
                "last_name",
                "vcard",
                "disable_notification",
                "protect_content",
                "allow_paid_broadcast",
                "message_effect_id",
                "suggested_post_parameters",
                "reply_parameters",
                "reply_markup",
            ),
        )
        http, token = self._http(credentials)
        return {"message": self._call(http, token, "sendContact", body)}

    def _send_poll(self, params: dict, credentials: dict) -> dict:
        chat_id = _required(params, "chat_id")
        question = _required(params, "question")
        options = _required(params, "options")
        if not isinstance(options, list) or not (1 <= len(options) <= 12):
            raise ExecutionError(BAD_REQUEST, "send_poll requires 1-12 options")
        body: dict = {
            "chat_id": chat_id,
            "question": question,
            "options": options,
        }
        _copy(
            params,
            body,
            (
                "business_connection_id",
                "message_thread_id",
                "question_parse_mode",
                "question_entities",
                "is_anonymous",
                "type",
                "correct_option_id",
                "allows_multiple_answers",
                "allows_revoting",
                "shuffle_options",
                "allow_adding_options",
                "hide_results_until_closes",
                "members_only",
                "country_codes",
                "correct_option_ids",
                "explanation",
                "explanation_parse_mode",
                "explanation_entities",
                "explanation_media",
                "open_period",
                "close_date",
                "is_closed",
                "description",
                "description_parse_mode",
                "description_entities",
                "media",
                "disable_notification",
                "protect_content",
                "allow_paid_broadcast",
                "message_effect_id",
                "reply_parameters",
                "reply_markup",
            ),
        )
        _translate_legacy(body)
        http, token = self._http(credentials)
        return {"message": self._call(http, token, "sendPoll", body)}

    def _send_dice(self, params: dict, credentials: dict) -> dict:
        chat_id = _required(params, "chat_id")
        body: dict = {"chat_id": chat_id}
        _copy(
            params,
            body,
            (
                "business_connection_id",
                "message_thread_id",
                "direct_messages_topic_id",
                "emoji",
                "disable_notification",
                "protect_content",
                "allow_paid_broadcast",
                "message_effect_id",
                "suggested_post_parameters",
                "reply_parameters",
                "reply_markup",
            ),
        )
        http, token = self._http(credentials)
        return {"message": self._call(http, token, "sendDice", body)}

    def _send_chat_action(self, params: dict, credentials: dict) -> dict:
        chat_id = _required(params, "chat_id")
        action = _required(params, "action")
        body: dict = {"chat_id": chat_id, "action": action}
        _copy(params, body, ("business_connection_id", "message_thread_id"))
        http, token = self._http(credentials)
        return {"sent": bool(self._call(http, token, "sendChatAction", body))}

    def _forward_message(self, params: dict, credentials: dict) -> dict:
        chat_id = _required(params, "chat_id")
        from_chat_id = _required(params, "from_chat_id")
        message_id = _required(params, "message_id")
        body: dict = {
            "chat_id": chat_id,
            "from_chat_id": from_chat_id,
            "message_id": message_id,
        }
        _copy(
            params,
            body,
            (
                "message_thread_id",
                "direct_messages_topic_id",
                "video_start_timestamp",
                "disable_notification",
                "protect_content",
                "message_effect_id",
                "suggested_post_parameters",
            ),
        )
        http, token = self._http(credentials)
        return {"message": self._call(http, token, "forwardMessage", body)}

    def _copy_message(self, params: dict, credentials: dict) -> dict:
        chat_id = _required(params, "chat_id")
        from_chat_id = _required(params, "from_chat_id")
        message_id = _required(params, "message_id")
        body: dict = {
            "chat_id": chat_id,
            "from_chat_id": from_chat_id,
            "message_id": message_id,
        }
        _copy(
            params,
            body,
            (
                "message_thread_id",
                "direct_messages_topic_id",
                "video_start_timestamp",
                "caption",
                "parse_mode",
                "caption_entities",
                "show_caption_above_media",
                "disable_notification",
                "protect_content",
                "allow_paid_broadcast",
                "message_effect_id",
                "suggested_post_parameters",
                "reply_parameters",
                "reply_markup",
            ),
        )
        http, token = self._http(credentials)
        return {"message_id": self._call(http, token, "copyMessage", body)}

    # -- Edits / deletes / pins ----------------------------------------------

    def _edit_message_text(self, params: dict, credentials: dict) -> dict:
        if not params.get("text") and not params.get("rich_message"):
            raise ExecutionError(
                BAD_REQUEST, "edit_message_text requires text or rich_message"
            )
        body: dict = {}
        _add_message_target(params, body)
        _copy(
            params,
            body,
            (
                "text",
                "business_connection_id",
                "parse_mode",
                "entities",
                "disable_web_page_preview",
                "link_preview_options",
                "rich_message",
                "reply_markup",
            ),
        )
        _translate_legacy(body)
        http, token = self._http(credentials)
        return {"message": self._call(http, token, "editMessageText", body)}

    def _edit_message_caption(self, params: dict, credentials: dict) -> dict:
        body: dict = {}
        _add_message_target(params, body)
        _copy(
            params,
            body,
            (
                "business_connection_id",
                "caption",
                "parse_mode",
                "caption_entities",
                "show_caption_above_media",
                "reply_markup",
            ),
        )
        http, token = self._http(credentials)
        return {"message": self._call(http, token, "editMessageCaption", body)}

    def _edit_message_reply_markup(self, params: dict, credentials: dict) -> dict:
        body: dict = {}
        _add_message_target(params, body)
        _copy(params, body, ("business_connection_id", "reply_markup"))
        http, token = self._http(credentials)
        return {"message": self._call(http, token, "editMessageReplyMarkup", body)}

    def _delete_message(self, params: dict, credentials: dict) -> dict:
        chat_id = _required(params, "chat_id")
        message_id = _required(params, "message_id")
        http, token = self._http(credentials)
        result = self._call(
            http,
            token,
            "deleteMessage",
            {"chat_id": chat_id, "message_id": message_id},
        )
        return {"deleted": bool(result), "message_id": message_id}

    def _pin_chat_message(self, params: dict, credentials: dict) -> dict:
        chat_id = _required(params, "chat_id")
        message_id = _required(params, "message_id")
        body: dict = {"chat_id": chat_id, "message_id": message_id}
        _copy(params, body, ("business_connection_id", "disable_notification"))
        http, token = self._http(credentials)
        return {"pinned": bool(self._call(http, token, "pinChatMessage", body))}

    def _unpin_chat_message(self, params: dict, credentials: dict) -> dict:
        chat_id = _required(params, "chat_id")
        body: dict = {"chat_id": chat_id}
        _copy(params, body, ("business_connection_id", "message_id"))
        http, token = self._http(credentials)
        return {"unpinned": bool(self._call(http, token, "unpinChatMessage", body))}

    # -- Callbacks / inline --------------------------------------------------

    def _answer_callback_query(self, params: dict, credentials: dict) -> dict:
        callback_query_id = _required(params, "callback_query_id")
        body: dict = {"callback_query_id": callback_query_id}
        _copy(params, body, ("text", "show_alert", "url", "cache_time"))
        http, token = self._http(credentials)
        return {"answered": bool(self._call(http, token, "answerCallbackQuery", body))}

    def _answer_inline_query(self, params: dict, credentials: dict) -> dict:
        inline_query_id = _required(params, "inline_query_id")
        results = _required(params, "results")
        body: dict = {"inline_query_id": inline_query_id, "results": results}
        _copy(params, body, ("cache_time", "is_personal", "next_offset", "button"))
        http, token = self._http(credentials)
        return {"answered": bool(self._call(http, token, "answerInlineQuery", body))}

    # -- Forum topics --------------------------------------------------------

    def _create_forum_topic(self, params: dict, credentials: dict) -> dict:
        chat_id = _required(params, "chat_id")
        name = _required(params, "name")
        body: dict = {"chat_id": chat_id, "name": name}
        _copy(params, body, ("icon_color", "icon_custom_emoji_id"))
        http, token = self._http(credentials)
        return {"topic": self._call(http, token, "createForumTopic", body)}

    def _edit_forum_topic(self, params: dict, credentials: dict) -> dict:
        chat_id = _required(params, "chat_id")
        message_thread_id = _required(params, "message_thread_id")
        body: dict = {
            "chat_id": chat_id,
            "message_thread_id": message_thread_id,
        }
        _copy(params, body, ("name", "icon_custom_emoji_id"))
        http, token = self._http(credentials)
        return {"edited": bool(self._call(http, token, "editForumTopic", body))}

    def _close_forum_topic(self, params: dict, credentials: dict) -> dict:
        chat_id = _required(params, "chat_id")
        message_thread_id = _required(params, "message_thread_id")
        body: dict = {
            "chat_id": chat_id,
            "message_thread_id": message_thread_id,
        }
        http, token = self._http(credentials)
        return {"closed": bool(self._call(http, token, "closeForumTopic", body))}

    # -- Chat membership / polls --------------------------------------------

    def _leave_chat(self, params: dict, credentials: dict) -> dict:
        chat_id = _required(params, "chat_id")
        http, token = self._http(credentials)
        return {
            "left": bool(self._call(http, token, "leaveChat", {"chat_id": chat_id}))
        }

    def _stop_poll(self, params: dict, credentials: dict) -> dict:
        chat_id = _required(params, "chat_id")
        message_id = _required(params, "message_id")
        body: dict = {"chat_id": chat_id, "message_id": message_id}
        _copy(params, body, ("business_connection_id", "reply_markup"))
        http, token = self._http(credentials)
        return {"poll": self._call(http, token, "stopPoll", body)}

    # -- Commands / webhook --------------------------------------------------

    def _set_my_commands(self, params: dict, credentials: dict) -> dict:
        commands = _required(params, "commands")
        body: dict = {"commands": commands}
        _copy(params, body, ("scope", "language_code"))
        http, token = self._http(credentials)
        return {"set": bool(self._call(http, token, "setMyCommands", body))}

    def _set_webhook(self, params: dict, credentials: dict) -> dict:
        url = _required(params, "url")
        body: dict = {"url": url}
        _copy(
            params,
            body,
            (
                "ip_address",
                "max_connections",
                "allowed_updates",
                "drop_pending_updates",
                "secret_token",
            ),
        )
        http, token = self._http(credentials)
        return {"set": bool(self._call(http, token, "setWebhook", body))}

    def _delete_webhook(self, params: dict, credentials: dict) -> dict:
        body: dict = {}
        if params.get("drop_pending_updates"):
            body["drop_pending_updates"] = True
        http, token = self._http(credentials)
        return {"deleted": bool(self._call(http, token, "deleteWebhook", body or None))}

    # -- Moderation ----------------------------------------------------------

    def _ban_chat_member(self, params: dict, credentials: dict) -> dict:
        chat_id = _required(params, "chat_id")
        user_id = _required(params, "user_id")
        body: dict = {"chat_id": chat_id, "user_id": user_id}
        _copy(params, body, ("until_date", "revoke_messages"))
        http, token = self._http(credentials)
        return {"banned": bool(self._call(http, token, "banChatMember", body))}

    def _restrict_chat_member(self, params: dict, credentials: dict) -> dict:
        chat_id = _required(params, "chat_id")
        user_id = _required(params, "user_id")
        permissions = _required(params, "permissions")
        body: dict = {
            "chat_id": chat_id,
            "user_id": user_id,
            "permissions": permissions,
        }
        _copy(params, body, ("use_independent_chat_permissions", "until_date"))
        http, token = self._http(credentials)
        return {"restricted": bool(self._call(http, token, "restrictChatMember", body))}

    def _promote_chat_member(self, params: dict, credentials: dict) -> dict:
        chat_id = _required(params, "chat_id")
        user_id = _required(params, "user_id")
        body: dict = {"chat_id": chat_id, "user_id": user_id}
        _copy(
            params,
            body,
            (
                "is_anonymous",
                "can_manage_chat",
                "can_delete_messages",
                "can_manage_video_chats",
                "can_restrict_members",
                "can_promote_members",
                "can_change_info",
                "can_invite_users",
                "can_post_stories",
                "can_edit_stories",
                "can_delete_stories",
                "can_post_messages",
                "can_edit_messages",
                "can_pin_messages",
                "can_manage_topics",
                "can_manage_direct_messages",
                "can_manage_tags",
                "can_send_welcome_messages",
            ),
        )
        http, token = self._http(credentials)
        return {"promoted": bool(self._call(http, token, "promoteChatMember", body))}


# ---- Module helpers ---------------------------------------------------------


def _required(params: dict, name: str) -> Any:
    if name not in params or params[name] in (None, ""):
        raise ExecutionError(BAD_REQUEST, f"missing required parameter: {name}")
    return params[name]


def _present(params: dict, name: str) -> Any:
    if params.get(name) is None:
        raise ExecutionError(BAD_REQUEST, f"missing required parameter: {name}")
    return params[name]


def _translate_legacy(body: dict) -> None:
    """Map params dropped from the Bot API docs onto their replacements."""
    if "disable_web_page_preview" in body:
        preview = dict(body.get("link_preview_options") or {})
        preview.setdefault("is_disabled", body.pop("disable_web_page_preview"))
        body["link_preview_options"] = preview
    if "reply_to_message_id" in body:
        reply = dict(body.get("reply_parameters") or {})
        reply.setdefault("message_id", body.pop("reply_to_message_id"))
        body["reply_parameters"] = reply
    if "correct_option_id" in body:
        legacy = body.pop("correct_option_id")
        body.setdefault("correct_option_ids", [legacy])


def _copy(src: dict, dst: dict, keys) -> None:
    """Copy each key from src into dst when present."""
    for key in keys:
        if key in src:
            dst[key] = src[key]


def _add_message_target(params: dict, body: dict) -> None:
    """Resolve (chat_id+message_id) | inline_message_id for edit_message_*."""
    if params.get("chat_id") and params.get("message_id"):
        body["chat_id"] = params["chat_id"]
        body["message_id"] = params["message_id"]
    elif params.get("inline_message_id"):
        body["inline_message_id"] = params["inline_message_id"]
    else:
        raise ExecutionError(
            BAD_REQUEST,
            "edit requires (chat_id + message_id) or inline_message_id",
        )


def _add_recipient(params: dict, body: dict) -> None:
    if params.get("user_id"):
        body["user_id"] = params["user_id"]
    elif params.get("chat_id"):
        body["chat_id"] = params["chat_id"]
    else:
        raise ExecutionError(BAD_REQUEST, "requires user_id or chat_id")


def _check_message_ids(ids: Any) -> None:
    if not isinstance(ids, list) or not (1 <= len(ids) <= 100):
        raise ExecutionError(BAD_REQUEST, "message_ids must list 1-100 message IDs")
