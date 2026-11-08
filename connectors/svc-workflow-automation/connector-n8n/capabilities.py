"""Capability declarations for the n8n connector.

Spec: ../docs/n8n.md
Provider: n8n (self-hosted or n8n Cloud). Base URL is user-supplied (credential
field ``instance_url``); auth is ``X-N8N-API-KEY`` header.
"""

PROVIDER = "n8n"

# --- Shared property builders ----------------------------------------------


def _workflow_id_prop() -> dict:
    return {
        "type": "string",
        "description": "n8n workflow ID",
        "x-enum-from": "n8n.list_workflows",
        "x-enum-value-path": "$.data[*].id",
        "x-enum-label-path": "$.data[*].name",
    }


def _tag_id_prop() -> dict:
    return {
        "type": "string",
        "description": "Tag ID from list_tags",
        "x-enum-from": "n8n.list_tags",
        "x-enum-value-path": "$.data[*].id",
        "x-enum-label-path": "$.data[*].name",
    }


def _limit_prop() -> dict:
    return {"type": "integer", "minimum": 1, "maximum": 250, "default": 100}


def _cursor_prop() -> dict:
    return {"type": "string", "description": "Pagination cursor from a prior response"}


def _project_id_prop(description: str = "Project ID from list_projects") -> dict:
    return {
        "type": "string",
        "description": description,
        "x-enum-from": "n8n.list_projects",
        "x-enum-value-path": "$.data[*].id",
        "x-enum-label-path": "$.data[*].name",
    }


def _user_id_prop(description: str = "User ID from list_users") -> dict:
    return {
        "type": "string",
        "description": description,
        "x-enum-from": "n8n.list_users",
        "x-enum-value-path": "$.data[*].id",
        "x-enum-label-path": "$.data[*].email",
    }


def _credential_id_prop() -> dict:
    return {
        "type": "string",
        "description": "Credential ID from list_credentials",
        "x-enum-from": "n8n.list_credentials",
        "x-enum-value-path": "$.data[*].id",
        "x-enum-label-path": "$.data[*].name",
    }


def _credential_only_schema() -> dict:
    return {
        "type": "object",
        "properties": {"credential_id": _credential_id_prop()},
        "required": ["credential_id"],
    }


def _global_role_prop() -> dict:
    return {
        "type": "string",
        "minLength": 1,
        "description": "Global role slug (e.g. global:member, global:admin, global:chatUser)",
    }


def _project_role_prop() -> dict:
    return {
        "type": "string",
        "minLength": 1,
        "description": "Project role slug (e.g. project:admin, project:editor, project:viewer)",
    }


def _project_only_schema() -> dict:
    return {
        "type": "object",
        "properties": {"project_id": _project_id_prop()},
        "required": ["project_id"],
    }


def _data_table_id_prop() -> dict:
    return {
        "type": "string",
        "description": "Data table ID from list_data_tables",
        "x-enum-from": "n8n.list_data_tables",
        "x-enum-value-path": "$.data[*].id",
        "x-enum-label-path": "$.data[*].name",
    }


def _column_id_prop() -> dict:
    return {"type": "string", "description": "Column ID from list_data_table_columns"}


def _column_type_prop() -> dict:
    return {
        "type": "string",
        "enum": ["string", "number", "boolean", "date"],
        "description": "Column data type",
    }


def _column_name_prop(description: str = "Column name (letters, digits, _)") -> dict:
    return {
        "type": "string",
        "minLength": 1,
        "maxLength": 63,
        "pattern": "^[a-zA-Z][a-zA-Z0-9_]*$",
        "description": description,
    }


def _row_filter_prop(description: str) -> dict:
    return {
        "type": "object",
        "description": description,
        "properties": {
            "type": {
                "type": "string",
                "enum": ["and", "or"],
                "default": "and",
                "description": "Whether every condition or any condition must match",
            },
            "filters": {
                "type": "array",
                "description": "Conditions on column values",
                "items": {
                    "type": "object",
                    "properties": {
                        "columnName": _column_name_prop("Column to compare"),
                        "condition": {
                            "type": "string",
                            "enum": [
                                "eq",
                                "neq",
                                "like",
                                "ilike",
                                "gt",
                                "gte",
                                "lt",
                                "lte",
                            ],
                            "description": "Comparison operator",
                        },
                        "value": {
                            "type": ["string", "number", "boolean", "null"],
                            "description": "Value to compare the column against",
                        },
                    },
                    "required": ["columnName", "condition"],
                },
            },
        },
        "required": ["filters"],
    }


def _data_table_schema(extra: dict | None = None, required: list | None = None) -> dict:
    return {
        "type": "object",
        "properties": {"data_table_id": _data_table_id_prop(), **(extra or {})},
        "required": ["data_table_id", *(required or [])],
    }


def _row_change_props() -> dict:
    return {
        "data": {
            "type": "object",
            "description": "Column values to write, keyed by column name",
        },
        "returnData": {
            "type": "boolean",
            "description": "Return the affected rows instead of a success flag",
        },
        "dryRun": {
            "type": "boolean",
            "description": "Preview the affected rows without changing anything",
        },
    }


def _idempotency_key_prop() -> dict:
    return {
        "type": "string",
        "minLength": 1,
        "maxLength": 128,
        "pattern": "^[\\x21-\\x7E]+$",
        "description": "Optional retry key. Reusing it returns the first result instead of acting twice.",
    }


def _workflow_only_schema() -> dict:
    return {
        "type": "object",
        "properties": {"workflow_id": _workflow_id_prop()},
        "required": ["workflow_id"],
    }


def _settings_cap(capability_id: str, description: str, properties: dict) -> dict:
    return {
        "capability_id": capability_id,
        "provider": PROVIDER,
        "description": description,
        "destructive": True,
        "parameter_schema": {"type": "object", "properties": properties},
        "required_scopes": [],
        "scope_options": [],
    }


def _read_cap(capability_id: str, description: str, schema: dict | None = None) -> dict:
    return {
        "capability_id": capability_id,
        "provider": PROVIDER,
        "description": description,
        "parameter_schema": schema or {"type": "object", "properties": {}},
        "required_scopes": [],
        "scope_options": [],
    }


def _write_cap(capability_id: str, description: str, schema: dict) -> dict:
    return {**_read_cap(capability_id, description, schema), "destructive": True}


def _bool(description: str) -> dict:
    return {"type": "boolean", "description": description}


def _str(description: str, **extra) -> dict:
    return {"type": "string", "description": description, **extra}


def _destination_id_prop() -> dict:
    return {
        "type": "string",
        "description": "Destination ID from list_log_streaming_destinations",
        "x-enum-from": "n8n.list_log_streaming_destinations",
        "x-enum-value-path": "$.data[*].id",
        "x-enum-label-path": "$.data[*].label",
    }


def _key_value_list_prop(description: str) -> dict:
    return {
        "type": "array",
        "description": description,
        "items": {
            "type": "object",
            "properties": {
                "name": _str("Parameter name"),
                "value": {
                    "type": ["string", "number", "boolean", "null"],
                    "description": "Parameter value",
                },
            },
            "required": ["name"],
        },
    }


def _destination_props() -> dict:
    return {
        "type": {
            "type": "string",
            "enum": ["webhook", "syslog", "sentry"],
            "description": "Where events are sent: an HTTP webhook, a syslog server or Sentry",
        },
        "label": _str("Name shown for the destination in n8n", minLength=1),
        "enabled": _bool("Whether the destination receives events"),
        "subscribedEvents": {
            "type": "array",
            "items": {"type": "string"},
            "description": "Event names or prefixes (e.g. n8n.workflow) from list_log_streaming_event_types",
        },
        "anonymizeAuditMessages": _bool(
            "Anonymize audit message payloads before sending"
        ),
        "circuitBreaker": {
            "type": "object",
            "description": "Pause delivery after repeated failures",
            "properties": {
                "maxFailures": {
                    "type": "integer",
                    "minimum": 1,
                    "description": "Failures allowed within the window before pausing",
                },
                "failureWindow": {
                    "type": "integer",
                    "minimum": 1,
                    "description": "Window in milliseconds over which failures are counted",
                },
            },
        },
        "url": _str("Webhook URL that receives each event (webhook only)"),
        "method": _str("HTTP method for the webhook request (e.g. POST)"),
        "sendHeaders": _bool("Attach custom headers to the webhook request"),
        "specifyHeaders": {
            "type": "string",
            "enum": ["keypair", "json"],
            "description": "Give headers as name/value pairs or as a JSON string",
        },
        "headerParameters": _key_value_list_prop(
            "Webhook headers when specifyHeaders is keypair"
        ),
        "jsonHeaders": _str(
            "Webhook headers as a JSON string when specifyHeaders is json"
        ),
        "sendQuery": _bool("Attach query parameters to the webhook request"),
        "specifyQuery": {
            "type": "string",
            "enum": ["keypair", "json"],
            "description": "Give query parameters as name/value pairs or as a JSON string",
        },
        "queryParameters": _key_value_list_prop(
            "Query parameters when specifyQuery is keypair"
        ),
        "jsonQuery": _str(
            "Query parameters as a JSON string when specifyQuery is json"
        ),
        "options": {
            "type": "object",
            "description": "Extra webhook request options",
            "properties": {
                "timeout": {
                    "type": "integer",
                    "minimum": 1,
                    "description": "Request timeout in milliseconds",
                },
                "allowUnauthorizedCerts": _bool(
                    "Accept self-signed or invalid TLS certificates"
                ),
                "queryParameterArrays": {
                    "type": "string",
                    "enum": ["indices", "brackets", "repeat"],
                    "description": "How array query values are written into the URL",
                },
                "redirect": {
                    "type": "object",
                    "description": "Redirect handling, as {redirect: {followRedirects, maxRedirects}}",
                },
                "proxy": {
                    "type": "object",
                    "description": "Outbound proxy, as {proxy: {protocol, host, port}}",
                },
                "socket": {
                    "type": "object",
                    "description": "Socket options: keepAlive, maxSockets, maxFreeSockets",
                },
            },
        },
        "host": _str("Syslog server host (syslog only)"),
        "port": {
            "type": "integer",
            "minimum": 1,
            "description": "Syslog server port (e.g. 514)",
        },
        "protocol": {
            "type": "string",
            "enum": ["udp", "tcp", "tls"],
            "description": "Syslog transport protocol",
        },
        "facility": {
            "type": "integer",
            "minimum": 0,
            "maximum": 23,
            "description": "Syslog facility code (e.g. 16 for Local0)",
        },
        "app_name": _str("Application name reported in syslog messages"),
        "tlsCa": _str("PEM CA certificate used when protocol is tls"),
        "dsn": _str("Sentry DSN from your Sentry project settings (sentry only)"),
    }


