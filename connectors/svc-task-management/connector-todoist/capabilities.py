"""Todoist connector capability declarations."""


def _project_id_prop():
    return {
        "type": "string",
        "description": "Todoist project ID",
        "x-enum-from": "todoist.list_projects",
        "x-enum-value-path": "$.projects[*].id",
        "x-enum-label-path": "$.projects[*].name",
    }


def _section_id_prop():
    return {
        "type": "string",
        "description": "Todoist section ID (per-project)",
        "x-enum-from": "todoist.list_sections",
        "x-enum-from-args": {"project_id": "$param:project_id"},
        "x-enum-value-path": "$.sections[*].id",
        "x-enum-label-path": "$.sections[*].name",
        "x-enum-depends-on": ["project_id"],
    }


def _label_name_prop():
    return {
        "type": "string",
        "description": "Todoist label name",
        "x-enum-from": "todoist.list_labels",
        "x-enum-value-path": "$.labels[*].name",
        "x-enum-label-path": "$.labels[*].name",
    }


def _assignee_id_prop():
    return {
        "type": "string",
        "description": "User ID of an assignee (shared-project collaborators)",
        "x-enum-from": "todoist.list_collaborators",
        "x-enum-from-args": {"project_id": "$param:project_id"},
        "x-enum-value-path": "$.collaborators[*].id",
        "x-enum-label-path": "$.collaborators[*].name",
        "x-enum-depends-on": ["project_id"],
    }


def _label_id_prop():
    return {
        "type": "string",
        "description": "Personal label ID from list_labels",
        "x-enum-from": "todoist.list_labels",
        "x-enum-value-path": "$.labels[*].id",
        "x-enum-label-path": "$.labels[*].name",
    }


def _workspace_id_prop():
    return {
        "type": "integer",
        "description": "Workspace ID from list_workspaces",
        "x-enum-from": "todoist.list_workspaces",
        "x-enum-value-path": "$.workspaces[*].id",
        "x-enum-label-path": "$.workspaces[*].name",
    }


def _folder_id_prop():
    return {
        "type": "integer",
        "description": "Workspace folder ID from list_folders",
        "x-enum-from": "todoist.list_folders",
        "x-enum-from-args": {"workspace_id": "$param:workspace_id"},
        "x-enum-value-path": "$.folders[*].id",
        "x-enum-label-path": "$.folders[*].name",
        "x-enum-depends-on": ["workspace_id"],
    }


def _reminder_id_prop():
    return {
        "type": "string",
        "description": "Reminder ID from list_reminders",
        "x-enum-from": "todoist.list_reminders",
        "x-enum-value-path": "$.reminders[*].id",
        "x-enum-label-path": "$.reminders[*].id",
    }


def _location_reminder_id_prop():
    return {
        "type": "string",
        "description": "Location reminder ID from list_location_reminders",
        "x-enum-from": "todoist.list_location_reminders",
        "x-enum-value-path": "$.location_reminders[*].id",
        "x-enum-label-path": "$.location_reminders[*].name",
    }


def _task_id_prop(description="Task ID from list_tasks or get_task"):
    return {"type": "string", "description": description}


def _comment_id_prop():
    return {"type": "string", "description": "Comment ID from list_comments"}


def _cursor_prop():
    return {
        "type": "string",
        "description": "Pagination cursor from a previous call's next_cursor",
    }


def _limit_prop():
    return {
        "type": "integer",
        "minimum": 1,
        "maximum": 200,
        "description": "Maximum number of results per page (default 50, max 200)",
    }


def _paged(props: dict) -> dict:
    return {**props, "cursor": _cursor_prop(), "limit": _limit_prop()}


def _all_paged(props: dict) -> dict:
    return {
        **props,
        "cursor": {
            **_cursor_prop(),
            "description": "Cursor from a previous next_cursor; omit with limit to get every result",
        },
        "limit": {
            **_limit_prop(),
            "description": "Results per page, max 200; omit with cursor to get every result",
        },
    }


def _query_prop(what: str):
    return {"type": "string", "description": f"Text to match against {what} names"}


_COLORS = [
    "berry_red",
    "red",
    "orange",
    "yellow",
    "olive_green",
    "lime_green",
    "green",
    "mint_green",
    "teal",
    "sky_blue",
    "light_blue",
    "blue",
    "grape",
    "violet",
    "lavender",
    "magenta",
    "salmon",
    "charcoal",
    "grey",
    "taupe",
]

_PROJECT_ICONS = [
    "briefcase",
    "folder",
    "diagram",
    "headset",
    "microphone",
    "flag",
    "bullseye",
    "house",
    "heart",
    "airplane",
    "gift",
    "pin",
    "school_cap",
    "lightbulb",
    "star",
]


def _filter_id_prop():
    return {
        "type": "string",
        "description": "Saved filter ID from list_filters",
        "x-enum-from": "todoist.list_filters",
        "x-enum-value-path": "$.filters[*].id",
        "x-enum-label-path": "$.filters[*].name",
    }


def _workspace_filter_id_prop():
    return {
        "type": "string",
        "description": "Team filter ID from list_workspace_filters",
        "x-enum-from": "todoist.list_workspace_filters",
        "x-enum-value-path": "$.workspace_filters[*].id",
        "x-enum-label-path": "$.workspace_filters[*].name",
    }


def _notification_ids_prop():
    return {
        "type": "array",
        "items": {"type": "string"},
        "minItems": 1,
        "description": "Notification IDs from list_live_notifications",
    }


def _invitation_notification_prop():
    return {
        "type": "string",
        "description": "ID of the share invitation notification from list_live_notifications",
    }


def _filter_query_prop():
    return {
        "type": "string",
        "description": "Todoist filter query, e.g. 'today & @work'",
    }


def _filter_props():
    return {
        "description": {
            "type": "string",
            "description": "Filter description in Markdown",
        },
        "color": {
            "type": "string",
            "enum": _COLORS,
            "description": "Filter icon color name",
        },
        "item_order": {
            "type": "integer",
            "description": "Position in the filter list; lower values sit higher",
        },
        "order_key": {
            "type": "string",
            "description": "Fractional order key; compare with order_key values from the list call",
        },
        "is_favorite": {
            "type": "boolean",
            "description": "Pin the filter to the user's favorites",
        },
    }


def _order_list_prop(id_description: str, order_field: str, order_description: str):
    return {
        "type": "array",
        "minItems": 1,
        "items": {
            "type": "object",
            "properties": {
                "id": {"type": "string", "description": id_description},
                order_field: {"type": "integer", "description": order_description},
            },
            "required": ["id", order_field],
        },
        "description": f"Objects with id and {order_field}",
    }


def _view_type_prop():
    return {
        "type": "string",
        "enum": [
            "today",
            "upcoming",
            "assigned_to_me",
            "project",
            "label",
            "filter",
            "workspace_filter",
        ],
        "description": "Which view to change; project, label, and filters also need object_id",
    }


def _view_object_id_prop():
    return {
        "type": "string",
        "description": "ID of the project, label, or filter the view shows, from its list call",
    }


def _view_option_props():
    return {
        "view_mode": {
            "type": "string",
            "enum": ["list", "board", "calendar", "table"],
            "description": "Layout used to show tasks",
        },
        "grouped_by": {
            "type": "string",
            "enum": [
                "assignee",
                "added_date",
                "due_date",
                "deadline",
                "label",
                "priority",
                "project",
                "workspace",
            ],
            "description": "Field tasks are grouped by",
        },
        "sorted_by": {
            "type": "string",
            "enum": [
                "alphabetically",
                "assignee",
                "added_date",
                "due_date",
                "deadline",
                "label",
                "priority",
                "project",
                "workspace",
                "manual",
            ],
            "description": "Field tasks are sorted by",
        },
        "sort_order": {
            "type": "string",
            "enum": ["asc", "desc"],
            "description": "Sort direction",
        },
        "show_completed_tasks": {
            "type": "boolean",
            "description": "Show completed tasks in the view",
        },
        "filtered_by": {
            "type": "string",
            "description": "Todoist filter query that narrows the view, e.g. '!assigned'",
        },
        "calendar_settings": {
            "type": "object",
            "properties": {
                "layout": {"type": "string", "enum": ["WEEK", "MONTH"]},
                "visible_day_count": {"type": "integer", "enum": [1, 3, 7]},
                "color": {"type": "string", "enum": ["PRIORITY", "LABEL", "PROJECT"]},
            },
            "description": "Calendar layout, visible days, and color source for calendar mode",
        },
    }


def _project_view_default_props():
    return {
        **_view_option_props(),
        "grouped_by": {
            "type": "string",
            "enum": [
                "due_date",
                "created_at",
                "label",
                "assignee",
                "priority",
                "project",
            ],
            "description": "Field tasks are grouped by",
        },
        "sorted_by": {
            "type": "string",
            "enum": [
                "due_date",
                "created_at",
                "task_order",
                "assignee",
                "alphabetically",
                "priority",
            ],
            "description": "Field tasks are sorted by",
        },
        "filtered_by": {
            "type": "string",
            "description": "Filter criteria as a JSON string, as returned by list_project_view_defaults",
        },
    }


def _template_csv_prop():
    return {
        "type": "string",
        "description": "Template CSV text, e.g. from export_project_template_file",
    }


def _template_id_prop():
    return {
        "type": "string",
        "description": "Curated template slug or UT_ saved template ID from list_templates",
    }


def _locale_prop():
    return {
        "type": "string",
        "maxLength": 10,
        "description": "Locale for curated template text, e.g. en",
    }


def _resolve_dates_prop():
    return {
        "type": "boolean",
        "description": "false keeps raw due and deadline strings instead of concrete dates",
    }


def _template_type_prop(what: str):
    return {
        "type": "string",
        "enum": ["project", "setup", "all"],
        "description": f"Template type to {what}; setup templates create several projects",
    }


def _template_color_prop():
    return {"type": "string", "enum": _COLORS, "description": "Template color name"}


def _template_content_prop():
    return {
        "type": "object",
        "description": "Template graph (projects, sections, items, notes) as preview calls return it",
    }


def _template_destination_props():
    return {
        "locale": _locale_prop(),
        "workspace_id": {
            **_workspace_id_prop(),
            "description": "Destination workspace from list_workspaces; omit for personal",
        },
        "folder_id": {
            **_folder_id_prop(),
            "description": "Destination folder from list_folders; needs workspace_id",
        },
    }


