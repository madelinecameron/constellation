"""Reddit connector capability declarations (plain dicts).

Scopes are space-delimited at the OAuth layer (Reddit's default). Each capability
lists only what it actually exercises; the platform unions them when computing
the install-time scope set.
"""

_MULTIPATH_PARAM = {
    "type": "string",
    "description": "Multireddit path like user/alice/m/hobbies, from list_multis.",
    "x-enum-from": "reddit.list_multis",
    "x-enum-value-path": "$.multis[*].path",
    "x-enum-label-path": "$.multis[*].display_name",
}
_SUBREDDIT_PARAM = {
    "type": "string",
    "description": "Subreddit name without the r/ prefix.",
    "x-enum-from": "reddit.list_subscribed_subs",
    "x-enum-value-path": "$.subs[*].name",
    "x-enum-label-path": "$.subs[*].display_name",
}

_MOD_SUBREDDIT_PARAM = {
    "type": "string",
    "description": "Subreddit the user moderates, from list_my_subreddits.",
    "x-enum-from": "reddit.list_my_subreddits",
    "x-enum-value-path": "$.subs[*].name",
    "x-enum-label-path": "$.subs[*].display_name",
}

_USERNAME_PARAM = {
    "type": "string",
    "description": "Reddit username without the u/ prefix.",
}

_THING_PARAM = {
    "type": "string",
    "description": "Fullname (t1_ or t3_) of the post or comment, from its name field.",
}

_LIMIT_PARAM = {
    "type": "integer",
    "minimum": 1,
    "maximum": 100,
    "default": 25,
    "description": "Maximum number of items to return.",
}

_AFTER_PARAM = {
    "type": "string",
    "description": "Cursor from a previous call's after field.",
}

_WIKI_PAGE_PARAM = {
    "type": "string",
    "description": "Wiki page name such as index or faq/rules, from list_wiki_pages.",
}

_WIKI_REVISION_PARAM = {
    "type": "string",
    "description": "Revision id, from list_wiki_revisions.",
}

_MOD_PERMISSIONS_PARAM = {
    "type": "array",
    "items": {
        "type": "string",
        "enum": [
            "all",
            "access",
            "chat_config",
            "chat_operator",
            "config",
            "flair",
            "mail",
            "posts",
            "wiki",
        ],
    },
    "description": "Moderator permissions to grant. Omit for full permissions.",
}

_CONVERSATION_PARAM = {
    "type": "string",
    "description": "Modmail conversation id, from list_modmail.",
    "x-enum-from": "reddit.list_modmail",
    "x-enum-value-path": "$.conversations[*].id",
    "x-enum-label-path": "$.conversations[*].subject",
}

_FLAIR_TYPE_PARAM = {
    "type": "string",
    "enum": ["LINK_FLAIR", "USER_FLAIR"],
    "description": "Whether the template is for posts (LINK_FLAIR) or users (USER_FLAIR).",
}

_MODMAIL_STATE_PARAM = {
    "type": "string",
    "enum": [
        "all",
        "new",
        "inprogress",
        "archived",
        "appeals",
        "join_requests",
        "highlighted",
        "mod",
        "notifications",
        "inbox",
        "filtered",
        "default",
        "admin",
    ],
    "default": "all",
    "description": "Which modmail folder to use.",
}


def _flair_template_props(update: bool) -> dict:
    props = {
        "subreddit": _MOD_SUBREDDIT_PARAM,
        "flair_type": _FLAIR_TYPE_PARAM,
        "text": {"type": "string", "maxLength": 64, "description": "Flair text."},
        "css_class": {"type": "string", "description": "Old Reddit CSS class."},
        "background_color": {
            "type": "string",
            "description": "Background color as a hex code like #ff4500.",
        },
        "text_color": {
            "type": "string",
            "enum": ["light", "dark"],
            "description": "Text color on the flair.",
        },
        "text_editable": {
            "type": "boolean",
            "description": "Let users edit the flair text.",
        },
        "mod_only": {
            "type": "boolean",
            "description": "Only moderators can apply this flair.",
        },
        "allowable_content": {
            "type": "string",
            "enum": ["all", "emoji", "text"],
            "description": "Content users may put in editable flair.",
        },
        "max_emojis": {
            "type": "integer",
            "minimum": 1,
            "maximum": 10,
            "description": "Maximum number of emoji in the flair.",
        },
    }
    if update:
        props["flair_template_id"] = {
            "type": "string",
            "description": "Flair template id, from list_link_flair or list_user_flair.",
        }
    return props


_COLLECTION_PARAM = {
    "type": "string",
    "description": "Collection id, from list_collections.",
}

_WIDGET_PARAM = {
    "type": "string",
    "description": "Widget id such as widget_abc123, from list_widgets.",
}

_LIVE_THREAD_PARAM = {
    "type": "string",
    "description": "Live thread id from the live thread URL, such as ukaeu1ik4sw5.",
}

_LIVE_UPDATE_PARAM = {
    "type": "string",
    "description": "Live update id, from list_live_updates.",
}

_LIVE_PERMISSIONS_PARAM = {
    "type": "array",
    "items": {
        "type": "string",
        "enum": [
            "all",
            "close",
            "discussions",
            "edit",
            "manage",
            "settings",
            "update",
        ],
    },
    "description": "Contributor permissions to grant. Omit for full permissions.",
}

_WIDGET_STYLE_PROPS = {
    "short_name": {
        "type": "string",
        "maxLength": 30,
        "description": "Widget title shown in the sidebar.",
    },
    "background_color": {
        "type": "string",
        "description": "Background color as a hex code like #AABBCC.",
    },
    "header_color": {
        "type": "string",
        "description": "Header color as a hex code like #AABBCC.",
    },
}

_POST_FULLNAMES_PARAM = {
    "type": "array",
    "minItems": 1,
    "maxItems": 100,
    "items": {"type": "string"},
    "description": "Post fullnames (t3_), from each post's name field.",
}

_ANNOUNCEMENT_IDS_PARAM = {
    "type": "array",
    "minItems": 1,
    "maxItems": 100,
    "items": {"type": "string"},
    "description": "Announcement ids (ann_), from list_announcements.",
}

_FEED_PARAM = {
    "type": "string",
    "enum": ["all", "popular"],
    "default": "all",
    "description": "Which feed the filter applies to.",
}