def _type_policy_capabilities(kind: str, label: str) -> list:
    selector_kinds = ["name", "package"]
    if kind == "credential_type":
        selector_kinds.append("extends")
    policy_list = f"n8n.list_{kind}_policies"

    def rules_prop(actions: list) -> dict:
        return {
            "type": "array",
            "description": f"Ordered rules; the first rule matching a {label} decides",
            "items": {
                "type": "object",
                "properties": {
                    "id": _str(
                        "Rule ID you choose, unique within the list", minLength=1
                    ),
                    "action": {
                        "type": "string",
                        "enum": actions,
                        "description": "What happens to a matching type",
                    },
                    "selector": {
                        "type": "object",
                        "description": f"Which {label}s the rule matches",
                        "properties": {
                            "kind": {
                                "type": "string",
                                "enum": selector_kinds,
                                "description": "Match by type name, by package or by parent type",
                            },
                            "value": _str(
                                "Type or package name (e.g. n8n-nodes-base.httpRequest)",
                                minLength=1,
                            ),
                        },
                        "required": ["kind", "value"],
                    },
                },
                "required": ["id", "action", "selector"],
            },
        }

    def version_prop(source: str) -> dict:
        return {
            "type": "integer",
            "minimum": 0,
            "description": f"Version from {source}; a stale value is rejected",
        }

    policy_id = {
        "type": "string",
        "description": f"Policy document ID from list_{kind}_policies",
        "x-enum-from": policy_list,
        "x-enum-value-path": "$.data[*].id",
        "x-enum-label-path": "$.data[*].id",
    }
    scope_id = _str(
        f"scopeId from get_{kind}_instance_policy or get_{kind}_project_policy"
    )
    all_actions = ["allow", "deny", "delegate"]
    project_actions = ["allow", "deny"]
    return [
        _read_cap(
            f"n8n.get_{kind}_instance_policy",
            f"Read the instance-wide {label} availability policy (preview API).",
        ),
        _write_cap(
            f"n8n.update_{kind}_instance_policy",
            f"Replace the instance-wide {label} availability policy (preview API).",
            {
                "type": "object",
                "properties": {
                    "rules": rules_prop(all_actions),
                    "defaultAction": {
                        "type": "string",
                        "enum": all_actions,
                        "description": "What happens to a type no rule matches",
                    },
                    "version": version_prop(f"get_{kind}_instance_policy"),
                },
                "required": ["rules", "defaultAction", "version"],
            },
        ),
        _read_cap(
            f"n8n.get_{kind}_project_policy",
            f"Read a project's own {label} availability policy (preview API).",
            _project_only_schema(),
        ),
        _write_cap(
            f"n8n.update_{kind}_project_policy",
            f"Replace a project's {label} availability policy (preview API).",
            {
                "type": "object",
                "properties": {
                    "project_id": _project_id_prop(),
                    "rules": rules_prop(project_actions),
                    "defaultAction": {
                        "type": "string",
                        "enum": project_actions,
                        "description": "What happens to a type no rule matches",
                    },
                    "version": version_prop(f"get_{kind}_project_policy"),
                },
                "required": ["project_id", "rules", "defaultAction", "version"],
            },
        ),
        _read_cap(
            policy_list,
            f"List reusable {label} policy documents (preview API).",
            {
                "type": "object",
                "properties": {"limit": _limit_prop(), "cursor": _cursor_prop()},
            },
        ),
        _write_cap(
            f"n8n.create_{kind}_policy",
            f"Create a reusable {label} policy document, not yet attached (preview API).",
            {
                "type": "object",
                "properties": {
                    "rules": rules_prop(all_actions),
                    "idempotency_key": _idempotency_key_prop(),
                },
                "required": ["rules"],
            },
        ),
        _read_cap(
            f"n8n.get_{kind}_policy",
            f"Get one {label} policy document (preview API).",
            {
                "type": "object",
                "properties": {"policy_id": policy_id},
                "required": ["policy_id"],
            },
        ),
        _write_cap(
            f"n8n.update_{kind}_policy",
            f"Replace the rules of a {label} policy document (preview API).",
            {
                "type": "object",
                "properties": {
                    "policy_id": policy_id,
                    "rules": rules_prop(all_actions),
                    "version": version_prop(f"get_{kind}_policy"),
                },
                "required": ["policy_id", "rules", "version"],
            },
        ),
        _write_cap(
            f"n8n.delete_{kind}_policy",
            f"Delete a {label} policy document that is not attached (preview API).",
            {
                "type": "object",
                "properties": {"policy_id": policy_id},
                "required": ["policy_id"],
            },
        ),
        _read_cap(
            f"n8n.get_{kind}_policy_attachments",
            f"List the {label} policy documents attached to a scope (preview API).",
            {
                "type": "object",
                "properties": {"scope_id": scope_id},
                "required": ["scope_id"],
            },
        ),
        _write_cap(
            f"n8n.replace_{kind}_policy_attachments",
            f"Replace every {label} policy document attached to a scope (preview API).",
            {
                "type": "object",
                "properties": {
                    "scope_id": scope_id,
                    "attachments": {
                        "type": "array",
                        "description": "Documents to attach; each policyId and (isFloor, priority) pair once",
                        "items": {
                            "type": "object",
                            "properties": {
                                "policyId": policy_id,
                                "priority": {
                                    "type": "integer",
                                    "description": "Evaluation order within its group (lower first)",
                                },
                                "isFloor": _bool(
                                    "Evaluate before all non-floor documents"
                                ),
                            },
                            "required": ["policyId", "priority", "isFloor"],
                        },
                    },
                    "version": version_prop(f"get_{kind}_policy_attachments"),
                },
                "required": ["scope_id", "attachments", "version"],
            },
        ),
    ]


def _promotion_provider_id_prop(
    description: str = "Provider ID from list_promotion_providers",
) -> dict:
    return {
        "type": "string",
        "description": description,
        "x-enum-from": "n8n.list_promotion_providers",
        "x-enum-value-path": "$.data[*].id",
        "x-enum-label-path": "$.data[*].name",
    }


def _promotion_connection_id_prop() -> dict:
    return {
        "type": "string",
        "description": "Connection ID from list_promotion_connections",
        "x-enum-from": "n8n.list_promotion_connections",
        "x-enum-value-path": "$.data[*].id",
        "x-enum-label-path": "$.data[*].name",
    }


def _promotion_direction_prop() -> dict:
    return {
        "type": "string",
        "enum": ["apply", "promote"],
        "description": "apply pulls from Git into n8n; promote pushes n8n to Git",
    }


def _promotion_connection_schema(
    extra: dict | None = None, required: list | None = None
) -> dict:
    return {
        "type": "object",
        "properties": {
            "connection_id": _promotion_connection_id_prop(),
            **(extra or {}),
        },
        "required": ["connection_id", *(required or [])],
    }


def _apply_config_prop() -> dict:
    return {
        "type": "object",
        "description": "Apply direction setup",
        "properties": {
            "name": _str("Display name (defaults to Apply)", maxLength=128),
            "branchName": _str("Git branch to import from", minLength=1, maxLength=255),
        },
        "required": ["branchName"],
    }


def _promote_config_props() -> dict:
    return {
        "name": _str("Display name (defaults to Promote)", maxLength=128),
        "baseBranchName": _str(
            "Git branch to push to or branch from", minLength=1, maxLength=255
        ),
        "createBranchOnPromotion": _bool(
            "Push each promotion to a new timestamped branch"
        ),
    }


def _expected_source_prop(description: str) -> dict:
    return {
        "type": "object",
        "description": description,
        "properties": {
            "configId": _str("configId from the reviewed changes or apply result"),
            "branchName": _str("branchName from the reviewed changes or apply result"),
            "commitSha": _str(
                "Full commit SHA from the reviewed changes or apply result"
            ),
        },
        "required": ["configId", "branchName", "commitSha"],
    }


def _workflow_ids_prop(description: str) -> dict:
    return {
        "type": "array",
        "minItems": 1,
        "uniqueItems": True,
        "items": {"type": "string"},
        "description": description,
    }


def _confirm_destructive_prop() -> dict:
    return _bool(
        "Also apply data table column removals and delete reported team projects"
    )


