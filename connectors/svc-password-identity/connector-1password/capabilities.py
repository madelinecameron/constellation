"""1Password Connect capability declarations."""

_VAULT_ID_PROP = {
    "type": "string",
    "description": "1Password vault id. Get one from one_password.list_vaults.",
    "x-enum-from": "one_password.list_vaults",
    "x-enum-value-path": "$.vaults[*].id",
    "x-enum-label-path": "$.vaults[*].name",
}

_ITEM_ID_PROP = {
    "type": "string",
    "description": "1Password item id. Get one from one_password.list_items.",
    "x-enum-from": "one_password.list_items",
    "x-enum-value-path": "$.items[*].id",
    "x-enum-label-path": "$.items[*].title",
}

_FILE_ID_PROP = {
    "type": "string",
    "description": "File id on the item. Get one from one_password.list_item_files.",
    "x-enum-from": "one_password.list_item_files",
    "x-enum-value-path": "$.files[*].id",
    "x-enum-label-path": "$.files[*].name",
}

_INLINE_CONTENT_PROP = {
    "type": "boolean",
    "default": False,
    "description": "Include base64 file content. The server only inlines files under its size cap.",
}

# Connect tokens are static; no scope strings. Surface read/write splits
# in the consent UI via scope_options for parity with other connectors.
_SCOPE_OPTIONS = [
    {
        "scope": "vault_read",
        "label": "Read items in your 1Password vaults",
        "capabilities": [
            "one_password.list_vaults",
            "one_password.get_vault",
            "one_password.list_items",
            "one_password.get_item",
            "one_password.health",
            "one_password.list_item_files",
            "one_password.get_item_file",
            "one_password.get_item_file_content",
        ],
        "default": True,
    },
    {
        "scope": "vault_write",
        "label": "Create, update, and delete 1Password items",
        "capabilities": [
            "one_password.create_item",
            "one_password.update_item",
            "one_password.delete_item",
            "one_password.patch_item",
        ],
        "default": False,
    },
    {
        "scope": "server_monitoring",
        "label": "View Connect Server health, metrics, and request activity",
        "capabilities": [
            "one_password.get_server_health",
            "one_password.get_metrics",
            "one_password.list_activity",
        ],
        "default": False,
    },
]


_FIELD_SCHEMA = {
    "type": "object",
    "properties": {
        "id": {"type": "string"},
        "label": {"type": "string"},
        "type": {
            "type": "string",
            "enum": [
                "STRING",
                "EMAIL",
                "URL",
                "DATE",
                "MONTH_YEAR",
                "MENU",
                "CONCEALED",
                "OTP",
                "ADDRESS",
                "PHONE",
                "CREDIT_CARD_TYPE",
                "REFERENCE",
            ],
        },
        "purpose": {
            "type": "string",
            "enum": ["", "USERNAME", "PASSWORD", "NOTES"],
        },
        "section_id": {"type": "string"},
        "value": {"type": "string"},
        "generate": {"type": "boolean"},
    },
}


