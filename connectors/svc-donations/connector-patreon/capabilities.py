"""Patreon capability declarations.

Patreon uses space-delimited OAuth 2.0 scopes. Several scopes have an
``[email]`` / ``[creator]`` variant — we expose them as separate ``scope_option``
rows so a user granting "members" can independently opt in to member emails.
"""

# --- Scopes -----------------------------------------------------------------

SCOPE_IDENTITY = "identity"
SCOPE_IDENTITY_EMAIL = "identity[email]"
SCOPE_IDENTITY_MEMBERSHIPS = "identity.memberships"
SCOPE_CAMPAIGNS = "campaigns"
SCOPE_CAMPAIGNS_MEMBERS = "campaigns.members"
SCOPE_CAMPAIGNS_MEMBERS_EMAIL = "campaigns.members[email]"
SCOPE_CAMPAIGNS_MEMBERS_ADDRESS = "campaigns.members.address"
SCOPE_CAMPAIGNS_POSTS = "campaigns.posts"
SCOPE_WEBHOOK = "w:campaigns.webhook"
SCOPE_LIVES = "campaigns.lives"
SCOPE_LIVES_WRITE = "w:campaigns.lives"

_IDENTITY = [SCOPE_IDENTITY]
_PLEDGES = [SCOPE_IDENTITY, SCOPE_IDENTITY_MEMBERSHIPS]
_CAMPAIGNS = [SCOPE_CAMPAIGNS]
_MEMBERS = [SCOPE_CAMPAIGNS_MEMBERS]
_POSTS = [SCOPE_CAMPAIGNS_POSTS]
_WEBHOOKS = [SCOPE_WEBHOOK]
_LIVES = [SCOPE_LIVES]
_LIVES_WRITE = [SCOPE_LIVES_WRITE]


_SCOPE_OPTIONS = [
    {
        "scope": SCOPE_IDENTITY,
        "label": "Read your Patreon name and profile",
        "capabilities": ["patreon.get_identity"],
        "default": True,
    },
    {
        "scope": SCOPE_IDENTITY_EMAIL,
        "label": "Include your email address",
        "capabilities": ["patreon.get_identity"],
        "default": False,
    },
    {
        "scope": SCOPE_IDENTITY_MEMBERSHIPS,
        "label": "Read which campaigns you pledge to (patron view)",
        "capabilities": ["patreon.list_my_pledges", "patreon.get_identity"],
        "default": False,
    },
    {
        "scope": SCOPE_CAMPAIGNS,
        "label": "Read your campaigns, tiers, goals, and benefits (creator view)",
        "capabilities": [
            "patreon.list_my_campaigns",
            "patreon.get_campaign",
            "patreon.list_tiers",
            "patreon.list_goals",
            "patreon.list_benefits",
            "patreon.list_live_access_rules",
        ],
        "default": False,
    },
    {
        "scope": SCOPE_CAMPAIGNS_MEMBERS,
        "label": "Read members (patrons) of your campaigns",
        "capabilities": ["patreon.list_members", "patreon.get_member"],
        "default": False,
    },
    {
        "scope": SCOPE_CAMPAIGNS_MEMBERS_EMAIL,
        "label": "Include member email addresses",
        "capabilities": ["patreon.list_members", "patreon.get_member"],
        "default": False,
    },
    {
        "scope": SCOPE_CAMPAIGNS_MEMBERS_ADDRESS,
        "label": "Read member shipping addresses",
        "capabilities": ["patreon.get_member"],
        "default": False,
    },
    {
        "scope": SCOPE_CAMPAIGNS_POSTS,
        "label": "Read posts on your campaigns",
        "capabilities": ["patreon.list_posts", "patreon.get_post"],
        "default": False,
    },
    {
        "scope": SCOPE_LIVES,
        "label": "Read your livestreams",
        "capabilities": ["patreon.get_live"],
        "default": False,
    },
    {
        "scope": SCOPE_LIVES_WRITE,
        "label": "Schedule, start, and end livestreams",
        "capabilities": ["patreon.create_live", "patreon.update_live_state"],
        "default": False,
    },
    {
        "scope": SCOPE_WEBHOOK,
        "label": "Manage webhooks on your campaigns",
        "capabilities": [
            "patreon.list_webhooks",
            "patreon.create_webhook",
            "patreon.update_webhook",
            "patreon.delete_webhook",
        ],
        "default": False,
    },
]


