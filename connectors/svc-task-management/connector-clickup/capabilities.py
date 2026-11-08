"""ClickUp connector capability declarations."""

from adapter import ACL_OBJECT_TYPES, GUEST_PERMISSION_LEVELS


def _team_id_prop():
    return {
        "type": "string",
        "description": "ClickUp workspace (team) ID",
        "x-enum-from": "clickup.list_workspaces",
        "x-enum-value-path": "$.workspaces[*].id",
        "x-enum-label-path": "$.workspaces[*].name",
    }


def _space_id_prop():
    return {
        "type": "string",
        "description": "ClickUp space ID (per-workspace)",
        "x-enum-from": "clickup.list_spaces",
        "x-enum-from-args": {"team_id": "$param:team_id"},
        "x-enum-value-path": "$.spaces[*].id",
        "x-enum-label-path": "$.spaces[*].name",
        "x-enum-depends-on": ["team_id"],
    }


def _folder_id_prop():
    return {
        "type": "string",
        "description": "ClickUp folder ID (per-space)",
        "x-enum-from": "clickup.list_folders",
        "x-enum-from-args": {"space_id": "$param:space_id"},
        "x-enum-value-path": "$.folders[*].id",
        "x-enum-label-path": "$.folders[*].name",
        "x-enum-depends-on": ["space_id"],
    }


def _list_id_prop():
    return {
        "type": "string",
        "description": "ClickUp list ID (per-folder or folderless per-space)",
        "x-enum-from": "clickup.list_lists",
        "x-enum-from-args": {
            "folder_id": "$param:folder_id",
            "space_id": "$param:space_id",
        },
        "x-enum-value-path": "$.lists[*].id",
        "x-enum-label-path": "$.lists[*].name",
        "x-enum-depends-on": ["folder_id"],
    }


def _assignee_id_prop():
    return {
        "type": "integer",
        "description": "ClickUp user ID (integer)",
        "x-enum-from": "clickup.list_workspace_members",
        "x-enum-from-args": {"team_id": "$param:team_id"},
        "x-enum-value-path": "$.members[*].user.id",
        "x-enum-label-path": "$.members[*].user.username",
        "x-enum-depends-on": ["team_id"],
    }


def _described(prop: dict, description: str) -> dict:
    return {**prop, "description": description}


def _str(description: str) -> dict:
    return {"type": "string", "description": description}


def _int(description: str) -> dict:
    return {"type": "integer", "description": description}


def _bool(description: str) -> dict:
    return {"type": "boolean", "description": description}


def _str_list(description: str) -> dict:
    return {"type": "array", "items": {"type": "string"}, "description": description}


def _task_id_prop():
    return _str("Task ID, from list_tasks or get_task")


def _custom_task_ids_prop():
    return _bool("Treat task_id as a custom task ID; requires team_id")


def _template_id_prop(source: str, value_path: str = "$.templates[*].id"):
    return {
        "type": "string",
        "description": f"Template ID (t- prefix), from {source}",
        "x-enum-from": f"clickup.{source}",
        "x-enum-from-args": {"team_id": "$param:team_id"},
        "x-enum-value-path": value_path,
        "x-enum-label-path": "$.templates[*].name",
        "x-enum-depends-on": ["team_id"],
    }


def _goal_id_prop():
    return {
        "type": "string",
        "description": "Goal ID, from list_goals",
        "x-enum-from": "clickup.list_goals",
        "x-enum-from-args": {"team_id": "$param:team_id"},
        "x-enum-value-path": "$.goals[*].id",
        "x-enum-label-path": "$.goals[*].name",
        "x-enum-depends-on": ["team_id"],
    }


def _time_entry_id_prop():
    return {
        "type": "string",
        "description": "Time entry ID, from list_time_entries",
        "x-enum-from": "clickup.list_time_entries",
        "x-enum-from-args": {"team_id": "$param:team_id"},
        "x-enum-value-path": "$.time_entries[*].id",
        "x-enum-label-path": "$.time_entries[*].description",
        "x-enum-depends-on": ["team_id"],
    }


def _group_id_prop():
    return {
        "type": "string",
        "description": "User group ID, from list_user_groups",
        "x-enum-from": "clickup.list_user_groups",
        "x-enum-from-args": {"team_id": "$param:team_id"},
        "x-enum-value-path": "$.groups[*].id",
        "x-enum-label-path": "$.groups[*].name",
        "x-enum-depends-on": ["team_id"],
    }


def _custom_role_id_prop():
    return {
        "type": "integer",
        "description": "Custom role ID, from list_custom_roles",
        "x-enum-from": "clickup.list_custom_roles",
        "x-enum-from-args": {"team_id": "$param:team_id"},
        "x-enum-value-path": "$.custom_roles[*].id",
        "x-enum-label-path": "$.custom_roles[*].name",
        "x-enum-depends-on": ["team_id"],
    }


def _webhook_id_prop():
    return {
        "type": "string",
        "description": "Webhook ID, from list_webhooks",
        "x-enum-from": "clickup.list_webhooks",
        "x-enum-from-args": {"team_id": "$param:team_id"},
        "x-enum-value-path": "$.webhooks[*].id",
        "x-enum-label-path": "$.webhooks[*].endpoint",
        "x-enum-depends-on": ["team_id"],
    }


_VIEW_SCOPE_PROP = {
    "type": "string",
    "enum": ["team", "space", "folder", "list"],
    "description": "Where the view lives: workspace, space, folder or list",
}

_GUEST_PERMISSION_PROP = {
    "type": "string",
    "enum": list(GUEST_PERMISSION_LEVELS),
    "description": "Guest access: read, comment, edit, or create for full access",
}

_TEMPLATE_OPTIONS_PROP = {
    "type": "object",
    "description": "Template import options such as include_views or subtasks",
    "properties": {
        "return_immediately": _bool("Return the new ID before nested items finish"),
        "content": _str("Description for the new item"),
        "include_views": _bool("Import views from the template"),
        "subtasks": _bool("Import task subtasks"),
        "old_assignees": _bool("Import task assignees"),
        "old_due_date": _bool("Import task due dates"),
        "old_start_date": _bool("Import task start dates"),
        "old_statuses": _bool("Import task status settings"),
        "old_tags": _bool("Import task tags"),
        "old_checklists": _bool("Import task checklists"),
        "custom_fields": _bool("Import task custom fields"),
        "attachments": _bool("Import task attachments"),
        "comment": _bool("Import task comments"),
        "automation": _bool("Import automations"),
        "priority": _bool("Import task priority"),
        "time_estimate": _bool("Import task time estimates"),
    },
}

_TIME_ENTRY_TAGS_PROP = {
    "type": "array",
    "description": "Time entry tags; name is required, colors are optional hex values",
    "items": {
        "type": "object",
        "properties": {
            "name": _str("Tag name"),
            "tag_fg": _str("Text hex color"),
            "tag_bg": _str("Background hex color"),
        },
        "required": ["name"],
    },
}

_GUEST_ID_PROP = {
    "type": "integer",
    "description": "Guest user ID, from invite_guest or get_guest",
}

_GUEST_FLAG_PROPS = {
    "can_edit_tags": _bool("Allow the guest to edit tags"),
    "can_see_time_spent": _bool("Allow the guest to see time spent"),
    "can_see_time_estimated": _bool("Allow the guest to see time estimates"),
    "can_create_views": _bool("Allow the guest to create views"),
    "can_see_points_estimated": _bool("Allow the guest to see sprint points"),
}

_ARCHIVED_PROP = {
    "type": "boolean",
    "description": "When true, return archived items instead of active ones",
}


def _channel_id_prop():
    return {
        "type": "string",
        "description": "Chat channel ID, from list_chat_channels",
        "x-enum-from": "clickup.list_chat_channels",
        "x-enum-from-args": {"team_id": "$param:team_id"},
        "x-enum-value-path": "$.channels[*].id",
        "x-enum-label-path": "$.channels[*].name",
        "x-enum-depends-on": ["team_id"],
    }


def _doc_id_prop():
    return {
        "type": "string",
        "description": "Doc ID, from search_docs",
        "x-enum-from": "clickup.search_docs",
        "x-enum-from-args": {"team_id": "$param:team_id"},
        "x-enum-value-path": "$.docs[*].id",
        "x-enum-label-path": "$.docs[*].name",
        "x-enum-depends-on": ["team_id"],
    }


def _page_id_prop(description: str = "Doc page ID, from get_doc_page_listing"):
    return {
        "type": "string",
        "description": description,
        "x-enum-from": "clickup.get_doc_page_listing",
        "x-enum-from-args": {"team_id": "$param:team_id", "doc_id": "$param:doc_id"},
        "x-enum-value-path": "$.pages[*].id",
        "x-enum-label-path": "$.pages[*].name",
        "x-enum-depends-on": ["doc_id"],
    }


def _message_id_prop():
    return _str("Chat message ID, from list_chat_messages or send_chat_message")


def _content_format_prop(description: str):
    return {
        "type": "string",
        "enum": ["text/md", "text/plain"],
        "description": description,
    }


_CURSOR_PROPS = {
    "cursor": _str("next_cursor value from the previous page"),
    "limit": _int("Results per page, 1 to 100 (default 50)"),
}

_CHAT_VISIBILITY_PROP = {
    "type": "string",
    "enum": ["PUBLIC", "PRIVATE"],
    "description": "Who can find the channel; defaults to PUBLIC",
}

