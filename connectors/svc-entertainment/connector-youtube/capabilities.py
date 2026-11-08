"""YouTube Data API v3 connector capability declarations.

Scope strategy: most read capabilities accept either OAuth (any scope;
``youtube.readonly`` is sufficient) or an API key. Write capabilities need the
full ``youtube`` scope; caption reads and comment and caption management need
``youtube.force-ssl``. Capabilities that depend on ``mine=true`` (own channel,
own uploads, own subscriptions) and every write require OAuth and cannot be
served with an API key.
"""

SCOPE_READONLY = "https://www.googleapis.com/auth/youtube.readonly"
SCOPE_MANAGE = "https://www.googleapis.com/auth/youtube"
SCOPE_FORCE_SSL = "https://www.googleapis.com/auth/youtube.force-ssl"


def _channel_id_prop():
    return {
        "type": "string",
        "description": "YouTube channel ID (UC...) from a prior search or list_channels result.",
    }


def _video_id_prop():
    return {
        "type": "string",
        "description": "YouTube video ID (11 chars) from a prior search or list_videos result.",
    }


def _playlist_id_prop():
    return {
        "type": "string",
        "description": "YouTube playlist ID (PL.../UU.../FL...) from a prior list_playlists or list_my_uploads result.",
        "x-enum-from": "youtube.list_playlists",
        "x-enum-value-path": "$.playlists[*].id",
        "x-enum-label-path": "$.playlists[*].snippet.title",
    }


_MAX_RESULTS_PROP = {
    "type": "integer",
    "minimum": 1,
    "maximum": 50,
    "default": 25,
    "description": "Items per page (YouTube caps at 50).",
}

_PAGE_TOKEN_PROP = {
    "type": "string",
    "description": "Pagination cursor from a prior response's next_page_token.",
}

_PART_PROP = {
    "type": "array",
    "items": {"type": "string"},
    "description": "YouTube `part` parameter controlling which resource fields are returned. Larger part sets cost more quota units.",
}

_HL_PROP = {
    "type": "string",
    "description": "Language for returned labels, e.g. en or fr, from list_i18n_languages.",
}

_LANGUAGE_PROP = {
    "type": "string",
    "description": "Language of the title and description, from list_i18n_languages.",
    "x-enum-from": "youtube.list_i18n_languages",
    "x-enum-value-path": "$.languages[*].snippet.hl",
    "x-enum-label-path": "$.languages[*].snippet.name",
}

_PRIVACY_PROP = {
    "type": "string",
    "enum": ["public", "unlisted", "private"],
    "description": "Who can see it.",
}

_PODCAST_PROP = {
    "type": "string",
    "enum": ["enabled", "disabled"],
    "description": "Whether the playlist is marked as a podcast.",
}

_PLAYLIST_ITEM_ID_PROP = {
    "type": "string",
    "description": "Playlist item ID from list_playlist_items.",
}

_COMMENT_ID_PROP = {
    "type": "string",
    "description": "Comment ID from list_comment_threads or list_comments.",
}

_COMMENT_TEXT_PROP = {
    "type": "string",
    "minLength": 1,
    "maxLength": 10000,
    "description": "Comment text to post.",
}

_SECTION_ID_PROP = {
    "type": "string",
    "description": "Channel section ID from list_channel_sections with mine=true.",
    "x-enum-from": "youtube.list_channel_sections",
    "x-enum-value-path": "$.sections[*].id",
    "x-enum-label-path": "$.sections[*].snippet.title",
}

_SECTION_POSITION_PROP = {
    "type": "integer",
    "minimum": 0,
    "description": "Zero-based position of the section on the channel page.",
}

_SECTION_PLAYLISTS_PROP = {
    "type": "array",
    "items": {"type": "string"},
    "description": "Playlist IDs shown in the section, from list_playlists. singlePlaylist takes exactly one.",
}

_SECTION_CHANNELS_PROP = {
    "type": "array",
    "items": {"type": "string"},
    "description": "Channel IDs shown in a multipleChannels section, from list_channels.",
}

_CAPTION_ID_PROP = {
    "type": "string",
    "description": "Caption track ID from list_captions.",
}

_BROADCAST_ID_PROP = {
    "type": "string",
    "description": "Live broadcast ID from list_live_broadcasts.",
    "x-enum-from": "youtube.list_live_broadcasts",
    "x-enum-value-path": "$.broadcasts[*].id",
    "x-enum-label-path": "$.broadcasts[*].snippet.title",
}

_STREAM_ID_PROP = {
    "type": "string",
    "description": "Live video stream ID from list_live_streams.",
    "x-enum-from": "youtube.list_live_streams",
    "x-enum-value-path": "$.streams[*].id",
    "x-enum-label-path": "$.streams[*].snippet.title",
}

_LIVE_CHAT_ID_PROP = {
    "type": "string",
    "description": "Live chat ID from a broadcast's snippet.liveChatId in list_live_broadcasts.",
    "x-enum-from": "youtube.list_live_broadcasts",
    "x-enum-value-path": "$.broadcasts[*].snippet.liveChatId",
    "x-enum-label-path": "$.broadcasts[*].snippet.title",
}

_BROADCAST_SETTINGS_PROPS = {
    "privacy_status": _PRIVACY_PROP,
    "self_declared_made_for_kids": {
        "type": "boolean",
        "description": "Whether you declare the broadcast as made for kids.",
    },
    "enable_auto_start": {
        "type": "boolean",
        "description": "Go live automatically when the bound stream starts.",
    },
    "enable_auto_stop": {
        "type": "boolean",
        "description": "End the broadcast automatically when the stream stops.",
    },
    "enable_dvr": {
        "type": "boolean",
        "description": "Let viewers pause and rewind while live.",
    },
    "enable_embed": {
        "type": "boolean",
        "description": "Allow the broadcast to be embedded on other sites.",
    },
    "record_from_start": {
        "type": "boolean",
        "description": "Keep a recording of the broadcast as a video.",
    },
    "latency_preference": {
        "type": "string",
        "enum": ["normal", "low", "ultraLow"],
        "description": "Latency mode; lower latency disables some features.",
    },
    "closed_captions_type": {
        "type": "string",
        "enum": [
            "closedCaptionsDisabled",
            "closedCaptionsHttpPost",
            "closedCaptionsEmbedded",
        ],
        "description": "How captions are delivered for the broadcast.",
    },
    "enable_monitor_stream": {
        "type": "boolean",
        "description": "Enable the private monitor stream used for testing before going live.",
    },
    "broadcast_stream_delay_ms": {
        "type": "integer",
        "minimum": 0,
        "description": "Delay in ms added to the public stream when the monitor stream is on.",
    },
}

_CAPTION_CONTENT_PROP = {
    "type": "string",
    "minLength": 1,
    "maxLength": 1000000,
    "description": "Full caption file text with timings, e.g. the contents of an .srt or .vtt file.",
}

_LOCALIZED_HL_PROP = {
    "type": "string",
    "description": "Return localized titles and descriptions in this language, from list_i18n_languages.",
}

_EMBED_SIZE_PROPS = {
    "max_width": {
        "type": "integer",
        "minimum": 72,
        "maximum": 8192,
        "description": "Max width in pixels of the player.embedHtml iframe.",
    },
    "max_height": {
        "type": "integer",
        "minimum": 72,
        "maximum": 8192,
        "description": "Max height in pixels of the player.embedHtml iframe.",
    },
}


