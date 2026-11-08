"""Mastodon connector capability declarations (plain dicts)."""

CAPABILITIES = [
    {
        "capability_id": "mastodon.post_status",
        "provider": "mastodon",
        "description": "Post a new status (toot) to Mastodon",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "language": {
                    "type": "string",
                    "description": "ISO 639 language code of the status.",
                },
                "scheduled_at": {
                    "type": "string",
                    "description": "ISO 8601 time to publish later, at least 5 minutes from now.",
                },
                "poll": {
                    "type": "object",
                    "description": "Poll to attach; replaces media attachments.",
                    "properties": {
                        "options": {
                            "type": "array",
                            "items": {"type": "string"},
                            "description": "Poll answer choices, at least two.",
                        },
                        "expires_in": {
                            "type": "integer",
                            "description": "Seconds until the poll closes.",
                        },
                        "multiple": {
                            "type": "boolean",
                            "description": "Allow choosing more than one option.",
                        },
                        "hide_totals": {
                            "type": "boolean",
                            "description": "Hide vote counts until the poll ends.",
                        },
                    },
                    "required": ["options", "expires_in"],
                },
                "quoted_status_id": {
                    "type": "string",
                    "description": "ID of a status to quote, from a timeline or get_status (Mastodon 4.5+).",
                },
                "quote_approval_policy": {
                    "type": "string",
                    "description": "Who may quote the status.",
                    "enum": ["public", "followers", "nobody"],
                },
                "idempotency_key": {
                    "type": "string",
                    "description": "Unique key to avoid duplicate posts on retry; generated when omitted.",
                },
                "status": {
                    "type": "string",
                    "description": "The text content of the status",
                },
                "visibility": {
                    "type": "string",
                    "enum": ["public", "unlisted", "private", "direct"],
                    "description": "Status visibility level",
                },
                "spoiler_text": {
                    "type": "string",
                    "description": "Content warning text",
                },
                "in_reply_to_id": {
                    "type": "string",
                    "description": "ID of the status to reply to",
                },
                "media_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Media attachment IDs",
                },
                "sensitive": {
                    "type": "boolean",
                    "description": "Mark media as sensitive",
                },
            },
            "required": ["status"],
        },
        "required_scopes": ["write:statuses"],
        "scope_options": [
            {
                "scope": "write:statuses",
                "label": "Post, edit, and delete statuses",
                "capabilities": [
                    "mastodon.post_status",
                    "mastodon.delete_status",
                    "mastodon.boost_status",
                    "mastodon.unreblog",
                    "mastodon.vote_poll",
                    "mastodon.edit_status",
                    "mastodon.update_interaction_policy",
                    "mastodon.revoke_quote",
                    "mastodon.update_scheduled_status",
                    "mastodon.cancel_scheduled_status",
                    "mastodon.save_markers",
                ],
                "default": True,
            },
        ],
    },
    {
        "capability_id": "mastodon.get_status",
        "provider": "mastodon",
        "description": "Get a specific status by ID",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "status_id": {
                    "type": "string",
                    "description": "The ID of the status to retrieve",
                },
            },
            "required": ["status_id"],
        },
        "required_scopes": ["read:statuses"],
        "scope_options": [
            {
                "scope": "read:statuses",
                "label": "Read statuses and timelines",
                "capabilities": [
                    "mastodon.get_status",
                    "mastodon.get_home_timeline",
                    "mastodon.read_home_timeline",
                    "mastodon.read_public_timeline",
                    "mastodon.read_hashtag_timeline",
                    "mastodon.get_context",
                    "mastodon.get_statuses",
                    "mastodon.get_status_history",
                    "mastodon.get_status_source",
                    "mastodon.translate_status",
                    "mastodon.list_reblogged_by",
                    "mastodon.list_favourited_by",
                    "mastodon.list_quotes",
                    "mastodon.list_scheduled_statuses",
                    "mastodon.get_scheduled_status",
                    "mastodon.get_poll",
                    "mastodon.list_account_statuses",
                    "mastodon.get_markers",
                    "mastodon.read_link_timeline",
                ],
                "default": True,
            },
        ],
    },
    {
        "capability_id": "mastodon.delete_status",
        "provider": "mastodon",
        "description": "Delete a status by ID",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "delete_media": {
                    "type": "boolean",
                    "description": "Delete attached media right away instead of keeping it for redrafts.",
                },
                "status_id": {
                    "type": "string",
                    "description": "The ID of the status to delete",
                },
            },
            "required": ["status_id"],
        },
        "required_scopes": ["write:statuses"],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.boost_status",
        "provider": "mastodon",
        "description": "Boost (reblog) a status",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "visibility": {
                    "type": "string",
                    "description": "Visibility of the boost.",
                    "enum": ["public", "unlisted", "private"],
                },
                "status_id": {
                    "type": "string",
                    "description": "The ID of the status to boost",
                },
            },
            "required": ["status_id"],
        },
        "required_scopes": ["write:statuses"],
        "scope_options": [
            {
                "scope": "write:favourites",
                "label": "Favourite statuses and react to announcements",
                "capabilities": [
                    "mastodon.favourite_status",
                    "mastodon.unfavourite",
                    "mastodon.add_announcement_reaction",
                    "mastodon.remove_announcement_reaction",
                ],
                "default": True,
            },
        ],
    },
    {
        "capability_id": "mastodon.favourite_status",
        "provider": "mastodon",
        "description": "Favourite (like) a status",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "status_id": {
                    "type": "string",
                    "description": "The ID of the status to favourite",
                },
            },
            "required": ["status_id"],
        },
        "required_scopes": ["write:favourites"],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.get_home_timeline",
        "provider": "mastodon",
        "description": "Get the home timeline for the authenticated user",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 40,
                    "default": 20,
                    "description": "Number of statuses to return",
                },
                "max_id": {
                    "type": "string",
                    "description": "Return results older than this ID",
                },
                "since_id": {
                    "type": "string",
                    "description": "Return results newer than this ID",
                },
            },
        },
        "required_scopes": ["read:statuses"],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.get_account",
        "provider": "mastodon",
        "description": "Get account information (self or by ID)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_id": {
                    "type": "string",
                    "description": "Account ID to look up (omit for self)",
                },
            },
        },
        "required_scopes": ["read:accounts"],
        "scope_options": [
            {
                "scope": "read:accounts",
                "label": "Read account information",
                "capabilities": [
                    "mastodon.get_account",
                    "mastodon.verify_credentials",
                    "mastodon.lookup_account",
                    "mastodon.search_accounts",
                    "mastodon.get_accounts",
                    "mastodon.list_followers",
                    "mastodon.list_following",
                    "mastodon.list_account_featured_tags",
                    "mastodon.list_account_endorsements",
                    "mastodon.get_profile",
                    "mastodon.get_preferences",
                    "mastodon.list_endorsements",
                    "mastodon.list_featured_tags",
                    "mastodon.list_featured_tag_suggestions",
                    "mastodon.list_annual_reports",
                    "mastodon.get_annual_report",
                    "mastodon.get_annual_report_state",
                ],
                "default": True,
            },
        ],
    },
    {
        "capability_id": "mastodon.upload_media",
        "provider": "mastodon",
        "description": "Upload a media attachment for use in statuses",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "file_url": {
                    "type": "string",
                    "description": "URL of the file to upload",
                },
                "description": {
                    "type": "string",
                    "description": "Alt text description for the media",
                },
            },
            "required": ["file_url"],
        },
        "required_scopes": ["write:media"],
        "scope_options": [
            {
                "scope": "write:media",
                "label": "Upload media attachments",
                "capabilities": [
                    "mastodon.upload_media",
                    "mastodon.get_media",
                    "mastodon.update_media",
                    "mastodon.delete_media",
                ],
                "default": True,
            },
        ],
    },
    # ---- Identity / lookup / search ----------------------------------------
    {
        "capability_id": "mastodon.verify_credentials",
        "provider": "mastodon",
        "description": "Identity of the signed-in Mastodon account.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "allow_nonfunctional": {
                    "type": "boolean",
                    "description": "Return the account even if it is suspended, disabled, or unconfirmed.",
                }
            },
        },
        "required_scopes": ["read:accounts"],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.lookup_account",
        "provider": "mastodon",
        "description": "Look up an account by `@user@instance` handle.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "acct": {
                    "type": "string",
                    "description": "Handle to look up, such as alice or alice@example.social.",
                }
            },
            "required": ["acct"],
        },
        "required_scopes": ["read:accounts"],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.search_accounts",
        "provider": "mastodon",
        "description": "Search accounts by name or handle.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "q": {
                    "type": "string",
                    "description": "Name, username, or handle to search for.",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 80,
                    "default": 20,
                    "description": "Maximum number of accounts to return, up to 80.",
                },
                "resolve": {
                    "type": "boolean",
                    "default": False,
                    "description": "Look up unknown remote handles with WebFinger.",
                },
                "offset": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "Number of results to skip, for paging.",
                },
                "following": {
                    "type": "boolean",
                    "description": "Only return accounts you follow.",
                },
            },
            "required": ["q"],
        },
        "required_scopes": ["read:accounts"],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.search",
        "provider": "mastodon",
        "description": "Unified search over statuses, accounts, and hashtags (v2).",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "q": {
                    "type": "string",
                    "description": "Search text, a handle, or a URL to resolve.",
                },
                "type": {
                    "type": "string",
                    "enum": ["accounts", "hashtags", "statuses"],
                    "description": "Only return this kind of result.",
                },
                "account_id": {
                    "type": "string",
                    "description": "Only return statuses by this account, from lookup_account or search_accounts.",
                },
                "resolve": {
                    "type": "boolean",
                    "default": False,
                    "description": "Fetch unknown remote accounts or status URLs from their server.",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 40,
                    "default": 20,
                    "description": "Maximum number of results per type to return, up to 40.",
                },
                "following": {
                    "type": "boolean",
                    "description": "Only return accounts you follow.",
                },
                "exclude_unreviewed": {
                    "type": "boolean",
                    "description": "Leave out hashtags that moderators have not reviewed.",
                },
                "max_id": {
                    "type": "string",
                    "description": "Only return results older than this ID.",
                },
                "min_id": {
                    "type": "string",
                    "description": "Only return results newer than this ID.",
                },
                "offset": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "Number of results to skip; needs type to be set.",
                },
            },
            "required": ["q"],
        },
        "required_scopes": ["read:search"],
        "scope_options": [
            {
                "scope": "read:search",
                "label": "Search statuses, accounts, and hashtags",
                "capabilities": ["mastodon.search"],
                "default": True,
            },
        ],
    },
    # ---- Timelines & status reads ------------------------------------------
    {
        "capability_id": "mastodon.read_home_timeline",
        "provider": "mastodon",
        "description": "Read the user's home (following) feed.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "max_id": {
                    "type": "string",
                    "description": "Cursor from next_max_id of the previous page.",
                },
                "since_id": {
                    "type": "string",
                    "description": "Only return statuses newer than this ID.",
                },
                "min_id": {
                    "type": "string",
                    "description": "Return statuses immediately newer than this ID, to page forward.",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 40,
                    "default": 20,
                    "description": "Maximum number of statuses to return, up to 40.",
                },
                "exclude_direct": {
                    "type": "boolean",
                    "description": "Leave out direct-message statuses.",
                },
                "exclude_reblogs": {
                    "type": "boolean",
                    "description": "Leave out boosts.",
                },
                "exclude_quotes": {
                    "type": "boolean",
                    "description": "Leave out quote posts.",
                },
                "exclude_replies": {
                    "type": "boolean",
                    "description": "Leave out replies.",
                },
            },
        },
        "required_scopes": ["read:statuses"],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.read_public_timeline",
        "provider": "mastodon",
        "description": "Public or local timeline.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "local": {
                    "type": "boolean",
                    "description": "Only return statuses from this instance.",
                },
                "remote": {
                    "type": "boolean",
                    "description": "Only return statuses from other instances.",
                },
                "only_media": {
                    "type": "boolean",
                    "description": "Only return statuses with media attached.",
                },
                "max_id": {
                    "type": "string",
                    "description": "Cursor from next_max_id of the previous page.",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 40,
                    "default": 20,
                    "description": "Maximum number of statuses to return, up to 40.",
                },
                "since_id": {
                    "type": "string",
                    "description": "Only return statuses newer than this ID.",
                },
                "min_id": {
                    "type": "string",
                    "description": "Return statuses immediately newer than this ID, to page forward.",
                },
            },
        },
        "required_scopes": ["read:statuses"],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.read_hashtag_timeline",
        "provider": "mastodon",
        "description": "Statuses tagged with a given hashtag.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "hashtag": {
                    "type": "string",
                    "description": "Hashtag name without the leading #.",
                },
                "local": {
                    "type": "boolean",
                    "description": "Only return statuses from this instance.",
                },
                "only_media": {
                    "type": "boolean",
                    "description": "Only return statuses with media attached.",
                },
                "max_id": {
                    "type": "string",
                    "description": "Cursor from next_max_id of the previous page.",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 40,
                    "default": 20,
                    "description": "Maximum number of statuses to return, up to 40.",
                },
                "remote": {
                    "type": "boolean",
                    "description": "Only return statuses from other instances.",
                },
                "since_id": {
                    "type": "string",
                    "description": "Only return statuses newer than this ID.",
                },
                "min_id": {
                    "type": "string",
                    "description": "Return statuses immediately newer than this ID, to page forward.",
                },
                "any": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Extra hashtags without #; statuses may have any of them.",
                },
                "all": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Extra hashtags without #; statuses must have all of them.",
                },
                "none": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Hashtags without #; statuses with any of them are left out.",
                },
            },
            "required": ["hashtag"],
        },
        "required_scopes": ["read:statuses"],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.read_list_timeline",
        "provider": "mastodon",
        "description": "Statuses from a list.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "list_id": {
                    "type": "string",
                    "description": "List ID from list_lists.",
                    "x-enum-from": "mastodon.list_lists",
                    "x-enum-value-path": "$.lists[*].id",
                    "x-enum-label-path": "$.lists[*].title",
                },
                "max_id": {
                    "type": "string",
                    "description": "Cursor from next_max_id of the previous page.",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 40,
                    "default": 20,
                    "description": "Maximum number of statuses to return, up to 40.",
                },
                "since_id": {
                    "type": "string",
                    "description": "Only return statuses newer than this ID.",
                },
                "min_id": {
                    "type": "string",
                    "description": "Return statuses immediately newer than this ID, to page forward.",
                },
            },
            "required": ["list_id"],
        },
        "required_scopes": ["read:lists"],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.get_context",
        "provider": "mastodon",
        "description": "Ancestors and replies of a status.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "status_id": {
                    "type": "string",
                    "description": "Status ID from a timeline, search, or get_status.",
                }
            },
            "required": ["status_id"],
        },
        "required_scopes": ["read:statuses"],
        "scope_options": [],
    },
    # ---- Status writes (unreblog / unfavourite / bookmark) ----------------
    {
        "capability_id": "mastodon.unreblog",
        "provider": "mastodon",
        "description": "Undo a boost on a status.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "status_id": {
                    "type": "string",
                    "description": "Status ID from a timeline, search, or get_status.",
                }
            },
            "required": ["status_id"],
        },
        "required_scopes": ["write:statuses"],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.unfavourite",
        "provider": "mastodon",
        "description": "Remove a favourite.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "status_id": {
                    "type": "string",
                    "description": "Status ID from a timeline, search, or get_status.",
                }
            },
            "required": ["status_id"],
        },
        "required_scopes": ["write:favourites"],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.bookmark",
        "provider": "mastodon",
        "description": "Bookmark a status.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "status_id": {
                    "type": "string",
                    "description": "Status ID from a timeline, search, or get_status.",
                }
            },
            "required": ["status_id"],
        },
        "required_scopes": ["write:bookmarks"],
        "scope_options": [
            {
                "scope": "write:bookmarks",
                "label": "Bookmark statuses",
                "capabilities": ["mastodon.bookmark", "mastodon.unbookmark"],
                "default": False,
            },
        ],
    },
    {
        "capability_id": "mastodon.unbookmark",
        "provider": "mastodon",
        "description": "Remove a bookmark.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "status_id": {
                    "type": "string",
                    "description": "Status ID from a timeline, search, or get_status.",
                }
            },
            "required": ["status_id"],
        },
        "required_scopes": ["write:bookmarks"],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.list_bookmarks",
        "provider": "mastodon",
        "description": "List the user's bookmarks.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "max_id": {
                    "type": "string",
                    "description": "Cursor from next_max_id of the previous page.",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 40,
                    "default": 20,
                    "description": "Maximum number of statuses to return, up to 40.",
                },
                "min_id": {
                    "type": "string",
                    "description": "Cursor to page forward to newer entries.",
                },
                "since_id": {
                    "type": "string",
                    "description": "Cursor to only return entries newer than it.",
                },
            },
        },
        "required_scopes": ["read:bookmarks"],
        "scope_options": [
            {
                "scope": "read:bookmarks",
                "label": "Read bookmarks",
                "capabilities": ["mastodon.list_bookmarks"],
                "default": False,
            },
        ],
    },
    {
        "capability_id": "mastodon.list_favourites",
        "provider": "mastodon",
        "description": "List the user's favourites.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "max_id": {
                    "type": "string",
                    "description": "Cursor from next_max_id of the previous page.",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 40,
                    "default": 20,
                    "description": "Maximum number of statuses to return, up to 40.",
                },
                "min_id": {
                    "type": "string",
                    "description": "Cursor to page forward to newer entries.",
                },
                "since_id": {
                    "type": "string",
                    "description": "Cursor to only return entries newer than it.",
                },
            },
        },
        "required_scopes": ["read:favourites"],
        "scope_options": [
            {
                "scope": "read:favourites",
                "label": "Read favourites",
                "capabilities": ["mastodon.list_favourites"],
                "default": False,
            },
        ],
    },
    {
        "capability_id": "mastodon.vote_poll",
        "provider": "mastodon",
        "description": "Vote in a poll.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "poll_id": {
                    "type": "string",
                    "description": "Poll ID from the poll field of a status, or get_poll.",
                },
                "choices": {
                    "type": "array",
                    "items": {"type": "integer"},
                    "description": "Zero-based indexes of the options to vote for.",
                },
            },
            "required": ["poll_id", "choices"],
        },
        "required_scopes": ["write:statuses"],
        "scope_options": [],
    },
    # ---- Follows / mutes ---------------------------------------------------
    {
        "capability_id": "mastodon.follow",
        "provider": "mastodon",
        "description": "Follow an account.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "languages": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Only show posts in these ISO 639 languages in your home feed.",
                },
                "account_id": {
                    "type": "string",
                    "description": "Account ID from lookup_account, search_accounts, or a status author.",
                },
                "reblogs": {
                    "type": "boolean",
                    "description": "Show this account's boosts in your home feed.",
                },
                "notify": {
                    "type": "boolean",
                    "description": "Get a notification each time this account posts.",
                },
            },
            "required": ["account_id"],
        },
        "required_scopes": ["write:follows"],
        "scope_options": [
            {
                "scope": "write:follows",
                "label": "Follow accounts and hashtags",
                "capabilities": [
                    "mastodon.follow",
                    "mastodon.unfollow",
                    "mastodon.authorize_follow_request",
                    "mastodon.reject_follow_request",
                    "mastodon.remove_from_followers",
                    "mastodon.follow_tag",
                    "mastodon.unfollow_tag",
                ],
                "default": False,
            },
        ],
    },
    {
        "capability_id": "mastodon.unfollow",
        "provider": "mastodon",
        "description": "Unfollow an account.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_id": {
                    "type": "string",
                    "description": "Account ID from lookup_account, search_accounts, or a status author.",
                }
            },
            "required": ["account_id"],
        },
        "required_scopes": ["write:follows"],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.mute",
        "provider": "mastodon",
        "description": "Mute an account.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_id": {
                    "type": "string",
                    "description": "Account ID from lookup_account, search_accounts, or a status author.",
                },
                "notifications": {
                    "type": "boolean",
                    "description": "Also hide notifications from this account.",
                },
                "duration": {
                    "type": "integer",
                    "description": "Seconds until the mute ends; 0 or omitted mutes forever.",
                },
            },
            "required": ["account_id"],
        },
        "required_scopes": ["write:mutes"],
        "scope_options": [
            {
                "scope": "write:mutes",
                "label": "Mute accounts and conversations",
                "capabilities": [
                    "mastodon.mute",
                    "mastodon.unmute",
                    "mastodon.mute_conversation",
                    "mastodon.unmute_conversation",
                ],
                "default": False,
            },
        ],
    },
    {
        "capability_id": "mastodon.unmute",
        "provider": "mastodon",
        "description": "Unmute an account.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_id": {
                    "type": "string",
                    "description": "Account ID from lookup_account, search_accounts, or a status author.",
                }
            },
            "required": ["account_id"],
        },
        "required_scopes": ["write:mutes"],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.list_follow_requests",
        "provider": "mastodon",
        "description": "List pending inbound follow requests.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 80,
                    "default": 40,
                    "description": "Maximum number of requests to return, up to 80.",
                },
                "max_id": {
                    "type": "string",
                    "description": "Cursor from next_max_id of the previous page.",
                },
                "since_id": {
                    "type": "string",
                    "description": "Cursor to only return requests newer than it.",
                },
                "min_id": {
                    "type": "string",
                    "description": "Cursor to page forward to newer requests.",
                },
            },
        },
        "required_scopes": ["read:follows"],
        "scope_options": [
            {
                "scope": "read:follows",
                "label": "Read follow requests, relationships, and followed tags",
                "capabilities": [
                    "mastodon.list_follow_requests",
                    "mastodon.get_relationships",
                    "mastodon.get_familiar_followers",
                    "mastodon.list_followed_tags",
                    "mastodon.get_tag",
                ],
                "default": False,
            },
        ],
    },
    {
        "capability_id": "mastodon.authorize_follow_request",
        "provider": "mastodon",
        "description": "Accept an inbound follow request.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_id": {
                    "type": "string",
                    "description": "Account ID from list_follow_requests.",
                    "x-enum-from": "mastodon.list_follow_requests",
                    "x-enum-value-path": "$.accounts[*].id",
                    "x-enum-label-path": "$.accounts[*].acct",
                },
            },
            "required": ["account_id"],
        },
        "required_scopes": ["write:follows"],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.reject_follow_request",
        "provider": "mastodon",
        "description": "Decline an inbound follow request.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_id": {
                    "type": "string",
                    "description": "Account ID from list_follow_requests.",
                    "x-enum-from": "mastodon.list_follow_requests",
                    "x-enum-value-path": "$.accounts[*].id",
                    "x-enum-label-path": "$.accounts[*].acct",
                },
            },
            "required": ["account_id"],
        },
        "required_scopes": ["write:follows"],
        "scope_options": [],
    },
    # ---- Notifications & conversations & lists -----------------------------
    {
        "capability_id": "mastodon.read_notifications",
        "provider": "mastodon",
        "description": "Read the user's notifications.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "types": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Notification types to include, such as mention or follow.",
                },
                "exclude_types": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Notification types to leave out, such as favourite or reblog.",
                },
                "max_id": {
                    "type": "string",
                    "description": "Cursor from next_max_id of the previous page.",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 80,
                    "default": 20,
                    "description": "Maximum number of results to return, up to 80.",
                },
                "since_id": {
                    "type": "string",
                    "description": "Return results newer than this ID.",
                },
                "min_id": {
                    "type": "string",
                    "description": "Return results immediately newer than this ID.",
                },
                "account_id": {
                    "type": "string",
                    "description": "Only return notifications from this account ID.",
                },
                "include_filtered": {
                    "type": "boolean",
                    "description": "Include notifications hidden by your notification policy.",
                },
                "supported_types": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Newer notification types your client handles, so they skip fallback text.",
                },
            },
        },
        "required_scopes": ["read:notifications"],
        "scope_options": [
            {
                "scope": "read:notifications",
                "label": "Read notifications",
                "capabilities": [
                    "mastodon.read_notifications",
                    "mastodon.get_notification",
                    "mastodon.get_unread_notification_count",
                    "mastodon.get_notification_policy",
                    "mastodon.list_notification_requests",
                    "mastodon.get_notification_request",
                    "mastodon.get_notification_requests_merged",
                    "mastodon.read_grouped_notifications",
                    "mastodon.get_notification_group",
                    "mastodon.list_notification_group_accounts",
                    "mastodon.get_grouped_unread_count",
                ],
                "default": True,
            },
        ],
    },
    {
        "capability_id": "mastodon.dismiss_notification",
        "provider": "mastodon",
        "description": "Dismiss a single notification.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "notification_id": {
                    "type": "string",
                    "description": "Notification ID from read_notifications.",
                }
            },
            "required": ["notification_id"],
        },
        "required_scopes": ["write:notifications"],
        "scope_options": [
            {
                "scope": "write:notifications",
                "label": "Dismiss notifications and change filtering",
                "capabilities": [
                    "mastodon.dismiss_notification",
                    "mastodon.clear_notifications",
                    "mastodon.update_notification_policy",
                    "mastodon.accept_notification_request",
                    "mastodon.dismiss_notification_request",
                    "mastodon.accept_notification_requests",
                    "mastodon.dismiss_notification_requests",
                    "mastodon.dismiss_notification_group",
                ],
                "default": False,
            },
        ],
    },
    {
        "capability_id": "mastodon.list_conversations",
        "provider": "mastodon",
        "description": "List DM conversations.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "max_id": {
                    "type": "string",
                    "description": "Cursor from next_max_id of the previous page.",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 40,
                    "default": 20,
                    "description": "Maximum number of conversations to return, up to 40.",
                },
                "since_id": {
                    "type": "string",
                    "description": "Return results newer than this ID.",
                },
                "min_id": {
                    "type": "string",
                    "description": "Return results immediately newer than this ID.",
                },
            },
        },
        "required_scopes": ["read:conversations"],
        "scope_options": [
            {
                "scope": "read:conversations",
                "label": "Read direct conversations",
                "capabilities": ["mastodon.list_conversations"],
                "default": False,
            },
        ],
    },
    {
        "capability_id": "mastodon.list_lists",
        "provider": "mastodon",
        "description": "List the user's curated lists.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["read:lists"],
        "scope_options": [
            {
                "scope": "read:lists",
                "label": "Read your lists",
                "capabilities": [
                    "mastodon.list_lists",
                    "mastodon.list_account_lists",
                    "mastodon.get_list",
                    "mastodon.list_list_accounts",
                    "mastodon.read_list_timeline",
                ],
                "default": False,
            },
        ],
    },
    {
        "capability_id": "mastodon.create_list",
        "provider": "mastodon",
        "description": "Create a new list.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "exclusive": {
                    "type": "boolean",
                    "description": "Hide list members' posts from your home feed.",
                },
                "title": {"type": "string", "description": "Name of the list."},
                "replies_policy": {
                    "type": "string",
                    "enum": ["followed", "list", "none"],
                    "description": "Which replies to show: to anyone you follow, to list members, or none.",
                },
            },
            "required": ["title"],
        },
        "required_scopes": ["write:lists"],
        "scope_options": [
            {
                "scope": "write:lists",
                "label": "Create and manage lists",
                "capabilities": [
                    "mastodon.create_list",
                    "mastodon.update_list",
                    "mastodon.delete_list",
                    "mastodon.add_list_accounts",
                    "mastodon.remove_list_accounts",
                ],
                "default": False,
            },
        ],
    },
    {
        "capability_id": "mastodon.update_list",
        "provider": "mastodon",
        "description": "Update a list's title or replies policy.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "exclusive": {
                    "type": "boolean",
                    "description": "Hide list members' posts from your home feed.",
                },
                "list_id": {
                    "type": "string",
                    "description": "List ID from list_lists.",
                    "x-enum-from": "mastodon.list_lists",
                    "x-enum-value-path": "$.lists[*].id",
                    "x-enum-label-path": "$.lists[*].title",
                },
                "title": {"type": "string", "description": "New name for the list."},
                "replies_policy": {
                    "type": "string",
                    "enum": ["followed", "list", "none"],
                    "description": "Which replies to show: to anyone you follow, to list members, or none.",
                },
            },
            "required": ["list_id"],
        },
        "required_scopes": ["write:lists"],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.delete_list",
        "provider": "mastodon",
        "description": "Delete a list.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "list_id": {
                    "type": "string",
                    "description": "List ID from list_lists.",
                    "x-enum-from": "mastodon.list_lists",
                    "x-enum-value-path": "$.lists[*].id",
                    "x-enum-label-path": "$.lists[*].title",
                },
            },
            "required": ["list_id"],
        },
        "required_scopes": ["write:lists"],
        "scope_options": [],
    },
    # ---- Trending ----------------------------------------------------------
    {
        "capability_id": "mastodon.trending_tags",
        "provider": "mastodon",
        "description": "Currently trending hashtags on the instance.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 20,
                    "default": 10,
                    "description": "Maximum number of hashtags to return, up to 20.",
                },
                "offset": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "Number of results to skip, for paging.",
                },
            },
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.trending_statuses",
        "provider": "mastodon",
        "description": "Currently trending statuses on the instance.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 40,
                    "default": 20,
                    "description": "Maximum number of statuses to return, up to 40.",
                },
                "offset": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "Number of results to skip, for paging.",
                },
            },
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.trending_links",
        "provider": "mastodon",
        "description": "Currently trending links on the instance.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 20,
                    "default": 10,
                    "description": "Maximum number of links to return, up to 20.",
                },
                "offset": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "Number of results to skip, for paging.",
                },
            },
        },
        "required_scopes": [],
        "scope_options": [],
    },
    # ---- Status reads and edits ------------------------------------------------
    {
        "capability_id": "mastodon.get_statuses",
        "provider": "mastodon",
        "description": "Get several statuses by ID in one call.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "status_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Status IDs from timelines, search, or get_status.",
                },
            },
            "required": ["status_ids"],
        },
        "required_scopes": ["read:statuses"],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.get_status_history",
        "provider": "mastodon",
        "description": "List every edit made to a status.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "status_id": {
                    "type": "string",
                    "description": "Status ID from a timeline, search, or get_status.",
                },
            },
            "required": ["status_id"],
        },
        "required_scopes": ["read:statuses"],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.get_status_source",
        "provider": "mastodon",
        "description": "Get the plain-text source of your own status for editing.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "status_id": {
                    "type": "string",
                    "description": "Status ID from a timeline, search, or get_status.",
                },
            },
            "required": ["status_id"],
        },
        "required_scopes": ["read:statuses"],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.translate_status",
        "provider": "mastodon",
        "description": "Translate a status with the instance's translation service.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "status_id": {
                    "type": "string",
                    "description": "Status ID from a timeline, search, or get_status.",
                },
                "lang": {
                    "type": "string",
                    "description": "Target ISO 639 language code; defaults to your locale.",
                },
            },
            "required": ["status_id"],
        },
        "required_scopes": ["read:statuses"],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.list_reblogged_by",
        "provider": "mastodon",
        "description": "List accounts that boosted a status.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "status_id": {
                    "type": "string",
                    "description": "Status ID from a timeline, search, or get_status.",
                },
                "max_id": {
                    "type": "string",
                    "description": "Cursor from next_max_id of the previous page.",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 80,
                    "default": 40,
                    "description": "Maximum number of results to return, up to 80.",
                },
            },
            "required": ["status_id"],
        },
        "required_scopes": ["read:statuses"],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.list_favourited_by",
        "provider": "mastodon",
        "description": "List accounts that favourited a status.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "status_id": {
                    "type": "string",
                    "description": "Status ID from a timeline, search, or get_status.",
                },
                "max_id": {
                    "type": "string",
                    "description": "Cursor from next_max_id of the previous page.",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 80,
                    "default": 40,
                    "description": "Maximum number of results to return, up to 80.",
                },
            },
            "required": ["status_id"],
        },
        "required_scopes": ["read:statuses"],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.list_quotes",
        "provider": "mastodon",
        "description": "List statuses that quote a status.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "status_id": {
                    "type": "string",
                    "description": "Status ID from a timeline, search, or get_status.",
                },
                "max_id": {
                    "type": "string",
                    "description": "Cursor from next_max_id of the previous page.",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 40,
                    "default": 20,
                    "description": "Maximum number of results to return, up to 40.",
                },
            },
            "required": ["status_id"],
        },
        "required_scopes": ["read:statuses"],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.edit_status",
        "provider": "mastodon",
        "description": "Edit the text, media, or poll of one of your statuses.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "status_id": {
                    "type": "string",
                    "description": "Status ID from a timeline, search, or get_status.",
                },
                "status": {
                    "type": "string",
                    "description": "New text content of the status.",
                },
                "spoiler_text": {
                    "type": "string",
                    "description": "Content warning text; empty string removes it.",
                },
                "sensitive": {
                    "type": "boolean",
                    "description": "Mark media as sensitive.",
                },
                "language": {
                    "type": "string",
                    "description": "ISO 639 language code of the status.",
                },
                "media_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Media IDs from upload_media to keep or attach.",
                },
                "media_attributes": {
                    "type": "array",
                    "description": "Alt text or focus changes for attached media.",
                    "items": {
                        "type": "object",
                        "properties": {
                            "id": {
                                "type": "string",
                                "description": "Media ID already attached to the status.",
                            },
                            "description": {
                                "type": "string",
                                "description": "New alt text for the media.",
                            },
                            "focus": {
                                "type": "string",
                                "description": "Focal point as x,y between -1.0 and 1.0.",
                            },
                        },
                        "required": ["id"],
                    },
                },
                "poll": {
                    "type": "object",
                    "description": "Poll to attach; replaces media attachments.",
                    "properties": {
                        "options": {
                            "type": "array",
                            "items": {"type": "string"},
                            "description": "Poll answer choices, at least two.",
                        },
                        "expires_in": {
                            "type": "integer",
                            "description": "Seconds until the poll closes.",
                        },
                        "multiple": {
                            "type": "boolean",
                            "description": "Allow choosing more than one option.",
                        },
                        "hide_totals": {
                            "type": "boolean",
                            "description": "Hide vote counts until the poll ends.",
                        },
                    },
                    "required": ["options", "expires_in"],
                },
                "quote_approval_policy": {
                    "type": "string",
                    "description": "Who may quote the status.",
                    "enum": ["public", "followers", "nobody"],
                },
            },
            "required": ["status_id", "status"],
        },
        "required_scopes": ["write:statuses"],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.update_interaction_policy",
        "provider": "mastodon",
        "description": "Change who may quote one of your statuses.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "status_id": {
                    "type": "string",
                    "description": "Status ID from a timeline, search, or get_status.",
                },
                "quote_approval_policy": {
                    "type": "string",
                    "description": "Who may quote the status.",
                    "enum": ["public", "followers", "nobody"],
                },
            },
            "required": ["status_id", "quote_approval_policy"],
        },
        "required_scopes": ["write:statuses"],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.revoke_quote",
        "provider": "mastodon",
        "description": "Detach another status that quotes one of your statuses.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "status_id": {
                    "type": "string",
                    "description": "ID of your status that was quoted.",
                },
                "quoting_status_id": {
                    "type": "string",
                    "description": "ID of the quoting status, from list_quotes.",
                },
            },
            "required": ["status_id", "quoting_status_id"],
        },
        "required_scopes": ["write:statuses"],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.mute_conversation",
        "provider": "mastodon",
        "description": "Stop notifications from the thread a status belongs to.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "status_id": {
                    "type": "string",
                    "description": "Status ID from a timeline, search, or get_status.",
                },
            },
            "required": ["status_id"],
        },
        "required_scopes": ["write:mutes"],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.unmute_conversation",
        "provider": "mastodon",
        "description": "Resume notifications from a muted thread.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "status_id": {
                    "type": "string",
                    "description": "Status ID from a timeline, search, or get_status.",
                },
            },
            "required": ["status_id"],
        },
        "required_scopes": ["write:mutes"],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.pin_status",
        "provider": "mastodon",
        "description": "Pin one of your statuses to the top of your profile.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "status_id": {
                    "type": "string",
                    "description": "Status ID from a timeline, search, or get_status.",
                },
            },
            "required": ["status_id"],
        },
        "required_scopes": ["write:accounts"],
        "scope_options": [
            {
                "scope": "write:accounts",
                "label": "Edit your profile, pins, and featured content",
                "capabilities": [
                    "mastodon.pin_status",
                    "mastodon.unpin_status",
                    "mastodon.endorse",
                    "mastodon.unendorse",
                    "mastodon.set_account_note",
                    "mastodon.update_credentials",
                    "mastodon.update_profile",
                    "mastodon.delete_avatar",
                    "mastodon.delete_header",
                    "mastodon.feature_tag",
                    "mastodon.unfeature_tag",
                    "mastodon.create_featured_tag",
                    "mastodon.delete_featured_tag",
                    "mastodon.dismiss_announcement",
                    "mastodon.mark_annual_report_read",
                    "mastodon.generate_annual_report",
                ],
                "default": False,
            },
        ],
    },
    {
        "capability_id": "mastodon.unpin_status",
        "provider": "mastodon",
        "description": "Unpin a status from your profile.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "status_id": {
                    "type": "string",
                    "description": "Status ID from a timeline, search, or get_status.",
                },
            },
            "required": ["status_id"],
        },
        "required_scopes": ["write:accounts"],
        "scope_options": [],
    },
    # ---- Scheduled statuses ----------------------------------------------------
    {
        "capability_id": "mastodon.list_scheduled_statuses",
        "provider": "mastodon",
        "description": "List statuses scheduled to post later.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "max_id": {
                    "type": "string",
                    "description": "Cursor from next_max_id of the previous page.",
                },
                "since_id": {
                    "type": "string",
                    "description": "Return results newer than this ID.",
                },
                "min_id": {
                    "type": "string",
                    "description": "Return results immediately newer than this ID.",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 40,
                    "default": 20,
                    "description": "Maximum number of results to return, up to 40.",
                },
            },
        },
        "required_scopes": ["read:statuses"],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.get_scheduled_status",
        "provider": "mastodon",
        "description": "Get one scheduled status.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "scheduled_status_id": {
                    "type": "string",
                    "description": "Scheduled status ID from list_scheduled_statuses.",
                    "x-enum-from": "mastodon.list_scheduled_statuses",
                    "x-enum-value-path": "$.scheduled_statuses[*].id",
                    "x-enum-label-path": "$.scheduled_statuses[*].scheduled_at",
                },
            },
            "required": ["scheduled_status_id"],
        },
        "required_scopes": ["read:statuses"],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.update_scheduled_status",
        "provider": "mastodon",
        "description": "Move a scheduled status to a new time.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "scheduled_status_id": {
                    "type": "string",
                    "description": "Scheduled status ID from list_scheduled_statuses.",
                    "x-enum-from": "mastodon.list_scheduled_statuses",
                    "x-enum-value-path": "$.scheduled_statuses[*].id",
                    "x-enum-label-path": "$.scheduled_statuses[*].scheduled_at",
                },
                "scheduled_at": {
                    "type": "string",
                    "description": "New ISO 8601 time, at least 5 minutes from now.",
                },
            },
            "required": ["scheduled_status_id", "scheduled_at"],
        },
        "required_scopes": ["write:statuses"],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.cancel_scheduled_status",
        "provider": "mastodon",
        "description": "Cancel a scheduled status so it never posts.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "scheduled_status_id": {
                    "type": "string",
                    "description": "Scheduled status ID from list_scheduled_statuses.",
                    "x-enum-from": "mastodon.list_scheduled_statuses",
                    "x-enum-value-path": "$.scheduled_statuses[*].id",
                    "x-enum-label-path": "$.scheduled_statuses[*].scheduled_at",
                },
            },
            "required": ["scheduled_status_id"],
        },
        "required_scopes": ["write:statuses"],
        "scope_options": [],
    },
    # ---- Media and polls -------------------------------------------------------
    {
        "capability_id": "mastodon.get_media",
        "provider": "mastodon",
        "description": "Get a media attachment, for example to check processing finished.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "media_id": {
                    "type": "string",
                    "description": "Media attachment ID from upload_media or a status.",
                },
            },
            "required": ["media_id"],
        },
        "required_scopes": ["write:media"],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.update_media",
        "provider": "mastodon",
        "description": "Change alt text or focal point of an unattached media upload.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "media_id": {
                    "type": "string",
                    "description": "Media attachment ID from upload_media or a status.",
                },
                "description": {
                    "type": "string",
                    "description": "Alt text for the media.",
                },
                "focus": {
                    "type": "string",
                    "description": "Focal point as x,y between -1.0 and 1.0.",
                },
            },
            "required": ["media_id"],
        },
        "required_scopes": ["write:media"],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.delete_media",
        "provider": "mastodon",
        "description": "Delete a media upload that is not attached to a status.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "media_id": {
                    "type": "string",
                    "description": "Media attachment ID from upload_media or a status.",
                },
            },
            "required": ["media_id"],
        },
        "required_scopes": ["write:media"],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.get_poll",
        "provider": "mastodon",
        "description": "Get a poll with its current results.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "poll_id": {
                    "type": "string",
                    "description": "Poll ID from the poll field of a status.",
                },
            },
            "required": ["poll_id"],
        },
        "required_scopes": ["read:statuses"],
        "scope_options": [],
    },
    # ---- Accounts and profile --------------------------------------------------
    {
        "capability_id": "mastodon.get_accounts",
        "provider": "mastodon",
        "description": "Get several accounts by ID in one call.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Account IDs from lookup_account, search_accounts, or a status author.",
                },
            },
            "required": ["account_ids"],
        },
        "required_scopes": ["read:accounts"],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.list_account_statuses",
        "provider": "mastodon",
        "description": "List statuses posted by an account.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_id": {
                    "type": "string",
                    "description": "Account ID from lookup_account, search_accounts, or a status author.",
                },
                "max_id": {
                    "type": "string",
                    "description": "Cursor from next_max_id of the previous page.",
                },
                "since_id": {
                    "type": "string",
                    "description": "Return results newer than this ID.",
                },
                "min_id": {
                    "type": "string",
                    "description": "Return results immediately newer than this ID.",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 40,
                    "default": 20,
                    "description": "Maximum number of results to return, up to 40.",
                },
                "only_media": {
                    "type": "boolean",
                    "description": "Only return statuses with media.",
                },
                "exclude_replies": {
                    "type": "boolean",
                    "description": "Leave out replies to other accounts.",
                },
                "exclude_reblogs": {
                    "type": "boolean",
                    "description": "Leave out boosts.",
                },
                "pinned": {
                    "type": "boolean",
                    "description": "Only return pinned statuses.",
                },
                "tagged": {
                    "type": "string",
                    "description": "Hashtag name without the leading #.",
                },
            },
            "required": ["account_id"],
        },
        "required_scopes": ["read:statuses"],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.list_followers",
        "provider": "mastodon",
        "description": "List accounts that follow an account.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_id": {
                    "type": "string",
                    "description": "Account ID from lookup_account, search_accounts, or a status author.",
                },
                "max_id": {
                    "type": "string",
                    "description": "Cursor from next_max_id of the previous page.",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 80,
                    "default": 40,
                    "description": "Maximum number of results to return, up to 80.",
                },
            },
            "required": ["account_id"],
        },
        "required_scopes": ["read:accounts"],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.list_following",
        "provider": "mastodon",
        "description": "List accounts that an account follows.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_id": {
                    "type": "string",
                    "description": "Account ID from lookup_account, search_accounts, or a status author.",
                },
                "max_id": {
                    "type": "string",
                    "description": "Cursor from next_max_id of the previous page.",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 80,
                    "default": 40,
                    "description": "Maximum number of results to return, up to 80.",
                },
            },
            "required": ["account_id"],
        },
        "required_scopes": ["read:accounts"],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.list_account_featured_tags",
        "provider": "mastodon",
        "description": "List hashtags an account features on its profile.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_id": {
                    "type": "string",
                    "description": "Account ID from lookup_account, search_accounts, or a status author.",
                },
            },
            "required": ["account_id"],
        },
        "required_scopes": ["read:accounts"],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.list_account_lists",
        "provider": "mastodon",
        "description": "List your lists that contain an account.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_id": {
                    "type": "string",
                    "description": "Account ID from lookup_account, search_accounts, or a status author.",
                },
            },
            "required": ["account_id"],
        },
        "required_scopes": ["read:lists"],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.list_account_endorsements",
        "provider": "mastodon",
        "description": "List accounts that an account features on its profile.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_id": {
                    "type": "string",
                    "description": "Account ID from lookup_account, search_accounts, or a status author.",
                },
                "max_id": {
                    "type": "string",
                    "description": "Cursor from next_max_id of the previous page.",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 80,
                    "default": 40,
                    "description": "Maximum number of results to return, up to 80.",
                },
            },
            "required": ["account_id"],
        },
        "required_scopes": ["read:accounts"],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.remove_from_followers",
        "provider": "mastodon",
        "description": "Remove an account from your followers.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_id": {
                    "type": "string",
                    "description": "Account ID from lookup_account, search_accounts, or a status author.",
                },
            },
            "required": ["account_id"],
        },
        "required_scopes": ["write:follows"],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.block",
        "provider": "mastodon",
        "description": "Hide an account's posts and stop it following or mentioning you.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_id": {
                    "type": "string",
                    "description": "Account ID from lookup_account, search_accounts, or a status author.",
                },
            },
            "required": ["account_id"],
        },
        "required_scopes": ["write:blocks"],
        "scope_options": [
            {
                "scope": "write:blocks",
                "label": "Block and unblock accounts and domains",
                "capabilities": [
                    "mastodon.block",
                    "mastodon.unblock",
                    "mastodon.block_domain",
                    "mastodon.unblock_domain",
                ],
                "default": False,
            },
        ],
    },
    {
        "capability_id": "mastodon.unblock",
        "provider": "mastodon",
        "description": "Remove a block so the account can see and follow you again.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_id": {
                    "type": "string",
                    "description": "Account ID from lookup_account, search_accounts, or a status author.",
                },
            },
            "required": ["account_id"],
        },
        "required_scopes": ["write:blocks"],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.endorse",
        "provider": "mastodon",
        "description": "Feature an account you follow on your profile.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_id": {
                    "type": "string",
                    "description": "Account ID from lookup_account, search_accounts, or a status author.",
                },
            },
            "required": ["account_id"],
        },
        "required_scopes": ["write:accounts"],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.unendorse",
        "provider": "mastodon",
        "description": "Stop featuring an account on your profile.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_id": {
                    "type": "string",
                    "description": "Account ID from lookup_account, search_accounts, or a status author.",
                },
            },
            "required": ["account_id"],
        },
        "required_scopes": ["write:accounts"],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.set_account_note",
        "provider": "mastodon",
        "description": "Set your private note about an account.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_id": {
                    "type": "string",
                    "description": "Account ID from lookup_account, search_accounts, or a status author.",
                },
                "comment": {
                    "type": "string",
                    "description": "Note text; empty string clears the note.",
                },
            },
            "required": ["account_id", "comment"],
        },
        "required_scopes": ["write:accounts"],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.get_relationships",
        "provider": "mastodon",
        "description": "Get your follow, block, and mute relationship with accounts.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Account IDs from lookup_account, search_accounts, or a status author.",
                },
                "with_suspended": {
                    "type": "boolean",
                    "description": "Include suspended accounts in the result.",
                },
            },
            "required": ["account_ids"],
        },
        "required_scopes": ["read:follows"],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.get_familiar_followers",
        "provider": "mastodon",
        "description": "List accounts you follow that also follow the given accounts.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Account IDs from lookup_account, search_accounts, or a status author.",
                },
            },
            "required": ["account_ids"],
        },
        "required_scopes": ["read:follows"],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.update_credentials",
        "provider": "mastodon",
        "description": "Update your profile text, flags, and posting defaults.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "display_name": {
                    "type": "string",
                    "description": "Name shown on your profile.",
                },
                "note": {"type": "string", "description": "Profile bio text."},
                "avatar_description": {
                    "type": "string",
                    "description": "Alt text for your avatar image.",
                },
                "header_description": {
                    "type": "string",
                    "description": "Alt text for your header image.",
                },
                "locked": {
                    "type": "boolean",
                    "description": "Require approval for new followers.",
                },
                "bot": {
                    "type": "boolean",
                    "description": "Mark the account as automated.",
                },
                "discoverable": {
                    "type": "boolean",
                    "description": "Show the account in the profile directory.",
                },
                "hide_collections": {
                    "type": "boolean",
                    "description": "Hide your followers and following lists.",
                },
                "indexable": {
                    "type": "boolean",
                    "description": "Allow your public posts in search results.",
                },
                "attribution_domains": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Websites allowed to credit you as author, up to 10.",
                },
                "fields": {
                    "type": "array",
                    "description": "Profile metadata rows; replaces all existing rows.",
                    "items": {
                        "type": "object",
                        "properties": {
                            "name": {
                                "type": "string",
                                "description": "Label of the profile field.",
                            },
                            "value": {
                                "type": "string",
                                "description": "Value of the profile field.",
                            },
                        },
                    },
                },
                "source": {
                    "type": "object",
                    "description": "Default settings for new posts.",
                    "properties": {
                        "privacy": {
                            "type": "string",
                            "description": "Default post visibility.",
                            "enum": ["public", "unlisted", "private"],
                        },
                        "sensitive": {
                            "type": "boolean",
                            "description": "Mark media as sensitive by default.",
                        },
                        "language": {
                            "type": "string",
                            "description": "Default ISO 639 post language.",
                        },
                        "quote_policy": {
                            "type": "string",
                            "description": "Default quote policy.",
                            "enum": ["public", "followers", "nobody"],
                        },
                        "spoiler_field": {
                            "type": "boolean",
                            "description": "Add a content warning field to new posts by default (Mastodon 5.0+).",
                        },
                    },
                },
            },
        },
        "required_scopes": ["write:accounts"],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.get_profile",
        "provider": "mastodon",
        "description": "Get your full editable profile (Mastodon 4.6+).",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["read:accounts"],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.update_profile",
        "provider": "mastodon",
        "description": "Update your profile text, flags, and profile tabs (Mastodon 4.6+).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "display_name": {
                    "type": "string",
                    "description": "Name shown on your profile.",
                },
                "note": {"type": "string", "description": "Profile bio text."},
                "avatar_description": {
                    "type": "string",
                    "description": "Alt text for your avatar image.",
                },
                "header_description": {
                    "type": "string",
                    "description": "Alt text for your header image.",
                },
                "locked": {
                    "type": "boolean",
                    "description": "Require approval for new followers.",
                },
                "bot": {
                    "type": "boolean",
                    "description": "Mark the account as automated.",
                },
                "discoverable": {
                    "type": "boolean",
                    "description": "Show the account in the profile directory.",
                },
                "hide_collections": {
                    "type": "boolean",
                    "description": "Hide your followers and following lists.",
                },
                "indexable": {
                    "type": "boolean",
                    "description": "Allow your public posts in search results.",
                },
                "attribution_domains": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Websites allowed to credit you as author, up to 10.",
                },
                "fields": {
                    "type": "array",
                    "description": "Profile metadata rows; replaces all existing rows.",
                    "items": {
                        "type": "object",
                        "properties": {
                            "name": {
                                "type": "string",
                                "description": "Label of the profile field.",
                            },
                            "value": {
                                "type": "string",
                                "description": "Value of the profile field.",
                            },
                        },
                    },
                },
                "show_media": {
                    "type": "boolean",
                    "description": "Show a Media tab with your attachments on your profile.",
                },
                "show_media_replies": {
                    "type": "boolean",
                    "description": "Include media from your replies in the Media tab.",
                },
                "show_featured": {
                    "type": "boolean",
                    "description": "Show a Featured tab on your profile.",
                },
            },
        },
        "required_scopes": ["write:accounts"],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.delete_avatar",
        "provider": "mastodon",
        "description": "Remove your profile avatar image.",
        "destructive": True,
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["write:accounts"],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.delete_header",
        "provider": "mastodon",
        "description": "Remove your profile header image.",
        "destructive": True,
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["write:accounts"],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.get_preferences",
        "provider": "mastodon",
        "description": "Get your posting and reading preferences.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["read:accounts"],
        "scope_options": [],
    },
    # ---- Blocks, mutes, and endorsements ---------------------------------------
    {
        "capability_id": "mastodon.list_blocks",
        "provider": "mastodon",
        "description": "List accounts you have blocked.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "max_id": {
                    "type": "string",
                    "description": "Cursor from next_max_id of the previous page.",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 80,
                    "default": 40,
                    "description": "Maximum number of results to return, up to 80.",
                },
            },
        },
        "required_scopes": ["read:blocks"],
        "scope_options": [
            {
                "scope": "read:blocks",
                "label": "Read blocked accounts and domains",
                "capabilities": ["mastodon.list_blocks", "mastodon.list_domain_blocks"],
                "default": False,
            },
        ],
    },
    {
        "capability_id": "mastodon.list_mutes",
        "provider": "mastodon",
        "description": "List accounts you have muted.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "max_id": {
                    "type": "string",
                    "description": "Cursor from next_max_id of the previous page.",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 80,
                    "default": 40,
                    "description": "Maximum number of results to return, up to 80.",
                },
            },
        },
        "required_scopes": ["read:mutes"],
        "scope_options": [
            {
                "scope": "read:mutes",
                "label": "Read muted accounts",
                "capabilities": ["mastodon.list_mutes"],
                "default": False,
            },
        ],
    },
    {
        "capability_id": "mastodon.list_endorsements",
        "provider": "mastodon",
        "description": "List accounts you feature on your profile.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "max_id": {
                    "type": "string",
                    "description": "Cursor from next_max_id of the previous page.",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 80,
                    "default": 40,
                    "description": "Maximum number of results to return, up to 80.",
                },
            },
        },
        "required_scopes": ["read:accounts"],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.list_domain_blocks",
        "provider": "mastodon",
        "description": "List domains you have blocked.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "max_id": {
                    "type": "string",
                    "description": "Cursor from next_max_id of the previous page.",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 200,
                    "default": 100,
                    "description": "Maximum number of results to return, up to 200.",
                },
            },
        },
        "required_scopes": ["read:blocks"],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.block_domain",
        "provider": "mastodon",
        "description": "Hide all content and followers from a domain.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "domain": {
                    "type": "string",
                    "description": "Domain to block, such as example.social.",
                },
            },
            "required": ["domain"],
        },
        "required_scopes": ["write:blocks"],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.unblock_domain",
        "provider": "mastodon",
        "description": "Remove a domain block.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "domain": {
                    "type": "string",
                    "description": "Domain to unblock, from list_domain_blocks.",
                },
            },
            "required": ["domain"],
        },
        "required_scopes": ["write:blocks"],
        "scope_options": [],
    },
    # ---- Hashtags, featured tags, and suggestions ------------------------------
    {
        "capability_id": "mastodon.list_followed_tags",
        "provider": "mastodon",
        "description": "List hashtags you follow.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "max_id": {
                    "type": "string",
                    "description": "Cursor from next_max_id of the previous page.",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 200,
                    "default": 100,
                    "description": "Maximum number of results to return, up to 200.",
                },
            },
        },
        "required_scopes": ["read:follows"],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.get_tag",
        "provider": "mastodon",
        "description": "Get a hashtag with usage history and whether you follow it.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "tag": {
                    "type": "string",
                    "description": "Hashtag name without the leading #.",
                },
            },
            "required": ["tag"],
        },
        "required_scopes": ["read:follows"],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.follow_tag",
        "provider": "mastodon",
        "description": "Follow a hashtag so its posts appear in your home feed.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "tag": {
                    "type": "string",
                    "description": "Hashtag name without the leading #.",
                },
            },
            "required": ["tag"],
        },
        "required_scopes": ["write:follows"],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.unfollow_tag",
        "provider": "mastodon",
        "description": "Stop following a hashtag.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "tag": {
                    "type": "string",
                    "description": "Hashtag name without the leading #.",
                },
            },
            "required": ["tag"],
        },
        "required_scopes": ["write:follows"],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.feature_tag",
        "provider": "mastodon",
        "description": "Feature a hashtag on your profile (Mastodon 4.4+).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "tag": {
                    "type": "string",
                    "description": "Hashtag name without the leading #.",
                },
            },
            "required": ["tag"],
        },
        "required_scopes": ["write:accounts"],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.unfeature_tag",
        "provider": "mastodon",
        "description": "Stop featuring a hashtag on your profile (Mastodon 4.4+).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "tag": {
                    "type": "string",
                    "description": "Hashtag name without the leading #.",
                },
            },
            "required": ["tag"],
        },
        "required_scopes": ["write:accounts"],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.list_featured_tags",
        "provider": "mastodon",
        "description": "List hashtags you feature on your profile.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["read:accounts"],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.create_featured_tag",
        "provider": "mastodon",
        "description": "Feature a hashtag on your profile.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "Hashtag name without the leading #.",
                },
            },
            "required": ["name"],
        },
        "required_scopes": ["write:accounts"],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.delete_featured_tag",
        "provider": "mastodon",
        "description": "Remove a featured hashtag from your profile.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "featured_tag_id": {
                    "type": "string",
                    "description": "Featured tag ID from list_featured_tags.",
                    "x-enum-from": "mastodon.list_featured_tags",
                    "x-enum-value-path": "$.featured_tags[*].id",
                    "x-enum-label-path": "$.featured_tags[*].name",
                },
            },
            "required": ["featured_tag_id"],
        },
        "required_scopes": ["write:accounts"],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.list_featured_tag_suggestions",
        "provider": "mastodon",
        "description": "Suggest hashtags to feature, based on your recent posts.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["read:accounts"],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.list_suggestions",
        "provider": "mastodon",
        "description": "Suggest accounts to follow.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 80,
                    "default": 40,
                    "description": "Maximum number of results to return, up to 80.",
                },
            },
        },
        "required_scopes": ["read"],
        "scope_options": [
            {
                "scope": "read",
                "label": "Get follow suggestions (grants all read access)",
                "capabilities": [
                    "mastodon.list_suggestions",
                    "mastodon.remove_suggestion",
                ],
                "default": False,
            },
        ],
    },
    {
        "capability_id": "mastodon.remove_suggestion",
        "provider": "mastodon",
        "description": "Stop suggesting an account to follow.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_id": {
                    "type": "string",
                    "description": "Account ID from lookup_account, search_accounts, or a status author.",
                },
            },
            "required": ["account_id"],
        },
        "required_scopes": ["read"],
        "scope_options": [],
    },
    # ---- Reports ---------------------------------------------------------------
    {
        "capability_id": "mastodon.create_report",
        "provider": "mastodon",
        "description": "Report an account or statuses to moderators.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_id": {
                    "type": "string",
                    "description": "Account ID from lookup_account, search_accounts, or a status author.",
                },
                "status_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Status IDs by the reported account to attach as evidence.",
                },
                "comment": {
                    "type": "string",
                    "description": "Reason for the report, up to 1000 characters.",
                },
                "forward": {
                    "type": "boolean",
                    "description": "Also send the report to the remote instance.",
                },
                "forward_to_domains": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Extra remote domains to forward the report to.",
                },
                "category": {
                    "type": "string",
                    "description": "Report category.",
                    "enum": ["spam", "legal", "violation", "other"],
                },
                "rule_ids": {
                    "type": "array",
                    "items": {"type": "integer"},
                    "description": "Rule IDs from list_instance_rules, for violation reports.",
                },
            },
            "required": ["account_id"],
        },
        "required_scopes": ["write:reports"],
        "scope_options": [
            {
                "scope": "write:reports",
                "label": "Report accounts to moderators",
                "capabilities": ["mastodon.create_report"],
                "default": False,
            },
        ],
    },
    # ---- Notification management -----------------------------------------------
    {
        "capability_id": "mastodon.get_notification",
        "provider": "mastodon",
        "description": "Get one notification with its type, sender, and related status.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "notification_id": {
                    "type": "string",
                    "description": "Notification ID from read_notifications.",
                },
                "supported_types": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Newer notification types your client handles, so they skip fallback text.",
                },
            },
            "required": ["notification_id"],
        },
        "required_scopes": ["read:notifications"],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.clear_notifications",
        "provider": "mastodon",
        "description": "Dismiss all of your notifications.",
        "destructive": True,
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["write:notifications"],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.get_unread_notification_count",
        "provider": "mastodon",
        "description": "Count unread notifications (Mastodon 4.3+).",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "types": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Notification types to include, such as mention or follow.",
                },
                "exclude_types": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Notification types to leave out, such as favourite or reblog.",
                },
                "account_id": {
                    "type": "string",
                    "description": "Only count notifications from this account ID.",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 1000,
                    "default": 100,
                    "description": "Maximum number of results to return, up to 1000.",
                },
            },
        },
        "required_scopes": ["read:notifications"],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.get_notification_policy",
        "provider": "mastodon",
        "description": "Get how notifications from unknown accounts are filtered.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["read:notifications"],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.update_notification_policy",
        "provider": "mastodon",
        "description": "Change how notifications from unknown accounts are filtered.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "for_not_following": {
                    "type": "string",
                    "description": "How to handle these notifications.",
                    "enum": ["accept", "filter", "drop"],
                },
                "for_not_followers": {
                    "type": "string",
                    "description": "How to handle these notifications.",
                    "enum": ["accept", "filter", "drop"],
                },
                "for_new_accounts": {
                    "type": "string",
                    "description": "How to handle these notifications.",
                    "enum": ["accept", "filter", "drop"],
                },
                "for_private_mentions": {
                    "type": "string",
                    "description": "How to handle these notifications.",
                    "enum": ["accept", "filter", "drop"],
                },
                "for_limited_accounts": {
                    "type": "string",
                    "description": "How to handle these notifications.",
                    "enum": ["accept", "filter", "drop"],
                },
            },
        },
        "required_scopes": ["write:notifications"],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.list_notification_requests",
        "provider": "mastodon",
        "description": "List filtered notification requests from unknown accounts.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "max_id": {
                    "type": "string",
                    "description": "Cursor from next_max_id of the previous page.",
                },
                "since_id": {
                    "type": "string",
                    "description": "Return results newer than this ID.",
                },
                "min_id": {
                    "type": "string",
                    "description": "Return results immediately newer than this ID.",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 80,
                    "default": 40,
                    "description": "Maximum number of results to return, up to 80.",
                },
            },
        },
        "required_scopes": ["read:notifications"],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.get_notification_request",
        "provider": "mastodon",
        "description": "Get one filtered notification request.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "request_id": {
                    "type": "string",
                    "description": "Notification request ID from list_notification_requests.",
                    "x-enum-from": "mastodon.list_notification_requests",
                    "x-enum-value-path": "$.requests[*].id",
                    "x-enum-label-path": "$.requests[*].account.acct",
                },
            },
            "required": ["request_id"],
        },
        "required_scopes": ["read:notifications"],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.accept_notification_request",
        "provider": "mastodon",
        "description": "Accept a filtered notification request.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "request_id": {
                    "type": "string",
                    "description": "Notification request ID from list_notification_requests.",
                    "x-enum-from": "mastodon.list_notification_requests",
                    "x-enum-value-path": "$.requests[*].id",
                    "x-enum-label-path": "$.requests[*].account.acct",
                },
            },
            "required": ["request_id"],
        },
        "required_scopes": ["write:notifications"],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.dismiss_notification_request",
        "provider": "mastodon",
        "description": "Dismiss a filtered notification request.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "request_id": {
                    "type": "string",
                    "description": "Notification request ID from list_notification_requests.",
                    "x-enum-from": "mastodon.list_notification_requests",
                    "x-enum-value-path": "$.requests[*].id",
                    "x-enum-label-path": "$.requests[*].account.acct",
                },
            },
            "required": ["request_id"],
        },
        "required_scopes": ["write:notifications"],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.accept_notification_requests",
        "provider": "mastodon",
        "description": "Accept several filtered notification requests.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "request_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Request IDs from list_notification_requests.",
                },
            },
            "required": ["request_ids"],
        },
        "required_scopes": ["write:notifications"],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.dismiss_notification_requests",
        "provider": "mastodon",
        "description": "Dismiss several filtered notification requests.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "request_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Request IDs from list_notification_requests.",
                },
            },
            "required": ["request_ids"],
        },
        "required_scopes": ["write:notifications"],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.get_notification_requests_merged",
        "provider": "mastodon",
        "description": "Check whether accepted requests are merged into notifications.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["read:notifications"],
        "scope_options": [],
    },
    # ---- Grouped notifications -------------------------------------------------
    {
        "capability_id": "mastodon.read_grouped_notifications",
        "provider": "mastodon",
        "description": "Read notifications grouped by type and status (Mastodon 4.3+).",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "max_id": {
                    "type": "string",
                    "description": "Cursor from next_max_id of the previous page.",
                },
                "since_id": {
                    "type": "string",
                    "description": "Return results newer than this ID.",
                },
                "min_id": {
                    "type": "string",
                    "description": "Return results immediately newer than this ID.",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 80,
                    "default": 40,
                    "description": "Maximum number of results to return, up to 80.",
                },
                "types": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Notification types to include, such as mention or follow.",
                },
                "exclude_types": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Notification types to leave out, such as favourite or reblog.",
                },
                "grouped_types": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Types to group, such as favourite, reblog, or follow.",
                },
                "account_id": {
                    "type": "string",
                    "description": "Only return notifications from this account ID.",
                },
                "expand_accounts": {
                    "type": "string",
                    "description": "Return full accounts or only avatars for groups.",
                    "enum": ["full", "partial_avatars"],
                },
                "include_filtered": {
                    "type": "boolean",
                    "description": "Include notifications hidden by your filters.",
                },
                "supported_types": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Newer notification types your client handles, so they skip fallback text.",
                },
            },
        },
        "required_scopes": ["read:notifications"],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.get_notification_group",
        "provider": "mastodon",
        "description": "Get one notification group.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "group_key": {
                    "type": "string",
                    "description": "Notification group key from read_grouped_notifications.",
                },
                "supported_types": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Newer notification types your client handles, so they skip fallback text.",
                },
            },
            "required": ["group_key"],
        },
        "required_scopes": ["read:notifications"],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.dismiss_notification_group",
        "provider": "mastodon",
        "description": "Dismiss every notification in a group.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "group_key": {
                    "type": "string",
                    "description": "Notification group key from read_grouped_notifications.",
                },
            },
            "required": ["group_key"],
        },
        "required_scopes": ["write:notifications"],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.list_notification_group_accounts",
        "provider": "mastodon",
        "description": "List all accounts in a notification group.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "group_key": {
                    "type": "string",
                    "description": "Notification group key from read_grouped_notifications.",
                },
            },
            "required": ["group_key"],
        },
        "required_scopes": ["read:notifications"],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.get_grouped_unread_count",
        "provider": "mastodon",
        "description": "Count unread notification groups (Mastodon 4.3+).",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "types": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Notification types to include, such as mention or follow.",
                },
                "exclude_types": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Notification types to leave out, such as favourite or reblog.",
                },
                "grouped_types": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Types to group, such as favourite, reblog, or follow.",
                },
                "account_id": {
                    "type": "string",
                    "description": "Only count notifications from this account ID.",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 1000,
                    "default": 100,
                    "description": "Maximum number of results to return, up to 1000.",
                },
            },
        },
        "required_scopes": ["read:notifications"],
        "scope_options": [],
    },
    # ---- Conversations, lists, and markers -------------------------------------
    {
        "capability_id": "mastodon.delete_conversation",
        "provider": "mastodon",
        "description": "Remove a direct conversation from your list.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "conversation_id": {
                    "type": "string",
                    "description": "Conversation ID from list_conversations.",
                    "x-enum-from": "mastodon.list_conversations",
                    "x-enum-value-path": "$.conversations[*].id",
                    "x-enum-label-path": "$.conversations[*].accounts[0].acct",
                },
            },
            "required": ["conversation_id"],
        },
        "required_scopes": ["write:conversations"],
        "scope_options": [
            {
                "scope": "write:conversations",
                "label": "Manage direct conversations",
                "capabilities": [
                    "mastodon.delete_conversation",
                    "mastodon.mark_conversation_read",
                ],
                "default": False,
            },
        ],
    },
    {
        "capability_id": "mastodon.mark_conversation_read",
        "provider": "mastodon",
        "description": "Mark a direct conversation as read.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "conversation_id": {
                    "type": "string",
                    "description": "Conversation ID from list_conversations.",
                    "x-enum-from": "mastodon.list_conversations",
                    "x-enum-value-path": "$.conversations[*].id",
                    "x-enum-label-path": "$.conversations[*].accounts[0].acct",
                },
            },
            "required": ["conversation_id"],
        },
        "required_scopes": ["write:conversations"],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.get_list",
        "provider": "mastodon",
        "description": "Get one of your lists.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "list_id": {
                    "type": "string",
                    "description": "List ID from list_lists.",
                    "x-enum-from": "mastodon.list_lists",
                    "x-enum-value-path": "$.lists[*].id",
                    "x-enum-label-path": "$.lists[*].title",
                },
            },
            "required": ["list_id"],
        },
        "required_scopes": ["read:lists"],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.list_list_accounts",
        "provider": "mastodon",
        "description": "List accounts in one of your lists.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "list_id": {
                    "type": "string",
                    "description": "List ID from list_lists.",
                    "x-enum-from": "mastodon.list_lists",
                    "x-enum-value-path": "$.lists[*].id",
                    "x-enum-label-path": "$.lists[*].title",
                },
                "max_id": {
                    "type": "string",
                    "description": "Cursor from next_max_id of the previous page.",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 80,
                    "default": 40,
                    "description": "Maximum number of results to return, up to 80.",
                },
            },
            "required": ["list_id"],
        },
        "required_scopes": ["read:lists"],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.add_list_accounts",
        "provider": "mastodon",
        "description": "Add accounts you follow to a list.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "list_id": {
                    "type": "string",
                    "description": "List ID from list_lists.",
                    "x-enum-from": "mastodon.list_lists",
                    "x-enum-value-path": "$.lists[*].id",
                    "x-enum-label-path": "$.lists[*].title",
                },
                "account_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Account IDs from lookup_account, search_accounts, or a status author.",
                },
            },
            "required": ["list_id", "account_ids"],
        },
        "required_scopes": ["write:lists"],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.remove_list_accounts",
        "provider": "mastodon",
        "description": "Remove accounts from a list.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "list_id": {
                    "type": "string",
                    "description": "List ID from list_lists.",
                    "x-enum-from": "mastodon.list_lists",
                    "x-enum-value-path": "$.lists[*].id",
                    "x-enum-label-path": "$.lists[*].title",
                },
                "account_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Account IDs from lookup_account, search_accounts, or a status author.",
                },
            },
            "required": ["list_id", "account_ids"],
        },
        "required_scopes": ["write:lists"],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.get_markers",
        "provider": "mastodon",
        "description": "Get your saved read position in home and notifications.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "timelines": {
                    "type": "array",
                    "items": {"type": "string", "enum": ["home", "notifications"]},
                    "description": "Timelines to fetch markers for; defaults to both.",
                },
            },
        },
        "required_scopes": ["read:statuses"],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.save_markers",
        "provider": "mastodon",
        "description": "Save your read position in home or notifications.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "home_last_read_id": {
                    "type": "string",
                    "description": "ID of the last status read in the home timeline.",
                },
                "notifications_last_read_id": {
                    "type": "string",
                    "description": "ID of the last notification read.",
                },
            },
        },
        "required_scopes": ["write:statuses"],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.read_link_timeline",
        "provider": "mastodon",
        "description": "Read public statuses about a trending link (Mastodon 4.3+).",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "url": {
                    "type": "string",
                    "description": "Link URL from trending_links.",
                },
                "max_id": {
                    "type": "string",
                    "description": "Cursor from next_max_id of the previous page.",
                },
                "since_id": {
                    "type": "string",
                    "description": "Return results newer than this ID.",
                },
                "min_id": {
                    "type": "string",
                    "description": "Return results immediately newer than this ID.",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 40,
                    "default": 20,
                    "description": "Maximum number of results to return, up to 40.",
                },
            },
            "required": ["url"],
        },
        "required_scopes": ["read:statuses"],
        "scope_options": [],
    },
    # ---- Filters (v2) ----------------------------------------------------------
    {
        "capability_id": "mastodon.list_filters",
        "provider": "mastodon",
        "description": "List your content filters.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["read:filters"],
        "scope_options": [
            {
                "scope": "read:filters",
                "label": "Read content filters",
                "capabilities": [
                    "mastodon.list_filters",
                    "mastodon.get_filter",
                    "mastodon.list_filter_keywords",
                    "mastodon.get_filter_keyword",
                    "mastodon.list_filter_statuses",
                    "mastodon.get_filter_status",
                ],
                "default": False,
            },
        ],
    },
    {
        "capability_id": "mastodon.get_filter",
        "provider": "mastodon",
        "description": "Get one content filter with its keywords and statuses.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "filter_id": {
                    "type": "string",
                    "description": "Filter ID from list_filters.",
                    "x-enum-from": "mastodon.list_filters",
                    "x-enum-value-path": "$.filters[*].id",
                    "x-enum-label-path": "$.filters[*].title",
                },
            },
            "required": ["filter_id"],
        },
        "required_scopes": ["read:filters"],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.create_filter",
        "provider": "mastodon",
        "description": "Create a filter that hides or warns on statuses matching keywords.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "title": {"type": "string", "description": "Name of the filter."},
                "context": {
                    "type": "array",
                    "items": {
                        "type": "string",
                        "enum": [
                            "home",
                            "notifications",
                            "public",
                            "thread",
                            "account",
                        ],
                    },
                    "description": "Where the filter applies: home, notifications, public, thread, or account.",
                },
                "filter_action": {
                    "type": "string",
                    "description": "What to do with matches: warn, hide, or blur.",
                    "enum": ["warn", "hide", "blur"],
                },
                "expires_in": {
                    "type": "integer",
                    "description": "Seconds until the filter expires; 0 removes the expiry.",
                },
                "keywords": {
                    "type": "array",
                    "description": "Keywords to match.",
                    "items": {
                        "type": "object",
                        "properties": {
                            "keyword": {
                                "type": "string",
                                "description": "Word or phrase to filter.",
                            },
                            "whole_word": {
                                "type": "boolean",
                                "description": "Match whole words only.",
                            },
                        },
                        "required": ["keyword"],
                    },
                },
            },
            "required": ["title", "context"],
        },
        "required_scopes": ["write:filters"],
        "scope_options": [
            {
                "scope": "write:filters",
                "label": "Create and manage content filters",
                "capabilities": [
                    "mastodon.create_filter",
                    "mastodon.update_filter",
                    "mastodon.delete_filter",
                    "mastodon.add_filter_keyword",
                    "mastodon.update_filter_keyword",
                    "mastodon.delete_filter_keyword",
                    "mastodon.add_filter_status",
                    "mastodon.delete_filter_status",
                ],
                "default": False,
            },
        ],
    },
    {
        "capability_id": "mastodon.update_filter",
        "provider": "mastodon",
        "description": "Update a content filter and its keywords.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "filter_id": {
                    "type": "string",
                    "description": "Filter ID from list_filters.",
                    "x-enum-from": "mastodon.list_filters",
                    "x-enum-value-path": "$.filters[*].id",
                    "x-enum-label-path": "$.filters[*].title",
                },
                "title": {"type": "string", "description": "New name of the filter."},
                "context": {
                    "type": "array",
                    "items": {
                        "type": "string",
                        "enum": [
                            "home",
                            "notifications",
                            "public",
                            "thread",
                            "account",
                        ],
                    },
                    "description": "Where the filter applies: home, notifications, public, thread, or account.",
                },
                "filter_action": {
                    "type": "string",
                    "description": "What to do with matches: warn, hide, or blur.",
                    "enum": ["warn", "hide", "blur"],
                },
                "expires_in": {
                    "type": "integer",
                    "description": "Seconds until the filter expires; 0 removes the expiry.",
                },
                "keywords": {
                    "type": "array",
                    "description": "Keywords to add, change, or remove.",
                    "items": {
                        "type": "object",
                        "properties": {
                            "id": {
                                "type": "string",
                                "description": "Existing keyword ID to change or remove.",
                            },
                            "keyword": {
                                "type": "string",
                                "description": "Word or phrase to filter.",
                            },
                            "whole_word": {
                                "type": "boolean",
                                "description": "Match whole words only.",
                            },
                            "destroy": {
                                "type": "boolean",
                                "description": "Remove the keyword with this ID.",
                            },
                        },
                    },
                },
            },
            "required": ["filter_id"],
        },
        "required_scopes": ["write:filters"],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.delete_filter",
        "provider": "mastodon",
        "description": "Delete a filter and its keywords, so matching statuses show again.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "filter_id": {
                    "type": "string",
                    "description": "Filter ID from list_filters.",
                    "x-enum-from": "mastodon.list_filters",
                    "x-enum-value-path": "$.filters[*].id",
                    "x-enum-label-path": "$.filters[*].title",
                },
            },
            "required": ["filter_id"],
        },
        "required_scopes": ["write:filters"],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.list_filter_keywords",
        "provider": "mastodon",
        "description": "List keywords in a content filter.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "filter_id": {
                    "type": "string",
                    "description": "Filter ID from list_filters.",
                    "x-enum-from": "mastodon.list_filters",
                    "x-enum-value-path": "$.filters[*].id",
                    "x-enum-label-path": "$.filters[*].title",
                },
            },
            "required": ["filter_id"],
        },
        "required_scopes": ["read:filters"],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.add_filter_keyword",
        "provider": "mastodon",
        "description": "Add a keyword to a content filter.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "filter_id": {
                    "type": "string",
                    "description": "Filter ID from list_filters.",
                    "x-enum-from": "mastodon.list_filters",
                    "x-enum-value-path": "$.filters[*].id",
                    "x-enum-label-path": "$.filters[*].title",
                },
                "keyword": {
                    "type": "string",
                    "description": "Word or phrase to filter.",
                },
                "whole_word": {
                    "type": "boolean",
                    "description": "Match whole words only.",
                },
            },
            "required": ["filter_id", "keyword"],
        },
        "required_scopes": ["write:filters"],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.get_filter_keyword",
        "provider": "mastodon",
        "description": "Get one filter keyword.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "keyword_id": {
                    "type": "string",
                    "description": "Keyword ID from list_filter_keywords or get_filter.",
                },
            },
            "required": ["keyword_id"],
        },
        "required_scopes": ["read:filters"],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.update_filter_keyword",
        "provider": "mastodon",
        "description": "Change a filter keyword.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "keyword_id": {
                    "type": "string",
                    "description": "Keyword ID from list_filter_keywords or get_filter.",
                },
                "keyword": {
                    "type": "string",
                    "description": "Word or phrase to filter.",
                },
                "whole_word": {
                    "type": "boolean",
                    "description": "Match whole words only.",
                },
            },
            "required": ["keyword_id", "keyword"],
        },
        "required_scopes": ["write:filters"],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.delete_filter_keyword",
        "provider": "mastodon",
        "description": "Remove a keyword from a content filter.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "keyword_id": {
                    "type": "string",
                    "description": "Keyword ID from list_filter_keywords or get_filter.",
                },
            },
            "required": ["keyword_id"],
        },
        "required_scopes": ["write:filters"],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.list_filter_statuses",
        "provider": "mastodon",
        "description": "List statuses added to a content filter.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "filter_id": {
                    "type": "string",
                    "description": "Filter ID from list_filters.",
                    "x-enum-from": "mastodon.list_filters",
                    "x-enum-value-path": "$.filters[*].id",
                    "x-enum-label-path": "$.filters[*].title",
                },
            },
            "required": ["filter_id"],
        },
        "required_scopes": ["read:filters"],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.add_filter_status",
        "provider": "mastodon",
        "description": "Add a status to a content filter.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "filter_id": {
                    "type": "string",
                    "description": "Filter ID from list_filters.",
                    "x-enum-from": "mastodon.list_filters",
                    "x-enum-value-path": "$.filters[*].id",
                    "x-enum-label-path": "$.filters[*].title",
                },
                "status_id": {
                    "type": "string",
                    "description": "Status ID from a timeline, search, or get_status.",
                },
            },
            "required": ["filter_id", "status_id"],
        },
        "required_scopes": ["write:filters"],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.get_filter_status",
        "provider": "mastodon",
        "description": "Get one filtered status entry.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "filter_status_id": {
                    "type": "string",
                    "description": "Filtered status ID from list_filter_statuses.",
                },
            },
            "required": ["filter_status_id"],
        },
        "required_scopes": ["read:filters"],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.delete_filter_status",
        "provider": "mastodon",
        "description": "Remove a status from a content filter.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "filter_status_id": {
                    "type": "string",
                    "description": "Filtered status ID from list_filter_statuses.",
                },
            },
            "required": ["filter_status_id"],
        },
        "required_scopes": ["write:filters"],
        "scope_options": [],
    },
    # ---- Instance information --------------------------------------------------
    {
        "capability_id": "mastodon.get_instance",
        "provider": "mastodon",
        "description": "Get the instance's configuration, limits, and contact details.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.list_instance_peers",
        "provider": "mastodon",
        "description": "List domains this instance has federated with.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.get_instance_activity",
        "provider": "mastodon",
        "description": "Get weekly activity stats for the instance.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.list_instance_rules",
        "provider": "mastodon",
        "description": "List the instance's rules.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.list_instance_domain_blocks",
        "provider": "mastodon",
        "description": "List domains the instance moderates, if published.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.get_extended_description",
        "provider": "mastodon",
        "description": "Get the instance's extended description.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.get_privacy_policy",
        "provider": "mastodon",
        "description": "Get the instance's privacy policy.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.get_terms_of_service",
        "provider": "mastodon",
        "description": "Get the instance's terms of service (Mastodon 4.4+).",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "date": {
                    "type": "string",
                    "description": "Version date as YYYY-MM-DD; omit for the current terms.",
                },
            },
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.list_translation_languages",
        "provider": "mastodon",
        "description": "List language pairs the instance can translate.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.list_instance_languages",
        "provider": "mastodon",
        "description": "List languages the instance supports.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.list_custom_emojis",
        "provider": "mastodon",
        "description": "List custom emojis available on the instance.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.list_directory",
        "provider": "mastodon",
        "description": "Browse the instance's profile directory.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "offset": {
                    "type": "integer",
                    "description": "Number of accounts to skip, for paging.",
                    "minimum": 0,
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 80,
                    "default": 40,
                    "description": "Maximum number of results to return, up to 80.",
                },
                "order": {
                    "type": "string",
                    "description": "Sort by recent activity or newest accounts.",
                    "enum": ["active", "new"],
                },
                "local": {
                    "type": "boolean",
                    "description": "Only return accounts on this instance.",
                },
            },
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.list_announcements",
        "provider": "mastodon",
        "description": "List announcements from the instance staff.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "with_dismissed": {
                    "type": "boolean",
                    "description": "Include announcements you already dismissed.",
                },
            },
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.get_oembed",
        "provider": "mastodon",
        "description": "Get oEmbed HTML to embed a status on a web page.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "url": {
                    "type": "string",
                    "description": "Public URL of the status, from the url field of a status.",
                },
                "maxwidth": {
                    "type": "integer",
                    "minimum": 1,
                    "default": 400,
                    "description": "Width of the embed iframe in pixels.",
                },
                "maxheight": {
                    "type": "integer",
                    "minimum": 1,
                    "description": "Height of the embed iframe in pixels; auto when omitted.",
                },
            },
            "required": ["url"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.dismiss_announcement",
        "provider": "mastodon",
        "description": "Mark an announcement as read.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "announcement_id": {
                    "type": "string",
                    "description": "Announcement ID from list_announcements.",
                    "x-enum-from": "mastodon.list_announcements",
                    "x-enum-value-path": "$.announcements[*].id",
                    "x-enum-label-path": "$.announcements[*].published_at",
                },
            },
            "required": ["announcement_id"],
        },
        "required_scopes": ["write:accounts"],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.add_announcement_reaction",
        "provider": "mastodon",
        "description": "React to an announcement with an emoji.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "announcement_id": {
                    "type": "string",
                    "description": "Announcement ID from list_announcements.",
                    "x-enum-from": "mastodon.list_announcements",
                    "x-enum-value-path": "$.announcements[*].id",
                    "x-enum-label-path": "$.announcements[*].published_at",
                },
                "name": {
                    "type": "string",
                    "description": "Unicode emoji or custom emoji shortcode without colons.",
                },
            },
            "required": ["announcement_id", "name"],
        },
        "required_scopes": ["write:favourites"],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.remove_announcement_reaction",
        "provider": "mastodon",
        "description": "Remove your emoji reaction from an announcement.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "announcement_id": {
                    "type": "string",
                    "description": "Announcement ID from list_announcements.",
                    "x-enum-from": "mastodon.list_announcements",
                    "x-enum-value-path": "$.announcements[*].id",
                    "x-enum-label-path": "$.announcements[*].published_at",
                },
                "name": {
                    "type": "string",
                    "description": "Emoji you reacted with, from list_announcements.",
                },
            },
            "required": ["announcement_id", "name"],
        },
        "required_scopes": ["write:favourites"],
        "scope_options": [],
    },
    # ---- Collections -----------------------------------------------------------
    {
        "capability_id": "mastodon.create_collection",
        "provider": "mastodon",
        "description": "Create a collection of featured accounts (Mastodon 4.6+).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "Collection name, up to 40 characters.",
                },
                "description": {
                    "type": "string",
                    "description": "Short collection description, up to 100 characters.",
                },
                "language": {
                    "type": "string",
                    "description": "ISO 639 language code for the collection.",
                },
                "tag_name": {
                    "type": "string",
                    "description": "Hashtag that describes the collection, without #.",
                },
                "sensitive": {
                    "type": "boolean",
                    "description": "Mark the collection as sensitive.",
                },
                "discoverable": {
                    "type": "boolean",
                    "description": "Allow the collection to appear in discovery features.",
                },
                "account_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Account IDs to include, from lookup_account or search_accounts.",
                },
            },
            "required": ["name"],
        },
        "required_scopes": ["write:collections"],
        "scope_options": [
            {
                "scope": "write:collections",
                "label": "Create and manage collections",
                "capabilities": [
                    "mastodon.create_collection",
                    "mastodon.update_collection",
                    "mastodon.delete_collection",
                    "mastodon.add_collection_account",
                    "mastodon.remove_collection_item",
                    "mastodon.revoke_collection_inclusion",
                ],
                "default": False,
            },
        ],
    },
    {
        "capability_id": "mastodon.get_collection",
        "provider": "mastodon",
        "description": "Get a collection with its accounts (Mastodon 4.6+).",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "collection_id": {
                    "type": "string",
                    "description": "Collection ID from list_account_collections or get_collection.",
                },
            },
            "required": ["collection_id"],
        },
        "required_scopes": ["read:collections"],
        "scope_options": [
            {
                "scope": "read:collections",
                "label": "Read collections",
                "capabilities": [
                    "mastodon.get_collection",
                    "mastodon.list_account_collections",
                    "mastodon.list_featured_in_collections",
                ],
                "default": False,
            },
        ],
    },
    {
        "capability_id": "mastodon.list_account_collections",
        "provider": "mastodon",
        "description": "List collections created by an account (Mastodon 4.6+).",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_id": {
                    "type": "string",
                    "description": "Account ID from lookup_account, search_accounts, or a status author.",
                },
                "offset": {
                    "type": "integer",
                    "description": "Number of collections to skip, for paging.",
                    "minimum": 0,
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 80,
                    "default": 40,
                    "description": "Maximum number of results to return, up to 80.",
                },
            },
            "required": ["account_id"],
        },
        "required_scopes": ["read:collections"],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.list_featured_in_collections",
        "provider": "mastodon",
        "description": "List collections that feature an account (Mastodon 4.6+).",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_id": {
                    "type": "string",
                    "description": "Account ID from lookup_account, search_accounts, or a status author.",
                },
                "offset": {
                    "type": "integer",
                    "description": "Number of collections to skip, for paging.",
                    "minimum": 0,
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 80,
                    "default": 40,
                    "description": "Maximum number of results to return, up to 80.",
                },
            },
            "required": ["account_id"],
        },
        "required_scopes": ["read:collections"],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.update_collection",
        "provider": "mastodon",
        "description": "Update a collection's details (Mastodon 4.6+).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "collection_id": {
                    "type": "string",
                    "description": "Collection ID from list_account_collections or get_collection.",
                },
                "name": {
                    "type": "string",
                    "description": "New collection name, up to 40 characters.",
                },
                "description": {
                    "type": "string",
                    "description": "Short collection description, up to 100 characters.",
                },
                "language": {
                    "type": "string",
                    "description": "ISO 639 language code for the collection.",
                },
                "tag_name": {
                    "type": "string",
                    "description": "Hashtag that describes the collection, without #.",
                },
                "sensitive": {
                    "type": "boolean",
                    "description": "Mark the collection as sensitive.",
                },
                "discoverable": {
                    "type": "boolean",
                    "description": "Allow the collection to appear in discovery features.",
                },
            },
            "required": ["collection_id"],
        },
        "required_scopes": ["write:collections"],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.delete_collection",
        "provider": "mastodon",
        "description": "Delete one of your collections (Mastodon 4.6+).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "collection_id": {
                    "type": "string",
                    "description": "Collection ID from list_account_collections or get_collection.",
                },
            },
            "required": ["collection_id"],
        },
        "required_scopes": ["write:collections"],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.add_collection_account",
        "provider": "mastodon",
        "description": "Add an account to one of your collections (Mastodon 4.6+).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "collection_id": {
                    "type": "string",
                    "description": "Collection ID from list_account_collections or get_collection.",
                },
                "account_id": {
                    "type": "string",
                    "description": "Account ID from lookup_account, search_accounts, or a status author.",
                },
            },
            "required": ["collection_id", "account_id"],
        },
        "required_scopes": ["write:collections"],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.remove_collection_item",
        "provider": "mastodon",
        "description": "Remove an account from one of your collections (Mastodon 4.6+).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "collection_id": {
                    "type": "string",
                    "description": "Collection ID from list_account_collections or get_collection.",
                },
                "item_id": {
                    "type": "string",
                    "description": "Collection item ID from get_collection.",
                },
            },
            "required": ["collection_id", "item_id"],
        },
        "required_scopes": ["write:collections"],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.revoke_collection_inclusion",
        "provider": "mastodon",
        "description": "Remove yourself from someone else's collection (Mastodon 4.6+).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "collection_id": {
                    "type": "string",
                    "description": "Collection ID from list_account_collections or get_collection.",
                },
                "item_id": {
                    "type": "string",
                    "description": "Collection item ID that features you, from get_collection.",
                },
            },
            "required": ["collection_id", "item_id"],
        },
        "required_scopes": ["write:collections"],
        "scope_options": [],
    },
    # ---- Annual reports ----------------------------------------------------
    {
        "capability_id": "mastodon.list_annual_reports",
        "provider": "mastodon",
        "description": "List your yearly Mastodon recap reports (Mastodon 4.3+).",
        "parameter_schema": {
            "type": "object",
            "properties": {},
        },
        "required_scopes": ["read:accounts"],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.get_annual_report",
        "provider": "mastodon",
        "description": "Get your recap report for one year (Mastodon 4.4+).",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "year": {
                    "type": "integer",
                    "description": "Report year from list_annual_reports, such as 2025.",
                    "x-enum-from": "mastodon.list_annual_reports",
                    "x-enum-value-path": "$.annual_reports[*].year",
                    "x-enum-label-path": "$.annual_reports[*].year",
                },
            },
            "required": ["year"],
        },
        "required_scopes": ["read:accounts"],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.get_annual_report_state",
        "provider": "mastodon",
        "description": "Check whether a yearly recap is available or still generating (Mastodon 4.6+).",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "year": {
                    "type": "integer",
                    "description": "Calendar year of the recap, such as 2025.",
                },
            },
            "required": ["year"],
        },
        "required_scopes": ["read:accounts"],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.mark_annual_report_read",
        "provider": "mastodon",
        "description": "Mark a yearly recap report as read (Mastodon 4.3+).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "year": {
                    "type": "integer",
                    "description": "Report year from list_annual_reports, such as 2025.",
                    "x-enum-from": "mastodon.list_annual_reports",
                    "x-enum-value-path": "$.annual_reports[*].year",
                    "x-enum-label-path": "$.annual_reports[*].year",
                },
            },
            "required": ["year"],
        },
        "required_scopes": ["write:accounts"],
        "scope_options": [],
    },
    {
        "capability_id": "mastodon.generate_annual_report",
        "provider": "mastodon",
        "description": "Start generating your recap report for a year (Mastodon 4.6+).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "year": {
                    "type": "integer",
                    "description": "Calendar year of the recap, such as 2025.",
                },
            },
            "required": ["year"],
        },
        "required_scopes": ["write:accounts"],
        "scope_options": [],
    },
]
