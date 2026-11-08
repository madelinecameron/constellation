"""Buffer API connector capability declarations.

Every capability maps to one Buffer GraphQL operation and declares the real
Buffer OAuth scope it needs (``account:read``, ``account:write``,
``posts:read``, ``posts:write``, ``ideas:read``, ``ideas:write``,
``snippets:read``, ``snippets:write``). ``offline_access`` is always
requested so the grant carries a refresh token.
"""


def _channel_id_prop():
    return {
        "type": "string",
        "description": "Buffer channel ID (one social account on one network).",
        "x-enum-from": "buffer.list_channels",
        "x-enum-value-path": "$.channels[*].id",
        "x-enum-label-path": "$.channels[*].name",
    }


def _channel_ids_array_prop():
    return {
        "type": "array",
        "minItems": 1,
        "items": {"type": "string"},
        "description": "Channel IDs from buffer.list_channels. Buffer creates one post per channel.",
        "x-enum-from": "buffer.list_channels",
        "x-enum-value-path": "$.channels[*].id",
        "x-enum-label-path": "$.channels[*].name",
    }


def _organization_id_prop(required: bool = False):
    desc = "Organization ID from buffer.list_organizations."
    if not required:
        desc += " Omit for the primary organization."
    return {
        "type": "string",
        "description": desc,
        "x-enum-from": "buffer.list_organizations",
        "x-enum-value-path": "$.organizations[*].id",
        "x-enum-label-path": "$.organizations[*].name",
    }


def _post_id_prop(
    description="Buffer post ID, from buffer.list_posts or buffer.create_post.",
):
    return {"type": "string", "description": description}


_POST_STATUSES = ["sent", "scheduled", "draft", "needs_approval"]
_DAYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]

_PAGE_LIMIT_PROP = {
    "type": "integer",
    "minimum": 1,
    "maximum": 100,
    "default": 25,
    "description": "Page size, 1 to 100.",
}

_PAGE_CURSOR_PROP = {
    "type": "string",
    "description": "Opaque pagination cursor from a previous response.",
}


_MEDIA_ITEM_SCHEMA = {
    "type": "object",
    "properties": {
        "url": {
            "type": "string",
            "format": "uri",
            "description": "Public URL Buffer downloads from. No binary uploads.",
        },
        "type": {
            "type": "string",
            "enum": ["image", "video"],
            "description": "Media kind. Inferred from the URL file extension when omitted.",
        },
        "alt_text": {
            "type": "string",
            "description": "Alt text for an image, read by screen readers.",
        },
        "thumbnail_url": {
            "type": "string",
            "format": "uri",
            "description": "Ignored. Networks pick the video thumbnail frame themselves.",
        },
    },
    "required": ["url"],
}


