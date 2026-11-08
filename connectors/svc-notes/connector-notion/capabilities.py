"""Notion connector capability declarations."""


def _database_id_prop():
    return {
        "type": "string",
        "description": "Notion database ID",
        "x-enum-from": "notion.list_databases",
        "x-enum-value-path": "$.databases[*].id",
        "x-enum-label-path": "$.databases[*].title[0].plain_text",
    }


def _page_id_runtime():
    return {
        "type": "string",
        "description": "Notion page ID from a prior search or query_database result.",
    }


def _block_id_runtime():
    return {
        "type": "string",
        "description": (
            "Block ID from a get_block_children result. A page_id also works "
            "(the page's root)."
        ),
    }


def _user_id_prop():
    return {
        "type": "string",
        "description": "Notion user ID",
        "x-enum-from": "notion.list_users",
        "x-enum-value-path": "$.users[*].id",
        "x-enum-label-path": "$.users[*].name",
    }


def _data_source_id_prop():
    return {
        "type": "string",
        "description": "Notion data source id from list_data_sources.",
        "x-enum-from": "notion.list_data_sources",
        "x-enum-value-path": "$.data_sources[*].id",
        "x-enum-label-path": "$.data_sources[*].title[0].plain_text",
    }


def _rich_text_prop(description):
    return {"type": "array", "items": {"type": "object"}, "description": description}


def _comment_id_prop():
    return {
        "type": "string",
        "description": "Comment id from list_comments or create_comment.",
    }


def _view_id_prop():
    return {
        "type": "string",
        "description": "Notion view id from list_views.",
    }


def _query_id_prop():
    return {
        "type": "string",
        "description": "View query id from the id field of a create_view_query result.",
    }


def _view_filter_props():
    return {
        "filter": {
            "type": "object",
            "description": "Filter in the same shape as query_data_source filter.",
        },
        "sorts": {
            "type": "array",
            "items": {"type": "object"},
            "description": "Property sorts, each {property, direction}.",
        },
        "quick_filters": {
            "type": "object",
            "description": "Filter bar pins as {property name or id: filter condition}.",
        },
        "configuration": {
            "type": "object",
            "description": "View layout config. Its type field must match the view type.",
        },
    }


def _page_size_prop():
    return {
        "type": "integer",
        "minimum": 1,
        "maximum": 100,
        "default": 25,
        "description": "Results per page, 1 to 100.",
    }


def _start_cursor_prop():
    return {
        "type": "string",
        "description": "Pagination cursor from next_cursor of a prior response.",
    }


def _markdown_version_prop():
    return {
        "type": "string",
        "enum": ["v1", "v2"],
        "description": "Markdown syntax: v1 enhanced markdown (default) or v2 Notion-flavored.",
    }


# Notion's authorize endpoint doesn't take a ``scope`` parameter — access is
# bounded by which pages/databases the workspace admin shares with the
# integration at install time. We expose a single empty-scope option so the
# generic OAuth builder emits ``scope=``, which Notion ignores.
_NOTION_SCOPE = {
    "scope": "",
    "label": "Access Notion pages and databases shared with this integration",
    "capabilities": [],
    "default": True,
}