CAPABILITIES = [
    {
        "capability_id": "one_password.health",
        "provider": "1password",
        "description": "Check the Connect Server is reachable",
        "parameter_schema": {"type": "object"},
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "one_password.list_vaults",
        "provider": "1password",
        "description": "List the vaults this Connect token has access to",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "filter": {
                    "type": "string",
                    "description": 'SCIM filter on vault name, e.g. name eq "Work".',
                },
                "max_results": {
                    "type": "integer",
                    "minimum": 1,
                    "description": (
                        "Client-side cap on returned vaults. 1Password "
                        "Connect's /v1/vaults has no native pagination."
                    ),
                },
            },
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "one_password.get_vault",
        "provider": "1password",
        "description": "Fetch metadata for a single vault",
        "parameter_schema": {
            "type": "object",
            "properties": {"vault_id": _VAULT_ID_PROP},
            "required": ["vault_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "one_password.list_items",
        "provider": "1password",
        "description": "List items in a vault (metadata only)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "vault_id": _VAULT_ID_PROP,
                "filter": {
                    "type": "string",
                    "description": 'SCIM filter on title or tag, e.g. tag eq "dev".',
                },
                "max_results": {
                    "type": "integer",
                    "minimum": 1,
                    "description": (
                        "Client-side cap on returned items. 1Password "
                        "Connect's /v1/vaults/{id}/items has no native "
                        "pagination; narrow upstream with filter."
                    ),
                },
            },
            "required": ["vault_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "one_password.get_item",
        "provider": "1password",
        "description": "Fetch a single item with all fields",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "vault_id": _VAULT_ID_PROP,
                "item_id": _ITEM_ID_PROP,
            },
            "required": ["vault_id", "item_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "one_password.create_item",
        "provider": "1password",
        "description": "Create a new item",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "vault_id": _VAULT_ID_PROP,
                "title": {"type": "string"},
                "category": {
                    "type": "string",
                    "enum": [
                        "LOGIN",
                        "PASSWORD",
                        "SECURE_NOTE",
                        "CREDIT_CARD",
                        "BANK_ACCOUNT",
                        "API_CREDENTIAL",
                        "DOCUMENT",
                        "SSH_KEY",
                        "DATABASE",
                        "EMAIL_ACCOUNT",
                        "DRIVER_LICENSE",
                        "PASSPORT",
                        "OUTDOOR_LICENSE",
                        "WIRELESS_ROUTER",
                        "SERVER",
                        "SOFTWARE_LICENSE",
                        "MEDICAL_RECORD",
                    ],
                },
                "tags": {"type": "array", "items": {"type": "string"}},
                "urls": {
                    "type": "array",
                    "items": {"anyOf": [{"type": "string"}, {"type": "object"}]},
                },
                "fields": {"type": "array", "items": _FIELD_SCHEMA},
            },
            "required": ["vault_id", "title", "category"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "one_password.update_item",
        "provider": "1password",
        "description": "Update an item (PUT, replaces fields/tags/urls when supplied).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "vault_id": _VAULT_ID_PROP,
                "item_id": _ITEM_ID_PROP,
                "title": {"type": "string"},
                "category": {"type": "string"},
                "tags": {"type": "array", "items": {"type": "string"}},
                "urls": {"type": "array"},
                "fields": {"type": "array", "items": _FIELD_SCHEMA},
            },
            "required": ["vault_id", "item_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "one_password.delete_item",
        "provider": "1password",
        "description": "Delete an item",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "vault_id": _VAULT_ID_PROP,
                "item_id": _ITEM_ID_PROP,
            },
            "required": ["vault_id", "item_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "one_password.patch_item",
        "provider": "1password",
        "description": (
            "Change specific item fields with JSON Patch operations, without "
            "replacing the whole item"
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "vault_id": _VAULT_ID_PROP,
                "item_id": _ITEM_ID_PROP,
                "operations": {
                    "type": "array",
                    "minItems": 1,
                    "description": "Patch operations applied in order to the item.",
                    "items": {
                        "type": "object",
                        "properties": {
                            "op": {
                                "type": "string",
                                "enum": ["add", "remove", "replace"],
                                "description": "add or replace sets the value at path; remove deletes it.",
                            },
                            "path": {
                                "type": "string",
                                "description": "JSON Pointer into the item, e.g. /fields/password/value.",
                            },
                            "value": {
                                "description": "New value for add or replace. Omit for remove.",
                            },
                        },
                        "required": ["op", "path"],
                    },
                },
            },
            "required": ["vault_id", "item_id", "operations"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "one_password.list_item_files",
        "provider": "1password",
        "description": "List the files attached to an item",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "vault_id": _VAULT_ID_PROP,
                "item_id": _ITEM_ID_PROP,
                "inline_content": _INLINE_CONTENT_PROP,
            },
            "required": ["vault_id", "item_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "one_password.get_item_file",
        "provider": "1password",
        "description": "Fetch one file attached to an item, optionally with its content",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "vault_id": _VAULT_ID_PROP,
                "item_id": _ITEM_ID_PROP,
                "file_id": _FILE_ID_PROP,
                "inline_content": _INLINE_CONTENT_PROP,
            },
            "required": ["vault_id", "item_id", "file_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "one_password.get_item_file_content",
        "provider": "1password",
        "description": "Download one file attached to an item as base64, up to 5 MB",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "vault_id": _VAULT_ID_PROP,
                "item_id": _ITEM_ID_PROP,
                "file_id": _FILE_ID_PROP,
            },
            "required": ["vault_id", "item_id", "file_id"],
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "one_password.get_server_health",
        "provider": "1password",
        "description": "Report the Connect Server version and the state of its dependencies",
        "parameter_schema": {"type": "object"},
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "one_password.get_metrics",
        "provider": "1password",
        "description": "Fetch the Connect Server's Prometheus metrics as plain text",
        "parameter_schema": {"type": "object"},
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "one_password.list_activity",
        "provider": "1password",
        "description": "List recent API requests made to the Connect Server, newest first",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "default": 50,
                    "description": "How many requests to return per page.",
                },
                "offset": {
                    "type": "integer",
                    "minimum": 0,
                    "default": 0,
                    "description": "How many requests to skip. Use next_offset from the previous page.",
                },
            },
        },
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
]

from annotations import ANNOTATIONS
from constellation_connector import annotations as _annotations

CAPABILITIES = _annotations.apply(CAPABILITIES, ANNOTATIONS)
