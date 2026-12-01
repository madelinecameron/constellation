"""Privacy.com capability declarations."""

SCOPE_PRIVACY_READ = "privacy_read"
SCOPE_PRIVACY_WRITE = "privacy_write"
SCOPE_PRIVACY_SHARE = "privacy_share"

_SCOPE_OPTIONS = [
    {
        "scope": SCOPE_PRIVACY_READ,
        "label": "View Privacy cards, transactions, funding sources, events",
        "capabilities": [
            "privacy.list_cards",
            "privacy.get_card",
            "privacy.list_transactions",
            "privacy.get_transaction",
            "privacy.list_funding_sources",
            "privacy.list_events",
            "privacy.get_event",
            "privacy.get_status",
        ],
        "default": True,
    },
    {
        "scope": SCOPE_PRIVACY_WRITE,
        "label": "Create and modify Privacy virtual cards",
        "capabilities": ["privacy.create_card", "privacy.update_card"],
        "default": False,
    },
    {
        "scope": SCOPE_PRIVACY_SHARE,
        "label": "Email full card details to another person",
        "capabilities": ["privacy.share_card"],
        "default": False,
    },
]


def _card_token_ref():
    return {"type": "string", "x-enum-from": "privacy.list_cards"}


def _page():
    return {
        "type": "integer",
        "minimum": 1,
        "default": 1,
        "description": "Page number to return, starting at 1.",
    }


def _page_size(description="Number of entries per page, up to 1000."):
    return {
        "type": "integer",
        "minimum": 1,
        "maximum": 1000,
        "default": 50,
        "description": description,
    }


def _capped_page_size():
    return _page_size("Number of entries per page. Values above 100 are sent as 100.")


def _created_after(noun):
    return {
        "type": "string",
        "description": f"Only {noun} created after this ISO 8601 date or date-time (UTC).",
    }


def _created_before(noun):
    return {
        "type": "string",
        "description": f"Only {noun} created before this ISO 8601 date or date-time (UTC).",
    }


def _account_token():
    return {
        "type": "string",
        "description": "Privacy account token to filter by, for multi-account programs.",
    }


def _funding_token_ref():
    return {
        "type": "string",
        "x-enum-from": "privacy.list_funding_sources",
        "description": "Funding source token from list_funding_sources to charge for this card.",
    }


_SPEND_LIMIT_DURATIONS = ["TRANSACTION", "MONTHLY", "ANNUALLY", "FOREVER"]

