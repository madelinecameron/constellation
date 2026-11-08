"""Discord capability declarations.

Each user connects their own bot token. ``bot`` carries channel/message
operations (gated by the bot permissions integer set when the user invited
their bot to a server).
``identify`` and ``guilds`` are user-context scopes for reading the caller's
profile and server list.
"""

SCOPE_BOT = "bot"
SCOPE_IDENTIFY = "identify"
SCOPE_GUILDS = "guilds"

_GUILD_ID_RESOLVER = {
    "type": "string",
    "x-enum-from": "discord.list_guilds",
    "x-enum-value-path": "$.guilds[*].id",
    "x-enum-label-path": "$.guilds[*].name",
}

_CHANNEL_ID_RESOLVER = {
    "type": "string",
    "x-enum-from": "discord.list_channels",
    "x-enum-value-path": "$.channels[*].id",
    "x-enum-label-path": "$.channels[*].name",
}

_ROLE_ID_RESOLVER = {
    "type": "string",
    "x-enum-from": "discord.list_roles",
    "x-enum-value-path": "$.roles[*].id",
    "x-enum-label-path": "$.roles[*].name",
}

_USER_ID_RESOLVER = {
    "type": "string",
    "x-enum-from": "discord.list_members",
    "x-enum-value-path": "$.members[*].user_id",
    "x-enum-label-path": "$.members[*].username",
}

_EVENT_ID_RESOLVER = {
    "type": "string",
    "x-enum-from": "discord.list_scheduled_events",
    "x-enum-value-path": "$.events[*].id",
    "x-enum-label-path": "$.events[*].name",
}

_WEBHOOK_ID_RESOLVER = {
    "type": "string",
    "x-enum-from": "discord.list_channel_webhooks",
    "x-enum-value-path": "$.webhooks[*].id",
    "x-enum-label-path": "$.webhooks[*].name",
}

_TEMPLATE_CODE_RESOLVER = {
    "type": "string",
    "x-enum-from": "discord.list_guild_templates",
    "x-enum-value-path": "$.templates[*].code",
    "x-enum-label-path": "$.templates[*].name",
}

_INTEGRATION_ID_RESOLVER = {
    "type": "string",
    "x-enum-from": "discord.list_integrations",
    "x-enum-value-path": "$.integrations[*].id",
    "x-enum-label-path": "$.integrations[*].name",
}

_BANNED_USER_RESOLVER = {
    "type": "string",
    "x-enum-from": "discord.list_bans",
    "x-enum-value-path": "$.bans[*].user.id",
    "x-enum-label-path": "$.bans[*].user.username",
}

_EMOJI_ID_RESOLVER = {
    "type": "string",
    "x-enum-from": "discord.list_emojis",
    "x-enum-value-path": "$.emojis[*].id",
    "x-enum-label-path": "$.emojis[*].name",
}

_STICKER_ID_RESOLVER = {
    "type": "string",
    "x-enum-from": "discord.list_guild_stickers",
    "x-enum-value-path": "$.stickers[*].id",
    "x-enum-label-path": "$.stickers[*].name",
}

_STICKER_PACK_ID_RESOLVER = {
    "type": "string",
    "x-enum-from": "discord.list_sticker_packs",
    "x-enum-value-path": "$.sticker_packs[*].id",
    "x-enum-label-path": "$.sticker_packs[*].name",
}

_SOUND_ID_RESOLVER = {
    "type": "string",
    "x-enum-from": "discord.list_guild_soundboard_sounds",
    "x-enum-value-path": "$.sounds[*].sound_id",
    "x-enum-label-path": "$.sounds[*].name",
}

_AUTOMOD_RULE_ID_RESOLVER = {
    "type": "string",
    "x-enum-from": "discord.list_auto_moderation_rules",
    "x-enum-value-path": "$.rules[*].id",
    "x-enum-label-path": "$.rules[*].name",
}

_INVITE_CODE_RESOLVER = {
    "type": "string",
    "x-enum-from": "discord.list_guild_invites",
    "x-enum-value-path": "$.invites[*].code",
    "x-enum-label-path": "$.invites[*].code",
}

_COMMAND_ID_RESOLVER = {
    "type": "string",
    "x-enum-from": "discord.list_application_commands",
    "x-enum-value-path": "$.commands[*].id",
    "x-enum-label-path": "$.commands[*].name",
}

_APP_EMOJI_ID_RESOLVER = {
    "type": "string",
    "x-enum-from": "discord.list_application_emojis",
    "x-enum-value-path": "$.emojis[*].id",
    "x-enum-label-path": "$.emojis[*].name",
}

_ENTITLEMENT_ID_RESOLVER = {
    "type": "string",
    "x-enum-from": "discord.list_entitlements",
    "x-enum-value-path": "$.entitlements[*].id",
    "x-enum-label-path": "$.entitlements[*].sku_id",
}

_SKU_ID_RESOLVER = {
    "type": "string",
    "x-enum-from": "discord.list_skus",
    "x-enum-value-path": "$.skus[*].id",
    "x-enum-label-path": "$.skus[*].name",
}

_SUBSCRIPTION_ID_RESOLVER = {
    "type": "string",
    "x-enum-from": "discord.list_sku_subscriptions",
    "x-enum-value-path": "$.subscriptions[*].id",
    "x-enum-label-path": "$.subscriptions[*].id",
}

_SCOPE_OPTIONS = [
    {
        "scope": SCOPE_BOT,
        "label": "Use your bot in the servers it has joined (read/send/delete messages)",
        "capabilities": [
            "discord.get_me",
            "discord.list_guilds",
            "discord.list_channels",
            "discord.get_channel",
            "discord.list_messages",
            "discord.send_message",
            "discord.edit_message",
            "discord.delete_message",
            "discord.bulk_delete_messages",
            "discord.create_dm",
            "discord.add_reaction",
            "discord.remove_own_reaction",
            "discord.list_reactions",
            "discord.list_pins",
            "discord.pin_message",
            "discord.unpin_message",
            "discord.trigger_typing",
            "discord.create_thread_from_message",
            "discord.create_thread",
            "discord.join_thread",
            "discord.leave_thread",
            "discord.list_thread_members",
            "discord.list_active_threads",
            "discord.list_archived_threads",
            "discord.list_members",
            "discord.get_member",
            "discord.list_roles",
            "discord.add_role",
            "discord.remove_role",
            "discord.modify_self_member",
            "discord.list_emojis",
            "discord.list_scheduled_events",
            "discord.get_scheduled_event",
            "discord.create_scheduled_event",
            "discord.modify_scheduled_event",
            "discord.delete_scheduled_event",
            "discord.list_channel_webhooks",
            "discord.create_webhook",
            "discord.delete_webhook",
            "discord.execute_webhook",
            "discord.get_message",
            "discord.search_guild_messages",
            "discord.crosspost_message",
            "discord.remove_user_reaction",
            "discord.remove_all_reactions",
            "discord.list_poll_answer_voters",
            "discord.end_poll",
            "discord.create_channel",
            "discord.modify_channel",
            "discord.delete_channel",
            "discord.modify_channel_positions",
            "discord.edit_channel_permissions",
            "discord.delete_channel_permission",
            "discord.list_channel_invites",
            "discord.create_channel_invite",
            "discord.follow_announcement_channel",
            "discord.set_voice_channel_status",
            "discord.get_thread_member",
            "discord.add_thread_member",
            "discord.remove_thread_member",
            "discord.list_joined_private_archived_threads",
            "discord.get_guild",
            "discord.get_guild_preview",
            "discord.modify_guild",
            "discord.leave_guild",
            "discord.get_audit_log",
            "discord.list_guild_voice_regions",
            "discord.list_voice_regions",
            "discord.get_prune_count",
            "discord.begin_prune",
            "discord.list_guild_invites",
            "discord.list_integrations",
            "discord.delete_integration",
            "discord.get_widget_settings",
            "discord.modify_widget",
            "discord.get_widget",
            "discord.get_vanity_url",
            "discord.get_welcome_screen",
            "discord.modify_welcome_screen",
            "discord.get_onboarding",
            "discord.modify_onboarding",
            "discord.modify_incident_actions",
            "discord.get_voice_state",
            "discord.modify_voice_state",
            "discord.get_guild_template",
            "discord.list_guild_templates",
            "discord.create_guild_template",
            "discord.sync_guild_template",
            "discord.modify_guild_template",
            "discord.delete_guild_template",
            "discord.search_members",
            "discord.modify_member",
            "discord.kick_member",
            "discord.list_bans",
            "discord.get_ban",
            "discord.ban_member",
            "discord.unban_member",
            "discord.bulk_ban",
            "discord.get_role",
            "discord.create_role",
            "discord.modify_role",
            "discord.delete_role",
            "discord.modify_role_positions",
            "discord.get_role_member_counts",
            "discord.get_emoji",
            "discord.create_emoji",
            "discord.modify_emoji",
            "discord.delete_emoji",
            "discord.list_guild_stickers",
            "discord.get_guild_sticker",
            "discord.create_guild_sticker",
            "discord.modify_guild_sticker",
            "discord.delete_guild_sticker",
            "discord.get_sticker",
            "discord.list_sticker_packs",
            "discord.get_sticker_pack",
            "discord.list_default_soundboard_sounds",
            "discord.list_guild_soundboard_sounds",
            "discord.get_guild_soundboard_sound",
            "discord.create_guild_soundboard_sound",
            "discord.modify_guild_soundboard_sound",
            "discord.delete_guild_soundboard_sound",
            "discord.send_soundboard_sound",
            "discord.list_scheduled_event_users",
            "discord.create_stage_instance",
            "discord.get_stage_instance",
            "discord.modify_stage_instance",
            "discord.delete_stage_instance",
            "discord.list_auto_moderation_rules",
            "discord.get_auto_moderation_rule",
            "discord.create_auto_moderation_rule",
            "discord.modify_auto_moderation_rule",
            "discord.delete_auto_moderation_rule",
            "discord.get_invite",
            "discord.delete_invite",
            "discord.list_invite_target_users",
            "discord.add_invite_target_user",
            "discord.remove_invite_target_user",
            "discord.bulk_add_invite_target_users",
            "discord.bulk_remove_invite_target_users",
            "discord.get_invite_target_users_job_status",
            "discord.list_guild_webhooks",
            "discord.get_webhook",
            "discord.modify_webhook",
            "discord.get_webhook_message",
            "discord.edit_webhook_message",
            "discord.delete_webhook_message",
            "discord.get_user",
            "discord.modify_current_user",
            "discord.get_application",
            "discord.modify_application",
            "discord.list_application_commands",
            "discord.get_application_command",
            "discord.create_application_command",
            "discord.modify_application_command",
            "discord.delete_application_command",
            "discord.bulk_overwrite_application_commands",
            "discord.list_command_permissions",
            "discord.list_application_emojis",
            "discord.get_application_emoji",
            "discord.create_application_emoji",
            "discord.modify_application_emoji",
            "discord.delete_application_emoji",
            "discord.list_entitlements",
            "discord.get_entitlement",
            "discord.consume_entitlement",
            "discord.create_test_entitlement",
            "discord.delete_test_entitlement",
            "discord.list_skus",
            "discord.list_sku_subscriptions",
            "discord.get_sku_subscription",
            "discord.get_role_connection_metadata",
            "discord.update_role_connection_metadata",
            "discord.get_activity_instance",
            "discord.create_lobby",
            "discord.get_lobby",
            "discord.modify_lobby",
            "discord.delete_lobby",
            "discord.add_lobby_member",
            "discord.remove_lobby_member",
            "discord.bulk_update_lobby_members",
            "discord.set_lobby_message_moderation_metadata",
            "discord.create_lobby_invite",
        ],
        "default": True,
    },
    {
        "scope": SCOPE_IDENTIFY,
        "label": "Identify your Discord user",
        "capabilities": [],
        "default": True,
    },
    {
        "scope": SCOPE_GUILDS,
        "label": "List the Discord servers you're a member of",
        "capabilities": ["discord.list_guilds"],
        "default": True,
    },
]