CAPABILITIES = [
    {
        "capability_id": "notion.search",
        "provider": "notion",
        "description": (
            "Global search across pages and databases the integration has access to"
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "Search query string. Matches against page/database titles.",
                },
                "filter_value": {
                    "type": "string",
                    "enum": ["page", "database"],
                    "description": "Restrict results to pages or databases only",
                },
                "sort_direction": {
                    "type": "string",
                    "enum": ["ascending", "descending"],
                    "description": "Sort by last_edited_time",
                },
                "page_size": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 25,
                },
                "start_cursor": {
                    "type": "string",
                    "description": "Pagination cursor from a prior response",
                },
            },
        },
        "required_scopes": [],
        "scope_options": [_NOTION_SCOPE],
    },
    {
        "capability_id": "notion.list_databases",
        "provider": "notion",
        "description": "List databases the integration has access to (search filtered to databases)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "Optional title-match filter",
                },
                "page_size": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 25,
                },
                "start_cursor": {"type": "string"},
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "notion.get_database",
        "provider": "notion",
        "description": "Get a database's schema (properties, title, parent)",
        "parameter_schema": {
            "type": "object",
            "properties": {"database_id": _database_id_prop()},
            "required": ["database_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "notion.query_database",
        "provider": "notion",
        "description": "Query pages in a database with filters and sorts",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "database_id": _database_id_prop(),
                "filter": {
                    "type": "object",
                    "description": (
                        "Notion filter object. Recursive AND/OR composition with "
                        "per-property filter shapes. See Notion's API docs."
                    ),
                },
                "sorts": {
                    "type": "array",
                    "description": "Array of sort objects ({property|timestamp, direction})",
                    "items": {"type": "object"},
                },
                "page_size": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 25,
                },
                "start_cursor": {"type": "string"},
            },
            "required": ["database_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "notion.get_page",
        "provider": "notion",
        "description": (
            "Get a page's properties. Use get_block_children to read block content."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "page_id": _page_id_runtime(),
                "filter_properties": {
                    "type": "array",
                    "maxItems": 100,
                    "items": {"type": "string"},
                    "description": "Property names or ids from get_database to return. Others are left out.",
                },
            },
            "required": ["page_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "notion.get_page_property",
        "provider": "notion",
        "description": (
            "Retrieve a single page property item; paginated for rollups and relations "
            "that can exceed the bundle returned by get_page."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "page_id": _page_id_runtime(),
                "property_id": {
                    "type": "string",
                    "description": "Notion property id (from the database schema).",
                },
                "page_size": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 25,
                },
                "start_cursor": {"type": "string"},
            },
            "required": ["page_id", "property_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "notion.create_page",
        "provider": "notion",
        "description": (
            "Create a new page under a database or page parent. "
            "Properties shape varies per database schema. "
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "parent": {
                    "type": "object",
                    "description": (
                        "Parent reference: {database_id: <id>}, {data_source_id: <id>} or "
                        "{page_id: <id>}. Use data_source_id for databases with several "
                        "data sources. Database parents take properties matching the "
                        "schema; page parents take a title-only properties object."
                    ),
                },
                "properties": {
                    "type": "object",
                    "description": (
                        "Page properties as {property_name|id: value}. Value shape depends "
                        "on the property type (title, rich_text, select, date, relation, etc.). "
                        "Optional when markdown or a template is given."
                    ),
                },
                "children": {
                    "type": "array",
                    "description": "Optional initial block content (array of block objects).",
                    "items": {"type": "object"},
                },
                "icon": {"type": "object"},
                "cover": {"type": "object"},
                "markdown": {
                    "type": "string",
                    "description": "Page content as markdown. Use instead of children.",
                },
                "markdown_version": _markdown_version_prop(),
                "allow_async": {
                    "type": "boolean",
                    "description": "Return an async task for get_async_task instead of waiting. Needs markdown.",
                },
                "template_id": {
                    "type": "string",
                    "description": "Template page id from list_data_source_templates to apply.",
                },
                "use_default_template": {
                    "type": "boolean",
                    "description": "Apply the data source's default template.",
                },
                "template_timezone": {
                    "type": "string",
                    "description": "IANA timezone for template variables such as @now, e.g. Europe/London.",
                },
                "position": {
                    "type": "string",
                    "enum": ["page_start", "page_end"],
                    "description": "Where to place the page in a page parent. Defaults to page_end.",
                },
                "after_block_id": {
                    "type": "string",
                    "description": "Block id from get_block_children in the parent page to insert after.",
                },
                "silent": {
                    "type": "boolean",
                    "description": "Skip mention and person property notifications for this change.",
                },
            },
            "required": ["parent"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "notion.update_page_properties",
        "provider": "notion",
        "description": (
            "Update properties on an existing page (does not modify block content). "
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "page_id": _page_id_runtime(),
                "properties": {
                    "type": "object",
                    "description": "Properties to update. Same shape as create_page.properties.",
                },
            },
            "required": ["page_id", "properties"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "notion.archive_page",
        "provider": "notion",
        "description": ("Archive (or restore) a page."),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "page_id": _page_id_runtime(),
                "archived": {
                    "type": "boolean",
                    "default": True,
                    "description": "True to archive, false to restore",
                },
            },
            "required": ["page_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "notion.get_block_children",
        "provider": "notion",
        "description": "List a block's (or page's) immediate child blocks. Use to read page content.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "block_id": _block_id_runtime(),
                "page_size": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 25,
                },
                "start_cursor": {"type": "string"},
            },
            "required": ["block_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "notion.append_block_children",
        "provider": "notion",
        "description": ("Append blocks to the end of a block or page. "),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "block_id": _block_id_runtime(),
                "children": {
                    "type": "array",
                    "description": "Block objects to append.",
                    "items": {"type": "object"},
                },
                "after": {
                    "type": "string",
                    "description": "Optional block_id to insert after",
                },
                "position": {
                    "type": "string",
                    "enum": ["start", "end"],
                    "description": "Insert at the start or end of the parent. Not used with after.",
                },
                "silent": {
                    "type": "boolean",
                    "description": "Skip mention and person property notifications for this change.",
                },
            },
            "required": ["block_id", "children"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "notion.update_block",
        "provider": "notion",
        "description": (
            "Update an existing block's content. The body shape must match the "
            "block's type (e.g. {paragraph: {rich_text: [...]}}). "
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "block_id": _block_id_runtime(),
                "type_fields": {
                    "type": "object",
                    "description": (
                        "Patch body keyed by block type, e.g. {paragraph: "
                        "{rich_text: [{type: 'text', text: {content: 'updated'}}]}}."
                    ),
                },
                "archived": {
                    "type": "boolean",
                    "description": "Optionally archive/unarchive while updating.",
                },
            },
            "required": ["block_id", "type_fields"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "notion.delete_block",
        "provider": "notion",
        "description": (
            "Delete a block (Notion archives it; this is the only delete on blocks). "
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "block_id": _block_id_runtime(),
            },
            "required": ["block_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "notion.list_users",
        "provider": "notion",
        "description": "List users in the workspace (paginated)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "page_size": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 25,
                },
                "start_cursor": {"type": "string"},
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "notion.get_user",
        "provider": "notion",
        "description": "Get a single user by id",
        "parameter_schema": {
            "type": "object",
            "properties": {"user_id": _user_id_prop()},
            "required": ["user_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "notion.get_me",
        "provider": "notion",
        "description": "Get the bot user attached to this integration token",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
    },
    {
        "capability_id": "notion.list_comments",
        "provider": "notion",
        "description": "List unresolved comments on a block or page",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "block_id": _block_id_runtime(),
                "page_size": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 25,
                },
                "start_cursor": {"type": "string"},
            },
            "required": ["block_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "notion.create_comment",
        "provider": "notion",
        "description": (
            "Add a comment to a page, block, or existing discussion thread. "
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "parent": {
                    "type": "object",
                    "description": (
                        "{page_id: <id>} or {block_id: <id>} for a new comment. "
                        "Mutually exclusive with discussion_id."
                    ),
                },
                "discussion_id": {
                    "type": "string",
                    "description": (
                        "Existing discussion thread id; required when replying. "
                        "Mutually exclusive with parent."
                    ),
                },
                "rich_text": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "Notion rich_text array forming the comment body.",
                },
                "markdown": {
                    "type": "string",
                    "description": "Comment body as inline markdown. Use instead of rich_text.",
                },
                "markdown_version": _markdown_version_prop(),
                "attachment_file_upload_ids": {
                    "type": "array",
                    "maxItems": 3,
                    "items": {"type": "string"},
                    "description": "Up to 3 uploaded file ids from list_file_uploads to attach.",
                },
                "display_name": {
                    "type": "string",
                    "enum": ["integration", "user", "custom"],
                    "description": "Author name shown on the comment. Defaults to the integration.",
                },
                "custom_display_name": {
                    "type": "string",
                    "description": "Author name to show when display_name is custom.",
                },
            },
        },
        "required_scopes": [],
    },
]

CAPABILITIES += [
    {
        "capability_id": "notion.get_block",
        "provider": "notion",
        "description": "Get a single block by id, including its type-specific content",
        "parameter_schema": {
            "type": "object",
            "properties": {"block_id": _block_id_runtime()},
            "required": ["block_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "notion.update_page",
        "provider": "notion",
        "description": (
            "Update a page's properties, icon, cover, lock state, or apply a template"
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "page_id": _page_id_runtime(),
                "properties": {
                    "type": "object",
                    "description": "Properties to update, same shape as create_page properties.",
                },
                "icon": {
                    "type": "object",
                    "description": "Icon object, e.g. {emoji: '🚀'} or an external file object.",
                },
                "cover": {
                    "type": "object",
                    "description": "Cover image file object, e.g. {external: {url: 'https://...'}}.",
                },
                "is_locked": {
                    "type": "boolean",
                    "description": "Lock or unlock the page from editing in the Notion app.",
                },
                "template_id": {
                    "type": "string",
                    "description": "Template page id from list_data_source_templates to apply.",
                },
                "use_default_template": {
                    "type": "boolean",
                    "description": "Apply the data source's default template instead of a template_id.",
                },
                "erase_content": {
                    "type": "boolean",
                    "description": "Erase all existing page content. Cannot be undone through the API.",
                },
                "silent": {
                    "type": "boolean",
                    "description": "Skip update and mention notifications for this change.",
                },
            },
            "required": ["page_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "notion.move_page",
        "provider": "notion",
        "description": "Move a page under a different parent page or data source",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "page_id": _page_id_runtime(),
                "parent_page_id": {
                    "type": "string",
                    "description": "New parent page id from search. Exclusive with parent_data_source_id.",
                },
                "parent_data_source_id": {
                    "type": "string",
                    **_data_source_id_prop(),
                    "description": "New parent data source id from list_data_sources.",
                },
            },
            "required": ["page_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "notion.get_page_markdown",
        "provider": "notion",
        "description": "Get a page's full content rendered as markdown",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "page_id": _page_id_runtime(),
                "include_transcript": {
                    "type": "boolean",
                    "description": "Include meeting note transcripts in the output.",
                },
                "markdown_version": _markdown_version_prop(),
            },
            "required": ["page_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "notion.update_page_markdown",
        "provider": "notion",
        "description": (
            "Edit a page's content using markdown: search and replace, full replace, "
            "or insert"
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "page_id": _page_id_runtime(),
                "operation": {
                    "type": "string",
                    "enum": [
                        "update_content",
                        "replace_content",
                        "insert_content",
                        "replace_content_range",
                    ],
                    "description": "Edit mode. update_content and replace_content are recommended.",
                },
                "content_updates": {
                    "type": "array",
                    "description": "For update_content: list of {old_str, new_str, replace_all_matches}.",
                    "items": {
                        "type": "object",
                        "properties": {
                            "old_str": {
                                "type": "string",
                                "description": "Existing markdown text to find.",
                            },
                            "new_str": {
                                "type": "string",
                                "description": "Replacement markdown text.",
                            },
                            "replace_all_matches": {
                                "type": "boolean",
                                "description": "Replace every match instead of requiring one.",
                            },
                        },
                        "required": ["old_str", "new_str"],
                    },
                },
                "new_str": {
                    "type": "string",
                    "description": "For replace_content: the full new page content as markdown.",
                },
                "content": {
                    "type": "string",
                    "description": "For insert_content or replace_content_range: markdown to write.",
                },
                "after": {
                    "type": "string",
                    "description": "For insert_content: existing text to insert after, as 'start...end'.",
                },
                "position": {
                    "type": "string",
                    "enum": ["start", "end"],
                    "description": "For insert_content: insert at the start or end of the page.",
                },
                "content_range": {
                    "type": "string",
                    "description": "For replace_content_range: existing text range as 'start...end'.",
                },
                "allow_deleting_content": {
                    "type": "boolean",
                    "description": "Allow the edit to delete child pages or databases.",
                },
                "markdown_version": _markdown_version_prop(),
                "allow_async": {
                    "type": "boolean",
                    "description": "Return an async task to poll with get_async_task for large edits.",
                },
            },
            "required": ["page_id", "operation"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "notion.get_async_task",
        "provider": "notion",
        "description": "Get the status and result of an async task from a markdown write",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "task_id": {
                    "type": "string",
                    "description": "Async task id returned by a request sent with allow_async.",
                },
            },
            "required": ["task_id"],
        },
        "required_scopes": [],
    },
]

CAPABILITIES += [
    {
        "capability_id": "notion.create_database",
        "provider": "notion",
        "description": "Create a database as a child of a page, with its property schema",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "parent_page_id": {
                    "type": "string",
                    "description": "Page id from search that will contain the new database.",
                },
                "title": _rich_text_prop("Database title as a Notion rich_text array."),
                "description": _rich_text_prop(
                    "Database description as a Notion rich_text array."
                ),
                "properties": {
                    "type": "object",
                    "description": "Property schema as {name: config}. Must include one title property.",
                },
                "is_inline": {
                    "type": "boolean",
                    "description": "Show the database inline in the parent page.",
                },
                "icon": {
                    "type": "object",
                    "description": "Icon object, e.g. {emoji: '📋'}.",
                },
                "cover": {
                    "type": "object",
                    "description": "Cover file object, e.g. {external: {url: 'https://...'}}.",
                },
            },
            "required": ["parent_page_id", "properties"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "notion.update_database",
        "provider": "notion",
        "description": "Update a database's title, description, property schema, or display",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "database_id": _database_id_prop(),
                "title": _rich_text_prop("New title as a Notion rich_text array."),
                "description": _rich_text_prop(
                    "New description as a Notion rich_text array."
                ),
                "properties": {
                    "type": "object",
                    "description": "Schema changes as {name: config}. Set a name to null to remove it.",
                },
                "is_inline": {
                    "type": "boolean",
                    "description": "Show the database inline in its parent page.",
                },
                "icon": {"type": "object", "description": "New icon object."},
                "cover": {"type": "object", "description": "New cover file object."},
                "archived": {
                    "type": "boolean",
                    "description": "True to move the database to trash, false to restore it.",
                },
            },
            "required": ["database_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "notion.list_data_sources",
        "provider": "notion",
        "description": "List data sources (database tables) shared with the integration",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "Optional text to match against data source titles.",
                },
                "page_size": _page_size_prop(),
                "start_cursor": _start_cursor_prop(),
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "notion.get_data_source",
        "provider": "notion",
        "description": "Get a data source's property schema, title, and parent database",
        "parameter_schema": {
            "type": "object",
            "properties": {"data_source_id": _data_source_id_prop()},
            "required": ["data_source_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "notion.query_data_source",
        "provider": "notion",
        "description": "Query pages in a data source with filters and sorts",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "data_source_id": _data_source_id_prop(),
                "filter": {
                    "type": "object",
                    "description": "Notion filter object with and/or composition of property filters.",
                },
                "sorts": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "Sort objects, each {property or timestamp, direction}.",
                },
                "filter_properties": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Property ids from get_data_source to include in each result.",
                },
                "result_type": {
                    "type": "string",
                    "enum": ["page", "data_source"],
                    "description": "Return only pages or only child data sources (wiki databases).",
                },
                "is_archived": {
                    "type": "boolean",
                    "description": "Return archived pages instead of active ones.",
                },
                "page_size": _page_size_prop(),
                "start_cursor": _start_cursor_prop(),
            },
            "required": ["data_source_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "notion.create_data_source",
        "provider": "notion",
        "description": "Add a new data source with its own schema to an existing database",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "database_id": _database_id_prop(),
                "properties": {
                    "type": "object",
                    "description": "Property schema as {name: config}. Must include one title property.",
                },
                "title": _rich_text_prop(
                    "Data source title as a Notion rich_text array."
                ),
                "icon": {
                    "type": "object",
                    "description": "Icon object, e.g. {emoji: '📋'}.",
                },
            },
            "required": ["database_id", "properties"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "notion.update_data_source",
        "provider": "notion",
        "description": "Update a data source's title, icon, or property schema, or trash it",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "data_source_id": _data_source_id_prop(),
                "title": _rich_text_prop("New title as a Notion rich_text array."),
                "icon": {"type": "object", "description": "New icon object."},
                "properties": {
                    "type": "object",
                    "description": "Schema changes as {name: config}. Set a name to null to remove it.",
                },
                "in_trash": {
                    "type": "boolean",
                    "description": "True to move the data source to trash, false to restore it.",
                },
                "parent_database_id": {
                    **_database_id_prop(),
                    "description": "Database id from list_databases to move the data source into.",
                },
            },
            "required": ["data_source_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "notion.list_data_source_templates",
        "provider": "notion",
        "description": "List page templates available in a data source",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "data_source_id": _data_source_id_prop(),
                "name": {
                    "type": "string",
                    "description": "Optional text to match against template names.",
                },
                "page_size": _page_size_prop(),
                "start_cursor": _start_cursor_prop(),
            },
            "required": ["data_source_id"],
        },
        "required_scopes": [],
    },
]

