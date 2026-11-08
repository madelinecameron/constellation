"""Pushover capability declarations.

Schema spec: SCHEMA.md in this directory. Audit findings:
svc-notifications/docs/agent-permissioning/pushover.md.
"""

# Pushover uses static app token + user key; no OAuth scope strings exist.
# Scope groupings here are connector-local, matching the platform convention.
_SCOPE_OPTIONS = [
    {
        "scope": "pushover_send",
        "label": "Send push notifications and glances to the configured user",
        "capabilities": [
            "pushover.send_message",
            "pushover.send_glance",
        ],
        "default": True,
    },
    {
        "scope": "pushover_read",
        "label": "Read Pushover metadata (sounds, user validation, receipts, limits)",
        "capabilities": [
            "pushover.validate_user",
            "pushover.list_sounds",
            "pushover.get_receipt",
            "pushover.get_app_limits",
            "pushover.get_license_credits",
        ],
        "default": True,
    },
    {
        "scope": "pushover_emergency_admin",
        "label": "Cancel in-flight emergency (priority=2) notifications",
        "capabilities": [
            "pushover.cancel_emergency",
            "pushover.cancel_emergency_by_tag",
        ],
        "default": False,
    },
    {
        "scope": "pushover_groups_read",
        "label": "List delivery groups and read their member user keys",
        "capabilities": ["pushover.list_groups", "pushover.get_group"],
        "default": False,
    },
    {
        "scope": "pushover_groups_admin",
        "label": "Create and rename delivery groups and manage their members",
        "capabilities": [
            "pushover.create_group",
            "pushover.rename_group",
            "pushover.add_group_user",
            "pushover.remove_group_user",
            "pushover.disable_group_user",
            "pushover.enable_group_user",
        ],
        "default": False,
    },
    {
        "scope": "pushover_licenses_admin",
        "label": "Spend the app's prepaid license credits on user accounts",
        "capabilities": ["pushover.assign_license"],
        "default": False,
    },
    {
        "scope": "pushover_subscriptions_admin",
        "label": "Move existing user keys onto a Pushover subscription",
        "capabilities": ["pushover.migrate_subscription"],
        "default": False,
    },
]


# -- Shared property builders (see SCHEMA.md) ----------------------------


def _user_prop():
    # Pushover has no list-users endpoint — the app token is bound to whatever
    # user/group keys the operator pastes in. Resolver is inert; permissioning
    # falls to free-text allowlist on the user key string.
    return {
        "type": "string",
        "description": (
            "Pushover user or group key (30-char alphanumeric). Optional. "
            "Defaults to credentials.user_key."
        ),
    }


def _device_prop():
    return {
        "type": "string",
        "description": (
            "Optional device name to target a single device on the user's "
            "account. Comma-separated for multiple. Resolver-bind to "
            "pushover.validate_user.devices when a user key is selected."
        ),
        "x-enum-from": "pushover.validate_user",
        "x-enum-value-path": "$.devices[*]",
        "x-enum-label-path": "$.devices[*]",
    }


def _priority_prop():
    return {
        "type": "integer",
        "enum": [-2, -1, 0, 1, 2],
        "description": (
            "Message priority. -2=lowest (silent), -1=low, 0=normal, "
            "1=high (bypass quiet hours), 2=emergency (repeats until ack, "
            "requires retry+expire, returns a receipt)."
        ),
    }


def _sound_prop():
    return {
        "type": "string",
        "description": "Notification sound id (use pushover.list_sounds).",
        "x-enum-from": "pushover.list_sounds",
        "x-enum-value-path": "$.sounds[*].id",
        "x-enum-label-path": "$.sounds[*].label",
    }


def _group_prop():
    return {
        "type": "string",
        "pattern": "^[A-Za-z0-9_-]{1,64}$",
        "description": "Group key from pushover.list_groups.",
        "x-enum-from": "pushover.list_groups",
        "x-enum-value-path": "$.groups[*].group",
        "x-enum-label-path": "$.groups[*].name",
    }


def _member_user_prop():
    return {
        "type": "string",
        "pattern": "^[A-Za-z0-9_-]{1,64}$",
        "description": "Pushover user key of the member, from the user or from pushover.get_group.",
    }


def _member_device_prop():
    return {
        "type": "string",
        "maxLength": 25,
        "description": "Optional device name on that user's account. Blank means all devices.",
    }


_CONFIRM_PROP = {
    "type": "boolean",
    "enum": [True, False],
    "description": "Must be explicitly set to true to perform this destructive operation.",
}


