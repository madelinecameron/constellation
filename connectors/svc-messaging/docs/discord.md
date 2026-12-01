# Discord Connector Spec

**Provider ID:** `discord`
**Category:** `CategoryCommunication`
**Auth flow:** `FlowAPIKey` (the user's own bot token)
**Status:** Spec draft — 2026-05-29

## Summary
Read and post in the user's Discord servers — list guilds and channels, read message history, send/edit/delete messages, and open DMs. Each user connects their own Discord bot; capabilities act as that bot, in the servers it has joined, under its permissions integer.

## Provider config

```go
"discord": {
    ID:          "discord",
    DisplayName: "Discord",
    Description: "Read and post in Discord servers with your own bot",
    Category:    CategoryCommunication,
    AuthFlow:    FlowAPIKey,
    APIKeyFields: []FieldSpec{
        {Name: "access_token", HelpText: "...", DocURL: "https://discord.com/developers/applications"},
    },
},
```

## Auth setup

Constellation does not run a shared Discord bot. Each user creates their own bot and connects its token (API-key flow, field `access_token`):

1. Create an application at https://discord.com/developers/applications.
2. Under **Bot**, reset and copy the bot token. Turn on **Message Content Intent**, or message `content` comes back empty for messages that don't mention the bot.
3. Under **OAuth2 → URL Generator**, pick the `bot` scope and the permissions the tools need (View Channels, Read Message History, Send Messages, Manage Messages, Manage Threads, Manage Roles, Manage Webhooks, Manage Events as wanted). Open the URL and add the bot to your servers.
4. In Constellation, connect Discord and paste the bot token.

The adapter sends `Authorization: Bot <token>`. The tools act as the user's bot, only in servers that bot has joined. Setting `credentials.token_type = "Bearer"` flips to user-context OAuth.

A 403 from Discord with code 50001 (Missing Access) or 50013 (Missing Permissions) means the bot is not in that server or lacks a permission. It is reported as `UPSTREAM_ERROR` with Discord's message rather than `INVALID_TOKEN`, so agents are not told to reconnect. A 401 (bad token) stays `INVALID_TOKEN`.

## Capabilities

Discord REST API v10 base `https://discord.com/api/v10`. Required scopes are logical (the bot's permissions integer ultimately gates writes).

| Name | Description | Scopes | Params | Destructive |
|---|---|---|---|---|
| `discord.get_me` | Get the bot's user object | `bot` | — | no |
| `discord.list_guilds` | List guilds the bot is in | `bot` or `guilds` | — | no |
| `discord.list_channels` | List channels in a guild | `bot` | guild_id* | no |
| `discord.get_channel` | Get a channel | `bot` | channel_id* | no |
| `discord.list_messages` | List recent messages in a channel | `bot` | channel_id*, limit, before, after, around | no |
| `discord.send_message` | Post a message (content, embeds, poll, stickers or components) | `bot` | channel_id*, content, embeds, tts, allowed_mentions, message_reference, poll, sticker_ids, components, flags | yes |
| `discord.edit_message` | Edit a message | `bot` | channel_id*, message_id*, content, embeds, allowed_mentions, components, flags | yes |
| `discord.delete_message` | Delete a message | `bot` | channel_id*, message_id* | yes |
| `discord.bulk_delete_messages` | Delete 2–100 recent (<14d) messages | `bot` | channel_id*, message_ids* | yes |
| `discord.create_dm` | Open a DM channel with a user | `bot` | recipient_id* | no |
| `discord.add_reaction` | Add a reaction on behalf of the bot | `bot` | channel_id*, message_id*, emoji* | yes |
| `discord.remove_own_reaction` | Remove the bot's own reaction | `bot` | channel_id*, message_id*, emoji* | yes |
| `discord.list_reactions` | List users who reacted with an emoji | `bot` | channel_id*, message_id*, emoji*, limit, after, type | no |
| `discord.list_pins` | List pinned messages in a channel | `bot` | channel_id*, before, limit | no |
| `discord.pin_message` | Pin a message | `bot` | channel_id*, message_id*, reason | yes |
| `discord.unpin_message` | Unpin a message | `bot` | channel_id*, message_id*, reason | yes |
| `discord.trigger_typing` | Show the bot's typing indicator | `bot` | channel_id* | no |
| `discord.create_thread_from_message` | Start a thread anchored to a message | `bot` | channel_id*, message_id*, name*, auto_archive_duration | yes |
| `discord.create_thread` | Start a standalone thread (incl. forum/media post) | `bot` | channel_id*, name*, type, auto_archive_duration, message | yes |
| `discord.join_thread` | Join a thread as the bot | `bot` | channel_id* | no |
| `discord.leave_thread` | Leave a thread | `bot` | channel_id* | no |
| `discord.list_thread_members` | List members of a thread | `bot` | channel_id* | no |
| `discord.list_active_threads` | List active threads in a guild | `bot` | guild_id* | no |
| `discord.list_archived_threads` | List public/private archived threads | `bot` | channel_id*, visibility, before, limit | no |
| `discord.list_members` | List members of a guild (paginated) | `bot` | guild_id*, limit, after | no |
| `discord.get_member` | Get a single guild member | `bot` | guild_id*, user_id* | no |
| `discord.list_roles` | List roles in a guild | `bot` | guild_id* | no |
| `discord.add_role` | Add a role to a member | `bot` | guild_id*, user_id*, role_id* | yes |
| `discord.remove_role` | Remove a role from a member | `bot` | guild_id*, user_id*, role_id* | yes |
| `discord.modify_self_member` | Change bot's nickname, avatar, banner or bio in a guild | `bot` | guild_id*, nick, avatar, banner, bio | yes |
| `discord.list_emojis` | List custom emoji in a guild | `bot` | guild_id* | no |
| `discord.list_scheduled_events` | List scheduled events in a guild | `bot` | guild_id*, with_user_count | no |
| `discord.get_scheduled_event` | Get a scheduled event | `bot` | guild_id*, event_id* | no |
| `discord.create_scheduled_event` | Create a scheduled event | `bot` | guild_id*, name*, scheduled_start_time*, entity_type*, channel_id, scheduled_end_time, description, entity_metadata, privacy_level, image, recurrence_rule, reason | yes |
| `discord.modify_scheduled_event` | Modify a scheduled event | `bot` | guild_id*, event_id*, name, scheduled_start_time, status, description, channel_id, entity_type, entity_metadata, scheduled_end_time, privacy_level, image, recurrence_rule, reason | yes |
| `discord.delete_scheduled_event` | Delete a scheduled event | `bot` | guild_id*, event_id*, reason | yes |
| `discord.list_channel_webhooks` | List webhooks on a channel | `bot` | channel_id* | no |
| `discord.create_webhook` | Create an incoming webhook | `bot` | channel_id*, name*, avatar | yes |
| `discord.delete_webhook` | Delete a webhook | `bot` | webhook_id*, reason | yes |
| `discord.execute_webhook` | Send a message via a webhook | `bot` | webhook_id*, webhook_token*, content, embeds, username, avatar_url, tts, allowed_mentions, thread_id, thread_name, applied_tags, components, poll, flags | yes |
| `discord.get_message` | Get one message | `bot` | channel_id*, message_id* | no |
| `discord.search_guild_messages` | Search messages across a server | `bot` | guild_id*, content, author_id, author_type, channel_id, mentions, has, embed_type, link_hostname, attachment_extension, attachment_filename, embed_provider, mentions_role_id, replied_to_user_id, replied_to_message_id, slop, mention_everyone, pinned, include_nsfw, max_id, min_id, sort_by, sort_order, limit, offset | no |
| `discord.crosspost_message` | Publish an announcement message to followers | `bot` | channel_id*, message_id* | yes |
| `discord.remove_user_reaction` | Remove another user's reaction | `bot` | channel_id*, message_id*, emoji*, user_id* | yes |
| `discord.remove_all_reactions` | Clear all reactions, or all for one emoji | `bot` | channel_id*, message_id*, emoji | yes |
| `discord.list_poll_answer_voters` | List voters for a poll answer | `bot` | channel_id*, message_id*, answer_id*, after, limit | no |
| `discord.end_poll` | End a poll now | `bot` | channel_id*, message_id* | yes |
| `discord.create_channel` | Create a channel or category | `bot` | guild_id*, name*, type, topic, position, parent_id, nsfw, rate_limit_per_user, bitrate, user_limit, rtc_region, video_quality_mode, permission_overwrites, default_auto_archive_duration, default_thread_rate_limit_per_user, available_tags, default_reaction_emoji, default_sort_order, default_forum_layout, reason | yes |
| `discord.modify_channel` | Update channel or thread settings | `bot` | channel_id*, name, the create_channel fields, archived, auto_archive_duration, locked, invitable, applied_tags, flags, reason | yes |
| `discord.delete_channel` | Delete a channel or close a thread | `bot` | channel_id*, reason, confirm* | yes |
| `discord.modify_channel_positions` | Reorder channels | `bot` | guild_id*, positions*, reason | yes |
| `discord.edit_channel_permissions` | Set a permission overwrite | `bot` | channel_id*, overwrite_id*, type*, allow, deny, reason | yes |
| `discord.delete_channel_permission` | Remove a permission overwrite | `bot` | channel_id*, overwrite_id*, reason | yes |
| `discord.list_channel_invites` | List a channel's invites | `bot` | channel_id* | no |
| `discord.create_channel_invite` | Create an invite | `bot` | channel_id*, max_age, max_uses, temporary, unique, target_type, target_user_id, target_application_id, role_ids, target_user_ids, reason | yes |
| `discord.follow_announcement_channel` | Follow an announcement channel | `bot` | channel_id*, webhook_channel_id*, reason | yes |
| `discord.set_voice_channel_status` | Set a voice channel's status text | `bot` | channel_id*, status, reason | yes |
| `discord.get_thread_member` | Get one thread member | `bot` | channel_id*, user_id*, with_member | no |
| `discord.add_thread_member` | Add a user to a thread | `bot` | channel_id*, user_id* | yes |
| `discord.remove_thread_member` | Remove a user from a thread | `bot` | channel_id*, user_id* | yes |
| `discord.list_joined_private_archived_threads` | List joined private archived threads | `bot` | channel_id*, before, limit | no |
| `discord.get_guild` | Get a server's settings, roles and member counts | `bot` | guild_id*, with_counts | no |
| `discord.get_guild_preview` | Get the public preview of a discoverable server | `bot` | guild_id* | no |
| `discord.modify_guild` | Update a server's settings | `bot` | guild_id*, name, description, verification_level, default_message_notifications, explicit_content_filter, afk_channel_id, afk_timeout, icon, splash, discovery_splash, banner, system_channel_id, system_channel_flags, rules_channel_id, public_updates_channel_id, safety_alerts_channel_id, preferred_locale, features, premium_progress_bar_enabled, reason | yes |
| `discord.leave_guild` | Make the bot leave a server | `bot` | guild_id*, confirm* | yes |
| `discord.get_audit_log` | Read a server's audit log | `bot` | guild_id*, user_id, action_type, before, after, limit | no |
| `discord.list_guild_voice_regions` | List voice regions available to a server | `bot` | guild_id* | no |
| `discord.list_voice_regions` | List all Discord voice regions | `bot` | — | no |
| `discord.get_prune_count` | Count members a prune would remove | `bot` | guild_id*, days, include_roles | no |
| `discord.begin_prune` | Kick inactive members from a server | `bot` | guild_id*, days, compute_prune_count, include_roles, reason, confirm* | yes |
| `discord.list_guild_invites` | List all invites in a server | `bot` | guild_id* | no |
| `discord.list_integrations` | List a server's integrations | `bot` | guild_id* | no |
| `discord.delete_integration` | Remove an integration from a server | `bot` | guild_id*, integration_id*, reason | yes |
| `discord.get_widget_settings` | Get a server's widget settings | `bot` | guild_id* | no |
| `discord.modify_widget` | Turn a server's widget on or off | `bot` | guild_id*, enabled, channel_id, reason | yes |
| `discord.get_widget` | Get a server's public widget data | `bot` | guild_id* | no |
| `discord.get_vanity_url` | Get a server's vanity invite code | `bot` | guild_id* | no |
| `discord.get_welcome_screen` | Get a server's welcome screen | `bot` | guild_id* | no |
| `discord.modify_welcome_screen` | Update a server's welcome screen | `bot` | guild_id*, enabled, welcome_channels, description, reason | yes |
| `discord.get_onboarding` | Get a server's onboarding prompts and defaults | `bot` | guild_id* | no |
| `discord.modify_onboarding` | Replace a server's onboarding configuration | `bot` | guild_id*, prompts, default_channel_ids, enabled, mode, reason | yes |
| `discord.modify_incident_actions` | Pause invites or DMs in a server during a raid | `bot` | guild_id*, invites_disabled_until, dms_disabled_until | yes |
| `discord.get_voice_state` | Get a user's voice state in a server | `bot` | guild_id*, user_id | no |
| `discord.modify_voice_state` | Move a user to the stage audience or speakers | `bot` | guild_id*, user_id, channel_id, suppress, request_to_speak_timestamp | yes |
| `discord.get_guild_template` | Get a server template by code | `bot` | template_code* | no |
| `discord.list_guild_templates` | List a server's templates | `bot` | guild_id* | no |
| `discord.create_guild_template` | Create a template from a server | `bot` | guild_id*, name*, description | yes |
| `discord.sync_guild_template` | Update a template to the server's current state | `bot` | guild_id*, template_code* | yes |
| `discord.modify_guild_template` | Rename or redescribe a server template | `bot` | guild_id*, template_code*, name, description | yes |
| `discord.delete_guild_template` | Delete a server template | `bot` | guild_id*, template_code*, confirm* | yes |
| `discord.search_members` | Search server members by username or nickname prefix | `bot` | guild_id*, query*, limit | no |
| `discord.modify_member` | Change a member's nickname, roles, voice or timeout | `bot` | guild_id*, user_id*, nick, roles, mute, deaf, channel_id, communication_disabled_until, flags, reason | yes |
| `discord.kick_member` | Kick a member from a server | `bot` | guild_id*, user_id*, reason, confirm* | yes |
| `discord.list_bans` | List banned users in a server | `bot` | guild_id*, limit, before, after | no |
| `discord.get_ban` | Get the ban for one user | `bot` | guild_id*, user_id* | no |
| `discord.ban_member` | Ban a user from a server | `bot` | guild_id*, user_id*, delete_message_seconds, reason, confirm* | yes |
| `discord.unban_member` | Remove a user's ban | `bot` | guild_id*, user_id*, reason, confirm* | yes |
| `discord.bulk_ban` | Ban up to 200 users at once | `bot` | guild_id*, user_ids*, delete_message_seconds, reason, confirm* | yes |
| `discord.get_role` | Get one role | `bot` | guild_id*, role_id* | no |
| `discord.create_role` | Create a role in a server | `bot` | guild_id*, name, permissions, color, colors, hoist, icon, unicode_emoji, mentionable, reason | yes |
| `discord.modify_role` | Update a role's name, color, permissions or icon | `bot` | guild_id*, role_id*, name, permissions, color, colors, hoist, icon, unicode_emoji, mentionable, reason | yes |
| `discord.delete_role` | Delete a role | `bot` | guild_id*, role_id*, reason, confirm* | yes |
| `discord.modify_role_positions` | Reorder roles in a server | `bot` | guild_id*, positions*, reason | yes |
| `discord.get_role_member_counts` | Count members in each role | `bot` | guild_id* | no |
| `discord.get_emoji` | Get one custom emoji | `bot` | guild_id*, emoji_id* | no |
| `discord.create_emoji` | Upload a custom emoji to a server | `bot` | guild_id*, name*, image*, roles, reason | yes |
| `discord.modify_emoji` | Rename a custom emoji or change who can use it | `bot` | guild_id*, emoji_id*, name, roles, reason | yes |
| `discord.delete_emoji` | Delete a custom emoji | `bot` | guild_id*, emoji_id*, reason | yes |
| `discord.list_guild_stickers` | List a server's custom stickers | `bot` | guild_id* | no |
| `discord.get_guild_sticker` | Get one of a server's stickers | `bot` | guild_id*, sticker_id* | no |
| `discord.create_guild_sticker` | Upload a custom sticker to a server | `bot` | guild_id*, name*, description, tags*, file*, reason | yes |
| `discord.modify_guild_sticker` | Update a server sticker's name, description or tags | `bot` | guild_id*, sticker_id*, name, description, tags, reason | yes |
| `discord.delete_guild_sticker` | Delete a server sticker | `bot` | guild_id*, sticker_id*, reason | yes |
| `discord.get_sticker` | Get any sticker by ID | `bot` | sticker_id* | no |
| `discord.list_sticker_packs` | List Discord's standard sticker packs | `bot` | — | no |
| `discord.get_sticker_pack` | Get one standard sticker pack | `bot` | pack_id* | no |
| `discord.list_default_soundboard_sounds` | List Discord's built-in soundboard sounds | `bot` | — | no |
| `discord.list_guild_soundboard_sounds` | List a server's soundboard sounds | `bot` | guild_id* | no |
| `discord.get_guild_soundboard_sound` | Get one of a server's soundboard sounds | `bot` | guild_id*, sound_id* | no |
| `discord.create_guild_soundboard_sound` | Upload a soundboard sound to a server | `bot` | guild_id*, name*, sound*, volume, emoji_id, emoji_name, reason | yes |
| `discord.modify_guild_soundboard_sound` | Update a server soundboard sound | `bot` | guild_id*, sound_id*, name, volume, emoji_id, emoji_name, reason | yes |
| `discord.delete_guild_soundboard_sound` | Delete a server soundboard sound | `bot` | guild_id*, sound_id*, reason | yes |
| `discord.send_soundboard_sound` | Play a soundboard sound in the voice channel the bot is in | `bot` | channel_id*, sound_id*, source_guild_id | yes |
| `discord.list_scheduled_event_users` | List users interested in a scheduled event | `bot` | guild_id*, event_id*, limit, with_member, before, after | no |
| `discord.create_stage_instance` | Start a live stage in a stage channel | `bot` | channel_id*, topic*, privacy_level, send_start_notification, guild_scheduled_event_id, reason | yes |
| `discord.get_stage_instance` | Get the live stage in a stage channel | `bot` | channel_id* | no |
| `discord.modify_stage_instance` | Change a live stage's topic | `bot` | channel_id*, topic, privacy_level, reason | yes |
| `discord.delete_stage_instance` | End a live stage | `bot` | channel_id*, reason | yes |
| `discord.list_auto_moderation_rules` | List a server's AutoMod rules | `bot` | guild_id* | no |
| `discord.get_auto_moderation_rule` | Get one AutoMod rule | `bot` | guild_id*, rule_id* | no |
| `discord.create_auto_moderation_rule` | Create an AutoMod rule | `bot` | guild_id*, name*, event_type*, trigger_type*, trigger_metadata, actions*, enabled, exempt_roles, exempt_channels, reason | yes |
| `discord.modify_auto_moderation_rule` | Update an AutoMod rule | `bot` | guild_id*, rule_id*, name, event_type, trigger_metadata, actions, enabled, exempt_roles, exempt_channels, reason | yes |
| `discord.delete_auto_moderation_rule` | Delete an AutoMod rule | `bot` | guild_id*, rule_id*, reason | yes |
| `discord.get_invite` | Look up an invite by code | `bot` | invite_code*, with_counts, guild_scheduled_event_id | no |
| `discord.delete_invite` | Revoke an invite | `bot` | invite_code*, reason | yes |
| `discord.list_invite_target_users` | List the users an invite is restricted to | `bot` | invite_code* | no |
| `discord.add_invite_target_user` | Allow one more user to use a targeted invite | `bot` | invite_code*, user_id* | yes |
| `discord.remove_invite_target_user` | Remove a user from a targeted invite | `bot` | invite_code*, user_id* | yes |
| `discord.bulk_add_invite_target_users` | Allow up to 1000 users to use a targeted invite | `bot` | invite_code*, user_ids* | yes |
| `discord.bulk_remove_invite_target_users` | Remove up to 1000 users from a targeted invite | `bot` | invite_code*, user_ids* | yes |
| `discord.get_invite_target_users_job_status` | Check progress of a targeted-invite user upload | `bot` | invite_code* | no |
| `discord.list_guild_webhooks` | List all webhooks in a server | `bot` | guild_id* | no |
| `discord.get_webhook` | Get a webhook by ID | `bot` | webhook_id* | no |
| `discord.modify_webhook` | Rename a webhook, change its avatar or move it | `bot` | webhook_id*, name, avatar, channel_id, reason | yes |
| `discord.get_webhook_message` | Get a message a webhook sent | `bot` | webhook_id*, webhook_token*, message_id*, thread_id | no |
| `discord.edit_webhook_message` | Edit a message a webhook sent | `bot` | webhook_id*, webhook_token*, message_id*, thread_id, content, embeds, allowed_mentions, components, poll, flags | yes |
| `discord.delete_webhook_message` | Delete a message a webhook sent | `bot` | webhook_id*, webhook_token*, message_id*, thread_id | yes |
| `discord.get_user` | Get any Discord user's public profile | `bot` | user_id* | no |
| `discord.modify_current_user` | Change the bot's username, avatar or banner | `bot` | username, avatar, banner | yes |
| `discord.get_application` | Get the bot's application settings | `bot` | — | no |
| `discord.modify_application` | Update the bot's application settings | `bot` | description, custom_install_url, role_connections_verification_url, interactions_endpoint_url, event_webhooks_url, event_webhooks_status, event_webhooks_types, install_params, integration_types_config, flags, icon, cover_image, tags | yes |
| `discord.list_application_commands` | List the bot's slash and context menu commands | `bot` | application_id, guild_id, with_localizations | no |
| `discord.get_application_command` | Get one application command | `bot` | application_id, guild_id, command_id* | no |
| `discord.create_application_command` | Create or replace an application command by name | `bot` | application_id, guild_id, name*, type, description, name_localizations, description_localizations, options, default_member_permissions, nsfw, integration_types, contexts, handler | yes |
| `discord.modify_application_command` | Update an application command | `bot` | application_id, guild_id, command_id*, name, type, description, name_localizations, description_localizations, options, default_member_permissions, nsfw, integration_types, contexts, handler | yes |
| `discord.delete_application_command` | Delete an application command | `bot` | application_id, guild_id, command_id* | yes |
| `discord.bulk_overwrite_application_commands` | Replace all global or server commands at once | `bot` | application_id, guild_id, commands*, confirm* | yes |
| `discord.list_command_permissions` | List command permission overrides in a server | `bot` | application_id, guild_id*, command_id | no |
| `discord.list_application_emojis` | List emojis owned by the bot's application | `bot` | application_id | no |
| `discord.get_application_emoji` | Get one application emoji | `bot` | application_id, emoji_id* | no |
| `discord.create_application_emoji` | Upload an emoji the bot can use anywhere | `bot` | application_id, name*, image* | yes |
| `discord.modify_application_emoji` | Rename an application emoji | `bot` | application_id, emoji_id*, name* | yes |
| `discord.delete_application_emoji` | Delete an application emoji | `bot` | application_id, emoji_id* | yes |
| `discord.list_entitlements` | List premium entitlements for the bot's application | `bot` | application_id, user_id, guild_id, sku_ids, before, after, limit, exclude_ended, exclude_deleted | no |
| `discord.get_entitlement` | Get one entitlement | `bot` | application_id, entitlement_id* | no |
| `discord.consume_entitlement` | Mark a one-time purchase as used | `bot` | application_id, entitlement_id* | yes |
| `discord.create_test_entitlement` | Grant a free test entitlement to a user or server | `bot` | application_id, sku_id*, owner_id*, owner_type* | yes |
| `discord.delete_test_entitlement` | Delete a test entitlement | `bot` | application_id, entitlement_id* | yes |
| `discord.list_skus` | List the application's purchasable SKUs | `bot` | application_id | no |
| `discord.list_sku_subscriptions` | List a user's subscriptions to a SKU | `bot` | sku_id*, user_id*, before, after, limit | no |
| `discord.get_sku_subscription` | Get one subscription to a SKU | `bot` | sku_id*, subscription_id* | no |
| `discord.get_role_connection_metadata` | Get the application's linked-roles metadata records | `bot` | application_id | no |
| `discord.update_role_connection_metadata` | Replace the application's linked-roles metadata records | `bot` | application_id, records* | yes |
| `discord.get_activity_instance` | Get a running Activity instance | `bot` | application_id, instance_id* | no |
| `discord.create_lobby` | Create a Social SDK lobby | `bot` | metadata, members, idle_timeout_seconds | yes |
| `discord.get_lobby` | Get a Social SDK lobby | `bot` | lobby_id* | no |
| `discord.modify_lobby` | Update a lobby's metadata, members or timeout | `bot` | lobby_id*, metadata, members, idle_timeout_seconds | yes |
| `discord.delete_lobby` | Delete a lobby | `bot` | lobby_id* | yes |
| `discord.add_lobby_member` | Add or update a member in a lobby | `bot` | lobby_id*, user_id*, metadata, flags, additional_name | yes |
| `discord.remove_lobby_member` | Remove a member from a lobby | `bot` | lobby_id*, user_id* | yes |
| `discord.bulk_update_lobby_members` | Add, update or remove up to 25 lobby members | `bot` | lobby_id*, members* | yes |
| `discord.set_lobby_message_moderation_metadata` | Attach moderation notes to a lobby message | `bot` | lobby_id*, message_id*, metadata* | yes |
| `discord.create_lobby_invite` | Create a one-hour invite for a user to a lobby's linked channel | `bot` | lobby_id*, user_id* | yes |

\* required

`list_messages` accepts `limit` (1–100, default 50) plus `before` / `after` / `around` cursor params. `send_message` requires one of `content`, `embeds`, `poll`, `sticker_ids` or `components`, unless it forwards a message (`message_reference` with `type: 1`), which needs nothing else. `edit_message` requires at least one field to change. `bulk_delete_messages` rejects messages older than 14 days. `list_pins` uses `GET /channels/{id}/messages/pins` (the old `/pins` routes are deprecated); page with `before` set to the last item's `pinned_at`. `search_guild_messages` returns `indexing: true` with `retry_after` while Discord is still indexing the server (HTTP 202, code 110000); nested result groups are flattened into one `messages` list.

Application, command, application emoji, entitlement, SKU, linked-roles and Activity capabilities take an optional `application_id`. When it is empty the adapter first calls `GET /applications/@me` and uses the bot's own application. Command capabilities act on global commands unless `guild_id` is set. `list_invite_target_users` parses Discord's CSV reply into a `user_ids` list. Optional fields documented as "empty string clears" are sent as JSON `null`. `create_guild_sticker` takes the sticker as a base64 data URI (PNG, APNG, GIF or Lottie JSON, up to 512 KiB) and uploads it as `multipart/form-data`.

Webhook and audit log responses never include a webhook's execute `token` or its `url`, because the execute URL embeds the token. This includes `create_webhook`. To use `execute_webhook` or the webhook message capabilities, copy the webhook URL from the channel's Integrations settings in Discord; the last two path segments are `webhook_id` and `webhook_token`.

Moderation-style writes accept an optional `reason`, sent as the `X-Audit-Log-Reason` header. Path IDs are URL-escaped before they go into the request path, and `.` or `..` IDs are rejected.

`ban_member`, `unban_member`, `kick_member`, `bulk_ban`, `begin_prune`, `delete_channel`, `delete_role`, `leave_guild`, `delete_guild_template` and `bulk_overwrite_application_commands` require `confirm: true`. The adapter rejects any other value before it sends a request.

### Not covered

| Endpoint | Why |
|---|---|
| `POST /interactions/{id}/{token}/callback` | The interaction token arrives at an interactions endpoint or the gateway, which this connector does not run. Discord also needs the first reply within 3 seconds. Slash commands created here need a separate interactions handler. Follow-ups for 15 minutes work through `execute_webhook` and the webhook message capabilities, with the application ID as `webhook_id` and the interaction token as `webhook_token`. |
| `files[n]` attachments on messages and webhooks | Attachments go up to 10 MiB and more, too large for the JSON parameter contract. Send links or embeds instead. |
| `GET/PATCH/DELETE /webhooks/{id}/{token}` | Same result as the bot-authenticated `get_webhook`, `modify_webhook` and `delete_webhook`. |
| Lobby `PUT /lobbies`, `members/@me`, channel linking, lobby messages | Need a user Bearer token with `sdk.social_layer`, not a bot token. |
| Gateway, OAuth2 token routes, user connections, `PUT /guilds/{id}/members/{user}` | Websocket-only or need a user OAuth token. |

## Scope options

OAuth2 scopes presented to the user — note Discord's actual permission boundary is the bot's permissions integer, not these scopes.

| Scope | Default | Covers |
|---|---|---|
| `bot` | yes | All channel/message capabilities (gated by the bot's per-server permissions integer) |
| `identify` | yes | User identity (no capabilities use it directly) |
| `guilds` | yes | `discord.list_guilds` (delegated user context) |

## Verify method

**Probe:** `discord.get_me` (`GET https://discord.com/api/v10/users/@me`), run once with no params. It returns the bot or OAuth user identity. A failed probe is the verify result; nothing else is tried.

**Credentials exercised:** for bot credentials, the stored bot token as `Authorization: Bot <token>` (NOT `Bearer` — Discord uses a custom `Bot` scheme). For OAuth user credentials, `Authorization: Bearer <token>` with standard `FlowGenericOAuth2` refresh before verify.

**Status mapping:**
- 200 → `verified=true`.
- 401 → `INVALID_TOKEN` — mark the integration "needs reconnect".
- 403 → `INVALID_TOKEN` (bot disabled by Discord, application suspended).
- 429 → `RATE_LIMITED` (transient; Discord returns `Retry-After` and `X-RateLimit-Reset-After`).
- 5xx → `UPSTREAM_ERROR` (transient).

**Follow-up:** if the integration also needs to confirm install state, an optional secondary `GET /users/@me/guilds` confirms the bot was actually added to at least one guild — useful for catching the "operator created a bot but never invited it" failure mode at connect time, but not necessary for ongoing verify sweeps.

## Provider notes

- **Bot vs. user tokens.** Default `Authorization: Bot <token>`. Some delegated-user use cases need `Bearer <user_token>`; pass `token_type: "Bearer"` in credentials.
- **Permissions integer trumps OAuth scopes.** Even with the `bot` scope granted, the bot can only post in channels where its server role grants Send Messages. Failures surface as 403.
- **Rate limits per route + per bucket.** Discord returns `X-RateLimit-Remaining`, `X-RateLimit-Reset-After`, and global 429s. Adapter should respect `Retry-After`.
- **Embeds vs. content.** Discord allows up to 10 embeds per message; content is limited to 2000 chars.
- **DM channels are persistent.** `create_dm` returns the same channel ID for repeat calls with the same recipient.
- **Discriminators are deprecated** for many users; `global_name` is now the primary display field. Adapter passes both through.