def _p(type_: str | list[str], description: str, **extra) -> dict:
    return {"type": type_, "description": description, **extra}


def _ref(resolver: dict, description: str) -> dict:
    return {**resolver, "description": description}


def _cap(
    capability_id: str,
    description: str,
    properties: dict | None = None,
    required: tuple[str, ...] = (),
    destructive: bool = False,
) -> dict:
    schema: dict = {"type": "object"}
    if properties:
        schema["properties"] = properties
    if required:
        schema["required"] = list(required)
    cap = {
        "capability_id": capability_id,
        "provider": "discord",
        "description": description,
        "parameter_schema": schema,
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    }
    if destructive:
        cap["destructive"] = True
    return cap


_GUILD = _ref(_GUILD_ID_RESOLVER, "Server ID, from List guilds.")
_CHANNEL = _ref(_CHANNEL_ID_RESOLVER, "Channel or thread ID, from List channels.")
_MESSAGE = _p("string", "Message ID, from List messages.")
_EMOJI_PARAM = _p(
    "string", "Unicode emoji, or name:id for a custom emoji from List emojis."
)
_REASON = _p("string", "Reason shown in the server audit log.", maxLength=512)
_CONFIRM = _p("boolean", "Must be true to confirm this action.")
_LIMIT_100 = _p(
    "integer", "Maximum number of results to return.", minimum=1, maximum=100
)


_CHANNEL_PROPS = {
    "type": _p(
        "integer",
        "Channel type: 0 text, 2 voice, 4 category, 5 announcement, 13 stage, 15 forum.",
    ),
    "topic": _p("string", "Channel topic, up to 1024 characters (4096 for forums)."),
    "position": _p("integer", "Sort position in the channel list."),
    "parent_id": _p("string", "Category channel ID to nest under, from List channels."),
    "nsfw": _p("boolean", "Mark the channel age-restricted."),
    "rate_limit_per_user": _p(
        "integer",
        "Slowmode seconds between messages per user.",
        minimum=0,
        maximum=21600,
    ),
    "bitrate": _p("integer", "Voice only: bitrate in bits per second."),
    "user_limit": _p("integer", "Voice only: max users, 0 for unlimited."),
    "rtc_region": _p("string", "Voice only: region ID from List voice regions."),
    "video_quality_mode": _p(
        "integer", "Voice only: 1 auto, 2 full (720p).", enum=[1, 2]
    ),
    "permission_overwrites": _p(
        "array", "Overwrites with id, type, allow and deny.", items={"type": "object"}
    ),
    "default_auto_archive_duration": _p(
        "integer",
        "Default thread auto-archive minutes.",
        enum=[60, 1440, 4320, 10080],
    ),
    "default_thread_rate_limit_per_user": _p(
        "integer", "Default slowmode seconds for new threads."
    ),
    "available_tags": _p(
        "array",
        "Forum only: tag objects with name and emoji.",
        items={"type": "object"},
    ),
    "default_reaction_emoji": _p(
        "object", "Forum only: emoji_id or emoji_name shown on new posts."
    ),
    "default_sort_order": _p(
        "integer", "Forum only: 0 latest activity, 1 creation date."
    ),
    "default_forum_layout": _p("integer", "Forum only: 0 not set, 1 list, 2 gallery."),
}


_ROLE_PROPS = {
    "name": _p("string", "Role name, up to 100 characters."),
    "permissions": _p("string", "Permission bits as a string."),
    "color": _p("integer", "RGB color as an integer, 0 for none."),
    "colors": _p(
        "object", "Gradient colors: primary_color, secondary_color, tertiary_color."
    ),
    "hoist": _p("boolean", "Show members separately in the member list."),
    "icon": _p("string", "Role icon as a base64 data URI; needs boosted server."),
    "unicode_emoji": _p("string", "Unicode emoji shown as the role icon."),
    "mentionable": _p("boolean", "Anyone can mention this role."),
}


_AUTOMOD_PROPS = {
    "trigger_metadata": _p(
        "object", "Trigger settings such as keyword_filter, presets, mention limit."
    ),
    "actions": _p(
        "array",
        "Actions with type (1 block, 2 alert, 3 timeout) and metadata.",
        items={"type": "object"},
        minItems=1,
    ),
    "enabled": _p("boolean", "Whether the rule is on."),
    "exempt_roles": _p(
        "array",
        "Up to 20 role IDs the rule skips, from List roles.",
        items={"type": "string"},
    ),
    "exempt_channels": _p(
        "array",
        "Up to 50 channel IDs the rule skips, from List channels.",
        items={"type": "string"},
    ),
}


_WEBHOOK_MESSAGE_PROPS = {
    "webhook_id": _ref(_WEBHOOK_ID_RESOLVER, "Webhook, from List channel webhooks."),
    "webhook_token": _p(
        "string", "Last part of the webhook URL from Discord channel Integrations."
    ),
    "message_id": _p("string", "Message ID returned by Execute webhook."),
    "thread_id": _p("string", "Thread the message is in, if any."),
}


_APP = _p("string", "Application ID; leave empty to use the bot's own application.")
_COMMAND_GUILD = _ref(
    _GUILD_ID_RESOLVER, "Server for guild commands; leave empty for global commands."
)

_COMMAND_PROPS = {
    "type": _p(
        "integer", "1 slash command, 2 user menu, 3 message menu, 4 entry point."
    ),
    "description": _p("string", "Slash command description, 1 to 100 characters."),
    "name_localizations": _p(
        "object", 'Names keyed by locale, e.g. {"fr": "bonjour"}.'
    ),
    "description_localizations": _p("object", "Descriptions keyed by locale."),
    "options": _p(
        "array",
        "Up to 25 option objects with type, name, description.",
        items={"type": "object"},
    ),
    "default_member_permissions": _p(
        "string", "Permission bits needed to use it by default, as a string."
    ),
    "nsfw": _p("boolean", "Only usable in age-restricted channels."),
    "integration_types": _p(
        "array", "0 server install, 1 user install.", items={"type": "integer"}
    ),
    "contexts": _p(
        "array", "0 servers, 1 bot DMs, 2 private channels.", items={"type": "integer"}
    ),
    "handler": _p("integer", "Entry point only: 1 app handles it, 2 Discord launches."),
}


_LOBBY = _p("string", "Lobby ID, returned by Create lobby.")
_LOBBY_PROPS = {
    "metadata": _p("object", "String key/value pairs, up to 1000 characters total."),
    "members": _p(
        "array",
        "Up to 25 members with id, metadata and flags.",
        items={"type": "object"},
        maxItems=25,
    ),
    "idle_timeout_seconds": _p(
        "integer",
        "Seconds the lobby lives with no one connected.",
        minimum=5,
        maximum=604800,
    ),
}


