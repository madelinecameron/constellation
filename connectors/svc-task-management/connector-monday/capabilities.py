"""Monday.com connector capability declarations.

Monday is FlowAPIKey in providers.go — OAuth is gated to the paid
Enterprise tier, but personal API tokens work on every Monday plan.
``required_scopes`` and ``scope_options`` are left empty everywhere;
capability-level deny is the permissioning lever (notably the
write/create capabilities on items and updates).
"""


def _board_id_prop():
    return {
        "type": "string",
        "description": "Monday.com board ID",
        "x-enum-from": "monday.list_boards",
        "x-enum-value-path": "$.boards[*].id",
        "x-enum-label-path": "$.boards[*].name",
    }


def _group_id_prop():
    return {
        "type": "string",
        "description": "Monday.com group ID (per-board)",
        "x-enum-from": "monday.get_board",
        "x-enum-from-args": {"board_id": "$param:board_id"},
        "x-enum-value-path": "$.board.groups[*].id",
        "x-enum-label-path": "$.board.groups[*].title",
        "x-enum-depends-on": ["board_id"],
    }


def _user_id_prop():
    return {
        "type": "string",
        "description": "Monday user ID",
        "x-enum-from": "monday.list_users",
        "x-enum-value-path": "$.users[*].id",
        "x-enum-label-path": "$.users[*].name",
    }


def _workspace_id_prop():
    return {
        "type": "string",
        "description": "Monday workspace ID",
        "x-enum-from": "monday.list_workspaces",
        "x-enum-value-path": "$.workspaces[*].id",
        "x-enum-label-path": "$.workspaces[*].name",
    }


def _team_id_prop():
    return {
        "type": "string",
        "description": "Monday team ID, from list_teams",
        "x-enum-from": "monday.list_teams",
        "x-enum-value-path": "$.teams[*].id",
        "x-enum-label-path": "$.teams[*].name",
    }


def _folder_id_prop(description="Monday folder ID, from list_folders"):
    return {
        "type": "string",
        "description": description,
        "x-enum-from": "monday.list_folders",
        "x-enum-value-path": "$.folders[*].id",
        "x-enum-label-path": "$.folders[*].name",
    }


def _doc_id_prop():
    return {
        "type": "string",
        "description": "Monday doc ID (the id field), from list_docs",
        "x-enum-from": "monday.list_docs",
        "x-enum-value-path": "$.docs[*].id",
        "x-enum-label-path": "$.docs[*].name",
    }


def _column_id_prop():
    return {
        "type": "string",
        "description": "Column ID on the board, from list_columns",
        "x-enum-from": "monday.list_columns",
        "x-enum-from-args": {"board_id": "$param:board_id"},
        "x-enum-value-path": "$.columns[*].id",
        "x-enum-label-path": "$.columns[*].title",
        "x-enum-depends-on": ["board_id"],
    }


def _view_id_prop():
    return {
        "type": "string",
        "description": "Board view ID, from list_views",
        "x-enum-from": "monday.list_views",
        "x-enum-from-args": {"board_id": "$param:board_id"},
        "x-enum-value-path": "$.views[*].id",
        "x-enum-label-path": "$.views[*].name",
        "x-enum-depends-on": ["board_id"],
    }


def _ids_prop(item_prop, description, max_items=None):
    prop = {"type": "array", "items": item_prop, "description": description}
    if max_items:
        prop["maxItems"] = max_items
    return prop


def _item_id_prop(description="Item ID, from list_items or get_item"):
    return {"type": "string", "description": description}


def _update_id_prop():
    return {"type": "string", "description": "Update ID, from list_updates"}


def _str(description, **extra):
    return {"type": "string", "description": description, **extra}


def _limit_prop(maximum, default=25):
    return {
        "type": "integer",
        "minimum": 1,
        "maximum": maximum,
        "default": default,
        "description": "Maximum number of results to return",
    }


def _page_prop():
    return {
        "type": "integer",
        "minimum": 1,
        "description": "Page number, starting at 1",
    }


def _idempotency_prop():
    return _str(
        "Optional unique key so a retried call is not applied twice (30 min window)"
    )


def _position_props(target):
    return {
        "position_object_id": _str(
            f"Place the {target} next to this board, folder, or dashboard ID"
        ),
        "position_object_type": _str(
            "Type of the position_object_id object",
            enum=["Board", "Folder", "Overview"],
        ),
        "position_is_after": {
            "type": "boolean",
            "description": f"True places the {target} after the object, false before",
        },
    }


def _department_id_prop():
    return {
        "type": "string",
        "description": "Department ID, from list_departments",
        "x-enum-from": "monday.list_departments",
        "x-enum-value-path": "$.departments[*].id",
        "x-enum-label-path": "$.departments[*].name",
    }


_FAVORITE_TYPES = ["Board", "Folder", "Dashboard", "Workspace"]


def _favorite_object_props():
    return {
        "object_id": _str("Board, folder, or dashboard ID, from list_favorites"),
        "object_type": _str("Type of object_id", enum=_FAVORITE_TYPES),
    }


def _favorite_position_props():
    return {
        "before_object_id": _str("Place before this favorite object ID"),
        "before_object_type": _str("Type of before_object_id", enum=_FAVORITE_TYPES),
        "after_object_id": _str("Place after this favorite object ID"),
        "after_object_type": _str("Type of after_object_id", enum=_FAVORITE_TYPES),
    }


def _search_props():
    return {
        "query": _str("Text to search for"),
        "limit": {
            "type": "integer",
            "minimum": 1,
            "maximum": 20,
            "default": 10,
            "description": "Maximum number of results to return",
        },
        "strategy": _str(
            "Trade search quality against speed",
            enum=["SPEED", "BALANCED", "QUALITY"],
        ),
        "created_after": _str("Only results created after this ISO 8601 time"),
        "created_before": _str("Only results created before this ISO 8601 time"),
        "updated_after": _str("Only results updated after this ISO 8601 time"),
        "updated_before": _str("Only results updated before this ISO 8601 time"),
    }


def _rule_clause_prop(description):
    return {
        "type": "object",
        "description": f'{description}, e.g. {{"operator": "AND", "groups": [...]}}',
    }


def _form_token_prop():
    return _str("Form token, the string after /forms/ in the form's share URL")


_FORM_QUESTION_TYPES = [
    "Boolean",
    "ConnectedBoards",
    "Country",
    "Date",
    "DateRange",
    "Email",
    "File",
    "Link",
    "Location",
    "LongText",
    "MultiSelect",
    "Name",
    "Number",
    "People",
    "Phone",
    "Rating",
    "ShortText",
    "Signature",
    "SingleSelect",
    "Subitems",
    "Updates",
]


def _form_question_props():
    return {
        "title": _str("Question text shown to respondents"),
        "type": _str("Question type", enum=_FORM_QUESTION_TYPES),
        "description": _str("Optional help text shown under the question"),
        "required": {
            "type": "boolean",
            "description": "True if respondents must answer to submit",
        },
        "visible": {
            "type": "boolean",
            "description": "False hides the question from respondents",
        },
        "options": _ids_prop(
            {"type": "string"}, "Choice labels for select-type questions"
        ),
        "settings": {
            "type": "object",
            "description": 'Type-specific settings, e.g. {"includeTime": true} for dates',
        },
    }


def _managed_column_id_prop():
    return {
        "type": "string",
        "description": "Managed column ID, from list_managed_columns",
        "x-enum-from": "monday.list_managed_columns",
        "x-enum-value-path": "$.managed_columns[*].id",
        "x-enum-label-path": "$.managed_columns[*].title",
    }


_STATUS_COLORS = [
    "american_gray",
    "aquamarine",
    "berry",
    "blackish",
    "bright_blue",
    "bright_green",
    "brown",
    "bubble",
    "chili_blue",
    "coffee",
    "dark_blue",
    "dark_indigo",
    "dark_orange",
    "dark_purple",
    "dark_red",
    "done_green",
    "egg_yolk",
    "explosive",
    "grass_green",
    "indigo",
    "lavender",
    "lilac",
    "lipstick",
    "navy",
    "orchid",
    "peach",
    "pecan",
    "purple",
    "river",
    "royal",
    "saladish",
    "sky",
    "sofia_pink",
    "steel",
    "stuck_red",
    "sunset",
    "tan",
    "teal",
    "winter",
    "working_orange",
]


def _status_labels_prop(update=False):
    item = {
        "type": "object",
        "properties": {
            "label": _str("Label text"),
            "color": _str("Label color", enum=_STATUS_COLORS),
            "index": {"type": "integer", "description": "Label position, from 0"},
            "description": _str("Optional label description"),
            "is_done": {
                "type": "boolean",
                "description": "True marks the label as Done",
            },
        },
        "required": ["label", "color", "index"],
    }
    if update:
        item["properties"]["id"] = {
            "type": "integer",
            "description": "Existing label ID from settings_json; omit to add a label",
        }
        item["properties"]["is_deactivated"] = {
            "type": "boolean",
            "description": "True deactivates the label",
        }
    return _ids_prop(item, "Status labels")


def _dropdown_labels_prop(update=False):
    item = {
        "type": "object",
        "properties": {"label": _str("Label text")},
        "required": ["label"],
    }
    if update:
        item["properties"]["id"] = {
            "type": "integer",
            "description": "Existing label ID from settings_json; omit to add a label",
        }
        item["properties"]["is_deactivated"] = {
            "type": "boolean",
            "description": "True deactivates the label",
        }
    return _ids_prop(item, "Dropdown labels")


def _revision_prop():
    return {
        "type": "integer",
        "minimum": 0,
        "description": "Current revision, from list_managed_columns",
    }


def _object_id_prop():
    return {
        "type": "string",
        "description": "Object ID, from list_objects",
        "x-enum-from": "monday.list_objects",
        "x-enum-value-path": "$.objects[*].id",
        "x-enum-label-path": "$.objects[*].name",
    }


def _object_type_key_prop():
    return {
        "type": "string",
        "description": "Object type key, from list_object_types",
        "x-enum-from": "monday.list_object_types",
        "x-enum-value-path": "$.object_types[*].object_type_unique_key",
        "x-enum-label-path": "$.object_types[*].description",
    }


_PRIVACY_KINDS = ["PUBLIC", "PRIVATE"]


def _relations_prop():
    return _ids_prop(
        {
            "type": "object",
            "properties": {
                "kind": _str("Relation kind", enum=["ALIAS", "DEPENDENCY"]),
                "target_id": _str("Target board or dashboard ID"),
                "target_object_type": _str(
                    "Target type; defaults to BOARD", enum=["BOARD", "DASHBOARD"]
                ),
            },
            "required": ["kind", "target_id"],
        },
        "Relations to other boards or dashboards",
    )


def _object_schema_ref_props():
    return {
        "object_schema_id": {
            "type": "string",
            "description": "Object schema ID, from list_object_schemas",
            "x-enum-from": "monday.list_object_schemas",
            "x-enum-value-path": "$.object_schemas[*].id",
            "x-enum-label-path": "$.object_schemas[*].name",
        },
        "object_schema_name": _str(
            "Object schema name, used when object_schema_id is omitted"
        ),
    }


def _schema_column_policy_prop():
    return {
        "type": "object",
        "description": "Board rules for the column",
        "properties": {
            "can_override": _ids_prop(
                _str("Overridable field", enum=["title", "description", "settings"]),
                "Fields connected boards may override",
            ),
            "cannot_delete": {
                "type": "boolean",
                "description": "True stops boards from deleting the column",
            },
        },
        "required": ["can_override", "cannot_delete"],
    }


def _schema_column_props():
    return {
        "title": _str("Column header shown on boards that follow the schema"),
        "description": _str("Optional column description"),
        "defaults": {
            "type": "object",
            "description": "Type-specific defaults, e.g. status labels",
        },
        "opt_out_by_default": {
            "type": "boolean",
            "description": "True makes connected boards opt out of the column by default",
        },
        "policy": _schema_column_policy_prop(),
    }


def _new_schema_columns_prop():
    return _ids_prop(
        {
            "type": "object",
            "properties": {
                "type": _str("Column type, e.g. status, text, date"),
                **_schema_column_props(),
            },
            "required": ["type", "title", "policy"],
        },
        "Columns to add to the schema",
    )


def _schema_column_updates_prop():
    return _ids_prop(
        {
            "type": "object",
            "properties": {
                "column_id": _str("Schema column ID, from list_object_schemas"),
                **_schema_column_props(),
            },
            "required": ["column_id"],
        },
        "Column changes to apply",
    )


def _article_id_prop():
    return _str("Article object ID, the number in the article's URL")


def _custom_activity_id_prop():
    return {
        "type": "string",
        "description": "Custom activity ID, from list_custom_activities",
        "x-enum-from": "monday.list_custom_activities",
        "x-enum-value-path": "$.custom_activities[*].id",
        "x-enum-label-path": "$.custom_activities[*].name",
    }


_CUSTOM_ACTIVITY_COLORS = [
    "BRINK_PINK",
    "CELTIC_BLUE",
    "CORNFLOWER_BLUE",
    "DINGY_DUNGEON",
    "GO_GREEN",
    "GRAY",
    "LIGHT_DEEP_PINK",
    "LIGHT_HOT_PINK",
    "MAYA_BLUE",
    "MEDIUM_TURQUOISE",
    "PARADISE_PINK",
    "PHILIPPINE_GREEN",
    "PHILIPPINE_YELLOW",
    "SLATE_BLUE",
    "VIVID_CERULEAN",
    "YANKEES_BLUE",
    "YELLOW_GREEN",
    "YELLOW_ORANGE",
]
_CUSTOM_ACTIVITY_ICONS = [
    "ASCENDING",
    "CAMERA",
    "CONFERENCE",
    "FLAG",
    "GIFT",
    "HEADPHONES",
    "HOMEKEYS",
    "LOCATION",
    "NOTEBOOK",
    "PAPERPLANE",
    "PLANE",
    "PLIERS",
    "TRIPOD",
    "TWOFLAGS",
    "UTENSILS",
]


def _timeline_item_id_prop():
    return _str("Timeline item ID, from get_item_timeline")


def _work_schedule_id_prop():
    return {
        "type": "string",
        "description": "Work schedule ID, from list_work_schedules",
        "x-enum-from": "monday.list_work_schedules",
        "x-enum-value-path": "$.work_schedules[*].id",
        "x-enum-label-path": "$.work_schedules[*].name",
    }


def _time_off_id_prop():
    return {
        "type": "string",
        "description": "Company time off schedule ID, from list_time_off_schedules",
        "x-enum-from": "monday.list_time_off_schedules",
        "x-enum-value-path": "$.time_offs[*].id",
        "x-enum-label-path": "$.time_offs[*].name",
    }