CAPABILITIES = [
    {
        "capability_id": "reddit.list_subscribed_subs",
        "provider": "reddit",
        "description": "Resolver feed for subreddit names the user is subscribed to",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 100,
                },
                "after": {"type": "string"},
            },
        },
        "required_scopes": ["mysubreddits", "read"],
        "scope_options": [
            {
                "scope": "mysubreddits",
                "label": "See which subreddits you follow",
                "capabilities": [
                    "reddit.list_subscribed_subs",
                    "reddit.get_karma",
                    "reddit.list_my_subreddits",
                    "reddit.get_friend",
                ],
                "default": True,
            },
            {
                "scope": "read",
                "label": "Read public posts and your feeds",
                "capabilities": [
                    "reddit.list_subscribed_subs",
                    "reddit.read_home_feed",
                    "reddit.read_subreddit",
                    "reddit.read_post",
                    "reddit.search",
                    "reddit.list_user_posts",
                    "reddit.morechildren",
                    "reddit.info",
                    "reddit.get_subreddit_about",
                    "reddit.get_subreddit_rules",
                    "reddit.search_subreddits",
                    "reddit.list_multis",
                    "reddit.list_subreddits",
                    "reddit.search_subreddit_names",
                    "reddit.list_users",
                    "reddit.search_users",
                    "reddit.get_user_about",
                    "reddit.get_user_trophies",
                    "reddit.list_duplicates",
                    "reddit.list_user_multis",
                    "reddit.get_multi",
                    "reddit.read_multi",
                    "reddit.list_domain",
                    "reddit.list_user_moderated_subreddits",
                    "reddit.get_sticky",
                    "reddit.list_mod_queue",
                    "reddit.list_subreddit_members",
                    "reddit.unblock_subreddit",
                    "reddit.leave_contributor",
                    "reddit.autocomplete_subreddits",
                    "reddit.list_feed_filters",
                    "reddit.list_emojis",
                    "reddit.list_collections",
                    "reddit.get_collection",
                    "reddit.get_live_now",
                    "reddit.get_live_threads",
                    "reddit.get_live_thread",
                    "reddit.list_live_updates",
                    "reddit.get_live_update",
                    "reddit.list_live_contributors",
                    "reddit.list_live_discussions",
                    "reddit.list_friends",
                    "reddit.list_blocked",
                    "reddit.list_trusted",
                    "reddit.leave_moderator",
                    "reddit.update_subreddit_rule",
                    "reddit.update_emoji",
                    "reddit.create_collection",
                    "reddit.update_live_thread",
                    "reddit.remove_live_contributor",
                    "reddit.check_username_available",
                ],
                "default": True,
            },
        ],
    },
    {
        "capability_id": "reddit.read_home_feed",
        "provider": "reddit",
        "description": "Read the user's personalized home feed",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "sort": {
                    "type": "string",
                    "enum": ["best", "hot", "new", "rising", "top"],
                    "default": "best",
                },
                "time": {
                    "type": "string",
                    "enum": ["hour", "day", "week", "month", "year", "all"],
                    "description": "Only honored when sort=top",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 25,
                },
                "after": {"type": "string"},
            },
        },
        "required_scopes": ["read"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.read_subreddit",
        "provider": "reddit",
        "description": "Read posts from a specific subreddit",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "subreddit": {
                    "type": "string",
                    "description": "Subreddit name without the r/ prefix",
                    "x-enum-from": "reddit.list_subscribed_subs",
                    "x-enum-value-path": "$.subs[*].name",
                    "x-enum-label-path": "$.subs[*].display_name",
                    "x-enum-has-more-path": "$.after",
                },
                "sort": {
                    "type": "string",
                    "enum": ["hot", "new", "top", "rising", "controversial"],
                    "default": "hot",
                },
                "time": {
                    "type": "string",
                    "enum": ["hour", "day", "week", "month", "year", "all"],
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 25,
                },
                "after": {"type": "string"},
            },
            "required": ["subreddit"],
        },
        "required_scopes": ["read"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.read_post",
        "provider": "reddit",
        "description": "Read a single post plus its comment tree",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "post_id": {
                    "type": "string",
                    "description": "Base-36 post id (without t3_ prefix)",
                },
                "depth": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 10,
                    "default": 5,
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 500,
                    "default": 100,
                },
                "sort": {
                    "type": "string",
                    "enum": [
                        "confidence",
                        "top",
                        "new",
                        "controversial",
                        "old",
                        "qa",
                    ],
                },
            },
            "required": ["post_id"],
        },
        "required_scopes": ["read"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.search",
        "provider": "reddit",
        "description": "Search posts across Reddit or within a subreddit",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "q": {"type": "string"},
                "subreddit": {
                    "type": "string",
                    "x-enum-from": "reddit.list_subscribed_subs",
                    "x-enum-value-path": "$.subs[*].name",
                    "x-enum-label-path": "$.subs[*].display_name",
                },
                "sort": {
                    "type": "string",
                    "enum": ["relevance", "hot", "top", "new", "comments"],
                    "default": "relevance",
                },
                "time": {
                    "type": "string",
                    "enum": ["hour", "day", "week", "month", "year", "all"],
                },
                "type": {
                    "type": "string",
                    "enum": ["link", "sr", "user"],
                    "default": "link",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 25,
                },
            },
            "required": ["q"],
        },
        "required_scopes": ["read"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.submit_post",
        "provider": "reddit",
        "description": "Submit a new self-post or link post to a subreddit",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "subreddit": {
                    "type": "string",
                    "x-enum-from": "reddit.list_subscribed_subs",
                    "x-enum-value-path": "$.subs[*].name",
                    "x-enum-label-path": "$.subs[*].display_name",
                },
                "kind": {
                    "type": "string",
                    "enum": ["self", "link"],
                    "default": "self",
                },
                "title": {"type": "string", "maxLength": 300},
                "text": {
                    "type": "string",
                    "description": "Markdown body for self-posts",
                },
                "url": {
                    "type": "string",
                    "format": "uri",
                    "description": "Required when kind=link",
                },
                "nsfw": {"type": "boolean", "default": False},
                "spoiler": {"type": "boolean", "default": False},
                "send_replies": {"type": "boolean", "default": True},
                "flair_id": {"type": "string"},
            },
            "required": ["subreddit", "kind", "title"],
        },
        "required_scopes": ["submit"],
        "scope_options": [
            {
                "scope": "submit",
                "label": "Submit posts and comments",
                "capabilities": [
                    "reddit.submit_post",
                    "reddit.comment",
                    "reddit.crosspost",
                    "reddit.get_post_requirements",
                    "reddit.get_submit_text",
                    "reddit.create_live_thread",
                    "reddit.post_live_update",
                ],
                "default": True,
            },
        ],
    },
    {
        "capability_id": "reddit.comment",
        "provider": "reddit",
        "description": "Reply to a post or another comment",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "parent": {
                    "type": "string",
                    "description": "Fullname (t3_<id> for post, t1_<id> for comment)",
                },
                "text": {"type": "string", "description": "Markdown body"},
            },
            "required": ["parent", "text"],
        },
        "required_scopes": ["submit"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.vote",
        "provider": "reddit",
        "description": "Upvote, downvote, or clear vote on a post or comment",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "thing": {
                    "type": "string",
                    "description": "Fullname (t3_<id> or t1_<id>)",
                },
                "dir": {
                    "type": "integer",
                    "enum": [1, 0, -1],
                    "description": "1=up, 0=clear, -1=down",
                },
            },
            "required": ["thing", "dir"],
        },
        "required_scopes": ["vote"],
        "scope_options": [
            {
                "scope": "vote",
                "label": "Vote on posts and comments",
                "capabilities": ["reddit.vote"],
                "default": True,
            },
        ],
    },
    {
        "capability_id": "reddit.save",
        "provider": "reddit",
        "description": "Save or unsave a post or comment",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "thing": {"type": "string"},
                "category": {
                    "type": "string",
                    "description": "Optional saved category (Reddit Premium only)",
                },
                "unsave": {"type": "boolean", "default": False},
            },
            "required": ["thing"],
        },
        "required_scopes": ["save"],
        "scope_options": [
            {
                "scope": "save",
                "label": "Save posts and comments",
                "capabilities": [
                    "reddit.save",
                    "reddit.list_saved",
                    "reddit.list_saved_categories",
                    "reddit.mark_visited",
                ],
                "default": True,
            },
        ],
    },
    {
        "capability_id": "reddit.list_saved",
        "provider": "reddit",
        "description": "List the authenticated user's saved posts and comments",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "limit": {
                    "type": "integer",
                    "default": 25,
                    "maximum": 100,
                },
                "after": {"type": "string"},
                "type": {
                    "type": "string",
                    "enum": ["links", "comments"],
                },
            },
        },
        "required_scopes": ["history", "identity"],
        "scope_options": [
            {
                "scope": "history",
                "label": "Read your saved/voted/hidden history",
                "capabilities": ["reddit.list_saved", "reddit.list_user_posts"],
                "default": True,
            },
        ],
    },
    {
        "capability_id": "reddit.read_inbox",
        "provider": "reddit",
        "description": "Read private messages, comment replies, and mentions",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "filter": {
                    "type": "string",
                    "enum": [
                        "inbox",
                        "unread",
                        "messages",
                        "comments",
                        "selfreply",
                        "mentions",
                        "sent",
                    ],
                    "default": "unread",
                },
                "limit": {
                    "type": "integer",
                    "default": 25,
                    "maximum": 100,
                },
                "mark": {"type": "boolean", "default": False},
            },
        },
        "required_scopes": ["privatemessages"],
        "scope_options": [
            {
                "scope": "privatemessages",
                "label": "Read and send DMs",
                "capabilities": [
                    "reddit.read_inbox",
                    "reddit.send_message",
                    "reddit.mark_read",
                    "reddit.mark_unread",
                    "reddit.delete_message",
                    "reddit.collapse_message",
                    "reddit.block_author",
                    "reddit.unblock_user",
                    "reddit.unblock_subreddit",
                    "reddit.get_users_by_id",
                ],
                "default": True,
            },
        ],
    },
    {
        "capability_id": "reddit.send_message",
        "provider": "reddit",
        "description": "Send a private message to another user",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "to": {"type": "string"},
                "subject": {"type": "string", "maxLength": 100},
                "text": {"type": "string"},
            },
            "required": ["to", "subject", "text"],
        },
        "required_scopes": ["privatemessages"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.mark_read",
        "provider": "reddit",
        "description": "Mark inbox items read (one, many, or all)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "minItems": 1,
                    "description": "Fullnames of inbox items to mark read",
                },
                "all": {"type": "boolean", "default": False},
            },
        },
        "required_scopes": ["privatemessages"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.get_me",
        "provider": "reddit",
        "description": "Identity, karma, and account flags for the signed-in user",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["identity"],
        "scope_options": [
            {
                "scope": "identity",
                "label": "Read profile (username, karma)",
                "capabilities": [
                    "reddit.get_me",
                    "reddit.get_trophies",
                    "reddit.get_prefs",
                    "reddit.list_saved",
                    "reddit.create_multi",
                    "reddit.copy_multi",
                    "reddit.unblock_user",
                    "reddit.list_feed_filters",
                    "reddit.add_feed_filter",
                    "reddit.remove_feed_filter",
                ],
                "default": True,
            },
        ],
    },
    {
        "capability_id": "reddit.list_user_posts",
        "provider": "reddit",
        "description": "List a Reddit user's posts and/or comments",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "username": {"type": "string"},
                "filter": {
                    "type": "string",
                    "enum": [
                        "overview",
                        "submitted",
                        "comments",
                        "upvoted",
                        "downvoted",
                        "hidden",
                        "gilded",
                    ],
                    "default": "overview",
                },
                "sort": {
                    "type": "string",
                    "enum": ["new", "top", "hot", "controversial"],
                    "default": "new",
                },
                "limit": {
                    "type": "integer",
                    "default": 25,
                    "maximum": 100,
                },
                "after": {"type": "string"},
            },
            "required": ["username"],
        },
        "required_scopes": ["read", "history"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.subscribe",
        "provider": "reddit",
        "description": "Subscribe or unsubscribe from a subreddit",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "subreddit": {"type": "string"},
                "action": {
                    "type": "string",
                    "enum": ["sub", "unsub"],
                    "default": "sub",
                },
            },
            "required": ["subreddit"],
        },
        "required_scopes": ["subscribe"],
        "scope_options": [
            {
                "scope": "subscribe",
                "label": "Subscribe to subreddits",
                "capabilities": [
                    "reddit.subscribe",
                    "reddit.add_friend",
                    "reddit.remove_friend",
                    "reddit.create_multi",
                    "reddit.update_multi",
                    "reddit.delete_multi",
                    "reddit.add_multi_subreddit",
                    "reddit.remove_multi_subreddit",
                    "reddit.copy_multi",
                    "reddit.set_quarantine_optin",
                    "reddit.follow_post",
                    "reddit.add_feed_filter",
                    "reddit.remove_feed_filter",
                    "reddit.follow_collection",
                ],
                "default": True,
            },
        ],
    },
    {
        "capability_id": "reddit.edit",
        "provider": "reddit",
        "description": "Edit the body of a self-post or comment owned by the user.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "thing_id": {
                    "type": "string",
                    "description": "Fullname (t1_/t3_) of the target.",
                },
                "text": {"type": "string"},
            },
            "required": ["thing_id", "text"],
        },
        "required_scopes": ["edit"],
        "scope_options": [
            {
                "scope": "edit",
                "label": "Edit and delete your own posts and comments",
                "capabilities": [
                    "reddit.edit",
                    "reddit.delete",
                    "reddit.set_send_replies",
                    "reddit.delete_live_update",
                    "reddit.strike_live_update",
                ],
                "default": True,
            },
        ],
    },
    {
        "capability_id": "reddit.delete",
        "provider": "reddit",
        "description": "Delete a post or comment owned by the user.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "id": {
                    "type": "string",
                    "description": "Fullname (t1_/t3_) of the target.",
                },
            },
            "required": ["id"],
        },
        "required_scopes": ["edit"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.hide",
        "provider": "reddit",
        "description": "Hide or unhide one or more posts from the user's feeds.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "minItems": 1,
                },
                "unhide": {"type": "boolean", "default": False},
            },
            "required": ["ids"],
        },
        "required_scopes": ["report"],
        "scope_options": [
            {
                "scope": "report",
                "label": "Hide and report posts and comments",
                "capabilities": [
                    "reddit.hide",
                    "reddit.report",
                    "reddit.report_user",
                    "reddit.report_live_thread",
                ],
                "default": True,
            },
        ],
    },
    {
        "capability_id": "reddit.morechildren",
        "provider": "reddit",
        "description": "Resolve 'more' comment placeholders into actual comments.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "link_id": {
                    "type": "string",
                    "description": "Fullname of the parent post (t3_).",
                },
                "children": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Comment IDs from the 'more' object.",
                },
                "sort": {
                    "type": "string",
                    "enum": [
                        "confidence",
                        "top",
                        "new",
                        "controversial",
                        "old",
                        "qa",
                    ],
                },
            },
            "required": ["link_id", "children"],
        },
        "required_scopes": ["read"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.info",
        "provider": "reddit",
        "description": "Bulk-fetch things by fullname (posts, comments, subreddits).",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "id": {
                    "type": "string",
                    "description": "Comma-separated fullnames (Reddit accepts a single `id` query param).",
                },
                "url": {
                    "type": "string",
                    "description": "Mutually exclusive with id — look up posts matching this URL.",
                },
                "sr_name": {
                    "type": "string",
                    "description": "Comma-delimited subreddit names.",
                },
            },
        },
        "required_scopes": ["read"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.get_subreddit_about",
        "provider": "reddit",
        "description": "Metadata for a subreddit (description, subscribers, NSFW flag).",
        "parameter_schema": {
            "type": "object",
            "properties": {"subreddit": {"type": "string"}},
            "required": ["subreddit"],
        },
        "required_scopes": ["read"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.get_subreddit_rules",
        "provider": "reddit",
        "description": "Subreddit rules text (posting requirements) plus site-wide rules.",
        "parameter_schema": {
            "type": "object",
            "properties": {"subreddit": {"type": "string"}},
            "required": ["subreddit"],
        },
        "required_scopes": ["read"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.get_karma",
        "provider": "reddit",
        "description": "Per-subreddit karma breakdown for the signed-in user.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["mysubreddits"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.get_trophies",
        "provider": "reddit",
        "description": "The signed-in user's awarded trophies.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["identity"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.search_subreddits",
        "provider": "reddit",
        "description": "Search subreddit names and descriptions.",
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
                "after": {"type": "string"},
                "include_over_18": {"type": "boolean", "default": False},
            },
            "required": ["q"],
        },
        "required_scopes": ["read"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.list_multis",
        "provider": "reddit",
        "description": "Custom multireddits owned by the signed-in user.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["read"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.block_user",
        "provider": "reddit",
        "description": "Block another user from interacting with the signed-in user.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_id": {
                    "type": "string",
                    "description": "Fullname (t2_<id>) of the user to block.",
                },
                "name": {
                    "type": "string",
                    "description": "Reddit username — alternative to account_id.",
                },
            },
            "required": [],
        },
        "required_scopes": ["account"],
        "scope_options": [
            {
                "scope": "account",
                "label": "Block users and change your preferences",
                "capabilities": [
                    "reddit.block_user",
                    "reddit.set_prefs",
                ],
                "default": True,
            },
        ],
    },
    # ---- Account and social graph ----------------------------------------
    {
        "capability_id": "reddit.get_prefs",
        "provider": "reddit",
        "description": "Read the signed-in user's account preferences.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["identity"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.list_friends",
        "provider": "reddit",
        "description": "List users the signed-in user follows as friends.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["read"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.list_blocked",
        "provider": "reddit",
        "description": "List users the signed-in user has blocked.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["read"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.list_trusted",
        "provider": "reddit",
        "description": "List users on the signed-in user's trusted messaging list.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["read"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.get_friend",
        "provider": "reddit",
        "description": "Get the friend relationship with one user.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "username": {
                    "type": "string",
                    "description": "Reddit username without the u/ prefix, from list_friends.",
                    "x-enum-from": "reddit.list_friends",
                    "x-enum-value-path": "$.users[*].name",
                    "x-enum-label-path": "$.users[*].name",
                },
            },
            "required": ["username"],
        },
        "required_scopes": ["mysubreddits"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.add_friend",
        "provider": "reddit",
        "description": "Follow a user as a friend.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "username": {
                    "type": "string",
                    "description": "Reddit username to follow, without the u/ prefix.",
                },
                "note": {
                    "type": "string",
                    "maxLength": 300,
                    "description": "Private note about the friend. Reddit Premium only.",
                },
            },
            "required": ["username"],
        },
        "required_scopes": ["subscribe"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.remove_friend",
        "provider": "reddit",
        "description": "Stop following a user as a friend.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "username": {
                    "type": "string",
                    "description": "Reddit username to unfriend, from list_friends.",
                    "x-enum-from": "reddit.list_friends",
                    "x-enum-value-path": "$.users[*].name",
                    "x-enum-label-path": "$.users[*].name",
                },
            },
            "required": ["username"],
        },
        "required_scopes": ["subscribe"],
        "scope_options": [],
    },
    # ---- Browse subreddits and users -------------------------------------
    {
        "capability_id": "reddit.list_subreddits",
        "provider": "reddit",
        "description": "List popular, new, default, or premium subreddits.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "where": {
                    "type": "string",
                    "enum": ["popular", "new", "default", "premium"],
                    "default": "popular",
                    "description": "Which subreddit directory to list.",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 25,
                    "description": "Maximum number of subreddits to return.",
                },
                "after": {
                    "type": "string",
                    "description": "Cursor from a previous call's after field.",
                },
            },
        },
        "required_scopes": ["read"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.list_my_subreddits",
        "provider": "reddit",
        "description": "List subreddits where the user is a moderator, contributor, or streamer.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "where": {
                    "type": "string",
                    "enum": ["moderator", "contributor", "streams"],
                    "default": "moderator",
                    "description": "Which relationship to list subreddits for.",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 25,
                    "description": "Maximum number of subreddits to return.",
                },
                "after": {
                    "type": "string",
                    "description": "Cursor from a previous call's after field.",
                },
            },
        },
        "required_scopes": ["mysubreddits"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.search_subreddit_names",
        "provider": "reddit",
        "description": "Find subreddit names that start with a search term.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "q": {
                    "type": "string",
                    "maxLength": 50,
                    "description": "Start of the subreddit name to look up.",
                },
                "exact": {
                    "type": "boolean",
                    "default": False,
                    "description": "Only return a subreddit whose name matches exactly.",
                },
                "include_over_18": {
                    "type": "boolean",
                    "default": False,
                    "description": "Include NSFW subreddits in the results.",
                },
                "include_unadvertisable": {
                    "type": "boolean",
                    "default": True,
                    "description": "Include subreddits that are hidden from ads.",
                },
            },
            "required": ["q"],
        },
        "required_scopes": ["read"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.get_post_requirements",
        "provider": "reddit",
        "description": "Get a subreddit's posting requirements (title rules, body rules, flair).",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "subreddit": {
                    "type": "string",
                    "description": "Subreddit name without the r/ prefix.",
                    "x-enum-from": "reddit.list_subscribed_subs",
                    "x-enum-value-path": "$.subs[*].name",
                    "x-enum-label-path": "$.subs[*].display_name",
                },
            },
            "required": ["subreddit"],
        },
        "required_scopes": ["submit"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.list_users",
        "provider": "reddit",
        "description": "List popular or new user profiles.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "where": {
                    "type": "string",
                    "enum": ["popular", "new"],
                    "default": "popular",
                    "description": "Which user directory to list.",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 25,
                    "description": "Maximum number of users to return.",
                },
                "after": {
                    "type": "string",
                    "description": "Cursor from a previous call's after field.",
                },
            },
        },
        "required_scopes": ["read"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.search_users",
        "provider": "reddit",
        "description": "Search Reddit user profiles by name and description.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "q": {
                    "type": "string",
                    "description": "Search terms for user profiles.",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 25,
                    "description": "Maximum number of users to return.",
                },
                "after": {
                    "type": "string",
                    "description": "Cursor from a previous call's after field.",
                },
            },
            "required": ["q"],
        },
        "required_scopes": ["read"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.get_user_about",
        "provider": "reddit",
        "description": "Public profile and karma for any Reddit user.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "username": {
                    "type": "string",
                    "description": "Reddit username without the u/ prefix.",
                },
            },
            "required": ["username"],
        },
        "required_scopes": ["read"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.get_user_trophies",
        "provider": "reddit",
        "description": "Trophies awarded to any Reddit user.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "username": {
                    "type": "string",
                    "description": "Reddit username without the u/ prefix.",
                },
            },
            "required": ["username"],
        },
        "required_scopes": ["read"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.check_username_available",
        "provider": "reddit",
        "description": "Check whether a username is free to register on Reddit.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "username": {
                    "type": "string",
                    "maxLength": 20,
                    "description": "Username to check, without the u/ prefix.",
                },
            },
            "required": ["username"],
        },
        "required_scopes": ["read"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.list_duplicates",
        "provider": "reddit",
        "description": "List other submissions of the same link, including crossposts.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "post_id": {
                    "type": "string",
                    "description": "Base-36 post id without the t3_ prefix, from a post's id field.",
                },
                "crossposts_only": {
                    "type": "boolean",
                    "default": False,
                    "description": "Only return crossposts of the post.",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 25,
                    "description": "Maximum number of duplicates to return.",
                },
                "after": {
                    "type": "string",
                    "description": "Cursor from a previous call's after field.",
                },
            },
            "required": ["post_id"],
        },
        "required_scopes": ["read"],
        "scope_options": [],
    },
    # ---- Post management -------------------------------------------------
    {
        "capability_id": "reddit.crosspost",
        "provider": "reddit",
        "description": "Crosspost an existing post into another subreddit.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "subreddit": {
                    "type": "string",
                    "description": "Destination subreddit name without the r/ prefix.",
                    "x-enum-from": "reddit.list_subscribed_subs",
                    "x-enum-value-path": "$.subs[*].name",
                    "x-enum-label-path": "$.subs[*].display_name",
                },
                "crosspost_fullname": {
                    "type": "string",
                    "description": "Fullname (t3_<id>) of the post to crosspost, from a post's name field.",
                },
                "title": {
                    "type": "string",
                    "maxLength": 300,
                    "description": "Title for the crosspost.",
                },
                "nsfw": {
                    "type": "boolean",
                    "default": False,
                    "description": "Mark the crosspost as NSFW.",
                },
                "spoiler": {
                    "type": "boolean",
                    "default": False,
                    "description": "Mark the crosspost as a spoiler.",
                },
                "send_replies": {
                    "type": "boolean",
                    "default": True,
                    "description": "Send comment replies to the user's inbox.",
                },
                "flair_id": {
                    "type": "string",
                    "description": "Link flair template id, from list_link_flair.",
                },
            },
            "required": ["subreddit", "crosspost_fullname", "title"],
        },
        "required_scopes": ["submit"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.report",
        "provider": "reddit",
        "description": "Report a post, comment, or message to moderators or Reddit.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "thing_id": {
                    "type": "string",
                    "description": "Fullname (t1_, t3_, or t4_) of the item to report.",
                },
                "reason": {
                    "type": "string",
                    "maxLength": 100,
                    "description": "Short report reason shown to moderators.",
                },
                "rule_reason": {
                    "type": "string",
                    "maxLength": 100,
                    "description": "Subreddit rule broken, from get_subreddit_rules short_name.",
                },
                "site_reason": {
                    "type": "string",
                    "maxLength": 100,
                    "description": "Reddit site rule broken, from get_subreddit_rules site_rules.",
                },
                "other_reason": {
                    "type": "string",
                    "maxLength": 100,
                    "description": "Free text reason when no rule fits.",
                },
            },
            "required": ["thing_id"],
        },
        "required_scopes": ["report"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.set_send_replies",
        "provider": "reddit",
        "description": "Turn inbox replies on or off for the user's own post or comment.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "thing_id": {
                    "type": "string",
                    "description": "Fullname (t1_ or t3_) of the user's own post or comment.",
                },
                "enabled": {
                    "type": "boolean",
                    "description": "True to receive replies in the inbox, false to stop.",
                },
            },
            "required": ["thing_id", "enabled"],
        },
        "required_scopes": ["edit"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.set_nsfw",
        "provider": "reddit",
        "description": "Mark or unmark a post as NSFW (own post or as a moderator).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "thing_id": {
                    "type": "string",
                    "description": "Fullname (t3_<id>) of the post, from a post's name field.",
                },
                "nsfw": {
                    "type": "boolean",
                    "description": "True to mark NSFW, false to remove the mark.",
                },
            },
            "required": ["thing_id", "nsfw"],
        },
        "required_scopes": ["modposts"],
        "scope_options": [
            {
                "scope": "modposts",
                "label": "Change post labels and moderate posts",
                "capabilities": [
                    "reddit.set_nsfw",
                    "reddit.set_spoiler",
                    "reddit.approve",
                    "reddit.remove",
                    "reddit.set_ignore_reports",
                    "reddit.set_locked",
                    "reddit.distinguish",
                    "reddit.set_contest_mode",
                    "reddit.set_sticky",
                    "reddit.set_suggested_sort",
                    "reddit.show_comment",
                    "reddit.set_crowd_control_level",
                    "reddit.add_removal_reason",
                    "reddit.send_removal_message",
                    "reddit.set_reports_snoozed",
                    "reddit.create_collection",
                    "reddit.update_collection",
                    "reddit.delete_collection",
                    "reddit.add_collection_post",
                    "reddit.remove_collection_post",
                    "reddit.reorder_collection",
                ],
                "default": False,
            },
        ],
    },
    {
        "capability_id": "reddit.set_spoiler",
        "provider": "reddit",
        "description": "Mark or unmark a post as a spoiler (own post or as a moderator).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "thing_id": {
                    "type": "string",
                    "description": "Fullname (t3_<id>) of the post, from a post's name field.",
                },
                "spoiler": {
                    "type": "boolean",
                    "description": "True to mark as spoiler, false to remove the mark.",
                },
            },
            "required": ["thing_id", "spoiler"],
        },
        "required_scopes": ["modposts"],
        "scope_options": [],
    },
    # ---- Private message management --------------------------------------
    {
        "capability_id": "reddit.mark_unread",
        "provider": "reddit",
        "description": "Mark inbox items as unread.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "minItems": 1,
                    "description": "Fullnames of inbox items, from read_inbox.",
                },
            },
            "required": ["ids"],
        },
        "required_scopes": ["privatemessages"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.delete_message",
        "provider": "reddit",
        "description": "Delete a private message from the user's inbox.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "id": {
                    "type": "string",
                    "description": "Fullname (t4_<id>) of the message, from read_inbox.",
                    "x-enum-from": "reddit.read_inbox",
                    "x-enum-value-path": "$.items[*].name",
                    "x-enum-label-path": "$.items[*].subject",
                },
            },
            "required": ["id"],
        },
        "required_scopes": ["privatemessages"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.collapse_message",
        "provider": "reddit",
        "description": "Collapse or expand private messages in the inbox view.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "minItems": 1,
                    "description": "Fullnames (t4_<id>) of messages, from read_inbox.",
                },
                "uncollapse": {
                    "type": "boolean",
                    "default": False,
                    "description": "True to expand the messages instead of collapsing them.",
                },
            },
            "required": ["ids"],
        },
        "required_scopes": ["privatemessages"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.block_author",
        "provider": "reddit",
        "description": "Block the author of an inbox message or comment reply.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "id": {
                    "type": "string",
                    "description": "Fullname (t1_ or t4_) of the inbox item, from read_inbox.",
                    "x-enum-from": "reddit.read_inbox",
                    "x-enum-value-path": "$.items[*].name",
                    "x-enum-label-path": "$.items[*].author",
                },
            },
            "required": ["id"],
        },
        "required_scopes": ["privatemessages"],
        "scope_options": [],
    },
    # ---- Flair -----------------------------------------------------------
    {
        "capability_id": "reddit.list_link_flair",
        "provider": "reddit",
        "description": "List the post flair templates a subreddit offers.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "subreddit": {
                    "type": "string",
                    "description": "Subreddit name without the r/ prefix.",
                    "x-enum-from": "reddit.list_subscribed_subs",
                    "x-enum-value-path": "$.subs[*].name",
                    "x-enum-label-path": "$.subs[*].display_name",
                },
            },
            "required": ["subreddit"],
        },
        "required_scopes": ["flair"],
        "scope_options": [
            {
                "scope": "flair",
                "label": "Choose flair on your posts and profile",
                "capabilities": [
                    "reddit.list_link_flair",
                    "reddit.list_user_flair",
                    "reddit.select_flair",
                    "reddit.set_flair_enabled",
                    "reddit.get_flair_choices",
                    "reddit.update_flair_template",
                ],
                "default": False,
            },
        ],
    },
    {
        "capability_id": "reddit.list_user_flair",
        "provider": "reddit",
        "description": "List the user flair templates a subreddit offers.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "subreddit": {
                    "type": "string",
                    "description": "Subreddit name without the r/ prefix.",
                    "x-enum-from": "reddit.list_subscribed_subs",
                    "x-enum-value-path": "$.subs[*].name",
                    "x-enum-label-path": "$.subs[*].display_name",
                },
            },
            "required": ["subreddit"],
        },
        "required_scopes": ["flair"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.select_flair",
        "provider": "reddit",
        "description": "Set flair on the user's post or on the user in a subreddit.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "subreddit": {
                    "type": "string",
                    "description": "Subreddit name without the r/ prefix.",
                    "x-enum-from": "reddit.list_subscribed_subs",
                    "x-enum-value-path": "$.subs[*].name",
                    "x-enum-label-path": "$.subs[*].display_name",
                },
                "link": {
                    "type": "string",
                    "description": "Fullname (t3_<id>) of the post to flair. Set this or name.",
                },
                "name": {
                    "type": "string",
                    "description": "Username to flair, usually the signed-in user. Set this or link.",
                },
                "flair_template_id": {
                    "type": "string",
                    "description": "Flair template id, from list_link_flair or list_user_flair.",
                },
                "text": {
                    "type": "string",
                    "maxLength": 64,
                    "description": "Custom flair text when the template allows editing.",
                },
            },
            "required": ["subreddit"],
        },
        "required_scopes": ["flair"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.set_flair_enabled",
        "provider": "reddit",
        "description": "Show or hide the user's flair in a subreddit.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "subreddit": {
                    "type": "string",
                    "description": "Subreddit name without the r/ prefix.",
                    "x-enum-from": "reddit.list_subscribed_subs",
                    "x-enum-value-path": "$.subs[*].name",
                    "x-enum-label-path": "$.subs[*].display_name",
                },
                "enabled": {
                    "type": "boolean",
                    "description": "True to show the user's flair, false to hide it.",
                },
            },
            "required": ["subreddit", "enabled"],
        },
        "required_scopes": ["flair"],
        "scope_options": [],
    },
    # ---- Multireddits ----------------------------------------------------
    {
        "capability_id": "reddit.list_user_multis",
        "provider": "reddit",
        "description": "List the public multireddits of any user.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "username": {
                    "type": "string",
                    "description": "Reddit username without the u/ prefix.",
                },
            },
            "required": ["username"],
        },
        "required_scopes": ["read"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.get_multi",
        "provider": "reddit",
        "description": "Get a multireddit's settings and subreddit list.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "multipath": _MULTIPATH_PARAM,
            },
            "required": ["multipath"],
        },
        "required_scopes": ["read"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.read_multi",
        "provider": "reddit",
        "description": "Read posts from a multireddit.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "multipath": _MULTIPATH_PARAM,
                "sort": {
                    "type": "string",
                    "enum": ["hot", "new", "top", "rising", "controversial"],
                    "default": "hot",
                    "description": "Sort order for the posts.",
                },
                "time": {
                    "type": "string",
                    "enum": ["hour", "day", "week", "month", "year", "all"],
                    "description": "Time window, used with sort top or controversial.",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 25,
                    "description": "Maximum number of posts to return.",
                },
                "after": {
                    "type": "string",
                    "description": "Cursor from a previous call's after field.",
                },
            },
            "required": ["multipath"],
        },
        "required_scopes": ["read"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.create_multi",
        "provider": "reddit",
        "description": "Create a multireddit owned by the signed-in user.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "pattern": "^[A-Za-z0-9_]{1,50}$",
                    "description": "Short name used in the multireddit URL. Letters, digits, underscore.",
                },
                "display_name": {
                    "type": "string",
                    "maxLength": 50,
                    "description": "Title shown for the multireddit. Defaults to name.",
                },
                "description_md": {
                    "type": "string",
                    "description": "Markdown description of the multireddit.",
                },
                "visibility": {
                    "type": "string",
                    "enum": ["private", "public", "hidden"],
                    "default": "private",
                    "description": "Who can see the multireddit.",
                },
                "subreddits": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Subreddit names to include, without the r/ prefix.",
                },
            },
            "required": ["name"],
        },
        "required_scopes": ["subscribe", "identity"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.update_multi",
        "provider": "reddit",
        "description": "Change a multireddit's title, description, visibility, or subreddits.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "multipath": _MULTIPATH_PARAM,
                "display_name": {
                    "type": "string",
                    "maxLength": 50,
                    "description": "New title shown for the multireddit.",
                },
                "description_md": {
                    "type": "string",
                    "description": "New Markdown description of the multireddit.",
                },
                "visibility": {
                    "type": "string",
                    "enum": ["private", "public", "hidden"],
                    "description": "Who can see the multireddit.",
                },
                "subreddits": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Full replacement list of subreddit names.",
                },
            },
            "required": ["multipath"],
        },
        "required_scopes": ["subscribe"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.delete_multi",
        "provider": "reddit",
        "description": "Delete a multireddit owned by the signed-in user.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "multipath": _MULTIPATH_PARAM,
            },
            "required": ["multipath"],
        },
        "required_scopes": ["subscribe"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.add_multi_subreddit",
        "provider": "reddit",
        "description": "Add a subreddit to a multireddit.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "multipath": _MULTIPATH_PARAM,
                "subreddit": {
                    "type": "string",
                    "description": "Subreddit name to add, without the r/ prefix.",
                },
            },
            "required": ["multipath", "subreddit"],
        },
        "required_scopes": ["subscribe"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.remove_multi_subreddit",
        "provider": "reddit",
        "description": "Remove a subreddit from a multireddit.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "multipath": _MULTIPATH_PARAM,
                "subreddit": {
                    "type": "string",
                    "description": "Subreddit name to remove, from get_multi subreddits.",
                },
            },
            "required": ["multipath", "subreddit"],
        },
        "required_scopes": ["subscribe"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.copy_multi",
        "provider": "reddit",
        "description": "Copy any multireddit into a new one owned by the signed-in user.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "multipath": {
                    "type": "string",
                    "description": "Source path like user/alice/m/hobbies, from list_user_multis.",
                },
                "name": {
                    "type": "string",
                    "pattern": "^[A-Za-z0-9_]{1,50}$",
                    "description": "Short name for the copy. Letters, digits, underscore.",
                },
                "display_name": {
                    "type": "string",
                    "maxLength": 50,
                    "description": "Title shown for the copy. Defaults to name.",
                },
                "description_md": {
                    "type": "string",
                    "description": "Markdown description for the copy.",
                },
            },
            "required": ["multipath", "name"],
        },
        "required_scopes": ["subscribe", "identity"],
        "scope_options": [],
    },
    # ---- Wiki ------------------------------------------------------------
    {
        "capability_id": "reddit.list_wiki_pages",
        "provider": "reddit",
        "description": "List the wiki pages in a subreddit.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "subreddit": {
                    "type": "string",
                    "description": "Subreddit name without the r/ prefix.",
                    "x-enum-from": "reddit.list_subscribed_subs",
                    "x-enum-value-path": "$.subs[*].name",
                    "x-enum-label-path": "$.subs[*].display_name",
                },
            },
            "required": ["subreddit"],
        },
        "required_scopes": ["wikiread"],
        "scope_options": [
            {
                "scope": "wikiread",
                "label": "Read subreddit wiki pages",
                "capabilities": [
                    "reddit.list_wiki_pages",
                    "reddit.read_wiki_page",
                    "reddit.list_wiki_revisions",
                    "reddit.list_wiki_discussions",
                ],
                "default": False,
            },
        ],
    },
    {
        "capability_id": "reddit.read_wiki_page",
        "provider": "reddit",
        "description": "Read the Markdown content of a subreddit wiki page.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "subreddit": {
                    "type": "string",
                    "description": "Subreddit name without the r/ prefix.",
                },
                "page": {
                    "type": "string",
                    "description": "Wiki page name such as index or faq/rules, from list_wiki_pages.",
                },
                "revision": {
                    "type": "string",
                    "description": "Revision id to read instead of the latest, from list_wiki_revisions.",
                },
            },
            "required": ["subreddit", "page"],
        },
        "required_scopes": ["wikiread"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.list_wiki_revisions",
        "provider": "reddit",
        "description": "List recent wiki revisions for a subreddit or a single page.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "subreddit": {
                    "type": "string",
                    "description": "Subreddit name without the r/ prefix.",
                },
                "page": {
                    "type": "string",
                    "description": "Limit to one wiki page, from list_wiki_pages. Omit for all pages.",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 25,
                    "description": "Maximum number of revisions to return.",
                },
                "after": {
                    "type": "string",
                    "description": "Cursor from a previous call's after field.",
                },
            },
            "required": ["subreddit"],
        },
        "required_scopes": ["wikiread"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.edit_wiki_page",
        "provider": "reddit",
        "description": "Create or replace the content of a subreddit wiki page.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "subreddit": {
                    "type": "string",
                    "description": "Subreddit name without the r/ prefix.",
                },
                "page": {
                    "type": "string",
                    "description": "Wiki page name such as index or faq/rules, from list_wiki_pages.",
                },
                "content": {
                    "type": "string",
                    "description": "Full new Markdown content for the page.",
                },
                "reason": {
                    "type": "string",
                    "maxLength": 256,
                    "description": "Edit summary shown in the revision history.",
                },
                "previous": {
                    "type": "string",
                    "description": "Revision id this edit is based on, from read_wiki_page, to avoid conflicts.",
                },
            },
            "required": ["subreddit", "page", "content"],
        },
        "required_scopes": ["wikiedit"],
        "scope_options": [
            {
                "scope": "wikiedit",
                "label": "Edit subreddit wiki pages",
                "capabilities": ["reddit.edit_wiki_page"],
                "default": False,
            },
        ],
    },
    # ---- Account extras --------------------------------------------------
    {
        "capability_id": "reddit.set_prefs",
        "provider": "reddit",
        "description": "Change the user's Reddit preferences. Only the fields given are changed.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "lang": {
                    "type": "string",
                    "description": "Interface language code such as en or de.",
                },
                "over_18": {"type": "boolean", "description": "Allow NSFW content."},
                "search_include_over_18": {
                    "type": "boolean",
                    "description": "Include NSFW results in search.",
                },
                "label_nsfw": {
                    "type": "boolean",
                    "description": "Blur and label NSFW media.",
                },
                "show_link_flair": {
                    "type": "boolean",
                    "description": "Show post flair.",
                },
                "show_flair": {"type": "boolean", "description": "Show user flair."},
                "threaded_messages": {
                    "type": "boolean",
                    "description": "Show private messages as threads.",
                },
                "collapse_read_messages": {
                    "type": "boolean",
                    "description": "Collapse messages after reading them.",
                },
                "mark_messages_read": {
                    "type": "boolean",
                    "description": "Mark messages read when the inbox is opened.",
                },
                "email_messages": {
                    "type": "boolean",
                    "description": "Email the user about new private messages.",
                },
                "email_comment_reply": {
                    "type": "boolean",
                    "description": "Email the user about comment replies.",
                },
                "email_post_reply": {
                    "type": "boolean",
                    "description": "Email the user about post replies.",
                },
                "email_username_mention": {
                    "type": "boolean",
                    "description": "Email the user about username mentions.",
                },
                "email_digests": {
                    "type": "boolean",
                    "description": "Send digest emails.",
                },
                "enable_followers": {
                    "type": "boolean",
                    "description": "Let other users follow this account.",
                },
                "public_votes": {
                    "type": "boolean",
                    "description": "Make the user's votes public.",
                },
                "hide_from_robots": {
                    "type": "boolean",
                    "description": "Ask search engines not to index the profile.",
                },
                "show_presence": {
                    "type": "boolean",
                    "description": "Show the user as online.",
                },
                "accept_pms": {
                    "type": "string",
                    "enum": ["everyone", "whitelisted"],
                    "description": "Who may send private messages.",
                },
                "activity_relevant_ads": {
                    "type": "boolean",
                    "description": "Allow ads based on Reddit activity.",
                },
                "third_party_data_personalized_ads": {
                    "type": "boolean",
                    "description": "Allow ads based on partner data.",
                },
                "media": {
                    "type": "string",
                    "enum": ["on", "off", "subreddit"],
                    "description": "When to show thumbnails.",
                },
                "media_preview": {
                    "type": "string",
                    "enum": ["on", "off", "subreddit"],
                    "description": "When to expand media previews.",
                },
                "nightmode": {"type": "boolean", "description": "Use the dark theme."},
                "default_comment_sort": {
                    "type": "string",
                    "enum": [
                        "confidence",
                        "top",
                        "new",
                        "controversial",
                        "old",
                        "random",
                        "qa",
                        "live",
                    ],
                    "description": "Default comment sort order.",
                },
                "min_comment_score": {
                    "type": "integer",
                    "minimum": -100,
                    "maximum": 100,
                    "description": "Hide comments scored below this.",
                },
                "min_link_score": {
                    "type": "integer",
                    "minimum": -100,
                    "maximum": 100,
                    "description": "Hide posts scored below this.",
                },
                "num_comments": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 500,
                    "description": "Number of comments to show by default.",
                },
                "numsites": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "description": "Number of posts per listing page.",
                },
                "ignore_suggested_sort": {
                    "type": "boolean",
                    "description": "Ignore a subreddit's suggested comment sort.",
                },
                "video_autoplay": {
                    "type": "boolean",
                    "description": "Autoplay videos.",
                },
                "show_trending": {
                    "type": "boolean",
                    "description": "Show trending subreddits.",
                },
                "feed_recommendations_enabled": {
                    "type": "boolean",
                    "description": "Show recommended posts in the home feed.",
                },
            },
        },
        "required_scopes": ["account"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.unblock_user",
        "provider": "reddit",
        "description": "Unblock a user the signed-in user has blocked.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "username": {
                    "type": "string",
                    "description": "Username to unblock, from list_blocked.",
                    "x-enum-from": "reddit.list_blocked",
                    "x-enum-value-path": "$.users[*].name",
                    "x-enum-label-path": "$.users[*].name",
                },
            },
            "required": ["username"],
        },
        "required_scopes": ["privatemessages", "identity"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.unblock_subreddit",
        "provider": "reddit",
        "description": "Allow messages from a subreddit whose messages the user blocked.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"subreddit": _SUBREDDIT_PARAM},
            "required": ["subreddit"],
        },
        "required_scopes": ["privatemessages", "read"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.list_saved_categories",
        "provider": "reddit",
        "description": "List the user's saved item categories (Reddit Premium only).",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["save"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.set_quarantine_optin",
        "provider": "reddit",
        "description": "Opt in to or out of viewing a quarantined subreddit.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "subreddit": {
                    "type": "string",
                    "description": "Quarantined subreddit name without the r/ prefix.",
                },
                "opt_in": {
                    "type": "boolean",
                    "description": "True to opt in, false to opt out.",
                },
            },
            "required": ["subreddit", "opt_in"],
        },
        "required_scopes": ["subscribe"],
        "scope_options": [],
    },
    # ---- Browse extras ---------------------------------------------------
    {
        "capability_id": "reddit.list_domain",
        "provider": "reddit",
        "description": "List posts that link to a given website domain.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "domain": {
                    "type": "string",
                    "description": "Website domain such as example.com.",
                },
                "sort": {
                    "type": "string",
                    "enum": ["hot", "new", "top", "rising", "controversial"],
                    "default": "hot",
                    "description": "Sort order for the posts.",
                },
                "time": {
                    "type": "string",
                    "enum": ["hour", "day", "week", "month", "year", "all"],
                    "description": "Time window, used with sort top or controversial.",
                },
                "limit": _LIMIT_PARAM,
                "after": _AFTER_PARAM,
            },
            "required": ["domain"],
        },
        "required_scopes": ["read"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.list_user_moderated_subreddits",
        "provider": "reddit",
        "description": "List the subreddits a user moderates.",
        "parameter_schema": {
            "type": "object",
            "properties": {"username": _USERNAME_PARAM},
            "required": ["username"],
        },
        "required_scopes": ["read"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.get_sticky",
        "provider": "reddit",
        "description": "Get the id of a subreddit's pinned post in slot 1 or 2.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "subreddit": _SUBREDDIT_PARAM,
                "slot": {
                    "type": "integer",
                    "enum": [1, 2],
                    "default": 1,
                    "description": "Which pinned slot to read.",
                },
            },
            "required": ["subreddit"],
        },
        "required_scopes": ["read"],
        "scope_options": [],
    },
    # ---- Moderation: posts and comments ----------------------------------
    {
        "capability_id": "reddit.approve",
        "provider": "reddit",
        "description": "Approve a post or comment as a moderator.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"thing_id": _THING_PARAM},
            "required": ["thing_id"],
        },
        "required_scopes": ["modposts"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.remove",
        "provider": "reddit",
        "description": "Remove a post or comment as a moderator, optionally as spam.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "thing_id": _THING_PARAM,
                "spam": {
                    "type": "boolean",
                    "default": False,
                    "description": "Also mark the item as spam to train the filter.",
                },
            },
            "required": ["thing_id"],
        },
        "required_scopes": ["modposts"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.set_ignore_reports",
        "provider": "reddit",
        "description": "Ignore or stop ignoring future reports on a post or comment.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "thing_id": _THING_PARAM,
                "ignore": {
                    "type": "boolean",
                    "description": "True to ignore reports, false to see them again.",
                },
            },
            "required": ["thing_id", "ignore"],
        },
        "required_scopes": ["modposts"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.set_locked",
        "provider": "reddit",
        "description": "Lock or unlock a post or comment so no one can reply.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "thing_id": _THING_PARAM,
                "locked": {
                    "type": "boolean",
                    "description": "True to lock, false to unlock.",
                },
            },
            "required": ["thing_id", "locked"],
        },
        "required_scopes": ["modposts"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.distinguish",
        "provider": "reddit",
        "description": "Mark a post or comment as a moderator post, or clear the mark.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "thing_id": _THING_PARAM,
                "how": {
                    "type": "string",
                    "enum": ["yes", "no", "admin", "special"],
                    "default": "yes",
                    "description": "yes adds the mod mark, no removes it.",
                },
                "sticky": {
                    "type": "boolean",
                    "default": False,
                    "description": "Pin a top level comment to the top of the thread.",
                },
            },
            "required": ["thing_id"],
        },
        "required_scopes": ["modposts"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.set_contest_mode",
        "provider": "reddit",
        "description": "Turn contest mode on or off for a post.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "thing_id": {
                    "type": "string",
                    "description": "Fullname (t3_<id>) of the post, from a post's name field.",
                },
                "enabled": {
                    "type": "boolean",
                    "description": "True to enable contest mode, false to disable it.",
                },
            },
            "required": ["thing_id", "enabled"],
        },
        "required_scopes": ["modposts"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.set_sticky",
        "provider": "reddit",
        "description": "Pin or unpin a post at the top of its subreddit or the user's profile.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "thing_id": {
                    "type": "string",
                    "description": "Fullname (t3_<id>) of the post, from a post's name field.",
                },
                "sticky": {
                    "type": "boolean",
                    "description": "True to pin, false to unpin.",
                },
                "slot": {
                    "type": "integer",
                    "enum": [1, 2],
                    "description": "Pinned slot to use. Omit to use the bottom slot.",
                },
                "to_profile": {
                    "type": "boolean",
                    "default": False,
                    "description": "Pin to the user's profile instead of the subreddit.",
                },
            },
            "required": ["thing_id", "sticky"],
        },
        "required_scopes": ["modposts"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.set_suggested_sort",
        "provider": "reddit",
        "description": "Set or clear the suggested comment sort for a post.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "thing_id": {
                    "type": "string",
                    "description": "Fullname (t3_<id>) of the post, from a post's name field.",
                },
                "sort": {
                    "type": "string",
                    "enum": [
                        "confidence",
                        "top",
                        "new",
                        "controversial",
                        "old",
                        "random",
                        "qa",
                        "live",
                        "blank",
                    ],
                    "default": "blank",
                    "description": "Suggested sort. blank clears it.",
                },
            },
            "required": ["thing_id"],
        },
        "required_scopes": ["modposts"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.show_comment",
        "provider": "reddit",
        "description": "Show a comment that the crowd control filter collapsed.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "thing_id": {
                    "type": "string",
                    "description": "Fullname (t1_<id>) of the comment, from its name field.",
                },
            },
            "required": ["thing_id"],
        },
        "required_scopes": ["modposts"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.set_crowd_control_level",
        "provider": "reddit",
        "description": "Set the crowd control level on a post.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "thing_id": {
                    "type": "string",
                    "description": "Fullname (t3_<id>) of the post, from a post's name field.",
                },
                "level": {
                    "type": "integer",
                    "enum": [0, 1, 2, 3],
                    "description": "0 is off, 3 is the strictest level.",
                },
            },
            "required": ["thing_id", "level"],
        },
        "required_scopes": ["modposts"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.add_removal_reason",
        "provider": "reddit",
        "description": "Attach a removal reason or mod note to removed posts or comments.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "item_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "minItems": 1,
                    "description": "Fullnames (t1_ or t3_) of removed items.",
                },
                "reason_id": {
                    "type": "string",
                    "description": "Removal reason id, from list_removal_reasons.",
                },
                "mod_note": {
                    "type": "string",
                    "maxLength": 100,
                    "description": "Short note visible only to moderators.",
                },
            },
            "required": ["item_ids"],
        },
        "required_scopes": ["modposts"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.send_removal_message",
        "provider": "reddit",
        "description": "Tell the author why their post or comment was removed.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "thing_id": _THING_PARAM,
                "message": {
                    "type": "string",
                    "description": "Markdown text of the removal message.",
                },
                "title": {
                    "type": "string",
                    "maxLength": 50,
                    "description": "Subject line for private removal messages.",
                },
                "type": {
                    "type": "string",
                    "enum": [
                        "public",
                        "private",
                        "private_exposed",
                        "public_as_subreddit",
                    ],
                    "default": "public",
                    "description": "public replies in the thread, private sends modmail.",
                },
            },
            "required": ["thing_id", "message"],
        },
        "required_scopes": ["modposts"],
        "scope_options": [],
    },
    # ---- Moderation: queues and log --------------------------------------
    {
        "capability_id": "reddit.list_mod_queue",
        "provider": "reddit",
        "description": "List items in a moderation queue such as reports or spam.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "subreddit": {
                    **_MOD_SUBREDDIT_PARAM,
                    "description": "Subreddit the user moderates, or mod for all of them.",
                },
                "where": {
                    "type": "string",
                    "enum": ["modqueue", "reports", "spam", "unmoderated", "edited"],
                    "default": "modqueue",
                    "description": "Which queue to read.",
                },
                "only": {
                    "type": "string",
                    "enum": ["links", "comments"],
                    "description": "Only return posts or only comments.",
                },
                "limit": _LIMIT_PARAM,
                "after": _AFTER_PARAM,
            },
            "required": ["subreddit"],
        },
        "required_scopes": ["read"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.list_mod_log",
        "provider": "reddit",
        "description": "List recent moderator actions in a subreddit.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "subreddit": {
                    **_MOD_SUBREDDIT_PARAM,
                    "description": "Subreddit the user moderates, or mod for all of them.",
                },
                "type": {
                    "type": "string",
                    "description": "Only this action type, such as removelink or banuser.",
                },
                "mod": {
                    "type": "string",
                    "description": "Only actions by this moderator username.",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 500,
                    "default": 25,
                    "description": "Maximum number of actions to return.",
                },
                "after": _AFTER_PARAM,
            },
            "required": ["subreddit"],
        },
        "required_scopes": ["modlog"],
        "scope_options": [
            {
                "scope": "modlog",
                "label": "Read the moderation log of subreddits you moderate",
                "capabilities": ["reddit.list_mod_log"],
                "default": False,
            },
        ],
    },
    # ---- Moderation: members ---------------------------------------------
    {
        "capability_id": "reddit.list_subreddit_members",
        "provider": "reddit",
        "description": "List a subreddit's moderators, approved users, banned, or muted users.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "subreddit": _SUBREDDIT_PARAM,
                "where": {
                    "type": "string",
                    "enum": [
                        "moderators",
                        "contributors",
                        "banned",
                        "muted",
                        "wikibanned",
                        "wikicontributors",
                    ],
                    "default": "moderators",
                    "description": "Which member list to read.",
                },
                "username": {
                    "type": "string",
                    "description": "Only return this username, to check membership.",
                },
                "limit": _LIMIT_PARAM,
                "after": _AFTER_PARAM,
            },
            "required": ["subreddit"],
        },
        "required_scopes": ["read"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.ban_user",
        "provider": "reddit",
        "description": "Ban a user from a subreddit the signed-in user moderates.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "subreddit": _MOD_SUBREDDIT_PARAM,
                "username": _USERNAME_PARAM,
                "duration": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 999,
                    "description": "Ban length in days. Omit for a permanent ban.",
                },
                "ban_reason": {
                    "type": "string",
                    "maxLength": 100,
                    "description": "Reason shown to moderators in the ban list.",
                },
                "ban_message": {
                    "type": "string",
                    "description": "Markdown message sent to the banned user.",
                },
                "note": {
                    "type": "string",
                    "maxLength": 300,
                    "description": "Private note for moderators.",
                },
                "ban_context": {
                    "type": "string",
                    "description": "Fullname of the post or comment that led to the ban.",
                },
            },
            "required": ["subreddit", "username"],
        },
        "required_scopes": ["modcontributors"],
        "scope_options": [
            {
                "scope": "modcontributors",
                "label": "Ban, mute, and approve users in subreddits you moderate",
                "capabilities": [
                    "reddit.ban_user",
                    "reddit.unban_user",
                    "reddit.mute_user",
                    "reddit.unmute_user",
                    "reddit.add_contributor",
                    "reddit.remove_contributor",
                    "reddit.ban_wiki_user",
                    "reddit.unban_wiki_user",
                    "reddit.add_wiki_contributor",
                    "reddit.remove_wiki_contributor",
                    "reddit.mute_message_author",
                ],
                "default": False,
            },
        ],
    },
    {
        "capability_id": "reddit.unban_user",
        "provider": "reddit",
        "description": "Lift a user's ban from a subreddit.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "subreddit": _MOD_SUBREDDIT_PARAM,
                "username": {
                    "type": "string",
                    "description": "Banned username, from list_subreddit_members with where=banned.",
                },
            },
            "required": ["subreddit", "username"],
        },
        "required_scopes": ["modcontributors"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.mute_user",
        "provider": "reddit",
        "description": "Mute a user so they cannot send modmail to the subreddit.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "subreddit": _MOD_SUBREDDIT_PARAM,
                "username": _USERNAME_PARAM,
                "note": {
                    "type": "string",
                    "maxLength": 300,
                    "description": "Private note for moderators.",
                },
            },
            "required": ["subreddit", "username"],
        },
        "required_scopes": ["modcontributors"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.unmute_user",
        "provider": "reddit",
        "description": "Unmute a user in a subreddit's modmail.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "subreddit": _MOD_SUBREDDIT_PARAM,
                "username": {
                    "type": "string",
                    "description": "Muted username, from list_subreddit_members with where=muted.",
                },
            },
            "required": ["subreddit", "username"],
        },
        "required_scopes": ["modcontributors"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.add_contributor",
        "provider": "reddit",
        "description": "Add a user as an approved user of a subreddit.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "subreddit": _MOD_SUBREDDIT_PARAM,
                "username": _USERNAME_PARAM,
            },
            "required": ["subreddit", "username"],
        },
        "required_scopes": ["modcontributors"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.remove_contributor",
        "provider": "reddit",
        "description": "Remove a user from a subreddit's approved users.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "subreddit": _MOD_SUBREDDIT_PARAM,
                "username": {
                    "type": "string",
                    "description": "Approved username, from list_subreddit_members with where=contributors.",
                },
            },
            "required": ["subreddit", "username"],
        },
        "required_scopes": ["modcontributors"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.ban_wiki_user",
        "provider": "reddit",
        "description": "Ban a user from editing a subreddit's wiki.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "subreddit": _MOD_SUBREDDIT_PARAM,
                "username": _USERNAME_PARAM,
                "duration": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 999,
                    "description": "Ban length in days. Omit for a permanent ban.",
                },
                "note": {
                    "type": "string",
                    "maxLength": 300,
                    "description": "Private note for moderators.",
                },
            },
            "required": ["subreddit", "username"],
        },
        "required_scopes": ["modcontributors", "modwiki"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.unban_wiki_user",
        "provider": "reddit",
        "description": "Lift a user's wiki ban in a subreddit.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "subreddit": _MOD_SUBREDDIT_PARAM,
                "username": {
                    "type": "string",
                    "description": "Wiki banned username, from list_subreddit_members.",
                },
            },
            "required": ["subreddit", "username"],
        },
        "required_scopes": ["modcontributors", "modwiki"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.add_wiki_contributor",
        "provider": "reddit",
        "description": "Let a user edit a subreddit's wiki.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "subreddit": _MOD_SUBREDDIT_PARAM,
                "username": _USERNAME_PARAM,
            },
            "required": ["subreddit", "username"],
        },
        "required_scopes": ["modcontributors", "modwiki"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.remove_wiki_contributor",
        "provider": "reddit",
        "description": "Remove a user from a subreddit's wiki contributors.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "subreddit": _MOD_SUBREDDIT_PARAM,
                "username": {
                    "type": "string",
                    "description": "Wiki contributor username, from list_subreddit_members.",
                },
            },
            "required": ["subreddit", "username"],
        },
        "required_scopes": ["modcontributors", "modwiki"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.invite_moderator",
        "provider": "reddit",
        "description": "Invite a user to moderate a subreddit.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "subreddit": _MOD_SUBREDDIT_PARAM,
                "username": _USERNAME_PARAM,
                "permissions": _MOD_PERMISSIONS_PARAM,
            },
            "required": ["subreddit", "username"],
        },
        "required_scopes": ["modothers"],
        "scope_options": [
            {
                "scope": "modothers",
                "label": "Invite and remove other moderators",
                "capabilities": [
                    "reddit.invite_moderator",
                    "reddit.revoke_moderator_invite",
                    "reddit.remove_moderator",
                    "reddit.set_moderator_permissions",
                    "reddit.list_moderator_invites",
                ],
                "default": False,
            },
        ],
    },
    {
        "capability_id": "reddit.revoke_moderator_invite",
        "provider": "reddit",
        "description": "Cancel a pending moderator invite.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "subreddit": _MOD_SUBREDDIT_PARAM,
                "username": {
                    "type": "string",
                    "description": "Invited username, from list_moderator_invites.",
                },
            },
            "required": ["subreddit", "username"],
        },
        "required_scopes": ["modothers"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.remove_moderator",
        "provider": "reddit",
        "description": "Remove a moderator from a subreddit.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "subreddit": _MOD_SUBREDDIT_PARAM,
                "username": {
                    "type": "string",
                    "description": "Moderator username, from list_subreddit_members.",
                },
            },
            "required": ["subreddit", "username"],
        },
        "required_scopes": ["modothers"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.set_moderator_permissions",
        "provider": "reddit",
        "description": "Change the permissions of a moderator or a pending invite.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "subreddit": _MOD_SUBREDDIT_PARAM,
                "username": {
                    "type": "string",
                    "description": "Moderator username, from list_subreddit_members.",
                },
                "permissions": _MOD_PERMISSIONS_PARAM,
                "invite": {
                    "type": "boolean",
                    "default": False,
                    "description": "True to change a pending invite instead.",
                },
            },
            "required": ["subreddit", "username"],
        },
        "required_scopes": ["modothers"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.list_moderator_invites",
        "provider": "reddit",
        "description": "List pending moderator invites for a subreddit.",
        "parameter_schema": {
            "type": "object",
            "properties": {"subreddit": _MOD_SUBREDDIT_PARAM, "after": _AFTER_PARAM},
            "required": ["subreddit"],
        },
        "required_scopes": ["modothers"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.accept_moderator_invite",
        "provider": "reddit",
        "description": "Accept an invite to moderate a subreddit.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "subreddit": {
                    "type": "string",
                    "description": "Subreddit from the invite message, without the r/ prefix.",
                },
            },
            "required": ["subreddit"],
        },
        "required_scopes": ["modself"],
        "scope_options": [
            {
                "scope": "modself",
                "label": "Accept mod invites and step down as moderator",
                "capabilities": [
                    "reddit.accept_moderator_invite",
                    "reddit.leave_moderator",
                    "reddit.leave_contributor",
                ],
                "default": False,
            },
        ],
    },
    {
        "capability_id": "reddit.leave_moderator",
        "provider": "reddit",
        "description": "Step down as a moderator of a subreddit.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"subreddit": _MOD_SUBREDDIT_PARAM},
            "required": ["subreddit"],
        },
        "required_scopes": ["modself", "read"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.leave_contributor",
        "provider": "reddit",
        "description": "Stop being an approved user of a subreddit.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "subreddit": {
                    **_MOD_SUBREDDIT_PARAM,
                    "description": "Subreddit where the user is approved, from list_my_subreddits.",
                },
            },
            "required": ["subreddit"],
        },
        "required_scopes": ["modself", "read"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.mute_message_author",
        "provider": "reddit",
        "description": "Mute or unmute the author of a message sent to a subreddit.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "id": {
                    "type": "string",
                    "description": "Fullname (t4_<id>) of the message, from read_inbox.",
                },
                "unmute": {
                    "type": "boolean",
                    "default": False,
                    "description": "True to unmute instead of mute.",
                },
            },
            "required": ["id"],
        },
        "required_scopes": ["modcontributors"],
        "scope_options": [],
    },
    # ---- Moderation: subreddit settings ----------------------------------
    {
        "capability_id": "reddit.get_subreddit_settings",
        "provider": "reddit",
        "description": "Read a subreddit's moderator settings.",
        "parameter_schema": {
            "type": "object",
            "properties": {"subreddit": _MOD_SUBREDDIT_PARAM},
            "required": ["subreddit"],
        },
        "required_scopes": ["modconfig"],
        "scope_options": [
            {
                "scope": "modconfig",
                "label": "Manage settings, rules, and styles of subreddits you moderate",
                "capabilities": [
                    "reddit.get_subreddit_settings",
                    "reddit.update_subreddit_settings",
                    "reddit.add_subreddit_rule",
                    "reddit.update_subreddit_rule",
                    "reddit.remove_subreddit_rule",
                    "reddit.reorder_subreddit_rules",
                    "reddit.list_removal_reasons",
                    "reddit.create_removal_reason",
                    "reddit.update_removal_reason",
                    "reddit.delete_removal_reason",
                    "reddit.get_traffic",
                    "reddit.get_stylesheet",
                    "reddit.update_stylesheet",
                    "reddit.delete_subreddit_image",
                ],
                "default": False,
            },
        ],
    },
    {
        "capability_id": "reddit.update_subreddit_settings",
        "provider": "reddit",
        "description": "Change a subreddit's settings. Fields not given keep their current value.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "subreddit": _MOD_SUBREDDIT_PARAM,
                "title": {
                    "type": "string",
                    "maxLength": 100,
                    "description": "Subreddit title.",
                },
                "public_description": {
                    "type": "string",
                    "maxLength": 500,
                    "description": "Short description shown in search and sidebars.",
                },
                "description": {"type": "string", "description": "Sidebar Markdown."},
                "submit_text": {
                    "type": "string",
                    "description": "Markdown shown on the submit page.",
                },
                "subreddit_type": {
                    "type": "string",
                    "enum": [
                        "public",
                        "restricted",
                        "private",
                        "archived",
                        "employees_only",
                        "gold_only",
                        "gold_restricted",
                    ],
                    "description": "Who can view and post.",
                },
                "content_options": {
                    "type": "string",
                    "enum": ["any", "link", "self"],
                    "description": "Which post kinds are allowed.",
                },
                "over_18": {
                    "type": "boolean",
                    "description": "Mark the subreddit NSFW.",
                },
                "spoilers_enabled": {
                    "type": "boolean",
                    "description": "Allow spoiler tags.",
                },
                "allow_images": {
                    "type": "boolean",
                    "description": "Allow image posts.",
                },
                "allow_videos": {
                    "type": "boolean",
                    "description": "Allow video posts.",
                },
                "allow_polls": {"type": "boolean", "description": "Allow poll posts."},
                "show_media": {"type": "boolean", "description": "Show thumbnails."},
                "show_media_preview": {
                    "type": "boolean",
                    "description": "Expand media previews.",
                },
                "collapse_deleted_comments": {
                    "type": "boolean",
                    "description": "Collapse deleted and removed comments.",
                },
                "comment_score_hide_mins": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": 1440,
                    "description": "Minutes to hide comment scores.",
                },
                "wiki_edit_mode": {
                    "type": "string",
                    "enum": ["disabled", "modonly", "anyone"],
                    "description": "Who can edit the wiki.",
                },
                "wiki_edit_karma": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "Karma needed to edit the wiki.",
                },
                "wiki_edit_age": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "Account age in days needed to edit the wiki.",
                },
                "spam_links": {
                    "type": "string",
                    "enum": ["low", "high", "all"],
                    "description": "Spam filter strength for link posts.",
                },
                "spam_selfposts": {
                    "type": "string",
                    "enum": ["low", "high", "all"],
                    "description": "Spam filter strength for text posts.",
                },
                "spam_comments": {
                    "type": "string",
                    "enum": ["low", "high", "all"],
                    "description": "Spam filter strength for comments.",
                },
                "exclude_banned_modqueue": {
                    "type": "boolean",
                    "description": "Keep banned users' items out of the mod queue.",
                },
                "submit_link_label": {
                    "type": "string",
                    "maxLength": 60,
                    "description": "Label of the submit link button.",
                },
                "submit_text_label": {
                    "type": "string",
                    "maxLength": 60,
                    "description": "Label of the submit text button.",
                },
                "suggested_comment_sort": {
                    "type": "string",
                    "enum": [
                        "confidence",
                        "top",
                        "new",
                        "controversial",
                        "old",
                        "random",
                        "qa",
                        "live",
                    ],
                    "description": "Default comment sort for the subreddit.",
                },
                "header_hover_text": {
                    "type": "string",
                    "maxLength": 500,
                    "description": "Old Reddit header hover text.",
                },
                "language": {
                    "type": "string",
                    "description": "Primary language code such as en.",
                },
                "allow_discovery": {
                    "type": "boolean",
                    "description": "Allow the subreddit in recommendations.",
                },
                "welcome_message_enabled": {
                    "type": "boolean",
                    "description": "Send a welcome message to new members.",
                },
                "welcome_message_text": {
                    "type": "string",
                    "description": "Markdown welcome message for new members.",
                },
            },
            "required": ["subreddit"],
        },
        "required_scopes": ["modconfig"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.add_subreddit_rule",
        "provider": "reddit",
        "description": "Add a rule to a subreddit.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "subreddit": _MOD_SUBREDDIT_PARAM,
                "short_name": {
                    "type": "string",
                    "maxLength": 100,
                    "description": "Rule name shown in the rules list.",
                },
                "kind": {
                    "type": "string",
                    "enum": ["link", "comment", "all"],
                    "default": "all",
                    "description": "Whether the rule covers posts, comments, or both.",
                },
                "description": {
                    "type": "string",
                    "maxLength": 500,
                    "description": "Markdown description of the rule.",
                },
                "violation_reason": {
                    "type": "string",
                    "maxLength": 100,
                    "description": "Report reason text. Defaults to short_name.",
                },
            },
            "required": ["subreddit", "short_name"],
        },
        "required_scopes": ["modconfig"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.update_subreddit_rule",
        "provider": "reddit",
        "description": "Change a subreddit rule. Fields not given keep their current value.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "subreddit": _MOD_SUBREDDIT_PARAM,
                "old_short_name": {
                    "type": "string",
                    "description": "Current rule name, from get_subreddit_rules short_name.",
                },
                "short_name": {
                    "type": "string",
                    "maxLength": 100,
                    "description": "New rule name.",
                },
                "kind": {
                    "type": "string",
                    "enum": ["link", "comment", "all"],
                    "description": "Whether the rule covers posts, comments, or both.",
                },
                "description": {
                    "type": "string",
                    "maxLength": 500,
                    "description": "New Markdown description of the rule.",
                },
                "violation_reason": {
                    "type": "string",
                    "maxLength": 100,
                    "description": "New report reason text.",
                },
            },
            "required": ["subreddit", "old_short_name"],
        },
        "required_scopes": ["modconfig", "read"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.remove_subreddit_rule",
        "provider": "reddit",
        "description": "Delete a subreddit rule.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "subreddit": _MOD_SUBREDDIT_PARAM,
                "short_name": {
                    "type": "string",
                    "description": "Rule name, from get_subreddit_rules short_name.",
                },
            },
            "required": ["subreddit", "short_name"],
        },
        "required_scopes": ["modconfig"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.reorder_subreddit_rules",
        "provider": "reddit",
        "description": "Set the display order of a subreddit's rules.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "subreddit": _MOD_SUBREDDIT_PARAM,
                "short_names": {
                    "type": "array",
                    "items": {"type": "string"},
                    "minItems": 1,
                    "description": "Every rule name in the new order, from get_subreddit_rules.",
                },
            },
            "required": ["subreddit", "short_names"],
        },
        "required_scopes": ["modconfig"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.list_removal_reasons",
        "provider": "reddit",
        "description": "List a subreddit's saved removal reasons.",
        "parameter_schema": {
            "type": "object",
            "properties": {"subreddit": _MOD_SUBREDDIT_PARAM},
            "required": ["subreddit"],
        },
        "required_scopes": ["modconfig"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.create_removal_reason",
        "provider": "reddit",
        "description": "Add a saved removal reason to a subreddit.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "subreddit": _MOD_SUBREDDIT_PARAM,
                "title": {
                    "type": "string",
                    "maxLength": 50,
                    "description": "Short title moderators pick from.",
                },
                "message": {
                    "type": "string",
                    "description": "Markdown message sent to the author.",
                },
            },
            "required": ["subreddit", "title", "message"],
        },
        "required_scopes": ["modconfig"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.update_removal_reason",
        "provider": "reddit",
        "description": "Change the title and message of a saved removal reason.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "subreddit": _MOD_SUBREDDIT_PARAM,
                "reason_id": {
                    "type": "string",
                    "description": "Removal reason id, from list_removal_reasons.",
                },
                "title": {
                    "type": "string",
                    "maxLength": 50,
                    "description": "New short title.",
                },
                "message": {"type": "string", "description": "New Markdown message."},
            },
            "required": ["subreddit", "reason_id", "title", "message"],
        },
        "required_scopes": ["modconfig"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.delete_removal_reason",
        "provider": "reddit",
        "description": "Delete a saved removal reason.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "subreddit": _MOD_SUBREDDIT_PARAM,
                "reason_id": {
                    "type": "string",
                    "description": "Removal reason id, from list_removal_reasons.",
                },
            },
            "required": ["subreddit", "reason_id"],
        },
        "required_scopes": ["modconfig"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.get_traffic",
        "provider": "reddit",
        "description": "Read a subreddit's hourly, daily, and monthly traffic stats.",
        "parameter_schema": {
            "type": "object",
            "properties": {"subreddit": _MOD_SUBREDDIT_PARAM},
            "required": ["subreddit"],
        },
        "required_scopes": ["modconfig"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.get_stylesheet",
        "provider": "reddit",
        "description": "Read a subreddit's old Reddit stylesheet and image names.",
        "parameter_schema": {
            "type": "object",
            "properties": {"subreddit": _MOD_SUBREDDIT_PARAM},
            "required": ["subreddit"],
        },
        "required_scopes": ["modconfig"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.update_stylesheet",
        "provider": "reddit",
        "description": "Replace a subreddit's old Reddit stylesheet.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "subreddit": _MOD_SUBREDDIT_PARAM,
                "stylesheet": {
                    "type": "string",
                    "description": "Full new CSS, from get_stylesheet with your changes.",
                },
                "reason": {
                    "type": "string",
                    "maxLength": 256,
                    "description": "Edit summary for the stylesheet history.",
                },
            },
            "required": ["subreddit", "stylesheet"],
        },
        "required_scopes": ["modconfig"],
        "scope_options": [],
    },
    # ---- Moderation: flair -----------------------------------------------
    {
        "capability_id": "reddit.get_flair_choices",
        "provider": "reddit",
        "description": "List the flair a user or post can choose, plus the current flair.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "subreddit": _SUBREDDIT_PARAM,
                "link": {
                    "type": "string",
                    "description": "Fullname (t3_<id>) of a post to get post flair choices.",
                },
                "username": {
                    "type": "string",
                    "description": "Username to get user flair choices for. Defaults to the signed-in user.",
                },
            },
            "required": ["subreddit"],
        },
        "required_scopes": ["flair"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.list_flair_assignments",
        "provider": "reddit",
        "description": "List users and the flair moderators assigned them in a subreddit.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "subreddit": _MOD_SUBREDDIT_PARAM,
                "username": {
                    "type": "string",
                    "description": "Only return this username.",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 1000,
                    "default": 100,
                    "description": "Maximum number of users to return.",
                },
                "after": _AFTER_PARAM,
            },
            "required": ["subreddit"],
        },
        "required_scopes": ["modflair"],
        "scope_options": [
            {
                "scope": "modflair",
                "label": "Manage flair in subreddits you moderate",
                "capabilities": [
                    "reddit.list_flair_assignments",
                    "reddit.assign_flair",
                    "reddit.unassign_flair",
                    "reddit.bulk_assign_flair",
                    "reddit.create_flair_template",
                    "reddit.update_flair_template",
                    "reddit.delete_flair_template",
                    "reddit.clear_flair_templates",
                    "reddit.reorder_flair_templates",
                    "reddit.configure_flair",
                ],
                "default": False,
            },
        ],
    },
    {
        "capability_id": "reddit.assign_flair",
        "provider": "reddit",
        "description": "Set any user's or post's flair text as a moderator.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "subreddit": _MOD_SUBREDDIT_PARAM,
                "username": {
                    "type": "string",
                    "description": "Username to flair. Set this or link.",
                },
                "link": {
                    "type": "string",
                    "description": "Fullname (t3_<id>) of the post to flair. Set this or username.",
                },
                "text": {
                    "type": "string",
                    "maxLength": 64,
                    "description": "Flair text.",
                },
                "css_class": {"type": "string", "description": "Old Reddit CSS class."},
            },
            "required": ["subreddit"],
        },
        "required_scopes": ["modflair"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.unassign_flair",
        "provider": "reddit",
        "description": "Clear a user's flair in a subreddit.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "subreddit": _MOD_SUBREDDIT_PARAM,
                "username": {
                    "type": "string",
                    "description": "Username to clear, from list_flair_assignments.",
                },
            },
            "required": ["subreddit", "username"],
        },
        "required_scopes": ["modflair"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.bulk_assign_flair",
        "provider": "reddit",
        "description": "Set user flair for up to 100 users at once.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "subreddit": _MOD_SUBREDDIT_PARAM,
                "assignments": {
                    "type": "array",
                    "minItems": 1,
                    "maxItems": 100,
                    "description": "Users and their new flair. Empty text and class clears the flair.",
                    "items": {
                        "type": "object",
                        "properties": {
                            "username": {
                                "type": "string",
                                "description": "Username to flair.",
                            },
                            "text": {
                                "type": "string",
                                "maxLength": 64,
                                "description": "Flair text.",
                            },
                            "css_class": {
                                "type": "string",
                                "description": "Old Reddit CSS class.",
                            },
                        },
                        "required": ["username"],
                    },
                },
            },
            "required": ["subreddit", "assignments"],
        },
        "required_scopes": ["modflair"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.create_flair_template",
        "provider": "reddit",
        "description": "Create a post or user flair template.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": _flair_template_props(update=False),
            "required": ["subreddit", "flair_type"],
        },
        "required_scopes": ["modflair"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.update_flair_template",
        "provider": "reddit",
        "description": "Change a flair template. Fields not given keep their current value.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": _flair_template_props(update=True),
            "required": ["subreddit", "flair_type", "flair_template_id"],
        },
        "required_scopes": ["modflair", "flair"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.delete_flair_template",
        "provider": "reddit",
        "description": "Delete a flair template.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "subreddit": _MOD_SUBREDDIT_PARAM,
                "flair_template_id": {
                    "type": "string",
                    "description": "Flair template id, from list_link_flair or list_user_flair.",
                },
            },
            "required": ["subreddit", "flair_template_id"],
        },
        "required_scopes": ["modflair"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.clear_flair_templates",
        "provider": "reddit",
        "description": "Delete every post or user flair template in a subreddit.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "subreddit": _MOD_SUBREDDIT_PARAM,
                "flair_type": _FLAIR_TYPE_PARAM,
            },
            "required": ["subreddit", "flair_type"],
        },
        "required_scopes": ["modflair"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.reorder_flair_templates",
        "provider": "reddit",
        "description": "Set the display order of a subreddit's flair templates.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "subreddit": _MOD_SUBREDDIT_PARAM,
                "flair_type": _FLAIR_TYPE_PARAM,
                "template_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "minItems": 1,
                    "description": "Every template id in the new order, from list_link_flair or list_user_flair.",
                },
            },
            "required": ["subreddit", "flair_type", "template_ids"],
        },
        "required_scopes": ["modflair"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.configure_flair",
        "provider": "reddit",
        "description": "Set where flair shows and whether users can pick their own.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "subreddit": _MOD_SUBREDDIT_PARAM,
                "user_flair_enabled": {
                    "type": "boolean",
                    "default": True,
                    "description": "Show user flair in the subreddit.",
                },
                "user_flair_position": {
                    "type": "string",
                    "enum": ["left", "right"],
                    "default": "right",
                    "description": "Side of the username user flair shows on.",
                },
                "user_self_assign": {
                    "type": "boolean",
                    "default": False,
                    "description": "Let users pick their own flair.",
                },
                "link_flair_position": {
                    "type": "string",
                    "enum": ["", "left", "right"],
                    "default": "left",
                    "description": "Side of the title post flair shows on. Empty hides it.",
                },
                "link_self_assign": {
                    "type": "boolean",
                    "default": False,
                    "description": "Let authors pick flair for their posts.",
                },
            },
            "required": ["subreddit"],
        },
        "required_scopes": ["modflair"],
        "scope_options": [],
    },
    # ---- Moderation: wiki ------------------------------------------------
    {
        "capability_id": "reddit.list_wiki_discussions",
        "provider": "reddit",
        "description": "List posts that link to a subreddit wiki page.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "subreddit": _SUBREDDIT_PARAM,
                "page": _WIKI_PAGE_PARAM,
                "limit": _LIMIT_PARAM,
                "after": _AFTER_PARAM,
            },
            "required": ["subreddit", "page"],
        },
        "required_scopes": ["wikiread"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.hide_wiki_revision",
        "provider": "reddit",
        "description": "Hide or unhide a wiki revision. Each call flips the hidden state.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "subreddit": _MOD_SUBREDDIT_PARAM,
                "page": _WIKI_PAGE_PARAM,
                "revision": _WIKI_REVISION_PARAM,
            },
            "required": ["subreddit", "page", "revision"],
        },
        "required_scopes": ["modwiki"],
        "scope_options": [
            {
                "scope": "modwiki",
                "label": "Moderate wiki pages and editors in subreddits you moderate",
                "capabilities": [
                    "reddit.hide_wiki_revision",
                    "reddit.revert_wiki_page",
                    "reddit.get_wiki_page_settings",
                    "reddit.update_wiki_page_settings",
                    "reddit.add_wiki_editor",
                    "reddit.remove_wiki_editor",
                    "reddit.ban_wiki_user",
                    "reddit.unban_wiki_user",
                    "reddit.add_wiki_contributor",
                    "reddit.remove_wiki_contributor",
                ],
                "default": False,
            },
        ],
    },
    {
        "capability_id": "reddit.revert_wiki_page",
        "provider": "reddit",
        "description": "Revert a wiki page to an earlier revision.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "subreddit": _MOD_SUBREDDIT_PARAM,
                "page": _WIKI_PAGE_PARAM,
                "revision": _WIKI_REVISION_PARAM,
            },
            "required": ["subreddit", "page", "revision"],
        },
        "required_scopes": ["modwiki"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.get_wiki_page_settings",
        "provider": "reddit",
        "description": "Read who may edit a wiki page and whether it is listed.",
        "parameter_schema": {
            "type": "object",
            "properties": {"subreddit": _MOD_SUBREDDIT_PARAM, "page": _WIKI_PAGE_PARAM},
            "required": ["subreddit", "page"],
        },
        "required_scopes": ["modwiki"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.update_wiki_page_settings",
        "provider": "reddit",
        "description": "Change who may edit a wiki page and whether it is listed.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "subreddit": _MOD_SUBREDDIT_PARAM,
                "page": _WIKI_PAGE_PARAM,
                "permlevel": {
                    "type": "integer",
                    "enum": [0, 1, 2],
                    "description": "0 uses subreddit settings, 1 approved editors only, 2 mods only.",
                },
                "listed": {
                    "type": "boolean",
                    "description": "Show the page in the wiki page list.",
                },
            },
            "required": ["subreddit", "page"],
        },
        "required_scopes": ["modwiki"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.add_wiki_editor",
        "provider": "reddit",
        "description": "Let a user edit one wiki page.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "subreddit": _MOD_SUBREDDIT_PARAM,
                "page": _WIKI_PAGE_PARAM,
                "username": _USERNAME_PARAM,
            },
            "required": ["subreddit", "page", "username"],
        },
        "required_scopes": ["modwiki"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.remove_wiki_editor",
        "provider": "reddit",
        "description": "Remove a user's edit access to one wiki page.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "subreddit": _MOD_SUBREDDIT_PARAM,
                "page": _WIKI_PAGE_PARAM,
                "username": {
                    "type": "string",
                    "description": "Editor username, from get_wiki_page_settings editors.",
                },
            },
            "required": ["subreddit", "page", "username"],
        },
        "required_scopes": ["modwiki"],
        "scope_options": [],
    },
    # ---- Modmail ---------------------------------------------------------
    {
        "capability_id": "reddit.list_modmail",
        "provider": "reddit",
        "description": "List modmail conversations for subreddits the user moderates.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "subreddits": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Only these subreddits, from list_modmail_subreddits. Omit for all.",
                },
                "state": _MODMAIL_STATE_PARAM,
                "sort": {
                    "type": "string",
                    "enum": ["recent", "mod", "user", "unread"],
                    "default": "recent",
                    "description": "Sort order for the conversations.",
                },
                "limit": _LIMIT_PARAM,
                "after": {
                    "type": "string",
                    "description": "Conversation id from a previous call's after field.",
                },
            },
        },
        "required_scopes": ["modmail"],
        "scope_options": [
            {
                "scope": "modmail",
                "label": "Read and answer modmail for subreddits you moderate",
                "capabilities": [
                    "reddit.list_modmail",
                    "reddit.get_modmail",
                    "reddit.create_modmail",
                    "reddit.reply_modmail",
                    "reddit.archive_modmail",
                    "reddit.highlight_modmail",
                    "reddit.mute_modmail_user",
                    "reddit.unmute_modmail_user",
                    "reddit.temp_ban_modmail_user",
                    "reddit.unban_modmail_user",
                    "reddit.approve_modmail_user",
                    "reddit.mark_modmail_read",
                    "reddit.bulk_read_modmail",
                    "reddit.get_modmail_unread_count",
                    "reddit.list_modmail_subreddits",
                    "reddit.get_modmail_user",
                ],
                "default": False,
            },
        ],
    },
    {
        "capability_id": "reddit.get_modmail",
        "provider": "reddit",
        "description": "Read a modmail conversation and its messages.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "conversation_id": _CONVERSATION_PARAM,
                "mark_read": {
                    "type": "boolean",
                    "default": False,
                    "description": "Also mark the conversation read.",
                },
            },
            "required": ["conversation_id"],
        },
        "required_scopes": ["modmail"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.create_modmail",
        "provider": "reddit",
        "description": "Start a modmail conversation from a subreddit to a user.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "subreddit": _MOD_SUBREDDIT_PARAM,
                "to": {
                    "type": "string",
                    "description": "Recipient username without the u/ prefix.",
                },
                "subject": {
                    "type": "string",
                    "maxLength": 100,
                    "description": "Conversation subject.",
                },
                "body": {"type": "string", "description": "Markdown message body."},
                "hide_author": {
                    "type": "boolean",
                    "default": False,
                    "description": "Send as the subreddit instead of the moderator.",
                },
            },
            "required": ["subreddit", "to", "subject", "body"],
        },
        "required_scopes": ["modmail"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.reply_modmail",
        "provider": "reddit",
        "description": "Reply to a modmail conversation, or add a private mod note to it.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "conversation_id": _CONVERSATION_PARAM,
                "body": {"type": "string", "description": "Markdown message body."},
                "hide_author": {
                    "type": "boolean",
                    "default": False,
                    "description": "Send as the subreddit instead of the moderator.",
                },
                "internal": {
                    "type": "boolean",
                    "default": False,
                    "description": "Only other moderators can see the reply.",
                },
            },
            "required": ["conversation_id", "body"],
        },
        "required_scopes": ["modmail"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.archive_modmail",
        "provider": "reddit",
        "description": "Archive or unarchive a modmail conversation.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "conversation_id": _CONVERSATION_PARAM,
                "unarchive": {
                    "type": "boolean",
                    "default": False,
                    "description": "True to move it back to the inbox.",
                },
            },
            "required": ["conversation_id"],
        },
        "required_scopes": ["modmail"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.highlight_modmail",
        "provider": "reddit",
        "description": "Highlight a modmail conversation or remove the highlight.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "conversation_id": _CONVERSATION_PARAM,
                "remove": {
                    "type": "boolean",
                    "default": False,
                    "description": "True to remove the highlight.",
                },
            },
            "required": ["conversation_id"],
        },
        "required_scopes": ["modmail"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.mute_modmail_user",
        "provider": "reddit",
        "description": "Mute the user in a modmail conversation for 3, 7, or 28 days.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "conversation_id": _CONVERSATION_PARAM,
                "days": {
                    "type": "integer",
                    "enum": [3, 7, 28],
                    "default": 3,
                    "description": "Mute length in days.",
                },
            },
            "required": ["conversation_id"],
        },
        "required_scopes": ["modmail"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.unmute_modmail_user",
        "provider": "reddit",
        "description": "Unmute the user in a modmail conversation.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"conversation_id": _CONVERSATION_PARAM},
            "required": ["conversation_id"],
        },
        "required_scopes": ["modmail"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.temp_ban_modmail_user",
        "provider": "reddit",
        "description": "Temporarily ban the user in a modmail conversation from the subreddit.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "conversation_id": _CONVERSATION_PARAM,
                "days": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 999,
                    "description": "Ban length in days.",
                },
            },
            "required": ["conversation_id", "days"],
        },
        "required_scopes": ["modmail"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.unban_modmail_user",
        "provider": "reddit",
        "description": "Lift the subreddit ban on the user in a modmail conversation.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"conversation_id": _CONVERSATION_PARAM},
            "required": ["conversation_id"],
        },
        "required_scopes": ["modmail"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.approve_modmail_user",
        "provider": "reddit",
        "description": "Approve or unapprove the user in a modmail conversation.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "conversation_id": _CONVERSATION_PARAM,
                "disapprove": {
                    "type": "boolean",
                    "default": False,
                    "description": "True to remove the approval instead.",
                },
            },
            "required": ["conversation_id"],
        },
        "required_scopes": ["modmail"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.mark_modmail_read",
        "provider": "reddit",
        "description": "Mark modmail conversations read or unread.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "conversation_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "minItems": 1,
                    "description": "Conversation ids, from list_modmail.",
                },
                "unread": {
                    "type": "boolean",
                    "default": False,
                    "description": "True to mark unread instead.",
                },
            },
            "required": ["conversation_ids"],
        },
        "required_scopes": ["modmail"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.bulk_read_modmail",
        "provider": "reddit",
        "description": "Mark every modmail conversation in a folder read.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "subreddits": {
                    "type": "array",
                    "items": {"type": "string"},
                    "minItems": 1,
                    "description": "Subreddit names, from list_modmail_subreddits.",
                },
                "state": _MODMAIL_STATE_PARAM,
            },
            "required": ["subreddits"],
        },
        "required_scopes": ["modmail"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.get_modmail_unread_count",
        "provider": "reddit",
        "description": "Count unread modmail conversations in each folder.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["modmail"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.list_modmail_subreddits",
        "provider": "reddit",
        "description": "List the subreddits whose modmail the user can access.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["modmail"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.get_modmail_user",
        "provider": "reddit",
        "description": "Read recent activity and ban state of the user in a modmail conversation.",
        "parameter_schema": {
            "type": "object",
            "properties": {"conversation_id": _CONVERSATION_PARAM},
            "required": ["conversation_id"],
        },
        "required_scopes": ["modmail"],
        "scope_options": [],
    },
    # ---- Mod notes -------------------------------------------------------
    {
        "capability_id": "reddit.list_mod_notes",
        "provider": "reddit",
        "description": "List moderator notes about a user in a subreddit.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "subreddit": _MOD_SUBREDDIT_PARAM,
                "username": _USERNAME_PARAM,
                "filter": {
                    "type": "string",
                    "enum": [
                        "NOTE",
                        "APPROVAL",
                        "REMOVAL",
                        "BAN",
                        "MUTE",
                        "INVITE",
                        "SPAM",
                        "CONTENT_CHANGE",
                        "MOD_ACTION",
                        "ALL",
                    ],
                    "description": "Only notes of this type.",
                },
                "limit": _LIMIT_PARAM,
                "before": {
                    "type": "string",
                    "description": "Cursor from a previous call's before field.",
                },
            },
            "required": ["subreddit", "username"],
        },
        "required_scopes": ["modnote"],
        "scope_options": [
            {
                "scope": "modnote",
                "label": "Read and write moderator notes about users",
                "capabilities": [
                    "reddit.list_mod_notes",
                    "reddit.create_mod_note",
                    "reddit.delete_mod_note",
                    "reddit.list_recent_mod_notes",
                ],
                "default": False,
            },
        ],
    },
    {
        "capability_id": "reddit.create_mod_note",
        "provider": "reddit",
        "description": "Add a moderator note about a user.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "subreddit": _MOD_SUBREDDIT_PARAM,
                "username": _USERNAME_PARAM,
                "note": {
                    "type": "string",
                    "maxLength": 250,
                    "description": "Note text.",
                },
                "label": {
                    "type": "string",
                    "enum": [
                        "BOT_BAN",
                        "PERMA_BAN",
                        "BAN",
                        "ABUSE_WARNING",
                        "SPAM_WARNING",
                        "SPAM_WATCH",
                        "SOLID_CONTRIBUTOR",
                        "HELPFUL_USER",
                        "USER_SUMMARY",
                    ],
                    "description": "Label shown on the note.",
                },
                "reddit_id": {
                    "type": "string",
                    "description": "Fullname (t1_ or t3_) of a related post or comment.",
                },
            },
            "required": ["subreddit", "username", "note"],
        },
        "required_scopes": ["modnote"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.delete_mod_note",
        "provider": "reddit",
        "description": "Delete a moderator note.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "subreddit": _MOD_SUBREDDIT_PARAM,
                "username": _USERNAME_PARAM,
                "note_id": {
                    "type": "string",
                    "description": "Note id, from list_mod_notes.",
                },
            },
            "required": ["subreddit", "username", "note_id"],
        },
        "required_scopes": ["modnote"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.list_recent_mod_notes",
        "provider": "reddit",
        "description": "Get the newest moderator note for each subreddit and user pair.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "pairs": {
                    "type": "array",
                    "minItems": 1,
                    "maxItems": 500,
                    "description": "Subreddit and username pairs to look up.",
                    "items": {
                        "type": "object",
                        "properties": {
                            "subreddit": {
                                "type": "string",
                                "description": "Subreddit the user moderates.",
                            },
                            "username": {
                                "type": "string",
                                "description": "Username to look up.",
                            },
                        },
                        "required": ["subreddit", "username"],
                    },
                },
            },
            "required": ["pairs"],
        },
        "required_scopes": ["modnote"],
        "scope_options": [],
    },
    # ---- Pass 3 coverage --------------------------------------------------
    {
        "capability_id": "reddit.set_reports_snoozed",
        "provider": "reddit",
        "description": "Snooze or unsnooze reports with one reason on a post or comment for 7 days.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "thing_id": _THING_PARAM,
                "reason": {
                    "type": "string",
                    "description": "Report reason text to snooze, from the item's user_reports.",
                },
                "snoozed": {
                    "type": "boolean",
                    "description": "True to snooze the reports, false to unsnooze.",
                },
            },
            "required": ["thing_id", "reason", "snoozed"],
        },
        "required_scopes": ["modposts"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.report_user",
        "provider": "reddit",
        "description": "Report a user to Reddit admins.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "username": _USERNAME_PARAM,
                "reason": {
                    "type": "string",
                    "description": "Why the user is being reported.",
                    "maxLength": 100,
                },
            },
            "required": ["username"],
        },
        "required_scopes": ["report"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.follow_post",
        "provider": "reddit",
        "description": "Follow or unfollow a post to get notified about new comments.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "thing_id": {
                    "type": "string",
                    "description": "Post fullname (t3_), from its name field.",
                },
                "follow": {
                    "type": "boolean",
                    "description": "True to follow, false to unfollow.",
                    "default": True,
                },
            },
            "required": ["thing_id"],
        },
        "required_scopes": ["subscribe"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.mark_visited",
        "provider": "reddit",
        "description": "Mark posts as visited. Needs Reddit Premium.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "post_ids": _POST_FULLNAMES_PARAM,
            },
            "required": ["post_ids"],
        },
        "required_scopes": ["save"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.get_users_by_id",
        "provider": "reddit",
        "description": "Look up basic profile data for users by account fullname.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_ids": {
                    "type": "array",
                    "minItems": 1,
                    "maxItems": 100,
                    "items": {"type": "string"},
                    "description": "Account fullnames (t2_), such as a message's author_fullname.",
                },
            },
            "required": ["account_ids"],
        },
        "required_scopes": ["privatemessages"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.get_submit_text",
        "provider": "reddit",
        "description": "Get the submission guidelines a subreddit shows on its post form.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "subreddit": _SUBREDDIT_PARAM,
            },
            "required": ["subreddit"],
        },
        "required_scopes": ["submit"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.autocomplete_subreddits",
        "provider": "reddit",
        "description": "Suggest subreddits, and optionally users, whose names start with a query.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "Start of a subreddit name.",
                    "maxLength": 25,
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 10,
                    "default": 5,
                    "description": "Maximum number of suggestions.",
                },
                "include_over_18": {
                    "type": "boolean",
                    "description": "Include NSFW subreddits.",
                },
                "include_profiles": {
                    "type": "boolean",
                    "description": "Include user profiles.",
                },
            },
            "required": ["query"],
        },
        "required_scopes": ["read"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.delete_subreddit_image",
        "provider": "reddit",
        "description": "Remove the banner, header, icon, or a stylesheet image from a subreddit.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "subreddit": _MOD_SUBREDDIT_PARAM,
                "image": {
                    "type": "string",
                    "description": "Which image to remove.",
                    "enum": ["banner", "header", "icon", "stylesheet_image"],
                },
                "img_name": {
                    "type": "string",
                    "description": "Stylesheet image name, from get_stylesheet. Needed for stylesheet_image.",
                },
            },
            "required": ["subreddit", "image"],
        },
        "required_scopes": ["modconfig"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.list_announcements",
        "provider": "reddit",
        "description": "List Reddit announcements sent to the user.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "limit": _LIMIT_PARAM,
                "after": {
                    "type": "string",
                    "description": "Announcement id (ann_) to page after, from a previous call.",
                },
                "before": {
                    "type": "string",
                    "description": "Announcement id (ann_) to page before, from a previous call.",
                },
            },
        },
        "required_scopes": ["announcements"],
        "scope_options": [
            {
                "scope": "announcements",
                "label": "Read and dismiss Reddit announcements",
                "capabilities": [
                    "reddit.list_announcements",
                    "reddit.mark_announcements_read",
                    "reddit.hide_announcements",
                ],
                "default": False,
            }
        ],
    },
    {
        "capability_id": "reddit.mark_announcements_read",
        "provider": "reddit",
        "description": "Mark announcements as read, or all of them.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "ids": _ANNOUNCEMENT_IDS_PARAM,
                "all": {
                    "type": "boolean",
                    "description": "True to mark every unread announcement as read.",
                },
            },
        },
        "required_scopes": ["announcements"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.hide_announcements",
        "provider": "reddit",
        "description": "Hide announcements from the user's list.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "ids": _ANNOUNCEMENT_IDS_PARAM,
            },
            "required": ["ids"],
        },
        "required_scopes": ["announcements"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.list_feed_filters",
        "provider": "reddit",
        "description": "List subreddits the user has filtered out of r/all or r/popular.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "feed": _FEED_PARAM,
            },
        },
        "required_scopes": ["read", "identity"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.add_feed_filter",
        "provider": "reddit",
        "description": "Hide a subreddit from the user's r/all or r/popular feed.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "feed": _FEED_PARAM,
                "subreddit": {
                    "type": "string",
                    "description": "Subreddit name to filter out, without the r/ prefix.",
                },
            },
            "required": ["subreddit"],
        },
        "required_scopes": ["subscribe", "identity"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.remove_feed_filter",
        "provider": "reddit",
        "description": "Stop hiding a subreddit from the user's r/all or r/popular feed.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "feed": _FEED_PARAM,
                "subreddit": {
                    "type": "string",
                    "description": "Filtered subreddit name, from list_feed_filters.",
                },
            },
            "required": ["subreddit"],
        },
        "required_scopes": ["subscribe", "identity"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.list_emojis",
        "provider": "reddit",
        "description": "List a subreddit's custom emoji and Reddit's built-in snoomojis.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "subreddit": _SUBREDDIT_PARAM,
            },
            "required": ["subreddit"],
        },
        "required_scopes": ["read"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.delete_emoji",
        "provider": "reddit",
        "description": "Delete a custom emoji from a subreddit.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "subreddit": _MOD_SUBREDDIT_PARAM,
                "name": {
                    "type": "string",
                    "description": "Emoji name, from list_emojis.",
                },
            },
            "required": ["subreddit", "name"],
        },
        "required_scopes": ["structuredstyles"],
        "scope_options": [
            {
                "scope": "structuredstyles",
                "label": "Manage widgets and emoji in subreddits you moderate",
                "capabilities": [
                    "reddit.delete_emoji",
                    "reddit.update_emoji",
                    "reddit.set_emoji_size",
                    "reddit.list_widgets",
                    "reddit.create_text_widget",
                    "reddit.create_community_list_widget",
                    "reddit.create_post_flair_widget",
                    "reddit.create_calendar_widget",
                    "reddit.create_button_widget",
                    "reddit.create_menu_widget",
                    "reddit.update_widget",
                    "reddit.delete_widget",
                    "reddit.reorder_widgets",
                ],
                "default": False,
            }
        ],
    },
    {
        "capability_id": "reddit.update_emoji",
        "provider": "reddit",
        "description": "Change where a custom emoji can be used. Only the flags given are changed.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "subreddit": _MOD_SUBREDDIT_PARAM,
                "name": {
                    "type": "string",
                    "description": "Emoji name, from list_emojis.",
                },
                "mod_flair_only": {
                    "type": "boolean",
                    "description": "Only moderators can use the emoji.",
                },
                "post_flair_allowed": {
                    "type": "boolean",
                    "description": "The emoji can appear in post flair.",
                },
                "user_flair_allowed": {
                    "type": "boolean",
                    "description": "The emoji can appear in user flair.",
                },
            },
            "required": ["subreddit", "name"],
        },
        "required_scopes": ["structuredstyles", "read"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.set_emoji_size",
        "provider": "reddit",
        "description": "Set a custom display size for a subreddit's emoji. Omit both to turn it off.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "subreddit": _MOD_SUBREDDIT_PARAM,
                "height": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 40,
                    "description": "Height in pixels.",
                },
                "width": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 40,
                    "description": "Width in pixels.",
                },
            },
            "required": ["subreddit"],
        },
        "required_scopes": ["structuredstyles"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.list_widgets",
        "provider": "reddit",
        "description": "List a subreddit's sidebar and topbar widgets and their order.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "subreddit": _SUBREDDIT_PARAM,
            },
            "required": ["subreddit"],
        },
        "required_scopes": ["structuredstyles"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.create_text_widget",
        "provider": "reddit",
        "description": "Add a Markdown text widget to a subreddit's sidebar.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "subreddit": _MOD_SUBREDDIT_PARAM,
                **_WIDGET_STYLE_PROPS,
                "text": {"type": "string", "description": "Widget body in Markdown."},
            },
            "required": ["subreddit", "short_name", "text"],
        },
        "required_scopes": ["structuredstyles"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.create_community_list_widget",
        "provider": "reddit",
        "description": "Add a widget that lists related subreddits.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "subreddit": _MOD_SUBREDDIT_PARAM,
                **_WIDGET_STYLE_PROPS,
                "subreddits": {
                    "type": "array",
                    "minItems": 1,
                    "items": {"type": "string"},
                    "description": "Subreddit names to list, without the r/ prefix.",
                },
            },
            "required": ["subreddit", "short_name", "subreddits"],
        },
        "required_scopes": ["structuredstyles"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.create_post_flair_widget",
        "provider": "reddit",
        "description": "Add a widget that links to post flair filters.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "subreddit": _MOD_SUBREDDIT_PARAM,
                **_WIDGET_STYLE_PROPS,
                "flair_template_ids": {
                    "type": "array",
                    "minItems": 1,
                    "items": {"type": "string"},
                    "description": "Post flair template ids, from list_link_flair.",
                },
                "display": {
                    "type": "string",
                    "description": "Show flairs as a list or a cloud.",
                    "enum": ["list", "cloud"],
                    "default": "list",
                },
            },
            "required": ["subreddit", "short_name", "flair_template_ids"],
        },
        "required_scopes": ["structuredstyles"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.create_calendar_widget",
        "provider": "reddit",
        "description": "Add a widget that shows events from a public Google Calendar.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "subreddit": _MOD_SUBREDDIT_PARAM,
                **_WIDGET_STYLE_PROPS,
                "google_calendar_id": {
                    "type": "string",
                    "description": "Google Calendar id, which looks like an email address.",
                },
                "requires_sync": {
                    "type": "boolean",
                    "description": "Keep the widget synced with the calendar.",
                    "default": False,
                },
                "num_events": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 50,
                    "default": 10,
                    "description": "Number of events to show.",
                },
                "show_date": {
                    "type": "boolean",
                    "description": "Show each event's date.",
                    "default": True,
                },
                "show_description": {
                    "type": "boolean",
                    "description": "Show each event's description.",
                    "default": True,
                },
                "show_location": {
                    "type": "boolean",
                    "description": "Show each event's location.",
                    "default": True,
                },
                "show_time": {
                    "type": "boolean",
                    "description": "Show each event's time.",
                    "default": True,
                },
                "show_title": {
                    "type": "boolean",
                    "description": "Show each event's title.",
                    "default": True,
                },
            },
            "required": ["subreddit", "short_name", "google_calendar_id"],
        },
        "required_scopes": ["structuredstyles"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.create_button_widget",
        "provider": "reddit",
        "description": "Add a widget with text link buttons.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "subreddit": _MOD_SUBREDDIT_PARAM,
                **_WIDGET_STYLE_PROPS,
                "description": {
                    "type": "string",
                    "description": "Markdown text shown above the buttons.",
                },
                "buttons": {
                    "type": "array",
                    "minItems": 1,
                    "description": "Buttons to show, in order.",
                    "items": {
                        "type": "object",
                        "properties": {
                            "text": {
                                "type": "string",
                                "description": "Button label.",
                                "maxLength": 30,
                            },
                            "url": {
                                "type": "string",
                                "description": "Link the button opens.",
                            },
                            "color": {
                                "type": "string",
                                "description": "Border color as a hex code like #AABBCC.",
                            },
                            "text_color": {
                                "type": "string",
                                "description": "Label color as a hex code like #AABBCC.",
                            },
                            "fill_color": {
                                "type": "string",
                                "description": "Fill color as a hex code like #AABBCC.",
                            },
                        },
                        "required": ["text", "url"],
                    },
                },
            },
            "required": ["subreddit", "short_name", "buttons"],
        },
        "required_scopes": ["structuredstyles"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.create_menu_widget",
        "provider": "reddit",
        "description": "Add a menu of links to a subreddit's topbar.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "subreddit": _MOD_SUBREDDIT_PARAM,
                "show_wiki": {
                    "type": "boolean",
                    "description": "Add a link to the subreddit wiki.",
                    "default": False,
                },
                "links": {
                    "type": "array",
                    "minItems": 1,
                    "description": "Menu entries. An entry with children becomes a submenu.",
                    "items": {
                        "type": "object",
                        "properties": {
                            "text": {
                                "type": "string",
                                "description": "Menu label.",
                                "maxLength": 20,
                            },
                            "url": {
                                "type": "string",
                                "description": "Link target. Leave out when children is given.",
                            },
                            "children": {
                                "type": "array",
                                "description": "Links shown in this entry's submenu.",
                                "items": {
                                    "type": "object",
                                    "properties": {
                                        "text": {
                                            "type": "string",
                                            "description": "Link label.",
                                            "maxLength": 20,
                                        },
                                        "url": {
                                            "type": "string",
                                            "description": "Link target.",
                                        },
                                    },
                                    "required": ["text", "url"],
                                },
                            },
                        },
                        "required": ["text"],
                    },
                },
            },
            "required": ["subreddit", "links"],
        },
        "required_scopes": ["structuredstyles"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.update_widget",
        "provider": "reddit",
        "description": "Change a widget. Only the fields given are changed.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "subreddit": _MOD_SUBREDDIT_PARAM,
                "widget_id": _WIDGET_PARAM,
                **_WIDGET_STYLE_PROPS,
                "text": {
                    "type": "string",
                    "description": "New Markdown body for a text widget.",
                },
                "subreddits": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "New subreddit names for a community list widget.",
                },
                "flair_template_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "New post flair template ids for a post flair widget.",
                },
                "display": {
                    "type": "string",
                    "description": "list or cloud for post flair widgets, full or compact for rules widgets.",
                    "enum": ["list", "cloud", "full", "compact"],
                },
            },
            "required": ["subreddit", "widget_id"],
        },
        "required_scopes": ["structuredstyles"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.delete_widget",
        "provider": "reddit",
        "description": "Delete a widget from a subreddit.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "subreddit": _MOD_SUBREDDIT_PARAM,
                "widget_id": _WIDGET_PARAM,
            },
            "required": ["subreddit", "widget_id"],
        },
        "required_scopes": ["structuredstyles"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.reorder_widgets",
        "provider": "reddit",
        "description": "Set the order of a subreddit's sidebar widgets.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "subreddit": _MOD_SUBREDDIT_PARAM,
                "widget_ids": {
                    "type": "array",
                    "minItems": 1,
                    "items": {"type": "string"},
                    "description": "Sidebar widget ids in the new order, from list_widgets.",
                },
            },
            "required": ["subreddit", "widget_ids"],
        },
        "required_scopes": ["structuredstyles"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.list_collections",
        "provider": "reddit",
        "description": "List a subreddit's post collections.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "subreddit": _SUBREDDIT_PARAM,
            },
            "required": ["subreddit"],
        },
        "required_scopes": ["read"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.get_collection",
        "provider": "reddit",
        "description": "Get a post collection and, by default, its posts.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "collection_id": _COLLECTION_PARAM,
                "include_links": {
                    "type": "boolean",
                    "description": "Include the posts in the collection.",
                    "default": True,
                },
            },
            "required": ["collection_id"],
        },
        "required_scopes": ["read"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.follow_collection",
        "provider": "reddit",
        "description": "Follow or unfollow a post collection.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "collection_id": _COLLECTION_PARAM,
                "follow": {
                    "type": "boolean",
                    "description": "True to follow, false to unfollow.",
                    "default": True,
                },
            },
            "required": ["collection_id"],
        },
        "required_scopes": ["subscribe"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.create_collection",
        "provider": "reddit",
        "description": "Create a post collection in a subreddit you moderate.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "subreddit": _MOD_SUBREDDIT_PARAM,
                "title": {
                    "type": "string",
                    "description": "Collection title.",
                    "maxLength": 300,
                },
                "description": {
                    "type": "string",
                    "description": "Collection description.",
                    "maxLength": 500,
                },
                "display_layout": {
                    "type": "string",
                    "description": "TIMELINE for events and discussions, GALLERY for images.",
                    "enum": ["TIMELINE", "GALLERY"],
                },
            },
            "required": ["subreddit", "title"],
        },
        "required_scopes": ["modposts", "read"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.update_collection",
        "provider": "reddit",
        "description": "Change a collection's title, description, or layout.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "collection_id": _COLLECTION_PARAM,
                "title": {
                    "type": "string",
                    "description": "New title.",
                    "maxLength": 300,
                },
                "description": {
                    "type": "string",
                    "description": "New description.",
                    "maxLength": 500,
                },
                "display_layout": {
                    "type": "string",
                    "description": "New layout.",
                    "enum": ["TIMELINE", "GALLERY"],
                },
            },
            "required": ["collection_id"],
        },
        "required_scopes": ["modposts"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.delete_collection",
        "provider": "reddit",
        "description": "Delete a post collection. The posts themselves stay.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "collection_id": _COLLECTION_PARAM,
            },
            "required": ["collection_id"],
        },
        "required_scopes": ["modposts"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.add_collection_post",
        "provider": "reddit",
        "description": "Add a post to a collection.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "collection_id": _COLLECTION_PARAM,
                "post_id": {
                    "type": "string",
                    "description": "Post fullname (t3_), from its name field.",
                },
            },
            "required": ["collection_id", "post_id"],
        },
        "required_scopes": ["modposts"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.remove_collection_post",
        "provider": "reddit",
        "description": "Remove a post from a collection.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "collection_id": _COLLECTION_PARAM,
                "post_id": {
                    "type": "string",
                    "description": "Post fullname (t3_), from get_collection.",
                },
            },
            "required": ["collection_id", "post_id"],
        },
        "required_scopes": ["modposts"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.reorder_collection",
        "provider": "reddit",
        "description": "Set the order of posts in a collection.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "collection_id": _COLLECTION_PARAM,
                "post_ids": _POST_FULLNAMES_PARAM,
            },
            "required": ["collection_id", "post_ids"],
        },
        "required_scopes": ["modposts"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.get_live_now",
        "provider": "reddit",
        "description": "Get the live thread Reddit is featuring right now, if any.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["read"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.get_live_threads",
        "provider": "reddit",
        "description": "Get several live threads by id.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "thread_ids": {
                    "type": "array",
                    "minItems": 1,
                    "maxItems": 100,
                    "items": {"type": "string"},
                    "description": "Live thread ids from live thread URLs.",
                },
            },
            "required": ["thread_ids"],
        },
        "required_scopes": ["read"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.get_live_thread",
        "provider": "reddit",
        "description": "Get a live thread's title, description, and state.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "thread_id": _LIVE_THREAD_PARAM,
            },
            "required": ["thread_id"],
        },
        "required_scopes": ["read"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.list_live_updates",
        "provider": "reddit",
        "description": "List updates posted in a live thread, newest first.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "thread_id": _LIVE_THREAD_PARAM,
                "limit": _LIMIT_PARAM,
                "after": {
                    "type": "string",
                    "description": "Update id to page after, from a previous call.",
                },
            },
            "required": ["thread_id"],
        },
        "required_scopes": ["read"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.get_live_update",
        "provider": "reddit",
        "description": "Get one update from a live thread.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "thread_id": _LIVE_THREAD_PARAM,
                "update_id": _LIVE_UPDATE_PARAM,
            },
            "required": ["thread_id", "update_id"],
        },
        "required_scopes": ["read"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.list_live_contributors",
        "provider": "reddit",
        "description": "List a live thread's contributors and, for managers, pending invites.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "thread_id": _LIVE_THREAD_PARAM,
            },
            "required": ["thread_id"],
        },
        "required_scopes": ["read"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.list_live_discussions",
        "provider": "reddit",
        "description": "List Reddit posts that link to a live thread.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "thread_id": _LIVE_THREAD_PARAM,
                "limit": _LIMIT_PARAM,
                "after": _AFTER_PARAM,
            },
            "required": ["thread_id"],
        },
        "required_scopes": ["read"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.create_live_thread",
        "provider": "reddit",
        "description": "Create a new live thread.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "title": {
                    "type": "string",
                    "description": "Thread title.",
                    "maxLength": 120,
                },
                "description": {
                    "type": "string",
                    "description": "Thread description in Markdown.",
                },
                "resources": {
                    "type": "string",
                    "description": "Resources sidebar text in Markdown.",
                },
                "nsfw": {"type": "boolean", "description": "Mark the thread NSFW."},
            },
            "required": ["title"],
        },
        "required_scopes": ["submit"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.update_live_thread",
        "provider": "reddit",
        "description": "Change a live thread's settings. Only the fields given are changed.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "thread_id": _LIVE_THREAD_PARAM,
                "title": {
                    "type": "string",
                    "description": "Thread title.",
                    "maxLength": 120,
                },
                "description": {
                    "type": "string",
                    "description": "Thread description in Markdown.",
                },
                "resources": {
                    "type": "string",
                    "description": "Resources sidebar text in Markdown.",
                },
                "nsfw": {"type": "boolean", "description": "Mark the thread NSFW."},
            },
            "required": ["thread_id"],
        },
        "required_scopes": ["livemanage", "read"],
        "scope_options": [
            {
                "scope": "livemanage",
                "label": "Manage live threads you contribute to",
                "capabilities": [
                    "reddit.update_live_thread",
                    "reddit.close_live_thread",
                    "reddit.invite_live_contributor",
                    "reddit.accept_live_invite",
                    "reddit.leave_live_thread",
                    "reddit.remove_live_contributor",
                    "reddit.set_live_contributor_permissions",
                    "reddit.set_live_discussion_hidden",
                ],
                "default": False,
            }
        ],
    },
    {
        "capability_id": "reddit.post_live_update",
        "provider": "reddit",
        "description": "Post an update to a live thread.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "thread_id": _LIVE_THREAD_PARAM,
                "body": {"type": "string", "description": "Update text in Markdown."},
            },
            "required": ["thread_id", "body"],
        },
        "required_scopes": ["submit"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.close_live_thread",
        "provider": "reddit",
        "description": "Close a live thread for good. No more updates can be posted.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "thread_id": _LIVE_THREAD_PARAM,
            },
            "required": ["thread_id"],
        },
        "required_scopes": ["livemanage"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.delete_live_update",
        "provider": "reddit",
        "description": "Delete an update from a live thread.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "thread_id": _LIVE_THREAD_PARAM,
                "update_id": _LIVE_UPDATE_PARAM,
            },
            "required": ["thread_id", "update_id"],
        },
        "required_scopes": ["edit"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.strike_live_update",
        "provider": "reddit",
        "description": "Strike through a live update to mark it as incorrect.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "thread_id": _LIVE_THREAD_PARAM,
                "update_id": _LIVE_UPDATE_PARAM,
            },
            "required": ["thread_id", "update_id"],
        },
        "required_scopes": ["edit"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.invite_live_contributor",
        "provider": "reddit",
        "description": "Invite a user to contribute to a live thread.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "thread_id": _LIVE_THREAD_PARAM,
                "username": _USERNAME_PARAM,
                "permissions": _LIVE_PERMISSIONS_PARAM,
            },
            "required": ["thread_id", "username"],
        },
        "required_scopes": ["livemanage"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.accept_live_invite",
        "provider": "reddit",
        "description": "Accept an invite to contribute to a live thread.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "thread_id": _LIVE_THREAD_PARAM,
            },
            "required": ["thread_id"],
        },
        "required_scopes": ["livemanage"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.leave_live_thread",
        "provider": "reddit",
        "description": "Stop being a contributor to a live thread.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "thread_id": _LIVE_THREAD_PARAM,
            },
            "required": ["thread_id"],
        },
        "required_scopes": ["livemanage"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.remove_live_contributor",
        "provider": "reddit",
        "description": "Remove a contributor from a live thread, or revoke their pending invite.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "thread_id": _LIVE_THREAD_PARAM,
                "username": {
                    "type": "string",
                    "description": "Contributor username, from list_live_contributors.",
                },
                "invite": {
                    "type": "boolean",
                    "description": "True to revoke a pending invite instead.",
                    "default": False,
                },
            },
            "required": ["thread_id", "username"],
        },
        "required_scopes": ["livemanage", "read"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.set_live_contributor_permissions",
        "provider": "reddit",
        "description": "Change a live contributor's permissions, or those of a pending invite.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "thread_id": _LIVE_THREAD_PARAM,
                "username": {
                    "type": "string",
                    "description": "Contributor username, from list_live_contributors.",
                },
                "permissions": _LIVE_PERMISSIONS_PARAM,
                "invite": {
                    "type": "boolean",
                    "description": "True to change a pending invite instead.",
                    "default": False,
                },
            },
            "required": ["thread_id", "username"],
        },
        "required_scopes": ["livemanage"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.report_live_thread",
        "provider": "reddit",
        "description": "Report a live thread to Reddit admins.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "thread_id": _LIVE_THREAD_PARAM,
                "reason": {
                    "type": "string",
                    "description": "Why the thread breaks Reddit's rules.",
                    "enum": [
                        "spam",
                        "vote-manipulation",
                        "personal-information",
                        "sexualizing-minors",
                        "site-breaking",
                    ],
                },
            },
            "required": ["thread_id", "reason"],
        },
        "required_scopes": ["report"],
        "scope_options": [],
    },
    {
        "capability_id": "reddit.set_live_discussion_hidden",
        "provider": "reddit",
        "description": "Hide or show a linked post in a live thread's discussions list.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "thread_id": _LIVE_THREAD_PARAM,
                "post_id": {
                    "type": "string",
                    "description": "Base36 post id, from list_live_discussions.",
                },
                "hidden": {
                    "type": "boolean",
                    "description": "True to hide the post, false to show it.",
                },
            },
            "required": ["thread_id", "post_id", "hidden"],
        },
        "required_scopes": ["livemanage"],
        "scope_options": [],
    },
]
