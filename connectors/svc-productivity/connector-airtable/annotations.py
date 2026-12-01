"""Effect and scope annotations for the Airtable capabilities."""

SCOPE_ROLES = [
    {
        "name": "base",
        "label": "Airtable base",
        "description": "Base ID (app...) the call reads or changes",
        "case_insensitive": False,
    },
    {
        "name": "table",
        "label": "Airtable table",
        "description": "Table ID (tbl...) or table name within the base",
        "case_insensitive": False,
    },
]

ANNOTATIONS = {
    "airtable.create_base": {"effect": "write"},
    "airtable.create_field": {
        "effect": "write",
        "scopes": {"base_id": "base", "table_id": "table"},
    },
    "airtable.create_record_comment": {
        "effect": "write",
        "scopes": {"base_id": "base", "table_id": "table"},
    },
    "airtable.create_records": {
        "effect": "write",
        "scopes": {"base_id": "base", "table_id": "table"},
    },
    "airtable.create_table": {"effect": "write", "scopes": {"base_id": "base"}},
    "airtable.create_webhook": {"effect": "write", "scopes": {"base_id": "base"}},
    "airtable.delete_record": {
        "effect": "destructive",
        "scopes": {"base_id": "base", "table_id": "table"},
    },
    "airtable.delete_record_comment": {
        "effect": "destructive",
        "scopes": {"base_id": "base", "table_id": "table"},
    },
    "airtable.delete_records": {
        "effect": "destructive",
        "scopes": {"base_id": "base", "table_id": "table"},
    },
    "airtable.delete_webhook": {"effect": "destructive", "scopes": {"base_id": "base"}},
    "airtable.enable_webhook_notifications": {
        "effect": "write",
        "scopes": {"base_id": "base"},
    },
    "airtable.get_base": {"effect": "read", "scopes": {"base_id": "base"}},
    "airtable.get_current_user": {"effect": "read", "unscoped": True},
    "airtable.get_interface": {"effect": "read", "scopes": {"base_id": "base"}},
    "airtable.get_record": {
        "effect": "read",
        "scopes": {"base_id": "base", "table_id": "table"},
    },
    "airtable.get_view": {"effect": "read", "scopes": {"base_id": "base"}},
    "airtable.get_workspace": {"effect": "read"},
    "airtable.list_bases": {"effect": "read"},
    "airtable.list_block_installations": {
        "effect": "read",
        "scopes": {"base_id": "base"},
    },
    "airtable.list_record_comments": {
        "effect": "read",
        "scopes": {"base_id": "base", "table_id": "table"},
    },
    "airtable.list_records": {
        "effect": "read",
        "scopes": {"base_id": "base", "table_id": "table"},
    },
    "airtable.list_tables": {"effect": "read", "scopes": {"base_id": "base"}},
    "airtable.list_views": {"effect": "read", "scopes": {"base_id": "base"}},
    "airtable.list_webhook_payloads": {"effect": "read", "scopes": {"base_id": "base"}},
    "airtable.list_webhooks": {"effect": "read", "scopes": {"base_id": "base"}},
    "airtable.refresh_webhook": {"effect": "write", "scopes": {"base_id": "base"}},
    "airtable.replace_record": {
        "effect": "destructive",
        "scopes": {"base_id": "base", "table_id": "table"},
    },
    "airtable.replace_records": {
        "effect": "destructive",
        "scopes": {"base_id": "base", "table_id": "table"},
    },
    "airtable.search_records": {
        "effect": "read",
        "scopes": {"base_id": "base", "table_id": "table"},
    },
    "airtable.sync_csv": {
        "effect": "destructive",
        "scopes": {"base_id": "base", "table_id": "table"},
    },
    "airtable.update_field": {
        "effect": "write",
        "scopes": {"base_id": "base", "table_id": "table"},
    },
    "airtable.update_record": {
        "effect": "write",
        "scopes": {"base_id": "base", "table_id": "table"},
    },
    "airtable.update_record_comment": {
        "effect": "write",
        "scopes": {"base_id": "base", "table_id": "table"},
    },
    "airtable.update_records": {
        "effect": "write",
        "scopes": {"base_id": "base", "table_id": "table"},
    },
    "airtable.update_table": {
        "effect": "write",
        "scopes": {"base_id": "base", "table_id": "table"},
    },
}