CAPABILITIES += [
    {
        "capability_id": "notion.get_comment",
        "provider": "notion",
        "description": "Get a single comment by id",
        "parameter_schema": {
            "type": "object",
            "properties": {"comment_id": _comment_id_prop()},
            "required": ["comment_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "notion.update_comment",
        "provider": "notion",
        "description": "Edit the body of a comment this integration created",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "comment_id": _comment_id_prop(),
                "rich_text": _rich_text_prop(
                    "New body as a Notion rich_text array. Exclusive with markdown."
                ),
                "markdown": {
                    "type": "string",
                    "description": "New body as inline markdown. Exclusive with rich_text.",
                },
                "markdown_version": _markdown_version_prop(),
            },
            "required": ["comment_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "notion.delete_comment",
        "provider": "notion",
        "description": "Delete a comment this integration created",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"comment_id": _comment_id_prop()},
            "required": ["comment_id"],
        },
        "required_scopes": [],
    },
]

CAPABILITIES += [
    {
        "capability_id": "notion.list_views",
        "provider": "notion",
        "description": "List the views of a database or data source",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "database_id": {
                    **_database_id_prop(),
                    "description": "Database id from list_databases. Give this or data_source_id.",
                },
                "data_source_id": {
                    **_data_source_id_prop(),
                    "description": "Data source id from list_data_sources. Give this or database_id.",
                },
                "page_size": _page_size_prop(),
                "start_cursor": _start_cursor_prop(),
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "notion.get_view",
        "provider": "notion",
        "description": "Get a view's type, filter, sorts, and layout configuration",
        "parameter_schema": {
            "type": "object",
            "properties": {"view_id": _view_id_prop()},
            "required": ["view_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "notion.create_view",
        "provider": "notion",
        "description": "Create a database view, dashboard widget, or linked database view",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "data_source_id": _data_source_id_prop(),
                "name": {
                    "type": "string",
                    "description": "Name shown on the view tab.",
                },
                "type": {
                    "type": "string",
                    "enum": [
                        "table",
                        "board",
                        "list",
                        "calendar",
                        "timeline",
                        "gallery",
                        "form",
                        "chart",
                        "map",
                        "dashboard",
                    ],
                    "description": "View layout type.",
                },
                "database_id": {
                    **_database_id_prop(),
                    "description": "Database id from list_databases to add the view tab to.",
                },
                "dashboard_view_id": {
                    **_view_id_prop(),
                    "description": "Dashboard view id from list_views to add a widget to.",
                },
                "new_database_page_id": {
                    "type": "string",
                    "description": "Page id from search to place a new linked database view on.",
                },
                **_view_filter_props(),
                "position": {
                    "type": "object",
                    "description": "Tab position for database_id views, e.g. {type: 'end'}.",
                },
                "placement": {
                    "type": "object",
                    "description": "Widget placement for dashboard_view_id, e.g. {type: 'new_row'}.",
                },
            },
            "required": ["data_source_id", "name", "type"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "notion.update_view",
        "provider": "notion",
        "description": "Rename a view or change its filter, sorts, quick filters, or layout",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "view_id": _view_id_prop(),
                "name": {"type": "string", "description": "New view name."},
                **_view_filter_props(),
                "clear_filter": {
                    "type": "boolean",
                    "description": "Remove the view's filter.",
                },
                "clear_sorts": {
                    "type": "boolean",
                    "description": "Remove the view's sorts.",
                },
                "clear_quick_filters": {
                    "type": "boolean",
                    "description": "Remove all of the view's quick filters.",
                },
            },
            "required": ["view_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "notion.delete_view",
        "provider": "notion",
        "description": "Delete a view from its database",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"view_id": _view_id_prop()},
            "required": ["view_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "notion.create_view_query",
        "provider": "notion",
        "description": "Run a view's filter and sorts and return the first page of results",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "view_id": _view_id_prop(),
                "page_size": _page_size_prop(),
            },
            "required": ["view_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "notion.get_view_query_results",
        "provider": "notion",
        "description": "Page through cached results of a view query (cache lasts 15 minutes)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "view_id": _view_id_prop(),
                "query_id": _query_id_prop(),
                "page_size": _page_size_prop(),
                "start_cursor": _start_cursor_prop(),
            },
            "required": ["view_id", "query_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "notion.delete_view_query",
        "provider": "notion",
        "description": "Discard a cached view query before it expires",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "view_id": _view_id_prop(),
                "query_id": _query_id_prop(),
            },
            "required": ["view_id", "query_id"],
        },
        "required_scopes": [],
    },
]