CAPABILITIES = [
    {
        "capability_id": "n8n.list_workflows",
        "provider": PROVIDER,
        "description": "List workflows on the n8n instance. Resolver source for workflow_id.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "active": {"type": "boolean", "description": "Filter by active state"},
                "tags": {
                    "type": "string",
                    "description": "Comma-separated tag names",
                },
                "name": {"type": "string", "description": "Substring filter on name"},
                "projectId": _project_id_prop("Only return workflows in this project"),
                "excludePinnedData": {
                    "type": "boolean",
                    "description": "Leave pinned test data out of each workflow",
                },
                "limit": _limit_prop(),
                "cursor": _cursor_prop(),
            },
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "n8n.get_workflow",
        "provider": PROVIDER,
        "description": "Fetch a workflow definition (nodes + connections).",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workflow_id": _workflow_id_prop(),
                "excludePinnedData": {
                    "type": "boolean",
                    "description": "Leave pinned test data out of the workflow",
                },
            },
            "required": ["workflow_id"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "n8n.create_workflow",
        "provider": PROVIDER,
        "description": "Create a workflow from a JSON definition.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "minLength": 1, "maxLength": 128},
                "nodes": {
                    "type": "array",
                    "description": "n8n node definitions",
                    "items": {"type": "object"},
                },
                "connections": {
                    "type": "object",
                    "description": "Node connection graph",
                },
                "settings": {"type": "object"},
                "staticData": {"type": "object"},
                "idempotency_key": _idempotency_key_prop(),
            },
            "required": ["name", "nodes", "connections"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "n8n.update_workflow",
        "provider": PROVIDER,
        "description": "Replace a workflow definition (full PUT).",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workflow_id": _workflow_id_prop(),
                "name": {"type": "string"},
                "nodes": {"type": "array", "items": {"type": "object"}},
                "connections": {"type": "object"},
                "settings": {"type": "object"},
                "staticData": {"type": "object"},
            },
            "required": ["workflow_id", "name", "nodes", "connections"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "n8n.delete_workflow",
        "provider": PROVIDER,
        "description": "Delete a workflow. Destructive.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workflow_id": _workflow_id_prop(),
            },
            "required": ["workflow_id"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "n8n.activate_workflow",
        "provider": PROVIDER,
        "description": "Activate a workflow (start its trigger). Destructive — workflow will start firing.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workflow_id": _workflow_id_prop(),
            },
            "required": ["workflow_id"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "n8n.deactivate_workflow",
        "provider": PROVIDER,
        "description": "Deactivate a workflow. Destructive — stops trigger firing.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workflow_id": _workflow_id_prop(),
            },
            "required": ["workflow_id"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "n8n.archive_workflow",
        "provider": PROVIDER,
        "description": "Archive a workflow (soft delete). Archived workflows stop running and can be restored.",
        "destructive": True,
        "parameter_schema": _workflow_only_schema(),
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "n8n.unarchive_workflow",
        "provider": PROVIDER,
        "description": "Restore an archived workflow.",
        "destructive": True,
        "parameter_schema": _workflow_only_schema(),
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "n8n.publish_workflow",
        "provider": PROVIDER,
        "description": "Publish a workflow version so its triggers go live. Defaults to the latest saved version.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workflow_id": _workflow_id_prop(),
                "versionId": {
                    "type": "string",
                    "description": "Version ID from list_workflow_versions. Omit to publish the latest version.",
                },
                "name": {
                    "type": "string",
                    "description": "Optional label for the published version",
                },
                "description": {
                    "type": "string",
                    "description": "Optional note describing the published version",
                },
            },
            "required": ["workflow_id"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "n8n.unpublish_workflow",
        "provider": PROVIDER,
        "description": "Unpublish a workflow so its triggers stop firing.",
        "destructive": True,
        "parameter_schema": _workflow_only_schema(),
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "n8n.transfer_workflow",
        "provider": PROVIDER,
        "description": "Move a workflow to another project.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workflow_id": _workflow_id_prop(),
                "destinationProjectId": _project_id_prop(
                    "Project ID from list_projects to move the workflow into"
                ),
            },
            "required": ["workflow_id", "destinationProjectId"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "n8n.list_workflow_versions",
        "provider": PROVIDER,
        "description": "List the saved version history of a workflow (version IDs and metadata).",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workflow_id": _workflow_id_prop(),
                "limit": _limit_prop(),
                "cursor": _cursor_prop(),
            },
            "required": ["workflow_id"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "n8n.get_workflow_version",
        "provider": PROVIDER,
        "description": "Fetch one saved version of a workflow, including its nodes and connections.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workflow_id": _workflow_id_prop(),
                "version_id": {
                    "type": "string",
                    "description": "Version ID from list_workflow_versions",
                },
            },
            "required": ["workflow_id", "version_id"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "n8n.get_workflow_tags",
        "provider": PROVIDER,
        "description": "List the tags attached to a workflow.",
        "parameter_schema": _workflow_only_schema(),
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "n8n.list_test_runs",
        "provider": PROVIDER,
        "description": "List the evaluation test runs of a workflow.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workflow_id": _workflow_id_prop(),
                "status": {
                    "type": "string",
                    "enum": ["new", "running", "completed", "error", "cancelled"],
                    "description": "Only return runs in this state",
                },
                "limit": _limit_prop(),
                "cursor": _cursor_prop(),
            },
            "required": ["workflow_id"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "n8n.start_test_run",
        "provider": PROVIDER,
        "description": "Start an evaluation test run. The workflow needs an evaluation trigger.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workflow_id": _workflow_id_prop(),
                "idempotency_key": _idempotency_key_prop(),
            },
            "required": ["workflow_id"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "n8n.get_test_run",
        "provider": PROVIDER,
        "description": "Fetch an evaluation test run with its metrics and final result.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workflow_id": _workflow_id_prop(),
                "run_id": {
                    "type": "string",
                    "description": "Test run ID from list_test_runs",
                },
            },
            "required": ["workflow_id", "run_id"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "n8n.list_test_cases",
        "provider": PROVIDER,
        "description": "List the per-case results of an evaluation test run.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workflow_id": _workflow_id_prop(),
                "run_id": {
                    "type": "string",
                    "description": "Test run ID from list_test_runs",
                },
                "limit": _limit_prop(),
                "cursor": _cursor_prop(),
            },
            "required": ["workflow_id", "run_id"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "n8n.cancel_test_run",
        "provider": PROVIDER,
        "description": "Cancel a running evaluation test run.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workflow_id": _workflow_id_prop(),
                "run_id": {
                    "type": "string",
                    "description": "Test run ID from list_test_runs",
                },
                "idempotency_key": _idempotency_key_prop(),
            },
            "required": ["workflow_id", "run_id"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "n8n.list_executions",
        "provider": PROVIDER,
        "description": "Past execution history, optionally filtered by workflow.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workflowId": {
                    "type": "string",
                    "x-enum-from": "n8n.list_workflows",
                    "x-enum-value-path": "$.data[*].id",
                    "x-enum-label-path": "$.data[*].name",
                },
                "status": {
                    "type": "string",
                    "enum": [
                        "error",
                        "success",
                        "waiting",
                        "canceled",
                        "crashed",
                        "new",
                        "running",
                        "unknown",
                    ],
                },
                "projectId": _project_id_prop("Only return executions in this project"),
                "startedAfter": {
                    "type": "string",
                    "format": "date-time",
                    "description": "Only executions started after this ISO 8601 time",
                },
                "startedBefore": {
                    "type": "string",
                    "format": "date-time",
                    "description": "Only executions started before this ISO 8601 time",
                },
                "includeData": {
                    "type": "boolean",
                    "default": False,
                    "description": "Include node execution data (verbose)",
                },
                "limit": _limit_prop(),
                "cursor": _cursor_prop(),
            },
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "n8n.get_execution",
        "provider": PROVIDER,
        "description": "Execution detail including per-node outputs (if includeData=true).",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "execution_id": {"type": "string"},
                "includeData": {"type": "boolean", "default": True},
            },
            "required": ["execution_id"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "n8n.delete_execution",
        "provider": PROVIDER,
        "description": "Delete an execution record. Destructive.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "execution_id": {"type": "string"},
            },
            "required": ["execution_id"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "n8n.retry_execution",
        "provider": PROVIDER,
        "description": "Retry a failed execution. Starts a new execution of the workflow.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "execution_id": {
                    "type": "string",
                    "description": "Execution ID from list_executions",
                },
                "loadWorkflow": {
                    "type": "boolean",
                    "description": "Retry with the current saved workflow instead of the original version",
                },
                "idempotency_key": _idempotency_key_prop(),
            },
            "required": ["execution_id"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "n8n.stop_execution",
        "provider": PROVIDER,
        "description": "Stop a running or waiting execution.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "execution_id": {
                    "type": "string",
                    "description": "Execution ID from list_executions",
                },
                "idempotency_key": _idempotency_key_prop(),
            },
            "required": ["execution_id"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "n8n.stop_executions",
        "provider": PROVIDER,
        "description": "Stop every execution matching the filters. Returns how many were stopped.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "status": {
                    "type": "array",
                    "minItems": 1,
                    "description": "Execution states to stop",
                    "items": {
                        "type": "string",
                        "enum": ["queued", "running", "waiting"],
                    },
                },
                "workflowId": {
                    **_workflow_id_prop(),
                    "description": "Only stop executions of this workflow. Omit for all workflows.",
                },
                "startedAfter": {
                    "type": "string",
                    "format": "date-time",
                    "description": "Only stop executions started after this ISO 8601 time",
                },
                "startedBefore": {
                    "type": "string",
                    "format": "date-time",
                    "description": "Only stop executions started before this ISO 8601 time",
                },
                "idempotency_key": _idempotency_key_prop(),
            },
            "required": ["status"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "n8n.get_execution_tags",
        "provider": PROVIDER,
        "description": "List the annotation tags on an execution.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "execution_id": {
                    "type": "string",
                    "description": "Execution ID from list_executions",
                }
            },
            "required": ["execution_id"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "n8n.update_execution_tags",
        "provider": PROVIDER,
        "description": "Replace the annotation tags on an execution.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "execution_id": {
                    "type": "string",
                    "description": "Execution ID from list_executions",
                },
                "tag_ids": {
                    "type": "array",
                    "description": "Annotation tag IDs to set. An empty list removes all tags.",
                    "items": {"type": "string"},
                },
            },
            "required": ["execution_id", "tag_ids"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "n8n.list_tags",
        "provider": PROVIDER,
        "description": "List tags on the instance.",
        "parameter_schema": {
            "type": "object",
            "properties": {"limit": _limit_prop(), "cursor": _cursor_prop()},
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "n8n.create_tag",
        "provider": PROVIDER,
        "description": "Create a tag.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "minLength": 1, "maxLength": 50},
                "idempotency_key": _idempotency_key_prop(),
            },
            "required": ["name"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "n8n.get_tag",
        "provider": PROVIDER,
        "description": "Fetch one tag by ID.",
        "parameter_schema": {
            "type": "object",
            "properties": {"tag_id": _tag_id_prop()},
            "required": ["tag_id"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "n8n.update_tag",
        "provider": PROVIDER,
        "description": "Rename a tag.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "tag_id": _tag_id_prop(),
                "name": {
                    "type": "string",
                    "minLength": 1,
                    "maxLength": 50,
                    "description": "New tag name",
                },
            },
            "required": ["tag_id", "name"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "n8n.delete_tag",
        "provider": PROVIDER,
        "description": "Delete a tag and remove it from every workflow. Destructive.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"tag_id": _tag_id_prop()},
            "required": ["tag_id"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "n8n.update_workflow_tags",
        "provider": PROVIDER,
        "description": "Replace the set of tags on a workflow.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workflow_id": _workflow_id_prop(),
                "tag_ids": {"type": "array", "items": _tag_id_prop()},
            },
            "required": ["workflow_id", "tag_ids"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "n8n.list_credentials_schemas",
        "provider": PROVIDER,
        "description": "Fetch the JSON Schema for a credential type (e.g. slackApi, httpHeaderAuth). Used to author workflows that need credentials.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "credentialTypeName": {
                    "type": "string",
                    "description": "Credential type slug (e.g. slackApi)",
                },
            },
            "required": ["credentialTypeName"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "n8n.create_credential",
        "provider": PROVIDER,
        "description": "Store a credential on the instance. Sensitive — operators can forbid via policy.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "minLength": 1, "maxLength": 128},
                "type": {"type": "string", "description": "Credential type slug"},
                "data": {
                    "type": "object",
                    "description": "Credential field values (shape varies by type)",
                },
                "idempotency_key": _idempotency_key_prop(),
            },
            "required": ["name", "type", "data"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "n8n.delete_credential",
        "provider": PROVIDER,
        "description": "Delete a stored credential. Destructive.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "credential_id": {"type": "string"},
            },
            "required": ["credential_id"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "n8n.list_credentials",
        "provider": PROVIDER,
        "description": "List stored credentials (names and types only, never secret values). Owner or admin key.",
        "parameter_schema": {
            "type": "object",
            "properties": {"limit": _limit_prop(), "cursor": _cursor_prop()},
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "n8n.get_credential",
        "provider": PROVIDER,
        "description": "Fetch a credential's metadata. Secret values are never returned.",
        "parameter_schema": _credential_only_schema(),
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "n8n.update_credential",
        "provider": PROVIDER,
        "description": "Update a credential's name, description, sharing or secret values. Sensitive.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "credential_id": _credential_id_prop(),
                "name": {
                    "type": "string",
                    "minLength": 1,
                    "maxLength": 128,
                    "description": "New credential name",
                },
                "description": {
                    "type": ["string", "null"],
                    "maxLength": 512,
                    "description": "Plain text note. Send null or blank to clear it.",
                },
                "type": {
                    "type": "string",
                    "description": "New credential type slug. Changing it also requires data.",
                },
                "data": {
                    "type": "object",
                    "description": "Credential field values (shape varies by type)",
                },
                "isGlobal": {
                    "type": "boolean",
                    "description": "Make the credential available to every user on the instance",
                },
                "isPartialData": {
                    "type": "boolean",
                    "description": "Merge data into the stored values instead of replacing them",
                },
            },
            "required": ["credential_id"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "n8n.transfer_credential",
        "provider": PROVIDER,
        "description": "Move a credential to another project.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "credential_id": _credential_id_prop(),
                "destinationProjectId": _project_id_prop(
                    "Project ID from list_projects to move the credential into"
                ),
            },
            "required": ["credential_id", "destinationProjectId"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "n8n.test_credential",
        "provider": PROVIDER,
        "description": "Check a stored credential against its service. Returns OK or an error message.",
        "parameter_schema": _credential_only_schema(),
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "n8n.list_users",
        "provider": PROVIDER,
        "description": "List users on the instance (Enterprise feature; non-Enterprise instances return 403/404).",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "limit": _limit_prop(),
                "cursor": _cursor_prop(),
                "includeRole": {
                    "type": "boolean",
                    "description": "Include each user's global role",
                },
                "projectId": _project_id_prop("Only return members of this project"),
            },
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "n8n.get_user",
        "provider": PROVIDER,
        "description": "Fetch one user by ID or email. Owner or admin key.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _user_id_prop(
                    "User ID from list_users, or the user's email"
                ),
                "includeRole": {
                    "type": "boolean",
                    "description": "Include the user's global role",
                },
            },
            "required": ["user_id"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "n8n.create_users",
        "provider": PROVIDER,
        "description": "Invite one or more users by email. Invite links are never returned.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "users": {
                    "type": "array",
                    "minItems": 1,
                    "description": "People to invite, each with an email and optional global role",
                    "items": {
                        "type": "object",
                        "properties": {
                            "email": {
                                "type": "string",
                                "format": "email",
                                "description": "Email address to send the invite to",
                            },
                            "role": _global_role_prop(),
                        },
                        "required": ["email"],
                    },
                },
                "idempotency_key": _idempotency_key_prop(),
            },
            "required": ["users"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "n8n.delete_user",
        "provider": PROVIDER,
        "description": "Delete a user. Their workflows and credentials go to transferId or are deleted.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _user_id_prop(),
                "transferId": {
                    "type": "string",
                    "description": "Project ID that receives the user's workflows and credentials",
                    "x-enum-from": "n8n.list_projects",
                    "x-enum-value-path": "$.data[*].id",
                    "x-enum-label-path": "$.data[*].name",
                },
            },
            "required": ["user_id"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "n8n.change_user_role",
        "provider": PROVIDER,
        "description": "Change a user's global role (needs the advanced permissions license).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _user_id_prop(),
                "newRoleName": {
                    **_global_role_prop(),
                    "description": "New global role slug",
                },
            },
            "required": ["user_id", "newRoleName"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "n8n.list_variables",
        "provider": PROVIDER,
        "description": "List variables available to workflows as $vars (needs the variables license).",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "projectId": _project_id_prop("Only return variables in this project"),
                "state": {
                    "type": "string",
                    "enum": ["empty"],
                    "description": "Set to empty to only return variables with no value",
                },
                "limit": _limit_prop(),
                "cursor": _cursor_prop(),
            },
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "n8n.create_variable",
        "provider": PROVIDER,
        "description": "Create a variable.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "key": {
                    "type": "string",
                    "minLength": 1,
                    "maxLength": 50,
                    "pattern": "^[A-Za-z_][A-Za-z0-9_]*$",
                    "description": "Variable name used as $vars.<key> in workflows (letters, digits, _)",
                },
                "value": {
                    "type": "string",
                    "maxLength": 1000,
                    "description": "Variable value. Stored as plain text, so do not put secrets here.",
                },
                "projectId": _project_id_prop(
                    "Project ID to scope the variable to. Omit for an instance variable."
                ),
                "idempotency_key": _idempotency_key_prop(),
            },
            "required": ["key", "value"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "n8n.update_variable",
        "provider": PROVIDER,
        "description": "Replace a variable's key, value and project.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "variable_id": {
                    "type": "string",
                    "description": "Variable ID from list_variables",
                    "x-enum-from": "n8n.list_variables",
                    "x-enum-value-path": "$.data[*].id",
                    "x-enum-label-path": "$.data[*].key",
                },
                "key": {
                    "type": "string",
                    "minLength": 1,
                    "maxLength": 50,
                    "pattern": "^[A-Za-z_][A-Za-z0-9_]*$",
                    "description": "Variable name used as $vars.<key> in workflows (letters, digits, _)",
                },
                "value": {
                    "type": "string",
                    "maxLength": 1000,
                    "description": "Variable value. Stored as plain text, so do not put secrets here.",
                },
                "projectId": _project_id_prop(
                    "Project ID to scope the variable to. Omit for an instance variable."
                ),
            },
            "required": ["variable_id", "key", "value"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "n8n.delete_variable",
        "provider": PROVIDER,
        "description": "Delete a variable. Workflows that read it get an empty value.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "variable_id": {
                    "type": "string",
                    "description": "Variable ID from list_variables",
                    "x-enum-from": "n8n.list_variables",
                    "x-enum-value-path": "$.data[*].id",
                    "x-enum-label-path": "$.data[*].key",
                }
            },
            "required": ["variable_id"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "n8n.list_roles",
        "provider": PROVIDER,
        "description": "List global and project roles with their scopes.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "withUsageCount": {
                    "type": "boolean",
                    "description": "Include how many users and projects use the role",
                }
            },
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "n8n.get_role",
        "provider": PROVIDER,
        "description": "Fetch one role with its scopes.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "role_slug": {
                    "type": "string",
                    "description": "Role slug from list_roles (e.g. project:editor)",
                },
                "withUsageCount": {
                    "type": "boolean",
                    "description": "Include how many users and projects use the role",
                },
            },
            "required": ["role_slug"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "n8n.create_role",
        "provider": PROVIDER,
        "description": "Create a custom global or project role (needs the custom roles license).",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "displayName": {
                    "type": "string",
                    "minLength": 2,
                    "maxLength": 100,
                    "description": "Role name shown in n8n",
                },
                "description": {
                    "type": "string",
                    "description": "Optional role description",
                },
                "roleType": {
                    "type": "string",
                    "enum": ["global", "project"],
                    "description": "global for an instance-wide role, project for a project role",
                },
                "scopes": {
                    "type": "array",
                    "minItems": 1,
                    "items": {"type": "string"},
                    "description": "Permission scopes the role grants (e.g. workflow:read)",
                },
                "idempotency_key": _idempotency_key_prop(),
            },
            "required": ["displayName", "roleType", "scopes"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "n8n.update_role",
        "provider": PROVIDER,
        "description": "Replace a custom role's name, description and scopes. System roles cannot change.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "role_slug": {
                    "type": "string",
                    "description": "Role slug from list_roles (e.g. project:editor)",
                },
                "displayName": {
                    "type": "string",
                    "minLength": 2,
                    "maxLength": 100,
                    "description": "Role name shown in n8n",
                },
                "description": {
                    "type": "string",
                    "description": "Role description. Omit to clear it.",
                },
                "scopes": {
                    "type": "array",
                    "minItems": 1,
                    "items": {"type": "string"},
                    "description": "Permission scopes the role grants (e.g. workflow:read)",
                },
            },
            "required": ["role_slug", "displayName", "scopes"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "n8n.delete_role",
        "provider": PROVIDER,
        "description": "Delete a custom role. Users holding it move to reassignRoleSlug.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "role_slug": {
                    "type": "string",
                    "description": "Role slug from list_roles (e.g. project:editor)",
                },
                "reassignRoleSlug": {
                    "type": "string",
                    "description": "Role slug from list_roles to give users who hold the deleted role",
                },
            },
            "required": ["role_slug"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "n8n.list_projects",
        "provider": PROVIDER,
        "description": "List projects on the instance (needs a license with project roles).",
        "parameter_schema": {
            "type": "object",
            "properties": {"limit": _limit_prop(), "cursor": _cursor_prop()},
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "n8n.create_project",
        "provider": PROVIDER,
        "description": "Create a team project.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "minLength": 1,
                    "maxLength": 255,
                    "description": "Display name for the new project",
                },
                "description": {
                    "type": "string",
                    "maxLength": 512,
                    "description": "Optional project description",
                },
                "icon": {
                    "type": "object",
                    "description": "Optional icon with a type (emoji or icon) and a value",
                    "properties": {
                        "type": {"type": "string", "enum": ["emoji", "icon"]},
                        "value": {"type": "string", "minLength": 1},
                        "color": {"type": "string"},
                    },
                    "required": ["type", "value"],
                },
                "idempotency_key": _idempotency_key_prop(),
            },
            "required": ["name"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "n8n.update_project",
        "provider": PROVIDER,
        "description": "Rename a project.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _project_id_prop(),
                "name": {
                    "type": "string",
                    "minLength": 1,
                    "maxLength": 255,
                    "description": "New display name for the project",
                },
            },
            "required": ["project_id", "name"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "n8n.delete_project",
        "provider": PROVIDER,
        "description": "Delete a project. Destructive.",
        "destructive": True,
        "parameter_schema": _project_only_schema(),
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "n8n.list_project_users",
        "provider": PROVIDER,
        "description": "List the members of a project with their project roles.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _project_id_prop(),
                "limit": _limit_prop(),
                "cursor": _cursor_prop(),
            },
            "required": ["project_id"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "n8n.add_project_users",
        "provider": PROVIDER,
        "description": "Add one or more users to a project with a role.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _project_id_prop(),
                "relations": {
                    "type": "array",
                    "minItems": 1,
                    "description": "Users to add, each with a user ID and a project role",
                    "items": {
                        "type": "object",
                        "properties": {
                            "userId": _user_id_prop(),
                            "role": _project_role_prop(),
                        },
                        "required": ["userId", "role"],
                    },
                },
                "idempotency_key": _idempotency_key_prop(),
            },
            "required": ["project_id", "relations"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "n8n.change_project_user_role",
        "provider": PROVIDER,
        "description": "Change a member's role in a project.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _project_id_prop(),
                "user_id": _user_id_prop(),
                "role": _project_role_prop(),
            },
            "required": ["project_id", "user_id", "role"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "n8n.remove_project_user",
        "provider": PROVIDER,
        "description": "Remove a member from a project.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _project_id_prop(),
                "user_id": _user_id_prop(),
            },
            "required": ["project_id", "user_id"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "n8n.list_folders",
        "provider": PROVIDER,
        "description": "List folders in a project (needs the folders license).",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _project_id_prop(),
                "filter": {
                    "type": "object",
                    "description": "Optional filters on parent folder, name or tag names",
                    "properties": {
                        "parentFolderId": {
                            "type": "string",
                            "description": "Only folders directly inside this folder ID",
                        },
                        "name": {
                            "type": "string",
                            "description": "Folder name to match",
                        },
                        "tags": {
                            "type": "array",
                            "items": {"type": "string"},
                            "description": "Only folders whose workflows carry these tag names",
                        },
                        "excludeFolderIdAndDescendants": {
                            "type": "string",
                            "description": "Leave out this folder ID and everything inside it",
                        },
                    },
                },
                "select": {
                    "type": "array",
                    "description": "Fields to include in each folder",
                    "items": {
                        "type": "string",
                        "enum": [
                            "id",
                            "name",
                            "createdAt",
                            "updatedAt",
                            "project",
                            "tags",
                            "parentFolder",
                            "workflowCount",
                            "subFolderCount",
                            "path",
                        ],
                    },
                },
                "sortBy": {
                    "type": "string",
                    "enum": [
                        "name:asc",
                        "name:desc",
                        "createdAt:asc",
                        "createdAt:desc",
                        "updatedAt:asc",
                        "updatedAt:desc",
                    ],
                    "description": "Field and direction, e.g. name:asc or updatedAt:desc",
                },
                "skip": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "Number of folders to skip, for paging",
                },
                "take": {
                    "type": "integer",
                    "minimum": 1,
                    "description": "Number of folders to return (n8n default is 10)",
                },
            },
            "required": ["project_id"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "n8n.create_folder",
        "provider": PROVIDER,
        "description": "Create a folder in a project.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _project_id_prop(
                    "Project ID from list_projects, or personal for your own project"
                ),
                "name": {
                    "type": "string",
                    "minLength": 1,
                    "maxLength": 128,
                    "description": "Name shown in the project's folder list",
                },
                "parentFolderId": {
                    "type": "string",
                    "description": "Folder ID from list_folders to nest under. Omit for the top level.",
                },
                "idempotency_key": _idempotency_key_prop(),
            },
            "required": ["project_id", "name"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "n8n.get_folder",
        "provider": PROVIDER,
        "description": "Fetch a folder with its sub-folder and workflow counts.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _project_id_prop(),
                "folder_id": {
                    "type": "string",
                    "description": "Folder ID from list_folders",
                },
            },
            "required": ["project_id", "folder_id"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "n8n.update_folder",
        "provider": PROVIDER,
        "description": "Rename a folder or move it under another folder.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _project_id_prop(),
                "folder_id": {
                    "type": "string",
                    "description": "Folder ID from list_folders",
                },
                "name": {
                    "type": "string",
                    "minLength": 1,
                    "maxLength": 128,
                    "description": "New folder name",
                },
                "parentFolderId": {
                    "type": "string",
                    "description": "Folder ID from list_folders to move this folder under",
                },
            },
            "required": ["project_id", "folder_id"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "n8n.delete_folder",
        "provider": PROVIDER,
        "description": "Delete a folder. Its contents move to transferToFolderId or are archived.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _project_id_prop(),
                "folder_id": {
                    "type": "string",
                    "description": "Folder ID from list_folders",
                },
                "transferToFolderId": {
                    "type": "string",
                    "description": "Folder ID from list_folders that receives the contents",
                },
            },
            "required": ["project_id", "folder_id"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "n8n.list_data_tables",
        "provider": PROVIDER,
        "description": "List data tables you can access, with their columns and size.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "filter": {
                    "type": "object",
                    "description": 'Optional field filters, e.g. {"name": "orders"}',
                },
                "sortBy": {
                    "type": "string",
                    "enum": [
                        "name:asc",
                        "name:desc",
                        "createdAt:asc",
                        "createdAt:desc",
                        "updatedAt:asc",
                        "updatedAt:desc",
                        "size:asc",
                        "size:desc",
                    ],
                    "description": "Field and direction, e.g. name:asc or size:desc",
                },
                "limit": _limit_prop(),
                "cursor": _cursor_prop(),
            },
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "n8n.create_data_table",
        "provider": PROVIDER,
        "description": "Create a data table with typed columns.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "minLength": 1,
                    "maxLength": 128,
                    "description": "Name shown in the project's data table list",
                },
                "columns": {
                    "type": "array",
                    "description": "Columns to create, each with a name and a type",
                    "items": {
                        "type": "object",
                        "properties": {
                            "name": _column_name_prop(),
                            "type": _column_type_prop(),
                        },
                        "required": ["name", "type"],
                    },
                },
                "projectId": _project_id_prop(
                    "Project ID to create the table in. Omit for your personal project."
                ),
                "idempotency_key": _idempotency_key_prop(),
            },
            "required": ["name", "columns"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "n8n.get_data_table",
        "provider": PROVIDER,
        "description": "Fetch a data table with its columns.",
        "parameter_schema": _data_table_schema(),
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "n8n.update_data_table",
        "provider": PROVIDER,
        "description": "Rename a data table.",
        "destructive": True,
        "parameter_schema": _data_table_schema(
            {
                "name": {
                    "type": "string",
                    "minLength": 1,
                    "maxLength": 128,
                    "description": "New data table name",
                }
            },
            ["name"],
        ),
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "n8n.delete_data_table",
        "provider": PROVIDER,
        "description": "Delete a data table and all of its rows. Destructive.",
        "destructive": True,
        "parameter_schema": _data_table_schema(),
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "n8n.list_data_table_columns",
        "provider": PROVIDER,
        "description": "List the columns of a data table.",
        "parameter_schema": _data_table_schema(),
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "n8n.create_data_table_column",
        "provider": PROVIDER,
        "description": "Add a column to a data table.",
        "destructive": True,
        "parameter_schema": _data_table_schema(
            {
                "name": _column_name_prop(),
                "type": _column_type_prop(),
                "index": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "Position of the new column (0 is first). Omit to add it last.",
                },
                "idempotency_key": _idempotency_key_prop(),
            },
            ["name", "type"],
        ),
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "n8n.update_data_table_column",
        "provider": PROVIDER,
        "description": "Rename or move a column in a data table.",
        "destructive": True,
        "parameter_schema": _data_table_schema(
            {
                "column_id": _column_id_prop(),
                "name": _column_name_prop("New column name (letters, digits, _)"),
                "index": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "New position of the column (0 is first)",
                },
            },
            ["column_id"],
        ),
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "n8n.delete_data_table_column",
        "provider": PROVIDER,
        "description": "Delete a column and all of its values. Destructive.",
        "destructive": True,
        "parameter_schema": _data_table_schema(
            {"column_id": _column_id_prop()}, ["column_id"]
        ),
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "n8n.list_data_table_rows",
        "provider": PROVIDER,
        "description": "Read rows from a data table with optional filters, search and sorting.",
        "parameter_schema": _data_table_schema(
            {
                "filter": _row_filter_prop("Optional conditions rows must match"),
                "sortBy": {
                    "type": "string",
                    "description": "Sort as columnName:asc or columnName:desc (e.g. createdAt:desc)",
                },
                "search": {
                    "type": "string",
                    "description": "Text to search for across all string columns",
                },
                "limit": _limit_prop(),
                "cursor": _cursor_prop(),
            }
        ),
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "n8n.insert_data_table_rows",
        "provider": PROVIDER,
        "description": "Insert one or more rows into a data table.",
        "destructive": True,
        "parameter_schema": _data_table_schema(
            {
                "rows": {
                    "type": "array",
                    "minItems": 1,
                    "description": "Rows to insert, each an object keyed by column name",
                    "items": {"type": "object"},
                },
                "returnType": {
                    "type": "string",
                    "enum": ["count", "id", "all"],
                    "default": "count",
                    "description": "Return a row count, the new row IDs, or the full rows",
                },
                "idempotency_key": _idempotency_key_prop(),
            },
            ["rows"],
        ),
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "n8n.upsert_data_table_row",
        "provider": PROVIDER,
        "description": "Update the row matching a filter, or insert it if none matches.",
        "destructive": True,
        "parameter_schema": _data_table_schema(
            {
                "filter": _row_filter_prop(
                    "Conditions that identify the row to update"
                ),
                **_row_change_props(),
                "idempotency_key": _idempotency_key_prop(),
            },
            ["filter", "data"],
        ),
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "n8n.update_data_table_rows",
        "provider": PROVIDER,
        "description": "Update every row in a data table that matches a filter.",
        "destructive": True,
        "parameter_schema": _data_table_schema(
            {
                "filter": _row_filter_prop("Conditions that select the rows to update"),
                **_row_change_props(),
            },
            ["filter", "data"],
        ),
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "n8n.clear_data_table_rows",
        "provider": PROVIDER,
        "description": "Delete every row in a data table but keep its columns. Cannot be undone.",
        "destructive": True,
        "parameter_schema": _data_table_schema(),
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "n8n.delete_data_table_rows",
        "provider": PROVIDER,
        "description": "Delete the rows in a data table that match a filter. Destructive.",
        "destructive": True,
        "parameter_schema": _data_table_schema(
            {
                "filter": _row_filter_prop("Conditions that select the rows to delete"),
                "returnData": {
                    "type": "boolean",
                    "description": "Return the deleted rows instead of a success flag",
                },
                "dryRun": {
                    "type": "boolean",
                    "description": "Preview which rows would be deleted without deleting them",
                },
            },
            ["filter"],
        ),
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "n8n.get_source_control_status",
        "provider": PROVIDER,
        "description": "Preview pending changes between the instance and its Git branch.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "direction": {
                    "type": "string",
                    "enum": ["push", "pull"],
                    "description": "push for local changes to send, pull for remote changes to fetch",
                },
            },
            "required": ["direction"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "n8n.push_source_control",
        "provider": PROVIDER,
        "description": "Commit and push selected local changes to the connected Git branch.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "commitMessage": {
                    "type": "string",
                    "minLength": 1,
                    "maxLength": 1000,
                    "description": "Git commit message",
                },
                "fileNames": {
                    "type": "array",
                    "minItems": 1,
                    "description": "Changes to push, each an id and type from get_source_control_status",
                    "items": {
                        "type": "object",
                        "properties": {
                            "id": {
                                "type": "string",
                                "minLength": 1,
                                "description": "Resource ID from get_source_control_status",
                            },
                            "type": {
                                "type": "string",
                                "enum": [
                                    "credential",
                                    "workflow",
                                    "tags",
                                    "variables",
                                    "file",
                                    "folders",
                                    "project",
                                    "datatable",
                                ],
                                "description": "Resource type from get_source_control_status",
                            },
                        },
                        "required": ["id", "type"],
                    },
                },
                "force": {
                    "type": "boolean",
                    "description": "Overwrite remote changes that conflict",
                },
                "idempotency_key": _idempotency_key_prop(),
            },
            "required": ["commitMessage", "fileNames"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "n8n.pull_source_control",
        "provider": PROVIDER,
        "description": "Pull changes from the connected Git branch into the instance.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "force": {
                    "type": "boolean",
                    "description": "Discard conflicting local changes",
                },
                "autoPublish": {
                    "type": "string",
                    "enum": ["none", "all", "published"],
                    "default": "none",
                    "description": "Which pulled workflows to publish: none, all, or ones published remotely",
                },
                "idempotency_key": _idempotency_key_prop(),
            },
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "n8n.list_community_packages",
        "provider": PROVIDER,
        "description": "List installed community node packages and whether updates exist.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "n8n.install_community_package",
        "provider": PROVIDER,
        "description": "Install a community node package from npm. Runs third-party code on the instance.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "minLength": 1,
                    "description": "npm package name to install (e.g. n8n-nodes-foo)",
                },
                "version": {
                    "type": "string",
                    "description": "npm version to install. Omit for the latest.",
                },
                "idempotency_key": _idempotency_key_prop(),
            },
            "required": ["name"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "n8n.update_community_package",
        "provider": PROVIDER,
        "description": "Update an installed community node package to a new version.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "minLength": 1,
                    "description": "npm package name from list_community_packages (e.g. n8n-nodes-foo)",
                    "x-enum-from": "n8n.list_community_packages",
                    "x-enum-value-path": "$.packages[*].packageName",
                    "x-enum-label-path": "$.packages[*].packageName",
                },
                "version": {
                    "type": "string",
                    "description": "npm version to move to. Omit for the latest.",
                },
            },
            "required": ["name"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "n8n.uninstall_community_package",
        "provider": PROVIDER,
        "description": "Uninstall a community node package. Workflows using its nodes stop working.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "minLength": 1,
                    "description": "npm package name from list_community_packages (e.g. n8n-nodes-foo)",
                    "x-enum-from": "n8n.list_community_packages",
                    "x-enum-value-path": "$.packages[*].packageName",
                    "x-enum-label-path": "$.packages[*].packageName",
                }
            },
            "required": ["name"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "n8n.get_insights_summary",
        "provider": PROVIDER,
        "description": "Summarize production executions: totals, failures, failure rate, time saved, run time.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "startDate": {
                    "type": "string",
                    "format": "date-time",
                    "description": "ISO 8601 start of the range. Defaults to 7 days ago.",
                },
                "endDate": {
                    "type": "string",
                    "format": "date-time",
                    "description": "ISO 8601 end of the range. Defaults to now.",
                },
                "projectId": _project_id_prop("Only count executions in this project"),
            },
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "n8n.generate_audit",
        "provider": PROVIDER,
        "description": "Run a security audit of the instance and return its risk reports.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "categories": {
                    "type": "array",
                    "description": "Report sections to include. Omit for all of them.",
                    "items": {
                        "type": "string",
                        "enum": [
                            "credentials",
                            "database",
                            "nodes",
                            "filesystem",
                            "instance",
                        ],
                    },
                },
                "daysAbandonedWorkflow": {
                    "type": "integer",
                    "minimum": 1,
                    "description": "Days without a run before a workflow counts as abandoned",
                },
                "idempotency_key": _idempotency_key_prop(),
            },
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "n8n.discover_api",
        "provider": PROVIDER,
        "description": "List the API operations this API key's scopes allow on the instance.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "resource": {
                    "type": "string",
                    "description": "Only show this resource (e.g. workflow)",
                },
                "operation": {
                    "type": "string",
                    "description": "Only show this operation (e.g. read)",
                },
                "includeSchemas": {
                    "type": "boolean",
                    "description": "Include the request body schema for each endpoint",
                },
            },
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "n8n.get_security_policy",
        "provider": PROVIDER,
        "description": "Read the instance security policy: personal-space publishing, sharing and redaction.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "n8n.update_security_policy",
        "provider": PROVIDER,
        "description": "Replace the instance security policy. Every setting must be sent.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "personalSpacePublishing": {
                    "type": "boolean",
                    "description": "Let members publish workflows from their personal space",
                },
                "personalSpaceSharing": {
                    "type": "boolean",
                    "description": "Let members share workflows and credentials from their personal space",
                },
                "redactionFloor": {
                    "type": "string",
                    "enum": ["off", "production", "all"],
                    "description": "Minimum execution-data redaction enforced on every workflow",
                },
            },
            "required": [
                "personalSpacePublishing",
                "personalSpaceSharing",
                "redactionFloor",
            ],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "n8n.list_role_mapping_rules",
        "provider": PROVIDER,
        "description": "List the rules that map identity-provider claims to n8n roles.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "type": {
                    "type": "string",
                    "enum": ["instance", "project"],
                    "description": "Only return instance rules or only project rules",
                },
                "limit": _limit_prop(),
                "cursor": _cursor_prop(),
            },
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "n8n.create_role_mapping_rule",
        "provider": PROVIDER,
        "description": "Create a rule that grants a role to users matching a claim expression.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "expression": {
                    "type": "string",
                    "minLength": 1,
                    "description": "Claim expression from your identity provider that the user must match",
                },
                "role": {
                    "type": "string",
                    "minLength": 1,
                    "description": "Role slug from list_roles to grant when the expression matches",
                },
                "type": {
                    "type": "string",
                    "enum": ["instance", "project"],
                    "description": "instance grants a global role, project grants a project role",
                },
                "order": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "Evaluation position (0 is first). Omit to add the rule last.",
                },
                "projectIds": {
                    "type": "array",
                    "items": {
                        "type": "string",
                        "x-enum-from": "n8n.list_projects",
                        "x-enum-value-path": "$.data[*].id",
                        "x-enum-label-path": "$.data[*].name",
                    },
                    "description": "Project IDs the role applies to (project rules only)",
                },
                "idempotency_key": _idempotency_key_prop(),
            },
            "required": ["expression", "role", "type"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "n8n.move_role_mapping_rule",
        "provider": PROVIDER,
        "description": "Move a role-mapping rule to a new position in the evaluation order.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "rule_id": {
                    "type": "string",
                    "description": "Rule ID from list_role_mapping_rules",
                    "x-enum-from": "n8n.list_role_mapping_rules",
                    "x-enum-value-path": "$.data[*].id",
                    "x-enum-label-path": "$.data[*].expression",
                },
                "targetIndex": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "New 0-based position among rules of the same type",
                },
                "idempotency_key": _idempotency_key_prop(),
            },
            "required": ["rule_id", "targetIndex"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "n8n.update_role_mapping_rule",
        "provider": PROVIDER,
        "description": "Change a role-mapping rule's expression, role or projects.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "rule_id": {
                    "type": "string",
                    "description": "Rule ID from list_role_mapping_rules",
                    "x-enum-from": "n8n.list_role_mapping_rules",
                    "x-enum-value-path": "$.data[*].id",
                    "x-enum-label-path": "$.data[*].expression",
                },
                "expression": {
                    "type": "string",
                    "minLength": 1,
                    "description": "Claim expression from your identity provider that the user must match",
                },
                "role": {
                    "type": "string",
                    "minLength": 1,
                    "description": "Role slug from list_roles to grant when the expression matches",
                },
                "projectIds": {
                    "type": "array",
                    "items": {
                        "type": "string",
                        "x-enum-from": "n8n.list_projects",
                        "x-enum-value-path": "$.data[*].id",
                        "x-enum-label-path": "$.data[*].name",
                    },
                    "description": "Project IDs the role applies to (project rules only)",
                },
            },
            "required": ["rule_id"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "n8n.delete_role_mapping_rule",
        "provider": PROVIDER,
        "description": "Delete a role-mapping rule.",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "rule_id": {
                    "type": "string",
                    "description": "Rule ID from list_role_mapping_rules",
                    "x-enum-from": "n8n.list_role_mapping_rules",
                    "x-enum-value-path": "$.data[*].id",
                    "x-enum-label-path": "$.data[*].expression",
                }
            },
            "required": ["rule_id"],
        },
        "required_scopes": [],
        "scope_options": [],
    },
    _read_cap(
        "n8n.get_ldap_config",
        "Read the instance LDAP login and sync configuration. The bind password is never returned.",
    ),
    _settings_cap(
        "n8n.update_ldap_config",
        "Change LDAP settings; omitted ones are kept. Disabling login removes LDAP identities.",
        {
            "loginEnabled": _bool("Allow users to sign in with LDAP"),
            "loginLabel": _str("Label shown on the LDAP sign-in field"),
            "connectionUrl": _str("LDAP server host (e.g. ldap.example.com)"),
            "allowUnauthorizedCerts": _bool(
                "Accept self-signed or invalid TLS certificates"
            ),
            "connectionSecurity": {
                "type": "string",
                "enum": ["none", "tls", "startTls"],
                "description": "How the connection to the LDAP server is secured",
            },
            "connectionPort": {
                "type": "integer",
                "minimum": 1,
                "description": "LDAP server port (e.g. 389 or 636)",
            },
            "baseDn": _str(
                "Base DN to search for users (e.g. ou=people,dc=example,dc=com)"
            ),
            "bindingAdminDn": _str(
                "DN of the account n8n binds as to search the directory"
            ),
            "bindingAdminPassword": _str(
                "New bind account password. Omit to keep it; required if connectionUrl changes"
            ),
            "firstNameAttribute": _str(
                "LDAP attribute holding the first name (e.g. givenName)"
            ),
            "lastNameAttribute": _str("LDAP attribute holding the last name (e.g. sn)"),
            "emailAttribute": _str("LDAP attribute holding the email (e.g. mail)"),
            "loginIdAttribute": _str("LDAP attribute users sign in with (e.g. uid)"),
            "ldapIdAttribute": _str(
                "LDAP attribute that uniquely identifies a user (e.g. uid)"
            ),
            "userFilter": _str(
                "Extra LDAP filter users must match (e.g. (memberOf=cn=n8n))"
            ),
            "synchronizationEnabled": _bool("Sync users from LDAP on a schedule"),
            "synchronizationInterval": {
                "type": "integer",
                "minimum": 0,
                "description": "Minutes between scheduled syncs",
            },
            "searchPageSize": {
                "type": "integer",
                "minimum": 0,
                "description": "Users fetched per LDAP search page (0 disables paging)",
            },
            "searchTimeout": {
                "type": "integer",
                "minimum": 0,
                "description": "LDAP search timeout in seconds",
            },
            "enforceEmailUniqueness": _bool(
                "Reject LDAP users whose email is already taken"
            ),
            "linkExistingAccountsByEmail": _bool(
                "Link LDAP users to existing n8n accounts by email"
            ),
        },
    ),
    _read_cap(
        "n8n.list_ldap_syncs",
        "List past LDAP synchronizations, most recent first.",
        {
            "type": "object",
            "properties": {"limit": _limit_prop(), "cursor": _cursor_prop()},
        },
    ),
    _write_cap(
        "n8n.run_ldap_sync",
        "Run an LDAP user sync now. A dry run reports changes without applying them.",
        {
            "type": "object",
            "properties": {
                "type": {
                    "type": "string",
                    "enum": ["live", "dry"],
                    "description": "live applies changes; dry only reports them",
                },
                "idempotency_key": _idempotency_key_prop(),
            },
            "required": ["type"],
        },
    ),
    _read_cap(
        "n8n.get_saml_config",
        "Read the SAML single sign-on configuration. The signing private key is never returned.",
    ),
    _settings_cap(
        "n8n.update_saml_config",
        "Change SAML SSO settings. Omitted settings keep their stored values.",
        {
            "mapping": {
                "type": "object",
                "description": "SAML attributes mapped to n8n user fields; omitted keys are kept",
                "properties": {
                    "email": _str("Attribute holding the email"),
                    "firstName": _str("Attribute holding the first name"),
                    "lastName": _str("Attribute holding the last name"),
                    "userPrincipalName": _str(
                        "Attribute holding the user principal name"
                    ),
                    "emailVerified": _str(
                        "Attribute stating the email is verified (empty if unused)"
                    ),
                    "n8nInstanceRole": _str(
                        "Attribute holding the n8n instance role (empty if unused)"
                    ),
                    "n8nProjectRoles": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "Attributes holding project roles as <projectId>:<role>",
                    },
                },
            },
            "metadata": _str("Identity provider metadata XML. Empty string clears it"),
            "metadataUrl": _str("URL n8n fetches identity provider metadata from"),
            "ignoreSSL": _bool("Ignore TLS errors when fetching the metadata URL"),
            "loginBinding": {
                "type": "string",
                "enum": ["redirect", "post"],
                "description": "SAML binding for login requests",
            },
            "loginEnabled": _bool("Allow users to sign in with SAML"),
            "loginLabel": _str("Label shown on the SAML sign-in button"),
            "authnRequestsSigned": _bool("Sign authentication requests"),
            "wantAssertionsSigned": _bool("Require signed assertions"),
            "wantMessageSigned": _bool("Require signed SAML messages"),
            "emailVerifiedRequired": _bool(
                "Require a verified email before linking by email"
            ),
            "signingPrivateKey": _str(
                "PEM private key for signing requests. Omit to keep the stored one"
            ),
            "signingCertificate": _str(
                "PEM certificate matching the signing private key"
            ),
            "acsBinding": {
                "type": "string",
                "enum": ["redirect", "post"],
                "description": "Assertion Consumer Service binding",
            },
            "signatureConfig": {
                "type": "object",
                "description": "Signature placement, as {prefix, location: {reference, action}}",
            },
            "relayState": _str("Default relay state (e.g. your n8n URL)"),
        },
    ),
    _read_cap(
        "n8n.get_oidc_config",
        "Read the OIDC single sign-on configuration. The client secret is never returned.",
    ),
    _settings_cap(
        "n8n.update_oidc_config",
        "Change OIDC SSO settings. Omitted settings keep their stored values.",
        {
            "clientId": _str("Client ID from your identity provider", minLength=1),
            "clientSecret": _str(
                "New client secret from your IdP. Omit to keep it; required if discoveryEndpoint changes"
            ),
            "discoveryEndpoint": _str(
                "Provider discovery URL ending in /.well-known/openid-configuration"
            ),
            "loginEnabled": _bool("Allow users to sign in with OIDC"),
            "prompt": {
                "type": "string",
                "enum": ["none", "login", "consent", "select_account", "create"],
                "description": "OIDC prompt sent with each sign-in request",
            },
            "authenticationContextClassReference": {
                "type": "array",
                "items": {"type": "string"},
                "description": "ACR values to request from the provider",
            },
            "additionalScopes": _str(
                "Extra scopes to request, space separated (e.g. groups)"
            ),
            "emailVerifiedRequired": _bool(
                "Require a verified email before linking by email"
            ),
            "rpInitiatedLogoutEnabled": _bool(
                "Sign users out at the provider when they log out"
            ),
        },
    ),
    _read_cap(
        "n8n.get_otel_settings",
        "Read the OpenTelemetry tracing settings. Exporter header values are hidden.",
    ),
    _settings_cap(
        "n8n.update_otel_settings",
        "Change OpenTelemetry tracing settings. Omitted settings keep their stored values.",
        {
            "enabled": _bool("Export traces to the collector"),
            "exporterProtocol": {
                "type": "string",
                "enum": ["http/protobuf", "grpc"],
                "description": "OTLP wire protocol (collectors use 4318 for HTTP, 4317 for gRPC)",
            },
            "exporterEndpoint": _str(
                "Collector base URL (e.g. https://otel.example.com:4318)"
            ),
            "exporterTracingPath": _str(
                "Path appended for traces over HTTP (e.g. /v1/traces)"
            ),
            "exporterServiceName": _str(
                "service.name reported on every span (e.g. n8n)", minLength=1
            ),
            "exporterHeaders": _str(
                "Collector headers as key=value pairs, comma separated. Required if exporterEndpoint changes"
            ),
            "tracesSampleRate": {
                "type": "number",
                "minimum": 0,
                "maximum": 1,
                "description": "Share of traces to sample, from 0 (none) to 1 (all)",
            },
            "startupConnectivityTimeoutMs": {
                "type": "integer",
                "minimum": 0,
                "description": "Milliseconds to wait when checking the collector is reachable",
            },
            "includeNodeSpans": _bool("Emit a span for each node execution"),
            "emitWorkflowStartSpan": _bool(
                "Emit a zero-length span when each execution starts"
            ),
            "emitNodeStartSpan": _bool("Emit a zero-length span when each node starts"),
            "injectOutbound": _bool(
                "Add trace context headers to outbound HTTP requests"
            ),
            "productionExecutionsOnly": _bool("Trace only production executions"),
        },
    ),
    _write_cap(
        "n8n.test_otel_trace",
        "Send one test span to an OTLP collector. Omitted fields use the stored settings.",
        {
            "type": "object",
            "properties": {
                "exporterProtocol": {
                    "type": "string",
                    "enum": ["http/protobuf", "grpc"],
                    "description": "OTLP wire protocol to test",
                },
                "exporterEndpoint": _str("Collector base URL to test"),
                "exporterTracingPath": _str(
                    "Path appended for traces over HTTP (e.g. /v1/traces)"
                ),
                "exporterServiceName": _str("service.name to report on the test span"),
                "exporterHeaders": _str(
                    "Headers as key=value pairs, comma separated. Required with a new exporterEndpoint"
                ),
                "startupConnectivityTimeoutMs": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "Milliseconds to wait for the collector",
                },
            },
        },
    ),
    _read_cap(
        "n8n.list_log_streaming_event_types",
        "List the event names that can be streamed to a log destination.",
    ),
    _read_cap(
        "n8n.list_log_streaming_destinations",
        "List log streaming destinations. Header values and URL credentials are hidden.",
    ),
    _read_cap(
        "n8n.get_log_streaming_destination",
        "Get one log streaming destination. Header values and URL credentials are hidden.",
        {
            "type": "object",
            "properties": {"destination_id": _destination_id_prop()},
            "required": ["destination_id"],
        },
    ),
    _write_cap(
        "n8n.create_log_streaming_destination",
        "Create a webhook, syslog or Sentry destination for n8n events.",
        {
            "type": "object",
            "properties": {
                **_destination_props(),
                "idempotency_key": _idempotency_key_prop(),
            },
            "required": ["type"],
        },
    ),
    _write_cap(
        "n8n.update_log_streaming_destination",
        "Change a log streaming destination. A new url, host or dsn needs its headers sent again.",
        {
            "type": "object",
            "properties": {
                "destination_id": _destination_id_prop(),
                **_destination_props(),
            },
            "required": ["destination_id"],
        },
    ),
    _write_cap(
        "n8n.delete_log_streaming_destination",
        "Delete a log streaming destination.",
        {
            "type": "object",
            "properties": {"destination_id": _destination_id_prop()},
            "required": ["destination_id"],
        },
    ),
    _write_cap(
        "n8n.test_log_streaming_destination",
        "Send a test event to a log streaming destination.",
        {
            "type": "object",
            "properties": {"destination_id": _destination_id_prop()},
            "required": ["destination_id"],
        },
    ),
    *_type_policy_capabilities("node_type", "node type"),
    *_type_policy_capabilities("credential_type", "credential type"),
    _read_cap(
        "n8n.list_promotion_providers",
        "List the Git providers used for promotions between instances.",
        {
            "type": "object",
            "properties": {"limit": _limit_prop(), "cursor": _cursor_prop()},
        },
    ),
    _write_cap(
        "n8n.create_promotion_provider",
        "Add a Git or GitLab provider for promotions. SSH providers return a public deploy key.",
        {
            "type": "object",
            "properties": {
                "name": _str(
                    "Display name for the provider", minLength=1, maxLength=128
                ),
                "type": {
                    "type": "string",
                    "enum": ["git", "gitlab"],
                    "description": "Plain Git remote or a GitLab host",
                },
                "authType": {
                    "type": "string",
                    "enum": ["ssh-key", "token"],
                    "description": "Authenticate with a generated SSH key or an access token",
                },
                "keyType": {
                    "type": "string",
                    "enum": ["ed25519", "rsa"],
                    "description": "SSH key algorithm n8n generates (ssh-key only)",
                },
                "username": _str(
                    "Git username for token auth (required for plain Git)"
                ),
                "token": _str("Access token or password for token auth", minLength=1),
                "baseUrl": _str("GitLab base URL (e.g. https://gitlab.example.com)"),
                "idempotency_key": _idempotency_key_prop(),
            },
            "required": ["name", "type", "authType"],
        },
    ),
    _read_cap(
        "n8n.get_promotion_provider",
        "Get a promotion provider, including its SSH public key or GitLab base URL.",
        {
            "type": "object",
            "properties": {"provider_id": _promotion_provider_id_prop()},
            "required": ["provider_id"],
        },
    ),
    _write_cap(
        "n8n.update_promotion_provider",
        "Rename a promotion provider, rotate its credentials or change its GitLab base URL.",
        {
            "type": "object",
            "properties": {
                "provider_id": _promotion_provider_id_prop(),
                "name": _str("New display name", minLength=1, maxLength=128),
                "authType": {
                    "type": "string",
                    "enum": ["ssh-key", "token"],
                    "description": "Send to replace credentials; must match the provider's auth type",
                },
                "keyType": {
                    "type": "string",
                    "enum": ["ed25519", "rsa"],
                    "description": "SSH key algorithm for the new key (defaults to the current one)",
                },
                "username": _str(
                    "Git username for token auth (required for plain Git)"
                ),
                "token": _str(
                    "New access token or password for token auth", minLength=1
                ),
                "baseUrl": _str(
                    "New GitLab base URL; changing it needs new credentials too"
                ),
            },
            "required": ["provider_id"],
        },
    ),
    _write_cap(
        "n8n.delete_promotion_provider",
        "Delete a promotion provider.",
        {
            "type": "object",
            "properties": {"provider_id": _promotion_provider_id_prop()},
            "required": ["provider_id"],
        },
    ),
    _read_cap(
        "n8n.list_promotion_repositories",
        "List GitLab repositories a promotion provider's token can push to.",
        {
            "type": "object",
            "properties": {
                "provider_id": _promotion_provider_id_prop(),
                "search": _str("Match repository names and namespaces", maxLength=255),
                "limit": _limit_prop(),
                "cursor": _cursor_prop(),
            },
            "required": ["provider_id"],
        },
    ),
    _read_cap(
        "n8n.list_promotion_branches",
        "List branches of a GitLab repository and mark its default branch.",
        {
            "type": "object",
            "properties": {
                "provider_id": _promotion_provider_id_prop(),
                "repository_id": _str(
                    "fullPath from list_promotion_repositories (e.g. team/workflows)",
                    minLength=1,
                    maxLength=256,
                ),
                "search": _str("Match branch names", maxLength=255),
                "limit": _limit_prop(),
                "cursor": _cursor_prop(),
            },
            "required": ["provider_id", "repository_id"],
        },
    ),
    _read_cap(
        "n8n.list_promotion_connections",
        "List promotion connections with their apply and promote setups.",
        {
            "type": "object",
            "properties": {
                "scope": {
                    "type": "string",
                    "enum": ["instance", "projects"],
                    "description": "Only the instance connection or only project connections",
                },
                "providerId": _promotion_provider_id_prop(
                    "Only connections using this provider"
                ),
                "limit": _limit_prop(),
                "cursor": _cursor_prop(),
            },
        },
    ),
    _write_cap(
        "n8n.create_promotion_connection",
        "Connect a Git repository for promotions. Only one instance connection can exist.",
        {
            "type": "object",
            "properties": {
                "name": _str(
                    "Display name for the connection", minLength=1, maxLength=128
                ),
                "scope": {
                    "type": "string",
                    "enum": ["instance", "projects"],
                    "description": "Cover the whole instance or only linked projects",
                },
                "providerId": _promotion_provider_id_prop(),
                "remoteUrl": _str(
                    "Repository clone URL (e.g. remoteUrl from list_promotion_repositories)"
                ),
                "configs": {
                    "type": "object",
                    "description": "Optional initial apply and promote setups",
                    "properties": {
                        "apply": _apply_config_prop(),
                        "promote": {
                            "type": "object",
                            "description": "Promote direction setup",
                            "properties": _promote_config_props(),
                            "required": ["baseBranchName", "createBranchOnPromotion"],
                        },
                    },
                },
                "idempotency_key": _idempotency_key_prop(),
            },
            "required": ["name", "scope", "providerId", "remoteUrl"],
        },
    ),
    _read_cap(
        "n8n.get_promotion_connection",
        "Get a promotion connection, including whether each direction is cloned locally.",
        _promotion_connection_schema(),
    ),
    _write_cap(
        "n8n.update_promotion_connection",
        "Rename a promotion connection or change its repository or provider.",
        _promotion_connection_schema(
            {
                "name": _str("New display name", minLength=1, maxLength=128),
                "remoteUrl": _str("New repository clone URL"),
                "providerId": _promotion_provider_id_prop(
                    "New provider ID from list_promotion_providers"
                ),
            }
        ),
    ),
    _write_cap(
        "n8n.delete_promotion_connection",
        "Delete a promotion connection with its setups, project links and local checkouts.",
        _promotion_connection_schema(),
    ),
    _write_cap(
        "n8n.set_promotion_apply_config",
        "Create or replace the apply setup (the branch n8n imports from).",
        _promotion_connection_schema(
            {
                "name": _str("Display name (defaults to Apply)", maxLength=128),
                "branchName": _str(
                    "Git branch to import from", minLength=1, maxLength=255
                ),
            },
            ["branchName"],
        ),
    ),
    _write_cap(
        "n8n.set_promotion_promote_config",
        "Create or replace the promote setup (the branch n8n pushes to).",
        _promotion_connection_schema(
            _promote_config_props(), ["baseBranchName", "createBranchOnPromotion"]
        ),
    ),
    _write_cap(
        "n8n.delete_promotion_config",
        "Remove the apply or promote setup from a promotion connection.",
        _promotion_connection_schema(
            {"direction": _promotion_direction_prop()}, ["direction"]
        ),
    ),
    _write_cap(
        "n8n.clone_promotion_checkout",
        "Clone one direction's branch onto the instance so it can promote or apply.",
        _promotion_connection_schema(
            {
                "direction": _promotion_direction_prop(),
                "idempotency_key": _idempotency_key_prop(),
            },
            ["direction"],
        ),
    ),
    _write_cap(
        "n8n.disconnect_promotion_checkout",
        "Remove one direction's local checkout. The setup and credentials are kept.",
        _promotion_connection_schema(
            {"direction": _promotion_direction_prop()}, ["direction"]
        ),
    ),
    _read_cap(
        "n8n.list_promotion_connection_projects",
        "List the projects linked to a project-scoped promotion connection.",
        _promotion_connection_schema(),
    ),
    _write_cap(
        "n8n.link_promotion_project",
        "Link a team project to a project-scoped promotion connection.",
        _promotion_connection_schema(
            {
                "project_id": _project_id_prop(),
                "idempotency_key": _idempotency_key_prop(),
            },
            ["project_id"],
        ),
    ),
    _write_cap(
        "n8n.unlink_promotion_project",
        "Unlink a project from a promotion connection.",
        _promotion_connection_schema(
            {"project_id": _project_id_prop()}, ["project_id"]
        ),
    ),
    _write_cap(
        "n8n.promote_package",
        "Export every team project, commit it and push it to the promote branch.",
        _promotion_connection_schema(
            {
                "commitMessage": _str(
                    "Commit message for the promotion", minLength=1, maxLength=1000
                ),
                "force": _bool("Overwrite the remote branch if it has diverged"),
                "idempotency_key": _idempotency_key_prop(),
            },
            ["commitMessage"],
        ),
    ),
    _write_cap(
        "n8n.apply_package",
        "Import the apply branch into the instance, or report bindings that need setup first.",
        _promotion_connection_schema(
            {
                "expectedSource": _expected_source_prop(
                    "Branch tip you reviewed; a moved branch returns source-changed"
                ),
                "idempotency_key": _idempotency_key_prop(),
            }
        ),
    ),
    _write_cap(
        "n8n.continue_apply_package",
        "Finish an apply that was blocked on bindings, optionally confirming destructive changes.",
        _promotion_connection_schema(
            {
                "expectedSource": _expected_source_prop(
                    "Source from the blocked apply_package result"
                ),
                "confirmDestructiveChanges": _confirm_destructive_prop(),
                "idempotency_key": _idempotency_key_prop(),
            },
            ["expectedSource"],
        ),
    ),
    _read_cap(
        "n8n.list_promotion_changes",
        "List a project's workflows that differ from its promotion branch in one direction.",
        {
            "type": "object",
            "properties": {
                "project_id": _project_id_prop(),
                "direction": _promotion_direction_prop(),
                "search": _str("Match workflow names"),
                "sort": {
                    "type": "string",
                    "enum": ["name", "updatedAt", "status"],
                    "description": "Field to sort workflows by; pair with order",
                },
                "order": {
                    "type": "string",
                    "enum": ["asc", "desc"],
                    "description": "Sort direction",
                },
            },
            "required": ["project_id", "direction"],
        },
    ),
    _write_cap(
        "n8n.promote_project_selection",
        "Push selected workflows of a team project to its promote branch.",
        {
            "type": "object",
            "properties": {
                "project_id": _project_id_prop(),
                "workflowIds": _workflow_ids_prop(
                    "Workflow IDs from list_promotion_changes to promote"
                ),
                "commitMessage": _str(
                    "Commit message (a default is used when omitted)", maxLength=1000
                ),
                "idempotency_key": _idempotency_key_prop(),
            },
            "required": ["project_id", "workflowIds"],
        },
    ),
    _write_cap(
        "n8n.apply_project_selection",
        "Import selected workflows from a project's apply branch.",
        {
            "type": "object",
            "properties": {
                "project_id": _project_id_prop(),
                "workflowIds": _workflow_ids_prop(
                    "Workflow IDs from list_promotion_changes to apply"
                ),
                "expectedSource": _expected_source_prop(
                    "Branch tip you reviewed; a moved branch returns source-changed"
                ),
                "idempotency_key": _idempotency_key_prop(),
            },
            "required": ["project_id", "workflowIds"],
        },
    ),
    _write_cap(
        "n8n.continue_apply_project_selection",
        "Finish a project selection apply that was blocked on bindings.",
        {
            "type": "object",
            "properties": {
                "project_id": _project_id_prop(),
                "workflowIds": _workflow_ids_prop(
                    "The same workflow IDs sent to apply_project_selection"
                ),
                "expectedSource": _expected_source_prop(
                    "Source from the blocked apply_project_selection result"
                ),
                "confirmDestructiveChanges": _confirm_destructive_prop(),
                "idempotency_key": _idempotency_key_prop(),
            },
            "required": ["project_id", "workflowIds", "expectedSource"],
        },
    ),
]