CAPABILITIES = [
    {
        "capability_id": "privacy.list_cards",
        "provider": "privacy",
        "description": "List virtual cards",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "page": _page(),
                "page_size": _capped_page_size(),
                "state": {
                    "type": "string",
                    "enum": ["OPEN", "PAUSED", "CLOSED"],
                    "description": "Keep only cards in this state from the fetched page.",
                },
                "begin": _created_after("cards"),
                "end": _created_before("cards"),
                "account_token": _account_token(),
            },
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "privacy.get_card",
        "provider": "privacy",
        "description": "Fetch a single card",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "token": {
                    **_card_token_ref(),
                    "description": "Card token from list_cards.",
                }
            },
            "required": ["token"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "privacy.create_card",
        "provider": "privacy",
        "description": "Create a virtual card",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "type": {
                    "type": "string",
                    "enum": [
                        "SINGLE_USE",
                        "MERCHANT_LOCKED",
                        "UNLOCKED",
                        "DIGITAL_WALLET",
                    ],
                    "description": "Card type. UNLOCKED needs extra account privileges.",
                },
                "memo": {
                    "type": "string",
                    "description": "Friendly name to identify the card.",
                },
                "spend_limit": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "Spend limit in cents (2500 = $25.00). Larger authorizations are declined.",
                    "x-constellation-presence-sensitive": True,
                },
                "spend_limit_duration": {
                    "type": "string",
                    "enum": _SPEND_LIMIT_DURATIONS,
                    "description": "Period the spend limit applies to.",
                },
                "state": {
                    "type": "string",
                    "enum": ["OPEN", "PAUSED"],
                    "description": "Initial card state. Defaults to OPEN.",
                },
                "funding_token": _funding_token_ref(),
                "exp_month": {
                    "type": "string",
                    "pattern": "^(0[1-9]|1[0-2])$",
                    "description": "Two digit expiry month (MM). Generated when omitted.",
                },
                "exp_year": {
                    "type": "string",
                    "pattern": "^[0-9]{4}$",
                    "description": "Four digit expiry year (YYYY). Generated when omitted.",
                },
            },
            "required": ["type"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "privacy.update_card",
        "provider": "privacy",
        "description": "Update card state, limit, memo, or funding source",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "token": {
                    **_card_token_ref(),
                    "description": "Card token from list_cards.",
                },
                "memo": {
                    "type": "string",
                    "description": "New friendly name for the card.",
                },
                "spend_limit": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "New spend limit in cents (2500 = $25.00).",
                    "x-constellation-presence-sensitive": True,
                },
                "spend_limit_duration": {
                    "type": "string",
                    "enum": _SPEND_LIMIT_DURATIONS,
                    "description": "Period the spend limit applies to.",
                },
                "state": {
                    "type": "string",
                    "enum": ["OPEN", "PAUSED", "CLOSED"],
                    "description": "New card state. CLOSED is permanent.",
                },
                "funding_token": _funding_token_ref(),
            },
            "required": ["token"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "privacy.share_card",
        "provider": "privacy",
        "description": "Email a secure link with full card details to a recipient",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "token": {
                    **_card_token_ref(),
                    "description": "Card token from list_cards.",
                },
                "recipient_email": {
                    "type": "string",
                    "format": "email",
                    "description": "Email address that receives the card details link.",
                },
                "theme": {
                    "type": "string",
                    "enum": ["DEFAULT", "PRIVACY", "CONFETTI"],
                    "description": "Visual theme of the shared card page. Defaults to DEFAULT.",
                },
            },
            "required": ["token", "recipient_email"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "privacy.list_transactions",
        "provider": "privacy",
        "description": "List transactions",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "page": _page(),
                "page_size": _capped_page_size(),
                "approval_status": {
                    "type": "string",
                    "description": "Legacy approval status filter. Prefer result.",
                },
                "result": {
                    "type": "string",
                    "enum": ["APPROVED", "DECLINED"],
                    "description": "Only return approved or declined transactions.",
                },
                "card_token": {
                    **_card_token_ref(),
                    "description": "Only transactions on this card, from list_cards.",
                },
                "begin": _created_after("transactions"),
                "end": _created_before("transactions"),
            },
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "privacy.get_transaction",
        "provider": "privacy",
        "description": "Fetch a single transaction",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "transaction_token": {
                    "type": "string",
                    "x-enum-from": "privacy.list_transactions",
                    "description": "Transaction token from list_transactions.",
                }
            },
            "required": ["transaction_token"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "privacy.list_funding_sources",
        "provider": "privacy",
        "description": "List funding sources (bank accounts)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "page": _page(),
                "page_size": _page_size(),
                "account_token": _account_token(),
            },
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "privacy.list_events",
        "provider": "privacy",
        "description": "List webhook events (delivery history)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "begin": {
                    "type": "string",
                    "description": "Only events created on or after this time (ISO 8601).",
                },
                "end": {
                    "type": "string",
                    "description": "Only events created before this time (ISO 8601).",
                },
                "event_types": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Event types to include, such as card.created.",
                },
                "page_size": _page_size(),
                "starting_after": {
                    "type": "string",
                    "description": "Event token from list_events to page forward from.",
                },
                "ending_before": {
                    "type": "string",
                    "description": "Event token from list_events to page backward from.",
                },
            },
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "privacy.get_event",
        "provider": "privacy",
        "description": "Fetch a single webhook event",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "event_token": {
                    "type": "string",
                    "x-enum-from": "privacy.list_events",
                    "description": "Event token from list_events.",
                }
            },
            "required": ["event_token"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "privacy.get_status",
        "provider": "privacy",
        "description": "Check that the Privacy API is up (does not validate the API key)",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
]

from annotations import ANNOTATIONS
from constellation_connector import annotations as _annotations

CAPABILITIES = _annotations.apply(CAPABILITIES, ANNOTATIONS)
