"""LastPass Enterprise Admin API capability declarations.

These are plain dicts — the clawband_connector package converts them to proto
messages internally. LastPass uses API key auth (provisioning hash), not OAuth.
"""

_USERNAME_PROP = {
    "type": "string",
    "description": "Email address of the user. Sourced from lastpass.get_users.",
    "x-enum-from": "lastpass.get_users",
    "x-enum-value-path": "$.items[*].username",
    "x-enum-label-path": "$.items[*].username",
}

_PAGE_SIZE_PROP = {
    "type": "integer",
    "minimum": 1,
    "description": "Rows per page fetched from LastPass. Omit to fetch everything in one call.",
}

_PAGE_INDEX_PROP = {
    "type": "integer",
    "minimum": 0,
    "default": 0,
    "description": "Zero-based page number to fetch. Requires page_size.",
}

_ATTRIBS_PROP = {
    "type": "object",
    "additionalProperties": {"type": "string"},
    "description": "Custom directory attributes such as Department, keyed by attribute name.",
}

_GROUP_PROP = {
    "type": "string",
    "description": "Name of the group. Sourced from lastpass.get_groups.",
    "x-enum-from": "lastpass.get_groups",
    "x-enum-value-path": "$.items[*].name",
    "x-enum-label-path": "$.items[*].name",
}


