"""Splitwise capability declarations.

Splitwise OAuth 2.0 has no fine-grained scopes — the token grants full
access to the user's data. We expose a single virtual scope
``splitwise:full`` so the consent / permissioning UX still has a knob.
"""

SCOPE_FULL = "splitwise:full"

_SCOPE_OPTIONS = [
    {
        "scope": SCOPE_FULL,
        "label": "Full access (Splitwise does not offer scopes)",
        "capabilities": [
            "splitwise.get_current_user",
            "splitwise.get_user",
            "splitwise.update_user",
            "splitwise.list_groups",
            "splitwise.get_group",
            "splitwise.create_group",
            "splitwise.delete_group",
            "splitwise.undelete_group",
            "splitwise.add_user_to_group",
            "splitwise.remove_user_from_group",
            "splitwise.list_friends",
            "splitwise.get_friend",
            "splitwise.create_friend",
            "splitwise.create_friends",
            "splitwise.delete_friend",
            "splitwise.list_expenses",
            "splitwise.get_expense",
            "splitwise.create_expense",
            "splitwise.update_expense",
            "splitwise.delete_expense",
            "splitwise.undelete_expense",
            "splitwise.record_payment",
            "splitwise.list_comments",
            "splitwise.create_comment",
            "splitwise.delete_comment",
            "splitwise.list_categories",
            "splitwise.list_currencies",
            "splitwise.get_notifications",
        ],
        "default": True,
    },
]


# ---- Reusable property builders --------------------------------------------


def _group_id_prop(*, allow_zero: bool = False) -> dict:
    prop = {
        "type": "integer",
        "description": "Splitwise group ID",
        "x-enum-from": "splitwise.list_groups",
        "x-enum-value-path": "$.groups[*].id",
        "x-enum-label-path": "$.groups[*].name",
    }
    if allow_zero:
        prop["x-enum-extra-values"] = [{"value": 0, "label": "No group (friends only)"}]
    return prop


def _friend_id_prop() -> dict:
    return {
        "type": "integer",
        "description": "Splitwise friend (user) ID",
        "x-enum-from": "splitwise.list_friends",
        "x-enum-value-path": "$.friends[*].id",
        "x-enum-label-path": "$.friends[*].first_name",
    }


def _category_id_prop() -> dict:
    return {
        "type": "integer",
        "description": "Splitwise expense category ID (flattened parent / child)",
        "x-enum-from": "splitwise.list_categories",
        "x-enum-value-path": "$.categories[*].id",
        "x-enum-label-path": "$.categories[*].name",
    }


# USD-only per platform v1 policy; existing non-USD groups will be read
# untouched but writes are pinned to USD to avoid silent FX surprises.
_CURRENCY_PROP = {
    "type": "string",
    "enum": ["USD"],
    "default": "USD",
    "description": "Currency code — Clawband v1 is USD-only.",
}


_USER_SHARE_SCHEMA = {
    "type": "object",
    "properties": {
        "user_id": {"type": "integer"},
        "first_name": {"type": "string"},
        "last_name": {"type": "string"},
        "email": {"type": "string", "format": "email"},
        "paid_share": {
            "type": "string",
            "description": "Decimal string, e.g. '23.45'",
        },
        "owed_share": {
            "type": "string",
            "description": "Decimal string, e.g. '23.45'",
        },
    },
}


