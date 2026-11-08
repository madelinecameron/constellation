"""Telegram capability declarations."""

# Bots cannot enumerate chats or users, so chat_id / user_id parameters have
# no x-enum-from resolver.

# Telegram bots use static tokens; no scope strings.
_SCOPE_OPTIONS = [
    {
        "scope": "telegram_read",
        "label": "Read Telegram updates, chats, members, and bot info",
        "capabilities": [
            "telegram.get_me",
            "telegram.get_chat",
            "telegram.get_chat_member",
            "telegram.get_chat_member_count",
            "telegram.get_chat_administrators",
            "telegram.get_user_profile_photos",
            "telegram.get_updates",
            "telegram.get_file",
            "telegram.get_my_commands",
            "telegram.get_user_profile_audios",
            "telegram.get_user_personal_chat_messages",
            "telegram.get_user_chat_boosts",
            "telegram.get_game_high_scores",
            "telegram.get_forum_topic_icon_stickers",
            "telegram.get_my_name",
            "telegram.get_my_description",
            "telegram.get_my_short_description",
            "telegram.get_chat_menu_button",
            "telegram.get_my_default_administrator_rights",
            "telegram.get_managed_bot_access_settings",
            "telegram.get_available_gifts",
            "telegram.get_user_gifts",
            "telegram.get_chat_gifts",
            "telegram.get_sticker_set",
            "telegram.get_custom_emoji_stickers",
        ],
        "default": True,
    },
    {
        "scope": "telegram_send",
        "label": "Send Telegram messages, media, polls, and manage chats on the bot's behalf",
        "capabilities": [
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
            "telegram.send_chat_action",
            "telegram.forward_message",
            "telegram.copy_message",
            "telegram.edit_message_text",
            "telegram.edit_message_caption",
            "telegram.edit_message_reply_markup",
            "telegram.delete_message",
            "telegram.pin_chat_message",
            "telegram.unpin_chat_message",
            "telegram.answer_callback_query",
            "telegram.answer_inline_query",
            "telegram.create_forum_topic",
            "telegram.edit_forum_topic",
            "telegram.close_forum_topic",
            "telegram.leave_chat",
            "telegram.stop_poll",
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
        ],
        "default": False,
    },
    {
        "scope": "telegram_admin",
        "label": "Manage the bot's commands, webhook, and chat membership/permissions",
        "capabilities": [
            "telegram.set_my_commands",
            "telegram.set_webhook",
            "telegram.delete_webhook",
            "telegram.get_webhook_info",
            "telegram.ban_chat_member",
            "telegram.restrict_chat_member",
            "telegram.promote_chat_member",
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
        ],
        "default": False,
    },
    {
        "scope": "telegram_business",
        "label": "Act for connected Telegram Business accounts: messages, profile, gifts, Stars and stories",
        "capabilities": [
            "telegram.get_business_connection",
            "telegram.send_checklist",
            "telegram.edit_message_checklist",
            "telegram.read_business_message",
            "telegram.delete_business_messages",
            "telegram.set_business_account_name",
            "telegram.set_business_account_username",
            "telegram.set_business_account_bio",
            "telegram.remove_business_account_profile_photo",
            "telegram.set_business_account_gift_settings",
            "telegram.get_business_account_star_balance",
            "telegram.transfer_business_account_stars",
            "telegram.get_business_account_gifts",
            "telegram.convert_gift_to_stars",
            "telegram.upgrade_gift",
            "telegram.transfer_gift",
            "telegram.repost_story",
            "telegram.delete_story",
        ],
        "default": False,
    },
    {
        "scope": "telegram_payments",
        "label": "Send invoices and gifts, answer checkout queries, and manage the bot's Stars",
        "capabilities": [
            "telegram.send_gift",
            "telegram.gift_premium_subscription",
            "telegram.send_paid_media",
            "telegram.send_invoice",
            "telegram.create_invoice_link",
            "telegram.answer_shipping_query",
            "telegram.answer_pre_checkout_query",
            "telegram.get_my_star_balance",
            "telegram.get_star_transactions",
            "telegram.refund_star_payment",
            "telegram.edit_user_star_subscription",
        ],
        "default": False,
    },
    {
        "scope": "telegram_stickers",
        "label": "Create and edit sticker sets owned by the bot",
        "capabilities": [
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
        ],
        "default": False,
    },
]


