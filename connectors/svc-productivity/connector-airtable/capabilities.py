"""Airtable connector capability declarations.

Airtable PATs are user-issued (FlowAPIKey). PAT scopes are selected when the
user creates the token — the platform doesn't request them. ``required_scopes``
is left empty everywhere; capability-level deny + the PAT's own scope list
are the permissioning levers. See SCHEMA.md for the PAT-scope mapping.
"""


def _base_id_prop():
    return {
        "type": "string",
        "description": "Airtable base ID (app...)",
        "x-enum-from": "airtable.list_bases",
        "x-enum-value-path": "$.bases[*].id",
        "x-enum-label-path": "$.bases[*].name",
        "x-enum-has-more-path": "$.offset",
    }


def _table_id_prop():
    return {
        "type": "string",
        "description": "Airtable table ID (tbl...) or table name",
        "x-enum-from": "airtable.list_tables",
        "x-enum-from-args": {"base_id": "$param:base_id"},
        "x-enum-value-path": "$.tables[*].id",
        "x-enum-label-path": "$.tables[*].name",
        "x-enum-depends-on": ["base_id"],
    }


def _record_id_prop():
    return {
        "type": "string",
        "description": "Record ID (rec...) from list_records or search_records",
    }


def _comment_id_prop():
    return {
        "type": "string",
        "description": "Comment ID (com...) from list_record_comments",
    }


def _workspace_id_prop():
    return {
        "type": "string",
        "description": "Workspace ID (wsp...) from the workspace URL or get_base",
    }


def _view_id_prop():
    return {
        "type": "string",
        "description": "View ID (viw...) from list_views",
        "x-enum-from": "airtable.list_views",
        "x-enum-from-args": {"base_id": "$param:base_id"},
        "x-enum-value-path": "$.views[*].id",
        "x-enum-label-path": "$.views[*].name",
        "x-enum-depends-on": ["base_id"],
    }


def _webhook_id_prop():
    return {
        "type": "string",
        "description": "Webhook ID (ach...) from list_webhooks",
        "x-enum-from": "airtable.list_webhooks",
        "x-enum-from-args": {"base_id": "$param:base_id"},
        "x-enum-value-path": "$.webhooks[*].id",
        "x-enum-label-path": "$.webhooks[*].notificationUrl",
        "x-enum-depends-on": ["base_id"],
    }


_FIELD_TYPE_ENUM = [
    "singleLineText",
    "multilineText",
    "richText",
    "email",
    "url",
    "number",
    "percent",
    "currency",
    "singleSelect",
    "multipleSelects",
    "singleCollaborator",
    "multipleCollaborators",
    "date",
    "dateTime",
    "checkbox",
    "rating",
    "duration",
    "phoneNumber",
    "multipleAttachments",
    "multipleRecordLinks",
    "barcode",
]

