"""Effect and scope annotations for the Buffer capabilities."""

SCOPE_ROLES = [
    {
        "name": "organization",
        "label": "Buffer organization",
        "description": "Organization ID (from list_organizations) whose content the call acts on",
        "case_insensitive": False,
    },
    {
        "name": "channel",
        "label": "Buffer channel",
        "description": "Channel ID (from list_channels) of the social account the call acts on",
        "case_insensitive": False,
    },
]

ANNOTATIONS = {
    "buffer.add_post_to_content_item": {"effect": "write"},
    "buffer.approve_post": {"effect": "write"},
    "buffer.create_content_item": {
        "effect": "write",
        "scopes": {"organization_id": "organization"},
    },
    "buffer.create_content_item_draft": {
        "effect": "write",
        "scopes": {"organization_id": "organization"},
    },
    "buffer.create_idea": {
        "effect": "write",
        "scopes": {"organization_id": "organization"},
    },
    "buffer.create_post": {"effect": "write"},
    "buffer.create_post_template": {
        "effect": "write",
        "scopes": {"organization_id": "organization"},
    },
    "buffer.create_snippet": {
        "effect": "write",
        "scopes": {"organization_id": "organization"},
    },
    "buffer.create_tag": {
        "effect": "write",
        "scopes": {"organization_id": "organization"},
    },
    "buffer.delete_content_item": {"effect": "destructive"},
    "buffer.delete_post": {"effect": "destructive"},
    "buffer.delete_post_template": {"effect": "destructive"},
    "buffer.delete_snippet": {
        "effect": "destructive",
        "scopes": {"organization_id": "organization"},
    },
    "buffer.delete_tag": {"effect": "destructive"},
    "buffer.get_account": {"effect": "read", "unscoped": True},
    "buffer.get_channel": {"effect": "read", "scopes": {"channel_id": "channel"}},
    "buffer.get_configuration": {
        "effect": "read",
        "scopes": {"organization_id": "organization"},
    },
    "buffer.get_content_item": {"effect": "read"},
    "buffer.get_daily_posting_limits": {"effect": "read"},
    "buffer.get_instagram_audio": {
        "effect": "read",
        "scopes": {"channel_id": "channel"},
    },
    "buffer.get_post": {"effect": "read"},
    "buffer.get_post_template": {"effect": "read"},
    "buffer.get_posting_schedule": {
        "effect": "read",
        "scopes": {"channel_id": "channel"},
    },
    "buffer.get_tag": {"effect": "read"},
    "buffer.list_channels": {
        "effect": "read",
        "scopes": {"organization_id": "organization"},
    },
    "buffer.list_content_items": {
        "effect": "read",
        "scopes": {"organization_id": "organization"},
    },
    "buffer.list_idea_groups": {
        "effect": "read",
        "scopes": {"organization_id": "organization"},
    },
    "buffer.list_ideas": {
        "effect": "read",
        "scopes": {"organization_id": "organization"},
    },
    "buffer.list_instagram_audio_catalog": {
        "effect": "read",
        "scopes": {"channel_id": "channel"},
    },
    "buffer.list_organizations": {"effect": "read"},
    "buffer.list_post_analytics": {
        "effect": "read",
        "scopes": {"channel_id": "channel", "organization_id": "organization"},
    },
    "buffer.list_post_templates": {
        "effect": "read",
        "scopes": {"organization_id": "organization"},
    },
    "buffer.list_posts": {
        "effect": "read",
        "scopes": {"channel_id": "channel", "organization_id": "organization"},
    },
    "buffer.list_snippets": {
        "effect": "read",
        "scopes": {"organization_id": "organization"},
    },
    "buffer.list_tags": {
        "effect": "read",
        "scopes": {"organization_id": "organization"},
    },
    "buffer.list_trending_instagram_audio": {
        "effect": "read",
        "scopes": {"channel_id": "channel"},
    },
    "buffer.move_to_bottom": {"effect": "write"},
    "buffer.move_to_top": {"effect": "write"},
    "buffer.promote_content_item_draft": {"effect": "destructive"},
    "buffer.remove_post_from_content_item": {"effect": "write"},
    "buffer.request_approval": {"effect": "write"},
    "buffer.revert_approval_request": {"effect": "write"},
    "buffer.search_instagram_audio": {
        "effect": "read",
        "scopes": {"channel_id": "channel"},
    },
    "buffer.search_instagram_audio_catalog": {
        "effect": "read",
        "scopes": {"channel_id": "channel"},
    },
    "buffer.share_now": {"effect": "write"},
    "buffer.update_content_item": {"effect": "write"},
    "buffer.update_content_item_draft": {"effect": "destructive"},
    "buffer.update_post": {"effect": "write"},
    "buffer.update_post_template": {"effect": "write"},
    "buffer.update_posting_schedule": {
        "effect": "write",
        "scopes": {"channel_id": "channel"},
    },
    "buffer.update_snippet": {
        "effect": "write",
        "scopes": {"organization_id": "organization"},
    },
    "buffer.update_tag": {"effect": "write"},
}