CAPABILITIES = [
    # -- Identity / read ------------------------------------------------------
    {
        "capability_id": "telegram.get_me",
        "provider": "telegram",
        "description": "Identify the bot",
        "parameter_schema": {"type": "object"},
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "telegram.get_chat",
        "provider": "telegram",
        "description": "Get chat info",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "chat_id": {
                    "type": ["string", "integer"],
                    "description": "Chat ID or @username, from get_chat or an incoming update.",
                }
            },
            "required": ["chat_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "telegram.get_chat_member",
        "provider": "telegram",
        "description": "Get a member's status in a chat",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "chat_id": {
                    "type": ["string", "integer"],
                    "description": "Chat ID or @username, from get_chat or an incoming update.",
                },
                "user_id": {
                    "type": "integer",
                    "description": "Telegram user ID, from an incoming update or get_chat_member.",
                },
            },
            "required": ["chat_id", "user_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "telegram.get_chat_member_count",
        "provider": "telegram",
        "description": "Get the member count for a chat",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "chat_id": {
                    "type": ["string", "integer"],
                    "description": "Chat ID or @username, from get_chat or an incoming update.",
                }
            },
            "required": ["chat_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "telegram.get_chat_administrators",
        "provider": "telegram",
        "description": "List chat administrators",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "chat_id": {
                    "type": ["string", "integer"],
                    "description": "Chat ID or @username, from get_chat or an incoming update.",
                },
                "return_bots": {
                    "type": "boolean",
                    "description": "Also return other bots that are administrators.",
                },
            },
            "required": ["chat_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "telegram.get_user_profile_photos",
        "provider": "telegram",
        "description": "List a user's profile photos",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": {
                    "type": "integer",
                    "description": "Telegram user ID, from an incoming update or get_chat_member.",
                },
                "offset": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "Number of photos to skip.",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "description": "Maximum number of photos to return, 1 to 100.",
                },
            },
            "required": ["user_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "telegram.get_updates",
        "provider": "telegram",
        "description": "Long-poll updates (use webhooks in production)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "offset": {
                    "type": "integer",
                    "description": "Update ID to start from; one more than the last update_id you handled.",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 100,
                    "description": "Maximum number of updates to return, 1 to 100.",
                },
                "timeout": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": 50,
                    "description": "Long polling timeout in seconds; 0 returns immediately.",
                },
                "allowed_updates": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Update types to receive, such as message or callback_query; omit to keep current.",
                },
            },
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "telegram.get_file",
        "provider": "telegram",
        "description": "Resolve a file_id to a download path",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "file_id": {
                    "type": "string",
                    "description": "File ID, from a message's photo, document, audio or other media object.",
                }
            },
            "required": ["file_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "telegram.get_my_commands",
        "provider": "telegram",
        "description": "List the bot's currently registered commands",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "scope": {
                    "type": "object",
                    "description": "BotCommandScope object to read commands for; defaults to all users.",
                },
                "language_code": {
                    "type": "string",
                    "description": "Two-letter ISO 639-1 language code; empty applies to all languages.",
                },
            },
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "telegram.get_webhook_info",
        "provider": "telegram",
        "description": "Inspect the current webhook config",
        "parameter_schema": {"type": "object"},
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    # -- Messaging: text + media ---------------------------------------------
    {
        "capability_id": "telegram.send_message",
        "provider": "telegram",
        "description": "Send a text message",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "business_connection_id": {
                    "type": "string",
                    "description": "Business connection ID, from a business_connection update.",
                },
                "chat_id": {
                    "type": ["string", "integer"],
                    "description": "Chat ID or @username, from get_chat or an incoming update.",
                },
                "message_thread_id": {
                    "type": "integer",
                    "description": "Forum topic ID to post in, from create_forum_topic or a message.",
                },
                "direct_messages_topic_id": {
                    "type": "integer",
                    "description": "Direct messages topic ID; required when posting to a channel's direct messages chat.",
                },
                "ephemeral_message_parameters": {
                    "type": "object",
                    "description": "EphemeralMessageParameters object to send the message only to one user.",
                },
                "text": {
                    "type": "string",
                    "description": "Message text, 1 to 4096 characters after entity parsing.",
                },
                "parse_mode": {
                    "type": "string",
                    "enum": ["MarkdownV2", "HTML", "Markdown"],
                    "description": "Formatting mode for the text: MarkdownV2, HTML or Markdown.",
                },
                "disable_web_page_preview": {
                    "type": "boolean",
                    "description": "Deprecated: sent as link_preview_options.is_disabled. Use link_preview_options.",
                },
                "entities": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "MessageEntity list to use instead of parse_mode.",
                },
                "link_preview_options": {
                    "type": "object",
                    "description": "LinkPreviewOptions object for the link preview.",
                },
                "disable_notification": {
                    "type": "boolean",
                    "description": "Send silently, without a notification sound.",
                },
                "protect_content": {
                    "type": "boolean",
                    "description": "Block forwarding and saving of the sent message.",
                },
                "reply_to_message_id": {
                    "type": "integer",
                    "description": "Deprecated: sent as reply_parameters.message_id. Use reply_parameters.",
                },
                "allow_paid_broadcast": {
                    "type": "boolean",
                    "description": "Allow up to 1000 messages per second for 0.1 Stars each, paid from the bot's balance.",
                },
                "message_effect_id": {
                    "type": "string",
                    "description": "Message effect ID to show; private chats only.",
                },
                "suggested_post_parameters": {
                    "type": "object",
                    "description": "SuggestedPostParameters object; direct messages chats only.",
                },
                "reply_parameters": {
                    "type": "object",
                    "description": "ReplyParameters object naming the message to reply to.",
                },
                "reply_markup": {
                    "type": "object",
                    "description": "Inline keyboard or reply keyboard object.",
                },
            },
            "required": ["chat_id", "text"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "telegram.send_photo",
        "provider": "telegram",
        "description": "Send a photo (URL or file_id)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "business_connection_id": {
                    "type": "string",
                    "description": "Business connection ID, from a business_connection update.",
                },
                "chat_id": {
                    "type": ["string", "integer"],
                    "description": "Chat ID or @username, from get_chat or an incoming update.",
                },
                "message_thread_id": {
                    "type": "integer",
                    "description": "Forum topic ID to post in, from create_forum_topic or a message.",
                },
                "direct_messages_topic_id": {
                    "type": "integer",
                    "description": "Direct messages topic ID; required when posting to a channel's direct messages chat.",
                },
                "ephemeral_message_parameters": {
                    "type": "object",
                    "description": "EphemeralMessageParameters object to send the message only to one user.",
                },
                "photo": {
                    "type": "string",
                    "description": "Photo file_id or HTTP URL.",
                },
                "caption": {
                    "type": "string",
                    "description": "Media caption, up to 1024 characters.",
                },
                "parse_mode": {
                    "type": "string",
                    "description": "Formatting mode for the text: MarkdownV2, HTML or Markdown.",
                },
                "caption_entities": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "MessageEntity list for the caption, used instead of parse_mode.",
                },
                "show_caption_above_media": {
                    "type": "boolean",
                    "description": "Show the caption above the media.",
                },
                "has_spoiler": {
                    "type": "boolean",
                    "description": "Cover the media with a spoiler animation.",
                },
                "disable_notification": {
                    "type": "boolean",
                    "description": "Send silently, without a notification sound.",
                },
                "protect_content": {
                    "type": "boolean",
                    "description": "Block forwarding and saving of the sent message.",
                },
                "allow_paid_broadcast": {
                    "type": "boolean",
                    "description": "Allow up to 1000 messages per second for 0.1 Stars each, paid from the bot's balance.",
                },
                "message_effect_id": {
                    "type": "string",
                    "description": "Message effect ID to show; private chats only.",
                },
                "suggested_post_parameters": {
                    "type": "object",
                    "description": "SuggestedPostParameters object; direct messages chats only.",
                },
                "reply_parameters": {
                    "type": "object",
                    "description": "ReplyParameters object naming the message to reply to.",
                },
                "reply_markup": {
                    "type": "object",
                    "description": "Inline keyboard or reply keyboard object.",
                },
            },
            "required": ["chat_id", "photo"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "telegram.send_document",
        "provider": "telegram",
        "description": "Send a generic file",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "business_connection_id": {
                    "type": "string",
                    "description": "Business connection ID, from a business_connection update.",
                },
                "chat_id": {
                    "type": ["string", "integer"],
                    "description": "Chat ID or @username, from get_chat or an incoming update.",
                },
                "message_thread_id": {
                    "type": "integer",
                    "description": "Forum topic ID to post in, from create_forum_topic or a message.",
                },
                "direct_messages_topic_id": {
                    "type": "integer",
                    "description": "Direct messages topic ID; required when posting to a channel's direct messages chat.",
                },
                "ephemeral_message_parameters": {
                    "type": "object",
                    "description": "EphemeralMessageParameters object to send the message only to one user.",
                },
                "document": {
                    "type": "string",
                    "description": "Document file_id or HTTP URL.",
                },
                "thumbnail": {
                    "type": "string",
                    "description": "Thumbnail file_id or HTTP URL.",
                },
                "caption": {
                    "type": "string",
                    "description": "Media caption, up to 1024 characters.",
                },
                "parse_mode": {
                    "type": "string",
                    "description": "Formatting mode for the text: MarkdownV2, HTML or Markdown.",
                },
                "caption_entities": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "MessageEntity list for the caption, used instead of parse_mode.",
                },
                "disable_content_type_detection": {
                    "type": "boolean",
                    "description": "Skip server-side content type detection for the file.",
                },
                "disable_notification": {
                    "type": "boolean",
                    "description": "Send silently, without a notification sound.",
                },
                "protect_content": {
                    "type": "boolean",
                    "description": "Block forwarding and saving of the sent message.",
                },
                "allow_paid_broadcast": {
                    "type": "boolean",
                    "description": "Allow up to 1000 messages per second for 0.1 Stars each, paid from the bot's balance.",
                },
                "message_effect_id": {
                    "type": "string",
                    "description": "Message effect ID to show; private chats only.",
                },
                "suggested_post_parameters": {
                    "type": "object",
                    "description": "SuggestedPostParameters object; direct messages chats only.",
                },
                "reply_parameters": {
                    "type": "object",
                    "description": "ReplyParameters object naming the message to reply to.",
                },
                "reply_markup": {
                    "type": "object",
                    "description": "Inline keyboard or reply keyboard object.",
                },
            },
            "required": ["chat_id", "document"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "telegram.send_audio",
        "provider": "telegram",
        "description": "Send an audio file",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "business_connection_id": {
                    "type": "string",
                    "description": "Business connection ID, from a business_connection update.",
                },
                "chat_id": {
                    "type": ["string", "integer"],
                    "description": "Chat ID or @username, from get_chat or an incoming update.",
                },
                "message_thread_id": {
                    "type": "integer",
                    "description": "Forum topic ID to post in, from create_forum_topic or a message.",
                },
                "direct_messages_topic_id": {
                    "type": "integer",
                    "description": "Direct messages topic ID; required when posting to a channel's direct messages chat.",
                },
                "ephemeral_message_parameters": {
                    "type": "object",
                    "description": "EphemeralMessageParameters object to send the message only to one user.",
                },
                "audio": {
                    "type": "string",
                    "description": "Audio file_id or HTTP URL.",
                },
                "caption": {
                    "type": "string",
                    "description": "Media caption, up to 1024 characters.",
                },
                "parse_mode": {
                    "type": "string",
                    "description": "Formatting mode for the text: MarkdownV2, HTML or Markdown.",
                },
                "caption_entities": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "MessageEntity list for the caption, used instead of parse_mode.",
                },
                "duration": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "Duration in seconds.",
                },
                "performer": {
                    "type": "string",
                    "description": "Performer name shown for the audio.",
                },
                "title": {
                    "type": "string",
                    "description": "Track name shown for the audio.",
                },
                "thumbnail": {
                    "type": "string",
                    "description": "Thumbnail file_id or HTTP URL.",
                },
                "disable_notification": {
                    "type": "boolean",
                    "description": "Send silently, without a notification sound.",
                },
                "protect_content": {
                    "type": "boolean",
                    "description": "Block forwarding and saving of the sent message.",
                },
                "allow_paid_broadcast": {
                    "type": "boolean",
                    "description": "Allow up to 1000 messages per second for 0.1 Stars each, paid from the bot's balance.",
                },
                "message_effect_id": {
                    "type": "string",
                    "description": "Message effect ID to show; private chats only.",
                },
                "suggested_post_parameters": {
                    "type": "object",
                    "description": "SuggestedPostParameters object; direct messages chats only.",
                },
                "reply_parameters": {
                    "type": "object",
                    "description": "ReplyParameters object naming the message to reply to.",
                },
                "reply_markup": {
                    "type": "object",
                    "description": "Inline keyboard or reply keyboard object.",
                },
            },
            "required": ["chat_id", "audio"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "telegram.send_video",
        "provider": "telegram",
        "description": "Send a video",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "business_connection_id": {
                    "type": "string",
                    "description": "Business connection ID, from a business_connection update.",
                },
                "chat_id": {
                    "type": ["string", "integer"],
                    "description": "Chat ID or @username, from get_chat or an incoming update.",
                },
                "message_thread_id": {
                    "type": "integer",
                    "description": "Forum topic ID to post in, from create_forum_topic or a message.",
                },
                "direct_messages_topic_id": {
                    "type": "integer",
                    "description": "Direct messages topic ID; required when posting to a channel's direct messages chat.",
                },
                "ephemeral_message_parameters": {
                    "type": "object",
                    "description": "EphemeralMessageParameters object to send the message only to one user.",
                },
                "video": {
                    "type": "string",
                    "description": "Video file_id or HTTP URL.",
                },
                "duration": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "Duration in seconds.",
                },
                "width": {"type": "integer", "description": "Width in pixels."},
                "height": {"type": "integer", "description": "Height in pixels."},
                "thumbnail": {
                    "type": "string",
                    "description": "Thumbnail file_id or HTTP URL.",
                },
                "cover": {
                    "type": "string",
                    "description": "Video cover file_id or HTTP URL.",
                },
                "start_timestamp": {
                    "type": "integer",
                    "description": "Second of the video to start playback from.",
                },
                "caption": {
                    "type": "string",
                    "description": "Media caption, up to 1024 characters.",
                },
                "parse_mode": {
                    "type": "string",
                    "description": "Formatting mode for the text: MarkdownV2, HTML or Markdown.",
                },
                "caption_entities": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "MessageEntity list for the caption, used instead of parse_mode.",
                },
                "show_caption_above_media": {
                    "type": "boolean",
                    "description": "Show the caption above the media.",
                },
                "has_spoiler": {
                    "type": "boolean",
                    "description": "Cover the media with a spoiler animation.",
                },
                "supports_streaming": {
                    "type": "boolean",
                    "description": "Mark the video as suitable for streaming.",
                },
                "disable_notification": {
                    "type": "boolean",
                    "description": "Send silently, without a notification sound.",
                },
                "protect_content": {
                    "type": "boolean",
                    "description": "Block forwarding and saving of the sent message.",
                },
                "allow_paid_broadcast": {
                    "type": "boolean",
                    "description": "Allow up to 1000 messages per second for 0.1 Stars each, paid from the bot's balance.",
                },
                "message_effect_id": {
                    "type": "string",
                    "description": "Message effect ID to show; private chats only.",
                },
                "suggested_post_parameters": {
                    "type": "object",
                    "description": "SuggestedPostParameters object; direct messages chats only.",
                },
                "reply_parameters": {
                    "type": "object",
                    "description": "ReplyParameters object naming the message to reply to.",
                },
                "reply_markup": {
                    "type": "object",
                    "description": "Inline keyboard or reply keyboard object.",
                },
            },
            "required": ["chat_id", "video"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "telegram.send_voice",
        "provider": "telegram",
        "description": "Send a voice note",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "business_connection_id": {
                    "type": "string",
                    "description": "Business connection ID, from a business_connection update.",
                },
                "chat_id": {
                    "type": ["string", "integer"],
                    "description": "Chat ID or @username, from get_chat or an incoming update.",
                },
                "message_thread_id": {
                    "type": "integer",
                    "description": "Forum topic ID to post in, from create_forum_topic or a message.",
                },
                "direct_messages_topic_id": {
                    "type": "integer",
                    "description": "Direct messages topic ID; required when posting to a channel's direct messages chat.",
                },
                "ephemeral_message_parameters": {
                    "type": "object",
                    "description": "EphemeralMessageParameters object to send the message only to one user.",
                },
                "voice": {
                    "type": "string",
                    "description": "Voice note file_id or HTTP URL of an OGG, MP3 or M4A file.",
                },
                "caption": {
                    "type": "string",
                    "description": "Media caption, up to 1024 characters.",
                },
                "parse_mode": {
                    "type": "string",
                    "description": "Formatting mode for the text: MarkdownV2, HTML or Markdown.",
                },
                "caption_entities": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "MessageEntity list for the caption, used instead of parse_mode.",
                },
                "duration": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "Duration in seconds.",
                },
                "disable_notification": {
                    "type": "boolean",
                    "description": "Send silently, without a notification sound.",
                },
                "protect_content": {
                    "type": "boolean",
                    "description": "Block forwarding and saving of the sent message.",
                },
                "allow_paid_broadcast": {
                    "type": "boolean",
                    "description": "Allow up to 1000 messages per second for 0.1 Stars each, paid from the bot's balance.",
                },
                "message_effect_id": {
                    "type": "string",
                    "description": "Message effect ID to show; private chats only.",
                },
                "suggested_post_parameters": {
                    "type": "object",
                    "description": "SuggestedPostParameters object; direct messages chats only.",
                },
                "reply_parameters": {
                    "type": "object",
                    "description": "ReplyParameters object naming the message to reply to.",
                },
                "reply_markup": {
                    "type": "object",
                    "description": "Inline keyboard or reply keyboard object.",
                },
            },
            "required": ["chat_id", "voice"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "telegram.send_animation",
        "provider": "telegram",
        "description": "Send a GIF/animation",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "business_connection_id": {
                    "type": "string",
                    "description": "Business connection ID, from a business_connection update.",
                },
                "chat_id": {
                    "type": ["string", "integer"],
                    "description": "Chat ID or @username, from get_chat or an incoming update.",
                },
                "message_thread_id": {
                    "type": "integer",
                    "description": "Forum topic ID to post in, from create_forum_topic or a message.",
                },
                "direct_messages_topic_id": {
                    "type": "integer",
                    "description": "Direct messages topic ID; required when posting to a channel's direct messages chat.",
                },
                "ephemeral_message_parameters": {
                    "type": "object",
                    "description": "EphemeralMessageParameters object to send the message only to one user.",
                },
                "animation": {
                    "type": "string",
                    "description": "Animation (GIF or silent MP4) file_id or HTTP URL.",
                },
                "duration": {"type": "integer", "description": "Duration in seconds."},
                "width": {"type": "integer", "description": "Width in pixels."},
                "height": {"type": "integer", "description": "Height in pixels."},
                "thumbnail": {
                    "type": "string",
                    "description": "Thumbnail file_id or HTTP URL.",
                },
                "caption": {
                    "type": "string",
                    "description": "Media caption, up to 1024 characters.",
                },
                "parse_mode": {
                    "type": "string",
                    "description": "Formatting mode for the text: MarkdownV2, HTML or Markdown.",
                },
                "caption_entities": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "MessageEntity list for the caption, used instead of parse_mode.",
                },
                "show_caption_above_media": {
                    "type": "boolean",
                    "description": "Show the caption above the media.",
                },
                "has_spoiler": {
                    "type": "boolean",
                    "description": "Cover the media with a spoiler animation.",
                },
                "disable_notification": {
                    "type": "boolean",
                    "description": "Send silently, without a notification sound.",
                },
                "protect_content": {
                    "type": "boolean",
                    "description": "Block forwarding and saving of the sent message.",
                },
                "allow_paid_broadcast": {
                    "type": "boolean",
                    "description": "Allow up to 1000 messages per second for 0.1 Stars each, paid from the bot's balance.",
                },
                "message_effect_id": {
                    "type": "string",
                    "description": "Message effect ID to show; private chats only.",
                },
                "suggested_post_parameters": {
                    "type": "object",
                    "description": "SuggestedPostParameters object; direct messages chats only.",
                },
                "reply_parameters": {
                    "type": "object",
                    "description": "ReplyParameters object naming the message to reply to.",
                },
                "reply_markup": {
                    "type": "object",
                    "description": "Inline keyboard or reply keyboard object.",
                },
            },
            "required": ["chat_id", "animation"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "telegram.send_media_group",
        "provider": "telegram",
        "description": "Send a 2-10 item media album",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "business_connection_id": {
                    "type": "string",
                    "description": "Business connection ID, from a business_connection update.",
                },
                "chat_id": {
                    "type": ["string", "integer"],
                    "description": "Chat ID or @username, from get_chat or an incoming update.",
                },
                "message_thread_id": {
                    "type": "integer",
                    "description": "Forum topic ID to post in, from create_forum_topic or a message.",
                },
                "direct_messages_topic_id": {
                    "type": "integer",
                    "description": "Direct messages topic ID; required when posting to a channel's direct messages chat.",
                },
                "media": {
                    "type": "array",
                    "minItems": 2,
                    "maxItems": 10,
                    "items": {"type": "object"},
                    "description": "2 to 10 InputMedia objects: photos and videos, or only audio, or only documents.",
                },
                "disable_notification": {
                    "type": "boolean",
                    "description": "Send silently, without a notification sound.",
                },
                "protect_content": {
                    "type": "boolean",
                    "description": "Block forwarding and saving of the sent message.",
                },
                "allow_paid_broadcast": {
                    "type": "boolean",
                    "description": "Allow up to 1000 messages per second for 0.1 Stars each, paid from the bot's balance.",
                },
                "message_effect_id": {
                    "type": "string",
                    "description": "Message effect ID to show; private chats only.",
                },
                "reply_parameters": {
                    "type": "object",
                    "description": "ReplyParameters object naming the message to reply to.",
                },
            },
            "required": ["chat_id", "media"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "telegram.send_location",
        "provider": "telegram",
        "description": "Send a geographic point",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "business_connection_id": {
                    "type": "string",
                    "description": "Business connection ID, from a business_connection update.",
                },
                "chat_id": {
                    "type": ["string", "integer"],
                    "description": "Chat ID or @username, from get_chat or an incoming update.",
                },
                "message_thread_id": {
                    "type": "integer",
                    "description": "Forum topic ID to post in, from create_forum_topic or a message.",
                },
                "direct_messages_topic_id": {
                    "type": "integer",
                    "description": "Direct messages topic ID; required when posting to a channel's direct messages chat.",
                },
                "ephemeral_message_parameters": {
                    "type": "object",
                    "description": "EphemeralMessageParameters object to send the message only to one user.",
                },
                "latitude": {"type": "number", "description": "Latitude in degrees."},
                "longitude": {"type": "number", "description": "Longitude in degrees."},
                "horizontal_accuracy": {
                    "type": "number",
                    "description": "Location uncertainty radius in meters, 0 to 1500.",
                },
                "live_period": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": 2147483647,
                    "description": "Seconds to allow updates: 60 to 86400, 2147483647 for no limit, 0 if ephemeral.",
                },
                "heading": {
                    "type": "integer",
                    "description": "Direction the user is moving in degrees, 1 to 360.",
                },
                "proximity_alert_radius": {
                    "type": "integer",
                    "description": "Proximity alert distance in meters, 1 to 100000.",
                },
                "disable_notification": {
                    "type": "boolean",
                    "description": "Send silently, without a notification sound.",
                },
                "protect_content": {
                    "type": "boolean",
                    "description": "Block forwarding and saving of the sent message.",
                },
                "allow_paid_broadcast": {
                    "type": "boolean",
                    "description": "Allow up to 1000 messages per second for 0.1 Stars each, paid from the bot's balance.",
                },
                "message_effect_id": {
                    "type": "string",
                    "description": "Message effect ID to show; private chats only.",
                },
                "suggested_post_parameters": {
                    "type": "object",
                    "description": "SuggestedPostParameters object; direct messages chats only.",
                },
                "reply_parameters": {
                    "type": "object",
                    "description": "ReplyParameters object naming the message to reply to.",
                },
                "reply_markup": {
                    "type": "object",
                    "description": "Inline keyboard or reply keyboard object.",
                },
            },
            "required": ["chat_id", "latitude", "longitude"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "telegram.send_contact",
        "provider": "telegram",
        "description": "Send a phone contact",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "business_connection_id": {
                    "type": "string",
                    "description": "Business connection ID, from a business_connection update.",
                },
                "chat_id": {
                    "type": ["string", "integer"],
                    "description": "Chat ID or @username, from get_chat or an incoming update.",
                },
                "message_thread_id": {
                    "type": "integer",
                    "description": "Forum topic ID to post in, from create_forum_topic or a message.",
                },
                "direct_messages_topic_id": {
                    "type": "integer",
                    "description": "Direct messages topic ID; required when posting to a channel's direct messages chat.",
                },
                "ephemeral_message_parameters": {
                    "type": "object",
                    "description": "EphemeralMessageParameters object to send the message only to one user.",
                },
                "phone_number": {
                    "type": "string",
                    "description": "Contact's phone number.",
                },
                "first_name": {
                    "type": "string",
                    "description": "Contact's first name.",
                },
                "last_name": {"type": "string", "description": "Contact's last name."},
                "vcard": {
                    "type": "string",
                    "description": "Extra contact data as a vCard, up to 2048 bytes.",
                },
                "disable_notification": {
                    "type": "boolean",
                    "description": "Send silently, without a notification sound.",
                },
                "protect_content": {
                    "type": "boolean",
                    "description": "Block forwarding and saving of the sent message.",
                },
                "allow_paid_broadcast": {
                    "type": "boolean",
                    "description": "Allow up to 1000 messages per second for 0.1 Stars each, paid from the bot's balance.",
                },
                "message_effect_id": {
                    "type": "string",
                    "description": "Message effect ID to show; private chats only.",
                },
                "suggested_post_parameters": {
                    "type": "object",
                    "description": "SuggestedPostParameters object; direct messages chats only.",
                },
                "reply_parameters": {
                    "type": "object",
                    "description": "ReplyParameters object naming the message to reply to.",
                },
                "reply_markup": {
                    "type": "object",
                    "description": "Inline keyboard or reply keyboard object.",
                },
            },
            "required": ["chat_id", "phone_number", "first_name"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "telegram.send_poll",
        "provider": "telegram",
        "description": "Send a poll",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "business_connection_id": {
                    "type": "string",
                    "description": "Business connection ID, from a business_connection update.",
                },
                "chat_id": {
                    "type": ["string", "integer"],
                    "description": "Chat ID or @username, from get_chat or an incoming update.",
                },
                "message_thread_id": {
                    "type": "integer",
                    "description": "Forum topic ID to post in, from create_forum_topic or a message.",
                },
                "question": {
                    "type": "string",
                    "description": "Poll question, 1 to 300 characters.",
                },
                "question_parse_mode": {
                    "type": "string",
                    "enum": ["MarkdownV2", "HTML", "Markdown"],
                    "description": "Formatting mode for the question; only custom emoji are allowed.",
                },
                "question_entities": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "MessageEntity list for the question, used instead of question_parse_mode.",
                },
                "options": {
                    "type": "array",
                    "minItems": 1,
                    "maxItems": 12,
                    "items": {"type": ["string", "object"]},
                    "description": "Answer options, 1 to 12, as strings or InputPollOption objects.",
                },
                "is_anonymous": {
                    "type": "boolean",
                    "description": "Keep the poll anonymous; defaults to true.",
                },
                "type": {
                    "type": "string",
                    "enum": ["regular", "quiz"],
                    "description": "Poll type: regular or quiz.",
                },
                "correct_option_id": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "Deprecated: sent as correct_option_ids with one index. Use correct_option_ids.",
                },
                "allows_multiple_answers": {
                    "type": "boolean",
                    "description": "Let users choose more than one answer.",
                },
                "allows_revoting": {
                    "type": "boolean",
                    "description": "Let users change their answer.",
                },
                "shuffle_options": {
                    "type": "boolean",
                    "description": "Show the options in random order.",
                },
                "allow_adding_options": {
                    "type": "boolean",
                    "description": "Let users add options later; not for anonymous polls or quizzes.",
                },
                "hide_results_until_closes": {
                    "type": "boolean",
                    "description": "Hide the results until the poll closes.",
                },
                "members_only": {
                    "type": "boolean",
                    "description": "Only users in the chat for over 24 hours can vote; channels only.",
                },
                "country_codes": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Up to 12 ISO 3166-1 alpha-2 country codes allowed to vote; channels only.",
                },
                "correct_option_ids": {
                    "type": "array",
                    "items": {"type": "integer"},
                    "description": "Ascending 0-based indexes of the correct options; required for quizzes.",
                },
                "explanation": {
                    "type": "string",
                    "description": "Text shown after a wrong quiz answer, up to 200 characters.",
                },
                "explanation_parse_mode": {
                    "type": "string",
                    "enum": ["MarkdownV2", "HTML", "Markdown"],
                    "description": "Formatting mode for the explanation: MarkdownV2, HTML or Markdown.",
                },
                "explanation_entities": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "MessageEntity list for the explanation, used instead of its parse mode.",
                },
                "explanation_media": {
                    "type": "object",
                    "description": "InputPollMedia object added to the quiz explanation.",
                },
                "open_period": {
                    "type": "integer",
                    "description": "Seconds the poll stays open, 5 to 2628000; not with close_date.",
                },
                "close_date": {
                    "type": "integer",
                    "description": "Unix time when the poll closes, 5 to 2628000 seconds ahead; not with open_period.",
                },
                "is_closed": {
                    "type": "boolean",
                    "description": "Close the poll right away, for a preview.",
                },
                "description": {
                    "type": "string",
                    "description": "Poll description, up to 1024 characters.",
                },
                "description_parse_mode": {
                    "type": "string",
                    "enum": ["MarkdownV2", "HTML", "Markdown"],
                    "description": "Formatting mode for the description: MarkdownV2, HTML or Markdown.",
                },
                "description_entities": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "MessageEntity list for the description, used instead of its parse mode.",
                },
                "media": {
                    "type": "object",
                    "description": "InputPollMedia object added to the poll description.",
                },
                "disable_notification": {
                    "type": "boolean",
                    "description": "Send silently, without a notification sound.",
                },
                "protect_content": {
                    "type": "boolean",
                    "description": "Block forwarding and saving of the sent message.",
                },
                "allow_paid_broadcast": {
                    "type": "boolean",
                    "description": "Allow up to 1000 messages per second for 0.1 Stars each, paid from the bot's balance.",
                },
                "message_effect_id": {
                    "type": "string",
                    "description": "Message effect ID to show; private chats only.",
                },
                "reply_parameters": {
                    "type": "object",
                    "description": "ReplyParameters object naming the message to reply to.",
                },
                "reply_markup": {
                    "type": "object",
                    "description": "Inline keyboard or reply keyboard object.",
                },
            },
            "required": ["chat_id", "question", "options"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "telegram.send_dice",
        "provider": "telegram",
        "description": "Send a dice/emoji animation",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "business_connection_id": {
                    "type": "string",
                    "description": "Business connection ID, from a business_connection update.",
                },
                "chat_id": {
                    "type": ["string", "integer"],
                    "description": "Chat ID or @username, from get_chat or an incoming update.",
                },
                "message_thread_id": {
                    "type": "integer",
                    "description": "Forum topic ID to post in, from create_forum_topic or a message.",
                },
                "direct_messages_topic_id": {
                    "type": "integer",
                    "description": "Direct messages topic ID; required when posting to a channel's direct messages chat.",
                },
                "emoji": {
                    "type": "string",
                    "enum": ["🎲", "🎯", "🏀", "⚽", "🎳", "🎰"],
                    "description": "Dice emoji that sets the animation; defaults to the die.",
                },
                "disable_notification": {
                    "type": "boolean",
                    "description": "Send silently, without a notification sound.",
                },
                "protect_content": {
                    "type": "boolean",
                    "description": "Block forwarding and saving of the sent message.",
                },
                "allow_paid_broadcast": {
                    "type": "boolean",
                    "description": "Allow up to 1000 messages per second for 0.1 Stars each, paid from the bot's balance.",
                },
                "message_effect_id": {
                    "type": "string",
                    "description": "Message effect ID to show; private chats only.",
                },
                "suggested_post_parameters": {
                    "type": "object",
                    "description": "SuggestedPostParameters object; direct messages chats only.",
                },
                "reply_parameters": {
                    "type": "object",
                    "description": "ReplyParameters object naming the message to reply to.",
                },
                "reply_markup": {
                    "type": "object",
                    "description": "Inline keyboard or reply keyboard object.",
                },
            },
            "required": ["chat_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "telegram.send_chat_action",
        "provider": "telegram",
        "description": "Show typing/recording indicator",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "business_connection_id": {
                    "type": "string",
                    "description": "Business connection ID to act for, from a business_connection update.",
                },
                "chat_id": {
                    "type": ["string", "integer"],
                    "description": "Chat ID or @username, from get_chat or an incoming update.",
                },
                "message_thread_id": {
                    "type": "integer",
                    "description": "Forum topic ID to post in, from create_forum_topic or a message.",
                },
                "action": {
                    "type": "string",
                    "enum": [
                        "typing",
                        "upload_photo",
                        "record_video",
                        "upload_video",
                        "record_voice",
                        "upload_voice",
                        "upload_document",
                        "choose_sticker",
                        "find_location",
                        "record_video_note",
                        "upload_video_note",
                    ],
                    "description": "Activity to show, such as typing or upload_photo.",
                },
            },
            "required": ["chat_id", "action"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "telegram.forward_message",
        "provider": "telegram",
        "description": "Forward a message between chats",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "chat_id": {
                    "type": ["string", "integer"],
                    "description": "Chat ID or @username, from get_chat or an incoming update.",
                },
                "message_thread_id": {
                    "type": "integer",
                    "description": "Forum topic ID to post in, from create_forum_topic or a message.",
                },
                "direct_messages_topic_id": {
                    "type": "integer",
                    "description": "Direct messages topic ID; required when posting to a channel's direct messages chat.",
                },
                "from_chat_id": {
                    "type": ["string", "integer"],
                    "description": "Source chat ID or @username the messages come from.",
                },
                "video_start_timestamp": {
                    "type": "integer",
                    "description": "New start second for a forwarded or copied video.",
                },
                "disable_notification": {
                    "type": "boolean",
                    "description": "Send silently, without a notification sound.",
                },
                "protect_content": {
                    "type": "boolean",
                    "description": "Block forwarding and saving of the sent message.",
                },
                "message_effect_id": {
                    "type": "string",
                    "description": "Message effect ID to show; private chats only.",
                },
                "suggested_post_parameters": {
                    "type": "object",
                    "description": "SuggestedPostParameters object; direct messages chats only.",
                },
                "message_id": {
                    "type": "integer",
                    "description": "Message ID, from the sent message or an incoming update.",
                },
            },
            "required": ["chat_id", "from_chat_id", "message_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "telegram.copy_message",
        "provider": "telegram",
        "description": "Copy a message (no forwarded tag)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "chat_id": {
                    "type": ["string", "integer"],
                    "description": "Chat ID or @username, from get_chat or an incoming update.",
                },
                "message_thread_id": {
                    "type": "integer",
                    "description": "Forum topic ID to post in, from create_forum_topic or a message.",
                },
                "direct_messages_topic_id": {
                    "type": "integer",
                    "description": "Direct messages topic ID; required when posting to a channel's direct messages chat.",
                },
                "from_chat_id": {
                    "type": ["string", "integer"],
                    "description": "Source chat ID or @username the messages come from.",
                },
                "message_id": {
                    "type": "integer",
                    "description": "Message ID, from the sent message or an incoming update.",
                },
                "video_start_timestamp": {
                    "type": "integer",
                    "description": "New start second for a forwarded or copied video.",
                },
                "caption": {
                    "type": "string",
                    "description": "Media caption, up to 1024 characters.",
                },
                "parse_mode": {
                    "type": "string",
                    "description": "Formatting mode for the text: MarkdownV2, HTML or Markdown.",
                },
                "caption_entities": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "MessageEntity list for the caption, used instead of parse_mode.",
                },
                "show_caption_above_media": {
                    "type": "boolean",
                    "description": "Show the caption above the media.",
                },
                "disable_notification": {
                    "type": "boolean",
                    "description": "Send silently, without a notification sound.",
                },
                "protect_content": {
                    "type": "boolean",
                    "description": "Block forwarding and saving of the sent message.",
                },
                "allow_paid_broadcast": {
                    "type": "boolean",
                    "description": "Allow up to 1000 messages per second for 0.1 Stars each, paid from the bot's balance.",
                },
                "message_effect_id": {
                    "type": "string",
                    "description": "Message effect ID to show; private chats only.",
                },
                "suggested_post_parameters": {
                    "type": "object",
                    "description": "SuggestedPostParameters object; direct messages chats only.",
                },
                "reply_parameters": {
                    "type": "object",
                    "description": "ReplyParameters object naming the message to reply to.",
                },
                "reply_markup": {
                    "type": "object",
                    "description": "Inline keyboard or reply keyboard object.",
                },
            },
            "required": ["chat_id", "from_chat_id", "message_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    # -- Edits / deletes / pins ----------------------------------------------
    {
        "capability_id": "telegram.edit_message_text",
        "provider": "telegram",
        "description": "Edit a message's text",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "business_connection_id": {
                    "type": "string",
                    "description": "Business connection ID, from a business_connection update.",
                },
                "chat_id": {
                    "type": ["string", "integer"],
                    "description": "Chat ID or @username, from get_chat or an incoming update.",
                },
                "message_id": {
                    "type": "integer",
                    "description": "Message ID, from the sent message or an incoming update.",
                },
                "inline_message_id": {
                    "type": "string",
                    "description": "Inline message ID, from a chosen inline result; use instead of chat_id and message_id.",
                },
                "text": {
                    "type": "string",
                    "description": "New text, 1 to 4096 characters; required unless rich_message is set.",
                },
                "parse_mode": {
                    "type": "string",
                    "description": "Formatting mode for the text: MarkdownV2, HTML or Markdown.",
                },
                "entities": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "MessageEntity list to use instead of parse_mode.",
                },
                "disable_web_page_preview": {
                    "type": "boolean",
                    "description": "Deprecated: sent as link_preview_options.is_disabled. Use link_preview_options.",
                },
                "link_preview_options": {
                    "type": "object",
                    "description": "LinkPreviewOptions object for the link preview.",
                },
                "rich_message": {
                    "type": "object",
                    "description": "New InputRichMessage content; required unless text is set.",
                },
                "reply_markup": {
                    "type": "object",
                    "description": "Inline keyboard or reply keyboard object.",
                },
            },
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "telegram.edit_message_caption",
        "provider": "telegram",
        "description": "Edit a media message's caption",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "business_connection_id": {
                    "type": "string",
                    "description": "Business connection ID, from a business_connection update.",
                },
                "chat_id": {
                    "type": ["string", "integer"],
                    "description": "Chat ID or @username, from get_chat or an incoming update.",
                },
                "message_id": {
                    "type": "integer",
                    "description": "Message ID, from the sent message or an incoming update.",
                },
                "inline_message_id": {
                    "type": "string",
                    "description": "Inline message ID, from a chosen inline result; use instead of chat_id and message_id.",
                },
                "caption": {
                    "type": "string",
                    "description": "Media caption, up to 1024 characters.",
                },
                "parse_mode": {
                    "type": "string",
                    "description": "Formatting mode for the text: MarkdownV2, HTML or Markdown.",
                },
                "caption_entities": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "MessageEntity list for the caption, used instead of parse_mode.",
                },
                "show_caption_above_media": {
                    "type": "boolean",
                    "description": "Show the caption above the media.",
                },
                "reply_markup": {
                    "type": "object",
                    "description": "Inline keyboard or reply keyboard object.",
                },
            },
            "required": [],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "telegram.edit_message_reply_markup",
        "provider": "telegram",
        "description": "Update inline keyboard on a message",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "business_connection_id": {
                    "type": "string",
                    "description": "Business connection ID, from a business_connection update.",
                },
                "chat_id": {
                    "type": ["string", "integer"],
                    "description": "Chat ID or @username, from get_chat or an incoming update.",
                },
                "message_id": {
                    "type": "integer",
                    "description": "Message ID, from the sent message or an incoming update.",
                },
                "inline_message_id": {
                    "type": "string",
                    "description": "Inline message ID, from a chosen inline result; use instead of chat_id and message_id.",
                },
                "reply_markup": {
                    "type": "object",
                    "description": "Inline keyboard or reply keyboard object.",
                },
            },
            "required": [],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "telegram.delete_message",
        "provider": "telegram",
        "description": "Delete a message",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "chat_id": {
                    "type": ["string", "integer"],
                    "description": "Chat ID or @username, from get_chat or an incoming update.",
                },
                "message_id": {
                    "type": "integer",
                    "description": "Message ID, from the sent message or an incoming update.",
                },
            },
            "required": ["chat_id", "message_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "telegram.pin_chat_message",
        "provider": "telegram",
        "description": "Pin a message in a chat",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "business_connection_id": {
                    "type": "string",
                    "description": "Business connection ID, from a business_connection update.",
                },
                "chat_id": {
                    "type": ["string", "integer"],
                    "description": "Chat ID or @username, from get_chat or an incoming update.",
                },
                "message_id": {
                    "type": "integer",
                    "description": "Message ID, from the sent message or an incoming update.",
                },
                "disable_notification": {
                    "type": "boolean",
                    "description": "Send silently, without a notification sound.",
                },
            },
            "required": ["chat_id", "message_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "telegram.unpin_chat_message",
        "provider": "telegram",
        "description": "Unpin a message",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "business_connection_id": {
                    "type": "string",
                    "description": "Business connection ID, from a business_connection update.",
                },
                "chat_id": {
                    "type": ["string", "integer"],
                    "description": "Chat ID or @username, from get_chat or an incoming update.",
                },
                "message_id": {
                    "type": "integer",
                    "description": "Message ID to unpin; omit to unpin the most recent pinned message.",
                },
            },
            "required": ["chat_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    # -- Callback / inline ----------------------------------------------------
    {
        "capability_id": "telegram.answer_callback_query",
        "provider": "telegram",
        "description": "Acknowledge an inline-keyboard button press",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "callback_query_id": {
                    "type": "string",
                    "description": "Callback query ID, from the callback_query update.",
                },
                "text": {
                    "type": "string",
                    "description": "Notification text, up to 200 characters; omit to show nothing.",
                },
                "show_alert": {
                    "type": "boolean",
                    "description": "Show an alert dialog instead of a top-of-chat notification.",
                },
                "url": {
                    "type": "string",
                    "description": "URL for the client to open, such as a game URL or a t.me bot link.",
                },
                "cache_time": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "Seconds the answer may be cached.",
                },
            },
            "required": ["callback_query_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "telegram.answer_inline_query",
        "provider": "telegram",
        "description": "Reply to an inline-mode query",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "inline_query_id": {
                    "type": "string",
                    "description": "Inline query ID, from the inline_query update.",
                },
                "results": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "InlineQueryResult objects to show, up to 50.",
                },
                "cache_time": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "Seconds the answer may be cached.",
                },
                "is_personal": {
                    "type": "boolean",
                    "description": "Cache the results only for the user who sent the query.",
                },
                "next_offset": {
                    "type": "string",
                    "description": "Offset the client sends to fetch more results; empty when there are none.",
                },
                "button": {
                    "type": "object",
                    "description": "InlineQueryResultsButton object shown above the results.",
                },
            },
            "required": ["inline_query_id", "results"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    # -- Forum topics ---------------------------------------------------------
    {
        "capability_id": "telegram.create_forum_topic",
        "provider": "telegram",
        "description": "Create a topic in a forum/supergroup",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "chat_id": {
                    "type": ["string", "integer"],
                    "description": "Chat ID or @username, from get_chat or an incoming update.",
                },
                "name": {
                    "type": "string",
                    "description": "Topic name, 1 to 128 characters.",
                },
                "icon_color": {
                    "type": "integer",
                    "description": "Topic icon color as an RGB integer, one of the six values Telegram allows.",
                },
                "icon_custom_emoji_id": {
                    "type": "string",
                    "description": "Custom emoji ID for the topic icon, from get_forum_topic_icon_stickers.",
                },
            },
            "required": ["chat_id", "name"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "telegram.edit_forum_topic",
        "provider": "telegram",
        "description": "Edit a forum topic",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "chat_id": {
                    "type": ["string", "integer"],
                    "description": "Chat ID or @username, from get_chat or an incoming update.",
                },
                "message_thread_id": {
                    "type": "integer",
                    "description": "Forum topic ID to post in, from create_forum_topic or a message.",
                },
                "name": {
                    "type": "string",
                    "description": "New topic name, up to 128 characters; omit to keep the current name.",
                },
                "icon_custom_emoji_id": {
                    "type": "string",
                    "description": "New icon custom emoji ID, from get_forum_topic_icon_stickers; empty removes it.",
                },
            },
            "required": ["chat_id", "message_thread_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "telegram.close_forum_topic",
        "provider": "telegram",
        "description": "Close a forum topic",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "chat_id": {
                    "type": ["string", "integer"],
                    "description": "Chat ID or @username, from get_chat or an incoming update.",
                },
                "message_thread_id": {
                    "type": "integer",
                    "description": "Forum topic ID to post in, from create_forum_topic or a message.",
                },
            },
            "required": ["chat_id", "message_thread_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    # -- Chat membership / leave ---------------------------------------------
    {
        "capability_id": "telegram.leave_chat",
        "provider": "telegram",
        "description": "Have the bot leave a chat",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "chat_id": {
                    "type": ["string", "integer"],
                    "description": "Chat ID or @username, from get_chat or an incoming update.",
                }
            },
            "required": ["chat_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    # -- Polls ---------------------------------------------------------------
    {
        "capability_id": "telegram.stop_poll",
        "provider": "telegram",
        "description": "Stop a running poll",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "business_connection_id": {
                    "type": "string",
                    "description": "Business connection ID, from a business_connection update.",
                },
                "chat_id": {
                    "type": ["string", "integer"],
                    "description": "Chat ID or @username, from get_chat or an incoming update.",
                },
                "message_id": {
                    "type": "integer",
                    "description": "Message ID, from the sent message or an incoming update.",
                },
                "reply_markup": {
                    "type": "object",
                    "description": "Inline keyboard or reply keyboard object.",
                },
            },
            "required": ["chat_id", "message_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    # -- Commands / webhook (admin) ------------------------------------------
    {
        "capability_id": "telegram.set_my_commands",
        "provider": "telegram",
        "description": "Replace the bot's command menu",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "commands": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "BotCommand objects with command and description, up to 100.",
                },
                "scope": {
                    "type": "object",
                    "description": "BotCommandScope object for the users the commands apply to; defaults to all users.",
                },
                "language_code": {
                    "type": "string",
                    "description": "Two-letter ISO 639-1 language code; empty applies to all languages.",
                },
            },
            "required": ["commands"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "telegram.set_webhook",
        "provider": "telegram",
        "description": "Register a webhook URL for the bot",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "url": {
                    "type": "string",
                    "description": "HTTPS URL to send updates to; empty string removes the webhook.",
                },
                "ip_address": {
                    "type": "string",
                    "description": "Fixed IP address to send webhook requests to instead of the DNS result.",
                },
                "max_connections": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "description": "Maximum simultaneous HTTPS connections for update delivery, 1 to 100.",
                },
                "allowed_updates": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Update types to receive, such as message or callback_query; omit to keep current.",
                },
                "drop_pending_updates": {
                    "type": "boolean",
                    "description": "Drop all updates that are waiting to be delivered.",
                },
                "secret_token": {
                    "type": "string",
                    "description": "Secret sent in the X-Telegram-Bot-Api-Secret-Token header, 1 to 256 characters.",
                },
            },
            "required": ["url"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "telegram.delete_webhook",
        "provider": "telegram",
        "description": "Remove the bot's webhook",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "drop_pending_updates": {
                    "type": "boolean",
                    "description": "Drop all updates that are waiting to be delivered.",
                }
            },
            "required": [],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    # -- Moderation (admin destructive) --------------------------------------
    {
        "capability_id": "telegram.ban_chat_member",
        "provider": "telegram",
        "description": "Ban a user from a group/supergroup",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "chat_id": {
                    "type": ["string", "integer"],
                    "description": "Chat ID or @username, from get_chat or an incoming update.",
                },
                "user_id": {
                    "type": "integer",
                    "description": "Telegram user ID, from an incoming update or get_chat_member.",
                },
                "until_date": {
                    "type": "integer",
                    "description": "Unix time when the action ends; under 30 seconds or over 366 days means forever.",
                },
                "revoke_messages": {
                    "type": "boolean",
                    "description": "Delete all of the user's messages in the chat.",
                },
            },
            "required": ["chat_id", "user_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "telegram.restrict_chat_member",
        "provider": "telegram",
        "description": "Restrict a member's permissions",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "chat_id": {
                    "type": ["string", "integer"],
                    "description": "Chat ID or @username, from get_chat or an incoming update.",
                },
                "user_id": {
                    "type": "integer",
                    "description": "Telegram user ID, from an incoming update or get_chat_member.",
                },
                "permissions": {
                    "type": "object",
                    "description": "ChatPermissions object with the new permissions for the user.",
                },
                "use_independent_chat_permissions": {
                    "type": "boolean",
                    "description": "Apply each permission as given instead of letting some imply others.",
                },
                "until_date": {
                    "type": "integer",
                    "description": "Unix time when the action ends; under 30 seconds or over 366 days means forever.",
                },
            },
            "required": ["chat_id", "user_id", "permissions"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "telegram.promote_chat_member",
        "provider": "telegram",
        "description": "Promote or demote a chat member's admin permissions",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "chat_id": {
                    "type": ["string", "integer"],
                    "description": "Chat ID or @username, from get_chat or an incoming update.",
                },
                "user_id": {
                    "type": "integer",
                    "description": "Telegram user ID, from an incoming update or get_chat_member.",
                },
                "is_anonymous": {
                    "type": "boolean",
                    "description": "Hide the administrator's presence in the chat.",
                },
                "can_manage_chat": {
                    "type": "boolean",
                    "description": "Admin can see the event log, boosts and hidden members, and ignore slow mode.",
                },
                "can_delete_messages": {
                    "type": "boolean",
                    "description": "Admin can delete other users' messages.",
                },
                "can_manage_video_chats": {
                    "type": "boolean",
                    "description": "Admin can manage video chats.",
                },
                "can_restrict_members": {
                    "type": "boolean",
                    "description": "Admin can restrict, ban or unban members.",
                },
                "can_promote_members": {
                    "type": "boolean",
                    "description": "Admin can add admins with a subset of their own rights.",
                },
                "can_change_info": {
                    "type": "boolean",
                    "description": "Admin can change the chat title, photo and other settings.",
                },
                "can_invite_users": {
                    "type": "boolean",
                    "description": "Admin can invite new users.",
                },
                "can_post_stories": {
                    "type": "boolean",
                    "description": "Admin can post stories to the chat.",
                },
                "can_edit_stories": {
                    "type": "boolean",
                    "description": "Admin can edit others' stories and manage the story archive.",
                },
                "can_delete_stories": {
                    "type": "boolean",
                    "description": "Admin can delete others' stories.",
                },
                "can_post_messages": {
                    "type": "boolean",
                    "description": "Admin can post in the channel and approve suggested posts; channels only.",
                },
                "can_edit_messages": {
                    "type": "boolean",
                    "description": "Admin can edit others' messages and pin messages; channels only.",
                },
                "can_pin_messages": {
                    "type": "boolean",
                    "description": "Admin can pin messages; supergroups only.",
                },
                "can_manage_topics": {
                    "type": "boolean",
                    "description": "Admin can create, rename, close and reopen forum topics; supergroups only.",
                },
                "can_manage_direct_messages": {
                    "type": "boolean",
                    "description": "Admin can manage the channel's direct messages; channels only.",
                },
                "can_manage_tags": {
                    "type": "boolean",
                    "description": "Admin can edit regular members' tags; groups and supergroups only.",
                },
                "can_send_welcome_messages": {
                    "type": "boolean",
                    "description": "Admin can manage and send chat welcome messages.",
                },
            },
            "required": ["chat_id", "user_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    # -- Messages, reactions and edits -----------------------------------------
    {
        "capability_id": "telegram.forward_messages",
        "provider": "telegram",
        "description": "Forward several messages between chats",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "chat_id": {
                    "type": ["string", "integer"],
                    "description": "Chat ID or @username, from get_chat or an incoming update.",
                },
                "message_thread_id": {
                    "type": "integer",
                    "description": "Forum topic ID to post in, from create_forum_topic or a message.",
                },
                "direct_messages_topic_id": {
                    "type": "integer",
                    "description": "Direct messages topic ID; required when posting to a channel's direct messages chat.",
                },
                "from_chat_id": {
                    "type": ["string", "integer"],
                    "description": "Source chat ID or @username the messages come from.",
                },
                "message_ids": {
                    "type": "array",
                    "items": {"type": "integer"},
                    "minItems": 1,
                    "maxItems": 100,
                    "description": "1 to 100 message IDs in from_chat_id, in increasing order.",
                },
                "disable_notification": {
                    "type": "boolean",
                    "description": "Send silently, without a notification sound.",
                },
                "protect_content": {
                    "type": "boolean",
                    "description": "Block forwarding and saving of the sent message.",
                },
            },
            "required": ["chat_id", "from_chat_id", "message_ids"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "telegram.copy_messages",
        "provider": "telegram",
        "description": "Copy several messages without a forwarded tag",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "chat_id": {
                    "type": ["string", "integer"],
                    "description": "Chat ID or @username, from get_chat or an incoming update.",
                },
                "message_thread_id": {
                    "type": "integer",
                    "description": "Forum topic ID to post in, from create_forum_topic or a message.",
                },
                "direct_messages_topic_id": {
                    "type": "integer",
                    "description": "Direct messages topic ID; required when posting to a channel's direct messages chat.",
                },
                "from_chat_id": {
                    "type": ["string", "integer"],
                    "description": "Source chat ID or @username the messages come from.",
                },
                "message_ids": {
                    "type": "array",
                    "items": {"type": "integer"},
                    "minItems": 1,
                    "maxItems": 100,
                    "description": "1 to 100 message IDs in from_chat_id, in increasing order.",
                },
                "disable_notification": {
                    "type": "boolean",
                    "description": "Send silently, without a notification sound.",
                },
                "protect_content": {
                    "type": "boolean",
                    "description": "Block forwarding and saving of the sent message.",
                },
                "remove_caption": {
                    "type": "boolean",
                    "description": "Copy media without their captions.",
                },
            },
            "required": ["chat_id", "from_chat_id", "message_ids"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "telegram.send_live_photo",
        "provider": "telegram",
        "description": "Send a live photo (file_id)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "business_connection_id": {
                    "type": "string",
                    "description": "Business connection ID, from a business_connection update.",
                },
                "chat_id": {
                    "type": ["string", "integer"],
                    "description": "Chat ID or @username, from get_chat or an incoming update.",
                },
                "message_thread_id": {
                    "type": "integer",
                    "description": "Forum topic ID to post in, from create_forum_topic or a message.",
                },
                "direct_messages_topic_id": {
                    "type": "integer",
                    "description": "Direct messages topic ID; required when posting to a channel's direct messages chat.",
                },
                "ephemeral_message_parameters": {
                    "type": "object",
                    "description": "EphemeralMessageParameters object to send the message only to one user.",
                },
                "live_photo": {
                    "type": "string",
                    "description": "Live photo video file_id, from an earlier message.",
                },
                "photo": {
                    "type": "string",
                    "description": "Static photo file_id, from an earlier message.",
                },
                "caption": {
                    "type": "string",
                    "description": "Media caption, up to 1024 characters.",
                },
                "parse_mode": {
                    "type": "string",
                    "enum": ["MarkdownV2", "HTML", "Markdown"],
                    "description": "Formatting mode for the text: MarkdownV2, HTML or Markdown.",
                },
                "caption_entities": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "MessageEntity list for the caption, used instead of parse_mode.",
                },
                "show_caption_above_media": {
                    "type": "boolean",
                    "description": "Show the caption above the media.",
                },
                "has_spoiler": {
                    "type": "boolean",
                    "description": "Cover the media with a spoiler animation.",
                },
                "disable_notification": {
                    "type": "boolean",
                    "description": "Send silently, without a notification sound.",
                },
                "protect_content": {
                    "type": "boolean",
                    "description": "Block forwarding and saving of the sent message.",
                },
                "allow_paid_broadcast": {
                    "type": "boolean",
                    "description": "Allow up to 1000 messages per second for 0.1 Stars each, paid from the bot's balance.",
                },
                "message_effect_id": {
                    "type": "string",
                    "description": "Message effect ID to show; private chats only.",
                },
                "suggested_post_parameters": {
                    "type": "object",
                    "description": "SuggestedPostParameters object; direct messages chats only.",
                },
                "reply_parameters": {
                    "type": "object",
                    "description": "ReplyParameters object naming the message to reply to.",
                },
                "reply_markup": {
                    "type": "object",
                    "description": "Inline keyboard or reply keyboard object.",
                },
            },
            "required": ["chat_id", "live_photo", "photo"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "telegram.send_video_note",
        "provider": "telegram",
        "description": "Send a round video note (file_id)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "business_connection_id": {
                    "type": "string",
                    "description": "Business connection ID, from a business_connection update.",
                },
                "chat_id": {
                    "type": ["string", "integer"],
                    "description": "Chat ID or @username, from get_chat or an incoming update.",
                },
                "message_thread_id": {
                    "type": "integer",
                    "description": "Forum topic ID to post in, from create_forum_topic or a message.",
                },
                "direct_messages_topic_id": {
                    "type": "integer",
                    "description": "Direct messages topic ID; required when posting to a channel's direct messages chat.",
                },
                "ephemeral_message_parameters": {
                    "type": "object",
                    "description": "EphemeralMessageParameters object to send the message only to one user.",
                },
                "video_note": {
                    "type": "string",
                    "description": "Video note file_id, from an earlier message.",
                },
                "duration": {"type": "integer", "description": "Duration in seconds."},
                "length": {
                    "type": "integer",
                    "description": "Video width and height (diameter) in pixels.",
                },
                "thumbnail": {
                    "type": "string",
                    "description": "Thumbnail file_id or HTTP URL.",
                },
                "disable_notification": {
                    "type": "boolean",
                    "description": "Send silently, without a notification sound.",
                },
                "protect_content": {
                    "type": "boolean",
                    "description": "Block forwarding and saving of the sent message.",
                },
                "allow_paid_broadcast": {
                    "type": "boolean",
                    "description": "Allow up to 1000 messages per second for 0.1 Stars each, paid from the bot's balance.",
                },
                "message_effect_id": {
                    "type": "string",
                    "description": "Message effect ID to show; private chats only.",
                },
                "suggested_post_parameters": {
                    "type": "object",
                    "description": "SuggestedPostParameters object; direct messages chats only.",
                },
                "reply_parameters": {
                    "type": "object",
                    "description": "ReplyParameters object naming the message to reply to.",
                },
                "reply_markup": {
                    "type": "object",
                    "description": "Inline keyboard or reply keyboard object.",
                },
            },
            "required": ["chat_id", "video_note"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "telegram.send_venue",
        "provider": "telegram",
        "description": "Send a venue with address",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "business_connection_id": {
                    "type": "string",
                    "description": "Business connection ID, from a business_connection update.",
                },
                "chat_id": {
                    "type": ["string", "integer"],
                    "description": "Chat ID or @username, from get_chat or an incoming update.",
                },
                "message_thread_id": {
                    "type": "integer",
                    "description": "Forum topic ID to post in, from create_forum_topic or a message.",
                },
                "direct_messages_topic_id": {
                    "type": "integer",
                    "description": "Direct messages topic ID; required when posting to a channel's direct messages chat.",
                },
                "ephemeral_message_parameters": {
                    "type": "object",
                    "description": "EphemeralMessageParameters object to send the message only to one user.",
                },
                "latitude": {"type": "number", "description": "Latitude in degrees."},
                "longitude": {"type": "number", "description": "Longitude in degrees."},
                "title": {"type": "string", "description": "Venue name."},
                "address": {"type": "string", "description": "Venue street address."},
                "foursquare_id": {
                    "type": "string",
                    "description": "Foursquare identifier of the venue.",
                },
                "foursquare_type": {
                    "type": "string",
                    "description": "Foursquare type of the venue, such as food/icecream.",
                },
                "google_place_id": {
                    "type": "string",
                    "description": "Google Places identifier of the venue.",
                },
                "google_place_type": {
                    "type": "string",
                    "description": "Google Places type of the venue.",
                },
                "disable_notification": {
                    "type": "boolean",
                    "description": "Send silently, without a notification sound.",
                },
                "protect_content": {
                    "type": "boolean",
                    "description": "Block forwarding and saving of the sent message.",
                },
                "allow_paid_broadcast": {
                    "type": "boolean",
                    "description": "Allow up to 1000 messages per second for 0.1 Stars each, paid from the bot's balance.",
                },
                "message_effect_id": {
                    "type": "string",
                    "description": "Message effect ID to show; private chats only.",
                },
                "suggested_post_parameters": {
                    "type": "object",
                    "description": "SuggestedPostParameters object; direct messages chats only.",
                },
                "reply_parameters": {
                    "type": "object",
                    "description": "ReplyParameters object naming the message to reply to.",
                },
                "reply_markup": {
                    "type": "object",
                    "description": "Inline keyboard or reply keyboard object.",
                },
            },
            "required": ["chat_id", "latitude", "longitude", "title", "address"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "telegram.send_sticker",
        "provider": "telegram",
        "description": "Send a sticker (URL or file_id)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "business_connection_id": {
                    "type": "string",
                    "description": "Business connection ID, from a business_connection update.",
                },
                "chat_id": {
                    "type": ["string", "integer"],
                    "description": "Chat ID or @username, from get_chat or an incoming update.",
                },
                "message_thread_id": {
                    "type": "integer",
                    "description": "Forum topic ID to post in, from create_forum_topic or a message.",
                },
                "direct_messages_topic_id": {
                    "type": "integer",
                    "description": "Direct messages topic ID; required when posting to a channel's direct messages chat.",
                },
                "ephemeral_message_parameters": {
                    "type": "object",
                    "description": "EphemeralMessageParameters object to send the message only to one user.",
                },
                "sticker": {
                    "type": "string",
                    "description": "Sticker file_id or .WEBP HTTP URL.",
                },
                "emoji": {
                    "type": "string",
                    "description": "Emoji for a sticker that was just uploaded.",
                },
                "disable_notification": {
                    "type": "boolean",
                    "description": "Send silently, without a notification sound.",
                },
                "protect_content": {
                    "type": "boolean",
                    "description": "Block forwarding and saving of the sent message.",
                },
                "allow_paid_broadcast": {
                    "type": "boolean",
                    "description": "Allow up to 1000 messages per second for 0.1 Stars each, paid from the bot's balance.",
                },
                "message_effect_id": {
                    "type": "string",
                    "description": "Message effect ID to show; private chats only.",
                },
                "suggested_post_parameters": {
                    "type": "object",
                    "description": "SuggestedPostParameters object; direct messages chats only.",
                },
                "reply_parameters": {
                    "type": "object",
                    "description": "ReplyParameters object naming the message to reply to.",
                },
                "reply_markup": {
                    "type": "object",
                    "description": "Inline keyboard or reply keyboard object.",
                },
            },
            "required": ["chat_id", "sticker"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "telegram.send_rich_message",
        "provider": "telegram",
        "description": "Send a rich message built from blocks",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "business_connection_id": {
                    "type": "string",
                    "description": "Business connection ID, from a business_connection update.",
                },
                "chat_id": {
                    "type": ["string", "integer"],
                    "description": "Chat ID or @username, from get_chat or an incoming update.",
                },
                "message_thread_id": {
                    "type": "integer",
                    "description": "Forum topic ID to post in, from create_forum_topic or a message.",
                },
                "direct_messages_topic_id": {
                    "type": "integer",
                    "description": "Direct messages topic ID; required when posting to a channel's direct messages chat.",
                },
                "ephemeral_message_parameters": {
                    "type": "object",
                    "description": "EphemeralMessageParameters object to send the message only to one user.",
                },
                "rich_message": {
                    "type": "object",
                    "description": "InputRichMessage object with the message blocks.",
                },
                "disable_notification": {
                    "type": "boolean",
                    "description": "Send silently, without a notification sound.",
                },
                "protect_content": {
                    "type": "boolean",
                    "description": "Block forwarding and saving of the sent message.",
                },
                "allow_paid_broadcast": {
                    "type": "boolean",
                    "description": "Allow up to 1000 messages per second for 0.1 Stars each, paid from the bot's balance.",
                },
                "message_effect_id": {
                    "type": "string",
                    "description": "Message effect ID to show; private chats only.",
                },
                "suggested_post_parameters": {
                    "type": "object",
                    "description": "SuggestedPostParameters object; direct messages chats only.",
                },
                "reply_parameters": {
                    "type": "object",
                    "description": "ReplyParameters object naming the message to reply to.",
                },
                "reply_markup": {
                    "type": "object",
                    "description": "Inline keyboard or reply keyboard object.",
                },
            },
            "required": ["chat_id", "rich_message"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "telegram.send_message_draft",
        "provider": "telegram",
        "description": "Stream a partial message draft to a private chat",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "chat_id": {
                    "type": "integer",
                    "description": "Private chat ID, from an incoming update.",
                },
                "message_thread_id": {
                    "type": "integer",
                    "description": "Forum topic ID to post in, from create_forum_topic or a message.",
                },
                "draft_id": {
                    "type": "integer",
                    "description": "Non-zero draft ID; reuse it to animate changes to the same draft.",
                },
                "text": {
                    "type": "string",
                    "description": "Partial text, up to 4096 characters; empty shows a thinking placeholder.",
                },
                "parse_mode": {
                    "type": "string",
                    "enum": ["MarkdownV2", "HTML", "Markdown"],
                    "description": "Formatting mode for the text: MarkdownV2, HTML or Markdown.",
                },
                "entities": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "MessageEntity list to use instead of parse_mode.",
                },
                "can_stop": {
                    "type": "boolean",
                    "description": "Show the user a button to stop further drafts.",
                },
                "keep_on_stop": {
                    "type": "boolean",
                    "description": "Keep the draft briefly visible after the stop button is pressed.",
                },
            },
            "required": ["chat_id", "draft_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "telegram.send_rich_message_draft",
        "provider": "telegram",
        "description": "Stream a partial rich message draft to a private chat",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "chat_id": {
                    "type": "integer",
                    "description": "Private chat ID, from an incoming update.",
                },
                "message_thread_id": {
                    "type": "integer",
                    "description": "Forum topic ID to post in, from create_forum_topic or a message.",
                },
                "draft_id": {
                    "type": "integer",
                    "description": "Non-zero draft ID; reuse it to animate changes to the same draft.",
                },
                "rich_message": {
                    "type": "object",
                    "description": "InputRichMessage object with the message blocks.",
                },
                "can_stop": {
                    "type": "boolean",
                    "description": "Show the user a button to stop further drafts.",
                },
                "keep_on_stop": {
                    "type": "boolean",
                    "description": "Keep the draft briefly visible after the stop button is pressed.",
                },
            },
            "required": ["chat_id", "draft_id", "rich_message"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "telegram.set_message_reaction",
        "provider": "telegram",
        "description": "Set the bot's reaction on a message",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "chat_id": {
                    "type": ["string", "integer"],
                    "description": "Chat ID or @username, from get_chat or an incoming update.",
                },
                "message_id": {
                    "type": "integer",
                    "description": "Message ID, from the sent message or an incoming update.",
                },
                "reaction": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "ReactionType list to set; empty removes the bot's reaction.",
                },
                "is_big": {
                    "type": "boolean",
                    "description": "Show the reaction with a big animation.",
                },
            },
            "required": ["chat_id", "message_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "telegram.delete_messages",
        "provider": "telegram",
        "description": "Delete up to 100 messages in a chat",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "chat_id": {
                    "type": ["string", "integer"],
                    "description": "Chat ID or @username, from get_chat or an incoming update.",
                },
                "message_ids": {
                    "type": "array",
                    "items": {"type": "integer"},
                    "minItems": 1,
                    "maxItems": 100,
                    "description": "1 to 100 message IDs to delete, from sent messages or updates.",
                },
            },
            "required": ["chat_id", "message_ids"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "telegram.unpin_all_chat_messages",
        "provider": "telegram",
        "description": "Unpin every pinned message in a chat",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "chat_id": {
                    "type": ["string", "integer"],
                    "description": "Chat ID or @username, from get_chat or an incoming update.",
                }
            },
            "required": ["chat_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "telegram.edit_message_media",
        "provider": "telegram",
        "description": "Replace the media of a message",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "business_connection_id": {
                    "type": "string",
                    "description": "Business connection ID, from a business_connection update.",
                },
                "chat_id": {
                    "type": ["string", "integer"],
                    "description": "Chat ID or @username, from get_chat or an incoming update.",
                },
                "message_id": {
                    "type": "integer",
                    "description": "Message ID, from the sent message or an incoming update.",
                },
                "inline_message_id": {
                    "type": "string",
                    "description": "Inline message ID, from a chosen inline result; use instead of chat_id and message_id.",
                },
                "media": {
                    "type": "object",
                    "description": "InputMedia object with the new media file_id or URL.",
                },
                "reply_markup": {
                    "type": "object",
                    "description": "Inline keyboard or reply keyboard object.",
                },
            },
            "required": ["media"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "telegram.edit_message_live_location",
        "provider": "telegram",
        "description": "Move a live location message",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "business_connection_id": {
                    "type": "string",
                    "description": "Business connection ID, from a business_connection update.",
                },
                "chat_id": {
                    "type": ["string", "integer"],
                    "description": "Chat ID or @username, from get_chat or an incoming update.",
                },
                "message_id": {
                    "type": "integer",
                    "description": "Message ID, from the sent message or an incoming update.",
                },
                "inline_message_id": {
                    "type": "string",
                    "description": "Inline message ID, from a chosen inline result; use instead of chat_id and message_id.",
                },
                "latitude": {
                    "type": "number",
                    "description": "New latitude in degrees.",
                },
                "longitude": {
                    "type": "number",
                    "description": "New longitude in degrees.",
                },
                "live_period": {
                    "type": "integer",
                    "description": "New total live period in seconds from the message send time.",
                },
                "horizontal_accuracy": {
                    "type": "number",
                    "description": "Location uncertainty radius in meters, 0 to 1500.",
                },
                "heading": {
                    "type": "integer",
                    "description": "Direction the user is moving in degrees, 1 to 360.",
                },
                "proximity_alert_radius": {
                    "type": "integer",
                    "description": "Proximity alert distance in meters, 1 to 100000.",
                },
                "reply_markup": {
                    "type": "object",
                    "description": "Inline keyboard or reply keyboard object.",
                },
            },
            "required": ["latitude", "longitude"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "telegram.stop_message_live_location",
        "provider": "telegram",
        "description": "Stop updating a live location message",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "business_connection_id": {
                    "type": "string",
                    "description": "Business connection ID, from a business_connection update.",
                },
                "chat_id": {
                    "type": ["string", "integer"],
                    "description": "Chat ID or @username, from get_chat or an incoming update.",
                },
                "message_id": {
                    "type": "integer",
                    "description": "Message ID, from the sent message or an incoming update.",
                },
                "inline_message_id": {
                    "type": "string",
                    "description": "Inline message ID, from a chosen inline result; use instead of chat_id and message_id.",
                },
                "reply_markup": {
                    "type": "object",
                    "description": "Inline keyboard or reply keyboard object.",
                },
            },
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "telegram.edit_ephemeral_message_text",
        "provider": "telegram",
        "description": "Edit the text of an ephemeral message",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "chat_id": {
                    "type": ["string", "integer"],
                    "description": "Chat ID or @username, from get_chat or an incoming update.",
                },
                "receiver_user_id": {
                    "type": "integer",
                    "description": "User ID that received the ephemeral message, from the send result.",
                },
                "ephemeral_message_id": {
                    "type": "integer",
                    "description": "Ephemeral message ID, from the send result.",
                },
                "text": {
                    "type": "string",
                    "description": "New text, up to 4096 characters; required unless rich_message is set.",
                },
                "parse_mode": {
                    "type": "string",
                    "enum": ["MarkdownV2", "HTML", "Markdown"],
                    "description": "Formatting mode for the text: MarkdownV2, HTML or Markdown.",
                },
                "entities": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "MessageEntity list to use instead of parse_mode.",
                },
                "rich_message": {
                    "type": "object",
                    "description": "New InputRichMessage content; required unless text is set.",
                },
                "link_preview_options": {
                    "type": "object",
                    "description": "LinkPreviewOptions object for the link preview.",
                },
                "reply_markup": {
                    "type": "object",
                    "description": "Inline keyboard or reply keyboard object.",
                },
            },
            "required": ["chat_id", "receiver_user_id", "ephemeral_message_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "telegram.edit_ephemeral_message_media",
        "provider": "telegram",
        "description": "Edit the media of an ephemeral message",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "chat_id": {
                    "type": ["string", "integer"],
                    "description": "Chat ID or @username, from get_chat or an incoming update.",
                },
                "receiver_user_id": {
                    "type": "integer",
                    "description": "User ID that received the ephemeral message, from the send result.",
                },
                "ephemeral_message_id": {
                    "type": "integer",
                    "description": "Ephemeral message ID, from the send result.",
                },
                "media": {
                    "type": "object",
                    "description": "InputMedia object with the new media file_id or URL.",
                },
                "reply_markup": {
                    "type": "object",
                    "description": "Inline keyboard or reply keyboard object.",
                },
            },
            "required": [
                "chat_id",
                "receiver_user_id",
                "ephemeral_message_id",
                "media",
            ],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "telegram.edit_ephemeral_message_caption",
        "provider": "telegram",
        "description": "Edit the caption of an ephemeral message",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "chat_id": {
                    "type": ["string", "integer"],
                    "description": "Chat ID or @username, from get_chat or an incoming update.",
                },
                "receiver_user_id": {
                    "type": "integer",
                    "description": "User ID that received the ephemeral message, from the send result.",
                },
                "ephemeral_message_id": {
                    "type": "integer",
                    "description": "Ephemeral message ID, from the send result.",
                },
                "caption": {
                    "type": "string",
                    "description": "New caption, up to 1024 characters.",
                },
                "parse_mode": {
                    "type": "string",
                    "enum": ["MarkdownV2", "HTML", "Markdown"],
                    "description": "Formatting mode for the text: MarkdownV2, HTML or Markdown.",
                },
                "caption_entities": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "MessageEntity list for the caption, used instead of parse_mode.",
                },
                "show_caption_above_media": {
                    "type": "boolean",
                    "description": "Show the caption above the media.",
                },
                "reply_markup": {
                    "type": "object",
                    "description": "Inline keyboard or reply keyboard object.",
                },
            },
            "required": ["chat_id", "receiver_user_id", "ephemeral_message_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "telegram.edit_ephemeral_message_reply_markup",
        "provider": "telegram",
        "description": "Edit the inline keyboard of an ephemeral message",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "chat_id": {
                    "type": ["string", "integer"],
                    "description": "Chat ID or @username, from get_chat or an incoming update.",
                },
                "receiver_user_id": {
                    "type": "integer",
                    "description": "User ID that received the ephemeral message, from the send result.",
                },
                "ephemeral_message_id": {
                    "type": "integer",
                    "description": "Ephemeral message ID, from the send result.",
                },
                "reply_markup": {
                    "type": "object",
                    "description": "Inline keyboard or reply keyboard object.",
                },
            },
            "required": ["chat_id", "receiver_user_id", "ephemeral_message_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "telegram.delete_ephemeral_message",
        "provider": "telegram",
        "description": "Remove an ephemeral message from the receiving user",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "chat_id": {
                    "type": ["string", "integer"],
                    "description": "Chat ID or @username, from get_chat or an incoming update.",
                },
                "receiver_user_id": {
                    "type": "integer",
                    "description": "User ID that received the ephemeral message, from the send result.",
                },
                "ephemeral_message_id": {
                    "type": "integer",
                    "description": "Ephemeral message ID, from the send result.",
                },
            },
            "required": ["chat_id", "receiver_user_id", "ephemeral_message_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "telegram.approve_suggested_post",
        "provider": "telegram",
        "description": "Approve a suggested post in a channel's direct messages",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "chat_id": {
                    "type": "integer",
                    "description": "Direct messages chat ID, from the suggested post update.",
                },
                "message_id": {
                    "type": "integer",
                    "description": "Suggested post message ID, from the update.",
                },
                "send_date": {
                    "type": "integer",
                    "description": "Unix time to publish; omit if the post already has a date.",
                },
            },
            "required": ["chat_id", "message_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "telegram.decline_suggested_post",
        "provider": "telegram",
        "description": "Decline a suggested post in a channel's direct messages",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "chat_id": {
                    "type": "integer",
                    "description": "Direct messages chat ID, from the suggested post update.",
                },
                "message_id": {
                    "type": "integer",
                    "description": "Suggested post message ID, from the update.",
                },
                "comment": {
                    "type": "string",
                    "description": "Reason shown to the post's author, up to 128 characters.",
                },
            },
            "required": ["chat_id", "message_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "telegram.answer_guest_query",
        "provider": "telegram",
        "description": "Reply to a guest message",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "guest_query_id": {
                    "type": "string",
                    "description": "Guest query ID, from the guest_query update.",
                },
                "result": {
                    "type": "object",
                    "description": "InlineQueryResult object describing the reply.",
                },
            },
            "required": ["guest_query_id", "result"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "telegram.answer_web_app_query",
        "provider": "telegram",
        "description": "Send the result of a Mini App interaction",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "web_app_query_id": {
                    "type": "string",
                    "description": "Web App query ID, from the Mini App's initData.",
                },
                "result": {
                    "type": "object",
                    "description": "InlineQueryResult object describing the message to send.",
                },
            },
            "required": ["web_app_query_id", "result"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "telegram.save_prepared_inline_message",
        "provider": "telegram",
        "description": "Store a message a Mini App user can send",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": {
                    "type": "integer",
                    "description": "User ID allowed to send the prepared message.",
                },
                "result": {
                    "type": "object",
                    "description": "InlineQueryResult object describing the message.",
                },
                "allow_user_chats": {
                    "type": "boolean",
                    "description": "Allow sending to private chats with users.",
                },
                "allow_bot_chats": {
                    "type": "boolean",
                    "description": "Allow sending to private chats with bots.",
                },
                "allow_group_chats": {
                    "type": "boolean",
                    "description": "Allow sending to groups and supergroups.",
                },
                "allow_channel_chats": {
                    "type": "boolean",
                    "description": "Allow sending to channels.",
                },
            },
            "required": ["user_id", "result"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "telegram.save_prepared_keyboard_button",
        "provider": "telegram",
        "description": "Store a keyboard button for a Mini App user",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": {
                    "type": "integer",
                    "description": "User ID allowed to use the button.",
                },
                "button": {
                    "type": "object",
                    "description": "KeyboardButton object of type request_users, request_chat or request_managed_bot.",
                },
            },
            "required": ["user_id", "button"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "telegram.get_user_profile_audios",
        "provider": "telegram",
        "description": "List a user's profile audios",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": {
                    "type": "integer",
                    "description": "Telegram user ID, from an incoming update or get_chat_member.",
                },
                "offset": {
                    "type": "integer",
                    "description": "Index of the first audio to return.",
                },
                "limit": {
                    "type": "integer",
                    "description": "Maximum number of entries to return, 1 to 100.",
                },
            },
            "required": ["user_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "telegram.get_user_personal_chat_messages",
        "provider": "telegram",
        "description": "Get recent messages from a user's personal chat",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": {
                    "type": "integer",
                    "description": "Telegram user ID, from an incoming update or get_chat_member.",
                },
                "limit": {
                    "type": "integer",
                    "description": "Maximum number of messages to return, 1 to 20.",
                },
            },
            "required": ["user_id", "limit"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "telegram.get_user_chat_boosts",
        "provider": "telegram",
        "description": "List boosts a user added to a chat",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "chat_id": {
                    "type": ["string", "integer"],
                    "description": "Chat ID or @username of the channel.",
                },
                "user_id": {
                    "type": "integer",
                    "description": "Telegram user ID, from an incoming update or get_chat_member.",
                },
            },
            "required": ["chat_id", "user_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "telegram.send_game",
        "provider": "telegram",
        "description": "Send an HTML5 game registered with BotFather",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "business_connection_id": {
                    "type": "string",
                    "description": "Business connection ID, from a business_connection update.",
                },
                "chat_id": {
                    "type": ["string", "integer"],
                    "description": "Target chat ID, from an incoming update.",
                },
                "message_thread_id": {
                    "type": "integer",
                    "description": "Forum topic ID to post in, from create_forum_topic or a message.",
                },
                "game_short_name": {
                    "type": "string",
                    "description": "Game short name, set up via @BotFather.",
                },
                "disable_notification": {
                    "type": "boolean",
                    "description": "Send silently, without a notification sound.",
                },
                "protect_content": {
                    "type": "boolean",
                    "description": "Block forwarding and saving of the sent message.",
                },
                "allow_paid_broadcast": {
                    "type": "boolean",
                    "description": "Allow up to 1000 messages per second for 0.1 Stars each, paid from the bot's balance.",
                },
                "message_effect_id": {
                    "type": "string",
                    "description": "Message effect ID to show; private chats only.",
                },
                "reply_parameters": {
                    "type": "object",
                    "description": "ReplyParameters object naming the message to reply to.",
                },
                "reply_markup": {
                    "type": "object",
                    "description": "Inline keyboard whose first button must launch the game.",
                },
            },
            "required": ["chat_id", "game_short_name"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "telegram.set_game_score",
        "provider": "telegram",
        "description": "Set a user's score in a game message",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": {
                    "type": "integer",
                    "description": "User ID whose score to set.",
                },
                "score": {"type": "integer", "description": "New score, non-negative."},
                "force": {
                    "type": "boolean",
                    "description": "Allow the score to go down.",
                },
                "disable_edit_message": {
                    "type": "boolean",
                    "description": "Do not update the game message with the new scoreboard.",
                },
                "chat_id": {
                    "type": "integer",
                    "description": "Chat ID of the game message; use with message_id.",
                },
                "message_id": {
                    "type": "integer",
                    "description": "Message ID, from the sent message or an incoming update.",
                },
                "inline_message_id": {
                    "type": "string",
                    "description": "Inline message ID, from a chosen inline result; use instead of chat_id and message_id.",
                },
            },
            "required": ["user_id", "score"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "telegram.get_game_high_scores",
        "provider": "telegram",
        "description": "Get high scores for a game message",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": {
                    "type": "integer",
                    "description": "User ID whose score and neighbors to return.",
                },
                "chat_id": {
                    "type": "integer",
                    "description": "Chat ID of the game message; use with message_id.",
                },
                "message_id": {
                    "type": "integer",
                    "description": "Message ID, from the sent message or an incoming update.",
                },
                "inline_message_id": {
                    "type": "string",
                    "description": "Inline message ID, from a chosen inline result; use instead of chat_id and message_id.",
                },
            },
            "required": ["user_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    # -- Forum topics ----------------------------------------------------------
    {
        "capability_id": "telegram.get_forum_topic_icon_stickers",
        "provider": "telegram",
        "description": "List stickers usable as forum topic icons",
        "parameter_schema": {"type": "object"},
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "telegram.reopen_forum_topic",
        "provider": "telegram",
        "description": "Reopen a closed forum topic",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "chat_id": {
                    "type": ["string", "integer"],
                    "description": "Chat ID or @username, from get_chat or an incoming update.",
                },
                "message_thread_id": {
                    "type": "integer",
                    "description": "Forum topic ID to post in, from create_forum_topic or a message.",
                },
            },
            "required": ["chat_id", "message_thread_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "telegram.delete_forum_topic",
        "provider": "telegram",
        "description": "Delete a forum topic and all its messages",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "chat_id": {
                    "type": ["string", "integer"],
                    "description": "Chat ID or @username, from get_chat or an incoming update.",
                },
                "message_thread_id": {
                    "type": "integer",
                    "description": "Forum topic ID to post in, from create_forum_topic or a message.",
                },
            },
            "required": ["chat_id", "message_thread_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "telegram.unpin_all_forum_topic_messages",
        "provider": "telegram",
        "description": "Unpin every message in a forum topic",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "chat_id": {
                    "type": ["string", "integer"],
                    "description": "Chat ID or @username, from get_chat or an incoming update.",
                },
                "message_thread_id": {
                    "type": "integer",
                    "description": "Forum topic ID to post in, from create_forum_topic or a message.",
                },
            },
            "required": ["chat_id", "message_thread_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "telegram.edit_general_forum_topic",
        "provider": "telegram",
        "description": "Rename the General forum topic",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "chat_id": {
                    "type": ["string", "integer"],
                    "description": "Chat ID or @username, from get_chat or an incoming update.",
                },
                "name": {
                    "type": "string",
                    "description": "New topic name, 1 to 128 characters.",
                },
            },
            "required": ["chat_id", "name"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "telegram.close_general_forum_topic",
        "provider": "telegram",
        "description": "Close the General forum topic",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "chat_id": {
                    "type": ["string", "integer"],
                    "description": "Chat ID or @username, from get_chat or an incoming update.",
                }
            },
            "required": ["chat_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "telegram.reopen_general_forum_topic",
        "provider": "telegram",
        "description": "Reopen the General forum topic",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "chat_id": {
                    "type": ["string", "integer"],
                    "description": "Chat ID or @username, from get_chat or an incoming update.",
                }
            },
            "required": ["chat_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "telegram.hide_general_forum_topic",
        "provider": "telegram",
        "description": "Hide the General topic in a forum supergroup and close it if open",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "chat_id": {
                    "type": ["string", "integer"],
                    "description": "Chat ID or @username, from get_chat or an incoming update.",
                }
            },
            "required": ["chat_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "telegram.unhide_general_forum_topic",
        "provider": "telegram",
        "description": "Show a hidden General topic in a forum supergroup again",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "chat_id": {
                    "type": ["string", "integer"],
                    "description": "Chat ID or @username, from get_chat or an incoming update.",
                }
            },
            "required": ["chat_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "telegram.unpin_all_general_forum_topic_messages",
        "provider": "telegram",
        "description": "Unpin every message in the General forum topic",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "chat_id": {
                    "type": ["string", "integer"],
                    "description": "Chat ID or @username, from get_chat or an incoming update.",
                }
            },
            "required": ["chat_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    # -- Chat administration and invite links ----------------------------------
    {
        "capability_id": "telegram.unban_chat_member",
        "provider": "telegram",
        "description": "Unban a user from a supergroup or channel",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "chat_id": {
                    "type": ["string", "integer"],
                    "description": "Chat ID or @username, from get_chat or an incoming update.",
                },
                "user_id": {
                    "type": "integer",
                    "description": "Telegram user ID, from an incoming update or get_chat_member.",
                },
                "only_if_banned": {
                    "type": "boolean",
                    "description": "Do nothing if the user is not banned.",
                },
            },
            "required": ["chat_id", "user_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "telegram.set_chat_administrator_custom_title",
        "provider": "telegram",
        "description": "Set a custom title for an admin the bot promoted",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "chat_id": {
                    "type": ["string", "integer"],
                    "description": "Chat ID or @username, from get_chat or an incoming update.",
                },
                "user_id": {
                    "type": "integer",
                    "description": "Telegram user ID, from an incoming update or get_chat_member.",
                },
                "custom_title": {
                    "type": "string",
                    "description": "New title, 0 to 16 characters, no emoji.",
                },
            },
            "required": ["chat_id", "user_id", "custom_title"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "telegram.set_chat_member_tag",
        "provider": "telegram",
        "description": "Set a tag for a regular group member",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "chat_id": {
                    "type": ["string", "integer"],
                    "description": "Chat ID or @username, from get_chat or an incoming update.",
                },
                "user_id": {
                    "type": "integer",
                    "description": "Telegram user ID, from an incoming update or get_chat_member.",
                },
                "tag": {
                    "type": "string",
                    "description": "New tag, 0 to 16 characters, no emoji; empty removes it.",
                },
            },
            "required": ["chat_id", "user_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "telegram.ban_chat_sender_chat",
        "provider": "telegram",
        "description": "Ban a channel from posting in a chat",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "chat_id": {
                    "type": ["string", "integer"],
                    "description": "Chat ID or @username, from get_chat or an incoming update.",
                },
                "sender_chat_id": {
                    "type": "integer",
                    "description": "Channel chat ID to act on, from the message's sender_chat.",
                },
            },
            "required": ["chat_id", "sender_chat_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "telegram.unban_chat_sender_chat",
        "provider": "telegram",
        "description": "Unban a channel from posting in a chat",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "chat_id": {
                    "type": ["string", "integer"],
                    "description": "Chat ID or @username, from get_chat or an incoming update.",
                },
                "sender_chat_id": {
                    "type": "integer",
                    "description": "Channel chat ID to act on, from the message's sender_chat.",
                },
            },
            "required": ["chat_id", "sender_chat_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "telegram.set_chat_permissions",
        "provider": "telegram",
        "description": "Set default permissions for all chat members",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "chat_id": {
                    "type": ["string", "integer"],
                    "description": "Chat ID or @username, from get_chat or an incoming update.",
                },
                "permissions": {
                    "type": "object",
                    "description": "ChatPermissions object with the new defaults.",
                },
                "use_independent_chat_permissions": {
                    "type": "boolean",
                    "description": "Apply each permission as given instead of implying related ones.",
                },
            },
            "required": ["chat_id", "permissions"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "telegram.export_chat_invite_link",
        "provider": "telegram",
        "description": "Generate a new primary invite link",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "chat_id": {
                    "type": ["string", "integer"],
                    "description": "Chat ID or @username, from get_chat or an incoming update.",
                }
            },
            "required": ["chat_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "telegram.create_chat_invite_link",
        "provider": "telegram",
        "description": "Create an extra invite link for a chat",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "chat_id": {
                    "type": ["string", "integer"],
                    "description": "Chat ID or @username, from get_chat or an incoming update.",
                },
                "name": {
                    "type": "string",
                    "description": "Link name, 0 to 32 characters.",
                },
                "expire_date": {
                    "type": "integer",
                    "description": "Unix time when the link expires.",
                },
                "member_limit": {
                    "type": "integer",
                    "description": "Maximum members joined through the link, 1 to 99999.",
                },
                "creates_join_request": {
                    "type": "boolean",
                    "description": "Require admin approval for users joining via the link.",
                },
            },
            "required": ["chat_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "telegram.edit_chat_invite_link",
        "provider": "telegram",
        "description": "Edit an invite link the bot created",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "chat_id": {
                    "type": ["string", "integer"],
                    "description": "Chat ID or @username, from get_chat or an incoming update.",
                },
                "invite_link": {
                    "type": "string",
                    "description": "Invite link URL, from create_chat_invite_link or a chat_member update.",
                },
                "name": {
                    "type": "string",
                    "description": "Link name, 0 to 32 characters.",
                },
                "expire_date": {
                    "type": "integer",
                    "description": "Unix time when the link expires.",
                },
                "member_limit": {
                    "type": "integer",
                    "description": "Maximum members joined through the link, 1 to 99999.",
                },
                "creates_join_request": {
                    "type": "boolean",
                    "description": "Require admin approval for users joining via the link.",
                },
            },
            "required": ["chat_id", "invite_link"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "telegram.create_chat_subscription_invite_link",
        "provider": "telegram",
        "description": "Create a paid subscription invite link for a channel",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "chat_id": {
                    "type": ["string", "integer"],
                    "description": "Channel chat ID or @username.",
                },
                "name": {
                    "type": "string",
                    "description": "Link name, 0 to 32 characters.",
                },
                "subscription_period": {
                    "type": "integer",
                    "enum": [2592000],
                    "description": "Subscription length in seconds; must be 2592000 (30 days).",
                },
                "subscription_price": {
                    "type": "integer",
                    "description": "Stars a user pays each period, 1 to 10000.",
                },
            },
            "required": ["chat_id", "subscription_period", "subscription_price"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "telegram.edit_chat_subscription_invite_link",
        "provider": "telegram",
        "description": "Rename a subscription invite link",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "chat_id": {
                    "type": ["string", "integer"],
                    "description": "Chat ID or @username, from get_chat or an incoming update.",
                },
                "invite_link": {
                    "type": "string",
                    "description": "Invite link URL, from create_chat_invite_link or a chat_member update.",
                },
                "name": {
                    "type": "string",
                    "description": "Link name, 0 to 32 characters.",
                },
            },
            "required": ["chat_id", "invite_link"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "telegram.revoke_chat_invite_link",
        "provider": "telegram",
        "description": "Revoke an invite link the bot created",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "chat_id": {
                    "type": ["string", "integer"],
                    "description": "Chat ID or @username, from get_chat or an incoming update.",
                },
                "invite_link": {
                    "type": "string",
                    "description": "Invite link URL, from create_chat_invite_link or a chat_member update.",
                },
            },
            "required": ["chat_id", "invite_link"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "telegram.approve_chat_join_request",
        "provider": "telegram",
        "description": "Let a pending user into the chat; needs the can_invite_users right",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "chat_id": {
                    "type": ["string", "integer"],
                    "description": "Chat ID or @username, from get_chat or an incoming update.",
                },
                "user_id": {
                    "type": "integer",
                    "description": "Telegram user ID, from an incoming update or get_chat_member.",
                },
            },
            "required": ["chat_id", "user_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "telegram.decline_chat_join_request",
        "provider": "telegram",
        "description": "Reject a pending request to join the chat; needs can_invite_users",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "chat_id": {
                    "type": ["string", "integer"],
                    "description": "Chat ID or @username, from get_chat or an incoming update.",
                },
                "user_id": {
                    "type": "integer",
                    "description": "Telegram user ID, from an incoming update or get_chat_member.",
                },
            },
            "required": ["chat_id", "user_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "telegram.answer_chat_join_request_query",
        "provider": "telegram",
        "description": "Approve, decline or queue a join request query",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "chat_join_request_query_id": {
                    "type": "string",
                    "description": "Join request query ID, from the chat_join_request_query update.",
                },
                "result": {
                    "type": "string",
                    "enum": ["approve", "decline", "queue"],
                    "description": "Outcome: approve, decline or queue for admins.",
                },
            },
            "required": ["chat_join_request_query_id", "result"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "telegram.send_chat_join_request_web_app",
        "provider": "telegram",
        "description": "Show a Mini App before resolving a join request query",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "chat_join_request_query_id": {
                    "type": "string",
                    "description": "Join request query ID, from the chat_join_request_query update.",
                },
                "web_app_url": {
                    "type": "string",
                    "description": "HTTPS URL of the Mini App to open.",
                },
            },
            "required": ["chat_join_request_query_id", "web_app_url"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "telegram.delete_chat_photo",
        "provider": "telegram",
        "description": "Delete a chat's photo",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "chat_id": {
                    "type": ["string", "integer"],
                    "description": "Chat ID or @username, from get_chat or an incoming update.",
                }
            },
            "required": ["chat_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "telegram.set_chat_title",
        "provider": "telegram",
        "description": "Change a chat's title",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "chat_id": {
                    "type": ["string", "integer"],
                    "description": "Chat ID or @username, from get_chat or an incoming update.",
                },
                "title": {
                    "type": "string",
                    "description": "New chat title, 1 to 128 characters.",
                },
            },
            "required": ["chat_id", "title"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "telegram.set_chat_description",
        "provider": "telegram",
        "description": "Change a chat's description",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "chat_id": {
                    "type": ["string", "integer"],
                    "description": "Chat ID or @username, from get_chat or an incoming update.",
                },
                "description": {
                    "type": "string",
                    "description": "New chat description, 0 to 255 characters.",
                },
            },
            "required": ["chat_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "telegram.set_chat_sticker_set",
        "provider": "telegram",
        "description": "Set a supergroup's sticker set",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "chat_id": {
                    "type": ["string", "integer"],
                    "description": "Chat ID or @username, from get_chat or an incoming update.",
                },
                "sticker_set_name": {
                    "type": "string",
                    "description": "Sticker set name, from get_sticker_set or a sticker object.",
                },
            },
            "required": ["chat_id", "sticker_set_name"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "telegram.delete_chat_sticker_set",
        "provider": "telegram",
        "description": "Remove a supergroup's sticker set",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "chat_id": {
                    "type": ["string", "integer"],
                    "description": "Chat ID or @username, from get_chat or an incoming update.",
                }
            },
            "required": ["chat_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "telegram.delete_message_reaction",
        "provider": "telegram",
        "description": "Remove a user's or chat's reaction from a message",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "chat_id": {
                    "type": ["string", "integer"],
                    "description": "Chat ID or @username, from get_chat or an incoming update.",
                },
                "message_id": {
                    "type": "integer",
                    "description": "Message ID, from the sent message or an incoming update.",
                },
                "user_id": {
                    "type": "integer",
                    "description": "User whose reaction to remove; omit when actor_chat_id is set.",
                },
                "actor_chat_id": {
                    "type": "integer",
                    "description": "Chat whose reaction to remove; omit when user_id is set.",
                },
            },
            "required": ["chat_id", "message_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "telegram.delete_all_message_reactions",
        "provider": "telegram",
        "description": "Remove recent reactions by a user or chat",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "chat_id": {
                    "type": ["string", "integer"],
                    "description": "Chat ID or @username, from get_chat or an incoming update.",
                },
                "user_id": {
                    "type": "integer",
                    "description": "User whose reactions to remove; omit when actor_chat_id is set.",
                },
                "actor_chat_id": {
                    "type": "integer",
                    "description": "Chat whose reactions to remove; omit when user_id is set.",
                },
            },
            "required": ["chat_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "telegram.set_user_emoji_status",
        "provider": "telegram",
        "description": "Change a user's emoji status (with their consent)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": {
                    "type": "integer",
                    "description": "Telegram user ID, from an incoming update or get_chat_member.",
                },
                "emoji_status_custom_emoji_id": {
                    "type": "string",
                    "description": "Custom emoji ID for the status; empty removes it.",
                },
                "emoji_status_expiration_date": {
                    "type": "integer",
                    "description": "Unix time when the status expires.",
                },
            },
            "required": ["user_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    # -- Bot profile and settings ----------------------------------------------
    {
        "capability_id": "telegram.get_my_name",
        "provider": "telegram",
        "description": "Get the bot's display name for a user language",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "language_code": {
                    "type": "string",
                    "description": "Two-letter ISO 639-1 language code; empty applies to all languages.",
                }
            },
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "telegram.get_my_description",
        "provider": "telegram",
        "description": "Get the bot's description",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "language_code": {
                    "type": "string",
                    "description": "Two-letter ISO 639-1 language code; empty applies to all languages.",
                }
            },
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "telegram.get_my_short_description",
        "provider": "telegram",
        "description": "Get the bot's short description",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "language_code": {
                    "type": "string",
                    "description": "Two-letter ISO 639-1 language code; empty applies to all languages.",
                }
            },
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "telegram.get_chat_menu_button",
        "provider": "telegram",
        "description": "Get the bot's menu button",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "chat_id": {
                    "type": "integer",
                    "description": "Private chat ID; omit for the default menu button.",
                }
            },
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "telegram.get_my_default_administrator_rights",
        "provider": "telegram",
        "description": "Get the bot's default admin rights",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "for_channels": {
                    "type": "boolean",
                    "description": "Get rights for channels instead of groups.",
                }
            },
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "telegram.get_managed_bot_access_settings",
        "provider": "telegram",
        "description": "Get access settings of a managed bot",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": {
                    "type": "integer",
                    "description": "User ID of the managed bot, from the managed_bot update.",
                }
            },
            "required": ["user_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "telegram.delete_my_commands",
        "provider": "telegram",
        "description": "Delete the bot's command list for a scope",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "scope": {
                    "type": "object",
                    "description": "BotCommandScope object; omit for the default scope.",
                },
                "language_code": {
                    "type": "string",
                    "description": "Two-letter ISO 639-1 language code; empty applies to all languages.",
                },
            },
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "telegram.set_my_name",
        "provider": "telegram",
        "description": "Change the bot's name",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "New bot name, 0 to 64 characters; empty removes the localized name.",
                },
                "language_code": {
                    "type": "string",
                    "description": "Two-letter ISO 639-1 language code; empty applies to all languages.",
                },
            },
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "telegram.set_my_description",
        "provider": "telegram",
        "description": "Change the bot's description",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "description": {
                    "type": "string",
                    "description": "New description, 0 to 512 characters; empty removes it.",
                },
                "language_code": {
                    "type": "string",
                    "description": "Two-letter ISO 639-1 language code; empty applies to all languages.",
                },
            },
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "telegram.set_my_short_description",
        "provider": "telegram",
        "description": "Change the bot's short description",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "short_description": {
                    "type": "string",
                    "description": "New short description, 0 to 120 characters; empty removes it.",
                },
                "language_code": {
                    "type": "string",
                    "description": "Two-letter ISO 639-1 language code; empty applies to all languages.",
                },
            },
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "telegram.remove_my_profile_photo",
        "provider": "telegram",
        "description": "Remove the bot's profile photo",
        "parameter_schema": {"type": "object"},
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "telegram.set_chat_menu_button",
        "provider": "telegram",
        "description": "Change the bot's menu button",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "chat_id": {
                    "type": "integer",
                    "description": "Private chat ID; omit to change the default menu button.",
                },
                "menu_button": {
                    "type": "object",
                    "description": "MenuButton object; omit for the default button.",
                },
            },
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "telegram.set_my_default_administrator_rights",
        "provider": "telegram",
        "description": "Change the admin rights the bot requests",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "rights": {
                    "type": "object",
                    "description": "ChatAdministratorRights object; omit to clear the defaults.",
                },
                "for_channels": {
                    "type": "boolean",
                    "description": "Change rights for channels instead of groups.",
                },
            },
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "telegram.set_managed_bot_access_settings",
        "provider": "telegram",
        "description": "Change access settings of a managed bot",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": {
                    "type": "integer",
                    "description": "User ID of the managed bot, from the managed_bot update.",
                },
                "is_access_restricted": {
                    "type": "boolean",
                    "description": "Only let selected users access the bot.",
                },
                "added_user_ids": {
                    "type": "array",
                    "items": {"type": "integer"},
                    "description": "Up to 10 user IDs that can access the bot besides its owner.",
                },
            },
            "required": ["user_id", "is_access_restricted"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "telegram.set_passport_data_errors",
        "provider": "telegram",
        "description": "Tell a user their Telegram Passport data has errors",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": {
                    "type": "integer",
                    "description": "User ID that sent the Passport data.",
                },
                "errors": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "PassportElementError list describing each problem.",
                },
            },
            "required": ["user_id", "errors"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    # -- Business accounts -----------------------------------------------------
    {
        "capability_id": "telegram.get_business_connection",
        "provider": "telegram",
        "description": "Get a business account connection",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "business_connection_id": {
                    "type": "string",
                    "description": "Business connection ID, from a business_connection update.",
                }
            },
            "required": ["business_connection_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "telegram.send_checklist",
        "provider": "telegram",
        "description": "Send a checklist for a business account",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "business_connection_id": {
                    "type": "string",
                    "description": "Business connection ID, from a business_connection update.",
                },
                "chat_id": {
                    "type": ["string", "integer"],
                    "description": "Chat ID or @username of the business chat.",
                },
                "checklist": {
                    "type": "object",
                    "description": "InputChecklist object with the title and tasks.",
                },
                "disable_notification": {
                    "type": "boolean",
                    "description": "Send silently, without a notification sound.",
                },
                "protect_content": {
                    "type": "boolean",
                    "description": "Block forwarding and saving of the sent message.",
                },
                "message_effect_id": {
                    "type": "string",
                    "description": "Message effect ID to show; private chats only.",
                },
                "reply_parameters": {
                    "type": "object",
                    "description": "ReplyParameters object naming the message to reply to.",
                },
                "reply_markup": {
                    "type": "object",
                    "description": "Inline keyboard or reply keyboard object.",
                },
            },
            "required": ["business_connection_id", "chat_id", "checklist"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "telegram.edit_message_checklist",
        "provider": "telegram",
        "description": "Edit a checklist sent for a business account",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "business_connection_id": {
                    "type": "string",
                    "description": "Business connection ID, from a business_connection update.",
                },
                "chat_id": {
                    "type": ["string", "integer"],
                    "description": "Chat ID or @username of the business chat.",
                },
                "message_id": {
                    "type": "integer",
                    "description": "Message ID, from the sent message or an incoming update.",
                },
                "checklist": {
                    "type": "object",
                    "description": "InputChecklist object with the new title and tasks.",
                },
                "reply_markup": {
                    "type": "object",
                    "description": "Inline keyboard or reply keyboard object.",
                },
            },
            "required": [
                "business_connection_id",
                "chat_id",
                "message_id",
                "checklist",
            ],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "telegram.read_business_message",
        "provider": "telegram",
        "description": "Mark a business account message as read",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "business_connection_id": {
                    "type": "string",
                    "description": "Business connection ID, from a business_connection update.",
                },
                "chat_id": {
                    "type": "integer",
                    "description": "Chat ID with an active user, from the business message.",
                },
                "message_id": {
                    "type": "integer",
                    "description": "Message ID to mark as read, from the business message.",
                },
            },
            "required": ["business_connection_id", "chat_id", "message_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "telegram.delete_business_messages",
        "provider": "telegram",
        "description": "Delete messages for a business account",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "business_connection_id": {
                    "type": "string",
                    "description": "Business connection ID, from a business_connection update.",
                },
                "message_ids": {
                    "type": "array",
                    "items": {"type": "integer"},
                    "minItems": 1,
                    "maxItems": 100,
                    "description": "1 to 100 message IDs from one chat, from business_message updates.",
                },
            },
            "required": ["business_connection_id", "message_ids"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "telegram.set_business_account_name",
        "provider": "telegram",
        "description": "Change a business account's name",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "business_connection_id": {
                    "type": "string",
                    "description": "Business connection ID, from a business_connection update.",
                },
                "first_name": {
                    "type": "string",
                    "description": "New first name, 1 to 64 characters.",
                },
                "last_name": {
                    "type": "string",
                    "description": "New last name, 0 to 64 characters.",
                },
            },
            "required": ["business_connection_id", "first_name"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "telegram.set_business_account_username",
        "provider": "telegram",
        "description": "Change a business account's username",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "business_connection_id": {
                    "type": "string",
                    "description": "Business connection ID, from a business_connection update.",
                },
                "username": {
                    "type": "string",
                    "description": "New username without @, 0 to 32 characters; empty removes it.",
                },
            },
            "required": ["business_connection_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "telegram.set_business_account_bio",
        "provider": "telegram",
        "description": "Change a business account's bio",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "business_connection_id": {
                    "type": "string",
                    "description": "Business connection ID, from a business_connection update.",
                },
                "bio": {
                    "type": "string",
                    "description": "New bio, 0 to 140 characters.",
                },
            },
            "required": ["business_connection_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "telegram.remove_business_account_profile_photo",
        "provider": "telegram",
        "description": "Remove a business account's profile photo",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "business_connection_id": {
                    "type": "string",
                    "description": "Business connection ID, from a business_connection update.",
                },
                "is_public": {
                    "type": "boolean",
                    "description": "Remove the public photo shown to non-contacts instead.",
                },
            },
            "required": ["business_connection_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "telegram.set_business_account_gift_settings",
        "provider": "telegram",
        "description": "Change a business account's gift privacy settings",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "business_connection_id": {
                    "type": "string",
                    "description": "Business connection ID, from a business_connection update.",
                },
                "show_gift_button": {
                    "type": "boolean",
                    "description": "Always show the gift button in the input field.",
                },
                "accepted_gift_types": {
                    "type": "object",
                    "description": "AcceptedGiftTypes object with the gift types to allow.",
                },
            },
            "required": [
                "business_connection_id",
                "show_gift_button",
                "accepted_gift_types",
            ],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "telegram.get_business_account_star_balance",
        "provider": "telegram",
        "description": "Get a business account's Telegram Star balance",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "business_connection_id": {
                    "type": "string",
                    "description": "Business connection ID, from a business_connection update.",
                }
            },
            "required": ["business_connection_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "telegram.transfer_business_account_stars",
        "provider": "telegram",
        "description": "Move Stars from a business account to the bot",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "business_connection_id": {
                    "type": "string",
                    "description": "Business connection ID, from a business_connection update.",
                },
                "star_count": {
                    "type": "integer",
                    "description": "Stars to move to the bot, 1 to 10000.",
                },
            },
            "required": ["business_connection_id", "star_count"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "telegram.get_business_account_gifts",
        "provider": "telegram",
        "description": "List gifts owned by a business account",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "business_connection_id": {
                    "type": "string",
                    "description": "Business connection ID, from a business_connection update.",
                },
                "exclude_unsaved": {
                    "type": "boolean",
                    "description": "Skip gifts not saved to the profile page.",
                },
                "exclude_saved": {
                    "type": "boolean",
                    "description": "Skip gifts saved to the profile page.",
                },
                "exclude_unlimited": {
                    "type": "boolean",
                    "description": "Skip gifts that can be bought an unlimited number of times.",
                },
                "exclude_limited_upgradable": {
                    "type": "boolean",
                    "description": "Skip limited gifts that can be upgraded to unique.",
                },
                "exclude_limited_non_upgradable": {
                    "type": "boolean",
                    "description": "Skip limited gifts that cannot be upgraded to unique.",
                },
                "exclude_unique": {
                    "type": "boolean",
                    "description": "Skip unique gifts.",
                },
                "exclude_from_blockchain": {
                    "type": "boolean",
                    "description": "Skip gifts assigned from the TON blockchain.",
                },
                "sort_by_price": {
                    "type": "boolean",
                    "description": "Sort by gift price instead of send date.",
                },
                "offset": {
                    "type": "string",
                    "description": "Pagination offset from the previous response's next_offset.",
                },
                "limit": {
                    "type": "integer",
                    "description": "Maximum number of gifts to return, 1 to 100.",
                },
            },
            "required": ["business_connection_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "telegram.convert_gift_to_stars",
        "provider": "telegram",
        "description": "Convert a business account gift to Stars",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "business_connection_id": {
                    "type": "string",
                    "description": "Business connection ID, from a business_connection update.",
                },
                "owned_gift_id": {
                    "type": "string",
                    "description": "Owned gift ID, from get_business_account_gifts.",
                },
            },
            "required": ["business_connection_id", "owned_gift_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "telegram.upgrade_gift",
        "provider": "telegram",
        "description": "Upgrade a business account gift to a unique gift",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "business_connection_id": {
                    "type": "string",
                    "description": "Business connection ID, from a business_connection update.",
                },
                "owned_gift_id": {
                    "type": "string",
                    "description": "Owned gift ID, from get_business_account_gifts.",
                },
                "keep_original_details": {
                    "type": "boolean",
                    "description": "Keep the original gift text, sender and receiver.",
                },
                "star_count": {
                    "type": "integer",
                    "description": "Stars the bot pays for the upgrade if it is not prepaid.",
                },
            },
            "required": ["business_connection_id", "owned_gift_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "telegram.transfer_gift",
        "provider": "telegram",
        "description": "Transfer a unique gift to another user",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "business_connection_id": {
                    "type": "string",
                    "description": "Business connection ID, from a business_connection update.",
                },
                "owned_gift_id": {
                    "type": "string",
                    "description": "Owned gift ID, from get_business_account_gifts.",
                },
                "new_owner_chat_id": {
                    "type": "integer",
                    "description": "Chat ID of the new owner; must have an active chat with the account.",
                },
                "star_count": {
                    "type": "integer",
                    "description": "Stars the bot pays for the transfer, if a fee applies.",
                },
            },
            "required": [
                "business_connection_id",
                "owned_gift_id",
                "new_owner_chat_id",
            ],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "telegram.repost_story",
        "provider": "telegram",
        "description": "Repost a story between business accounts",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "business_connection_id": {
                    "type": "string",
                    "description": "Business connection ID, from a business_connection update.",
                },
                "from_chat_id": {
                    "type": "integer",
                    "description": "Business account chat ID that posted the original story.",
                },
                "from_story_id": {
                    "type": "integer",
                    "description": "Story ID to repost, from a story the bot posted.",
                },
                "active_period": {
                    "type": "integer",
                    "enum": [21600, 43200, 86400, 172800],
                    "description": "Seconds the story stays live: 21600, 43200, 86400 or 172800.",
                },
                "post_to_chat_page": {
                    "type": "boolean",
                    "description": "Keep the story on the profile page after it expires.",
                },
                "protect_content": {
                    "type": "boolean",
                    "description": "Block forwarding and screenshots of the story.",
                },
            },
            "required": [
                "business_connection_id",
                "from_chat_id",
                "from_story_id",
                "active_period",
            ],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "telegram.delete_story",
        "provider": "telegram",
        "description": "Delete a story the bot posted",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "business_connection_id": {
                    "type": "string",
                    "description": "Business connection ID, from a business_connection update.",
                },
                "story_id": {
                    "type": "integer",
                    "description": "Story ID, from the story the bot posted.",
                },
            },
            "required": ["business_connection_id", "story_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    # -- Payments, Stars and gifts ---------------------------------------------
    {
        "capability_id": "telegram.get_available_gifts",
        "provider": "telegram",
        "description": "List gifts the bot can send",
        "parameter_schema": {"type": "object"},
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "telegram.get_user_gifts",
        "provider": "telegram",
        "description": "List gifts owned by a user",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": {
                    "type": "integer",
                    "description": "Telegram user ID whose gifts to list.",
                },
                "exclude_unlimited": {
                    "type": "boolean",
                    "description": "Skip gifts that can be bought an unlimited number of times.",
                },
                "exclude_limited_upgradable": {
                    "type": "boolean",
                    "description": "Skip limited gifts that can be upgraded to unique.",
                },
                "exclude_limited_non_upgradable": {
                    "type": "boolean",
                    "description": "Skip limited gifts that cannot be upgraded to unique.",
                },
                "exclude_from_blockchain": {
                    "type": "boolean",
                    "description": "Skip gifts assigned from the TON blockchain.",
                },
                "exclude_unique": {
                    "type": "boolean",
                    "description": "Skip unique gifts.",
                },
                "sort_by_price": {
                    "type": "boolean",
                    "description": "Sort by gift price instead of send date.",
                },
                "offset": {
                    "type": "string",
                    "description": "Pagination offset from the previous response's next_offset.",
                },
                "limit": {
                    "type": "integer",
                    "description": "Maximum number of gifts to return, 1 to 100.",
                },
            },
            "required": ["user_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "telegram.get_chat_gifts",
        "provider": "telegram",
        "description": "List gifts owned by a chat",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "chat_id": {
                    "type": ["string", "integer"],
                    "description": "Chat ID or @username, from get_chat or an incoming update.",
                },
                "exclude_unsaved": {
                    "type": "boolean",
                    "description": "Skip gifts not saved to the profile page.",
                },
                "exclude_saved": {
                    "type": "boolean",
                    "description": "Skip gifts saved to the profile page.",
                },
                "exclude_unlimited": {
                    "type": "boolean",
                    "description": "Skip gifts that can be bought an unlimited number of times.",
                },
                "exclude_limited_upgradable": {
                    "type": "boolean",
                    "description": "Skip limited gifts that can be upgraded to unique.",
                },
                "exclude_limited_non_upgradable": {
                    "type": "boolean",
                    "description": "Skip limited gifts that cannot be upgraded to unique.",
                },
                "exclude_from_blockchain": {
                    "type": "boolean",
                    "description": "Skip gifts assigned from the TON blockchain.",
                },
                "exclude_unique": {
                    "type": "boolean",
                    "description": "Skip unique gifts.",
                },
                "sort_by_price": {
                    "type": "boolean",
                    "description": "Sort by gift price instead of send date.",
                },
                "offset": {
                    "type": "string",
                    "description": "Pagination offset from the previous response's next_offset.",
                },
                "limit": {
                    "type": "integer",
                    "description": "Maximum number of gifts to return, 1 to 100.",
                },
            },
            "required": ["chat_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "telegram.send_gift",
        "provider": "telegram",
        "description": "Send a gift paid from the bot's Stars",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": {
                    "type": "integer",
                    "description": "User ID to receive the gift; required unless chat_id is set.",
                },
                "chat_id": {
                    "type": ["string", "integer"],
                    "description": "Channel ID or @username to receive the gift; required unless user_id is set.",
                },
                "gift_id": {
                    "type": "string",
                    "x-enum-from": "telegram.get_available_gifts",
                    "x-enum-value-path": "$.gifts.gifts[*].id",
                    "x-enum-label-path": "$.gifts.gifts[*].sticker.emoji",
                    "description": "Gift ID, from get_available_gifts.",
                },
                "pay_for_upgrade": {
                    "type": "boolean",
                    "description": "Prepay the upgrade from the bot's balance so it is free for the receiver.",
                },
                "text": {
                    "type": "string",
                    "description": "Text shown with the gift, up to 128 characters.",
                },
                "text_parse_mode": {
                    "type": "string",
                    "enum": ["MarkdownV2", "HTML", "Markdown"],
                    "description": "Formatting mode for the text: MarkdownV2, HTML or Markdown.",
                },
                "text_entities": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "MessageEntity list for the text, used instead of text_parse_mode.",
                },
            },
            "required": ["gift_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "telegram.gift_premium_subscription",
        "provider": "telegram",
        "description": "Gift Telegram Premium paid from the bot's Stars",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": {
                    "type": "integer",
                    "description": "Telegram user ID, from an incoming update or get_chat_member.",
                },
                "month_count": {
                    "type": "integer",
                    "enum": [3, 6, 12],
                    "description": "Months of Premium: 3, 6 or 12.",
                },
                "star_count": {
                    "type": "integer",
                    "description": "Stars to pay: 1000 for 3 months, 1500 for 6, 2500 for 12.",
                },
                "text": {
                    "type": "string",
                    "description": "Text shown with the gift, up to 128 characters.",
                },
                "text_parse_mode": {
                    "type": "string",
                    "enum": ["MarkdownV2", "HTML", "Markdown"],
                    "description": "Formatting mode for the text: MarkdownV2, HTML or Markdown.",
                },
                "text_entities": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "MessageEntity list for the text, used instead of text_parse_mode.",
                },
            },
            "required": ["user_id", "month_count", "star_count"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "telegram.send_paid_media",
        "provider": "telegram",
        "description": "Send media that costs Stars to unlock",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "business_connection_id": {
                    "type": "string",
                    "description": "Business connection ID, from a business_connection update.",
                },
                "chat_id": {
                    "type": ["string", "integer"],
                    "description": "Chat ID or @username, from get_chat or an incoming update.",
                },
                "message_thread_id": {
                    "type": "integer",
                    "description": "Forum topic ID to post in, from create_forum_topic or a message.",
                },
                "direct_messages_topic_id": {
                    "type": "integer",
                    "description": "Direct messages topic ID; required when posting to a channel's direct messages chat.",
                },
                "star_count": {
                    "type": "integer",
                    "description": "Stars a user pays to unlock the media, 1 to 25000.",
                },
                "media": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "Up to 10 InputPaidMedia objects using file_id or URL.",
                },
                "payload": {
                    "type": "string",
                    "description": "Bot-defined payload, up to 128 bytes, not shown to users.",
                },
                "caption": {
                    "type": "string",
                    "description": "Media caption, up to 1024 characters.",
                },
                "parse_mode": {
                    "type": "string",
                    "enum": ["MarkdownV2", "HTML", "Markdown"],
                    "description": "Formatting mode for the text: MarkdownV2, HTML or Markdown.",
                },
                "caption_entities": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "MessageEntity list for the caption, used instead of parse_mode.",
                },
                "show_caption_above_media": {
                    "type": "boolean",
                    "description": "Show the caption above the media.",
                },
                "disable_notification": {
                    "type": "boolean",
                    "description": "Send silently, without a notification sound.",
                },
                "protect_content": {
                    "type": "boolean",
                    "description": "Block forwarding and saving of the sent message.",
                },
                "allow_paid_broadcast": {
                    "type": "boolean",
                    "description": "Allow up to 1000 messages per second for 0.1 Stars each, paid from the bot's balance.",
                },
                "suggested_post_parameters": {
                    "type": "object",
                    "description": "SuggestedPostParameters object; direct messages chats only.",
                },
                "reply_parameters": {
                    "type": "object",
                    "description": "ReplyParameters object naming the message to reply to.",
                },
                "reply_markup": {
                    "type": "object",
                    "description": "Inline keyboard or reply keyboard object.",
                },
            },
            "required": ["chat_id", "star_count", "media"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "telegram.send_invoice",
        "provider": "telegram",
        "description": "Post a payment invoice message to a chat",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "chat_id": {
                    "type": ["string", "integer"],
                    "description": "Chat ID or @username, from get_chat or an incoming update.",
                },
                "message_thread_id": {
                    "type": "integer",
                    "description": "Forum topic ID to post in, from create_forum_topic or a message.",
                },
                "direct_messages_topic_id": {
                    "type": "integer",
                    "description": "Direct messages topic ID; required when posting to a channel's direct messages chat.",
                },
                "title": {
                    "type": "string",
                    "description": "Product name, 1 to 32 characters.",
                },
                "description": {
                    "type": "string",
                    "description": "Product description, 1 to 255 characters.",
                },
                "payload": {
                    "type": "string",
                    "description": "Bot-defined payload, 1 to 128 bytes, not shown to users.",
                },
                "provider_token": {
                    "type": "string",
                    "description": "Payment provider token from @BotFather; empty for Telegram Stars.",
                },
                "currency": {
                    "type": "string",
                    "description": "Three-letter ISO 4217 currency code; XTR for Telegram Stars.",
                },
                "prices": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "LabeledPrice list with the price breakdown; exactly one item for Stars.",
                },
                "max_tip_amount": {
                    "type": "integer",
                    "description": "Maximum tip in the smallest currency unit; not for Stars.",
                },
                "suggested_tip_amounts": {
                    "type": "array",
                    "items": {"type": "integer"},
                    "description": "Up to 4 suggested tips in the smallest currency unit, ascending.",
                },
                "start_parameter": {
                    "type": "string",
                    "description": "Deep-link parameter; empty lets forwarded copies be paid directly.",
                },
                "provider_data": {
                    "type": "string",
                    "description": "JSON string of invoice data shared with the payment provider.",
                },
                "photo_url": {
                    "type": "string",
                    "description": "URL of the product photo.",
                },
                "photo_size": {
                    "type": "integer",
                    "description": "Product photo size in bytes.",
                },
                "photo_width": {
                    "type": "integer",
                    "description": "Product photo width in pixels.",
                },
                "photo_height": {
                    "type": "integer",
                    "description": "Product photo height in pixels.",
                },
                "need_name": {
                    "type": "boolean",
                    "description": "Ask for the user's full name; ignored for Stars.",
                },
                "need_phone_number": {
                    "type": "boolean",
                    "description": "Ask for the user's phone number; ignored for Stars.",
                },
                "need_email": {
                    "type": "boolean",
                    "description": "Ask for the user's email address; ignored for Stars.",
                },
                "need_shipping_address": {
                    "type": "boolean",
                    "description": "Ask for the user's shipping address; ignored for Stars.",
                },
                "send_phone_number_to_provider": {
                    "type": "boolean",
                    "description": "Share the user's phone number with the provider; ignored for Stars.",
                },
                "send_email_to_provider": {
                    "type": "boolean",
                    "description": "Share the user's email with the provider; ignored for Stars.",
                },
                "is_flexible": {
                    "type": "boolean",
                    "description": "Final price depends on shipping method; ignored for Stars.",
                },
                "disable_notification": {
                    "type": "boolean",
                    "description": "Send silently, without a notification sound.",
                },
                "protect_content": {
                    "type": "boolean",
                    "description": "Block forwarding and saving of the sent message.",
                },
                "allow_paid_broadcast": {
                    "type": "boolean",
                    "description": "Allow up to 1000 messages per second for 0.1 Stars each, paid from the bot's balance.",
                },
                "message_effect_id": {
                    "type": "string",
                    "description": "Message effect ID to show; private chats only.",
                },
                "suggested_post_parameters": {
                    "type": "object",
                    "description": "SuggestedPostParameters object; direct messages chats only.",
                },
                "reply_parameters": {
                    "type": "object",
                    "description": "ReplyParameters object naming the message to reply to.",
                },
                "reply_markup": {
                    "type": "object",
                    "description": "Inline keyboard whose first button must be a Pay button.",
                },
            },
            "required": [
                "chat_id",
                "title",
                "description",
                "payload",
                "currency",
                "prices",
            ],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "telegram.create_invoice_link",
        "provider": "telegram",
        "description": "Create a payment link for an invoice",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "business_connection_id": {
                    "type": "string",
                    "description": "Business connection ID for a link created for a business account.",
                },
                "title": {
                    "type": "string",
                    "description": "Product name, 1 to 32 characters.",
                },
                "description": {
                    "type": "string",
                    "description": "Product description, 1 to 255 characters.",
                },
                "payload": {
                    "type": "string",
                    "description": "Bot-defined payload, 1 to 128 bytes, not shown to users.",
                },
                "provider_token": {
                    "type": "string",
                    "description": "Payment provider token from @BotFather; empty for Telegram Stars.",
                },
                "currency": {
                    "type": "string",
                    "description": "Three-letter ISO 4217 currency code; XTR for Telegram Stars.",
                },
                "prices": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "LabeledPrice list with the price breakdown; exactly one item for Stars.",
                },
                "subscription_period": {
                    "type": "integer",
                    "enum": [2592000],
                    "description": "Subscription length in seconds; must be 2592000 (30 days).",
                },
                "max_tip_amount": {
                    "type": "integer",
                    "description": "Maximum tip in the smallest currency unit; not for Stars.",
                },
                "suggested_tip_amounts": {
                    "type": "array",
                    "items": {"type": "integer"},
                    "description": "Up to 4 suggested tips in the smallest currency unit, ascending.",
                },
                "provider_data": {
                    "type": "string",
                    "description": "JSON string of invoice data shared with the payment provider.",
                },
                "photo_url": {
                    "type": "string",
                    "description": "URL of the product photo.",
                },
                "photo_size": {
                    "type": "integer",
                    "description": "Product photo size in bytes.",
                },
                "photo_width": {
                    "type": "integer",
                    "description": "Product photo width in pixels.",
                },
                "photo_height": {
                    "type": "integer",
                    "description": "Product photo height in pixels.",
                },
                "need_name": {
                    "type": "boolean",
                    "description": "Ask for the user's full name; ignored for Stars.",
                },
                "need_phone_number": {
                    "type": "boolean",
                    "description": "Ask for the user's phone number; ignored for Stars.",
                },
                "need_email": {
                    "type": "boolean",
                    "description": "Ask for the user's email address; ignored for Stars.",
                },
                "need_shipping_address": {
                    "type": "boolean",
                    "description": "Ask for the user's shipping address; ignored for Stars.",
                },
                "send_phone_number_to_provider": {
                    "type": "boolean",
                    "description": "Share the user's phone number with the provider; ignored for Stars.",
                },
                "send_email_to_provider": {
                    "type": "boolean",
                    "description": "Share the user's email with the provider; ignored for Stars.",
                },
                "is_flexible": {
                    "type": "boolean",
                    "description": "Final price depends on shipping method; ignored for Stars.",
                },
            },
            "required": ["title", "description", "payload", "currency", "prices"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "telegram.answer_shipping_query",
        "provider": "telegram",
        "description": "Answer a shipping query with options or an error",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "shipping_query_id": {
                    "type": "string",
                    "description": "Shipping query ID, from the shipping_query update.",
                },
                "ok": {
                    "type": "boolean",
                    "description": "True if delivery is possible and shipping_options are given.",
                },
                "shipping_options": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "ShippingOption list; required when ok is true.",
                },
                "error_message": {
                    "type": "string",
                    "description": "Reason shown to the user; required when ok is false.",
                },
            },
            "required": ["shipping_query_id", "ok"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "telegram.answer_pre_checkout_query",
        "provider": "telegram",
        "description": "Confirm or reject a pre-checkout query",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "pre_checkout_query_id": {
                    "type": "string",
                    "description": "Pre-checkout query ID, from the pre_checkout_query update.",
                },
                "ok": {
                    "type": "boolean",
                    "description": "True to accept the order and charge the user, false to reject it.",
                },
                "error_message": {
                    "type": "string",
                    "description": "Reason shown to the user; required when ok is false.",
                },
            },
            "required": ["pre_checkout_query_id", "ok"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "telegram.get_my_star_balance",
        "provider": "telegram",
        "description": "Get the bot's Telegram Star balance",
        "parameter_schema": {"type": "object"},
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "telegram.get_star_transactions",
        "provider": "telegram",
        "description": "List the bot's Telegram Star transactions",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "offset": {
                    "type": "integer",
                    "description": "Number of transactions to skip.",
                },
                "limit": {
                    "type": "integer",
                    "description": "Maximum number of entries to return, 1 to 100.",
                },
            },
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "telegram.refund_star_payment",
        "provider": "telegram",
        "description": "Refund a Telegram Stars payment",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": {
                    "type": "integer",
                    "description": "User ID that made the payment, from the successful_payment update.",
                },
                "telegram_payment_charge_id": {
                    "type": "string",
                    "description": "Telegram payment charge ID, from the successful_payment message.",
                },
            },
            "required": ["user_id", "telegram_payment_charge_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "telegram.edit_user_star_subscription",
        "provider": "telegram",
        "description": "Cancel or re-enable a user's Star subscription",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": {
                    "type": "integer",
                    "description": "User ID with the subscription, from the successful_payment update.",
                },
                "telegram_payment_charge_id": {
                    "type": "string",
                    "description": "Telegram payment charge ID, from the successful_payment message.",
                },
                "is_canceled": {
                    "type": "boolean",
                    "description": "True to cancel renewal, false to re-enable it.",
                },
            },
            "required": ["user_id", "telegram_payment_charge_id", "is_canceled"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    # -- Stickers --------------------------------------------------------------
    {
        "capability_id": "telegram.get_sticker_set",
        "provider": "telegram",
        "description": "Get a sticker set by name",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "Sticker set name, from a sticker's set_name.",
                }
            },
            "required": ["name"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "telegram.get_custom_emoji_stickers",
        "provider": "telegram",
        "description": "Get custom emoji stickers by ID",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "custom_emoji_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Custom emoji IDs, from message entities or stickers.",
                }
            },
            "required": ["custom_emoji_ids"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "telegram.create_new_sticker_set",
        "provider": "telegram",
        "description": "Create a sticker set owned by a user",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": {
                    "type": "integer",
                    "description": "User ID that will own the set.",
                },
                "name": {
                    "type": "string",
                    "description": "Short set name ending in _by_<bot_username>, 1 to 64 characters.",
                },
                "title": {
                    "type": "string",
                    "description": "Sticker set title, 1 to 64 characters.",
                },
                "stickers": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "1 to 50 InputSticker objects using file_id or URL.",
                },
                "sticker_type": {
                    "type": "string",
                    "enum": ["regular", "mask", "custom_emoji"],
                    "description": "Set type: regular, mask or custom_emoji.",
                },
                "needs_repainting": {
                    "type": "boolean",
                    "description": "Repaint custom emoji to the text color in messages.",
                },
            },
            "required": ["user_id", "name", "title", "stickers"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "telegram.add_sticker_to_set",
        "provider": "telegram",
        "description": "Add a sticker to a set the bot created",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": {
                    "type": "integer",
                    "description": "User ID that owns the set.",
                },
                "name": {
                    "type": "string",
                    "description": "Sticker set name, from get_sticker_set.",
                },
                "sticker": {
                    "type": "object",
                    "description": "InputSticker object using file_id or URL.",
                },
            },
            "required": ["user_id", "name", "sticker"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "telegram.set_sticker_position_in_set",
        "provider": "telegram",
        "description": "Move a sticker within its set",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "sticker": {
                    "type": "string",
                    "description": "Sticker file_id, from get_sticker_set.",
                },
                "position": {
                    "type": "integer",
                    "description": "New zero-based position in the set.",
                },
            },
            "required": ["sticker", "position"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "telegram.delete_sticker_from_set",
        "provider": "telegram",
        "description": "Delete a sticker from a set the bot created",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "sticker": {
                    "type": "string",
                    "description": "Sticker file_id, from get_sticker_set.",
                }
            },
            "required": ["sticker"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "telegram.replace_sticker_in_set",
        "provider": "telegram",
        "description": "Replace a sticker in a set the bot created",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": {
                    "type": "integer",
                    "description": "User ID that owns the set.",
                },
                "name": {
                    "type": "string",
                    "description": "Sticker set name, from get_sticker_set.",
                },
                "old_sticker": {
                    "type": "string",
                    "description": "file_id of the sticker to replace, from get_sticker_set.",
                },
                "sticker": {
                    "type": "object",
                    "description": "InputSticker object using file_id or URL.",
                },
            },
            "required": ["user_id", "name", "old_sticker", "sticker"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "telegram.set_sticker_emoji_list",
        "provider": "telegram",
        "description": "Change a sticker's emoji list",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "sticker": {
                    "type": "string",
                    "description": "Sticker file_id, from get_sticker_set.",
                },
                "emoji_list": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "1 to 20 emoji for the sticker.",
                },
            },
            "required": ["sticker", "emoji_list"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "telegram.set_sticker_keywords",
        "provider": "telegram",
        "description": "Change a sticker's search keywords",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "sticker": {
                    "type": "string",
                    "description": "Sticker file_id, from get_sticker_set.",
                },
                "keywords": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Up to 20 search keywords, 64 characters total.",
                },
            },
            "required": ["sticker"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "telegram.set_sticker_mask_position",
        "provider": "telegram",
        "description": "Change a mask sticker's position",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "sticker": {
                    "type": "string",
                    "description": "Sticker file_id, from get_sticker_set.",
                },
                "mask_position": {
                    "type": "object",
                    "description": "MaskPosition object; omit to remove it.",
                },
            },
            "required": ["sticker"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "telegram.set_sticker_set_title",
        "provider": "telegram",
        "description": "Rename a sticker set",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "Sticker set name, from get_sticker_set.",
                },
                "title": {
                    "type": "string",
                    "description": "New title, 1 to 64 characters.",
                },
            },
            "required": ["name", "title"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "telegram.set_sticker_set_thumbnail",
        "provider": "telegram",
        "description": "Set a sticker set's thumbnail (URL or file_id)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "Sticker set name, from get_sticker_set.",
                },
                "user_id": {
                    "type": "integer",
                    "description": "User ID that owns the set.",
                },
                "thumbnail": {
                    "type": "string",
                    "description": "Thumbnail file_id or HTTP URL; omit to use the first sticker.",
                },
                "format": {
                    "type": "string",
                    "enum": ["static", "animated", "video"],
                    "description": "Thumbnail format: static, animated or video.",
                },
            },
            "required": ["name", "user_id", "format"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "telegram.set_custom_emoji_sticker_set_thumbnail",
        "provider": "telegram",
        "description": "Set a custom emoji sticker set's thumbnail",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "Sticker set name, from get_sticker_set.",
                },
                "custom_emoji_id": {
                    "type": "string",
                    "description": "Custom emoji ID from the set; omit to use the first sticker.",
                },
            },
            "required": ["name"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "telegram.delete_sticker_set",
        "provider": "telegram",
        "description": "Delete a sticker set the bot created",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "Sticker set name, from get_sticker_set.",
                }
            },
            "required": ["name"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
]