CAPABILITIES = [
    {
        "capability_id": "buffer.get_account",
        "provider": "buffer",
        "description": "Get the signed-in Buffer user, organizations, plan limits, and timezone.",
        "parameter_schema": {"type": "object"},
        "required_scopes": ["account:read"],
    },
    {
        "capability_id": "buffer.list_organizations",
        "provider": "buffer",
        "description": "List Buffer organizations (workspaces) the user belongs to.",
        "parameter_schema": {"type": "object"},
        "required_scopes": ["account:read"],
    },
    {
        "capability_id": "buffer.list_channels",
        "provider": "buffer",
        "description": (
            "List connected social channels, one per network account. Source of "
            "channel_id."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "organization_id": _organization_id_prop(),
                "is_locked": {
                    "type": "boolean",
                    "description": "true for only locked channels, false for only usable ones.",
                },
            },
        },
        "required_scopes": ["account:read"],
    },
    {
        "capability_id": "buffer.get_channel",
        "provider": "buffer",
        "description": "Get a single channel's settings including timezone and posting schedule.",
        "parameter_schema": {
            "type": "object",
            "properties": {"channel_id": _channel_id_prop()},
            "required": ["channel_id"],
        },
        "required_scopes": ["account:read"],
    },
    {
        "capability_id": "buffer.list_posts",
        "provider": "buffer",
        "description": "List posts on one channel filtered by status (scheduled, sent, draft, needs_approval).",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "channel_id": _channel_id_prop(),
                "organization_id": {
                    **_organization_id_prop(),
                    "description": "Organization that owns the channel. Looked up from the channel if omitted.",
                },
                "status": {
                    "type": "string",
                    "enum": _POST_STATUSES,
                    "default": "scheduled",
                    "description": "Post status to list.",
                },
                "limit": _PAGE_LIMIT_PROP,
                "cursor": _PAGE_CURSOR_PROP,
            },
            "required": ["channel_id"],
        },
        "required_scopes": ["posts:read"],
    },
    {
        "capability_id": "buffer.get_post",
        "provider": "buffer",
        "description": "Get a single post by ID.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "post_id": {
                    "type": "string",
                    "description": (
                        "Buffer post ID. A `create_post` to N channels produces "
                        "N distinct IDs, one per channel."
                    ),
                },
            },
            "required": ["post_id"],
        },
        "required_scopes": ["posts:read"],
    },
    {
        "capability_id": "buffer.create_post",
        "provider": "buffer",
        "description": (
            "Schedule or publish to one or more channels; one post per channel. "
            "Reaches real audiences."
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "channel_ids": _channel_ids_array_prop(),
                "text": {
                    "type": "string",
                    "description": "Base post body. Per-network truncation applies at send.",
                },
                "mode": {
                    "type": "string",
                    "enum": ["addToQueue", "shareNext", "shareNow", "customScheduled"],
                    "description": "Queue it, put it next, send now, or send at scheduled_at.",
                },
                "scheduled_at": {
                    "type": "string",
                    "format": "date-time",
                    "description": "ISO 8601 publish time. Omit to add the post to the queue.",
                },
                "now": {
                    "type": "boolean",
                    "default": False,
                    "description": "Publish immediately, bypassing the queue.",
                },
                "save_to_draft": {
                    "type": "boolean",
                    "description": "Save as a draft instead of scheduling it.",
                },
                "needs_approval": {
                    "type": "boolean",
                    "description": "Submit for approval. Only for channels that require approval.",
                },
                "media": {
                    "type": "array",
                    "maxItems": 10,
                    "items": _MEDIA_ITEM_SCHEMA,
                    "description": "Images or videos by public URL, in display order.",
                },
                "link": {
                    "type": "string",
                    "format": "uri",
                    "description": "Link shown as a preview card where supported, else added to the text.",
                },
                "shorten_links": {
                    "type": "boolean",
                    "description": "Ignored. Link shortening follows the channel's Buffer setting.",
                },
                "twitter_thread": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "text": {
                                "type": "string",
                                "description": "Text of this reply in the thread.",
                            },
                            "media": {
                                "type": "array",
                                "items": _MEDIA_ITEM_SCHEMA,
                                "description": "Images or videos for this reply.",
                            },
                        },
                        "required": ["text"],
                    },
                    "description": "Replies after the main text. Only used on X/Twitter channels.",
                },
                "facebook_text": {
                    "type": "string",
                    "description": "Override `text` on Facebook channels.",
                },
                "linkedin_text": {
                    "type": "string",
                    "description": "Override `text` on LinkedIn channels.",
                },
                "instagram_text": {
                    "type": "string",
                    "description": "Override `text` on Instagram channels.",
                },
                "tiktok_text": {
                    "type": "string",
                    "description": "Override `text` on TikTok channels.",
                },
                "tags": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Tag IDs from buffer.list_tags to attach to every post.",
                    "x-enum-from": "buffer.list_tags",
                    "x-enum-value-path": "$.tags[*].id",
                    "x-enum-label-path": "$.tags[*].name",
                },
            },
            "required": ["channel_ids", "text"],
        },
        "required_scopes": ["posts:write"],
    },
    {
        "capability_id": "buffer.update_post",
        "provider": "buffer",
        "description": (
            "Edit a scheduled or draft post's text, time, media or link. Sent "
            "posts cannot change."
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "post_id": _post_id_prop(),
                "text": {"type": "string", "description": "New post text."},
                "scheduled_at": {
                    "type": "string",
                    "format": "date-time",
                    "description": "New ISO 8601 publish time.",
                },
                "media": {
                    "type": "array",
                    "items": _MEDIA_ITEM_SCHEMA,
                    "description": "Replaces all media. Pass an empty list to remove media.",
                },
                "link": {
                    "type": "string",
                    "format": "uri",
                    "description": "Link shown as a preview card where supported, else added to the text.",
                },
            },
            "required": ["post_id"],
        },
        "required_scopes": ["posts:write"],
    },
    {
        "capability_id": "buffer.delete_post",
        "provider": "buffer",
        "description": (
            "Delete a scheduled or draft post. Irreversible. Sent posts "
            "cannot be deleted through the API."
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"post_id": _post_id_prop()},
            "required": ["post_id"],
        },
        "required_scopes": ["posts:write"],
    },
    {
        "capability_id": "buffer.share_now",
        "provider": "buffer",
        "description": (
            "Publish a scheduled post now, skipping the queue. It goes out to "
            "the social network."
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"post_id": _post_id_prop()},
            "required": ["post_id"],
        },
        "required_scopes": ["posts:write"],
    },
    {
        "capability_id": "buffer.move_to_top",
        "provider": "buffer",
        "description": "Move a queued post to the top of its channel queue.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"post_id": _post_id_prop()},
            "required": ["post_id"],
        },
        "required_scopes": ["posts:write"],
    },
    {
        "capability_id": "buffer.approve_post",
        "provider": "buffer",
        "description": (
            "Not available: Buffer's API cannot approve posts. Approve it in "
            "the Buffer app."
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"post_id": _post_id_prop()},
            "required": ["post_id"],
        },
        "required_scopes": ["posts:write"],
    },
    {
        "capability_id": "buffer.request_approval",
        "provider": "buffer",
        "description": "Submit your own draft for team approval. Only for channels that require approval.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "post_id": _post_id_prop(
                    "Draft post ID, from buffer.list_posts with status draft."
                )
            },
            "required": ["post_id"],
        },
        "required_scopes": ["posts:write"],
    },
    {
        "capability_id": "buffer.get_posting_schedule",
        "provider": "buffer",
        "description": "Read the channel's queue schedule (days + times when queued posts auto-send).",
        "parameter_schema": {
            "type": "object",
            "properties": {"channel_id": _channel_id_prop()},
            "required": ["channel_id"],
        },
        "required_scopes": ["account:read"],
    },
    {
        "capability_id": "buffer.update_posting_schedule",
        "provider": "buffer",
        "description": (
            "Not available: Buffer's API cannot edit posting schedules. Use "
            "the Buffer app."
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "channel_id": _channel_id_prop(),
                "schedules": {
                    "type": "array",
                    "minItems": 1,
                    "items": {
                        "type": "object",
                        "properties": {
                            "days": {
                                "type": "array",
                                "items": {"type": "string", "enum": _DAYS},
                            },
                            "times": {
                                "type": "array",
                                "items": {
                                    "type": "string",
                                    "description": "HH:mm in the channel's timezone.",
                                },
                            },
                        },
                        "required": ["days", "times"],
                    },
                },
                "timezone": {
                    "type": "string",
                    "description": "IANA timezone (e.g. America/Los_Angeles). Optional; defaults to channel's current timezone.",
                },
            },
            "required": ["channel_id", "schedules"],
        },
        "required_scopes": ["account:write"],
    },
    {
        "capability_id": "buffer.list_tags",
        "provider": "buffer",
        "description": "List organization tags used to group posts, sorted by name.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "organization_id": _organization_id_prop(required=True),
                "is_locked": {
                    "type": "boolean",
                    "description": "true for only locked tags, false for only editable ones.",
                },
                "limit": {**_PAGE_LIMIT_PROP, "default": 100},
                "cursor": _PAGE_CURSOR_PROP,
            },
            "required": ["organization_id"],
        },
        "required_scopes": ["posts:read"],
    },
    {
        "capability_id": "buffer.list_post_analytics",
        "provider": "buffer",
        "description": (
            "Sent posts on a channel with engagement metrics, which are null "
            "without insights access."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "channel_id": _channel_id_prop(),
                "organization_id": {
                    **_organization_id_prop(),
                    "description": "Organization that owns the channel. Looked up from the channel if omitted.",
                },
                "sent_after": {
                    "type": "string",
                    "format": "date-time",
                    "description": "Only posts sent on or after this ISO 8601 time.",
                },
                "sent_before": {
                    "type": "string",
                    "format": "date-time",
                    "description": "Only posts sent on or before this ISO 8601 time.",
                },
                "limit": _PAGE_LIMIT_PROP,
                "cursor": _PAGE_CURSOR_PROP,
            },
            "required": ["channel_id"],
        },
        "required_scopes": ["posts:read"],
    },
    {
        "capability_id": "buffer.list_ideas",
        "provider": "buffer",
        "description": "Read the Buffer Ideas board (draft pool, not yet scheduled).",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "organization_id": _organization_id_prop(),
                "group_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Only ideas in these groups, from buffer.list_idea_groups.",
                    "x-enum-from": "buffer.list_idea_groups",
                    "x-enum-value-path": "$.idea_groups[*].id",
                    "x-enum-label-path": "$.idea_groups[*].name",
                },
                "tag_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Only ideas with any of these tag IDs from buffer.list_tags.",
                    "x-enum-from": "buffer.list_tags",
                    "x-enum-value-path": "$.tags[*].id",
                    "x-enum-label-path": "$.tags[*].name",
                },
                "limit": _PAGE_LIMIT_PROP,
                "cursor": _PAGE_CURSOR_PROP,
            },
        },
        "required_scopes": ["ideas:read"],
    },
    {
        "capability_id": "buffer.create_idea",
        "provider": "buffer",
        "description": "Save an idea (pre-draft post) to the organization's Ideas board.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "organization_id": _organization_id_prop(required=True),
                "content": {"type": "string", "description": "Idea text."},
                "title": {"type": "string", "description": "Optional idea title."},
                "media_urls": {
                    "type": "array",
                    "items": {"type": "string", "format": "uri"},
                    "description": "Public image or GIF URLs to attach. Video is not supported.",
                },
                "tags": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Tag IDs from buffer.list_tags to put on the idea.",
                    "x-enum-from": "buffer.list_tags",
                    "x-enum-value-path": "$.tags[*].id",
                    "x-enum-label-path": "$.tags[*].name",
                },
                "group_id": {
                    "type": "string",
                    "description": "Idea group to place it in, from buffer.list_idea_groups.",
                    "x-enum-from": "buffer.list_idea_groups",
                    "x-enum-value-path": "$.idea_groups[*].id",
                    "x-enum-label-path": "$.idea_groups[*].name",
                },
            },
            "required": ["organization_id", "content"],
        },
        "required_scopes": ["ideas:write"],
    },
]