_CHAT_LOCATION_PROPS = {
    "location_type": {
        "type": "string",
        "enum": ["space", "folder", "list"],
        "description": "Kind of hierarchy item the channel is attached to",
    },
    "location_id": _str(
        "Space, folder or list ID, from list_spaces, list_folders or list_lists"
    ),
}

_CHAT_USER_IDS_PROP = _str_list("User IDs, from list_workspace_members")

_MESSAGE_PROPS = {
    "content": _str("Message text"),
    "content_format": _content_format_prop("Format of content; defaults to text/md"),
    "type": {
        "type": "string",
        "enum": ["message", "post"],
        "description": "message for a chat line, post for a titled post; defaults to message",
    },
    "post_title": _str("Post title; required when type is post"),
    "post_subtype_id": _str(
        "Post subtype ID, from list_post_subtypes; required for posts"
    ),
    "assignee": _str("User ID to assign the message to, from list_workspace_members"),
    "group_assignee": _str(
        "User group ID to assign the message to, from list_user_groups"
    ),
    "followers": _str_list("Up to 10 follower user IDs, from list_workspace_members"),
}

_ESTIMATES_PROP = {
    "type": "array",
    "description": "Up to 10 per-assignee estimates; assignee is a user ID or unassigned",
    "maxItems": 10,
    "items": {
        "type": "object",
        "properties": {
            "assignee": {
                "type": ["integer", "string"],
                "description": "Assignee user ID, or unassigned",
            },
            "time": _int("Estimate in milliseconds, zero or more"),
        },
        "required": ["assignee", "time"],
    },
}

_ATTACHMENT_ENTITY_PROP = {
    "type": "string",
    "enum": ["task", "custom_field"],
    "description": "Attach to a task or to a File custom field; defaults to task",
}

_CLICKUP_SCOPE = {
    "scope": "",
    "label": "Access ClickUp workspaces you select during install",
    "capabilities": [],
    "default": True,
}
_SCOPE_OPTIONS = [_CLICKUP_SCOPE]