CAPABILITIES += [
    {
        "capability_id": "notion.create_file_upload",
        "provider": "notion",
        "description": (
            "Import a file from a public HTTPS URL into Notion for use in blocks or properties"
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "external_url": {
                    "type": "string",
                    "description": "Public HTTPS URL of the file to import.",
                },
                "filename": {
                    "type": "string",
                    "description": "File name with extension, e.g. report.pdf.",
                },
                "content_type": {
                    "type": "string",
                    "description": "MIME type, e.g. application/pdf. Inferred from filename if omitted.",
                },
            },
            "required": ["external_url", "filename"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "notion.get_file_upload",
        "provider": "notion",
        "description": "Get a file upload's status, name, and size",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "file_upload_id": {
                    "type": "string",
                    "description": "File upload id from list_file_uploads or create_file_upload.",
                    "x-enum-from": "notion.list_file_uploads",
                    "x-enum-value-path": "$.file_uploads[*].id",
                    "x-enum-label-path": "$.file_uploads[*].filename",
                },
            },
            "required": ["file_upload_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "notion.list_file_uploads",
        "provider": "notion",
        "description": "List file uploads created by this integration",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "status": {
                    "type": "string",
                    "enum": ["pending", "uploaded", "expired", "failed"],
                    "description": "Only return uploads with this status.",
                },
                "page_size": _page_size_prop(),
                "start_cursor": _start_cursor_prop(),
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "notion.list_custom_emojis",
        "provider": "notion",
        "description": "List the workspace's custom emojis",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "Optional exact emoji name to look up.",
                },
                "page_size": _page_size_prop(),
                "start_cursor": _start_cursor_prop(),
            },
        },
        "required_scopes": [],
    },
]