CAPABILITIES = [
    {
        "capability_id": "youtube.search",
        "provider": "youtube",
        "description": "Search YouTube videos, channels, and playlists. Costs 100 quota units per call (most expensive endpoint).",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "q": {
                    "type": "string",
                    "description": "Free-text search query.",
                },
                "part": _PART_PROP,
                "type": {
                    "type": "array",
                    "items": {
                        "type": "string",
                        "enum": ["video", "channel", "playlist"],
                    },
                    "description": "Resource types to include.",
                },
                "channel_id": _channel_id_prop(),
                "order": {
                    "type": "string",
                    "enum": [
                        "date",
                        "rating",
                        "relevance",
                        "title",
                        "videoCount",
                        "viewCount",
                    ],
                },
                "region_code": {
                    "type": "string",
                    "description": "ISO 3166-1 alpha-2 country code.",
                },
                "relevance_language": {"type": "string"},
                "safe_search": {
                    "type": "string",
                    "enum": ["none", "moderate", "strict"],
                },
                "published_after": {"type": "string", "format": "date-time"},
                "published_before": {"type": "string", "format": "date-time"},
                "video_duration": {
                    "type": "string",
                    "enum": ["any", "short", "medium", "long"],
                },
                "video_definition": {
                    "type": "string",
                    "enum": ["any", "high", "standard"],
                },
                "for_mine": {
                    "type": "boolean",
                    "description": "Only the signed-in user's videos. Requires OAuth and type=video.",
                },
                "event_type": {
                    "type": "string",
                    "enum": ["completed", "live", "upcoming"],
                    "description": "Only broadcasts in this state. Requires type=video.",
                },
                "video_type": {
                    "type": "string",
                    "enum": ["any", "episode", "movie"],
                    "description": "Only this kind of video. Requires type=video.",
                },
                "video_caption": {
                    "type": "string",
                    "enum": ["any", "closedCaption", "none"],
                    "description": "Filter on whether videos have captions. Requires type=video.",
                },
                "video_license": {
                    "type": "string",
                    "enum": ["any", "creativeCommon", "youtube"],
                    "description": "Only videos with this license. Requires type=video.",
                },
                "video_embeddable": {
                    "type": "string",
                    "enum": ["any", "true"],
                    "description": "Set true for only embeddable videos. Requires type=video.",
                },
                "video_syndicated": {
                    "type": "string",
                    "enum": ["any", "true"],
                    "description": "Set true for only videos playable outside youtube.com. Requires type=video.",
                },
                "video_dimension": {
                    "type": "string",
                    "enum": ["2d", "3d", "any"],
                    "description": "Only 2D or 3D videos. Requires type=video.",
                },
                "video_paid_product_placement": {
                    "type": "string",
                    "enum": ["any", "true"],
                    "description": "Set true for only videos with paid promotion. Requires type=video.",
                },
                "video_category_id": {
                    "type": "string",
                    "description": "Category ID from list_video_categories. Requires type=video.",
                },
                "topic_id": {
                    "type": "string",
                    "description": "Freebase topic ID (e.g. /m/04rlf for music) to filter on.",
                },
                "channel_type": {
                    "type": "string",
                    "enum": ["any", "show"],
                    "description": "Restrict channel results to shows.",
                },
                "location": {
                    "type": "string",
                    "description": "Latitude,longitude centre point, e.g. 37.42307,-122.08427. Needs location_radius.",
                },
                "location_radius": {
                    "type": "string",
                    "description": "Radius around location, e.g. 10km or 5mi (max 1000km).",
                },
                "max_results": _MAX_RESULTS_PROP,
                "page_token": _PAGE_TOKEN_PROP,
            },
        },
        "required_scopes": ["https://www.googleapis.com/auth/youtube.readonly"],
        "scope_options": [
            {
                "scope": "https://www.googleapis.com/auth/youtube.readonly",
                "label": "Public read-only (search, video/channel/playlist metadata, public comments). Compatible with API-key auth.",
                "capabilities": [
                    "youtube.search",
                    "youtube.list_videos",
                    "youtube.get_video",
                    "youtube.list_channels",
                    "youtube.list_playlists",
                    "youtube.list_playlist_items",
                    "youtube.list_subscriptions",
                    "youtube.list_comment_threads",
                    "youtube.list_comments",
                    "youtube.list_channel_sections",
                    "youtube.list_video_categories",
                    "youtube.list_activities",
                    "youtube.list_video_abuse_report_reasons",
                    "youtube.batch_get_video_stats",
                    "youtube.get_video_trainability",
                    "youtube.list_i18n_languages",
                    "youtube.list_i18n_regions",
                ],
                "default": True,
            },
            {
                "scope": "https://www.googleapis.com/auth/youtube.readonly",
                "label": "Authenticated user's own resources (mine=true: own channel, uploads, subscriptions). Requires OAuth, not API key.",
                "capabilities": [
                    "youtube.get_my_channel",
                    "youtube.list_my_uploads",
                    "youtube.get_video_ratings",
                    "youtube.list_playlist_images",
                    "youtube.list_live_broadcasts",
                    "youtube.list_live_streams",
                    "youtube.list_live_chat_messages",
                    "youtube.list_live_chat_moderators",
                    "youtube.list_super_chat_events",
                ],
                "default": False,
            },
            {
                "scope": SCOPE_MANAGE,
                "label": "Manage your YouTube account: edit and delete videos, playlists, subscriptions, ratings, and channel layout.",
                "capabilities": [
                    "youtube.update_video",
                    "youtube.rate_video",
                    "youtube.report_video_abuse",
                    "youtube.delete_video",
                    "youtube.create_playlist",
                    "youtube.update_playlist",
                    "youtube.delete_playlist",
                    "youtube.add_playlist_item",
                    "youtube.update_playlist_item",
                    "youtube.delete_playlist_item",
                    "youtube.delete_playlist_image",
                    "youtube.subscribe",
                    "youtube.unsubscribe",
                    "youtube.update_channel",
                    "youtube.create_channel_section",
                    "youtube.update_channel_section",
                    "youtube.delete_channel_section",
                    "youtube.unset_watermark",
                ],
                "default": False,
            },
            {
                "scope": SCOPE_FORCE_SSL,
                "label": "Post, edit, moderate, and delete comments; download and manage caption tracks.",
                "capabilities": [
                    "youtube.list_channel_comment_threads",
                    "youtube.list_captions",
                    "youtube.create_comment_thread",
                    "youtube.reply_to_comment",
                    "youtube.update_comment",
                    "youtube.set_comment_moderation_status",
                    "youtube.delete_comment",
                    "youtube.download_caption",
                    "youtube.update_caption",
                    "youtube.delete_caption",
                    "youtube.upload_caption",
                    "youtube.replace_caption",
                ],
                "default": False,
            },
            {
                "scope": SCOPE_MANAGE,
                "label": "Run live streams: schedule and control broadcasts, post to and moderate live chat.",
                "capabilities": [
                    "youtube.create_live_broadcast",
                    "youtube.update_live_broadcast",
                    "youtube.delete_live_broadcast",
                    "youtube.bind_live_broadcast",
                    "youtube.transition_live_broadcast",
                    "youtube.insert_live_cuepoint",
                    "youtube.create_live_stream",
                    "youtube.update_live_stream",
                    "youtube.delete_live_stream",
                    "youtube.send_live_chat_message",
                    "youtube.create_live_chat_poll",
                    "youtube.close_live_chat_poll",
                    "youtube.delete_live_chat_message",
                    "youtube.add_live_chat_moderator",
                    "youtube.remove_live_chat_moderator",
                    "youtube.ban_live_chat_user",
                    "youtube.unban_live_chat_user",
                ],
                "default": False,
            },
        ],
    },
    {
        "capability_id": "youtube.list_videos",
        "provider": "youtube",
        "description": "List videos by IDs, by chart (e.g. mostPopular), or by your rating. Cost: 1 quota unit.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "video_ids": {
                    "type": "array",
                    "items": _video_id_prop(),
                    "description": "Video IDs to fetch (mutually exclusive with chart).",
                },
                "chart": {
                    "type": "string",
                    "enum": ["mostPopular"],
                    "description": "Chart name (currently only mostPopular).",
                },
                "region_code": {
                    "type": "string",
                    "description": "ISO 3166-1 alpha-2 country code (used with chart).",
                },
                "video_category_id": {
                    "type": "string",
                    "description": "YouTube video category ID (used with chart).",
                },
                "my_rating": {
                    "type": "string",
                    "enum": ["like", "dislike"],
                    "description": "List videos the signed-in user liked or disliked. Requires OAuth.",
                },
                "hl": _LOCALIZED_HL_PROP,
                **_EMBED_SIZE_PROPS,
                "part": _PART_PROP,
                "max_results": _MAX_RESULTS_PROP,
                "page_token": _PAGE_TOKEN_PROP,
            },
        },
        "required_scopes": ["https://www.googleapis.com/auth/youtube.readonly"],
    },
    {
        "capability_id": "youtube.get_video",
        "provider": "youtube",
        "description": "Get a single video's metadata by ID. Cost: 1 quota unit.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "video_id": _video_id_prop(),
                "hl": _LOCALIZED_HL_PROP,
                **_EMBED_SIZE_PROPS,
                "part": _PART_PROP,
            },
            "required": ["video_id"],
        },
        "required_scopes": ["https://www.googleapis.com/auth/youtube.readonly"],
    },
    {
        "capability_id": "youtube.list_channels",
        "provider": "youtube",
        "description": "List channels by IDs, handle, username, or mine=true. Cost: 1 quota unit. `mine=true` requires OAuth.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "channel_ids": {
                    "type": "array",
                    "items": _channel_id_prop(),
                },
                "for_handle": {
                    "type": "string",
                    "description": "Channel handle (e.g. @MrBeast).",
                },
                "for_username": {
                    "type": "string",
                    "description": "Legacy username (mostly deprecated).",
                },
                "mine": {
                    "type": "boolean",
                    "description": "Return the authenticated user's channels. Requires OAuth.",
                },
                "hl": _LOCALIZED_HL_PROP,
                "part": _PART_PROP,
                "max_results": _MAX_RESULTS_PROP,
                "page_token": _PAGE_TOKEN_PROP,
            },
        },
        "required_scopes": ["https://www.googleapis.com/auth/youtube.readonly"],
    },
    {
        "capability_id": "youtube.get_my_channel",
        "provider": "youtube",
        "description": "Get the authenticated user's channel (channels.list?mine=true). Cost: 1 quota unit. Requires OAuth (API-key auth not supported).",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "part": _PART_PROP,
            },
        },
        "required_scopes": ["https://www.googleapis.com/auth/youtube.readonly"],
    },
    {
        "capability_id": "youtube.list_playlists",
        "provider": "youtube",
        "description": "List playlists by channel_id, IDs, or mine=true. Cost: 1 quota unit. `mine=true` requires OAuth.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "channel_id": _channel_id_prop(),
                "playlist_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                },
                "mine": {
                    "type": "boolean",
                    "description": "Return the authenticated user's playlists. Requires OAuth.",
                },
                "hl": _LOCALIZED_HL_PROP,
                "part": _PART_PROP,
                "max_results": _MAX_RESULTS_PROP,
                "page_token": _PAGE_TOKEN_PROP,
            },
        },
        "required_scopes": ["https://www.googleapis.com/auth/youtube.readonly"],
    },
    {
        "capability_id": "youtube.list_playlist_items",
        "provider": "youtube",
        "description": "List items in a playlist. Cost: 1 quota unit.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "playlist_id": _playlist_id_prop(),
                "video_id": _video_id_prop(),
                "part": _PART_PROP,
                "max_results": _MAX_RESULTS_PROP,
                "page_token": _PAGE_TOKEN_PROP,
            },
            "required": ["playlist_id"],
        },
        "required_scopes": ["https://www.googleapis.com/auth/youtube.readonly"],
    },
    {
        "capability_id": "youtube.list_subscriptions",
        "provider": "youtube",
        "description": "List subscriptions by channel_id or mine=true. Cost: 1 quota unit. `mine=true` requires OAuth.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "channel_id": _channel_id_prop(),
                "mine": {
                    "type": "boolean",
                    "description": "Return the authenticated user's subscriptions. Requires OAuth.",
                },
                "my_subscribers": {
                    "type": "boolean",
                    "description": "List channels subscribed to the signed-in user, newest first. Requires OAuth.",
                },
                "my_recent_subscribers": {
                    "type": "boolean",
                    "description": "List the signed-in user's recent subscribers. Requires OAuth.",
                },
                "subscription_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Subscription IDs to fetch, from a prior list_subscriptions result.",
                },
                "for_channel_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Only subscriptions to these channel IDs, from list_channels.",
                },
                "order": {
                    "type": "string",
                    "enum": ["alphabetical", "relevance", "unread"],
                },
                "part": _PART_PROP,
                "max_results": _MAX_RESULTS_PROP,
                "page_token": _PAGE_TOKEN_PROP,
            },
        },
        "required_scopes": ["https://www.googleapis.com/auth/youtube.readonly"],
    },
    {
        "capability_id": "youtube.list_comment_threads",
        "provider": "youtube",
        "description": "List top-level comment threads on a video. Cost: 1 quota unit.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "video_id": _video_id_prop(),
                "order": {"type": "string", "enum": ["time", "relevance"]},
                "search_terms": {
                    "type": "string",
                    "description": "Filter to comments matching this substring.",
                },
                "text_format": {"type": "string", "enum": ["html", "plainText"]},
                "part": _PART_PROP,
                "max_results": _MAX_RESULTS_PROP,
                "page_token": _PAGE_TOKEN_PROP,
            },
            "required": ["video_id"],
        },
        "required_scopes": ["https://www.googleapis.com/auth/youtube.readonly"],
    },
    {
        "capability_id": "youtube.list_my_uploads",
        "provider": "youtube",
        "description": "List the authenticated user's uploaded videos. Cost ~2 quota units. Requires OAuth (API-key auth not supported).",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "part": _PART_PROP,
                "max_results": _MAX_RESULTS_PROP,
                "page_token": _PAGE_TOKEN_PROP,
            },
        },
        "required_scopes": ["https://www.googleapis.com/auth/youtube.readonly"],
    },
    {
        "capability_id": "youtube.list_comments",
        "provider": "youtube",
        "description": "List replies to a parent comment, or fetch comments directly by ID. Cost: 1 quota unit.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "parent_id": {
                    "type": "string",
                    "description": "Comment ID whose replies to list.",
                },
                "comment_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Direct lookup by comment ID.",
                },
                "text_format": {"type": "string", "enum": ["html", "plainText"]},
                "part": _PART_PROP,
                "max_results": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 20,
                },
                "page_token": _PAGE_TOKEN_PROP,
            },
        },
        "required_scopes": ["https://www.googleapis.com/auth/youtube.readonly"],
    },
    {
        "capability_id": "youtube.list_channel_sections",
        "provider": "youtube",
        "description": "List channel-page sections (curated playlists, channel rows, recent uploads). Cost: 1 quota unit. Set mine=true for the signed-in user's sections.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "channel_id": _channel_id_prop(),
                "section_ids": {"type": "array", "items": {"type": "string"}},
                "mine": {
                    "type": "boolean",
                    "description": "Own channel sections (OAuth-only).",
                },
                "hl": _LOCALIZED_HL_PROP,
                "part": _PART_PROP,
            },
        },
        "required_scopes": ["https://www.googleapis.com/auth/youtube.readonly"],
    },
    {
        "capability_id": "youtube.list_captions",
        "provider": "youtube",
        "description": "List caption tracks attached to a video. Cost: 50 quota units (expensive). OAuth-only.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "video_id": _video_id_prop(),
                "caption_ids": {"type": "array", "items": {"type": "string"}},
                "part": _PART_PROP,
            },
            "required": ["video_id"],
        },
        "required_scopes": [SCOPE_FORCE_SSL],
    },
    {
        "capability_id": "youtube.list_video_categories",
        "provider": "youtube",
        "description": "List available video categories for a region. Cost: 1 quota unit. Backs the video_category_id enum on list_videos chart mode.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "region_code": {
                    "type": "string",
                    "description": "ISO 3166-1 alpha-2 region code (defaults to US).",
                },
                "category_ids": {"type": "array", "items": {"type": "string"}},
            },
        },
        "required_scopes": ["https://www.googleapis.com/auth/youtube.readonly"],
    },
    {
        "capability_id": "youtube.list_activities",
        "provider": "youtube",
        "description": "Recent activity events for a channel (uploads, playlist adds, likes — when public). Cost: 1 quota unit.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "channel_id": _channel_id_prop(),
                "mine": {
                    "type": "boolean",
                    "description": "Own channel activities (OAuth-only).",
                },
                "published_after": {"type": "string", "format": "date-time"},
                "published_before": {"type": "string", "format": "date-time"},
                "region_code": {"type": "string"},
                "part": _PART_PROP,
                "max_results": _MAX_RESULTS_PROP,
                "page_token": _PAGE_TOKEN_PROP,
            },
        },
        "required_scopes": ["https://www.googleapis.com/auth/youtube.readonly"],
    },
    {
        "capability_id": "youtube.update_video",
        "provider": "youtube",
        "description": "Update a video's title, description, tags, category, or privacy. Cost: 51 quota units.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "video_id": {
                    "type": "string",
                    "description": "ID of a video you own, from list_my_uploads or list_videos.",
                },
                "title": {
                    "type": "string",
                    "maxLength": 100,
                    "description": "New video title.",
                },
                "description": {
                    "type": "string",
                    "maxLength": 5000,
                    "description": "New video description.",
                },
                "tags": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Replacement list of keyword tags.",
                },
                "category_id": {
                    "type": "string",
                    "description": "Video category ID from list_video_categories.",
                    "x-enum-from": "youtube.list_video_categories",
                    "x-enum-value-path": "$.categories[*].id",
                    "x-enum-label-path": "$.categories[*].snippet.title",
                },
                "default_language": _LANGUAGE_PROP,
                "default_audio_language": {
                    "type": "string",
                    "description": "Spoken language of the audio, as a BCP-47 code (e.g. en).",
                },
                "privacy_status": _PRIVACY_PROP,
                "embeddable": {
                    "type": "boolean",
                    "description": "Whether the video can be embedded on other sites.",
                },
                "license": {
                    "type": "string",
                    "enum": ["youtube", "creativeCommon"],
                    "description": "Video license.",
                },
                "public_stats_viewable": {
                    "type": "boolean",
                    "description": "Whether view and like counts are public on the watch page.",
                },
                "publish_at": {
                    "type": "string",
                    "format": "date-time",
                    "description": "Scheduled publish time; the video must be private to use this.",
                },
                "self_declared_made_for_kids": {
                    "type": "boolean",
                    "description": "Whether you declare the video as made for kids.",
                },
                "contains_synthetic_media": {
                    "type": "boolean",
                    "description": "Whether the video contains realistic altered or synthetic content.",
                },
            },
            "required": ["video_id"],
        },
        "required_scopes": [SCOPE_MANAGE],
    },
    {
        "capability_id": "youtube.rate_video",
        "provider": "youtube",
        "description": "Like or dislike a video as the signed-in user, or remove the rating. Cost: 50 quota units.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "video_id": _video_id_prop(),
                "rating": {
                    "type": "string",
                    "enum": ["like", "dislike", "none"],
                    "description": "Rating to apply; none removes an existing rating.",
                },
            },
            "required": ["video_id", "rating"],
        },
        "required_scopes": [SCOPE_MANAGE],
    },
    {
        "capability_id": "youtube.get_video_ratings",
        "provider": "youtube",
        "description": "Get your rating (like, dislike, none) for up to 50 videos. Cost: 1 quota unit.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "video_ids": {
                    "type": "array",
                    "items": _video_id_prop(),
                    "maxItems": 50,
                    "description": "Video IDs to check, from search or list_videos.",
                },
            },
            "required": ["video_ids"],
        },
        "required_scopes": [SCOPE_READONLY],
    },
    {
        "capability_id": "youtube.report_video_abuse",
        "provider": "youtube",
        "description": "Report a video as abusive to YouTube. Cost: 50 quota units.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "video_id": _video_id_prop(),
                "reason_id": {
                    "type": "string",
                    "description": "Primary abuse reason ID from list_video_abuse_report_reasons.",
                    "x-enum-from": "youtube.list_video_abuse_report_reasons",
                    "x-enum-value-path": "$.reasons[*].id",
                    "x-enum-label-path": "$.reasons[*].snippet.label",
                },
                "secondary_reason_id": {
                    "type": "string",
                    "description": "Secondary reason ID from the chosen reason's secondaryReasons list.",
                },
                "comments": {
                    "type": "string",
                    "description": "Extra details for the reviewer.",
                },
                "language": {
                    "type": "string",
                    "description": "Language the video was viewed in, as a BCP-47 code (e.g. en).",
                },
            },
            "required": ["video_id", "reason_id"],
        },
        "required_scopes": [SCOPE_MANAGE],
    },
    {
        "capability_id": "youtube.delete_video",
        "provider": "youtube",
        "description": "Permanently delete a video you own. Cannot be undone. Cost: 50 quota units.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "video_id": {
                    "type": "string",
                    "description": "ID of a video you own, from list_my_uploads or list_videos.",
                },
            },
            "required": ["video_id"],
        },
        "required_scopes": [SCOPE_MANAGE],
    },
    {
        "capability_id": "youtube.list_video_abuse_report_reasons",
        "provider": "youtube",
        "description": "List the reasons that can be used when reporting a video for abuse. Cost: 1 quota unit.",
        "parameter_schema": {
            "type": "object",
            "properties": {"hl": _HL_PROP},
        },
        "required_scopes": [SCOPE_READONLY],
    },
    {
        "capability_id": "youtube.batch_get_video_stats",
        "provider": "youtube",
        "description": "Get statistics for up to 50 videos in one call. Failed IDs are listed in summary.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "video_ids": {
                    "type": "array",
                    "items": _video_id_prop(),
                    "minItems": 1,
                    "maxItems": 50,
                    "description": "Video IDs to fetch stats for, from search or list_videos.",
                },
                "part": {
                    "type": "array",
                    "items": {
                        "type": "string",
                        "enum": ["contentDetails", "id", "snippet", "statistics"],
                    },
                    "description": "Stat sections to return. Defaults to statistics.",
                },
            },
            "required": ["video_ids"],
        },
        "required_scopes": [SCOPE_READONLY],
    },
    {
        "capability_id": "youtube.get_video_trainability",
        "provider": "youtube",
        "description": "Get which third parties the creator allows to train AI models on a video.",
        "parameter_schema": {
            "type": "object",
            "properties": {"video_id": _video_id_prop()},
            "required": ["video_id"],
        },
        "required_scopes": [SCOPE_READONLY],
    },
    {
        "capability_id": "youtube.create_playlist",
        "provider": "youtube",
        "description": "Create a playlist on the signed-in user's channel. Cost: 50 quota units.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "title": {
                    "type": "string",
                    "maxLength": 150,
                    "description": "Playlist title.",
                },
                "description": {
                    "type": "string",
                    "maxLength": 5000,
                    "description": "Playlist description.",
                },
                "privacy_status": _PRIVACY_PROP,
                "default_language": _LANGUAGE_PROP,
                "podcast_status": _PODCAST_PROP,
            },
            "required": ["title"],
        },
        "required_scopes": [SCOPE_MANAGE],
    },
    {
        "capability_id": "youtube.update_playlist",
        "provider": "youtube",
        "description": "Update a playlist's title, description, or privacy. Cost: 51 quota units.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "playlist_id": _playlist_id_prop(),
                "title": {
                    "type": "string",
                    "maxLength": 150,
                    "description": "New playlist title.",
                },
                "description": {
                    "type": "string",
                    "maxLength": 5000,
                    "description": "New playlist description.",
                },
                "privacy_status": _PRIVACY_PROP,
                "default_language": _LANGUAGE_PROP,
                "podcast_status": _PODCAST_PROP,
            },
            "required": ["playlist_id"],
        },
        "required_scopes": [SCOPE_MANAGE],
    },
    {
        "capability_id": "youtube.delete_playlist",
        "provider": "youtube",
        "description": "Permanently delete a playlist you own. Cost: 50 quota units.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"playlist_id": _playlist_id_prop()},
            "required": ["playlist_id"],
        },
        "required_scopes": [SCOPE_MANAGE],
    },
    {
        "capability_id": "youtube.add_playlist_item",
        "provider": "youtube",
        "description": "Add a video to a playlist you own. Cost: 50 quota units.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "playlist_id": _playlist_id_prop(),
                "video_id": _video_id_prop(),
                "position": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "Zero-based position in the playlist. Omit to append.",
                },
                "note": {
                    "type": "string",
                    "maxLength": 280,
                    "description": "Note shown with the item.",
                },
            },
            "required": ["playlist_id", "video_id"],
        },
        "required_scopes": [SCOPE_MANAGE],
    },
    {
        "capability_id": "youtube.update_playlist_item",
        "provider": "youtube",
        "description": "Move a playlist item to a new position or change its note. Cost: 51 quota units.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "playlist_item_id": _PLAYLIST_ITEM_ID_PROP,
                "position": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "New zero-based position in the playlist.",
                },
                "note": {
                    "type": "string",
                    "maxLength": 280,
                    "description": "New note shown with the item.",
                },
            },
            "required": ["playlist_item_id"],
        },
        "required_scopes": [SCOPE_MANAGE],
    },
    {
        "capability_id": "youtube.delete_playlist_item",
        "provider": "youtube",
        "description": "Remove an item from a playlist you own. Cost: 50 quota units.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"playlist_item_id": _PLAYLIST_ITEM_ID_PROP},
            "required": ["playlist_item_id"],
        },
        "required_scopes": [SCOPE_MANAGE],
    },
    {
        "capability_id": "youtube.list_playlist_images",
        "provider": "youtube",
        "description": "List custom cover images set on a playlist. Cost: 1 quota unit. Requires OAuth.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "playlist_id": _playlist_id_prop(),
                "part": _PART_PROP,
                "max_results": _MAX_RESULTS_PROP,
                "page_token": _PAGE_TOKEN_PROP,
            },
            "required": ["playlist_id"],
        },
        "required_scopes": [SCOPE_READONLY],
    },
    {
        "capability_id": "youtube.delete_playlist_image",
        "provider": "youtube",
        "description": "Remove a custom cover image from a playlist you own.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "playlist_image_id": {
                    "type": "string",
                    "description": "Playlist image ID from list_playlist_images.",
                },
            },
            "required": ["playlist_image_id"],
        },
        "required_scopes": [SCOPE_MANAGE],
    },
    {
        "capability_id": "youtube.subscribe",
        "provider": "youtube",
        "description": "Subscribe the signed-in user to a channel. Cost: 50 quota units.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"channel_id": _channel_id_prop()},
            "required": ["channel_id"],
        },
        "required_scopes": [SCOPE_MANAGE],
    },
    {
        "capability_id": "youtube.unsubscribe",
        "provider": "youtube",
        "description": "Delete one of the signed-in user's subscriptions. Cost: 50 quota units.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "subscription_id": {
                    "type": "string",
                    "description": "Subscription ID from list_subscriptions with mine=true.",
                    "x-enum-from": "youtube.list_subscriptions",
                    "x-enum-value-path": "$.subscriptions[*].id",
                    "x-enum-label-path": "$.subscriptions[*].snippet.title",
                },
            },
            "required": ["subscription_id"],
        },
        "required_scopes": [SCOPE_MANAGE],
    },
    {
        "capability_id": "youtube.create_comment_thread",
        "provider": "youtube",
        "description": "Post a new top-level comment on a video as the signed-in user. Cost: 50 quota units.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "video_id": _video_id_prop(),
                "text": _COMMENT_TEXT_PROP,
            },
            "required": ["video_id", "text"],
        },
        "required_scopes": [SCOPE_FORCE_SSL],
    },
    {
        "capability_id": "youtube.reply_to_comment",
        "provider": "youtube",
        "description": "Reply to a top-level comment as the signed-in user. Cost: 50 quota units.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "parent_id": {
                    "type": "string",
                    "description": "Top-level comment ID from list_comment_threads.",
                },
                "text": _COMMENT_TEXT_PROP,
            },
            "required": ["parent_id", "text"],
        },
        "required_scopes": [SCOPE_FORCE_SSL],
    },
    {
        "capability_id": "youtube.update_comment",
        "provider": "youtube",
        "description": "Edit the text of a comment the signed-in user wrote. Cost: 50 quota units.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "comment_id": _COMMENT_ID_PROP,
                "text": _COMMENT_TEXT_PROP,
            },
            "required": ["comment_id", "text"],
        },
        "required_scopes": [SCOPE_FORCE_SSL],
    },
    {
        "capability_id": "youtube.set_comment_moderation_status",
        "provider": "youtube",
        "description": "Publish, hold, or reject comments on your channel; can ban the author. Cost: 50 quota units.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "comment_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "minItems": 1,
                    "description": "Comment IDs from list_comment_threads or list_comments.",
                },
                "moderation_status": {
                    "type": "string",
                    "enum": ["published", "heldForReview", "rejected"],
                    "description": "New moderation state for the comments.",
                },
                "ban_author": {
                    "type": "boolean",
                    "default": False,
                    "description": "Also block the authors from commenting. Only valid with rejected.",
                },
            },
            "required": ["comment_ids", "moderation_status"],
        },
        "required_scopes": [SCOPE_FORCE_SSL],
    },
    {
        "capability_id": "youtube.delete_comment",
        "provider": "youtube",
        "description": "Delete a comment the signed-in user wrote or that is on their channel. Cost: 50 quota units.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"comment_id": _COMMENT_ID_PROP},
            "required": ["comment_id"],
        },
        "required_scopes": [SCOPE_FORCE_SSL],
    },
    {
        "capability_id": "youtube.update_channel",
        "provider": "youtube",
        "description": "Update your channel description, keywords, country, language, or trailer. Cost: 51 quota units.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "description": {
                    "type": "string",
                    "maxLength": 1000,
                    "description": "New channel description.",
                },
                "keywords": {
                    "type": "string",
                    "maxLength": 500,
                    "description": "Space-separated channel keywords; quote multi-word phrases.",
                },
                "default_language": _LANGUAGE_PROP,
                "country": {
                    "type": "string",
                    "description": "Country the channel is associated with, from list_i18n_regions.",
                    "x-enum-from": "youtube.list_i18n_regions",
                    "x-enum-value-path": "$.regions[*].snippet.gl",
                    "x-enum-label-path": "$.regions[*].snippet.name",
                },
                "unsubscribed_trailer": {
                    "type": "string",
                    "description": "Video ID shown as the trailer to non-subscribers, from list_my_uploads.",
                },
            },
        },
        "required_scopes": [SCOPE_MANAGE],
    },
    {
        "capability_id": "youtube.create_channel_section",
        "provider": "youtube",
        "description": "Add a section (shelf) to the signed-in user's channel page. Cost: 50 quota units.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "type": {
                    "type": "string",
                    "enum": [
                        "allPlaylists",
                        "completedEvents",
                        "liveEvents",
                        "multipleChannels",
                        "multiplePlaylists",
                        "popularUploads",
                        "recentUploads",
                        "singlePlaylist",
                        "subscriptions",
                        "upcomingEvents",
                    ],
                    "description": "Section type; playlist types need playlist_ids, multipleChannels needs channel_ids.",
                },
                "title": {
                    "type": "string",
                    "maxLength": 100,
                    "description": "Section title; required for multiplePlaylists and multipleChannels.",
                },
                "position": _SECTION_POSITION_PROP,
                "playlist_ids": _SECTION_PLAYLISTS_PROP,
                "channel_ids": _SECTION_CHANNELS_PROP,
            },
            "required": ["type"],
        },
        "required_scopes": [SCOPE_MANAGE],
    },
    {
        "capability_id": "youtube.update_channel_section",
        "provider": "youtube",
        "description": "Change a channel section's title, position, playlists, or channels. Cost: 51 quota units.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "section_id": _SECTION_ID_PROP,
                "title": {
                    "type": "string",
                    "maxLength": 100,
                    "description": "New section title.",
                },
                "position": _SECTION_POSITION_PROP,
                "playlist_ids": _SECTION_PLAYLISTS_PROP,
                "channel_ids": _SECTION_CHANNELS_PROP,
            },
            "required": ["section_id"],
        },
        "required_scopes": [SCOPE_MANAGE],
    },
    {
        "capability_id": "youtube.delete_channel_section",
        "provider": "youtube",
        "description": "Remove a section from the signed-in user's channel page. Cost: 50 quota units.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"section_id": _SECTION_ID_PROP},
            "required": ["section_id"],
        },
        "required_scopes": [SCOPE_MANAGE],
    },
    {
        "capability_id": "youtube.unset_watermark",
        "provider": "youtube",
        "description": "Remove the branding watermark shown on the channel's videos. Cost: 50 quota units.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "channel_id": {
                    "type": "string",
                    "description": "Your channel ID (UC...), from get_my_channel.",
                },
            },
            "required": ["channel_id"],
        },
        "required_scopes": [SCOPE_MANAGE],
    },
    {
        "capability_id": "youtube.list_i18n_languages",
        "provider": "youtube",
        "description": "List the interface languages YouTube supports. Cost: 1 quota unit.",
        "parameter_schema": {
            "type": "object",
            "properties": {"hl": _HL_PROP},
        },
        "required_scopes": [SCOPE_READONLY],
    },
    {
        "capability_id": "youtube.list_i18n_regions",
        "provider": "youtube",
        "description": "List the content regions YouTube supports. Cost: 1 quota unit.",
        "parameter_schema": {
            "type": "object",
            "properties": {"hl": _HL_PROP},
        },
        "required_scopes": [SCOPE_READONLY],
    },
    {
        "capability_id": "youtube.download_caption",
        "provider": "youtube",
        "description": "Download a caption track as text, optionally converted or machine-translated. Cost: 200 quota units.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "caption_id": _CAPTION_ID_PROP,
                "format": {
                    "type": "string",
                    "enum": ["sbv", "scc", "srt", "ttml", "vtt"],
                    "description": "Convert the track to this format. Omit for the original format.",
                },
                "translate_to": {
                    "type": "string",
                    "description": "Language code to machine-translate into, from list_i18n_languages.",
                },
            },
            "required": ["caption_id"],
        },
        "required_scopes": [SCOPE_FORCE_SSL],
    },
    {
        "capability_id": "youtube.update_caption",
        "provider": "youtube",
        "description": "Publish a draft caption track or mark a published one as draft. Cost: 450 quota units.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "caption_id": _CAPTION_ID_PROP,
                "is_draft": {
                    "type": "boolean",
                    "description": "True hides the track from viewers; false publishes it.",
                },
            },
            "required": ["caption_id", "is_draft"],
        },
        "required_scopes": [SCOPE_FORCE_SSL],
    },
    {
        "capability_id": "youtube.delete_caption",
        "provider": "youtube",
        "description": "Delete a caption track from a video you own. Cost: 50 quota units.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"caption_id": _CAPTION_ID_PROP},
            "required": ["caption_id"],
        },
        "required_scopes": [SCOPE_FORCE_SSL],
    },
    {
        "capability_id": "youtube.list_live_broadcasts",
        "provider": "youtube",
        "description": "List your live broadcasts, optionally filtered by status. Cost: 1 quota unit.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "broadcast_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Broadcast IDs to fetch, from a prior list_live_broadcasts result.",
                },
                "broadcast_status": {
                    "type": "string",
                    "enum": ["all", "active", "upcoming", "completed"],
                    "description": "Only broadcasts in this state. Omit to list all of yours.",
                },
                "broadcast_type": {
                    "type": "string",
                    "enum": ["all", "event", "persistent"],
                    "description": "Filter by scheduled events or the persistent stream-now broadcast.",
                },
                "part": _PART_PROP,
                "max_results": _MAX_RESULTS_PROP,
                "page_token": _PAGE_TOKEN_PROP,
            },
        },
        "required_scopes": [SCOPE_READONLY],
    },
    {
        "capability_id": "youtube.create_live_broadcast",
        "provider": "youtube",
        "description": "Schedule a new live broadcast on the signed-in user's channel. Cost: 50 quota units.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "title": {
                    "type": "string",
                    "maxLength": 100,
                    "description": "Broadcast title.",
                },
                "description": {
                    "type": "string",
                    "maxLength": 5000,
                    "description": "Broadcast description.",
                },
                "scheduled_start_time": {
                    "type": "string",
                    "format": "date-time",
                    "description": "Planned start time.",
                },
                "scheduled_end_time": {
                    "type": "string",
                    "format": "date-time",
                    "description": "Planned end time.",
                },
                **_BROADCAST_SETTINGS_PROPS,
            },
            "required": ["title", "scheduled_start_time", "privacy_status"],
        },
        "required_scopes": [SCOPE_MANAGE],
    },
    {
        "capability_id": "youtube.update_live_broadcast",
        "provider": "youtube",
        "description": "Change a live broadcast's title, schedule, privacy, or settings. Cost: 51 quota units.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "broadcast_id": _BROADCAST_ID_PROP,
                "title": {
                    "type": "string",
                    "maxLength": 100,
                    "description": "New broadcast title.",
                },
                "description": {
                    "type": "string",
                    "maxLength": 5000,
                    "description": "New broadcast description.",
                },
                "scheduled_start_time": {
                    "type": "string",
                    "format": "date-time",
                    "description": "New planned start time.",
                },
                "scheduled_end_time": {
                    "type": "string",
                    "format": "date-time",
                    "description": "New planned end time.",
                },
                **_BROADCAST_SETTINGS_PROPS,
            },
            "required": ["broadcast_id"],
        },
        "required_scopes": [SCOPE_MANAGE],
    },
    {
        "capability_id": "youtube.delete_live_broadcast",
        "provider": "youtube",
        "description": "Delete a live broadcast. Cost: 50 quota units.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"broadcast_id": _BROADCAST_ID_PROP},
            "required": ["broadcast_id"],
        },
        "required_scopes": [SCOPE_MANAGE],
    },
    {
        "capability_id": "youtube.bind_live_broadcast",
        "provider": "youtube",
        "description": "Bind a live broadcast to a stream, or unbind it when stream_id is omitted. Cost: 50 quota units.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "broadcast_id": _BROADCAST_ID_PROP,
                "stream_id": _STREAM_ID_PROP,
            },
            "required": ["broadcast_id"],
        },
        "required_scopes": [SCOPE_MANAGE],
    },
    {
        "capability_id": "youtube.transition_live_broadcast",
        "provider": "youtube",
        "description": "Move a broadcast to testing, live, or complete. Complete ends it. Cost: 50 quota units.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "broadcast_id": _BROADCAST_ID_PROP,
                "status": {
                    "type": "string",
                    "enum": ["testing", "live", "complete"],
                    "description": "Target broadcast state.",
                },
            },
            "required": ["broadcast_id", "status"],
        },
        "required_scopes": [SCOPE_MANAGE],
    },
    {
        "capability_id": "youtube.insert_live_cuepoint",
        "provider": "youtube",
        "description": "Insert an ad break cuepoint into a live broadcast, now or at a set time.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "broadcast_id": _BROADCAST_ID_PROP,
                "duration_secs": {
                    "type": "integer",
                    "minimum": 1,
                    "default": 30,
                    "description": "Ad break length in seconds.",
                },
                "insertion_offset_time_ms": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "Offset from the broadcast start in ms. Omit both times to insert now.",
                },
                "walltime_ms": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "Wall-clock time in epoch ms to insert at. Do not combine with the offset.",
                },
            },
            "required": ["broadcast_id"],
        },
        "required_scopes": [SCOPE_MANAGE],
    },
    {
        "capability_id": "youtube.list_live_streams",
        "provider": "youtube",
        "description": "List your live video streams (ingest settings). Stream keys are masked. Cost: 1 quota unit.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "stream_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Stream IDs to fetch, from a prior list_live_streams result.",
                },
                "part": _PART_PROP,
                "max_results": _MAX_RESULTS_PROP,
                "page_token": _PAGE_TOKEN_PROP,
            },
        },
        "required_scopes": [SCOPE_READONLY],
    },
    {
        "capability_id": "youtube.create_live_stream",
        "provider": "youtube",
        "description": "Create a live stream (ingest point) to bind to broadcasts. Key is masked. Cost: 50 quota units.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "title": {
                    "type": "string",
                    "maxLength": 128,
                    "description": "Stream title, only shown to you.",
                },
                "description": {
                    "type": "string",
                    "maxLength": 10000,
                    "description": "Stream description, only shown to you.",
                },
                "ingestion_type": {
                    "type": "string",
                    "enum": ["rtmp", "dash", "webrtc", "hls"],
                    "default": "rtmp",
                    "description": "Protocol your encoder sends.",
                },
                "resolution": {
                    "type": "string",
                    "enum": [
                        "variable",
                        "240p",
                        "360p",
                        "480p",
                        "720p",
                        "1080p",
                        "1440p",
                        "2160p",
                    ],
                    "default": "variable",
                    "description": "Video resolution of the stream.",
                },
                "frame_rate": {
                    "type": "string",
                    "enum": ["variable", "30fps", "60fps"],
                    "default": "variable",
                    "description": "Frame rate of the stream.",
                },
                "is_reusable": {
                    "type": "boolean",
                    "description": "Whether the stream can be bound to more than one broadcast.",
                },
            },
            "required": ["title"],
        },
        "required_scopes": [SCOPE_MANAGE],
    },
    {
        "capability_id": "youtube.update_live_stream",
        "provider": "youtube",
        "description": "Rename a live video stream or change its description. Cost: 51 quota units.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "stream_id": _STREAM_ID_PROP,
                "title": {
                    "type": "string",
                    "maxLength": 128,
                    "description": "New stream title.",
                },
                "description": {
                    "type": "string",
                    "maxLength": 10000,
                    "description": "New stream description.",
                },
            },
            "required": ["stream_id"],
        },
        "required_scopes": [SCOPE_MANAGE],
    },
    {
        "capability_id": "youtube.delete_live_stream",
        "provider": "youtube",
        "description": "Delete a live video stream. Cost: 50 quota units.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"stream_id": _STREAM_ID_PROP},
            "required": ["stream_id"],
        },
        "required_scopes": [SCOPE_MANAGE],
    },
    {
        "capability_id": "youtube.list_live_chat_messages",
        "provider": "youtube",
        "description": "Read live chat messages. Poll after polling_interval_millis with next_page_token. Cost: 5 units.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "live_chat_id": _LIVE_CHAT_ID_PROP,
                "part": _PART_PROP,
                "max_results": {
                    "type": "integer",
                    "minimum": 200,
                    "maximum": 2000,
                    "default": 500,
                    "description": "Messages per page (200 to 2000).",
                },
                "page_token": _PAGE_TOKEN_PROP,
                "hl": _HL_PROP,
                "profile_image_size": {
                    "type": "integer",
                    "minimum": 16,
                    "maximum": 720,
                    "description": "Author avatar size in pixels.",
                },
            },
            "required": ["live_chat_id"],
        },
        "required_scopes": [SCOPE_READONLY],
    },
    {
        "capability_id": "youtube.send_live_chat_message",
        "provider": "youtube",
        "description": "Post a text message to a live chat as the signed-in user. Cost: 20 quota units.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "live_chat_id": _LIVE_CHAT_ID_PROP,
                "text": {
                    "type": "string",
                    "minLength": 1,
                    "maxLength": 200,
                    "description": "Message text to post.",
                },
            },
            "required": ["live_chat_id", "text"],
        },
        "required_scopes": [SCOPE_MANAGE],
    },
    {
        "capability_id": "youtube.create_live_chat_poll",
        "provider": "youtube",
        "description": "Start a poll in a live chat you own or moderate. Cost: 20 quota units.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "live_chat_id": _LIVE_CHAT_ID_PROP,
                "question": {
                    "type": "string",
                    "minLength": 1,
                    "maxLength": 100,
                    "description": "Poll question.",
                },
                "options": {
                    "type": "array",
                    "items": {"type": "string", "maxLength": 35},
                    "minItems": 2,
                    "maxItems": 4,
                    "description": "Two to four answer choices.",
                },
            },
            "required": ["live_chat_id", "question", "options"],
        },
        "required_scopes": [SCOPE_MANAGE],
    },
    {
        "capability_id": "youtube.close_live_chat_poll",
        "provider": "youtube",
        "description": "End an active live chat poll. Cost: 20 quota units.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "poll_id": {
                    "type": "string",
                    "description": "Poll message ID from create_live_chat_poll or list_live_chat_messages.",
                },
            },
            "required": ["poll_id"],
        },
        "required_scopes": [SCOPE_MANAGE],
    },
    {
        "capability_id": "youtube.delete_live_chat_message",
        "provider": "youtube",
        "description": "Delete a message from a live chat you own or moderate. Cost: 50 quota units.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "message_id": {
                    "type": "string",
                    "description": "Chat message ID from list_live_chat_messages.",
                },
            },
            "required": ["message_id"],
        },
        "required_scopes": [SCOPE_MANAGE],
    },
    {
        "capability_id": "youtube.list_live_chat_moderators",
        "provider": "youtube",
        "description": "List moderators of a live chat you own. Cost: 50 quota units.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "live_chat_id": _LIVE_CHAT_ID_PROP,
                "max_results": _MAX_RESULTS_PROP,
                "page_token": _PAGE_TOKEN_PROP,
            },
            "required": ["live_chat_id"],
        },
        "required_scopes": [SCOPE_READONLY],
    },
    {
        "capability_id": "youtube.add_live_chat_moderator",
        "provider": "youtube",
        "description": "Make a channel a moderator of a live chat you own. Cost: 50 quota units.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "live_chat_id": _LIVE_CHAT_ID_PROP,
                "channel_id": _channel_id_prop(),
            },
            "required": ["live_chat_id", "channel_id"],
        },
        "required_scopes": [SCOPE_MANAGE],
    },
    {
        "capability_id": "youtube.remove_live_chat_moderator",
        "provider": "youtube",
        "description": "Remove a moderator from a live chat you own. Cost: 50 quota units.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "moderator_id": {
                    "type": "string",
                    "description": "Moderator ID from list_live_chat_moderators.",
                },
            },
            "required": ["moderator_id"],
        },
        "required_scopes": [SCOPE_MANAGE],
    },
    {
        "capability_id": "youtube.ban_live_chat_user",
        "provider": "youtube",
        "description": "Ban a user from a live chat, permanently or for a set time. Cost: 50 quota units.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "live_chat_id": _LIVE_CHAT_ID_PROP,
                "channel_id": {
                    "type": "string",
                    "description": "Channel ID of the user to ban, from list_live_chat_messages authorDetails.",
                },
                "type": {
                    "type": "string",
                    "enum": ["permanent", "temporary"],
                    "default": "permanent",
                    "description": "Ban length type.",
                },
                "ban_duration_seconds": {
                    "type": "integer",
                    "minimum": 1,
                    "description": "Ban length in seconds. Required when type is temporary.",
                },
            },
            "required": ["live_chat_id", "channel_id"],
        },
        "required_scopes": [SCOPE_MANAGE],
    },
    {
        "capability_id": "youtube.unban_live_chat_user",
        "provider": "youtube",
        "description": "Lift a live chat ban. Cost: 50 quota units.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "ban_id": {
                    "type": "string",
                    "description": "Ban ID returned by ban_live_chat_user.",
                },
            },
            "required": ["ban_id"],
        },
        "required_scopes": [SCOPE_MANAGE],
    },
    {
        "capability_id": "youtube.list_super_chat_events",
        "provider": "youtube",
        "description": "List Super Chat and Super Sticker purchases on the signed-in user's channel from the last 30 days.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "hl": _HL_PROP,
                "max_results": _MAX_RESULTS_PROP,
                "page_token": _PAGE_TOKEN_PROP,
            },
        },
        "required_scopes": [SCOPE_READONLY],
    },
    {
        "capability_id": "youtube.upload_caption",
        "provider": "youtube",
        "description": "Add a caption track to your video from timed caption text (SRT, VTT, SBV). Cost: 400 quota units.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "video_id": {
                    "type": "string",
                    "description": "ID of a video you own, from list_my_uploads.",
                },
                "language": {
                    "type": "string",
                    "description": "Track language as a BCP-47 code (e.g. en, pt-BR).",
                },
                "name": {
                    "type": "string",
                    "maxLength": 150,
                    "description": "Track name shown to viewers. Leave empty for the default.",
                },
                "content": _CAPTION_CONTENT_PROP,
                "is_draft": {
                    "type": "boolean",
                    "description": "Upload as a draft hidden from viewers.",
                },
            },
            "required": ["video_id", "language", "content"],
        },
        "required_scopes": [SCOPE_FORCE_SSL],
    },
    {
        "capability_id": "youtube.replace_caption",
        "provider": "youtube",
        "description": "Replace the file of an existing caption track with new caption text. Cost: 450 quota units.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "caption_id": _CAPTION_ID_PROP,
                "content": _CAPTION_CONTENT_PROP,
                "is_draft": {
                    "type": "boolean",
                    "description": "Also set draft status: true hides the track, false publishes it.",
                },
            },
            "required": ["caption_id", "content"],
        },
        "required_scopes": [SCOPE_FORCE_SSL],
    },
    {
        "capability_id": "youtube.list_channel_comment_threads",
        "provider": "youtube",
        "description": "List comment threads across all videos of a channel, or fetch threads by ID. Cost: 1 quota unit.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "channel_id": {
                    "type": "string",
                    "description": "Channel ID (UC...) whose videos' comments to list, from list_channels.",
                },
                "thread_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Comment thread IDs to fetch, from list_comment_threads.",
                },
                "moderation_status": {
                    "type": "string",
                    "enum": ["published", "heldForReview", "likelySpam"],
                    "description": "Only threads in this state. Non-published needs OAuth as the channel owner.",
                },
                "order": {
                    "type": "string",
                    "enum": ["time", "relevance"],
                    "description": "Sort order.",
                },
                "search_terms": {
                    "type": "string",
                    "description": "Only comments containing these terms.",
                },
                "text_format": {
                    "type": "string",
                    "enum": ["html", "plainText"],
                    "description": "Format of returned comment text.",
                },
                "part": _PART_PROP,
                "max_results": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 20,
                    "description": "Threads per page (YouTube caps at 100).",
                },
                "page_token": _PAGE_TOKEN_PROP,
            },
        },
        "required_scopes": [SCOPE_FORCE_SSL],
    },
]