CAPABILITIES = [
    # -- Identity -------------------------------------------------------------
    {
        "capability_id": "splitwise.get_current_user",
        "provider": "splitwise",
        "description": "Signed-in user identity and default currency",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [SCOPE_FULL],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "splitwise.get_user",
        "provider": "splitwise",
        "description": "Fetch another Splitwise user's public profile by ID",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": {
                    **_friend_id_prop(),
                    "description": "Splitwise user ID, from list_friends or a group's members",
                },
            },
            "required": ["user_id"],
        },
        "required_scopes": [SCOPE_FULL],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "splitwise.update_user",
        "provider": "splitwise",
        "description": "Update your profile, or that of a friend who has not signed up yet",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": {
                    **_friend_id_prop(),
                    "description": "User ID to edit, from get_current_user or list_friends",
                },
                "first_name": {"type": "string", "description": "New first name"},
                "last_name": {"type": "string", "description": "New last name"},
                "email": {
                    "type": "string",
                    "format": "email",
                    "description": "New email address",
                },
                "locale": {
                    "type": "string",
                    "description": "Language locale code, for example 'en' or 'de'",
                },
                "default_currency": {
                    "type": "string",
                    "enum": ["USD"],
                    "description": "Default currency for new expenses; Clawband v1 is USD-only",
                },
            },
            "required": ["user_id"],
        },
        "required_scopes": [SCOPE_FULL],
        "scope_options": _SCOPE_OPTIONS,
    },
    # -- Groups ---------------------------------------------------------------
    {
        "capability_id": "splitwise.list_groups",
        "provider": "splitwise",
        "description": "All groups the user belongs to (resolver feed for group_id)",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [SCOPE_FULL],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "splitwise.get_group",
        "provider": "splitwise",
        "description": "Fetch a single group by ID, with balances and debts",
        "parameter_schema": {
            "type": "object",
            "properties": {"group_id": _group_id_prop()},
            "required": ["group_id"],
        },
        "required_scopes": [SCOPE_FULL],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "splitwise.create_group",
        "provider": "splitwise",
        "description": "Create a new Splitwise group",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {"type": "string"},
                "group_type": {
                    "type": "string",
                    "enum": ["home", "apartment", "house", "trip", "couple", "other"],
                    "default": "other",
                },
                "simplify_by_default": {"type": "boolean", "default": False},
                "users": {
                    "type": "array",
                    "items": _USER_SHARE_SCHEMA,
                    "description": "Optional initial members",
                },
            },
            "required": ["name"],
        },
        "required_scopes": [SCOPE_FULL],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "splitwise.delete_group",
        "provider": "splitwise",
        "description": "Delete a group",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "group_id": _group_id_prop(),
            },
            "required": ["group_id"],
        },
        "required_scopes": [SCOPE_FULL],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "splitwise.undelete_group",
        "provider": "splitwise",
        "description": "Restore a deleted group",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "group_id": {
                    "type": "integer",
                    "description": "ID of the group before it was deleted",
                },
            },
            "required": ["group_id"],
        },
        "required_scopes": [SCOPE_FULL],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "splitwise.add_user_to_group",
        "provider": "splitwise",
        "description": "Invite a user to a group (by user_id or email)",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "group_id": _group_id_prop(),
                "user_id": _friend_id_prop(),
                "first_name": {"type": "string"},
                "last_name": {"type": "string"},
                "email": {"type": "string", "format": "email"},
            },
            "required": ["group_id"],
        },
        "required_scopes": [SCOPE_FULL],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "splitwise.remove_user_from_group",
        "provider": "splitwise",
        "description": "Remove a user from a group",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "group_id": _group_id_prop(),
                "user_id": {"type": "integer"},
            },
            "required": ["group_id", "user_id"],
        },
        "required_scopes": [SCOPE_FULL],
        "scope_options": _SCOPE_OPTIONS,
    },
    # -- Friends --------------------------------------------------------------
    {
        "capability_id": "splitwise.list_friends",
        "provider": "splitwise",
        "description": "The user's Splitwise friends (resolver feed for friend_id)",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [SCOPE_FULL],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "splitwise.get_friend",
        "provider": "splitwise",
        "description": "Fetch one friend's detail and balances",
        "parameter_schema": {
            "type": "object",
            "properties": {"friend_id": _friend_id_prop()},
            "required": ["friend_id"],
        },
        "required_scopes": [SCOPE_FULL],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "splitwise.create_friend",
        "provider": "splitwise",
        "description": "Add a friend by email, inviting them if they have no Splitwise account",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "email": {
                    "type": "string",
                    "format": "email",
                    "description": "Email address of the person to add",
                },
                "first_name": {
                    "type": "string",
                    "description": "First name; required when the person has no Splitwise account",
                },
                "last_name": {"type": "string", "description": "Last name, optional"},
            },
            "required": ["email"],
        },
        "required_scopes": [SCOPE_FULL],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "splitwise.create_friends",
        "provider": "splitwise",
        "description": "Add several friends at once by email",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "users": {
                    "type": "array",
                    "minItems": 1,
                    "description": "People to add, each with an email and optional names",
                    "items": {
                        "type": "object",
                        "properties": {
                            "email": {
                                "type": "string",
                                "format": "email",
                                "description": "Email address of the person to add",
                            },
                            "first_name": {
                                "type": "string",
                                "description": "First name; needed when they have no account",
                            },
                            "last_name": {
                                "type": "string",
                                "description": "Last name, optional",
                            },
                        },
                        "required": ["email"],
                    },
                },
            },
            "required": ["users"],
        },
        "required_scopes": [SCOPE_FULL],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "splitwise.delete_friend",
        "provider": "splitwise",
        "description": "End the friendship between you and a friend",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"friend_id": _friend_id_prop()},
            "required": ["friend_id"],
        },
        "required_scopes": [SCOPE_FULL],
        "scope_options": _SCOPE_OPTIONS,
    },
    # -- Expenses -------------------------------------------------------------
    {
        "capability_id": "splitwise.list_expenses",
        "provider": "splitwise",
        "description": "List expenses, optionally scoped to one group or friend",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "group_id": _group_id_prop(),
                "friend_id": _friend_id_prop(),
                "dated_after": {"type": "string", "format": "date-time"},
                "dated_before": {"type": "string", "format": "date-time"},
                "updated_after": {"type": "string", "format": "date-time"},
                "updated_before": {"type": "string", "format": "date-time"},
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 20,
                },
                "offset": {"type": "integer", "minimum": 0, "default": 0},
            },
        },
        "required_scopes": [SCOPE_FULL],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "splitwise.get_expense",
        "provider": "splitwise",
        "description": "Fetch one expense with full split detail",
        "parameter_schema": {
            "type": "object",
            "properties": {"expense_id": {"type": "integer"}},
            "required": ["expense_id"],
        },
        "required_scopes": [SCOPE_FULL],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "splitwise.create_expense",
        "provider": "splitwise",
        "description": (
            "Create an expense — either equal-split (split_equally=true with "
            "group_id) or custom (users[] with paid_share/owed_share that sum to cost)"
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "cost": {
                    "type": "string",
                    "description": "Total cost as a decimal string, e.g. '23.45'",
                },
                "description": {"type": "string"},
                "details": {"type": "string", "description": "Optional long notes"},
                "date": {"type": "string", "format": "date-time"},
                "repeat_interval": {
                    "type": "string",
                    "enum": [
                        "never",
                        "weekly",
                        "fortnightly",
                        "monthly",
                        "yearly",
                    ],
                    "default": "never",
                },
                "currency_code": _CURRENCY_PROP,
                "category_id": _category_id_prop(),
                "group_id": _group_id_prop(allow_zero=True),
                "split_equally": {
                    "type": "boolean",
                    "default": False,
                    "description": "If true, evenly split among all members of group_id",
                },
                "users": {
                    "type": "array",
                    "items": _USER_SHARE_SCHEMA,
                    "description": "Custom split — required when split_equally=false",
                },
            },
            "required": ["cost", "description"],
        },
        "required_scopes": [SCOPE_FULL],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "splitwise.update_expense",
        "provider": "splitwise",
        "description": "Edit an existing expense (any subset of the create fields)",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "expense_id": {
                    "type": "integer",
                    "x-enum-from": "splitwise.list_expenses",
                },
                "cost": {"type": "string"},
                "description": {"type": "string"},
                "details": {"type": "string"},
                "date": {"type": "string", "format": "date-time"},
                "repeat_interval": {
                    "type": "string",
                    "enum": [
                        "never",
                        "weekly",
                        "fortnightly",
                        "monthly",
                        "yearly",
                    ],
                },
                "currency_code": _CURRENCY_PROP,
                "category_id": _category_id_prop(),
                "group_id": _group_id_prop(allow_zero=True),
                "split_equally": {"type": "boolean"},
                "users": {"type": "array", "items": _USER_SHARE_SCHEMA},
            },
            "required": ["expense_id"],
        },
        "required_scopes": [SCOPE_FULL],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "splitwise.delete_expense",
        "provider": "splitwise",
        "description": "Delete an expense",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "expense_id": {
                    "type": "integer",
                    "x-enum-from": "splitwise.list_expenses",
                },
            },
            "required": ["expense_id"],
        },
        "required_scopes": [SCOPE_FULL],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "splitwise.undelete_expense",
        "provider": "splitwise",
        "description": "Restore a deleted expense",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "expense_id": {"type": "integer"},
            },
            "required": ["expense_id"],
        },
        "required_scopes": [SCOPE_FULL],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "splitwise.record_payment",
        "provider": "splitwise",
        "description": (
            "Record a settle-up payment between two users. Wraps create_expense "
            "with payment=true so the agent doesn't have to construct the split."
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "from_user_id": {
                    "type": "integer",
                    "description": "The user who paid (sender of money)",
                },
                "to_user_id": {
                    "type": "integer",
                    "description": "The user who received the payment",
                },
                "cost": {
                    "type": "string",
                    "description": "Amount paid, decimal string e.g. '50.00'",
                },
                "description": {"type": "string", "default": "Payment"},
                "currency_code": _CURRENCY_PROP,
                "group_id": _group_id_prop(allow_zero=True),
                "date": {"type": "string", "format": "date-time"},
            },
            "required": ["from_user_id", "to_user_id", "cost"],
        },
        "required_scopes": [SCOPE_FULL],
        "scope_options": _SCOPE_OPTIONS,
    },
    # -- Comments -------------------------------------------------------------
    {
        "capability_id": "splitwise.list_comments",
        "provider": "splitwise",
        "description": "Read comments on an expense",
        "parameter_schema": {
            "type": "object",
            "properties": {"expense_id": {"type": "integer"}},
            "required": ["expense_id"],
        },
        "required_scopes": [SCOPE_FULL],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "splitwise.create_comment",
        "provider": "splitwise",
        "description": "Add a comment to an expense",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "expense_id": {"type": "integer"},
                "content": {"type": "string"},
            },
            "required": ["expense_id", "content"],
        },
        "required_scopes": [SCOPE_FULL],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "splitwise.delete_comment",
        "provider": "splitwise",
        "description": "Delete a comment from an expense",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "comment_id": {
                    "type": "integer",
                    "description": "Comment ID, from list_comments on the expense",
                },
            },
            "required": ["comment_id"],
        },
        "required_scopes": [SCOPE_FULL],
        "scope_options": _SCOPE_OPTIONS,
    },
    # -- Reference data -------------------------------------------------------
    {
        "capability_id": "splitwise.list_categories",
        "provider": "splitwise",
        "description": (
            "Splitwise's expense categories, flattened to 'Parent / Child' labels "
            "(resolver feed for category_id)"
        ),
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [SCOPE_FULL],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "splitwise.list_currencies",
        "provider": "splitwise",
        "description": "Currency codes Splitwise supports",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [SCOPE_FULL],
        "scope_options": _SCOPE_OPTIONS,
    },
    # -- Notifications --------------------------------------------------------
    {
        "capability_id": "splitwise.get_notifications",
        "provider": "splitwise",
        "description": "Recent notifications (new expense, comment, settle-up, etc.)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "updated_after": {"type": "string", "format": "date-time"},
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 20,
                },
            },
        },
        "required_scopes": [SCOPE_FULL],
        "scope_options": _SCOPE_OPTIONS,
    },
]
