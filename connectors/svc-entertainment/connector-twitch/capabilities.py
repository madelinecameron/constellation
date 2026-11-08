"""Twitch Helix connector capability declarations.

Scope strategy: per-capability OAuth scopes (Twitch's model). Each capability
declares the minimum scope it needs. ``twitch.get_me`` is always callable —
``user:read:email`` only adds the email field.

Auth flow: OAuth 2.0 authorization-code with refresh. Token endpoint:
``https://id.twitch.tv/oauth2/token``. Tokens expire in ~4 hours; the shared
``OAuth2Client`` handles refresh.

Destructive ops (``create_clip``, ``end_poll``, ``end_prediction``) take a
``confirm: boolean`` flag per platform convention.
"""

_BROADCASTER_ID_FROM_SEARCH = {
    "type": "string",
    "description": "Twitch broadcaster user ID. Resolve from search_channels by name.",
    "x-enum-from": "twitch.search_channels",
    "x-enum-value-path": "$.channels[*].id",
    "x-enum-label-path": "$.channels[*].display_name",
    "x-enum-search-param": "query",
    "x-enum-has-more-path": "$.cursor",
}


_BROADCASTER_ID_FROM_FOLLOWS = {
    "type": "string",
    "description": "Twitch broadcaster user ID from the signed-in user's follow list.",
    "x-enum-from": "twitch.list_followed_channels",
    "x-enum-value-path": "$.follows[*].broadcaster_id",
    "x-enum-label-path": "$.follows[*].broadcaster_name",
}


_MODERATED_BROADCASTER_ID = {
    **_BROADCASTER_ID_FROM_SEARCH,
    "description": "Channel to moderate. Resolve from search_channels; you must be its broadcaster or a mod.",
}


_TARGET_USER_ID = {
    "type": "string",
    "description": "Twitch user ID of the target user, from get_users or get_chatters.",
}


_AFTER = {
    "type": "string",
    "description": "Pagination cursor from the cursor field of a prior response.",
}


_BEFORE = {
    "type": "string",
    "description": "Cursor from the cursor field of a prior response, to page backwards.",
}


def _first(maximum: int, default: int) -> dict:
    return {
        "type": "integer",
        "minimum": 1,
        "maximum": maximum,
        "default": default,
        "description": f"Page size, 1 to {maximum}.",
    }


def _user_ids(what: str) -> dict:
    return {
        "type": "array",
        "items": {"type": "string"},
        "maxItems": 100,
        "description": f"Optional filter to these user IDs, from {what}.",
    }


_REWARD_ID = {
    "type": "string",
    "description": "Custom reward ID, from list_custom_rewards.",
    "x-enum-from": "twitch.list_custom_rewards",
    "x-enum-value-path": "$.rewards[*].id",
    "x-enum-label-path": "$.rewards[*].title",
}


_REWARD_SETTINGS = {
    "prompt": {
        "type": "string",
        "maxLength": 200,
        "description": "Text shown to viewers when they redeem. Needed if user input is required.",
    },
    "is_enabled": {
        "type": "boolean",
        "description": "Whether viewers can see and redeem the reward.",
    },
    "background_color": {
        "type": "string",
        "pattern": "^#[0-9A-Fa-f]{6}$",
        "description": "Background color as a hex code, like #9147FF.",
    },
    "is_user_input_required": {
        "type": "boolean",
        "description": "Require the viewer to enter text when redeeming.",
    },
    "is_max_per_stream_enabled": {
        "type": "boolean",
        "description": "Limit total redemptions per stream to max_per_stream.",
    },
    "max_per_stream": {
        "type": "integer",
        "minimum": 1,
        "description": "Maximum redemptions per stream.",
    },
    "is_max_per_user_per_stream_enabled": {
        "type": "boolean",
        "description": "Limit redemptions per viewer per stream to max_per_user_per_stream.",
    },
    "max_per_user_per_stream": {
        "type": "integer",
        "minimum": 1,
        "description": "Maximum redemptions per viewer per stream.",
    },
    "is_global_cooldown_enabled": {
        "type": "boolean",
        "description": "Apply a cooldown between redemptions.",
    },
    "global_cooldown_seconds": {
        "type": "integer",
        "minimum": 1,
        "maximum": 604800,
        "description": "Cooldown in seconds. Twitch shows cooldowns of 60 or more.",
    },
    "should_redemptions_skip_request_queue": {
        "type": "boolean",
        "description": "Mark redemptions FULFILLED at once instead of queueing them.",
    },
}


_SEGMENT_ID = {
    "type": "string",
    "description": "Schedule segment ID, from get_stream_schedule on your own channel.",
}


_GUEST_STAR_BROADCASTER_ID = {
    **_BROADCASTER_ID_FROM_SEARCH,
    "description": "Guest Star host channel. Resolve from search_channels; you must be its broadcaster or a mod.",
}


_GUEST_STAR_SESSION_ID = {
    "type": "string",
    "description": "Guest Star session ID, from get_guest_star_session or create_guest_star_session.",
}


_GUEST_ID = {
    "type": "string",
    "description": "Twitch user ID of the guest, from get_users or list_guest_star_invites.",
}


_GUEST_STAR_SLOT_ID = {
    "type": "string",
    "description": "Slot ID from get_guest_star_session. The host is slot 0; guests use 1 and up.",
}


_CATEGORY_ID = {
    "type": "string",
    "description": "Game or category ID, from search_categories.",
    "x-enum-from": "twitch.search_categories",
    "x-enum-value-path": "$.categories[*].id",
    "x-enum-label-path": "$.categories[*].name",
    "x-enum-search-param": "query",
}


def _extension_slots(kind: str, slots: int, positioned: bool) -> dict:
    slot = {
        "type": "object",
        "properties": {
            "active": {
                "type": "boolean",
                "description": "True to activate the extension in this slot.",
            },
            "id": {
                "type": "string",
                "description": "Extension ID, from list_user_extensions. Needed when active.",
            },
            "version": {
                "type": "string",
                "description": "Extension version, from list_user_extensions. Needed when active.",
            },
        },
        "required": ["active"],
    }
    if positioned:
        slot["properties"]["x"] = {
            "type": "integer",
            "description": "Horizontal position of the component on the video.",
        }
        slot["properties"]["y"] = {
            "type": "integer",
            "description": "Vertical position of the component on the video.",
        }
    return {
        "type": "object",
        "description": f"{kind} slots to set, keyed by slot number 1 to {slots}.",
        "patternProperties": {f"^[1-{slots}]$": slot},
        "additionalProperties": False,
    }