def _tag_id_prop():
    return {
        "type": "string",
        "description": "Buffer tag ID, from buffer.list_tags.",
        "x-enum-from": "buffer.list_tags",
        "x-enum-value-path": "$.tags[*].id",
        "x-enum-label-path": "$.tags[*].name",
    }


def _tag_ids_prop():
    return {
        "type": "array",
        "items": {"type": "string"},
        "description": "Tag IDs from buffer.list_tags to apply to the content item.",
        "x-enum-from": "buffer.list_tags",
        "x-enum-value-path": "$.tags[*].id",
        "x-enum-label-path": "$.tags[*].name",
    }


def _snippet_id_prop():
    return {
        "type": "string",
        "description": "Snippet ID, from buffer.list_snippets.",
        "x-enum-from": "buffer.list_snippets",
        "x-enum-value-path": "$.snippets[*].id",
        "x-enum-label-path": "$.snippets[*].name",
    }


def _content_item_id_prop():
    return {
        "type": "string",
        "description": "Content item ID, from buffer.list_content_items.",
        "x-enum-from": "buffer.list_content_items",
        "x-enum-value-path": "$.content_items[*].id",
        "x-enum-label-path": "$.content_items[*].title",
    }


def _template_id_prop():
    return {
        "type": "string",
        "description": "Post template ID, from buffer.list_post_templates.",
        "x-enum-from": "buffer.list_post_templates",
        "x-enum-value-path": "$.templates[*].id",
        "x-enum-label-path": "$.templates[*].title",
    }