_WEEK_DAYS = [
    "MONDAY",
    "TUESDAY",
    "WEDNESDAY",
    "THURSDAY",
    "FRIDAY",
    "SATURDAY",
    "SUNDAY",
]


def _work_days_prop():
    return _ids_prop(
        {
            "type": "object",
            "properties": {
                "week_day": _str("Day of the week", enum=_WEEK_DAYS),
                "is_active": {
                    "type": "boolean",
                    "description": "True if it is a work day",
                },
                "start_time": _str("Start of the work day, HH:MM"),
                "end_time": _str("End of the work day, HH:MM"),
            },
            "required": ["week_day", "is_active"],
        },
        "Working hours per weekday",
    )


def _date_prop(description):
    return _str(description, format="date")


def _schedule_page_props(kind):
    return {
        "ids": _ids_prop(
            {"type": "string"},
            f"Only these {kind} IDs; not combined with other filters",
        ),
        "name": _str(f"Only {kind}s whose name contains this text"),
        "limit": _limit_prop(100),
        "cursor": _str("Cursor from a previous call, for the next page"),
    }


def _resource_target_props(action):
    return {
        "user_ids": _ids_prop(_user_id_prop(), f"Users to {action}, from list_users"),
        "team_ids": _ids_prop(_team_id_prop(), f"Teams to {action}, from list_teams"),
    }


def _typed_column_create_props(example):
    return {
        "board_id": _board_id_prop(),
        "title": _str(f"Column header shown on the board, e.g. {example}"),
        "description": _str("Optional column description"),
        "column_id": _str(
            "Optional custom column ID, e.g. priority; monday generates one"
        ),
        "after_column_id": _str(
            "Place the new column after this column ID, from list_columns"
        ),
        "idempotency_key": _idempotency_prop(),
    }


def _typed_column_update_props():
    return {
        "board_id": _board_id_prop(),
        "column_id": _column_id_prop(),
        "revision": _str("Current column revision, from list_columns"),
        "title": _str("New column header"),
        "description": _str("New column description"),
        "width": {
            "type": "integer",
            "minimum": 1,
            "description": "Column width in pixels",
        },
    }


def _dropdown_limit_props():
    return {
        "limit_select": {
            "type": "boolean",
            "description": "True caps how many labels an item can select",
        },
        "label_limit_count": {
            "type": "integer",
            "minimum": 1,
            "description": "Most labels an item can select when limit_select is true",
        },
    }


def _cap(capability_id, description, properties, required=None, destructive=False):
    schema = {"type": "object", "properties": properties}
    if required:
        schema["required"] = required
    cap = {
        "capability_id": capability_id,
        "provider": "monday",
        "description": description,
        "parameter_schema": schema,
        "required_scopes": [],
    }
    if destructive:
        cap["destructive"] = True
    return cap


_BOARD_ROLES = ["viewer", "contributor", "editor"]
_USER_IDS = "User IDs, from list_users"
_TEAM_IDS = "Team IDs, from list_teams"