CAPABILITIES += [
    {
        "capability_id": "notion.create_meeting_note",
        "provider": "notion",
        "description": (
            "Create AI meeting notes from uploaded audio or video. Not retried: "
            "check query_meeting_notes first"
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "source_type": {
                    "type": "string",
                    "enum": ["file_upload", "block"],
                    "description": "Use a completed file upload or an existing audio or video block.",
                },
                "file_upload_id": {
                    "type": "string",
                    "description": "Uploaded file id from list_file_uploads, for file_upload sources.",
                    "x-enum-from": "notion.list_file_uploads",
                    "x-enum-value-path": "$.file_uploads[*].id",
                    "x-enum-label-path": "$.file_uploads[*].filename",
                },
                "page_id": {
                    "type": "string",
                    "description": "Page id from search to hold the notes, for file_upload sources.",
                },
                "block_id": {
                    "type": "string",
                    "description": "Audio or video block id from get_block_children, for block sources.",
                },
                "title": {
                    "type": "string",
                    "maxLength": 2000,
                    "description": "Meeting title. Notion may replace it when the summary is ready.",
                },
                "language": {
                    "type": "string",
                    "enum": [
                        "auto",
                        "en",
                        "zh-CN",
                        "zh-TW",
                        "es",
                        "fr",
                        "de",
                        "ja",
                        "ko",
                        "pt",
                        "ru",
                        "th",
                        "vi",
                        "id",
                        "da",
                        "fi",
                        "no",
                        "nl",
                        "it",
                        "sv",
                        "ar",
                        "he",
                        "pl",
                    ],
                    "description": "Transcription language hint. Defaults to auto detection.",
                },
                "kickoff_summary": {
                    "type": "boolean",
                    "description": "Generate a summary after transcription. Defaults to true.",
                },
            },
            "required": ["source_type"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "notion.query_meeting_notes",
        "provider": "notion",
        "description": "Find AI meeting notes by title, attendees, or date",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "filter": {
                    "type": "object",
                    "description": "Filter on title, attendees, created_time or created_by, with and/or.",
                },
                "sort": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "Sort entries, each {property, direction}.",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 50,
                    "default": 50,
                    "description": "Meeting notes to return, 1 to 50. There is no pagination.",
                },
            },
        },
        "required_scopes": [],
    },
]