CAPABILITIES = [
    {
        "capability_id": "discord.get_me",
        "provider": "discord",
        "description": "Get the bot's user object",
        "parameter_schema": {"type": "object"},
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "discord.list_guilds",
        "provider": "discord",
        "description": "List guilds (servers) the bot is in",
        "parameter_schema": {"type": "object"},
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "discord.list_channels",
        "provider": "discord",
        "description": "List channels in a guild",
        "parameter_schema": {
            "type": "object",
            "properties": {"guild_id": _GUILD_ID_RESOLVER},
            "required": ["guild_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "discord.get_channel",
        "provider": "discord",
        "description": "Fetch a channel by ID",
        "parameter_schema": {
            "type": "object",
            "properties": {"channel_id": _CHANNEL_ID_RESOLVER},
            "required": ["channel_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "discord.list_messages",
        "provider": "discord",
        "description": "List recent messages in a channel",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "channel_id": _CHANNEL_ID_RESOLVER,
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 50,
                },
                "before": {"type": "string"},
                "after": {"type": "string"},
                "around": {"type": "string"},
            },
            "required": ["channel_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "discord.send_message",
        "provider": "discord",
        "description": "Send a message to a channel",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "channel_id": _CHANNEL_ID_RESOLVER,
                "content": {"type": "string"},
                "embeds": {"type": "array"},
                "tts": {"type": "boolean"},
                "allowed_mentions": {"type": "object"},
                "message_reference": _p(
                    "object",
                    "Reply or forward: message_id and channel_id; type 1 forwards.",
                ),
                "poll": _p(
                    "object",
                    "Poll to attach: question, answers, duration in hours.",
                ),
                "sticker_ids": _p(
                    "array",
                    "Up to 3 sticker IDs, from List guild stickers.",
                    items={"type": "string"},
                    maxItems=3,
                ),
                "components": _p("array", "Message components such as buttons."),
                "flags": _p("integer", "Message flags bitfield, e.g. 4 hides embeds."),
            },
            "required": ["channel_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "discord.edit_message",
        "provider": "discord",
        "description": "Edit a message's content",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "channel_id": _CHANNEL_ID_RESOLVER,
                "message_id": {"type": "string"},
                "content": {"type": "string"},
                "embeds": {"type": "array"},
                "allowed_mentions": _p("object", "Which mentions in the content ping."),
                "components": _p("array", "Message components such as buttons."),
                "flags": _p("integer", "Message flags bitfield, e.g. 4 hides embeds."),
            },
            "required": ["channel_id", "message_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "discord.delete_message",
        "provider": "discord",
        "description": "Delete a message",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "channel_id": _CHANNEL_ID_RESOLVER,
                "message_id": {"type": "string"},
            },
            "required": ["channel_id", "message_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "discord.bulk_delete_messages",
        "provider": "discord",
        "description": "Delete 2-100 recent (<14d) messages in a channel",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "channel_id": _CHANNEL_ID_RESOLVER,
                "message_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "minItems": 2,
                    "maxItems": 100,
                },
            },
            "required": ["channel_id", "message_ids"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "discord.create_dm",
        "provider": "discord",
        "description": "Open a DM channel with a user",
        "parameter_schema": {
            "type": "object",
            "properties": {"recipient_id": {"type": "string"}},
            "required": ["recipient_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    # -- Reactions ------------------------------------------------------------
    {
        "capability_id": "discord.add_reaction",
        "provider": "discord",
        "description": "Add a reaction on a message on behalf of the bot",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "channel_id": _CHANNEL_ID_RESOLVER,
                "message_id": {"type": "string"},
                "emoji": {"type": "string"},
            },
            "required": ["channel_id", "message_id", "emoji"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "discord.remove_own_reaction",
        "provider": "discord",
        "description": "Remove the bot's own reaction from a message",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "channel_id": _CHANNEL_ID_RESOLVER,
                "message_id": {"type": "string"},
                "emoji": {"type": "string"},
            },
            "required": ["channel_id", "message_id", "emoji"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "discord.list_reactions",
        "provider": "discord",
        "description": "List users who reacted to a message with an emoji",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "channel_id": _CHANNEL_ID_RESOLVER,
                "message_id": {"type": "string"},
                "emoji": {"type": "string"},
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 25,
                },
                "after": {"type": "string"},
                "type": _p(
                    "integer",
                    "0 for normal reactions, 1 for super reactions.",
                    enum=[0, 1],
                ),
            },
            "required": ["channel_id", "message_id", "emoji"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    # -- Pins -----------------------------------------------------------------
    {
        "capability_id": "discord.list_pins",
        "provider": "discord",
        "description": "List pinned messages in a channel",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "channel_id": _CHANNEL_ID_RESOLVER,
                "before": _p(
                    "string", "ISO8601 time; returns pins made before it (pinned_at)."
                ),
                "limit": _p(
                    "integer",
                    "Maximum pins to return.",
                    minimum=1,
                    maximum=50,
                    default=50,
                ),
            },
            "required": ["channel_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "discord.pin_message",
        "provider": "discord",
        "description": "Pin a message in a channel",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "channel_id": _CHANNEL_ID_RESOLVER,
                "message_id": {"type": "string"},
                "reason": _REASON,
            },
            "required": ["channel_id", "message_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "discord.unpin_message",
        "provider": "discord",
        "description": "Unpin a message in a channel",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "channel_id": _CHANNEL_ID_RESOLVER,
                "message_id": {"type": "string"},
                "reason": _REASON,
            },
            "required": ["channel_id", "message_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    # -- Typing ---------------------------------------------------------------
    {
        "capability_id": "discord.trigger_typing",
        "provider": "discord",
        "description": "Show the bot's typing indicator in a channel",
        "parameter_schema": {
            "type": "object",
            "properties": {"channel_id": _CHANNEL_ID_RESOLVER},
            "required": ["channel_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    # -- Threads --------------------------------------------------------------
    {
        "capability_id": "discord.create_thread_from_message",
        "provider": "discord",
        "description": "Start a thread anchored to an existing message",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "channel_id": _CHANNEL_ID_RESOLVER,
                "message_id": {"type": "string"},
                "name": {"type": "string"},
                "auto_archive_duration": {
                    "type": "integer",
                    "enum": [60, 1440, 4320, 10080],
                },
            },
            "required": ["channel_id", "message_id", "name"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "discord.create_thread",
        "provider": "discord",
        "description": "Start a standalone thread (including forum/media posts)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "channel_id": _CHANNEL_ID_RESOLVER,
                "name": {"type": "string"},
                "type": {"type": "integer"},
                "auto_archive_duration": {
                    "type": "integer",
                    "enum": [60, 1440, 4320, 10080],
                },
                "message": {"type": "object"},
            },
            "required": ["channel_id", "name"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "discord.join_thread",
        "provider": "discord",
        "description": "Join a thread as the bot",
        "parameter_schema": {
            "type": "object",
            "properties": {"channel_id": _CHANNEL_ID_RESOLVER},
            "required": ["channel_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "discord.leave_thread",
        "provider": "discord",
        "description": "Leave a thread as the bot",
        "parameter_schema": {
            "type": "object",
            "properties": {"channel_id": _CHANNEL_ID_RESOLVER},
            "required": ["channel_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "discord.list_thread_members",
        "provider": "discord",
        "description": "List members of a thread",
        "parameter_schema": {
            "type": "object",
            "properties": {"channel_id": _CHANNEL_ID_RESOLVER},
            "required": ["channel_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "discord.list_active_threads",
        "provider": "discord",
        "description": "List active threads in a guild",
        "parameter_schema": {
            "type": "object",
            "properties": {"guild_id": _GUILD_ID_RESOLVER},
            "required": ["guild_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "discord.list_archived_threads",
        "provider": "discord",
        "description": "List public or private archived threads in a channel",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "channel_id": _CHANNEL_ID_RESOLVER,
                "visibility": {
                    "type": "string",
                    "enum": ["public", "private"],
                    "default": "public",
                },
                "before": {"type": "string"},
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                },
            },
            "required": ["channel_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    # -- Members / roles ------------------------------------------------------
    {
        "capability_id": "discord.list_members",
        "provider": "discord",
        "description": "List members of a guild (paginated)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "guild_id": _GUILD_ID_RESOLVER,
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 1000,
                    "default": 100,
                },
                "after": {"type": "string"},
            },
            "required": ["guild_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "discord.get_member",
        "provider": "discord",
        "description": "Get a single guild member",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "guild_id": _GUILD_ID_RESOLVER,
                "user_id": _USER_ID_RESOLVER,
            },
            "required": ["guild_id", "user_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "discord.list_roles",
        "provider": "discord",
        "description": "List roles in a guild",
        "parameter_schema": {
            "type": "object",
            "properties": {"guild_id": _GUILD_ID_RESOLVER},
            "required": ["guild_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "discord.add_role",
        "provider": "discord",
        "description": "Add a role to a guild member",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "guild_id": _GUILD_ID_RESOLVER,
                "user_id": _USER_ID_RESOLVER,
                "role_id": _ROLE_ID_RESOLVER,
            },
            "required": ["guild_id", "user_id", "role_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "discord.remove_role",
        "provider": "discord",
        "description": "Remove a role from a guild member",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "guild_id": _GUILD_ID_RESOLVER,
                "user_id": _USER_ID_RESOLVER,
                "role_id": _ROLE_ID_RESOLVER,
            },
            "required": ["guild_id", "user_id", "role_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "discord.modify_self_member",
        "provider": "discord",
        "description": "Modify the bot's own nickname/avatar in a guild",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "guild_id": _GUILD_ID_RESOLVER,
                "nick": {"type": "string"},
                "avatar": {"type": "string"},
                "banner": _p(
                    "string", "Server banner as a base64 data URI; empty clears."
                ),
                "bio": _p("string", "Server profile bio; empty clears.", maxLength=190),
            },
            "required": ["guild_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    # -- Emojis ---------------------------------------------------------------
    {
        "capability_id": "discord.list_emojis",
        "provider": "discord",
        "description": "List custom emojis in a guild",
        "parameter_schema": {
            "type": "object",
            "properties": {"guild_id": _GUILD_ID_RESOLVER},
            "required": ["guild_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    # -- Scheduled events -----------------------------------------------------
    {
        "capability_id": "discord.list_scheduled_events",
        "provider": "discord",
        "description": "List scheduled events in a guild",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "guild_id": _GUILD_ID_RESOLVER,
                "with_user_count": {"type": "boolean"},
            },
            "required": ["guild_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "discord.get_scheduled_event",
        "provider": "discord",
        "description": "Get a scheduled event by ID",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "guild_id": _GUILD_ID_RESOLVER,
                "event_id": _EVENT_ID_RESOLVER,
            },
            "required": ["guild_id", "event_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "discord.create_scheduled_event",
        "provider": "discord",
        "description": "Create a scheduled event in a guild",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "guild_id": _GUILD_ID_RESOLVER,
                "name": {"type": "string"},
                "scheduled_start_time": {"type": "string"},
                "entity_type": {"type": "integer", "enum": [1, 2, 3]},
                "channel_id": _CHANNEL_ID_RESOLVER,
                "scheduled_end_time": {"type": "string"},
                "description": {"type": "string"},
                "entity_metadata": {"type": "object"},
                "privacy_level": {"type": "integer", "default": 2},
                "image": _p("string", "Cover image as a base64 data URI."),
                "recurrence_rule": _p(
                    "object", "Repeat rule: start, frequency, interval, by_weekday."
                ),
                "reason": _REASON,
            },
            "required": [
                "guild_id",
                "name",
                "scheduled_start_time",
                "entity_type",
            ],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "discord.modify_scheduled_event",
        "provider": "discord",
        "description": "Modify a scheduled event",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "guild_id": _GUILD_ID_RESOLVER,
                "event_id": _EVENT_ID_RESOLVER,
                "name": {"type": "string"},
                "scheduled_start_time": {"type": "string"},
                "status": {"type": "integer"},
                "description": {"type": "string"},
                "channel_id": _p(
                    "string", "Stage or voice channel ID; empty string for external."
                ),
                "entity_type": _p(
                    "integer", "1 stage, 2 voice, 3 external.", enum=[1, 2, 3]
                ),
                "entity_metadata": _p(
                    "object", "External only: location of the event."
                ),
                "scheduled_end_time": _p(
                    "string", "ISO8601 end time; empty string clears it."
                ),
                "privacy_level": _p("integer", "2 for server only.", enum=[2]),
                "image": _p("string", "Cover image as a base64 data URI."),
                "recurrence_rule": _p(
                    "object", "Repeat rule: start, frequency, interval, by_weekday."
                ),
                "reason": _REASON,
            },
            "required": ["guild_id", "event_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "discord.delete_scheduled_event",
        "provider": "discord",
        "description": "Delete a scheduled event",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "guild_id": _GUILD_ID_RESOLVER,
                "event_id": _EVENT_ID_RESOLVER,
                "reason": _REASON,
            },
            "required": ["guild_id", "event_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    # -- Webhooks -------------------------------------------------------------
    {
        "capability_id": "discord.list_channel_webhooks",
        "provider": "discord",
        "description": "List webhooks attached to a channel",
        "parameter_schema": {
            "type": "object",
            "properties": {"channel_id": _CHANNEL_ID_RESOLVER},
            "required": ["channel_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "discord.create_webhook",
        "provider": "discord",
        "description": "Create an incoming webhook on a channel",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "channel_id": _CHANNEL_ID_RESOLVER,
                "name": {"type": "string"},
                "avatar": {"type": "string"},
            },
            "required": ["channel_id", "name"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "discord.delete_webhook",
        "provider": "discord",
        "description": "Delete a webhook by ID",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "webhook_id": _WEBHOOK_ID_RESOLVER,
                "reason": _REASON,
            },
            "required": ["webhook_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    {
        "capability_id": "discord.execute_webhook",
        "provider": "discord",
        "description": "Send a message via an incoming webhook",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "webhook_id": _WEBHOOK_ID_RESOLVER,
                "webhook_token": _p(
                    "string",
                    "Last part of the webhook URL from Discord channel Integrations.",
                ),
                "content": {"type": "string"},
                "embeds": {"type": "array"},
                "username": {"type": "string"},
                "avatar_url": {"type": "string"},
                "tts": {"type": "boolean"},
                "allowed_mentions": {"type": "object"},
                "thread_id": _p(
                    "string", "Post into this thread of the webhook's channel."
                ),
                "thread_name": _p(
                    "string",
                    "Forum or media channel only: create a post with this name.",
                ),
                "applied_tags": _p(
                    "array",
                    "Forum only: tag IDs for the new post, from Get channel.",
                    items={"type": "string"},
                ),
                "components": _p("array", "Message components such as buttons."),
                "poll": _p(
                    "object", "Poll to attach: question, answers, duration in hours."
                ),
                "flags": _p("integer", "Message flags bitfield, e.g. 4 hides embeds."),
            },
            "required": ["webhook_id", "webhook_token"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
        "destructive": True,
    },
    # -- Messages (extended) --------------------------------------------------
    _cap(
        "discord.get_message",
        "Get a single message by ID",
        {"channel_id": _CHANNEL, "message_id": _MESSAGE},
        ("channel_id", "message_id"),
    ),
    _cap(
        "discord.search_guild_messages",
        "Search messages across a server",
        {
            "guild_id": _GUILD,
            "content": _p("string", "Text to search for.", maxLength=1024),
            "author_id": _p(
                "array", "Only messages by these user IDs.", items={"type": "string"}
            ),
            "author_type": _p(
                "array",
                "Only these author kinds: user, bot or webhook.",
                items={"type": "string"},
            ),
            "channel_id": _p(
                "array",
                "Only messages in these channel IDs, from List channels.",
                items={"type": "string"},
            ),
            "mentions": _p(
                "array",
                "Only messages mentioning these user IDs.",
                items={"type": "string"},
            ),
            "has": _p(
                "array",
                "Only messages containing these, e.g. image, file, link, poll.",
                items={"type": "string"},
            ),
            "embed_type": _p(
                "array",
                "Only these embed types, e.g. image, video.",
                items={"type": "string"},
            ),
            "link_hostname": _p(
                "array",
                "Only messages linking these hostnames.",
                items={"type": "string"},
            ),
            "attachment_extension": _p(
                "array",
                "Only attachments with these extensions.",
                items={"type": "string"},
            ),
            "attachment_filename": _p(
                "array",
                "Only attachments with these file names (e.g. report.pdf).",
                items={"type": "string"},
                maxItems=100,
            ),
            "embed_provider": _p(
                "array",
                "Only embeds from these providers, case-sensitive (e.g. Tenor).",
                items={"type": "string"},
                maxItems=100,
            ),
            "mentions_role_id": _p(
                "array",
                "Only messages mentioning these role IDs, from List roles.",
                items={"type": "string"},
                maxItems=100,
            ),
            "replied_to_user_id": _p(
                "array",
                "Only replies to messages by these user IDs.",
                items={"type": "string"},
                maxItems=100,
            ),
            "replied_to_message_id": _p(
                "array",
                "Only replies to these message IDs, from List messages.",
                items={"type": "string"},
                maxItems=100,
            ),
            "slop": _p(
                "integer",
                "Words allowed between matched search terms, 0 to 100 (default 2).",
                minimum=0,
                maximum=100,
            ),
            "mention_everyone": _p(
                "boolean", "Filter on whether @everyone is mentioned."
            ),
            "pinned": _p("boolean", "Filter on whether messages are pinned."),
            "include_nsfw": _p("boolean", "Include age-restricted channels."),
            "max_id": _p("string", "Only messages before this message ID."),
            "min_id": _p("string", "Only messages after this message ID."),
            "sort_by": _p(
                "string",
                "Sort by timestamp or relevance.",
                enum=["timestamp", "relevance"],
            ),
            "sort_order": _p(
                "string",
                "asc for oldest first, desc for newest first (default).",
                enum=["asc", "desc"],
            ),
            "limit": _p(
                "integer", "Results per page.", minimum=1, maximum=25, default=25
            ),
            "offset": _p(
                "integer",
                "Number of results to skip for paging.",
                minimum=0,
                maximum=9975,
            ),
        },
        ("guild_id",),
    ),
    _cap(
        "discord.crosspost_message",
        "Publish an announcement-channel message to following channels",
        {"channel_id": _CHANNEL, "message_id": _MESSAGE},
        ("channel_id", "message_id"),
        destructive=True,
    ),
    _cap(
        "discord.remove_user_reaction",
        "Remove another user's reaction from a message",
        {
            "channel_id": _CHANNEL,
            "message_id": _MESSAGE,
            "emoji": _EMOJI_PARAM,
            "user_id": _p(
                "string", "User whose reaction to remove, from List reactions."
            ),
        },
        ("channel_id", "message_id", "emoji", "user_id"),
        destructive=True,
    ),
    _cap(
        "discord.remove_all_reactions",
        "Remove all reactions from a message, or all for one emoji",
        {
            "channel_id": _CHANNEL,
            "message_id": _MESSAGE,
            "emoji": _p(
                "string", "Only clear this emoji; leave empty to clear every reaction."
            ),
        },
        ("channel_id", "message_id"),
        destructive=True,
    ),
    _cap(
        "discord.list_poll_answer_voters",
        "List users who voted for a poll answer",
        {
            "channel_id": _CHANNEL,
            "message_id": _p("string", "Message ID of the poll, from List messages."),
            "answer_id": _p("string", "Answer ID, from the poll's answers list."),
            "after": _p("string", "Return voters after this user ID."),
            "limit": _LIMIT_100,
        },
        ("channel_id", "message_id", "answer_id"),
    ),
    _cap(
        "discord.end_poll",
        "End a poll the bot created now",
        {
            "channel_id": _CHANNEL,
            "message_id": _p("string", "Message ID of the poll, from List messages."),
        },
        ("channel_id", "message_id"),
        destructive=True,
    ),
    # -- Channel management ---------------------------------------------------
    _cap(
        "discord.create_channel",
        "Create a channel or category in a server",
        {
            "guild_id": _GUILD,
            "name": _p("string", "Channel name, 1 to 100 characters."),
            **_CHANNEL_PROPS,
            "reason": _REASON,
        },
        ("guild_id", "name"),
        destructive=True,
    ),
    _cap(
        "discord.modify_channel",
        "Update a channel's or thread's settings",
        {
            "channel_id": _CHANNEL,
            "name": _p("string", "1 to 100 characters (e.g. release-notes)."),
            **_CHANNEL_PROPS,
            "archived": _p("boolean", "Thread only: archive or unarchive it."),
            "auto_archive_duration": _p(
                "integer",
                "Thread only: minutes of inactivity before it archives.",
                enum=[60, 1440, 4320, 10080],
            ),
            "locked": _p("boolean", "Thread only: only moderators can unarchive."),
            "invitable": _p(
                "boolean", "Private thread only: members can invite others."
            ),
            "applied_tags": _p(
                "array",
                "Forum post only: tag IDs from the forum's available_tags.",
                items={"type": "string"},
            ),
            "flags": _p("integer", "Channel flags bitfield, e.g. 2 pins a forum post."),
            "reason": _REASON,
        },
        ("channel_id",),
        destructive=True,
    ),
    _cap(
        "discord.delete_channel",
        "Delete a channel, or close a thread",
        {"channel_id": _CHANNEL, "reason": _REASON, "confirm": _CONFIRM},
        ("channel_id", "confirm"),
        destructive=True,
    ),
    _cap(
        "discord.modify_channel_positions",
        "Reorder channels in a server",
        {
            "guild_id": _GUILD,
            "positions": _p(
                "array",
                "Items of id, position, parent_id and lock_permissions.",
                items={"type": "object"},
                minItems=1,
            ),
            "reason": _REASON,
        },
        ("guild_id", "positions"),
        destructive=True,
    ),
    _cap(
        "discord.edit_channel_permissions",
        "Set a role or member permission overwrite on a channel",
        {
            "channel_id": _CHANNEL,
            "overwrite_id": _p(
                "string", "Role ID from List roles, or user ID from List members."
            ),
            "type": _p("integer", "0 for a role, 1 for a member.", enum=[0, 1]),
            "allow": _p("string", "Permission bits to allow, as a string."),
            "deny": _p("string", "Permission bits to deny, as a string."),
            "reason": _REASON,
        },
        ("channel_id", "overwrite_id", "type"),
        destructive=True,
    ),
    _cap(
        "discord.delete_channel_permission",
        "Remove a permission overwrite from a channel",
        {
            "channel_id": _CHANNEL,
            "overwrite_id": _p(
                "string", "Role or user ID of the overwrite, from Get channel."
            ),
            "reason": _REASON,
        },
        ("channel_id", "overwrite_id"),
        destructive=True,
    ),
    _cap(
        "discord.list_channel_invites",
        "List invites for a channel",
        {"channel_id": _CHANNEL},
        ("channel_id",),
    ),
    _cap(
        "discord.create_channel_invite",
        "Create an invite link for a channel",
        {
            "channel_id": _CHANNEL,
            "max_age": _p(
                "integer",
                "Seconds until it expires, 0 for never.",
                minimum=0,
                maximum=604800,
            ),
            "max_uses": _p(
                "integer",
                "Number of uses allowed, 0 for unlimited.",
                minimum=0,
                maximum=100,
            ),
            "temporary": _p("boolean", "Kick invited users when they disconnect."),
            "unique": _p(
                "boolean", "Always create a new invite instead of reusing one."
            ),
            "target_type": _p(
                "integer", "1 for a stream, 2 for an embedded activity.", enum=[1, 2]
            ),
            "target_user_id": _p(
                "string", "User whose stream to show, for target_type 1."
            ),
            "target_application_id": _p(
                "string", "Activity application ID, for target_type 2."
            ),
            "role_ids": _p(
                "array",
                "Role IDs given on join, from List roles.",
                items={"type": "string"},
            ),
            "target_user_ids": _p(
                "array",
                "Only these user IDs can see and accept the invite, from List members.",
                items={"type": "string"},
                maxItems=1000,
            ),
            "reason": _REASON,
        },
        ("channel_id",),
        destructive=True,
    ),
    _cap(
        "discord.follow_announcement_channel",
        "Follow an announcement channel into another channel",
        {
            "channel_id": _ref(
                _CHANNEL_ID_RESOLVER,
                "Announcement channel to follow, from List channels.",
            ),
            "webhook_channel_id": _p(
                "string", "Channel that receives the posts, from List channels."
            ),
            "reason": _REASON,
        },
        ("channel_id", "webhook_channel_id"),
        destructive=True,
    ),
    _cap(
        "discord.set_voice_channel_status",
        "Set or clear the status text of a voice channel",
        {
            "channel_id": _ref(
                _CHANNEL_ID_RESOLVER, "Voice channel, from List channels."
            ),
            "status": _p("string", "Status text; leave empty to clear.", maxLength=500),
            "reason": _REASON,
        },
        ("channel_id",),
        destructive=True,
    ),
    # -- Thread members -------------------------------------------------------
    _cap(
        "discord.get_thread_member",
        "Get one member of a thread",
        {
            "channel_id": _ref(
                _CHANNEL_ID_RESOLVER, "Thread ID, from List active threads."
            ),
            "user_id": _p("string", "User ID, from List thread members."),
            "with_member": _p("boolean", "Include the server member object."),
        },
        ("channel_id", "user_id"),
    ),
    _cap(
        "discord.add_thread_member",
        "Add a user to a thread",
        {
            "channel_id": _ref(
                _CHANNEL_ID_RESOLVER, "Thread ID, from List active threads."
            ),
            "user_id": _ref(_USER_ID_RESOLVER, "User to add, from List members."),
        },
        ("channel_id", "user_id"),
        destructive=True,
    ),
    _cap(
        "discord.remove_thread_member",
        "Remove a user from a thread",
        {
            "channel_id": _ref(
                _CHANNEL_ID_RESOLVER, "Thread ID, from List active threads."
            ),
            "user_id": _p("string", "User to remove, from List thread members."),
        },
        ("channel_id", "user_id"),
        destructive=True,
    ),
    _cap(
        "discord.list_joined_private_archived_threads",
        "List archived private threads the bot has joined",
        {
            "channel_id": _CHANNEL,
            "before": _p("string", "Return threads before this thread ID."),
            "limit": _LIMIT_100,
        },
        ("channel_id",),
    ),
    # -- Guild ----------------------------------------------------------------
    _cap(
        "discord.get_guild",
        "Get a server's settings, roles and member counts",
        {
            "guild_id": _GUILD,
            "with_counts": _p(
                "boolean", "Include approximate member and online counts."
            ),
        },
        ("guild_id",),
    ),
    _cap(
        "discord.get_guild_preview",
        "Get the public preview of a discoverable server",
        {
            "guild_id": _p(
                "string", "Server ID; the bot need not be a member if discoverable."
            )
        },
        ("guild_id",),
    ),
    _cap(
        "discord.modify_guild",
        "Update a server's settings",
        {
            "guild_id": _GUILD,
            "name": _p("string", "New server name, 2 to 100 characters."),
            "description": _p("string", "Server description for discovery."),
            "verification_level": _p(
                "integer", "0 none to 4 very high.", minimum=0, maximum=4
            ),
            "default_message_notifications": _p(
                "integer", "0 all messages, 1 mentions only.", enum=[0, 1]
            ),
            "explicit_content_filter": _p(
                "integer", "0 off, 1 members without roles, 2 everyone.", enum=[0, 1, 2]
            ),
            "afk_channel_id": _p("string", "AFK voice channel ID, from List channels."),
            "afk_timeout": _p(
                "integer",
                "Seconds idle before moving to the AFK channel (e.g. 300).",
                enum=[60, 300, 900, 1800, 3600],
            ),
            "icon": _p("string", "Icon as a base64 data URI."),
            "splash": _p("string", "Invite splash as a base64 data URI."),
            "discovery_splash": _p("string", "Discovery splash as a base64 data URI."),
            "banner": _p("string", "Banner as a base64 data URI."),
            "system_channel_id": _p(
                "string", "Channel for system messages, from List channels."
            ),
            "system_channel_flags": _p(
                "integer",
                "Bits that hide system messages; 1 join, 2 boost, 4 setup tips.",
            ),
            "rules_channel_id": _p("string", "Rules channel ID, from List channels."),
            "public_updates_channel_id": _p(
                "string", "Community updates channel ID, from List channels."
            ),
            "safety_alerts_channel_id": _p(
                "string", "Safety alerts channel ID, from List channels."
            ),
            "preferred_locale": _p("string", "Locale code such as en-US."),
            "features": _p(
                "array",
                "Mutable feature flags, e.g. COMMUNITY, INVITES_DISABLED.",
                items={"type": "string"},
            ),
            "premium_progress_bar_enabled": _p(
                "boolean", "Show the boost progress bar."
            ),
            "reason": _REASON,
        },
        ("guild_id",),
        destructive=True,
    ),
    _cap(
        "discord.leave_guild",
        "Make the bot leave a server",
        {"guild_id": _GUILD, "confirm": _CONFIRM},
        ("guild_id", "confirm"),
        destructive=True,
    ),
    _cap(
        "discord.get_audit_log",
        "Read a server's audit log",
        {
            "guild_id": _GUILD,
            "user_id": _ref(
                _USER_ID_RESOLVER, "Only actions by this user, from List members."
            ),
            "action_type": _p("integer", "Only this audit log event type number."),
            "before": _p("string", "Entries before this entry ID."),
            "after": _p("string", "Entries after this entry ID."),
            "limit": _LIMIT_100,
        },
        ("guild_id",),
    ),
    _cap(
        "discord.list_guild_voice_regions",
        "List voice regions available to a server",
        {"guild_id": _GUILD},
        ("guild_id",),
    ),
    _cap("discord.list_voice_regions", "List all Discord voice regions"),
    _cap(
        "discord.get_prune_count",
        "Count members a prune would remove",
        {
            "guild_id": _GUILD,
            "days": _p(
                "integer", "Days of inactivity, 1 to 30.", minimum=1, maximum=30
            ),
            "include_roles": _p(
                "array",
                "Also prune members with these role IDs, from List roles.",
                items={"type": "string"},
            ),
        },
        ("guild_id",),
    ),
    _cap(
        "discord.begin_prune",
        "Kick inactive members from a server",
        {
            "guild_id": _GUILD,
            "days": _p(
                "integer", "Days of inactivity, 1 to 30.", minimum=1, maximum=30
            ),
            "compute_prune_count": _p(
                "boolean", "Return the number pruned; turn off for large servers."
            ),
            "include_roles": _p(
                "array",
                "Also prune members with these role IDs, from List roles.",
                items={"type": "string"},
            ),
            "reason": _REASON,
            "confirm": _CONFIRM,
        },
        ("guild_id", "confirm"),
        destructive=True,
    ),
    _cap(
        "discord.list_guild_invites",
        "List all invites in a server",
        {"guild_id": _GUILD},
        ("guild_id",),
    ),
    _cap(
        "discord.list_integrations",
        "List a server's integrations",
        {"guild_id": _GUILD},
        ("guild_id",),
    ),
    _cap(
        "discord.delete_integration",
        "Remove an integration from a server",
        {
            "guild_id": _GUILD,
            "integration_id": _ref(
                _INTEGRATION_ID_RESOLVER, "Integration ID, from List integrations."
            ),
            "reason": _REASON,
        },
        ("guild_id", "integration_id"),
        destructive=True,
    ),
    _cap(
        "discord.get_widget_settings",
        "Get a server's widget settings",
        {"guild_id": _GUILD},
        ("guild_id",),
    ),
    _cap(
        "discord.modify_widget",
        "Turn a server's widget on or off",
        {
            "guild_id": _GUILD,
            "enabled": _p("boolean", "Whether the widget is on."),
            "channel_id": _p(
                "string", "Invite channel for the widget; empty string clears it."
            ),
            "reason": _REASON,
        },
        ("guild_id",),
        destructive=True,
    ),
    _cap(
        "discord.get_widget",
        "Get a server's public widget data",
        {"guild_id": _GUILD},
        ("guild_id",),
    ),
    _cap(
        "discord.get_vanity_url",
        "Get a server's vanity invite code",
        {"guild_id": _GUILD},
        ("guild_id",),
    ),
    _cap(
        "discord.get_welcome_screen",
        "Get a server's welcome screen",
        {"guild_id": _GUILD},
        ("guild_id",),
    ),
    _cap(
        "discord.modify_welcome_screen",
        "Update a server's welcome screen",
        {
            "guild_id": _GUILD,
            "enabled": _p("boolean", "Whether the welcome screen is on."),
            "welcome_channels": _p(
                "array",
                "Up to 5 items of channel_id, description, emoji_id, emoji_name.",
                items={"type": "object"},
                maxItems=5,
            ),
            "description": _p("string", "Server description shown on the screen."),
            "reason": _REASON,
        },
        ("guild_id",),
        destructive=True,
    ),
    _cap(
        "discord.get_onboarding",
        "Get a server's onboarding prompts and defaults",
        {"guild_id": _GUILD},
        ("guild_id",),
    ),
    _cap(
        "discord.modify_onboarding",
        "Replace a server's onboarding configuration",
        {
            "guild_id": _GUILD,
            "prompts": _p(
                "array",
                "Prompt objects; replaces all prompts. Shape from Get onboarding.",
                items={"type": "object"},
            ),
            "default_channel_ids": _p(
                "array",
                "Channels members join by default, from List channels.",
                items={"type": "string"},
            ),
            "enabled": _p("boolean", "Whether onboarding is on."),
            "mode": _p("integer", "0 default, 1 advanced.", enum=[0, 1]),
            "reason": _REASON,
        },
        ("guild_id",),
        destructive=True,
    ),
    _cap(
        "discord.modify_incident_actions",
        "Pause invites or DMs in a server during a raid",
        {
            "guild_id": _GUILD,
            "invites_disabled_until": _p(
                "string",
                "ISO8601 time invites resume, up to 24h; empty string resumes.",
            ),
            "dms_disabled_until": _p(
                "string", "ISO8601 time DMs resume, up to 24h; empty string resumes."
            ),
        },
        ("guild_id",),
        destructive=True,
    ),
    _cap(
        "discord.get_voice_state",
        "Get a user's voice state in a server",
        {
            "guild_id": _GUILD,
            "user_id": _ref(
                _USER_ID_RESOLVER, "User ID from List members; leave empty for the bot."
            ),
        },
        ("guild_id",),
    ),
    _cap(
        "discord.modify_voice_state",
        "Move a user to the stage audience or speakers",
        {
            "guild_id": _GUILD,
            "user_id": _ref(
                _USER_ID_RESOLVER, "User ID from List members; leave empty for the bot."
            ),
            "channel_id": _ref(
                _CHANNEL_ID_RESOLVER,
                "Stage channel the user is in, from List channels.",
            ),
            "suppress": _p("boolean", "True moves them to the audience."),
            "request_to_speak_timestamp": _p(
                "string", "Bot only: ISO8601 time to request to speak; empty clears."
            ),
        },
        ("guild_id",),
        destructive=True,
    ),
    # -- Guild templates ------------------------------------------------------
    _cap(
        "discord.get_guild_template",
        "Get a server template by code",
        {"template_code": _p("string", "Template code, from a discord.new link.")},
        ("template_code",),
    ),
    _cap(
        "discord.list_guild_templates",
        "List a server's templates",
        {"guild_id": _GUILD},
        ("guild_id",),
    ),
    _cap(
        "discord.create_guild_template",
        "Create a template from a server",
        {
            "guild_id": _GUILD,
            "name": _p("string", "Template name, 1 to 100 characters."),
            "description": _p("string", "Template description, up to 120 characters."),
        },
        ("guild_id", "name"),
        destructive=True,
    ),
    _cap(
        "discord.sync_guild_template",
        "Update a template to the server's current state",
        {
            "guild_id": _GUILD,
            "template_code": _ref(
                _TEMPLATE_CODE_RESOLVER, "Template code, from List guild templates."
            ),
        },
        ("guild_id", "template_code"),
        destructive=True,
    ),
    _cap(
        "discord.modify_guild_template",
        "Rename or redescribe a server template",
        {
            "guild_id": _GUILD,
            "template_code": _ref(
                _TEMPLATE_CODE_RESOLVER, "Template code, from List guild templates."
            ),
            "name": _p("string", "1 to 100 characters (e.g. Community starter)."),
            "description": _p("string", "Up to 120 characters; empty clears."),
        },
        ("guild_id", "template_code"),
        destructive=True,
    ),
    _cap(
        "discord.delete_guild_template",
        "Delete a server template",
        {
            "guild_id": _GUILD,
            "template_code": _ref(
                _TEMPLATE_CODE_RESOLVER, "Template code, from List guild templates."
            ),
            "confirm": _CONFIRM,
        },
        ("guild_id", "template_code", "confirm"),
        destructive=True,
    ),
    # -- Member moderation ----------------------------------------------------
    _cap(
        "discord.search_members",
        "Search server members by username or nickname prefix",
        {
            "guild_id": _GUILD,
            "query": _p("string", "Start of a username or nickname to match."),
            "limit": _p(
                "integer", "Maximum members to return.", minimum=1, maximum=1000
            ),
        },
        ("guild_id", "query"),
    ),
    _cap(
        "discord.modify_member",
        "Change a member's nickname, roles, voice or timeout",
        {
            "guild_id": _GUILD,
            "user_id": _ref(_USER_ID_RESOLVER, "Member to change, from List members."),
            "nick": _p("string", "New nickname; empty string resets it."),
            "roles": _p(
                "array",
                "Full list of role IDs to set, from List roles.",
                items={"type": "string"},
            ),
            "mute": _p("boolean", "Server-mute in voice."),
            "deaf": _p("boolean", "Server-deafen in voice."),
            "channel_id": _p(
                "string", "Voice channel to move them to; empty string disconnects."
            ),
            "communication_disabled_until": _p(
                "string",
                "ISO8601 time the timeout ends, up to 28 days; empty removes it.",
            ),
            "flags": _p("integer", "Member flags; 4 lets them skip verification."),
            "reason": _REASON,
        },
        ("guild_id", "user_id"),
        destructive=True,
    ),
    _cap(
        "discord.kick_member",
        "Kick a member from a server",
        {
            "guild_id": _GUILD,
            "user_id": _ref(_USER_ID_RESOLVER, "Member to kick, from List members."),
            "reason": _REASON,
            "confirm": _CONFIRM,
        },
        ("guild_id", "user_id", "confirm"),
        destructive=True,
    ),
    _cap(
        "discord.list_bans",
        "List banned users in a server",
        {
            "guild_id": _GUILD,
            "limit": _p("integer", "Maximum bans to return.", minimum=1, maximum=1000),
            "before": _p("string", "Bans for user IDs before this one."),
            "after": _p("string", "Bans for user IDs after this one."),
        },
        ("guild_id",),
    ),
    _cap(
        "discord.get_ban",
        "Get the ban for one user",
        {
            "guild_id": _GUILD,
            "user_id": _ref(_BANNED_USER_RESOLVER, "Banned user, from List bans."),
        },
        ("guild_id", "user_id"),
    ),
    _cap(
        "discord.ban_member",
        "Ban a user from a server",
        {
            "guild_id": _GUILD,
            "user_id": _ref(_USER_ID_RESOLVER, "User to ban, from List members."),
            "delete_message_seconds": _p(
                "integer",
                "Delete their messages from this many past seconds, up to 7 days.",
                minimum=0,
                maximum=604800,
            ),
            "reason": _REASON,
            "confirm": _CONFIRM,
        },
        ("guild_id", "user_id", "confirm"),
        destructive=True,
    ),
    _cap(
        "discord.unban_member",
        "Remove a user's ban",
        {
            "guild_id": _GUILD,
            "user_id": _ref(_BANNED_USER_RESOLVER, "Banned user, from List bans."),
            "reason": _REASON,
            "confirm": _CONFIRM,
        },
        ("guild_id", "user_id", "confirm"),
        destructive=True,
    ),
    _cap(
        "discord.bulk_ban",
        "Ban up to 200 users at once",
        {
            "guild_id": _GUILD,
            "user_ids": _p(
                "array",
                "User IDs to ban, from List members.",
                items={"type": "string"},
                minItems=1,
                maxItems=200,
            ),
            "delete_message_seconds": _p(
                "integer",
                "Delete their messages from this many past seconds, up to 7 days.",
                minimum=0,
                maximum=604800,
            ),
            "reason": _REASON,
            "confirm": _CONFIRM,
        },
        ("guild_id", "user_ids", "confirm"),
        destructive=True,
    ),
    # -- Roles ----------------------------------------------------------------
    _cap(
        "discord.get_role",
        "Get one role",
        {
            "guild_id": _GUILD,
            "role_id": _ref(_ROLE_ID_RESOLVER, "Role, from List roles."),
        },
        ("guild_id", "role_id"),
    ),
    _cap(
        "discord.create_role",
        "Create a role in a server",
        {"guild_id": _GUILD, **_ROLE_PROPS, "reason": _REASON},
        ("guild_id",),
        destructive=True,
    ),
    _cap(
        "discord.modify_role",
        "Update a role's name, color, permissions or icon",
        {
            "guild_id": _GUILD,
            "role_id": _ref(_ROLE_ID_RESOLVER, "Role, from List roles."),
            **_ROLE_PROPS,
            "reason": _REASON,
        },
        ("guild_id", "role_id"),
        destructive=True,
    ),
    _cap(
        "discord.delete_role",
        "Delete a role",
        {
            "guild_id": _GUILD,
            "role_id": _ref(_ROLE_ID_RESOLVER, "Role, from List roles."),
            "reason": _REASON,
            "confirm": _CONFIRM,
        },
        ("guild_id", "role_id", "confirm"),
        destructive=True,
    ),
    _cap(
        "discord.modify_role_positions",
        "Reorder roles in a server",
        {
            "guild_id": _GUILD,
            "positions": _p(
                "array",
                "Items of id and position; role IDs from List roles.",
                items={"type": "object"},
                minItems=1,
            ),
            "reason": _REASON,
        },
        ("guild_id", "positions"),
        destructive=True,
    ),
    _cap(
        "discord.get_role_member_counts",
        "Count members in each role",
        {"guild_id": _GUILD},
        ("guild_id",),
    ),
    # -- Emoji ----------------------------------------------------------------
    _cap(
        "discord.get_emoji",
        "Get one custom emoji",
        {
            "guild_id": _GUILD,
            "emoji_id": _ref(_EMOJI_ID_RESOLVER, "Emoji, from List emojis."),
        },
        ("guild_id", "emoji_id"),
    ),
    _cap(
        "discord.create_emoji",
        "Upload a custom emoji to a server",
        {
            "guild_id": _GUILD,
            "name": _p("string", "Emoji name, 2 to 32 letters, digits or underscores."),
            "image": _p("string", "Image as a base64 data URI, up to 256 KB."),
            "roles": _p(
                "array",
                "Only these role IDs can use it, from List roles.",
                items={"type": "string"},
            ),
            "reason": _REASON,
        },
        ("guild_id", "name", "image"),
        destructive=True,
    ),
    _cap(
        "discord.modify_emoji",
        "Rename a custom emoji or change who can use it",
        {
            "guild_id": _GUILD,
            "emoji_id": _ref(_EMOJI_ID_RESOLVER, "Emoji, from List emojis."),
            "name": _p(
                "string", "2 to 32 letters, digits or underscores (e.g. party_parrot)."
            ),
            "roles": _p(
                "array",
                "Only these role IDs can use it, from List roles.",
                items={"type": "string"},
            ),
            "reason": _REASON,
        },
        ("guild_id", "emoji_id"),
        destructive=True,
    ),
    _cap(
        "discord.delete_emoji",
        "Delete a custom emoji",
        {
            "guild_id": _GUILD,
            "emoji_id": _ref(_EMOJI_ID_RESOLVER, "Emoji, from List emojis."),
            "reason": _REASON,
        },
        ("guild_id", "emoji_id"),
        destructive=True,
    ),
    # -- Stickers -------------------------------------------------------------
    _cap(
        "discord.list_guild_stickers",
        "List a server's custom stickers",
        {"guild_id": _GUILD},
        ("guild_id",),
    ),
    _cap(
        "discord.get_guild_sticker",
        "Get one of a server's stickers",
        {
            "guild_id": _GUILD,
            "sticker_id": _ref(
                _STICKER_ID_RESOLVER, "Sticker, from List guild stickers."
            ),
        },
        ("guild_id", "sticker_id"),
    ),
    _cap(
        "discord.create_guild_sticker",
        "Upload a custom sticker to a server",
        {
            "guild_id": _GUILD,
            "name": _p("string", "2 to 30 characters (e.g. wave).", minLength=2),
            "description": _p("string", "Description, 2 to 100 characters, or empty."),
            "tags": _p(
                "string",
                "Autocomplete keywords, comma separated (e.g. wave, hello).",
                maxLength=200,
            ),
            "file": _p(
                "string",
                "PNG, APNG, GIF or Lottie JSON as a base64 data URI, up to 512 KiB.",
            ),
            "reason": _REASON,
        },
        ("guild_id", "name", "tags", "file"),
        destructive=True,
    ),
    _cap(
        "discord.modify_guild_sticker",
        "Update a server sticker's name, description or tags",
        {
            "guild_id": _GUILD,
            "sticker_id": _ref(
                _STICKER_ID_RESOLVER, "Sticker, from List guild stickers."
            ),
            "name": _p("string", "Sticker name, 2 to 30 characters."),
            "description": _p("string", "Description, 2 to 100 characters, or empty."),
            "tags": _p("string", "Autocomplete keywords, comma separated."),
            "reason": _REASON,
        },
        ("guild_id", "sticker_id"),
        destructive=True,
    ),
    _cap(
        "discord.delete_guild_sticker",
        "Delete a server sticker",
        {
            "guild_id": _GUILD,
            "sticker_id": _ref(
                _STICKER_ID_RESOLVER, "Sticker, from List guild stickers."
            ),
            "reason": _REASON,
        },
        ("guild_id", "sticker_id"),
        destructive=True,
    ),
    _cap(
        "discord.get_sticker",
        "Get any sticker by ID",
        {"sticker_id": _p("string", "Sticker ID, from a message or sticker pack.")},
        ("sticker_id",),
    ),
    _cap("discord.list_sticker_packs", "List Discord's standard sticker packs"),
    _cap(
        "discord.get_sticker_pack",
        "Get one standard sticker pack",
        {
            "pack_id": _ref(
                _STICKER_PACK_ID_RESOLVER, "Sticker pack, from List sticker packs."
            )
        },
        ("pack_id",),
    ),
    # -- Soundboard -----------------------------------------------------------
    _cap(
        "discord.list_default_soundboard_sounds",
        "List Discord's built-in soundboard sounds",
    ),
    _cap(
        "discord.list_guild_soundboard_sounds",
        "List a server's soundboard sounds",
        {"guild_id": _GUILD},
        ("guild_id",),
    ),
    _cap(
        "discord.get_guild_soundboard_sound",
        "Get one of a server's soundboard sounds",
        {
            "guild_id": _GUILD,
            "sound_id": _ref(
                _SOUND_ID_RESOLVER, "Sound, from List guild soundboard sounds."
            ),
        },
        ("guild_id", "sound_id"),
    ),
    _cap(
        "discord.create_guild_soundboard_sound",
        "Upload a soundboard sound to a server",
        {
            "guild_id": _GUILD,
            "name": _p("string", "Sound name, 2 to 32 characters."),
            "sound": _p("string", "MP3 or OGG as a base64 data URI, up to 512 KB."),
            "volume": _p(
                "number", "Playback volume from 0 to 1.", minimum=0, maximum=1
            ),
            "emoji_id": _p(
                "string", "Custom emoji ID shown with it, from List emojis."
            ),
            "emoji_name": _p("string", "Unicode emoji shown with it."),
            "reason": _REASON,
        },
        ("guild_id", "name", "sound"),
        destructive=True,
    ),
    _cap(
        "discord.modify_guild_soundboard_sound",
        "Update a server soundboard sound",
        {
            "guild_id": _GUILD,
            "sound_id": _ref(
                _SOUND_ID_RESOLVER, "Sound, from List guild soundboard sounds."
            ),
            "name": _p("string", "2 to 32 characters (e.g. airhorn)."),
            "volume": _p(
                "number", "Playback volume from 0 to 1.", minimum=0, maximum=1
            ),
            "emoji_id": _p("string", "Custom emoji ID; empty string clears it."),
            "emoji_name": _p("string", "Unicode emoji; empty string clears it."),
            "reason": _REASON,
        },
        ("guild_id", "sound_id"),
        destructive=True,
    ),
    _cap(
        "discord.delete_guild_soundboard_sound",
        "Delete a server soundboard sound",
        {
            "guild_id": _GUILD,
            "sound_id": _ref(
                _SOUND_ID_RESOLVER, "Sound, from List guild soundboard sounds."
            ),
            "reason": _REASON,
        },
        ("guild_id", "sound_id"),
        destructive=True,
    ),
    _cap(
        "discord.send_soundboard_sound",
        "Play a soundboard sound in the voice channel the bot is in",
        {
            "channel_id": _ref(
                _CHANNEL_ID_RESOLVER, "Voice channel, from List channels."
            ),
            "sound_id": _p(
                "string", "Sound ID, from List guild or default soundboard sounds."
            ),
            "source_guild_id": _p(
                "string", "Server the sound is from, if not this one; from List guilds."
            ),
        },
        ("channel_id", "sound_id"),
        destructive=True,
    ),
    # -- Scheduled event users ------------------------------------------------
    _cap(
        "discord.list_scheduled_event_users",
        "List users interested in a scheduled event",
        {
            "guild_id": _GUILD,
            "event_id": _ref(_EVENT_ID_RESOLVER, "Event, from List scheduled events."),
            "limit": _LIMIT_100,
            "with_member": _p("boolean", "Include each user's server member object."),
            "before": _p("string", "Users before this user ID."),
            "after": _p("string", "Users after this user ID."),
        },
        ("guild_id", "event_id"),
    ),
    # -- Stage instances ------------------------------------------------------
    _cap(
        "discord.create_stage_instance",
        "Start a live stage in a stage channel",
        {
            "channel_id": _ref(
                _CHANNEL_ID_RESOLVER, "Stage channel, from List channels."
            ),
            "topic": _p("string", "Stage topic, 1 to 120 characters."),
            "privacy_level": _p("integer", "2 for server only.", enum=[2]),
            "send_start_notification": _p(
                "boolean", "Notify @everyone that it started."
            ),
            "guild_scheduled_event_id": _ref(
                _EVENT_ID_RESOLVER,
                "Scheduled event it belongs to, from List scheduled events.",
            ),
            "reason": _REASON,
        },
        ("channel_id", "topic"),
        destructive=True,
    ),
    _cap(
        "discord.get_stage_instance",
        "Get the live stage in a stage channel",
        {
            "channel_id": _ref(
                _CHANNEL_ID_RESOLVER, "Stage channel, from List channels."
            )
        },
        ("channel_id",),
    ),
    _cap(
        "discord.modify_stage_instance",
        "Change a live stage's topic",
        {
            "channel_id": _ref(
                _CHANNEL_ID_RESOLVER, "Stage channel, from List channels."
            ),
            "topic": _p("string", "New topic, 1 to 120 characters."),
            "privacy_level": _p("integer", "2 for server only.", enum=[2]),
            "reason": _REASON,
        },
        ("channel_id",),
        destructive=True,
    ),
    _cap(
        "discord.delete_stage_instance",
        "End a live stage",
        {
            "channel_id": _ref(
                _CHANNEL_ID_RESOLVER, "Stage channel, from List channels."
            ),
            "reason": _REASON,
        },
        ("channel_id",),
        destructive=True,
    ),
    # -- Auto moderation ------------------------------------------------------
    _cap(
        "discord.list_auto_moderation_rules",
        "List a server's AutoMod rules",
        {"guild_id": _GUILD},
        ("guild_id",),
    ),
    _cap(
        "discord.get_auto_moderation_rule",
        "Get one AutoMod rule",
        {
            "guild_id": _GUILD,
            "rule_id": _ref(
                _AUTOMOD_RULE_ID_RESOLVER, "Rule, from List auto moderation rules."
            ),
        },
        ("guild_id", "rule_id"),
    ),
    _cap(
        "discord.create_auto_moderation_rule",
        "Create an AutoMod rule",
        {
            "guild_id": _GUILD,
            "name": _p(
                "string", "Label shown in AutoMod settings (e.g. Block invite links)."
            ),
            "event_type": _p(
                "integer",
                "1 when a message is sent, 2 when a member updates.",
                enum=[1, 2],
            ),
            "trigger_type": _p(
                "integer",
                "1 keyword, 3 spam, 4 keyword preset, 5 mention spam, 6 member profile.",
                enum=[1, 3, 4, 5, 6],
            ),
            **_AUTOMOD_PROPS,
            "reason": _REASON,
        },
        ("guild_id", "name", "event_type", "trigger_type", "actions"),
        destructive=True,
    ),
    _cap(
        "discord.modify_auto_moderation_rule",
        "Update an AutoMod rule",
        {
            "guild_id": _GUILD,
            "rule_id": _ref(
                _AUTOMOD_RULE_ID_RESOLVER, "Rule, from List auto moderation rules."
            ),
            "name": _p(
                "string", "Label shown in AutoMod settings (e.g. Block invite links)."
            ),
            "event_type": _p(
                "integer",
                "1 when a message is sent, 2 when a member updates.",
                enum=[1, 2],
            ),
            **_AUTOMOD_PROPS,
            "reason": _REASON,
        },
        ("guild_id", "rule_id"),
        destructive=True,
    ),
    _cap(
        "discord.delete_auto_moderation_rule",
        "Delete an AutoMod rule",
        {
            "guild_id": _GUILD,
            "rule_id": _ref(
                _AUTOMOD_RULE_ID_RESOLVER, "Rule, from List auto moderation rules."
            ),
            "reason": _REASON,
        },
        ("guild_id", "rule_id"),
        destructive=True,
    ),
    # -- Invites --------------------------------------------------------------
    _cap(
        "discord.get_invite",
        "Look up an invite by code",
        {
            "invite_code": _p("string", "Invite code, the part after discord.gg/."),
            "with_counts": _p(
                "boolean", "Include approximate member and online counts."
            ),
            "guild_scheduled_event_id": _p(
                "string", "Include this scheduled event, from List scheduled events."
            ),
        },
        ("invite_code",),
    ),
    _cap(
        "discord.delete_invite",
        "Revoke an invite",
        {
            "invite_code": _ref(
                _INVITE_CODE_RESOLVER, "Invite code, from List guild invites."
            ),
            "reason": _REASON,
        },
        ("invite_code",),
        destructive=True,
    ),
    _cap(
        "discord.list_invite_target_users",
        "List the users an invite is restricted to",
        {
            "invite_code": _ref(
                _INVITE_CODE_RESOLVER, "Invite code, from List guild invites."
            )
        },
        ("invite_code",),
    ),
    _cap(
        "discord.add_invite_target_user",
        "Allow one more user to use a targeted invite",
        {
            "invite_code": _ref(
                _INVITE_CODE_RESOLVER, "Invite code, from List guild invites."
            ),
            "user_id": _p("string", "User ID to allow."),
        },
        ("invite_code", "user_id"),
        destructive=True,
    ),
    _cap(
        "discord.remove_invite_target_user",
        "Remove a user from a targeted invite",
        {
            "invite_code": _ref(
                _INVITE_CODE_RESOLVER, "Invite code, from List guild invites."
            ),
            "user_id": _p("string", "User ID, from List invite target users."),
        },
        ("invite_code", "user_id"),
        destructive=True,
    ),
    _cap(
        "discord.bulk_add_invite_target_users",
        "Allow up to 1000 users to use a targeted invite",
        {
            "invite_code": _ref(
                _INVITE_CODE_RESOLVER, "Invite code, from List guild invites."
            ),
            "user_ids": _p(
                "array",
                "User IDs to allow.",
                items={"type": "string"},
                minItems=1,
                maxItems=1000,
            ),
        },
        ("invite_code", "user_ids"),
        destructive=True,
    ),
    _cap(
        "discord.bulk_remove_invite_target_users",
        "Remove up to 1000 users from a targeted invite",
        {
            "invite_code": _ref(
                _INVITE_CODE_RESOLVER, "Invite code, from List guild invites."
            ),
            "user_ids": _p(
                "array",
                "User IDs to remove, from List invite target users.",
                items={"type": "string"},
                minItems=1,
                maxItems=1000,
            ),
        },
        ("invite_code", "user_ids"),
        destructive=True,
    ),
    _cap(
        "discord.get_invite_target_users_job_status",
        "Check progress of a targeted-invite user upload",
        {
            "invite_code": _ref(
                _INVITE_CODE_RESOLVER, "Invite code, from List guild invites."
            )
        },
        ("invite_code",),
    ),
    # -- Webhooks (extended) --------------------------------------------------
    _cap(
        "discord.list_guild_webhooks",
        "List all webhooks in a server",
        {"guild_id": _GUILD},
        ("guild_id",),
    ),
    _cap(
        "discord.get_webhook",
        "Get a webhook by ID",
        {
            "webhook_id": _ref(
                _WEBHOOK_ID_RESOLVER, "Webhook, from List channel webhooks."
            )
        },
        ("webhook_id",),
    ),
    _cap(
        "discord.modify_webhook",
        "Rename a webhook, change its avatar or move it",
        {
            "webhook_id": _ref(
                _WEBHOOK_ID_RESOLVER, "Webhook, from List channel webhooks."
            ),
            "name": _p("string", "New default name, 1 to 80 characters."),
            "avatar": _p(
                "string", "Avatar as a base64 data URI; empty string clears it."
            ),
            "channel_id": _p("string", "Channel to move it to, from List channels."),
            "reason": _REASON,
        },
        ("webhook_id",),
        destructive=True,
    ),
    _cap(
        "discord.get_webhook_message",
        "Get a message a webhook sent",
        _WEBHOOK_MESSAGE_PROPS,
        ("webhook_id", "webhook_token", "message_id"),
    ),
    _cap(
        "discord.edit_webhook_message",
        "Edit a message a webhook sent",
        {
            **_WEBHOOK_MESSAGE_PROPS,
            "content": _p("string", "New message text, up to 2000 characters."),
            "embeds": _p("array", "Up to 10 embed objects.", items={"type": "object"}),
            "allowed_mentions": _p("object", "Which mentions in the content ping."),
            "components": _p("array", "Message components such as buttons."),
            "poll": _p("object", "Poll to attach, only if the message had none."),
            "flags": _p("integer", "Message flags bitfield, e.g. 4 hides embeds."),
        },
        ("webhook_id", "webhook_token", "message_id"),
        destructive=True,
    ),
    _cap(
        "discord.delete_webhook_message",
        "Delete a message a webhook sent",
        _WEBHOOK_MESSAGE_PROPS,
        ("webhook_id", "webhook_token", "message_id"),
        destructive=True,
    ),
    # -- Users ----------------------------------------------------------------
    _cap(
        "discord.get_user",
        "Get any Discord user's public profile",
        {"user_id": _ref(_USER_ID_RESOLVER, "User ID, from List members.")},
        ("user_id",),
    ),
    _cap(
        "discord.modify_current_user",
        "Change the bot's username, avatar or banner",
        {
            "username": _p("string", "2 to 32 characters; changes are rate limited."),
            "avatar": _p(
                "string", "Avatar as a base64 data URI; empty string clears it."
            ),
            "banner": _p(
                "string", "Banner as a base64 data URI; empty string clears it."
            ),
        },
        destructive=True,
    ),
    # -- Application ----------------------------------------------------------
    _cap("discord.get_application", "Get the bot's application settings"),
    _cap(
        "discord.modify_application",
        "Update the bot's application settings",
        {
            "description": _p(
                "string", "Shown on the bot profile, up to 400 characters."
            ),
            "custom_install_url": _p(
                "string", "Custom install URL; empty string clears."
            ),
            "role_connections_verification_url": _p(
                "string", "Linked roles verification URL; empty string clears."
            ),
            "interactions_endpoint_url": _p(
                "string", "HTTPS URL that receives interactions; empty string clears."
            ),
            "event_webhooks_url": _p(
                "string", "HTTPS URL that receives webhook events; empty string clears."
            ),
            "event_webhooks_status": _p(
                "integer", "1 disabled, 2 enabled.", enum=[1, 2]
            ),
            "event_webhooks_types": _p(
                "array", "Webhook event types to send.", items={"type": "string"}
            ),
            "install_params": _p(
                "object", "Default scopes and permissions for installs."
            ),
            "integration_types_config": _p(
                "object", "Install settings keyed by 0 (server) and 1 (user)."
            ),
            "flags": _p("integer", "Editable application flags bitfield."),
            "icon": _p("string", "Icon as a base64 data URI; empty string clears."),
            "cover_image": _p(
                "string", "Cover image as a base64 data URI; empty clears."
            ),
            "tags": _p(
                "array",
                "Up to 5 tags describing the app.",
                items={"type": "string"},
                maxItems=5,
            ),
        },
        destructive=True,
    ),
    # -- Application commands -------------------------------------------------
    _cap(
        "discord.list_application_commands",
        "List the bot's slash and context menu commands",
        {
            "application_id": _APP,
            "guild_id": _COMMAND_GUILD,
            "with_localizations": _p("boolean", "Include every localized name."),
        },
    ),
    _cap(
        "discord.get_application_command",
        "Get one application command",
        {
            "application_id": _APP,
            "guild_id": _COMMAND_GUILD,
            "command_id": _ref(
                _COMMAND_ID_RESOLVER, "Command, from List application commands."
            ),
        },
        ("command_id",),
    ),
    _cap(
        "discord.create_application_command",
        "Create or replace an application command by name",
        {
            "application_id": _APP,
            "guild_id": _COMMAND_GUILD,
            "name": _p("string", "Command name, 1 to 32 characters."),
            **_COMMAND_PROPS,
        },
        ("name",),
        destructive=True,
    ),
    _cap(
        "discord.modify_application_command",
        "Update an application command",
        {
            "application_id": _APP,
            "guild_id": _COMMAND_GUILD,
            "command_id": _ref(
                _COMMAND_ID_RESOLVER, "Command, from List application commands."
            ),
            "name": _p(
                "string", "1 to 32 lowercase characters, no spaces (e.g. ping)."
            ),
            **_COMMAND_PROPS,
        },
        ("command_id",),
        destructive=True,
    ),
    _cap(
        "discord.delete_application_command",
        "Delete an application command",
        {
            "application_id": _APP,
            "guild_id": _COMMAND_GUILD,
            "command_id": _ref(
                _COMMAND_ID_RESOLVER, "Command, from List application commands."
            ),
        },
        ("command_id",),
        destructive=True,
    ),
    _cap(
        "discord.bulk_overwrite_application_commands",
        "Replace all global or server commands at once",
        {
            "application_id": _APP,
            "guild_id": _COMMAND_GUILD,
            "commands": _p(
                "array",
                "Full command list; commands left out are deleted.",
                items={"type": "object"},
            ),
            "confirm": _CONFIRM,
        },
        ("commands", "confirm"),
        destructive=True,
    ),
    _cap(
        "discord.list_command_permissions",
        "List command permission overrides in a server",
        {
            "application_id": _APP,
            "guild_id": _GUILD,
            "command_id": _ref(
                _COMMAND_ID_RESOLVER,
                "Only this command, from List application commands.",
            ),
        },
        ("guild_id",),
    ),
    # -- Application emoji ----------------------------------------------------
    _cap(
        "discord.list_application_emojis",
        "List emojis owned by the bot's application",
        {"application_id": _APP},
    ),
    _cap(
        "discord.get_application_emoji",
        "Get one application emoji",
        {
            "application_id": _APP,
            "emoji_id": _ref(
                _APP_EMOJI_ID_RESOLVER, "Emoji, from List application emojis."
            ),
        },
        ("emoji_id",),
    ),
    _cap(
        "discord.create_application_emoji",
        "Upload an emoji the bot can use anywhere",
        {
            "application_id": _APP,
            "name": _p("string", "Emoji name, 2 to 32 letters, digits or underscores."),
            "image": _p("string", "Image as a base64 data URI, up to 256 KB."),
        },
        ("name", "image"),
        destructive=True,
    ),
    _cap(
        "discord.modify_application_emoji",
        "Rename an application emoji",
        {
            "application_id": _APP,
            "emoji_id": _ref(
                _APP_EMOJI_ID_RESOLVER, "Emoji, from List application emojis."
            ),
            "name": _p(
                "string", "2 to 32 letters, digits or underscores (e.g. party_parrot)."
            ),
        },
        ("emoji_id", "name"),
        destructive=True,
    ),
    _cap(
        "discord.delete_application_emoji",
        "Delete an application emoji",
        {
            "application_id": _APP,
            "emoji_id": _ref(
                _APP_EMOJI_ID_RESOLVER, "Emoji, from List application emojis."
            ),
        },
        ("emoji_id",),
        destructive=True,
    ),
    # -- Monetization ---------------------------------------------------------
    _cap(
        "discord.list_entitlements",
        "List premium entitlements for the bot's application",
        {
            "application_id": _APP,
            "user_id": _p("string", "Only this user's entitlements."),
            "guild_id": _ref(_GUILD_ID_RESOLVER, "Only this server's entitlements."),
            "sku_ids": _p(
                "array", "Only these SKU IDs, from List SKUs.", items={"type": "string"}
            ),
            "before": _p("string", "Entitlements before this entitlement ID."),
            "after": _p("string", "Entitlements after this entitlement ID."),
            "limit": _LIMIT_100,
            "exclude_ended": _p("boolean", "Leave out ended entitlements."),
            "exclude_deleted": _p("boolean", "Leave out deleted entitlements."),
        },
    ),
    _cap(
        "discord.get_entitlement",
        "Get one entitlement",
        {
            "application_id": _APP,
            "entitlement_id": _ref(
                _ENTITLEMENT_ID_RESOLVER, "Entitlement, from List entitlements."
            ),
        },
        ("entitlement_id",),
    ),
    _cap(
        "discord.consume_entitlement",
        "Mark a one-time purchase as used",
        {
            "application_id": _APP,
            "entitlement_id": _ref(
                _ENTITLEMENT_ID_RESOLVER, "Entitlement, from List entitlements."
            ),
        },
        ("entitlement_id",),
        destructive=True,
    ),
    _cap(
        "discord.create_test_entitlement",
        "Grant a free test entitlement to a user or server",
        {
            "application_id": _APP,
            "sku_id": _ref(_SKU_ID_RESOLVER, "SKU to grant, from List SKUs."),
            "owner_id": _p("string", "User or server ID that receives it."),
            "owner_type": _p("integer", "1 for a server, 2 for a user.", enum=[1, 2]),
        },
        ("sku_id", "owner_id", "owner_type"),
        destructive=True,
    ),
    _cap(
        "discord.delete_test_entitlement",
        "Delete a test entitlement",
        {
            "application_id": _APP,
            "entitlement_id": _ref(
                _ENTITLEMENT_ID_RESOLVER, "Entitlement, from List entitlements."
            ),
        },
        ("entitlement_id",),
        destructive=True,
    ),
    _cap(
        "discord.list_skus",
        "List the application's purchasable SKUs",
        {"application_id": _APP},
    ),
    _cap(
        "discord.list_sku_subscriptions",
        "List a user's subscriptions to a SKU",
        {
            "sku_id": _ref(_SKU_ID_RESOLVER, "Subscription SKU, from List SKUs."),
            "user_id": _p("string", "User whose subscriptions to list."),
            "before": _p("string", "Subscriptions before this subscription ID."),
            "after": _p("string", "Subscriptions after this subscription ID."),
            "limit": _LIMIT_100,
        },
        ("sku_id", "user_id"),
    ),
    _cap(
        "discord.get_sku_subscription",
        "Get one subscription to a SKU",
        {
            "sku_id": _ref(_SKU_ID_RESOLVER, "Subscription SKU, from List SKUs."),
            "subscription_id": _ref(
                _SUBSCRIPTION_ID_RESOLVER, "Subscription, from List SKU subscriptions."
            ),
        },
        ("sku_id", "subscription_id"),
    ),
    # -- Role connection metadata / activities --------------------------------
    _cap(
        "discord.get_role_connection_metadata",
        "Get the application's linked-roles metadata records",
        {"application_id": _APP},
    ),
    _cap(
        "discord.update_role_connection_metadata",
        "Replace the application's linked-roles metadata records",
        {
            "application_id": _APP,
            "records": _p(
                "array",
                "Up to 5 records with type, key, name and description.",
                items={"type": "object"},
                maxItems=5,
            ),
        },
        ("records",),
        destructive=True,
    ),
    _cap(
        "discord.get_activity_instance",
        "Get a running Activity instance",
        {
            "application_id": _APP,
            "instance_id": _p(
                "string", "Instance ID, from the Activity's SDK session."
            ),
        },
        ("instance_id",),
    ),
    # -- Lobbies --------------------------------------------------------------
    _cap(
        "discord.create_lobby",
        "Create a Social SDK lobby",
        _LOBBY_PROPS,
        destructive=True,
    ),
    _cap(
        "discord.get_lobby",
        "Get a Social SDK lobby",
        {"lobby_id": _LOBBY},
        ("lobby_id",),
    ),
    _cap(
        "discord.modify_lobby",
        "Update a lobby's metadata, members or timeout",
        {
            "lobby_id": _LOBBY,
            **_LOBBY_PROPS,
            "metadata": _p(
                ["object", "null"],
                "String key/value pairs, up to 1000 characters total; null clears.",
            ),
            "members": _p(
                "array",
                "Replaces all members; up to 25 with id, metadata and flags.",
                items={"type": "object"},
                maxItems=25,
            ),
        },
        ("lobby_id",),
        destructive=True,
    ),
    _cap(
        "discord.delete_lobby",
        "Delete a lobby",
        {"lobby_id": _LOBBY},
        ("lobby_id",),
        destructive=True,
    ),
    _cap(
        "discord.add_lobby_member",
        "Add or update a member in a lobby",
        {
            "lobby_id": _LOBBY,
            "user_id": _p("string", "Discord user ID to add."),
            "metadata": _p(
                ["object", "null"],
                "Member string key/value pairs, up to 1000 characters; null clears.",
            ),
            "flags": _p("integer", "Member flags; 1 lets them link a channel."),
            "additional_name": _p(
                "string",
                "Extra display name such as a character name, 1 to 80 characters; "
                "empty clears.",
            ),
        },
        ("lobby_id", "user_id"),
        destructive=True,
    ),
    _cap(
        "discord.remove_lobby_member",
        "Remove a member from a lobby",
        {
            "lobby_id": _LOBBY,
            "user_id": _p("string", "Member user ID, from Get lobby."),
        },
        ("lobby_id", "user_id"),
        destructive=True,
    ),
    _cap(
        "discord.bulk_update_lobby_members",
        "Add, update or remove up to 25 lobby members",
        {
            "lobby_id": _LOBBY,
            "members": _p(
                "array",
                "Items of id, metadata, flags, additional_name, remove_member.",
                items={"type": "object"},
                minItems=1,
                maxItems=25,
            ),
        },
        ("lobby_id", "members"),
        destructive=True,
    ),
    _cap(
        "discord.set_lobby_message_moderation_metadata",
        "Attach moderation notes to a lobby message",
        {
            "lobby_id": _LOBBY,
            "message_id": _p(
                "string", "Lobby message ID, from your lobby message events."
            ),
            "metadata": _p("object", "Up to 5 string key/value pairs."),
        },
        ("lobby_id", "message_id", "metadata"),
        destructive=True,
    ),
    _cap(
        "discord.create_lobby_invite",
        "Create a one-hour invite for a user to a lobby's linked channel",
        {
            "lobby_id": _LOBBY,
            "user_id": _p("string", "Lobby member user ID, from Get lobby."),
        },
        ("lobby_id", "user_id"),
        destructive=True,
    ),
]