_TAG_COLOR_PROP = {
    "type": "string",
    "pattern": "^#[0-9A-Fa-f]{6}$",
    "description": "Six digit hex color such as #F523F1.",
}

_ASSET_SCHEMA = {
    "type": "object",
    "properties": {
        "type": {
            "type": "string",
            "enum": ["image", "video", "document"],
            "description": "Kind of media at the URL.",
        },
        "url": {
            "type": "string",
            "format": "uri",
            "description": "Public URL Buffer downloads the file from.",
        },
        "alt_text": {
            "type": "string",
            "description": "Alt text for an image, read by screen readers.",
        },
        "title": {
            "type": "string",
            "description": "Title for a video or document. Required for documents.",
        },
        "thumbnail_url": {
            "type": "string",
            "format": "uri",
            "description": "Thumbnail image URL. Required for documents only.",
        },
    },
    "required": ["type", "url"],
}

_ASSETS_PROP = {
    "type": "array",
    "items": _ASSET_SCHEMA,
    "description": "Images, videos or documents by public URL, in display order.",
}

_POST_VARIANT_SCHEMA = {
    "type": "object",
    "properties": {
        "channel_id": _channel_id_prop(),
        "text": {
            "type": "string",
            "description": "Post text for this channel.",
        },
        "mode": {
            "type": "string",
            "enum": ["addToQueue", "shareNext", "shareNow", "customScheduled"],
            "default": "addToQueue",
            "description": "Queue it, put it next, send now, or send at due_at.",
        },
        "scheduling_type": {
            "type": "string",
            "enum": ["automatic", "notification"],
            "default": "automatic",
            "description": "automatic lets Buffer publish; notification reminds you to post.",
        },
        "due_at": {
            "type": "string",
            "format": "date-time",
            "description": "ISO 8601 publish time. Required when mode is customScheduled.",
        },
        "save_to_draft": {
            "type": "boolean",
            "description": "Save as a draft instead of scheduling it.",
        },
        "needs_approval": {
            "type": "boolean",
            "description": "Submit for approval. Only for channels that require approval.",
        },
        "tag_ids": {
            "type": "array",
            "items": {"type": "string"},
            "description": "Tag IDs from buffer.list_tags to put on this post.",
        },
        "ai_assisted": {
            "type": "boolean",
            "description": "Mark the post as written with help from AI.",
        },
        "assets": _ASSETS_PROP,
    },
    "required": ["channel_id"],
}