CAPABILITIES = [
    {
        "capability_id": "monday.get_me",
        "provider": "monday",
        "description": "Return the authenticated user (verify probe)",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
        "scope_options": [],
    },
    {
        "capability_id": "monday.list_users",
        "provider": "monday",
        "description": "List users in the account",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 1000,
                    "default": 100,
                },
                "ids": {"type": "array", "items": {"type": "string"}},
                "kind": {"type": "string"},
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "monday.list_teams",
        "provider": "monday",
        "description": "List teams in the account",
        "parameter_schema": {
            "type": "object",
            "properties": {"ids": {"type": "array", "items": {"type": "string"}}},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "monday.list_workspaces",
        "provider": "monday",
        "description": "List workspaces",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 25,
                },
                "ids": {"type": "array", "items": {"type": "string"}},
                "kind": {"type": "string"},
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "monday.list_boards",
        "provider": "monday",
        "description": "List boards the authenticated user has access to",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 25,
                },
                "page": {"type": "integer", "minimum": 1},
                "ids": {"type": "array", "items": {"type": "string"}},
                "workspace_ids": {"type": "array", "items": _workspace_id_prop()},
                "state": {
                    "type": "string",
                    "enum": ["all", "active", "archived", "deleted"],
                },
                "board_kind": _str(
                    "Only boards of this kind", enum=["public", "private", "share"]
                ),
                "order_by": _str(
                    "Sort by creation or last use, most recent first",
                    enum=["created_at", "used_at"],
                ),
            },
        },
        "required_scopes": [],
    },
    {
        "capability_id": "monday.get_board",
        "provider": "monday",
        "description": "Get board detail including groups and columns",
        "parameter_schema": {
            "type": "object",
            "properties": {"board_id": _board_id_prop()},
            "required": ["board_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "monday.create_board",
        "provider": "monday",
        "description": "Create a board in a workspace",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "board_name": {"type": "string"},
                "board_kind": {
                    "type": "string",
                    "enum": ["public", "private", "share"],
                },
                "workspace_id": _workspace_id_prop(),
                "template_id": {"type": "string"},
            },
            "required": ["board_name"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "monday.archive_board",
        "provider": "monday",
        "description": "Archive a board (soft delete)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "board_id": _board_id_prop(),
            },
            "required": ["board_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "monday.duplicate_board",
        "provider": "monday",
        "description": "Duplicate a board",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "board_id": _board_id_prop(),
                "board_name": {"type": "string"},
                "duplicate_type": {
                    "type": "string",
                    "enum": [
                        "duplicate_board_with_structure",
                        "duplicate_board_with_pulses",
                        "duplicate_board_with_pulses_and_updates",
                    ],
                },
            },
            "required": ["board_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "monday.list_columns",
        "provider": "monday",
        "description": "List columns on a board",
        "parameter_schema": {
            "type": "object",
            "properties": {"board_id": _board_id_prop()},
            "required": ["board_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "monday.create_column",
        "provider": "monday",
        "description": "Add a new column to a board",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "board_id": _board_id_prop(),
                "title": {"type": "string"},
                "column_type": {"type": "string"},
                "defaults": {"type": "string"},
            },
            "required": ["board_id", "title", "column_type"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "monday.list_groups",
        "provider": "monday",
        "description": "List groups on a board",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "board_id": _board_id_prop(),
                "ids": {"type": "array", "items": {"type": "string"}},
            },
            "required": ["board_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "monday.create_group",
        "provider": "monday",
        "description": "Create a group on a board",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "board_id": _board_id_prop(),
                "group_name": {"type": "string"},
                "color": {"type": "string"},
            },
            "required": ["board_id", "group_name"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "monday.delete_group",
        "provider": "monday",
        "description": "Delete a group from a board",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "board_id": _board_id_prop(),
                "group_id": _group_id_prop(),
            },
            "required": ["board_id", "group_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "monday.duplicate_group",
        "provider": "monday",
        "description": "Duplicate a group within a board",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "board_id": _board_id_prop(),
                "group_id": _group_id_prop(),
                "add_to_top": {"type": "boolean"},
                "group_title": {"type": "string"},
            },
            "required": ["board_id", "group_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "monday.list_items",
        "provider": "monday",
        "description": "List items (tasks) on a board with their column values",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "board_id": _board_id_prop(),
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 500,
                    "default": 25,
                },
                "page": {
                    "type": "integer",
                    "description": "Ignored; monday pages items by cursor only",
                },
                "cursor": {
                    "type": "string",
                    "description": "Cursor from the previous list_items result",
                },
                "query_params": {"type": "object"},
            },
            "required": ["board_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "monday.list_items_by_column_values",
        "provider": "monday",
        "description": "Filter items by column values",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "board_id": _board_id_prop(),
                "column_id": {"type": "string"},
                "column_value": {"type": "string"},
            },
            "required": ["board_id", "column_id", "column_value"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "monday.get_item",
        "provider": "monday",
        "description": "Get item detail including subitems and recent updates",
        "parameter_schema": {
            "type": "object",
            "properties": {"item_id": {"type": "string"}},
            "required": ["item_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "monday.create_item",
        "provider": "monday",
        "description": "Create item: name, group, column_values",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "board_id": _board_id_prop(),
                "item_name": {"type": "string"},
                "group_id": _group_id_prop(),
                "column_values": {"type": "object"},
                "create_labels_if_missing": {
                    "type": "boolean",
                    "description": "Create missing status or dropdown labels",
                },
                "relative_to": _item_id_prop(
                    "Item on the same board to place the new item next to"
                ),
                "position_relative_method": _str(
                    "Place before or after relative_to", enum=["before_at", "after_at"]
                ),
                "idempotency_key": _idempotency_prop(),
            },
            "required": ["board_id", "item_name"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "monday.update_item",
        "provider": "monday",
        "description": "Update column values on an existing item",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "board_id": _board_id_prop(),
                "item_id": {"type": "string"},
                "column_values": {"type": "object"},
            },
            "required": ["board_id", "item_id", "column_values"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "monday.delete_item",
        "provider": "monday",
        "description": "Delete an item",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "item_id": {"type": "string"},
            },
            "required": ["item_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "monday.archive_item",
        "provider": "monday",
        "description": "Archive an item (soft delete)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "item_id": {"type": "string"},
            },
            "required": ["item_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "monday.move_item_to_group",
        "provider": "monday",
        "description": "Move an item to another group on the same board",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "item_id": {"type": "string"},
                "group_id": _group_id_prop(),
            },
            "required": ["item_id", "group_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "monday.move_item_to_board",
        "provider": "monday",
        "description": "Move an item to a different board",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "item_id": {"type": "string"},
                "board_id": _board_id_prop(),
                "group_id": _group_id_prop(),
                "columns_mapping": {"type": "object"},
            },
            "required": ["item_id", "board_id", "group_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "monday.list_subitems",
        "provider": "monday",
        "description": "List subitems of an item",
        "parameter_schema": {
            "type": "object",
            "properties": {"item_id": {"type": "string"}},
            "required": ["item_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "monday.create_subitem",
        "provider": "monday",
        "description": "Create a subitem under a parent item",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "parent_item_id": {"type": "string"},
                "item_name": {"type": "string"},
                "column_values": {"type": "object"},
            },
            "required": ["parent_item_id", "item_name"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "monday.list_updates",
        "provider": "monday",
        "description": "List updates (comments) on an item",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "item_id": {"type": "string"},
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 25,
                },
                "page": {"type": "integer"},
            },
            "required": ["item_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "monday.create_update",
        "provider": "monday",
        "description": "Add an update (supports HTML) to an item",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "item_id": {"type": "string"},
                "body": {"type": "string"},
                "parent_id": _str("Update ID to reply to, from list_updates"),
                "idempotency_key": _idempotency_prop(),
            },
            "required": ["item_id", "body"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "monday.delete_update",
        "provider": "monday",
        "description": "Delete an update",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "update_id": {"type": "string"},
            },
            "required": ["update_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "monday.like_update",
        "provider": "monday",
        "description": "Like an update",
        "parameter_schema": {
            "type": "object",
            "properties": {"update_id": {"type": "string"}},
            "required": ["update_id"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "monday.create_notification",
        "provider": "monday",
        "description": "Send a bell-icon notification to a user",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "user_id": _user_id_prop(),
                "target_id": {"type": "string"},
                "target_type": {"type": "string", "enum": ["Project", "Post"]},
                "text": {"type": "string"},
            },
            "required": ["user_id", "target_id", "target_type", "text"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "monday.list_tags",
        "provider": "monday",
        "description": "List account-level tags",
        "parameter_schema": {
            "type": "object",
            "properties": {"ids": {"type": "array", "items": {"type": "string"}}},
        },
        "required_scopes": [],
    },
    {
        "capability_id": "monday.list_webhooks",
        "provider": "monday",
        "description": "List webhooks on a board",
        "parameter_schema": {
            "type": "object",
            "properties": {"board_id": _board_id_prop()},
            "required": ["board_id"],
        },
        "required_scopes": [],
    },
    {
        "capability_id": "monday.create_webhook",
        "provider": "monday",
        "description": "Subscribe a webhook to a board event",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "board_id": _board_id_prop(),
                "url": {"type": "string"},
                "event": {"type": "string"},
                "config": {"type": "object"},
            },
            "required": ["board_id", "url", "event"],
        },
        "required_scopes": [],
        "destructive": True,
    },
    {
        "capability_id": "monday.delete_webhook",
        "provider": "monday",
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
]

CAPABILITIES += [
    # Account
    _cap("monday.get_account", "Get the account's details, plan, and products", {}),
    # Users admin
    _cap(
        "monday.invite_users",
        "Invite users to the account by email (admin only)",
        {
            "emails": _ids_prop(_str("Email address"), "Email addresses to invite"),
            "user_role": _str(
                "Role for the invited users",
                enum=["MEMBER", "GUEST", "VIEW_ONLY"],
            ),
            "product": _str(
                "Product to invite the users to",
                enum=[
                    "work_management",
                    "crm",
                    "dev",
                    "service",
                    "forms",
                    "knowledge",
                    "whiteboard",
                    "workflows",
                ],
            ),
            "idempotency_key": _idempotency_prop(),
        },
        ["emails"],
        True,
    ),
    _cap(
        "monday.activate_users",
        "Activate or reactivate users (admin only)",
        {"user_ids": _ids_prop(_user_id_prop(), _USER_IDS, 200)},
        ["user_ids"],
        True,
    ),
    _cap(
        "monday.deactivate_users",
        "Deactivate users in the account (admin only)",
        {"user_ids": _ids_prop(_user_id_prop(), _USER_IDS, 200)},
        ["user_ids"],
        True,
    ),
    _cap(
        "monday.update_users_role",
        "Change users' account role to a default or custom role (admin only)",
        {
            "user_ids": _ids_prop(_user_id_prop(), _USER_IDS, 200),
            "new_role": _str(
                "Default role to assign", enum=["ADMIN", "MEMBER", "VIEW_ONLY", "GUEST"]
            ),
            "role_id": _str("Custom role ID to assign instead of a default role"),
        },
        ["user_ids"],
        True,
    ),
    _cap(
        "monday.update_users",
        "Update profile attributes for one or more users",
        {
            "user_updates": {
                "type": "array",
                "description": "One entry per user with the attributes to change",
                "items": {
                    "type": "object",
                    "properties": {
                        "user_id": _user_id_prop(),
                        "attributes": {
                            "type": "object",
                            "description": "Fields to set on the user",
                            "properties": {
                                "name": _str("Full name"),
                                "email": _str("Email address"),
                                "title": _str("Job title"),
                                "birthday": _str("Birthday as YYYY-MM-DD"),
                                "join_date": _str("Join date as YYYY-MM-DD"),
                                "location": _str("Location text"),
                                "mobile_phone": _str("Mobile phone number"),
                                "phone": _str("Phone number"),
                                "department": _str("Department ID"),
                            },
                        },
                    },
                    "required": ["user_id", "attributes"],
                },
            }
        },
        ["user_updates"],
        True,
    ),
    _cap(
        "monday.update_users_email_domain",
        "Move users to a new email domain (admin only)",
        {
            "new_domain": _str("New email domain, for example example.com"),
            "user_ids": _ids_prop(_user_id_prop(), _USER_IDS, 200),
        },
        ["new_domain", "user_ids"],
        True,
    ),
    _cap(
        "monday.clear_users_department",
        "Remove users from their department",
        {"user_ids": _ids_prop(_user_id_prop(), _USER_IDS, 200)},
        ["user_ids"],
        True,
    ),
    # Teams
    _cap(
        "monday.create_team",
        "Create a team",
        {
            "name": _str("Display name shown in the team list, e.g. Design"),
            "subscriber_ids": _ids_prop(_user_id_prop(), "Users to add as members"),
            "parent_team_id": _team_id_prop(),
            "is_guest_team": {
                "type": "boolean",
                "description": "Create the team for guest users",
            },
            "allow_empty_team": {
                "type": "boolean",
                "description": "Allow creating the team with no members",
            },
            "idempotency_key": _idempotency_prop(),
        },
        ["name"],
        True,
    ),
    _cap(
        "monday.delete_team",
        "Delete a team",
        {"team_id": _team_id_prop()},
        ["team_id"],
        True,
    ),
    _cap(
        "monday.add_users_to_team",
        "Add users to a team",
        {"team_id": _team_id_prop(), "user_ids": _ids_prop(_user_id_prop(), _USER_IDS)},
        ["team_id", "user_ids"],
        True,
    ),
    _cap(
        "monday.remove_users_from_team",
        "Remove users from a team",
        {"team_id": _team_id_prop(), "user_ids": _ids_prop(_user_id_prop(), _USER_IDS)},
        ["team_id", "user_ids"],
        True,
    ),
    _cap(
        "monday.assign_team_owners",
        "Make users owners of a team",
        {
            "team_id": _team_id_prop(),
            "user_ids": _ids_prop(_user_id_prop(), _USER_IDS, 200),
        },
        ["team_id", "user_ids"],
        True,
    ),
    _cap(
        "monday.remove_team_owners",
        "Remove owner rights from team owners",
        {
            "team_id": _team_id_prop(),
            "user_ids": _ids_prop(_user_id_prop(), _USER_IDS, 200),
        },
        ["team_id", "user_ids"],
        True,
    ),
    # Workspaces
    _cap(
        "monday.create_workspace",
        "Create a workspace",
        {
            "name": _str("Name shown in the workspace switcher, e.g. Marketing"),
            "kind": _str(
                "Open workspaces are visible to all; closed are invite only",
                enum=["open", "closed"],
                default="open",
            ),
            "description": _str("Optional text shown on the workspace overview page"),
            "account_product_id": _str("Account product ID, from get_account products"),
            "idempotency_key": _idempotency_prop(),
        },
        ["name"],
        True,
    ),
    _cap(
        "monday.update_workspace",
        "Rename a workspace or change its description or kind",
        {
            "workspace_id": _workspace_id_prop(),
            "name": _str("New workspace name"),
            "description": _str("New workspace description"),
            "kind": _str("New workspace kind", enum=["open", "closed"]),
        },
        ["workspace_id"],
        True,
    ),
    _cap(
        "monday.delete_workspace",
        "Delete a workspace and everything in it",
        {"workspace_id": _workspace_id_prop()},
        ["workspace_id"],
        True,
    ),
    _cap(
        "monday.add_users_to_workspace",
        "Add users to a workspace as subscribers or owners",
        {
            "workspace_id": _workspace_id_prop(),
            "user_ids": _ids_prop(_user_id_prop(), _USER_IDS),
            "kind": _str("Role in the workspace", enum=["subscriber", "owner"]),
        },
        ["workspace_id", "user_ids"],
        True,
    ),
    _cap(
        "monday.delete_users_from_workspace",
        "Remove users from a workspace",
        {
            "workspace_id": _workspace_id_prop(),
            "user_ids": _ids_prop(_user_id_prop(), _USER_IDS),
        },
        ["workspace_id", "user_ids"],
        True,
    ),
    _cap(
        "monday.add_teams_to_workspace",
        "Add teams to a workspace as subscribers or owners",
        {
            "workspace_id": _workspace_id_prop(),
            "team_ids": _ids_prop(_team_id_prop(), _TEAM_IDS),
            "kind": _str("Role in the workspace", enum=["subscriber", "owner"]),
        },
        ["workspace_id", "team_ids"],
        True,
    ),
    _cap(
        "monday.delete_teams_from_workspace",
        "Remove teams from a workspace",
        {
            "workspace_id": _workspace_id_prop(),
            "team_ids": _ids_prop(_team_id_prop(), _TEAM_IDS),
        },
        ["workspace_id", "team_ids"],
        True,
    ),
    # Folders
    _cap(
        "monday.list_folders",
        "List folders, optionally within specific workspaces",
        {
            "workspace_ids": _ids_prop(
                _workspace_id_prop(), "Workspaces to list folders from"
            ),
            "ids": _ids_prop(_str("Folder ID"), "Specific folder IDs to return"),
            "limit": _limit_prop(100),
            "page": _page_prop(),
        },
    ),
    _cap(
        "monday.create_folder",
        "Create a folder in a workspace",
        {
            "name": _str("Name shown in the workspace sidebar, e.g. Q3 projects"),
            "workspace_id": _workspace_id_prop(),
            "parent_folder_id": _folder_id_prop("Folder to nest the new folder under"),
            "color": _str("Folder color name, for example DONE_GREEN"),
            "idempotency_key": _idempotency_prop(),
        },
        ["name"],
        True,
    ),
    _cap(
        "monday.update_folder",
        "Rename, recolor, or move a folder",
        {
            "folder_id": _folder_id_prop(),
            "name": _str("New folder name"),
            "color": _str("New folder color name, for example DONE_GREEN"),
            "parent_folder_id": _folder_id_prop("Folder to move this folder under"),
            "workspace_id": _workspace_id_prop(),
        },
        ["folder_id"],
        True,
    ),
    _cap(
        "monday.delete_folder",
        "Delete a folder and all of its contents",
        {"folder_id": _folder_id_prop()},
        ["folder_id"],
        True,
    ),
    # Boards
    _cap(
        "monday.update_board",
        "Update a board's name, description, or communication value",
        {
            "board_id": _board_id_prop(),
            "board_attribute": _str(
                "Board attribute to change",
                enum=["name", "description", "communication"],
            ),
            "new_value": _str("New value for the attribute"),
        },
        ["board_id", "board_attribute", "new_value"],
        True,
    ),
    _cap(
        "monday.delete_board",
        "Permanently delete a board",
        {"board_id": _board_id_prop()},
        ["board_id"],
        True,
    ),
    _cap(
        "monday.change_board_kind",
        "Make a board public, private, or shareable",
        {
            "board_id": _board_id_prop(),
            "kind": _str("New board privacy kind", enum=["public", "private", "share"]),
        },
        ["board_id", "kind"],
        True,
    ),
    _cap(
        "monday.set_board_permission",
        "Set the default role for members of a board",
        {
            "board_id": _board_id_prop(),
            "basic_role_name": _str("Default board role", enum=_BOARD_ROLES),
        },
        ["board_id", "basic_role_name"],
        True,
    ),
    _cap(
        "monday.update_users_board_role",
        "Change the board role of users already on the board",
        {
            "board_id": _board_id_prop(),
            "user_ids": _ids_prop(_user_id_prop(), _USER_IDS, 200),
            "role_name": _str("Board role to assign", enum=_BOARD_ROLES),
        },
        ["board_id", "user_ids", "role_name"],
        True,
    ),
    _cap(
        "monday.update_teams_board_role",
        "Change the board role of teams already on the board",
        {
            "board_id": _board_id_prop(),
            "team_ids": _ids_prop(_team_id_prop(), _TEAM_IDS),
            "role_name": _str("Board role to assign", enum=_BOARD_ROLES),
        },
        ["board_id", "team_ids", "role_name"],
        True,
    ),
    _cap(
        "monday.add_users_to_board",
        "Subscribe users to a board as subscribers or owners",
        {
            "board_id": _board_id_prop(),
            "user_ids": _ids_prop(_user_id_prop(), _USER_IDS),
            "kind": _str("Role on the board", enum=["subscriber", "owner"]),
        },
        ["board_id", "user_ids"],
        True,
    ),
    _cap(
        "monday.delete_subscribers_from_board",
        "Remove users from a board",
        {
            "board_id": _board_id_prop(),
            "user_ids": _ids_prop(_user_id_prop(), _USER_IDS),
        },
        ["board_id", "user_ids"],
        True,
    ),
    _cap(
        "monday.add_teams_to_board",
        "Subscribe teams to a board as subscribers or owners",
        {
            "board_id": _board_id_prop(),
            "team_ids": _ids_prop(_team_id_prop(), _TEAM_IDS),
            "kind": _str("Role on the board", enum=["subscriber", "owner"]),
        },
        ["board_id", "team_ids"],
        True,
    ),
    _cap(
        "monday.delete_teams_from_board",
        "Remove teams from a board",
        {
            "board_id": _board_id_prop(),
            "team_ids": _ids_prop(_team_id_prop(), _TEAM_IDS),
        },
        ["board_id", "team_ids"],
        True,
    ),
    _cap(
        "monday.list_board_activity_logs",
        "List a board's activity log events, newest first",
        {
            "board_id": _board_id_prop(),
            "from": _str("Only events at or after this ISO 8601 time"),
            "to": _str("Only events at or before this ISO 8601 time"),
            "user_ids": _ids_prop(_user_id_prop(), "Only events by these users"),
            "item_ids": _ids_prop(_item_id_prop(), "Only events on these items"),
            "group_ids": _ids_prop(_str("Group ID"), "Only events in these groups"),
            "column_ids": _ids_prop(_str("Column ID"), "Only events on these columns"),
            "limit": _limit_prop(10000),
            "page": _page_prop(),
        },
        ["board_id"],
    ),
    # Board views
    _cap(
        "monday.list_views",
        "List the views on a board",
        {
            "board_id": _board_id_prop(),
            "type": _str("Only return views of this type, for example FormBoardView"),
        },
        ["board_id"],
    ),
    _cap(
        "monday.create_view",
        "Create a board view",
        {
            "board_id": _board_id_prop(),
            "type": _str("View type", enum=["TABLE", "FORM", "APP", "DASHBOARD"]),
            "name": _str("Tab name shown above the board, e.g. Open bugs"),
            "filter": {
                "type": "object",
                "description": "Items filter in monday ItemsQueryGroup shape",
            },
            "settings": {
                "type": "object",
                "description": "Type-specific view settings object",
            },
            "tags": _ids_prop(_str("Tag"), "Tags for the view"),
            "filter_user_id": _user_id_prop(),
            "filter_team_id": _team_id_prop(),
            "idempotency_key": _idempotency_prop(),
        },
        ["board_id", "type"],
        True,
    ),
    _cap(
        "monday.update_view",
        "Update a board view's name, filters, or settings",
        {
            "board_id": _board_id_prop(),
            "view_id": _view_id_prop(),
            "type": _str("The view's type", enum=["TABLE", "FORM", "APP", "DASHBOARD"]),
            "name": _str("New view name"),
            "filter": {
                "type": "object",
                "description": "Items filter in monday ItemsQueryGroup shape",
            },
            "settings": {
                "type": "object",
                "description": "Type-specific view settings object",
            },
            "tags": _ids_prop(_str("Tag"), "Tags for the view"),
            "filter_user_id": _user_id_prop(),
            "filter_team_id": _team_id_prop(),
        },
        ["board_id", "view_id", "type"],
        True,
    ),
    _cap(
        "monday.delete_view",
        "Delete a board view",
        {"board_id": _board_id_prop(), "view_id": _view_id_prop()},
        ["board_id", "view_id"],
        True,
    ),
    _cap(
        "monday.duplicate_view",
        "Duplicate a board view",
        {"board_id": _board_id_prop(), "view_id": _view_id_prop()},
        ["board_id", "view_id"],
        True,
    ),
    _cap(
        "monday.restore_view",
        "Restore a deleted board view",
        {
            "board_id": _board_id_prop(),
            "view_id": _str("ID of the deleted view to restore"),
        },
        ["board_id", "view_id"],
        True,
    ),
    # Columns
    _cap(
        "monday.change_column_value",
        "Set one column value on an item using the column type's JSON format",
        {
            "board_id": _board_id_prop(),
            "item_id": _item_id_prop(),
            "column_id": _column_id_prop(),
            "value": {
                "description": 'Column value in the column type\'s JSON shape, for example {"label": "Done"}',
            },
            "create_labels_if_missing": {
                "type": "boolean",
                "description": "Create missing status or dropdown labels",
            },
        },
        ["board_id", "item_id", "column_id", "value"],
        True,
    ),
    _cap(
        "monday.change_simple_column_value",
        "Set one column value on an item from a plain string",
        {
            "board_id": _board_id_prop(),
            "item_id": _item_id_prop(),
            "column_id": _column_id_prop(),
            "value": _str(
                "Plain string value, for example Done or 2026-05-29; empty clears it"
            ),
            "create_labels_if_missing": {
                "type": "boolean",
                "description": "Create missing status or dropdown labels",
            },
        },
        ["board_id", "item_id", "column_id"],
        True,
    ),
    _cap(
        "monday.change_column_title",
        "Rename a column",
        {
            "board_id": _board_id_prop(),
            "column_id": _column_id_prop(),
            "title": _str("New column title"),
        },
        ["board_id", "column_id", "title"],
        True,
    ),
    _cap(
        "monday.change_column_metadata",
        "Change a column's title or description",
        {
            "board_id": _board_id_prop(),
            "column_id": _column_id_prop(),
            "column_property": _str(
                "Property to change", enum=["title", "description"]
            ),
            "value": _str("New value for the property"),
        },
        ["board_id", "column_id", "column_property"],
        True,
    ),
    _cap(
        "monday.update_column",
        "Update a column's title, description, width, or settings",
        {
            "board_id": _board_id_prop(),
            "column_id": _column_id_prop(),
            "column_type": _str(
                "The column's type, from list_columns, for example status"
            ),
            "revision": _str("The column's current revision, from list_columns"),
            "title": _str("New column title"),
            "description": _str("New column description"),
            "width": {
                "type": "integer",
                "minimum": 1,
                "description": "New column width",
            },
            "settings": {
                "type": "object",
                "description": "Type-specific column settings object",
            },
        },
        ["board_id", "column_id", "column_type", "revision"],
        True,
    ),
    _cap(
        "monday.delete_column",
        "Delete a column and its values",
        {"board_id": _board_id_prop(), "column_id": _column_id_prop()},
        ["board_id", "column_id"],
        True,
    ),
    # Groups
    _cap(
        "monday.update_group",
        "Change a group's title, color, or position",
        {
            "board_id": _board_id_prop(),
            "group_id": _group_id_prop(),
            "group_attribute": _str(
                "Group attribute to change",
                enum=[
                    "title",
                    "color",
                    "position",
                    "relative_position_after",
                    "relative_position_before",
                ],
            ),
            "new_value": _str("New value, or a group ID for relative positions"),
        },
        ["board_id", "group_id", "group_attribute", "new_value"],
        True,
    ),
    _cap(
        "monday.archive_group",
        "Archive a group and all of its items",
        {"board_id": _board_id_prop(), "group_id": _group_id_prop()},
        ["board_id", "group_id"],
        True,
    ),
    # Items
    _cap(
        "monday.list_items_by_ids",
        "Get several items by ID across boards",
        {
            "ids": _ids_prop(_item_id_prop(), "Item IDs to fetch", 100),
            "exclude_nonactive": {
                "type": "boolean",
                "description": "Skip archived and deleted items",
            },
        },
        ["ids"],
    ),
    _cap(
        "monday.duplicate_item",
        "Duplicate an item and its subitems",
        {
            "board_id": _board_id_prop(),
            "item_id": _item_id_prop(),
            "with_updates": {
                "type": "boolean",
                "description": "Also copy the item's updates",
            },
            "idempotency_key": _idempotency_prop(),
        },
        ["board_id", "item_id"],
        True,
    ),
    _cap(
        "monday.change_item_position",
        "Move an item relative to another item or to the top or bottom of a group",
        {
            "item_id": _item_id_prop(),
            "relative_to": _item_id_prop("Item on the same board to position against"),
            "position_relative_method": _str(
                "Place before or after relative_to", enum=["before_at", "after_at"]
            ),
            "group_id": _str("Group to move the item into, from get_board"),
            "group_top": {
                "type": "boolean",
                "description": "Place at the top (true) or bottom (false) of group_id",
            },
        },
        ["item_id"],
        True,
    ),
    _cap(
        "monday.clear_item_updates",
        "Delete all updates, replies, and likes on an item",
        {"item_id": _item_id_prop()},
        ["item_id"],
        True,
    ),
    _cap(
        "monday.set_item_description",
        "Replace an item's description with markdown content",
        {
            "item_id": _item_id_prop(),
            "markdown": _str("New description as markdown"),
        },
        ["item_id", "markdown"],
        True,
    ),
    _cap(
        "monday.list_assets",
        "Get files (assets) by ID with download links",
        {
            "ids": _ids_prop(
                _str("Asset ID"), "Asset IDs, from a file column value or update assets"
            )
        },
        ["ids"],
    ),
    # Updates
    _cap(
        "monday.list_board_updates",
        "List updates across the account or on one board, newest first",
        {
            "board_id": _board_id_prop(),
            "ids": _ids_prop(_update_id_prop(), "Specific update IDs to return"),
            "from_date": _str(
                "Only updates on or after this date (YYYY-MM-DD); needs to_date"
            ),
            "to_date": _str(
                "Only updates on or before this date (YYYY-MM-DD); needs from_date"
            ),
            "board_updates_only": {
                "type": "boolean",
                "description": "With board_id, only board-level updates",
            },
            "limit": _limit_prop(100),
            "page": _page_prop(),
        },
    ),
    _cap(
        "monday.list_replies",
        "List replies to updates on boards",
        {
            "board_ids": _ids_prop(_board_id_prop(), "Boards to read replies from"),
            "created_at_from": _str(
                "Only replies created at or after this ISO 8601 time"
            ),
            "created_at_to": _str(
                "Only replies created at or before this ISO 8601 time"
            ),
            "limit": _limit_prop(100),
            "page": _page_prop(),
        },
        ["board_ids"],
    ),
    _cap(
        "monday.edit_update",
        "Replace the body of an update",
        {
            "update_id": _update_id_prop(),
            "body": _str("New update body; HTML is allowed"),
        },
        ["update_id", "body"],
        True,
    ),
    _cap(
        "monday.unlike_update",
        "Remove your like from an update",
        {"update_id": _update_id_prop()},
        ["update_id"],
        True,
    ),
    _cap(
        "monday.pin_update",
        "Pin an update to the top of its item",
        {"update_id": _update_id_prop(), "item_id": _item_id_prop()},
        ["update_id"],
        True,
    ),
    _cap(
        "monday.unpin_update",
        "Unpin an update from the top of its item",
        {"update_id": _update_id_prop(), "item_id": _item_id_prop()},
        ["update_id"],
        True,
    ),
    # Notifications / tags
    _cap(
        "monday.list_notifications",
        "List the authenticated user's notifications",
        {
            "unread_only": {
                "type": "boolean",
                "description": "Only unread notifications",
            },
            "since": _str("Only notifications from this ISO 8601 time"),
            "cursor": _str("ID of the last notification from the previous page"),
            "limit": _limit_prop(100),
        },
    ),
    _cap(
        "monday.create_or_get_tag",
        "Create a tag, or return it if it already exists",
        {
            "tag_name": _str("Tag text without the #, e.g. urgent"),
            "board_id": _board_id_prop(),
        },
        ["tag_name"],
        True,
    ),
    # Docs
    _cap(
        "monday.list_docs",
        "List monday docs",
        {
            "workspace_ids": _ids_prop(
                _workspace_id_prop(), "Workspaces to list docs from"
            ),
            "ids": _ids_prop(_str("Doc ID"), "Specific doc IDs to return"),
            "object_ids": _ids_prop(
                _str("Doc object ID"), "Doc object IDs, as seen in doc URLs"
            ),
            "order_by": _str(
                "Sort by creation or last use, most recent first",
                enum=["created_at", "used_at"],
            ),
            "limit": _limit_prop(100),
            "page": _page_prop(),
        },
    ),
    _cap(
        "monday.create_doc",
        "Create a doc in a workspace, or in an item's doc column",
        {
            "workspace_id": _workspace_id_prop(),
            "name": _str("Doc name, required with workspace_id"),
            "kind": _str("Doc privacy kind", enum=["public", "private", "share"]),
            "item_id": _item_id_prop("Item to attach the doc to, used with column_id"),
            "column_id": _str("Doc column on the item's board, from list_columns"),
            "idempotency_key": _idempotency_prop(),
        },
        destructive=True,
    ),
    _cap(
        "monday.delete_doc",
        "Delete a doc",
        {"doc_id": _doc_id_prop()},
        ["doc_id"],
        True,
    ),
    _cap(
        "monday.duplicate_doc",
        "Duplicate a doc",
        {
            "doc_id": _doc_id_prop(),
            "duplicate_type": _str(
                "What to copy",
                enum=[
                    "duplicate_doc_with_content",
                    "duplicate_doc_with_content_and_updates",
                ],
            ),
            "idempotency_key": _idempotency_prop(),
        },
        ["doc_id"],
        True,
    ),
    _cap(
        "monday.update_doc_name",
        "Rename a doc",
        {"doc_id": _doc_id_prop(), "name": _str("New doc name")},
        ["doc_id", "name"],
        True,
    ),
    _cap(
        "monday.add_doc_markdown",
        "Append markdown content to a doc as blocks",
        {
            "doc_id": _doc_id_prop(),
            "markdown": _str("Markdown to convert and insert"),
            "after_block_id": _str("Insert after this block ID, from list_doc_blocks"),
            "idempotency_key": _idempotency_prop(),
        },
        ["doc_id", "markdown"],
        True,
    ),
    _cap(
        "monday.import_doc_from_html",
        "Create a doc in a workspace from HTML",
        {
            "workspace_id": _workspace_id_prop(),
            "html": _str("HTML content for the new doc"),
            "title": _str("Doc title; inferred from the HTML if omitted"),
            "folder_id": _folder_id_prop(),
            "kind": _str("Doc privacy kind", enum=["public", "private", "share"]),
            "idempotency_key": _idempotency_prop(),
        },
        ["workspace_id", "html"],
        True,
    ),
    _cap(
        "monday.export_doc_markdown",
        "Export a doc, or some of its blocks, as markdown",
        {
            "doc_id": _doc_id_prop(),
            "block_ids": _ids_prop(_str("Block ID"), "Only export these blocks"),
        },
        ["doc_id"],
    ),
    _cap(
        "monday.get_doc_version_history",
        "List a doc's restore points (5 minute snapshots)",
        {
            "object_id": {
                "type": "string",
                "description": "Doc object ID from the doc URL, from list_docs",
                "x-enum-from": "monday.list_docs",
                "x-enum-value-path": "$.docs[*].object_id",
                "x-enum-label-path": "$.docs[*].name",
            },
            "since": _str("Only restore points at or after this ISO 8601 time"),
            "until": _str("Only restore points at or before this ISO 8601 time"),
        },
        ["object_id"],
    ),
    # Doc blocks
    _cap(
        "monday.list_doc_blocks",
        "List the content blocks of a doc",
        {"doc_id": _doc_id_prop(), "limit": _limit_prop(100), "page": _page_prop()},
        ["doc_id"],
    ),
    _cap(
        "monday.create_doc_block",
        "Add a content block to a doc",
        {
            "doc_id": _doc_id_prop(),
            "type": _str(
                "Block type",
                enum=[
                    "normal_text",
                    "large_title",
                    "medium_title",
                    "small_title",
                    "bulleted_list",
                    "numbered_list",
                    "check_list",
                    "quote",
                    "code",
                    "divider",
                    "notice_box",
                    "image",
                    "video",
                    "table",
                    "layout",
                    "page_break",
                ],
            ),
            "content": {
                "type": "object",
                "description": 'Block content, for example {"deltaFormat": [{"insert": "Hi"}]}',
            },
            "after_block_id": _str("Insert after this block ID, from list_doc_blocks"),
            "parent_block_id": _str(
                "Parent block ID to nest under, from list_doc_blocks"
            ),
            "idempotency_key": _idempotency_prop(),
        },
        ["doc_id", "type", "content"],
        True,
    ),
    _cap(
        "monday.update_doc_block",
        "Replace a doc block's content",
        {
            "block_id": _str("Block ID, from list_doc_blocks"),
            "content": {
                "type": "object",
                "description": "New block content in the block type's shape",
            },
        },
        ["block_id", "content"],
        True,
    ),
    _cap(
        "monday.delete_doc_block",
        "Delete a doc block",
        {"block_id": _str("Block ID, from list_doc_blocks")},
        ["block_id"],
        True,
    ),
    # Board hierarchy, exports and schemas
    _cap(
        "monday.update_board_hierarchy",
        "Move a board to another workspace, folder, product, or menu position",
        {
            "board_id": _board_id_prop(),
            "workspace_id": _workspace_id_prop(),
            "folder_id": _folder_id_prop(),
            "account_product_id": _str("Account product ID, from get_account products"),
            **_position_props("board"),
        },
        ["board_id"],
        True,
    ),
    _cap(
        "monday.create_board_export",
        "Export a board to CSV; returns a download URL or a job ID to poll",
        {
            "board_id": _board_id_prop(),
            "include_subitems": {
                "type": "boolean",
                "description": "Include subitems in the export",
            },
            "include_item_identifiers": {
                "type": "boolean",
                "description": "Append item IDs as the last columns",
            },
            "header_row": _str(
                "Header row uses column titles or column IDs",
                enum=["TITLE", "COLUMN_ID"],
            ),
            "people_column_format": _str(
                "Show people columns as names instead of raw IDs", enum=["NAME"]
            ),
            "connected_item_column_format": _str(
                "Show connected items as names or IDs", enum=["NAME", "ID"]
            ),
            "columns_order": _ids_prop(
                _str("Column ID"),
                "Only export these column IDs in this order, from list_columns",
            ),
            "time_zone": _str("IANA time zone for dates, for example America/New_York"),
        },
        ["board_id"],
    ),
    _cap(
        "monday.get_board_export_status",
        "Check an async board export job and get its download URL",
        {"job_id": _str("Export job ID, from create_board_export")},
        ["job_id"],
    ),
    _cap(
        "monday.create_view_table",
        "Create a table view on a board",
        {
            "board_id": _board_id_prop(),
            "name": _str("Tab name shown above the board, e.g. Open bugs"),
            "filter": {
                "type": "object",
                "description": "Items filter in monday ItemsQueryGroup shape",
            },
            "settings": {
                "type": "object",
                "description": "Table settings; get the shape from get_view_schema",
            },
            "sort": {
                "type": "array",
                "items": {"type": "object"},
                "description": 'Sort rules, for example [{"column_id": "date", "direction": "asc"}]',
            },
            "tags": _ids_prop(_str("Tag"), "Tags for the view"),
            "filter_user_id": _user_id_prop(),
            "filter_team_id": _team_id_prop(),
            "idempotency_key": _idempotency_prop(),
        },
        ["board_id"],
        True,
    ),
    _cap(
        "monday.update_view_table",
        "Update a table view's name, filters, sort, or settings",
        {
            "board_id": _board_id_prop(),
            "view_id": _view_id_prop(),
            "name": _str("New view name"),
            "filter": {
                "type": "object",
                "description": "Items filter in monday ItemsQueryGroup shape",
            },
            "settings": {
                "type": "object",
                "description": "Table settings; get the shape from get_view_schema",
            },
            "sort": {
                "type": "array",
                "items": {"type": "object"},
                "description": 'Sort rules, for example [{"column_id": "date", "direction": "asc"}]',
            },
            "tags": _ids_prop(_str("Tag"), "Tags for the view"),
            "filter_user_id": _user_id_prop(),
            "filter_team_id": _team_id_prop(),
        },
        ["board_id", "view_id"],
        True,
    ),
    _cap(
        "monday.get_view_schema",
        "Get the JSON schema for a view type's settings",
        {
            "type": _str("View type", enum=["TABLE", "FORM", "APP", "DASHBOARD"]),
            "mutation_type": _str(
                "Schema for creating or for updating a view", enum=["CREATE", "UPDATE"]
            ),
        },
        ["type", "mutation_type"],
    ),
    _cap(
        "monday.get_column_type_schema",
        "Get the JSON schema for a column type's settings",
        {
            "column_type": _str(
                "Column type, for example status or board_relation, from list_columns"
            )
        },
        ["column_type"],
    ),
    # Bulk doc blocks, doc diffs and item files
    _cap(
        "monday.create_doc_blocks",
        "Add up to 25 content blocks to a doc in one call",
        {
            "doc_id": _doc_id_prop(),
            "blocks": {
                "type": "array",
                "minItems": 1,
                "maxItems": 25,
                "items": {"type": "object"},
                "description": 'Blocks in CreateBlockInput shape, for example {"text_block": {...}}',
            },
            "after_block_id": _str("Insert after this block ID, from list_doc_blocks"),
            "idempotency_key": _idempotency_prop(),
        },
        ["doc_id", "blocks"],
        True,
    ),
    _cap(
        "monday.get_doc_version_diff",
        "List the blocks that changed between two doc restore points",
        {
            "object_id": {
                "type": "string",
                "description": "Doc object ID from the doc URL, from list_docs",
                "x-enum-from": "monday.list_docs",
                "x-enum-value-path": "$.docs[*].object_id",
                "x-enum-label-path": "$.docs[*].name",
            },
            "date": _str("Newer restore point time, from get_doc_version_history"),
            "prev_date": _str("Older restore point time, from get_doc_version_history"),
        },
        ["object_id", "date", "prev_date"],
    ),
    _cap(
        "monday.update_item_assets",
        "Replace the files in an item's file column with assets, links, or docs",
        {
            "board_id": _board_id_prop(),
            "item_id": _item_id_prop(),
            "column_id": _column_id_prop(),
            "files": {
                "type": "array",
                "minItems": 1,
                "description": "Files to set on the column",
                "items": {
                    "type": "object",
                    "required": ["file_type", "name"],
                    "properties": {
                        "file_type": _str(
                            "File source",
                            enum=[
                                "asset",
                                "box",
                                "doc",
                                "dropbox",
                                "google_drive",
                                "link",
                                "onedrive",
                            ],
                        ),
                        "name": _str("Display name for the file"),
                        "asset_id": _str("Existing asset ID, from list_assets"),
                        "link": _str("URL of the file for link and cloud file types"),
                        "object_id": _str("Doc object ID for the doc file type"),
                    },
                },
            },
        },
        ["board_id", "item_id", "column_id", "files"],
        True,
    ),
    # Dashboards and widgets
    _cap(
        "monday.create_dashboard",
        "Create a dashboard over one or more boards",
        {
            "name": _str("Dashboard name, up to 255 characters"),
            "workspace_id": _workspace_id_prop(),
            "board_ids": _ids_prop(_board_id_prop(), "Boards the dashboard reads from"),
            "kind": _str("Dashboard visibility", enum=["PRIVATE", "PUBLIC"]),
            "folder_id": _folder_id_prop(),
            "idempotency_key": _idempotency_prop(),
        },
        ["name", "workspace_id", "board_ids"],
        True,
    ),
    _cap(
        "monday.update_dashboard",
        "Rename a dashboard or change its visibility, workspace, or folder",
        {
            "dashboard_id": _str(
                "Dashboard ID, from create_dashboard or the dashboard URL"
            ),
            "name": _str("New dashboard name"),
            "kind": _str("New dashboard visibility", enum=["PRIVATE", "PUBLIC"]),
            "workspace_id": _workspace_id_prop(),
            "folder_id": _folder_id_prop(),
        },
        ["dashboard_id"],
        True,
    ),
    _cap(
        "monday.update_dashboard_hierarchy",
        "Move a dashboard to another workspace, folder, or menu position",
        {
            "dashboard_id": _str(
                "Dashboard ID, from create_dashboard or the dashboard URL"
            ),
            "workspace_id": _workspace_id_prop(),
            "folder_id": _folder_id_prop(),
            "account_product_id": _str("Account product ID, from get_account products"),
            **_position_props("dashboard"),
        },
        ["dashboard_id"],
        True,
    ),
    _cap(
        "monday.delete_dashboard",
        "Delete a dashboard",
        {
            "dashboard_id": _str(
                "Dashboard ID, from create_dashboard or the dashboard URL"
            )
        },
        ["dashboard_id"],
        True,
    ),
    _cap(
        "monday.create_widget",
        "Add a chart, number, battery, or list widget to a dashboard or board view",
        {
            "parent_kind": _str(
                "Where the widget lives", enum=["DASHBOARD", "BOARD_VIEW"]
            ),
            "parent_id": _str("Dashboard ID or board view ID, from list_views"),
            "kind": _str(
                "Widget type",
                enum=["APP_FEATURE", "BATTERY", "CHART", "LISTVIEW", "NUMBER"],
            ),
            "name": _str("Widget name shown in the UI"),
            "settings": {
                "type": "object",
                "description": "Widget settings; get the shape from get_widgets_schema",
            },
            "filter": {
                "type": "object",
                "description": "Items filter in ItemsQueryGroup shape, board views only",
            },
            "idempotency_key": _idempotency_prop(),
        },
        ["parent_kind", "parent_id", "kind", "name", "settings"],
        True,
    ),
    _cap(
        "monday.delete_widget",
        "Delete a widget",
        {"widget_id": _str("Widget ID, from create_widget")},
        ["widget_id"],
        True,
    ),
    _cap(
        "monday.get_widgets_schema",
        "Get the JSON schemas for widget settings",
        {
            "widget_type": _str(
                "Only return this widget type's schema",
                enum=["APP_FEATURE", "BATTERY", "CHART", "LISTVIEW", "NUMBER"],
            )
        },
    ),
    # Departments
    _cap(
        "monday.list_departments",
        "List the account's departments with members and owners (Enterprise)",
        {"ids": _ids_prop(_str("Department ID"), "Only return these department IDs")},
    ),
    _cap(
        "monday.create_department",
        "Create a department (Enterprise, admin only)",
        {
            "name": _str("Name shown in the account's department list, e.g. Sales"),
            "reserved_seats": {
                "type": "integer",
                "minimum": 0,
                "description": "Seats reserved for the department",
            },
            "idempotency_key": _idempotency_prop(),
        },
        ["name"],
        True,
    ),
    _cap(
        "monday.update_department",
        "Rename a department or change its reserved seats",
        {
            "department_id": _department_id_prop(),
            "name": _str("New department name"),
            "reserved_seats": {
                "type": "integer",
                "minimum": 0,
                "description": "New number of reserved seats",
            },
        },
        ["department_id"],
        True,
    ),
    _cap(
        "monday.delete_department",
        "Delete a department",
        {"department_id": _department_id_prop()},
        ["department_id"],
        True,
    ),
    _cap(
        "monday.assign_department_members",
        "Add users to a department; each user belongs to at most one",
        {
            "department_id": _department_id_prop(),
            "user_ids": _ids_prop(_user_id_prop(), _USER_IDS),
        },
        ["department_id", "user_ids"],
        True,
    ),
    _cap(
        "monday.assign_department_owner",
        "Make a user an owner of a department",
        {"department_id": _department_id_prop(), "user_id": _user_id_prop()},
        ["department_id", "user_id"],
        True,
    ),
    _cap(
        "monday.unassign_department_owners",
        "Remove owners from a department",
        {
            "department_id": _department_id_prop(),
            "user_ids": _ids_prop(_user_id_prop(), _USER_IDS),
        },
        ["department_id", "user_ids"],
        True,
    ),
    # Favorites
    _cap(
        "monday.list_favorites",
        "List the user's favorite boards, folders, and dashboards",
        {},
    ),
    _cap(
        "monday.create_favorite",
        "Add a board, folder, or dashboard to the user's favorites",
        {
            **_favorite_object_props(),
            "name": _str("Name to show in favorites"),
            **_favorite_position_props(),
        },
        ["object_id", "object_type"],
        True,
    ),
    _cap(
        "monday.update_favorite_position",
        "Move a favorite to a new position or favorites folder",
        {
            **_favorite_object_props(),
            **_favorite_position_props(),
            "folder_id": _str("Favorites folder ID to move into, from list_favorites"),
        },
        ["object_id", "object_type"],
        True,
    ),
    _cap(
        "monday.delete_favorite",
        "Remove a board, folder, or dashboard from the user's favorites",
        _favorite_object_props(),
        ["object_id", "object_type"],
        True,
    ),
    # Search and aggregation
    _cap(
        "monday.search_items",
        "Search items across the account by text",
        {
            **_search_props(),
            "board_ids": _ids_prop(_board_id_prop(), "Only items on these boards"),
            "workspace_ids": _ids_prop(
                _workspace_id_prop(), "Only items in these workspaces"
            ),
        },
        ["query"],
    ),
    _cap(
        "monday.search_boards",
        "Search boards across the account by text",
        {
            **_search_props(),
            "board_ids": _ids_prop(_board_id_prop(), "Only these boards"),
            "workspace_ids": _ids_prop(
                _workspace_id_prop(), "Only boards in these workspaces"
            ),
        },
        ["query"],
    ),
    _cap(
        "monday.search_docs",
        "Search docs across the account by text",
        {
            **_search_props(),
            "ids": _ids_prop(_doc_id_prop(), "Only these docs"),
            "workspace_ids": _ids_prop(
                _workspace_id_prop(), "Only docs in these workspaces"
            ),
        },
        ["query"],
    ),
    _cap(
        "monday.search_users",
        "Search users by name or email",
        _search_props(),
        ["query"],
    ),
    _cap(
        "monday.search_workspaces",
        "Search workspaces by text",
        _search_props(),
        ["query"],
    ),
    _cap(
        "monday.search_updates",
        "Search update (comment) bodies by keyword",
        {
            **_search_props(),
            "board_ids": _ids_prop(_board_id_prop(), "Only updates on these boards"),
            "creator_ids": _ids_prop(_user_id_prop(), "Only updates by these users"),
        },
        ["query"],
    ),
    _cap(
        "monday.search_timeline_items",
        "Search item timeline entries such as emails, meetings, and notes",
        {
            **_search_props(),
            "board_ids": _ids_prop(_board_id_prop(), "Only entries on these boards"),
            "workspace_ids": _ids_prop(
                _workspace_id_prop(), "Only entries in these workspaces"
            ),
            "item_ids": _ids_prop(_item_id_prop(), "Only entries on these items"),
            "type": _str(
                "Timeline entry kind, for example email or googleCalendar",
                enum=[
                    "email",
                    "googleCalendar",
                    "outlookCalendar",
                    "zoom",
                    "activity",
                    "custom",
                    "note",
                    "videoMeeting",
                    "meeting",
                    "aiAssistant",
                    "aiReply",
                    "portal",
                    "demoEmail",
                    "aiSummary",
                    "form",
                    "portfolio_status",
                    "sequencesEmail",
                    "outreachExpertPhoneCall",
                    "mergedTickets",
                    "customInternalApp",
                    "campaigns",
                    "phoneCall",
                ],
            ),
            "product_kind": _str(
                "Product the entry comes from", enum=["service", "crm"]
            ),
        },
        ["query"],
    ),
    _cap(
        "monday.aggregate_board",
        "Count, sum, average, or group a board's items without fetching them",
        {
            "board_id": _board_id_prop(),
            "select": {
                "type": "array",
                "minItems": 1,
                "items": {"type": "object"},
                "description": 'Columns or functions, e.g. [{"type": "FUNCTION", "function": {...}, "as": "n"}]',
            },
            "group_by": {
                "type": "array",
                "items": {
                    "type": "object",
                    "required": ["column_id"],
                    "properties": {
                        "column_id": _str("Column ID or function alias to group by"),
                        "limit": {
                            "type": "integer",
                            "minimum": 1,
                            "description": "Groups to return, default 1000",
                        },
                    },
                },
                "description": "Columns to group results by, from list_columns",
            },
            "filter": {
                "type": "object",
                "description": "Items filter in ItemsQuery shape, same as list_items query_params",
            },
            "limit": {
                "type": "integer",
                "minimum": 1,
                "description": "Maximum number of result groups when grouping",
            },
        },
        ["board_id", "select"],
    ),
    # Account metadata, activity and notification settings
    _cap(
        "monday.list_account_roles",
        "List the account's default and custom user roles",
        {},
    ),
    _cap(
        "monday.list_user_configs",
        "List the account's user configs (kind, role, and visibility)",
        {
            "kinds": _ids_prop(_str("User kind"), "Only configs of these kinds"),
            "visibility": _str("Only configs with this visibility"),
        },
    ),
    _cap(
        "monday.list_user_activity_logs",
        "List a user's activity log events from the last 90 days",
        {
            "user_id": _user_id_prop(),
            "from_date": _str(
                "Start of the window as ISO 8601, within the last 90 days"
            ),
            "to_date": _str("End of the window as ISO 8601"),
            "board_ids": _ids_prop(_board_id_prop(), "Only events on these boards"),
            "event_types": _ids_prop(_str("Event type"), "Only these event types"),
            "limit": _limit_prop(200, 50),
            "cursor": _str("Cursor from the previous list_user_activity_logs call"),
        },
        ["user_id", "from_date", "to_date"],
    ),
    _cap(
        "monday.get_api_versions",
        "Return the API version in use and all available versions",
        {},
    ),
    _cap(
        "monday.get_complexity",
        "Return the account's remaining API complexity budget",
        {},
    ),
    _cap(
        "monday.list_update_viewers",
        "List who has seen an update and through which channel",
        {
            "update_id": _update_id_prop(),
            "limit": _limit_prop(100, 100),
            "page": _page_prop(),
        },
        ["update_id"],
    ),
    _cap(
        "monday.get_board_mute_settings",
        "Get the notification mute state of boards",
        {"board_ids": _ids_prop(_board_id_prop(), "Boards to read mute settings for")},
        ["board_ids"],
    ),
    _cap(
        "monday.update_board_mute_settings",
        "Mute or unmute a board's notifications",
        {
            "board_id": _board_id_prop(),
            "mute_state": _str(
                "New mute state; MUTE_ALL and NOT_MUTED are admin only",
                enum=[
                    "CURRENT_USER_MUTE_ALL",
                    "CUSTOM_SETTINGS",
                    "MENTIONS_AND_ASSIGNS_ONLY",
                    "MUTE_ALL",
                    "NOT_MUTED",
                ],
            ),
            "enabled": _ids_prop(
                _str(
                    "Notification setting",
                    enum=["AUTOMATION_NOTIFIED", "IM_ASSIGNED", "IM_MENTIONED"],
                ),
                "Notifications kept on, required for CUSTOM_SETTINGS",
            ),
        },
        ["board_id", "mute_state"],
        True,
    ),
    _cap(
        "monday.get_notification_settings",
        "Read a user's or the account default notification settings",
        {
            "scope_type": _str(
                "User settings or defaults for new users",
                enum=["User", "AccountNewUserDefaults"],
                default="User",
            ),
            "user_id": _user_id_prop(),
            "channels": _ids_prop(
                _str("Channel", enum=["Email", "Monday", "Slack"]),
                "Only these channels",
            ),
            "setting_kinds": _ids_prop(
                _str("Setting kind"), "Only these setting kinds"
            ),
        },
    ),
    # Templates, audit logs and API usage
    _cap(
        "monday.use_template",
        "Install a template as boards in a workspace; returns a process ID to poll",
        {
            "template_id": _str("Template ID from the Template Center page URL"),
            "destination_workspace_id": _workspace_id_prop(),
            "destination_folder_id": _folder_id_prop(),
            "destination_folder_name": _str(
                "Folder to create for a multi-board template"
            ),
            "destination_name": _str("Name for the created board or solution"),
            "board_kind": _str(
                "Visibility of the created boards", enum=["private", "public", "share"]
            ),
            "board_owner_ids": _ids_prop(_user_id_prop(), "Users to make board owners"),
            "board_owner_team_ids": _ids_prop(
                _team_id_prop(), "Teams to make board owners"
            ),
            "board_subscriber_ids": _ids_prop(
                _user_id_prop(), "Users to subscribe to the boards"
            ),
            "board_subscriber_teams_ids": _ids_prop(
                _team_id_prop(), "Teams to subscribe to the boards"
            ),
            "skip_target_folder_creation": {
                "type": "boolean",
                "description": "Skip creating a folder for multi-board templates",
            },
            "solution_extra_options": {
                "type": "object",
                "description": "Extra template-specific installation options",
            },
            "idempotency_key": _idempotency_prop(),
        },
        ["template_id"],
        True,
    ),
    _cap(
        "monday.get_template_installation_status",
        "Check a template installation and get the created board IDs",
        {"process_id": _str("Installation process ID, from use_template")},
        ["process_id"],
    ),
    _cap(
        "monday.list_audit_logs",
        "List the account's security audit log (Enterprise, security admins)",
        {
            "limit": _limit_prop(1000),
            "page": _page_prop(),
            "user_id": _user_id_prop(),
            "events": _ids_prop(
                _str("Audit event name"), "Only these events, from list_audit_events"
            ),
            "ip_address": _str("Only events from this IP address"),
            "start_time": _str("Only events at or after this ISO 8601 time"),
            "end_time": _str("Only events at or before this ISO 8601 time"),
        },
    ),
    _cap(
        "monday.list_audit_events",
        "List the audit log event types that list_audit_logs can filter on",
        {},
    ),
    _cap(
        "monday.get_platform_api_usage",
        "Return the account's daily API call limit and usage by day, app, and user",
        {},
    ),
    # Notetaker
    _cap(
        "monday.list_notetaker_meetings",
        "List recorded notetaker meetings with summaries and action items",
        {
            "limit": _limit_prop(100, 10),
            "cursor": _str("Cursor from the previous list_notetaker_meetings call"),
            "ids": _ids_prop(_str("Meeting ID"), "Only these meeting IDs"),
            "search": _str("Only meetings matching this text"),
            "access": _str(
                "Filter by how the meeting relates to the user",
                enum=["OWN", "SHARED_WITH_ME", "SHARED_WITH_ACCOUNT", "ALL"],
            ),
            "include_transcript": {
                "type": "boolean",
                "description": "Also return the full transcript segments",
            },
        },
    ),
    # Email sequences
    _cap(
        "monday.list_enrollable_sequences",
        "List the email sequences items on a board can be enrolled in",
        {"board_id": _board_id_prop()},
        ["board_id"],
    ),
    _cap(
        "monday.enroll_items_in_sequence",
        "Enroll up to 50 items in an email sequence, which starts sending emails",
        {
            "sequence_id": {
                "type": "string",
                "description": "Sequence ID, from list_enrollable_sequences",
                "x-enum-from": "monday.list_enrollable_sequences",
                "x-enum-from-args": {"board_id": "$param:board_id"},
                "x-enum-value-path": "$.sequences[*].id",
                "x-enum-label-path": "$.sequences[*].title",
                "x-enum-depends-on": ["board_id"],
            },
            "board_id": _board_id_prop(),
            "item_ids": _ids_prop(
                _item_id_prop(), "Items to enroll, from list_items", max_items=50
            ),
            "idempotency_key": _idempotency_prop(),
        },
        ["sequence_id", "board_id", "item_ids"],
        True,
    ),
    # AI
    _cap(
        "monday.run_ai_prompt",
        "Run a prompt on a monday-hosted AI model; consumes the account's AI credits",
        {
            "prompt": _str("Prompt text to send to the model"),
            "model": _str(
                "Model tier", enum=["MONDAY_FAST", "MONDAY_STANDARD", "MONDAY_POWERFUL"]
            ),
            "system_prompt": _str("Optional system instructions for the model"),
            "temperature": {
                "type": "number",
                "minimum": 0,
                "maximum": 1,
                "description": "Sampling temperature from 0 to 1",
            },
            "max_tokens": {
                "type": "integer",
                "minimum": 1,
                "description": "Maximum number of tokens to generate",
            },
            "idempotency_key": _idempotency_prop(),
        },
        ["prompt"],
        True,
    ),
    # Validations
    _cap(
        "monday.get_board_validations",
        "Get a board's required columns and validation rules (Pro and Enterprise)",
        {"board_id": _board_id_prop()},
        ["board_id"],
    ),
    _cap(
        "monday.add_required_column",
        "Make a board column required when items are created",
        {"board_id": _board_id_prop(), "column_id": _column_id_prop()},
        ["board_id", "column_id"],
        True,
    ),
    _cap(
        "monday.remove_required_column",
        "Stop requiring a board column",
        {"board_id": _board_id_prop(), "column_id": _column_id_prop()},
        ["board_id", "column_id"],
        True,
    ),
    _cap(
        "monday.create_validation_rule",
        "Add a validation rule that constrains a board's column values",
        {
            "board_id": _board_id_prop(),
            "then": _rule_clause_prop("Constraint the values must meet"),
            "if": _rule_clause_prop("Optional condition that gates the constraint"),
            "idempotency_key": _idempotency_prop(),
        },
        ["board_id", "then"],
        True,
    ),
    _cap(
        "monday.update_validation_rule",
        "Replace a validation rule; send the full if and then clauses",
        {
            "board_id": _board_id_prop(),
            "rule_id": _str("Rule ID, from get_board_validations"),
            "then": _rule_clause_prop("Constraint the values must meet"),
            "if": _rule_clause_prop("Optional condition that gates the constraint"),
        },
        ["board_id", "rule_id", "then"],
        True,
    ),
    _cap(
        "monday.delete_validation_rule",
        "Delete a validation rule from a board",
        {
            "board_id": _board_id_prop(),
            "rule_id": _str("Rule ID, from get_board_validations"),
        },
        ["board_id", "rule_id"],
        True,
    ),
    # Forms (WorkForms)
    _cap(
        "monday.get_form",
        "Get a WorkForm's settings, questions, and tags",
        {"form_token": _form_token_prop()},
        ["form_token"],
    ),
    _cap(
        "monday.create_form",
        "Create a WorkForm and the board that stores its responses",
        {
            "workspace_id": _workspace_id_prop(),
            "folder_id": _folder_id_prop(
                "Optional folder for the form, from list_folders"
            ),
            "folder_name": _str("Optional name of a new folder to create the form in"),
            "board_name": _str("Name of the responses board"),
            "board_kind": _str(
                "Responses board privacy", enum=["public", "private", "share"]
            ),
            "owner_ids": _ids_prop(
                _user_id_prop(), "Board owner user IDs, from list_users"
            ),
            "owner_team_ids": _ids_prop(
                _team_id_prop(), "Board owner team IDs, from list_teams"
            ),
            "subscriber_ids": _ids_prop(
                _user_id_prop(), "Board subscriber user IDs, from list_users"
            ),
            "subscriber_team_ids": _ids_prop(
                _team_id_prop(), "Board subscriber team IDs, from list_teams"
            ),
            "idempotency_key": _idempotency_prop(),
        },
        ["workspace_id"],
        True,
    ),
    _cap(
        "monday.update_form",
        "Change a form's title, description, or question order",
        {
            "form_token": _form_token_prop(),
            "title": _str("New form title"),
            "description": _str("New form description"),
            "question_order": _ids_prop(
                {"type": "string"}, "Every question ID from get_form, in the new order"
            ),
        },
        ["form_token"],
        True,
    ),
    _cap(
        "monday.update_form_settings",
        "Change a form's features, appearance, or accessibility settings",
        {
            "form_token": _form_token_prop(),
            "features": {
                "type": "object",
                "description": 'Feature settings, e.g. {"responseLimit": {"enabled": true, "limit": 50}}',
            },
            "appearance": {
                "type": "object",
                "description": 'Look and feel, e.g. {"primaryColor": "#2196f3"}',
            },
            "accessibility": {
                "type": "object",
                "description": 'Accessibility settings, e.g. {"language": "en"}',
            },
        },
        ["form_token"],
        True,
    ),
    _cap(
        "monday.activate_form",
        "Activate a form so it accepts responses",
        {"form_token": _form_token_prop()},
        ["form_token"],
        True,
    ),
    _cap(
        "monday.deactivate_form",
        "Deactivate a form so it stops accepting responses",
        {"form_token": _form_token_prop()},
        ["form_token"],
        True,
    ),
    _cap(
        "monday.set_form_password",
        "Set the password respondents must enter to open a form",
        {
            "form_token": _form_token_prop(),
            "password": _str("New form password"),
        },
        ["form_token", "password"],
        True,
    ),
    _cap(
        "monday.shorten_form_url",
        "Generate a shortened share link for a form",
        {"form_token": _form_token_prop()},
        ["form_token"],
        True,
    ),
    _cap(
        "monday.create_form_question",
        "Add a question to a form",
        {
            "form_token": _form_token_prop(),
            **_form_question_props(),
            "idempotency_key": _idempotency_prop(),
        },
        ["form_token", "title", "type"],
        True,
    ),
    _cap(
        "monday.update_form_question",
        "Change a form question's text, settings, or visibility",
        {
            "form_token": _form_token_prop(),
            "question_id": _str("Question ID, from get_form"),
            **_form_question_props(),
        },
        ["form_token", "question_id", "type"],
        True,
    ),
    _cap(
        "monday.delete_form_question",
        "Delete a question from a form",
        {
            "form_token": _form_token_prop(),
            "question_id": _str("Question ID, from get_form"),
        },
        ["form_token", "question_id"],
        True,
    ),
    _cap(
        "monday.create_form_tag",
        "Add a tracking tag to a form",
        {
            "form_token": _form_token_prop(),
            "name": _str("Tag name, unique within the form"),
        },
        ["form_token", "name"],
        True,
    ),
    _cap(
        "monday.delete_form_tag",
        "Delete a tracking tag from a form",
        {
            "form_token": _form_token_prop(),
            "tag_id": _str("Tag ID, from get_form"),
            "delete_column": {
                "type": "boolean",
                "description": "True also deletes the board column linked to the tag",
            },
        },
        ["form_token", "tag_id"],
        True,
    ),
    # Managed columns
    _cap(
        "monday.list_managed_columns",
        "List the account's managed status and dropdown columns",
        {
            "ids": _ids_prop({"type": "string"}, "Only these managed column IDs"),
            "states": _ids_prop(
                _str("Managed column state", enum=["active", "inactive"]),
                "Only managed columns in these states",
            ),
        },
    ),
    _cap(
        "monday.create_status_managed_column",
        "Create a managed status column that boards can share",
        {
            "title": _str(
                "Column header shown on boards that attach it, e.g. Priority"
            ),
            "description": _str("Optional column description"),
            "labels": _status_labels_prop(),
            "idempotency_key": _idempotency_prop(),
        },
        ["title", "labels"],
        True,
    ),
    _cap(
        "monday.create_dropdown_managed_column",
        "Create a managed dropdown column that boards can share",
        {
            "title": _str("Column header shown on boards that attach it, e.g. Region"),
            "description": _str("Optional column description"),
            "labels": _dropdown_labels_prop(),
            "idempotency_key": _idempotency_prop(),
        },
        ["title", "labels"],
        True,
    ),
    _cap(
        "monday.update_status_managed_column",
        "Change a managed status column's title, description, or labels",
        {
            "managed_column_id": _managed_column_id_prop(),
            "revision": _revision_prop(),
            "title": _str("New column title"),
            "description": _str("New column description"),
            "labels": _status_labels_prop(update=True),
        },
        ["managed_column_id", "revision"],
        True,
    ),
    _cap(
        "monday.update_dropdown_managed_column",
        "Change a managed dropdown column's title, description, or labels",
        {
            "managed_column_id": _managed_column_id_prop(),
            "revision": _revision_prop(),
            "title": _str("New column title"),
            "description": _str("New column description"),
            "labels": _dropdown_labels_prop(update=True),
        },
        ["managed_column_id", "revision"],
        True,
    ),
    _cap(
        "monday.activate_managed_column",
        "Reactivate an inactive managed column",
        {"managed_column_id": _managed_column_id_prop()},
        ["managed_column_id"],
        True,
    ),
    _cap(
        "monday.deactivate_managed_column",
        "Deactivate a managed column so it cannot be attached",
        {"managed_column_id": _managed_column_id_prop()},
        ["managed_column_id"],
        True,
    ),
    _cap(
        "monday.delete_managed_column",
        "Delete a managed column",
        {"managed_column_id": _managed_column_id_prop()},
        ["managed_column_id"],
        True,
    ),
    _cap(
        "monday.attach_status_managed_column",
        "Add a managed status column to a board",
        {
            "board_id": _board_id_prop(),
            "managed_column_id": _managed_column_id_prop(),
            "title": _str("Optional column title on this board"),
            "description": _str("Optional column description on this board"),
        },
        ["board_id", "managed_column_id"],
        True,
    ),
    _cap(
        "monday.attach_dropdown_managed_column",
        "Add a managed dropdown column to a board",
        {
            "board_id": _board_id_prop(),
            "managed_column_id": _managed_column_id_prop(),
            "title": _str("Optional column title on this board"),
            "description": _str("Optional column description on this board"),
            "limit_select": {
                "type": "boolean",
                "description": "True limits how many labels an item can select",
            },
            "label_limit_count": {
                "type": "integer",
                "minimum": 1,
                "description": "Maximum labels per item when limit_select is true",
            },
        },
        ["board_id", "managed_column_id"],
        True,
    ),
    # Objects
    _cap(
        "monday.list_object_types",
        "List the object type keys that objects can be created from",
        {},
    ),
    _cap(
        "monday.list_objects",
        "List monday objects such as boards, docs, and app objects",
        {
            "ids": _ids_prop({"type": "string"}, "Only these object IDs"),
            "object_type_unique_keys": _ids_prop(
                _object_type_key_prop(),
                "Only these object types, from list_object_types",
            ),
            "workspace_ids": _ids_prop(
                _workspace_id_prop(),
                "Only objects in these workspaces, from list_workspaces",
            ),
            "state": _str("Object state", enum=["ACTIVE", "ARCHIVED", "DELETED"]),
            "privacy_kind": _str("Object visibility", enum=_PRIVACY_KINDS),
            "order_by": _str(
                "Sort by creation or last use, most recent first",
                enum=["CREATED_AT", "USED_AT"],
            ),
            "limit": _limit_prop(500),
        },
    ),
    _cap(
        "monday.create_object",
        "Create a monday object of a given object type",
        {
            "name": _str("Name shown on the new object, e.g. Acme renewal"),
            "object_type_unique_key": _object_type_key_prop(),
            "privacy_kind": _str("Object visibility", enum=_PRIVACY_KINDS),
            "description": _str("Optional object description"),
            "workspace_id": _workspace_id_prop(),
            "folder_id": _folder_id_prop(
                "Optional folder for the object, from list_folders"
            ),
            "owner_ids": _ids_prop(_user_id_prop(), "Owner user IDs, from list_users"),
            "owner_team_ids": _ids_prop(
                _team_id_prop(), "Owner team IDs, from list_teams"
            ),
            "subscriber_ids": _ids_prop(
                _user_id_prop(), "Subscriber user IDs, from list_users"
            ),
            "subscriber_team_ids": _ids_prop(
                _team_id_prop(), "Subscriber team IDs, from list_teams"
            ),
            "relations": _relations_prop(),
            "idempotency_key": _idempotency_prop(),
        },
        ["name", "object_type_unique_key", "privacy_kind"],
        True,
    ),
    _cap(
        "monday.update_object",
        "Rename an object or change its description or visibility",
        {
            "object_id": _object_id_prop(),
            "name": _str("New object name"),
            "description": _str("New object description"),
            "privacy_kind": _str("New object visibility", enum=_PRIVACY_KINDS),
        },
        ["object_id"],
        True,
    ),
    _cap(
        "monday.add_subscribers_to_object",
        "Add users to an object as subscribers or owners",
        {
            "object_id": _object_id_prop(),
            "user_ids": _ids_prop(_user_id_prop(), _USER_IDS),
            "kind": _str("Role to give the users", enum=["SUBSCRIBER", "OWNER"]),
        },
        ["object_id", "user_ids"],
        True,
    ),
    _cap(
        "monday.archive_object",
        "Archive an object",
        {"object_id": _object_id_prop()},
        ["object_id"],
        True,
    ),
    _cap(
        "monday.delete_object",
        "Delete an object; it can be restored for 30 days",
        {"object_id": _object_id_prop()},
        ["object_id"],
        True,
    ),
    _cap(
        "monday.list_object_relations",
        "List an object's alias and dependency relations",
        {
            "object_id": _object_id_prop(),
            "kind": _str("Only this relation kind", enum=["ALIAS", "DEPENDENCY"]),
            "direction": _str(
                "OUTGOING (default) or INCOMING relations",
                enum=["OUTGOING", "INCOMING"],
            ),
        },
        ["object_id"],
    ),
    _cap(
        "monday.create_object_relations",
        "Relate an object to boards or dashboards",
        {"object_id": _object_id_prop(), "relations": _relations_prop()},
        ["object_id", "relations"],
        True,
    ),
    _cap(
        "monday.delete_object_relations",
        "Delete one relation of an object, or all of them",
        {
            "object_id": _object_id_prop(),
            "relation_id": _str("Relation ID, from list_object_relations"),
            "delete_all": {
                "type": "boolean",
                "description": "True deletes every relation when relation_id is omitted",
            },
        },
        ["object_id"],
        True,
    ),
    # Object schemas
    _cap(
        "monday.list_object_schemas",
        "List object schemas, the shared column sets boards can inherit",
        {
            "ids": _ids_prop({"type": "string"}, "Only these object schema IDs"),
            "names": _ids_prop({"type": "string"}, "Only these object schema names"),
            "exclude_created_by_monday": {
                "type": "boolean",
                "description": "True hides schemas that monday created",
            },
            "limit": _limit_prop(100),
            "page": _page_prop(),
        },
    ),
    _cap(
        "monday.create_object_schema",
        "Create an object schema",
        {
            "name": _str("Unique schema name, also usable as object_schema_name later"),
            "description": _str("Optional schema description"),
            "parent_id": _str("Optional parent schema ID, from list_object_schemas"),
            "idempotency_key": _idempotency_prop(),
        },
        ["name"],
        True,
    ),
    _cap(
        "monday.update_object_schema",
        "Change an object schema's description or parent",
        {
            "object_schema_id": _object_schema_ref_props()["object_schema_id"],
            "revision": {
                "type": "integer",
                "minimum": 0,
                "description": "Current revision, from list_object_schemas",
            },
            "description": _str("New schema description"),
            "parent_id": _str("New parent schema ID, from list_object_schemas"),
        },
        ["object_schema_id", "revision"],
        True,
    ),
    _cap(
        "monday.delete_object_schema",
        "Delete an object schema",
        _object_schema_ref_props(),
        None,
        True,
    ),
    _cap(
        "monday.create_object_schema_columns",
        "Add columns to an object schema",
        {**_object_schema_ref_props(), "columns": _new_schema_columns_prop()},
        ["columns"],
        True,
    ),
    _cap(
        "monday.update_object_schema_columns",
        "Change columns on an object schema",
        {**_object_schema_ref_props(), "columns": _schema_column_updates_prop()},
        ["columns"],
        True,
    ),
    _cap(
        "monday.delete_object_schema_columns",
        "Delete columns from an object schema",
        {
            **_object_schema_ref_props(),
            "column_ids": _ids_prop(
                {"type": "string"}, "Schema column IDs, from list_object_schemas"
            ),
        },
        ["column_ids"],
        True,
    ),
    _cap(
        "monday.set_object_schema_column_state",
        "Deprecate or restore a column on an object schema",
        {
            **_object_schema_ref_props(),
            "column_id": _str("Schema column ID, from list_object_schemas"),
            "action": _str("What to do", enum=["DEACTIVATE", "REACTIVATE"]),
        },
        ["column_id", "action"],
        True,
    ),
    _cap(
        "monday.bulk_object_schema_column_actions",
        "Create, update, and delete object schema columns in one call",
        {
            **_object_schema_ref_props(),
            "actions": _ids_prop(
                {
                    "type": "object",
                    "properties": {
                        "action": _str(
                            "Action type",
                            enum=[
                                "CREATE_OBJECT_SCHEMA_COLUMNS",
                                "UPDATE_OBJECT_SCHEMA_COLUMNS",
                                "DELETE_OBJECT_SCHEMA_COLUMNS",
                            ],
                        ),
                        "columns": {
                            "type": "array",
                            "items": {"type": "object"},
                            "description": "Column definitions for create or update actions",
                        },
                        "column_ids": _ids_prop(
                            {"type": "string"}, "Column IDs for delete actions"
                        ),
                    },
                    "required": ["action"],
                },
                "Actions to run in order",
            ),
        },
        ["actions"],
        True,
    ),
    _cap(
        "monday.connect_board_to_object_schema",
        "Connect a board to an object schema so it inherits its columns",
        {**_object_schema_ref_props(), "board_id": _board_id_prop()},
        ["board_id"],
        True,
    ),
    _cap(
        "monday.detach_boards_from_object_schema",
        "Detach boards from their object schema",
        {"board_ids": _ids_prop(_board_id_prop(), "Board IDs, from list_boards")},
        ["board_ids"],
        True,
    ),
    # Articles (knowledge base)
    _cap(
        "monday.list_articles",
        "Get published knowledge base articles with their first content blocks",
        {
            "object_ids": _ids_prop(
                {"type": "string"},
                "Article object IDs, the numbers in the article URLs",
            ),
            "workspace_ids": _ids_prop(
                _workspace_id_prop(),
                "Only articles in these workspaces, from list_workspaces",
            ),
            "limit": _limit_prop(100),
            "page": _page_prop(),
        },
        ["object_ids"],
    ),
    _cap(
        "monday.list_article_blocks",
        "Page through the content blocks of a published article",
        {
            "article_id": _article_id_prop(),
            "limit": _limit_prop(100),
            "page": _page_prop(),
        },
        ["article_id"],
    ),
    _cap(
        "monday.search_knowledge_base",
        "Ask the knowledge base a question and get an AI answer with sources",
        {
            "query": _str("Question or search text"),
            "limit": {
                "type": "integer",
                "minimum": 1,
                "maximum": 20,
                "default": 5,
                "description": "Maximum number of source snippets to consider",
            },
        },
        ["query"],
    ),
    _cap(
        "monday.create_article",
        "Create a draft knowledge base article",
        {
            "workspace_id": _workspace_id_prop(),
            "name": _str("Optional article name"),
            "folder_id": _folder_id_prop(
                "Optional folder for the article, from list_folders"
            ),
            "idempotency_key": _idempotency_prop(),
        },
        ["workspace_id"],
        True,
    ),
    _cap(
        "monday.publish_article",
        "Publish a draft article and set who can see it",
        {
            "article_id": _article_id_prop(),
            "privacy_kind": _str(
                "PUBLIC for the whole workspace, PRIVATE for subscribers",
                enum=["PUBLIC", "PRIVATE"],
            ),
            "folder_id": _folder_id_prop(
                "Optional folder for the article, from list_folders"
            ),
            "add_subscriber_ids": _ids_prop(
                _user_id_prop(),
                "Users to subscribe to a private article, from list_users",
            ),
            "add_subscriber_team_ids": _ids_prop(
                _team_id_prop(),
                "Teams to subscribe to a private article, from list_teams",
            ),
            "remove_subscriber_ids": _ids_prop(
                _user_id_prop(), "Users to unsubscribe, from list_users"
            ),
            "remove_subscriber_team_ids": _ids_prop(
                _team_id_prop(), "Teams to unsubscribe, from list_teams"
            ),
        },
        ["article_id", "privacy_kind"],
        True,
    ),
    _cap(
        "monday.delete_article",
        "Delete a knowledge base article",
        {"article_id": _article_id_prop()},
        ["article_id"],
        True,
    ),
    # Portfolio
    _cap(
        "monday.create_portfolio",
        "Create a portfolio board (Enterprise); it is set up asynchronously",
        {
            "name": _str("Portfolio board name"),
            "privacy": _str("Board privacy", enum=["public", "private", "share"]),
            "workspace_id": _workspace_id_prop(),
            "idempotency_key": _idempotency_prop(),
        },
        ["name", "privacy"],
        True,
    ),
    _cap(
        "monday.create_project",
        "Create a project board; it is set up asynchronously",
        {
            "name": _str("Project board name"),
            "board_kind": _str(
                "Board privacy; defaults to public", enum=["public", "private", "share"]
            ),
            "workspace_id": _workspace_id_prop(),
            "folder_id": _folder_id_prop(
                "Optional folder for the project, from list_folders"
            ),
            "template_id": _str(
                "Optional solution template ID to build the project from"
            ),
            "resource_planner": {
                "type": "boolean",
                "description": "True enables the resource planner; not allowed with template_id",
            },
            "idempotency_key": _idempotency_prop(),
        },
        ["name"],
        True,
    ),
    _cap(
        "monday.convert_board_to_project",
        "Convert a board into a project board using its existing columns",
        {
            "board_id": _board_id_prop(),
            "status_column_id": {
                **_column_id_prop(),
                "description": "Status column that holds project status, from list_columns",
            },
            "owner_column_id": {
                **_column_id_prop(),
                "description": "People column that holds the project owner, from list_columns",
            },
            "timeline_column_id": {
                **_column_id_prop(),
                "description": "Timeline or date column for project dates, from list_columns",
            },
        },
        ["board_id", "status_column_id", "owner_column_id", "timeline_column_id"],
        True,
    ),
    _cap(
        "monday.connect_project_to_portfolio",
        "Link a project board to a portfolio board",
        {
            "project_board_id": {
                **_board_id_prop(),
                "description": "Project board ID, from list_boards",
            },
            "portfolio_board_id": {
                **_board_id_prop(),
                "description": "Portfolio board ID, from list_boards",
            },
        },
        ["project_board_id", "portfolio_board_id"],
        True,
    ),
    # Resource directory
    _cap(
        "monday.list_directory_resources",
        "List people in the resource directory with roles, skills, and locations",
        {
            "limit": _limit_prop(100),
            "cursor": _str("Cursor from a previous list_directory_resources call"),
            "query_params": {
                "type": "object",
                "description": 'Filter, e.g. {"rules": [{"column_id": "SKILLS", "compare_value": ["React"]}]}',
            },
        },
    ),
    _cap(
        "monday.update_directory_resource_attributes",
        "Set the job role, location, or skills of directory resources",
        {
            "attribute": _str(
                "Attribute to set", enum=["JOB_ROLE", "LOCATION", "SKILLS"]
            ),
            "resource_ids": _ids_prop(
                {"type": "string"}, "Resource IDs, from list_directory_resources"
            ),
            "values": _ids_prop(
                {"type": "string"},
                "Attribute values; each must already exist in the account",
            ),
        },
        ["attribute", "resource_ids", "values"],
        True,
    ),
    # Emails & Activities timeline
    _cap(
        "monday.list_custom_activities",
        "List the custom activity types used on Emails & Activities timelines",
        {},
    ),
    _cap(
        "monday.create_custom_activity",
        "Create a custom activity type for Emails & Activities timelines",
        {
            "name": _str("Activity type name"),
            "color": _str("Activity color", enum=_CUSTOM_ACTIVITY_COLORS),
            "icon_id": _str("Activity icon", enum=_CUSTOM_ACTIVITY_ICONS),
            "idempotency_key": _idempotency_prop(),
        },
        ["name", "color", "icon_id"],
        True,
    ),
    _cap(
        "monday.delete_custom_activity",
        "Delete a custom activity type",
        {"custom_activity_id": _custom_activity_id_prop()},
        ["custom_activity_id"],
        True,
    ),
    _cap(
        "monday.get_item_timeline",
        "List the Emails & Activities timeline entries on an item",
        {
            "item_id": _item_id_prop(),
            "skip_connected_items": {
                "type": "boolean",
                "description": "True leaves out entries from connected items",
            },
            "limit": _limit_prop(100),
            "cursor": _str("Cursor from a previous get_item_timeline call"),
        },
        ["item_id"],
    ),
    _cap(
        "monday.get_timeline_item",
        "Get one Emails & Activities timeline entry",
        {"timeline_item_id": _timeline_item_id_prop()},
        ["timeline_item_id"],
    ),
    _cap(
        "monday.create_timeline_item",
        "Log an activity, such as a call or email, on an item's timeline",
        {
            "item_id": _item_id_prop(),
            "custom_activity_id": _custom_activity_id_prop(),
            "title": _str("Headline shown on the item's Emails & Activities timeline"),
            "timestamp": _str("When the activity happened, ISO 8601"),
            "summary": _str("Optional short summary"),
            "content": _str("Optional body; HTML is allowed"),
            "location": _str("Optional location"),
            "phone": _str("Optional phone number"),
            "url": _str("Optional link"),
            "start_time": _str(
                "Optional activity start time, ISO 8601; needs end_time"
            ),
            "end_time": _str("Optional activity end time, ISO 8601; needs start_time"),
            "idempotency_key": _idempotency_prop(),
        },
        ["item_id", "custom_activity_id", "title", "timestamp"],
        True,
    ),
    _cap(
        "monday.delete_timeline_item",
        "Delete an Emails & Activities timeline entry",
        {"timeline_item_id": _timeline_item_id_prop()},
        ["timeline_item_id"],
        True,
    ),
    # Availability
    _cap(
        "monday.list_work_schedules",
        "List the account's work schedules and their working hours",
        _schedule_page_props("work schedule"),
    ),
    _cap(
        "monday.list_time_off_schedules",
        "List the account's company time off schedules and holidays",
        _schedule_page_props("time off schedule"),
    ),
    _cap(
        "monday.get_resource_availability",
        "Get the schedules and time off assigned to users or teams",
        _resource_target_props("look up"),
    ),
    _cap(
        "monday.get_availability_defaults",
        "Get the account's default work schedule and company time off",
        {},
    ),
    _cap(
        "monday.list_user_pto",
        "List users' personal time off entries",
        {"user_ids": _ids_prop(_user_id_prop(), _USER_IDS, max_items=100)},
        ["user_ids"],
    ),
    _cap(
        "monday.create_work_schedules",
        "Create work schedules",
        {
            "schedules": _ids_prop(
                {
                    "type": "object",
                    "properties": {
                        "name": _str(
                            "Name shown when assigning the schedule, e.g. Standard week"
                        ),
                        "days": _work_days_prop(),
                    },
                    "required": ["name", "days"],
                },
                "Work schedules to create",
                max_items=100,
            ),
            "idempotency_key": _idempotency_prop(),
        },
        ["schedules"],
        True,
    ),
    _cap(
        "monday.update_work_schedule",
        "Rename a work schedule or change its working hours",
        {
            "work_schedule_id": _work_schedule_id_prop(),
            "name": _str("New schedule name"),
            "days": _work_days_prop(),
        },
        ["work_schedule_id"],
        True,
    ),
    _cap(
        "monday.delete_work_schedules",
        "Delete work schedules",
        {
            "work_schedule_ids": _ids_prop(
                _work_schedule_id_prop(),
                "Work schedule IDs, from list_work_schedules",
                100,
            )
        },
        ["work_schedule_ids"],
        True,
    ),
    _cap(
        "monday.assign_work_schedule",
        "Assign a work schedule to users or teams",
        {
            "work_schedule_id": _work_schedule_id_prop(),
            **_resource_target_props("assign"),
        },
        ["work_schedule_id"],
        True,
    ),
    _cap(
        "monday.unassign_work_schedule",
        "Return users or teams to the default work schedule",
        _resource_target_props("unassign"),
        None,
        True,
    ),
    _cap(
        "monday.create_time_off_schedules",
        "Create company time off schedules with their holidays",
        {
            "schedules": _ids_prop(
                {
                    "type": "object",
                    "properties": {
                        "name": _str(
                            "Name shown when assigning the schedule, e.g. Standard week"
                        ),
                        "entries": _ids_prop(
                            {
                                "type": "object",
                                "properties": {
                                    "name": _str(
                                        "Holiday shown on calendars, e.g. New Year's Day"
                                    ),
                                    "start": _date_prop("First day off, YYYY-MM-DD"),
                                    "end": _date_prop("Last day off, YYYY-MM-DD"),
                                },
                                "required": ["name", "start", "end"],
                            },
                            "Days off in the schedule",
                        ),
                    },
                    "required": ["name"],
                },
                "Time off schedules to create",
                max_items=100,
            ),
            "idempotency_key": _idempotency_prop(),
        },
        ["schedules"],
        True,
    ),
    _cap(
        "monday.update_time_off_schedule",
        "Rename a company time off schedule",
        {"time_off_id": _time_off_id_prop(), "name": _str("New schedule name")},
        ["time_off_id", "name"],
        True,
    ),
    _cap(
        "monday.delete_time_off_schedules",
        "Delete company time off schedules",
        {
            "time_off_ids": _ids_prop(
                _time_off_id_prop(),
                "Time off schedule IDs, from list_time_off_schedules",
                100,
            )
        },
        ["time_off_ids"],
        True,
    ),
    _cap(
        "monday.assign_time_off_schedule",
        "Assign a company time off schedule to users or teams",
        {"time_off_id": _time_off_id_prop(), **_resource_target_props("assign")},
        ["time_off_id"],
        True,
    ),
    _cap(
        "monday.unassign_time_off_schedule",
        "Return users or teams to the default company time off",
        _resource_target_props("unassign"),
        None,
        True,
    ),
    _cap(
        "monday.create_time_off_entries",
        "Add holidays to company time off schedules",
        {
            "entries": _ids_prop(
                {
                    "type": "object",
                    "properties": {
                        "time_off_id": _time_off_id_prop(),
                        "name": _str("Holiday shown on calendars, e.g. New Year's Day"),
                        "start": _date_prop("First day off, YYYY-MM-DD"),
                        "end": _date_prop("Last day off, YYYY-MM-DD"),
                    },
                    "required": ["time_off_id", "name", "start", "end"],
                },
                "Holidays to add",
                max_items=100,
            ),
            "idempotency_key": _idempotency_prop(),
        },
        ["entries"],
        True,
    ),
    _cap(
        "monday.update_time_off_entries",
        "Change holidays on company time off schedules",
        {
            "entries": _ids_prop(
                {
                    "type": "object",
                    "properties": {
                        "id": _str("Entry ID, from list_time_off_schedules"),
                        "name": _str("New holiday name"),
                        "start": _date_prop("New first day off, YYYY-MM-DD"),
                        "end": _date_prop("New last day off, YYYY-MM-DD"),
                    },
                    "required": ["id"],
                },
                "Holiday changes",
                max_items=100,
            )
        },
        ["entries"],
        True,
    ),
    _cap(
        "monday.delete_time_off_entries",
        "Delete holidays from company time off schedules",
        {
            "entry_ids": _ids_prop(
                {"type": "string"}, "Entry IDs, from list_time_off_schedules", 100
            )
        },
        ["entry_ids"],
        True,
    ),
    _cap(
        "monday.create_pto_entries",
        "Book personal time off for users",
        {
            "entries": _ids_prop(
                {
                    "type": "object",
                    "properties": {
                        "user_id": _user_id_prop(),
                        "start": _date_prop("First day off, YYYY-MM-DD"),
                        "end": _date_prop("Last day off, YYYY-MM-DD"),
                    },
                    "required": ["user_id", "start", "end"],
                },
                "Personal time off to book",
                max_items=100,
            ),
            "idempotency_key": _idempotency_prop(),
        },
        ["entries"],
        True,
    ),
    _cap(
        "monday.update_pto_entries",
        "Change the dates of personal time off entries",
        {
            "entries": _ids_prop(
                {
                    "type": "object",
                    "properties": {
                        "id": _str("PTO entry ID, from list_user_pto"),
                        "start": _date_prop("New first day off, YYYY-MM-DD"),
                        "end": _date_prop("New last day off, YYYY-MM-DD"),
                    },
                    "required": ["id"],
                },
                "PTO changes",
                max_items=100,
            )
        },
        ["entries"],
        True,
    ),
    _cap(
        "monday.delete_pto_entries",
        "Delete personal time off entries",
        {
            "entry_ids": _ids_prop(
                {"type": "string"}, "PTO entry IDs, from list_user_pto", 100
            )
        },
        ["entry_ids"],
        True,
    ),
    # Bulk item jobs and item history
    _cap(
        "monday.bulk_archive_items",
        "Archive many items on a board in one async job",
        {
            "board_id": _board_id_prop(),
            "item_ids": _ids_prop(
                _item_id_prop(), "Item IDs to archive, from list_items"
            ),
        },
        ["board_id", "item_ids"],
        True,
    ),
    _cap(
        "monday.bulk_delete_items",
        "Delete many items on a board in one async job",
        {
            "board_id": _board_id_prop(),
            "item_ids": _ids_prop(
                _item_id_prop(), "Item IDs to delete, from list_items"
            ),
        },
        ["board_id", "item_ids"],
        True,
    ),
    _cap(
        "monday.get_job_status",
        "Check an async job such as a bulk archive or delete",
        {"job_id": _str("Job ID returned by bulk_archive_items or bulk_delete_items")},
        ["job_id"],
    ),
    _cap(
        "monday.get_items_history",
        "Read a board's item column values as they were at past points in time",
        {
            "board_id": _board_id_prop(),
            "at_timestamps": _ids_prop(
                _str("ISO 8601 date or timestamp, e.g. 2026-09-01T00:00:00Z"),
                "Points in time to return snapshots for",
            ),
            "column_ids": _ids_prop(
                _column_id_prop(), "Only these columns; omit for every tracked column"
            ),
            "item_ids": _ids_prop(_item_id_prop(), "Only these items, from list_items"),
            "limit": _limit_prop(500, default=50),
            "after": _str("Cursor from the previous get_items_history result"),
        },
        ["board_id", "at_timestamps"],
    ),
    # Typed status and dropdown columns
    _cap(
        "monday.create_status_column",
        "Add a status column with its labels to a board",
        {**_typed_column_create_props("Stage"), "labels": _status_labels_prop()},
        ["board_id", "title", "labels"],
        True,
    ),
    _cap(
        "monday.update_status_column",
        "Change a status column's title, description, width, or labels",
        {**_typed_column_update_props(), "labels": _status_labels_prop(update=True)},
        ["board_id", "column_id", "revision"],
        True,
    ),
    _cap(
        "monday.create_dropdown_column",
        "Add a dropdown column with its options to a board",
        {
            **_typed_column_create_props("Region"),
            "labels": _dropdown_labels_prop(),
            **_dropdown_limit_props(),
        },
        ["board_id", "title", "labels"],
        True,
    ),
    _cap(
        "monday.update_dropdown_column",
        "Change a dropdown column's title, description, width, or options",
        {
            **_typed_column_update_props(),
            "labels": _dropdown_labels_prop(update=True),
            **_dropdown_limit_props(),
        },
        ["board_id", "column_id", "revision"],
        True,
    ),
    _cap(
        "monday.update_notification_setting",
        "Turn one notification kind on or off for a channel",
        {
            "scope_type": _str(
                "User settings or defaults for new users",
                enum=["User", "AccountNewUserDefaults"],
                default="User",
            ),
            "user_id": _user_id_prop(),
            "setting_kind": _str("Setting kind, from get_notification_settings"),
            "channel": _str(
                "Delivery channel to change", enum=["Email", "Monday", "Slack"]
            ),
            "enabled": {
                "type": "boolean",
                "description": "True turns the notification on, false turns it off",
            },
        },
        ["setting_kind", "channel", "enabled"],
        True,
    ),
    _cap(
        "monday.delete_doc_blocks",
        "Delete up to 100 doc blocks in one call",
        {
            "block_ids": _ids_prop(
                _str("Block ID, from list_doc_blocks"), "Block IDs to delete", 100
            )
        },
        ["block_ids"],
        True,
    ),
    _cap(
        "monday.update_article_block",
        "Replace a block's content in a draft knowledge base article",
        {
            "block_id": _str("Block ID, from list_article_blocks"),
            "content": {
                "type": "object",
                "description": "New block content in the block type's shape",
            },
        },
        ["block_id", "content"],
        True,
    ),
    _cap(
        "monday.publish_object",
        "Publish a draft object",
        {"object_id": _object_id_prop()},
        ["object_id"],
        True,
    ),
    _cap(
        "monday.unpublish_object",
        "Return a published object to draft",
        {"object_id": _object_id_prop()},
        ["object_id"],
        True,
    ),
    # Board automations
    _cap(
        "monday.list_board_automations",
        "List automations on a board, or across the account",
        {
            "board_id": {
                **_board_id_prop(),
                "description": "Only automations on this board; omit for the whole account",
            },
            "automation_ids": _ids_prop(
                _str("Automation ID"), "Only these automations, at most 100", 100
            ),
            "limit": _limit_prop(100),
            "cursor": _str("Cursor from the previous list_board_automations result"),
        },
    ),
    _cap(
        "monday.delete_board_automation",
        "Delete an automation from a board",
        {
            "board_id": _board_id_prop(),
            "automation_id": {
                "type": "string",
                "description": "Automation ID, from list_board_automations",
                "x-enum-from": "monday.list_board_automations",
                "x-enum-from-args": {"board_id": "$param:board_id"},
                "x-enum-value-path": "$.automations[*].id",
                "x-enum-label-path": "$.automations[*].title",
                "x-enum-depends-on": ["board_id"],
            },
        },
        ["board_id", "automation_id"],
        True,
    ),
    # Item dependencies and sprints
    _cap(
        "monday.list_board_dependencies",
        "List every item's dependency predecessors on a board",
        {
            "board_id": _board_id_prop(),
            "limit": _limit_prop(500),
            "page": _page_prop(),
            "include_items_without_predecessors": {
                "type": "boolean",
                "description": "False skips items with no predecessors (default true)",
            },
        },
        ["board_id"],
    ),
    _cap(
        "monday.get_item_dependencies",
        "Get the items an item depends on, with dependency type and lag",
        {"board_id": _board_id_prop(), "item_id": _item_id_prop()},
        ["board_id", "item_id"],
    ),
    _cap(
        "monday.list_sprints",
        "Get monday dev sprints with their dates, state, and items",
        {
            "sprint_ids": _ids_prop(
                _str("Sprint ID"),
                "Sprint IDs: item IDs on a monday dev sprints board, from list_items",
            )
        },
        ["sprint_ids"],
    ),
]
