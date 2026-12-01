"""Capability declarations for the Zapier NLA connector."""

CAPABILITIES = [
    {
        "capability_id": "zapier_nla.list_actions",
        "provider": "zapier_nla",
        "description": "List exposed Zapier NLA actions available to the authenticated user",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "page_size": {
                    "type": "integer",
                    "description": "Optional page size to pass through to the upstream API",
                },
                "cursor": {
                    "type": "string",
                    "description": "Optional cursor returned by a previous call as next_cursor",
                },
            },
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "zapier_nla.execute_action",
        "provider": "zapier_nla",
        "description": "Execute a Zapier NLA action using natural language instructions (guess mode: AI fills parameters automatically).",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "action_id": {
                    "type": "string",
                    "description": "The ID of the exposed Zapier action to execute",
                },
                "instructions": {
                    "type": "string",
                    "description": "Natural language instructions for executing the action (e.g. 'Send an email to bob@example.com saying hello')",
                },
            },
            "required": ["action_id", "instructions"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "zapier_nla.preview_action",
        "provider": "zapier_nla",
        "description": "Preview a Zapier NLA action execution without running it (confirm mode: shows what would happen).",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "action_id": {
                    "type": "string",
                    "description": "The ID of the exposed Zapier action to preview",
                },
                "instructions": {
                    "type": "string",
                    "description": "Natural language instructions for the action",
                },
            },
            "required": ["action_id", "instructions"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "zapier_nla.get_execution_log",
        "provider": "zapier_nla",
        "description": "Get the execution log for a previously executed Zapier NLA action",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "execution_log_id": {
                    "type": "string",
                    "description": "The ID of the execution log entry to retrieve",
                },
            },
            "required": ["execution_log_id"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
]

from annotations import ANNOTATIONS
from constellation_connector import annotations as _annotations

CAPABILITIES = _annotations.apply(CAPABILITIES, ANNOTATIONS)