CAPABILITIES = [
    # ---- Self / Workspaces -------------------------------------------------
    {
        "capability_id": "clickup.get_authorized_user",
        "provider": "clickup",
        "description": "Authenticated user (verify probe)",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "clickup.list_workspaces",
        "provider": "clickup",
        "description": "List ClickUp workspaces (teams) the authenticated user belongs to",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
    },
    {
        "capability_id": "clickup.list_workspace_members",
        "provider": "clickup",
        "description": "List members in a workspace",
        "parameter_schema": {
            "type": "object",
            "properties": {"team_id": _team_id_prop()},
            "required": ["team_id"],
        },
        "required_scopes": [],
    },
    # ---- Spaces ------------------------------------------------------------
    {
        "capability_id": "clickup.list_spaces",
        "provider": "clickup",
        "description": "List spaces in a workspace",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _team_id_prop(),
                "archived": _ARCHIVED_PROP,
            },
            "required": ["team_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "clickup.create_space",
        "provider": "clickup",
        "description": "Create a space",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _team_id_prop(),
                "name": {"type": "string"},
                "features": {"type": "object"},
            },
            "required": ["team_id", "name"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "clickup.update_space",
        "provider": "clickup",
        "description": "Update space fields",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "space_id": _space_id_prop(),
                "name": {"type": "string"},
                "color": {"type": "string"},
                "features": {"type": "object"},
            },
            "required": ["space_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "clickup.delete_space",
        "provider": "clickup",
        "description": "Delete a space",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "space_id": _space_id_prop(),
            },
            "required": ["space_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    # ---- Folders -----------------------------------------------------------
    {
        "capability_id": "clickup.list_folders",
        "provider": "clickup",
        "description": "List folders in a space",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _team_id_prop(),
                "space_id": _space_id_prop(),
                "archived": _ARCHIVED_PROP,
            },
            "required": ["space_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "clickup.create_folder",
        "provider": "clickup",
        "description": "Create a folder in a space",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "space_id": _space_id_prop(),
                "name": {"type": "string"},
            },
            "required": ["space_id", "name"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "clickup.update_folder",
        "provider": "clickup",
        "description": "Rename a folder",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "folder_id": _folder_id_prop(),
                "name": {"type": "string"},
            },
            "required": ["folder_id", "name"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "clickup.delete_folder",
        "provider": "clickup",
        "description": "Delete a folder",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "folder_id": _folder_id_prop(),
            },
            "required": ["folder_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    # ---- Lists -------------------------------------------------------------
    {
        "capability_id": "clickup.list_lists",
        "provider": "clickup",
        "description": "List task lists (folder_id for foldered or space_id for folderless)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _team_id_prop(),
                "space_id": _space_id_prop(),
                "folder_id": _folder_id_prop(),
                "archived": _ARCHIVED_PROP,
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "clickup.create_list",
        "provider": "clickup",
        "description": "Create a list in a folder",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "folder_id": _folder_id_prop(),
                "name": {"type": "string"},
                "content": {"type": "string"},
                "due_date": {"type": "integer"},
                "priority": {"type": "integer", "enum": [1, 2, 3, 4]},
                "status": {"type": "string"},
            },
            "required": ["folder_id", "name"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "clickup.create_folderless_list",
        "provider": "clickup",
        "description": "Create a folderless list in a space",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "space_id": _space_id_prop(),
                "name": {"type": "string"},
                "content": {"type": "string"},
                "due_date": {"type": "integer"},
                "priority": {"type": "integer", "enum": [1, 2, 3, 4]},
                "status": {"type": "string"},
            },
            "required": ["space_id", "name"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "clickup.update_list",
        "provider": "clickup",
        "description": "Update a list",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "list_id": _list_id_prop(),
                "name": {"type": "string"},
                "content": {"type": "string"},
                "due_date": {"type": "integer"},
                "priority": {"type": "integer", "enum": [1, 2, 3, 4]},
                "status": {"type": "string"},
                "unset_status": {"type": "boolean"},
            },
            "required": ["list_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "clickup.delete_list",
        "provider": "clickup",
        "description": "Delete a list",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "list_id": _list_id_prop(),
            },
            "required": ["list_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    # ---- Tasks -------------------------------------------------------------
    {
        "capability_id": "clickup.list_tasks",
        "provider": "clickup",
        "description": "List tasks in a list",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _team_id_prop(),
                "space_id": _space_id_prop(),
                "folder_id": _folder_id_prop(),
                "list_id": _list_id_prop(),
                "page": {"type": "integer", "minimum": 0, "default": 0},
                "archived": _ARCHIVED_PROP,
                "include_closed": {"type": "boolean"},
                "order_by": {
                    "type": "string",
                    "enum": ["id", "created", "updated", "due_date"],
                },
                "reverse": {"type": "boolean"},
                "statuses": {"type": "array", "items": {"type": "string"}},
                "assignees": {"type": "array", "items": _assignee_id_prop()},
                "tags": {"type": "array", "items": {"type": "string"}},
                "due_date_gt": {"type": "integer"},
                "due_date_lt": {"type": "integer"},
            },
            "required": ["list_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "clickup.list_filtered_team_tasks",
        "provider": "clickup",
        "description": "Cross-list workspace search",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _team_id_prop(),
                "page": {"type": "integer", "minimum": 0, "default": 0},
                "statuses": {"type": "array", "items": {"type": "string"}},
                "assignees": {"type": "array", "items": _assignee_id_prop()},
                "tags": {"type": "array", "items": {"type": "string"}},
                "due_date_gt": {"type": "integer"},
                "list_ids": {"type": "array", "items": _list_id_prop()},
                "project_ids": {"type": "array", "items": {"type": "string"}},
                "custom_fields": {"type": "string"},
            },
            "required": ["team_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "clickup.get_task",
        "provider": "clickup",
        "description": "Get task detail",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "task_id": {"type": "string"},
                "team_id": _team_id_prop(),
                "custom_task_ids": {"type": "boolean"},
                "include_subtasks": {"type": "boolean"},
            },
            "required": ["task_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "clickup.create_task",
        "provider": "clickup",
        "description": "Create a task in a list",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _team_id_prop(),
                "space_id": _space_id_prop(),
                "folder_id": _folder_id_prop(),
                "list_id": _list_id_prop(),
                "name": {"type": "string"},
                "description": {"type": "string"},
                "markdown_description": {"type": "string"},
                "status": {"type": "string"},
                "priority": {"type": "integer", "enum": [1, 2, 3, 4]},
                "due_date": {"type": "integer"},
                "due_date_time": {"type": "boolean"},
                "start_date": {"type": "integer"},
                "start_date_time": {"type": "boolean"},
                "time_estimate": {"type": "integer"},
                "assignees": {"type": "array", "items": _assignee_id_prop()},
                "tags": {"type": "array", "items": {"type": "string"}},
                "notify_all": {"type": "boolean"},
                "parent": {"type": "string"},
                "links_to": {"type": "string"},
                "custom_fields": {"type": "array", "items": {"type": "object"}},
            },
            "required": ["list_id", "name"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "clickup.update_task",
        "provider": "clickup",
        "description": "Update task fields (incl. add/remove assignees, archive, parent)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "task_id": {"type": "string"},
                "team_id": _team_id_prop(),
                "custom_task_ids": {"type": "boolean"},
                "name": {"type": "string"},
                "description": {"type": "string"},
                "markdown_description": {"type": "string"},
                "status": {"type": "string"},
                "priority": {"type": "integer", "enum": [1, 2, 3, 4]},
                "due_date": {"type": "integer"},
                "due_date_time": {"type": "boolean"},
                "start_date": {"type": "integer"},
                "start_date_time": {"type": "boolean"},
                "time_estimate": {"type": "integer"},
                "archived": {"type": "boolean"},
                "parent": {"type": "string"},
                "add_assignees": {"type": "array", "items": _assignee_id_prop()},
                "remove_assignees": {"type": "array", "items": _assignee_id_prop()},
            },
            "required": ["task_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "clickup.delete_task",
        "provider": "clickup",
        "description": "Delete a task",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "task_id": {"type": "string"},
                "team_id": _team_id_prop(),
                "custom_task_ids": {"type": "boolean"},
            },
            "required": ["task_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    # ---- Assignees / Watchers / Dependencies / Links / Tags ---------------
    {
        "capability_id": "clickup.add_assignee",
        "provider": "clickup",
        "description": "Add an assignee to a task",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "task_id": {"type": "string"},
                "assignee_id": _assignee_id_prop(),
            },
            "required": ["task_id", "assignee_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "clickup.remove_assignee",
        "provider": "clickup",
        "description": "Remove an assignee from a task",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "task_id": {"type": "string"},
                "assignee_id": _assignee_id_prop(),
            },
            "required": ["task_id", "assignee_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "clickup.add_watcher",
        "provider": "clickup",
        "description": "Add a watcher to a task",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "task_id": {"type": "string"},
                "watcher_id": _assignee_id_prop(),
            },
            "required": ["task_id", "watcher_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "clickup.remove_watcher",
        "provider": "clickup",
        "description": "Remove a watcher from a task",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "task_id": {"type": "string"},
                "watcher_id": _assignee_id_prop(),
            },
            "required": ["task_id", "watcher_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "clickup.add_dependency",
        "provider": "clickup",
        "description": "Add a dependency between tasks",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "task_id": {"type": "string"},
                "depends_on": {"type": "string"},
                "dependency_of": {"type": "string"},
            },
            "required": ["task_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "clickup.delete_dependency",
        "provider": "clickup",
        "description": "Delete a dependency",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "task_id": {"type": "string"},
                "depends_on": {"type": "string"},
                "dependency_of": {"type": "string"},
            },
            "required": ["task_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "clickup.add_task_link",
        "provider": "clickup",
        "description": "Link two tasks",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "task_id": {"type": "string"},
                "links_to": {"type": "string"},
            },
            "required": ["task_id", "links_to"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "clickup.delete_task_link",
        "provider": "clickup",
        "description": "Unlink two tasks",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "task_id": {"type": "string"},
                "links_to": {"type": "string"},
            },
            "required": ["task_id", "links_to"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "clickup.add_tag_to_task",
        "provider": "clickup",
        "description": "Add a tag to a task",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "task_id": {"type": "string"},
                "tag_name": {"type": "string"},
            },
            "required": ["task_id", "tag_name"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "clickup.remove_tag_from_task",
        "provider": "clickup",
        "description": "Remove a tag from a task",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "task_id": {"type": "string"},
                "tag_name": {"type": "string"},
            },
            "required": ["task_id", "tag_name"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    # ---- Comments ----------------------------------------------------------
    {
        "capability_id": "clickup.list_comments",
        "provider": "clickup",
        "description": "List comments on a task",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "task_id": {"type": "string"},
                "start": {"type": "integer"},
                "start_id": {"type": "string"},
            },
            "required": ["task_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "clickup.add_comment",
        "provider": "clickup",
        "description": "Add a comment with optional assignee and notify_all",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "task_id": {"type": "string"},
                "team_id": _team_id_prop(),
                "custom_task_ids": {"type": "boolean"},
                "comment_text": {"type": "string"},
                "assignee": _assignee_id_prop(),
                "notify_all": {"type": "boolean"},
            },
            "required": ["task_id", "comment_text"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "clickup.update_comment",
        "provider": "clickup",
        "description": "Update a comment",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "comment_id": {"type": "string"},
                "comment_text": {"type": "string"},
                "assignee": _assignee_id_prop(),
                "resolved": {"type": "boolean"},
            },
            "required": ["comment_id", "comment_text"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "clickup.delete_comment",
        "provider": "clickup",
        "description": "Delete a comment",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "comment_id": {"type": "string"},
            },
            "required": ["comment_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "clickup.list_list_comments",
        "provider": "clickup",
        "description": "List comments on a list",
        "parameter_schema": {
            "type": "object",
            "properties": {"list_id": _list_id_prop()},
            "required": ["list_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "clickup.add_list_comment",
        "provider": "clickup",
        "description": "Add a comment on a list",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "list_id": _list_id_prop(),
                "comment_text": {"type": "string"},
                "assignee": _assignee_id_prop(),
                "notify_all": {"type": "boolean"},
            },
            "required": ["list_id", "comment_text"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    # ---- Checklists --------------------------------------------------------
    {
        "capability_id": "clickup.list_checklists",
        "provider": "clickup",
        "description": "List checklists on a task (returned via get_task)",
        "parameter_schema": {
            "type": "object",
            "properties": {"task_id": {"type": "string"}},
            "required": ["task_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "clickup.create_checklist",
        "provider": "clickup",
        "description": "Add a checklist to a task",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "task_id": {"type": "string"},
                "name": {"type": "string"},
            },
            "required": ["task_id", "name"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "clickup.update_checklist",
        "provider": "clickup",
        "description": "Update a checklist",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "checklist_id": {"type": "string"},
                "name": {"type": "string"},
                "position": {"type": "integer"},
            },
            "required": ["checklist_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "clickup.delete_checklist",
        "provider": "clickup",
        "description": "Delete a checklist",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "checklist_id": {"type": "string"},
            },
            "required": ["checklist_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "clickup.create_checklist_item",
        "provider": "clickup",
        "description": "Add an item to a checklist",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "checklist_id": {"type": "string"},
                "name": {"type": "string"},
                "assignee": _assignee_id_prop(),
            },
            "required": ["checklist_id", "name"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "clickup.update_checklist_item",
        "provider": "clickup",
        "description": "Update or check an item",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "checklist_id": {"type": "string"},
                "checklist_item_id": {"type": "string"},
                "name": {"type": "string"},
                "resolved": {"type": "boolean"},
                "assignee": _assignee_id_prop(),
            },
            "required": ["checklist_id", "checklist_item_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "clickup.delete_checklist_item",
        "provider": "clickup",
        "description": "Delete a checklist item",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "checklist_id": {"type": "string"},
                "checklist_item_id": {"type": "string"},
            },
            "required": ["checklist_id", "checklist_item_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    # ---- Custom fields -----------------------------------------------------
    {
        "capability_id": "clickup.list_accessible_custom_fields",
        "provider": "clickup",
        "description": "List custom fields available on a list",
        "parameter_schema": {
            "type": "object",
            "properties": {"list_id": _list_id_prop()},
            "required": ["list_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "clickup.set_custom_field_value",
        "provider": "clickup",
        "description": "Set a custom field value on a task",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "task_id": {"type": "string"},
                "field_id": {"type": "string"},
                "value": {},
            },
            "required": ["task_id", "field_id", "value"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "clickup.remove_custom_field_value",
        "provider": "clickup",
        "description": "Clear a custom field value",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "task_id": {"type": "string"},
                "field_id": {"type": "string"},
            },
            "required": ["task_id", "field_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    # ---- Attachments / Tags / Time / Goals / Views / Webhooks --------------
    {
        "capability_id": "clickup.create_attachment",
        "provider": "clickup",
        "description": "Upload a file attachment to a task",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "task_id": {"type": "string"},
                "attachment": {"type": "string"},
                "filename": {"type": "string"},
            },
            "required": ["task_id", "attachment"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "clickup.list_space_tags",
        "provider": "clickup",
        "description": "List tags configured on a space",
        "parameter_schema": {
            "type": "object",
            "properties": {"space_id": _space_id_prop()},
            "required": ["space_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "clickup.create_space_tag",
        "provider": "clickup",
        "description": "Create a space-level tag",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "space_id": _space_id_prop(),
                "tag_name": {"type": "string"},
                "tag_fg": {"type": "string"},
                "tag_bg": {"type": "string"},
            },
            "required": ["space_id", "tag_name"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "clickup.edit_space_tag",
        "provider": "clickup",
        "description": "Edit a space tag",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "space_id": _space_id_prop(),
                "tag_name": {"type": "string"},
                "new_tag_name": {"type": "string"},
                "tag_fg": {"type": "string"},
                "tag_bg": {"type": "string"},
            },
            "required": ["space_id", "tag_name"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "clickup.delete_space_tag",
        "provider": "clickup",
        "description": "Delete a space tag",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "space_id": _space_id_prop(),
                "tag_name": {"type": "string"},
            },
            "required": ["space_id", "tag_name"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "clickup.list_time_entries",
        "provider": "clickup",
        "description": "List time entries in a workspace",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _team_id_prop(),
                "start_date": {"type": "integer"},
                "end_date": {"type": "integer"},
                "assignee": _assignee_id_prop(),
                "include_task_tags": {"type": "boolean"},
            },
            "required": ["team_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "clickup.create_time_entry",
        "provider": "clickup",
        "description": "Log time against a task",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _team_id_prop(),
                "start": {"type": "integer"},
                "duration": {"type": "integer"},
                "task_id": {"type": "string"},
                "description": {"type": "string"},
                "tags": {"type": "array", "items": {"type": "string"}},
                "billable": {"type": "boolean"},
            },
            "required": ["team_id", "start", "duration"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "clickup.list_goals",
        "provider": "clickup",
        "description": "List goals in a workspace",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _team_id_prop(),
                "include_completed": {"type": "boolean"},
            },
            "required": ["team_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "clickup.create_goal",
        "provider": "clickup",
        "description": "Create a goal",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _team_id_prop(),
                "name": {"type": "string"},
                "due_date": {"type": "integer"},
                "description": {"type": "string"},
                "multiple_owners": {"type": "boolean"},
                "owners": {"type": "array", "items": _assignee_id_prop()},
                "color": {"type": "string"},
            },
            "required": ["team_id", "name"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "clickup.list_views",
        "provider": "clickup",
        "description": "List views (workspace/space/folder/list)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "scope": {
                    "type": "string",
                    "enum": ["team", "space", "folder", "list"],
                },
                "parent_id": {"type": "string"},
            },
            "required": ["scope", "parent_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "clickup.list_webhooks",
        "provider": "clickup",
        "description": "List webhooks in a workspace",
        "parameter_schema": {
            "type": "object",
            "properties": {"team_id": _team_id_prop()},
            "required": ["team_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "clickup.create_webhook",
        "provider": "clickup",
        "description": "Subscribe a webhook to workspace events",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _team_id_prop(),
                "endpoint": {"type": "string"},
                "events": {"type": "array", "items": {"type": "string"}},
                "space_id": _space_id_prop(),
                "folder_id": _folder_id_prop(),
                "list_id": _list_id_prop(),
                "task_id": {"type": "string"},
            },
            "required": ["team_id", "endpoint"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "clickup.delete_webhook",
        "provider": "clickup",
        "description": "Unsubscribe a webhook",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "webhook_id": {"type": "string"},
            },
            "required": ["webhook_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    # ---- Hierarchy detail / moves -------------------------------------------
    {
        "capability_id": "clickup.get_space",
        "provider": "clickup",
        "description": "Get a space with its statuses and enabled features",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _team_id_prop(),
                "space_id": _space_id_prop(),
            },
            "required": ["space_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "clickup.get_folder",
        "provider": "clickup",
        "description": "Get a folder with its lists",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _team_id_prop(),
                "space_id": _space_id_prop(),
                "folder_id": _folder_id_prop(),
            },
            "required": ["folder_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "clickup.move_folder",
        "provider": "clickup",
        "description": "Move a folder to another space or nest it under another folder",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _team_id_prop(),
                "folder_id": _folder_id_prop(),
                "space_id": _described(
                    _space_id_prop(), "Destination space ID, from list_spaces"
                ),
                "parent_folder_id": _str(
                    "Folder ID to nest under, from list_folders; wins over space_id"
                ),
                "position": _int("Position among siblings at the destination"),
                "custom_type_map": {
                    "type": "object",
                    "description": "Map of source task type ID to destination task type ID",
                    "additionalProperties": {"type": "integer"},
                },
            },
            "required": ["folder_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "clickup.get_list",
        "provider": "clickup",
        "description": "Get a list with its statuses",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _team_id_prop(),
                "folder_id": _folder_id_prop(),
                "space_id": _space_id_prop(),
                "list_id": _list_id_prop(),
            },
            "required": ["list_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "clickup.add_task_to_list",
        "provider": "clickup",
        "description": "Add an existing task to an additional list",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _team_id_prop(),
                "space_id": _space_id_prop(),
                "folder_id": _folder_id_prop(),
                "list_id": _list_id_prop(),
                "task_id": _task_id_prop(),
            },
            "required": ["list_id", "task_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "clickup.remove_task_from_list",
        "provider": "clickup",
        "description": "Remove a task from an additional list (not its home list)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _team_id_prop(),
                "space_id": _space_id_prop(),
                "folder_id": _folder_id_prop(),
                "list_id": _list_id_prop(),
                "task_id": _task_id_prop(),
            },
            "required": ["list_id", "task_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "clickup.get_shared_hierarchy",
        "provider": "clickup",
        "description": "List tasks, lists and folders shared with the user",
        "parameter_schema": {
            "type": "object",
            "properties": {"team_id": _team_id_prop()},
            "required": ["team_id"],
        },
        "required_scopes": [],
    },
    # ---- Members -----------------------------------------------------------
    {
        "capability_id": "clickup.list_task_members",
        "provider": "clickup",
        "description": "List users who have access to a task",
        "parameter_schema": {
            "type": "object",
            "properties": {"task_id": _task_id_prop()},
            "required": ["task_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "clickup.list_list_members",
        "provider": "clickup",
        "description": "List users who have access to a list",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _team_id_prop(),
                "space_id": _space_id_prop(),
                "folder_id": _folder_id_prop(),
                "list_id": _list_id_prop(),
            },
            "required": ["list_id"],
        },
        "required_scopes": [],
    },
    # ---- Templates ---------------------------------------------------------
    {
        "capability_id": "clickup.list_task_templates",
        "provider": "clickup",
        "description": "List task templates with their t- prefixed IDs for create_task_from_template",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _team_id_prop(),
                "page": {
                    "type": "integer",
                    "minimum": 0,
                    "default": 0,
                    "description": "Zero-based page number",
                },
            },
            "required": ["team_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "clickup.list_list_templates",
        "provider": "clickup",
        "description": "List list templates with their t- prefixed IDs for create_list_from_template",
        "parameter_schema": {
            "type": "object",
            "properties": {"team_id": _team_id_prop()},
            "required": ["team_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "clickup.list_folder_templates",
        "provider": "clickup",
        "description": "List folder templates with their t- prefixed IDs for create_folder_from_template",
        "parameter_schema": {
            "type": "object",
            "properties": {"team_id": _team_id_prop()},
            "required": ["team_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "clickup.create_task_from_template",
        "provider": "clickup",
        "description": "Create a task in a list from a task template",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "space_id": _space_id_prop(),
                "folder_id": _folder_id_prop(),
                "team_id": _team_id_prop(),
                "list_id": _list_id_prop(),
                "template_id": _template_id_prop("list_task_templates"),
                "name": _str("Name for the new task"),
            },
            "required": ["list_id", "template_id", "name"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "clickup.create_list_from_template",
        "provider": "clickup",
        "description": "Create a list from a template in a folder or directly in a space",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _team_id_prop(),
                "space_id": _described(
                    _space_id_prop(), "Space ID for a folderless list, from list_spaces"
                ),
                "folder_id": _described(
                    _folder_id_prop(),
                    "Folder ID to create the list in, from list_folders",
                ),
                "template_id": _template_id_prop("list_list_templates"),
                "name": _str("Name for the new list"),
                "options": _TEMPLATE_OPTIONS_PROP,
            },
            "required": ["template_id", "name"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "clickup.create_folder_from_template",
        "provider": "clickup",
        "description": "Create a folder in a space from a folder template",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _team_id_prop(),
                "space_id": _space_id_prop(),
                "template_id": _template_id_prop("list_folder_templates"),
                "name": _str("Name for the new folder"),
                "parent_folder_id": _str(
                    "Folder ID to nest the new folder under, from list_folders"
                ),
                "options": _TEMPLATE_OPTIONS_PROP,
            },
            "required": ["space_id", "template_id", "name"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    # ---- Task merge / time in status ---------------------------------------
    {
        "capability_id": "clickup.merge_tasks",
        "provider": "clickup",
        "description": "Merge source tasks into a target task; sources are removed",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "task_id": _str("Target task ID to merge into, from list_tasks"),
                "source_task_ids": {
                    "type": "array",
                    "minItems": 1,
                    "items": {"type": "string"},
                    "description": "Task IDs to merge into the target, from list_tasks",
                },
            },
            "required": ["task_id", "source_task_ids"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "clickup.get_task_time_in_status",
        "provider": "clickup",
        "description": "Get how long a task has spent in each status",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "task_id": _task_id_prop(),
                "team_id": _team_id_prop(),
                "custom_task_ids": _custom_task_ids_prop(),
            },
            "required": ["task_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "clickup.get_bulk_time_in_status",
        "provider": "clickup",
        "description": "Get time in status for up to 100 tasks",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "task_ids": {
                    "type": "array",
                    "minItems": 1,
                    "maxItems": 100,
                    "items": {"type": "string"},
                    "description": "Task IDs to report on, from list_tasks",
                },
                "team_id": _team_id_prop(),
                "custom_task_ids": _bool(
                    "Treat task_ids as custom task IDs; requires team_id"
                ),
            },
            "required": ["task_ids"],
        },
        "required_scopes": [],
    },
    # ---- Custom fields (wider scopes) / task types --------------------------
    {
        "capability_id": "clickup.list_folder_custom_fields",
        "provider": "clickup",
        "description": "List custom fields defined on a folder",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _team_id_prop(),
                "space_id": _space_id_prop(),
                "folder_id": _folder_id_prop(),
            },
            "required": ["folder_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "clickup.list_space_custom_fields",
        "provider": "clickup",
        "description": "List custom fields defined on a space",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _team_id_prop(),
                "space_id": _space_id_prop(),
            },
            "required": ["space_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "clickup.list_workspace_custom_fields",
        "provider": "clickup",
        "description": "List custom fields defined at the workspace level",
        "parameter_schema": {
            "type": "object",
            "properties": {"team_id": _team_id_prop()},
            "required": ["team_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "clickup.list_custom_task_types",
        "provider": "clickup",
        "description": "List custom task types available in a workspace",
        "parameter_schema": {
            "type": "object",
            "properties": {"team_id": _team_id_prop()},
            "required": ["team_id"],
        },
        "required_scopes": [],
    },
    # ---- Threaded and chat view comments -----------------------------------
    {
        "capability_id": "clickup.list_comment_replies",
        "provider": "clickup",
        "description": "List threaded replies to a comment",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "comment_id": _str("Parent comment ID, from list_comments"),
            },
            "required": ["comment_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "clickup.add_comment_reply",
        "provider": "clickup",
        "description": "Reply to a comment in its thread",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "comment_id": _str("Parent comment ID, from list_comments"),
                "comment_text": _str("Reply text"),
                "notify_all": _bool("Also notify the parent comment's author"),
                "team_id": _team_id_prop(),
                "assignee": _described(
                    _assignee_id_prop(), "User ID to assign the reply to"
                ),
                "group_assignee": _str(
                    "User group ID to assign the reply to, from list_user_groups"
                ),
            },
            "required": ["comment_id", "comment_text"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "clickup.list_view_comments",
        "provider": "clickup",
        "description": "List comments posted in a chat view",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "view_id": _str("Chat view ID, from list_views"),
                "start": _int("Return comments older than this epoch ms timestamp"),
                "start_id": _str("Return comments older than this comment ID"),
            },
            "required": ["view_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "clickup.add_view_comment",
        "provider": "clickup",
        "description": "Post a comment in a chat view",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "view_id": _str("Chat view ID, from list_views"),
                "comment_text": _str("Comment text"),
                "notify_all": _bool("Notify everyone in the view, including you"),
            },
            "required": ["view_id", "comment_text"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    # ---- Views -------------------------------------------------------------
    {
        "capability_id": "clickup.create_view",
        "provider": "clickup",
        "description": "Create a view on a workspace, space, folder or list",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "scope": _VIEW_SCOPE_PROP,
                "parent_id": _str(
                    "ID of the workspace, space, folder or list that owns the view"
                ),
                "name": _str("View name"),
                "type": {
                    "type": "string",
                    "enum": [
                        "list",
                        "board",
                        "calendar",
                        "table",
                        "timeline",
                        "workload",
                        "activity",
                        "map",
                        "conversation",
                        "gantt",
                    ],
                    "description": "View type",
                },
                "grouping": {
                    "type": "object",
                    "description": "Grouping settings: field, dir, collapsed, ignore",
                },
                "divide": {
                    "type": "object",
                    "description": "Divide settings: field, dir, collapsed",
                },
                "sorting": {
                    "type": "object",
                    "description": "Sorting settings with a fields array",
                },
                "filters": {
                    "type": "object",
                    "description": "Filter settings: op, fields, search, show_closed",
                },
                "columns": {
                    "type": "object",
                    "description": "Columns to show; custom fields use the cf_ prefix",
                },
                "team_sidebar": {
                    "type": "object",
                    "description": "Sidebar settings: assignees, unassigned_tasks",
                },
                "settings": {
                    "type": "object",
                    "description": "Display settings such as show_subtasks or show_images",
                },
            },
            "required": ["scope", "parent_id", "name", "type"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "clickup.get_view",
        "provider": "clickup",
        "description": "Get a view's configuration",
        "parameter_schema": {
            "type": "object",
            "properties": {"view_id": _str("View ID, from list_views")},
            "required": ["view_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "clickup.update_view",
        "provider": "clickup",
        "description": "Rename, reconfigure or move a view",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "view_id": _str("View ID, from list_views"),
                "name": _str("New view name"),
                "type": _str("View type, such as list, board or calendar"),
                "parent_id": _str(
                    "New parent ID; send with parent_type to move the view"
                ),
                "parent_type": {
                    "type": "integer",
                    "enum": [4, 5, 6, 7],
                    "description": "New parent kind: 4 space, 5 folder, 6 list, 7 workspace",
                },
                "grouping": {"type": "object", "description": "Grouping settings"},
                "divide": {"type": "object", "description": "Divide settings"},
                "sorting": {"type": "object", "description": "Sorting settings"},
                "filters": {"type": "object", "description": "Filter settings"},
                "columns": {"type": "object", "description": "Column settings"},
                "team_sidebar": {"type": "object", "description": "Sidebar settings"},
                "settings": {"type": "object", "description": "Display settings"},
            },
            "required": ["view_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "clickup.delete_view",
        "provider": "clickup",
        "description": "Delete a view; the tasks it shows are not affected",
        "parameter_schema": {
            "type": "object",
            "properties": {"view_id": _str("View ID, from list_views")},
            "required": ["view_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "clickup.list_view_tasks",
        "provider": "clickup",
        "description": "List tasks visible in a view, honoring its filters",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "view_id": _str("View ID, from list_views"),
                "page": {
                    "type": "integer",
                    "minimum": 0,
                    "default": 0,
                    "description": "Zero-based page number",
                },
            },
            "required": ["view_id"],
        },
        "required_scopes": [],
    },
    # ---- Goals / key results -----------------------------------------------
    {
        "capability_id": "clickup.get_goal",
        "provider": "clickup",
        "description": "Get a goal with its key results (targets)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _team_id_prop(),
                "goal_id": _goal_id_prop(),
            },
            "required": ["goal_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "clickup.update_goal",
        "provider": "clickup",
        "description": "Update a goal's name, dates, description, color or owners",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _team_id_prop(),
                "goal_id": _goal_id_prop(),
                "name": _str("New goal name"),
                "due_date": _int("Due date as epoch milliseconds"),
                "description": _str("Goal description"),
                "color": _str("Hex color, such as #32a852"),
                "add_owners": {
                    "type": "array",
                    "items": _assignee_id_prop(),
                    "description": "User IDs to add as owners, from list_workspace_members",
                },
                "remove_owners": {
                    "type": "array",
                    "items": _assignee_id_prop(),
                    "description": "Owner user IDs to remove, from get_goal",
                },
            },
            "required": ["goal_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "clickup.delete_goal",
        "provider": "clickup",
        "description": "Delete a goal and its key results",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _team_id_prop(),
                "goal_id": _goal_id_prop(),
            },
            "required": ["goal_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "clickup.create_key_result",
        "provider": "clickup",
        "description": "Add a key result (target) to a goal",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _team_id_prop(),
                "goal_id": _goal_id_prop(),
                "name": _str("Key result name"),
                "type": {
                    "type": "string",
                    "enum": [
                        "number",
                        "currency",
                        "boolean",
                        "percentage",
                        "automatic",
                    ],
                    "description": "How progress is measured; automatic tracks linked tasks",
                },
                "owners": {
                    "type": "array",
                    "items": _assignee_id_prop(),
                    "description": "Owner user IDs, from list_workspace_members",
                },
                "steps_start": _int("Starting value; defaults to 0"),
                "steps_end": _int("Target value; defaults to 100, or 1 for boolean"),
                "unit": _str("Unit label, such as km or USD"),
                "task_ids": _str_list("Task IDs to link for automatic progress"),
                "list_ids": _str_list("List IDs to link for automatic progress"),
            },
            "required": ["goal_id", "name", "type"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "clickup.update_key_result",
        "provider": "clickup",
        "description": "Record progress on or edit a key result",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "key_result_id": _str("Key result ID, from get_goal key_results"),
                "steps_current": _int("Current progress value"),
                "note": _str("Note to attach to this progress update"),
                "name": _str("New key result name"),
                "unit": _str("Unit label"),
                "steps_start": _int("Starting value"),
                "steps_end": _int("Target value"),
                "team_id": _team_id_prop(),
                "owners": {
                    "type": "array",
                    "items": _assignee_id_prop(),
                    "description": "Replacement owner user IDs",
                },
            },
            "required": ["key_result_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "clickup.delete_key_result",
        "provider": "clickup",
        "description": "Delete a key result from its goal",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "key_result_id": _str("Key result ID, from get_goal key_results"),
            },
            "required": ["key_result_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    # ---- Time tracking (entries, timers, tags) ------------------------------
    {
        "capability_id": "clickup.get_time_entry",
        "provider": "clickup",
        "description": "Get a single time entry",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _team_id_prop(),
                "timer_id": _time_entry_id_prop(),
                "include_task_tags": _bool("Include the linked task's tags"),
                "include_location_names": _bool(
                    "Include list, folder and space names for the task"
                ),
            },
            "required": ["team_id", "timer_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "clickup.update_time_entry",
        "provider": "clickup",
        "description": "Edit a time entry's times, description, task, tags or billable flag",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _team_id_prop(),
                "timer_id": _time_entry_id_prop(),
                "description": _str("Time entry description"),
                "start": _int("Start as epoch milliseconds; send with end"),
                "end": _int("End as epoch milliseconds; send with start"),
                "duration": _int("Duration in milliseconds"),
                "billable": _bool("Whether the entry is billable"),
                "task_id": _str("Task ID to attach the entry to, from list_tasks"),
                "custom_task_ids": _custom_task_ids_prop(),
                "tags": _TIME_ENTRY_TAGS_PROP,
                "tag_action": {
                    "type": "string",
                    "enum": ["replace", "add", "remove"],
                    "description": "How tags apply to existing tags; defaults to replace",
                },
            },
            "required": ["team_id", "timer_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "clickup.delete_time_entry",
        "provider": "clickup",
        "description": "Delete a time entry, removing its tracked time from the task",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _team_id_prop(),
                "timer_id": _time_entry_id_prop(),
            },
            "required": ["team_id", "timer_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "clickup.get_time_entry_history",
        "provider": "clickup",
        "description": "List changes made to a time entry",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _team_id_prop(),
                "timer_id": _time_entry_id_prop(),
            },
            "required": ["team_id", "timer_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "clickup.get_running_time_entry",
        "provider": "clickup",
        "description": "Get the currently running timer for you or another user",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _team_id_prop(),
                "assignee": _described(
                    _assignee_id_prop(), "User ID whose timer to read; defaults to you"
                ),
            },
            "required": ["team_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "clickup.start_time_entry",
        "provider": "clickup",
        "description": "Start a timer for the authenticated user",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _team_id_prop(),
                "task_id": _str("Task ID to track time against, from list_tasks"),
                "custom_task_ids": _custom_task_ids_prop(),
                "description": _str("Timer description"),
                "billable": _bool("Whether the time is billable"),
                "tags": _TIME_ENTRY_TAGS_PROP,
            },
            "required": ["team_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "clickup.stop_time_entry",
        "provider": "clickup",
        "description": "Stop the authenticated user's running timer",
        "parameter_schema": {
            "type": "object",
            "properties": {"team_id": _team_id_prop()},
            "required": ["team_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "clickup.list_time_entry_tags",
        "provider": "clickup",
        "description": "List all tags used on time entries in a workspace",
        "parameter_schema": {
            "type": "object",
            "properties": {"team_id": _team_id_prop()},
            "required": ["team_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "clickup.add_time_entry_tags",
        "provider": "clickup",
        "description": "Add tags to one or more time entries",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _team_id_prop(),
                "time_entry_ids": _str_list("Time entry IDs, from list_time_entries"),
                "tags": _TIME_ENTRY_TAGS_PROP,
            },
            "required": ["team_id", "time_entry_ids", "tags"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "clickup.remove_time_entry_tags",
        "provider": "clickup",
        "description": "Remove tags from one or more time entries",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _team_id_prop(),
                "time_entry_ids": _str_list("Time entry IDs, from list_time_entries"),
                "tags": _TIME_ENTRY_TAGS_PROP,
            },
            "required": ["team_id", "time_entry_ids", "tags"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "clickup.rename_time_entry_tag",
        "provider": "clickup",
        "description": "Rename or recolor a time entry tag across the workspace",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _team_id_prop(),
                "name": _str("Current tag name, from list_time_entry_tags"),
                "new_name": _str("New tag name"),
                "tag_bg": _str("Background hex color, such as #000000"),
                "tag_fg": _str("Text hex color, such as #FFFFFF"),
            },
            "required": ["team_id", "name", "new_name", "tag_bg", "tag_fg"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    # ---- Workspace plan / seats / roles -------------------------------------
    {
        "capability_id": "clickup.get_workspace_seats",
        "provider": "clickup",
        "description": "Get used and available member and guest seats",
        "parameter_schema": {
            "type": "object",
            "properties": {"team_id": _team_id_prop()},
            "required": ["team_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "clickup.get_workspace_plan",
        "provider": "clickup",
        "description": "Get the workspace's current billing plan",
        "parameter_schema": {
            "type": "object",
            "properties": {"team_id": _team_id_prop()},
            "required": ["team_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "clickup.list_custom_roles",
        "provider": "clickup",
        "description": "List custom roles with their IDs, optionally with the members holding each",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _team_id_prop(),
                "include_members": _bool("Include the users who hold each role"),
            },
            "required": ["team_id"],
        },
        "required_scopes": [],
    },
    # ---- Workspace users (Enterprise plan) ---------------------------------
    {
        "capability_id": "clickup.invite_workspace_user",
        "provider": "clickup",
        "description": "Invite a user to the workspace by email (Enterprise plan)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _team_id_prop(),
                "email": _str("Email address to send the invite to"),
                "admin": _bool("Make the user a workspace admin"),
                "custom_role_id": _custom_role_id_prop(),
            },
            "required": ["team_id", "email"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "clickup.get_workspace_user",
        "provider": "clickup",
        "description": "Get a workspace member's role and profile (Enterprise plan)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _team_id_prop(),
                "user_id": _described(_assignee_id_prop(), "User ID to look up"),
                "include_shared": _bool("Include items shared with the user"),
            },
            "required": ["team_id", "user_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "clickup.update_workspace_user",
        "provider": "clickup",
        "description": (
            "Set a member's name, admin flag and custom role; ClickUp needs all three "
            "(Enterprise plan)"
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _team_id_prop(),
                "user_id": _described(_assignee_id_prop(), "User ID to update"),
                "username": _str("Display name; send the current one to keep it"),
                "admin": _bool("Whether the user is a workspace admin"),
                "custom_role_id": _custom_role_id_prop(),
            },
            "required": ["team_id", "user_id", "username", "admin", "custom_role_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "clickup.remove_workspace_user",
        "provider": "clickup",
        "description": "Remove a user from the workspace (Enterprise plan)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _team_id_prop(),
                "user_id": _described(_assignee_id_prop(), "User ID to remove"),
            },
            "required": ["team_id", "user_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    # ---- Guests (Enterprise plan) ------------------------------------------
    {
        "capability_id": "clickup.invite_guest",
        "provider": "clickup",
        "description": "Invite a guest to the workspace by email (Enterprise plan)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _team_id_prop(),
                "email": _str("Email address to send the invite to"),
                **_GUEST_FLAG_PROPS,
                "custom_role_id": _custom_role_id_prop(),
            },
            "required": ["team_id", "email"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "clickup.get_guest",
        "provider": "clickup",
        "description": "Get a guest's permissions and shared items (Enterprise plan)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _team_id_prop(),
                "guest_id": _GUEST_ID_PROP,
            },
            "required": ["team_id", "guest_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "clickup.update_guest",
        "provider": "clickup",
        "description": "Change a guest's permissions or custom role (Enterprise plan)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _team_id_prop(),
                "guest_id": _GUEST_ID_PROP,
                **_GUEST_FLAG_PROPS,
                "custom_role_id": _custom_role_id_prop(),
            },
            "required": ["team_id", "guest_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "clickup.remove_guest",
        "provider": "clickup",
        "description": "Remove a guest from the workspace (Enterprise plan)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _team_id_prop(),
                "guest_id": _GUEST_ID_PROP,
            },
            "required": ["team_id", "guest_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "clickup.add_guest_to_task",
        "provider": "clickup",
        "description": "Share a task with a guest (Enterprise plan)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "task_id": _task_id_prop(),
                "guest_id": _GUEST_ID_PROP,
                "permission_level": _GUEST_PERMISSION_PROP,
                "include_shared": _bool(
                    "Include the guest's shared items in the reply"
                ),
                "team_id": _team_id_prop(),
                "custom_task_ids": _custom_task_ids_prop(),
            },
            "required": ["task_id", "guest_id", "permission_level"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "clickup.remove_guest_from_task",
        "provider": "clickup",
        "description": "Revoke a guest's access to a task (Enterprise plan)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "task_id": _task_id_prop(),
                "guest_id": _GUEST_ID_PROP,
                "include_shared": _bool(
                    "Include the guest's shared items in the reply"
                ),
                "team_id": _team_id_prop(),
                "custom_task_ids": _custom_task_ids_prop(),
            },
            "required": ["task_id", "guest_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "clickup.add_guest_to_list",
        "provider": "clickup",
        "description": "Share a list with a guest (Enterprise plan)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _team_id_prop(),
                "space_id": _space_id_prop(),
                "folder_id": _folder_id_prop(),
                "list_id": _list_id_prop(),
                "guest_id": _GUEST_ID_PROP,
                "permission_level": _GUEST_PERMISSION_PROP,
                "include_shared": _bool(
                    "Include the guest's shared items in the reply"
                ),
            },
            "required": ["list_id", "guest_id", "permission_level"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "clickup.remove_guest_from_list",
        "provider": "clickup",
        "description": "Revoke a guest's access to a list (Enterprise plan)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _team_id_prop(),
                "space_id": _space_id_prop(),
                "folder_id": _folder_id_prop(),
                "list_id": _list_id_prop(),
                "guest_id": _GUEST_ID_PROP,
                "include_shared": _bool(
                    "Include the guest's shared items in the reply"
                ),
            },
            "required": ["list_id", "guest_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "clickup.add_guest_to_folder",
        "provider": "clickup",
        "description": "Share a folder with a guest (Enterprise plan)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _team_id_prop(),
                "space_id": _space_id_prop(),
                "folder_id": _folder_id_prop(),
                "guest_id": _GUEST_ID_PROP,
                "permission_level": _GUEST_PERMISSION_PROP,
                "include_shared": _bool(
                    "Include the guest's shared items in the reply"
                ),
            },
            "required": ["folder_id", "guest_id", "permission_level"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "clickup.remove_guest_from_folder",
        "provider": "clickup",
        "description": "Revoke a guest's access to a folder (Enterprise plan)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _team_id_prop(),
                "space_id": _space_id_prop(),
                "folder_id": _folder_id_prop(),
                "guest_id": _GUEST_ID_PROP,
                "include_shared": _bool(
                    "Include the guest's shared items in the reply"
                ),
            },
            "required": ["folder_id", "guest_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    # ---- User groups -------------------------------------------------------
    {
        "capability_id": "clickup.list_user_groups",
        "provider": "clickup",
        "description": "List user groups with their handles and members",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _team_id_prop(),
                "group_ids": _str_list(
                    "Only return these group IDs, from list_user_groups"
                ),
            },
            "required": ["team_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "clickup.create_user_group",
        "provider": "clickup",
        "description": "Create a user group with a name, optional @handle and member list",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _team_id_prop(),
                "name": _str("Group name"),
                "handle": _str("Mention handle used to @mention the group"),
                "members": {
                    "type": "array",
                    "items": _assignee_id_prop(),
                    "description": "Member user IDs, from list_workspace_members",
                },
            },
            "required": ["team_id", "name"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "clickup.update_user_group",
        "provider": "clickup",
        "description": "Rename a user group or change its members",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _team_id_prop(),
                "group_id": _group_id_prop(),
                "name": _str("New group name"),
                "handle": _str("New mention handle"),
                "add_members": {
                    "type": "array",
                    "items": _assignee_id_prop(),
                    "description": "User IDs to add, from list_workspace_members",
                },
                "remove_members": {
                    "type": "array",
                    "items": _assignee_id_prop(),
                    "description": "User IDs to remove, from list_user_groups",
                },
            },
            "required": ["group_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "clickup.delete_user_group",
        "provider": "clickup",
        "description": "Delete a user group; its members stay in the workspace",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _team_id_prop(),
                "group_id": _group_id_prop(),
            },
            "required": ["group_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    # ---- Webhooks (update) -------------------------------------------------
    {
        "capability_id": "clickup.update_webhook",
        "provider": "clickup",
        "description": "Change a webhook's endpoint, events or active status",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _team_id_prop(),
                "webhook_id": _webhook_id_prop(),
                "endpoint": _str("HTTPS URL that receives event deliveries"),
                "events": _str_list("Event names such as taskCreated, or * for all"),
                "status": {
                    "type": "string",
                    "enum": ["active", "inactive"],
                    "description": "Set to active to re-enable a suspended webhook",
                },
            },
            "required": ["webhook_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    # ---- v3: Tasks ---------------------------------------------------------
    {
        "capability_id": "clickup.move_task_home_list",
        "provider": "clickup",
        "description": "Move a task to a new home list",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "space_id": _space_id_prop(),
                "folder_id": _folder_id_prop(),
                "team_id": _team_id_prop(),
                "task_id": _str("Task ID or custom task ID, from list_tasks"),
                "list_id": _described(
                    _list_id_prop(), "Destination list ID, from list_lists"
                ),
                "move_custom_fields": _bool("Copy custom fields from the current list"),
                "custom_fields_to_move": _str_list(
                    "Only move these custom field IDs, from list_accessible_custom_fields"
                ),
                "status_mappings": {
                    "type": "array",
                    "description": "Map current status IDs to destination status IDs, from get_list",
                    "items": {
                        "type": "object",
                        "properties": {
                            "source_status_id": _str("Status ID on the current list"),
                            "destination_status_id": _str("Status ID on the new list"),
                        },
                        "required": ["source_status_id", "destination_status_id"],
                    },
                },
            },
            "required": ["team_id", "task_id", "list_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "clickup.update_time_estimates_by_user",
        "provider": "clickup",
        "description": "Set time estimates for some assignees on a task",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _team_id_prop(),
                "task_id": _str("Task ID or custom task ID, from list_tasks"),
                "estimates": _ESTIMATES_PROP,
            },
            "required": ["team_id", "task_id", "estimates"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "clickup.replace_time_estimates_by_user",
        "provider": "clickup",
        "description": "Replace all per-assignee time estimates on a task",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _team_id_prop(),
                "task_id": _str("Task ID or custom task ID, from list_tasks"),
                "estimates": _described(
                    _ESTIMATES_PROP, "New estimates; assignees left out lose theirs"
                ),
            },
            "required": ["team_id", "task_id", "estimates"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    # ---- v3: Privacy and access --------------------------------------------
    {
        "capability_id": "clickup.update_object_access",
        "provider": "clickup",
        "description": "Change privacy and sharing of a task, list, doc or other item",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _team_id_prop(),
                "object_type": {
                    "type": "string",
                    "enum": list(ACL_OBJECT_TYPES),
                    "description": "Kind of item to share",
                },
                "object_id": _str("ID of the item, from its list or get capability"),
                "private": _bool("Make the item private (true) or public (false)"),
                "entries": {
                    "type": "array",
                    "description": "Users or groups to grant, change or revoke access for",
                    "items": {
                        "type": "object",
                        "properties": {
                            "kind": {
                                "type": "string",
                                "enum": ["user", "group"],
                                "description": "Whether id is a user or a user group",
                            },
                            "id": _str("User ID or user group ID"),
                            "permission_level": {
                                "type": "integer",
                                "enum": [1, 3, 4, 5],
                                "description": "1 read, 3 comment, 4 edit, 5 create",
                            },
                        },
                        "required": ["kind", "id"],
                    },
                },
            },
            "required": ["team_id", "object_type", "object_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    # ---- v3: Attachments ---------------------------------------------------
    {
        "capability_id": "clickup.list_attachments",
        "provider": "clickup",
        "description": "List attachments on a task or File custom field",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _team_id_prop(),
                "entity_type": _ATTACHMENT_ENTITY_PROP,
                "entity_id": _str(
                    "Task ID or custom field ID, from list_tasks or list fields"
                ),
                **_CURSOR_PROPS,
            },
            "required": ["team_id", "entity_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "clickup.upload_attachment",
        "provider": "clickup",
        "description": "Upload a small file (up to 10 MB) to a task or File custom field",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _team_id_prop(),
                "entity_type": _ATTACHMENT_ENTITY_PROP,
                "entity_id": _str(
                    "Task ID or custom field ID, from list_tasks or list fields"
                ),
                "filename": _str("File name shown in ClickUp, such as report.pdf"),
                "content_base64": _str("File contents, base64 encoded"),
                "content_type": _str(
                    "MIME type such as image/png; defaults to octet-stream"
                ),
            },
            "required": ["team_id", "entity_id", "filename", "content_base64"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    # ---- v3: Audit logs ----------------------------------------------------
    {
        "capability_id": "clickup.query_audit_logs",
        "provider": "clickup",
        "description": "Query workspace audit logs (Enterprise plan, workspace owner)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _team_id_prop(),
                "applicability": {
                    "type": "string",
                    "enum": [
                        "agent-settings-activity",
                        "auth-and-security",
                        "custom-fields",
                        "hierarchy-activity",
                        "user-activity",
                        "other-activity",
                    ],
                    "description": "Log category; auth-and-security covers most needs",
                },
                "user_ids": _str_list("Only events by these user IDs"),
                "user_emails": _str_list("Only events by these user emails"),
                "event_type": _str("Event type such as USER_LOGIN or TASK_CREATED"),
                "event_status": {
                    "type": "string",
                    "enum": [
                        "success",
                        "failed",
                        "warn",
                        "skipped",
                        "started",
                        "completed",
                        "error",
                        "system_error",
                    ],
                    "description": "Only events with this outcome",
                },
                "start_time": _int("Earliest event time, Unix epoch milliseconds"),
                "end_time": _int("Latest event time, Unix epoch milliseconds"),
                "page_rows": _int("Rows to return per page"),
                "page_timestamp": _int(
                    "Timestamp of the last row on the previous page"
                ),
                "page_direction": {
                    "type": "string",
                    "enum": ["before", "after"],
                    "description": "Page before or after page_timestamp; usually before",
                },
            },
            "required": ["team_id"],
        },
        "required_scopes": [],
    },
    # ---- v3: Chat channels -------------------------------------------------
    {
        "capability_id": "clickup.list_chat_channels",
        "provider": "clickup",
        "description": "List chat channels and direct messages in a workspace",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _team_id_prop(),
                **_CURSOR_PROPS,
                "description_format": _content_format_prop(
                    "Format of channel descriptions; defaults to text/md"
                ),
                "is_follower": _bool("Only channels you follow"),
                "include_closed": _bool("Include direct messages you have closed"),
                "with_message_since": _int(
                    "Only channels with a message since this Unix epoch ms time"
                ),
                "channel_types": {
                    "type": "array",
                    "items": {"type": "string", "enum": ["CHANNEL", "DM", "GROUP_DM"]},
                    "description": "Only these channel kinds",
                },
            },
            "required": ["team_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "clickup.create_chat_channel",
        "provider": "clickup",
        "description": "Create a chat channel, or return the one with that name",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _team_id_prop(),
                "name": _str("Channel name"),
                "description": _str("Channel description"),
                "topic": _str("Channel topic"),
                "visibility": _CHAT_VISIBILITY_PROP,
                "user_ids": _described(
                    _CHAT_USER_IDS_PROP,
                    "Up to 100 member user IDs, from list_workspace_members",
                ),
            },
            "required": ["team_id", "name"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "clickup.create_location_chat_channel",
        "provider": "clickup",
        "description": "Create or return the chat channel on a space, folder or list",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _team_id_prop(),
                **_CHAT_LOCATION_PROPS,
                "description": _str("Channel description"),
                "topic": _str("Channel topic"),
                "visibility": _CHAT_VISIBILITY_PROP,
                "user_ids": _described(
                    _CHAT_USER_IDS_PROP,
                    "Up to 100 member user IDs, from list_workspace_members",
                ),
            },
            "required": ["team_id", "location_type", "location_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "clickup.create_direct_message",
        "provider": "clickup",
        "description": "Open a direct message with up to 15 users, or return the existing one",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _team_id_prop(),
                "user_ids": _described(
                    _CHAT_USER_IDS_PROP,
                    "Up to 15 user IDs, from list_workspace_members; empty for a self DM",
                ),
            },
            "required": ["team_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "clickup.get_chat_channel",
        "provider": "clickup",
        "description": "Get a chat channel's name, topic, visibility, parent location and counts",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _team_id_prop(),
                "channel_id": _channel_id_prop(),
                "description_format": _content_format_prop(
                    "Format of the description; defaults to text/md"
                ),
            },
            "required": ["team_id", "channel_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "clickup.update_chat_channel",
        "provider": "clickup",
        "description": "Rename, move or change a chat channel's details",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _team_id_prop(),
                "channel_id": _channel_id_prop(),
                "name": _str("New channel name"),
                "description": _str("New channel description"),
                "topic": _str("New channel topic"),
                "visibility": _CHAT_VISIBILITY_PROP,
                **_CHAT_LOCATION_PROPS,
                "content_format": _content_format_prop(
                    "Format of description and topic; defaults to text/md"
                ),
            },
            "required": ["team_id", "channel_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "clickup.delete_chat_channel",
        "provider": "clickup",
        "description": "Delete a chat channel, whether tied to a location or not",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _team_id_prop(),
                "channel_id": _channel_id_prop(),
            },
            "required": ["team_id", "channel_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "clickup.list_chat_channel_followers",
        "provider": "clickup",
        "description": "List followers of a chat channel",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _team_id_prop(),
                "channel_id": _channel_id_prop(),
                **_CURSOR_PROPS,
            },
            "required": ["team_id", "channel_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "clickup.list_chat_channel_members",
        "provider": "clickup",
        "description": "List members of a chat channel",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _team_id_prop(),
                "channel_id": _channel_id_prop(),
                **_CURSOR_PROPS,
            },
            "required": ["team_id", "channel_id"],
        },
        "required_scopes": [],
    },
    # ---- v3: Chat messages -------------------------------------------------
    {
        "capability_id": "clickup.list_chat_messages",
        "provider": "clickup",
        "description": "List top-level messages in a chat channel, newest first",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _team_id_prop(),
                "channel_id": _channel_id_prop(),
                **_CURSOR_PROPS,
                "content_format": _content_format_prop(
                    "Format of message content; defaults to text/md"
                ),
            },
            "required": ["team_id", "channel_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "clickup.send_chat_message",
        "provider": "clickup",
        "description": "Send a message or post to a chat channel",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _team_id_prop(),
                "channel_id": _channel_id_prop(),
                **_MESSAGE_PROPS,
            },
            "required": ["team_id", "channel_id", "content"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "clickup.update_chat_message",
        "provider": "clickup",
        "description": "Edit, reassign or resolve a chat message",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _team_id_prop(),
                "message_id": _message_id_prop(),
                "content": _str("New message text"),
                "content_format": _content_format_prop(
                    "Format of content; defaults to text/md"
                ),
                "assignee": _MESSAGE_PROPS["assignee"],
                "group_assignee": _MESSAGE_PROPS["group_assignee"],
                "resolved": _bool("Mark the message resolved or unresolved"),
                "post_title": _str("New post title"),
                "post_subtype_id": _str("New post subtype ID, from list_post_subtypes"),
            },
            "required": ["team_id", "message_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "clickup.delete_chat_message",
        "provider": "clickup",
        "description": "Permanently delete a chat message from its channel",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _team_id_prop(),
                "message_id": _message_id_prop(),
            },
            "required": ["team_id", "message_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "clickup.list_chat_message_reactions",
        "provider": "clickup",
        "description": "List reactions on a chat message",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _team_id_prop(),
                "message_id": _message_id_prop(),
                **_CURSOR_PROPS,
            },
            "required": ["team_id", "message_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "clickup.add_chat_message_reaction",
        "provider": "clickup",
        "description": "React to a chat message with an emoji",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _team_id_prop(),
                "message_id": _message_id_prop(),
                "reaction": _str("Lower case emoji name, such as thumbsup"),
            },
            "required": ["team_id", "message_id", "reaction"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "clickup.delete_chat_message_reaction",
        "provider": "clickup",
        "description": "Remove your emoji reaction from a chat message",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _team_id_prop(),
                "message_id": _message_id_prop(),
                "reaction": _str(
                    "Emoji name to remove, from list_chat_message_reactions"
                ),
            },
            "required": ["team_id", "message_id", "reaction"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "clickup.list_chat_message_replies",
        "provider": "clickup",
        "description": "List replies in a chat message thread",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _team_id_prop(),
                "message_id": _message_id_prop(),
                **_CURSOR_PROPS,
                "content_format": _content_format_prop(
                    "Format of reply content; defaults to text/md"
                ),
            },
            "required": ["team_id", "message_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "clickup.send_chat_reply",
        "provider": "clickup",
        "description": "Reply in a chat message thread",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _team_id_prop(),
                "message_id": _described(
                    _message_id_prop(),
                    "ID of the message to reply to, from list_chat_messages",
                ),
                **_MESSAGE_PROPS,
            },
            "required": ["team_id", "message_id", "content"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "clickup.list_chat_message_tagged_users",
        "provider": "clickup",
        "description": "List users @mentioned in a chat message",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _team_id_prop(),
                "message_id": _message_id_prop(),
                **_CURSOR_PROPS,
            },
            "required": ["team_id", "message_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "clickup.list_post_subtypes",
        "provider": "clickup",
        "description": "List post subtype IDs (Announcement, Discussion, Idea, Update)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _team_id_prop(),
                "comment_type": {
                    "type": "string",
                    "enum": ["post", "ai", "syncup", "ai_via_brain"],
                    "description": "Comment type whose subtypes to list; defaults to post",
                },
            },
            "required": ["team_id"],
        },
        "required_scopes": [],
    },
    # ---- v3: Docs ----------------------------------------------------------
    {
        "capability_id": "clickup.search_docs",
        "provider": "clickup",
        "description": "Find Docs you can access, filtered by parent, creator or archived state",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _team_id_prop(),
                "id": _str("Only the Doc with this ID"),
                "creator": _int(
                    "Only Docs created by this user ID, from list_workspace_members"
                ),
                "parent_id": _str("Only Docs under this space, folder, list or Doc ID"),
                "parent_type": {
                    "type": "string",
                    "enum": ["SPACE", "FOLDER", "LIST", "EVERYTHING", "WORKSPACE"],
                    "description": "Kind of item parent_id refers to",
                },
                "deleted": _bool("Return deleted Docs"),
                "archived": _bool("Return archived Docs"),
                "cursor": _CURSOR_PROPS["cursor"],
                "limit": _int("Results per page, 10 to 100 (default 50)"),
            },
            "required": ["team_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "clickup.create_doc",
        "provider": "clickup",
        "description": "Create a Doc in a space, folder, list or the workspace, with visibility",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _team_id_prop(),
                "name": _str("Doc name"),
                "parent_id": _str("Space, folder or list ID to create the Doc in"),
                "parent_type": {
                    "type": "string",
                    "enum": ["space", "folder", "list", "everything", "workspace"],
                    "description": "Kind of item parent_id refers to; required with parent_id",
                },
                "visibility": {
                    "type": "string",
                    "enum": ["PUBLIC", "PRIVATE", "PERSONAL", "HIDDEN"],
                    "description": "Who can see the Doc",
                },
                "create_page": _bool(
                    "Create a first page in the Doc; defaults to true"
                ),
            },
            "required": ["team_id", "name"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "clickup.get_doc",
        "provider": "clickup",
        "description": "Get a Doc's details",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _team_id_prop(),
                "doc_id": _doc_id_prop(),
            },
            "required": ["team_id", "doc_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "clickup.get_doc_page_listing",
        "provider": "clickup",
        "description": "Get a Doc's page tree without page content",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _team_id_prop(),
                "doc_id": _doc_id_prop(),
                "max_page_depth": _int("Subpage depth to return; -1 for no limit"),
            },
            "required": ["team_id", "doc_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "clickup.list_doc_pages",
        "provider": "clickup",
        "description": "List a Doc's pages with their content",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _team_id_prop(),
                "doc_id": _doc_id_prop(),
                "max_page_depth": _int("Subpage depth to return; -1 for no limit"),
                "content_format": _content_format_prop(
                    "Format of page content; defaults to text/md"
                ),
            },
            "required": ["team_id", "doc_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "clickup.create_doc_page",
        "provider": "clickup",
        "description": "Add a page to a Doc",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _team_id_prop(),
                "doc_id": _doc_id_prop(),
                "name": _str("Page title"),
                "parent_page_id": _page_id_prop(
                    "Parent page ID for a subpage, from get_doc_page_listing"
                ),
                "sub_title": _str("Page subtitle"),
                "content": _str("Page content"),
                "content_format": _content_format_prop(
                    "Format of content; defaults to text/md"
                ),
            },
            "required": ["team_id", "doc_id", "name"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "clickup.get_doc_page",
        "provider": "clickup",
        "description": "Get one Doc page with its content",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _team_id_prop(),
                "doc_id": _doc_id_prop(),
                "page_id": _page_id_prop(),
                "content_format": _content_format_prop(
                    "Format of page content; defaults to text/md"
                ),
            },
            "required": ["team_id", "doc_id", "page_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "clickup.update_doc_page",
        "provider": "clickup",
        "description": "Rename a Doc page or replace, append or prepend its content",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "team_id": _team_id_prop(),
                "doc_id": _doc_id_prop(),
                "page_id": _page_id_prop(),
                "name": _str("New page title"),
                "sub_title": _str("New page subtitle"),
                "content": _str("Page content to write"),
                "content_edit_mode": {
                    "type": "string",
                    "enum": ["replace", "append", "prepend"],
                    "description": "How content is applied; defaults to replace",
                },
                "content_format": _content_format_prop(
                    "Format of content; defaults to text/md"
                ),
            },
            "required": ["team_id", "doc_id", "page_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
]

# Populate scope_options capabilities list with all capability_ids.
_CLICKUP_SCOPE["capabilities"] = [c["capability_id"] for c in CAPABILITIES]