def _agent_id_prop():
    return {
        "type": "string",
        "description": "Custom Agent id from query_agents.",
        "x-enum-from": "notion.query_agents",
        "x-enum-value-path": "$.agents[*].id",
        "x-enum-label-path": "$.agents[*].name",
    }


def _session_id_prop():
    return {
        "type": "string",
        "description": "Agent session id from query_sessions or create_session.",
        "x-enum-from": "notion.query_sessions",
        "x-enum-value-path": "$.sessions[*].id",
        "x-enum-label-path": "$.sessions[*].title",
    }


def _sorts_prop(fields, default):
    return {
        "type": "array",
        "maxItems": 2,
        "items": {
            "type": "object",
            "properties": {
                "property": {"type": "string", "enum": fields},
                "direction": {"type": "string", "enum": ["ascending", "descending"]},
            },
            "required": ["property", "direction"],
        },
        "description": f"Up to 2 sorts, each {{property, direction}}. Defaults to {default}.",
    }


def _credit_limit_props():
    return {
        "credit_limit": {
            "type": "integer",
            "minimum": 0,
            "description": "New per-agent credit limit. Not used with clear_credit_limit.",
        },
        "clear_credit_limit": {
            "type": "boolean",
            "description": "Remove the agent's credit limit.",
        },
    }