# --- Shared property builders ------------------------------------------------


_WEBHOOK_TRIGGERS = [
    "members:create",
    "members:update",
    "members:delete",
    "members:pledge:create",
    "members:pledge:update",
    "members:pledge:delete",
    "posts:publish",
    "posts:update",
    "posts:delete",
]


def _webhook_id_prop():
    return {
        "type": "string",
        "description": "Webhook ID from patreon.list_webhooks",
        "x-enum-from": "patreon.list_webhooks",
        "x-enum-value-path": "$.webhooks[*].id",
        "x-enum-label-path": "$.webhooks[*].uri",
    }


def _campaign_id_prop():
    return {
        "type": "string",
        "description": "Patreon campaign ID owned by the signed-in user",
        "x-enum-from": "patreon.list_my_campaigns",
        "x-enum-value-path": "$.campaigns[*].id",
        "x-enum-label-path": "$.campaigns[*].creation_name",
    }


# --- Capabilities ------------------------------------------------------------

CAPABILITIES = [
    {
        "capability_id": "patreon.get_identity",
        "provider": "patreon",
        "description": "Get the signed-in Patreon user; optionally include memberships and campaigns",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "include_memberships": {
                    "type": "boolean",
                    "default": True,
                    "description": "Fold memberships, campaigns and tiers into the response",
                }
            },
        },
        "required_scopes": _IDENTITY,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "patreon.list_my_pledges",
        "provider": "patreon",
        "description": "List campaigns the signed-in user pledges to and at what tier (patron view)",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": _PLEDGES,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "patreon.list_my_campaigns",
        "provider": "patreon",
        "description": "List campaigns owned by the signed-in user (creator view)",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": _CAMPAIGNS,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "patreon.get_campaign",
        "provider": "patreon",
        "description": "Fetch a single campaign with tiers, goals, benefits, and creator",
        "parameter_schema": {
            "type": "object",
            "properties": {"campaign_id": _campaign_id_prop()},
            "required": ["campaign_id"],
        },
        "required_scopes": _CAMPAIGNS,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "patreon.list_tiers",
        "provider": "patreon",
        "description": "List reward tiers on a campaign",
        "parameter_schema": {
            "type": "object",
            "properties": {"campaign_id": _campaign_id_prop()},
            "required": ["campaign_id"],
        },
        "required_scopes": _CAMPAIGNS,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "patreon.list_goals",
        "provider": "patreon",
        "description": "List funding/follower goals on a campaign",
        "parameter_schema": {
            "type": "object",
            "properties": {"campaign_id": _campaign_id_prop()},
            "required": ["campaign_id"],
        },
        "required_scopes": _CAMPAIGNS,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "patreon.list_benefits",
        "provider": "patreon",
        "description": "List benefits on a campaign with delivery counts and the tiers that grant them",
        "parameter_schema": {
            "type": "object",
            "properties": {"campaign_id": _campaign_id_prop()},
            "required": ["campaign_id"],
        },
        "required_scopes": _CAMPAIGNS,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "patreon.list_members",
        "provider": "patreon",
        "description": "List members (patrons) of a campaign owned by the signed-in user",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "campaign_id": _campaign_id_prop(),
                "patron_status": {
                    "type": "string",
                    "enum": ["active_patron", "declined_patron", "former_patron"],
                    "description": "Filter members by current patron status",
                },
                "page_size": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 1000,
                    "default": 100,
                    "description": "Members per page; capped at 500 when pledge history is included",
                },
                "cursor": {
                    "type": "string",
                    "description": "Cursor returned by a previous call",
                },
                "include_pledge_history": {
                    "type": "boolean",
                    "default": False,
                    "description": "Fold each member's pledge events into the response",
                },
            },
            "required": ["campaign_id"],
        },
        "required_scopes": _MEMBERS,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "patreon.get_member",
        "provider": "patreon",
        "description": "Fetch a single member with pledge history (and address, if scope granted)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "member_id": {
                    "type": "string",
                    "description": "Member ID from patreon.list_members",
                }
            },
            "required": ["member_id"],
        },
        "required_scopes": _MEMBERS,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "patreon.list_posts",
        "provider": "patreon",
        "description": "List posts on a campaign (paginated)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "campaign_id": _campaign_id_prop(),
                "page_size": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 20,
                },
                "cursor": {"type": "string"},
            },
            "required": ["campaign_id"],
        },
        "required_scopes": _POSTS,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "patreon.get_post",
        "provider": "patreon",
        "description": "Fetch a single post with body content",
        "parameter_schema": {
            "type": "object",
            "properties": {"post_id": {"type": "string"}},
            "required": ["post_id"],
        },
        "required_scopes": _POSTS,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "patreon.list_live_access_rules",
        "provider": "patreon",
        "description": "List who-can-watch rules for livestreams on a campaign (tiers, patrons, public)",
        "parameter_schema": {
            "type": "object",
            "properties": {"campaign_id": _campaign_id_prop()},
            "required": ["campaign_id"],
        },
        "required_scopes": _CAMPAIGNS,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "patreon.create_live",
        "provider": "patreon",
        "description": "Schedule or start a livestream; returns the RTMP URL and stream key",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "title": {
                    "type": "string",
                    "description": "Livestream title shown to patrons",
                },
                "description": {
                    "type": "string",
                    "description": "Optional livestream description shown to patrons",
                },
                "state": {
                    "type": "string",
                    "enum": ["pre_live", "live"],
                    "default": "pre_live",
                    "description": "pre_live schedules the stream; live starts it now",
                },
                "scheduled_for": {
                    "type": "string",
                    "format": "date-time",
                    "description": "UTC ISO 8601 start time; required when state is pre_live",
                },
                "live_access_rule_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "minItems": 1,
                    "description": "Access rule IDs from patreon.list_live_access_rules",
                },
            },
            "required": ["title", "live_access_rule_ids"],
        },
        "required_scopes": _LIVES_WRITE,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "patreon.get_live",
        "provider": "patreon",
        "description": "Fetch a livestream's state and RTMP URL (stream key is masked)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "live_id": {
                    "type": "string",
                    "description": "Livestream ID returned by patreon.create_live",
                }
            },
            "required": ["live_id"],
        },
        "required_scopes": _LIVES,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "patreon.update_live_state",
        "provider": "patreon",
        "description": "Move a livestream from pre_live to live, or from live to live_ended",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "live_id": {
                    "type": "string",
                    "description": "Livestream ID returned by patreon.create_live",
                },
                "state": {
                    "type": "string",
                    "enum": ["live", "live_ended"],
                    "description": "New state; live_ended is final and cannot be undone",
                },
            },
            "required": ["live_id", "state"],
        },
        "required_scopes": _LIVES_WRITE,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "patreon.list_webhooks",
        "provider": "patreon",
        "description": "List webhooks registered on your campaigns (signing secrets are scrubbed)",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": _WEBHOOKS,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "patreon.create_webhook",
        "provider": "patreon",
        "description": "Register a webhook for member/post events (returns signing secret once)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "campaign_id": _campaign_id_prop(),
                "uri": {
                    "type": "string",
                    "format": "uri",
                    "description": "HTTPS endpoint that will receive event payloads",
                },
                "triggers": {
                    "type": "array",
                    "items": {"type": "string", "enum": _WEBHOOK_TRIGGERS},
                    "minItems": 1,
                    "description": "Events that fire the webhook",
                },
            },
            "required": ["campaign_id", "uri", "triggers"],
        },
        "required_scopes": _WEBHOOKS,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "patreon.update_webhook",
        "provider": "patreon",
        "description": "Change a webhook's triggers or URI, or pause/unpause it",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "webhook_id": _webhook_id_prop(),
                "triggers": {
                    "type": "array",
                    "items": {"type": "string", "enum": _WEBHOOK_TRIGGERS},
                    "minItems": 1,
                    "description": "Replacement list of events that fire the webhook",
                },
                "uri": {
                    "type": "string",
                    "format": "uri",
                    "description": "New HTTPS endpoint that will receive event payloads",
                },
                "paused": {
                    "type": "boolean",
                    "description": "Pause delivery, or false to resume; queued events resend only after failures",
                },
            },
            "required": ["webhook_id"],
        },
        "required_scopes": _WEBHOOKS,
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "patreon.delete_webhook",
        "provider": "patreon",
        "description": "Remove a webhook from your campaign (destructive)",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "webhook_id": _webhook_id_prop(),
            },
            "required": ["webhook_id"],
        },
        "required_scopes": _WEBHOOKS,
        "scope_options": _SCOPE_OPTIONS,
    },
]

from annotations import ANNOTATIONS
from constellation_connector import annotations as _annotations

CAPABILITIES = _annotations.apply(CAPABILITIES, ANNOTATIONS)