CAPABILITIES = [
    {
        "capability_id": "lastpass.get_users",
        "provider": "lastpass",
        "description": "List users in the LastPass enterprise account",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "username": {
                    "type": "string",
                    "description": "Filter by specific username (email)",
                },
                "disabled": {
                    "type": "boolean",
                    "description": "Filter by disabled status",
                },
                "max_results": {
                    "type": "integer",
                    "minimum": 1,
                    "description": (
                        "Client-side cap on returned users. Use page_size "
                        "and page_index to page upstream."
                    ),
                },
                "page_size": _PAGE_SIZE_PROP,
                "page_index": _PAGE_INDEX_PROP,
            },
        },
        "required_scopes": ["admin"],
        "scope_options": [
            {
                "scope": "admin",
                "label": "Enterprise admin access",
                "capabilities": [
                    "lastpass.get_users",
                    "lastpass.add_user",
                    "lastpass.delete_user",
                    "lastpass.get_groups",
                    "lastpass.add_user_to_group",
                    "lastpass.remove_user_from_group",
                    "lastpass.reset_password",
                    "lastpass.disable_mfa",
                    "lastpass.get_activity",
                    "lastpass.get_shared_folders",
                    "lastpass.get_detailed_shared_folders",
                    "lastpass.update_user",
                    "lastpass.reinvite_user",
                    "lastpass.disable_user",
                    "lastpass.enable_user",
                    "lastpass.update_user_email",
                    "lastpass.require_password_change",
                    "lastpass.destroy_user_sessions",
                ],
                "default": True,
            },
        ],
    },
    {
        "capability_id": "lastpass.add_user",
        "provider": "lastpass",
        "description": "Provision a new user (sends invitation email)",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "username": {
                    "type": "string",
                    "description": "Email address of the user to provision",
                },
                "fullname": {
                    "type": "string",
                    "description": "Full name of the user",
                },
                "groups": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Groups to add the user to",
                },
                "attribs": _ATTRIBS_PROP,
            },
            "required": ["username"],
        },
        "required_scopes": ["admin"],
    },
    {
        "capability_id": "lastpass.delete_user",
        "provider": "lastpass",
        "description": "Deprovision a user from the enterprise account",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "username": _USERNAME_PROP,
                "action": {
                    "type": "integer",
                    "description": "0=deactivate, 1=remove, 2=delete entirely (irreversible)",
                    "enum": [0, 1, 2],
                    "default": 0,
                },
            },
            "required": ["username"],
        },
        "required_scopes": ["admin"],
    },
    {
        "capability_id": "lastpass.get_groups",
        "provider": "lastpass",
        "description": "List all groups in the enterprise account",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "max_results": {
                    "type": "integer",
                    "minimum": 1,
                    "description": ("Client-side cap on returned groups."),
                },
            },
        },
        "required_scopes": ["admin"],
    },
    {
        "capability_id": "lastpass.add_user_to_group",
        "provider": "lastpass",
        "description": "Add a user to a group (permission grant; maps to shared-folder access in most orgs)",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "username": _USERNAME_PROP,
                "group": _GROUP_PROP,
            },
            "required": ["username", "group"],
        },
        "required_scopes": ["admin"],
    },
    {
        "capability_id": "lastpass.remove_user_from_group",
        "provider": "lastpass",
        "description": "Remove a user from a group (permission revoke)",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "username": _USERNAME_PROP,
                "group": _GROUP_PROP,
            },
            "required": ["username", "group"],
        },
        "required_scopes": ["admin"],
    },
    {
        "capability_id": "lastpass.reset_password",
        "provider": "lastpass",
        "description": "Send a master password reset email to a user",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "username": _USERNAME_PROP,
            },
            "required": ["username"],
        },
        "required_scopes": ["admin"],
    },
    {
        "capability_id": "lastpass.disable_mfa",
        "provider": "lastpass",
        "description": "Disable multifactor authentication for a user (recovery surface; high blast radius)",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "username": _USERNAME_PROP,
            },
            "required": ["username"],
        },
        "required_scopes": ["admin"],
    },
    {
        "capability_id": "lastpass.get_activity",
        "provider": "lastpass",
        "description": "Get audit activity/event logs",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user": {
                    "type": "string",
                    "description": "Filter by username (email)",
                },
                "from_date": {
                    "type": "string",
                    "description": "Start of the range, as YYYY-MM-DD HH:MM:SS.",
                },
                "to_date": {
                    "type": "string",
                    "description": (
                        "End of the range, as YYYY-MM-DD HH:MM:SS. "
                        "Pass next_to_date here for the next page."
                    ),
                },
                "search": {
                    "type": "string",
                    "description": "Only return events whose action contains this text, such as login.",
                },
                "max_results": {
                    "type": "integer",
                    "minimum": 1,
                    "description": (
                        "Client-side cap on returned events. Page with "
                        "next_to_date from the previous response."
                    ),
                },
            },
        },
        "required_scopes": ["admin"],
    },
    {
        "capability_id": "lastpass.get_shared_folders",
        "provider": "lastpass",
        "description": "List shared folders in the enterprise account",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "max_results": {
                    "type": "integer",
                    "minimum": 1,
                    "description": (
                        "Client-side cap on returned folders. The LastPass "
                        "API has no native pagination."
                    ),
                },
            },
        },
        "required_scopes": ["admin"],
    },
    {
        "capability_id": "lastpass.get_detailed_shared_folders",
        "provider": "lastpass",
        "description": "List shared folders with member permissions and site names",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "page_size": _PAGE_SIZE_PROP,
                "page_index": _PAGE_INDEX_PROP,
                "max_results": {
                    "type": "integer",
                    "minimum": 1,
                    "description": "Client-side cap on returned folders.",
                },
            },
        },
        "required_scopes": ["admin"],
    },
    {
        "capability_id": "lastpass.update_user",
        "provider": "lastpass",
        "description": "Update a user's full name or custom directory attributes",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "username": _USERNAME_PROP,
                "fullname": {
                    "type": "string",
                    "description": "New full name shown for the user in LastPass.",
                },
                "attribs": _ATTRIBS_PROP,
            },
            "required": ["username"],
        },
        "required_scopes": ["admin"],
    },
    {
        "capability_id": "lastpass.reinvite_user",
        "provider": "lastpass",
        "description": "Resend the account activation invitation email to a user",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "username": _USERNAME_PROP,
            },
            "required": ["username"],
        },
        "required_scopes": ["admin"],
    },
    {
        "capability_id": "lastpass.disable_user",
        "provider": "lastpass",
        "description": "Disable a user so they can no longer log in",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "username": _USERNAME_PROP,
            },
            "required": ["username"],
        },
        "required_scopes": ["admin"],
    },
    {
        "capability_id": "lastpass.enable_user",
        "provider": "lastpass",
        "description": "Re-enable a previously disabled user",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "username": _USERNAME_PROP,
            },
            "required": ["username"],
        },
        "required_scopes": ["admin"],
    },
    {
        "capability_id": "lastpass.update_user_email",
        "provider": "lastpass",
        "description": "Change a user's email address (their LastPass username)",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "username": _USERNAME_PROP,
                "new_email": {
                    "type": "string",
                    "format": "email",
                    "description": "New email address to set for the user.",
                },
            },
            "required": ["username", "new_email"],
        },
        "required_scopes": ["admin"],
    },
    {
        "capability_id": "lastpass.require_password_change",
        "provider": "lastpass",
        "description": (
            "Require a user to change their master password at next login; "
            "also logs them out of all active sessions"
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "username": _USERNAME_PROP,
            },
            "required": ["username"],
        },
        "required_scopes": ["admin"],
    },
    {
        "capability_id": "lastpass.destroy_user_sessions",
        "provider": "lastpass",
        "description": "Log a user out of every active LastPass session",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "username": _USERNAME_PROP,
            },
            "required": ["username"],
        },
        "required_scopes": ["admin"],
    },
]
