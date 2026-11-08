"""Bluesky connector capability declarations.

Bluesky uses AT Protocol app passwords (FlowAPIKey). There are no provider-side
OAuth scopes — every app password can call every endpoint its variant allows
(plain app passwords are read+write; "chat-enabled" app passwords additionally
unlock ``chat.bsky.convo.*``). Scope strings below (``bluesky:read``,
``bluesky:write``, ``bluesky:dm``) are synthetic groupings the permissioning
layer uses to bucket capabilities in the Connect UI.
"""

READ = "bluesky:read"
WRITE = "bluesky:write"
DM = "bluesky:dm"


def _limit(default: int = 50) -> dict:
    return {
        "type": "integer",
        "minimum": 1,
        "maximum": 100,
        "default": default,
        "description": "Maximum number of items to return per page.",
    }


FILTERABLE_PREF = {
    "type": "object",
    "description": "Who triggers it, and whether it shows in the list and as a push.",
    "properties": {
        "include": {
            "type": "string",
            "enum": ["all", "follows"],
            "description": "Notify for everyone or only accounts the user follows.",
        },
        "list": {"type": "boolean", "description": "Show in the notifications list."},
        "push": {"type": "boolean", "description": "Send a push notification."},
    },
    "required": ["include", "list", "push"],
}

SIMPLE_PREF = {
    "type": "object",
    "description": "Whether it shows in the notifications list and as a push.",
    "properties": {
        "list": {"type": "boolean", "description": "Show in the notifications list."},
        "push": {"type": "boolean", "description": "Send a push notification."},
    },
    "required": ["list", "push"],
}

CONVO_ID = {
    "type": "string",
    "description": "Conversation id, from list_convos.",
    "x-enum-from": "bluesky.list_convos",
}

CURSOR = {
    "type": "string",
    "description": "Pagination cursor from the previous response's cursor field.",
}


DRAFT_ID = {
    "type": "string",
    "description": "Draft id, from list_drafts or create_draft.",
    "x-enum-from": "bluesky.list_drafts",
}

DRAFT_SCHEMA = {
    "type": "object",
    "properties": {
        "posts": {
            "type": "array",
            "maxItems": 100,
            "description": "Posts in the draft. More than one makes a thread.",
            "items": {
                "type": "object",
                "properties": {
                    "text": {
                        "type": "string",
                        "maxLength": 1000,
                        "description": "Post text. May be longer than a post and trimmed later.",
                    },
                    "link_url": {
                        "type": "string",
                        "description": "https URL to attach as a link card.",
                    },
                    "quote_uri": {
                        "type": "string",
                        "description": "AT URI of a post to quote, from a feed or search.",
                    },
                    "quote_cid": {
                        "type": "string",
                        "description": "CID of the quoted post. Needed with quote_uri.",
                    },
                },
                "required": ["text"],
            },
        },
        "langs": {
            "type": "array",
            "items": {"type": "string"},
            "maxItems": 3,
            "description": "Language codes of the text, such as en.",
        },
        "deviceName": {
            "type": "string",
            "maxLength": 100,
            "description": "Label for where the draft was saved, shown in the drafts list.",
        },
        "reply_rules": {
            "type": "array",
            "items": {"type": "string", "enum": ["mention", "follower", "following"]},
            "description": "Who may reply once published. Empty array means nobody.",
        },
        "reply_lists": {
            "type": "array",
            "items": {"type": "string"},
            "description": "AT URIs of lists whose members may reply, from list_lists.",
        },
        "disable_quotes": {
            "type": "boolean",
            "default": False,
            "description": "Block quoting once the draft is published.",
        },
    },
    "required": ["posts"],
}

OWN_LIST_URI = {
    "type": "string",
    "description": "AT URI of a list the user owns, from create_list or list_lists.",
}

STARTER_PACK_URI = {
    "type": "string",
    "description": "AT URI of a starter pack the user owns, from list_actor_starter_packs.",
}

STARTER_PACK_FEEDS = {
    "type": "array",
    "items": {"type": "string"},
    "maxItems": 3,
    "description": "AT URIs of up to 3 feeds to include, from get_actor_feeds.",
}

CHAT_PREF = {
    "type": "object",
    "properties": {
        "include": {
            "type": "string",
            "enum": ["all", "follows"],
            "description": "Notify for everyone or only accounts the user follows.",
        },
        "push": {"type": "boolean", "description": "Send a push notification."},
    },
    "required": ["include", "push"],
}

GROUP_NAME = {
    "type": "string",
    "maxLength": 50,
    "description": "Group chat name.",
}

GROUP_MEMBERS = {
    "type": "array",
    "items": {"type": "string"},
    "maxItems": 50,
}

JOIN_RULE = {
    "type": "string",
    "enum": ["anyone", "followedByOwner"],
    "description": "Who may use the link: anyone, or only accounts the owner follows.",
}

JOIN_REQUESTER = {
    "type": "string",
    "description": "DID of the requester, from list_join_requests.",
}

BLOB_LIMIT = {
    "type": "integer",
    "minimum": 1,
    "maximum": 1000,
    "default": 500,
    "description": "Maximum number of items to return per page.",
}

REPO_DID = {
    "type": "string",
    "description": "DID of the repo, from get_profile. Defaults to the signed-in user.",
}