CAPABILITIES = [
    {
        "capability_id": "pushover.send_message",
        "provider": "pushover",
        "description": (
            "Send a push notification to a Pushover user or group. Supports "
            "priorities -2..2, HTML/URL formatting, sound selection, device "
            "targeting, and base64 image attachments."
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "message": {
                    "type": "string",
                    "maxLength": 1024,
                    "description": "Notification body (required, ≤1024 chars).",
                },
                "title": {
                    "type": "string",
                    "maxLength": 250,
                    "description": "Optional title (defaults to app name).",
                },
                "user": _user_prop(),
                "priority": _priority_prop(),
                "sound": _sound_prop(),
                "device": _device_prop(),
                "url": {
                    "type": "string",
                    "format": "uri",
                    "maxLength": 512,
                    "description": "Supplementary URL shown in the notification.",
                },
                "url_title": {
                    "type": "string",
                    "maxLength": 100,
                    "description": "Display text for the URL.",
                },
                "html": {
                    "type": "boolean",
                    "description": (
                        "Render message as limited HTML (Pushover allowlist: "
                        "b/i/u/a/font/color). Mutually exclusive with monospace."
                    ),
                },
                "monospace": {
                    "type": "boolean",
                    "description": "Show the message in a monospace font. Cannot be combined with html.",
                },
                "timestamp": {
                    "type": "integer",
                    "description": "Unix epoch seconds to override delivery time.",
                },
                "ttl": {
                    "type": "integer",
                    "minimum": 1,
                    "description": "Auto-delete the notification after N seconds.",
                },
                "retry": {
                    "type": "integer",
                    "minimum": 30,
                    "description": "Priority=2 only: retry interval in seconds (≥30).",
                },
                "expire": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": 10800,
                    "description": "Priority=2 only: stop retrying after N seconds (≤10800).",
                },
                "callback": {
                    "type": "string",
                    "format": "uri",
                    "description": "Priority=2 only: URL Pushover hits when the user acknowledges.",
                },
                "tags": {
                    "type": "string",
                    "maxLength": 1024,
                    "description": "Priority=2 only: comma-separated tags you pick, used to cancel by tag later.",
                },
                "attachment_base64": {
                    "type": "string",
                    "description": (
                        "Optional image attachment, base64-encoded. Sent as "
                        "the attachment_base64 form field. Capped at 2.5MB by "
                        "Pushover."
                    ),
                },
                "attachment_type": {
                    "type": "string",
                    "description": "MIME type for attachment_base64 (default image/jpeg).",
                },
                "confirm": _CONFIRM_PROP,
            },
            "required": ["message", "confirm"],
        },
        "required_scopes": ["pushover_send"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "pushover.send_glance",
        "provider": "pushover",
        "description": (
            "Update an Apple Watch glance widget (title/text/subtext/count/"
            "percent). Glances are rate-limited; suitable for status displays."
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user": _user_prop(),
                "title": {"type": "string", "maxLength": 100},
                "text": {"type": "string", "maxLength": 100},
                "subtext": {"type": "string", "maxLength": 100},
                "count": {
                    "type": "integer",
                    "description": "Numeric value (e.g. unread count).",
                },
                "percent": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": 100,
                    "description": "Progress percentage (0-100).",
                },
                "device": _device_prop(),
            },
        },
        "required_scopes": ["pushover_send"],
    },
    {
        "capability_id": "pushover.validate_user",
        "provider": "pushover",
        "description": (
            "Validate that a user/group key is active for the app token and "
            "list the user's registered devices. Use to pre-flight a "
            "credential before sending."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user": _user_prop(),
                "device": {
                    "type": "string",
                    "description": "Optional device name to validate.",
                },
            },
        },
        "required_scopes": ["pushover_read"],
    },
    {
        "capability_id": "pushover.list_sounds",
        "provider": "pushover",
        "description": (
            "List the available notification sounds for this app token. "
            "Source for the sound resolver on send_message."
        ),
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["pushover_read"],
    },
    {
        "capability_id": "pushover.get_app_limits",
        "provider": "pushover",
        "description": (
            "Show the app token's monthly message limit, how many messages "
            "remain, and when the counter resets."
        ),
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["pushover_read"],
    },
    {
        "capability_id": "pushover.get_receipt",
        "provider": "pushover",
        "description": (
            "Look up delivery state for a priority=2 (emergency) message by "
            "receipt id. Reports acknowledgement, expiry, and callback status."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "receipt": {
                    "type": "string",
                    "description": "Receipt id from a prior send_message response.",
                },
            },
            "required": ["receipt"],
        },
        "required_scopes": ["pushover_read"],
    },
    {
        "capability_id": "pushover.cancel_emergency",
        "provider": "pushover",
        "description": (
            "Cancel an in-flight emergency (priority=2) notification by "
            "receipt id, stopping further retries. No effect on already-"
            "delivered or already-acknowledged messages."
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "receipt": {
                    "type": "string",
                    "description": "Receipt id from a prior send_message response.",
                },
            },
            "required": ["receipt"],
        },
        "required_scopes": ["pushover_emergency_admin"],
    },
    {
        "capability_id": "pushover.cancel_emergency_by_tag",
        "provider": "pushover",
        "description": (
            "Stop retries on every in-flight emergency message with this tag. "
            "cancelled_count may be null."
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "tag": {
                    "type": "string",
                    "minLength": 1,
                    "maxLength": 255,
                    "description": "One tag passed in the tags field of a prior emergency send_message.",
                },
                "confirm": _CONFIRM_PROP,
            },
            "required": ["tag", "confirm"],
        },
        "required_scopes": ["pushover_emergency_admin"],
    },
    {
        "capability_id": "pushover.list_groups",
        "provider": "pushover",
        "description": (
            "List the delivery groups owned by this app token's account, with "
            "each group's key and name."
        ),
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["pushover_groups_read"],
    },
    {
        "capability_id": "pushover.get_group",
        "provider": "pushover",
        "description": (
            "Show a delivery group's name and members (user key, device, memo, "
            "disabled flag)."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {"group": _group_prop()},
            "required": ["group"],
        },
        "required_scopes": ["pushover_groups_read"],
    },
    {
        "capability_id": "pushover.create_group",
        "provider": "pushover",
        "description": (
            "Create a new delivery group and return its group key, which can be "
            "used as a send_message user."
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "minLength": 1,
                    "maxLength": 200,
                    "description": "Name for the new group, chosen by you.",
                },
                "confirm": _CONFIRM_PROP,
            },
            "required": ["name", "confirm"],
        },
        "required_scopes": ["pushover_groups_admin"],
    },
    {
        "capability_id": "pushover.rename_group",
        "provider": "pushover",
        "description": "Change a delivery group's display name. The group key stays the same.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "group": _group_prop(),
                "name": {
                    "type": "string",
                    "minLength": 1,
                    "maxLength": 200,
                    "description": "New name for the group, chosen by you.",
                },
                "confirm": _CONFIRM_PROP,
            },
            "required": ["group", "name", "confirm"],
        },
        "required_scopes": ["pushover_groups_admin"],
    },
    {
        "capability_id": "pushover.add_group_user",
        "provider": "pushover",
        "description": (
            "Add a user, or one of their devices, to a delivery group so they get "
            "group messages."
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "group": _group_prop(),
                "user": _member_user_prop(),
                "device": _member_device_prop(),
                "memo": {
                    "type": "string",
                    "maxLength": 200,
                    "description": "Optional note about this member, shown in the group list.",
                },
                "confirm": _CONFIRM_PROP,
            },
            "required": ["group", "user", "confirm"],
        },
        "required_scopes": ["pushover_groups_admin"],
    },
    {
        "capability_id": "pushover.remove_group_user",
        "provider": "pushover",
        "description": (
            "Remove a user from a delivery group. Without a device, every entry "
            "for that user is removed."
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "group": _group_prop(),
                "user": _member_user_prop(),
                "device": _member_device_prop(),
                "confirm": _CONFIRM_PROP,
            },
            "required": ["group", "user", "confirm"],
        },
        "required_scopes": ["pushover_groups_admin"],
    },
    {
        "capability_id": "pushover.disable_group_user",
        "provider": "pushover",
        "description": (
            "Temporarily stop a group member from receiving group messages "
            "without removing them."
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "group": _group_prop(),
                "user": _member_user_prop(),
                "device": _member_device_prop(),
                "confirm": _CONFIRM_PROP,
            },
            "required": ["group", "user", "confirm"],
        },
        "required_scopes": ["pushover_groups_admin"],
    },
    {
        "capability_id": "pushover.enable_group_user",
        "provider": "pushover",
        "description": (
            "Re-enable a group member that was disabled so they receive group "
            "messages again."
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "group": _group_prop(),
                "user": _member_user_prop(),
                "device": _member_device_prop(),
                "confirm": _CONFIRM_PROP,
            },
            "required": ["group", "user", "confirm"],
        },
        "required_scopes": ["pushover_groups_admin"],
    },
    {
        "capability_id": "pushover.get_license_credits",
        "provider": "pushover",
        "description": (
            "Show how many prepaid Pushover license credits remain on this app "
            "token. Does not spend any."
        ),
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["pushover_read"],
    },
    {
        "capability_id": "pushover.assign_license",
        "provider": "pushover",
        "description": (
            "Spend one prepaid credit to license an account for one platform. "
            "Cannot be undone."
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user": {
                    "type": "string",
                    "description": "Pushover user key to license. Give this or email, not both.",
                },
                "email": {
                    "type": "string",
                    "format": "email",
                    "description": "Pushover account email to license. Give this or user, not both.",
                },
                "os": {
                    "type": "string",
                    "enum": ["Android", "iOS", "Desktop"],
                    "description": "Platform to license. Omit to license the first platform the user registers.",
                },
                "confirm": _CONFIRM_PROP,
            },
            "required": ["confirm"],
        },
        "required_scopes": ["pushover_licenses_admin"],
    },
    {
        "capability_id": "pushover.migrate_subscription",
        "provider": "pushover",
        "description": (
            "Move a user key onto one of your subscriptions and return the new "
            "key to send to."
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "subscription": {
                    "type": "string",
                    "minLength": 1,
                    "description": "Subscription code shown on the subscription's page in your Pushover dashboard.",
                },
                "user": _user_prop(),
                "device_name": {
                    "type": "string",
                    "maxLength": 25,
                    "description": "Optional device name to limit the subscription to one device.",
                },
                "sound": _sound_prop(),
                "confirm": _CONFIRM_PROP,
            },
            "required": ["subscription", "confirm"],
        },
        "required_scopes": ["pushover_subscriptions_admin"],
    },
]