def _billing_product_prop():
    return {
        "type": "string",
        "description": "Usage-billed product, default automations",
    }


def _project_role_prop():
    return {
        "type": "string",
        "enum": ["CREATOR", "ADMIN", "READ_WRITE", "EDIT_ONLY", "COMPLETE_ONLY"],
        "description": "Project role for the collaborator",
    }


def _weekday_prop(what: str):
    return {
        "type": "integer",
        "minimum": 1,
        "maximum": 7,
        "description": f"{what}, 1 is Monday and 7 is Sunday",
    }


_WORKSPACE_ROLES = ["ADMIN", "MEMBER", "GUEST"]

_NOTIFICATION_TYPES = [
    "note_added",
    "item_assigned",
    "item_completed",
    "item_uncompleted",
    "karma_level",
    "share_invitation_sent",
    "share_invitation_accepted",
    "share_invitation_rejected",
    "share_invitation_blocked_by_project_limit",
    "user_left_project",
    "user_removed_from_project",
    "teams_workspace_upgraded",
    "teams_workspace_canceled",
    "teams_workspace_payment_failed",
    "pro_trial_started",
    "pro_trial_ended",
    "workspace_invitation_created",
    "workspace_invitation_accepted",
    "workspace_invitation_rejected",
    "project_archived",
    "project_moved",
    "removed_from_workspace",
    "workspace_deleted",
    "message",
    "workspace_user_joined_by_domain",
    "price_increase_new_pro_users",
    "price_increase_new_team",
    "price_increase_new_team_trial",
    "price_increase_android",
    "workspace_team_cohort_tagged",
]

_READ_CAPS = [
    "todoist.list_projects",
    "todoist.get_project",
    "todoist.list_sections",
    "todoist.get_section",
    "todoist.list_collaborators",
    "todoist.list_tasks",
    "todoist.get_task",
    "todoist.list_labels",
    "todoist.list_comments",
    "todoist.get_comment",
    "todoist.list_archived_projects",
    "todoist.search_projects",
    "todoist.get_project_permissions",
    "todoist.search_sections",
    "todoist.list_completed_tasks",
    "todoist.get_productivity_stats",
    "todoist.get_label",
    "todoist.search_labels",
    "todoist.list_shared_labels",
    "todoist.list_reminders",
    "todoist.get_reminder",
    "todoist.list_location_reminders",
    "todoist.get_location_reminder",
    "todoist.get_user",
    "todoist.list_activities",
    "todoist.translate_ids",
    "todoist.export_project_template_url",
    "todoist.export_project_template_file",
    "todoist.list_folders",
    "todoist.get_folder",
    "todoist.list_workspaces",
    "todoist.get_workspace",
    "todoist.get_workspace_plan_details",
    "todoist.list_workspace_users",
    "todoist.list_workspace_projects",
    "todoist.list_workspace_invitations",
    "todoist.list_filters",
    "todoist.list_workspace_filters",
    "todoist.list_view_options",
    "todoist.list_project_view_defaults",
    "todoist.get_user_settings",
    "todoist.get_user_plan_limits",
    "todoist.list_completed_info",
    "todoist.list_live_notifications",
    "todoist.list_collaborator_states",
    "todoist.list_user_item_orders",
    "todoist.list_locations",
    "todoist.list_templates",
    "todoist.get_template",
    "todoist.preview_template",
    "todoist.list_template_categories",
    "todoist.preview_project_as_template",
    "todoist.list_workspace_invited_emails",
    "todoist.get_usage_billing_state",
    "todoist.get_usage_billing_summary",
    "todoist.list_usage_billing_history",
    "todoist.get_subscription_info",
]

_WRITE_CAPS = [
    "todoist.create_project",
    "todoist.update_project",
    "todoist.archive_project",
    "todoist.unarchive_project",
    "todoist.create_section",
    "todoist.update_section",
    "todoist.create_label",
    "todoist.update_label",
    "todoist.create_task",
    "todoist.update_task",
    "todoist.complete_task",
    "todoist.reopen_task",
    "todoist.create_comment",
    "todoist.update_comment",
    "todoist.join_project",
    "todoist.archive_section",
    "todoist.unarchive_section",
    "todoist.quick_add_task",
    "todoist.move_task",
    "todoist.rename_shared_label",
    "todoist.remove_shared_label",
    "todoist.add_comment_reaction",
    "todoist.remove_comment_reaction",
    "todoist.create_reminder",
    "todoist.update_reminder",
    "todoist.create_location_reminder",
    "todoist.update_location_reminder",
    "todoist.update_notification_setting",
    "todoist.get_object_email",
    "todoist.disable_object_email",
    "todoist.upload_file",
    "todoist.import_template_into_project",
    "todoist.import_template_file_into_project",
    "todoist.create_project_from_template_file",
    "todoist.create_folder",
    "todoist.update_folder",
    "todoist.create_workspace",
    "todoist.update_workspace",
    "todoist.update_workspace_logo",
    "todoist.update_workspace_user_role",
    "todoist.remove_workspace_user",
    "todoist.invite_workspace_users",
    "todoist.delete_workspace_invitation",
    "todoist.accept_workspace_invitation",
    "todoist.reject_workspace_invitation",
    "todoist.join_workspace",
    "todoist.create_filter",
    "todoist.update_filter",
    "todoist.create_workspace_filter",
    "todoist.update_workspace_filter",
    "todoist.set_view_option",
    "todoist.set_project_view_defaults",
    "todoist.update_user_settings",
    "todoist.update_user",
    "todoist.update_karma_goals",
    "todoist.mark_notifications_read",
    "todoist.mark_all_notifications_read",
    "todoist.mark_notifications_unread",
    "todoist.share_project",
    "todoist.remove_project_collaborator",
    "todoist.accept_project_invitation",
    "todoist.reject_project_invitation",
    "todoist.delete_project_invitation",
    "todoist.change_project_role",
    "todoist.move_project",
    "todoist.move_project_to_workspace",
    "todoist.move_project_to_personal",
    "todoist.leave_project",
    "todoist.move_section",
    "todoist.complete_recurring_task",
    "todoist.update_user_item_order",
    "todoist.leave_workspace",
    "todoist.resend_workspace_invitation",
    "todoist.update_workspace_sidebar_preference",
    "todoist.set_workspace_default_order",
    "todoist.use_template",
    "todoist.generate_template_description",
    "todoist.create_user_template",
    "todoist.update_user_template",
    "todoist.preview_template_csv",
    "todoist.import_user_template",
    "todoist.create_project_from_template",
    "todoist.create_project_from_csv",
    "todoist.apply_template_to_project",
    "todoist.import_csv_into_project",
    "todoist.download_backup",
    "todoist.set_notifications_last_read",
]

_DELETE_CAPS = [
    "todoist.delete_task",
    "todoist.delete_section",
    "todoist.delete_label",
    "todoist.delete_comment",
    "todoist.delete_reminder",
    "todoist.delete_location_reminder",
    "todoist.delete_filter",
    "todoist.delete_upload",
    "todoist.delete_folder",
    "todoist.delete_workspace",
    "todoist.delete_workspace_filter",
    "todoist.delete_view_option",
    "todoist.clear_locations",
]

_PROJECT_DELETE_CAPS = ["todoist.delete_project"]

_BACKUP_CAPS = ["todoist.list_backups"]

_SCOPE_OPTIONS = [
    {
        "scope": "data:read",
        "label": "Read projects, tasks, sections, comments, and labels",
        "capabilities": _READ_CAPS,
        "default": True,
    },
    {
        "scope": "data:read_write",
        "label": "Create and modify projects, tasks, sections, labels, and comments",
        "capabilities": _WRITE_CAPS,
        "default": False,
    },
    {
        "scope": "data:delete",
        "label": "Delete tasks, sections, labels, comments, reminders, and filters",
        "capabilities": _DELETE_CAPS,
        "default": False,
    },
    {
        "scope": "project:delete",
        "label": "Delete projects",
        "capabilities": _PROJECT_DELETE_CAPS,
        "default": False,
    },
    {
        "scope": "backups:read",
        "label": "List daily account backups",
        "capabilities": _BACKUP_CAPS,
        "default": False,
    },
]


def _cap(
    capability_id,
    description,
    properties,
    required=None,
    scope="data:read",
    destructive=False,
):
    schema: dict = {"type": "object", "properties": properties}
    if required:
        schema["required"] = required
    cap = {
        "capability_id": capability_id,
        "provider": "todoist",
        "description": description,
        "parameter_schema": schema,
        "required_scopes": [scope],
    }
    if destructive:
        cap["destructive"] = True
    return cap