CAPABILITIES = [
    # ---- Reads ---------------------------------------------------------------
    {
        "capability_id": "bluesky.get_profile",
        "provider": "bluesky",
        "description": "Fetch a profile by handle or DID (defaults to self)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "actor": {
                    "type": "string",
                    "description": "Handle or DID; defaults to the signed-in user",
                },
            },
        },
        "required_scopes": [READ],
        "scope_options": [
            {
                "scope": READ,
                "label": "Read posts, profiles, timelines, notifications",
                "capabilities": [
                    "bluesky.get_profile",
                    "bluesky.get_profiles",
                    "bluesky.get_likes",
                    "bluesky.get_reposted_by",
                    "bluesky.get_actor_likes",
                    "bluesky.get_feed",
                    "bluesky.list_lists",
                    "bluesky.get_list",
                    "bluesky.resolve_handle",
                    "bluesky.read_timeline",
                    "bluesky.read_author_feed",
                    "bluesky.get_thread",
                    "bluesky.search_posts",
                    "bluesky.search_actors",
                    "bluesky.list_follows",
                    "bluesky.list_followers",
                    "bluesky.read_notifications",
                    "bluesky.search_actors_typeahead",
                    "bluesky.get_suggested_actors",
                    "bluesky.get_preferences",
                    "bluesky.get_posts",
                    "bluesky.get_quotes",
                    "bluesky.get_list_feed",
                    "bluesky.get_actor_feeds",
                    "bluesky.get_feed_generator",
                    "bluesky.get_feed_generators",
                    "bluesky.get_suggested_feeds",
                    "bluesky.list_bookmarks",
                    "bluesky.list_blocks",
                    "bluesky.list_mutes",
                    "bluesky.list_known_followers",
                    "bluesky.get_relationships",
                    "bluesky.get_suggested_follows",
                    "bluesky.list_muted_lists",
                    "bluesky.list_blocked_lists",
                    "bluesky.list_lists_with_membership",
                    "bluesky.get_starter_pack",
                    "bluesky.get_starter_packs",
                    "bluesky.list_actor_starter_packs",
                    "bluesky.search_starter_packs",
                    "bluesky.get_unread_notification_count",
                    "bluesky.get_notification_preferences",
                    "bluesky.list_activity_subscriptions",
                    "bluesky.get_labeler_services",
                    "bluesky.query_labels",
                    "bluesky.get_record",
                    "bluesky.list_records",
                    "bluesky.describe_repo",
                    "bluesky.get_session",
                    "bluesky.describe_server",
                    "bluesky.resolve_did",
                    "bluesky.resolve_identity",
                    "bluesky.search_posts_v2",
                    "bluesky.list_drafts",
                    "bluesky.list_starter_packs_with_membership",
                    "bluesky.search_starter_packs_v2",
                    "bluesky.list_missing_blobs",
                    "bluesky.list_blobs",
                    "bluesky.get_latest_commit",
                    "bluesky.get_repo_status",
                    "bluesky.check_account_status",
                ],
                "default": True,
            },
        ],
    },
    {
        "capability_id": "bluesky.read_timeline",
        "provider": "bluesky",
        "description": "Read the home (following) timeline",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "algorithm": {"type": "string", "default": "reverse-chronological"},
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 50,
                },
                "cursor": {"type": "string"},
            },
        },
        "required_scopes": [READ],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.read_author_feed",
        "provider": "bluesky",
        "description": "Read posts authored by a specific account",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "actor": {"type": "string"},
                "filter": {
                    "type": "string",
                    "enum": [
                        "posts_with_replies",
                        "posts_no_replies",
                        "posts_with_media",
                        "posts_and_author_threads",
                    ],
                    "default": "posts_no_replies",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 50,
                },
                "cursor": {"type": "string"},
            },
            "required": ["actor"],
        },
        "required_scopes": [READ],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.get_thread",
        "provider": "bluesky",
        "description": "Fetch a post plus its full reply tree",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "uri": {
                    "type": "string",
                    "description": "AT URI like at://did:plc:.../app.bsky.feed.post/<rkey>",
                },
                "depth": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": 1000,
                    "default": 6,
                },
                "parentHeight": {"type": "integer", "default": 80},
            },
            "required": ["uri"],
        },
        "required_scopes": [READ],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.search_posts",
        "provider": "bluesky",
        "description": "Full-text post search",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "q": {"type": "string"},
                "sort": {
                    "type": "string",
                    "enum": ["top", "latest"],
                    "default": "latest",
                },
                "since": {"type": "string", "format": "date-time"},
                "until": {"type": "string", "format": "date-time"},
                "lang": {"type": "string"},
                "author": {"type": "string"},
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 25,
                },
                "cursor": {"type": "string"},
            },
            "required": ["q"],
        },
        "required_scopes": [READ],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.search_actors",
        "provider": "bluesky",
        "description": "Search for users by handle or display name",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "q": {"type": "string"},
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 25,
                },
                "cursor": {"type": "string"},
            },
            "required": ["q"],
        },
        "required_scopes": [READ],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.list_follows",
        "provider": "bluesky",
        "description": "List who an account follows",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "actor": {"type": "string"},
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 50,
                },
                "cursor": {"type": "string"},
            },
            "required": ["actor"],
        },
        "required_scopes": [READ],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.list_followers",
        "provider": "bluesky",
        "description": "List who follows an account",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "actor": {"type": "string"},
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 50,
                },
                "cursor": {"type": "string"},
            },
            "required": ["actor"],
        },
        "required_scopes": [READ],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.read_notifications",
        "provider": "bluesky",
        "description": "Fetch notifications (mentions, replies, likes, follows, reposts)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 50,
                },
                "cursor": {"type": "string"},
                "seenAt": {"type": "string", "format": "date-time"},
            },
        },
        "required_scopes": [READ],
        "scope_options": [],
    },
    # ---- Writes --------------------------------------------------------------
    {
        "capability_id": "bluesky.create_post",
        "provider": "bluesky",
        "description": "Compose a new post (with optional reply parent, embed, or facets)",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "text": {"type": "string", "maxLength": 300},
                "reply_to_uri": {
                    "type": "string",
                    "description": "AT URI of parent post; adapter resolves parent + root",
                },
                "embed_uris": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Optional image blob URIs",
                },
                "embed_external": {
                    "type": "object",
                    "properties": {
                        "uri": {"type": "string", "format": "uri"},
                        "title": {"type": "string"},
                        "description": {"type": "string"},
                    },
                },
                "langs": {
                    "type": "array",
                    "items": {"type": "string"},
                    "default": ["en"],
                },
                "facets": {
                    "type": "array",
                    "description": "Pre-computed rich-text facets; if omitted, adapter parses links/tags from text",
                },
            },
            "required": ["text"],
        },
        "required_scopes": [WRITE],
        "scope_options": [
            {
                "scope": WRITE,
                "label": "Post, reply, like, repost, follow",
                "capabilities": [
                    "bluesky.create_post",
                    "bluesky.delete_post",
                    "bluesky.like",
                    "bluesky.unlike",
                    "bluesky.repost",
                    "bluesky.follow",
                    "bluesky.unfollow",
                    "bluesky.upload_blob",
                    "bluesky.mark_notifications_seen",
                    "bluesky.mute_actor",
                    "bluesky.unmute_actor",
                    "bluesky.block",
                    "bluesky.unblock",
                    "bluesky.put_preferences",
                    "bluesky.update_profile",
                    "bluesky.unrepost",
                    "bluesky.create_bookmark",
                    "bluesky.delete_bookmark",
                    "bluesky.mute_list",
                    "bluesky.unmute_list",
                    "bluesky.mute_thread",
                    "bluesky.unmute_thread",
                    "bluesky.block_list",
                    "bluesky.unblock_list",
                    "bluesky.create_list",
                    "bluesky.update_list",
                    "bluesky.delete_list",
                    "bluesky.add_list_member",
                    "bluesky.remove_list_member",
                    "bluesky.put_notification_preferences",
                    "bluesky.put_activity_subscription",
                    "bluesky.create_report",
                    "bluesky.set_threadgate",
                    "bluesky.delete_threadgate",
                    "bluesky.set_postgate",
                    "bluesky.delete_postgate",
                    "bluesky.set_status",
                    "bluesky.clear_status",
                    "bluesky.set_content_visibility",
                    "bluesky.create_profile_link",
                    "bluesky.delete_profile_link",
                    "bluesky.send_interactions",
                    "bluesky.create_draft",
                    "bluesky.update_draft",
                    "bluesky.delete_draft",
                    "bluesky.create_starter_pack",
                    "bluesky.update_starter_pack",
                    "bluesky.delete_starter_pack",
                    "bluesky.opt_out_of_list",
                    "bluesky.undo_list_opt_out",
                    "bluesky.set_activity_subscription_policy",
                    "bluesky.refresh_identity",
                ],
                "default": True,
            },
        ],
    },
    {
        "capability_id": "bluesky.delete_post",
        "provider": "bluesky",
        "description": "Delete a post the user owns",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "uri": {"type": "string"},
            },
            "required": ["uri"],
        },
        "required_scopes": [WRITE],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.like",
        "provider": "bluesky",
        "description": "Like a post",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "uri": {"type": "string"},
                "cid": {
                    "type": "string",
                    "description": "Content hash of the target post",
                },
            },
            "required": ["uri", "cid"],
        },
        "required_scopes": [WRITE],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.unlike",
        "provider": "bluesky",
        "description": "Remove a previously created like",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "like_uri": {
                    "type": "string",
                    "description": "The like record's URI, not the post's",
                },
            },
            "required": ["like_uri"],
        },
        "required_scopes": [WRITE],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.repost",
        "provider": "bluesky",
        "description": "Repost (boost) a post",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "uri": {"type": "string"},
                "cid": {"type": "string"},
            },
            "required": ["uri", "cid"],
        },
        "required_scopes": [WRITE],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.follow",
        "provider": "bluesky",
        "description": "Follow another account",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "actor": {
                    "type": "string",
                    "description": "Target handle or DID",
                },
            },
            "required": ["actor"],
        },
        "required_scopes": [WRITE],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.unfollow",
        "provider": "bluesky",
        "description": "Stop following an account",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "follow_uri": {"type": "string"},
            },
            "required": ["follow_uri"],
        },
        "required_scopes": [WRITE],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.upload_blob",
        "provider": "bluesky",
        "description": "Upload an image (or other blob) for use in create_post",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "content_base64": {"type": "string"},
                "mime_type": {"type": "string"},
            },
            "required": ["content_base64", "mime_type"],
        },
        "required_scopes": [WRITE],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.mark_notifications_seen",
        "provider": "bluesky",
        "description": "Mark notifications as seen up to a timestamp",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "seenAt": {"type": "string", "format": "date-time"},
            },
            "required": ["seenAt"],
        },
        "required_scopes": [WRITE],
        "scope_options": [],
    },
    # ---- DMs (chat-enabled app password required) ----------------------------
    {
        "capability_id": "bluesky.list_convos",
        "provider": "bluesky",
        "description": "List DM conversations (requires chat-enabled app password)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 50,
                },
                "cursor": {"type": "string"},
                "readState": {
                    "type": "string",
                    "enum": ["unread"],
                    "description": "Set to unread to only list conversations with unread messages.",
                },
                "status": {
                    "type": "string",
                    "enum": ["accepted", "request"],
                    "description": "Only list accepted conversations or only pending requests.",
                },
                "kind": {
                    "type": "string",
                    "enum": ["direct", "group"],
                    "description": "Only list one-to-one conversations or only group chats.",
                },
                "lockStatus": {
                    "type": "string",
                    "enum": ["unlocked", "locked", "locked-permanently"],
                    "description": "Only list group chats with this lock state.",
                },
            },
        },
        "required_scopes": [DM],
        "scope_options": [
            {
                "scope": DM,
                "label": "Read and send direct messages (needs chat-enabled app password)",
                "capabilities": [
                    "bluesky.list_convos",
                    "bluesky.read_messages",
                    "bluesky.send_message",
                    "bluesky.get_convo",
                    "bluesky.get_convo_for_members",
                    "bluesky.get_convo_availability",
                    "bluesky.list_convo_requests",
                    "bluesky.get_chat_unread_counts",
                    "bluesky.get_chat_log",
                    "bluesky.send_message_batch",
                    "bluesky.delete_message_for_self",
                    "bluesky.add_reaction",
                    "bluesky.remove_reaction",
                    "bluesky.mark_convo_read",
                    "bluesky.mark_all_convos_read",
                    "bluesky.accept_convo",
                    "bluesky.mute_convo",
                    "bluesky.unmute_convo",
                    "bluesky.leave_convo",
                    "bluesky.list_convo_members",
                    "bluesky.lock_convo",
                    "bluesky.unlock_convo",
                    "bluesky.get_chat_status",
                    "bluesky.set_chat_declaration",
                    "bluesky.get_chat_notification_preferences",
                    "bluesky.put_chat_notification_preferences",
                    "bluesky.create_group_chat",
                    "bluesky.edit_group_chat",
                    "bluesky.add_group_members",
                    "bluesky.remove_group_members",
                    "bluesky.create_group_join_link",
                    "bluesky.edit_group_join_link",
                    "bluesky.enable_group_join_link",
                    "bluesky.disable_group_join_link",
                    "bluesky.get_join_link_previews",
                    "bluesky.list_join_requests",
                    "bluesky.approve_join_request",
                    "bluesky.reject_join_request",
                    "bluesky.request_join_group",
                    "bluesky.withdraw_join_request",
                    "bluesky.mark_join_requests_read",
                    "bluesky.list_mutual_groups",
                ],
                "default": False,
            },
        ],
    },
    {
        "capability_id": "bluesky.read_messages",
        "provider": "bluesky",
        "description": "Read messages in a DM conversation",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "convoId": {"type": "string"},
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 50,
                },
                "cursor": {"type": "string"},
            },
            "required": ["convoId"],
        },
        "required_scopes": [DM],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.send_message",
        "provider": "bluesky",
        "description": "Send a DM",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "convoId": {"type": "string"},
                "text": {"type": "string", "maxLength": 1000},
            },
            "required": ["convoId", "text"],
        },
        "required_scopes": [DM],
        "scope_options": [],
    },
    # ---- Additional reads ---------------------------------------------------
    {
        "capability_id": "bluesky.get_profiles",
        "provider": "bluesky",
        "description": "Bulk-fetch multiple profiles by handle or DID.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "actors": {
                    "type": "array",
                    "items": {"type": "string"},
                    "maxItems": 25,
                },
            },
            "required": ["actors"],
        },
        "required_scopes": [READ],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.get_likes",
        "provider": "bluesky",
        "description": "List accounts that liked a post.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "uri": {"type": "string"},
                "cid": {"type": "string"},
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 50,
                },
                "cursor": {"type": "string"},
            },
            "required": ["uri"],
        },
        "required_scopes": [READ],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.get_reposted_by",
        "provider": "bluesky",
        "description": "List accounts that reposted a post.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "uri": {"type": "string"},
                "cid": {"type": "string"},
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 50,
                },
                "cursor": {"type": "string"},
            },
            "required": ["uri"],
        },
        "required_scopes": [READ],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.get_actor_likes",
        "provider": "bluesky",
        "description": "Posts an actor has liked.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "actor": {"type": "string"},
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 50,
                },
                "cursor": {"type": "string"},
            },
            "required": ["actor"],
        },
        "required_scopes": [READ],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.get_feed",
        "provider": "bluesky",
        "description": "Pull posts from a custom feed generator (e.g. Discover).",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "feed": {
                    "type": "string",
                    "description": "AT URI of the feed generator.",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 50,
                },
                "cursor": {"type": "string"},
            },
            "required": ["feed"],
        },
        "required_scopes": [READ],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.list_lists",
        "provider": "bluesky",
        "description": "Lists curated by an actor (mod lists, user lists).",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "actor": {"type": "string"},
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 50,
                },
                "cursor": {"type": "string"},
            },
            "required": ["actor"],
        },
        "required_scopes": [READ],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.get_list",
        "provider": "bluesky",
        "description": "Get a list's metadata and members.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "list": {
                    "type": "string",
                    "description": "AT URI of the list.",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 50,
                },
                "cursor": {"type": "string"},
            },
            "required": ["list"],
        },
        "required_scopes": [READ],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.resolve_handle",
        "provider": "bluesky",
        "description": "Resolve a Bluesky handle to its DID.",
        "parameter_schema": {
            "type": "object",
            "properties": {"handle": {"type": "string"}},
            "required": ["handle"],
        },
        "required_scopes": [READ],
        "scope_options": [],
    },
    # ---- Mute / block (destructive) ----------------------------------------
    {
        "capability_id": "bluesky.mute_actor",
        "provider": "bluesky",
        "description": "Mute an actor (hides their content from feeds).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "actor": {"type": "string"},
            },
            "required": ["actor"],
        },
        "required_scopes": [WRITE],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.unmute_actor",
        "provider": "bluesky",
        "description": "Unmute an actor.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"actor": {"type": "string"}},
            "required": ["actor"],
        },
        "required_scopes": [WRITE],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.block",
        "provider": "bluesky",
        "description": "Block an actor (mutual hide and interaction wall).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "actor": {"type": "string"},
            },
            "required": ["actor"],
        },
        "required_scopes": [WRITE],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.unblock",
        "provider": "bluesky",
        "description": "Remove a block record.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"block_uri": {"type": "string"}},
            "required": ["block_uri"],
        },
        "required_scopes": [WRITE],
        "scope_options": [],
    },
    # ---- Actors, preferences, profile ---------------------------------------
    {
        "capability_id": "bluesky.search_actors_typeahead",
        "provider": "bluesky",
        "description": "Autocomplete accounts by handle or display name prefix.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "q": {
                    "type": "string",
                    "description": "Search prefix typed by the user, like a partial handle.",
                },
                "limit": _limit(10),
            },
            "required": ["q"],
        },
        "required_scopes": [READ],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.get_suggested_actors",
        "provider": "bluesky",
        "description": "Accounts Bluesky suggests the signed-in user follow.",
        "parameter_schema": {
            "type": "object",
            "properties": {"limit": _limit(), "cursor": CURSOR},
        },
        "required_scopes": [READ],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.get_preferences",
        "provider": "bluesky",
        "description": "Read the signed-in user's app preferences (saved feeds, content filters).",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [READ],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.put_preferences",
        "provider": "bluesky",
        "description": "Replace the user's app preferences. Read them with get_preferences first.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "preferences": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "Full preferences array from get_preferences, edited; each item has $type.",
                },
            },
            "required": ["preferences"],
        },
        "required_scopes": [WRITE],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.update_profile",
        "provider": "bluesky",
        "description": "Update the signed-in user's profile. Unset fields keep their value.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "displayName": {
                    "type": "string",
                    "maxLength": 640,
                    "description": "New display name; empty string clears it.",
                },
                "description": {
                    "type": "string",
                    "maxLength": 2560,
                    "description": "New bio text; empty string clears it.",
                },
                "pronouns": {
                    "type": "string",
                    "maxLength": 200,
                    "description": "Pronouns shown on the profile; empty string clears them.",
                },
                "website": {
                    "type": "string",
                    "format": "uri",
                    "description": "Website URL shown on the profile; empty string clears it.",
                },
                "avatar": {
                    "type": "object",
                    "description": "Blob object returned by upload_blob for the new avatar image.",
                },
                "banner": {
                    "type": "object",
                    "description": "Blob object returned by upload_blob for the new banner image.",
                },
                "pinnedPost": {
                    "type": "object",
                    "properties": {
                        "uri": {"type": "string", "description": "AT URI of the post."},
                        "cid": {"type": "string", "description": "CID of the post."},
                    },
                    "required": ["uri", "cid"],
                    "description": "Post to pin, with uri and cid from a feed or thread result.",
                },
            },
        },
        "required_scopes": [WRITE],
        "scope_options": [],
    },
    # ---- Feeds ---------------------------------------------------------------
    {
        "capability_id": "bluesky.get_posts",
        "provider": "bluesky",
        "description": "Fetch up to 25 posts by AT URI.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "uris": {
                    "type": "array",
                    "items": {"type": "string"},
                    "maxItems": 25,
                    "description": "Post AT URIs from feed, search, or thread results.",
                },
            },
            "required": ["uris"],
        },
        "required_scopes": [READ],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.get_quotes",
        "provider": "bluesky",
        "description": "List posts that quote a given post.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "uri": {
                    "type": "string",
                    "description": "AT URI of the quoted post, from a feed or thread result.",
                },
                "cid": {
                    "type": "string",
                    "description": "Optional CID to only match quotes of that exact version.",
                },
                "sort": {
                    "type": "string",
                    "enum": ["latest", "top"],
                    "description": "Newest first (latest, the default) or most liked first (top).",
                },
                "limit": _limit(),
                "cursor": CURSOR,
            },
            "required": ["uri"],
        },
        "required_scopes": [READ],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.get_list_feed",
        "provider": "bluesky",
        "description": "Recent posts from members of a curated list.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "list": {
                    "type": "string",
                    "description": "AT URI of the list, from list_lists.",
                },
                "limit": _limit(),
                "cursor": CURSOR,
            },
            "required": ["list"],
        },
        "required_scopes": [READ],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.get_actor_feeds",
        "provider": "bluesky",
        "description": "Custom feeds published by an account.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "actor": {
                    "type": "string",
                    "description": "Handle or DID of the feed creator.",
                },
                "limit": _limit(),
                "cursor": CURSOR,
            },
            "required": ["actor"],
        },
        "required_scopes": [READ],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.get_feed_generator",
        "provider": "bluesky",
        "description": "Get a custom feed's details and whether it is online.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "feed": {
                    "type": "string",
                    "description": "AT URI of the feed generator, from get_actor_feeds or preferences.",
                },
            },
            "required": ["feed"],
        },
        "required_scopes": [READ],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.get_feed_generators",
        "provider": "bluesky",
        "description": "Get details for several custom feeds at once.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "feeds": {
                    "type": "array",
                    "items": {"type": "string"},
                    "maxItems": 25,
                    "description": "Feed generator AT URIs, from get_actor_feeds or preferences.",
                },
            },
            "required": ["feeds"],
        },
        "required_scopes": [READ],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.get_suggested_feeds",
        "provider": "bluesky",
        "description": "Custom feeds Bluesky suggests for the signed-in user.",
        "parameter_schema": {
            "type": "object",
            "properties": {"limit": _limit(), "cursor": CURSOR},
        },
        "required_scopes": [READ],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.unrepost",
        "provider": "bluesky",
        "description": "Undo a repost by deleting the repost record.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "repost_uri": {
                    "type": "string",
                    "description": "AT URI of the repost record returned by repost, not the post.",
                },
            },
            "required": ["repost_uri"],
        },
        "required_scopes": [WRITE],
        "scope_options": [],
    },
    # ---- Bookmarks -----------------------------------------------------------
    {
        "capability_id": "bluesky.list_bookmarks",
        "provider": "bluesky",
        "description": "List posts the signed-in user has bookmarked.",
        "parameter_schema": {
            "type": "object",
            "properties": {"limit": _limit(), "cursor": CURSOR},
        },
        "required_scopes": [READ],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.create_bookmark",
        "provider": "bluesky",
        "description": "Bookmark a post (private to the signed-in user).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "uri": {
                    "type": "string",
                    "description": "AT URI of the post, from a feed or thread result.",
                },
                "cid": {
                    "type": "string",
                    "description": "CID of the post, from the same result as the uri.",
                },
            },
            "required": ["uri", "cid"],
        },
        "required_scopes": [WRITE],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.delete_bookmark",
        "provider": "bluesky",
        "description": "Remove a post from the signed-in user's bookmarks.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "uri": {
                    "type": "string",
                    "description": "AT URI of the bookmarked post, from list_bookmarks.",
                },
            },
            "required": ["uri"],
        },
        "required_scopes": [WRITE],
        "scope_options": [],
    },
    # ---- Graph: blocks, mutes, relationships, starter packs, lists --------------
    {
        "capability_id": "bluesky.list_blocks",
        "provider": "bluesky",
        "description": "List accounts the signed-in user has blocked.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "limit": _limit(),
                "cursor": CURSOR,
            },
        },
        "required_scopes": [READ],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.list_mutes",
        "provider": "bluesky",
        "description": "List accounts the signed-in user has muted.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "limit": _limit(),
                "cursor": CURSOR,
            },
        },
        "required_scopes": [READ],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.list_known_followers",
        "provider": "bluesky",
        "description": "Followers of an account that the signed-in user also follows.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "actor": {
                    "type": "string",
                    "description": "Handle or DID of the account to inspect.",
                },
                "limit": _limit(),
                "cursor": CURSOR,
            },
            "required": ["actor"],
        },
        "required_scopes": [READ],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.get_relationships",
        "provider": "bluesky",
        "description": "Follow and block relationships between one account and others.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "actor": {
                    "type": "string",
                    "description": "Handle or DID the relationships are seen from.",
                },
                "others": {
                    "type": "array",
                    "items": {"type": "string"},
                    "maxItems": 30,
                    "description": "Handles or DIDs to compare against, up to 30.",
                },
            },
            "required": ["actor"],
        },
        "required_scopes": [READ],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.get_suggested_follows",
        "provider": "bluesky",
        "description": "Accounts suggested to follow based on a given account.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "actor": {
                    "type": "string",
                    "description": "Handle or DID to base suggestions on.",
                },
            },
            "required": ["actor"],
        },
        "required_scopes": [READ],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.list_muted_lists",
        "provider": "bluesky",
        "description": "Moderation lists the signed-in user has muted.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "limit": _limit(),
                "cursor": CURSOR,
            },
        },
        "required_scopes": [READ],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.list_blocked_lists",
        "provider": "bluesky",
        "description": "Moderation lists the signed-in user has blocked.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "limit": _limit(),
                "cursor": CURSOR,
            },
        },
        "required_scopes": [READ],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.list_lists_with_membership",
        "provider": "bluesky",
        "description": "The signed-in user's lists, flagged with whether an account is a member.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "actor": {
                    "type": "string",
                    "description": "Handle or DID to check membership for.",
                },
                "limit": _limit(),
                "cursor": CURSOR,
                "purposes": {
                    "type": "array",
                    "items": {"type": "string", "enum": ["curatelist", "modlist"]},
                    "description": "Only include lists with these purposes.",
                },
            },
            "required": ["actor"],
        },
        "required_scopes": [READ],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.get_starter_pack",
        "provider": "bluesky",
        "description": "Get a starter pack's details.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "starterPack": {
                    "type": "string",
                    "description": "AT URI of the starter pack, from list_actor_starter_packs or search.",
                },
            },
            "required": ["starterPack"],
        },
        "required_scopes": [READ],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.get_starter_packs",
        "provider": "bluesky",
        "description": "Get details for up to 25 starter packs.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "uris": {
                    "type": "array",
                    "items": {"type": "string"},
                    "maxItems": 25,
                    "description": "Starter pack AT URIs, from list_actor_starter_packs or search.",
                },
            },
            "required": ["uris"],
        },
        "required_scopes": [READ],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.list_actor_starter_packs",
        "provider": "bluesky",
        "description": "Starter packs created by an account.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "actor": {
                    "type": "string",
                    "description": "Handle or DID of the starter pack creator.",
                },
                "limit": _limit(),
                "cursor": CURSOR,
            },
            "required": ["actor"],
        },
        "required_scopes": [READ],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.search_starter_packs",
        "provider": "bluesky",
        "description": "Find starter packs whose name or description matches a query.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "q": {"type": "string", "description": "Search text."},
                "limit": _limit(25),
                "cursor": CURSOR,
            },
            "required": ["q"],
        },
        "required_scopes": [READ],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.mute_list",
        "provider": "bluesky",
        "description": "Mute every account on a moderation list.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "list": {
                    "type": "string",
                    "description": "AT URI of the moderation list, from list_lists.",
                },
            },
            "required": ["list"],
        },
        "required_scopes": [WRITE],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.unmute_list",
        "provider": "bluesky",
        "description": "Stop muting accounts on a moderation list.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "list": {
                    "type": "string",
                    "description": "AT URI of the muted list, from list_muted_lists.",
                },
            },
            "required": ["list"],
        },
        "required_scopes": [WRITE],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.mute_thread",
        "provider": "bluesky",
        "description": "Mute notifications from a thread.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "root": {
                    "type": "string",
                    "description": "AT URI of the thread's root post, from get_thread.",
                },
            },
            "required": ["root"],
        },
        "required_scopes": [WRITE],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.unmute_thread",
        "provider": "bluesky",
        "description": "Unmute notifications from a thread.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "root": {
                    "type": "string",
                    "description": "AT URI of the muted thread's root post.",
                },
            },
            "required": ["root"],
        },
        "required_scopes": [WRITE],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.block_list",
        "provider": "bluesky",
        "description": "Block every account on a moderation list.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "list": {
                    "type": "string",
                    "description": "AT URI of the moderation list, from list_lists.",
                },
            },
            "required": ["list"],
        },
        "required_scopes": [WRITE],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.unblock_list",
        "provider": "bluesky",
        "description": "Remove a list block.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "listblock_uri": {
                    "type": "string",
                    "description": "AT URI of the list block record returned by block_list.",
                },
            },
            "required": ["listblock_uri"],
        },
        "required_scopes": [WRITE],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.create_list",
        "provider": "bluesky",
        "description": "Create a curated or moderation list owned by the signed-in user.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "maxLength": 64,
                    "description": "List name shown to users.",
                },
                "purpose": {
                    "type": "string",
                    "enum": ["curatelist", "modlist", "referencelist"],
                    "default": "curatelist",
                    "description": "curatelist for feeds, modlist for muting or blocking, referencelist for references.",
                },
                "description": {
                    "type": "string",
                    "maxLength": 3000,
                    "description": "Optional list description.",
                },
            },
            "required": ["name"],
        },
        "required_scopes": [WRITE],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.update_list",
        "provider": "bluesky",
        "description": "Rename a list or change its description.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "list": {
                    "type": "string",
                    "description": "AT URI of a list owned by the signed-in user, from list_lists.",
                },
                "name": {
                    "type": "string",
                    "maxLength": 64,
                    "description": "New list name.",
                },
                "description": {
                    "type": "string",
                    "maxLength": 3000,
                    "description": "New description; empty string clears it.",
                },
            },
            "required": ["list"],
        },
        "required_scopes": [WRITE],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.delete_list",
        "provider": "bluesky",
        "description": "Delete a list owned by the signed-in user.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "list": {
                    "type": "string",
                    "description": "AT URI of a list owned by the signed-in user, from list_lists.",
                },
            },
            "required": ["list"],
        },
        "required_scopes": [WRITE],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.add_list_member",
        "provider": "bluesky",
        "description": "Add an account to a list owned by the signed-in user.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "list": {
                    "type": "string",
                    "description": "AT URI of a list owned by the signed-in user, from list_lists.",
                },
                "actor": {
                    "type": "string",
                    "description": "Handle or DID of the account to add.",
                },
            },
            "required": ["list", "actor"],
        },
        "required_scopes": [WRITE],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.remove_list_member",
        "provider": "bluesky",
        "description": "Remove an account from a list.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "listitem_uri": {
                    "type": "string",
                    "description": "AT URI of the list item, from add_list_member or get_list items.",
                },
            },
            "required": ["listitem_uri"],
        },
        "required_scopes": [WRITE],
        "scope_options": [],
    },
    # ---- Notifications, labels, moderation, repo, identity ----------------------
    {
        "capability_id": "bluesky.get_unread_notification_count",
        "provider": "bluesky",
        "description": "Count unread notifications for the signed-in user.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "priority": {
                    "type": "boolean",
                    "description": "Only count priority notifications (from followed accounts).",
                },
                "seenAt": {
                    "type": "string",
                    "format": "date-time",
                    "description": "Count notifications newer than this time instead of the last seen time.",
                },
            },
        },
        "required_scopes": [READ],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.get_notification_preferences",
        "provider": "bluesky",
        "description": "Read which notification types are shown and pushed.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [READ],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.put_notification_preferences",
        "provider": "bluesky",
        "description": "Change notification settings. Only the types passed are updated.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "follow": FILTERABLE_PREF,
                "like": FILTERABLE_PREF,
                "likeViaRepost": FILTERABLE_PREF,
                "mention": FILTERABLE_PREF,
                "quote": FILTERABLE_PREF,
                "reply": FILTERABLE_PREF,
                "repost": FILTERABLE_PREF,
                "repostViaRepost": FILTERABLE_PREF,
                "starterpackJoined": SIMPLE_PREF,
                "subscribedPost": SIMPLE_PREF,
                "unverified": SIMPLE_PREF,
                "verified": SIMPLE_PREF,
            },
        },
        "required_scopes": [WRITE],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.list_activity_subscriptions",
        "provider": "bluesky",
        "description": "Accounts whose new posts or replies the user gets notified about.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "limit": _limit(),
                "cursor": CURSOR,
            },
        },
        "required_scopes": [READ],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.put_activity_subscription",
        "provider": "bluesky",
        "description": "Subscribe to, or unsubscribe from, an account's new posts and replies.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "actor": {
                    "type": "string",
                    "description": "Handle or DID of the account to subscribe to.",
                },
                "post": {
                    "type": "boolean",
                    "default": False,
                    "description": "Notify on new top-level posts.",
                },
                "reply": {
                    "type": "boolean",
                    "default": False,
                    "description": "Notify on new replies. Set both false to unsubscribe.",
                },
            },
            "required": ["actor"],
        },
        "required_scopes": [WRITE],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.get_labeler_services",
        "provider": "bluesky",
        "description": "Get details of moderation labeler services by DID.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "dids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Labeler DIDs, for example from get_preferences labelers.",
                },
                "detailed": {
                    "type": "boolean",
                    "default": False,
                    "description": "Include each labeler's label policies.",
                },
            },
            "required": ["dids"],
        },
        "required_scopes": [READ],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.query_labels",
        "provider": "bluesky",
        "description": "Find moderation labels applied to accounts or records.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "uriPatterns": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "AT URIs or DIDs to match; a trailing * matches a prefix.",
                },
                "sources": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Only labels from these labeler DIDs.",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 250,
                    "default": 50,
                    "description": "Maximum number of labels to return per page.",
                },
                "cursor": CURSOR,
            },
            "required": ["uriPatterns"],
        },
        "required_scopes": [READ],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.create_report",
        "provider": "bluesky",
        "description": "Report an account or post to Bluesky moderation.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "reasonType": {
                    "type": "string",
                    "enum": [
                        "reasonSpam",
                        "reasonViolation",
                        "reasonMisleading",
                        "reasonSexual",
                        "reasonRude",
                        "reasonOther",
                        "reasonAppeal",
                    ],
                    "description": "Category of the problem being reported.",
                },
                "reason": {
                    "type": "string",
                    "maxLength": 2000,
                    "description": "Optional details for moderators.",
                },
                "subject_uri": {
                    "type": "string",
                    "description": "AT URI of the reported post; use with subject_cid.",
                },
                "subject_cid": {
                    "type": "string",
                    "description": "CID of the reported post, from the same result as its uri.",
                },
                "subject_did": {
                    "type": "string",
                    "description": "Handle or DID of the reported account, when reporting an account.",
                },
            },
            "required": ["reasonType"],
        },
        "required_scopes": [WRITE],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.get_record",
        "provider": "bluesky",
        "description": "Read one raw record from an account's repository.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "repo": {
                    "type": "string",
                    "description": "Handle or DID that owns the record.",
                },
                "collection": {
                    "type": "string",
                    "description": "Record type NSID, like app.bsky.feed.post.",
                },
                "rkey": {
                    "type": "string",
                    "description": "Record key, the last segment of the record's AT URI.",
                },
                "cid": {
                    "type": "string",
                    "description": "Optional CID of a specific record version.",
                },
            },
            "required": ["repo", "collection", "rkey"],
        },
        "required_scopes": [READ],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.list_records",
        "provider": "bluesky",
        "description": "List raw records of one type in an account's repository.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "repo": {
                    "type": "string",
                    "description": "Handle or DID that owns the records.",
                },
                "collection": {
                    "type": "string",
                    "description": "Record type NSID, like app.bsky.graph.follow.",
                },
                "limit": _limit(),
                "cursor": CURSOR,
                "reverse": {
                    "type": "boolean",
                    "default": False,
                    "description": "Return oldest records first.",
                },
            },
            "required": ["repo", "collection"],
        },
        "required_scopes": [READ],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.describe_repo",
        "provider": "bluesky",
        "description": "Describe an account repository: handle, DID document, record types.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "repo": {
                    "type": "string",
                    "description": "Handle or DID; defaults to the signed-in user.",
                },
            },
        },
        "required_scopes": [READ],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.get_session",
        "provider": "bluesky",
        "description": "Show the signed-in account's session details (handle, DID, email status).",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [READ],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.describe_server",
        "provider": "bluesky",
        "description": "Describe the account's PDS server (domains, links, policies).",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [READ],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.resolve_did",
        "provider": "bluesky",
        "description": "Resolve a DID to its DID document.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "did": {
                    "type": "string",
                    "description": "DID to resolve, like did:plc:abc.",
                },
            },
            "required": ["did"],
        },
        "required_scopes": [READ],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.resolve_identity",
        "provider": "bluesky",
        "description": "Resolve a handle or DID to a verified DID, handle and DID document.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "identifier": {
                    "type": "string",
                    "description": "Handle or DID to resolve.",
                },
            },
            "required": ["identifier"],
        },
        "required_scopes": [READ],
        "scope_options": [],
    },
    # ---- DMs: conversations and messages ----------------------------------------
    {
        "capability_id": "bluesky.get_convo",
        "provider": "bluesky",
        "description": "Get one DM conversation with its members and last message.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "convoId": CONVO_ID,
            },
            "required": ["convoId"],
        },
        "required_scopes": [DM],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.get_convo_for_members",
        "provider": "bluesky",
        "description": "Find the DM conversation with given accounts, creating it if none exists.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "members": {
                    "type": "array",
                    "items": {"type": "string"},
                    "maxItems": 10,
                    "description": "Handles or DIDs of the other members, up to 10.",
                },
            },
            "required": ["members"],
        },
        "required_scopes": [DM],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.get_convo_availability",
        "provider": "bluesky",
        "description": "Check whether the user can start a DM with given accounts.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "members": {
                    "type": "array",
                    "items": {"type": "string"},
                    "maxItems": 10,
                    "description": "Handles or DIDs of the other members, up to 10.",
                },
            },
            "required": ["members"],
        },
        "required_scopes": [DM],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.list_convo_requests",
        "provider": "bluesky",
        "description": "List pending DM requests from accounts the user has not accepted.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "limit": _limit(),
                "cursor": CURSOR,
            },
        },
        "required_scopes": [DM],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.get_chat_unread_counts",
        "provider": "bluesky",
        "description": "Count unread accepted conversations and unread DM requests.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [DM],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.get_chat_log",
        "provider": "bluesky",
        "description": "Read the DM event log (new messages, reactions, read state) since a cursor.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "cursor": CURSOR,
            },
        },
        "required_scopes": [DM],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.send_message_batch",
        "provider": "bluesky",
        "description": "Send up to 100 DMs, each to a given conversation.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "items": {
                    "type": "array",
                    "maxItems": 100,
                    "description": "Messages to send, each with a convoId and text.",
                    "items": {
                        "type": "object",
                        "properties": {
                            "convoId": CONVO_ID,
                            "text": {
                                "type": "string",
                                "maxLength": 1000,
                                "description": "Message text.",
                            },
                        },
                        "required": ["convoId", "text"],
                    },
                },
            },
            "required": ["items"],
        },
        "required_scopes": [DM],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.delete_message_for_self",
        "provider": "bluesky",
        "description": "Delete a DM from the user's own view of the conversation.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "convoId": CONVO_ID,
                "messageId": {
                    "type": "string",
                    "description": "Message id, from read_messages.",
                },
            },
            "required": ["convoId", "messageId"],
        },
        "required_scopes": [DM],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.add_reaction",
        "provider": "bluesky",
        "description": "React to a DM with an emoji.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "convoId": CONVO_ID,
                "messageId": {
                    "type": "string",
                    "description": "Message id, from read_messages.",
                },
                "value": {
                    "type": "string",
                    "maxLength": 64,
                    "description": "A single emoji, like a thumbs up.",
                },
            },
            "required": ["convoId", "messageId", "value"],
        },
        "required_scopes": [DM],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.remove_reaction",
        "provider": "bluesky",
        "description": "Remove the user's emoji reaction from a DM.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "convoId": CONVO_ID,
                "messageId": {
                    "type": "string",
                    "description": "Message id, from read_messages.",
                },
                "value": {
                    "type": "string",
                    "maxLength": 64,
                    "description": "The emoji previously added.",
                },
            },
            "required": ["convoId", "messageId", "value"],
        },
        "required_scopes": [DM],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.mark_convo_read",
        "provider": "bluesky",
        "description": "Mark a DM conversation as read.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "convoId": CONVO_ID,
                "messageId": {
                    "type": "string",
                    "description": "Optional message id to mark read up to, from read_messages.",
                },
            },
            "required": ["convoId"],
        },
        "required_scopes": [DM],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.mark_all_convos_read",
        "provider": "bluesky",
        "description": "Mark every DM conversation as read.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "status": {
                    "type": "string",
                    "enum": ["accepted", "request"],
                    "description": "Only mark accepted conversations or only requests as read.",
                },
            },
        },
        "required_scopes": [DM],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.accept_convo",
        "provider": "bluesky",
        "description": "Accept a DM request so it moves to the main inbox.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "convoId": {
                    "type": "string",
                    "description": "Conversation id, from list_convo_requests.",
                },
            },
            "required": ["convoId"],
        },
        "required_scopes": [DM],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.mute_convo",
        "provider": "bluesky",
        "description": "Mute notifications for a DM conversation.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "convoId": CONVO_ID,
            },
            "required": ["convoId"],
        },
        "required_scopes": [DM],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.unmute_convo",
        "provider": "bluesky",
        "description": "Unmute notifications for a DM conversation.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "convoId": CONVO_ID,
            },
            "required": ["convoId"],
        },
        "required_scopes": [DM],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.leave_convo",
        "provider": "bluesky",
        "description": "Leave a DM conversation; it disappears from the user's inbox.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "convoId": CONVO_ID,
            },
            "required": ["convoId"],
        },
        "required_scopes": [DM],
        "scope_options": [],
    },
    # ---- Reply and quote controls -----------------------------------------------
    {
        "capability_id": "bluesky.set_threadgate",
        "provider": "bluesky",
        "description": "Set who can reply to one of the user's posts and hide replies. Unset fields stay as they are.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "post_uri": {
                    "type": "string",
                    "description": "AT URI of a post by the signed-in user, from create_post or a feed.",
                },
                "everyone": {
                    "type": "boolean",
                    "description": "Let anyone reply; allow and allow_lists are ignored.",
                },
                "allow": {
                    "type": "array",
                    "items": {
                        "type": "string",
                        "enum": ["mention", "follower", "following"],
                    },
                    "description": "Who may reply. Pass an empty list and no allow_lists to block all replies.",
                },
                "allow_lists": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "AT URIs of lists whose members may reply, from list_lists.",
                },
                "hidden_replies": {
                    "type": "array",
                    "items": {"type": "string"},
                    "maxItems": 300,
                    "description": "AT URIs of replies to hide, from get_thread. Replaces the current hidden list.",
                },
            },
            "required": ["post_uri"],
        },
        "required_scopes": [WRITE],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.delete_threadgate",
        "provider": "bluesky",
        "description": "Remove reply limits from one of the user's posts.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "post_uri": {
                    "type": "string",
                    "description": "AT URI of a post by the signed-in user.",
                },
            },
            "required": ["post_uri"],
        },
        "required_scopes": [WRITE],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.set_postgate",
        "provider": "bluesky",
        "description": "Block quotes of one of the user's posts or detach quotes. Unset fields stay as they are.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "post_uri": {
                    "type": "string",
                    "description": "AT URI of a post by the signed-in user, from create_post or a feed.",
                },
                "disable_quotes": {
                    "type": "boolean",
                    "description": "True stops others from quoting the post; false allows quotes again.",
                },
                "detached_quote_uris": {
                    "type": "array",
                    "items": {"type": "string"},
                    "maxItems": 50,
                    "description": "AT URIs of quote posts to detach, from get_quotes. Replaces the current list.",
                },
            },
            "required": ["post_uri"],
        },
        "required_scopes": [WRITE],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.delete_postgate",
        "provider": "bluesky",
        "description": "Remove quote limits from one of the user's posts.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "post_uri": {
                    "type": "string",
                    "description": "AT URI of a post by the signed-in user.",
                },
            },
            "required": ["post_uri"],
        },
        "required_scopes": [WRITE],
        "scope_options": [],
    },
    # ---- Actor status, discovery and profile links ------------------
    {
        "capability_id": "bluesky.set_status",
        "provider": "bluesky",
        "description": "Show a live status badge on the signed-in user's profile.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "status": {
                    "type": "string",
                    "enum": ["live"],
                    "default": "live",
                    "description": "Status to show. Only live is defined today.",
                },
                "durationMinutes": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 1440,
                    "description": "How long the status lasts, in minutes.",
                },
                "link_url": {
                    "type": "string",
                    "description": "https URL of the live stream to attach to the status.",
                },
                "link_title": {
                    "type": "string",
                    "description": "Title shown on the attached link card.",
                },
                "link_description": {
                    "type": "string",
                    "description": "Description shown on the attached link card.",
                },
            },
        },
        "required_scopes": [WRITE],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.clear_status",
        "provider": "bluesky",
        "description": "Remove the live status from the signed-in user's profile.",
        "destructive": True,
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [WRITE],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.set_content_visibility",
        "provider": "bluesky",
        "description": "Ask apps to keep the user's posts out of algorithmic recommendations.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "hideFromAlgorithmicRecommendations": {
                    "type": "boolean",
                    "description": "True to opt out of recommendation feeds, false to opt back in.",
                },
            },
            "required": ["hideFromAlgorithmicRecommendations"],
        },
        "required_scopes": [WRITE],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.create_profile_link",
        "provider": "bluesky",
        "description": "Add a link to the signed-in user's profile.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "url": {
                    "type": "string",
                    "description": "https URL the link points to.",
                },
                "title": {
                    "type": "string",
                    "maxLength": 40,
                    "description": "Label for the link. Apps fall back to the domain.",
                },
                "show_on_profile": {
                    "type": "boolean",
                    "default": True,
                    "description": "Also append the link to the profile's visible links.",
                },
            },
            "required": ["url"],
        },
        "required_scopes": [WRITE],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.delete_profile_link",
        "provider": "bluesky",
        "description": "Remove a link from the signed-in user's profile and delete it.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "link_uri": {
                    "type": "string",
                    "description": "AT URI of the link record, from create_profile_link or list_records.",
                },
            },
            "required": ["link_uri"],
        },
        "required_scopes": [WRITE],
        "scope_options": [],
    },
    # ---- Feed interactions and advanced search ----------------------
    {
        "capability_id": "bluesky.send_interactions",
        "provider": "bluesky",
        "description": "Tell a custom feed which posts the user saw, liked or wants less of.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "feed": {
                    "type": "string",
                    "description": "AT URI of the feed the posts came from, from get_feed_generator.",
                },
                "feed_service_did": {
                    "type": "string",
                    "description": "Feed service DID, the view.did of get_feed_generator. Needs feed and must match it.",
                },
                "interactions": {
                    "type": "array",
                    "maxItems": 100,
                    "description": "Interactions to report, one per feed item.",
                    "items": {
                        "type": "object",
                        "properties": {
                            "item": {
                                "type": "string",
                                "description": "AT URI of the post, from get_feed.",
                            },
                            "event": {
                                "type": "string",
                                "enum": [
                                    "requestLess",
                                    "requestMore",
                                    "clickthroughItem",
                                    "clickthroughAuthor",
                                    "clickthroughReposter",
                                    "clickthroughEmbed",
                                    "interactionSeen",
                                    "interactionLike",
                                    "interactionRepost",
                                    "interactionReply",
                                    "interactionQuote",
                                    "interactionShare",
                                ],
                                "description": "What the user did with the item.",
                            },
                            "feedContext": {
                                "type": "string",
                                "description": "feedContext value from the get_feed entry, if any.",
                            },
                            "reqId": {
                                "type": "string",
                                "description": "reqId value from the get_feed response, if any.",
                            },
                        },
                        "required": ["item", "event"],
                    },
                },
            },
            "required": ["interactions"],
        },
        "required_scopes": [WRITE],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.search_posts_v2",
        "provider": "bluesky",
        "description": "Search posts with structured filters for authors, links, tags, media and replies.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "Search text. Needed unless at least one filter is set.",
                },
                "sort": {
                    "type": "string",
                    "enum": ["recent", "top"],
                    "description": "Order results by recency or by search ranking.",
                },
                "authors": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Only posts by these handles or DIDs.",
                },
                "mentions": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Only posts mentioning these handles or DIDs.",
                },
                "domains": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Only posts linking to these domains.",
                },
                "urls": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Only posts linking to these URLs.",
                },
                "embeddedAtUris": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Only posts embedding these AT URIs, such as quoted posts.",
                },
                "hashtags": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Only posts with these hashtags, without the # sign.",
                },
                "excludeAuthors": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Skip posts by these handles or DIDs.",
                },
                "excludeMentions": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Skip posts mentioning these handles or DIDs.",
                },
                "excludeDomains": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Skip posts linking to these domains.",
                },
                "excludeUrls": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Skip posts linking to these URLs.",
                },
                "excludeEmbeddedAtUris": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Skip posts embedding these AT URIs.",
                },
                "excludeHashtags": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Skip posts with these hashtags, without the # sign.",
                },
                "languages": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Only posts in these language codes, such as en or ja.",
                },
                "excludeLanguages": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Skip posts in these language codes.",
                },
                "since": {
                    "type": "string",
                    "description": "Only posts indexed at or after this date or datetime.",
                },
                "until": {
                    "type": "string",
                    "description": "Only posts indexed before this date or datetime.",
                },
                "allTime": {
                    "type": "boolean",
                    "description": "Search the full index instead of recent posts only.",
                },
                "hasMedia": {
                    "type": "boolean",
                    "description": "Only posts with images or video.",
                },
                "hasVideo": {
                    "type": "boolean",
                    "description": "Only posts with video.",
                },
                "replyParentUri": {
                    "type": "string",
                    "description": "Only direct replies to this post AT URI.",
                },
                "threadRootUri": {
                    "type": "string",
                    "description": "Only posts in the thread started by this post AT URI.",
                },
                "excludeReplies": {
                    "type": "boolean",
                    "description": "Leave replies out. Do not combine with repliesOnly.",
                },
                "repliesOnly": {
                    "type": "boolean",
                    "description": "Only replies. Do not combine with excludeReplies.",
                },
                "following": {
                    "type": "boolean",
                    "description": "Only posts from accounts the user follows.",
                },
                "queryLanguage": {
                    "type": "string",
                    "enum": ["ja", "zh", "ko", "th", "ar"],
                    "description": "Language hint for the query text. Leave empty to auto-detect.",
                },
                "limit": _limit(25),
                "cursor": CURSOR,
            },
        },
        "required_scopes": [READ],
        "scope_options": [],
    },
    # ---- Drafts -----------------------------------------------------
    {
        "capability_id": "bluesky.list_drafts",
        "provider": "bluesky",
        "description": "List the signed-in user's saved post drafts.",
        "parameter_schema": {
            "type": "object",
            "properties": {"limit": _limit(), "cursor": CURSOR},
        },
        "required_scopes": [READ],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.create_draft",
        "provider": "bluesky",
        "description": "Save a post or thread as a private draft.",
        "destructive": True,
        "parameter_schema": DRAFT_SCHEMA,
        "required_scopes": [WRITE],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.update_draft",
        "provider": "bluesky",
        "description": "Replace the contents of a saved draft.",
        "destructive": True,
        "parameter_schema": {
            **DRAFT_SCHEMA,
            "properties": {"id": DRAFT_ID, **DRAFT_SCHEMA["properties"]},
            "required": ["id", "posts"],
        },
        "required_scopes": [WRITE],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.delete_draft",
        "provider": "bluesky",
        "description": "Delete a saved draft.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"id": DRAFT_ID},
            "required": ["id"],
        },
        "required_scopes": [WRITE],
        "scope_options": [],
    },
    # ---- Starter packs and list opt-outs ----------------------------
    {
        "capability_id": "bluesky.create_starter_pack",
        "provider": "bluesky",
        "description": "Create a starter pack from one of the user's lists and up to 3 feeds.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "maxLength": 50,
                    "description": "Starter pack name shown to new users.",
                },
                "description": {
                    "type": "string",
                    "maxLength": 300,
                    "description": "Short text explaining who the pack is for.",
                },
                "list": OWN_LIST_URI,
                "feeds": STARTER_PACK_FEEDS,
            },
            "required": ["name", "list"],
        },
        "required_scopes": [WRITE],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.update_starter_pack",
        "provider": "bluesky",
        "description": "Edit a starter pack the user owns. Unset fields keep their value.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "starter_pack": STARTER_PACK_URI,
                "name": {
                    "type": "string",
                    "maxLength": 50,
                    "description": "New starter pack name.",
                },
                "description": {
                    "type": "string",
                    "maxLength": 300,
                    "description": "New description. Pass an empty string to clear it.",
                },
                "list": OWN_LIST_URI,
                "feeds": {
                    **STARTER_PACK_FEEDS,
                    "description": "Replacement feed AT URIs. Pass an empty array to clear them.",
                },
            },
            "required": ["starter_pack"],
        },
        "required_scopes": [WRITE],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.delete_starter_pack",
        "provider": "bluesky",
        "description": "Delete a starter pack the user owns. The underlying list is kept.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"starter_pack": STARTER_PACK_URI},
            "required": ["starter_pack"],
        },
        "required_scopes": [WRITE],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.list_starter_packs_with_membership",
        "provider": "bluesky",
        "description": "List the user's starter packs and whether an account is in each.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "actor": {
                    "type": "string",
                    "description": "Handle or DID of the account to check.",
                },
                "limit": _limit(),
                "cursor": CURSOR,
            },
            "required": ["actor"],
        },
        "required_scopes": [READ],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.search_starter_packs_v2",
        "provider": "bluesky",
        "description": "Find starter packs matching a query, with an estimated total hit count.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "q": {"type": "string", "description": "Search text."},
                "limit": _limit(25),
                "cursor": CURSOR,
            },
            "required": ["q"],
        },
        "required_scopes": [READ],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.opt_out_of_list",
        "provider": "bluesky",
        "description": "Ask to be hidden from a public reference list someone else made.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "list": {
                    "type": "string",
                    "description": "AT URI of the reference list, from list_lists_with_membership or get_list.",
                },
            },
            "required": ["list"],
        },
        "required_scopes": [WRITE],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.undo_list_opt_out",
        "provider": "bluesky",
        "description": "Withdraw an earlier opt-out from a reference list.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "optout_uri": {
                    "type": "string",
                    "description": "AT URI returned by opt_out_of_list.",
                },
            },
            "required": ["optout_uri"],
        },
        "required_scopes": [WRITE],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.set_activity_subscription_policy",
        "provider": "bluesky",
        "description": "Choose who may subscribe to notifications about the user's posts.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "allowSubscriptions": {
                    "type": "string",
                    "enum": ["followers", "mutuals", "none"],
                    "description": "Accounts allowed to subscribe to the user's activity.",
                },
            },
            "required": ["allowSubscriptions"],
        },
        "required_scopes": [WRITE],
        "scope_options": [],
    },
    # ---- DM members, locking, status and settings -------------------
    {
        "capability_id": "bluesky.list_convo_members",
        "provider": "bluesky",
        "description": "List the members of a DM or group conversation.",
        "parameter_schema": {
            "type": "object",
            "properties": {"convoId": CONVO_ID, "limit": _limit(), "cursor": CURSOR},
            "required": ["convoId"],
        },
        "required_scopes": [DM],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.lock_convo",
        "provider": "bluesky",
        "description": "Lock a group chat so nobody can post new messages or reactions.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"convoId": CONVO_ID},
            "required": ["convoId"],
        },
        "required_scopes": [DM],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.unlock_convo",
        "provider": "bluesky",
        "description": "Unlock a group chat so members can post again.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"convoId": CONVO_ID},
            "required": ["convoId"],
        },
        "required_scopes": [DM],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.get_chat_status",
        "provider": "bluesky",
        "description": "Check whether the user can chat and create group chats.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [DM],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.set_chat_declaration",
        "provider": "bluesky",
        "description": "Choose who may start DMs with the user or invite them to groups.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "allowIncoming": {
                    "type": "string",
                    "enum": ["all", "following", "none"],
                    "description": "Who may start a new DM with the user.",
                },
                "allowGroupInvites": {
                    "type": "string",
                    "enum": ["all", "following", "none"],
                    "description": "Who may add the user to a group chat.",
                },
            },
            "required": ["allowIncoming"],
        },
        "required_scopes": [DM],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.get_chat_notification_preferences",
        "provider": "bluesky",
        "description": "Read the user's DM and DM request notification settings.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [DM],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.put_chat_notification_preferences",
        "provider": "bluesky",
        "description": "Change DM notification settings. Omitted groups stay unchanged.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "chat": {
                    **CHAT_PREF,
                    "description": "Settings for messages in accepted conversations.",
                },
                "chatRequest": {
                    **CHAT_PREF,
                    "description": "Settings for new message requests.",
                },
            },
        },
        "required_scopes": [DM],
        "scope_options": [],
    },
    # ---- Group chats ------------------------------------------------
    {
        "capability_id": "bluesky.create_group_chat",
        "provider": "bluesky",
        "description": "Start a new group chat. Members get an invite they must accept.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": GROUP_NAME,
                "members": {
                    **GROUP_MEMBERS,
                    "description": "Handles or DIDs to invite. The user joins automatically.",
                },
            },
            "required": ["name", "members"],
        },
        "required_scopes": [DM],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.edit_group_chat",
        "provider": "bluesky",
        "description": "Rename a group chat the user owns.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"convoId": CONVO_ID, "name": GROUP_NAME},
            "required": ["convoId", "name"],
        },
        "required_scopes": [DM],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.add_group_members",
        "provider": "bluesky",
        "description": "Invite more accounts to a group chat.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "convoId": CONVO_ID,
                "members": {
                    **GROUP_MEMBERS,
                    "description": "Handles or DIDs to invite.",
                },
            },
            "required": ["convoId", "members"],
        },
        "required_scopes": [DM],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.remove_group_members",
        "provider": "bluesky",
        "description": "Remove members from a group chat the user owns.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "convoId": CONVO_ID,
                "members": {
                    **GROUP_MEMBERS,
                    "description": "Handles or DIDs to remove, from list_convo_members.",
                },
            },
            "required": ["convoId", "members"],
        },
        "required_scopes": [DM],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.create_group_join_link",
        "provider": "bluesky",
        "description": "Create an invite link for a group chat the user owns.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "convoId": CONVO_ID,
                "joinRule": JOIN_RULE,
                "requireApproval": {
                    "type": "boolean",
                    "default": False,
                    "description": "Hold join requests until the owner approves them.",
                },
            },
            "required": ["convoId"],
        },
        "required_scopes": [DM],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.edit_group_join_link",
        "provider": "bluesky",
        "description": "Change who can use a group chat's invite link.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "convoId": CONVO_ID,
                "joinRule": JOIN_RULE,
                "requireApproval": {
                    "type": "boolean",
                    "description": "Hold join requests until the owner approves them.",
                },
            },
            "required": ["convoId"],
        },
        "required_scopes": [DM],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.enable_group_join_link",
        "provider": "bluesky",
        "description": "Turn a disabled group chat invite link back on.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"convoId": CONVO_ID},
            "required": ["convoId"],
        },
        "required_scopes": [DM],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.disable_group_join_link",
        "provider": "bluesky",
        "description": "Turn off a group chat's invite link.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"convoId": CONVO_ID},
            "required": ["convoId"],
        },
        "required_scopes": [DM],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.get_join_link_previews",
        "provider": "bluesky",
        "description": "Look up the group chats behind invite link codes.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "codes": {
                    "type": "array",
                    "items": {"type": "string"},
                    "maxItems": 50,
                    "description": "Invite codes, from a join link or create_group_join_link.",
                },
            },
            "required": ["codes"],
        },
        "required_scopes": [DM],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.list_join_requests",
        "provider": "bluesky",
        "description": "List pending requests to join a group chat the user owns.",
        "parameter_schema": {
            "type": "object",
            "properties": {"convoId": CONVO_ID, "limit": _limit(), "cursor": CURSOR},
            "required": ["convoId"],
        },
        "required_scopes": [DM],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.approve_join_request",
        "provider": "bluesky",
        "description": "Let an account that asked to join into the group chat.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"convoId": CONVO_ID, "member": JOIN_REQUESTER},
            "required": ["convoId", "member"],
        },
        "required_scopes": [DM],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.reject_join_request",
        "provider": "bluesky",
        "description": "Turn down an account's request to join the group chat.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"convoId": CONVO_ID, "member": JOIN_REQUESTER},
            "required": ["convoId", "member"],
        },
        "required_scopes": [DM],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.request_join_group",
        "provider": "bluesky",
        "description": "Join a group chat with an invite code, or ask the owner to let you in.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "code": {
                    "type": "string",
                    "description": "Invite code from the group chat's join link.",
                },
            },
            "required": ["code"],
        },
        "required_scopes": [DM],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.withdraw_join_request",
        "provider": "bluesky",
        "description": "Cancel the user's pending request to join a group chat.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "convoId": {
                    "type": "string",
                    "description": "Group chat id, from get_join_link_previews.",
                },
            },
            "required": ["convoId"],
        },
        "required_scopes": [DM],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.mark_join_requests_read",
        "provider": "bluesky",
        "description": "Mark all join requests for a group chat as read.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"convoId": CONVO_ID},
            "required": ["convoId"],
        },
        "required_scopes": [DM],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.list_mutual_groups",
        "provider": "bluesky",
        "description": "List group chats the user shares with another account.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "actor": {
                    "type": "string",
                    "description": "Handle or DID of the other account.",
                },
                "limit": _limit(),
                "cursor": CURSOR,
            },
            "required": ["actor"],
        },
        "required_scopes": [DM],
        "scope_options": [],
    },
    # ---- Repo sync and account status -------------------------------
    {
        "capability_id": "bluesky.list_missing_blobs",
        "provider": "bluesky",
        "description": "List images and files the user's records reference but the PDS lacks.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "limit": {**BLOB_LIMIT},
                "cursor": CURSOR,
            },
        },
        "required_scopes": [READ],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.list_blobs",
        "provider": "bluesky",
        "description": "List the content ids of files stored in a repo on the user's PDS.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "did": REPO_DID,
                "since": {
                    "type": "string",
                    "description": "Only blobs added after this repo rev, from get_latest_commit.",
                },
                "limit": {**BLOB_LIMIT},
                "cursor": CURSOR,
            },
        },
        "required_scopes": [READ],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.get_latest_commit",
        "provider": "bluesky",
        "description": "Get the current commit id and revision of a repo.",
        "parameter_schema": {"type": "object", "properties": {"did": REPO_DID}},
        "required_scopes": [READ],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.get_repo_status",
        "provider": "bluesky",
        "description": "Check whether a repo is active on the user's PDS, and why not if it isn't.",
        "parameter_schema": {"type": "object", "properties": {"did": REPO_DID}},
        "required_scopes": [READ],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.check_account_status",
        "provider": "bluesky",
        "description": "Get the signed-in account's activation, repo and blob counts.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [READ],
        "scope_options": [],
    },
    {
        "capability_id": "bluesky.refresh_identity",
        "provider": "bluesky",
        "description": "Ask the PDS to re-resolve a handle or DID after a handle change.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "identifier": {
                    "type": "string",
                    "description": "Handle or DID to refresh. Defaults to the signed-in user.",
                },
            },
        },
        "required_scopes": [WRITE],
        "scope_options": [],
    },
]