def _session_message_props():
    return {
        "message": {
            "type": "string",
            "maxLength": 10000,
            "description": "Message to send to the agent.",
        },
        "prompt_context": {
            "type": "string",
            "maxLength": 10000,
            "description": "Extra hidden context for the agent on this turn.",
        },
        "attachment_file_upload_ids": {
            "type": "array",
            "maxItems": 100,
            "items": {"type": "string"},
            "description": "Uploaded file ids from list_file_uploads to attach to the message.",
        },
        "metadata": {
            "type": "object",
            "maxProperties": 20,
            "additionalProperties": {"type": "string", "maxLength": 2000},
            "description": "Up to 20 string key and value pairs to store on the session.",
        },
    }


CAPABILITIES += [
    {
        "capability_id": "notion.query_agents",
        "provider": "notion",
        "description": "Find Custom Agents shared with this integration",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "Substring to match in agent names and descriptions.",
                },
                "filter": {
                    "type": "object",
                    "description": "Filter on id, agent_type, status, created_by and more, with and/or.",
                },
                "sorts": _sorts_prop(
                    ["created_time", "last_run_at"], "created_time descending"
                ),
                "verbose": {
                    "type": "boolean",
                    "description": "Include each agent's inline instructions.",
                },
                "include_deleted": {
                    "type": "boolean",
                    "description": "Include soft-deleted agents.",
                },
                "page_size": _page_size_prop(),
                "start_cursor": _start_cursor_prop(),
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "notion.get_agent",
        "provider": "notion",
        "description": "Get a Custom Agent's metadata, model, triggers, and status",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "agent_id": _agent_id_prop(),
                "verbose": {
                    "type": "boolean",
                    "description": "Include the agent's inline instructions.",
                },
            },
            "required": ["agent_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "notion.get_agent_insights",
        "provider": "notion",
        "description": "Get a Custom Agent's credits used and runs completed",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "agent_id": _agent_id_prop(),
                "start_time": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "Window start as epoch seconds. Defaults to the billing period.",
                },
                "end_time": {
                    "type": "integer",
                    "minimum": 0,
                    "description": "Window end as epoch seconds. Required with start_time.",
                },
            },
            "required": ["agent_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "notion.update_agent_status",
        "provider": "notion",
        "description": "Enable or disable a Custom Agent",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "agent_id": _agent_id_prop(),
                "status": {
                    "type": "string",
                    "enum": ["active", "disabled"],
                    "description": "active to re-enable the agent, disabled to turn it off.",
                },
            },
            "required": ["agent_id", "status"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "notion.update_agent_credit_limit",
        "provider": "notion",
        "description": "Set or clear a Custom Agent's credit limit (needs full access)",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"agent_id": _agent_id_prop(), **_credit_limit_props()},
            "required": ["agent_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "notion.delete_agent",
        "provider": "notion",
        "description": "Soft-delete a Custom Agent",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"agent_id": _agent_id_prop()},
            "required": ["agent_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "notion.batch_manage_agents",
        "provider": "notion",
        "description": (
            "Apply up to 100 status, credit limit, or delete operations to agents "
            "as an async task"
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "operations": {
                    "type": "array",
                    "minItems": 1,
                    "maxItems": 100,
                    "items": {
                        "type": "object",
                        "properties": {
                            "action": {
                                "type": "string",
                                "enum": [
                                    "update_status",
                                    "update_credit_limit",
                                    "delete",
                                ],
                                "description": "Operation to apply to the agent.",
                            },
                            "agent_id": _agent_id_prop(),
                            "status": {
                                "type": "string",
                                "enum": ["active", "disabled"],
                                "description": "New status, for update_status.",
                            },
                            **_credit_limit_props(),
                        },
                        "required": ["action", "agent_id"],
                    },
                    "description": "Operations applied in order. Each succeeds or fails on its own.",
                },
            },
            "required": ["operations"],
        },
        "required_scopes": [],
    },
]