CAPABILITIES = [
    # ---- Projects ----------------------------------------------------------
    {
        "capability_id": "todoist.list_projects",
        "provider": "todoist",
        "description": "List projects the authenticated user has access to",
        "parameter_schema": {
            "type": "object",
            "properties": _all_paged(
                {
                    "workspace_id": _workspace_id_prop(),
                    "folder_id": _folder_id_prop(),
                }
            ),
        },
        "required_scopes": ["data:read"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "todoist.get_project",
        "provider": "todoist",
        "description": "Get detailed information about a specific project",
        "parameter_schema": {
            "type": "object",
            "properties": {"project_id": _project_id_prop()},
            "required": ["project_id"],
        },
        "required_scopes": ["data:read"],
    },
    {
        "capability_id": "todoist.create_project",
        "provider": "todoist",
        "description": "Create a project",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {"type": "string"},
                "parent_id": _project_id_prop(),
                "color": {"type": "string"},
                "is_favorite": {"type": "boolean"},
                "view_style": {
                    "type": "string",
                    "enum": ["list", "board", "calendar"],
                },
                "description": {
                    "type": "string",
                    "description": "Project description shown under the project name",
                },
                "icon": {
                    "type": "string",
                    "enum": _PROJECT_ICONS,
                    "description": "Project icon name",
                },
                "workspace_id": {
                    **_workspace_id_prop(),
                    "description": "Workspace to create the project in; omit for a personal project",
                },
            },
            "required": ["name"],
        },
        "required_scopes": ["data:read_write"],
    },
    {
        "capability_id": "todoist.update_project",
        "provider": "todoist",
        "description": "Update project fields",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _project_id_prop(),
                "name": {"type": "string"},
                "color": {"type": "string"},
                "is_favorite": {"type": "boolean"},
                "view_style": {
                    "type": "string",
                    "enum": ["list", "board", "calendar"],
                },
                "description": {
                    "type": "string",
                    "description": "New project description",
                },
                "icon": {
                    "type": "string",
                    "enum": _PROJECT_ICONS,
                    "description": "New project icon name",
                },
                "child_order": {
                    "type": "integer",
                    "description": "New position among sibling projects (personal projects only)",
                },
                "is_collapsed": {
                    "type": "boolean",
                    "description": "Whether the project is collapsed in the sidebar",
                },
                "folder_id": {
                    "type": "integer",
                    "description": "Workspace folder ID from list_folders to move the project into",
                },
            },
            "required": ["project_id"],
        },
        "required_scopes": ["data:read_write"],
    },
    {
        "capability_id": "todoist.archive_project",
        "provider": "todoist",
        "description": "Archive a project (reversible)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": _project_id_prop(),
            },
            "required": ["project_id"],
        },
        "required_scopes": ["data:read_write"],
    },
    {
        "capability_id": "todoist.unarchive_project",
        "provider": "todoist",
        "description": "Restore an archived project",
        "parameter_schema": {
            "type": "object",
            "properties": {"project_id": _project_id_prop()},
            "required": ["project_id"],
        },
        "required_scopes": ["data:read_write"],
    },
    _cap(
        "todoist.delete_project",
        "Permanently delete a project with all of its sections and tasks",
        {"project_id": _project_id_prop()},
        ["project_id"],
        scope="project:delete",
        destructive=True,
    ),
    _cap(
        "todoist.list_archived_projects",
        "List projects the user has archived, which list_projects leaves out",
        _paged({}),
    ),
    _cap(
        "todoist.search_projects",
        "Search active projects by name",
        _paged({"query": _query_prop("project")}),
        ["query"],
    ),
    _cap(
        "todoist.get_project_permissions",
        "List project roles and the actions each role can perform",
        {},
    ),
    _cap(
        "todoist.join_project",
        "Join a workspace project the user can see but has not joined",
        {
            "project_id": {
                "type": "string",
                "description": "Workspace project ID from list_workspace_projects",
            }
        },
        ["project_id"],
        scope="data:read_write",
    ),
    # ---- Sections ----------------------------------------------------------
    {
        "capability_id": "todoist.list_sections",
        "provider": "todoist",
        "description": "List sections (optionally scoped to a project)",
        "parameter_schema": {
            "type": "object",
            "properties": _all_paged(
                {
                    "project_id": _project_id_prop(),
                    "workspace_id": _workspace_id_prop(),
                }
            ),
        },
        "required_scopes": ["data:read"],
    },
    {
        "capability_id": "todoist.get_section",
        "provider": "todoist",
        "description": "Get a section",
        "parameter_schema": {
            "type": "object",
            "properties": {"section_id": _section_id_prop()},
            "required": ["section_id"],
        },
        "required_scopes": ["data:read"],
    },
    {
        "capability_id": "todoist.create_section",
        "provider": "todoist",
        "description": "Create a section in a project",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {"type": "string"},
                "project_id": _project_id_prop(),
                "order": {"type": "integer"},
                "description": {
                    "type": "string",
                    "description": "Section description",
                },
            },
            "required": ["name", "project_id"],
        },
        "required_scopes": ["data:read_write"],
    },
    {
        "capability_id": "todoist.update_section",
        "provider": "todoist",
        "description": "Rename, reorder, collapse, or describe a section",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "section_id": _section_id_prop(),
                "name": {"type": "string", "description": "New section name"},
                "section_order": {
                    "type": "integer",
                    "description": "New position of the section in its project",
                },
                "is_collapsed": {
                    "type": "boolean",
                    "description": "Whether the section is collapsed",
                },
                "description": {
                    "type": "string",
                    "description": "New section description",
                },
            },
            "required": ["section_id"],
        },
        "required_scopes": ["data:read_write"],
    },
    _cap(
        "todoist.delete_section",
        "Permanently delete a section and all of its tasks",
        {"project_id": _project_id_prop(), "section_id": _section_id_prop()},
        ["section_id"],
        scope="data:delete",
        destructive=True,
    ),
    _cap(
        "todoist.archive_section",
        "Archive a section so it leaves the project view; unarchive_section restores it",
        {"project_id": _project_id_prop(), "section_id": _section_id_prop()},
        ["section_id"],
        scope="data:read_write",
    ),
    _cap(
        "todoist.unarchive_section",
        "Restore an archived section",
        {"section_id": {"type": "string", "description": "Archived section ID"}},
        ["section_id"],
        scope="data:read_write",
    ),
    _cap(
        "todoist.search_sections",
        "Search active sections by name, optionally within a project or workspace",
        _paged(
            {
                "query": _query_prop("section"),
                "project_id": _project_id_prop(),
                "workspace_id": _workspace_id_prop(),
            }
        ),
        ["query"],
    ),
    # ---- Collaborators -----------------------------------------------------
    {
        "capability_id": "todoist.list_collaborators",
        "provider": "todoist",
        "description": "List collaborators on a shared project",
        "parameter_schema": {
            "type": "object",
            "properties": _all_paged({"project_id": _project_id_prop()}),
            "required": ["project_id"],
        },
        "required_scopes": ["data:read"],
    },
    # ---- Tasks -------------------------------------------------------------
    {
        "capability_id": "todoist.list_tasks",
        "provider": "todoist",
        "description": (
            "List active (non-completed) tasks, optionally filtered by "
            "project, section, label, or Todoist filter query"
        ),
        "parameter_schema": {
            "type": "object",
            "properties": _all_paged(
                {
                    "project_id": _project_id_prop(),
                    "section_id": _section_id_prop(),
                    "parent_id": _task_id_prop(
                        "Parent task ID to list only its subtasks"
                    ),
                    "label": _label_name_prop(),
                    "filter": {
                        "type": "string",
                        "description": (
                            "Todoist filter query (e.g. 'today', 'overdue', "
                            "'p1 & @work'). See Todoist filter docs."
                        ),
                    },
                    "lang": {"type": "string"},
                    "ids": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "Specific task IDs to fetch",
                    },
                }
            ),
        },
        "required_scopes": ["data:read"],
    },
    {
        "capability_id": "todoist.get_task",
        "provider": "todoist",
        "description": "Get detailed information about a specific task",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "task_id": {"type": "string", "description": "The task ID"},
            },
            "required": ["task_id"],
        },
        "required_scopes": ["data:read"],
    },
    _cap(
        "todoist.list_completed_tasks",
        "List completed tasks in a date range, by completion date or by due date",
        _paged(
            {
                "since": {
                    "type": "string",
                    "description": "Range start as an ISO 8601 datetime, e.g. 2026-10-01T00:00:00Z",
                },
                "until": {
                    "type": "string",
                    "description": "Range end as an ISO 8601 datetime; max 3 months (6 weeks by due date)",
                },
                "by": {
                    "type": "string",
                    "enum": ["completion_date", "due_date"],
                    "default": "completion_date",
                    "description": "Which date the since/until range applies to",
                },
                "workspace_id": _workspace_id_prop(),
                "project_id": _project_id_prop(),
                "section_id": _section_id_prop(),
                "parent_id": _task_id_prop(
                    "Parent task ID to list its completed subtasks"
                ),
                "filter_query": {
                    "type": "string",
                    "description": "Todoist filter query to narrow results, e.g. '@work'",
                },
                "filter_lang": {
                    "type": "string",
                    "description": "Language code of filter_query, e.g. 'en'",
                },
            }
        ),
        ["since", "until"],
    ),
    _cap(
        "todoist.get_productivity_stats",
        "Get completion counts, karma, and goal progress for the user",
        {},
    ),
    # ---- Labels ------------------------------------------------------------
    {
        "capability_id": "todoist.list_labels",
        "provider": "todoist",
        "description": "List all personal labels",
        "parameter_schema": {"type": "object", "properties": _all_paged({})},
        "required_scopes": ["data:read"],
    },
    {
        "capability_id": "todoist.create_label",
        "provider": "todoist",
        "description": "Create a personal label",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {"type": "string"},
                "order": {"type": "integer"},
                "color": {"type": "string"},
                "is_favorite": {"type": "boolean"},
            },
            "required": ["name"],
        },
        "required_scopes": ["data:read_write"],
    },
    {
        "capability_id": "todoist.update_label",
        "provider": "todoist",
        "description": "Update a label",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "label_id": {"type": "string"},
                "name": {"type": "string"},
                "order": {"type": "integer"},
                "color": {"type": "string"},
                "is_favorite": {"type": "boolean"},
            },
            "required": ["label_id"],
        },
        "required_scopes": ["data:read_write"],
    },
    _cap(
        "todoist.get_label",
        "Get a personal label's name, color, sidebar order, and favorite flag",
        {"label_id": _label_id_prop()},
        ["label_id"],
    ),
    _cap(
        "todoist.delete_label",
        "Delete a personal label and remove it from all tasks",
        {"label_id": _label_id_prop()},
        ["label_id"],
        scope="data:delete",
        destructive=True,
    ),
    _cap(
        "todoist.search_labels",
        "Search personal labels by name",
        _paged({"query": _query_prop("label")}),
        ["query"],
    ),
    _cap(
        "todoist.list_shared_labels",
        "List shared label names used on active tasks",
        _all_paged(
            {
                "omit_personal": {
                    "type": "boolean",
                    "description": "Leave out names that match one of the user's personal labels",
                }
            }
        ),
    ),
    _cap(
        "todoist.rename_shared_label",
        "Rename a shared label on all active tasks",
        {
            "name": {
                "type": "string",
                "description": "Current shared label name from list_shared_labels",
                "x-enum-from": "todoist.list_shared_labels",
                "x-enum-value-path": "$.labels[*]",
                "x-enum-label-path": "$.labels[*]",
            },
            "new_name": {"type": "string", "description": "New shared label name"},
        },
        ["name", "new_name"],
        scope="data:read_write",
    ),
    _cap(
        "todoist.remove_shared_label",
        "Remove a shared label from all active tasks",
        {
            "name": {
                "type": "string",
                "description": "Shared label name from list_shared_labels",
                "x-enum-from": "todoist.list_shared_labels",
                "x-enum-value-path": "$.labels[*]",
                "x-enum-label-path": "$.labels[*]",
            },
        },
        ["name"],
        scope="data:read_write",
        destructive=True,
    ),
    # ---- Task writes -------------------------------------------------------
    {
        "capability_id": "todoist.create_task",
        "provider": "todoist",
        "description": "Create a new task",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "content": {"type": "string"},
                "description": {"type": "string"},
                "project_id": _project_id_prop(),
                "section_id": _section_id_prop(),
                "parent_id": {"type": "string"},
                "order": {"type": "integer"},
                "labels": {
                    "type": "array",
                    "items": _label_name_prop(),
                },
                "priority": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 4,
                    "description": "1 (normal) through 4 (urgent)",
                },
                "due_string": {"type": "string"},
                "due_date": {"type": "string"},
                "due_datetime": {"type": "string"},
                "due_lang": {"type": "string"},
                "assignee_id": _assignee_id_prop(),
                "duration": {"type": "integer"},
                "duration_unit": {"type": "string", "enum": ["minute", "day"]},
                "deadline_date": {
                    "type": "string",
                    "description": "Deadline date in YYYY-MM-DD format",
                },
            },
            "required": ["content"],
        },
        "required_scopes": ["data:read_write"],
    },
    _cap(
        "todoist.quick_add_task",
        "Create a task from Quick Add text that parses dates, #project, @label, and p1-p4",
        {
            "text": {
                "type": "string",
                "description": "Quick Add text, e.g. 'Call mom tomorrow 5pm #Personal @phone p1'",
            },
            "note": {
                "type": "string",
                "description": "Comment to attach to the created task",
            },
            "reminder": {
                "type": "string",
                "description": "Reminder time in natural language, e.g. 'tomorrow 4pm'",
            },
            "auto_reminder": {
                "type": "boolean",
                "description": "Add the user's default reminder when the task has a due time",
            },
            "meta": {
                "type": "boolean",
                "description": "Include details of how the text was parsed in the response",
            },
        },
        ["text"],
        scope="data:read_write",
    ),
    {
        "capability_id": "todoist.update_task",
        "provider": "todoist",
        "description": "Update fields on an existing task. Requires at least one updatable field.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "task_id": {"type": "string"},
                "content": {"type": "string"},
                "description": {"type": "string"},
                "labels": {"type": "array", "items": _label_name_prop()},
                "priority": {"type": "integer", "minimum": 1, "maximum": 4},
                "due_string": {"type": "string"},
                "due_date": {"type": "string"},
                "due_datetime": {"type": "string"},
                "due_lang": {"type": "string"},
                "assignee_id": {"type": "string"},
                "duration": {"type": "integer"},
                "duration_unit": {"type": "string", "enum": ["minute", "day"]},
                "deadline_date": {
                    "type": "string",
                    "description": "Deadline date in YYYY-MM-DD format",
                },
                "child_order": {
                    "type": "integer",
                    "description": "New position of the task among its siblings",
                },
                "is_collapsed": {
                    "type": "boolean",
                    "description": "Whether the task's subtasks are collapsed",
                },
                "day_order": {
                    "type": "integer",
                    "description": "New position of the task in the Today and Upcoming views",
                },
            },
            "required": ["task_id"],
        },
        "required_scopes": ["data:read_write"],
    },
    _cap(
        "todoist.move_task",
        "Move a task to another project, section, or parent task",
        {
            "task_id": _task_id_prop(),
            "project_id": {
                **_project_id_prop(),
                "description": "Destination project ID; set exactly one destination",
            },
            "section_id": {
                **_section_id_prop(),
                "description": "Destination section ID; set exactly one destination",
            },
            "parent_id": _task_id_prop(
                "Destination parent task ID; set exactly one destination"
            ),
        },
        ["task_id"],
        scope="data:read_write",
    ),
    {
        "capability_id": "todoist.complete_task",
        "provider": "todoist",
        "description": (
            "Mark a task as completed. For recurring tasks this advances to "
            "the next occurrence."
        ),
        "parameter_schema": {
            "type": "object",
            "properties": {
                "task_id": {"type": "string"},
                "date_completed": {
                    "type": "string",
                    "description": (
                        "Backdated completion time, RFC 3339 UTC; refused for recurring tasks"
                    ),
                },
            },
            "required": ["task_id"],
        },
        "required_scopes": ["data:read_write"],
    },
    {
        "capability_id": "todoist.reopen_task",
        "provider": "todoist",
        "description": "Reopen a completed task",
        "parameter_schema": {
            "type": "object",
            "properties": {"task_id": {"type": "string"}},
            "required": ["task_id"],
        },
        "required_scopes": ["data:read_write"],
    },
    _cap(
        "todoist.delete_task",
        "Permanently delete a task and all of its subtasks",
        {"task_id": _task_id_prop()},
        ["task_id"],
        scope="data:delete",
        destructive=True,
    ),
    # ---- Comments ----------------------------------------------------------
    {
        "capability_id": "todoist.list_comments",
        "provider": "todoist",
        "description": "List comments on a task or project",
        "parameter_schema": {
            "type": "object",
            "properties": _all_paged(
                {
                    "task_id": {"type": "string"},
                    "project_id": _project_id_prop(),
                }
            ),
        },
        "required_scopes": ["data:read"],
    },
    {
        "capability_id": "todoist.get_comment",
        "provider": "todoist",
        "description": "Get a single comment",
        "parameter_schema": {
            "type": "object",
            "properties": {"comment_id": {"type": "string"}},
            "required": ["comment_id"],
        },
        "required_scopes": ["data:read"],
    },
    {
        "capability_id": "todoist.create_comment",
        "provider": "todoist",
        "description": "Add a comment to a task or project",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "task_id": {"type": "string"},
                "project_id": _project_id_prop(),
                "content": {"type": "string"},
                "attachment": {
                    "type": "object",
                    "description": "The upload object returned by upload_file",
                },
                "uids_to_notify": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Collaborator user IDs from list_collaborators to notify",
                },
            },
            "required": ["content"],
        },
        "required_scopes": ["data:read_write"],
    },
    {
        "capability_id": "todoist.update_comment",
        "provider": "todoist",
        "description": "Edit a comment body",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "comment_id": {"type": "string"},
                "content": {"type": "string"},
            },
            "required": ["comment_id", "content"],
        },
        "required_scopes": ["data:read_write"],
    },
    _cap(
        "todoist.delete_comment",
        "Permanently delete a comment",
        {"comment_id": _comment_id_prop()},
        ["comment_id"],
        scope="data:delete",
        destructive=True,
    ),
    _cap(
        "todoist.add_comment_reaction",
        "Add the user's emoji reaction to a comment",
        {
            "comment_id": _comment_id_prop(),
            "reaction": {"type": "string", "description": "Reaction emoji, e.g. 👍"},
        },
        ["comment_id", "reaction"],
        scope="data:read_write",
    ),
    _cap(
        "todoist.remove_comment_reaction",
        "Remove the user's emoji reaction from a comment",
        {
            "comment_id": _comment_id_prop(),
            "reaction": {
                "type": "string",
                "description": "Reaction emoji to remove, as shown in the comment's reactions",
            },
        },
        ["comment_id", "reaction"],
        scope="data:read_write",
    ),
    # ---- Reminders ---------------------------------------------------------
    _cap(
        "todoist.list_reminders",
        "List active time-based reminders, optionally for one task",
        _all_paged({"task_id": _task_id_prop("Task ID to list only its reminders")}),
    ),
    _cap(
        "todoist.get_reminder",
        "Get a time-based reminder",
        {"reminder_id": _reminder_id_prop()},
        ["reminder_id"],
    ),
    _cap(
        "todoist.create_reminder",
        "Add a reminder to a task, relative to its due time or at a fixed time",
        {
            "task_id": _task_id_prop(),
            "reminder_type": {
                "type": "string",
                "enum": ["relative", "absolute"],
                "description": "relative uses minute_offset, absolute uses due",
            },
            "minute_offset": {
                "type": "integer",
                "description": "Minutes before the task's due time (relative reminders)",
            },
            "due": {
                "type": "object",
                "description": "Due object with date or string, plus optional lang and timezone",
                "properties": {
                    "date": {"type": "string"},
                    "string": {"type": "string"},
                    "lang": {"type": "string"},
                    "timezone": {"type": "string"},
                },
            },
            "service": {
                "type": "string",
                "enum": ["email", "push"],
                "description": "How the reminder is delivered",
            },
            "is_urgent": {
                "type": "boolean",
                "description": "Trigger an alarm-style notification on mobile",
            },
            "notify_uid": {
                "type": "string",
                "description": "Collaborator user ID from list_collaborators to remind",
            },
        },
        ["task_id"],
        scope="data:read_write",
    ),
    _cap(
        "todoist.update_reminder",
        "Update a time-based reminder",
        {
            "reminder_id": _reminder_id_prop(),
            "minute_offset": {
                "type": "integer",
                "description": "Minutes before the task's due time (relative reminders)",
            },
            "due": {
                "type": "object",
                "description": "Due object with date or string, plus optional lang and timezone",
            },
            "service": {
                "type": "string",
                "enum": ["email", "push"],
                "description": "How the reminder is delivered",
            },
            "is_urgent": {
                "type": "boolean",
                "description": "Trigger an alarm-style notification on mobile",
            },
            "notify_uid": {
                "type": "string",
                "description": "Collaborator user ID from list_collaborators to remind",
            },
        },
        ["reminder_id"],
        scope="data:read_write",
    ),
    _cap(
        "todoist.delete_reminder",
        "Delete a time-based reminder",
        {"reminder_id": _reminder_id_prop()},
        ["reminder_id"],
        scope="data:delete",
        destructive=True,
    ),
    _cap(
        "todoist.list_location_reminders",
        "List active location reminders, optionally for one task",
        _all_paged({"task_id": _task_id_prop("Task ID to list only its reminders")}),
    ),
    _cap(
        "todoist.get_location_reminder",
        "Get a location reminder's place name, coordinates, radius, and trigger",
        {"reminder_id": _location_reminder_id_prop()},
        ["reminder_id"],
    ),
    _cap(
        "todoist.create_location_reminder",
        "Add a reminder that fires when arriving at or leaving a place",
        {
            "task_id": _task_id_prop(),
            "name": {"type": "string", "description": "Name of the place, e.g. Office"},
            "loc_lat": {"type": "string", "description": "Latitude, e.g. 52.5200"},
            "loc_long": {"type": "string", "description": "Longitude, e.g. 13.4050"},
            "loc_trigger": {
                "type": "string",
                "enum": ["on_enter", "on_leave"],
                "description": "Fire on arriving at or on leaving the place",
            },
            "radius": {
                "type": "integer",
                "minimum": 1,
                "maximum": 255,
                "description": "Radius in meters (default 100)",
            },
            "notify_uid": {
                "type": "string",
                "description": "Collaborator user ID from list_collaborators to remind",
            },
        },
        ["task_id", "name", "loc_lat", "loc_long", "loc_trigger"],
        scope="data:read_write",
    ),
    _cap(
        "todoist.update_location_reminder",
        "Change a location reminder's place, radius, trigger, or who it notifies",
        {
            "reminder_id": _location_reminder_id_prop(),
            "name": {"type": "string", "description": "Name of the place"},
            "loc_lat": {"type": "string", "description": "Latitude"},
            "loc_long": {"type": "string", "description": "Longitude"},
            "loc_trigger": {
                "type": "string",
                "enum": ["on_enter", "on_leave"],
                "description": "Fire on arriving at or on leaving the place",
            },
            "radius": {
                "type": "integer",
                "minimum": 1,
                "maximum": 255,
                "description": "Radius in meters",
            },
            "notify_uid": {
                "type": "string",
                "description": "Collaborator user ID from list_collaborators to remind",
            },
        },
        ["reminder_id"],
        scope="data:read_write",
    ),
    _cap(
        "todoist.delete_location_reminder",
        "Delete a location reminder so it no longer fires for its task",
        {"reminder_id": _location_reminder_id_prop()},
        ["reminder_id"],
        scope="data:delete",
        destructive=True,
    ),
    # ---- User and account --------------------------------------------------
    _cap(
        "todoist.get_user",
        "Get the authenticated user's profile, plan, and settings",
        {},
    ),
    _cap(
        "todoist.update_notification_setting",
        "Turn one notification type on or off for email or push",
        {
            "notification_type": {
                "type": "string",
                "enum": _NOTIFICATION_TYPES,
                "description": "Notification type to change",
            },
            "service": {
                "type": "string",
                "enum": ["email", "push"],
                "description": "Delivery channel to change",
            },
            "dont_notify": {
                "type": "boolean",
                "description": "true turns the notification off, false turns it on",
            },
        },
        ["notification_type", "service"],
        scope="data:read_write",
    ),
    _cap(
        "todoist.list_activities",
        "List activity log events such as added, updated, and completed items",
        _paged(
            {
                "object_type": {
                    "type": "string",
                    "enum": ["project", "item", "note", "section"],
                    "description": "Only events for this object type (item means task, note means comment)",
                },
                "object_id": {
                    "type": "string",
                    "description": "Only events for this object ID; requires object_type",
                },
                "parent_project_id": {
                    **_project_id_prop(),
                    "description": "Only events for objects inside this project",
                },
                "parent_item_id": _task_id_prop(
                    "Only events for subtasks and comments of this task"
                ),
                "include_parent_object": {
                    "type": "boolean",
                    "description": "Also include events for the parent object",
                },
                "include_child_objects": {
                    "type": "boolean",
                    "description": "Also include events for child objects",
                },
                "initiator_id": {
                    "type": "string",
                    "description": "Only events by this collaborator user ID",
                },
                "event_type": {
                    "type": "string",
                    "description": "Only this event type, e.g. added, updated, completed, deleted",
                },
                "object_event_types": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Object and event pairs like 'item:completed' or 'note:'",
                },
                "workspace_id": _workspace_id_prop(),
                "annotate_notes": {
                    "type": "boolean",
                    "description": "Add comment details to comment events",
                },
                "annotate_parents": {
                    "type": "boolean",
                    "description": "Add parent object details to events",
                },
                "date_from": {
                    "type": "string",
                    "description": "Earliest event time as an ISO 8601 datetime",
                },
                "date_to": {
                    "type": "string",
                    "description": "Latest event time as an ISO 8601 datetime",
                },
            }
        ),
    ),
    _cap(
        "todoist.list_backups",
        "List the daily backup archives Todoist keeps for the account",
        {},
        scope="backups:read",
    ),
    _cap(
        "todoist.download_backup",
        "Download one backup archive from list_backups as base64; limit 2 MB",
        {
            "file": {
                "type": "string",
                "description": "File name after file= in a list_backups url, e.g. 1234.zip",
            }
        },
        ["file"],
        scope="data:read_write",
    ),
    _cap(
        "todoist.delete_filter",
        "Delete a personal saved filter",
        {"filter_id": _filter_id_prop()},
        ["filter_id"],
        scope="data:delete",
        destructive=True,
    ),
    _cap(
        "todoist.translate_ids",
        "Translate object IDs between the old v2 format and the current format",
        {
            "object_type": {
                "type": "string",
                "enum": [
                    "sections",
                    "tasks",
                    "comments",
                    "reminders",
                    "location_reminders",
                    "projects",
                ],
                "description": "Kind of object the IDs belong to",
            },
            "ids": {
                "type": "array",
                "items": {"type": "string"},
                "minItems": 1,
                "description": "IDs to translate, from stored records or old integrations",
            },
        },
        ["object_type", "ids"],
    ),
    _cap(
        "todoist.get_object_email",
        "Get or create the email address that adds tasks or comments to an object",
        {
            "obj_type": {
                "type": "string",
                "enum": ["project", "project_comments", "task"],
                "description": "project adds tasks, project_comments and task add comments",
            },
            "obj_id": {
                "type": "string",
                "description": "Project ID from list_projects or task ID from list_tasks",
            },
        },
        ["obj_type", "obj_id"],
        scope="data:read_write",
    ),
    _cap(
        "todoist.disable_object_email",
        "Turn off the email address for a project or task",
        {
            "obj_type": {
                "type": "string",
                "enum": ["project", "project_comments", "task"],
                "description": "Kind of object the email belongs to",
            },
            "obj_id": {
                "type": "string",
                "description": "Project ID from list_projects or task ID from list_tasks",
            },
        },
        ["obj_type", "obj_id"],
        scope="data:read_write",
        destructive=True,
    ),
    _cap(
        "todoist.upload_file",
        "Upload a file to Todoist so it can be attached to a comment",
        {
            "file": {
                "type": "string",
                "description": "Base64-encoded file contents; keep files small",
            },
            "file_name": {
                "type": "string",
                "description": "File name shown on the attachment, e.g. notes.pdf",
            },
            "content_type": {
                "type": "string",
                "description": "MIME type of the file, e.g. application/pdf",
            },
            "project_id": {
                **_project_id_prop(),
                "description": "Project the file is for; applies its workspace upload limits",
            },
        },
        ["file", "file_name"],
        scope="data:read_write",
    ),
    _cap(
        "todoist.delete_upload",
        "Delete a file the user uploaded as a comment attachment",
        {
            "file_url": {
                "type": "string",
                "description": "file_url from a comment's file_attachment",
            }
        },
        ["file_url"],
        scope="data:delete",
        destructive=True,
    ),
    # ---- Templates ---------------------------------------------------------
    _cap(
        "todoist.export_project_template_url",
        "Export a project as a template and get a download URL for the CSV",
        {
            "project_id": _project_id_prop(),
            "use_relative_dates": {
                "type": "boolean",
                "description": "Write due dates relative to today instead of fixed dates",
            },
        },
        ["project_id"],
    ),
    _cap(
        "todoist.import_template_into_project",
        "Import a saved Todoist template into an existing project",
        {
            "project_id": _project_id_prop(),
            "template_id": {
                "type": "string",
                "description": "Template ID from the Todoist template gallery",
            },
            "locale": {
                "type": "string",
                "description": "Locale for template text, e.g. en",
            },
        },
        ["project_id", "template_id"],
        scope="data:read_write",
    ),
    _cap(
        "todoist.export_project_template_file",
        "Export a project as template CSV text that can be imported again",
        {
            "project_id": _project_id_prop(),
            "use_relative_dates": {
                "type": "boolean",
                "description": "Write due dates relative to today instead of fixed dates",
            },
        },
        ["project_id"],
    ),
    _cap(
        "todoist.import_template_file_into_project",
        "Add the sections and tasks from template CSV to an existing project",
        {"project_id": _project_id_prop(), "template_csv": _template_csv_prop()},
        ["project_id", "template_csv"],
        scope="data:read_write",
    ),
    _cap(
        "todoist.create_project_from_template_file",
        "Create a new project filled with the sections and tasks from template CSV",
        {
            "name": {"type": "string", "description": "Name of the new project"},
            "workspace_id": {
                **_workspace_id_prop(),
                "description": "Workspace from list_workspaces; omit for a personal project",
            },
            "template_csv": _template_csv_prop(),
        },
        ["name", "template_csv"],
        scope="data:read_write",
    ),
    _cap(
        "todoist.list_templates",
        "Browse or search curated, personal, and workspace templates",
        _paged(
            {
                "template_type": _template_type_prop("list"),
                "template_source": {
                    "type": "string",
                    "enum": ["todoist", "user", "workspace", "all"],
                    "description": "todoist is the curated gallery (default); user and workspace are saved",
                },
                "locale": _locale_prop(),
                "query": {
                    "type": "string",
                    "description": "Text to match against template text and categories",
                },
                "category_id": {
                    "type": "string",
                    "description": "Category slug from list_template_categories",
                },
                "ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "maxItems": 100,
                    "description": "Look up these template IDs instead of filtering",
                },
            }
        ),
    ),
    _cap(
        "todoist.get_template",
        "Get one template's name, descriptions, images, and categories",
        {"template_id": _template_id_prop(), "locale": _locale_prop()},
        ["template_id"],
    ),
    _cap(
        "todoist.preview_template",
        "Preview the projects, sections, and tasks a template would create",
        {
            "template_id": _template_id_prop(),
            "locale": _locale_prop(),
            "for_workspace": {
                "type": "boolean",
                "description": "Preview a setup template as workspace projects and folders",
            },
            "resolve_dates": _resolve_dates_prop(),
        },
        ["template_id"],
    ),
    _cap(
        "todoist.use_template",
        "Create a project, or a full setup of projects, from a template",
        {"template_id": _template_id_prop(), **_template_destination_props()},
        ["template_id"],
        scope="data:read_write",
    ),
    _cap(
        "todoist.list_template_categories",
        "List the categories of the curated template gallery",
        {"template_type": _template_type_prop("categorize"), "locale": _locale_prop()},
    ),
    _cap(
        "todoist.preview_project_as_template",
        "Preview a project as a template graph without saving anything",
        {"project_id": _project_id_prop(), "resolve_dates": _resolve_dates_prop()},
        ["project_id"],
    ),
    _cap(
        "todoist.generate_template_description",
        "Have Todoist AI write a description for a project or saved template",
        {
            "project_id": {
                **_project_id_prop(),
                "description": "Project to describe; set this or template_id",
            },
            "template_id": {
                "type": "string",
                "description": "UT_ saved template ID to describe; set this or project_id",
            },
            "locale": {
                "type": "string",
                "description": "Language of the description, e.g. en",
            },
        },
        scope="data:read_write",
    ),
    _cap(
        "todoist.create_user_template",
        "Save a project as a reusable personal or workspace template",
        {
            "project_id": {
                **_project_id_prop(),
                "description": "Source project; its content is saved unless content is set",
            },
            "name": {
                "type": "string",
                "maxLength": 255,
                "description": "Template name",
            },
            "description": {
                "type": "string",
                "maxLength": 1000,
                "description": "Template description",
            },
            "color": _template_color_prop(),
            "for_workspace": {
                "type": "boolean",
                "description": "Save as a restricted template in the project's workspace",
            },
            "content": {
                **_template_content_prop(),
                "description": "Template graph to save instead of the project's content",
            },
        },
        ["project_id", "name", "description", "color"],
        scope="data:read_write",
    ),
    _cap(
        "todoist.update_user_template",
        "Change a saved template's details, sharing, or content; new content replaces the old",
        {
            "template_id": {
                "type": "string",
                "description": "UT_ saved template ID from list_templates",
            },
            "name": {"type": "string", "maxLength": 255, "description": "New name"},
            "description": {
                "type": "string",
                "maxLength": 1000,
                "description": "New description",
            },
            "color": _template_color_prop(),
            "workspace_id": {
                **_workspace_id_prop(),
                "description": "Move a personal template into this workspace",
            },
            "shared_with_workspace_members": {
                "type": "boolean",
                "description": "Share with workspace members; only the author can change this",
            },
            "project_id": {
                **_project_id_prop(),
                "description": "Replace the content with this project's; not with content",
            },
            "content": {
                **_template_content_prop(),
                "description": "Replacement template graph; not with project_id",
            },
        },
        ["template_id"],
        scope="data:read_write",
        destructive=True,
    ),
    _cap(
        "todoist.preview_template_csv",
        "Stage template CSV and preview it; pass uploaded_file_name to import_user_template",
        {
            "template_csv": _template_csv_prop(),
            "file_name": {
                "type": "string",
                "description": "CSV file name; it names the previewed project, e.g. Launch.csv",
            },
            "resolve_dates": _resolve_dates_prop(),
        },
        ["template_csv"],
        scope="data:read_write",
    ),
    _cap(
        "todoist.import_user_template",
        "Save template CSV, or a CSV staged by preview_template_csv, as a personal template",
        {
            "name": {
                "type": "string",
                "maxLength": 255,
                "description": "Template name",
            },
            "description": {
                "type": "string",
                "maxLength": 1000,
                "description": "Template description",
            },
            "color": _template_color_prop(),
            "template_csv": {
                **_template_csv_prop(),
                "description": "Template CSV text; set this or uploaded_file_name",
            },
            "uploaded_file_name": {
                "type": "string",
                "description": "uploaded_file_name from preview_template_csv; set this or template_csv",
            },
        },
        ["name", "description", "color"],
        scope="data:read_write",
    ),
    _cap(
        "todoist.create_project_from_template",
        "Create a new project from a project template and return its ID",
        {
            "template_id": _template_id_prop(),
            "name": {
                "type": "string",
                "description": "Project name; omit to use the template name",
            },
            **_template_destination_props(),
        },
        ["template_id"],
        scope="data:read_write",
    ),
    _cap(
        "todoist.create_project_from_csv",
        "Create a new project from template CSV and return the created objects",
        {
            "name": {"type": "string", "description": "Name of the new project"},
            "workspace_id": {
                **_workspace_id_prop(),
                "description": "Workspace from list_workspaces; omit for a personal project",
            },
            "template_csv": _template_csv_prop(),
        },
        ["name", "template_csv"],
        scope="data:read_write",
    ),
    _cap(
        "todoist.apply_template_to_project",
        "Add a template's sections and tasks to an existing project",
        {
            "project_id": _project_id_prop(),
            "template_id": _template_id_prop(),
            "locale": _locale_prop(),
        },
        ["project_id", "template_id"],
        scope="data:read_write",
    ),
    _cap(
        "todoist.import_csv_into_project",
        "Add the sections, tasks, and comments from template CSV to an existing project",
        {"project_id": _project_id_prop(), "template_csv": _template_csv_prop()},
        ["project_id", "template_csv"],
        scope="data:read_write",
    ),
    # ---- Folders -----------------------------------------------------------
    _cap(
        "todoist.list_folders",
        "List project folders in a workspace",
        _all_paged({"workspace_id": _workspace_id_prop()}),
        ["workspace_id"],
    ),
    _cap(
        "todoist.get_folder",
        "Get a workspace folder's name, workspace, and position",
        {"workspace_id": _workspace_id_prop(), "folder_id": _folder_id_prop()},
        ["folder_id"],
    ),
    _cap(
        "todoist.create_folder",
        "Create a project folder in a workspace",
        {
            "workspace_id": _workspace_id_prop(),
            "name": {"type": "string", "description": "Folder name"},
            "default_order": {
                "type": "integer",
                "description": "Default position of the folder for all members",
            },
            "child_order": {
                "type": "integer",
                "description": "Position of the folder for the current user",
            },
        },
        ["workspace_id", "name"],
        scope="data:read_write",
    ),
    _cap(
        "todoist.update_folder",
        "Rename or reorder a workspace folder",
        {
            "workspace_id": _workspace_id_prop(),
            "folder_id": _folder_id_prop(),
            "name": {"type": "string", "description": "New folder name"},
            "default_order": {
                "type": "integer",
                "description": "New default position of the folder",
            },
        },
        ["folder_id"],
        scope="data:read_write",
    ),
    _cap(
        "todoist.delete_folder",
        "Delete a workspace folder; its projects move out of it",
        {"workspace_id": _workspace_id_prop(), "folder_id": _folder_id_prop()},
        ["folder_id"],
        scope="data:delete",
        destructive=True,
    ),
    # ---- Workspaces --------------------------------------------------------
    _cap("todoist.list_workspaces", "List workspaces the user belongs to", {}),
    _cap(
        "todoist.get_workspace",
        "Get a workspace's name, plan, member limits, and sharing settings",
        {"workspace_id": _workspace_id_prop()},
        ["workspace_id"],
    ),
    _cap(
        "todoist.create_workspace",
        "Create a team workspace owned by the user, with optional sharing settings",
        {
            "name": {"type": "string", "description": "Workspace name"},
            "description": {"type": "string", "description": "Workspace description"},
            "is_link_sharing_enabled": {
                "type": "boolean",
                "description": "Allow joining with the workspace invite link",
            },
            "is_guest_allowed": {
                "type": "boolean",
                "description": "Allow guests in workspace projects",
            },
            "domain_name": {
                "type": "string",
                "description": "Company email domain, e.g. example.com",
            },
            "domain_discovery": {
                "type": "boolean",
                "description": "Let users with a matching email domain find the workspace",
            },
            "restrict_email_domains": {
                "type": "boolean",
                "description": "Only allow invites to addresses in domain_name",
            },
        },
        ["name"],
        scope="data:read_write",
    ),
    _cap(
        "todoist.update_workspace",
        "Update workspace name, description, and sharing settings",
        {
            "workspace_id": _workspace_id_prop(),
            "name": {"type": "string", "description": "New workspace name"},
            "description": {
                "type": "string",
                "description": "New workspace description",
            },
            "is_link_sharing_enabled": {
                "type": "boolean",
                "description": "Allow joining with the workspace invite link",
            },
            "is_guest_allowed": {
                "type": "boolean",
                "description": "Allow guests in workspace projects",
            },
            "domain_name": {
                "type": "string",
                "description": "Company email domain, e.g. example.com",
            },
            "domain_discovery": {
                "type": "boolean",
                "description": "Let users with a matching email domain find the workspace",
            },
            "restrict_email_domains": {
                "type": "boolean",
                "description": "Only allow invites to addresses in domain_name",
            },
            "is_collapsed": {
                "type": "boolean",
                "description": "Whether the workspace is collapsed in the user's sidebar",
            },
        },
        ["workspace_id"],
        scope="data:read_write",
    ),
    _cap(
        "todoist.update_workspace_logo",
        "Upload a new workspace logo image, or remove the current logo",
        {
            "workspace_id": _workspace_id_prop(),
            "file": {
                "type": "string",
                "description": "Base64-encoded logo image; use instead of delete",
            },
            "file_name": {
                "type": "string",
                "description": "Image file name, e.g. logo.png; required with file",
            },
            "content_type": {
                "type": "string",
                "description": "Image MIME type, e.g. image/png",
            },
            "delete": {
                "type": "boolean",
                "description": "true removes the logo; use instead of file",
            },
        },
        ["workspace_id"],
        scope="data:read_write",
        destructive=True,
    ),
    _cap(
        "todoist.delete_workspace",
        "Permanently delete a workspace and its projects",
        {"workspace_id": _workspace_id_prop()},
        ["workspace_id"],
        scope="data:delete",
        destructive=True,
    ),
    _cap(
        "todoist.get_workspace_plan_details",
        "Get a workspace's plan, member count, and project limits",
        {"workspace_id": _workspace_id_prop()},
        ["workspace_id"],
    ),
    _cap(
        "todoist.list_workspace_users",
        "List members of one workspace, or of all the user's workspaces",
        _paged(
            {
                "workspace_id": _workspace_id_prop(),
                "sort": {
                    "type": "string",
                    "enum": ["id", "name"],
                    "description": "Sort by user ID, or by name (name needs workspace_id)",
                },
            }
        ),
    ),
    _cap(
        "todoist.update_workspace_user_role",
        "Change a member's role in a workspace",
        {
            "workspace_id": _workspace_id_prop(),
            "user_id": {
                "type": "integer",
                "description": "Member user ID from list_workspace_users",
            },
            "role": {
                "type": "string",
                "enum": _WORKSPACE_ROLES,
                "description": "New role for the member",
            },
        },
        ["workspace_id", "user_id", "role"],
        scope="data:read_write",
    ),
    _cap(
        "todoist.remove_workspace_user",
        "Remove a member from a workspace",
        {
            "workspace_id": _workspace_id_prop(),
            "user_id": {
                "type": "integer",
                "description": "Member user ID from list_workspace_users",
            },
        },
        ["workspace_id", "user_id"],
        scope="data:read_write",
        destructive=True,
    ),
    _cap(
        "todoist.list_workspace_projects",
        "List active or archived projects in a workspace, including unjoined ones",
        _paged(
            {
                "workspace_id": _workspace_id_prop(),
                "state": {
                    "type": "string",
                    "enum": ["active", "archived"],
                    "default": "active",
                    "description": "Which projects to list",
                },
            }
        ),
        ["workspace_id"],
    ),
    _cap(
        "todoist.list_workspace_invitations",
        "List pending invitations to a workspace",
        {"workspace_id": _workspace_id_prop()},
        ["workspace_id"],
    ),
    _cap(
        "todoist.list_workspace_invited_emails",
        "List only the email addresses with a pending invitation to a workspace",
        {"workspace_id": _workspace_id_prop()},
        ["workspace_id"],
    ),
    _cap(
        "todoist.invite_workspace_users",
        "Invite people to a workspace by email",
        {
            "workspace_id": _workspace_id_prop(),
            "email_list": {
                "type": "array",
                "items": {"type": "string", "format": "email"},
                "minItems": 1,
                "description": "Email addresses to invite",
            },
            "role": {
                "type": "string",
                "enum": _WORKSPACE_ROLES,
                "description": "Role the invited people get (default MEMBER)",
            },
        },
        ["workspace_id", "email_list"],
        scope="data:read_write",
    ),
    _cap(
        "todoist.delete_workspace_invitation",
        "Cancel a pending workspace invitation (admins only)",
        {
            "workspace_id": _workspace_id_prop(),
            "user_email": {
                "type": "string",
                "format": "email",
                "description": "Invited email from list_workspace_invitations",
            },
        },
        ["workspace_id", "user_email"],
        scope="data:read_write",
        destructive=True,
    ),
    _cap(
        "todoist.accept_workspace_invitation",
        "Accept an invitation to join a workspace",
        {
            "invite_code": {
                "type": "string",
                "description": "Invite code from the invitation email or notification",
            }
        },
        ["invite_code"],
        scope="data:read_write",
    ),
    _cap(
        "todoist.reject_workspace_invitation",
        "Decline an invitation to join a workspace",
        {
            "invite_code": {
                "type": "string",
                "description": "Invite code from the invitation email or notification",
            }
        },
        ["invite_code"],
        scope="data:read_write",
        destructive=True,
    ),
    _cap(
        "todoist.join_workspace",
        "Join a workspace with an invite link code or by matching email domain",
        {
            "invite_code": {
                "type": "string",
                "description": "Invite code from a workspace invite link; or set workspace_id",
            },
            "workspace_id": {
                "type": "integer",
                "description": "Workspace ID to join by verified email domain; or set invite_code",
            },
        },
        scope="data:read_write",
    ),
    # ---- Saved filters -----------------------------------------------------
    _cap("todoist.list_filters", "List the user's personal saved filters", {}),
    _cap(
        "todoist.create_filter",
        "Create a personal saved filter from a Todoist filter query",
        {
            "name": {
                "type": "string",
                "description": "Filter name shown in the sidebar",
            },
            "query": _filter_query_prop(),
            **_filter_props(),
        },
        ["name", "query"],
        scope="data:read_write",
    ),
    _cap(
        "todoist.update_filter",
        "Change a personal saved filter's name, query, color, or order",
        {
            "filter_id": _filter_id_prop(),
            "name": {"type": "string", "description": "New filter name"},
            "query": _filter_query_prop(),
            **_filter_props(),
        },
        ["filter_id"],
        scope="data:read_write",
    ),
    _cap(
        "todoist.list_workspace_filters",
        "List team filters shared in the user's workspaces",
        {
            "workspace_id": {
                **_workspace_id_prop(),
                "description": "Only filters in this workspace from list_workspaces",
            }
        },
    ),
    _cap(
        "todoist.create_workspace_filter",
        "Create a team filter that every workspace member can use",
        {
            "workspace_id": _workspace_id_prop(),
            "name": {
                "type": "string",
                "description": "Filter name shown in the sidebar",
            },
            "query": _filter_query_prop(),
            "description": _filter_props()["description"],
            "color": _filter_props()["color"],
            "item_order": _filter_props()["item_order"],
            "order_key": _filter_props()["order_key"],
        },
        ["workspace_id", "name", "query"],
        scope="data:read_write",
    ),
    _cap(
        "todoist.update_workspace_filter",
        "Change a team filter's name, query, color, or order",
        {
            "workspace_filter_id": _workspace_filter_id_prop(),
            "name": {"type": "string", "description": "New filter name"},
            "query": _filter_query_prop(),
            **_filter_props(),
        },
        ["workspace_filter_id"],
        scope="data:read_write",
    ),
    _cap(
        "todoist.delete_workspace_filter",
        "Delete a team filter for every workspace member",
        {"workspace_filter_id": _workspace_filter_id_prop()},
        ["workspace_filter_id"],
        scope="data:delete",
        destructive=True,
    ),
    # ---- View options ------------------------------------------------------
    _cap(
        "todoist.list_view_options",
        "List the user's saved view settings such as grouping, sorting, and layout",
        {},
    ),
    _cap(
        "todoist.set_view_option",
        "Save how one view groups, sorts, filters, and lays out tasks for the user",
        {
            "view_type": _view_type_prop(),
            "object_id": _view_object_id_prop(),
            **_view_option_props(),
            "deadline": {
                "type": "string",
                "description": "Deadline filter query for this view, e.g. 'deadline: today'",
            },
        },
        ["view_type"],
        scope="data:read_write",
    ),
    _cap(
        "todoist.delete_view_option",
        "Reset one view back to the default grouping, sorting, and layout",
        {"view_type": _view_type_prop(), "object_id": _view_object_id_prop()},
        ["view_type"],
        scope="data:delete",
        destructive=True,
    ),
    _cap(
        "todoist.list_project_view_defaults",
        "List each project's default view settings for all its members",
        {
            "project_id": {
                **_project_id_prop(),
                "description": "Only defaults for this project from list_projects",
            }
        },
    ),
    _cap(
        "todoist.set_project_view_defaults",
        "Set a project's default view for all members (project admins only)",
        {"project_id": _project_id_prop(), **_project_view_default_props()},
        ["project_id"],
        scope="data:read_write",
    ),
    # ---- User settings -----------------------------------------------------
    _cap(
        "todoist.get_user_settings",
        "Get the user's reminder delivery and completion sound settings",
        {},
    ),
    _cap(
        "todoist.update_user_settings",
        "Change where reminders are delivered and whether completion sounds play",
        {
            "reminder_push": {
                "type": "boolean",
                "description": "Send reminders as push notifications",
            },
            "reminder_desktop": {
                "type": "boolean",
                "description": "Show reminders in the desktop apps",
            },
            "reminder_email": {
                "type": "boolean",
                "description": "Send reminders by email",
            },
            "completed_sound_desktop": {
                "type": "boolean",
                "description": "Play a sound when a task is completed on desktop",
            },
            "completed_sound_mobile": {
                "type": "boolean",
                "description": "Play a sound when a task is completed on mobile",
            },
        },
        scope="data:read_write",
    ),
    _cap(
        "todoist.update_user",
        "Change the user's name, time zone, start page, and date preferences",
        {
            "full_name": {"type": "string", "description": "Display name"},
            "timezone": {
                "type": "string",
                "description": "IANA time zone name, e.g. Europe/Lisbon",
            },
            "start_page": {
                "type": "string",
                "description": "Default view: inbox, teaminbox, today, next7days, or project?id=...",
            },
            "start_day": _weekday_prop("First day of the week"),
            "next_week": _weekday_prop("Day that 'next week' postpones tasks to"),
            "weekend_start_day": _weekday_prop(
                "Day the 'Weekend' shortcut schedules for"
            ),
            "time_format": {
                "type": "integer",
                "enum": [0, 1],
                "description": "0 for 24-hour time (13:00), 1 for 12-hour time (1:00pm)",
            },
            "date_format": {
                "type": "integer",
                "enum": [0, 1],
                "description": "0 for DD-MM-YYYY, 1 for MM-DD-YYYY",
            },
            "sort_order": {
                "type": "integer",
                "enum": [0, 1],
                "description": "0 shows oldest dates first, 1 shows oldest dates last",
            },
            "auto_reminder": {
                "type": "integer",
                "minimum": 0,
                "description": "Minutes before a timed due date to add a default reminder",
            },
            "theme": {
                "type": "integer",
                "minimum": 0,
                "maximum": 10,
                "description": "App theme number from 0 to 10",
            },
        },
        scope="data:read_write",
    ),
    _cap(
        "todoist.update_karma_goals",
        "Set daily and weekly task goals, days off, and vacation mode",
        {
            "daily_goal": {
                "type": "integer",
                "minimum": 0,
                "description": "Tasks to complete per day",
            },
            "weekly_goal": {
                "type": "integer",
                "minimum": 0,
                "description": "Tasks to complete per week",
            },
            "ignore_days": {
                "type": "array",
                "items": {"type": "integer", "minimum": 1, "maximum": 7},
                "description": "Weekdays that do not count toward goals, 1 is Monday",
            },
            "vacation_mode": {
                "type": "boolean",
                "description": "Pause goal streaks while on vacation",
            },
            "karma_disabled": {
                "type": "boolean",
                "description": "Turn off karma and goal tracking",
            },
        },
        scope="data:read_write",
    ),
    _cap(
        "todoist.get_user_plan_limits",
        "Get the feature limits of the user's current and next Todoist plan",
        {},
    ),
    _cap(
        "todoist.list_completed_info",
        "Count completed tasks in each project, section, and parent task",
        {},
    ),
    # ---- Live notifications ------------------------------------------------
    _cap(
        "todoist.list_live_notifications",
        "List in-app notifications such as shares, assignments, and comments",
        {
            "unread_only": {
                "type": "boolean",
                "description": "Return only notifications the user has not read",
            }
        },
    ),
    _cap(
        "todoist.mark_notifications_read",
        "Mark in-app notifications as read",
        {"notification_ids": _notification_ids_prop()},
        ["notification_ids"],
        scope="data:read_write",
    ),
    _cap(
        "todoist.mark_all_notifications_read",
        "Mark every in-app notification as read",
        {},
        scope="data:read_write",
    ),
    _cap(
        "todoist.mark_notifications_unread",
        "Mark in-app notifications as unread",
        {"notification_ids": _notification_ids_prop()},
        ["notification_ids"],
        scope="data:read_write",
    ),
    _cap(
        "todoist.set_notifications_last_read",
        "Set the last-read notification, the last_read_id that list_live_notifications returns",
        {
            "notification_id": {
                "type": "string",
                "description": "Notification ID from list_live_notifications",
            }
        },
        ["notification_id"],
        scope="data:read_write",
    ),
    # ---- Project sharing ---------------------------------------------------
    _cap(
        "todoist.list_collaborator_states",
        "List collaborators across shared projects with their invited or active state",
        {
            "project_id": {
                **_project_id_prop(),
                "description": "Only states for this project from list_projects",
            }
        },
    ),
    _cap(
        "todoist.share_project",
        "Invite someone by email to collaborate on a project",
        {
            "project_id": _project_id_prop(),
            "email": {"type": "string", "description": "Email address to invite"},
            "role": {
                **_project_role_prop(),
                "description": "Role in a workspace project; defaults to the project's default role",
            },
        },
        ["project_id", "email"],
        scope="data:read_write",
    ),
    _cap(
        "todoist.remove_project_collaborator",
        "Remove a collaborator from a shared project",
        {
            "project_id": _project_id_prop(),
            "email": {
                "type": "string",
                "description": "Collaborator email from list_collaborators",
            },
        },
        ["project_id", "email"],
        scope="data:read_write",
        destructive=True,
    ),
    _cap(
        "todoist.accept_project_invitation",
        "Accept an invitation to a shared project",
        {"notification_id": _invitation_notification_prop()},
        ["notification_id"],
        scope="data:read_write",
    ),
    _cap(
        "todoist.reject_project_invitation",
        "Decline an invitation to a shared project",
        {"notification_id": _invitation_notification_prop()},
        ["notification_id"],
        scope="data:read_write",
        destructive=True,
    ),
    _cap(
        "todoist.delete_project_invitation",
        "Cancel a project invitation the user sent",
        {
            "invitation_id": {
                "type": "string",
                "description": "invitation_id from a notification in list_live_notifications",
            }
        },
        ["invitation_id"],
        scope="data:read_write",
        destructive=True,
    ),
    _cap(
        "todoist.change_project_role",
        "Change a collaborator's role in a workspace project",
        {
            "project_id": _project_id_prop(),
            "user_id": {
                "type": "string",
                "description": "Collaborator user ID from list_collaborators",
            },
            "role": _project_role_prop(),
        },
        ["project_id", "user_id", "role"],
        scope="data:read_write",
    ),
    # ---- Project moves and ordering ----------------------------------------
    _cap(
        "todoist.move_project",
        "Nest a project under another project, or move it back to the top level",
        {
            "project_id": _project_id_prop(),
            "parent_id": {
                **_project_id_prop(),
                "description": "New parent project from list_projects; omit to move to the top level",
            },
        },
        ["project_id"],
        scope="data:read_write",
    ),
    _cap(
        "todoist.move_project_to_workspace",
        "Move a personal project and its subprojects into a workspace",
        {
            "project_id": _project_id_prop(),
            "workspace_id": _workspace_id_prop(),
            "is_invite_only": {
                "type": "boolean",
                "description": "true limits access to invited members only",
            },
            "folder_id": {
                **_folder_id_prop(),
                "description": "Workspace folder from list_folders to place the project in",
            },
        },
        ["project_id", "workspace_id"],
        scope="data:read_write",
    ),
    _cap(
        "todoist.move_project_to_personal",
        "Move a workspace project back to the user's personal projects",
        {"project_id": _project_id_prop()},
        ["project_id"],
        scope="data:read_write",
    ),
    _cap(
        "todoist.leave_project",
        "Leave a shared project so it no longer appears for the user",
        {"project_id": _project_id_prop()},
        ["project_id"],
        scope="data:read_write",
        destructive=True,
    ),
    _cap(
        "todoist.move_section",
        "Move a section and its tasks to another project",
        {
            "section_id": {
                "type": "string",
                "description": "Section ID from list_sections",
            },
            "project_id": {
                **_project_id_prop(),
                "description": "Destination project from list_projects",
            },
        },
        ["section_id", "project_id"],
        scope="data:read_write",
    ),
    # ---- Task ordering and completion --------------------------------------
    _cap(
        "todoist.complete_recurring_task",
        "Complete one occurrence of a recurring task and move it to its next date",
        {
            "task_id": _task_id_prop(),
            "due_string": {
                "type": "string",
                "description": "New recurring due date in plain words, e.g. 'every monday'",
            },
            "due_date": {
                "type": "string",
                "description": "Next occurrence date as YYYY-MM-DD",
            },
            "due_lang": {
                "type": "string",
                "description": "Two-letter language code for due_string, e.g. en",
            },
            "reset_subtasks": {
                "type": "boolean",
                "description": "Reopen completed subtasks for the next occurrence",
            },
        },
        ["task_id"],
        scope="data:read_write",
    ),
    _cap(
        "todoist.list_user_item_orders",
        "List where the user placed tasks in the Today view",
        {},
    ),
    _cap(
        "todoist.update_user_item_order",
        "Place a task in the user's Today view order, or clear its placement",
        {
            "task_id": _task_id_prop(),
            "order_key": {
                "type": "string",
                "description": "Fractional order key, compared with keys from list_user_item_orders",
            },
            "clear": {
                "type": "boolean",
                "description": "true removes the task's placement; use instead of order_key",
            },
        },
        ["task_id"],
        scope="data:read_write",
    ),
    # ---- Workspace extras --------------------------------------------------
    _cap(
        "todoist.leave_workspace",
        "Leave a workspace the user belongs to",
        {"workspace_id": _workspace_id_prop()},
        ["workspace_id"],
        scope="data:read_write",
        destructive=True,
    ),
    _cap(
        "todoist.resend_workspace_invitation",
        "Send a pending workspace invitation email again",
        {
            "workspace_id": _workspace_id_prop(),
            "email": {
                "type": "string",
                "description": "Invited email from list_workspace_invitations",
            },
        },
        ["workspace_id", "email"],
        scope="data:read_write",
    ),
    _cap(
        "todoist.update_workspace_sidebar_preference",
        "Choose how a workspace's projects are sorted in the user's sidebar",
        {
            "workspace_id": _workspace_id_prop(),
            "sidebar_preference": {
                "type": "string",
                "enum": ["MANUAL", "A_TO_Z", "Z_TO_A"],
                "description": "MANUAL keeps the set order, A_TO_Z or Z_TO_A sorts by name",
            },
        },
        ["workspace_id", "sidebar_preference"],
        scope="data:read_write",
    ),
    _cap(
        "todoist.set_workspace_default_order",
        "Set the default order of projects and folders for all workspace members",
        {
            "workspace_id": _workspace_id_prop(),
            "projects": _order_list_prop(
                "Project ID from list_workspace_projects",
                "default_order",
                "New default position in the workspace",
            ),
            "folders": _order_list_prop(
                "Folder ID from list_folders",
                "default_order",
                "New default position in the workspace",
            ),
        },
        ["workspace_id"],
        scope="data:read_write",
    ),
    # ---- Locations ---------------------------------------------------------
    _cap(
        "todoist.list_locations",
        "List places the user saved for location reminders",
        {},
    ),
    _cap(
        "todoist.clear_locations",
        "Clear the user's list of saved reminder places",
        {},
        scope="data:delete",
        destructive=True,
    ),
    # ---- Billing (read-only) -----------------------------------------------
    _cap(
        "todoist.get_usage_billing_state",
        "Get the user's usage credit balance and whether usage is allowed",
        {"product": _billing_product_prop()},
    ),
    _cap(
        "todoist.get_usage_billing_summary",
        "Total the user's settled usage and its cost over a time window",
        {
            "product": _billing_product_prop(),
            "category": {
                "type": "string",
                "description": "Count one kind of work only, e.g. automation_run",
            },
            "since": {
                "type": "string",
                "description": "Window start, inclusive, as an ISO 8601 datetime (UTC if no offset)",
            },
            "until": {
                "type": "string",
                "description": "Window end, exclusive, as an ISO 8601 datetime (UTC if no offset)",
            },
            "group_by": {
                "type": "string",
                "enum": ["automation"],
                "description": "Split the total per automation; use with category automation_run",
            },
        },
    ),
    _cap(
        "todoist.list_usage_billing_history",
        "List the user's usage-billing ledger entries, newest first",
        _paged(
            {
                "product": _billing_product_prop(),
                "types": {
                    "type": "array",
                    "items": {
                        "type": "string",
                        "enum": [
                            "usage_settled",
                            "top_up",
                            "adjustment",
                            "void",
                            "expiry",
                            "chargeback",
                        ],
                    },
                    "description": "Entry types to list; omit for all",
                },
            }
        ),
    ),
    _cap(
        "todoist.get_subscription_info",
        "Get the user's plan, subscription status, and renewal date",
        {},
    ),
]

from annotations import ANNOTATIONS
from constellation_connector import annotations as _annotations

CAPABILITIES = _annotations.apply(CAPABILITIES, ANNOTATIONS)