_POST_VARIANTS_PROP = {
    "type": "array",
    "minItems": 1,
    "items": _POST_VARIANT_SCHEMA,
    "description": "One post per channel. If any post fails validation, none are created.",
}

_TARGET_DATE_PROP = {
    "type": "string",
    "format": "date-time",
    "description": "ISO 8601 planning date. Does not schedule any post.",
}

_TEMPLATE_VISIBILITY_PROP = {
    "type": "string",
    "enum": ["private", "internal"],
    "description": "private is only you; internal is everyone in the organization.",
}

_DRAFT_TEXT_PROP = {
    "type": "string",
    "description": "Draft text. May be empty when assets are given.",
}

_AI_ASSISTED_PROP = {
    "type": "boolean",
    "default": False,
    "description": "Mark the draft as written with help from AI.",
}


def _cap(capability_id, description, properties, required, scope, destructive=False):
    cap = {
        "capability_id": capability_id,
        "provider": "buffer",
        "description": description,
        "parameter_schema": {
            "type": "object",
            "properties": properties,
            "required": required,
        },
        "required_scopes": [scope],
    }
    if destructive:
        cap["destructive"] = True
    return cap


_GRAPHQL_CAPABILITIES = [
    _cap(
        "buffer.get_configuration",
        "Per-channel feature authorization (posting, comments, insights) for one organization.",
        {"organization_id": _organization_id_prop(required=True)},
        ["organization_id"],
        "account:read",
    ),
    _cap(
        "buffer.get_daily_posting_limits",
        "Check how many posts each channel has against its network daily limit.",
        {
            "channel_ids": {
                **_channel_ids_array_prop(),
                "description": "Channel IDs from buffer.list_channels, all in one organization.",
            },
            "date": {
                "type": "string",
                "format": "date-time",
                "description": "ISO 8601 intended posting time. Defaults to now.",
            },
        },
        ["channel_ids"],
        "posts:read",
    ),
    _cap(
        "buffer.list_idea_groups",
        "List the idea board groups (columns) in an organization.",
        {"organization_id": _organization_id_prop(required=True)},
        ["organization_id"],
        "ideas:read",
    ),
    _cap(
        "buffer.get_tag",
        "Tag name, color and lock state.",
        {"tag_id": _tag_id_prop()},
        ["tag_id"],
        "posts:read",
    ),
    _cap(
        "buffer.create_tag",
        "Create a tag in an organization. Names must be unique.",
        {
            "organization_id": _organization_id_prop(required=True),
            "name": {
                "type": "string",
                "minLength": 1,
                "maxLength": 100,
                "description": "Tag name, 1 to 100 characters.",
            },
            "color": _TAG_COLOR_PROP,
        },
        ["organization_id", "name", "color"],
        "posts:write",
        destructive=True,
    ),
    _cap(
        "buffer.update_tag",
        "Rename or recolor a tag. Both name and color are replaced. Locked tags are refused.",
        {
            "tag_id": _tag_id_prop(),
            "name": {
                "type": "string",
                "minLength": 1,
                "maxLength": 100,
                "description": "New tag name. Send the current name to keep it.",
            },
            "color": {
                **_TAG_COLOR_PROP,
                "description": "New hex color such as #F523F1. Send the current one to keep it.",
            },
        },
        ["tag_id", "name", "color"],
        "posts:write",
        destructive=True,
    ),
    _cap(
        "buffer.delete_tag",
        "Delete a tag and remove it from every post, idea and content item. Cannot be undone.",
        {"tag_id": _tag_id_prop()},
        ["tag_id"],
        "posts:write",
        destructive=True,
    ),
    _cap(
        "buffer.list_snippets",
        "List saved hashtag snippets in an organization, sorted by name.",
        {
            "organization_id": _organization_id_prop(required=True),
            "limit": _PAGE_LIMIT_PROP,
            "cursor": _PAGE_CURSOR_PROP,
        },
        ["organization_id"],
        "snippets:read",
    ),
    _cap(
        "buffer.create_snippet",
        "Save a named hashtag snippet for the organization.",
        {
            "organization_id": _organization_id_prop(required=True),
            "name": {"type": "string", "description": "Snippet display name."},
            "text": {
                "type": "string",
                "description": "Hashtags inserted into a post, such as #launch #saas.",
            },
        },
        ["organization_id", "name", "text"],
        "snippets:write",
        destructive=True,
    ),
    _cap(
        "buffer.update_snippet",
        "Replace a snippet's name and text.",
        {
            "organization_id": _organization_id_prop(required=True),
            "snippet_id": _snippet_id_prop(),
            "name": {"type": "string", "description": "New snippet display name."},
            "text": {
                "type": "string",
                "description": "New hashtag text for the snippet.",
            },
        },
        ["organization_id", "snippet_id", "name", "text"],
        "snippets:write",
        destructive=True,
    ),
    _cap(
        "buffer.delete_snippet",
        "Delete a hashtag snippet. Cannot be undone.",
        {
            "organization_id": _organization_id_prop(required=True),
            "snippet_id": _snippet_id_prop(),
        },
        ["organization_id", "snippet_id"],
        "snippets:write",
        destructive=True,
    ),
    _cap(
        "buffer.get_content_item",
        "Get one content item with its draft or its per-channel posts.",
        {"content_item_id": _content_item_id_prop()},
        ["content_item_id"],
        "posts:read",
    ),
    _cap(
        "buffer.list_content_items",
        "List an organization's content items, newest first by default.",
        {
            "organization_id": _organization_id_prop(required=True),
            "status": {
                "type": "string",
                "enum": ["draftContent", "postContent"],
                "description": "draftContent for channel-less drafts, postContent for posts.",
            },
            "tag_ids": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Only items carrying any of these tag IDs from buffer.list_tags.",
            },
            "target_after": {
                "type": "string",
                "format": "date-time",
                "description": "Only items with a target date on or after this ISO 8601 time.",
            },
            "target_before": {
                "type": "string",
                "format": "date-time",
                "description": "Only items with a target date on or before this ISO 8601 time.",
            },
            "sort_by": {
                "type": "string",
                "enum": ["createdAt", "targetDate"],
                "description": "Field to sort by. Reset the cursor when this changes.",
            },
            "sort_direction": {
                "type": "string",
                "enum": ["asc", "desc"],
                "default": "desc",
                "description": "Sort direction for sort_by.",
            },
            "limit": _PAGE_LIMIT_PROP,
            "cursor": _PAGE_CURSOR_PROP,
        },
        ["organization_id"],
        "posts:read",
    ),
    _cap(
        "buffer.create_content_item",
        "Create a content item and its per-channel posts in one call. Posts reach real audiences.",
        {
            "organization_id": _organization_id_prop(required=True),
            "posts": _POST_VARIANTS_PROP,
            "title": {
                "type": "string",
                "description": "Optional title for the content item.",
            },
            "tag_ids": _tag_ids_prop(),
            "target_date": _TARGET_DATE_PROP,
        },
        ["organization_id", "posts"],
        "posts:write",
        destructive=True,
    ),
    _cap(
        "buffer.create_content_item_draft",
        "Save a channel-less draft as a new content item.",
        {
            "organization_id": _organization_id_prop(required=True),
            "text": _DRAFT_TEXT_PROP,
            "assets": _ASSETS_PROP,
            "ai_assisted": _AI_ASSISTED_PROP,
            "title": {
                "type": "string",
                "description": "Optional title for the content item.",
            },
            "tag_ids": _tag_ids_prop(),
            "target_date": _TARGET_DATE_PROP,
            "correlation_id": {
                "type": "string",
                "format": "uuid",
                "description": "UUID you choose so retries return the same draft. Generated if omitted.",
            },
        },
        ["organization_id"],
        "posts:write",
        destructive=True,
    ),
    _cap(
        "buffer.update_content_item",
        "Change a content item's title or target date. Omitted fields keep their value.",
        {
            "content_item_id": _content_item_id_prop(),
            "title": {
                "type": "string",
                "description": "New title for the content item.",
            },
            "target_date": _TARGET_DATE_PROP,
        },
        ["content_item_id"],
        "posts:write",
        destructive=True,
    ),
    _cap(
        "buffer.update_content_item_draft",
        "Replace a content item's channel-less draft in full. Omitted text or assets are dropped.",
        {
            "content_item_id": _content_item_id_prop(),
            "text": _DRAFT_TEXT_PROP,
            "assets": _ASSETS_PROP,
            "ai_assisted": _AI_ASSISTED_PROP,
            "tag_ids": {
                **_tag_ids_prop(),
                "description": "Tag IDs from buffer.list_tags. Omit to keep the current tags.",
            },
            "target_date": _TARGET_DATE_PROP,
        },
        ["content_item_id"],
        "posts:write",
        destructive=True,
    ),
    _cap(
        "buffer.promote_content_item_draft",
        "Turn a channel-less draft into per-channel posts. One way: the draft is no longer editable.",
        {
            "content_item_id": _content_item_id_prop(),
            "posts": _POST_VARIANTS_PROP,
            "tag_ids": {
                **_tag_ids_prop(),
                "description": "Tag IDs from buffer.list_tags. Omit to keep the current tags.",
            },
        },
        ["content_item_id", "posts"],
        "posts:write",
        destructive=True,
    ),
    _cap(
        "buffer.add_post_to_content_item",
        "Link an existing post to a content item in the same organization.",
        {
            "content_item_id": _content_item_id_prop(),
            "post_id": {
                "type": "string",
                "description": "Post ID from buffer.list_posts or buffer.create_post.",
            },
        },
        ["content_item_id", "post_id"],
        "posts:write",
        destructive=True,
    ),
    _cap(
        "buffer.remove_post_from_content_item",
        "Unlink a post from its content item. The post itself is kept.",
        {
            "content_item_id": _content_item_id_prop(),
            "post_id": {
                "type": "string",
                "description": "Post ID from buffer.get_content_item.",
            },
        },
        ["content_item_id", "post_id"],
        "posts:write",
        destructive=True,
    ),
    _cap(
        "buffer.delete_content_item",
        "Delete a content item and all its posts. All or nothing, and cannot be undone.",
        {"content_item_id": _content_item_id_prop()},
        ["content_item_id"],
        "posts:write",
        destructive=True,
    ),
    _cap(
        "buffer.get_post_template",
        "Template title, body, visibility and owner organization.",
        {"template_id": _template_id_prop()},
        ["template_id"],
        "posts:read",
    ),
    _cap(
        "buffer.list_post_templates",
        "List post templates: Buffer public ones, the organization's, and your private ones.",
        {
            "organization_id": _organization_id_prop(required=True),
            "visibility": {
                "type": "string",
                "enum": ["public", "internal", "private"],
                "description": "Only return templates with this visibility.",
            },
            "limit": _PAGE_LIMIT_PROP,
            "cursor": _PAGE_CURSOR_PROP,
        },
        ["organization_id"],
        "posts:read",
    ),
    _cap(
        "buffer.create_post_template",
        "Create a reusable post template. Body may contain {{placeholders}}.",
        {
            "organization_id": _organization_id_prop(required=True),
            "title": {"type": "string", "description": "Template title."},
            "body": {
                "type": "string",
                "description": "Template text. May contain {{placeholders}}.",
            },
            "description": {
                "type": "string",
                "minLength": 1,
                "description": "Short description shown in the template library.",
            },
            "emoji": {
                "type": "string",
                "description": "Emoji shown next to the template.",
            },
            "visibility": {**_TEMPLATE_VISIBILITY_PROP, "default": "private"},
        },
        ["organization_id", "title", "body", "description"],
        "posts:write",
        destructive=True,
    ),
    _cap(
        "buffer.update_post_template",
        "Edit a post template you own. Omitted fields keep their value.",
        {
            "template_id": _template_id_prop(),
            "title": {"type": "string", "description": "New template title."},
            "body": {"type": "string", "description": "New template text."},
            "description": {"type": "string", "description": "New short description."},
            "emoji": {"type": "string", "description": "New emoji for the template."},
            "visibility": _TEMPLATE_VISIBILITY_PROP,
        },
        ["template_id"],
        "posts:write",
        destructive=True,
    ),
    _cap(
        "buffer.delete_post_template",
        "Delete a post template you own. Cannot be undone.",
        {"template_id": _template_id_prop()},
        ["template_id"],
        "posts:write",
        destructive=True,
    ),
]

