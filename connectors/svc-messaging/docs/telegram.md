# Telegram Connector Spec

**Provider ID:** `telegram`
**Category:** `CategoryCommunication`
**Auth flow:** `FlowAPIKey`
**Status:** Spec draft — 2026-05-29

## Summary
Send Telegram messages and photos, edit/delete messages, manage the bot's webhook, and pull updates via long-poll. Bot-token authentication; capabilities act as the bot persona in chats it has been added to.

## Provider config

```go
"telegram": {
    ID:          "telegram",
    DisplayName: "Telegram",
    Description: "Send and receive Telegram messages via a bot",
    Category:    CategoryCommunication,
    AuthFlow:    FlowAPIKey,
    APIKeyFields: []FieldSpec{
        {Name: "access_token", HelpText: "Create a bot by messaging @BotFather in Telegram; it replies with the token.", DocURL: "https://core.telegram.org/bots#botfather"},
    },
},
```

## Auth setup (operator notes)

No platform setup. The user must:

1. Open Telegram, message `@BotFather`, run `/newbot`, and follow the prompts.
2. Paste the bot token (`123456:ABC-DEF...`) into the Connect modal as `access_token`.
3. Add the bot to any chat it should be able to send into (Telegram bots cannot DM users who haven't messaged them first).

## Capabilities

Telegram Bot API — `https://api.telegram.org/bot{token}/{method}`. Every response is wrapped `{ok, result, description}`; the adapter surfaces `result` and raises on `ok: false`. No OAuth scopes — connector-local groupings below in **Scope options**.

| Name | Description | Scopes | Params | Destructive |
|---|---|---|---|---|
| `telegram.get_me` | Identify the bot | `telegram_read` | — | no |
| `telegram.get_chat` | Get chat metadata | `telegram_read` | chat_id* | no |
| `telegram.get_chat_member` | Get a member's status in a chat | `telegram_read` | chat_id*, user_id* | no |
| `telegram.get_chat_member_count` | Member count for a chat | `telegram_read` | chat_id* | no |
| `telegram.get_chat_administrators` | List chat admins | `telegram_read` | chat_id*, return_bots | no |
| `telegram.get_user_profile_photos` | List a user's profile photos | `telegram_read` | user_id*, offset, limit | no |
| `telegram.get_updates` | Long-poll updates | `telegram_read` | offset, limit, timeout, allowed_updates | no |
| `telegram.get_file` | Resolve a `file_id` to a download path | `telegram_read` | file_id* | no |
| `telegram.get_my_commands` | List the bot's currently registered commands | `telegram_read` | scope, language_code | no |
| `telegram.send_message` | Send a text message | `telegram_send` | business_connection_id, chat_id*, message_thread_id, direct_messages_topic_id, ephemeral_message_parameters, text*, parse_mode, disable_web_page_preview, entities, link_preview_options, disable_notification, protect_content, reply_to_message_id, allow_paid_broadcast, message_effect_id, suggested_post_parameters, reply_parameters, reply_markup | yes |
| `telegram.send_photo` | Send a photo (URL or file_id) | `telegram_send` | business_connection_id, chat_id*, message_thread_id, direct_messages_topic_id, ephemeral_message_parameters, photo*, caption, parse_mode, caption_entities, show_caption_above_media, has_spoiler, disable_notification, protect_content, allow_paid_broadcast, message_effect_id, suggested_post_parameters, reply_parameters, reply_markup | yes |
| `telegram.send_document` | Send a generic file | `telegram_send` | business_connection_id, chat_id*, message_thread_id, direct_messages_topic_id, ephemeral_message_parameters, document*, thumbnail, caption, parse_mode, caption_entities, disable_content_type_detection, disable_notification, protect_content, allow_paid_broadcast, message_effect_id, suggested_post_parameters, reply_parameters, reply_markup | yes |
| `telegram.send_audio` | Send an audio file | `telegram_send` | business_connection_id, chat_id*, message_thread_id, direct_messages_topic_id, ephemeral_message_parameters, audio*, caption, parse_mode, caption_entities, duration, performer, title, thumbnail, disable_notification, protect_content, allow_paid_broadcast, message_effect_id, suggested_post_parameters, reply_parameters, reply_markup | yes |
| `telegram.send_video` | Send a video | `telegram_send` | business_connection_id, chat_id*, message_thread_id, direct_messages_topic_id, ephemeral_message_parameters, video*, duration, width, height, thumbnail, cover, start_timestamp, caption, parse_mode, caption_entities, show_caption_above_media, has_spoiler, supports_streaming, disable_notification, protect_content, allow_paid_broadcast, message_effect_id, suggested_post_parameters, reply_parameters, reply_markup | yes |
| `telegram.send_voice` | Send a voice note | `telegram_send` | business_connection_id, chat_id*, message_thread_id, direct_messages_topic_id, ephemeral_message_parameters, voice*, caption, parse_mode, caption_entities, duration, disable_notification, protect_content, allow_paid_broadcast, message_effect_id, suggested_post_parameters, reply_parameters, reply_markup | yes |
| `telegram.send_animation` | Send a GIF/animation | `telegram_send` | business_connection_id, chat_id*, message_thread_id, direct_messages_topic_id, ephemeral_message_parameters, animation*, duration, width, height, thumbnail, caption, parse_mode, caption_entities, show_caption_above_media, has_spoiler, disable_notification, protect_content, allow_paid_broadcast, message_effect_id, suggested_post_parameters, reply_parameters, reply_markup | yes |
| `telegram.send_media_group` | Send a 2–10 item album | `telegram_send` | business_connection_id, chat_id*, message_thread_id, direct_messages_topic_id, media*, disable_notification, protect_content, allow_paid_broadcast, message_effect_id, reply_parameters | yes |
| `telegram.send_location` | Send a geographic point | `telegram_send` | business_connection_id, chat_id*, message_thread_id, direct_messages_topic_id, ephemeral_message_parameters, latitude*, longitude*, horizontal_accuracy, live_period, heading, proximity_alert_radius, disable_notification, protect_content, allow_paid_broadcast, message_effect_id, suggested_post_parameters, reply_parameters, reply_markup | yes |
| `telegram.send_contact` | Send a phone contact | `telegram_send` | business_connection_id, chat_id*, message_thread_id, direct_messages_topic_id, ephemeral_message_parameters, phone_number*, first_name*, last_name, vcard, disable_notification, protect_content, allow_paid_broadcast, message_effect_id, suggested_post_parameters, reply_parameters, reply_markup | yes |
| `telegram.send_poll` | Send a poll | `telegram_send` | business_connection_id, chat_id*, message_thread_id, question*, question_parse_mode, question_entities, options*, is_anonymous, type, correct_option_id, allows_multiple_answers, allows_revoting, shuffle_options, allow_adding_options, hide_results_until_closes, members_only, country_codes, correct_option_ids, explanation, explanation_parse_mode, explanation_entities, explanation_media, open_period, close_date, is_closed, description, description_parse_mode, description_entities, media, disable_notification, protect_content, allow_paid_broadcast, message_effect_id, reply_parameters, reply_markup | yes |
| `telegram.send_dice` | Send a dice/emoji animation | `telegram_send` | business_connection_id, chat_id*, message_thread_id, direct_messages_topic_id, emoji, disable_notification, protect_content, allow_paid_broadcast, message_effect_id, suggested_post_parameters, reply_parameters, reply_markup | yes |
| `telegram.send_chat_action` | Show typing/recording indicator | `telegram_send` | business_connection_id, chat_id*, message_thread_id, action* | no |
| `telegram.forward_message` | Forward a message between chats | `telegram_send` | chat_id*, message_thread_id, direct_messages_topic_id, from_chat_id*, video_start_timestamp, disable_notification, protect_content, message_effect_id, suggested_post_parameters, message_id* | yes |
| `telegram.copy_message` | Copy a message (no "forwarded" tag) | `telegram_send` | chat_id*, message_thread_id, direct_messages_topic_id, from_chat_id*, message_id*, video_start_timestamp, caption, parse_mode, caption_entities, show_caption_above_media, disable_notification, protect_content, allow_paid_broadcast, message_effect_id, suggested_post_parameters, reply_parameters, reply_markup | yes |
| `telegram.edit_message_text` | Edit a message's text | `telegram_send` | business_connection_id, chat_id, message_id, inline_message_id, text, parse_mode, entities, disable_web_page_preview, link_preview_options, rich_message, reply_markup | yes |
| `telegram.edit_message_caption` | Edit a media message's caption | `telegram_send` | business_connection_id, chat_id, message_id, inline_message_id, caption, parse_mode, caption_entities, show_caption_above_media, reply_markup | yes |
| `telegram.edit_message_reply_markup` | Update inline keyboard on a message | `telegram_send` | business_connection_id, chat_id, message_id, inline_message_id, reply_markup | yes |
| `telegram.delete_message` | Delete a message | `telegram_send` | chat_id*, message_id* | yes |
| `telegram.pin_chat_message` | Pin a message in a chat | `telegram_send` | business_connection_id, chat_id*, message_id*, disable_notification | yes |
| `telegram.unpin_chat_message` | Unpin a message | `telegram_send` | business_connection_id, chat_id*, message_id | yes |
| `telegram.answer_callback_query` | Acknowledge an inline-keyboard button press | `telegram_send` | callback_query_id*, text, show_alert, url, cache_time | no |
| `telegram.answer_inline_query` | Reply to an inline-mode query | `telegram_send` | inline_query_id*, results*, cache_time, is_personal, next_offset, button | no |
| `telegram.create_forum_topic` | Create a topic in a forum/supergroup | `telegram_send` | chat_id*, name*, icon_color, icon_custom_emoji_id | yes |
| `telegram.edit_forum_topic` | Edit a forum topic | `telegram_send` | chat_id*, message_thread_id*, name, icon_custom_emoji_id | yes |
| `telegram.close_forum_topic` | Close a forum topic | `telegram_send` | chat_id*, message_thread_id* | yes |
| `telegram.leave_chat` | Have the bot leave a chat | `telegram_send` | chat_id* | yes |
| `telegram.set_my_commands` | Replace the bot's command menu | `telegram_admin` | commands*, scope, language_code | yes |
| `telegram.set_webhook` | Register a webhook | `telegram_admin` | url*, ip_address, max_connections, allowed_updates, drop_pending_updates, secret_token | yes |
| `telegram.delete_webhook` | Remove the active webhook | `telegram_admin` | drop_pending_updates | yes |
| `telegram.get_webhook_info` | Inspect current webhook config | `telegram_admin` | — | no |
| `telegram.ban_chat_member` | Ban a user from a group/supergroup | `telegram_admin` | chat_id*, user_id*, until_date, revoke_messages | yes |
| `telegram.unban_chat_member` | Unban a user from a supergroup or channel | `telegram_admin` | chat_id*, user_id*, only_if_banned | yes |
| `telegram.restrict_chat_member` | Restrict a member's permissions | `telegram_admin` | chat_id*, user_id*, permissions*, use_independent_chat_permissions, until_date | yes |
| `telegram.promote_chat_member` | Promote/demote a member as admin | `telegram_admin` | chat_id*, user_id*, is_anonymous, can_manage_chat, can_delete_messages, can_manage_video_chats, can_restrict_members, can_promote_members, can_change_info, can_invite_users, can_post_stories, can_edit_stories, can_delete_stories, can_post_messages, can_edit_messages, can_pin_messages, can_manage_topics, can_manage_direct_messages, can_manage_tags, can_send_welcome_messages | yes |
| `telegram.set_chat_permissions` | Set default permissions for all chat members | `telegram_admin` | chat_id*, permissions*, use_independent_chat_permissions | yes |
| `telegram.stop_poll` | Stop a running poll | `telegram_send` | business_connection_id, chat_id*, message_id*, reply_markup | yes |
| `telegram.forward_messages` | Forward several messages between chats | `telegram_send` | chat_id*, message_thread_id, direct_messages_topic_id, from_chat_id*, message_ids*, disable_notification, protect_content | yes |
| `telegram.copy_messages` | Copy several messages without a forwarded tag | `telegram_send` | chat_id*, message_thread_id, direct_messages_topic_id, from_chat_id*, message_ids*, disable_notification, protect_content, remove_caption | yes |
| `telegram.send_live_photo` | Send a live photo (file_id) | `telegram_send` | business_connection_id, chat_id*, message_thread_id, direct_messages_topic_id, ephemeral_message_parameters, live_photo*, photo*, caption, parse_mode, caption_entities, show_caption_above_media, has_spoiler, disable_notification, protect_content, allow_paid_broadcast, message_effect_id, suggested_post_parameters, reply_parameters, reply_markup | yes |
| `telegram.send_video_note` | Send a round video note (file_id) | `telegram_send` | business_connection_id, chat_id*, message_thread_id, direct_messages_topic_id, ephemeral_message_parameters, video_note*, duration, length, thumbnail, disable_notification, protect_content, allow_paid_broadcast, message_effect_id, suggested_post_parameters, reply_parameters, reply_markup | yes |
| `telegram.send_venue` | Send a venue with address | `telegram_send` | business_connection_id, chat_id*, message_thread_id, direct_messages_topic_id, ephemeral_message_parameters, latitude*, longitude*, title*, address*, foursquare_id, foursquare_type, google_place_id, google_place_type, disable_notification, protect_content, allow_paid_broadcast, message_effect_id, suggested_post_parameters, reply_parameters, reply_markup | yes |
| `telegram.send_sticker` | Send a sticker (URL or file_id) | `telegram_send` | business_connection_id, chat_id*, message_thread_id, direct_messages_topic_id, ephemeral_message_parameters, sticker*, emoji, disable_notification, protect_content, allow_paid_broadcast, message_effect_id, suggested_post_parameters, reply_parameters, reply_markup | yes |
| `telegram.send_rich_message` | Send a rich message built from blocks | `telegram_send` | business_connection_id, chat_id*, message_thread_id, direct_messages_topic_id, ephemeral_message_parameters, rich_message*, disable_notification, protect_content, allow_paid_broadcast, message_effect_id, suggested_post_parameters, reply_parameters, reply_markup | yes |
| `telegram.send_message_draft` | Stream a partial message draft to a private chat | `telegram_send` | chat_id*, message_thread_id, draft_id*, text, parse_mode, entities, can_stop, keep_on_stop | yes |
| `telegram.send_rich_message_draft` | Stream a partial rich message draft to a private chat | `telegram_send` | chat_id*, message_thread_id, draft_id*, rich_message*, can_stop, keep_on_stop | yes |
| `telegram.set_message_reaction` | Set the bot's reaction on a message | `telegram_send` | chat_id*, message_id*, reaction, is_big | yes |
| `telegram.delete_messages` | Delete up to 100 messages in a chat | `telegram_send` | chat_id*, message_ids* | yes |
| `telegram.unpin_all_chat_messages` | Unpin every pinned message in a chat | `telegram_send` | chat_id* | yes |
| `telegram.edit_message_media` | Replace the media of a message | `telegram_send` | business_connection_id, chat_id, message_id, inline_message_id, media*, reply_markup | yes |
| `telegram.edit_message_live_location` | Move a live location message | `telegram_send` | business_connection_id, chat_id, message_id, inline_message_id, latitude*, longitude*, live_period, horizontal_accuracy, heading, proximity_alert_radius, reply_markup | yes |
| `telegram.stop_message_live_location` | Stop updating a live location message | `telegram_send` | business_connection_id, chat_id, message_id, inline_message_id, reply_markup | yes |
| `telegram.edit_ephemeral_message_text` | Edit the text of an ephemeral message | `telegram_send` | chat_id*, receiver_user_id*, ephemeral_message_id*, text, parse_mode, entities, rich_message, link_preview_options, reply_markup | yes |
| `telegram.edit_ephemeral_message_media` | Edit the media of an ephemeral message | `telegram_send` | chat_id*, receiver_user_id*, ephemeral_message_id*, media*, reply_markup | yes |
| `telegram.edit_ephemeral_message_caption` | Edit the caption of an ephemeral message | `telegram_send` | chat_id*, receiver_user_id*, ephemeral_message_id*, caption, parse_mode, caption_entities, show_caption_above_media, reply_markup | yes |
| `telegram.edit_ephemeral_message_reply_markup` | Edit the inline keyboard of an ephemeral message | `telegram_send` | chat_id*, receiver_user_id*, ephemeral_message_id*, reply_markup | yes |
| `telegram.delete_ephemeral_message` | Remove an ephemeral message from the receiving user | `telegram_send` | chat_id*, receiver_user_id*, ephemeral_message_id* | yes |
| `telegram.approve_suggested_post` | Approve a suggested post in a channel's direct messages | `telegram_send` | chat_id*, message_id*, send_date | yes |
| `telegram.decline_suggested_post` | Decline a suggested post in a channel's direct messages | `telegram_send` | chat_id*, message_id*, comment | yes |
| `telegram.answer_guest_query` | Reply to a guest message | `telegram_send` | guest_query_id*, result* | yes |
| `telegram.answer_web_app_query` | Send the result of a Mini App interaction | `telegram_send` | web_app_query_id*, result* | yes |
| `telegram.save_prepared_inline_message` | Store a message a Mini App user can send | `telegram_send` | user_id*, result*, allow_user_chats, allow_bot_chats, allow_group_chats, allow_channel_chats | yes |
| `telegram.save_prepared_keyboard_button` | Store a keyboard button for a Mini App user | `telegram_send` | user_id*, button* | yes |
| `telegram.get_user_profile_audios` | List a user's profile audios | `telegram_read` | user_id*, offset, limit | no |
| `telegram.get_user_personal_chat_messages` | Get recent messages from a user's personal chat | `telegram_read` | user_id*, limit* | no |
| `telegram.get_user_chat_boosts` | List boosts a user added to a chat | `telegram_read` | chat_id*, user_id* | no |
| `telegram.send_game` | Send an HTML5 game registered with BotFather | `telegram_send` | business_connection_id, chat_id*, message_thread_id, game_short_name*, disable_notification, protect_content, allow_paid_broadcast, message_effect_id, reply_parameters, reply_markup | yes |
| `telegram.set_game_score` | Set a user's score in a game message | `telegram_send` | user_id*, score*, force, disable_edit_message, chat_id, message_id, inline_message_id | yes |
| `telegram.get_game_high_scores` | Get high scores for a game message | `telegram_read` | user_id*, chat_id, message_id, inline_message_id | no |
| `telegram.get_forum_topic_icon_stickers` | List stickers usable as forum topic icons | `telegram_read` | — | no |
| `telegram.reopen_forum_topic` | Reopen a closed forum topic | `telegram_send` | chat_id*, message_thread_id* | yes |
| `telegram.delete_forum_topic` | Delete a forum topic and all its messages | `telegram_send` | chat_id*, message_thread_id* | yes |
| `telegram.unpin_all_forum_topic_messages` | Unpin every message in a forum topic | `telegram_send` | chat_id*, message_thread_id* | yes |
| `telegram.edit_general_forum_topic` | Rename the General forum topic | `telegram_send` | chat_id*, name* | yes |
| `telegram.close_general_forum_topic` | Close the General forum topic | `telegram_send` | chat_id* | yes |
| `telegram.reopen_general_forum_topic` | Reopen the General forum topic | `telegram_send` | chat_id* | yes |
| `telegram.hide_general_forum_topic` | Hide the General topic in a forum supergroup and close it if open | `telegram_send` | chat_id* | yes |
| `telegram.unhide_general_forum_topic` | Show a hidden General topic in a forum supergroup again | `telegram_send` | chat_id* | yes |
| `telegram.unpin_all_general_forum_topic_messages` | Unpin every message in the General forum topic | `telegram_send` | chat_id* | yes |
| `telegram.set_chat_administrator_custom_title` | Set a custom title for an admin the bot promoted | `telegram_admin` | chat_id*, user_id*, custom_title* | yes |
| `telegram.set_chat_member_tag` | Set a tag for a regular group member | `telegram_admin` | chat_id*, user_id*, tag | yes |
| `telegram.ban_chat_sender_chat` | Ban a channel from posting in a chat | `telegram_admin` | chat_id*, sender_chat_id* | yes |
| `telegram.unban_chat_sender_chat` | Unban a channel from posting in a chat | `telegram_admin` | chat_id*, sender_chat_id* | yes |
| `telegram.export_chat_invite_link` | Generate a new primary invite link | `telegram_admin` | chat_id* | yes |
| `telegram.create_chat_invite_link` | Create an extra invite link for a chat | `telegram_admin` | chat_id*, name, expire_date, member_limit, creates_join_request | yes |
| `telegram.edit_chat_invite_link` | Edit an invite link the bot created | `telegram_admin` | chat_id*, invite_link*, name, expire_date, member_limit, creates_join_request | yes |
| `telegram.create_chat_subscription_invite_link` | Create a paid subscription invite link for a channel | `telegram_admin` | chat_id*, name, subscription_period*, subscription_price* | yes |
| `telegram.edit_chat_subscription_invite_link` | Rename a subscription invite link | `telegram_admin` | chat_id*, invite_link*, name | yes |
| `telegram.revoke_chat_invite_link` | Revoke an invite link the bot created | `telegram_admin` | chat_id*, invite_link* | yes |
| `telegram.approve_chat_join_request` | Let a pending user into the chat; needs the can_invite_users right | `telegram_admin` | chat_id*, user_id* | yes |
| `telegram.decline_chat_join_request` | Reject a pending request to join the chat; needs can_invite_users | `telegram_admin` | chat_id*, user_id* | yes |
| `telegram.answer_chat_join_request_query` | Approve, decline or queue a join request query | `telegram_admin` | chat_join_request_query_id*, result* | yes |
| `telegram.send_chat_join_request_web_app` | Show a Mini App before resolving a join request query | `telegram_admin` | chat_join_request_query_id*, web_app_url* | yes |
| `telegram.delete_chat_photo` | Delete a chat's photo | `telegram_admin` | chat_id* | yes |
| `telegram.set_chat_title` | Change a chat's title | `telegram_admin` | chat_id*, title* | yes |
| `telegram.set_chat_description` | Change a chat's description | `telegram_admin` | chat_id*, description | yes |
| `telegram.set_chat_sticker_set` | Set a supergroup's sticker set | `telegram_admin` | chat_id*, sticker_set_name* | yes |
| `telegram.delete_chat_sticker_set` | Remove a supergroup's sticker set | `telegram_admin` | chat_id* | yes |
| `telegram.delete_message_reaction` | Remove a user's or chat's reaction from a message | `telegram_admin` | chat_id*, message_id*, user_id, actor_chat_id | yes |
| `telegram.delete_all_message_reactions` | Remove recent reactions by a user or chat | `telegram_admin` | chat_id*, user_id, actor_chat_id | yes |
| `telegram.set_user_emoji_status` | Change a user's emoji status (with their consent) | `telegram_admin` | user_id*, emoji_status_custom_emoji_id, emoji_status_expiration_date | yes |
| `telegram.get_my_name` | Get the bot's display name for a user language | `telegram_read` | language_code | no |
| `telegram.get_my_description` | Get the bot's description | `telegram_read` | language_code | no |
| `telegram.get_my_short_description` | Get the bot's short description | `telegram_read` | language_code | no |
| `telegram.get_chat_menu_button` | Get the bot's menu button | `telegram_read` | chat_id | no |
| `telegram.get_my_default_administrator_rights` | Get the bot's default admin rights | `telegram_read` | for_channels | no |
| `telegram.get_managed_bot_access_settings` | Get access settings of a managed bot | `telegram_read` | user_id* | no |
| `telegram.delete_my_commands` | Delete the bot's command list for a scope | `telegram_admin` | scope, language_code | yes |
| `telegram.set_my_name` | Change the bot's name | `telegram_admin` | name, language_code | yes |
| `telegram.set_my_description` | Change the bot's description | `telegram_admin` | description, language_code | yes |
| `telegram.set_my_short_description` | Change the bot's short description | `telegram_admin` | short_description, language_code | yes |
| `telegram.remove_my_profile_photo` | Remove the bot's profile photo | `telegram_admin` | — | yes |
| `telegram.set_chat_menu_button` | Change the bot's menu button | `telegram_admin` | chat_id, menu_button | yes |
| `telegram.set_my_default_administrator_rights` | Change the admin rights the bot requests | `telegram_admin` | rights, for_channels | yes |
| `telegram.set_managed_bot_access_settings` | Change access settings of a managed bot | `telegram_admin` | user_id*, is_access_restricted*, added_user_ids | yes |
| `telegram.set_passport_data_errors` | Tell a user their Telegram Passport data has errors | `telegram_admin` | user_id*, errors* | yes |
| `telegram.get_business_connection` | Get a business account connection | `telegram_business` | business_connection_id* | no |
| `telegram.send_checklist` | Send a checklist for a business account | `telegram_business` | business_connection_id*, chat_id*, checklist*, disable_notification, protect_content, message_effect_id, reply_parameters, reply_markup | yes |
| `telegram.edit_message_checklist` | Edit a checklist sent for a business account | `telegram_business` | business_connection_id*, chat_id*, message_id*, checklist*, reply_markup | yes |
| `telegram.read_business_message` | Mark a business account message as read | `telegram_business` | business_connection_id*, chat_id*, message_id* | yes |
| `telegram.delete_business_messages` | Delete messages for a business account | `telegram_business` | business_connection_id*, message_ids* | yes |
| `telegram.set_business_account_name` | Change a business account's name | `telegram_business` | business_connection_id*, first_name*, last_name | yes |
| `telegram.set_business_account_username` | Change a business account's username | `telegram_business` | business_connection_id*, username | yes |
| `telegram.set_business_account_bio` | Change a business account's bio | `telegram_business` | business_connection_id*, bio | yes |
| `telegram.remove_business_account_profile_photo` | Remove a business account's profile photo | `telegram_business` | business_connection_id*, is_public | yes |
| `telegram.set_business_account_gift_settings` | Change a business account's gift privacy settings | `telegram_business` | business_connection_id*, show_gift_button*, accepted_gift_types* | yes |
| `telegram.get_business_account_star_balance` | Get a business account's Telegram Star balance | `telegram_business` | business_connection_id* | no |
| `telegram.transfer_business_account_stars` | Move Stars from a business account to the bot | `telegram_business` | business_connection_id*, star_count* | yes |
| `telegram.get_business_account_gifts` | List gifts owned by a business account | `telegram_business` | business_connection_id*, exclude_unsaved, exclude_saved, exclude_unlimited, exclude_limited_upgradable, exclude_limited_non_upgradable, exclude_unique, exclude_from_blockchain, sort_by_price, offset, limit | no |
| `telegram.convert_gift_to_stars` | Convert a business account gift to Stars | `telegram_business` | business_connection_id*, owned_gift_id* | yes |
| `telegram.upgrade_gift` | Upgrade a business account gift to a unique gift | `telegram_business` | business_connection_id*, owned_gift_id*, keep_original_details, star_count | yes |
| `telegram.transfer_gift` | Transfer a unique gift to another user | `telegram_business` | business_connection_id*, owned_gift_id*, new_owner_chat_id*, star_count | yes |
| `telegram.repost_story` | Repost a story between business accounts | `telegram_business` | business_connection_id*, from_chat_id*, from_story_id*, active_period*, post_to_chat_page, protect_content | yes |
| `telegram.delete_story` | Delete a story the bot posted | `telegram_business` | business_connection_id*, story_id* | yes |
| `telegram.get_available_gifts` | List gifts the bot can send | `telegram_read` | — | no |
| `telegram.get_user_gifts` | List gifts owned by a user | `telegram_read` | user_id*, exclude_unlimited, exclude_limited_upgradable, exclude_limited_non_upgradable, exclude_from_blockchain, exclude_unique, sort_by_price, offset, limit | no |
| `telegram.get_chat_gifts` | List gifts owned by a chat | `telegram_read` | chat_id*, exclude_unsaved, exclude_saved, exclude_unlimited, exclude_limited_upgradable, exclude_limited_non_upgradable, exclude_from_blockchain, exclude_unique, sort_by_price, offset, limit | no |
| `telegram.send_gift` | Send a gift paid from the bot's Stars | `telegram_payments` | user_id, chat_id, gift_id*, pay_for_upgrade, text, text_parse_mode, text_entities | yes |
| `telegram.gift_premium_subscription` | Gift Telegram Premium paid from the bot's Stars | `telegram_payments` | user_id*, month_count*, star_count*, text, text_parse_mode, text_entities | yes |
| `telegram.send_paid_media` | Send media that costs Stars to unlock | `telegram_payments` | business_connection_id, chat_id*, message_thread_id, direct_messages_topic_id, star_count*, media*, payload, caption, parse_mode, caption_entities, show_caption_above_media, disable_notification, protect_content, allow_paid_broadcast, suggested_post_parameters, reply_parameters, reply_markup | yes |
| `telegram.send_invoice` | Post a payment invoice message to a chat | `telegram_payments` | chat_id*, message_thread_id, direct_messages_topic_id, title*, description*, payload*, provider_token, currency*, prices*, max_tip_amount, suggested_tip_amounts, start_parameter, provider_data, photo_url, photo_size, photo_width, photo_height, need_name, need_phone_number, need_email, need_shipping_address, send_phone_number_to_provider, send_email_to_provider, is_flexible, disable_notification, protect_content, allow_paid_broadcast, message_effect_id, suggested_post_parameters, reply_parameters, reply_markup | yes |
| `telegram.create_invoice_link` | Create a payment link for an invoice | `telegram_payments` | business_connection_id, title*, description*, payload*, provider_token, currency*, prices*, subscription_period, max_tip_amount, suggested_tip_amounts, provider_data, photo_url, photo_size, photo_width, photo_height, need_name, need_phone_number, need_email, need_shipping_address, send_phone_number_to_provider, send_email_to_provider, is_flexible | yes |
| `telegram.answer_shipping_query` | Answer a shipping query with options or an error | `telegram_payments` | shipping_query_id*, ok*, shipping_options, error_message | yes |
| `telegram.answer_pre_checkout_query` | Confirm or reject a pre-checkout query | `telegram_payments` | pre_checkout_query_id*, ok*, error_message | yes |
| `telegram.get_my_star_balance` | Get the bot's Telegram Star balance | `telegram_payments` | — | no |
| `telegram.get_star_transactions` | List the bot's Telegram Star transactions | `telegram_payments` | offset, limit | no |
| `telegram.refund_star_payment` | Refund a Telegram Stars payment | `telegram_payments` | user_id*, telegram_payment_charge_id* | yes |
| `telegram.edit_user_star_subscription` | Cancel or re-enable a user's Star subscription | `telegram_payments` | user_id*, telegram_payment_charge_id*, is_canceled* | yes |
| `telegram.get_sticker_set` | Get a sticker set by name | `telegram_read` | name* | no |
| `telegram.get_custom_emoji_stickers` | Get custom emoji stickers by ID | `telegram_read` | custom_emoji_ids* | no |
| `telegram.create_new_sticker_set` | Create a sticker set owned by a user | `telegram_stickers` | user_id*, name*, title*, stickers*, sticker_type, needs_repainting | yes |
| `telegram.add_sticker_to_set` | Add a sticker to a set the bot created | `telegram_stickers` | user_id*, name*, sticker* | yes |
| `telegram.set_sticker_position_in_set` | Move a sticker within its set | `telegram_stickers` | sticker*, position* | yes |
| `telegram.delete_sticker_from_set` | Delete a sticker from a set the bot created | `telegram_stickers` | sticker* | yes |
| `telegram.replace_sticker_in_set` | Replace a sticker in a set the bot created | `telegram_stickers` | user_id*, name*, old_sticker*, sticker* | yes |
| `telegram.set_sticker_emoji_list` | Change a sticker's emoji list | `telegram_stickers` | sticker*, emoji_list* | yes |
| `telegram.set_sticker_keywords` | Change a sticker's search keywords | `telegram_stickers` | sticker*, keywords | yes |
| `telegram.set_sticker_mask_position` | Change a mask sticker's position | `telegram_stickers` | sticker*, mask_position | yes |
| `telegram.set_sticker_set_title` | Rename a sticker set | `telegram_stickers` | name*, title* | yes |
| `telegram.set_sticker_set_thumbnail` | Set a sticker set's thumbnail (URL or file_id) | `telegram_stickers` | name*, user_id*, thumbnail, format* | yes |
| `telegram.set_custom_emoji_sticker_set_thumbnail` | Set a custom emoji sticker set's thumbnail | `telegram_stickers` | name*, custom_emoji_id | yes |
| `telegram.delete_sticker_set` | Delete a sticker set the bot created | `telegram_stickers` | name* | yes |

\* required

## Scope options

Telegram bots use a single static token — no OAuth scopes. Connector-local scope groupings for the operator UI:

| Scope | Default | Covers |
|---|---|---|
| `telegram_read` | yes | `get_me`, `get_chat`, `get_chat_member`, `get_chat_member_count`, `get_chat_administrators`, `get_user_profile_photos`, `get_updates`, `get_file`, `get_my_commands`, `get_user_profile_audios`, `get_user_personal_chat_messages`, `get_user_chat_boosts`, `get_game_high_scores`, `get_forum_topic_icon_stickers`, `get_my_name`, `get_my_description`, `get_my_short_description`, `get_chat_menu_button`, `get_my_default_administrator_rights`, `get_managed_bot_access_settings`, `get_available_gifts`, `get_user_gifts`, `get_chat_gifts`, `get_sticker_set`, `get_custom_emoji_stickers` |
| `telegram_send` | no | `send_*`, `forward_message`, `copy_message`, `edit_message_*`, `delete_message`, `pin_chat_message`, `unpin_chat_message`, `answer_callback_query`, `answer_inline_query`, `*_forum_topic`, `leave_chat`, `forward_messages`, `copy_messages`, `send_live_photo`, `send_video_note`, `send_venue`, `send_sticker`, `send_rich_message`, `send_message_draft`, `send_rich_message_draft`, `set_message_reaction`, `delete_messages`, `unpin_all_chat_messages`, `edit_message_media`, `edit_message_live_location`, `stop_message_live_location`, `edit_ephemeral_message_text`, `edit_ephemeral_message_media`, `edit_ephemeral_message_caption`, `edit_ephemeral_message_reply_markup`, `delete_ephemeral_message`, `approve_suggested_post`, `decline_suggested_post`, `answer_guest_query`, `answer_web_app_query`, `save_prepared_inline_message`, `save_prepared_keyboard_button`, `send_game`, `set_game_score`, `reopen_forum_topic`, `delete_forum_topic`, `unpin_all_forum_topic_messages`, `edit_general_forum_topic`, `close_general_forum_topic`, `reopen_general_forum_topic`, `hide_general_forum_topic`, `unhide_general_forum_topic`, `unpin_all_general_forum_topic_messages` |
| `telegram_admin` | no | `set_my_commands`, `set_webhook`, `delete_webhook`, `get_webhook_info`, `unban_chat_member`, `set_chat_administrator_custom_title`, `set_chat_member_tag`, `ban_chat_sender_chat`, `unban_chat_sender_chat`, `set_chat_permissions`, `export_chat_invite_link`, `create_chat_invite_link`, `edit_chat_invite_link`, `create_chat_subscription_invite_link`, `edit_chat_subscription_invite_link`, `revoke_chat_invite_link`, `approve_chat_join_request`, `decline_chat_join_request`, `answer_chat_join_request_query`, `send_chat_join_request_web_app`, `delete_chat_photo`, `set_chat_title`, `set_chat_description`, `set_chat_sticker_set`, `delete_chat_sticker_set`, `delete_message_reaction`, `delete_all_message_reactions`, `set_user_emoji_status`, `delete_my_commands`, `set_my_name`, `set_my_description`, `set_my_short_description`, `remove_my_profile_photo`, `set_chat_menu_button`, `set_my_default_administrator_rights`, `set_managed_bot_access_settings`, `set_passport_data_errors` |
| `telegram_business` | no | `get_business_connection`, `send_checklist`, `edit_message_checklist`, `read_business_message`, `delete_business_messages`, `set_business_account_name`, `set_business_account_username`, `set_business_account_bio`, `remove_business_account_profile_photo`, `set_business_account_gift_settings`, `get_business_account_star_balance`, `transfer_business_account_stars`, `get_business_account_gifts`, `convert_gift_to_stars`, `upgrade_gift`, `transfer_gift`, `repost_story`, `delete_story` |
| `telegram_payments` | no | `send_gift`, `gift_premium_subscription`, `send_paid_media`, `send_invoice`, `create_invoice_link`, `answer_shipping_query`, `answer_pre_checkout_query`, `get_my_star_balance`, `get_star_transactions`, `refund_star_payment`, `edit_user_star_subscription` |
| `telegram_stickers` | no | `create_new_sticker_set`, `add_sticker_to_set`, `set_sticker_position_in_set`, `delete_sticker_from_set`, `replace_sticker_in_set`, `set_sticker_emoji_list`, `set_sticker_keywords`, `set_sticker_mask_position`, `set_sticker_set_title`, `set_sticker_set_thumbnail`, `set_custom_emoji_sticker_set_thumbnail`, `delete_sticker_set` |

## Not covered

Bot API methods the connector leaves out on purpose:

| Method | Reason |
|---|---|
| `logOut` | Moves the bot to a self-hosted Bot API server and locks it off the cloud API for 10 minutes |
| `close` | Only for moving a bot between self-hosted Bot API servers |
| `setChatPhoto` | Needs a multipart file upload; no file_id or URL form |
| `uploadStickerFile` | Needs a multipart file upload; no file_id or URL form |
| `setMyProfilePhoto` | InputProfilePhoto only accepts a fresh multipart upload |
| `setBusinessAccountProfilePhoto` | InputProfilePhoto only accepts a fresh multipart upload |
| `postStory` | InputStoryContent only accepts a fresh multipart upload |
| `editStory` | InputStoryContent only accepts a fresh multipart upload |
| `getManagedBotToken` | Returns another bot's raw token; scrubbing would leave nothing |
| `replaceManagedBotToken` | Rotates and returns another bot's raw token; scrubbing would leave nothing |
| `verifyUser` | Needs Telegram's third-party verification approval for the bot |
| `verifyChat` | Needs Telegram's third-party verification approval for the bot |
| `removeUserVerification` | Needs Telegram's third-party verification approval for the bot |
| `removeChatVerification` | Needs Telegram's third-party verification approval for the bot |
| `setWebhook` `certificate` param | Self-signed certificate is a multipart file upload; `set_webhook` covers CA-signed URLs |
| File download (`/file/bot{token}/{path}`) | Binary transfer outside the JSON contract; `get_file` returns the path |

## Verify method

**Probe:** `telegram.get_me` (`GET https://api.telegram.org/bot{token}/getMe`). Called once via `probe_verify`; no other capability is tried. Returns `{ok, result: {id, username, ...}}`.

**Credentials exercised:** the stored bot token embedded in the URL path (NOT an HTTP auth header — Telegram's Bot API carries the token as a path segment).

**Status mapping (Telegram returns HTTP 200 with body-level errors via `ok: false` — must inspect the JSON envelope, not just HTTP status):**
- 200 with `{"ok": true}` → `verified=true` (cache `username` for diagnostics).
- 200 with `{"ok": false, "error_code": 401, "description": "Unauthorized"}` → `INVALID_TOKEN` — mark the integration "needs reconnect" (BotFather revoked or operator regenerated the token).
- 401 / 403 (rare; usually surfaced via the JSON envelope) → `INVALID_TOKEN`.
- 429 with `parameters.retry_after` → `RATE_LIMITED` (transient).
- 5xx → `UPSTREAM_ERROR` (transient).

**Follow-up:** `get_me` is parameterless and works as the verify hook directly. Document the `ok: false` body envelope clearly — Telegram is one of the canonical "HTTP 200 with FAIL in body" providers.

## Provider notes

- **Bots cannot initiate DMs.** A user must `/start` the bot first; otherwise `sendMessage` to that user_id returns 403 "bot was blocked by the user" or "chat not found". Surface this clearly.
- **Webhook vs. long-poll are exclusive.** While a webhook is set, `getUpdates` returns 409. The adapter does not auto-resolve this — operators must pick one mode.
- **MarkdownV2 escaping is strict.** Telegram requires escaping `_*[]()~\`>#+-=|{}.!` in MarkdownV2 mode; unescaped chars cause 400. Recommend `HTML` parse mode for agent-generated text unless markdown rendering is required.
- **Rate limits.** ~30 messages/sec global, ~1 message/sec per chat, ~20 messages/minute per group. 429 responses include `parameters.retry_after`.
- **`chat_id` accepts numeric IDs or `@channelusername`.** Public channels can be addressed by username; private chats need the numeric ID.
- **`photo` accepts a URL, a `file_id` from a prior upload, or (for multipart uploads) a file path.** The adapter today only supports URL/file_id.
- **Webhook secret.** `secret_token` is echoed in `X-Telegram-Bot-Api-Secret-Token` on inbound webhook calls — verify it in the webhook handler.

- **Calls that spend Stars or move gifts are sent once.** `send_gift`, `gift_premium_subscription`, `transfer_business_account_stars`, `transfer_gift`, `upgrade_gift`, `convert_gift_to_stars` and `send_paid_media` are not retried on timeouts or 5xx. Telegram has no idempotency key, so a retry could charge twice. Check the result (for example with `get_my_star_balance`) before trying again.
- **Legacy params are translated.** `disable_web_page_preview` is sent as `link_preview_options.is_disabled`, `reply_to_message_id` as `reply_parameters.message_id`, and `correct_option_id` as `correct_option_ids`. The new param wins when both are set.
- **The bot token never appears in errors.** It is part of the URL path, so the adapter masks it in network error messages.