CAPABILITIES = [
    {
        "capability_id": "twitch.get_me",
        "provider": "twitch",
        "description": "Identity of the signed-in Twitch user. Email field included only with user:read:email scope.",
        "parameter_schema": {"type": "object"},
        "required_scopes": [],
    },
    {
        "capability_id": "twitch.search_channels",
        "provider": "twitch",
        "description": "Search Twitch channels by name. Use this to resolve any broadcaster_id by display name.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Channel name to search."},
                "live_only": {
                    "type": "boolean",
                    "default": False,
                    "description": "Restrict to channels currently live.",
                },
                "first": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 20,
                },
                "after": {
                    "type": "string",
                    "description": "Pagination cursor from a prior response.",
                },
            },
            "required": ["query"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "twitch.search_categories",
        "provider": "twitch",
        "description": "Search Twitch game/category IDs. Use to find game_id for update_channel_info.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "query": {"type": "string"},
                "first": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 20,
                },
                "after": _AFTER,
            },
            "required": ["query"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "twitch.list_followed_channels",
        "provider": "twitch",
        "description": "Channels the signed-in user follows.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "broadcaster_id": {
                    "type": "string",
                    "description": "Optional filter to a single followed channel.",
                },
                "first": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 20,
                },
                "after": {"type": "string"},
            },
        },
        "required_scopes": ["user:read:follows"],
    },
    {
        "capability_id": "twitch.list_followed_streams",
        "provider": "twitch",
        "description": "Of the channels the user follows, which are live right now.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "first": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 100,
                },
                "after": {"type": "string"},
            },
        },
        "required_scopes": ["user:read:follows"],
    },
    {
        "capability_id": "twitch.get_channel_info",
        "provider": "twitch",
        "description": "Read channel-level metadata (current title, game, language, tags).",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "broadcaster_id": _BROADCASTER_ID_FROM_SEARCH,
            },
            "required": ["broadcaster_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "twitch.update_channel_info",
        "provider": "twitch",
        "description": "Update the signed-in user's stream title, game, language, or tags.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "title": {"type": "string", "maxLength": 140},
                "game_id": {
                    "type": "string",
                    "description": "Game/category ID from search_categories.",
                    "x-enum-from": "twitch.search_categories",
                    "x-enum-value-path": "$.categories[*].id",
                    "x-enum-label-path": "$.categories[*].name",
                    "x-enum-search-param": "query",
                },
                "broadcaster_language": {
                    "type": "string",
                    "description": "ISO 639-1 language code.",
                },
                "tags": {
                    "type": "array",
                    "items": {"type": "string"},
                    "maxItems": 10,
                },
                "content_classification_labels": {
                    "type": "array",
                    "description": "Labels to turn on or off. IDs come from list_content_classification_labels.",
                    "items": {
                        "type": "object",
                        "properties": {
                            "id": {
                                "type": "string",
                                "enum": [
                                    "DebatedSocialIssuesAndPolitics",
                                    "DrugsIntoxication",
                                    "Gambling",
                                    "ProfanityVulgarity",
                                    "SexualThemes",
                                    "ViolentGraphic",
                                ],
                                "description": "Content classification label ID.",
                            },
                            "is_enabled": {
                                "type": "boolean",
                                "description": "True to add the label to the channel, false to remove it.",
                            },
                        },
                        "required": ["id", "is_enabled"],
                    },
                },
                "is_branded_content": {
                    "type": "boolean",
                    "description": "Whether the stream has branded content.",
                },
                "delay": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": 900,
                    "description": "Stream delay in seconds. Twitch Partners only.",
                },
            },
        },
        "required_scopes": ["channel:manage:broadcast"],
    },
    {
        "capability_id": "twitch.get_stream",
        "provider": "twitch",
        "description": "Fetch the live-stream snapshot for one channel. Provide user_id or user_login.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _BROADCASTER_ID_FROM_SEARCH,
                "user_login": {"type": "string"},
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "twitch.send_chat_message",
        "provider": "twitch",
        "description": "Send a message to a channel's chat as the signed-in user. Returns drop_reason if the message was rejected (slow mode, sub-only, banned).",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "broadcaster_id": _BROADCASTER_ID_FROM_FOLLOWS,
                "message": {"type": "string", "maxLength": 500},
                "reply_parent_message_id": {
                    "type": "string",
                    "description": "If set, the message is sent as a reply to this message ID.",
                },
            },
            "required": ["broadcaster_id", "message"],
        },
        "required_scopes": ["user:write:chat"],
    },
    {
        "capability_id": "twitch.get_chatters",
        "provider": "twitch",
        "description": "Who is currently in chat. Requires the signed-in user to be a moderator on the target channel (or be the broadcaster).",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "broadcaster_id": _BROADCASTER_ID_FROM_SEARCH,
                "first": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 1000,
                    "default": 100,
                },
                "after": {"type": "string"},
            },
            "required": ["broadcaster_id"],
        },
        "required_scopes": ["moderator:read:chatters"],
    },
    {
        "capability_id": "twitch.list_clips",
        "provider": "twitch",
        "description": "List recent clips for a channel (broadcaster_id) or game (game_id).",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "broadcaster_id": _BROADCASTER_ID_FROM_SEARCH,
                "game_id": {"type": "string"},
                "started_at": {"type": "string", "format": "date-time"},
                "ended_at": {"type": "string", "format": "date-time"},
                "is_featured": {
                    "type": "boolean",
                    "description": "True for only featured clips, false for only non-featured. Omit for all.",
                },
                "first": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 20,
                },
                "after": {"type": "string"},
                "before": _BEFORE,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "twitch.create_clip",
        "provider": "twitch",
        "description": "Create a clip of the current live moment on a channel. Clip is processed async; fetch via list_clips after a few seconds.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "broadcaster_id": _BROADCASTER_ID_FROM_SEARCH,
                "has_delay": {
                    "type": "boolean",
                    "description": "Deprecated. Twitch no longer supports this and it is not sent.",
                },
                "title": {
                    "type": "string",
                    "maxLength": 140,
                    "description": "Optional clip title. Twitch picks one if omitted.",
                },
                "duration": {
                    "type": "number",
                    "minimum": 5,
                    "maximum": 60,
                    "description": "Optional clip length in seconds, ending at the current moment.",
                },
            },
            "required": ["broadcaster_id"],
        },
        "required_scopes": ["clips:edit"],
    },
    {
        "capability_id": "twitch.list_videos",
        "provider": "twitch",
        "description": "Past broadcasts, highlights, or uploads for a channel.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _BROADCASTER_ID_FROM_SEARCH,
                "type": {
                    "type": "string",
                    "enum": ["all", "archive", "highlight", "upload"],
                    "default": "archive",
                },
                "period": {
                    "type": "string",
                    "enum": ["all", "day", "week", "month"],
                },
                "sort": {
                    "type": "string",
                    "enum": ["time", "views", "trending"],
                    "default": "time",
                },
                "first": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 20,
                },
                "after": {"type": "string"},
                "before": _BEFORE,
            },
            "required": ["user_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "twitch.create_poll",
        "provider": "twitch",
        "description": "Start a Twitch poll on the signed-in user's channel.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "title": {"type": "string", "maxLength": 60},
                "choices": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "title": {"type": "string", "maxLength": 25},
                        },
                        "required": ["title"],
                    },
                    "minItems": 2,
                    "maxItems": 5,
                },
                "duration": {
                    "type": "integer",
                    "minimum": 15,
                    "maximum": 1800,
                    "description": "Poll duration in seconds.",
                },
                "channel_points_voting_enabled": {
                    "type": "boolean",
                    "default": False,
                },
                "channel_points_per_vote": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 1000000,
                },
            },
            "required": ["title", "choices", "duration"],
        },
        "required_scopes": ["channel:manage:polls"],
    },
    {
        "capability_id": "twitch.end_poll",
        "provider": "twitch",
        "description": "End or archive a running poll.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "id": {"type": "string", "description": "Poll ID from create_poll."},
                "status": {
                    "type": "string",
                    "enum": ["TERMINATED", "ARCHIVED"],
                },
            },
            "required": ["id", "status"],
        },
        "required_scopes": ["channel:manage:polls"],
    },
    {
        "capability_id": "twitch.create_prediction",
        "provider": "twitch",
        "description": "Start a Channel Points prediction on the signed-in user's channel.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "title": {"type": "string", "maxLength": 45},
                "outcomes": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "title": {"type": "string", "maxLength": 25},
                        },
                        "required": ["title"],
                    },
                    "minItems": 2,
                    "maxItems": 10,
                },
                "prediction_window": {
                    "type": "integer",
                    "minimum": 30,
                    "maximum": 1800,
                    "description": "Prediction window in seconds.",
                },
            },
            "required": ["title", "outcomes", "prediction_window"],
        },
        "required_scopes": ["channel:manage:predictions"],
    },
    {
        "capability_id": "twitch.end_prediction",
        "provider": "twitch",
        "description": "Resolve, cancel, or lock a prediction. winning_outcome_id is required when status=RESOLVED.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "id": {"type": "string"},
                "status": {
                    "type": "string",
                    "enum": ["RESOLVED", "CANCELED", "LOCKED"],
                },
                "winning_outcome_id": {
                    "type": "string",
                    "description": "Required when status=RESOLVED.",
                },
            },
            "required": ["id", "status"],
        },
        "required_scopes": ["channel:manage:predictions"],
    },
    {
        "capability_id": "twitch.list_subscribers",
        "provider": "twitch",
        "description": "Subscribers to the signed-in user's channel. Broadcaster-only.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": {
                    "type": "string",
                    "description": "Filter to one specific subscriber by user ID.",
                },
                "first": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 20,
                },
                "after": {"type": "string"},
                "before": _BEFORE,
            },
        },
        "required_scopes": ["channel:read:subscriptions"],
    },
    {
        "capability_id": "twitch.send_shoutout",
        "provider": "twitch",
        "description": "Send a Twitch shoutout to another channel (raid-lite). Signed-in user must be a moderator (or the broadcaster) on their own channel.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "to_broadcaster_id": _BROADCASTER_ID_FROM_SEARCH,
            },
            "required": ["to_broadcaster_id"],
        },
        "required_scopes": ["moderator:manage:shoutouts"],
    },
    {
        "capability_id": "twitch.get_users",
        "provider": "twitch",
        "description": "Look up one or more Twitch users by id or login (bulk).",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "maxItems": 100,
                },
                "logins": {
                    "type": "array",
                    "items": {"type": "string"},
                    "maxItems": 100,
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "twitch.list_top_streams",
        "provider": "twitch",
        "description": "Top live streams across Twitch, optionally filtered by game or language.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "game_id": {"type": "string"},
                "language": {
                    "type": "array",
                    "items": {"type": "string"},
                },
                "user_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "maxItems": 100,
                    "description": "Only these broadcasters' streams, by user ID from get_users.",
                },
                "user_logins": {
                    "type": "array",
                    "items": {"type": "string"},
                    "maxItems": 100,
                    "description": "Only these broadcasters' streams, by login name.",
                },
                "type": {
                    "type": "string",
                    "enum": ["all", "live"],
                    "default": "live",
                },
                "first": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 20,
                },
                "after": {"type": "string"},
                "before": _BEFORE,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "twitch.list_top_games",
        "provider": "twitch",
        "description": "Most-watched games on Twitch right now.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "first": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 20,
                },
                "after": {"type": "string"},
                "before": _BEFORE,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "twitch.get_games",
        "provider": "twitch",
        "description": "Resolve games by ID, name, or IGDB ID.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "ids": {"type": "array", "items": {"type": "string"}},
                "names": {"type": "array", "items": {"type": "string"}},
                "igdb_ids": {"type": "array", "items": {"type": "string"}},
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "twitch.get_videos",
        "provider": "twitch",
        "description": "Look up videos directly by ID. Complement to list_videos.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "maxItems": 100,
                },
            },
            "required": ["ids"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "twitch.get_channel_emotes",
        "provider": "twitch",
        "description": "Custom emotes for a broadcaster.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "broadcaster_id": _BROADCASTER_ID_FROM_SEARCH,
            },
            "required": ["broadcaster_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "twitch.get_global_emotes",
        "provider": "twitch",
        "description": "Global Twitch emotes.",
        "parameter_schema": {"type": "object"},
        "required_scopes": [],
    },
    {
        "capability_id": "twitch.get_chat_badges",
        "provider": "twitch",
        "description": "Chat badge sets for a broadcaster, or global badges when broadcaster_id is omitted.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "broadcaster_id": {
                    "type": "string",
                    "description": "Omit for global badges.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "twitch.get_cheermotes",
        "provider": "twitch",
        "description": "Cheermotes available to a channel (or default set if broadcaster_id is omitted).",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "broadcaster_id": {"type": "string"},
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "twitch.get_bits_leaderboard",
        "provider": "twitch",
        "description": "Cheering leaderboard for the signed-in broadcaster.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "count": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 10,
                },
                "period": {
                    "type": "string",
                    "enum": ["day", "week", "month", "year", "all"],
                    "default": "all",
                },
                "started_at": {"type": "string", "format": "date-time"},
                "user_id": {"type": "string"},
            },
        },
        "required_scopes": ["bits:read"],
    },
    {
        "capability_id": "twitch.list_channel_followers",
        "provider": "twitch",
        "description": "Users who follow the signed-in broadcaster.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": {
                    "type": "string",
                    "description": "Filter to one specific follower.",
                },
                "first": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 20,
                },
                "after": {"type": "string"},
            },
        },
        "required_scopes": ["moderator:read:followers"],
    },
    {
        "capability_id": "twitch.get_stream_schedule",
        "provider": "twitch",
        "description": "Read a broadcaster's stream schedule.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "broadcaster_id": _BROADCASTER_ID_FROM_SEARCH,
                "id": {"type": "array", "items": {"type": "string"}},
                "start_time": {"type": "string", "format": "date-time"},
                "first": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 25,
                    "default": 20,
                },
                "after": {"type": "string"},
            },
            "required": ["broadcaster_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "twitch.update_stream_schedule",
        "provider": "twitch",
        "description": "Update the signed-in broadcaster's schedule settings (vacation, timezone).",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "is_vacation_enabled": {"type": "boolean"},
                "vacation_start_time": {"type": "string", "format": "date-time"},
                "vacation_end_time": {"type": "string", "format": "date-time"},
                "timezone": {"type": "string"},
            },
        },
        "required_scopes": ["channel:manage:schedule"],
    },
    {
        "capability_id": "twitch.get_channel_goals",
        "provider": "twitch",
        "description": "Active creator goals (followers, subs, etc.) for the signed-in broadcaster.",
        "parameter_schema": {"type": "object"},
        "required_scopes": ["channel:read:goals"],
    },
    {
        "capability_id": "twitch.get_hype_train_events",
        "provider": "twitch",
        "description": "Removed by Twitch in 2026; use get_hype_train_status. Kept for existing grants.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "first": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 1,
                },
                "id": {"type": "string"},
            },
        },
        "required_scopes": ["channel:read:hype_train"],
    },
    {
        "capability_id": "twitch.start_raid",
        "provider": "twitch",
        "description": "Raid another channel from the signed-in broadcaster.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "to_broadcaster_id": _BROADCASTER_ID_FROM_SEARCH,
            },
            "required": ["to_broadcaster_id"],
        },
        "required_scopes": ["channel:manage:raids"],
    },
    {
        "capability_id": "twitch.cancel_raid",
        "provider": "twitch",
        "description": "Cancel a pending raid from the signed-in broadcaster.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {},
            "required": [],
        },
        "required_scopes": ["channel:manage:raids"],
    },
    {
        "capability_id": "twitch.ban_user",
        "provider": "twitch",
        "description": "Ban or time-out a user from a channel's chat. Omit duration for permanent ban.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "broadcaster_id": _BROADCASTER_ID_FROM_SEARCH,
                "user_id": {"type": "string"},
                "duration": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 1209600,
                    "description": "Seconds; omit for permanent ban.",
                },
                "reason": {"type": "string", "maxLength": 500},
            },
            "required": ["broadcaster_id", "user_id"],
        },
        "required_scopes": ["moderator:manage:banned_users"],
    },
    {
        "capability_id": "twitch.unban_user",
        "provider": "twitch",
        "description": "Remove a chat ban or time-out.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "broadcaster_id": _BROADCASTER_ID_FROM_SEARCH,
                "user_id": {"type": "string"},
            },
            "required": ["broadcaster_id", "user_id"],
        },
        "required_scopes": ["moderator:manage:banned_users"],
    },
    {
        "capability_id": "twitch.delete_chat_message",
        "provider": "twitch",
        "description": "Delete a single chat message, or clear all messages when message_id is omitted.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "broadcaster_id": _BROADCASTER_ID_FROM_SEARCH,
                "message_id": {
                    "type": "string",
                    "description": "Omit to clear the entire chat.",
                },
            },
            "required": ["broadcaster_id"],
        },
        "required_scopes": ["moderator:manage:chat_messages"],
    },
    {
        "capability_id": "twitch.update_chat_settings",
        "provider": "twitch",
        "description": "Update chat slow/sub-only/follower-only/emote-only/unique-chat settings.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "broadcaster_id": _BROADCASTER_ID_FROM_SEARCH,
                "slow_mode": {"type": "boolean"},
                "slow_mode_wait_time": {"type": "integer"},
                "follower_mode": {"type": "boolean"},
                "follower_mode_duration": {"type": "integer"},
                "subscriber_mode": {"type": "boolean"},
                "emote_mode": {"type": "boolean"},
                "unique_chat_mode": {"type": "boolean"},
                "non_moderator_chat_delay": {
                    "type": "boolean",
                    "description": "Hold non-moderator messages for review before they appear.",
                },
                "non_moderator_chat_delay_duration": {
                    "type": "integer",
                    "enum": [2, 4, 6],
                    "description": "Delay in seconds when non_moderator_chat_delay is on.",
                },
            },
            "required": ["broadcaster_id"],
        },
        "required_scopes": ["moderator:manage:chat_settings"],
    },
    {
        "capability_id": "twitch.check_automod_status",
        "provider": "twitch",
        "description": "Check whether AutoMod would flag messages in the signed-in broadcaster's chat. Read-only.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "messages": {
                    "type": "array",
                    "minItems": 1,
                    "maxItems": 100,
                    "description": "Messages to check, each with your own msg_id and the msg_text.",
                    "items": {
                        "type": "object",
                        "properties": {
                            "msg_id": {
                                "type": "string",
                                "description": "Caller-chosen ID used to match results to messages.",
                            },
                            "msg_text": {
                                "type": "string",
                                "description": "Message text to check.",
                            },
                        },
                        "required": ["msg_id", "msg_text"],
                    },
                },
            },
            "required": ["messages"],
        },
        "required_scopes": ["moderation:read"],
    },
    {
        "capability_id": "twitch.manage_held_automod_message",
        "provider": "twitch",
        "description": "Allow or deny a chat message that AutoMod is holding for review.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "msg_id": {
                    "type": "string",
                    "description": "ID of the held message, from the automod.message.hold event.",
                },
                "action": {
                    "type": "string",
                    "enum": ["ALLOW", "DENY"],
                    "description": "ALLOW posts the message to chat; DENY discards it.",
                },
            },
            "required": ["msg_id", "action"],
        },
        "required_scopes": ["moderator:manage:automod"],
    },
    {
        "capability_id": "twitch.get_automod_settings",
        "provider": "twitch",
        "description": "Read a channel's AutoMod filter levels. Signed-in user must be the broadcaster or a mod.",
        "parameter_schema": {
            "type": "object",
            "properties": {"broadcaster_id": _MODERATED_BROADCASTER_ID},
            "required": ["broadcaster_id"],
        },
        "required_scopes": ["moderator:read:automod_settings"],
    },
    {
        "capability_id": "twitch.update_automod_settings",
        "provider": "twitch",
        "description": "Replace a channel's AutoMod levels. Send overall_level or individual ones; omitted reset to 0.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "broadcaster_id": _MODERATED_BROADCASTER_ID,
                "overall_level": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": 4,
                    "description": "One level for all categories, 0 (off) to 4 (strictest).",
                },
                **{
                    name: {
                        "type": "integer",
                        "minimum": 0,
                        "maximum": 4,
                        "description": f"Filter level for {name.replace('_', ' ')}, 0 to 4.",
                    }
                    for name in (
                        "aggression",
                        "bullying",
                        "disability",
                        "misogyny",
                        "race_ethnicity_or_religion",
                        "sex_based_terms",
                        "sexuality_sex_or_gender",
                        "swearing",
                    )
                },
            },
            "required": ["broadcaster_id"],
        },
        "required_scopes": ["moderator:manage:automod_settings"],
    },
    {
        "capability_id": "twitch.list_banned_users",
        "provider": "twitch",
        "description": "Users banned or timed out from the signed-in broadcaster's chat.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_ids": _user_ids("get_users"),
                "first": _first(100, 20),
                "after": _AFTER,
                "before": _BEFORE,
            },
        },
        "required_scopes": ["moderation:read"],
    },
    {
        "capability_id": "twitch.list_unban_requests",
        "provider": "twitch",
        "description": "Unban requests for a channel, filtered by status.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "broadcaster_id": _MODERATED_BROADCASTER_ID,
                "status": {
                    "type": "string",
                    "enum": [
                        "pending",
                        "approved",
                        "denied",
                        "acknowledged",
                        "canceled",
                    ],
                    "description": "Only return requests in this state.",
                },
                "user_id": {
                    "type": "string",
                    "description": "Optional filter to requests from this user ID, from get_users.",
                },
                "first": _first(100, 20),
                "after": _AFTER,
            },
            "required": ["broadcaster_id", "status"],
        },
        "required_scopes": ["moderator:read:unban_requests"],
    },
    {
        "capability_id": "twitch.resolve_unban_request",
        "provider": "twitch",
        "description": "Approve or deny an unban request. Approving lifts the ban.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "broadcaster_id": _MODERATED_BROADCASTER_ID,
                "unban_request_id": {
                    "type": "string",
                    "description": "ID of the request, from list_unban_requests.",
                },
                "status": {
                    "type": "string",
                    "enum": ["approved", "denied"],
                    "description": "Resolution to apply.",
                },
                "resolution_text": {
                    "type": "string",
                    "maxLength": 500,
                    "description": "Optional note shown to the requesting user.",
                },
            },
            "required": ["broadcaster_id", "unban_request_id", "status"],
        },
        "required_scopes": ["moderator:manage:unban_requests"],
    },
    {
        "capability_id": "twitch.list_blocked_terms",
        "provider": "twitch",
        "description": "Terms blocked from a channel's chat.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "broadcaster_id": _MODERATED_BROADCASTER_ID,
                "first": _first(100, 20),
                "after": _AFTER,
            },
            "required": ["broadcaster_id"],
        },
        "required_scopes": ["moderator:read:blocked_terms"],
    },
    {
        "capability_id": "twitch.add_blocked_term",
        "provider": "twitch",
        "description": "Block a word or phrase from a channel's chat. Adding an existing term returns it unchanged.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "broadcaster_id": _MODERATED_BROADCASTER_ID,
                "text": {
                    "type": "string",
                    "minLength": 2,
                    "maxLength": 500,
                    "description": "Term to block. A * wildcard is allowed only at the start or end.",
                },
            },
            "required": ["broadcaster_id", "text"],
        },
        "required_scopes": ["moderator:manage:blocked_terms"],
    },
    {
        "capability_id": "twitch.remove_blocked_term",
        "provider": "twitch",
        "description": "Remove a blocked term from a channel's chat.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "broadcaster_id": _MODERATED_BROADCASTER_ID,
                "id": {
                    "type": "string",
                    "description": "Blocked term ID, from list_blocked_terms.",
                },
            },
            "required": ["broadcaster_id", "id"],
        },
        "required_scopes": ["moderator:manage:blocked_terms"],
    },
    {
        "capability_id": "twitch.list_moderated_channels",
        "provider": "twitch",
        "description": "Channels where the signed-in user is a moderator.",
        "parameter_schema": {
            "type": "object",
            "properties": {"first": _first(100, 20), "after": _AFTER},
        },
        "required_scopes": ["user:read:moderated_channels"],
    },
    {
        "capability_id": "twitch.list_moderators",
        "provider": "twitch",
        "description": "Moderators of the signed-in broadcaster's channel.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_ids": _user_ids("get_users"),
                "first": _first(100, 20),
                "after": _AFTER,
            },
        },
        "required_scopes": ["moderation:read"],
    },
    {
        "capability_id": "twitch.add_moderator",
        "provider": "twitch",
        "description": "Make a user a moderator of the signed-in broadcaster's channel. VIPs must lose VIP first.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"user_id": _TARGET_USER_ID},
            "required": ["user_id"],
        },
        "required_scopes": ["channel:manage:moderators"],
    },
    {
        "capability_id": "twitch.remove_moderator",
        "provider": "twitch",
        "description": "Remove a moderator from the signed-in broadcaster's channel.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": {
                    "type": "string",
                    "description": "Moderator's user ID, from list_moderators.",
                    "x-enum-from": "twitch.list_moderators",
                    "x-enum-value-path": "$.moderators[*].user_id",
                    "x-enum-label-path": "$.moderators[*].user_name",
                    "x-enum-has-more-path": "$.cursor",
                },
            },
            "required": ["user_id"],
        },
        "required_scopes": ["channel:manage:moderators"],
    },
    {
        "capability_id": "twitch.list_vips",
        "provider": "twitch",
        "description": "VIPs of the signed-in broadcaster's channel.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_ids": _user_ids("get_users"),
                "first": _first(100, 20),
                "after": _AFTER,
            },
        },
        "required_scopes": ["channel:read:vips"],
    },
    {
        "capability_id": "twitch.add_vip",
        "provider": "twitch",
        "description": "Give a user VIP status in the signed-in broadcaster's channel.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"user_id": _TARGET_USER_ID},
            "required": ["user_id"],
        },
        "required_scopes": ["channel:manage:vips"],
    },
    {
        "capability_id": "twitch.remove_vip",
        "provider": "twitch",
        "description": "Remove VIP status from a user in the signed-in broadcaster's channel.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": {
                    "type": "string",
                    "description": "VIP's user ID, from list_vips.",
                    "x-enum-from": "twitch.list_vips",
                    "x-enum-value-path": "$.vips[*].user_id",
                    "x-enum-label-path": "$.vips[*].user_name",
                    "x-enum-has-more-path": "$.cursor",
                },
            },
            "required": ["user_id"],
        },
        "required_scopes": ["channel:manage:vips"],
    },
    {
        "capability_id": "twitch.get_shield_mode_status",
        "provider": "twitch",
        "description": "Whether Shield Mode is active on a channel, and who last turned it on.",
        "parameter_schema": {
            "type": "object",
            "properties": {"broadcaster_id": _MODERATED_BROADCASTER_ID},
            "required": ["broadcaster_id"],
        },
        "required_scopes": ["moderator:read:shield_mode"],
    },
    {
        "capability_id": "twitch.update_shield_mode_status",
        "provider": "twitch",
        "description": "Turn Shield Mode on or off for a channel.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "broadcaster_id": _MODERATED_BROADCASTER_ID,
                "is_active": {
                    "type": "boolean",
                    "description": "True to activate Shield Mode, false to turn it off.",
                },
            },
            "required": ["broadcaster_id", "is_active"],
        },
        "required_scopes": ["moderator:manage:shield_mode"],
    },
    {
        "capability_id": "twitch.warn_chat_user",
        "provider": "twitch",
        "description": "Send a warning to a chat user. They must acknowledge it before chatting again.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "broadcaster_id": _MODERATED_BROADCASTER_ID,
                "user_id": _TARGET_USER_ID,
                "reason": {
                    "type": "string",
                    "maxLength": 500,
                    "description": "Reason shown to the warned user.",
                },
            },
            "required": ["broadcaster_id", "user_id", "reason"],
        },
        "required_scopes": ["moderator:manage:warnings"],
    },
    {
        "capability_id": "twitch.add_suspicious_user",
        "provider": "twitch",
        "description": "Mark a chat user as suspicious: monitored, or restricted so only mods see their messages.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "broadcaster_id": _MODERATED_BROADCASTER_ID,
                "user_id": _TARGET_USER_ID,
                "status": {
                    "type": "string",
                    "enum": ["ACTIVE_MONITORING", "RESTRICTED"],
                    "description": "Treatment to apply to the user.",
                },
            },
            "required": ["broadcaster_id", "user_id", "status"],
        },
        "required_scopes": ["moderator:manage:suspicious_users"],
    },
    {
        "capability_id": "twitch.remove_suspicious_user",
        "provider": "twitch",
        "description": "Clear suspicious-user treatment from a chat user.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "broadcaster_id": _MODERATED_BROADCASTER_ID,
                "user_id": _TARGET_USER_ID,
            },
            "required": ["broadcaster_id", "user_id"],
        },
        "required_scopes": ["moderator:manage:suspicious_users"],
    },
    {
        "capability_id": "twitch.get_emote_sets",
        "provider": "twitch",
        "description": "Emotes in one or more emote sets.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "emote_set_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "minItems": 1,
                    "maxItems": 25,
                    "description": "Emote set IDs, from the emote_set_id field of any emote listing.",
                },
            },
            "required": ["emote_set_ids"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "twitch.list_user_emotes",
        "provider": "twitch",
        "description": "Emotes the signed-in user can use in chat across Twitch.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "broadcaster_id": {
                    **_BROADCASTER_ID_FROM_SEARCH,
                    "description": "Optional channel whose follower emotes to include. Resolve from search_channels.",
                },
                "after": _AFTER,
            },
        },
        "required_scopes": ["user:read:emotes"],
    },
    {
        "capability_id": "twitch.get_chat_settings",
        "provider": "twitch",
        "description": "A channel's chat settings (slow, follower, subscriber, emote-only, unique chat).",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "broadcaster_id": _BROADCASTER_ID_FROM_SEARCH,
                "as_moderator": {
                    "type": "boolean",
                    "default": False,
                    "description": "Set true if you moderate the channel to include the non-moderator delay fields.",
                },
            },
            "required": ["broadcaster_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "twitch.get_shared_chat_session",
        "provider": "twitch",
        "description": "The shared chat session a channel is in, if any, with its participants.",
        "parameter_schema": {
            "type": "object",
            "properties": {"broadcaster_id": _BROADCASTER_ID_FROM_SEARCH},
            "required": ["broadcaster_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "twitch.send_chat_announcement",
        "provider": "twitch",
        "description": "Post a highlighted announcement in a channel's chat. You must be the broadcaster or a mod.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "broadcaster_id": _MODERATED_BROADCASTER_ID,
                "message": {
                    "type": "string",
                    "maxLength": 500,
                    "description": "Announcement text.",
                },
                "color": {
                    "type": "string",
                    "enum": ["blue", "green", "orange", "purple", "primary"],
                    "default": "primary",
                    "description": "Highlight color; primary uses the channel's accent color.",
                },
            },
            "required": ["broadcaster_id", "message"],
        },
        "required_scopes": ["moderator:manage:announcements"],
    },
    {
        "capability_id": "twitch.get_pinned_chat_message",
        "provider": "twitch",
        "description": "The message a moderator pinned in a channel's chat, if any.",
        "parameter_schema": {
            "type": "object",
            "properties": {"broadcaster_id": _MODERATED_BROADCASTER_ID},
            "required": ["broadcaster_id"],
        },
        "required_scopes": ["moderator:read:chat_messages"],
    },
    {
        "capability_id": "twitch.pin_chat_message",
        "provider": "twitch",
        "description": "Pin a chat message. Replaces any message already pinned by a moderator.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "broadcaster_id": _MODERATED_BROADCASTER_ID,
                "message_id": {
                    "type": "string",
                    "description": "Chat message ID, from send_chat_message or a chat event.",
                },
                "duration_seconds": {
                    "type": "integer",
                    "minimum": 30,
                    "maximum": 1800,
                    "description": "How long to pin, in seconds. Omit to pin until the stream ends.",
                },
            },
            "required": ["broadcaster_id", "message_id"],
        },
        "required_scopes": ["moderator:manage:chat_messages"],
    },
    {
        "capability_id": "twitch.update_pinned_chat_message",
        "provider": "twitch",
        "description": "Change how long the pinned chat message stays pinned, counted from now.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "broadcaster_id": _MODERATED_BROADCASTER_ID,
                "message_id": {
                    "type": "string",
                    "description": "Pinned message ID, from get_pinned_chat_message.",
                },
                "duration_seconds": {
                    "type": "integer",
                    "minimum": 30,
                    "maximum": 1800,
                    "description": "New pin duration in seconds. Omit to pin until the stream ends.",
                },
            },
            "required": ["broadcaster_id", "message_id"],
        },
        "required_scopes": ["moderator:manage:chat_messages"],
    },
    {
        "capability_id": "twitch.unpin_chat_message",
        "provider": "twitch",
        "description": "Unpin the pinned chat message.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "broadcaster_id": _MODERATED_BROADCASTER_ID,
                "message_id": {
                    "type": "string",
                    "description": "Pinned message ID, from get_pinned_chat_message.",
                },
            },
            "required": ["broadcaster_id", "message_id"],
        },
        "required_scopes": ["moderator:manage:chat_messages"],
    },
    {
        "capability_id": "twitch.get_user_chat_colors",
        "provider": "twitch",
        "description": "Chat name colors for up to 100 users.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "minItems": 1,
                    "maxItems": 100,
                    "description": "User IDs to look up, from get_users or get_chatters.",
                },
            },
            "required": ["user_ids"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "twitch.update_chat_color",
        "provider": "twitch",
        "description": "Change the signed-in user's chat name color. Hex colors need Turbo or Prime.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "color": {
                    "type": "string",
                    "description": "A named color such as blue or hot_pink, or a hex code like #9146FF.",
                },
            },
            "required": ["color"],
        },
        "required_scopes": ["user:manage:chat_color"],
    },
    {
        "capability_id": "twitch.list_custom_rewards",
        "provider": "twitch",
        "description": "Channel Points custom rewards on the signed-in broadcaster's channel.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "maxItems": 50,
                    "description": "Optional filter to these reward IDs.",
                },
                "only_manageable_rewards": {
                    "type": "boolean",
                    "default": False,
                    "description": "Only return rewards this app created and can change.",
                },
            },
        },
        "required_scopes": ["channel:read:redemptions"],
    },
    {
        "capability_id": "twitch.create_custom_reward",
        "provider": "twitch",
        "description": "Create a Channel Points custom reward on the signed-in broadcaster's channel.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "title": {
                    "type": "string",
                    "minLength": 1,
                    "maxLength": 45,
                    "description": "Reward title, unique among the channel's rewards.",
                },
                "cost": {
                    "type": "integer",
                    "minimum": 1,
                    "description": "Cost in Channel Points.",
                },
                **_REWARD_SETTINGS,
            },
            "required": ["title", "cost"],
        },
        "required_scopes": ["channel:manage:redemptions"],
    },
    {
        "capability_id": "twitch.update_custom_reward",
        "provider": "twitch",
        "description": "Change a custom reward this app created. Send only the fields to change.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "id": _REWARD_ID,
                "title": {
                    "type": "string",
                    "minLength": 1,
                    "maxLength": 45,
                    "description": "New reward title.",
                },
                "cost": {
                    "type": "integer",
                    "minimum": 1,
                    "description": "New cost in Channel Points.",
                },
                "is_paused": {
                    "type": "boolean",
                    "description": "Pause or resume redemptions.",
                },
                **_REWARD_SETTINGS,
            },
            "required": ["id"],
        },
        "required_scopes": ["channel:manage:redemptions"],
    },
    {
        "capability_id": "twitch.delete_custom_reward",
        "provider": "twitch",
        "description": "Delete a custom reward this app created. Its unfulfilled redemptions become fulfilled.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"id": _REWARD_ID},
            "required": ["id"],
        },
        "required_scopes": ["channel:manage:redemptions"],
    },
    {
        "capability_id": "twitch.list_custom_reward_redemptions",
        "provider": "twitch",
        "description": "Redemptions of one custom reward. Provide status, or ids to fetch specific ones.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "reward_id": {
                    **_REWARD_ID,
                    "description": "Reward ID, from list_custom_rewards. Must be created by this app.",
                },
                "status": {
                    "type": "string",
                    "enum": ["UNFULFILLED", "FULFILLED", "CANCELED"],
                    "description": "Only return redemptions in this state. Required unless ids is set.",
                },
                "ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "maxItems": 50,
                    "description": "Specific redemption IDs to fetch.",
                },
                "sort": {
                    "type": "string",
                    "enum": ["OLDEST", "NEWEST"],
                    "default": "OLDEST",
                    "description": "Order by redemption time.",
                },
                "first": _first(50, 20),
                "after": _AFTER,
            },
            "required": ["reward_id"],
        },
        "required_scopes": ["channel:read:redemptions"],
    },
    {
        "capability_id": "twitch.update_redemption_status",
        "provider": "twitch",
        "description": "Fulfill or cancel unfulfilled redemptions. Canceling refunds the viewer's points.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "reward_id": _REWARD_ID,
                "ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "minItems": 1,
                    "maxItems": 50,
                    "description": "Redemption IDs, from list_custom_reward_redemptions.",
                },
                "status": {
                    "type": "string",
                    "enum": ["FULFILLED", "CANCELED"],
                    "description": "New redemption state.",
                },
            },
            "required": ["reward_id", "ids", "status"],
        },
        "required_scopes": ["channel:manage:redemptions"],
    },
    {
        "capability_id": "twitch.list_channel_editors",
        "provider": "twitch",
        "description": "Users who are editors of the signed-in broadcaster's channel.",
        "parameter_schema": {"type": "object"},
        "required_scopes": ["channel:read:editors"],
    },
    {
        "capability_id": "twitch.get_ad_schedule",
        "provider": "twitch",
        "description": "Next and last ad break, snoozes left, and pre-roll free time for the signed-in broadcaster.",
        "parameter_schema": {"type": "object"},
        "required_scopes": ["channel:read:ads"],
    },
    {
        "capability_id": "twitch.start_commercial",
        "provider": "twitch",
        "description": "Run an ad break on the signed-in broadcaster's live stream. Partners and affiliates only.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "length": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 180,
                    "description": "Ad break length in seconds. Twitch may shorten it.",
                },
            },
            "required": ["length"],
        },
        "required_scopes": ["channel:edit:commercial"],
    },
    {
        "capability_id": "twitch.snooze_next_ad",
        "provider": "twitch",
        "description": "Push the next scheduled mid-roll ad back 5 minutes, if a snooze is available.",
        "destructive": True,
        "parameter_schema": {"type": "object"},
        "required_scopes": ["channel:manage:ads"],
    },
    {
        "capability_id": "twitch.get_extension_analytics",
        "provider": "twitch",
        "description": "Download links for analytics reports of extensions the signed-in user owns.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "extension_id": {
                    "type": "string",
                    "description": "Optional extension client ID from the Twitch developer console.",
                },
                "type": {
                    "type": "string",
                    "enum": ["overview_v2"],
                    "description": "Report type.",
                },
                "started_at": {
                    "type": "string",
                    "format": "date-time",
                    "description": "Report start date (RFC3339, time zeroed). Requires ended_at.",
                },
                "ended_at": {
                    "type": "string",
                    "format": "date-time",
                    "description": "Report end date (RFC3339, inclusive). Requires started_at.",
                },
                "first": _first(100, 20),
                "after": _AFTER,
            },
        },
        "required_scopes": ["analytics:read:extensions"],
    },
    {
        "capability_id": "twitch.get_game_analytics",
        "provider": "twitch",
        "description": "Download links for analytics reports of games the signed-in user owns.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "game_id": {
                    "type": "string",
                    "description": "Optional game ID, from search_categories or get_games.",
                },
                "type": {
                    "type": "string",
                    "enum": ["overview_v2"],
                    "description": "Report type.",
                },
                "started_at": {
                    "type": "string",
                    "format": "date-time",
                    "description": "Report start date within the last year (RFC3339). Requires ended_at.",
                },
                "ended_at": {
                    "type": "string",
                    "format": "date-time",
                    "description": "Report end date (RFC3339, inclusive). Requires started_at.",
                },
                "first": _first(100, 20),
                "after": _AFTER,
            },
        },
        "required_scopes": ["analytics:read:games"],
    },
    {
        "capability_id": "twitch.get_charity_campaign",
        "provider": "twitch",
        "description": "The signed-in broadcaster's active charity campaign, with amounts raised and target.",
        "parameter_schema": {"type": "object"},
        "required_scopes": ["channel:read:charity"],
    },
    {
        "capability_id": "twitch.list_charity_donations",
        "provider": "twitch",
        "description": "Donations to the signed-in broadcaster's active charity campaign.",
        "parameter_schema": {
            "type": "object",
            "properties": {"first": _first(100, 20), "after": _AFTER},
        },
        "required_scopes": ["channel:read:charity"],
    },
    {
        "capability_id": "twitch.list_custom_power_ups",
        "provider": "twitch",
        "description": "Custom Bits Power-ups on the signed-in broadcaster's channel.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "maxItems": 50,
                    "description": "Optional filter to these Power-up IDs.",
                },
            },
        },
        "required_scopes": ["bits:read"],
    },
    {
        "capability_id": "twitch.get_hype_train_status",
        "provider": "twitch",
        "description": "The signed-in broadcaster's current Hype Train, plus all-time high records.",
        "parameter_schema": {"type": "object"},
        "required_scopes": ["channel:read:hype_train"],
    },
    {
        "capability_id": "twitch.get_clips",
        "provider": "twitch",
        "description": "Look up clips directly by ID. Complement to list_clips.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "minItems": 1,
                    "maxItems": 100,
                    "description": "Clip IDs, from list_clips or create_clip.",
                },
            },
            "required": ["ids"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "twitch.create_clip_from_vod",
        "provider": "twitch",
        "description": "Create a clip from a past broadcast (VOD). The signed-in user must be an editor of the channel.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "broadcaster_id": {
                    **_BROADCASTER_ID_FROM_SEARCH,
                    "description": "Channel that owns the VOD. Resolve from search_channels.",
                },
                "vod_id": {
                    "type": "string",
                    "description": "VOD video ID, from list_videos.",
                },
                "vod_offset": {
                    "type": "integer",
                    "minimum": 5,
                    "description": "Seconds from the VOD start where the clip ends. Must be at least duration.",
                },
                "duration": {
                    "type": "number",
                    "minimum": 5,
                    "maximum": 60,
                    "default": 30,
                    "description": "Clip length in seconds.",
                },
                "title": {
                    "type": "string",
                    "minLength": 1,
                    "description": "Clip title.",
                },
            },
            "required": ["broadcaster_id", "vod_id", "vod_offset", "title"],
        },
        "required_scopes": ["editor:manage:clips"],
    },
    {
        "capability_id": "twitch.get_clip_downloads",
        "provider": "twitch",
        "description": "Temporary download URLs for clips. The signed-in user must be an editor of the channel.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "broadcaster_id": {
                    **_BROADCASTER_ID_FROM_SEARCH,
                    "description": "Channel that owns the clips. Resolve from search_channels.",
                },
                "clip_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "minItems": 1,
                    "maxItems": 10,
                    "description": "Clip IDs, from list_clips.",
                },
            },
            "required": ["broadcaster_id", "clip_ids"],
        },
        "required_scopes": ["editor:manage:clips"],
    },
    {
        "capability_id": "twitch.delete_videos",
        "provider": "twitch",
        "description": "Permanently delete videos from the signed-in broadcaster's channel.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "minItems": 1,
                    "maxItems": 5,
                    "description": "Video IDs to delete, from list_videos.",
                },
            },
            "required": ["ids"],
        },
        "required_scopes": ["channel:manage:videos"],
    },
    {
        "capability_id": "twitch.create_stream_marker",
        "provider": "twitch",
        "description": "Add a marker at the current moment of the signed-in broadcaster's live stream.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "description": {
                    "type": "string",
                    "maxLength": 140,
                    "description": "Optional note to help find the moment later.",
                },
            },
        },
        "required_scopes": ["channel:manage:broadcast"],
    },
    {
        "capability_id": "twitch.list_stream_markers",
        "provider": "twitch",
        "description": "Stream markers from one video, or from the signed-in broadcaster's latest stream.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "video_id": {
                    "type": "string",
                    "description": "Optional VOD ID, from list_videos. Omit for your most recent stream.",
                },
                "first": _first(100, 20),
                "after": _AFTER,
                "before": _BEFORE,
            },
        },
        "required_scopes": ["user:read:broadcast"],
    },
    {
        "capability_id": "twitch.get_schedule_icalendar",
        "provider": "twitch",
        "description": "A broadcaster's stream schedule as iCalendar text.",
        "parameter_schema": {
            "type": "object",
            "properties": {"broadcaster_id": _BROADCASTER_ID_FROM_SEARCH},
            "required": ["broadcaster_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "twitch.create_schedule_segment",
        "provider": "twitch",
        "description": "Add a one-off or weekly recurring broadcast to the signed-in broadcaster's schedule.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "start_time": {
                    "type": "string",
                    "format": "date-time",
                    "description": "Broadcast start time (RFC3339).",
                },
                "timezone": {
                    "type": "string",
                    "description": "IANA time zone for the broadcast, like America/New_York.",
                },
                "duration": {
                    "type": "integer",
                    "minimum": 30,
                    "maximum": 1380,
                    "description": "Planned length in minutes.",
                },
                "is_recurring": {
                    "type": "boolean",
                    "default": False,
                    "description": "True to repeat weekly.",
                },
                "category_id": _CATEGORY_ID,
                "title": {
                    "type": "string",
                    "maxLength": 140,
                    "description": "Broadcast title.",
                },
            },
            "required": ["start_time", "timezone", "duration"],
        },
        "required_scopes": ["channel:manage:schedule"],
    },
    {
        "capability_id": "twitch.update_schedule_segment",
        "provider": "twitch",
        "description": "Change or cancel a broadcast on the signed-in broadcaster's schedule.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "id": _SEGMENT_ID,
                "start_time": {
                    "type": "string",
                    "format": "date-time",
                    "description": "New start time (RFC3339).",
                },
                "timezone": {
                    "type": "string",
                    "description": "IANA time zone, like America/New_York.",
                },
                "duration": {
                    "type": "integer",
                    "minimum": 30,
                    "maximum": 1380,
                    "description": "New planned length in minutes.",
                },
                "category_id": _CATEGORY_ID,
                "title": {
                    "type": "string",
                    "maxLength": 140,
                    "description": "New broadcast title.",
                },
                "is_canceled": {
                    "type": "boolean",
                    "description": "True to cancel this occurrence.",
                },
            },
            "required": ["id"],
        },
        "required_scopes": ["channel:manage:schedule"],
    },
    {
        "capability_id": "twitch.delete_schedule_segment",
        "provider": "twitch",
        "description": "Remove a broadcast, or a whole recurring series, from the signed-in broadcaster's schedule.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"id": _SEGMENT_ID},
            "required": ["id"],
        },
        "required_scopes": ["channel:manage:schedule"],
    },
    {
        "capability_id": "twitch.list_polls",
        "provider": "twitch",
        "description": "Polls on the signed-in broadcaster's channel from the last 90 days, newest first.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "maxItems": 20,
                    "description": "Optional filter to these poll IDs, from create_poll.",
                },
                "first": _first(20, 20),
                "after": _AFTER,
            },
        },
        "required_scopes": ["channel:read:polls"],
    },
    {
        "capability_id": "twitch.list_predictions",
        "provider": "twitch",
        "description": "Predictions on the signed-in broadcaster's channel from the last 90 days, newest first.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "maxItems": 25,
                    "description": "Optional filter to these prediction IDs, from create_prediction.",
                },
                "first": _first(25, 20),
                "after": _AFTER,
            },
        },
        "required_scopes": ["channel:read:predictions"],
    },
    {
        "capability_id": "twitch.check_user_subscription",
        "provider": "twitch",
        "description": "Whether the signed-in user subscribes to a channel, and at which tier.",
        "parameter_schema": {
            "type": "object",
            "properties": {"broadcaster_id": _BROADCASTER_ID_FROM_FOLLOWS},
            "required": ["broadcaster_id"],
        },
        "required_scopes": ["user:read:subscriptions"],
    },
    {
        "capability_id": "twitch.update_user_description",
        "provider": "twitch",
        "description": "Change the signed-in user's channel description (About text).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "description": {
                    "type": "string",
                    "maxLength": 300,
                    "description": "New description. An empty string clears it.",
                },
            },
            "required": ["description"],
        },
        "required_scopes": ["user:edit"],
    },
    {
        "capability_id": "twitch.list_blocked_users",
        "provider": "twitch",
        "description": "Users the signed-in user has blocked.",
        "parameter_schema": {
            "type": "object",
            "properties": {"first": _first(100, 20), "after": _AFTER},
        },
        "required_scopes": ["user:read:blocked_users"],
    },
    {
        "capability_id": "twitch.block_user",
        "provider": "twitch",
        "description": "Block a user for the signed-in user. Blocked users cannot whisper or chat to them.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "target_user_id": _TARGET_USER_ID,
                "source_context": {
                    "type": "string",
                    "enum": ["chat", "whisper"],
                    "description": "Where the unwanted behavior happened.",
                },
                "reason": {
                    "type": "string",
                    "enum": ["harassment", "spam", "other"],
                    "description": "Why the user is being blocked.",
                },
            },
            "required": ["target_user_id"],
        },
        "required_scopes": ["user:manage:blocked_users"],
    },
    {
        "capability_id": "twitch.unblock_user",
        "provider": "twitch",
        "description": "Unblock a user the signed-in user blocked.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "target_user_id": {
                    "type": "string",
                    "description": "Blocked user's ID, from list_blocked_users.",
                    "x-enum-from": "twitch.list_blocked_users",
                    "x-enum-value-path": "$.blocked_users[*].user_id",
                    "x-enum-label-path": "$.blocked_users[*].display_name",
                    "x-enum-has-more-path": "$.cursor",
                },
            },
            "required": ["target_user_id"],
        },
        "required_scopes": ["user:manage:blocked_users"],
    },
    {
        "capability_id": "twitch.list_user_extensions",
        "provider": "twitch",
        "description": "Extensions the signed-in user has installed, active or not.",
        "parameter_schema": {"type": "object"},
        "required_scopes": ["user:read:broadcast"],
    },
    {
        "capability_id": "twitch.get_user_active_extensions",
        "provider": "twitch",
        "description": "Active extensions by slot for a user. user:read:broadcast adds in-development ones.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": {
                    "type": "string",
                    "description": "Optional user ID, from get_users. Omit for the signed-in user.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "twitch.update_user_extensions",
        "provider": "twitch",
        "description": "Activate, deactivate, or move installed extensions in the signed-in user's slots.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "panel": _extension_slots("Panel", 3, False),
                "overlay": _extension_slots("Overlay", 1, False),
                "component": _extension_slots("Component", 2, True),
            },
        },
        "required_scopes": ["user:edit:broadcast"],
    },
    {
        "capability_id": "twitch.send_whisper",
        "provider": "twitch",
        "description": "Send a private whisper from the signed-in user. Requires a verified phone number on the account.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "to_user_id": _TARGET_USER_ID,
                "message": {
                    "type": "string",
                    "minLength": 1,
                    "maxLength": 10000,
                    "description": "Whisper text. Twitch truncates to 500 characters for new recipients.",
                },
            },
            "required": ["to_user_id", "message"],
        },
        "required_scopes": ["user:manage:whispers"],
    },
    {
        "capability_id": "twitch.list_channel_teams",
        "provider": "twitch",
        "description": "Teams a broadcaster belongs to.",
        "parameter_schema": {
            "type": "object",
            "properties": {"broadcaster_id": _BROADCASTER_ID_FROM_SEARCH},
            "required": ["broadcaster_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "twitch.get_team",
        "provider": "twitch",
        "description": "A Twitch team and its members. Provide name or id.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "Team name as in its URL, like weightedblanket.",
                },
                "id": {
                    "type": "string",
                    "description": "Team ID, from list_channel_teams.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "twitch.list_content_classification_labels",
        "provider": "twitch",
        "description": "Content classification labels a channel can apply, with localized names.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "locale": {
                    "type": "string",
                    "default": "en-US",
                    "description": "Locale for names and descriptions, like en-US or de-DE.",
                },
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "twitch.list_extension_live_channels",
        "provider": "twitch",
        "description": "Live channels that have an extension installed or activated.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "extension_id": {
                    "type": "string",
                    "description": "Extension ID, from list_user_extensions or get_user_active_extensions.",
                },
                "first": _first(100, 20),
                "after": _AFTER,
            },
            "required": ["extension_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "twitch.get_released_extension",
        "provider": "twitch",
        "description": "Details of a released extension.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "extension_id": {
                    "type": "string",
                    "description": "Extension ID, from list_user_extensions or get_user_active_extensions.",
                },
                "extension_version": {
                    "type": "string",
                    "description": "Optional version. Omit for the latest released version.",
                },
            },
            "required": ["extension_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "twitch.list_game_videos",
        "provider": "twitch",
        "description": "Past broadcasts, highlights, or uploads in a game or category. Returns up to 500 videos.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "game_id": _CATEGORY_ID,
                "language": {
                    "type": "string",
                    "description": "Optional ISO 639-1 language code, such as en, or other.",
                },
                "type": {
                    "type": "string",
                    "enum": ["all", "archive", "highlight", "upload"],
                    "description": "Video type filter. Defaults to all.",
                },
                "period": {
                    "type": "string",
                    "enum": ["all", "day", "week", "month"],
                    "description": "Only videos published in this period. Defaults to all.",
                },
                "sort": {
                    "type": "string",
                    "enum": ["time", "views", "trending"],
                    "description": "Sort order. Defaults to time, newest first.",
                },
                "first": _first(100, 20),
                "after": _AFTER,
                "before": _BEFORE,
            },
            "required": ["game_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "twitch.get_guest_star_settings",
        "provider": "twitch",
        "description": "Guest Star settings for a channel: slot count, layout, audio, and mod controls. Beta.",
        "parameter_schema": {
            "type": "object",
            "properties": {"broadcaster_id": _GUEST_STAR_BROADCASTER_ID},
            "required": ["broadcaster_id"],
        },
        "required_scopes": ["moderator:read:guest_star"],
    },
    {
        "capability_id": "twitch.update_guest_star_settings",
        "provider": "twitch",
        "description": "Change the signed-in broadcaster's Guest Star settings. Beta.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "is_moderator_send_live_enabled": {
                    "type": "boolean",
                    "description": "Let Guest Star mods control whether an assigned guest is live.",
                },
                "slot_count": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 6,
                    "description": "Number of guest slots the call allows, 1 to 6.",
                },
                "is_browser_source_audio_enabled": {
                    "type": "boolean",
                    "description": "Whether browser sources for this channel play audio.",
                },
                "group_layout": {
                    "type": "string",
                    "enum": [
                        "TILED_LAYOUT",
                        "SCREENSHARE_LAYOUT",
                        "HORIZONTAL_LAYOUT",
                        "VERTICAL_LAYOUT",
                    ],
                    "description": "How live guests are laid out in the browser source.",
                },
                "regenerate_browser_sources": {
                    "type": "boolean",
                    "description": "True invalidates every existing browser source URL for the channel.",
                },
            },
        },
        "required_scopes": ["channel:manage:guest_star"],
    },
    {
        "capability_id": "twitch.get_guest_star_session",
        "provider": "twitch",
        "description": "The active Guest Star session on a channel, with each guest's slot and media state. Beta.",
        "parameter_schema": {
            "type": "object",
            "properties": {"broadcaster_id": _GUEST_STAR_BROADCASTER_ID},
            "required": ["broadcaster_id"],
        },
        "required_scopes": ["moderator:read:guest_star"],
    },
    {
        "capability_id": "twitch.create_guest_star_session",
        "provider": "twitch",
        "description": "Start a Guest Star session on your channel. Host must be in the call UI. Beta.",
        "destructive": True,
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["channel:manage:guest_star"],
    },
    {
        "capability_id": "twitch.end_guest_star_session",
        "provider": "twitch",
        "description": "End the signed-in broadcaster's Guest Star session for everyone. Beta.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"session_id": _GUEST_STAR_SESSION_ID},
            "required": ["session_id"],
        },
        "required_scopes": ["channel:manage:guest_star"],
    },
    {
        "capability_id": "twitch.list_guest_star_invites",
        "provider": "twitch",
        "description": "Pending Guest Star invites for a session, with each invitee's ready status. Beta.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "broadcaster_id": _GUEST_STAR_BROADCASTER_ID,
                "session_id": _GUEST_STAR_SESSION_ID,
            },
            "required": ["broadcaster_id", "session_id"],
        },
        "required_scopes": ["moderator:read:guest_star"],
    },
    {
        "capability_id": "twitch.send_guest_star_invite",
        "provider": "twitch",
        "description": "Invite a user to a Guest Star session in progress. Beta.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "broadcaster_id": _GUEST_STAR_BROADCASTER_ID,
                "session_id": _GUEST_STAR_SESSION_ID,
                "guest_id": {
                    **_GUEST_ID,
                    "description": "Twitch user ID of the user to invite, from get_users.",
                },
            },
            "required": ["broadcaster_id", "session_id", "guest_id"],
        },
        "required_scopes": ["moderator:manage:guest_star"],
    },
    {
        "capability_id": "twitch.delete_guest_star_invite",
        "provider": "twitch",
        "description": "Revoke a pending Guest Star invite. Beta.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "broadcaster_id": _GUEST_STAR_BROADCASTER_ID,
                "session_id": _GUEST_STAR_SESSION_ID,
                "guest_id": _GUEST_ID,
            },
            "required": ["broadcaster_id", "session_id", "guest_id"],
        },
        "required_scopes": ["moderator:manage:guest_star"],
    },
    {
        "capability_id": "twitch.assign_guest_star_slot",
        "provider": "twitch",
        "description": "Put an invited guest who is ready to join into a Guest Star slot. Beta.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "broadcaster_id": _GUEST_STAR_BROADCASTER_ID,
                "session_id": _GUEST_STAR_SESSION_ID,
                "guest_id": _GUEST_ID,
                "slot_id": {
                    "type": "string",
                    "description": "Slot to assign, 1 up to the slot_count from get_guest_star_settings.",
                },
            },
            "required": ["broadcaster_id", "session_id", "guest_id", "slot_id"],
        },
        "required_scopes": ["moderator:manage:guest_star"],
    },
    {
        "capability_id": "twitch.update_guest_star_slot",
        "provider": "twitch",
        "description": "Move a guest to another Guest Star slot. A guest already in that slot is swapped. Beta.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "broadcaster_id": _GUEST_STAR_BROADCASTER_ID,
                "session_id": _GUEST_STAR_SESSION_ID,
                "source_slot_id": {
                    **_GUEST_STAR_SLOT_ID,
                    "description": "Slot the guest is in now, from get_guest_star_session.",
                },
                "destination_slot_id": {
                    **_GUEST_STAR_SLOT_ID,
                    "description": "Slot to move the guest to, from get_guest_star_session.",
                },
            },
            "required": ["broadcaster_id", "session_id", "source_slot_id"],
        },
        "required_scopes": ["moderator:manage:guest_star"],
    },
    {
        "capability_id": "twitch.delete_guest_star_slot",
        "provider": "twitch",
        "description": "Remove a guest from their Guest Star slot, cutting their access to the call. Beta.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "broadcaster_id": _GUEST_STAR_BROADCASTER_ID,
                "session_id": _GUEST_STAR_SESSION_ID,
                "guest_id": _GUEST_ID,
                "slot_id": _GUEST_STAR_SLOT_ID,
                "should_reinvite_guest": {
                    "type": "boolean",
                    "description": "True sends the guest back to the invite queue.",
                },
            },
            "required": ["broadcaster_id", "session_id", "guest_id", "slot_id"],
        },
        "required_scopes": ["moderator:manage:guest_star"],
    },
    {
        "capability_id": "twitch.update_guest_star_slot_settings",
        "provider": "twitch",
        "description": "Change a Guest Star slot's audio, video, live state, or volume. Beta.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "broadcaster_id": _GUEST_STAR_BROADCASTER_ID,
                "session_id": _GUEST_STAR_SESSION_ID,
                "slot_id": _GUEST_STAR_SLOT_ID,
                "is_audio_enabled": {
                    "type": "boolean",
                    "description": "False mutes the slot in every view.",
                },
                "is_video_enabled": {
                    "type": "boolean",
                    "description": "False hides the slot's video in every view.",
                },
                "is_live": {
                    "type": "boolean",
                    "description": "Whether the slot shows in the broadcast browser source.",
                },
                "volume": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": 100,
                    "description": "Slot volume in shared views, 0 to 100.",
                },
            },
            "required": ["broadcaster_id", "session_id", "slot_id"],
        },
        "required_scopes": ["moderator:manage:guest_star"],
    },
]