_INSTAGRAM_CHANNEL_PROP = {
    **_channel_id_prop(),
    "description": "Instagram channel ID from buffer.list_channels, connected with Facebook Login.",
}

_AUDIO_TYPE_PROP = {
    "type": "string",
    "enum": ["music", "originalSound"],
    "description": "music for licensed tracks, originalSound for sounds made by accounts.",
}

_AUDIO_QUERY_PROP = {
    "type": "string",
    "minLength": 1,
    "description": "Search text, such as a song title or artist.",
}

_GRAPHQL_CAPABILITIES.extend(
    [
        _cap(
            "buffer.move_to_bottom",
            "Move a queued post to the bottom of its channel queue.",
            {"post_id": _post_id_prop()},
            ["post_id"],
            "posts:write",
            destructive=True,
        ),
        _cap(
            "buffer.revert_approval_request",
            "Withdraw a pending approval request, returning the post to a plain draft.",
            {
                "post_id": _post_id_prop(
                    "Post ID, from buffer.list_posts with status needs_approval."
                )
            },
            ["post_id"],
            "posts:write",
            destructive=True,
        ),
        _cap(
            "buffer.get_instagram_audio",
            "Refresh one Instagram audio track's metadata and preview links.",
            {
                "channel_id": _INSTAGRAM_CHANNEL_PROP,
                "audio_id": {
                    "type": "string",
                    "description": "Meta audio ID, from an Instagram audio search or catalog.",
                },
            },
            ["channel_id", "audio_id"],
            "posts:read",
        ),
        _cap(
            "buffer.list_instagram_audio_catalog",
            "List trending Instagram music and original sounds for a Reel.",
            {"channel_id": _INSTAGRAM_CHANNEL_PROP},
            ["channel_id"],
            "posts:read",
        ),
        _cap(
            "buffer.search_instagram_audio_catalog",
            "Search Instagram music and original sounds together.",
            {"channel_id": _INSTAGRAM_CHANNEL_PROP, "query": _AUDIO_QUERY_PROP},
            ["channel_id", "query"],
            "posts:read",
        ),
        _cap(
            "buffer.search_instagram_audio",
            "Search one Instagram audio catalog: music or original sounds.",
            {
                "channel_id": _INSTAGRAM_CHANNEL_PROP,
                "audio_type": _AUDIO_TYPE_PROP,
                "query": _AUDIO_QUERY_PROP,
            },
            ["channel_id", "audio_type", "query"],
            "posts:read",
        ),
        _cap(
            "buffer.list_trending_instagram_audio",
            "List Meta's trending Instagram audio in one catalog.",
            {"channel_id": _INSTAGRAM_CHANNEL_PROP, "audio_type": _AUDIO_TYPE_PROP},
            ["channel_id", "audio_type"],
            "posts:read",
        ),
    ]
)

CAPABILITIES.extend(_GRAPHQL_CAPABILITIES)

_SCOPE_LABELS = {
    "account:read": "View account information, organizations and channels",
    "account:write": "Update account and channel settings",
    "posts:read": "View posts, the queue, tags, content items and templates",
    "posts:write": "Create and manage posts, tags, content items and templates",
    "ideas:read": "View ideas",
    "ideas:write": "Create and manage ideas",
    "snippets:read": "View hashtag snippets",
    "snippets:write": "Create and manage hashtag snippets",
}

_OFFLINE_ACCESS_OPTION = {
    "scope": "offline_access",
    "label": "Stay connected (refresh tokens)",
    "capabilities": [cap["capability_id"] for cap in CAPABILITIES],
    "default": True,
}

CAPABILITIES[0]["scope_options"] = [_OFFLINE_ACCESS_OPTION] + [
    {
        "scope": scope,
        "label": label,
        "capabilities": [
            cap["capability_id"]
            for cap in CAPABILITIES
            if cap["required_scopes"] == [scope]
        ],
        "default": scope.endswith(":read"),
    }
    for scope, label in _SCOPE_LABELS.items()
]