CAPABILITIES += [
    {
        "capability_id": "notion.create_session",
        "provider": "notion",
        "description": (
            "Start a chat session with a Custom Agent. Uses credits and is not "
            "retried; check query_sessions first"
        ),
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {"agent_id": _agent_id_prop(), **_session_message_props()},
            "required": ["agent_id", "message"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "notion.send_session_message",
        "provider": "notion",
        "description": "Send a follow-up message to an agent session this integration started",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "session_id": _session_id_prop(),
                **_session_message_props(),
            },
            "required": ["session_id", "message"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "notion.submit_session_actions",
        "provider": "notion",
        "description": "Approve or reject actions an agent session is waiting on",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "session_id": _session_id_prop(),
                "actions": {
                    "type": "array",
                    "minItems": 1,
                    "maxItems": 100,
                    "items": {
                        "type": "object",
                        "properties": {
                            "action_id": {
                                "type": "string",
                                "description": "Action id from the session's required_actions.",
                            },
                            "option_id": {
                                "type": "string",
                                "enum": ["approve", "reject"],
                                "description": "Whether to approve or reject the action.",
                            },
                        },
                        "required": ["action_id", "option_id"],
                    },
                    "description": "Answers to the session's required actions.",
                },
                "metadata": _session_message_props()["metadata"],
            },
            "required": ["session_id", "actions"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "notion.get_session",
        "provider": "notion",
        "description": "Get an agent session's status, usage, and required actions",
        "parameter_schema": {
            "type": "object",
            "properties": {"session_id": _session_id_prop()},
            "required": ["session_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "notion.query_sessions",
        "provider": "notion",
        "description": "Find agent sessions this integration can read",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "maxLength": 2000,
                    "description": "Substring to match in session titles.",
                },
                "filter": {
                    "type": "object",
                    "description": "Filter on id, agent_id, status, created_at or updated_at, with and/or.",
                },
                "sorts": _sorts_prop(
                    ["created_at", "updated_at"], "updated_at descending"
                ),
                "page_size": _page_size_prop(),
                "start_cursor": _start_cursor_prop(),
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "notion.query_session_events",
        "provider": "notion",
        "description": "Read an agent session's messages, tool calls, and status events",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "session_id": _session_id_prop(),
                "filter": {
                    "type": "object",
                    "description": "Filter on id, type, sequence or created_at, with and/or.",
                },
                "sorts": _sorts_prop(["sequence", "created_at"], "sequence ascending"),
                "page_size": _page_size_prop(),
                "start_cursor": _start_cursor_prop(),
            },
            "required": ["session_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "notion.cancel_session",
        "provider": "notion",
        "description": "Cancel the running turn of an agent session this integration started",
        "destructive": True,
        "parameter_schema": {
            "type": "object",
            "properties": {
                "session_id": _session_id_prop(),
                "event_id": {
                    "type": "string",
                    "description": "Event id from query_session_events naming the turn. Defaults to the current one.",
                },
            },
            "required": ["session_id"],
        },
        "required_scopes": [],
    },
]

CAPABILITIES += [
    {
        "capability_id": "notion.list_plugins",
        "provider": "notion",
        "description": "List skill plugins from skills databases shared with this integration",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "page_size": _page_size_prop(),
                "start_cursor": _start_cursor_prop(),
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "notion.get_plugin",
        "provider": "notion",
        "description": "Get a temporary download URL for a skill plugin archive",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "plugin_id": {
                    "type": "string",
                    "description": "Plugin id from list_plugins.",
                    "x-enum-from": "notion.list_plugins",
                    "x-enum-value-path": "$.plugins[*].id",
                    "x-enum-label-path": "$.plugins[*].name",
                },
            },
            "required": ["plugin_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "notion.get_skill",
        "provider": "notion",
        "description": "Get a temporary download URL for one skill's directory archive",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "skill_id": {
                    "type": "string",
                    "description": "Skill page id from search or query_data_source on a skills database.",
                },
            },
            "required": ["skill_id"],
        },
        "required_scopes": [],
    },
]


_NOTION_SCOPE["capabilities"] = [c["capability_id"] for c in CAPABILITIES]