CAPABILITIES = [
    {
        "capability_id": "airtable.list_bases",
        "provider": "airtable",
        "description": "List bases the PAT can access. Resolver feed for base_id.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "offset": {
                    "type": "string",
                    "description": "Opaque pagination token from a previous response",
                },
            },
        },
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "airtable.list_tables",
        "provider": "airtable",
        "description": "List tables in a base, including field and view metadata.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "base_id": _base_id_prop(),
                "include_fields": {
                    "type": "boolean",
                    "default": True,
                    "description": "Include field metadata (always true on Airtable's API; reserved for client-side stripping)",
                },
                "include_visible_field_ids": {
                    "type": "boolean",
                    "default": False,
                    "description": "Include visibleFieldIds on grid views",
                },
            },
            "required": ["base_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "airtable.list_records",
        "provider": "airtable",
        "description": "List records from a table with filtering, sorting, and view scoping. Uses Airtable formula syntax for filter_by_formula.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "base_id": _base_id_prop(),
                "table_id": _table_id_prop(),
                "view": {
                    "type": "string",
                    "description": "View name or ID; scopes filters/sorts to the view's configuration",
                },
                "fields": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Field names or IDs to return; omit to return all fields",
                },
                "filter_by_formula": {
                    "type": "string",
                    "description": "Airtable formula, e.g. {Status}='Active' — NOT SQL. Wrap field names containing spaces or punctuation in {}.",
                },
                "sort": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "field": {"type": "string"},
                            "direction": {"type": "string", "enum": ["asc", "desc"]},
                        },
                        "required": ["field"],
                    },
                },
                "max_records": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100000,
                    "description": "Total cap on records returned across pages",
                },
                "page_size": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 100,
                },
                "offset": {
                    "type": "string",
                    "description": "Opaque pagination token from a previous response",
                },
                "return_fields_by_field_id": {
                    "type": "boolean",
                    "default": False,
                    "description": "Return fields keyed by field ID (opaque, rename-safe) instead of name",
                },
                "cell_format": {
                    "type": "string",
                    "enum": ["json", "string"],
                    "default": "json",
                    "description": "string requires time_zone + user_locale; adapter defaults both to UTC/en-us when missing",
                },
                "time_zone": {"type": "string"},
                "user_locale": {"type": "string"},
                "record_metadata": {
                    "type": "array",
                    "items": {"type": "string", "enum": ["commentCount"]},
                    "description": "Extra per-record metadata to return, such as commentCount",
                },
                "include_date_dependency_metadata": {
                    "type": "boolean",
                    "default": False,
                    "description": "Return linked records as objects with date dependency metadata",
                },
            },
            "required": ["base_id", "table_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "airtable.get_record",
        "provider": "airtable",
        "description": "Fetch one record by ID.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "base_id": _base_id_prop(),
                "table_id": _table_id_prop(),
                "record_id": {
                    "type": "string",
                    "description": "Record ID (rec...)",
                },
                "return_fields_by_field_id": {
                    "type": "boolean",
                    "default": False,
                },
                "cell_format": {
                    "type": "string",
                    "enum": ["json", "string"],
                    "default": "json",
                    "description": "string returns display text; time zone and locale default to UTC/en-us",
                },
                "time_zone": {
                    "type": "string",
                    "description": "IANA time zone for string cell format, such as America/New_York",
                },
                "user_locale": {
                    "type": "string",
                    "description": "Locale for string cell format, such as en-us",
                },
                "include_date_dependency_metadata": {
                    "type": "boolean",
                    "default": False,
                    "description": "Return linked records as objects with date dependency metadata",
                },
            },
            "required": ["base_id", "table_id", "record_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "airtable.search_records",
        "provider": "airtable",
        "description": "Substring search a chosen field via FIND() — convenience wrapper over list_records.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "base_id": _base_id_prop(),
                "table_id": _table_id_prop(),
                "field": {
                    "type": "string",
                    "description": "Field name to search (wrapped in {} by the adapter)",
                },
                "query": {"type": "string"},
                "case_sensitive": {"type": "boolean", "default": False},
                "max_records": {
                    "type": "integer",
                    "default": 50,
                    "minimum": 1,
                    "maximum": 100,
                },
            },
            "required": ["base_id", "table_id", "field", "query"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "airtable.create_records",
        "provider": "airtable",
        "description": "Create up to 10 records in a single call.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "base_id": _base_id_prop(),
                "table_id": _table_id_prop(),
                "records": {
                    "type": "array",
                    "minItems": 1,
                    "maxItems": 10,
                    "items": {
                        "type": "object",
                        "properties": {
                            "fields": {"type": "object", "additionalProperties": True},
                        },
                        "required": ["fields"],
                    },
                },
                "typecast": {
                    "type": "boolean",
                    "default": False,
                    "description": "Allow Airtable to coerce values (e.g. auto-create select options)",
                },
                "return_fields_by_field_id": {
                    "type": "boolean",
                    "default": False,
                },
            },
            "required": ["base_id", "table_id", "records"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "airtable.update_records",
        "provider": "airtable",
        "description": "Partial-update (PATCH) up to 10 records. With perform_upsert, dedupes by the merge fields.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "base_id": _base_id_prop(),
                "table_id": _table_id_prop(),
                "records": {
                    "type": "array",
                    "minItems": 1,
                    "maxItems": 10,
                    "items": {
                        "type": "object",
                        "properties": {
                            "id": {"type": "string"},
                            "fields": {"type": "object", "additionalProperties": True},
                        },
                        "required": ["fields"],
                    },
                },
                "typecast": {"type": "boolean", "default": False},
                "return_fields_by_field_id": {
                    "type": "boolean",
                    "default": False,
                    "description": "Key the returned fields by field ID instead of name",
                },
                "perform_upsert": {
                    "type": "object",
                    "description": "When set, upsert by matching these field IDs",
                    "properties": {
                        "fields_to_merge_on": {
                            "type": "array",
                            "items": {"type": "string"},
                            "minItems": 1,
                            "maxItems": 3,
                        },
                    },
                    "required": ["fields_to_merge_on"],
                },
            },
            "required": ["base_id", "table_id", "records"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "airtable.replace_records",
        "provider": "airtable",
        "destructive": True,
        "description": "Full-replace (PUT) up to 10 records. Unset fields are cleared. Destructive.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "base_id": _base_id_prop(),
                "table_id": _table_id_prop(),
                "records": {
                    "type": "array",
                    "minItems": 1,
                    "maxItems": 10,
                    "items": {
                        "type": "object",
                        "properties": {
                            "id": {"type": "string"},
                            "fields": {"type": "object", "additionalProperties": True},
                        },
                        "required": ["id", "fields"],
                    },
                },
                "typecast": {"type": "boolean", "default": False},
                "return_fields_by_field_id": {
                    "type": "boolean",
                    "default": False,
                    "description": "Key the returned fields by field ID instead of name",
                },
            },
            "required": ["base_id", "table_id", "records"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "airtable.delete_records",
        "provider": "airtable",
        "destructive": True,
        "description": "Delete up to 10 records by ID. Destructive.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "base_id": _base_id_prop(),
                "table_id": _table_id_prop(),
                "record_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "minItems": 1,
                    "maxItems": 10,
                },
            },
            "required": ["base_id", "table_id", "record_ids"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "airtable.create_table",
        "provider": "airtable",
        "description": "Create a new table in a base.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "base_id": _base_id_prop(),
                "name": {"type": "string"},
                "description": {"type": "string"},
                "fields": {
                    "type": "array",
                    "minItems": 1,
                    "items": {
                        "type": "object",
                        "properties": {
                            "name": {"type": "string"},
                            "type": {"type": "string", "enum": _FIELD_TYPE_ENUM},
                            "options": {"type": "object"},
                            "description": {"type": "string"},
                        },
                        "required": ["name", "type"],
                    },
                },
            },
            "required": ["base_id", "name", "fields"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "airtable.create_field",
        "provider": "airtable",
        "description": "Add a field to an existing table.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "base_id": _base_id_prop(),
                "table_id": _table_id_prop(),
                "name": {"type": "string"},
                "type": {"type": "string", "enum": _FIELD_TYPE_ENUM},
                "options": {"type": "object"},
                "description": {"type": "string"},
            },
            "required": ["base_id", "table_id", "name", "type"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "airtable.update_field",
        "provider": "airtable",
        "description": "Rename or describe a field. Airtable disallows type changes except for select options.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "base_id": _base_id_prop(),
                "table_id": _table_id_prop(),
                "field_id": {"type": "string", "description": "Field ID (fld...)"},
                "name": {"type": "string"},
                "description": {"type": "string"},
                "options": {"type": "object"},
            },
            "required": ["base_id", "table_id", "field_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "airtable.list_record_comments",
        "provider": "airtable",
        "description": "Read comments on a record.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "base_id": _base_id_prop(),
                "table_id": _table_id_prop(),
                "record_id": {"type": "string"},
                "page_size": {
                    "type": "integer",
                    "default": 100,
                    "minimum": 1,
                    "maximum": 100,
                },
                "offset": {"type": "string"},
            },
            "required": ["base_id", "table_id", "record_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "airtable.create_record_comment",
        "provider": "airtable",
        "description": "Add a comment to a record. Use @[usr...] to mention a user.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "base_id": _base_id_prop(),
                "table_id": _table_id_prop(),
                "record_id": {"type": "string"},
                "text": {"type": "string"},
                "parent_comment_id": {
                    "type": "string",
                    "description": "Comment ID (com...) to reply to, from list_record_comments",
                },
            },
            "required": ["base_id", "table_id", "record_id", "text"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "airtable.list_webhooks",
        "provider": "airtable",
        "description": "List webhooks registered for a base. Per-webhook macSecretBase64 is scrubbed.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "base_id": _base_id_prop(),
            },
            "required": ["base_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "airtable.create_webhook",
        "provider": "airtable",
        "description": "Subscribe to record/field/table changes in a base. The returned macSecretBase64 is the only point at which Airtable reveals the signing secret — the adapter scrubs it from this response, so capture it operator-side before delegating creation to an agent.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "base_id": _base_id_prop(),
                "notification_url": {"type": "string", "format": "uri"},
                "specification": {
                    "type": "object",
                    "description": "Airtable webhook spec — filters, fromSources, includes, etc.",
                },
            },
            "required": ["base_id", "notification_url", "specification"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "airtable.delete_webhook",
        "provider": "airtable",
        "destructive": True,
        "description": "Remove a webhook subscription. Destructive.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "base_id": _base_id_prop(),
                "webhook_id": _webhook_id_prop(),
            },
            "required": ["base_id", "webhook_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "airtable.refresh_webhook",
        "provider": "airtable",
        "description": (
            "Extend the 7-day expiration window of a webhook. Airtable webhooks "
            "auto-expire 7 days after the last refresh or payload fetch; an "
            "external cron should call this every 6 days per webhook. "
            "Non-destructive renewal."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "base_id": _base_id_prop(),
                "webhook_id": _webhook_id_prop(),
            },
            "required": ["base_id", "webhook_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "airtable.update_record",
        "provider": "airtable",
        "description": "Partial-update (PATCH) one record. Only the given fields change.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "base_id": _base_id_prop(),
                "table_id": _table_id_prop(),
                "record_id": _record_id_prop(),
                "fields": {
                    "type": "object",
                    "additionalProperties": True,
                    "description": "Cell values keyed by field name or field ID",
                },
                "typecast": {
                    "type": "boolean",
                    "default": False,
                    "description": "Let Airtable convert string values to the field type",
                },
                "return_fields_by_field_id": {
                    "type": "boolean",
                    "default": False,
                    "description": "Key the returned fields by field ID instead of name",
                },
            },
            "required": ["base_id", "table_id", "record_id", "fields"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "airtable.replace_record",
        "provider": "airtable",
        "destructive": True,
        "description": "Full-replace (PUT) one record. Fields not given are cleared.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "base_id": _base_id_prop(),
                "table_id": _table_id_prop(),
                "record_id": _record_id_prop(),
                "fields": {
                    "type": "object",
                    "additionalProperties": True,
                    "description": "Complete cell values keyed by field name or field ID",
                },
                "typecast": {
                    "type": "boolean",
                    "default": False,
                    "description": "Let Airtable convert string values to the field type",
                },
                "return_fields_by_field_id": {
                    "type": "boolean",
                    "default": False,
                    "description": "Key the returned fields by field ID instead of name",
                },
            },
            "required": ["base_id", "table_id", "record_id", "fields"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "airtable.delete_record",
        "provider": "airtable",
        "destructive": True,
        "description": "Delete one record. Returns {id, deleted}. Cannot be undone.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "base_id": _base_id_prop(),
                "table_id": _table_id_prop(),
                "record_id": _record_id_prop(),
            },
            "required": ["base_id", "table_id", "record_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "airtable.sync_csv",
        "provider": "airtable",
        "destructive": True,
        "description": "Push CSV rows into a Sync API table (10k rows, 2 MB max per request).",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "base_id": _base_id_prop(),
                "table_id": _table_id_prop(),
                "api_endpoint_sync_id": {
                    "type": "string",
                    "description": "Sync ID from the synced table's settings in Airtable",
                },
                "csv": {
                    "type": "string",
                    "description": "Raw CSV text with a header row matching the sync columns",
                },
            },
            "required": ["base_id", "table_id", "api_endpoint_sync_id", "csv"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "airtable.update_record_comment",
        "provider": "airtable",
        "description": "Replace a comment's text. Only the comment author can edit it.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "base_id": _base_id_prop(),
                "table_id": _table_id_prop(),
                "record_id": _record_id_prop(),
                "comment_id": _comment_id_prop(),
                "text": {
                    "type": "string",
                    "description": "New comment text; use @[usr...] to mention a user",
                },
            },
            "required": ["base_id", "table_id", "record_id", "comment_id", "text"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "airtable.delete_record_comment",
        "provider": "airtable",
        "destructive": True,
        "description": "Delete a comment. Only the author can delete it; this cannot be undone.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "base_id": _base_id_prop(),
                "table_id": _table_id_prop(),
                "record_id": _record_id_prop(),
                "comment_id": _comment_id_prop(),
            },
            "required": ["base_id", "table_id", "record_id", "comment_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "airtable.get_current_user",
        "provider": "airtable",
        "description": "Get the token owner's user ID, plus email when the PAT has user.email:read.",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
    },
    {
        "capability_id": "airtable.create_base",
        "provider": "airtable",
        "description": "Create a new base in a workspace with at least one table.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_id": _workspace_id_prop(),
                "name": {"type": "string", "description": "Name for the new base"},
                "tables": {
                    "type": "array",
                    "minItems": 1,
                    "description": "Tables to create; the first field of each is its primary field",
                    "items": {
                        "type": "object",
                        "properties": {
                            "name": {"type": "string", "description": "Table name"},
                            "description": {
                                "type": "string",
                                "description": "Optional table description",
                            },
                            "fields": {
                                "type": "array",
                                "minItems": 1,
                                "description": "Fields to create in this table",
                                "items": {
                                    "type": "object",
                                    "properties": {
                                        "name": {
                                            "type": "string",
                                            "description": "Field name",
                                        },
                                        "type": {
                                            "type": "string",
                                            "enum": _FIELD_TYPE_ENUM,
                                            "description": "Airtable field type",
                                        },
                                        "options": {
                                            "type": "object",
                                            "description": "Type-specific field options",
                                        },
                                        "description": {
                                            "type": "string",
                                            "description": "Optional field description",
                                        },
                                    },
                                    "required": ["name", "type"],
                                },
                            },
                        },
                        "required": ["name", "fields"],
                    },
                },
            },
            "required": ["workspace_id", "name", "tables"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "airtable.get_base",
        "provider": "airtable",
        "description": "Get a base's workspace, permission level, and optionally its collaborators.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "base_id": _base_id_prop(),
                "include": {
                    "type": "array",
                    "items": {
                        "type": "string",
                        "enum": [
                            "collaborators",
                            "interfaces",
                            "packages",
                        ],
                    },
                    "description": "Extra sections to include in the response",
                },
            },
            "required": ["base_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "airtable.update_table",
        "provider": "airtable",
        "description": "Rename a table or change its description or date dependency settings.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "base_id": _base_id_prop(),
                "table_id": _table_id_prop(),
                "name": {"type": "string", "description": "New table name"},
                "description": {
                    "type": "string",
                    "description": "New table description, up to 20,000 characters",
                },
                "date_dependency_settings": {
                    "type": "object",
                    "description": "Airtable date dependency settings object for the table",
                },
            },
            "required": ["base_id", "table_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "airtable.list_views",
        "provider": "airtable",
        "description": "List the views in a base. Resolver feed for view_id.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "base_id": _base_id_prop(),
                "include_visible_field_ids": {
                    "type": "boolean",
                    "default": False,
                    "description": "Include visibleFieldIds on grid views",
                },
            },
            "required": ["base_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "airtable.get_view",
        "provider": "airtable",
        "description": "Get one view's type, name, and owner if personal.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "base_id": _base_id_prop(),
                "view_id": _view_id_prop(),
                "include_visible_field_ids": {
                    "type": "boolean",
                    "default": False,
                    "description": "Include visibleFieldIds when the view is a grid",
                },
            },
            "required": ["base_id", "view_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "airtable.get_interface",
        "provider": "airtable",
        "description": "Get an interface's name, permission level, and optionally its collaborators.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "base_id": _base_id_prop(),
                "page_bundle_id": {
                    "type": "string",
                    "description": "Interface ID (pbd...) from get_base with include=interfaces",
                },
                "include": {
                    "type": "array",
                    "items": {"type": "string", "enum": ["collaborators"]},
                    "description": "Extra sections to include in the response",
                },
            },
            "required": ["base_id", "page_bundle_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "airtable.list_block_installations",
        "provider": "airtable",
        "description": "List extensions (blocks) installed in a base.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "base_id": _base_id_prop(),
            },
            "required": ["base_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "airtable.get_workspace",
        "provider": "airtable",
        "description": "Get a workspace's name, base IDs, restrictions, and optionally collaborators.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workspace_id": _workspace_id_prop(),
                "include": {
                    "type": "array",
                    "items": {"type": "string", "enum": ["collaborators"]},
                    "description": "Extra sections to include in the response",
                },
            },
            "required": ["workspace_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "airtable.list_webhook_payloads",
        "provider": "airtable",
        "description": "Read change payloads queued for a webhook. Also extends its 7-day expiry.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "base_id": _base_id_prop(),
                "webhook_id": _webhook_id_prop(),
                "cursor": {
                    "type": "integer",
                    "minimum": 1,
                    "description": "Cursor from the previous response; omit to start at 1",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 50,
                    "description": "Maximum payloads to return, up to 50",
                },
            },
            "required": ["base_id", "webhook_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "airtable.enable_webhook_notifications",
        "provider": "airtable",
        "description": "Turn notification pings to a webhook's URL on or off.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "base_id": _base_id_prop(),
                "webhook_id": _webhook_id_prop(),
                "enable": {
                    "type": "boolean",
                    "description": "True to send pings to the notification URL, false to pause",
                },
            },
            "required": ["base_id", "webhook_id", "enable"],
        },
        "required_scopes": [],
    },
]

from annotations import ANNOTATIONS
from constellation_connector import annotations as _annotations

CAPABILITIES = _annotations.apply(CAPABILITIES, ANNOTATIONS)
