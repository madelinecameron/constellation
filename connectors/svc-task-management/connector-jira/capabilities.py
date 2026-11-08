"""Jira Cloud connector capability declarations."""


def _project_id_or_key_prop():
    return {
        "type": "string",
        "description": "Jira project ID or key (e.g. 'PROJ' or '10001')",
        "x-enum-from": "jira.list_projects",
        "x-enum-value-path": "$.projects[*].key",
        "x-enum-label-path": "$.projects[*].name",
    }


def _issue_type_prop():
    return {
        "type": "string",
        "description": "Issue type name (e.g. 'Task', 'Story', 'Bug') or numeric ID.",
        "x-enum-from": "jira.list_issue_types",
        "x-enum-from-args": {"project_id_or_key": "$param:project_id_or_key"},
        "x-enum-value-path": "$.issue_types[*].name",
        "x-enum-label-path": "$.issue_types[*].name",
        "x-enum-depends-on": ["project_id_or_key"],
    }


def _transition_id_prop():
    return {
        "type": "string",
        "description": "Workflow transition ID for this issue.",
        "x-enum-from": "jira.list_transitions",
        "x-enum-from-args": {"issue_id_or_key": "$param:issue_id_or_key"},
        "x-enum-value-path": "$.transitions[*].id",
        "x-enum-label-path": "$.transitions[*].name",
        "x-enum-depends-on": ["issue_id_or_key"],
    }


def _account_id_prop():
    return {
        "type": "string",
        "description": "Atlassian accountId of a user",
        "x-enum-from": "jira.search_users",
        "x-enum-value-path": "$.users[*].accountId",
        "x-enum-label-path": "$.users[*].displayName",
    }


def _label_prop():
    return {
        "type": "string",
        "description": "Jira label name",
        "x-enum-from": "jira.list_labels",
        "x-enum-value-path": "$.labels[*]",
        "x-enum-label-path": "$.labels[*]",
    }


def _priority_prop():
    return {
        "type": "string",
        "description": "Priority name (e.g. 'Highest', 'Medium', 'Low')",
        "x-enum-from": "jira.list_priorities",
        "x-enum-value-path": "$.priorities[*].name",
        "x-enum-label-path": "$.priorities[*].name",
    }


def _link_type_name_prop():
    return {
        "type": "string",
        "description": "Issue link type name",
        "x-enum-from": "jira.list_issue_link_types",
        "x-enum-value-path": "$.issue_link_types[*].name",
        "x-enum-label-path": "$.issue_link_types[*].name",
    }


def _issue_prop():
    return {
        "type": "string",
        "description": "Issue ID or key such as PROJ-123, from search_issues or get_issue.",
    }


def _board_id_prop():
    return {
        "type": "integer",
        "description": "Board ID, from list_boards.",
        "x-enum-from": "jira.list_boards",
        "x-enum-value-path": "$.boards[*].id",
        "x-enum-label-path": "$.boards[*].name",
    }


def _filter_id_prop():
    return {
        "type": "string",
        "description": "Saved filter ID, from search_filters.",
        "x-enum-from": "jira.search_filters",
        "x-enum-value-path": "$.filters[*].id",
        "x-enum-label-path": "$.filters[*].name",
    }


def _dashboard_id_prop():
    return {
        "type": "string",
        "description": "Dashboard ID, from list_dashboards.",
        "x-enum-from": "jira.list_dashboards",
        "x-enum-value-path": "$.dashboards[*].id",
        "x-enum-label-path": "$.dashboards[*].name",
    }


def _group_id_prop():
    return {
        "type": "string",
        "description": "Group ID, from find_groups.",
        "x-enum-from": "jira.find_groups",
        "x-enum-value-path": "$.groups[*].groupId",
        "x-enum-label-path": "$.groups[*].name",
    }


def _bulk_issue_item():
    return {
        "type": "object",
        "properties": {
            "project_id_or_key": _project_id_or_key_prop(),
            "issue_type": _issue_type_prop(),
            "summary": {"type": "string", "description": "Issue summary."},
            "description": {
                "type": "string",
                "description": "Issue description as plain text or an ADF doc.",
            },
            "assignee_account_id": _account_id_prop(),
            "reporter_account_id": _account_id_prop(),
            "priority": _priority_prop(),
            "labels": {"type": "array", "items": _label_prop()},
            "parent_key": {
                "type": "string",
                "description": "Parent issue key for subtasks or child issues.",
            },
            "due_date": {"type": "string", "description": "Due date as YYYY-MM-DD."},
            "custom_fields": {
                "type": "object",
                "description": "Extra fields keyed by field ID, e.g. customfield_10010.",
            },
        },
        "required": ["project_id_or_key", "summary", "issue_type"],
    }


_WEBHOOK_EVENTS = [
    "jira:issue_created",
    "jira:issue_updated",
    "jira:issue_deleted",
    "comment_created",
    "comment_updated",
    "comment_deleted",
    "issue_property_set",
    "issue_property_deleted",
    "sprint_created",
    "sprint_updated",
    "sprint_closed",
    "sprint_deleted",
    "sprint_started",
    "jira:version_released",
    "jira:version_unreleased",
    "jira:version_created",
    "jira:version_moved",
    "jira:version_updated",
    "jira:version_merged",
    "jira:version_deleted",
]


def _share_permission_item():
    return {
        "type": "object",
        "properties": {
            "type": {
                "type": "string",
                "enum": [
                    "global",
                    "loggedin",
                    "authenticated",
                    "group",
                    "project",
                    "projectRole",
                    "user",
                ],
                "description": "Who the grant covers.",
            },
            "project_id": {
                "type": "string",
                "description": "Project ID for project or projectRole grants, from list_projects.",
            },
            "project_role_id": {
                "type": "integer",
                "description": "Project role ID for projectRole grants, from list_project_roles.",
            },
            "group_id": {
                "type": "string",
                "description": "Group ID for group grants, from find_groups.",
            },
            "account_id": {
                "type": "string",
                "description": "Account ID for user grants, from search_users.",
            },
        },
        "required": ["type"],
    }


_START_AT_PROP = {
    "type": "integer",
    "minimum": 0,
    "default": 0,
    "description": "Index of the first result, or next_start_at from the previous page.",
}


_MAX_RESULTS_PROP = {
    "type": "integer",
    "minimum": 1,
    "maximum": 100,
    "default": 50,
    "description": "Maximum number of results per page (Jira caps at 100)",
}


def _max_results_prop(default: int, maximum: int) -> dict:
    return {
        "type": "integer",
        "minimum": 1,
        "maximum": maximum,
        "default": default,
        "description": f"Maximum number of results per page (Jira caps at {maximum})",
    }


_SCOPE_OPTIONS = [
    {
        "scope": "read:jira-work",
        "label": "Read issues, projects, comments, worklogs, attachments, filters, dashboards, permissions, webhooks",
        "capabilities": [
            "jira.list_accessible_resources",
            "jira.list_projects",
            "jira.get_project",
            "jira.list_project_components",
            "jira.list_project_versions",
            "jira.search_issues",
            "jira.get_issue",
            "jira.list_transitions",
            "jira.list_issue_types",
            "jira.list_priorities",
            "jira.list_statuses",
            "jira.list_issue_link_types",
            "jira.list_fields",
            "jira.list_labels",
            "jira.list_comments",
            "jira.get_comment",
            "jira.list_worklogs",
            "jira.list_watchers",
            "jira.list_attachments",
            "jira.get_create_issue_types",
            "jira.get_create_fields",
            "jira.get_edit_meta",
            "jira.list_changelogs",
            "jira.list_changelogs_by_ids",
            "jira.bulk_fetch_changelogs",
            "jira.bulk_fetch_issues",
            "jira.count_issues",
            "jira.get_issue_picker_suggestions",
            "jira.match_issues_jql",
            "jira.get_watching_status",
            "jira.get_votes",
            "jira.list_remote_links",
            "jira.get_remote_link",
            "jira.get_issue_link",
            "jira.get_issue_link_type",
            "jira.list_issue_property_keys",
            "jira.get_issue_property",
            "jira.list_comment_property_keys",
            "jira.get_comment_property",
            "jira.list_worklog_property_keys",
            "jira.get_worklog_property",
            "jira.get_attachment",
            "jira.get_attachment_content",
            "jira.get_attachment_thumbnail",
            "jira.get_attachment_settings",
            "jira.list_attachment_archive_entries",
            "jira.get_comments_by_ids",
            "jira.get_worklog",
            "jira.list_updated_worklogs",
            "jira.list_deleted_worklogs",
            "jira.get_worklogs_by_ids",
            "jira.get_bulk_transitions",
            "jira.get_bulk_editable_fields",
            "jira.get_bulk_operation_progress",
            "jira.get_task",
            "jira.get_jql_autocomplete_data",
            "jira.get_jql_field_suggestions",
            "jira.parse_jql",
            "jira.evaluate_jira_expression",
            "jira.analyse_jira_expressions",
            "jira.get_my_permissions",
            "jira.list_permitted_projects",
            "jira.check_permissions",
            "jira.get_server_info",
            "jira.list_webhooks",
            "jira.register_webhooks",
            "jira.delete_webhooks",
            "jira.refresh_webhooks",
            "jira.list_failed_webhooks",
            "jira.list_recent_projects",
            "jira.get_project_hierarchy",
            "jira.list_project_features",
            "jira.list_project_property_keys",
            "jira.get_project_property",
            "jira.list_project_avatars",
            "jira.get_project_notification_scheme",
            "jira.validate_project_key",
            "jira.get_valid_project_key",
            "jira.get_valid_project_name",
            "jira.list_project_categories",
            "jira.get_project_category",
            "jira.list_project_types",
            "jira.get_project_type",
            "jira.list_project_roles",
            "jira.get_project_role",
            "jira.search_project_components",
            "jira.get_component",
            "jira.get_component_issue_count",
            "jira.search_project_versions",
            "jira.get_version",
            "jira.get_version_issue_counts",
            "jira.list_version_related_work",
            "jira.list_all_issue_types",
            "jira.get_issue_type",
            "jira.list_alternative_issue_types",
            "jira.get_priority",
            "jira.search_resolutions",
            "jira.get_resolution",
            "jira.get_status",
            "jira.list_status_categories",
            "jira.get_status_category",
            "jira.search_fields",
            "jira.find_users_and_groups",
            "jira.search_filters",
            "jira.get_filter",
            "jira.list_favourite_filters",
            "jira.list_my_filters",
            "jira.get_filter_columns",
            "jira.list_filter_share_permissions",
            "jira.get_filter_share_permission",
            "jira.get_default_share_scope",
            "jira.list_dashboards",
            "jira.search_dashboards",
            "jira.get_dashboard",
            "jira.list_available_gadgets",
            "jira.list_dashboard_gadgets",
            "jira.add_dashboard_gadget",
            "jira.list_dashboard_item_property_keys",
            "jira.get_dashboard_item_property",
            "jira.list_field_project_associations",
            "jira.list_project_fields",
            "jira.get_custom_field_option",
            "jira.list_permission_schemes",
            "jira.get_permission_scheme",
            "jira.list_permission_scheme_grants",
            "jira.get_permission_scheme_grant",
            "jira.get_project_permission_scheme",
            "jira.get_project_issue_security_scheme",
            "jira.list_project_security_levels",
            "jira.list_issue_types_for_project",
            "jira.list_issue_type_property_keys",
            "jira.get_issue_type_property",
            "jira.list_classification_levels",
            "jira.get_project_classification_config",
            "jira.get_project_default_classification",
            "jira.get_accessible_project_type",
            "jira.find_components_for_projects",
            "jira.list_plans",
            "jira.get_plan",
            "jira.list_plan_teams",
            "jira.get_plan_atlassian_team",
            "jira.get_plan_only_team",
            "jira.export_archived_issues",
            "jira.get_issue_limit_report",
            "jira.get_issue_adf_limit_report",
        ],
        "default": True,
    },
    {
        "scope": "read:jira-user",
        "label": "Read users (search and self)",
        "capabilities": [
            "jira.get_myself",
            "jira.search_users",
            "jira.evaluate_jira_expression",
            "jira.analyse_jira_expressions",
            "jira.get_jira_configuration",
            "jira.get_user",
            "jira.bulk_get_users",
            "jira.list_users",
            "jira.find_assignable_users",
            "jira.find_bulk_assignable_users",
            "jira.find_users_for_picker",
            "jira.find_users_by_query",
            "jira.find_users_with_permissions",
            "jira.find_users_with_browse_permission",
            "jira.list_user_groups",
            "jira.get_user_default_columns",
            "jira.list_user_property_keys",
            "jira.get_user_property",
            "jira.find_groups",
            "jira.bulk_get_groups",
            "jira.list_all_users_default",
            "jira.find_user_keys_by_query",
            "jira.get_account_ids_for_users",
            "jira.convert_jql_user_identifiers",
        ],
        "default": True,
    },
    {
        "scope": "write:jira-work",
        "label": "Edit issues, comments, worklogs, links, attachments, votes, properties, filters, dashboards",
        "capabilities": [
            "jira.create_issue",
            "jira.update_issue",
            "jira.delete_issue",
            "jira.assign_issue",
            "jira.transition_issue",
            "jira.add_comment",
            "jira.update_comment",
            "jira.delete_comment",
            "jira.add_watcher",
            "jira.remove_watcher",
            "jira.create_worklog",
            "jira.update_worklog",
            "jira.delete_worklog",
            "jira.create_issue_link",
            "jira.delete_issue_link",
            "jira.add_attachment",
            "jira.delete_attachment",
            "jira.bulk_create_issues",
            "jira.notify_issue",
            "jira.archive_issues",
            "jira.unarchive_issues",
            "jira.add_vote",
            "jira.remove_vote",
            "jira.create_remote_link",
            "jira.update_remote_link",
            "jira.delete_remote_link",
            "jira.set_issue_property",
            "jira.delete_issue_property",
            "jira.set_comment_property",
            "jira.delete_comment_property",
            "jira.set_worklog_property",
            "jira.delete_worklog_property",
            "jira.bulk_edit_issues",
            "jira.bulk_transition_issues",
            "jira.bulk_watch_issues",
            "jira.bulk_unwatch_issues",
            "jira.bulk_delete_issues",
            "jira.cancel_task",
            "jira.create_version_related_work",
            "jira.update_version_related_work",
            "jira.delete_version_related_work",
            "jira.set_user_property",
            "jira.delete_user_property",
            "jira.create_filter",
            "jira.update_filter",
            "jira.delete_filter",
            "jira.add_filter_favourite",
            "jira.remove_filter_favourite",
            "jira.set_filter_columns",
            "jira.reset_filter_columns",
            "jira.change_filter_owner",
            "jira.add_filter_share_permission",
            "jira.delete_filter_share_permission",
            "jira.set_default_share_scope",
            "jira.create_dashboard",
            "jira.update_dashboard",
            "jira.copy_dashboard",
            "jira.delete_dashboard",
            "jira.add_dashboard_gadget",
            "jira.update_dashboard_gadget",
            "jira.remove_dashboard_gadget",
            "jira.set_dashboard_item_property",
            "jira.delete_dashboard_item_property",
            "jira.create_plan",
            "jira.update_plan",
            "jira.archive_plan",
            "jira.trash_plan",
            "jira.duplicate_plan",
            "jira.add_atlassian_team_to_plan",
            "jira.update_plan_atlassian_team",
            "jira.remove_atlassian_team_from_plan",
            "jira.create_plan_only_team",
            "jira.update_plan_only_team",
            "jira.delete_plan_only_team",
            "jira.archive_issues_by_jql",
            "jira.bulk_delete_worklogs",
            "jira.bulk_move_worklogs",
            "jira.bulk_set_issues_properties",
            "jira.bulk_set_issue_properties_by_issue",
            "jira.bulk_set_issue_property",
            "jira.bulk_delete_issue_property",
            "jira.bulk_move_issues",
            "jira.bulk_edit_dashboards",
            "jira.start_agent_sessions_batch",
            "jira.start_agent_sessions_uniform",
        ],
        "default": False,
    },
    {
        "scope": "manage:jira-configuration",
        "label": "Administer Jira: fields, screens, schemes, workflows, statuses, roles, users",
        "capabilities": [
            "jira.create_issue_link_type",
            "jira.update_issue_link_type",
            "jira.delete_issue_link_type",
            "jira.get_time_tracking_settings",
            "jira.create_project",
            "jira.delete_project",
            "jira.restore_project",
            "jira.add_project_role_actors",
            "jira.search_priorities",
            "jira.search_statuses",
            "jira.list_group_members",
            "jira.create_group",
            "jira.delete_group",
            "jira.add_user_to_group",
            "jira.remove_user_from_group",
            "jira.get_my_preference",
            "jira.set_my_preference",
            "jira.delete_my_preference",
            "jira.get_my_locale",
            "jira.list_audit_records",
            "jira.list_application_roles",
            "jira.get_application_role",
            "jira.create_custom_field",
            "jira.update_custom_field",
            "jira.delete_custom_field",
            "jira.trash_custom_field",
            "jira.restore_custom_field",
            "jira.create_field_associations",
            "jira.remove_field_associations",
            "jira.list_custom_field_contexts",
            "jira.create_custom_field_context",
            "jira.update_custom_field_context",
            "jira.delete_custom_field_context",
            "jira.list_custom_field_context_defaults",
            "jira.set_custom_field_context_defaults",
            "jira.list_custom_field_context_issue_types",
            "jira.list_custom_field_context_projects",
            "jira.find_custom_field_contexts_for_projects",
            "jira.add_custom_field_context_issue_types",
            "jira.remove_custom_field_context_issue_types",
            "jira.assign_custom_field_context_projects",
            "jira.remove_custom_field_context_projects",
            "jira.list_custom_field_options",
            "jira.create_custom_field_options",
            "jira.update_custom_field_options",
            "jira.reorder_custom_field_options",
            "jira.delete_custom_field_option",
            "jira.replace_custom_field_option",
            "jira.list_field_schemes",
            "jira.create_field_scheme",
            "jira.get_field_scheme",
            "jira.update_field_scheme",
            "jira.delete_field_scheme",
            "jira.clone_field_scheme",
            "jira.list_field_scheme_fields",
            "jira.get_field_scheme_field_parameters",
            "jira.list_field_scheme_projects",
            "jira.list_projects_with_field_schemes",
            "jira.update_field_scheme_fields",
            "jira.remove_field_scheme_fields",
            "jira.update_field_scheme_field_parameters",
            "jira.remove_field_scheme_field_parameters",
            "jira.assign_field_scheme_projects",
            "jira.get_issue_navigator_default_columns",
            "jira.set_issue_navigator_default_columns",
            "jira.create_screen_scheme",
            "jira.update_screen_scheme",
            "jira.create_permission_scheme",
            "jira.update_permission_scheme",
            "jira.delete_permission_scheme",
            "jira.create_permission_scheme_grant",
            "jira.delete_permission_scheme_grant",
            "jira.list_notification_schemes",
            "jira.get_notification_scheme",
            "jira.create_notification_scheme",
            "jira.update_notification_scheme",
            "jira.add_notification_scheme_notifications",
            "jira.delete_notification_scheme",
            "jira.remove_notification_scheme_notification",
            "jira.list_notification_scheme_projects",
            "jira.search_issue_security_schemes",
            "jira.create_issue_security_scheme",
            "jira.update_issue_security_scheme",
            "jira.delete_issue_security_scheme",
            "jira.list_issue_security_levels",
            "jira.get_issue_security_level",
            "jira.add_issue_security_levels",
            "jira.update_issue_security_level",
            "jira.remove_issue_security_level",
            "jira.set_default_issue_security_levels",
            "jira.list_issue_security_level_members",
            "jira.list_issue_security_scheme_members",
            "jira.add_issue_security_level_members",
            "jira.remove_issue_security_level_member",
            "jira.list_issue_security_scheme_projects",
            "jira.assign_issue_security_scheme_to_project",
            "jira.list_priority_schemes",
            "jira.create_priority_scheme",
            "jira.update_priority_scheme",
            "jira.delete_priority_scheme",
            "jira.list_priority_scheme_priorities",
            "jira.list_priority_scheme_projects",
            "jira.list_available_priorities_for_scheme",
            "jira.suggest_priority_scheme_mappings",
            "jira.list_issue_type_schemes",
            "jira.create_issue_type_scheme",
            "jira.list_issue_type_scheme_items",
            "jira.list_issue_type_schemes_for_projects",
            "jira.assign_issue_type_scheme_to_project",
            "jira.update_issue_type_scheme",
            "jira.delete_issue_type_scheme",
            "jira.add_issue_types_to_issue_type_scheme",
            "jira.reorder_issue_type_scheme_issue_types",
            "jira.remove_issue_type_from_issue_type_scheme",
            "jira.list_issue_type_screen_schemes",
            "jira.create_issue_type_screen_scheme",
            "jira.list_issue_type_screen_scheme_items",
            "jira.list_issue_type_screen_schemes_for_projects",
            "jira.assign_issue_type_screen_scheme_to_project",
            "jira.update_issue_type_screen_scheme",
            "jira.delete_issue_type_screen_scheme",
            "jira.append_issue_type_screen_scheme_mappings",
            "jira.set_issue_type_screen_scheme_default",
            "jira.remove_issue_type_screen_scheme_mappings",
            "jira.list_issue_type_screen_scheme_projects",
            "jira.search_workflows",
            "jira.bulk_get_workflows",
            "jira.preview_workflows",
            "jira.get_workflow_capabilities",
            "jira.create_workflows",
            "jira.validate_create_workflows",
            "jira.update_workflows",
            "jira.validate_update_workflows",
            "jira.copy_workflow",
            "jira.delete_inactive_workflow",
            "jira.get_default_workflow_editor",
            "jira.list_workflow_history",
            "jira.get_workflow_history_version",
            "jira.list_workflow_project_usages",
            "jira.list_workflow_scheme_usages",
            "jira.list_workflow_issue_type_usages",
            "jira.list_workflow_transition_rules",
            "jira.update_workflow_transition_rules",
            "jira.list_workflow_schemes",
            "jira.get_workflow_scheme",
            "jira.create_workflow_scheme",
            "jira.update_workflow_scheme",
            "jira.delete_workflow_scheme",
            "jira.bulk_get_workflow_schemes",
            "jira.update_workflow_scheme_mappings",
            "jira.get_required_workflow_scheme_mappings",
            "jira.switch_project_workflow_scheme",
            "jira.list_workflow_scheme_project_usages",
            "jira.get_workflow_scheme_default_workflow",
            "jira.set_workflow_scheme_default_workflow",
            "jira.reset_workflow_scheme_default_workflow",
            "jira.get_workflow_scheme_issue_type",
            "jira.set_workflow_scheme_issue_type",
            "jira.delete_workflow_scheme_issue_type",
            "jira.get_workflow_scheme_workflow",
            "jira.set_workflow_scheme_workflow",
            "jira.delete_workflow_scheme_workflow",
            "jira.list_workflow_scheme_project_associations",
            "jira.assign_workflow_scheme_to_project",
            "jira.create_workflow_scheme_draft",
            "jira.get_workflow_scheme_draft",
            "jira.update_workflow_scheme_draft",
            "jira.delete_workflow_scheme_draft",
            "jira.publish_workflow_scheme_draft",
            "jira.get_workflow_scheme_draft_default_workflow",
            "jira.set_workflow_scheme_draft_default_workflow",
            "jira.reset_workflow_scheme_draft_default_workflow",
            "jira.get_workflow_scheme_draft_issue_type",
            "jira.set_workflow_scheme_draft_issue_type",
            "jira.delete_workflow_scheme_draft_issue_type",
            "jira.get_workflow_scheme_draft_workflow",
            "jira.set_workflow_scheme_draft_workflow",
            "jira.delete_workflow_scheme_draft_workflow",
            "jira.get_statuses_by_ids",
            "jira.get_statuses_by_names",
            "jira.create_statuses",
            "jira.update_statuses",
            "jira.delete_statuses",
            "jira.list_status_project_usages",
            "jira.list_status_issue_type_usages",
            "jira.list_status_workflow_usages",
            "jira.create_priority",
            "jira.update_priority",
            "jira.delete_priority",
            "jira.set_default_priority",
            "jira.move_priorities",
            "jira.create_resolution",
            "jira.update_resolution",
            "jira.delete_resolution",
            "jira.set_default_resolution",
            "jira.move_resolutions",
            "jira.create_issue_type",
            "jira.update_issue_type",
            "jira.delete_issue_type",
            "jira.set_issue_type_property",
            "jira.delete_issue_type_property",
            "jira.list_application_properties",
            "jira.list_advanced_settings",
            "jira.set_application_property",
            "jira.get_announcement_banner",
            "jira.set_announcement_banner",
            "jira.list_time_tracking_providers",
            "jira.select_time_tracking_provider",
            "jira.set_time_tracking_settings",
            "jira.get_license",
            "jira.get_approximate_license_count",
            "jira.get_approximate_application_license_count",
            "jira.list_all_permissions",
            "jira.list_events",
            "jira.list_system_avatars",
            "jira.list_avatars",
            "jira.delete_avatar",
            "jira.list_all_project_roles",
            "jira.get_role",
            "jira.create_project_role",
            "jira.update_project_role",
            "jira.replace_project_role",
            "jira.delete_project_role",
            "jira.list_role_default_actors",
            "jira.add_role_default_actors",
            "jira.remove_role_default_actor",
            "jira.create_user",
            "jira.delete_user",
            "jira.set_user_default_columns",
            "jira.reset_user_default_columns",
            "jira.delete_project_async",
            "jira.create_project_from_template",
            "jira.get_live_project_template",
            "jira.save_project_template",
            "jira.edit_project_template",
            "jira.delete_project_template",
            "jira.list_policies",
            "jira.apply_policy_to_projects",
            "jira.remove_policy_from_projects",
            "jira.list_invalid_jql_searches",
            "jira.sanitize_jql",
        ],
        "default": False,
    },
    {
        "scope": "manage:jira-webhook",
        "label": "Register and manage dynamic webhooks",
        "capabilities": [
            "jira.list_webhooks",
            "jira.register_webhooks",
            "jira.delete_webhooks",
            "jira.refresh_webhooks",
            "jira.list_failed_webhooks",
        ],
        "default": False,
    },
    {
        "scope": "manage:jira-project",
        "label": "Manage project settings, components, versions, roles, screens, policies",
        "capabilities": [
            "jira.update_project",
            "jira.archive_project",
            "jira.set_project_feature",
            "jira.set_project_property",
            "jira.delete_project_property",
            "jira.create_project_category",
            "jira.update_project_category",
            "jira.delete_project_category",
            "jira.remove_project_role_actor",
            "jira.create_component",
            "jira.update_component",
            "jira.delete_component",
            "jira.create_version",
            "jira.update_version",
            "jira.delete_version",
            "jira.merge_versions",
            "jira.move_version",
            "jira.list_screens",
            "jira.create_screen",
            "jira.update_screen",
            "jira.delete_screen",
            "jira.list_screens_for_field",
            "jira.add_field_to_default_screen",
            "jira.list_screen_available_fields",
            "jira.list_screen_tabs",
            "jira.bulk_list_screen_tabs",
            "jira.create_screen_tab",
            "jira.rename_screen_tab",
            "jira.delete_screen_tab",
            "jira.move_screen_tab",
            "jira.list_screen_tab_fields",
            "jira.add_screen_tab_field",
            "jira.remove_screen_tab_field",
            "jira.move_screen_tab_field",
            "jira.list_screen_schemes",
            "jira.delete_screen_scheme",
            "jira.assign_project_permission_scheme",
            "jira.list_issue_security_schemes",
            "jira.get_issue_security_scheme",
            "jira.set_project_role_actors",
            "jira.set_project_avatar",
            "jira.delete_project_avatar",
            "jira.set_project_default_classification",
            "jira.remove_project_default_classification",
            "jira.get_project_email",
            "jira.set_project_email",
            "jira.get_project_policy_state",
            "jira.list_project_policy_rules",
            "jira.set_project_policies",
            "jira.validate_project_policies",
        ],
        "default": False,
    },
    {
        "scope": "read:board-scope:jira-software",
        "label": "Read boards, board issues, backlog, versions and reports",
        "capabilities": [
            "jira.list_boards",
            "jira.get_board",
            "jira.list_board_issues",
            "jira.list_backlog_issues",
            "jira.count_board_issues",
            "jira.list_board_versions",
            "jira.list_board_reports",
        ],
        "default": False,
    },
    {
        "scope": "read:project:jira",
        "label": "Read project details used by board reads",
        "capabilities": [
            "jira.list_boards",
            "jira.get_board_configuration",
            "jira.list_board_projects",
            "jira.list_board_projects_full",
        ],
        "default": False,
    },
    {
        "scope": "read:issue-details:jira",
        "label": "Read issue details returned by board, sprint and epic reads",
        "capabilities": [
            "jira.get_board",
            "jira.list_board_issues",
            "jira.list_backlog_issues",
            "jira.count_board_issues",
            "jira.list_board_issues_without_epic",
            "jira.list_board_epic_issues",
            "jira.list_board_sprint_issues",
            "jira.list_sprint_issues",
            "jira.list_epic_issues",
            "jira.list_issues_without_epic",
            "jira.get_issue_estimation",
            "jira.set_issue_estimation",
        ],
        "default": False,
    },
    {
        "scope": "write:board-scope:jira-software",
        "label": "Create boards and move issues to boards and backlogs",
        "capabilities": [
            "jira.create_board",
            "jira.delete_board",
            "jira.move_issues_to_board",
            "jira.move_issues_to_backlog",
        ],
        "default": False,
    },
    {
        "scope": "read:board-scope.admin:jira-software",
        "label": "Read board configuration, features, projects, properties, quick filters",
        "capabilities": [
            "jira.get_board_by_filter",
            "jira.get_board_configuration",
            "jira.list_board_projects",
            "jira.list_board_features",
            "jira.list_board_quick_filters",
            "jira.get_board_quick_filter",
            "jira.list_board_property_keys",
            "jira.get_board_property",
            "jira.list_board_projects_full",
        ],
        "default": False,
    },
    {
        "scope": "read:epic:jira-software",
        "label": "Read epics and their issues",
        "capabilities": [
            "jira.list_board_epics",
            "jira.list_board_issues_without_epic",
            "jira.list_board_epic_issues",
            "jira.get_epic",
            "jira.list_epic_issues",
            "jira.list_issues_without_epic",
        ],
        "default": False,
    },
    {
        "scope": "read:jql:jira",
        "label": "Run JQL for board, sprint and epic issue lists",
        "capabilities": [
            "jira.list_board_issues_without_epic",
            "jira.list_board_epic_issues",
            "jira.list_board_sprint_issues",
            "jira.list_board_quick_filters",
            "jira.get_board_quick_filter",
            "jira.list_sprint_issues",
            "jira.list_epic_issues",
            "jira.list_issues_without_epic",
        ],
        "default": False,
    },
    {
        "scope": "read:sprint:jira-software",
        "label": "Read sprints, sprint issues and sprint properties",
        "capabilities": [
            "jira.list_board_sprints",
            "jira.list_board_sprint_issues",
            "jira.get_sprint",
            "jira.list_sprint_issues",
            "jira.list_sprint_property_keys",
            "jira.get_sprint_property",
        ],
        "default": False,
    },
    {
        "scope": "write:board-scope.admin:jira-software",
        "label": "Toggle board features and set board properties",
        "capabilities": ["jira.toggle_board_feature", "jira.set_board_property"],
        "default": False,
    },
    {
        "scope": "delete:board-scope.admin:jira-software",
        "label": "Delete board properties",
        "capabilities": ["jira.delete_board_property"],
        "default": False,
    },
    {
        "scope": "write:sprint:jira-software",
        "label": "Create, update, start, close and reorder sprints; move issues into sprints",
        "capabilities": [
            "jira.create_sprint",
            "jira.update_sprint",
            "jira.move_issues_to_sprint",
            "jira.swap_sprint",
            "jira.set_sprint_property",
        ],
        "default": False,
    },
    {
        "scope": "delete:sprint:jira-software",
        "label": "Delete sprints and sprint properties",
        "capabilities": ["jira.delete_sprint", "jira.delete_sprint_property"],
        "default": False,
    },
    {
        "scope": "write:epic:jira-software",
        "label": "Update and rank epics; move issues into or out of epics",
        "capabilities": [
            "jira.update_epic",
            "jira.move_issues_to_epic",
            "jira.remove_issues_from_epic",
            "jira.rank_epic",
        ],
        "default": False,
    },
    {
        "scope": "write:issue:jira-software",
        "label": "Rank issues and set estimates",
        "capabilities": ["jira.rank_issues", "jira.set_issue_estimation"],
        "default": False,
    },
    {
        "scope": "read:issue:jira-software",
        "label": "Read agile issue details and estimates",
        "capabilities": ["jira.get_agile_issue", "jira.get_issue_estimation"],
        "default": False,
    },
]


CAPABILITIES = [
    # ---- Auth / discovery --------------------------------------------------
    {
        "capability_id": "jira.get_myself",
        "provider": "jira",
        "description": "Authenticated user (Basic verify probe)",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["read:jira-user"],
        "scope_options": _SCOPE_OPTIONS,
    },
    {
        "capability_id": "jira.list_accessible_resources",
        "provider": "jira",
        "description": "List Atlassian cloud sites the token can reach (OAuth verify)",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
    },
    # ---- Projects ----------------------------------------------------------
    {
        "capability_id": "jira.list_projects",
        "provider": "jira",
        "description": "List browseable projects (query/order_by/start_at)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "query": {"type": "string"},
                "order_by": {"type": "string"},
                "start_at": {"type": "integer", "minimum": 0, "default": 0},
                "max_results": _MAX_RESULTS_PROP,
            },
        },
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.get_project",
        "provider": "jira",
        "description": "Get detailed information about a project",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id_or_key": _project_id_or_key_prop(),
                "expand": {"type": "array", "items": {"type": "string"}},
            },
            "required": ["project_id_or_key"],
        },
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.list_project_components",
        "provider": "jira",
        "description": "List components in a project",
        "parameter_schema": {
            "type": "object",
            "properties": {"project_id_or_key": _project_id_or_key_prop()},
            "required": ["project_id_or_key"],
        },
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.list_project_versions",
        "provider": "jira",
        "description": "List versions (releases) in a project",
        "parameter_schema": {
            "type": "object",
            "properties": {"project_id_or_key": _project_id_or_key_prop()},
            "required": ["project_id_or_key"],
        },
        "required_scopes": ["read:jira-work"],
    },
    # ---- Issues (read) -----------------------------------------------------
    {
        "capability_id": "jira.search_issues",
        "provider": "jira",
        "description": "Search for issues using a JQL query.",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "jql": {"type": "string"},
                "fields": {"type": "array", "items": {"type": "string"}},
                "expand": {"type": "array", "items": {"type": "string"}},
                "next_page_token": {"type": "string"},
                "max_results": _MAX_RESULTS_PROP,
            },
            "required": ["jql"],
        },
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.get_issue",
        "provider": "jira",
        "description": "Get a single issue by ID or key (e.g. PROJ-123)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "issue_id_or_key": {"type": "string"},
                "fields": {"type": "array", "items": {"type": "string"}},
                "expand": {"type": "array", "items": {"type": "string"}},
            },
            "required": ["issue_id_or_key"],
        },
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.list_transitions",
        "provider": "jira",
        "description": "List available workflow transitions for an issue",
        "parameter_schema": {
            "type": "object",
            "properties": {"issue_id_or_key": {"type": "string"}},
            "required": ["issue_id_or_key"],
        },
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.list_issue_types",
        "provider": "jira",
        "description": "List issue types available in a project",
        "parameter_schema": {
            "type": "object",
            "properties": {"project_id_or_key": _project_id_or_key_prop()},
            "required": ["project_id_or_key"],
        },
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.list_priorities",
        "provider": "jira",
        "description": "Workspace issue priorities",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.list_statuses",
        "provider": "jira",
        "description": "Workspace statuses (or project-scoped)",
        "parameter_schema": {
            "type": "object",
            "properties": {"project_id_or_key": _project_id_or_key_prop()},
        },
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.list_issue_link_types",
        "provider": "jira",
        "description": "Issue link types",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.list_fields",
        "provider": "jira",
        "description": "All fields including custom field IDs",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.list_labels",
        "provider": "jira",
        "description": "Workspace labels (paginated)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "start_at": {"type": "integer", "minimum": 0, "default": 0},
                "max_results": _MAX_RESULTS_PROP,
            },
        },
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.search_users",
        "provider": "jira",
        "description": "Search users by query (assignable / picker)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "query": {"type": "string"},
                "account_id": {"type": "string"},
                "project": _project_id_or_key_prop(),
                "issue_key": {"type": "string"},
                "start_at": {"type": "integer", "minimum": 0, "default": 0},
                "max_results": _MAX_RESULTS_PROP,
            },
        },
        "required_scopes": ["read:jira-user"],
    },
    {
        "capability_id": "jira.list_comments",
        "provider": "jira",
        "description": "List comments on an issue",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "issue_id_or_key": {"type": "string"},
                "start_at": {"type": "integer", "minimum": 0, "default": 0},
                "max_results": _MAX_RESULTS_PROP,
                "order_by": {"type": "string"},
            },
            "required": ["issue_id_or_key"],
        },
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.get_comment",
        "provider": "jira",
        "description": "Single comment",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "issue_id_or_key": {"type": "string"},
                "comment_id": {"type": "string"},
            },
            "required": ["issue_id_or_key", "comment_id"],
        },
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.list_worklogs",
        "provider": "jira",
        "description": "List worklogs on an issue",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "issue_id_or_key": {"type": "string"},
                "start_at": {"type": "integer", "minimum": 0, "default": 0},
                "max_results": _MAX_RESULTS_PROP,
            },
            "required": ["issue_id_or_key"],
        },
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.list_watchers",
        "provider": "jira",
        "description": "List watchers on an issue",
        "parameter_schema": {
            "type": "object",
            "properties": {"issue_id_or_key": {"type": "string"}},
            "required": ["issue_id_or_key"],
        },
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.list_attachments",
        "provider": "jira",
        "description": "List attachments on an issue (via issue fields)",
        "parameter_schema": {
            "type": "object",
            "properties": {"issue_id_or_key": {"type": "string"}},
            "required": ["issue_id_or_key"],
        },
        "required_scopes": ["read:jira-work"],
    },
    # ---- Issues (write) ----------------------------------------------------
    {
        "capability_id": "jira.create_issue",
        "provider": "jira",
        "description": "Create issue: summary, type, description, assignee, priority, labels, parent, due_date, custom_fields",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id_or_key": _project_id_or_key_prop(),
                "issue_type": _issue_type_prop(),
                "summary": {"type": "string"},
                "description": {"type": "string"},
                "assignee_account_id": _account_id_prop(),
                "reporter_account_id": _account_id_prop(),
                "priority": _priority_prop(),
                "labels": {"type": "array", "items": _label_prop()},
                "parent_key": {"type": "string"},
                "due_date": {"type": "string"},
                "custom_fields": {"type": "object"},
            },
            "required": ["project_id_or_key", "summary", "issue_type"],
        },
        "required_scopes": ["write:jira-work"],
        "destructive": True,
    },
    {
        "capability_id": "jira.update_issue",
        "provider": "jira",
        "description": "Update summary/description/assignee/priority/labels/due_date/custom_fields",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "issue_id_or_key": {"type": "string"},
                "summary": {"type": "string"},
                "description": {"type": "string"},
                "assignee_account_id": _account_id_prop(),
                "priority": _priority_prop(),
                "labels": {"type": "array", "items": _label_prop()},
                "due_date": {"type": "string"},
                "custom_fields": {"type": "object"},
            },
            "required": ["issue_id_or_key"],
        },
        "required_scopes": ["write:jira-work"],
        "destructive": True,
    },
    {
        "capability_id": "jira.delete_issue",
        "provider": "jira",
        "description": "Delete an issue (hard)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "issue_id_or_key": {"type": "string"},
                "delete_subtasks": {"type": "boolean"},
            },
            "required": ["issue_id_or_key"],
        },
        "required_scopes": ["write:jira-work"],
        "destructive": True,
    },
    {
        "capability_id": "jira.assign_issue",
        "provider": "jira",
        "description": "Set or clear issue assignee",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "issue_id_or_key": {"type": "string"},
                "account_id": {
                    "type": "string",
                    "description": "Atlassian accountId, or empty string to unassign",
                },
            },
            "required": ["issue_id_or_key"],
        },
        "required_scopes": ["write:jira-work"],
        "destructive": True,
    },
    {
        "capability_id": "jira.transition_issue",
        "provider": "jira",
        "description": "Apply a transition with optional comment and field updates",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "issue_id_or_key": {"type": "string"},
                "transition_id": _transition_id_prop(),
                "fields": {"type": "object"},
                "comment": {"type": "string"},
            },
            "required": ["issue_id_or_key", "transition_id"],
        },
        "required_scopes": ["write:jira-work"],
        "destructive": True,
    },
    {
        "capability_id": "jira.add_comment",
        "provider": "jira",
        "description": "Add a comment (plain text auto-wrapped as ADF)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "issue_id_or_key": {"type": "string"},
                "body": {"type": "string"},
            },
            "required": ["issue_id_or_key", "body"],
        },
        "required_scopes": ["write:jira-work"],
        "destructive": True,
    },
    {
        "capability_id": "jira.update_comment",
        "provider": "jira",
        "description": "Edit a comment",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "issue_id_or_key": {"type": "string"},
                "comment_id": {"type": "string"},
                "body": {"type": "string"},
            },
            "required": ["issue_id_or_key", "comment_id", "body"],
        },
        "required_scopes": ["write:jira-work"],
        "destructive": True,
    },
    {
        "capability_id": "jira.delete_comment",
        "provider": "jira",
        "description": "Delete a comment",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "issue_id_or_key": {"type": "string"},
                "comment_id": {"type": "string"},
            },
            "required": ["issue_id_or_key", "comment_id"],
        },
        "required_scopes": ["write:jira-work"],
        "destructive": True,
    },
    {
        "capability_id": "jira.add_watcher",
        "provider": "jira",
        "description": "Add a watcher to an issue",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "issue_id_or_key": {"type": "string"},
                "account_id": _account_id_prop(),
            },
            "required": ["issue_id_or_key", "account_id"],
        },
        "required_scopes": ["write:jira-work"],
        "destructive": True,
    },
    {
        "capability_id": "jira.remove_watcher",
        "provider": "jira",
        "description": "Remove a watcher from an issue",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "issue_id_or_key": {"type": "string"},
                "account_id": _account_id_prop(),
            },
            "required": ["issue_id_or_key", "account_id"],
        },
        "required_scopes": ["write:jira-work"],
        "destructive": True,
    },
    # ---- Worklogs ----------------------------------------------------------
    {
        "capability_id": "jira.create_worklog",
        "provider": "jira",
        "description": "Log time against an issue",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "issue_id_or_key": {"type": "string"},
                "time_spent": {"type": "string"},
                "time_spent_seconds": {"type": "integer"},
                "comment": {"type": "string"},
                "started": {"type": "string"},
                "visibility": {"type": "object"},
            },
            "required": ["issue_id_or_key"],
        },
        "required_scopes": ["write:jira-work"],
        "destructive": True,
    },
    {
        "capability_id": "jira.update_worklog",
        "provider": "jira",
        "description": "Update a worklog",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "issue_id_or_key": {"type": "string"},
                "worklog_id": {"type": "string"},
                "time_spent_seconds": {"type": "integer"},
                "comment": {"type": "string"},
                "started": {"type": "string"},
            },
            "required": ["issue_id_or_key", "worklog_id"],
        },
        "required_scopes": ["write:jira-work"],
        "destructive": True,
    },
    {
        "capability_id": "jira.delete_worklog",
        "provider": "jira",
        "description": "Delete a worklog",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "issue_id_or_key": {"type": "string"},
                "worklog_id": {"type": "string"},
            },
            "required": ["issue_id_or_key", "worklog_id"],
        },
        "required_scopes": ["write:jira-work"],
        "destructive": True,
    },
    # ---- Issue links -------------------------------------------------------
    {
        "capability_id": "jira.create_issue_link",
        "provider": "jira",
        "description": "Link two issues with a typed relationship",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "type_name": _link_type_name_prop(),
                "inward_issue_key": {"type": "string"},
                "outward_issue_key": {"type": "string"},
                "comment": {"type": "string"},
            },
            "required": ["type_name", "inward_issue_key", "outward_issue_key"],
        },
        "required_scopes": ["write:jira-work"],
        "destructive": True,
    },
    {
        "capability_id": "jira.delete_issue_link",
        "provider": "jira",
        "description": "Remove an issue link",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "link_id": {"type": "string"},
            },
            "required": ["link_id"],
        },
        "required_scopes": ["write:jira-work"],
        "destructive": True,
    },
    # ---- Attachments -------------------------------------------------------
    {
        "capability_id": "jira.add_attachment",
        "provider": "jira",
        "description": "Upload a file of up to 2 MB to an issue as a multipart attachment",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "issue_id_or_key": {"type": "string"},
                "file": {
                    "type": "string",
                    "description": "File content as base64, up to 2 MB once decoded.",
                },
                "filename": {
                    "type": "string",
                    "description": "Name shown on the issue, e.g. report.pdf. Defaults to attachment.",
                },
                "content_type": {
                    "type": "string",
                    "description": "MIME type of the file, e.g. image/png. Defaults to application/octet-stream.",
                },
            },
            "required": ["issue_id_or_key", "file"],
        },
        "required_scopes": ["write:jira-work"],
        "destructive": True,
    },
    {
        "capability_id": "jira.delete_attachment",
        "provider": "jira",
        "description": "Delete an attachment",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "attachment_id": {"type": "string"},
            },
            "required": ["attachment_id"],
        },
        "required_scopes": ["write:jira-work"],
        "destructive": True,
    },
    {
        "capability_id": "jira.get_create_issue_types",
        "provider": "jira",
        "description": "List issue types a project allows when creating issues",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id_or_key": _project_id_or_key_prop(),
                "start_at": _START_AT_PROP,
                "max_results": _MAX_RESULTS_PROP,
            },
            "required": ["project_id_or_key"],
        },
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.get_create_fields",
        "provider": "jira",
        "description": "List fields for creating an issue of one type in a project",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id_or_key": _project_id_or_key_prop(),
                "issue_type_id": {
                    "type": "string",
                    "description": "Issue type ID, from get_create_issue_types.",
                    "x-enum-from": "jira.get_create_issue_types",
                    "x-enum-from-args": {
                        "project_id_or_key": "$param:project_id_or_key"
                    },
                    "x-enum-value-path": "$.issue_types[*].id",
                    "x-enum-label-path": "$.issue_types[*].name",
                    "x-enum-depends-on": ["project_id_or_key"],
                },
                "start_at": _START_AT_PROP,
                "max_results": _MAX_RESULTS_PROP,
            },
            "required": ["project_id_or_key", "issue_type_id"],
        },
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.get_edit_meta",
        "provider": "jira",
        "description": "List the fields that can be edited on an issue",
        "parameter_schema": {
            "type": "object",
            "properties": {"issue_id_or_key": _issue_prop()},
            "required": ["issue_id_or_key"],
        },
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.list_changelogs",
        "provider": "jira",
        "description": "List the change history of an issue (paginated)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "issue_id_or_key": _issue_prop(),
                "start_at": _START_AT_PROP,
                "max_results": _MAX_RESULTS_PROP,
            },
            "required": ["issue_id_or_key"],
        },
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.list_changelogs_by_ids",
        "provider": "jira",
        "description": "Get specific changelog entries of an issue by ID",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "issue_id_or_key": _issue_prop(),
                "changelog_ids": {
                    "type": "array",
                    "items": {"type": "integer"},
                    "description": "Changelog IDs, from list_changelogs.",
                },
            },
            "required": ["issue_id_or_key", "changelog_ids"],
        },
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.bulk_fetch_changelogs",
        "provider": "jira",
        "description": "Fetch changelogs for up to 1000 issues at once",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "issue_ids_or_keys": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Issue IDs or keys such as PROJ-123.",
                },
                "field_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Only return changes to these field IDs.",
                },
                "next_page_token": {
                    "type": "string",
                    "description": "Cursor from next_page_token in the previous response.",
                },
                "max_results": {
                    "type": "integer",
                    "description": "Maximum changelogs per page (Jira caps at 1000).",
                    "minimum": 1,
                    "maximum": 1000,
                    "default": 100,
                },
            },
            "required": ["issue_ids_or_keys"],
        },
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.bulk_fetch_issues",
        "provider": "jira",
        "description": "Fetch up to 100 issues by ID or key in one call",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "issue_ids_or_keys": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Issue IDs or keys such as PROJ-123.",
                },
                "fields": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Issue field IDs to return, e.g. summary or customfield_10010.",
                },
                "expand": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Jira expand options to include extra detail in the response.",
                },
                "properties": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Issue property keys to include.",
                },
            },
            "required": ["issue_ids_or_keys"],
        },
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.count_issues",
        "provider": "jira",
        "description": "Get an approximate count of issues matching a JQL query",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "jql": {
                    "type": "string",
                    "description": "Bounded JQL query, e.g. project = PROJ.",
                }
            },
            "required": ["jql"],
        },
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.get_issue_picker_suggestions",
        "provider": "jira",
        "description": "Suggest issues for a picker from text or JQL",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "Text to match against issue keys and summaries.",
                },
                "current_jql": {
                    "type": "string",
                    "description": "JQL that limits the suggestions.",
                },
                "current_issue_key": {
                    "type": "string",
                    "description": "Issue key to exclude from suggestions.",
                },
                "current_project_id": {
                    "type": "string",
                    "description": "Project ID to limit suggestions to.",
                },
                "show_subtasks": {
                    "type": "boolean",
                    "description": "Include subtasks in the suggestions.",
                },
                "show_subtask_parent": {
                    "type": "boolean",
                    "description": "Include the parent of the current issue.",
                },
            },
        },
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.match_issues_jql",
        "provider": "jira",
        "description": "Check which issues match each of a set of JQL queries",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "issue_ids": {
                    "type": "array",
                    "items": {"type": "integer"},
                    "description": "Numeric issue IDs to check, from search_issues.",
                },
                "jqls": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "JQL queries to test the issues against.",
                },
            },
            "required": ["issue_ids", "jqls"],
        },
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.bulk_create_issues",
        "provider": "jira",
        "description": "Create up to 50 issues in one call",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "issues": {
                    "type": "array",
                    "description": "Issues to create, each with the create_issue fields.",
                    "items": _bulk_issue_item(),
                }
            },
            "required": ["issues"],
        },
        "required_scopes": ["write:jira-work"],
        "destructive": True,
    },
    {
        "capability_id": "jira.notify_issue",
        "provider": "jira",
        "description": "Send an email notification about an issue",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "issue_id_or_key": _issue_prop(),
                "subject": {"type": "string", "description": "Email subject line."},
                "text_body": {
                    "type": "string",
                    "description": "Plain-text email body.",
                },
                "html_body": {"type": "string", "description": "HTML email body."},
                "notify_reporter": {
                    "type": "boolean",
                    "description": "Send to the issue reporter.",
                },
                "notify_assignee": {
                    "type": "boolean",
                    "description": "Send to the issue assignee.",
                },
                "notify_watchers": {
                    "type": "boolean",
                    "description": "Send to the issue watchers.",
                },
                "notify_voters": {
                    "type": "boolean",
                    "description": "Send to the issue voters.",
                },
                "account_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Extra recipients by Atlassian accountId, from search_users.",
                },
                "group_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Extra recipient group IDs, from find_groups.",
                },
            },
            "required": ["issue_id_or_key"],
        },
        "required_scopes": ["write:jira-work"],
        "destructive": True,
    },
    {
        "capability_id": "jira.archive_issues",
        "provider": "jira",
        "description": "Archive up to 1000 issues by ID or key",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "issue_ids_or_keys": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Issue IDs or keys such as PROJ-123.",
                }
            },
            "required": ["issue_ids_or_keys"],
        },
        "required_scopes": ["write:jira-work"],
        "destructive": True,
    },
    {
        "capability_id": "jira.unarchive_issues",
        "provider": "jira",
        "description": "Restore up to 1000 archived issues by ID or key",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "issue_ids_or_keys": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Issue IDs or keys such as PROJ-123.",
                }
            },
            "required": ["issue_ids_or_keys"],
        },
        "required_scopes": ["write:jira-work"],
        "destructive": True,
    },
    {
        "capability_id": "jira.get_watching_status",
        "provider": "jira",
        "description": "Check whether you watch each of a set of issues",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "issue_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Numeric issue IDs, from search_issues.",
                }
            },
            "required": ["issue_ids"],
        },
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.get_votes",
        "provider": "jira",
        "description": "Get the vote count and voters for an issue",
        "parameter_schema": {
            "type": "object",
            "properties": {"issue_id_or_key": _issue_prop()},
            "required": ["issue_id_or_key"],
        },
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.add_vote",
        "provider": "jira",
        "description": "Vote for an issue as the current user",
        "parameter_schema": {
            "type": "object",
            "properties": {"issue_id_or_key": _issue_prop()},
            "required": ["issue_id_or_key"],
        },
        "required_scopes": ["write:jira-work"],
        "destructive": True,
    },
    {
        "capability_id": "jira.remove_vote",
        "provider": "jira",
        "description": "Remove your vote from an issue",
        "parameter_schema": {
            "type": "object",
            "properties": {"issue_id_or_key": _issue_prop()},
            "required": ["issue_id_or_key"],
        },
        "required_scopes": ["write:jira-work"],
        "destructive": True,
    },
    {
        "capability_id": "jira.list_remote_links",
        "provider": "jira",
        "description": "List remote (web) links on an issue",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "issue_id_or_key": _issue_prop(),
                "global_id": {
                    "type": "string",
                    "description": "Only return the link with this global ID.",
                },
            },
            "required": ["issue_id_or_key"],
        },
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.get_remote_link",
        "provider": "jira",
        "description": "Get one remote link on an issue",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "issue_id_or_key": _issue_prop(),
                "link_id": {
                    "type": "string",
                    "description": "Remote link ID, from list_remote_links.",
                },
            },
            "required": ["issue_id_or_key", "link_id"],
        },
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.create_remote_link",
        "provider": "jira",
        "description": "Create or update (by global_id) a remote link on an issue",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "issue_id_or_key": _issue_prop(),
                "url": {
                    "type": "string",
                    "description": "URL of the linked remote object.",
                },
                "title": {
                    "type": "string",
                    "description": "Title shown for the remote link.",
                },
                "summary": {
                    "type": "string",
                    "description": "Short summary of the remote object.",
                },
                "icon_url": {
                    "type": "string",
                    "description": "URL of a 16x16 icon for the link.",
                },
                "resolved": {
                    "type": "boolean",
                    "description": "Show the remote object as resolved.",
                },
                "relationship": {
                    "type": "string",
                    "description": "Relationship label, e.g. 'mentioned in'.",
                },
                "global_id": {
                    "type": "string",
                    "description": "Your stable ID for the remote object, used to update it later.",
                },
                "application_type": {
                    "type": "string",
                    "description": "Application type of the remote object, e.g. com.acme.tracker.",
                },
                "application_name": {
                    "type": "string",
                    "description": "Display name of the remote application.",
                },
            },
            "required": ["issue_id_or_key", "url", "title"],
        },
        "required_scopes": ["write:jira-work"],
        "destructive": True,
    },
    {
        "capability_id": "jira.update_remote_link",
        "provider": "jira",
        "description": "Replace a remote link on an issue",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "issue_id_or_key": _issue_prop(),
                "link_id": {
                    "type": "string",
                    "description": "Remote link ID, from list_remote_links.",
                },
                "url": {
                    "type": "string",
                    "description": "URL of the linked remote object.",
                },
                "title": {
                    "type": "string",
                    "description": "Title shown for the remote link.",
                },
                "summary": {
                    "type": "string",
                    "description": "Short summary of the remote object.",
                },
                "icon_url": {
                    "type": "string",
                    "description": "URL of a 16x16 icon for the link.",
                },
                "resolved": {
                    "type": "boolean",
                    "description": "Show the remote object as resolved.",
                },
                "relationship": {
                    "type": "string",
                    "description": "Relationship label, e.g. 'mentioned in'.",
                },
                "global_id": {
                    "type": "string",
                    "description": "Your stable ID for the remote object, used to update it later.",
                },
                "application_type": {
                    "type": "string",
                    "description": "Application type of the remote object, e.g. com.acme.tracker.",
                },
                "application_name": {
                    "type": "string",
                    "description": "Display name of the remote application.",
                },
            },
            "required": ["issue_id_or_key", "link_id", "url", "title"],
        },
        "required_scopes": ["write:jira-work"],
        "destructive": True,
    },
    {
        "capability_id": "jira.delete_remote_link",
        "provider": "jira",
        "description": "Delete a remote link by link ID or global ID",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "issue_id_or_key": _issue_prop(),
                "link_id": {
                    "type": "string",
                    "description": "Remote link ID, from list_remote_links.",
                },
                "global_id": {
                    "type": "string",
                    "description": "Global ID of the link to delete, used when link_id is not set.",
                },
            },
            "required": ["issue_id_or_key"],
        },
        "required_scopes": ["write:jira-work"],
        "destructive": True,
    },
    {
        "capability_id": "jira.get_issue_link",
        "provider": "jira",
        "description": "Get an issue link with its link type and the inward and outward issues",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "link_id": {
                    "type": "string",
                    "description": "Issue link ID, from the issuelinks field of get_issue.",
                }
            },
            "required": ["link_id"],
        },
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.get_issue_link_type",
        "provider": "jira",
        "description": "Get an issue link type with its name and inward and outward labels",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "issue_link_type_id": {
                    "type": "string",
                    "description": "Issue link type ID, from list_issue_link_types.",
                    "x-enum-from": "jira.list_issue_link_types",
                    "x-enum-value-path": "$.issue_link_types[*].id",
                    "x-enum-label-path": "$.issue_link_types[*].name",
                }
            },
            "required": ["issue_link_type_id"],
        },
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.create_issue_link_type",
        "provider": "jira",
        "description": "Create an issue link type (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "Name of the link type, e.g. Blocks.",
                },
                "inward": {
                    "type": "string",
                    "description": "Inward description, e.g. 'is blocked by'.",
                },
                "outward": {
                    "type": "string",
                    "description": "Outward description, e.g. 'blocks'.",
                },
            },
            "required": ["name", "inward", "outward"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.update_issue_link_type",
        "provider": "jira",
        "description": "Rename or relabel an issue link type (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "issue_link_type_id": {
                    "type": "string",
                    "description": "Issue link type ID, from list_issue_link_types.",
                    "x-enum-from": "jira.list_issue_link_types",
                    "x-enum-value-path": "$.issue_link_types[*].id",
                    "x-enum-label-path": "$.issue_link_types[*].name",
                },
                "name": {"type": "string", "description": "New name of the link type."},
                "inward": {"type": "string", "description": "New inward description."},
                "outward": {
                    "type": "string",
                    "description": "New outward description.",
                },
            },
            "required": ["issue_link_type_id"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.delete_issue_link_type",
        "provider": "jira",
        "description": "Delete an issue link type (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "issue_link_type_id": {
                    "type": "string",
                    "description": "Issue link type ID, from list_issue_link_types.",
                    "x-enum-from": "jira.list_issue_link_types",
                    "x-enum-value-path": "$.issue_link_types[*].id",
                    "x-enum-label-path": "$.issue_link_types[*].name",
                }
            },
            "required": ["issue_link_type_id"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.list_issue_property_keys",
        "provider": "jira",
        "description": "List property keys stored on an issue",
        "parameter_schema": {
            "type": "object",
            "properties": {"issue_id_or_key": _issue_prop()},
            "required": ["issue_id_or_key"],
        },
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.get_issue_property",
        "provider": "jira",
        "description": "Get a property value stored on an issue",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "issue_id_or_key": _issue_prop(),
                "property_key": {
                    "type": "string",
                    "description": "Entity property key, from the matching list property keys capability.",
                },
            },
            "required": ["issue_id_or_key", "property_key"],
        },
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.set_issue_property",
        "provider": "jira",
        "description": "Set a property value on an issue",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "issue_id_or_key": _issue_prop(),
                "property_key": {
                    "type": "string",
                    "description": "Property key to write.",
                },
                "value": {"description": "JSON value to store under the property key."},
            },
            "required": ["issue_id_or_key", "property_key", "value"],
        },
        "required_scopes": ["write:jira-work"],
        "destructive": True,
    },
    {
        "capability_id": "jira.delete_issue_property",
        "provider": "jira",
        "description": "Remove one entity property key and its JSON value from an issue",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "issue_id_or_key": _issue_prop(),
                "property_key": {
                    "type": "string",
                    "description": "Entity property key, from the matching list property keys capability.",
                },
            },
            "required": ["issue_id_or_key", "property_key"],
        },
        "required_scopes": ["write:jira-work"],
        "destructive": True,
    },
    {
        "capability_id": "jira.list_comment_property_keys",
        "provider": "jira",
        "description": "List property keys stored on a comment",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "comment_id": {
                    "type": "string",
                    "description": "Comment ID, from list_comments or get_comment.",
                }
            },
            "required": ["comment_id"],
        },
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.get_comment_property",
        "provider": "jira",
        "description": "Get a property value stored on a comment",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "comment_id": {
                    "type": "string",
                    "description": "Comment ID, from list_comments or get_comment.",
                },
                "property_key": {
                    "type": "string",
                    "description": "Entity property key, from the matching list property keys capability.",
                },
            },
            "required": ["comment_id", "property_key"],
        },
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.set_comment_property",
        "provider": "jira",
        "description": "Set a property value on a comment",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "comment_id": {
                    "type": "string",
                    "description": "Comment ID, from list_comments or get_comment.",
                },
                "property_key": {
                    "type": "string",
                    "description": "Property key to write.",
                },
                "value": {"description": "JSON value to store under the property key."},
            },
            "required": ["comment_id", "property_key", "value"],
        },
        "required_scopes": ["write:jira-work"],
        "destructive": True,
    },
    {
        "capability_id": "jira.delete_comment_property",
        "provider": "jira",
        "description": "Remove one entity property key and its JSON value from a comment",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "comment_id": {
                    "type": "string",
                    "description": "Comment ID, from list_comments or get_comment.",
                },
                "property_key": {
                    "type": "string",
                    "description": "Entity property key, from the matching list property keys capability.",
                },
            },
            "required": ["comment_id", "property_key"],
        },
        "required_scopes": ["write:jira-work"],
        "destructive": True,
    },
    {
        "capability_id": "jira.list_worklog_property_keys",
        "provider": "jira",
        "description": "List property keys stored on a worklog",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "issue_id_or_key": _issue_prop(),
                "worklog_id": {
                    "type": "string",
                    "description": "Worklog ID, from list_worklogs.",
                },
            },
            "required": ["issue_id_or_key", "worklog_id"],
        },
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.get_worklog_property",
        "provider": "jira",
        "description": "Get a property value stored on a worklog",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "issue_id_or_key": _issue_prop(),
                "worklog_id": {
                    "type": "string",
                    "description": "Worklog ID, from list_worklogs.",
                },
                "property_key": {
                    "type": "string",
                    "description": "Entity property key, from the matching list property keys capability.",
                },
            },
            "required": ["issue_id_or_key", "worklog_id", "property_key"],
        },
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.set_worklog_property",
        "provider": "jira",
        "description": "Set a property value on a worklog",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "issue_id_or_key": _issue_prop(),
                "worklog_id": {
                    "type": "string",
                    "description": "Worklog ID, from list_worklogs.",
                },
                "property_key": {
                    "type": "string",
                    "description": "Property key to write.",
                },
                "value": {"description": "JSON value to store under the property key."},
            },
            "required": ["issue_id_or_key", "worklog_id", "property_key", "value"],
        },
        "required_scopes": ["write:jira-work"],
        "destructive": True,
    },
    {
        "capability_id": "jira.delete_worklog_property",
        "provider": "jira",
        "description": "Remove one entity property key and its JSON value from a worklog",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "issue_id_or_key": _issue_prop(),
                "worklog_id": {
                    "type": "string",
                    "description": "Worklog ID, from list_worklogs.",
                },
                "property_key": {
                    "type": "string",
                    "description": "Entity property key, from the matching list property keys capability.",
                },
            },
            "required": ["issue_id_or_key", "worklog_id", "property_key"],
        },
        "required_scopes": ["write:jira-work"],
        "destructive": True,
    },
    {
        "capability_id": "jira.get_attachment",
        "provider": "jira",
        "description": "Get attachment metadata by ID",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "attachment_id": {
                    "type": "string",
                    "description": "Attachment ID, from list_attachments.",
                }
            },
            "required": ["attachment_id"],
        },
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.get_attachment_content",
        "provider": "jira",
        "description": "Download an attachment of up to 2 MB as base64 with its filename and MIME type",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "attachment_id": {
                    "type": "string",
                    "description": "Attachment ID, from list_attachments.",
                }
            },
            "required": ["attachment_id"],
        },
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.get_attachment_thumbnail",
        "provider": "jira",
        "description": "Download the image thumbnail of an attachment as base64",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "attachment_id": {
                    "type": "string",
                    "description": "Attachment ID, from list_attachments.",
                },
                "width": {
                    "type": "integer",
                    "minimum": 1,
                    "description": "Maximum thumbnail width in pixels.",
                },
                "height": {
                    "type": "integer",
                    "minimum": 1,
                    "description": "Maximum thumbnail height in pixels.",
                },
                "fallback_to_default": {
                    "type": "boolean",
                    "description": "Return a generic icon when the file has no thumbnail. Defaults to true.",
                },
            },
            "required": ["attachment_id"],
        },
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.get_attachment_settings",
        "provider": "jira",
        "description": "Get whether attachments are enabled and the size limit",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.list_attachment_archive_entries",
        "provider": "jira",
        "description": "List the files inside a zip or archive attachment",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "attachment_id": {
                    "type": "string",
                    "description": "Attachment ID, from list_attachments.",
                }
            },
            "required": ["attachment_id"],
        },
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.get_comments_by_ids",
        "provider": "jira",
        "description": "Get comments by ID across issues",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "comment_ids": {
                    "type": "array",
                    "items": {"type": "integer"},
                    "description": "Numeric comment IDs, from list_comments.",
                },
                "expand": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Jira expand options to include extra detail in the response.",
                },
            },
            "required": ["comment_ids"],
        },
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.get_worklog",
        "provider": "jira",
        "description": "Get one worklog on an issue",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "issue_id_or_key": _issue_prop(),
                "worklog_id": {
                    "type": "string",
                    "description": "Worklog ID, from list_worklogs.",
                },
            },
            "required": ["issue_id_or_key", "worklog_id"],
        },
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.list_updated_worklogs",
        "provider": "jira",
        "description": "List IDs of worklogs updated since a time",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "since": {
                    "type": "integer",
                    "description": "Unix time in milliseconds to list changes from, or next_since from the last page.",
                }
            },
        },
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.list_deleted_worklogs",
        "provider": "jira",
        "description": "List IDs of worklogs deleted since a time",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "since": {
                    "type": "integer",
                    "description": "Unix time in milliseconds to list changes from, or next_since from the last page.",
                }
            },
        },
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.get_worklogs_by_ids",
        "provider": "jira",
        "description": "Get up to 1000 worklogs by ID",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "worklog_ids": {
                    "type": "array",
                    "items": {"type": "integer"},
                    "description": "Worklog IDs, from list_updated_worklogs.",
                }
            },
            "required": ["worklog_ids"],
        },
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.get_bulk_transitions",
        "provider": "jira",
        "description": "List transitions available to a set of issues",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "issue_ids_or_keys": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Issue IDs or keys such as PROJ-123.",
                },
                "starting_after": {
                    "type": "string",
                    "description": "Cursor from starting_after in the previous response.",
                },
                "ending_before": {
                    "type": "string",
                    "description": "Cursor from ending_before in the previous response.",
                },
            },
            "required": ["issue_ids_or_keys"],
        },
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.get_bulk_editable_fields",
        "provider": "jira",
        "description": "List fields that can be bulk edited for a set of issues",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "issue_ids_or_keys": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Issue IDs or keys such as PROJ-123.",
                },
                "search_text": {
                    "type": "string",
                    "description": "Filter fields by name.",
                },
                "starting_after": {
                    "type": "string",
                    "description": "Cursor from starting_after in the previous response.",
                },
                "ending_before": {
                    "type": "string",
                    "description": "Cursor from ending_before in the previous response.",
                },
            },
            "required": ["issue_ids_or_keys"],
        },
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.bulk_edit_issues",
        "provider": "jira",
        "description": "Start a bulk edit of fields on up to 1000 issues",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "issue_ids_or_keys": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Issue IDs or keys such as PROJ-123.",
                },
                "selected_actions": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Field IDs to edit, from get_bulk_editable_fields.",
                },
                "edited_fields_input": {
                    "type": "object",
                    "description": "Jira editedFieldsInput object with the new field values.",
                },
                "send_notification": {
                    "type": "boolean",
                    "description": "Email users about the change.",
                },
            },
            "required": [
                "issue_ids_or_keys",
                "selected_actions",
                "edited_fields_input",
            ],
        },
        "required_scopes": ["write:jira-work"],
        "destructive": True,
    },
    {
        "capability_id": "jira.bulk_transition_issues",
        "provider": "jira",
        "description": "Start a bulk workflow transition of issues",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "transitions": {
                    "type": "array",
                    "description": "Groups of issue_ids_or_keys with the transition_id from get_bulk_transitions.",
                    "items": {
                        "type": "object",
                        "properties": {
                            "issue_ids_or_keys": {
                                "type": "array",
                                "items": {"type": "string"},
                                "description": "Issue IDs or keys that share this transition.",
                            },
                            "transition_id": {
                                "type": "string",
                                "description": "Transition ID, from get_bulk_transitions.",
                            },
                        },
                        "required": ["issue_ids_or_keys", "transition_id"],
                    },
                },
                "send_notification": {
                    "type": "boolean",
                    "description": "Email users about the change.",
                },
            },
            "required": ["transitions"],
        },
        "required_scopes": ["write:jira-work"],
        "destructive": True,
    },
    {
        "capability_id": "jira.bulk_watch_issues",
        "provider": "jira",
        "description": "Start watching up to 1000 issues",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "issue_ids_or_keys": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Issue IDs or keys such as PROJ-123.",
                }
            },
            "required": ["issue_ids_or_keys"],
        },
        "required_scopes": ["write:jira-work"],
        "destructive": True,
    },
    {
        "capability_id": "jira.bulk_unwatch_issues",
        "provider": "jira",
        "description": "Stop watching up to 1000 issues",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "issue_ids_or_keys": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Issue IDs or keys such as PROJ-123.",
                }
            },
            "required": ["issue_ids_or_keys"],
        },
        "required_scopes": ["write:jira-work"],
        "destructive": True,
    },
    {
        "capability_id": "jira.bulk_delete_issues",
        "provider": "jira",
        "description": "Start a bulk delete of up to 1000 issues",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "issue_ids_or_keys": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Issue IDs or keys such as PROJ-123.",
                },
                "send_notification": {
                    "type": "boolean",
                    "description": "Email users about the delete.",
                },
            },
            "required": ["issue_ids_or_keys"],
        },
        "required_scopes": ["write:jira-work"],
        "destructive": True,
    },
    {
        "capability_id": "jira.get_bulk_operation_progress",
        "provider": "jira",
        "description": "Get progress of a bulk issue operation",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "task_id": {
                    "type": "string",
                    "description": "Task ID returned by a bulk or async operation.",
                }
            },
            "required": ["task_id"],
        },
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.get_task",
        "provider": "jira",
        "description": "Get status of a long-running Jira task",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "task_id": {
                    "type": "string",
                    "description": "Task ID returned by a bulk or async operation.",
                }
            },
            "required": ["task_id"],
        },
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.cancel_task",
        "provider": "jira",
        "description": "Request cancellation of a long-running Jira task",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "task_id": {
                    "type": "string",
                    "description": "Task ID returned by a bulk or async operation.",
                }
            },
            "required": ["task_id"],
        },
        "required_scopes": ["write:jira-work"],
        "destructive": True,
    },
    {
        "capability_id": "jira.get_jql_autocomplete_data",
        "provider": "jira",
        "description": "Get JQL field names, functions and reserved words",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_ids": {
                    "type": "array",
                    "items": {"type": "integer"},
                    "description": "Limit field names to these project IDs.",
                },
                "include_collapsed_fields": {
                    "type": "boolean",
                    "description": "Include collapsed custom fields.",
                },
            },
        },
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.get_jql_field_suggestions",
        "provider": "jira",
        "description": "Suggest JQL values for a field",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "field_name": {
                    "type": "string",
                    "description": "JQL field name, from get_jql_autocomplete_data.",
                },
                "field_value": {
                    "type": "string",
                    "description": "Partial value to complete.",
                },
                "predicate_name": {
                    "type": "string",
                    "description": "Predicate name for CHANGED searches, e.g. by.",
                },
                "predicate_value": {
                    "type": "string",
                    "description": "Partial predicate value to complete.",
                },
            },
        },
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.parse_jql",
        "provider": "jira",
        "description": "Parse and validate JQL queries",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "queries": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "JQL queries to parse.",
                },
                "validation": {
                    "type": "string",
                    "enum": ["strict", "warn", "none"],
                    "description": "How strictly to validate the queries.",
                },
            },
            "required": ["queries"],
        },
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.evaluate_jira_expression",
        "provider": "jira",
        "description": "Evaluate a Jira expression against issues or a project",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "expression": {
                    "type": "string",
                    "description": "Jira expression to evaluate, e.g. issue.summary.",
                },
                "context": {
                    "type": "object",
                    "description": "Context such as issue, project or issues with a jql query.",
                },
                "expand": {
                    "type": "string",
                    "description": "Use meta.complexity to return the expression cost.",
                },
            },
            "required": ["expression"],
        },
        "required_scopes": ["read:jira-work", "read:jira-user"],
    },
    {
        "capability_id": "jira.analyse_jira_expressions",
        "provider": "jira",
        "description": "Check Jira expressions for syntax, type or complexity",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "expressions": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Jira expressions to analyse.",
                },
                "check": {
                    "type": "string",
                    "enum": ["syntax", "type", "complexity"],
                    "description": "Analysis to run.",
                },
                "context_variables": {
                    "type": "object",
                    "description": "Custom context variable names mapped to their types.",
                },
            },
            "required": ["expressions"],
        },
        "required_scopes": ["read:jira-work", "read:jira-user"],
    },
    {
        "capability_id": "jira.get_my_permissions",
        "provider": "jira",
        "description": "Check which permissions you hold, globally or in a project",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "permissions": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Permission keys such as BROWSE_PROJECTS or EDIT_ISSUES.",
                },
                "project_key": {
                    "type": "string",
                    "description": "Project key to check permissions in.",
                },
                "project_id": {
                    "type": "string",
                    "description": "Project ID to check permissions in.",
                },
                "issue_key": {
                    "type": "string",
                    "description": "Issue key to check permissions on.",
                },
                "issue_id": {
                    "type": "string",
                    "description": "Issue ID to check permissions on.",
                },
            },
            "required": ["permissions"],
        },
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.list_permitted_projects",
        "provider": "jira",
        "description": "List projects where you hold all given permissions",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "permissions": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Permission keys such as BROWSE_PROJECTS or EDIT_ISSUES.",
                }
            },
            "required": ["permissions"],
        },
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.check_permissions",
        "provider": "jira",
        "description": "Check global and project permissions for you or a user",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "global_permissions": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Global permission keys such as ADMINISTER.",
                },
                "project_permissions": {
                    "type": "array",
                    "description": "Objects with permissions plus optional project_ids and issue_ids.",
                    "items": {
                        "type": "object",
                        "properties": {
                            "permissions": {
                                "type": "array",
                                "items": {"type": "string"},
                                "description": "Project permission keys such as BROWSE_PROJECTS.",
                            },
                            "project_ids": {
                                "type": "array",
                                "items": {"type": "integer"},
                                "description": "Project IDs to check, from list_projects.",
                            },
                            "issue_ids": {
                                "type": "array",
                                "items": {"type": "integer"},
                                "description": "Numeric issue IDs to check, from search_issues.",
                            },
                        },
                        "required": ["permissions"],
                    },
                },
                "account_id": _account_id_prop(),
            },
        },
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.get_server_info",
        "provider": "jira",
        "description": "Get Jira site version, base URL and deployment type",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": [],
    },
    {
        "capability_id": "jira.get_jira_configuration",
        "provider": "jira",
        "description": "Get site settings such as voting and time tracking",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["read:jira-user"],
    },
    {
        "capability_id": "jira.get_time_tracking_settings",
        "provider": "jira",
        "description": "Get the time tracking provider and its settings (admin)",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["manage:jira-configuration"],
    },
    {
        "capability_id": "jira.list_webhooks",
        "provider": "jira",
        "description": "List dynamic webhooks registered by this app",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "start_at": _START_AT_PROP,
                "max_results": _MAX_RESULTS_PROP,
            },
        },
        "required_scopes": ["read:jira-work", "manage:jira-webhook"],
    },
    {
        "capability_id": "jira.register_webhooks",
        "provider": "jira",
        "description": "Register dynamic webhooks for issue and comment events",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "url": {
                    "type": "string",
                    "description": "HTTPS URL that receives the webhook calls.",
                },
                "webhooks": {
                    "type": "array",
                    "description": "Objects with events, jql_filter and optional field_ids_filter.",
                    "items": {
                        "type": "object",
                        "properties": {
                            "events": {
                                "type": "array",
                                "items": {"type": "string", "enum": _WEBHOOK_EVENTS},
                                "description": "Jira events that trigger the webhook.",
                            },
                            "jql_filter": {
                                "type": "string",
                                "description": "JQL that limits which issues send events, e.g. project = PROJ.",
                            },
                            "field_ids_filter": {
                                "type": "array",
                                "items": {"type": "string"},
                                "description": "Send jira:issue_updated only when these field IDs change.",
                            },
                            "issue_property_keys_filter": {
                                "type": "array",
                                "items": {"type": "string"},
                                "description": "Send property events only for these issue property keys.",
                            },
                        },
                        "required": ["events", "jql_filter"],
                    },
                },
            },
            "required": ["url", "webhooks"],
        },
        "required_scopes": ["read:jira-work", "manage:jira-webhook"],
        "destructive": True,
    },
    {
        "capability_id": "jira.delete_webhooks",
        "provider": "jira",
        "description": "Delete dynamic webhooks by ID",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "webhook_ids": {
                    "type": "array",
                    "items": {"type": "integer"},
                    "description": "Webhook IDs, from list_webhooks.",
                }
            },
            "required": ["webhook_ids"],
        },
        "required_scopes": ["read:jira-work", "manage:jira-webhook"],
        "destructive": True,
    },
    {
        "capability_id": "jira.refresh_webhooks",
        "provider": "jira",
        "description": "Extend the 30-day expiry of dynamic webhooks",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "webhook_ids": {
                    "type": "array",
                    "items": {"type": "integer"},
                    "description": "Webhook IDs, from list_webhooks.",
                }
            },
            "required": ["webhook_ids"],
        },
        "required_scopes": ["read:jira-work", "manage:jira-webhook"],
        "destructive": True,
    },
    {
        "capability_id": "jira.list_failed_webhooks",
        "provider": "jira",
        "description": "List recent webhook deliveries that failed",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "max_results": _max_results_prop(100, 100),
                "after": {
                    "type": "integer",
                    "description": "Cursor from next_after in the previous response.",
                },
            },
        },
        "required_scopes": ["read:jira-work", "manage:jira-webhook"],
    },
    {
        "capability_id": "jira.create_project",
        "provider": "jira",
        "description": "Create a project (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "key": {
                    "type": "string",
                    "description": "Project key, uppercase letters, e.g. PROJ.",
                },
                "name": {"type": "string", "description": "Project name."},
                "project_type_key": {
                    "type": "string",
                    "enum": ["software", "business", "service_desk"],
                    "description": "Project type.",
                },
                "lead_account_id": _account_id_prop(),
                "project_template_key": {
                    "type": "string",
                    "description": "Template key, e.g. com.pyxis.greenhopper.jira:gh-simplified-scrum-classic.",
                },
                "description": {
                    "type": "string",
                    "description": "Project description.",
                },
                "assignee_type": {
                    "type": "string",
                    "enum": ["PROJECT_LEAD", "UNASSIGNED"],
                    "description": "Default assignee for new issues.",
                },
                "category_id": {
                    "type": "string",
                    "description": "Project category ID, from list_project_categories.",
                    "x-enum-from": "jira.list_project_categories",
                    "x-enum-value-path": "$.categories[*].id",
                    "x-enum-label-path": "$.categories[*].name",
                },
                "url": {
                    "type": "string",
                    "description": "URL of a page with project information.",
                },
            },
            "required": ["key", "name", "project_type_key", "lead_account_id"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.update_project",
        "provider": "jira",
        "description": "Update a project's name, key, lead or details",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id_or_key": _project_id_or_key_prop(),
                "name": {"type": "string", "description": "New project name."},
                "key": {"type": "string", "description": "New project key."},
                "lead_account_id": _account_id_prop(),
                "description": {
                    "type": "string",
                    "description": "Project description.",
                },
                "assignee_type": {
                    "type": "string",
                    "enum": ["PROJECT_LEAD", "UNASSIGNED"],
                    "description": "Default assignee for new issues.",
                },
                "category_id": {
                    "type": "string",
                    "description": "Project category ID, from list_project_categories.",
                    "x-enum-from": "jira.list_project_categories",
                    "x-enum-value-path": "$.categories[*].id",
                    "x-enum-label-path": "$.categories[*].name",
                },
                "url": {
                    "type": "string",
                    "description": "URL of a page with project information.",
                },
            },
            "required": ["project_id_or_key"],
        },
        "required_scopes": ["manage:jira-project"],
        "destructive": True,
    },
    {
        "capability_id": "jira.delete_project",
        "provider": "jira",
        "description": "Delete a project, to the trash by default (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id_or_key": _project_id_or_key_prop(),
                "enable_undo": {
                    "type": "boolean",
                    "description": "Move to the trash so it can be restored (default true).",
                },
            },
            "required": ["project_id_or_key"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.archive_project",
        "provider": "jira",
        "description": "Archive a project; only the Jira UI can restore it, and it cannot be deleted while archived (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {"project_id_or_key": _project_id_or_key_prop()},
            "required": ["project_id_or_key"],
        },
        "required_scopes": ["manage:jira-project"],
        "destructive": True,
    },
    {
        "capability_id": "jira.restore_project",
        "provider": "jira",
        "description": "Restore an archived or trashed project",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id_or_key": {
                    "type": "string",
                    "description": "Key or ID of the archived or trashed project.",
                }
            },
            "required": ["project_id_or_key"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.list_recent_projects",
        "provider": "jira",
        "description": "List up to 20 projects you viewed recently",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "expand": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Jira expand options to include extra detail in the response.",
                }
            },
        },
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.get_project_hierarchy",
        "provider": "jira",
        "description": "Get the issue type hierarchy of a project",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Numeric project ID, from list_projects.",
                }
            },
            "required": ["project_id"],
        },
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.list_project_features",
        "provider": "jira",
        "description": "List features of a project and whether they are on",
        "parameter_schema": {
            "type": "object",
            "properties": {"project_id_or_key": _project_id_or_key_prop()},
            "required": ["project_id_or_key"],
        },
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.set_project_feature",
        "provider": "jira",
        "description": "Turn a project feature on or off",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id_or_key": _project_id_or_key_prop(),
                "feature_key": {
                    "type": "string",
                    "description": "Feature key, from list_project_features.",
                    "x-enum-from": "jira.list_project_features",
                    "x-enum-from-args": {
                        "project_id_or_key": "$param:project_id_or_key"
                    },
                    "x-enum-value-path": "$.features[*].feature",
                    "x-enum-label-path": "$.features[*].localisedName",
                    "x-enum-depends-on": ["project_id_or_key"],
                },
                "state": {
                    "type": "string",
                    "enum": ["ENABLED", "DISABLED", "COMING_SOON"],
                    "description": "New feature state.",
                },
            },
            "required": ["project_id_or_key", "feature_key", "state"],
        },
        "required_scopes": ["manage:jira-project"],
        "destructive": True,
    },
    {
        "capability_id": "jira.list_project_property_keys",
        "provider": "jira",
        "description": "List property keys stored on a project",
        "parameter_schema": {
            "type": "object",
            "properties": {"project_id_or_key": _project_id_or_key_prop()},
            "required": ["project_id_or_key"],
        },
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.get_project_property",
        "provider": "jira",
        "description": "Get a property value stored on a project",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id_or_key": _project_id_or_key_prop(),
                "property_key": {
                    "type": "string",
                    "description": "Entity property key, from the matching list property keys capability.",
                },
            },
            "required": ["project_id_or_key", "property_key"],
        },
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.set_project_property",
        "provider": "jira",
        "description": "Set a property value on a project",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id_or_key": _project_id_or_key_prop(),
                "property_key": {
                    "type": "string",
                    "description": "Property key to write.",
                },
                "value": {"description": "JSON value to store under the property key."},
            },
            "required": ["project_id_or_key", "property_key", "value"],
        },
        "required_scopes": ["manage:jira-project"],
        "destructive": True,
    },
    {
        "capability_id": "jira.delete_project_property",
        "provider": "jira",
        "description": "Remove one entity property key and its JSON value from a project",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id_or_key": _project_id_or_key_prop(),
                "property_key": {
                    "type": "string",
                    "description": "Entity property key, from the matching list property keys capability.",
                },
            },
            "required": ["project_id_or_key", "property_key"],
        },
        "required_scopes": ["manage:jira-project"],
        "destructive": True,
    },
    {
        "capability_id": "jira.list_project_avatars",
        "provider": "jira",
        "description": "List system and custom avatars for a project",
        "parameter_schema": {
            "type": "object",
            "properties": {"project_id_or_key": _project_id_or_key_prop()},
            "required": ["project_id_or_key"],
        },
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.get_project_notification_scheme",
        "provider": "jira",
        "description": "Get the notification scheme used by a project",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id_or_key": _project_id_or_key_prop(),
                "expand": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Jira expand options to include extra detail in the response.",
                },
            },
            "required": ["project_id_or_key"],
        },
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.validate_project_key",
        "provider": "jira",
        "description": "Check whether a project key is valid and free",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "key": {"type": "string", "description": "Project key to check."}
            },
            "required": ["key"],
        },
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.get_valid_project_key",
        "provider": "jira",
        "description": "Suggest a free project key based on a proposed key",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "key": {"type": "string", "description": "Proposed project key."}
            },
            "required": ["key"],
        },
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.get_valid_project_name",
        "provider": "jira",
        "description": "Suggest a free project name based on a proposed name",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "Proposed project name."}
            },
            "required": ["name"],
        },
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.list_project_categories",
        "provider": "jira",
        "description": "List every project category with its ID, name and description",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.get_project_category",
        "provider": "jira",
        "description": "Get the name and description of a project category",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "category_id": {
                    "type": "string",
                    "description": "Project category ID, from list_project_categories.",
                    "x-enum-from": "jira.list_project_categories",
                    "x-enum-value-path": "$.categories[*].id",
                    "x-enum-label-path": "$.categories[*].name",
                }
            },
            "required": ["category_id"],
        },
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.create_project_category",
        "provider": "jira",
        "description": "Create a category for grouping projects (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "Category name."},
                "description": {
                    "type": "string",
                    "description": "Category description.",
                },
            },
            "required": ["name"],
        },
        "required_scopes": ["manage:jira-project"],
        "destructive": True,
    },
    {
        "capability_id": "jira.update_project_category",
        "provider": "jira",
        "description": "Rename or describe a project category",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "category_id": {
                    "type": "string",
                    "description": "Project category ID, from list_project_categories.",
                    "x-enum-from": "jira.list_project_categories",
                    "x-enum-value-path": "$.categories[*].id",
                    "x-enum-label-path": "$.categories[*].name",
                },
                "name": {"type": "string", "description": "New category name."},
                "description": {
                    "type": "string",
                    "description": "New category description.",
                },
            },
            "required": ["category_id"],
        },
        "required_scopes": ["manage:jira-project"],
        "destructive": True,
    },
    {
        "capability_id": "jira.delete_project_category",
        "provider": "jira",
        "description": "Delete a project category by ID (needs Administer Jira)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "category_id": {
                    "type": "string",
                    "description": "Project category ID, from list_project_categories.",
                    "x-enum-from": "jira.list_project_categories",
                    "x-enum-value-path": "$.categories[*].id",
                    "x-enum-label-path": "$.categories[*].name",
                }
            },
            "required": ["category_id"],
        },
        "required_scopes": ["manage:jira-project"],
        "destructive": True,
    },
    {
        "capability_id": "jira.list_project_types",
        "provider": "jira",
        "description": "List project types, or only those you can access",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "accessible_only": {
                    "type": "boolean",
                    "description": "Only list project types licensed to you.",
                }
            },
        },
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.get_project_type",
        "provider": "jira",
        "description": "Get a project type by key",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_type_key": {
                    "type": "string",
                    "description": "Project type key, from list_project_types.",
                    "x-enum-from": "jira.list_project_types",
                    "x-enum-value-path": "$.project_types[*].key",
                    "x-enum-label-path": "$.project_types[*].formattedKey",
                }
            },
            "required": ["project_type_key"],
        },
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.list_project_roles",
        "provider": "jira",
        "description": "List roles in a project with their IDs",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id_or_key": _project_id_or_key_prop(),
                "current_member": {
                    "type": "boolean",
                    "description": "Only roles you belong to.",
                },
            },
            "required": ["project_id_or_key"],
        },
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.get_project_role",
        "provider": "jira",
        "description": "Get a project role with its users and groups",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id_or_key": _project_id_or_key_prop(),
                "role_id": {
                    "type": "integer",
                    "description": "Project role ID, from list_project_roles.",
                    "x-enum-from": "jira.list_project_roles",
                    "x-enum-from-args": {
                        "project_id_or_key": "$param:project_id_or_key"
                    },
                    "x-enum-value-path": "$.roles[*].id",
                    "x-enum-label-path": "$.roles[*].name",
                    "x-enum-depends-on": ["project_id_or_key"],
                },
            },
            "required": ["project_id_or_key", "role_id"],
        },
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.add_project_role_actors",
        "provider": "jira",
        "description": "Add users or groups to a project role",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id_or_key": _project_id_or_key_prop(),
                "role_id": {
                    "type": "integer",
                    "description": "Project role ID, from list_project_roles.",
                    "x-enum-from": "jira.list_project_roles",
                    "x-enum-from-args": {
                        "project_id_or_key": "$param:project_id_or_key"
                    },
                    "x-enum-value-path": "$.roles[*].id",
                    "x-enum-label-path": "$.roles[*].name",
                    "x-enum-depends-on": ["project_id_or_key"],
                },
                "account_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Atlassian accountIds to add, from search_users.",
                },
                "group_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Group IDs to add, from find_groups.",
                },
            },
            "required": ["project_id_or_key", "role_id"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.remove_project_role_actor",
        "provider": "jira",
        "description": "Remove a user or group from a project role",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id_or_key": _project_id_or_key_prop(),
                "role_id": {
                    "type": "integer",
                    "description": "Project role ID, from list_project_roles.",
                    "x-enum-from": "jira.list_project_roles",
                    "x-enum-from-args": {
                        "project_id_or_key": "$param:project_id_or_key"
                    },
                    "x-enum-value-path": "$.roles[*].id",
                    "x-enum-label-path": "$.roles[*].name",
                    "x-enum-depends-on": ["project_id_or_key"],
                },
                "account_id": _account_id_prop(),
                "group_id": _group_id_prop(),
            },
            "required": ["project_id_or_key", "role_id"],
        },
        "required_scopes": ["manage:jira-project"],
        "destructive": True,
    },
    {
        "capability_id": "jira.search_project_components",
        "provider": "jira",
        "description": "Search components in a project (paginated)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id_or_key": _project_id_or_key_prop(),
                "query": {
                    "type": "string",
                    "description": "Text to match in name or description.",
                },
                "order_by": {
                    "type": "string",
                    "description": "Sort field, e.g. name or -issueCount.",
                },
                "start_at": _START_AT_PROP,
                "max_results": _MAX_RESULTS_PROP,
            },
            "required": ["project_id_or_key"],
        },
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.get_component",
        "provider": "jira",
        "description": "Get a component with its project, lead and default assignee",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "component_id": {
                    "type": "string",
                    "description": "Component ID, from list_project_components.",
                }
            },
            "required": ["component_id"],
        },
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.create_component",
        "provider": "jira",
        "description": "Create a component in a project",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_key": {
                    "type": "string",
                    "description": "Key of the project, from list_projects.",
                    "x-enum-from": "jira.list_projects",
                    "x-enum-value-path": "$.projects[*].key",
                    "x-enum-label-path": "$.projects[*].name",
                },
                "name": {"type": "string", "description": "Component name."},
                "description": {
                    "type": "string",
                    "description": "Component description.",
                },
                "lead_account_id": _account_id_prop(),
                "assignee_type": {
                    "type": "string",
                    "enum": [
                        "PROJECT_DEFAULT",
                        "COMPONENT_LEAD",
                        "PROJECT_LEAD",
                        "UNASSIGNED",
                    ],
                    "description": "Default assignee for issues with this component.",
                },
            },
            "required": ["project_key", "name"],
        },
        "required_scopes": ["manage:jira-project"],
        "destructive": True,
    },
    {
        "capability_id": "jira.update_component",
        "provider": "jira",
        "description": "Change a component's name, description, lead or default assignee type",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "component_id": {
                    "type": "string",
                    "description": "Component ID, from list_project_components.",
                },
                "name": {"type": "string", "description": "New component name."},
                "description": {
                    "type": "string",
                    "description": "Component description.",
                },
                "lead_account_id": _account_id_prop(),
                "assignee_type": {
                    "type": "string",
                    "enum": [
                        "PROJECT_DEFAULT",
                        "COMPONENT_LEAD",
                        "PROJECT_LEAD",
                        "UNASSIGNED",
                    ],
                    "description": "Default assignee for issues with this component.",
                },
            },
            "required": ["component_id"],
        },
        "required_scopes": ["manage:jira-project"],
        "destructive": True,
    },
    {
        "capability_id": "jira.delete_component",
        "provider": "jira",
        "description": "Delete a component, optionally moving its issues",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "component_id": {
                    "type": "string",
                    "description": "Component ID, from list_project_components.",
                },
                "move_issues_to": {
                    "type": "string",
                    "description": "Component ID to move the issues to.",
                },
            },
            "required": ["component_id"],
        },
        "required_scopes": ["manage:jira-project"],
        "destructive": True,
    },
    {
        "capability_id": "jira.get_component_issue_count",
        "provider": "jira",
        "description": "Count issues that use a component",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "component_id": {
                    "type": "string",
                    "description": "Component ID, from list_project_components.",
                }
            },
            "required": ["component_id"],
        },
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.search_project_versions",
        "provider": "jira",
        "description": "Search versions in a project (paginated)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id_or_key": _project_id_or_key_prop(),
                "query": {
                    "type": "string",
                    "description": "Text to match in name or description.",
                },
                "status": {
                    "type": "string",
                    "description": "Comma-separated statuses: released, unreleased, archived.",
                },
                "order_by": {
                    "type": "string",
                    "description": "Sort field, e.g. -releaseDate.",
                },
                "expand": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Jira expand options to include extra detail in the response.",
                },
                "start_at": _START_AT_PROP,
                "max_results": _MAX_RESULTS_PROP,
            },
            "required": ["project_id_or_key"],
        },
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.get_version",
        "provider": "jira",
        "description": "Get a version with its dates, released and archived flags",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "version_id": {
                    "type": "string",
                    "description": "Version ID, from list_project_versions or search_project_versions.",
                },
                "expand": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Jira expand options to include extra detail in the response.",
                },
            },
            "required": ["version_id"],
        },
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.create_version",
        "provider": "jira",
        "description": "Create a version (release) in a project",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Numeric project ID, from list_projects.",
                },
                "name": {"type": "string", "description": "Version name."},
                "description": {
                    "type": "string",
                    "description": "Version description.",
                },
                "start_date": {
                    "type": "string",
                    "description": "Start date, YYYY-MM-DD.",
                    "format": "date",
                },
                "release_date": {
                    "type": "string",
                    "description": "Release date, YYYY-MM-DD.",
                    "format": "date",
                },
                "released": {
                    "type": "boolean",
                    "description": "Mark the version as released.",
                },
                "archived": {
                    "type": "boolean",
                    "description": "Mark the version as archived.",
                },
            },
            "required": ["project_id", "name"],
        },
        "required_scopes": ["manage:jira-project"],
        "destructive": True,
    },
    {
        "capability_id": "jira.update_version",
        "provider": "jira",
        "description": "Update or release a version",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "version_id": {
                    "type": "string",
                    "description": "Version ID, from list_project_versions or search_project_versions.",
                },
                "name": {"type": "string", "description": "New version name."},
                "description": {
                    "type": "string",
                    "description": "Version description.",
                },
                "start_date": {
                    "type": "string",
                    "description": "Start date, YYYY-MM-DD.",
                    "format": "date",
                },
                "release_date": {
                    "type": "string",
                    "description": "Release date, YYYY-MM-DD.",
                    "format": "date",
                },
                "released": {
                    "type": "boolean",
                    "description": "Mark the version as released.",
                },
                "archived": {
                    "type": "boolean",
                    "description": "Mark the version as archived.",
                },
            },
            "required": ["version_id"],
        },
        "required_scopes": ["manage:jira-project"],
        "destructive": True,
    },
    {
        "capability_id": "jira.delete_version",
        "provider": "jira",
        "description": "Delete a version, optionally moving its issues to another",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "version_id": {
                    "type": "string",
                    "description": "Version ID, from list_project_versions or search_project_versions.",
                },
                "move_fix_issues_to": {
                    "type": "string",
                    "description": "Version ID that takes over fixVersion issues.",
                },
                "move_affected_issues_to": {
                    "type": "string",
                    "description": "Version ID that takes over affectedVersion issues.",
                },
            },
            "required": ["version_id"],
        },
        "required_scopes": ["manage:jira-project"],
        "destructive": True,
    },
    {
        "capability_id": "jira.merge_versions",
        "provider": "jira",
        "description": "Merge a version into another and delete it",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "version_id": {
                    "type": "string",
                    "description": "Version ID, from list_project_versions or search_project_versions.",
                },
                "move_issues_to": {
                    "type": "string",
                    "description": "Version ID that receives the issues.",
                },
            },
            "required": ["version_id", "move_issues_to"],
        },
        "required_scopes": ["manage:jira-project"],
        "destructive": True,
    },
    {
        "capability_id": "jira.move_version",
        "provider": "jira",
        "description": "Reorder a version in its project",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "version_id": {
                    "type": "string",
                    "description": "Version ID, from list_project_versions or search_project_versions.",
                },
                "position": {
                    "type": "string",
                    "enum": ["Earlier", "Later", "First", "Last"],
                    "description": "Where to move the version.",
                },
            },
            "required": ["version_id", "position"],
        },
        "required_scopes": ["manage:jira-project"],
        "destructive": True,
    },
    {
        "capability_id": "jira.get_version_issue_counts",
        "provider": "jira",
        "description": "Count fixed, affected and unresolved issues of a version",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "version_id": {
                    "type": "string",
                    "description": "Version ID, from list_project_versions or search_project_versions.",
                }
            },
            "required": ["version_id"],
        },
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.list_version_related_work",
        "provider": "jira",
        "description": "List related work items linked to a version",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "version_id": {
                    "type": "string",
                    "description": "Version ID, from list_project_versions or search_project_versions.",
                }
            },
            "required": ["version_id"],
        },
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.create_version_related_work",
        "provider": "jira",
        "description": "Link related work to a version",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "version_id": {
                    "type": "string",
                    "description": "Version ID, from list_project_versions or search_project_versions.",
                },
                "category": {
                    "type": "string",
                    "description": "Category of the related work, e.g. Design or Communication.",
                },
                "title": {
                    "type": "string",
                    "description": "Title of the related work.",
                },
                "url": {"type": "string", "description": "Link to the related work."},
            },
            "required": ["version_id", "category"],
        },
        "required_scopes": ["write:jira-work"],
        "destructive": True,
    },
    {
        "capability_id": "jira.update_version_related_work",
        "provider": "jira",
        "description": "Update related work linked to a version",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "version_id": {
                    "type": "string",
                    "description": "Version ID, from list_project_versions or search_project_versions.",
                },
                "related_work_id": {
                    "type": "string",
                    "description": "Related work ID, from list_version_related_work.",
                },
                "category": {
                    "type": "string",
                    "description": "Category of the related work, e.g. Design or Communication.",
                },
                "title": {
                    "type": "string",
                    "description": "Title of the related work.",
                },
                "url": {"type": "string", "description": "Link to the related work."},
            },
            "required": ["version_id", "related_work_id", "category"],
        },
        "required_scopes": ["write:jira-work"],
        "destructive": True,
    },
    {
        "capability_id": "jira.delete_version_related_work",
        "provider": "jira",
        "description": "Remove related work from a version",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "version_id": {
                    "type": "string",
                    "description": "Version ID, from list_project_versions or search_project_versions.",
                },
                "related_work_id": {
                    "type": "string",
                    "description": "Related work ID, from list_version_related_work.",
                },
            },
            "required": ["version_id", "related_work_id"],
        },
        "required_scopes": ["write:jira-work"],
        "destructive": True,
    },
    {
        "capability_id": "jira.list_all_issue_types",
        "provider": "jira",
        "description": "List all issue types you can see",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.get_issue_type",
        "provider": "jira",
        "description": "Get an issue type with its name, hierarchy level and avatar",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "issue_type_id": {
                    "type": "string",
                    "description": "Issue type ID, from list_all_issue_types.",
                    "x-enum-from": "jira.list_all_issue_types",
                    "x-enum-value-path": "$.issue_types[*].id",
                    "x-enum-label-path": "$.issue_types[*].name",
                }
            },
            "required": ["issue_type_id"],
        },
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.list_alternative_issue_types",
        "provider": "jira",
        "description": "List issue types an issue type can be changed to",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "issue_type_id": {
                    "type": "string",
                    "description": "Issue type ID, from list_all_issue_types.",
                    "x-enum-from": "jira.list_all_issue_types",
                    "x-enum-value-path": "$.issue_types[*].id",
                    "x-enum-label-path": "$.issue_types[*].name",
                }
            },
            "required": ["issue_type_id"],
        },
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.get_priority",
        "provider": "jira",
        "description": "Get an issue priority by ID",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "priority_id": {
                    "type": "string",
                    "description": "Priority ID, from list_priorities.",
                    "x-enum-from": "jira.list_priorities",
                    "x-enum-value-path": "$.priorities[*].id",
                    "x-enum-label-path": "$.priorities[*].name",
                }
            },
            "required": ["priority_id"],
        },
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.search_priorities",
        "provider": "jira",
        "description": "Search issue priorities (paginated)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Only return these IDs.",
                },
                "project_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Only priorities used in these project IDs.",
                },
                "priority_name": {
                    "type": "string",
                    "description": "Text to match in the priority name.",
                },
                "only_default": {
                    "type": "boolean",
                    "description": "Only return the default priority.",
                },
                "start_at": _START_AT_PROP,
                "max_results": _MAX_RESULTS_PROP,
            },
        },
        "required_scopes": ["manage:jira-configuration"],
    },
    {
        "capability_id": "jira.search_resolutions",
        "provider": "jira",
        "description": "Search issue resolutions (paginated)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Only return these IDs.",
                },
                "only_default": {
                    "type": "boolean",
                    "description": "Only return the default resolution.",
                },
                "start_at": _START_AT_PROP,
                "max_results": _MAX_RESULTS_PROP,
            },
        },
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.get_resolution",
        "provider": "jira",
        "description": "Get an issue resolution by ID",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "resolution_id": {
                    "type": "string",
                    "description": "Resolution ID, from search_resolutions.",
                    "x-enum-from": "jira.search_resolutions",
                    "x-enum-value-path": "$.resolutions[*].id",
                    "x-enum-label-path": "$.resolutions[*].name",
                }
            },
            "required": ["resolution_id"],
        },
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.get_status",
        "provider": "jira",
        "description": "Get a workflow status by ID or name",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "status_id_or_name": {
                    "type": "string",
                    "description": "Status ID or name, from list_statuses.",
                }
            },
            "required": ["status_id_or_name"],
        },
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.search_statuses",
        "provider": "jira",
        "description": "Search workflow statuses (paginated, admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Only statuses used in this project ID.",
                },
                "search_string": {
                    "type": "string",
                    "description": "Text to match in the status name.",
                },
                "status_category": {
                    "type": "string",
                    "enum": ["TODO", "IN_PROGRESS", "DONE"],
                    "description": "Only statuses in this category.",
                },
                "include_global_statuses": {
                    "type": "boolean",
                    "description": "With project_id, also include global statuses.",
                },
                "start_at": _START_AT_PROP,
                "max_results": {
                    "type": "integer",
                    "description": "Maximum results per page (Jira caps at 200).",
                    "minimum": 1,
                    "maximum": 200,
                    "default": 50,
                },
            },
        },
        "required_scopes": ["manage:jira-configuration"],
    },
    {
        "capability_id": "jira.list_status_categories",
        "provider": "jira",
        "description": "List status categories (To Do, In Progress, Done)",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.get_status_category",
        "provider": "jira",
        "description": "Get a status category by ID or key",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "status_category_id_or_key": {
                    "type": "string",
                    "description": "Status category ID or key, from list_status_categories.",
                    "x-enum-from": "jira.list_status_categories",
                    "x-enum-value-path": "$.status_categories[*].key",
                    "x-enum-label-path": "$.status_categories[*].name",
                }
            },
            "required": ["status_category_id_or_key"],
        },
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.search_fields",
        "provider": "jira",
        "description": "Search system and custom fields (paginated)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "types": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Field types to include: custom or system.",
                },
                "ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Only these field IDs, e.g. customfield_10010.",
                },
                "query": {
                    "type": "string",
                    "description": "Text to match in field name or description.",
                },
                "order_by": {
                    "type": "string",
                    "description": "Sort field, e.g. name or -lastUsed.",
                },
                "project_ids": {
                    "type": "array",
                    "items": {"type": "integer"},
                    "description": "Only fields used in these project IDs.",
                },
                "expand": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Jira expand options to include extra detail in the response.",
                },
                "trashed": {
                    "type": "boolean",
                    "description": "Search fields in the trash instead. Cannot be used with types or project_ids.",
                },
                "start_at": _START_AT_PROP,
                "max_results": _MAX_RESULTS_PROP,
            },
        },
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.get_user",
        "provider": "jira",
        "description": "Get a user by Atlassian accountId",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_id": _account_id_prop(),
                "expand": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Use groups or applicationRoles.",
                },
            },
            "required": ["account_id"],
        },
        "required_scopes": ["read:jira-user"],
    },
    {
        "capability_id": "jira.bulk_get_users",
        "provider": "jira",
        "description": "Get up to 50 users by accountId",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Atlassian accountIds, from search_users.",
                },
                "start_at": _START_AT_PROP,
                "max_results": {
                    "type": "integer",
                    "description": "Maximum users per page (Jira caps at 50).",
                    "minimum": 1,
                    "maximum": 50,
                    "default": 10,
                },
            },
            "required": ["account_ids"],
        },
        "required_scopes": ["read:jira-user"],
    },
    {
        "capability_id": "jira.list_users",
        "provider": "jira",
        "description": "List all users on the site, including app users",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "start_at": _START_AT_PROP,
                "max_results": {
                    "type": "integer",
                    "description": "Maximum users per page (Jira caps at 1000).",
                    "minimum": 1,
                    "maximum": 1000,
                    "default": 50,
                },
            },
        },
        "required_scopes": ["read:jira-user"],
    },
    {
        "capability_id": "jira.find_assignable_users",
        "provider": "jira",
        "description": "Find users who can be assigned issues in a project or issue",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "Text to match against display name or email.",
                },
                "account_id": _account_id_prop(),
                "project": _project_id_or_key_prop(),
                "issue_key": {
                    "type": "string",
                    "description": "Issue key such as PROJ-123.",
                },
                "action_descriptor_id": {
                    "type": "integer",
                    "description": "Workflow transition ID, for assignees during a transition.",
                },
                "start_at": _START_AT_PROP,
                "max_results": _MAX_RESULTS_PROP,
            },
        },
        "required_scopes": ["read:jira-user"],
    },
    {
        "capability_id": "jira.find_bulk_assignable_users",
        "provider": "jira",
        "description": "Find users assignable in all of several projects",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_keys": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Project keys, from list_projects.",
                },
                "query": {
                    "type": "string",
                    "description": "Text to match against display name or email.",
                },
                "account_id": _account_id_prop(),
                "start_at": _START_AT_PROP,
                "max_results": _MAX_RESULTS_PROP,
            },
            "required": ["project_keys"],
        },
        "required_scopes": ["read:jira-user"],
    },
    {
        "capability_id": "jira.find_users_for_picker",
        "provider": "jira",
        "description": "Find users for a picker with highlighted matches",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "Text to match against display name or email.",
                },
                "max_results": _max_results_prop(50, 1000),
                "show_avatar": {
                    "type": "boolean",
                    "description": "Include avatar URLs.",
                },
                "exclude_account_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "accountIds to leave out of the results.",
                },
            },
            "required": ["query"],
        },
        "required_scopes": ["read:jira-user"],
    },
    {
        "capability_id": "jira.find_users_by_query",
        "provider": "jira",
        "description": "Find users with a structured query, e.g. is assignee of PROJ",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "Structured user query, e.g. is assignee of PROJ.",
                },
                "start_at": _START_AT_PROP,
                "max_results": _MAX_RESULTS_PROP,
            },
            "required": ["query"],
        },
        "required_scopes": ["read:jira-user"],
    },
    {
        "capability_id": "jira.find_users_with_permissions",
        "provider": "jira",
        "description": "Find users holding permissions in a project or issue",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "permissions": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Permission keys such as BROWSE_PROJECTS or EDIT_ISSUES.",
                },
                "query": {
                    "type": "string",
                    "description": "Text to match against display name or email.",
                },
                "account_id": _account_id_prop(),
                "project_key": {
                    "type": "string",
                    "description": "Project key, from list_projects.",
                },
                "issue_key": {
                    "type": "string",
                    "description": "Issue key such as PROJ-123.",
                },
                "start_at": _START_AT_PROP,
                "max_results": _MAX_RESULTS_PROP,
            },
            "required": ["permissions"],
        },
        "required_scopes": ["read:jira-user"],
    },
    {
        "capability_id": "jira.find_users_with_browse_permission",
        "provider": "jira",
        "description": "Find users who can see a project or issue",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "Text to match against display name or email.",
                },
                "account_id": _account_id_prop(),
                "project_key": {
                    "type": "string",
                    "description": "Project key, from list_projects.",
                },
                "issue_key": {
                    "type": "string",
                    "description": "Issue key such as PROJ-123.",
                },
                "start_at": _START_AT_PROP,
                "max_results": _MAX_RESULTS_PROP,
            },
        },
        "required_scopes": ["read:jira-user"],
    },
    {
        "capability_id": "jira.find_users_and_groups",
        "provider": "jira",
        "description": "Find users and groups matching text in one call",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "Text to match against display name or email.",
                },
                "max_results": _max_results_prop(50, 1000),
                "show_avatar": {
                    "type": "boolean",
                    "description": "Include avatar URLs.",
                },
                "field_id": {
                    "type": "string",
                    "description": "Custom field ID to scope the search to.",
                },
                "project_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Project IDs to scope the search to.",
                },
                "issue_type_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Issue type IDs to scope the search to.",
                },
            },
            "required": ["query"],
        },
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.list_user_groups",
        "provider": "jira",
        "description": "List the groups a user belongs to",
        "parameter_schema": {
            "type": "object",
            "properties": {"account_id": _account_id_prop()},
            "required": ["account_id"],
        },
        "required_scopes": ["read:jira-user"],
    },
    {
        "capability_id": "jira.get_user_default_columns",
        "provider": "jira",
        "description": "Get the issue navigator columns for a user",
        "parameter_schema": {
            "type": "object",
            "properties": {"account_id": _account_id_prop()},
        },
        "required_scopes": ["read:jira-user"],
    },
    {
        "capability_id": "jira.list_user_property_keys",
        "provider": "jira",
        "description": "List property keys stored on a user",
        "parameter_schema": {
            "type": "object",
            "properties": {"account_id": _account_id_prop()},
            "required": ["account_id"],
        },
        "required_scopes": ["read:jira-user"],
    },
    {
        "capability_id": "jira.get_user_property",
        "provider": "jira",
        "description": "Get a property value stored on a user",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_id": _account_id_prop(),
                "property_key": {
                    "type": "string",
                    "description": "Entity property key, from the matching list property keys capability.",
                },
            },
            "required": ["account_id", "property_key"],
        },
        "required_scopes": ["read:jira-user"],
    },
    {
        "capability_id": "jira.set_user_property",
        "provider": "jira",
        "description": "Set a property value on a user",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_id": _account_id_prop(),
                "property_key": {
                    "type": "string",
                    "description": "Property key to write.",
                },
                "value": {"description": "JSON value to store under the property key."},
            },
            "required": ["account_id", "property_key", "value"],
        },
        "required_scopes": ["write:jira-work"],
        "destructive": True,
    },
    {
        "capability_id": "jira.delete_user_property",
        "provider": "jira",
        "description": "Remove one property key and its JSON value from a user",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_id": _account_id_prop(),
                "property_key": {
                    "type": "string",
                    "description": "Entity property key, from the matching list property keys capability.",
                },
            },
            "required": ["account_id", "property_key"],
        },
        "required_scopes": ["write:jira-work"],
        "destructive": True,
    },
    {
        "capability_id": "jira.find_groups",
        "provider": "jira",
        "description": "Find groups by name",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "Text to match in group names.",
                },
                "account_id": _account_id_prop(),
                "exclude": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Group names to leave out.",
                },
                "exclude_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Group IDs to leave out.",
                },
                "case_insensitive": {
                    "type": "boolean",
                    "description": "Match names case-insensitively.",
                },
                "max_results": _max_results_prop(50, 1000),
            },
        },
        "required_scopes": ["read:jira-user"],
    },
    {
        "capability_id": "jira.bulk_get_groups",
        "provider": "jira",
        "description": "Get groups by ID or name (paginated)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "group_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Group IDs, from find_groups.",
                },
                "group_names": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Group names, from find_groups.",
                },
                "access_type": {
                    "type": "string",
                    "enum": ["site-admin", "admin", "user"],
                    "description": "Only groups with this application access.",
                },
                "application_key": {
                    "type": "string",
                    "description": "Application key for access_type, e.g. jira-software.",
                },
                "start_at": _START_AT_PROP,
                "max_results": _MAX_RESULTS_PROP,
            },
        },
        "required_scopes": ["read:jira-user"],
    },
    {
        "capability_id": "jira.list_group_members",
        "provider": "jira",
        "description": "List users in a group (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "group_id": _group_id_prop(),
                "include_inactive_users": {
                    "type": "boolean",
                    "description": "Include deactivated users.",
                },
                "start_at": _START_AT_PROP,
                "max_results": _MAX_RESULTS_PROP,
            },
            "required": ["group_id"],
        },
        "required_scopes": ["manage:jira-configuration"],
    },
    {
        "capability_id": "jira.create_group",
        "provider": "jira",
        "description": "Create a group (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "Name of the new group."}
            },
            "required": ["name"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.delete_group",
        "provider": "jira",
        "description": "Delete a group (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "group_id": _group_id_prop(),
                "swap_group_id": {
                    "type": "string",
                    "description": "Group ID that takes over restrictions held by the deleted group.",
                },
            },
            "required": ["group_id"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.add_user_to_group",
        "provider": "jira",
        "description": "Add a user to a group (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "group_id": _group_id_prop(),
                "account_id": _account_id_prop(),
            },
            "required": ["group_id", "account_id"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.remove_user_from_group",
        "provider": "jira",
        "description": "Remove a user from a group (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "group_id": _group_id_prop(),
                "account_id": _account_id_prop(),
            },
            "required": ["group_id", "account_id"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.get_my_preference",
        "provider": "jira",
        "description": "Get one of your user preferences",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "key": {
                    "type": "string",
                    "description": "Preference key, e.g. jira.user.locale.",
                }
            },
            "required": ["key"],
        },
        "required_scopes": ["manage:jira-configuration"],
    },
    {
        "capability_id": "jira.set_my_preference",
        "provider": "jira",
        "description": "Set one of your user preferences",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "key": {
                    "type": "string",
                    "description": "Preference key, e.g. jira.user.locale.",
                },
                "value": {"type": "string", "description": "New preference value."},
            },
            "required": ["key", "value"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.delete_my_preference",
        "provider": "jira",
        "description": "Reset one of your user preferences",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "key": {
                    "type": "string",
                    "description": "Preference key, e.g. jira.user.locale.",
                }
            },
            "required": ["key"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.get_my_locale",
        "provider": "jira",
        "description": "Get your locale setting",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["manage:jira-configuration"],
    },
    {
        "capability_id": "jira.list_audit_records",
        "provider": "jira",
        "description": "List audit log records (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "offset": {
                    "type": "integer",
                    "description": "Number of records to skip.",
                    "minimum": 0,
                    "default": 0,
                },
                "limit": {
                    "type": "integer",
                    "description": "Maximum records to return (Jira caps at 1000).",
                    "minimum": 1,
                    "maximum": 1000,
                    "default": 100,
                },
                "filter": {
                    "type": "string",
                    "description": "Text to match in the records.",
                },
                "from": {
                    "type": "string",
                    "description": "Only records on or after this ISO 8601 time.",
                },
                "to": {
                    "type": "string",
                    "description": "Only records on or before this ISO 8601 time.",
                },
            },
        },
        "required_scopes": ["manage:jira-configuration"],
    },
    {
        "capability_id": "jira.list_application_roles",
        "provider": "jira",
        "description": "List application roles and seat usage (admin)",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["manage:jira-configuration"],
    },
    {
        "capability_id": "jira.get_application_role",
        "provider": "jira",
        "description": "Get an application role by key (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "key": {
                    "type": "string",
                    "description": "Application role key, from list_application_roles.",
                    "x-enum-from": "jira.list_application_roles",
                    "x-enum-value-path": "$.application_roles[*].key",
                    "x-enum-label-path": "$.application_roles[*].name",
                }
            },
            "required": ["key"],
        },
        "required_scopes": ["manage:jira-configuration"],
    },
    {
        "capability_id": "jira.search_filters",
        "provider": "jira",
        "description": "Search saved filters (paginated)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "filter_name": {
                    "type": "string",
                    "description": "Text to match in filter names.",
                },
                "account_id": _account_id_prop(),
                "group_id": _group_id_prop(),
                "project_id": {
                    "type": "string",
                    "description": "Only filters shared with this project ID.",
                },
                "ids": {
                    "type": "array",
                    "items": {"type": "integer"},
                    "description": "Only these filter IDs.",
                },
                "order_by": {
                    "type": "string",
                    "description": "Sort field, e.g. name or -favourite_count.",
                },
                "is_substring_match": {
                    "type": "boolean",
                    "description": "Match filter_name as a substring.",
                },
                "expand": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Jira expand options to include extra detail in the response.",
                },
                "start_at": _START_AT_PROP,
                "max_results": _MAX_RESULTS_PROP,
            },
        },
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.get_filter",
        "provider": "jira",
        "description": "Get a saved filter by ID",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "filter_id": _filter_id_prop(),
                "expand": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Jira expand options to include extra detail in the response.",
                },
            },
            "required": ["filter_id"],
        },
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.list_favourite_filters",
        "provider": "jira",
        "description": "List your favourite filters",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "expand": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Jira expand options to include extra detail in the response.",
                }
            },
        },
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.list_my_filters",
        "provider": "jira",
        "description": "List filters you own",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "include_favourites": {
                    "type": "boolean",
                    "description": "Also include filters you favourited.",
                },
                "expand": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Jira expand options to include extra detail in the response.",
                },
            },
        },
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.create_filter",
        "provider": "jira",
        "description": "Create a saved filter",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "Filter name."},
                "jql": {"type": "string", "description": "JQL query the filter runs."},
                "description": {"type": "string", "description": "Filter description."},
                "favourite": {
                    "type": "boolean",
                    "description": "Add the filter to your favourites.",
                },
                "share_permissions": {
                    "type": "array",
                    "description": "Grants, each a type plus the project, role, group or user it names.",
                    "items": _share_permission_item(),
                },
                "edit_permissions": {
                    "type": "array",
                    "description": "Grants, each a type plus the project, role, group or user it names.",
                    "items": _share_permission_item(),
                },
            },
            "required": ["name"],
        },
        "required_scopes": ["write:jira-work"],
        "destructive": True,
    },
    {
        "capability_id": "jira.update_filter",
        "provider": "jira",
        "description": "Update a saved filter's name, JQL or sharing",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "filter_id": _filter_id_prop(),
                "name": {"type": "string", "description": "Filter name."},
                "jql": {"type": "string", "description": "JQL query the filter runs."},
                "description": {"type": "string", "description": "Filter description."},
                "favourite": {
                    "type": "boolean",
                    "description": "Add the filter to your favourites.",
                },
                "share_permissions": {
                    "type": "array",
                    "description": "Grants, each a type plus the project, role, group or user it names.",
                    "items": _share_permission_item(),
                },
                "edit_permissions": {
                    "type": "array",
                    "description": "Grants, each a type plus the project, role, group or user it names.",
                    "items": _share_permission_item(),
                },
            },
            "required": ["filter_id", "name"],
        },
        "required_scopes": ["write:jira-work"],
        "destructive": True,
    },
    {
        "capability_id": "jira.delete_filter",
        "provider": "jira",
        "description": "Delete a saved filter",
        "parameter_schema": {
            "type": "object",
            "properties": {"filter_id": _filter_id_prop()},
            "required": ["filter_id"],
        },
        "required_scopes": ["write:jira-work"],
        "destructive": True,
    },
    {
        "capability_id": "jira.add_filter_favourite",
        "provider": "jira",
        "description": "Add a filter to your favourites",
        "parameter_schema": {
            "type": "object",
            "properties": {"filter_id": _filter_id_prop()},
            "required": ["filter_id"],
        },
        "required_scopes": ["write:jira-work"],
        "destructive": True,
    },
    {
        "capability_id": "jira.remove_filter_favourite",
        "provider": "jira",
        "description": "Remove a filter from your favourites",
        "parameter_schema": {
            "type": "object",
            "properties": {"filter_id": _filter_id_prop()},
            "required": ["filter_id"],
        },
        "required_scopes": ["write:jira-work"],
        "destructive": True,
    },
    {
        "capability_id": "jira.get_filter_columns",
        "provider": "jira",
        "description": "Get the issue navigator columns of a filter",
        "parameter_schema": {
            "type": "object",
            "properties": {"filter_id": _filter_id_prop()},
            "required": ["filter_id"],
        },
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.set_filter_columns",
        "provider": "jira",
        "description": "Set the issue navigator columns of a filter",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "filter_id": _filter_id_prop(),
                "columns": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Field IDs to show as columns, from list_fields.",
                },
            },
            "required": ["filter_id", "columns"],
        },
        "required_scopes": ["write:jira-work"],
        "destructive": True,
    },
    {
        "capability_id": "jira.reset_filter_columns",
        "provider": "jira",
        "description": "Reset a filter's columns to the default",
        "parameter_schema": {
            "type": "object",
            "properties": {"filter_id": _filter_id_prop()},
            "required": ["filter_id"],
        },
        "required_scopes": ["write:jira-work"],
        "destructive": True,
    },
    {
        "capability_id": "jira.change_filter_owner",
        "provider": "jira",
        "description": "Transfer a filter to another owner",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "filter_id": _filter_id_prop(),
                "account_id": _account_id_prop(),
            },
            "required": ["filter_id", "account_id"],
        },
        "required_scopes": ["write:jira-work"],
        "destructive": True,
    },
    {
        "capability_id": "jira.list_filter_share_permissions",
        "provider": "jira",
        "description": "List who a filter is shared with",
        "parameter_schema": {
            "type": "object",
            "properties": {"filter_id": _filter_id_prop()},
            "required": ["filter_id"],
        },
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.get_filter_share_permission",
        "provider": "jira",
        "description": "Get one share grant of a filter: its type and the project, group or role",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "filter_id": _filter_id_prop(),
                "permission_id": {
                    "type": "string",
                    "description": "Share permission ID, from list_filter_share_permissions.",
                },
            },
            "required": ["filter_id", "permission_id"],
        },
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.add_filter_share_permission",
        "provider": "jira",
        "description": "Share a filter with a project, role, group or user",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "filter_id": _filter_id_prop(),
                "type": {
                    "type": "string",
                    "enum": [
                        "global",
                        "authenticated",
                        "group",
                        "project",
                        "projectRole",
                        "user",
                    ],
                    "description": "Who to share with.",
                },
                "project_id": {
                    "type": "string",
                    "description": "Project ID when type is project or projectRole.",
                },
                "project_role_id": {
                    "type": "string",
                    "description": "Project role ID when type is projectRole.",
                },
                "group_id": _group_id_prop(),
                "account_id": _account_id_prop(),
                "rights": {
                    "type": "integer",
                    "description": "1 to view, 3 to view and edit.",
                },
            },
            "required": ["filter_id", "type"],
        },
        "required_scopes": ["write:jira-work"],
        "destructive": True,
    },
    {
        "capability_id": "jira.delete_filter_share_permission",
        "provider": "jira",
        "description": "Stop sharing a filter with one audience",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "filter_id": _filter_id_prop(),
                "permission_id": {
                    "type": "string",
                    "description": "Share permission ID, from list_filter_share_permissions.",
                },
            },
            "required": ["filter_id", "permission_id"],
        },
        "required_scopes": ["write:jira-work"],
        "destructive": True,
    },
    {
        "capability_id": "jira.get_default_share_scope",
        "provider": "jira",
        "description": "Get the default sharing for new filters and dashboards",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.set_default_share_scope",
        "provider": "jira",
        "description": "Set the default sharing for new filters and dashboards",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "scope": {
                    "type": "string",
                    "enum": ["GLOBAL", "AUTHENTICATED", "PRIVATE"],
                    "description": "Default sharing.",
                }
            },
            "required": ["scope"],
        },
        "required_scopes": ["write:jira-work"],
        "destructive": True,
    },
    {
        "capability_id": "jira.list_dashboards",
        "provider": "jira",
        "description": "List dashboards, or only yours or your favourites",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "filter": {
                    "type": "string",
                    "enum": ["my", "favourite"],
                    "description": "Limit to dashboards you own or favourited.",
                },
                "start_at": _START_AT_PROP,
                "max_results": _max_results_prop(20, 1000),
            },
        },
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.search_dashboards",
        "provider": "jira",
        "description": "Search dashboards (paginated)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "dashboard_name": {
                    "type": "string",
                    "description": "Text to match in dashboard names.",
                },
                "account_id": _account_id_prop(),
                "group_id": _group_id_prop(),
                "project_id": {
                    "type": "string",
                    "description": "Only dashboards shared with this project ID.",
                },
                "order_by": {
                    "type": "string",
                    "description": "Sort field, e.g. name or -favourite_count.",
                },
                "status": {
                    "type": "string",
                    "enum": ["active", "archived", "deleted"],
                    "description": "Dashboard status.",
                },
                "expand": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Jira expand options to include extra detail in the response.",
                },
                "start_at": _START_AT_PROP,
                "max_results": _MAX_RESULTS_PROP,
            },
        },
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.get_dashboard",
        "provider": "jira",
        "description": "Get a dashboard with its owner, view URL and share and edit grants",
        "parameter_schema": {
            "type": "object",
            "properties": {"dashboard_id": _dashboard_id_prop()},
            "required": ["dashboard_id"],
        },
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.create_dashboard",
        "provider": "jira",
        "description": "Create a dashboard; it is private unless share permissions are given",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "Dashboard name."},
                "description": {
                    "type": "string",
                    "description": "Dashboard description.",
                },
                "share_permissions": {
                    "type": "array",
                    "description": "Grants, each a type plus the project, role, group or user it names.",
                    "items": _share_permission_item(),
                },
                "edit_permissions": {
                    "type": "array",
                    "description": "Grants, each a type plus the project, role, group or user it names.",
                    "items": _share_permission_item(),
                },
                "extend_admin_permissions": {
                    "type": "boolean",
                    "description": "Let admins act on dashboards they cannot see.",
                },
            },
            "required": ["name"],
        },
        "required_scopes": ["write:jira-work"],
        "destructive": True,
    },
    {
        "capability_id": "jira.update_dashboard",
        "provider": "jira",
        "description": "Replace a dashboard's name, description and sharing. Omitted sharing lists keep their current value",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "dashboard_id": _dashboard_id_prop(),
                "name": {"type": "string", "description": "Dashboard name."},
                "description": {
                    "type": "string",
                    "description": "Dashboard description.",
                },
                "share_permissions": {
                    "type": "array",
                    "description": "New view grants; omit to keep the current ones, pass [] to make private.",
                    "items": _share_permission_item(),
                },
                "edit_permissions": {
                    "type": "array",
                    "description": "New edit grants; omit to keep the current ones, pass [] to clear.",
                    "items": _share_permission_item(),
                },
                "extend_admin_permissions": {
                    "type": "boolean",
                    "description": "Let admins act on dashboards they cannot see.",
                },
            },
            "required": ["dashboard_id", "name"],
        },
        "required_scopes": ["write:jira-work"],
        "destructive": True,
    },
    {
        "capability_id": "jira.copy_dashboard",
        "provider": "jira",
        "description": "Copy a dashboard under a new name",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "dashboard_id": _dashboard_id_prop(),
                "name": {"type": "string", "description": "Dashboard name."},
                "description": {
                    "type": "string",
                    "description": "Dashboard description.",
                },
                "share_permissions": {
                    "type": "array",
                    "description": "Grants, each a type plus the project, role, group or user it names.",
                    "items": _share_permission_item(),
                },
                "edit_permissions": {
                    "type": "array",
                    "description": "Grants, each a type plus the project, role, group or user it names.",
                    "items": _share_permission_item(),
                },
                "extend_admin_permissions": {
                    "type": "boolean",
                    "description": "Let admins act on dashboards they cannot see.",
                },
            },
            "required": ["dashboard_id", "name"],
        },
        "required_scopes": ["write:jira-work"],
        "destructive": True,
    },
    {
        "capability_id": "jira.delete_dashboard",
        "provider": "jira",
        "description": "Delete a dashboard and its gadgets for every user",
        "parameter_schema": {
            "type": "object",
            "properties": {"dashboard_id": _dashboard_id_prop()},
            "required": ["dashboard_id"],
        },
        "required_scopes": ["write:jira-work"],
        "destructive": True,
    },
    {
        "capability_id": "jira.list_available_gadgets",
        "provider": "jira",
        "description": "List gadgets that can be added to dashboards",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.list_dashboard_gadgets",
        "provider": "jira",
        "description": "List gadgets on a dashboard with position, color and module key",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "dashboard_id": _dashboard_id_prop(),
                "module_keys": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Only gadgets with these module keys.",
                },
                "uris": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Only gadgets with these URIs.",
                },
                "gadget_ids": {
                    "type": "array",
                    "items": {"type": "integer"},
                    "description": "Only these gadget IDs.",
                },
            },
            "required": ["dashboard_id"],
        },
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.add_dashboard_gadget",
        "provider": "jira",
        "description": "Place a gadget on a dashboard by module key or URI",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "dashboard_id": _dashboard_id_prop(),
                "module_key": {
                    "type": "string",
                    "description": "Gadget module key, from list_available_gadgets.",
                },
                "uri": {
                    "type": "string",
                    "description": "Gadget URI, from list_available_gadgets.",
                },
                "ignore_uri_and_module_key_validation": {
                    "type": "boolean",
                    "description": "Skip checking the gadget exists.",
                },
                "title": {"type": "string", "description": "Gadget title."},
                "color": {
                    "type": "string",
                    "enum": [
                        "blue",
                        "red",
                        "yellow",
                        "green",
                        "cyan",
                        "purple",
                        "gray",
                        "white",
                    ],
                    "description": "Gadget color.",
                },
                "column": {
                    "type": "integer",
                    "description": "Column position, starting at 0.",
                },
                "row": {
                    "type": "integer",
                    "description": "Row position, starting at 0.",
                },
            },
            "required": ["dashboard_id"],
        },
        "required_scopes": ["write:jira-work", "read:jira-work"],
        "destructive": True,
    },
    {
        "capability_id": "jira.update_dashboard_gadget",
        "provider": "jira",
        "description": "Change a gadget's title, color or position",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "dashboard_id": _dashboard_id_prop(),
                "gadget_id": {
                    "type": "string",
                    "description": "Gadget ID, from list_dashboard_gadgets.",
                },
                "title": {"type": "string", "description": "Gadget title."},
                "color": {
                    "type": "string",
                    "enum": [
                        "blue",
                        "red",
                        "yellow",
                        "green",
                        "cyan",
                        "purple",
                        "gray",
                        "white",
                    ],
                    "description": "Gadget color.",
                },
                "column": {
                    "type": "integer",
                    "description": "Column position, starting at 0.",
                },
                "row": {
                    "type": "integer",
                    "description": "Row position, starting at 0.",
                },
            },
            "required": ["dashboard_id", "gadget_id"],
        },
        "required_scopes": ["write:jira-work"],
        "destructive": True,
    },
    {
        "capability_id": "jira.remove_dashboard_gadget",
        "provider": "jira",
        "description": "Take a gadget off a dashboard; other gadgets move up to fill the gap",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "dashboard_id": _dashboard_id_prop(),
                "gadget_id": {
                    "type": "string",
                    "description": "Gadget ID, from list_dashboard_gadgets.",
                },
            },
            "required": ["dashboard_id", "gadget_id"],
        },
        "required_scopes": ["write:jira-work"],
        "destructive": True,
    },
    {
        "capability_id": "jira.list_dashboard_item_property_keys",
        "provider": "jira",
        "description": "List property keys stored on a dashboard gadget",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "dashboard_id": _dashboard_id_prop(),
                "item_id": {
                    "type": "string",
                    "description": "Dashboard item (gadget) ID, from list_dashboard_gadgets.",
                },
            },
            "required": ["dashboard_id", "item_id"],
        },
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.get_dashboard_item_property",
        "provider": "jira",
        "description": "Get a property value stored on a dashboard gadget",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "dashboard_id": _dashboard_id_prop(),
                "item_id": {
                    "type": "string",
                    "description": "Dashboard item (gadget) ID, from list_dashboard_gadgets.",
                },
                "property_key": {
                    "type": "string",
                    "description": "Entity property key, from the matching list property keys capability.",
                },
            },
            "required": ["dashboard_id", "item_id", "property_key"],
        },
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.set_dashboard_item_property",
        "provider": "jira",
        "description": "Set a property value on a dashboard gadget",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "dashboard_id": _dashboard_id_prop(),
                "item_id": {
                    "type": "string",
                    "description": "Dashboard item (gadget) ID, from list_dashboard_gadgets.",
                },
                "property_key": {
                    "type": "string",
                    "description": "Property key to write.",
                },
                "value": {"description": "JSON value to store under the property key."},
            },
            "required": ["dashboard_id", "item_id", "property_key", "value"],
        },
        "required_scopes": ["write:jira-work"],
        "destructive": True,
    },
    {
        "capability_id": "jira.delete_dashboard_item_property",
        "provider": "jira",
        "description": "Delete a property from a dashboard gadget",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "dashboard_id": _dashboard_id_prop(),
                "item_id": {
                    "type": "string",
                    "description": "Dashboard item (gadget) ID, from list_dashboard_gadgets.",
                },
                "property_key": {
                    "type": "string",
                    "description": "Entity property key, from the matching list property keys capability.",
                },
            },
            "required": ["dashboard_id", "item_id", "property_key"],
        },
        "required_scopes": ["write:jira-work"],
        "destructive": True,
    },
    {
        "capability_id": "jira.list_boards",
        "provider": "jira",
        "description": "List Scrum and Kanban boards",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "type": {
                    "type": "string",
                    "enum": ["scrum", "kanban", "simple"],
                    "description": "Board type.",
                },
                "name": {
                    "type": "string",
                    "description": "Text to match in board names.",
                },
                "project_id_or_key": _project_id_or_key_prop(),
                "filter_id": {
                    "type": "integer",
                    "description": "Only boards built on this filter ID.",
                },
                "include_private": {
                    "type": "boolean",
                    "description": "Include private boards (names only).",
                },
                "order_by": {
                    "type": "string",
                    "description": "Sort field: name, -name or type.",
                },
                "start_at": _START_AT_PROP,
                "max_results": _MAX_RESULTS_PROP,
            },
        },
        "required_scopes": ["read:board-scope:jira-software", "read:project:jira"],
    },
    {
        "capability_id": "jira.get_board",
        "provider": "jira",
        "description": "Get a board's name, type (scrum or kanban) and location",
        "parameter_schema": {
            "type": "object",
            "properties": {"board_id": _board_id_prop()},
            "required": ["board_id"],
        },
        "required_scopes": [
            "read:board-scope:jira-software",
            "read:issue-details:jira",
        ],
    },
    {
        "capability_id": "jira.create_board",
        "provider": "jira",
        "description": "Create a Scrum or Kanban board from a filter",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "Board name."},
                "type": {
                    "type": "string",
                    "enum": ["scrum", "kanban"],
                    "description": "Board type.",
                },
                "filter_id": {
                    "type": "integer",
                    "description": "Saved filter ID the board shows, from search_filters.",
                },
                "location_project_id_or_key": {
                    "type": "string",
                    "description": "Project key or ID to place the board in.",
                },
            },
            "required": ["name", "type", "filter_id"],
        },
        "required_scopes": ["write:board-scope:jira-software"],
        "destructive": True,
    },
    {
        "capability_id": "jira.delete_board",
        "provider": "jira",
        "description": "Delete a board, even one the admin cannot view; its issues are kept",
        "parameter_schema": {
            "type": "object",
            "properties": {"board_id": _board_id_prop()},
            "required": ["board_id"],
        },
        "required_scopes": ["write:board-scope:jira-software"],
        "destructive": True,
    },
    {
        "capability_id": "jira.get_board_by_filter",
        "provider": "jira",
        "description": "List boards that use a saved filter",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "filter_id": _filter_id_prop(),
                "start_at": _START_AT_PROP,
                "max_results": _MAX_RESULTS_PROP,
            },
            "required": ["filter_id"],
        },
        "required_scopes": ["read:board-scope.admin:jira-software"],
    },
    {
        "capability_id": "jira.get_board_configuration",
        "provider": "jira",
        "description": "Get a board's columns, estimation and ranking setup",
        "parameter_schema": {
            "type": "object",
            "properties": {"board_id": _board_id_prop()},
            "required": ["board_id"],
        },
        "required_scopes": [
            "read:board-scope.admin:jira-software",
            "read:project:jira",
        ],
    },
    {
        "capability_id": "jira.list_board_issues",
        "provider": "jira",
        "description": "List issues on a board, optionally narrowed by JQL (token paginated)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "board_id": _board_id_prop(),
                "validate_query": {
                    "type": "boolean",
                    "description": "Validate the jql parameter.",
                },
                "jql": {
                    "type": "string",
                    "description": "Optional JQL to narrow the issues returned.",
                },
                "fields": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Issue field IDs to return, e.g. summary or customfield_10010.",
                },
                "expand": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Jira expand options to include extra detail in the response.",
                },
                "next_page_token": {
                    "type": "string",
                    "description": "Cursor from next_page_token in the previous response.",
                },
                "max_results": _MAX_RESULTS_PROP,
            },
            "required": ["board_id"],
        },
        "required_scopes": [
            "read:board-scope:jira-software",
            "read:issue-details:jira",
        ],
    },
    {
        "capability_id": "jira.list_backlog_issues",
        "provider": "jira",
        "description": "List issues in a board's backlog",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "board_id": _board_id_prop(),
                "validate_query": {
                    "type": "boolean",
                    "description": "Validate the jql parameter.",
                },
                "jql": {
                    "type": "string",
                    "description": "Optional JQL to narrow the issues returned.",
                },
                "fields": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Issue field IDs to return, e.g. summary or customfield_10010.",
                },
                "expand": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Jira expand options to include extra detail in the response.",
                },
                "next_page_token": {
                    "type": "string",
                    "description": "Cursor from next_page_token in the previous response.",
                },
                "max_results": _MAX_RESULTS_PROP,
            },
            "required": ["board_id"],
        },
        "required_scopes": [
            "read:board-scope:jira-software",
            "read:issue-details:jira",
        ],
    },
    {
        "capability_id": "jira.count_board_issues",
        "provider": "jira",
        "description": "Count issues on a board or in its backlog",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "board_id": _board_id_prop(),
                "jql": {
                    "type": "string",
                    "description": "Optional JQL to narrow the issues returned.",
                },
                "backlog": {
                    "type": "boolean",
                    "description": "Count backlog issues instead.",
                },
            },
            "required": ["board_id"],
        },
        "required_scopes": [
            "read:board-scope:jira-software",
            "read:issue-details:jira",
        ],
    },
    {
        "capability_id": "jira.move_issues_to_board",
        "provider": "jira",
        "description": "Move issues from the backlog onto a board and rank them",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "board_id": _board_id_prop(),
                "issues": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Up to 50 issue IDs or keys.",
                },
                "rank_before_issue": {
                    "type": "string",
                    "description": "Issue key to rank the moved issues before.",
                },
                "rank_after_issue": {
                    "type": "string",
                    "description": "Issue key to rank the moved issues after.",
                },
                "rank_custom_field_id": {
                    "type": "integer",
                    "description": "Rank field ID when the site has more than one rank field.",
                },
            },
            "required": ["board_id", "issues"],
        },
        "required_scopes": ["write:board-scope:jira-software"],
        "destructive": True,
    },
    {
        "capability_id": "jira.move_issues_to_backlog",
        "provider": "jira",
        "description": "Move issues to the backlog, removing them from sprints",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "issues": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Up to 50 issue IDs or keys.",
                },
                "board_id": {
                    "type": "integer",
                    "description": "Board whose backlog to use, so issues can be ranked.",
                    "x-enum-from": "jira.list_boards",
                    "x-enum-value-path": "$.boards[*].id",
                    "x-enum-label-path": "$.boards[*].name",
                },
                "rank_before_issue": {
                    "type": "string",
                    "description": "Issue key to rank the moved issues before.",
                },
                "rank_after_issue": {
                    "type": "string",
                    "description": "Issue key to rank the moved issues after.",
                },
                "rank_custom_field_id": {
                    "type": "integer",
                    "description": "Rank field ID when the site has more than one rank field.",
                },
            },
            "required": ["issues"],
        },
        "required_scopes": ["write:board-scope:jira-software"],
        "destructive": True,
    },
    {
        "capability_id": "jira.list_board_epics",
        "provider": "jira",
        "description": "List epics shown on a board, optionally only done or open ones",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "board_id": _board_id_prop(),
                "done": {
                    "type": "boolean",
                    "description": "Filter by whether the epic is done.",
                },
                "start_at": _START_AT_PROP,
                "max_results": _MAX_RESULTS_PROP,
            },
            "required": ["board_id"],
        },
        "required_scopes": ["read:epic:jira-software"],
    },
    {
        "capability_id": "jira.list_board_issues_without_epic",
        "provider": "jira",
        "description": "List board issues that have no epic",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "board_id": _board_id_prop(),
                "jql": {
                    "type": "string",
                    "description": "Optional JQL to narrow the issues returned.",
                },
                "fields": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Issue field IDs to return, e.g. summary or customfield_10010.",
                },
                "expand": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Jira expand options to include extra detail in the response.",
                },
                "next_page_token": {
                    "type": "string",
                    "description": "Cursor from next_page_token in the previous response.",
                },
                "max_results": _MAX_RESULTS_PROP,
            },
            "required": ["board_id"],
        },
        "required_scopes": [
            "read:epic:jira-software",
            "read:issue-details:jira",
            "read:jql:jira",
        ],
    },
    {
        "capability_id": "jira.list_board_epic_issues",
        "provider": "jira",
        "description": "List board issues that belong to an epic",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "board_id": _board_id_prop(),
                "epic_id": {
                    "type": "string",
                    "description": "Epic ID on the board, from list_board_epics.",
                    "x-enum-from": "jira.list_board_epics",
                    "x-enum-from-args": {"board_id": "$param:board_id"},
                    "x-enum-value-path": "$.epics[*].id",
                    "x-enum-label-path": "$.epics[*].name",
                    "x-enum-depends-on": ["board_id"],
                },
                "jql": {
                    "type": "string",
                    "description": "Optional JQL to narrow the issues returned.",
                },
                "fields": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Issue field IDs to return, e.g. summary or customfield_10010.",
                },
                "expand": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Jira expand options to include extra detail in the response.",
                },
                "next_page_token": {
                    "type": "string",
                    "description": "Cursor from next_page_token in the previous response.",
                },
                "max_results": _MAX_RESULTS_PROP,
            },
            "required": ["board_id", "epic_id"],
        },
        "required_scopes": [
            "read:epic:jira-software",
            "read:issue-details:jira",
            "read:jql:jira",
        ],
    },
    {
        "capability_id": "jira.list_board_sprints",
        "provider": "jira",
        "description": "List sprints on a board, filtered by future, active or closed state",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "board_id": _board_id_prop(),
                "state": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Sprint states to include: future, active, closed.",
                },
                "start_at": _START_AT_PROP,
                "max_results": _MAX_RESULTS_PROP,
            },
            "required": ["board_id"],
        },
        "required_scopes": ["read:sprint:jira-software"],
    },
    {
        "capability_id": "jira.list_board_sprint_issues",
        "provider": "jira",
        "description": "List issues of a sprint as shown on one board (token paginated)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "board_id": _board_id_prop(),
                "sprint_id": {
                    "type": "integer",
                    "description": "Sprint ID on the board, from list_board_sprints.",
                    "x-enum-from": "jira.list_board_sprints",
                    "x-enum-from-args": {"board_id": "$param:board_id"},
                    "x-enum-value-path": "$.sprints[*].id",
                    "x-enum-label-path": "$.sprints[*].name",
                    "x-enum-depends-on": ["board_id"],
                },
                "jql": {
                    "type": "string",
                    "description": "Optional JQL to narrow the issues returned.",
                },
                "fields": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Issue field IDs to return, e.g. summary or customfield_10010.",
                },
                "expand": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Jira expand options to include extra detail in the response.",
                },
                "next_page_token": {
                    "type": "string",
                    "description": "Cursor from next_page_token in the previous response.",
                },
                "max_results": _MAX_RESULTS_PROP,
            },
            "required": ["board_id", "sprint_id"],
        },
        "required_scopes": [
            "read:sprint:jira-software",
            "read:issue-details:jira",
            "read:jql:jira",
        ],
    },
    {
        "capability_id": "jira.list_board_versions",
        "provider": "jira",
        "description": "List versions of the projects on a board",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "board_id": _board_id_prop(),
                "released": {
                    "type": "boolean",
                    "description": "Filter by released state.",
                },
                "start_at": _START_AT_PROP,
                "max_results": _MAX_RESULTS_PROP,
            },
            "required": ["board_id"],
        },
        "required_scopes": ["read:board-scope:jira-software"],
    },
    {
        "capability_id": "jira.list_board_projects",
        "provider": "jira",
        "description": "List projects whose issues appear on a board",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "board_id": _board_id_prop(),
                "start_at": _START_AT_PROP,
                "max_results": _MAX_RESULTS_PROP,
            },
            "required": ["board_id"],
        },
        "required_scopes": [
            "read:board-scope.admin:jira-software",
            "read:project:jira",
        ],
    },
    {
        "capability_id": "jira.list_board_features",
        "provider": "jira",
        "description": "List board features and whether they are on",
        "parameter_schema": {
            "type": "object",
            "properties": {"board_id": _board_id_prop()},
            "required": ["board_id"],
        },
        "required_scopes": ["read:board-scope.admin:jira-software"],
    },
    {
        "capability_id": "jira.toggle_board_feature",
        "provider": "jira",
        "description": "Turn a board feature such as estimation on or off",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "board_id": _board_id_prop(),
                "feature": {
                    "type": "string",
                    "description": "Board feature key, from list_board_features.",
                    "x-enum-from": "jira.list_board_features",
                    "x-enum-from-args": {"board_id": "$param:board_id"},
                    "x-enum-value-path": "$.features[*].boardFeature",
                    "x-enum-label-path": "$.features[*].boardFeature",
                    "x-enum-depends-on": ["board_id"],
                },
                "enabling": {
                    "type": "boolean",
                    "description": "True to turn the feature on, false to turn it off.",
                },
            },
            "required": ["board_id", "feature", "enabling"],
        },
        "required_scopes": ["write:board-scope.admin:jira-software"],
        "destructive": True,
    },
    {
        "capability_id": "jira.list_board_quick_filters",
        "provider": "jira",
        "description": "List a board's quick filters with their JQL",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "board_id": _board_id_prop(),
                "start_at": _START_AT_PROP,
                "max_results": _MAX_RESULTS_PROP,
            },
            "required": ["board_id"],
        },
        "required_scopes": ["read:board-scope.admin:jira-software", "read:jql:jira"],
    },
    {
        "capability_id": "jira.get_board_quick_filter",
        "provider": "jira",
        "description": "Get one board quick filter with its name and JQL",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "board_id": _board_id_prop(),
                "quick_filter_id": {
                    "type": "integer",
                    "description": "Quick filter ID, from list_board_quick_filters.",
                    "x-enum-from": "jira.list_board_quick_filters",
                    "x-enum-from-args": {"board_id": "$param:board_id"},
                    "x-enum-value-path": "$.quick_filters[*].id",
                    "x-enum-label-path": "$.quick_filters[*].name",
                    "x-enum-depends-on": ["board_id"],
                },
            },
            "required": ["board_id", "quick_filter_id"],
        },
        "required_scopes": ["read:board-scope.admin:jira-software", "read:jql:jira"],
    },
    {
        "capability_id": "jira.list_board_reports",
        "provider": "jira",
        "description": "List reports available on a board",
        "parameter_schema": {
            "type": "object",
            "properties": {"board_id": _board_id_prop()},
            "required": ["board_id"],
        },
        "required_scopes": ["read:board-scope:jira-software"],
    },
    {
        "capability_id": "jira.list_board_property_keys",
        "provider": "jira",
        "description": "List property keys stored on a board",
        "parameter_schema": {
            "type": "object",
            "properties": {"board_id": _board_id_prop()},
            "required": ["board_id"],
        },
        "required_scopes": ["read:board-scope.admin:jira-software"],
    },
    {
        "capability_id": "jira.get_board_property",
        "provider": "jira",
        "description": "Get a property value stored on a board",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "board_id": _board_id_prop(),
                "property_key": {
                    "type": "string",
                    "description": "Entity property key, from the matching list property keys capability.",
                },
            },
            "required": ["board_id", "property_key"],
        },
        "required_scopes": ["read:board-scope.admin:jira-software"],
    },
    {
        "capability_id": "jira.set_board_property",
        "provider": "jira",
        "description": "Set a property value on a board",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "board_id": _board_id_prop(),
                "property_key": {
                    "type": "string",
                    "description": "Property key to write.",
                },
                "value": {"description": "JSON value to store under the property key."},
            },
            "required": ["board_id", "property_key", "value"],
        },
        "required_scopes": ["write:board-scope.admin:jira-software"],
        "destructive": True,
    },
    {
        "capability_id": "jira.delete_board_property",
        "provider": "jira",
        "description": "Remove one entity property key and its JSON value from a board",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "board_id": _board_id_prop(),
                "property_key": {
                    "type": "string",
                    "description": "Entity property key, from the matching list property keys capability.",
                },
            },
            "required": ["board_id", "property_key"],
        },
        "required_scopes": ["delete:board-scope.admin:jira-software"],
        "destructive": True,
    },
    {
        "capability_id": "jira.get_sprint",
        "provider": "jira",
        "description": "Get a sprint's state, goal and start, end and complete dates",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "sprint_id": {
                    "type": "integer",
                    "description": "Sprint ID, from list_board_sprints.",
                }
            },
            "required": ["sprint_id"],
        },
        "required_scopes": ["read:sprint:jira-software"],
    },
    {
        "capability_id": "jira.create_sprint",
        "provider": "jira",
        "description": "Create a future sprint on a board",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "Sprint name."},
                "board_id": _board_id_prop(),
                "goal": {"type": "string", "description": "Sprint goal."},
                "start_date": {
                    "type": "string",
                    "description": "Start date-time, ISO 8601.",
                },
                "end_date": {
                    "type": "string",
                    "description": "End date-time, ISO 8601.",
                },
            },
            "required": ["name", "board_id"],
        },
        "required_scopes": ["write:sprint:jira-software"],
        "destructive": True,
    },
    {
        "capability_id": "jira.update_sprint",
        "provider": "jira",
        "description": "Update a sprint, or start or close it via state",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "sprint_id": {
                    "type": "integer",
                    "description": "Sprint ID, from list_board_sprints.",
                },
                "name": {"type": "string", "description": "New sprint name."},
                "goal": {"type": "string", "description": "New sprint goal."},
                "state": {
                    "type": "string",
                    "enum": ["future", "active", "closed"],
                    "description": "New state: active starts the sprint, closed completes it.",
                },
                "complete_date": {
                    "type": "string",
                    "description": "Completion date-time, ISO 8601.",
                },
                "start_date": {
                    "type": "string",
                    "description": "Start date-time, ISO 8601.",
                },
                "end_date": {
                    "type": "string",
                    "description": "End date-time, ISO 8601.",
                },
            },
            "required": ["sprint_id"],
        },
        "required_scopes": ["write:sprint:jira-software"],
        "destructive": True,
    },
    {
        "capability_id": "jira.delete_sprint",
        "provider": "jira",
        "description": "Delete a sprint; its issues return to the backlog",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "sprint_id": {
                    "type": "integer",
                    "description": "Sprint ID, from list_board_sprints.",
                }
            },
            "required": ["sprint_id"],
        },
        "required_scopes": ["delete:sprint:jira-software"],
        "destructive": True,
    },
    {
        "capability_id": "jira.list_sprint_issues",
        "provider": "jira",
        "description": "List issues in a sprint, optionally narrowed by JQL (token paginated)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "sprint_id": {
                    "type": "integer",
                    "description": "Sprint ID, from list_board_sprints.",
                },
                "jql": {
                    "type": "string",
                    "description": "Optional JQL to narrow the issues returned.",
                },
                "fields": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Issue field IDs to return, e.g. summary or customfield_10010.",
                },
                "expand": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Jira expand options to include extra detail in the response.",
                },
                "next_page_token": {
                    "type": "string",
                    "description": "Cursor from next_page_token in the previous response.",
                },
                "max_results": _MAX_RESULTS_PROP,
            },
            "required": ["sprint_id"],
        },
        "required_scopes": [
            "read:sprint:jira-software",
            "read:issue-details:jira",
            "read:jql:jira",
        ],
    },
    {
        "capability_id": "jira.move_issues_to_sprint",
        "provider": "jira",
        "description": "Move issues into a sprint and rank them",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "sprint_id": {
                    "type": "integer",
                    "description": "Sprint ID, from list_board_sprints.",
                },
                "issues": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Up to 50 issue IDs or keys.",
                },
                "rank_before_issue": {
                    "type": "string",
                    "description": "Issue key to rank the moved issues before.",
                },
                "rank_after_issue": {
                    "type": "string",
                    "description": "Issue key to rank the moved issues after.",
                },
                "rank_custom_field_id": {
                    "type": "integer",
                    "description": "Rank field ID when the site has more than one rank field.",
                },
            },
            "required": ["sprint_id", "issues"],
        },
        "required_scopes": ["write:sprint:jira-software"],
        "destructive": True,
    },
    {
        "capability_id": "jira.swap_sprint",
        "provider": "jira",
        "description": "Swap the order of two sprints",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "sprint_id": {
                    "type": "integer",
                    "description": "Sprint ID, from list_board_sprints.",
                },
                "sprint_to_swap_with": {
                    "type": "integer",
                    "description": "ID of the other sprint.",
                },
            },
            "required": ["sprint_id", "sprint_to_swap_with"],
        },
        "required_scopes": ["write:sprint:jira-software"],
        "destructive": True,
    },
    {
        "capability_id": "jira.list_sprint_property_keys",
        "provider": "jira",
        "description": "List property keys stored on a sprint",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "sprint_id": {
                    "type": "integer",
                    "description": "Sprint ID, from list_board_sprints.",
                }
            },
            "required": ["sprint_id"],
        },
        "required_scopes": ["read:sprint:jira-software"],
    },
    {
        "capability_id": "jira.get_sprint_property",
        "provider": "jira",
        "description": "Get a property value stored on a sprint",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "sprint_id": {
                    "type": "integer",
                    "description": "Sprint ID, from list_board_sprints.",
                },
                "property_key": {
                    "type": "string",
                    "description": "Entity property key, from the matching list property keys capability.",
                },
            },
            "required": ["sprint_id", "property_key"],
        },
        "required_scopes": ["read:sprint:jira-software"],
    },
    {
        "capability_id": "jira.set_sprint_property",
        "provider": "jira",
        "description": "Set a property value on a sprint",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "sprint_id": {
                    "type": "integer",
                    "description": "Sprint ID, from list_board_sprints.",
                },
                "property_key": {
                    "type": "string",
                    "description": "Property key to write.",
                },
                "value": {"description": "JSON value to store under the property key."},
            },
            "required": ["sprint_id", "property_key", "value"],
        },
        "required_scopes": ["write:sprint:jira-software"],
        "destructive": True,
    },
    {
        "capability_id": "jira.delete_sprint_property",
        "provider": "jira",
        "description": "Remove one entity property key and its JSON value from a sprint",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "sprint_id": {
                    "type": "integer",
                    "description": "Sprint ID, from list_board_sprints.",
                },
                "property_key": {
                    "type": "string",
                    "description": "Entity property key, from the matching list property keys capability.",
                },
            },
            "required": ["sprint_id", "property_key"],
        },
        "required_scopes": ["delete:sprint:jira-software"],
        "destructive": True,
    },
    {
        "capability_id": "jira.get_epic",
        "provider": "jira",
        "description": "Get an epic by ID or key",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "epic_id_or_key": {
                    "type": "string",
                    "description": "Epic issue ID or key, from list_board_epics or search_issues.",
                }
            },
            "required": ["epic_id_or_key"],
        },
        "required_scopes": ["read:epic:jira-software"],
    },
    {
        "capability_id": "jira.update_epic",
        "provider": "jira",
        "description": "Update an epic's name, summary, color or done flag",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "epic_id_or_key": {
                    "type": "string",
                    "description": "Epic issue ID or key, from list_board_epics or search_issues.",
                },
                "name": {"type": "string", "description": "New epic name."},
                "summary": {"type": "string", "description": "New epic summary."},
                "color": {
                    "type": "string",
                    "enum": [
                        "color_1",
                        "color_2",
                        "color_3",
                        "color_4",
                        "color_5",
                        "color_6",
                        "color_7",
                        "color_8",
                        "color_9",
                        "color_10",
                        "color_11",
                        "color_12",
                        "color_13",
                        "color_14",
                    ],
                    "description": "Epic color key.",
                },
                "done": {"type": "boolean", "description": "Mark the epic as done."},
            },
            "required": ["epic_id_or_key"],
        },
        "required_scopes": ["write:epic:jira-software"],
        "destructive": True,
    },
    {
        "capability_id": "jira.list_epic_issues",
        "provider": "jira",
        "description": "List issues that belong to an epic",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "epic_id_or_key": {
                    "type": "string",
                    "description": "Epic issue ID or key, from list_board_epics or search_issues.",
                },
                "jql": {
                    "type": "string",
                    "description": "Optional JQL to narrow the issues returned.",
                },
                "fields": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Issue field IDs to return, e.g. summary or customfield_10010.",
                },
                "expand": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Jira expand options to include extra detail in the response.",
                },
                "next_page_token": {
                    "type": "string",
                    "description": "Cursor from next_page_token in the previous response.",
                },
                "max_results": _MAX_RESULTS_PROP,
            },
            "required": ["epic_id_or_key"],
        },
        "required_scopes": [
            "read:epic:jira-software",
            "read:issue-details:jira",
            "read:jql:jira",
        ],
    },
    {
        "capability_id": "jira.list_issues_without_epic",
        "provider": "jira",
        "description": "List issues that have no epic",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "jql": {
                    "type": "string",
                    "description": "Optional JQL to narrow the issues returned.",
                },
                "fields": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Issue field IDs to return, e.g. summary or customfield_10010.",
                },
                "expand": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Jira expand options to include extra detail in the response.",
                },
                "next_page_token": {
                    "type": "string",
                    "description": "Cursor from next_page_token in the previous response.",
                },
                "max_results": _MAX_RESULTS_PROP,
            },
        },
        "required_scopes": [
            "read:epic:jira-software",
            "read:issue-details:jira",
            "read:jql:jira",
        ],
    },
    {
        "capability_id": "jira.move_issues_to_epic",
        "provider": "jira",
        "description": "Move up to 50 issues into an epic",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "epic_id_or_key": {
                    "type": "string",
                    "description": "Epic issue ID or key, from list_board_epics or search_issues.",
                },
                "issues": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Up to 50 issue IDs or keys.",
                },
            },
            "required": ["epic_id_or_key", "issues"],
        },
        "required_scopes": ["write:epic:jira-software"],
        "destructive": True,
    },
    {
        "capability_id": "jira.remove_issues_from_epic",
        "provider": "jira",
        "description": "Remove up to 50 issues from their epics",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "issues": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Up to 50 issue IDs or keys.",
                }
            },
            "required": ["issues"],
        },
        "required_scopes": ["write:epic:jira-software"],
        "destructive": True,
    },
    {
        "capability_id": "jira.rank_epic",
        "provider": "jira",
        "description": "Rank an epic before or after another epic",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "epic_id_or_key": {
                    "type": "string",
                    "description": "Epic issue ID or key, from list_board_epics or search_issues.",
                },
                "rank_before_epic": {
                    "type": "string",
                    "description": "Epic ID or key to rank before.",
                },
                "rank_after_epic": {
                    "type": "string",
                    "description": "Epic ID or key to rank after.",
                },
                "rank_custom_field_id": {
                    "type": "integer",
                    "description": "Rank field ID when the site has more than one.",
                },
            },
            "required": ["epic_id_or_key"],
        },
        "required_scopes": ["write:epic:jira-software"],
        "destructive": True,
    },
    {
        "capability_id": "jira.rank_issues",
        "provider": "jira",
        "description": "Rank up to 50 issues before or after another issue",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "issues": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Up to 50 issue IDs or keys.",
                },
                "rank_before_issue": {
                    "type": "string",
                    "description": "Issue key to rank the moved issues before.",
                },
                "rank_after_issue": {
                    "type": "string",
                    "description": "Issue key to rank the moved issues after.",
                },
                "rank_custom_field_id": {
                    "type": "integer",
                    "description": "Rank field ID when the site has more than one rank field.",
                },
            },
            "required": ["issues"],
        },
        "required_scopes": ["write:issue:jira-software"],
        "destructive": True,
    },
    {
        "capability_id": "jira.get_agile_issue",
        "provider": "jira",
        "description": "Get an issue with agile fields such as sprint and epic",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "issue_id_or_key": _issue_prop(),
                "fields": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Issue field IDs to return, e.g. summary or customfield_10010.",
                },
                "expand": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Jira expand options to include extra detail in the response.",
                },
            },
            "required": ["issue_id_or_key"],
        },
        "required_scopes": ["read:issue:jira-software"],
    },
    {
        "capability_id": "jira.get_issue_estimation",
        "provider": "jira",
        "description": "Get an issue's estimate as configured for a board",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "issue_id_or_key": _issue_prop(),
                "board_id": _board_id_prop(),
            },
            "required": ["issue_id_or_key", "board_id"],
        },
        "required_scopes": ["read:issue:jira-software", "read:issue-details:jira"],
    },
    {
        "capability_id": "jira.set_issue_estimation",
        "provider": "jira",
        "description": "Set an issue's estimate for a board, e.g. story points",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "issue_id_or_key": _issue_prop(),
                "board_id": _board_id_prop(),
                "value": {
                    "type": "string",
                    "description": "New estimate, e.g. 5 or 1h 30m, matching the board's estimation.",
                },
            },
            "required": ["issue_id_or_key", "board_id", "value"],
        },
        "required_scopes": ["write:issue:jira-software", "read:issue-details:jira"],
        "destructive": True,
    },
    {
        "capability_id": "jira.create_custom_field",
        "provider": "jira",
        "description": "Create a custom field (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "Name of the custom field."},
                "type": {
                    "type": "string",
                    "description": "Field type key, e.g. com.atlassian.jira.plugin.system.customfieldtypes:textfield.",
                },
                "description": {
                    "type": "string",
                    "description": "Description shown for the field.",
                },
                "searcher_key": {
                    "type": "string",
                    "description": "Searcher key matching the field type.",
                },
            },
            "required": ["name", "type"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.update_custom_field",
        "provider": "jira",
        "description": "Rename or redescribe a custom field (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "field_id": {
                    "type": "string",
                    "description": "Custom field ID such as customfield_10010, from search_fields.",
                },
                "name": {
                    "type": "string",
                    "description": "New name of the custom field.",
                },
                "description": {
                    "type": "string",
                    "description": "New description of the custom field.",
                },
                "searcher_key": {
                    "type": "string",
                    "description": "Searcher key matching the field type.",
                },
            },
            "required": ["field_id"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.delete_custom_field",
        "provider": "jira",
        "description": "Delete a custom field permanently (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "field_id": {
                    "type": "string",
                    "description": "Custom field ID such as customfield_10010, from search_fields.",
                }
            },
            "required": ["field_id"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.trash_custom_field",
        "provider": "jira",
        "description": "Move a custom field to the trash (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "field_id": {
                    "type": "string",
                    "description": "Custom field ID such as customfield_10010, from search_fields.",
                }
            },
            "required": ["field_id"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.restore_custom_field",
        "provider": "jira",
        "description": "Restore a custom field from the trash (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "field_id": {
                    "type": "string",
                    "description": "Custom field ID such as customfield_10010, from search_fields.",
                }
            },
            "required": ["field_id"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.list_field_project_associations",
        "provider": "jira",
        "description": "List projects a field is associated with",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "field_id": {
                    "type": "string",
                    "description": "Field ID such as customfield_10010, from list_fields or search_fields.",
                },
                "start_at": _START_AT_PROP,
                "max_results": _MAX_RESULTS_PROP,
            },
            "required": ["field_id"],
        },
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.list_project_fields",
        "provider": "jira",
        "description": "List fields available for projects and work types",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_ids": {
                    "type": "array",
                    "items": {"type": "integer"},
                    "description": "Project IDs, from list_projects.",
                },
                "work_type_ids": {
                    "type": "array",
                    "items": {"type": "integer"},
                    "description": "Issue type IDs, from list_all_issue_types.",
                },
                "field_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Field IDs to narrow the results, from list_fields.",
                },
                "start_at": _START_AT_PROP,
                "max_results": _MAX_RESULTS_PROP,
            },
            "required": ["project_ids", "work_type_ids"],
        },
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.create_field_associations",
        "provider": "jira",
        "description": "Associate fields with projects and issue types (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "fields": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "Field identifier objects, as in the Jira API body.",
                },
                "association_contexts": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "Context objects with type and identifier, as in the Jira API body.",
                },
            },
            "required": ["fields", "association_contexts"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.remove_field_associations",
        "provider": "jira",
        "description": "Remove field associations from projects and issue types (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "fields": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "Field identifier objects, as in the Jira API body.",
                },
                "association_contexts": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "Context objects with type and identifier, as in the Jira API body.",
                },
            },
            "required": ["fields", "association_contexts"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.list_custom_field_contexts",
        "provider": "jira",
        "description": "List contexts of a custom field (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "field_id": {
                    "type": "string",
                    "description": "Custom field ID such as customfield_10010, from search_fields.",
                },
                "is_any_issue_type": {
                    "type": "boolean",
                    "description": "Only contexts that apply to all issue types.",
                },
                "is_global_context": {
                    "type": "boolean",
                    "description": "Only contexts that apply to all projects.",
                },
                "context_ids": {
                    "type": "array",
                    "items": {"type": "integer"},
                    "description": "Context IDs to filter by, from list_custom_field_contexts.",
                },
                "start_at": _START_AT_PROP,
                "max_results": _MAX_RESULTS_PROP,
            },
            "required": ["field_id"],
        },
        "required_scopes": ["manage:jira-configuration"],
    },
    {
        "capability_id": "jira.create_custom_field_context",
        "provider": "jira",
        "description": "Create a context for a custom field (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "field_id": {
                    "type": "string",
                    "description": "Custom field ID such as customfield_10010, from search_fields.",
                },
                "name": {"type": "string", "description": "Name of the context."},
                "description": {
                    "type": "string",
                    "description": "Description of the context.",
                },
                "project_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Project IDs, from list_projects. Empty means all projects.",
                },
                "issue_type_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Issue type IDs, from list_all_issue_types. Empty means all.",
                },
            },
            "required": ["field_id", "name"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.update_custom_field_context",
        "provider": "jira",
        "description": "Rename or redescribe a custom field context (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "field_id": {
                    "type": "string",
                    "description": "Custom field ID such as customfield_10010, from search_fields.",
                },
                "context_id": {
                    "type": "integer",
                    "description": "Custom field context ID, from list_custom_field_contexts.",
                    "x-enum-from": "jira.list_custom_field_contexts",
                    "x-enum-value-path": "$.contexts[*].id",
                    "x-enum-label-path": "$.contexts[*].name",
                    "x-enum-from-args": {"field_id": "$param:field_id"},
                    "x-enum-depends-on": ["field_id"],
                },
                "name": {"type": "string", "description": "New name of the context."},
                "description": {
                    "type": "string",
                    "description": "New description of the context.",
                },
            },
            "required": ["field_id", "context_id"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.delete_custom_field_context",
        "provider": "jira",
        "description": "Delete a custom field context (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "field_id": {
                    "type": "string",
                    "description": "Custom field ID such as customfield_10010, from search_fields.",
                },
                "context_id": {
                    "type": "integer",
                    "description": "Custom field context ID, from list_custom_field_contexts.",
                    "x-enum-from": "jira.list_custom_field_contexts",
                    "x-enum-value-path": "$.contexts[*].id",
                    "x-enum-label-path": "$.contexts[*].name",
                    "x-enum-from-args": {"field_id": "$param:field_id"},
                    "x-enum-depends-on": ["field_id"],
                },
            },
            "required": ["field_id", "context_id"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.list_custom_field_context_defaults",
        "provider": "jira",
        "description": "List default values of a custom field per context",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "field_id": {
                    "type": "string",
                    "description": "Custom field ID such as customfield_10010, from search_fields.",
                },
                "context_ids": {
                    "type": "array",
                    "items": {"type": "integer"},
                    "description": "Context IDs to filter by, from list_custom_field_contexts.",
                },
                "start_at": _START_AT_PROP,
                "max_results": _MAX_RESULTS_PROP,
            },
            "required": ["field_id"],
        },
        "required_scopes": ["manage:jira-configuration"],
    },
    {
        "capability_id": "jira.set_custom_field_context_defaults",
        "provider": "jira",
        "description": "Set default values of a custom field per context (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "field_id": {
                    "type": "string",
                    "description": "Custom field ID such as customfield_10010, from search_fields.",
                },
                "default_values": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "Default value objects with contextId and type, as in the Jira API body.",
                },
            },
            "required": ["field_id", "default_values"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.list_custom_field_context_issue_types",
        "provider": "jira",
        "description": "List issue types mapped to custom field contexts",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "field_id": {
                    "type": "string",
                    "description": "Custom field ID such as customfield_10010, from search_fields.",
                },
                "context_ids": {
                    "type": "array",
                    "items": {"type": "integer"},
                    "description": "Context IDs to filter by, from list_custom_field_contexts.",
                },
                "start_at": _START_AT_PROP,
                "max_results": _MAX_RESULTS_PROP,
            },
            "required": ["field_id"],
        },
        "required_scopes": ["manage:jira-configuration"],
    },
    {
        "capability_id": "jira.list_custom_field_context_projects",
        "provider": "jira",
        "description": "List projects mapped to custom field contexts",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "field_id": {
                    "type": "string",
                    "description": "Custom field ID such as customfield_10010, from search_fields.",
                },
                "context_ids": {
                    "type": "array",
                    "items": {"type": "integer"},
                    "description": "Context IDs to filter by, from list_custom_field_contexts.",
                },
                "start_at": _START_AT_PROP,
                "max_results": _MAX_RESULTS_PROP,
            },
            "required": ["field_id"],
        },
        "required_scopes": ["manage:jira-configuration"],
    },
    {
        "capability_id": "jira.find_custom_field_contexts_for_projects",
        "provider": "jira",
        "description": "Find which custom field context applies to project and issue type pairs",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "field_id": {
                    "type": "string",
                    "description": "Custom field ID such as customfield_10010, from search_fields.",
                },
                "mappings": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "Objects with projectId and issueTypeId, from list_projects.",
                },
                "start_at": _START_AT_PROP,
                "max_results": _MAX_RESULTS_PROP,
            },
            "required": ["field_id", "mappings"],
        },
        "required_scopes": ["manage:jira-configuration"],
    },
    {
        "capability_id": "jira.add_custom_field_context_issue_types",
        "provider": "jira",
        "description": "Add issue types to a custom field context (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "field_id": {
                    "type": "string",
                    "description": "Custom field ID such as customfield_10010, from search_fields.",
                },
                "context_id": {
                    "type": "integer",
                    "description": "Custom field context ID, from list_custom_field_contexts.",
                    "x-enum-from": "jira.list_custom_field_contexts",
                    "x-enum-value-path": "$.contexts[*].id",
                    "x-enum-label-path": "$.contexts[*].name",
                    "x-enum-from-args": {"field_id": "$param:field_id"},
                    "x-enum-depends-on": ["field_id"],
                },
                "issue_type_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Issue type IDs, from list_all_issue_types.",
                },
            },
            "required": ["field_id", "context_id", "issue_type_ids"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.remove_custom_field_context_issue_types",
        "provider": "jira",
        "description": "Remove issue types from a custom field context (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "field_id": {
                    "type": "string",
                    "description": "Custom field ID such as customfield_10010, from search_fields.",
                },
                "context_id": {
                    "type": "integer",
                    "description": "Custom field context ID, from list_custom_field_contexts.",
                    "x-enum-from": "jira.list_custom_field_contexts",
                    "x-enum-value-path": "$.contexts[*].id",
                    "x-enum-label-path": "$.contexts[*].name",
                    "x-enum-from-args": {"field_id": "$param:field_id"},
                    "x-enum-depends-on": ["field_id"],
                },
                "issue_type_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Issue type IDs, from list_all_issue_types.",
                },
            },
            "required": ["field_id", "context_id", "issue_type_ids"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.assign_custom_field_context_projects",
        "provider": "jira",
        "description": "Assign a custom field context to projects (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "field_id": {
                    "type": "string",
                    "description": "Custom field ID such as customfield_10010, from search_fields.",
                },
                "context_id": {
                    "type": "integer",
                    "description": "Custom field context ID, from list_custom_field_contexts.",
                    "x-enum-from": "jira.list_custom_field_contexts",
                    "x-enum-value-path": "$.contexts[*].id",
                    "x-enum-label-path": "$.contexts[*].name",
                    "x-enum-from-args": {"field_id": "$param:field_id"},
                    "x-enum-depends-on": ["field_id"],
                },
                "project_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Project IDs, from list_projects.",
                },
            },
            "required": ["field_id", "context_id", "project_ids"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.remove_custom_field_context_projects",
        "provider": "jira",
        "description": "Remove a custom field context from projects (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "field_id": {
                    "type": "string",
                    "description": "Custom field ID such as customfield_10010, from search_fields.",
                },
                "context_id": {
                    "type": "integer",
                    "description": "Custom field context ID, from list_custom_field_contexts.",
                    "x-enum-from": "jira.list_custom_field_contexts",
                    "x-enum-value-path": "$.contexts[*].id",
                    "x-enum-label-path": "$.contexts[*].name",
                    "x-enum-from-args": {"field_id": "$param:field_id"},
                    "x-enum-depends-on": ["field_id"],
                },
                "project_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Project IDs, from list_custom_field_context_projects.",
                },
            },
            "required": ["field_id", "context_id", "project_ids"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.get_custom_field_option",
        "provider": "jira",
        "description": "Get the value and parent option of a select-list custom field option",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "option_id": {
                    "type": "string",
                    "description": "Custom field option ID, from list_custom_field_options.",
                }
            },
            "required": ["option_id"],
        },
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.list_custom_field_options",
        "provider": "jira",
        "description": "List options of a select custom field in a context (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "field_id": {
                    "type": "string",
                    "description": "Custom field ID such as customfield_10010, from search_fields.",
                },
                "context_id": {
                    "type": "integer",
                    "description": "Custom field context ID, from list_custom_field_contexts.",
                    "x-enum-from": "jira.list_custom_field_contexts",
                    "x-enum-value-path": "$.contexts[*].id",
                    "x-enum-label-path": "$.contexts[*].name",
                    "x-enum-from-args": {"field_id": "$param:field_id"},
                    "x-enum-depends-on": ["field_id"],
                },
                "option_id": {
                    "type": "integer",
                    "description": "Return only this option and its cascading children.",
                },
                "only_options": {
                    "type": "boolean",
                    "description": "Exclude cascading child options.",
                },
                "start_at": _START_AT_PROP,
                "max_results": _MAX_RESULTS_PROP,
            },
            "required": ["field_id", "context_id"],
        },
        "required_scopes": ["manage:jira-configuration"],
    },
    {
        "capability_id": "jira.create_custom_field_options",
        "provider": "jira",
        "description": "Add options to a select custom field in a context (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "field_id": {
                    "type": "string",
                    "description": "Custom field ID such as customfield_10010, from search_fields.",
                },
                "context_id": {
                    "type": "integer",
                    "description": "Custom field context ID, from list_custom_field_contexts.",
                    "x-enum-from": "jira.list_custom_field_contexts",
                    "x-enum-value-path": "$.contexts[*].id",
                    "x-enum-label-path": "$.contexts[*].name",
                    "x-enum-from-args": {"field_id": "$param:field_id"},
                    "x-enum-depends-on": ["field_id"],
                },
                "options": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "Option objects with value, optionId for cascading, disabled.",
                },
            },
            "required": ["field_id", "context_id", "options"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.update_custom_field_options",
        "provider": "jira",
        "description": "Rename or disable options of a select custom field (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "field_id": {
                    "type": "string",
                    "description": "Custom field ID such as customfield_10010, from search_fields.",
                },
                "context_id": {
                    "type": "integer",
                    "description": "Custom field context ID, from list_custom_field_contexts.",
                    "x-enum-from": "jira.list_custom_field_contexts",
                    "x-enum-value-path": "$.contexts[*].id",
                    "x-enum-label-path": "$.contexts[*].name",
                    "x-enum-from-args": {"field_id": "$param:field_id"},
                    "x-enum-depends-on": ["field_id"],
                },
                "options": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "Option objects with id plus value or disabled.",
                },
            },
            "required": ["field_id", "context_id", "options"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.reorder_custom_field_options",
        "provider": "jira",
        "description": "Reorder options of a select custom field (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "field_id": {
                    "type": "string",
                    "description": "Custom field ID such as customfield_10010, from search_fields.",
                },
                "context_id": {
                    "type": "integer",
                    "description": "Custom field context ID, from list_custom_field_contexts.",
                    "x-enum-from": "jira.list_custom_field_contexts",
                    "x-enum-value-path": "$.contexts[*].id",
                    "x-enum-label-path": "$.contexts[*].name",
                    "x-enum-from-args": {"field_id": "$param:field_id"},
                    "x-enum-depends-on": ["field_id"],
                },
                "option_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Option IDs to move, from list_custom_field_options.",
                },
                "after": {
                    "type": "string",
                    "description": "Option ID to place the moved options after.",
                },
                "position": {
                    "type": "string",
                    "enum": ["First", "Last"],
                    "description": "Move to the first or last position.",
                },
            },
            "required": ["field_id", "context_id", "option_ids"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.delete_custom_field_option",
        "provider": "jira",
        "description": "Delete an option of a select custom field (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "field_id": {
                    "type": "string",
                    "description": "Custom field ID such as customfield_10010, from search_fields.",
                },
                "context_id": {
                    "type": "integer",
                    "description": "Custom field context ID, from list_custom_field_contexts.",
                    "x-enum-from": "jira.list_custom_field_contexts",
                    "x-enum-value-path": "$.contexts[*].id",
                    "x-enum-label-path": "$.contexts[*].name",
                    "x-enum-from-args": {"field_id": "$param:field_id"},
                    "x-enum-depends-on": ["field_id"],
                },
                "option_id": {
                    "type": "integer",
                    "description": "Custom field option ID, from list_custom_field_options.",
                },
            },
            "required": ["field_id", "context_id", "option_id"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.replace_custom_field_option",
        "provider": "jira",
        "description": "Replace an option on issues with another option, as an async task (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "field_id": {
                    "type": "string",
                    "description": "Custom field ID such as customfield_10010, from search_fields.",
                },
                "context_id": {
                    "type": "integer",
                    "description": "Custom field context ID, from list_custom_field_contexts.",
                    "x-enum-from": "jira.list_custom_field_contexts",
                    "x-enum-value-path": "$.contexts[*].id",
                    "x-enum-label-path": "$.contexts[*].name",
                    "x-enum-from-args": {"field_id": "$param:field_id"},
                    "x-enum-depends-on": ["field_id"],
                },
                "option_id": {
                    "type": "integer",
                    "description": "Custom field option ID, from list_custom_field_options.",
                },
                "replace_with": {
                    "type": "integer",
                    "description": "Option ID to set instead, from list_custom_field_options.",
                },
                "jql": {
                    "type": "string",
                    "description": "JQL to limit the issues that get the replacement.",
                },
            },
            "required": ["field_id", "context_id", "option_id"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.list_field_schemes",
        "provider": "jira",
        "description": "List field schemes (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_ids": {
                    "type": "array",
                    "items": {"type": "integer"},
                    "description": "Project IDs, from list_projects.",
                },
                "query": {
                    "type": "string",
                    "description": "Text to match against scheme names and descriptions.",
                },
                "start_at": _START_AT_PROP,
                "max_results": _MAX_RESULTS_PROP,
            },
        },
        "required_scopes": ["manage:jira-configuration"],
    },
    {
        "capability_id": "jira.create_field_scheme",
        "provider": "jira",
        "description": "Create a field scheme (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "Name of the field scheme."},
                "description": {
                    "type": "string",
                    "description": "Description of the field scheme.",
                },
            },
            "required": ["name"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.get_field_scheme",
        "provider": "jira",
        "description": "Get a field scheme (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "scheme_id": {
                    "type": "integer",
                    "description": "Field scheme ID, from list_field_schemes.",
                    "x-enum-from": "jira.list_field_schemes",
                    "x-enum-value-path": "$.field_schemes[*].id",
                    "x-enum-label-path": "$.field_schemes[*].name",
                }
            },
            "required": ["scheme_id"],
        },
        "required_scopes": ["manage:jira-configuration"],
    },
    {
        "capability_id": "jira.update_field_scheme",
        "provider": "jira",
        "description": "Rename or redescribe a field scheme (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "scheme_id": {
                    "type": "integer",
                    "description": "Field scheme ID, from list_field_schemes.",
                    "x-enum-from": "jira.list_field_schemes",
                    "x-enum-value-path": "$.field_schemes[*].id",
                    "x-enum-label-path": "$.field_schemes[*].name",
                },
                "name": {
                    "type": "string",
                    "description": "New name of the field scheme.",
                },
                "description": {
                    "type": "string",
                    "description": "New description of the field scheme.",
                },
            },
            "required": ["scheme_id"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.delete_field_scheme",
        "provider": "jira",
        "description": "Delete a field scheme (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "scheme_id": {
                    "type": "integer",
                    "description": "Field scheme ID, from list_field_schemes.",
                    "x-enum-from": "jira.list_field_schemes",
                    "x-enum-value-path": "$.field_schemes[*].id",
                    "x-enum-label-path": "$.field_schemes[*].name",
                }
            },
            "required": ["scheme_id"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.clone_field_scheme",
        "provider": "jira",
        "description": "Clone a field scheme under a new name (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "scheme_id": {
                    "type": "integer",
                    "description": "Field scheme ID, from list_field_schemes.",
                    "x-enum-from": "jira.list_field_schemes",
                    "x-enum-value-path": "$.field_schemes[*].id",
                    "x-enum-label-path": "$.field_schemes[*].name",
                },
                "name": {
                    "type": "string",
                    "description": "Name of the new field scheme.",
                },
                "description": {
                    "type": "string",
                    "description": "Description of the new field scheme.",
                },
            },
            "required": ["scheme_id", "name"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.list_field_scheme_fields",
        "provider": "jira",
        "description": "List fields in a field scheme (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "scheme_id": {
                    "type": "integer",
                    "description": "Field scheme ID, from list_field_schemes.",
                    "x-enum-from": "jira.list_field_schemes",
                    "x-enum-value-path": "$.field_schemes[*].id",
                    "x-enum-label-path": "$.field_schemes[*].name",
                },
                "field_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Field IDs to narrow the results, from list_fields.",
                },
                "start_at": _START_AT_PROP,
                "max_results": _MAX_RESULTS_PROP,
            },
            "required": ["scheme_id"],
        },
        "required_scopes": ["manage:jira-configuration"],
    },
    {
        "capability_id": "jira.get_field_scheme_field_parameters",
        "provider": "jira",
        "description": "Get a field's parameters in a field scheme (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "scheme_id": {
                    "type": "integer",
                    "description": "Field scheme ID, from list_field_schemes.",
                    "x-enum-from": "jira.list_field_schemes",
                    "x-enum-value-path": "$.field_schemes[*].id",
                    "x-enum-label-path": "$.field_schemes[*].name",
                },
                "field_id": {
                    "type": "string",
                    "description": "Field ID such as customfield_10010, from list_fields or search_fields.",
                },
            },
            "required": ["scheme_id", "field_id"],
        },
        "required_scopes": ["manage:jira-configuration"],
    },
    {
        "capability_id": "jira.list_field_scheme_projects",
        "provider": "jira",
        "description": "List projects using a field scheme (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "scheme_id": {
                    "type": "integer",
                    "description": "Field scheme ID, from list_field_schemes.",
                    "x-enum-from": "jira.list_field_schemes",
                    "x-enum-value-path": "$.field_schemes[*].id",
                    "x-enum-label-path": "$.field_schemes[*].name",
                },
                "project_ids": {
                    "type": "array",
                    "items": {"type": "integer"},
                    "description": "Project IDs, from list_projects.",
                },
                "start_at": _START_AT_PROP,
                "max_results": _MAX_RESULTS_PROP,
            },
            "required": ["scheme_id"],
        },
        "required_scopes": ["manage:jira-configuration"],
    },
    {
        "capability_id": "jira.list_projects_with_field_schemes",
        "provider": "jira",
        "description": "List the field scheme each project uses (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_ids": {
                    "type": "array",
                    "items": {"type": "integer"},
                    "description": "Project IDs, from list_projects.",
                },
                "start_at": _START_AT_PROP,
                "max_results": _MAX_RESULTS_PROP,
            },
            "required": ["project_ids"],
        },
        "required_scopes": ["manage:jira-configuration"],
    },
    {
        "capability_id": "jira.update_field_scheme_fields",
        "provider": "jira",
        "description": "Associate fields with field schemes and work types (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "associations": {
                    "type": "object",
                    "description": "Map of field ID to a list of objects with schemeIds and restrictedToWorkTypes.",
                }
            },
            "required": ["associations"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.remove_field_scheme_fields",
        "provider": "jira",
        "description": "Remove fields from field schemes (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "associations": {
                    "type": "object",
                    "description": "Map of field ID to an object with the schemeIds to remove it from.",
                }
            },
            "required": ["associations"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.update_field_scheme_field_parameters",
        "provider": "jira",
        "description": "Set field parameters such as required or description in field schemes (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "parameters": {
                    "type": "object",
                    "description": "Map of field ID to a list of objects with schemeIds and parameters.",
                }
            },
            "required": ["parameters"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.remove_field_scheme_field_parameters",
        "provider": "jira",
        "description": "Remove field parameter overrides from field schemes (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "parameters": {
                    "type": "object",
                    "description": "Map of field ID to a list of objects with schemeId, parameters, workTypeIds.",
                }
            },
            "required": ["parameters"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.assign_field_scheme_projects",
        "provider": "jira",
        "description": "Associate projects with field schemes (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "associations": {
                    "type": "object",
                    "description": "Map of field scheme ID to an object with projectIds.",
                }
            },
            "required": ["associations"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.get_issue_navigator_default_columns",
        "provider": "jira",
        "description": "Get the default issue navigator columns (admin)",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["manage:jira-configuration"],
    },
    {
        "capability_id": "jira.set_issue_navigator_default_columns",
        "provider": "jira",
        "description": "Set the default issue navigator columns (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "columns": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Field IDs for the columns, from list_fields.",
                }
            },
            "required": ["columns"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.list_screens",
        "provider": "jira",
        "description": "List screens (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "ids": {
                    "type": "array",
                    "items": {"type": "integer"},
                    "description": "Screen IDs to return.",
                },
                "query": {
                    "type": "string",
                    "description": "Text to match against screen names.",
                },
                "scope": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Screen scopes to include, e.g. GLOBAL or PROJECT.",
                },
                "order_by": {
                    "type": "string",
                    "enum": ["name", "-name", "id", "-id"],
                    "description": "Sort order of the results.",
                },
                "start_at": _START_AT_PROP,
                "max_results": _MAX_RESULTS_PROP,
            },
        },
        "required_scopes": ["manage:jira-project"],
    },
    {
        "capability_id": "jira.create_screen",
        "provider": "jira",
        "description": "Create a screen (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "Name of the screen."},
                "description": {
                    "type": "string",
                    "description": "Description of the screen.",
                },
            },
            "required": ["name"],
        },
        "required_scopes": ["manage:jira-project"],
        "destructive": True,
    },
    {
        "capability_id": "jira.update_screen",
        "provider": "jira",
        "description": "Rename or redescribe a screen (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "screen_id": {
                    "type": "integer",
                    "description": "Screen ID, from list_screens.",
                    "x-enum-from": "jira.list_screens",
                    "x-enum-value-path": "$.screens[*].id",
                    "x-enum-label-path": "$.screens[*].name",
                },
                "name": {"type": "string", "description": "New name of the screen."},
                "description": {
                    "type": "string",
                    "description": "New description of the screen.",
                },
            },
            "required": ["screen_id"],
        },
        "required_scopes": ["manage:jira-project"],
        "destructive": True,
    },
    {
        "capability_id": "jira.delete_screen",
        "provider": "jira",
        "description": "Delete a screen (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "screen_id": {
                    "type": "integer",
                    "description": "Screen ID, from list_screens.",
                    "x-enum-from": "jira.list_screens",
                    "x-enum-value-path": "$.screens[*].id",
                    "x-enum-label-path": "$.screens[*].name",
                }
            },
            "required": ["screen_id"],
        },
        "required_scopes": ["manage:jira-project"],
        "destructive": True,
    },
    {
        "capability_id": "jira.list_screens_for_field",
        "provider": "jira",
        "description": "List screens a field is on (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "field_id": {
                    "type": "string",
                    "description": "Field ID such as customfield_10010, from list_fields or search_fields.",
                },
                "expand": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Jira expand options to include extra detail in the response.",
                },
                "start_at": _START_AT_PROP,
                "max_results": _MAX_RESULTS_PROP,
            },
            "required": ["field_id"],
        },
        "required_scopes": ["manage:jira-project"],
    },
    {
        "capability_id": "jira.add_field_to_default_screen",
        "provider": "jira",
        "description": "Add a field to the default screen (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "field_id": {
                    "type": "string",
                    "description": "Field ID such as customfield_10010, from list_fields or search_fields.",
                }
            },
            "required": ["field_id"],
        },
        "required_scopes": ["manage:jira-project"],
        "destructive": True,
    },
    {
        "capability_id": "jira.list_screen_available_fields",
        "provider": "jira",
        "description": "List fields that can be added to a screen (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "screen_id": {
                    "type": "integer",
                    "description": "Screen ID, from list_screens.",
                    "x-enum-from": "jira.list_screens",
                    "x-enum-value-path": "$.screens[*].id",
                    "x-enum-label-path": "$.screens[*].name",
                }
            },
            "required": ["screen_id"],
        },
        "required_scopes": ["manage:jira-project"],
    },
    {
        "capability_id": "jira.list_screen_tabs",
        "provider": "jira",
        "description": "List tabs of a screen (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "screen_id": {
                    "type": "integer",
                    "description": "Screen ID, from list_screens.",
                    "x-enum-from": "jira.list_screens",
                    "x-enum-value-path": "$.screens[*].id",
                    "x-enum-label-path": "$.screens[*].name",
                },
                "project_key": {
                    "type": "string",
                    "description": "Project key, required for project admins, from list_projects.",
                },
            },
            "required": ["screen_id"],
        },
        "required_scopes": ["manage:jira-project"],
    },
    {
        "capability_id": "jira.bulk_list_screen_tabs",
        "provider": "jira",
        "description": "List tabs across several screens (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "screen_ids": {
                    "type": "array",
                    "items": {"type": "integer"},
                    "description": "Screen IDs, from list_screens.",
                },
                "tab_ids": {
                    "type": "array",
                    "items": {"type": "integer"},
                    "description": "Tab IDs, from list_screen_tabs.",
                },
                "start_at": _START_AT_PROP,
                "max_results": _MAX_RESULTS_PROP,
            },
        },
        "required_scopes": ["manage:jira-project"],
    },
    {
        "capability_id": "jira.create_screen_tab",
        "provider": "jira",
        "description": "Add a tab to a screen (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "screen_id": {
                    "type": "integer",
                    "description": "Screen ID, from list_screens.",
                    "x-enum-from": "jira.list_screens",
                    "x-enum-value-path": "$.screens[*].id",
                    "x-enum-label-path": "$.screens[*].name",
                },
                "name": {"type": "string", "description": "Name of the tab."},
            },
            "required": ["screen_id", "name"],
        },
        "required_scopes": ["manage:jira-project"],
        "destructive": True,
    },
    {
        "capability_id": "jira.rename_screen_tab",
        "provider": "jira",
        "description": "Rename a screen tab (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "screen_id": {
                    "type": "integer",
                    "description": "Screen ID, from list_screens.",
                    "x-enum-from": "jira.list_screens",
                    "x-enum-value-path": "$.screens[*].id",
                    "x-enum-label-path": "$.screens[*].name",
                },
                "tab_id": {
                    "type": "integer",
                    "description": "Screen tab ID, from list_screen_tabs.",
                    "x-enum-from": "jira.list_screen_tabs",
                    "x-enum-value-path": "$.tabs[*].id",
                    "x-enum-label-path": "$.tabs[*].name",
                    "x-enum-from-args": {"screen_id": "$param:screen_id"},
                    "x-enum-depends-on": ["screen_id"],
                },
                "name": {"type": "string", "description": "New name of the tab."},
            },
            "required": ["screen_id", "tab_id", "name"],
        },
        "required_scopes": ["manage:jira-project"],
        "destructive": True,
    },
    {
        "capability_id": "jira.delete_screen_tab",
        "provider": "jira",
        "description": "Delete a screen tab (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "screen_id": {
                    "type": "integer",
                    "description": "Screen ID, from list_screens.",
                    "x-enum-from": "jira.list_screens",
                    "x-enum-value-path": "$.screens[*].id",
                    "x-enum-label-path": "$.screens[*].name",
                },
                "tab_id": {
                    "type": "integer",
                    "description": "Screen tab ID, from list_screen_tabs.",
                    "x-enum-from": "jira.list_screen_tabs",
                    "x-enum-value-path": "$.tabs[*].id",
                    "x-enum-label-path": "$.tabs[*].name",
                    "x-enum-from-args": {"screen_id": "$param:screen_id"},
                    "x-enum-depends-on": ["screen_id"],
                },
            },
            "required": ["screen_id", "tab_id"],
        },
        "required_scopes": ["manage:jira-project"],
        "destructive": True,
    },
    {
        "capability_id": "jira.move_screen_tab",
        "provider": "jira",
        "description": "Move a screen tab to a new position (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "screen_id": {
                    "type": "integer",
                    "description": "Screen ID, from list_screens.",
                    "x-enum-from": "jira.list_screens",
                    "x-enum-value-path": "$.screens[*].id",
                    "x-enum-label-path": "$.screens[*].name",
                },
                "tab_id": {
                    "type": "integer",
                    "description": "Screen tab ID, from list_screen_tabs.",
                    "x-enum-from": "jira.list_screen_tabs",
                    "x-enum-value-path": "$.tabs[*].id",
                    "x-enum-label-path": "$.tabs[*].name",
                    "x-enum-from-args": {"screen_id": "$param:screen_id"},
                    "x-enum-depends-on": ["screen_id"],
                },
                "position": {
                    "type": "integer",
                    "description": "Zero-based position to move the tab to.",
                    "minimum": 0,
                },
            },
            "required": ["screen_id", "tab_id", "position"],
        },
        "required_scopes": ["manage:jira-project"],
        "destructive": True,
    },
    {
        "capability_id": "jira.list_screen_tab_fields",
        "provider": "jira",
        "description": "List fields on a screen tab (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "screen_id": {
                    "type": "integer",
                    "description": "Screen ID, from list_screens.",
                    "x-enum-from": "jira.list_screens",
                    "x-enum-value-path": "$.screens[*].id",
                    "x-enum-label-path": "$.screens[*].name",
                },
                "tab_id": {
                    "type": "integer",
                    "description": "Screen tab ID, from list_screen_tabs.",
                    "x-enum-from": "jira.list_screen_tabs",
                    "x-enum-value-path": "$.tabs[*].id",
                    "x-enum-label-path": "$.tabs[*].name",
                    "x-enum-from-args": {"screen_id": "$param:screen_id"},
                    "x-enum-depends-on": ["screen_id"],
                },
                "project_key": {
                    "type": "string",
                    "description": "Project key, required for project admins, from list_projects.",
                },
            },
            "required": ["screen_id", "tab_id"],
        },
        "required_scopes": ["manage:jira-project"],
    },
    {
        "capability_id": "jira.add_screen_tab_field",
        "provider": "jira",
        "description": "Add a field to a screen tab (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "screen_id": {
                    "type": "integer",
                    "description": "Screen ID, from list_screens.",
                    "x-enum-from": "jira.list_screens",
                    "x-enum-value-path": "$.screens[*].id",
                    "x-enum-label-path": "$.screens[*].name",
                },
                "tab_id": {
                    "type": "integer",
                    "description": "Screen tab ID, from list_screen_tabs.",
                    "x-enum-from": "jira.list_screen_tabs",
                    "x-enum-value-path": "$.tabs[*].id",
                    "x-enum-label-path": "$.tabs[*].name",
                    "x-enum-from-args": {"screen_id": "$param:screen_id"},
                    "x-enum-depends-on": ["screen_id"],
                },
                "skip_field_association": {
                    "type": "boolean",
                    "description": "Skip associating the field with the project.",
                },
                "field_id": {
                    "type": "string",
                    "description": "Field ID, from list_screen_available_fields.",
                },
            },
            "required": ["screen_id", "tab_id", "field_id"],
        },
        "required_scopes": ["manage:jira-project"],
        "destructive": True,
    },
    {
        "capability_id": "jira.remove_screen_tab_field",
        "provider": "jira",
        "description": "Remove a field from a screen tab (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "screen_id": {
                    "type": "integer",
                    "description": "Screen ID, from list_screens.",
                    "x-enum-from": "jira.list_screens",
                    "x-enum-value-path": "$.screens[*].id",
                    "x-enum-label-path": "$.screens[*].name",
                },
                "tab_id": {
                    "type": "integer",
                    "description": "Screen tab ID, from list_screen_tabs.",
                    "x-enum-from": "jira.list_screen_tabs",
                    "x-enum-value-path": "$.tabs[*].id",
                    "x-enum-label-path": "$.tabs[*].name",
                    "x-enum-from-args": {"screen_id": "$param:screen_id"},
                    "x-enum-depends-on": ["screen_id"],
                },
                "field_id": {
                    "type": "string",
                    "description": "Field ID, from list_screen_tab_fields.",
                },
            },
            "required": ["screen_id", "tab_id", "field_id"],
        },
        "required_scopes": ["manage:jira-project"],
        "destructive": True,
    },
    {
        "capability_id": "jira.move_screen_tab_field",
        "provider": "jira",
        "description": "Move a field on a screen tab (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "screen_id": {
                    "type": "integer",
                    "description": "Screen ID, from list_screens.",
                    "x-enum-from": "jira.list_screens",
                    "x-enum-value-path": "$.screens[*].id",
                    "x-enum-label-path": "$.screens[*].name",
                },
                "tab_id": {
                    "type": "integer",
                    "description": "Screen tab ID, from list_screen_tabs.",
                    "x-enum-from": "jira.list_screen_tabs",
                    "x-enum-value-path": "$.tabs[*].id",
                    "x-enum-label-path": "$.tabs[*].name",
                    "x-enum-from-args": {"screen_id": "$param:screen_id"},
                    "x-enum-depends-on": ["screen_id"],
                },
                "field_id": {
                    "type": "string",
                    "description": "Field ID, from list_screen_tab_fields.",
                },
                "after": {
                    "type": "string",
                    "description": "Field ID to place the moved field after.",
                },
                "position": {
                    "type": "string",
                    "enum": ["Earlier", "Later", "First", "Last"],
                    "description": "Position to move the field to, relative or absolute.",
                },
            },
            "required": ["screen_id", "tab_id", "field_id"],
        },
        "required_scopes": ["manage:jira-project"],
        "destructive": True,
    },
    {
        "capability_id": "jira.list_screen_schemes",
        "provider": "jira",
        "description": "List screen schemes (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "ids": {
                    "type": "array",
                    "items": {"type": "integer"},
                    "description": "Screen scheme IDs to return.",
                },
                "query": {
                    "type": "string",
                    "description": "Text to match against screen scheme names.",
                },
                "order_by": {
                    "type": "string",
                    "enum": ["name", "-name", "id", "-id"],
                    "description": "Sort order of the results.",
                },
                "expand": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Jira expand options to include extra detail in the response.",
                },
                "start_at": _START_AT_PROP,
                "max_results": _MAX_RESULTS_PROP,
            },
        },
        "required_scopes": ["manage:jira-project"],
    },
    {
        "capability_id": "jira.create_screen_scheme",
        "provider": "jira",
        "description": "Create a screen scheme (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "Name of the screen scheme."},
                "screens": {
                    "type": "object",
                    "description": "Map of operation (default, create, edit, view) to screen ID.",
                },
                "description": {
                    "type": "string",
                    "description": "Description of the screen scheme.",
                },
            },
            "required": ["name", "screens"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.update_screen_scheme",
        "provider": "jira",
        "description": "Update a screen scheme's name or screens (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "screen_scheme_id": {
                    "type": "string",
                    "description": "Screen scheme ID, from list_screen_schemes.",
                    "x-enum-from": "jira.list_screen_schemes",
                    "x-enum-value-path": "$.screen_schemes[*].id",
                    "x-enum-label-path": "$.screen_schemes[*].name",
                },
                "name": {
                    "type": "string",
                    "description": "New name of the screen scheme.",
                },
                "description": {
                    "type": "string",
                    "description": "New description of the screen scheme.",
                },
                "screens": {
                    "type": "object",
                    "description": "Map of operation (default, create, edit, view) to screen ID.",
                },
            },
            "required": ["screen_scheme_id"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.delete_screen_scheme",
        "provider": "jira",
        "description": "Delete a screen scheme (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "screen_scheme_id": {
                    "type": "string",
                    "description": "Screen scheme ID, from list_screen_schemes.",
                    "x-enum-from": "jira.list_screen_schemes",
                    "x-enum-value-path": "$.screen_schemes[*].id",
                    "x-enum-label-path": "$.screen_schemes[*].name",
                }
            },
            "required": ["screen_scheme_id"],
        },
        "required_scopes": ["manage:jira-project"],
        "destructive": True,
    },
    {
        "capability_id": "jira.list_permission_schemes",
        "provider": "jira",
        "description": "List all permission schemes with names and descriptions; expand adds grants",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "expand": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Jira expand options to include extra detail in the response.",
                }
            },
        },
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.get_permission_scheme",
        "provider": "jira",
        "description": "Get a permission scheme's name and description; expand adds its grants",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "scheme_id": {
                    "type": "integer",
                    "description": "Permission scheme ID, from list_permission_schemes.",
                    "x-enum-from": "jira.list_permission_schemes",
                    "x-enum-value-path": "$.permission_schemes[*].id",
                    "x-enum-label-path": "$.permission_schemes[*].name",
                },
                "expand": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Jira expand options to include extra detail in the response.",
                },
            },
            "required": ["scheme_id"],
        },
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.create_permission_scheme",
        "provider": "jira",
        "description": "Create a permission scheme with optional grants (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "Name of the permission scheme.",
                },
                "description": {
                    "type": "string",
                    "description": "Description of the permission scheme.",
                },
                "permissions": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "Permission grants: objects with permission and holder (type, value), as in the Jira API.",
                },
            },
            "required": ["name"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.update_permission_scheme",
        "provider": "jira",
        "description": "Update a permission scheme; grants passed replace all grants (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "scheme_id": {
                    "type": "integer",
                    "description": "Permission scheme ID, from list_permission_schemes.",
                    "x-enum-from": "jira.list_permission_schemes",
                    "x-enum-value-path": "$.permission_schemes[*].id",
                    "x-enum-label-path": "$.permission_schemes[*].name",
                },
                "name": {
                    "type": "string",
                    "description": "Name of the permission scheme.",
                },
                "description": {
                    "type": "string",
                    "description": "Description of the permission scheme.",
                },
                "permissions": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "Permission grants: objects with permission and holder (type, value), as in the Jira API.",
                },
            },
            "required": ["scheme_id", "name"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.delete_permission_scheme",
        "provider": "jira",
        "description": "Delete a permission scheme (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "scheme_id": {
                    "type": "integer",
                    "description": "Permission scheme ID, from list_permission_schemes.",
                    "x-enum-from": "jira.list_permission_schemes",
                    "x-enum-value-path": "$.permission_schemes[*].id",
                    "x-enum-label-path": "$.permission_schemes[*].name",
                }
            },
            "required": ["scheme_id"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.list_permission_scheme_grants",
        "provider": "jira",
        "description": "List who holds each permission in a permission scheme",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "scheme_id": {
                    "type": "integer",
                    "description": "Permission scheme ID, from list_permission_schemes.",
                    "x-enum-from": "jira.list_permission_schemes",
                    "x-enum-value-path": "$.permission_schemes[*].id",
                    "x-enum-label-path": "$.permission_schemes[*].name",
                },
                "expand": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Jira expand options to include extra detail in the response.",
                },
            },
            "required": ["scheme_id"],
        },
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.get_permission_scheme_grant",
        "provider": "jira",
        "description": "Get one permission grant: the permission key and its holder",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "scheme_id": {
                    "type": "integer",
                    "description": "Permission scheme ID, from list_permission_schemes.",
                    "x-enum-from": "jira.list_permission_schemes",
                    "x-enum-value-path": "$.permission_schemes[*].id",
                    "x-enum-label-path": "$.permission_schemes[*].name",
                },
                "grant_id": {
                    "type": "integer",
                    "description": "Grant ID, from list_permission_scheme_grants.",
                },
                "expand": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Jira expand options to include extra detail in the response.",
                },
            },
            "required": ["scheme_id", "grant_id"],
        },
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.create_permission_scheme_grant",
        "provider": "jira",
        "description": "Add a grant to a permission scheme (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "scheme_id": {
                    "type": "integer",
                    "description": "Permission scheme ID, from list_permission_schemes.",
                    "x-enum-from": "jira.list_permission_schemes",
                    "x-enum-value-path": "$.permission_schemes[*].id",
                    "x-enum-label-path": "$.permission_schemes[*].name",
                },
                "permission": {
                    "type": "string",
                    "description": "Permission key, e.g. BROWSE_PROJECTS, from list_all_permissions.",
                },
                "holder": {
                    "type": "object",
                    "description": "Grant holder with type (e.g. group, projectRole, user) and value.",
                },
            },
            "required": ["scheme_id", "permission", "holder"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.delete_permission_scheme_grant",
        "provider": "jira",
        "description": "Remove a grant from a permission scheme (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "scheme_id": {
                    "type": "integer",
                    "description": "Permission scheme ID, from list_permission_schemes.",
                    "x-enum-from": "jira.list_permission_schemes",
                    "x-enum-value-path": "$.permission_schemes[*].id",
                    "x-enum-label-path": "$.permission_schemes[*].name",
                },
                "grant_id": {
                    "type": "integer",
                    "description": "Grant ID, from list_permission_scheme_grants.",
                },
            },
            "required": ["scheme_id", "grant_id"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.get_project_permission_scheme",
        "provider": "jira",
        "description": "Get the permission scheme assigned to a project",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id_or_key": {
                    "type": "string",
                    "description": "Project ID or key, from list_projects.",
                },
                "expand": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Jira expand options to include extra detail in the response.",
                },
            },
            "required": ["project_id_or_key"],
        },
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.assign_project_permission_scheme",
        "provider": "jira",
        "description": "Assign a permission scheme to a project (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id_or_key": {
                    "type": "string",
                    "description": "Project ID or key, from list_projects.",
                },
                "scheme_id": {
                    "type": "integer",
                    "description": "Permission scheme ID, from list_permission_schemes.",
                    "x-enum-from": "jira.list_permission_schemes",
                    "x-enum-value-path": "$.permission_schemes[*].id",
                    "x-enum-label-path": "$.permission_schemes[*].name",
                },
            },
            "required": ["project_id_or_key", "scheme_id"],
        },
        "required_scopes": ["manage:jira-project"],
        "destructive": True,
    },
    {
        "capability_id": "jira.get_project_issue_security_scheme",
        "provider": "jira",
        "description": "Get the issue security scheme assigned to a project",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id_or_key": {
                    "type": "string",
                    "description": "Project ID or key, from list_projects.",
                }
            },
            "required": ["project_id_or_key"],
        },
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.list_project_security_levels",
        "provider": "jira",
        "description": "List issue security levels the user can set in a project",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id_or_key": {
                    "type": "string",
                    "description": "Project ID or key, from list_projects.",
                }
            },
            "required": ["project_id_or_key"],
        },
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.list_notification_schemes",
        "provider": "jira",
        "description": "List notification schemes with who gets emailed per event (paginated, admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Notification scheme IDs to return.",
                },
                "project_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Project IDs, from list_projects.",
                },
                "only_default": {
                    "type": "boolean",
                    "description": "Only return the default notification scheme.",
                },
                "expand": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Jira expand options to include extra detail in the response.",
                },
                "start_at": _START_AT_PROP,
                "max_results": _MAX_RESULTS_PROP,
            },
        },
        "required_scopes": ["manage:jira-configuration"],
    },
    {
        "capability_id": "jira.get_notification_scheme",
        "provider": "jira",
        "description": "Get a notification scheme with its events",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "scheme_id": {
                    "type": "string",
                    "description": "Notification scheme ID, from list_notification_schemes.",
                    "x-enum-from": "jira.list_notification_schemes",
                    "x-enum-value-path": "$.notification_schemes[*].id",
                    "x-enum-label-path": "$.notification_schemes[*].name",
                },
                "expand": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Jira expand options to include extra detail in the response.",
                },
            },
            "required": ["scheme_id"],
        },
        "required_scopes": ["manage:jira-configuration"],
    },
    {
        "capability_id": "jira.create_notification_scheme",
        "provider": "jira",
        "description": "Create a notification scheme (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "Name of the notification scheme.",
                },
                "description": {
                    "type": "string",
                    "description": "Description of the notification scheme.",
                },
                "events": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "Event objects with event and notifications, as in the Jira API.",
                },
            },
            "required": ["name"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.update_notification_scheme",
        "provider": "jira",
        "description": "Rename or redescribe a notification scheme (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "scheme_id": {
                    "type": "string",
                    "description": "Notification scheme ID, from list_notification_schemes.",
                    "x-enum-from": "jira.list_notification_schemes",
                    "x-enum-value-path": "$.notification_schemes[*].id",
                    "x-enum-label-path": "$.notification_schemes[*].name",
                },
                "name": {
                    "type": "string",
                    "description": "New name of the notification scheme.",
                },
                "description": {
                    "type": "string",
                    "description": "New description of the notification scheme.",
                },
            },
            "required": ["scheme_id"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.add_notification_scheme_notifications",
        "provider": "jira",
        "description": "Add notifications to a notification scheme (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "scheme_id": {
                    "type": "string",
                    "description": "Notification scheme ID, from list_notification_schemes.",
                    "x-enum-from": "jira.list_notification_schemes",
                    "x-enum-value-path": "$.notification_schemes[*].id",
                    "x-enum-label-path": "$.notification_schemes[*].name",
                },
                "events": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "Event objects with event and notifications, as in the Jira API.",
                },
            },
            "required": ["scheme_id", "events"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.delete_notification_scheme",
        "provider": "jira",
        "description": "Delete a notification scheme (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "scheme_id": {
                    "type": "string",
                    "description": "Notification scheme ID, from list_notification_schemes.",
                    "x-enum-from": "jira.list_notification_schemes",
                    "x-enum-value-path": "$.notification_schemes[*].id",
                    "x-enum-label-path": "$.notification_schemes[*].name",
                }
            },
            "required": ["scheme_id"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.remove_notification_scheme_notification",
        "provider": "jira",
        "description": "Remove a notification from a notification scheme (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "scheme_id": {
                    "type": "string",
                    "description": "Notification scheme ID, from list_notification_schemes.",
                    "x-enum-from": "jira.list_notification_schemes",
                    "x-enum-value-path": "$.notification_schemes[*].id",
                    "x-enum-label-path": "$.notification_schemes[*].name",
                },
                "notification_id": {
                    "type": "string",
                    "description": "Notification ID, from get_notification_scheme.",
                },
            },
            "required": ["scheme_id", "notification_id"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.list_notification_scheme_projects",
        "provider": "jira",
        "description": "List projects using notification schemes (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "scheme_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Notification scheme IDs, from list_notification_schemes.",
                },
                "project_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Project IDs, from list_projects.",
                },
                "start_at": _START_AT_PROP,
                "max_results": _MAX_RESULTS_PROP,
            },
        },
        "required_scopes": ["manage:jira-configuration"],
    },
    {
        "capability_id": "jira.list_issue_security_schemes",
        "provider": "jira",
        "description": "List issue security schemes with their default level (admin)",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["manage:jira-project"],
    },
    {
        "capability_id": "jira.search_issue_security_schemes",
        "provider": "jira",
        "description": "Search issue security schemes by ID or project (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Issue security scheme IDs to return.",
                },
                "project_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Project IDs, from list_projects.",
                },
                "start_at": _START_AT_PROP,
                "max_results": _MAX_RESULTS_PROP,
            },
        },
        "required_scopes": ["manage:jira-configuration"],
    },
    {
        "capability_id": "jira.get_issue_security_scheme",
        "provider": "jira",
        "description": "Get an issue security scheme with its levels",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "scheme_id": {
                    "type": "string",
                    "description": "Issue security scheme ID, from list_issue_security_schemes.",
                    "x-enum-from": "jira.list_issue_security_schemes",
                    "x-enum-value-path": "$.security_schemes[*].id",
                    "x-enum-label-path": "$.security_schemes[*].name",
                }
            },
            "required": ["scheme_id"],
        },
        "required_scopes": ["manage:jira-project"],
    },
    {
        "capability_id": "jira.create_issue_security_scheme",
        "provider": "jira",
        "description": "Create an issue security scheme (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "Name of the issue security scheme.",
                },
                "description": {
                    "type": "string",
                    "description": "Description of the issue security scheme.",
                },
                "levels": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "Level objects with name, description, isDefault and members.",
                },
            },
            "required": ["name"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.update_issue_security_scheme",
        "provider": "jira",
        "description": "Rename or redescribe an issue security scheme (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "scheme_id": {
                    "type": "string",
                    "description": "Issue security scheme ID, from list_issue_security_schemes.",
                    "x-enum-from": "jira.list_issue_security_schemes",
                    "x-enum-value-path": "$.security_schemes[*].id",
                    "x-enum-label-path": "$.security_schemes[*].name",
                },
                "name": {
                    "type": "string",
                    "description": "New name of the issue security scheme.",
                },
                "description": {
                    "type": "string",
                    "description": "New description of the issue security scheme.",
                },
            },
            "required": ["scheme_id"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.delete_issue_security_scheme",
        "provider": "jira",
        "description": "Delete an issue security scheme (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "scheme_id": {
                    "type": "string",
                    "description": "Issue security scheme ID, from list_issue_security_schemes.",
                    "x-enum-from": "jira.list_issue_security_schemes",
                    "x-enum-value-path": "$.security_schemes[*].id",
                    "x-enum-label-path": "$.security_schemes[*].name",
                }
            },
            "required": ["scheme_id"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.list_issue_security_levels",
        "provider": "jira",
        "description": "List issue security levels across schemes (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Issue security level IDs to return.",
                },
                "scheme_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Issue security scheme IDs, from list_issue_security_schemes.",
                },
                "only_default": {
                    "type": "boolean",
                    "description": "Only return default levels.",
                },
                "start_at": _START_AT_PROP,
                "max_results": _MAX_RESULTS_PROP,
            },
        },
        "required_scopes": ["manage:jira-configuration"],
    },
    {
        "capability_id": "jira.get_issue_security_level",
        "provider": "jira",
        "description": "Get the name and description of an issue security level (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "level_id": {
                    "type": "string",
                    "description": "Issue security level ID, from list_issue_security_levels.",
                }
            },
            "required": ["level_id"],
        },
        "required_scopes": ["manage:jira-configuration"],
    },
    {
        "capability_id": "jira.add_issue_security_levels",
        "provider": "jira",
        "description": "Add levels to an issue security scheme (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "scheme_id": {
                    "type": "string",
                    "description": "Issue security scheme ID, from list_issue_security_schemes.",
                    "x-enum-from": "jira.list_issue_security_schemes",
                    "x-enum-value-path": "$.security_schemes[*].id",
                    "x-enum-label-path": "$.security_schemes[*].name",
                },
                "levels": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "Level objects with name, description, isDefault and members.",
                },
            },
            "required": ["scheme_id", "levels"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.update_issue_security_level",
        "provider": "jira",
        "description": "Rename or redescribe an issue security level (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "scheme_id": {
                    "type": "string",
                    "description": "Issue security scheme ID, from list_issue_security_schemes.",
                    "x-enum-from": "jira.list_issue_security_schemes",
                    "x-enum-value-path": "$.security_schemes[*].id",
                    "x-enum-label-path": "$.security_schemes[*].name",
                },
                "level_id": {
                    "type": "string",
                    "description": "Issue security level ID, from list_issue_security_levels.",
                },
                "name": {"type": "string", "description": "New name of the level."},
                "description": {
                    "type": "string",
                    "description": "New description of the level.",
                },
            },
            "required": ["scheme_id", "level_id"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.remove_issue_security_level",
        "provider": "jira",
        "description": "Remove a level from an issue security scheme, as an async task (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "scheme_id": {
                    "type": "string",
                    "description": "Issue security scheme ID, from list_issue_security_schemes.",
                    "x-enum-from": "jira.list_issue_security_schemes",
                    "x-enum-value-path": "$.security_schemes[*].id",
                    "x-enum-label-path": "$.security_schemes[*].name",
                },
                "level_id": {
                    "type": "string",
                    "description": "Issue security level ID, from list_issue_security_levels.",
                },
                "replace_with": {
                    "type": "string",
                    "description": "Level ID to move issues to, from list_issue_security_levels.",
                },
            },
            "required": ["scheme_id", "level_id"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.set_default_issue_security_levels",
        "provider": "jira",
        "description": "Set the default level of issue security schemes (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "defaults": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "Objects with issueSecuritySchemeId and defaultLevelId.",
                }
            },
            "required": ["defaults"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.list_issue_security_level_members",
        "provider": "jira",
        "description": "List members of issue security levels (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Member IDs to return.",
                },
                "scheme_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Issue security scheme IDs, from list_issue_security_schemes.",
                },
                "level_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Issue security level IDs, from list_issue_security_levels.",
                },
                "expand": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Jira expand options to include extra detail in the response.",
                },
                "start_at": _START_AT_PROP,
                "max_results": _MAX_RESULTS_PROP,
            },
        },
        "required_scopes": ["manage:jira-configuration"],
    },
    {
        "capability_id": "jira.list_issue_security_scheme_members",
        "provider": "jira",
        "description": "List level members of one issue security scheme (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "scheme_id": {
                    "type": "string",
                    "description": "Issue security scheme ID, from list_issue_security_schemes.",
                    "x-enum-from": "jira.list_issue_security_schemes",
                    "x-enum-value-path": "$.security_schemes[*].id",
                    "x-enum-label-path": "$.security_schemes[*].name",
                },
                "level_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Issue security level IDs, from list_issue_security_levels.",
                },
                "expand": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Jira expand options to include extra detail in the response.",
                },
                "start_at": _START_AT_PROP,
                "max_results": _MAX_RESULTS_PROP,
            },
            "required": ["scheme_id"],
        },
        "required_scopes": ["manage:jira-configuration"],
    },
    {
        "capability_id": "jira.add_issue_security_level_members",
        "provider": "jira",
        "description": "Add members to an issue security level (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "scheme_id": {
                    "type": "string",
                    "description": "Issue security scheme ID, from list_issue_security_schemes.",
                    "x-enum-from": "jira.list_issue_security_schemes",
                    "x-enum-value-path": "$.security_schemes[*].id",
                    "x-enum-label-path": "$.security_schemes[*].name",
                },
                "level_id": {
                    "type": "string",
                    "description": "Issue security level ID, from list_issue_security_levels.",
                },
                "members": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "Member objects with type (e.g. group, user) and parameter.",
                },
            },
            "required": ["scheme_id", "level_id", "members"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.remove_issue_security_level_member",
        "provider": "jira",
        "description": "Remove a member from an issue security level (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "scheme_id": {
                    "type": "string",
                    "description": "Issue security scheme ID, from list_issue_security_schemes.",
                    "x-enum-from": "jira.list_issue_security_schemes",
                    "x-enum-value-path": "$.security_schemes[*].id",
                    "x-enum-label-path": "$.security_schemes[*].name",
                },
                "level_id": {
                    "type": "string",
                    "description": "Issue security level ID, from list_issue_security_levels.",
                },
                "member_id": {
                    "type": "string",
                    "description": "Member ID, from list_issue_security_level_members.",
                },
            },
            "required": ["scheme_id", "level_id", "member_id"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.list_issue_security_scheme_projects",
        "provider": "jira",
        "description": "List projects using issue security schemes (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "scheme_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Issue security scheme IDs, from list_issue_security_schemes.",
                },
                "project_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Project IDs, from list_projects.",
                },
                "start_at": _START_AT_PROP,
                "max_results": _MAX_RESULTS_PROP,
            },
        },
        "required_scopes": ["manage:jira-configuration"],
    },
    {
        "capability_id": "jira.assign_issue_security_scheme_to_project",
        "provider": "jira",
        "description": "Assign an issue security scheme to a project, as an async task (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Project ID, from list_projects.",
                },
                "scheme_id": {
                    "type": "string",
                    "description": "Issue security scheme ID, from list_issue_security_schemes.",
                    "x-enum-from": "jira.list_issue_security_schemes",
                    "x-enum-value-path": "$.security_schemes[*].id",
                    "x-enum-label-path": "$.security_schemes[*].name",
                },
                "level_mappings": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "Objects with oldLevelId and newLevelId for existing issues.",
                },
            },
            "required": ["project_id", "scheme_id"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.list_priority_schemes",
        "provider": "jira",
        "description": "List priority schemes (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "priority_ids": {
                    "type": "array",
                    "items": {"type": "integer"},
                    "description": "Only schemes containing these priority IDs, from search_priorities.",
                },
                "scheme_ids": {
                    "type": "array",
                    "items": {"type": "integer"},
                    "description": "Priority scheme IDs to return.",
                },
                "scheme_name": {
                    "type": "string",
                    "description": "Text to match against scheme names.",
                },
                "only_default": {
                    "type": "boolean",
                    "description": "Only return the default priority scheme.",
                },
                "order_by": {
                    "type": "string",
                    "enum": ["name", "+name", "-name"],
                    "description": "Sort order of the results.",
                },
                "expand": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Jira expand options to include extra detail in the response.",
                },
                "start_at": _START_AT_PROP,
                "max_results": _MAX_RESULTS_PROP,
            },
        },
        "required_scopes": ["manage:jira-configuration"],
    },
    {
        "capability_id": "jira.create_priority_scheme",
        "provider": "jira",
        "description": "Create a priority scheme, possibly as an async task (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "Name of the priority scheme.",
                },
                "default_priority_id": {
                    "type": "integer",
                    "description": "Default priority ID, from search_priorities.",
                },
                "priority_ids": {
                    "type": "array",
                    "items": {"type": "integer"},
                    "description": "Priority IDs in the scheme, from search_priorities.",
                },
                "description": {
                    "type": "string",
                    "description": "Description of the priority scheme.",
                },
                "project_ids": {
                    "type": "array",
                    "items": {"type": "integer"},
                    "description": "Project IDs to assign the scheme to, from list_projects.",
                },
                "mappings": {
                    "type": "object",
                    "description": "Priority mappings for issues in moved projects, as in the Jira API.",
                },
            },
            "required": ["name", "default_priority_id", "priority_ids"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.update_priority_scheme",
        "provider": "jira",
        "description": "Update a priority scheme, possibly as an async task (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "scheme_id": {
                    "type": "string",
                    "description": "Priority scheme ID, from list_priority_schemes.",
                    "x-enum-from": "jira.list_priority_schemes",
                    "x-enum-value-path": "$.priority_schemes[*].id",
                    "x-enum-label-path": "$.priority_schemes[*].name",
                },
                "name": {
                    "type": "string",
                    "description": "New name of the priority scheme.",
                },
                "description": {
                    "type": "string",
                    "description": "New description of the priority scheme.",
                },
                "default_priority_id": {
                    "type": "integer",
                    "description": "Default priority ID, from search_priorities.",
                },
                "priorities": {
                    "type": "object",
                    "description": "Priorities to add or remove, as in the Jira API.",
                },
                "projects": {
                    "type": "object",
                    "description": "Projects to add or remove, as in the Jira API.",
                },
                "mappings": {
                    "type": "object",
                    "description": "Priority mappings for affected issues, as in the Jira API.",
                },
            },
            "required": ["scheme_id"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.delete_priority_scheme",
        "provider": "jira",
        "description": "Delete a priority scheme (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "scheme_id": {
                    "type": "string",
                    "description": "Priority scheme ID, from list_priority_schemes.",
                    "x-enum-from": "jira.list_priority_schemes",
                    "x-enum-value-path": "$.priority_schemes[*].id",
                    "x-enum-label-path": "$.priority_schemes[*].name",
                }
            },
            "required": ["scheme_id"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.list_priority_scheme_priorities",
        "provider": "jira",
        "description": "List priorities in a priority scheme (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "scheme_id": {
                    "type": "string",
                    "description": "Priority scheme ID, from list_priority_schemes.",
                    "x-enum-from": "jira.list_priority_schemes",
                    "x-enum-value-path": "$.priority_schemes[*].id",
                    "x-enum-label-path": "$.priority_schemes[*].name",
                },
                "start_at": _START_AT_PROP,
                "max_results": _MAX_RESULTS_PROP,
            },
            "required": ["scheme_id"],
        },
        "required_scopes": ["manage:jira-configuration"],
    },
    {
        "capability_id": "jira.list_priority_scheme_projects",
        "provider": "jira",
        "description": "List projects using a priority scheme (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "scheme_id": {
                    "type": "string",
                    "description": "Priority scheme ID, from list_priority_schemes.",
                    "x-enum-from": "jira.list_priority_schemes",
                    "x-enum-value-path": "$.priority_schemes[*].id",
                    "x-enum-label-path": "$.priority_schemes[*].name",
                },
                "project_ids": {
                    "type": "array",
                    "items": {"type": "integer"},
                    "description": "Project IDs to narrow the results, from list_projects.",
                },
                "query": {
                    "type": "string",
                    "description": "Text to match against project names.",
                },
                "start_at": _START_AT_PROP,
                "max_results": _MAX_RESULTS_PROP,
            },
            "required": ["scheme_id"],
        },
        "required_scopes": ["manage:jira-configuration"],
    },
    {
        "capability_id": "jira.list_available_priorities_for_scheme",
        "provider": "jira",
        "description": "List priorities that can be added to a priority scheme (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "scheme_id": {
                    "type": "string",
                    "description": "Priority scheme ID, from list_priority_schemes.",
                    "x-enum-from": "jira.list_priority_schemes",
                    "x-enum-value-path": "$.priority_schemes[*].id",
                    "x-enum-label-path": "$.priority_schemes[*].name",
                },
                "query": {
                    "type": "string",
                    "description": "Text to match against priority names.",
                },
                "exclude": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Priority IDs to leave out.",
                },
                "start_at": _START_AT_PROP,
                "max_results": _MAX_RESULTS_PROP,
            },
            "required": ["scheme_id"],
        },
        "required_scopes": ["manage:jira-configuration"],
    },
    {
        "capability_id": "jira.suggest_priority_scheme_mappings",
        "provider": "jira",
        "description": "Suggest priority mappings needed when changing a priority scheme (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "scheme_id": {
                    "type": "integer",
                    "description": "Priority scheme ID, from list_priority_schemes.",
                },
                "priorities": {
                    "type": "object",
                    "description": "Priorities being added or removed, as in the Jira API.",
                },
                "projects": {
                    "type": "object",
                    "description": "Projects being added, as in the Jira API.",
                },
                "start_at": _START_AT_PROP,
                "max_results": _MAX_RESULTS_PROP,
            },
        },
        "required_scopes": ["manage:jira-configuration"],
    },
    {
        "capability_id": "jira.list_issue_type_schemes",
        "provider": "jira",
        "description": "List issue type schemes (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "ids": {
                    "type": "array",
                    "items": {"type": "integer"},
                    "description": "Issue type scheme IDs to return.",
                },
                "order_by": {
                    "type": "string",
                    "enum": ["name", "-name", "id", "-id"],
                    "description": "Sort order of the results.",
                },
                "expand": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Jira expand options to include extra detail in the response.",
                },
                "query": {
                    "type": "string",
                    "description": "Text to match against scheme names.",
                },
                "start_at": _START_AT_PROP,
                "max_results": _MAX_RESULTS_PROP,
            },
        },
        "required_scopes": ["manage:jira-configuration"],
    },
    {
        "capability_id": "jira.create_issue_type_scheme",
        "provider": "jira",
        "description": "Create an issue type scheme (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "Name of the issue type scheme.",
                },
                "issue_type_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Issue type IDs, from list_all_issue_types.",
                },
                "default_issue_type_id": {
                    "type": "string",
                    "description": "Default issue type ID, from list_all_issue_types.",
                },
                "description": {
                    "type": "string",
                    "description": "Description of the issue type scheme.",
                },
            },
            "required": ["name", "issue_type_ids"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.list_issue_type_scheme_items",
        "provider": "jira",
        "description": "List issue types in issue type schemes (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "scheme_ids": {
                    "type": "array",
                    "items": {"type": "integer"},
                    "description": "Issue type scheme IDs, from list_issue_type_schemes.",
                },
                "start_at": _START_AT_PROP,
                "max_results": _MAX_RESULTS_PROP,
            },
        },
        "required_scopes": ["manage:jira-configuration"],
    },
    {
        "capability_id": "jira.list_issue_type_schemes_for_projects",
        "provider": "jira",
        "description": "List the issue type scheme each project uses (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_ids": {
                    "type": "array",
                    "items": {"type": "integer"},
                    "description": "Project IDs, from list_projects.",
                },
                "start_at": _START_AT_PROP,
                "max_results": _MAX_RESULTS_PROP,
            },
            "required": ["project_ids"],
        },
        "required_scopes": ["manage:jira-configuration"],
    },
    {
        "capability_id": "jira.assign_issue_type_scheme_to_project",
        "provider": "jira",
        "description": "Assign an issue type scheme to a project (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "scheme_id": {
                    "type": "string",
                    "description": "Issue type scheme ID, from list_issue_type_schemes.",
                    "x-enum-from": "jira.list_issue_type_schemes",
                    "x-enum-value-path": "$.issue_type_schemes[*].id",
                    "x-enum-label-path": "$.issue_type_schemes[*].name",
                },
                "project_id": {
                    "type": "string",
                    "description": "Project ID, from list_projects.",
                },
            },
            "required": ["scheme_id", "project_id"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.update_issue_type_scheme",
        "provider": "jira",
        "description": "Update an issue type scheme's name, description or default type (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "scheme_id": {
                    "type": "string",
                    "description": "Issue type scheme ID, from list_issue_type_schemes.",
                    "x-enum-from": "jira.list_issue_type_schemes",
                    "x-enum-value-path": "$.issue_type_schemes[*].id",
                    "x-enum-label-path": "$.issue_type_schemes[*].name",
                },
                "name": {
                    "type": "string",
                    "description": "New name of the issue type scheme.",
                },
                "description": {
                    "type": "string",
                    "description": "New description of the issue type scheme.",
                },
                "default_issue_type_id": {
                    "type": "string",
                    "description": "Default issue type ID, from list_all_issue_types.",
                },
            },
            "required": ["scheme_id"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.delete_issue_type_scheme",
        "provider": "jira",
        "description": "Delete an issue type scheme (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "scheme_id": {
                    "type": "string",
                    "description": "Issue type scheme ID, from list_issue_type_schemes.",
                    "x-enum-from": "jira.list_issue_type_schemes",
                    "x-enum-value-path": "$.issue_type_schemes[*].id",
                    "x-enum-label-path": "$.issue_type_schemes[*].name",
                }
            },
            "required": ["scheme_id"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.add_issue_types_to_issue_type_scheme",
        "provider": "jira",
        "description": "Add issue types to an issue type scheme (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "scheme_id": {
                    "type": "string",
                    "description": "Issue type scheme ID, from list_issue_type_schemes.",
                    "x-enum-from": "jira.list_issue_type_schemes",
                    "x-enum-value-path": "$.issue_type_schemes[*].id",
                    "x-enum-label-path": "$.issue_type_schemes[*].name",
                },
                "issue_type_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Issue type IDs, from list_all_issue_types.",
                },
            },
            "required": ["scheme_id", "issue_type_ids"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.reorder_issue_type_scheme_issue_types",
        "provider": "jira",
        "description": "Change the order of issue types in an issue type scheme (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "scheme_id": {
                    "type": "string",
                    "description": "Issue type scheme ID, from list_issue_type_schemes.",
                    "x-enum-from": "jira.list_issue_type_schemes",
                    "x-enum-value-path": "$.issue_type_schemes[*].id",
                    "x-enum-label-path": "$.issue_type_schemes[*].name",
                },
                "issue_type_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Issue type IDs, from list_all_issue_types.",
                },
                "after": {
                    "type": "string",
                    "description": "Issue type ID to place the moved types after.",
                },
                "position": {
                    "type": "string",
                    "enum": ["First", "Last"],
                    "description": "Move to the first or last position.",
                },
            },
            "required": ["scheme_id", "issue_type_ids"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.remove_issue_type_from_issue_type_scheme",
        "provider": "jira",
        "description": "Remove an issue type from an issue type scheme (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "scheme_id": {
                    "type": "string",
                    "description": "Issue type scheme ID, from list_issue_type_schemes.",
                    "x-enum-from": "jira.list_issue_type_schemes",
                    "x-enum-value-path": "$.issue_type_schemes[*].id",
                    "x-enum-label-path": "$.issue_type_schemes[*].name",
                },
                "issue_type_id": {
                    "type": "string",
                    "description": "Issue type ID, from list_issue_type_scheme_items.",
                },
            },
            "required": ["scheme_id", "issue_type_id"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.list_issue_type_screen_schemes",
        "provider": "jira",
        "description": "List issue type screen schemes (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "ids": {
                    "type": "array",
                    "items": {"type": "integer"},
                    "description": "Issue type screen scheme IDs to return.",
                },
                "query": {
                    "type": "string",
                    "description": "Text to match against scheme names.",
                },
                "order_by": {
                    "type": "string",
                    "enum": ["name", "-name", "id", "-id"],
                    "description": "Sort order of the results.",
                },
                "expand": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Jira expand options to include extra detail in the response.",
                },
                "start_at": _START_AT_PROP,
                "max_results": _MAX_RESULTS_PROP,
            },
        },
        "required_scopes": ["manage:jira-configuration"],
    },
    {
        "capability_id": "jira.create_issue_type_screen_scheme",
        "provider": "jira",
        "description": "Create an issue type screen scheme (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "Name of the issue type screen scheme.",
                },
                "mappings": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "Objects with issueTypeId (or default) and screenSchemeId.",
                },
                "description": {
                    "type": "string",
                    "description": "Description of the issue type screen scheme.",
                },
            },
            "required": ["name", "mappings"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.list_issue_type_screen_scheme_items",
        "provider": "jira",
        "description": "List issue type to screen scheme mappings (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "scheme_ids": {
                    "type": "array",
                    "items": {"type": "integer"},
                    "description": "Issue type screen scheme IDs, from list_issue_type_screen_schemes.",
                },
                "start_at": _START_AT_PROP,
                "max_results": _MAX_RESULTS_PROP,
            },
        },
        "required_scopes": ["manage:jira-configuration"],
    },
    {
        "capability_id": "jira.list_issue_type_screen_schemes_for_projects",
        "provider": "jira",
        "description": "List the issue type screen scheme each project uses (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_ids": {
                    "type": "array",
                    "items": {"type": "integer"},
                    "description": "Project IDs, from list_projects.",
                },
                "start_at": _START_AT_PROP,
                "max_results": _MAX_RESULTS_PROP,
            },
            "required": ["project_ids"],
        },
        "required_scopes": ["manage:jira-configuration"],
    },
    {
        "capability_id": "jira.assign_issue_type_screen_scheme_to_project",
        "provider": "jira",
        "description": "Assign an issue type screen scheme to a project (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "scheme_id": {
                    "type": "string",
                    "description": "Issue type screen scheme ID, from list_issue_type_screen_schemes.",
                    "x-enum-from": "jira.list_issue_type_screen_schemes",
                    "x-enum-value-path": "$.issue_type_screen_schemes[*].id",
                    "x-enum-label-path": "$.issue_type_screen_schemes[*].name",
                },
                "project_id": {
                    "type": "string",
                    "description": "Project ID, from list_projects.",
                },
            },
            "required": ["scheme_id", "project_id"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.update_issue_type_screen_scheme",
        "provider": "jira",
        "description": "Rename or redescribe an issue type screen scheme (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "scheme_id": {
                    "type": "string",
                    "description": "Issue type screen scheme ID, from list_issue_type_screen_schemes.",
                    "x-enum-from": "jira.list_issue_type_screen_schemes",
                    "x-enum-value-path": "$.issue_type_screen_schemes[*].id",
                    "x-enum-label-path": "$.issue_type_screen_schemes[*].name",
                },
                "name": {"type": "string", "description": "New name of the scheme."},
                "description": {
                    "type": "string",
                    "description": "New description of the scheme.",
                },
            },
            "required": ["scheme_id"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.delete_issue_type_screen_scheme",
        "provider": "jira",
        "description": "Delete an issue type screen scheme (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "scheme_id": {
                    "type": "string",
                    "description": "Issue type screen scheme ID, from list_issue_type_screen_schemes.",
                    "x-enum-from": "jira.list_issue_type_screen_schemes",
                    "x-enum-value-path": "$.issue_type_screen_schemes[*].id",
                    "x-enum-label-path": "$.issue_type_screen_schemes[*].name",
                }
            },
            "required": ["scheme_id"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.append_issue_type_screen_scheme_mappings",
        "provider": "jira",
        "description": "Add issue type to screen scheme mappings (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "scheme_id": {
                    "type": "string",
                    "description": "Issue type screen scheme ID, from list_issue_type_screen_schemes.",
                    "x-enum-from": "jira.list_issue_type_screen_schemes",
                    "x-enum-value-path": "$.issue_type_screen_schemes[*].id",
                    "x-enum-label-path": "$.issue_type_screen_schemes[*].name",
                },
                "mappings": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "Objects with issueTypeId and screenSchemeId.",
                },
            },
            "required": ["scheme_id", "mappings"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.set_issue_type_screen_scheme_default",
        "provider": "jira",
        "description": "Set the default screen scheme of an issue type screen scheme (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "scheme_id": {
                    "type": "string",
                    "description": "Issue type screen scheme ID, from list_issue_type_screen_schemes.",
                    "x-enum-from": "jira.list_issue_type_screen_schemes",
                    "x-enum-value-path": "$.issue_type_screen_schemes[*].id",
                    "x-enum-label-path": "$.issue_type_screen_schemes[*].name",
                },
                "screen_scheme_id": {
                    "type": "string",
                    "description": "Screen scheme ID, from list_screen_schemes.",
                },
            },
            "required": ["scheme_id", "screen_scheme_id"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.remove_issue_type_screen_scheme_mappings",
        "provider": "jira",
        "description": "Remove issue type mappings from an issue type screen scheme (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "scheme_id": {
                    "type": "string",
                    "description": "Issue type screen scheme ID, from list_issue_type_screen_schemes.",
                    "x-enum-from": "jira.list_issue_type_screen_schemes",
                    "x-enum-value-path": "$.issue_type_screen_schemes[*].id",
                    "x-enum-label-path": "$.issue_type_screen_schemes[*].name",
                },
                "issue_type_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Issue type IDs, from list_all_issue_types.",
                },
            },
            "required": ["scheme_id", "issue_type_ids"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.list_issue_type_screen_scheme_projects",
        "provider": "jira",
        "description": "List projects using an issue type screen scheme (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "scheme_id": {
                    "type": "string",
                    "description": "Issue type screen scheme ID, from list_issue_type_screen_schemes.",
                    "x-enum-from": "jira.list_issue_type_screen_schemes",
                    "x-enum-value-path": "$.issue_type_screen_schemes[*].id",
                    "x-enum-label-path": "$.issue_type_screen_schemes[*].name",
                },
                "query": {
                    "type": "string",
                    "description": "Text to match against project names.",
                },
                "start_at": _START_AT_PROP,
                "max_results": _MAX_RESULTS_PROP,
            },
            "required": ["scheme_id"],
        },
        "required_scopes": ["manage:jira-configuration"],
    },
    {
        "capability_id": "jira.search_workflows",
        "provider": "jira",
        "description": "Search workflows with their statuses (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "Text to match against workflow names.",
                },
                "order_by": {
                    "type": "string",
                    "description": "Sort field such as name, -name, created or updated.",
                },
                "scope": {
                    "type": "string",
                    "description": "Workflow scope, GLOBAL or PROJECT.",
                },
                "is_active": {
                    "type": "boolean",
                    "description": "Only active or only inactive workflows.",
                },
                "project_id": {
                    "type": "integer",
                    "description": "Only workflows in this project's scope, from list_projects.",
                },
                "expand": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Jira expand options to include extra detail in the response.",
                },
                "start_at": _START_AT_PROP,
                "max_results": _MAX_RESULTS_PROP,
            },
        },
        "required_scopes": ["manage:jira-configuration"],
    },
    {
        "capability_id": "jira.bulk_get_workflows",
        "provider": "jira",
        "description": "Get workflows by ID, name or project and issue type (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workflow_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Workflow IDs, from search_workflows.",
                },
                "workflow_names": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Workflow names, from search_workflows.",
                },
                "project_and_issue_types": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "Objects with projectId and issueTypeId.",
                },
            },
        },
        "required_scopes": ["manage:jira-configuration"],
    },
    {
        "capability_id": "jira.preview_workflows",
        "provider": "jira",
        "description": "Preview workflows used by a project (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Project ID, from list_projects.",
                },
                "issue_type_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Issue type IDs, from list_all_issue_types.",
                },
                "workflow_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Workflow IDs, from search_workflows.",
                },
                "workflow_names": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Workflow names, from search_workflows.",
                },
            },
            "required": ["project_id"],
        },
        "required_scopes": ["manage:jira-configuration"],
    },
    {
        "capability_id": "jira.get_workflow_capabilities",
        "provider": "jira",
        "description": "List rules and triggers available to a workflow (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workflow_id": {
                    "type": "string",
                    "description": "Workflow entity ID, from search_workflows.",
                },
                "project_id": {
                    "type": "string",
                    "description": "Project ID, from list_projects.",
                },
                "issue_type_id": {
                    "type": "string",
                    "description": "Issue type ID, from list_all_issue_types.",
                },
            },
        },
        "required_scopes": ["manage:jira-configuration"],
    },
    {
        "capability_id": "jira.create_workflows",
        "provider": "jira",
        "description": "Create workflows and statuses in bulk (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "scope": {
                    "type": "object",
                    "description": "Scope object with type GLOBAL or PROJECT and project id.",
                },
                "statuses": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "Status objects referenced by the workflows, as in the Jira API.",
                },
                "workflows": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "Workflow definitions with name, statuses and transitions.",
                },
            },
            "required": ["scope", "workflows"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.validate_create_workflows",
        "provider": "jira",
        "description": "Validate a create_workflows payload without saving it (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "payload": {
                    "type": "object",
                    "description": "The create_workflows body: scope, statuses and workflows.",
                },
                "validation_options": {
                    "type": "object",
                    "description": "Options such as levels to report, as in the Jira API.",
                },
            },
            "required": ["payload"],
        },
        "required_scopes": ["manage:jira-configuration"],
    },
    {
        "capability_id": "jira.update_workflows",
        "provider": "jira",
        "description": "Update workflows and statuses in bulk (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "statuses": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "Status objects referenced by the workflows, as in the Jira API.",
                },
                "workflows": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "Workflow definitions with id, version, statuses and transitions.",
                },
            },
            "required": ["workflows"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.validate_update_workflows",
        "provider": "jira",
        "description": "Validate an update_workflows payload without saving it (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "payload": {
                    "type": "object",
                    "description": "The update_workflows body: statuses and workflows.",
                },
                "validation_options": {
                    "type": "object",
                    "description": "Options such as levels to report, as in the Jira API.",
                },
            },
            "required": ["payload"],
        },
        "required_scopes": ["manage:jira-configuration"],
    },
    {
        "capability_id": "jira.copy_workflow",
        "provider": "jira",
        "description": "Copy a workflow under a new name (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workflow_id": {
                    "type": "string",
                    "description": "Workflow entity ID, from search_workflows.",
                },
                "workflow_name": {
                    "type": "string",
                    "description": "Name of the new workflow.",
                },
                "description": {
                    "type": "string",
                    "description": "Description of the new workflow.",
                },
            },
            "required": ["workflow_id", "workflow_name"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.delete_inactive_workflow",
        "provider": "jira",
        "description": "Delete an inactive workflow (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workflow_id": {
                    "type": "string",
                    "description": "Workflow entity ID, from search_workflows.",
                }
            },
            "required": ["workflow_id"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.get_default_workflow_editor",
        "provider": "jira",
        "description": "Get the user's default workflow editor",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["manage:jira-configuration"],
    },
    {
        "capability_id": "jira.list_workflow_history",
        "provider": "jira",
        "description": "List saved versions of a workflow (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "expand": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Jira expand options to include extra detail in the response.",
                },
                "workflow_id": {
                    "type": "string",
                    "description": "Workflow entity ID, from search_workflows.",
                },
            },
            "required": ["workflow_id"],
        },
        "required_scopes": ["manage:jira-configuration"],
    },
    {
        "capability_id": "jira.get_workflow_history_version",
        "provider": "jira",
        "description": "Read one saved version of a workflow (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workflow_id": {
                    "type": "string",
                    "description": "Workflow entity ID, from search_workflows.",
                },
                "version": {
                    "type": "integer",
                    "description": "Version number, from list_workflow_history.",
                },
            },
            "required": ["workflow_id", "version"],
        },
        "required_scopes": ["manage:jira-configuration"],
    },
    {
        "capability_id": "jira.list_workflow_project_usages",
        "provider": "jira",
        "description": "List projects using a workflow (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workflow_id": {
                    "type": "string",
                    "description": "Workflow entity ID, from search_workflows.",
                },
                "next_page_token": {
                    "type": "string",
                    "description": "Cursor from next_page_token in the previous response.",
                },
                "max_results": _MAX_RESULTS_PROP,
            },
            "required": ["workflow_id"],
        },
        "required_scopes": ["manage:jira-configuration"],
    },
    {
        "capability_id": "jira.list_workflow_scheme_usages",
        "provider": "jira",
        "description": "List workflow schemes using a workflow (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workflow_id": {
                    "type": "string",
                    "description": "Workflow entity ID, from search_workflows.",
                },
                "next_page_token": {
                    "type": "string",
                    "description": "Cursor from next_page_token in the previous response.",
                },
                "max_results": _MAX_RESULTS_PROP,
            },
            "required": ["workflow_id"],
        },
        "required_scopes": ["manage:jira-configuration"],
    },
    {
        "capability_id": "jira.list_workflow_issue_type_usages",
        "provider": "jira",
        "description": "List issue types in a project that use a workflow (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workflow_id": {
                    "type": "string",
                    "description": "Workflow entity ID, from search_workflows.",
                },
                "project_id": {
                    "type": "integer",
                    "description": "Project ID, from list_workflow_project_usages.",
                },
                "next_page_token": {
                    "type": "string",
                    "description": "Cursor from next_page_token in the previous response.",
                },
                "max_results": _MAX_RESULTS_PROP,
            },
            "required": ["workflow_id", "project_id"],
        },
        "required_scopes": ["manage:jira-configuration"],
    },
    {
        "capability_id": "jira.list_workflow_transition_rules",
        "provider": "jira",
        "description": "List configurations of Forge or Connect transition rules (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "types": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Rule types: postfunction, condition or validator.",
                },
                "keys": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Rule keys to narrow the results.",
                },
                "workflow_names": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Workflow names, from search_workflows.",
                },
                "with_tags": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Only rules with these tags.",
                },
                "draft": {
                    "type": "boolean",
                    "description": "Read draft workflows instead of published ones.",
                },
                "expand": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Jira expand options to include extra detail in the response.",
                },
                "start_at": _START_AT_PROP,
                "max_results": _max_results_prop(10, 50),
            },
            "required": ["types"],
        },
        "required_scopes": ["manage:jira-configuration"],
    },
    {
        "capability_id": "jira.update_workflow_transition_rules",
        "provider": "jira",
        "description": "Update configurations of Forge or Connect transition rules (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "workflows": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "Workflow objects with workflowId and rule configurations.",
                }
            },
            "required": ["workflows"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.list_workflow_schemes",
        "provider": "jira",
        "description": "List workflow schemes (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "start_at": _START_AT_PROP,
                "max_results": _MAX_RESULTS_PROP,
            },
        },
        "required_scopes": ["manage:jira-configuration"],
    },
    {
        "capability_id": "jira.get_workflow_scheme",
        "provider": "jira",
        "description": "Get a workflow scheme (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "scheme_id": {
                    "type": "integer",
                    "description": "Workflow scheme ID, from list_workflow_schemes.",
                    "x-enum-from": "jira.list_workflow_schemes",
                    "x-enum-value-path": "$.workflow_schemes[*].id",
                    "x-enum-label-path": "$.workflow_schemes[*].name",
                },
                "return_draft_if_exists": {
                    "type": "boolean",
                    "description": "Return the draft scheme when one exists.",
                },
            },
            "required": ["scheme_id"],
        },
        "required_scopes": ["manage:jira-configuration"],
    },
    {
        "capability_id": "jira.create_workflow_scheme",
        "provider": "jira",
        "description": "Create a workflow scheme (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "Name of the workflow scheme.",
                },
                "description": {
                    "type": "string",
                    "description": "Description of the workflow scheme.",
                },
                "default_workflow": {
                    "type": "string",
                    "description": "Name of the default workflow, from search_workflows.",
                },
                "issue_type_mappings": {
                    "type": "object",
                    "description": "Map of issue type ID to workflow name.",
                },
            },
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.update_workflow_scheme",
        "provider": "jira",
        "description": "Update a workflow scheme or its draft (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "scheme_id": {
                    "type": "integer",
                    "description": "Workflow scheme ID, from list_workflow_schemes.",
                    "x-enum-from": "jira.list_workflow_schemes",
                    "x-enum-value-path": "$.workflow_schemes[*].id",
                    "x-enum-label-path": "$.workflow_schemes[*].name",
                },
                "name": {
                    "type": "string",
                    "description": "Name of the workflow scheme.",
                },
                "description": {
                    "type": "string",
                    "description": "Description of the workflow scheme.",
                },
                "default_workflow": {
                    "type": "string",
                    "description": "Name of the default workflow, from search_workflows.",
                },
                "issue_type_mappings": {
                    "type": "object",
                    "description": "Map of issue type ID to workflow name.",
                },
                "update_draft_if_needed": {
                    "type": "boolean",
                    "description": "Update the draft scheme, creating it if the scheme is active.",
                },
            },
            "required": ["scheme_id"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.delete_workflow_scheme",
        "provider": "jira",
        "description": "Delete an inactive workflow scheme (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "scheme_id": {
                    "type": "integer",
                    "description": "Workflow scheme ID, from list_workflow_schemes.",
                    "x-enum-from": "jira.list_workflow_schemes",
                    "x-enum-value-path": "$.workflow_schemes[*].id",
                    "x-enum-label-path": "$.workflow_schemes[*].name",
                }
            },
            "required": ["scheme_id"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.bulk_get_workflow_schemes",
        "provider": "jira",
        "description": "Get workflow schemes by ID or project (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "scheme_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Workflow scheme IDs, from list_workflow_schemes.",
                },
                "project_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Project IDs, from list_projects.",
                },
            },
        },
        "required_scopes": ["manage:jira-configuration"],
    },
    {
        "capability_id": "jira.update_workflow_scheme_mappings",
        "provider": "jira",
        "description": "Update a workflow scheme with status mappings, as an async task (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "scheme_id": {
                    "type": "string",
                    "description": "Workflow scheme ID, from list_workflow_schemes.",
                },
                "name": {
                    "type": "string",
                    "description": "Name of the workflow scheme.",
                },
                "description": {
                    "type": "string",
                    "description": "Description of the workflow scheme.",
                },
                "version": {
                    "type": "object",
                    "description": "Version object from bulk_get_workflow_schemes, with id and versionNumber.",
                },
                "default_workflow_id": {
                    "type": "string",
                    "description": "Workflow entity ID, from search_workflows.",
                },
                "workflows_for_issue_types": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "Objects with workflowId and issueTypeIds.",
                },
                "status_mappings_by_workflows": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "Status mappings per workflow, as in the Jira API.",
                },
                "status_mappings_by_issue_type_override": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "Status mappings per issue type, as in the Jira API.",
                },
            },
            "required": ["scheme_id", "name", "description", "version"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.get_required_workflow_scheme_mappings",
        "provider": "jira",
        "description": "List status mappings needed for a workflow scheme update (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "scheme_id": {
                    "type": "string",
                    "description": "Workflow scheme ID, from list_workflow_schemes.",
                },
                "workflows_for_issue_types": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "Objects with workflowId and issueTypeIds.",
                },
                "default_workflow_id": {
                    "type": "string",
                    "description": "Workflow entity ID, from search_workflows.",
                },
            },
            "required": ["scheme_id", "workflows_for_issue_types"],
        },
        "required_scopes": ["manage:jira-configuration"],
    },
    {
        "capability_id": "jira.switch_project_workflow_scheme",
        "provider": "jira",
        "description": "Switch a project to another workflow scheme, as an async task (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Project ID, from list_projects.",
                },
                "target_scheme_id": {
                    "type": "string",
                    "description": "Workflow scheme ID, from list_workflow_schemes.",
                },
                "mappings_by_issue_type_override": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "Status mappings per issue type, as in the Jira API.",
                },
            },
            "required": ["project_id", "target_scheme_id"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.list_workflow_scheme_project_usages",
        "provider": "jira",
        "description": "List projects using a workflow scheme (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "scheme_id": {
                    "type": "integer",
                    "description": "Workflow scheme ID, from list_workflow_schemes.",
                    "x-enum-from": "jira.list_workflow_schemes",
                    "x-enum-value-path": "$.workflow_schemes[*].id",
                    "x-enum-label-path": "$.workflow_schemes[*].name",
                },
                "next_page_token": {
                    "type": "string",
                    "description": "Cursor from next_page_token in the previous response.",
                },
                "max_results": _MAX_RESULTS_PROP,
            },
            "required": ["scheme_id"],
        },
        "required_scopes": ["manage:jira-configuration"],
    },
    {
        "capability_id": "jira.get_workflow_scheme_default_workflow",
        "provider": "jira",
        "description": "Get the default workflow of a workflow scheme (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "scheme_id": {
                    "type": "integer",
                    "description": "Workflow scheme ID, from list_workflow_schemes.",
                    "x-enum-from": "jira.list_workflow_schemes",
                    "x-enum-value-path": "$.workflow_schemes[*].id",
                    "x-enum-label-path": "$.workflow_schemes[*].name",
                },
                "return_draft_if_exists": {
                    "type": "boolean",
                    "description": "Return the draft scheme when one exists.",
                },
            },
            "required": ["scheme_id"],
        },
        "required_scopes": ["manage:jira-configuration"],
    },
    {
        "capability_id": "jira.set_workflow_scheme_default_workflow",
        "provider": "jira",
        "description": "Set the default workflow of a workflow scheme (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "scheme_id": {
                    "type": "integer",
                    "description": "Workflow scheme ID, from list_workflow_schemes.",
                    "x-enum-from": "jira.list_workflow_schemes",
                    "x-enum-value-path": "$.workflow_schemes[*].id",
                    "x-enum-label-path": "$.workflow_schemes[*].name",
                },
                "workflow": {
                    "type": "string",
                    "description": "Workflow name, from search_workflows.",
                },
                "update_draft_if_needed": {
                    "type": "boolean",
                    "description": "Update the draft scheme, creating it if the scheme is active.",
                },
            },
            "required": ["scheme_id", "workflow"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.reset_workflow_scheme_default_workflow",
        "provider": "jira",
        "description": "Reset the default workflow of a workflow scheme to jira (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "scheme_id": {
                    "type": "integer",
                    "description": "Workflow scheme ID, from list_workflow_schemes.",
                    "x-enum-from": "jira.list_workflow_schemes",
                    "x-enum-value-path": "$.workflow_schemes[*].id",
                    "x-enum-label-path": "$.workflow_schemes[*].name",
                },
                "update_draft_if_needed": {
                    "type": "boolean",
                    "description": "Update the draft scheme, creating it if the scheme is active.",
                },
            },
            "required": ["scheme_id"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.get_workflow_scheme_issue_type",
        "provider": "jira",
        "description": "Get the workflow an issue type uses in a workflow scheme (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "scheme_id": {
                    "type": "integer",
                    "description": "Workflow scheme ID, from list_workflow_schemes.",
                    "x-enum-from": "jira.list_workflow_schemes",
                    "x-enum-value-path": "$.workflow_schemes[*].id",
                    "x-enum-label-path": "$.workflow_schemes[*].name",
                },
                "issue_type_id": {
                    "type": "string",
                    "description": "Issue type ID, from list_all_issue_types.",
                },
                "return_draft_if_exists": {
                    "type": "boolean",
                    "description": "Return the draft scheme when one exists.",
                },
            },
            "required": ["scheme_id", "issue_type_id"],
        },
        "required_scopes": ["manage:jira-configuration"],
    },
    {
        "capability_id": "jira.set_workflow_scheme_issue_type",
        "provider": "jira",
        "description": "Set the workflow for an issue type in a workflow scheme (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "scheme_id": {
                    "type": "integer",
                    "description": "Workflow scheme ID, from list_workflow_schemes.",
                    "x-enum-from": "jira.list_workflow_schemes",
                    "x-enum-value-path": "$.workflow_schemes[*].id",
                    "x-enum-label-path": "$.workflow_schemes[*].name",
                },
                "issue_type_id": {
                    "type": "string",
                    "description": "Issue type ID, from list_all_issue_types.",
                },
                "workflow": {
                    "type": "string",
                    "description": "Workflow name, from search_workflows.",
                },
                "update_draft_if_needed": {
                    "type": "boolean",
                    "description": "Update the draft scheme, creating it if the scheme is active.",
                },
            },
            "required": ["scheme_id", "issue_type_id", "workflow"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.delete_workflow_scheme_issue_type",
        "provider": "jira",
        "description": "Remove an issue type's workflow from a workflow scheme (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "scheme_id": {
                    "type": "integer",
                    "description": "Workflow scheme ID, from list_workflow_schemes.",
                    "x-enum-from": "jira.list_workflow_schemes",
                    "x-enum-value-path": "$.workflow_schemes[*].id",
                    "x-enum-label-path": "$.workflow_schemes[*].name",
                },
                "issue_type_id": {
                    "type": "string",
                    "description": "Issue type ID, from list_all_issue_types.",
                },
                "update_draft_if_needed": {
                    "type": "boolean",
                    "description": "Update the draft scheme, creating it if the scheme is active.",
                },
            },
            "required": ["scheme_id", "issue_type_id"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.get_workflow_scheme_workflow",
        "provider": "jira",
        "description": "Get issue types mapped to workflows in a workflow scheme (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "scheme_id": {
                    "type": "integer",
                    "description": "Workflow scheme ID, from list_workflow_schemes.",
                    "x-enum-from": "jira.list_workflow_schemes",
                    "x-enum-value-path": "$.workflow_schemes[*].id",
                    "x-enum-label-path": "$.workflow_schemes[*].name",
                },
                "workflow_name": {
                    "type": "string",
                    "description": "Workflow name, from search_workflows.",
                },
                "return_draft_if_exists": {
                    "type": "boolean",
                    "description": "Return the draft scheme when one exists.",
                },
            },
            "required": ["scheme_id"],
        },
        "required_scopes": ["manage:jira-configuration"],
    },
    {
        "capability_id": "jira.set_workflow_scheme_workflow",
        "provider": "jira",
        "description": "Set the issue types for a workflow in a workflow scheme (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "scheme_id": {
                    "type": "integer",
                    "description": "Workflow scheme ID, from list_workflow_schemes.",
                    "x-enum-from": "jira.list_workflow_schemes",
                    "x-enum-value-path": "$.workflow_schemes[*].id",
                    "x-enum-label-path": "$.workflow_schemes[*].name",
                },
                "workflow_name": {
                    "type": "string",
                    "description": "Workflow name, from search_workflows.",
                },
                "issue_types": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Issue type IDs, from list_all_issue_types.",
                },
                "default_mapping": {
                    "type": "boolean",
                    "description": "Make this the default workflow of the scheme.",
                },
                "update_draft_if_needed": {
                    "type": "boolean",
                    "description": "Update the draft scheme, creating it if the scheme is active.",
                },
            },
            "required": ["scheme_id", "workflow_name"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.delete_workflow_scheme_workflow",
        "provider": "jira",
        "description": "Remove a workflow's issue types from a workflow scheme (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "scheme_id": {
                    "type": "integer",
                    "description": "Workflow scheme ID, from list_workflow_schemes.",
                    "x-enum-from": "jira.list_workflow_schemes",
                    "x-enum-value-path": "$.workflow_schemes[*].id",
                    "x-enum-label-path": "$.workflow_schemes[*].name",
                },
                "workflow_name": {
                    "type": "string",
                    "description": "Workflow name, from search_workflows.",
                },
                "update_draft_if_needed": {
                    "type": "boolean",
                    "description": "Update the draft scheme, creating it if the scheme is active.",
                },
            },
            "required": ["scheme_id", "workflow_name"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.list_workflow_scheme_project_associations",
        "provider": "jira",
        "description": "List the workflow scheme each project uses (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_ids": {
                    "type": "array",
                    "items": {"type": "integer"},
                    "description": "Project IDs, from list_projects.",
                }
            },
            "required": ["project_ids"],
        },
        "required_scopes": ["manage:jira-configuration"],
    },
    {
        "capability_id": "jira.assign_workflow_scheme_to_project",
        "provider": "jira",
        "description": "Assign a workflow scheme to a company-managed project (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Project ID, from list_projects.",
                },
                "scheme_id": {
                    "type": "string",
                    "description": "Workflow scheme ID, from list_workflow_schemes. Empty resets.",
                },
            },
            "required": ["project_id"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.create_workflow_scheme_draft",
        "provider": "jira",
        "description": "Create a draft of an active workflow scheme (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "scheme_id": {
                    "type": "integer",
                    "description": "Workflow scheme ID, from list_workflow_schemes.",
                    "x-enum-from": "jira.list_workflow_schemes",
                    "x-enum-value-path": "$.workflow_schemes[*].id",
                    "x-enum-label-path": "$.workflow_schemes[*].name",
                }
            },
            "required": ["scheme_id"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.get_workflow_scheme_draft",
        "provider": "jira",
        "description": "Get the draft of a workflow scheme (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "scheme_id": {
                    "type": "integer",
                    "description": "Workflow scheme ID, from list_workflow_schemes.",
                    "x-enum-from": "jira.list_workflow_schemes",
                    "x-enum-value-path": "$.workflow_schemes[*].id",
                    "x-enum-label-path": "$.workflow_schemes[*].name",
                }
            },
            "required": ["scheme_id"],
        },
        "required_scopes": ["manage:jira-configuration"],
    },
    {
        "capability_id": "jira.update_workflow_scheme_draft",
        "provider": "jira",
        "description": "Update the draft of a workflow scheme (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "scheme_id": {
                    "type": "integer",
                    "description": "Workflow scheme ID, from list_workflow_schemes.",
                    "x-enum-from": "jira.list_workflow_schemes",
                    "x-enum-value-path": "$.workflow_schemes[*].id",
                    "x-enum-label-path": "$.workflow_schemes[*].name",
                },
                "name": {
                    "type": "string",
                    "description": "Name of the workflow scheme.",
                },
                "description": {
                    "type": "string",
                    "description": "Description of the workflow scheme.",
                },
                "default_workflow": {
                    "type": "string",
                    "description": "Name of the default workflow, from search_workflows.",
                },
                "issue_type_mappings": {
                    "type": "object",
                    "description": "Map of issue type ID to workflow name.",
                },
            },
            "required": ["scheme_id"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.delete_workflow_scheme_draft",
        "provider": "jira",
        "description": "Delete the draft of a workflow scheme (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "scheme_id": {
                    "type": "integer",
                    "description": "Workflow scheme ID, from list_workflow_schemes.",
                    "x-enum-from": "jira.list_workflow_schemes",
                    "x-enum-value-path": "$.workflow_schemes[*].id",
                    "x-enum-label-path": "$.workflow_schemes[*].name",
                }
            },
            "required": ["scheme_id"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.publish_workflow_scheme_draft",
        "provider": "jira",
        "description": "Publish the draft of a workflow scheme, as an async task (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "scheme_id": {
                    "type": "integer",
                    "description": "Workflow scheme ID, from list_workflow_schemes.",
                    "x-enum-from": "jira.list_workflow_schemes",
                    "x-enum-value-path": "$.workflow_schemes[*].id",
                    "x-enum-label-path": "$.workflow_schemes[*].name",
                },
                "validate_only": {
                    "type": "boolean",
                    "description": "Only check the request, do not publish.",
                },
                "status_mappings": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "Objects with issueTypeId, statusId and newStatusId.",
                },
            },
            "required": ["scheme_id"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.get_workflow_scheme_draft_default_workflow",
        "provider": "jira",
        "description": "Get the default workflow of a workflow scheme draft (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "scheme_id": {
                    "type": "integer",
                    "description": "Workflow scheme ID, from list_workflow_schemes.",
                    "x-enum-from": "jira.list_workflow_schemes",
                    "x-enum-value-path": "$.workflow_schemes[*].id",
                    "x-enum-label-path": "$.workflow_schemes[*].name",
                }
            },
            "required": ["scheme_id"],
        },
        "required_scopes": ["manage:jira-configuration"],
    },
    {
        "capability_id": "jira.set_workflow_scheme_draft_default_workflow",
        "provider": "jira",
        "description": "Set the default workflow of a workflow scheme draft (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "scheme_id": {
                    "type": "integer",
                    "description": "Workflow scheme ID, from list_workflow_schemes.",
                    "x-enum-from": "jira.list_workflow_schemes",
                    "x-enum-value-path": "$.workflow_schemes[*].id",
                    "x-enum-label-path": "$.workflow_schemes[*].name",
                },
                "workflow": {
                    "type": "string",
                    "description": "Workflow name, from search_workflows.",
                },
            },
            "required": ["scheme_id", "workflow"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.reset_workflow_scheme_draft_default_workflow",
        "provider": "jira",
        "description": "Reset the default workflow of a workflow scheme draft to jira (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "scheme_id": {
                    "type": "integer",
                    "description": "Workflow scheme ID, from list_workflow_schemes.",
                    "x-enum-from": "jira.list_workflow_schemes",
                    "x-enum-value-path": "$.workflow_schemes[*].id",
                    "x-enum-label-path": "$.workflow_schemes[*].name",
                }
            },
            "required": ["scheme_id"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.get_workflow_scheme_draft_issue_type",
        "provider": "jira",
        "description": "Get the workflow an issue type uses in a workflow scheme draft (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "scheme_id": {
                    "type": "integer",
                    "description": "Workflow scheme ID, from list_workflow_schemes.",
                    "x-enum-from": "jira.list_workflow_schemes",
                    "x-enum-value-path": "$.workflow_schemes[*].id",
                    "x-enum-label-path": "$.workflow_schemes[*].name",
                },
                "issue_type_id": {
                    "type": "string",
                    "description": "Issue type ID, from list_all_issue_types.",
                },
            },
            "required": ["scheme_id", "issue_type_id"],
        },
        "required_scopes": ["manage:jira-configuration"],
    },
    {
        "capability_id": "jira.set_workflow_scheme_draft_issue_type",
        "provider": "jira",
        "description": "Set the workflow for an issue type in a workflow scheme draft (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "scheme_id": {
                    "type": "integer",
                    "description": "Workflow scheme ID, from list_workflow_schemes.",
                    "x-enum-from": "jira.list_workflow_schemes",
                    "x-enum-value-path": "$.workflow_schemes[*].id",
                    "x-enum-label-path": "$.workflow_schemes[*].name",
                },
                "issue_type_id": {
                    "type": "string",
                    "description": "Issue type ID, from list_all_issue_types.",
                },
                "workflow": {
                    "type": "string",
                    "description": "Workflow name, from search_workflows.",
                },
            },
            "required": ["scheme_id", "issue_type_id", "workflow"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.delete_workflow_scheme_draft_issue_type",
        "provider": "jira",
        "description": "Remove an issue type's workflow from a workflow scheme draft (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "scheme_id": {
                    "type": "integer",
                    "description": "Workflow scheme ID, from list_workflow_schemes.",
                    "x-enum-from": "jira.list_workflow_schemes",
                    "x-enum-value-path": "$.workflow_schemes[*].id",
                    "x-enum-label-path": "$.workflow_schemes[*].name",
                },
                "issue_type_id": {
                    "type": "string",
                    "description": "Issue type ID, from list_all_issue_types.",
                },
            },
            "required": ["scheme_id", "issue_type_id"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.get_workflow_scheme_draft_workflow",
        "provider": "jira",
        "description": "Get issue types mapped to workflows in a workflow scheme draft (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "scheme_id": {
                    "type": "integer",
                    "description": "Workflow scheme ID, from list_workflow_schemes.",
                    "x-enum-from": "jira.list_workflow_schemes",
                    "x-enum-value-path": "$.workflow_schemes[*].id",
                    "x-enum-label-path": "$.workflow_schemes[*].name",
                },
                "workflow_name": {
                    "type": "string",
                    "description": "Workflow name, from search_workflows.",
                },
            },
            "required": ["scheme_id"],
        },
        "required_scopes": ["manage:jira-configuration"],
    },
    {
        "capability_id": "jira.set_workflow_scheme_draft_workflow",
        "provider": "jira",
        "description": "Set the issue types for a workflow in a workflow scheme draft (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "scheme_id": {
                    "type": "integer",
                    "description": "Workflow scheme ID, from list_workflow_schemes.",
                    "x-enum-from": "jira.list_workflow_schemes",
                    "x-enum-value-path": "$.workflow_schemes[*].id",
                    "x-enum-label-path": "$.workflow_schemes[*].name",
                },
                "workflow_name": {
                    "type": "string",
                    "description": "Workflow name, from search_workflows.",
                },
                "issue_types": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Issue type IDs, from list_all_issue_types.",
                },
                "default_mapping": {
                    "type": "boolean",
                    "description": "Make this the default workflow of the draft.",
                },
            },
            "required": ["scheme_id", "workflow_name"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.delete_workflow_scheme_draft_workflow",
        "provider": "jira",
        "description": "Remove a workflow's issue types from a workflow scheme draft (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "scheme_id": {
                    "type": "integer",
                    "description": "Workflow scheme ID, from list_workflow_schemes.",
                    "x-enum-from": "jira.list_workflow_schemes",
                    "x-enum-value-path": "$.workflow_schemes[*].id",
                    "x-enum-label-path": "$.workflow_schemes[*].name",
                },
                "workflow_name": {
                    "type": "string",
                    "description": "Workflow name, from search_workflows.",
                },
            },
            "required": ["scheme_id", "workflow_name"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.get_statuses_by_ids",
        "provider": "jira",
        "description": "Get statuses by ID (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Status IDs, from search_statuses.",
                }
            },
            "required": ["ids"],
        },
        "required_scopes": ["manage:jira-configuration"],
    },
    {
        "capability_id": "jira.get_statuses_by_names",
        "provider": "jira",
        "description": "Get statuses by name (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "names": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Status names to look up.",
                },
                "project_id": {
                    "type": "string",
                    "description": "Project ID for project-scoped statuses, from list_projects.",
                },
            },
            "required": ["names"],
        },
        "required_scopes": ["manage:jira-configuration"],
    },
    {
        "capability_id": "jira.create_statuses",
        "provider": "jira",
        "description": "Create statuses in bulk (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "scope": {
                    "type": "object",
                    "description": "Scope object with type GLOBAL or PROJECT and project id.",
                },
                "statuses": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "Status objects with name, statusCategory and description.",
                },
            },
            "required": ["scope", "statuses"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.update_statuses",
        "provider": "jira",
        "description": "Update statuses in bulk (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "statuses": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "Status objects with id, name, statusCategory and description.",
                }
            },
            "required": ["statuses"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.delete_statuses",
        "provider": "jira",
        "description": "Delete statuses by ID (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Status IDs, from search_statuses.",
                }
            },
            "required": ["ids"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.list_status_project_usages",
        "provider": "jira",
        "description": "List projects using a status (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "status_id": {
                    "type": "string",
                    "description": "Status ID, from search_statuses.",
                },
                "next_page_token": {
                    "type": "string",
                    "description": "Cursor from next_page_token in the previous response.",
                },
                "max_results": _MAX_RESULTS_PROP,
            },
            "required": ["status_id"],
        },
        "required_scopes": ["manage:jira-configuration"],
    },
    {
        "capability_id": "jira.list_status_issue_type_usages",
        "provider": "jira",
        "description": "List issue types in a project that use a status (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "status_id": {
                    "type": "string",
                    "description": "Status ID, from search_statuses.",
                },
                "project_id": {
                    "type": "string",
                    "description": "Project ID, from list_status_project_usages.",
                },
                "next_page_token": {
                    "type": "string",
                    "description": "Cursor from next_page_token in the previous response.",
                },
                "max_results": _MAX_RESULTS_PROP,
            },
            "required": ["status_id", "project_id"],
        },
        "required_scopes": ["manage:jira-configuration"],
    },
    {
        "capability_id": "jira.list_status_workflow_usages",
        "provider": "jira",
        "description": "List workflows using a status (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "status_id": {
                    "type": "string",
                    "description": "Status ID, from search_statuses.",
                },
                "next_page_token": {
                    "type": "string",
                    "description": "Cursor from next_page_token in the previous response.",
                },
                "max_results": _MAX_RESULTS_PROP,
            },
            "required": ["status_id"],
        },
        "required_scopes": ["manage:jira-configuration"],
    },
    {
        "capability_id": "jira.create_priority",
        "provider": "jira",
        "description": "Create an issue priority (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "Name of the priority."},
                "status_color": {
                    "type": "string",
                    "description": "Hex color of the priority, e.g. #FF0000.",
                },
                "description": {
                    "type": "string",
                    "description": "Description of the priority.",
                },
                "icon_url": {
                    "type": "string",
                    "description": "URL of a built-in priority icon.",
                },
                "avatar_id": {
                    "type": "integer",
                    "description": "Avatar ID for the priority icon, from list_system_avatars.",
                },
            },
            "required": ["name", "status_color"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.update_priority",
        "provider": "jira",
        "description": "Update an issue priority (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "priority_id": {
                    "type": "string",
                    "description": "Priority ID, from search_priorities.",
                },
                "name": {"type": "string", "description": "New name of the priority."},
                "status_color": {
                    "type": "string",
                    "description": "Hex color of the priority, e.g. #FF0000.",
                },
                "description": {
                    "type": "string",
                    "description": "New description of the priority.",
                },
                "icon_url": {
                    "type": "string",
                    "description": "URL of a built-in priority icon.",
                },
                "avatar_id": {
                    "type": "integer",
                    "description": "Avatar ID for the priority icon, from list_system_avatars.",
                },
            },
            "required": ["priority_id"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.delete_priority",
        "provider": "jira",
        "description": "Delete an issue priority, as an async task (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "priority_id": {
                    "type": "string",
                    "description": "Priority ID, from search_priorities.",
                }
            },
            "required": ["priority_id"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.set_default_priority",
        "provider": "jira",
        "description": "Set the default issue priority (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "priority_id": {
                    "type": "string",
                    "description": "Priority ID, from search_priorities. Use -1 to clear.",
                }
            },
            "required": ["priority_id"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.move_priorities",
        "provider": "jira",
        "description": "Change the order of issue priorities (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Priority IDs to move, from search_priorities.",
                },
                "after": {
                    "type": "string",
                    "description": "Priority ID to place the moved priorities after.",
                },
                "position": {
                    "type": "string",
                    "enum": ["First", "Last"],
                    "description": "Move to the first or last position.",
                },
            },
            "required": ["ids"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.create_resolution",
        "provider": "jira",
        "description": "Create an issue resolution (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "Name of the resolution."},
                "description": {
                    "type": "string",
                    "description": "Description of the resolution.",
                },
            },
            "required": ["name"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.update_resolution",
        "provider": "jira",
        "description": "Update an issue resolution (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "resolution_id": {
                    "type": "string",
                    "description": "Resolution ID, from search_resolutions.",
                },
                "name": {"type": "string", "description": "Name of the resolution."},
                "description": {
                    "type": "string",
                    "description": "Description of the resolution.",
                },
            },
            "required": ["resolution_id", "name"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.delete_resolution",
        "provider": "jira",
        "description": "Delete a resolution and move its issues to another, as an async task (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "resolution_id": {
                    "type": "string",
                    "description": "Resolution ID, from search_resolutions.",
                },
                "replace_with": {
                    "type": "string",
                    "description": "Resolution ID to give affected issues, from search_resolutions.",
                },
            },
            "required": ["resolution_id", "replace_with"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.set_default_resolution",
        "provider": "jira",
        "description": "Set the default issue resolution (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "resolution_id": {
                    "type": "string",
                    "description": "Resolution ID, from search_resolutions. Use -1 to clear.",
                }
            },
            "required": ["resolution_id"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.move_resolutions",
        "provider": "jira",
        "description": "Change the order of issue resolutions (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Resolution IDs to move, from search_resolutions.",
                },
                "after": {
                    "type": "string",
                    "description": "Resolution ID to place the moved resolutions after.",
                },
                "position": {
                    "type": "string",
                    "enum": ["First", "Last"],
                    "description": "Move to the first or last position.",
                },
            },
            "required": ["ids"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.create_issue_type",
        "provider": "jira",
        "description": "Create an issue type (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "Name of the issue type."},
                "description": {
                    "type": "string",
                    "description": "Description of the issue type.",
                },
                "hierarchy_level": {
                    "type": "integer",
                    "description": "Hierarchy level: -1 for subtask, 0 for standard.",
                },
            },
            "required": ["name"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.update_issue_type",
        "provider": "jira",
        "description": "Update an issue type's name, description or avatar (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "issue_type_id": {
                    "type": "string",
                    "description": "Issue type ID, from list_all_issue_types.",
                },
                "name": {
                    "type": "string",
                    "description": "New name of the issue type.",
                },
                "description": {
                    "type": "string",
                    "description": "New description of the issue type.",
                },
                "avatar_id": {
                    "type": "integer",
                    "description": "Avatar ID, from list_system_avatars or list_avatars.",
                },
            },
            "required": ["issue_type_id"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.delete_issue_type",
        "provider": "jira",
        "description": "Delete an issue type (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "issue_type_id": {
                    "type": "string",
                    "description": "Issue type ID, from list_all_issue_types.",
                },
                "alternative_issue_type_id": {
                    "type": "string",
                    "description": "Issue type for existing issues, from list_alternative_issue_types.",
                },
            },
            "required": ["issue_type_id"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.list_issue_types_for_project",
        "provider": "jira",
        "description": "List issue types of a project by hierarchy level",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "integer",
                    "description": "Project ID, from list_projects.",
                },
                "level": {
                    "type": "integer",
                    "description": "Hierarchy level: -1 subtask, 0 standard, 1 epic.",
                },
            },
            "required": ["project_id"],
        },
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.list_issue_type_property_keys",
        "provider": "jira",
        "description": "List the entity property keys stored on an issue type",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "issue_type_id": {
                    "type": "string",
                    "description": "Issue type ID, from list_all_issue_types.",
                }
            },
            "required": ["issue_type_id"],
        },
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.get_issue_type_property",
        "provider": "jira",
        "description": "Read the JSON value of one entity property on an issue type",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "issue_type_id": {
                    "type": "string",
                    "description": "Issue type ID, from list_all_issue_types.",
                },
                "property_key": {
                    "type": "string",
                    "description": "Entity property key, from the matching list property keys capability.",
                },
            },
            "required": ["issue_type_id", "property_key"],
        },
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.set_issue_type_property",
        "provider": "jira",
        "description": "Set a property on an issue type (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "issue_type_id": {
                    "type": "string",
                    "description": "Issue type ID, from list_all_issue_types.",
                },
                "property_key": {
                    "type": "string",
                    "description": "Entity property key, from the matching list property keys capability.",
                },
                "value": {"description": "JSON value to store under the property key."},
            },
            "required": ["issue_type_id", "property_key", "value"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.delete_issue_type_property",
        "provider": "jira",
        "description": "Delete a property from an issue type (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "issue_type_id": {
                    "type": "string",
                    "description": "Issue type ID, from list_all_issue_types.",
                },
                "property_key": {
                    "type": "string",
                    "description": "Entity property key, from the matching list property keys capability.",
                },
            },
            "required": ["issue_type_id", "property_key"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.list_application_properties",
        "provider": "jira",
        "description": "List Jira application properties, or one by key (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "key": {"type": "string", "description": "Property key to return."},
                "permission_level": {
                    "type": "string",
                    "description": "Permission level of the properties to return.",
                },
                "key_filter": {
                    "type": "string",
                    "description": "Regular expression the property keys must match.",
                },
            },
        },
        "required_scopes": ["manage:jira-configuration"],
    },
    {
        "capability_id": "jira.list_advanced_settings",
        "provider": "jira",
        "description": "List the advanced settings shown in Jira admin (admin)",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["manage:jira-configuration"],
    },
    {
        "capability_id": "jira.set_application_property",
        "provider": "jira",
        "description": "Set an application property or advanced setting (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "property_id": {
                    "type": "string",
                    "description": "Property key, from list_advanced_settings.",
                },
                "value": {
                    "type": "string",
                    "description": "New value of the property.",
                },
            },
            "required": ["property_id", "value"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.get_announcement_banner",
        "provider": "jira",
        "description": "Get the announcement banner configuration (admin)",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["manage:jira-configuration"],
    },
    {
        "capability_id": "jira.set_announcement_banner",
        "provider": "jira",
        "description": "Update the announcement banner (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "message": {
                    "type": "string",
                    "description": "Banner text; HTML is allowed.",
                },
                "is_enabled": {"type": "boolean", "description": "Show the banner."},
                "is_dismissible": {
                    "type": "boolean",
                    "description": "Let users dismiss the banner.",
                },
                "visibility": {
                    "type": "string",
                    "enum": ["public", "private"],
                    "description": "Who sees the banner.",
                },
            },
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.list_time_tracking_providers",
        "provider": "jira",
        "description": "List available time tracking providers (admin)",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["manage:jira-configuration"],
    },
    {
        "capability_id": "jira.select_time_tracking_provider",
        "provider": "jira",
        "description": "Select the time tracking provider (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "key": {
                    "type": "string",
                    "description": "Provider key, from list_time_tracking_providers.",
                },
                "name": {
                    "type": "string",
                    "description": "Provider name, from list_time_tracking_providers.",
                },
                "url": {
                    "type": "string",
                    "description": "Provider configuration URL, from list_time_tracking_providers.",
                },
            },
            "required": ["key"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.set_time_tracking_settings",
        "provider": "jira",
        "description": "Set time tracking settings such as hours per day (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "working_hours_per_day": {
                    "type": "number",
                    "description": "Working hours in a day.",
                },
                "working_days_per_week": {
                    "type": "number",
                    "description": "Working days in a week.",
                },
                "time_format": {
                    "type": "string",
                    "enum": ["pretty", "days", "hours"],
                    "description": "How time is shown.",
                },
                "default_unit": {
                    "type": "string",
                    "enum": ["minute", "hour", "day", "week"],
                    "description": "Default unit for time entry.",
                },
            },
            "required": [
                "working_hours_per_day",
                "working_days_per_week",
                "time_format",
                "default_unit",
            ],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.get_license",
        "provider": "jira",
        "description": "Get licensed applications of the site (admin)",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["manage:jira-configuration"],
    },
    {
        "capability_id": "jira.get_approximate_license_count",
        "provider": "jira",
        "description": "Get the approximate number of licensed users (admin)",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["manage:jira-configuration"],
    },
    {
        "capability_id": "jira.get_approximate_application_license_count",
        "provider": "jira",
        "description": "Get the approximate number of licensed users of one product (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "application_key": {
                    "type": "string",
                    "enum": [
                        "jira-core",
                        "jira-product-discovery",
                        "jira-software",
                        "jira-servicedesk",
                    ],
                    "description": "Product key.",
                }
            },
            "required": ["application_key"],
        },
        "required_scopes": ["manage:jira-configuration"],
    },
    {
        "capability_id": "jira.list_all_permissions",
        "provider": "jira",
        "description": "List all global and project permissions on the site (admin)",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["manage:jira-configuration"],
    },
    {
        "capability_id": "jira.list_events",
        "provider": "jira",
        "description": "List issue events used by notification schemes (admin)",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["manage:jira-configuration"],
    },
    {
        "capability_id": "jira.list_classification_levels",
        "provider": "jira",
        "description": "List data classification levels",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "status": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Statuses to include: PUBLISHED, ARCHIVED or DRAFT.",
                },
                "order_by": {
                    "type": "string",
                    "enum": ["rank", "-rank", "+rank"],
                    "description": "Sort order of the results.",
                },
            },
        },
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.list_system_avatars",
        "provider": "jira",
        "description": "List system avatars for a type (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "type": {
                    "type": "string",
                    "enum": ["issuetype", "project", "user", "priority"],
                    "description": "Avatar type.",
                }
            },
            "required": ["type"],
        },
        "required_scopes": ["manage:jira-configuration"],
    },
    {
        "capability_id": "jira.list_avatars",
        "provider": "jira",
        "description": "List system and custom avatars for a project, issue type or priority",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "type": {
                    "type": "string",
                    "enum": ["project", "issuetype", "priority"],
                    "description": "Avatar owner type.",
                },
                "entity_id": {
                    "type": "string",
                    "description": "ID of the project, issue type or priority that owns the avatars.",
                },
            },
            "required": ["type", "entity_id"],
        },
        "required_scopes": ["manage:jira-configuration"],
    },
    {
        "capability_id": "jira.delete_avatar",
        "provider": "jira",
        "description": "Delete a custom avatar (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "type": {
                    "type": "string",
                    "enum": ["project", "issuetype", "priority"],
                    "description": "Avatar owner type.",
                },
                "entity_id": {
                    "type": "string",
                    "description": "ID of the project, issue type or priority that owns the avatar.",
                },
                "avatar_id": {
                    "type": "integer",
                    "description": "Custom avatar ID, from list_avatars.",
                },
            },
            "required": ["type", "entity_id", "avatar_id"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.list_all_project_roles",
        "provider": "jira",
        "description": "List all project roles on the site (admin)",
        "parameter_schema": {"type": "object", "properties": {}},
        "required_scopes": ["manage:jira-configuration"],
    },
    {
        "capability_id": "jira.get_role",
        "provider": "jira",
        "description": "Get a project role with its default actors (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "role_id": {
                    "type": "integer",
                    "description": "Project role ID, from list_all_project_roles.",
                }
            },
            "required": ["role_id"],
        },
        "required_scopes": ["manage:jira-configuration"],
    },
    {
        "capability_id": "jira.create_project_role",
        "provider": "jira",
        "description": "Create a project role (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "Name of the project role."},
                "description": {
                    "type": "string",
                    "description": "Description of the project role.",
                },
            },
            "required": ["name"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.update_project_role",
        "provider": "jira",
        "description": "Update a project role's name or description (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "role_id": {
                    "type": "integer",
                    "description": "Project role ID, from list_all_project_roles.",
                },
                "name": {
                    "type": "string",
                    "description": "New name of the project role.",
                },
                "description": {
                    "type": "string",
                    "description": "New description of the project role.",
                },
            },
            "required": ["role_id"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.replace_project_role",
        "provider": "jira",
        "description": "Replace a project role's name and description (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "role_id": {
                    "type": "integer",
                    "description": "Project role ID, from list_all_project_roles.",
                },
                "name": {"type": "string", "description": "Name of the project role."},
                "description": {
                    "type": "string",
                    "description": "Description of the project role.",
                },
            },
            "required": ["role_id", "name", "description"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.delete_project_role",
        "provider": "jira",
        "description": "Delete a project role, optionally swapping it in schemes (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "role_id": {
                    "type": "integer",
                    "description": "Project role ID, from list_all_project_roles.",
                },
                "swap_role_id": {
                    "type": "integer",
                    "description": "Role ID to use instead in schemes, from list_all_project_roles.",
                },
            },
            "required": ["role_id"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.list_role_default_actors",
        "provider": "jira",
        "description": "List default actors of a project role (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "role_id": {
                    "type": "integer",
                    "description": "Project role ID, from list_all_project_roles.",
                }
            },
            "required": ["role_id"],
        },
        "required_scopes": ["manage:jira-configuration"],
    },
    {
        "capability_id": "jira.add_role_default_actors",
        "provider": "jira",
        "description": "Add default actors to a project role (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "role_id": {
                    "type": "integer",
                    "description": "Project role ID, from list_all_project_roles.",
                },
                "account_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "User account IDs, from search_users.",
                },
                "group_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Group IDs, from find_groups.",
                },
            },
            "required": ["role_id"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.remove_role_default_actor",
        "provider": "jira",
        "description": "Remove a default user or group actor from a project role (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "role_id": {
                    "type": "integer",
                    "description": "Project role ID, from list_all_project_roles.",
                },
                "account_id": {
                    "type": "string",
                    "description": "User account ID, from list_role_default_actors.",
                },
                "group_id": {
                    "type": "string",
                    "description": "Group ID, from list_role_default_actors.",
                },
            },
            "required": ["role_id"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.set_project_role_actors",
        "provider": "jira",
        "description": "Replace the actors of a role in a project (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id_or_key": {
                    "type": "string",
                    "description": "Project ID or key, from list_projects.",
                },
                "role_id": {
                    "type": "integer",
                    "description": "Project role ID, from list_project_roles.",
                },
                "categorised_actors": {
                    "type": "object",
                    "description": "Map of actor type to IDs, e.g. atlassian-user-role-actor to account IDs.",
                },
            },
            "required": ["project_id_or_key", "role_id", "categorised_actors"],
        },
        "required_scopes": ["manage:jira-project"],
        "destructive": True,
    },
    {
        "capability_id": "jira.list_all_users_default",
        "provider": "jira",
        "description": "List all users, including app and inactive users",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "expand": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Jira expand options to include extra detail in the response.",
                },
                "start_at": _START_AT_PROP,
                "max_results": _max_results_prop(50, 1000),
            },
        },
        "required_scopes": ["read:jira-user"],
    },
    {
        "capability_id": "jira.find_user_keys_by_query",
        "provider": "jira",
        "description": "Find account IDs of users matching a structured query",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "Structured query, e.g. is assignee of PROJ.",
                },
                "start_at": _START_AT_PROP,
                "max_results": _MAX_RESULTS_PROP,
            },
            "required": ["query"],
        },
        "required_scopes": ["read:jira-user"],
    },
    {
        "capability_id": "jira.get_account_ids_for_users",
        "provider": "jira",
        "description": "Look up account IDs for legacy usernames or user keys",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "usernames": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Legacy usernames.",
                },
                "keys": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Legacy user keys.",
                },
            },
        },
        "required_scopes": ["read:jira-user"],
    },
    {
        "capability_id": "jira.create_user",
        "provider": "jira",
        "description": "Invite a user to the site and grant product access (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "email_address": {
                    "type": "string",
                    "description": "Email address of the user to invite.",
                },
                "products": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Products to grant, e.g. jira-software. Empty grants none.",
                },
                "display_name": {
                    "type": "string",
                    "description": "Display name, ignored by Atlassian accounts.",
                },
            },
            "required": ["email_address", "products"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.delete_user",
        "provider": "jira",
        "description": "Remove a user from the site (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_id": {
                    "type": "string",
                    "description": "Account ID of the user, from search_users.",
                }
            },
            "required": ["account_id"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.set_user_default_columns",
        "provider": "jira",
        "description": "Set a user's default issue navigator columns (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_id": {
                    "type": "string",
                    "description": "Account ID, from search_users. Defaults to the caller.",
                },
                "columns": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Field IDs for the columns, from list_fields.",
                },
            },
            "required": ["columns"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.reset_user_default_columns",
        "provider": "jira",
        "description": "Reset a user's issue navigator columns to the site default (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_id": {
                    "type": "string",
                    "description": "Account ID, from search_users. Defaults to the caller.",
                }
            },
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.set_project_avatar",
        "provider": "jira",
        "description": "Set the avatar shown for a project (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id_or_key": _project_id_or_key_prop(),
                "avatar_id": {
                    "type": "string",
                    "description": "Avatar ID, from list_project_avatars or list_avatars.",
                },
            },
            "required": ["project_id_or_key", "avatar_id"],
        },
        "required_scopes": ["manage:jira-project"],
        "destructive": True,
    },
    {
        "capability_id": "jira.delete_project_avatar",
        "provider": "jira",
        "description": "Delete a custom project avatar (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id_or_key": _project_id_or_key_prop(),
                "avatar_id": {
                    "type": "integer",
                    "description": "Custom avatar ID, from list_project_avatars.",
                },
            },
            "required": ["project_id_or_key", "avatar_id"],
        },
        "required_scopes": ["manage:jira-project"],
        "destructive": True,
    },
    {
        "capability_id": "jira.get_project_classification_config",
        "provider": "jira",
        "description": "Get the data classification levels allowed in a project",
        "parameter_schema": {
            "type": "object",
            "properties": {"project_id_or_key": _project_id_or_key_prop()},
            "required": ["project_id_or_key"],
        },
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.get_project_default_classification",
        "provider": "jira",
        "description": "Get the default data classification level of a project",
        "parameter_schema": {
            "type": "object",
            "properties": {"project_id_or_key": _project_id_or_key_prop()},
            "required": ["project_id_or_key"],
        },
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.set_project_default_classification",
        "provider": "jira",
        "description": "Set the default data classification level of a project (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id_or_key": _project_id_or_key_prop(),
                "classification_id": {
                    "type": "string",
                    "description": "Classification level ID, from list_classification_levels.",
                },
            },
            "required": ["project_id_or_key", "classification_id"],
        },
        "required_scopes": ["manage:jira-project"],
        "destructive": True,
    },
    {
        "capability_id": "jira.remove_project_default_classification",
        "provider": "jira",
        "description": "Remove the default data classification level from a project (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {"project_id_or_key": _project_id_or_key_prop()},
            "required": ["project_id_or_key"],
        },
        "required_scopes": ["manage:jira-project"],
        "destructive": True,
    },
    {
        "capability_id": "jira.get_project_email",
        "provider": "jira",
        "description": "Get the sender email address of a project (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "integer",
                    "description": "Project ID, from list_projects.",
                }
            },
            "required": ["project_id"],
        },
        "required_scopes": ["manage:jira-project"],
    },
    {
        "capability_id": "jira.set_project_email",
        "provider": "jira",
        "description": "Set the sender email address of a project (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "integer",
                    "description": "Project ID, from list_projects.",
                },
                "email_address": {
                    "type": "string",
                    "description": "Sender email address. Empty resets to the default.",
                },
            },
            "required": ["project_id", "email_address"],
        },
        "required_scopes": ["manage:jira-project"],
        "destructive": True,
    },
    {
        "capability_id": "jira.get_accessible_project_type",
        "provider": "jira",
        "description": "Get a project type the user can access",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_type_key": {
                    "type": "string",
                    "enum": [
                        "software",
                        "service_desk",
                        "business",
                        "product_discovery",
                    ],
                    "description": "Project type key.",
                }
            },
            "required": ["project_type_key"],
        },
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.delete_project_async",
        "provider": "jira",
        "description": "Delete a project as an async task that skips the trash (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {"project_id_or_key": _project_id_or_key_prop()},
            "required": ["project_id_or_key"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.find_components_for_projects",
        "provider": "jira",
        "description": "Search components across projects",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_ids_or_keys": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Project IDs or keys, from list_projects.",
                },
                "order_by": {
                    "type": "string",
                    "enum": ["name", "-name", "description", "-description"],
                    "description": "Sort order of the results.",
                },
                "query": {
                    "type": "string",
                    "description": "Text to match against component names and descriptions.",
                },
                "start_at": _START_AT_PROP,
                "max_results": _MAX_RESULTS_PROP,
            },
        },
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.create_project_from_template",
        "provider": "jira",
        "description": "Create a project from a custom template, as an async task (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "details": {
                    "type": "object",
                    "description": "Project details: key, name, accessLevel, additionalProperties.",
                },
                "template": {
                    "type": "object",
                    "description": "Template object with the custom template key, as in the Jira API.",
                },
            },
            "required": ["details", "template"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.get_live_project_template",
        "provider": "jira",
        "description": "Get a custom project template by project or template key (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "Project ID the template came from, from list_projects.",
                },
                "template_key": {
                    "type": "string",
                    "description": "Custom template key.",
                },
            },
        },
        "required_scopes": ["manage:jira-configuration"],
    },
    {
        "capability_id": "jira.save_project_template",
        "provider": "jira",
        "description": "Save a project as a custom project template (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "template_name": {
                    "type": "string",
                    "description": "Name of the new template.",
                },
                "template_description": {
                    "type": "string",
                    "description": "Description of the new template.",
                },
                "template_from_project": {
                    "type": "object",
                    "description": "Source project object with projectId and options.",
                },
            },
            "required": ["template_name"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.edit_project_template",
        "provider": "jira",
        "description": "Edit a custom project template (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "template_key": {
                    "type": "string",
                    "description": "Custom template key, from get_live_project_template.",
                },
                "template_name": {
                    "type": "string",
                    "description": "New name of the template.",
                },
                "template_description": {
                    "type": "string",
                    "description": "New description of the template.",
                },
                "template_generation_options": {
                    "type": "object",
                    "description": "Generation options, as in the Jira API.",
                },
            },
            "required": ["template_key"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.delete_project_template",
        "provider": "jira",
        "description": "Delete a custom project template (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "template_key": {
                    "type": "string",
                    "description": "Custom template key, from get_live_project_template.",
                }
            },
            "required": ["template_key"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.list_policies",
        "provider": "jira",
        "description": "List project policies defined on the site (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "cursor": {
                    "type": "string",
                    "description": "Cursor from next_cursor in the previous response.",
                },
                "max_results": _MAX_RESULTS_PROP,
            },
        },
        "required_scopes": ["manage:jira-configuration"],
    },
    {
        "capability_id": "jira.get_project_policy_state",
        "provider": "jira",
        "description": "Get the policies applied to a project (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {"project_id_or_key": _project_id_or_key_prop()},
            "required": ["project_id_or_key"],
        },
        "required_scopes": ["manage:jira-project"],
    },
    {
        "capability_id": "jira.list_project_policy_rules",
        "provider": "jira",
        "description": "List the policy rules in effect for a project (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id_or_key": _project_id_or_key_prop(),
                "rule_type_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Rule type IDs to narrow the results.",
                },
            },
            "required": ["project_id_or_key"],
        },
        "required_scopes": ["manage:jira-project"],
    },
    {
        "capability_id": "jira.set_project_policies",
        "provider": "jira",
        "description": "Set the policies applied to a project (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id_or_key": _project_id_or_key_prop(),
                "policy_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Policy IDs, from list_policies.",
                },
            },
            "required": ["project_id_or_key", "policy_ids"],
        },
        "required_scopes": ["manage:jira-project"],
        "destructive": True,
    },
    {
        "capability_id": "jira.validate_project_policies",
        "provider": "jira",
        "description": "Check whether policies can be applied to a project (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "project_id_or_key": _project_id_or_key_prop(),
                "policy_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Policy IDs, from list_policies.",
                },
            },
            "required": ["project_id_or_key", "policy_ids"],
        },
        "required_scopes": ["manage:jira-project"],
    },
    {
        "capability_id": "jira.apply_policy_to_projects",
        "provider": "jira",
        "description": "Apply a policy to projects (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "policy_id": {
                    "type": "string",
                    "description": "Policy ID, from list_policies.",
                },
                "project_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Project IDs, from list_projects.",
                },
            },
            "required": ["policy_id", "project_ids"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.remove_policy_from_projects",
        "provider": "jira",
        "description": "Remove a policy from projects (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "policy_id": {
                    "type": "string",
                    "description": "Policy ID, from list_policies.",
                },
                "project_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Project IDs, from list_projects.",
                },
            },
            "required": ["policy_id", "project_ids"],
        },
        "required_scopes": ["manage:jira-configuration"],
        "destructive": True,
    },
    {
        "capability_id": "jira.list_plans",
        "provider": "jira",
        "description": "List plans (Advanced Roadmaps)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "include_trashed": {
                    "type": "boolean",
                    "description": "Include trashed plans.",
                },
                "include_archived": {
                    "type": "boolean",
                    "description": "Include archived plans.",
                },
                "cursor": {
                    "type": "string",
                    "description": "Cursor from next_cursor in the previous response.",
                },
                "max_results": _MAX_RESULTS_PROP,
            },
        },
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.get_plan",
        "provider": "jira",
        "description": "Get a plan's issue sources, scheduling, permissions and exclusion rules",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "plan_id": {
                    "type": "integer",
                    "description": "Plan ID, from list_plans.",
                    "x-enum-from": "jira.list_plans",
                    "x-enum-value-path": "$.plans[*].id",
                    "x-enum-label-path": "$.plans[*].name",
                },
                "use_group_id": {
                    "type": "boolean",
                    "description": "Return group IDs instead of group names.",
                },
            },
            "required": ["plan_id"],
        },
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.create_plan",
        "provider": "jira",
        "description": "Create a plan from issue sources with scheduling settings; returns the plan ID",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "use_group_id": {
                    "type": "boolean",
                    "description": "Group permissions use group IDs instead of names.",
                },
                "name": {"type": "string", "description": "Name of the plan."},
                "issue_sources": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "Objects with type (Board, Project, Filter) and value.",
                },
                "scheduling": {
                    "type": "object",
                    "description": "Scheduling settings such as estimation and inferredDates.",
                },
                "lead_account_id": {
                    "type": "string",
                    "description": "Account ID of the plan lead, from search_users.",
                },
                "permissions": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "Objects with type (View, Edit) and holder.",
                },
                "exclusion_rules": {
                    "type": "object",
                    "description": "Rules for issues to leave out, as in the Jira API.",
                },
                "cross_project_releases": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "Cross-project release objects.",
                },
                "custom_fields": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "Custom field objects with customFieldId.",
                },
            },
            "required": ["name", "issue_sources", "scheduling"],
        },
        "required_scopes": ["write:jira-work"],
        "destructive": True,
    },
    {
        "capability_id": "jira.update_plan",
        "provider": "jira",
        "description": "Update a plan with JSON Patch operations",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "plan_id": {
                    "type": "integer",
                    "description": "Plan ID, from list_plans.",
                    "x-enum-from": "jira.list_plans",
                    "x-enum-value-path": "$.plans[*].id",
                    "x-enum-label-path": "$.plans[*].name",
                },
                "use_group_id": {
                    "type": "boolean",
                    "description": "Group permissions use group IDs instead of names.",
                },
                "operations": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "JSON Patch operations, e.g. op replace, path /name, value.",
                },
            },
            "required": ["plan_id", "operations"],
        },
        "required_scopes": ["write:jira-work"],
        "destructive": True,
    },
    {
        "capability_id": "jira.archive_plan",
        "provider": "jira",
        "description": "Archive a plan; list_plans hides it unless include_archived is set (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "plan_id": {
                    "type": "integer",
                    "description": "Plan ID, from list_plans.",
                    "x-enum-from": "jira.list_plans",
                    "x-enum-value-path": "$.plans[*].id",
                    "x-enum-label-path": "$.plans[*].name",
                }
            },
            "required": ["plan_id"],
        },
        "required_scopes": ["write:jira-work"],
        "destructive": True,
    },
    {
        "capability_id": "jira.trash_plan",
        "provider": "jira",
        "description": "Move a plan to the trash",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "plan_id": {
                    "type": "integer",
                    "description": "Plan ID, from list_plans.",
                    "x-enum-from": "jira.list_plans",
                    "x-enum-value-path": "$.plans[*].id",
                    "x-enum-label-path": "$.plans[*].name",
                }
            },
            "required": ["plan_id"],
        },
        "required_scopes": ["write:jira-work"],
        "destructive": True,
    },
    {
        "capability_id": "jira.duplicate_plan",
        "provider": "jira",
        "description": "Duplicate a plan under a new name",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "plan_id": {
                    "type": "integer",
                    "description": "Plan ID, from list_plans.",
                    "x-enum-from": "jira.list_plans",
                    "x-enum-value-path": "$.plans[*].id",
                    "x-enum-label-path": "$.plans[*].name",
                },
                "name": {"type": "string", "description": "Name of the new plan."},
            },
            "required": ["plan_id", "name"],
        },
        "required_scopes": ["write:jira-work"],
        "destructive": True,
    },
    {
        "capability_id": "jira.list_plan_teams",
        "provider": "jira",
        "description": "List Atlassian and plan-only teams in a plan (cursor paginated)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "plan_id": {
                    "type": "integer",
                    "description": "Plan ID, from list_plans.",
                    "x-enum-from": "jira.list_plans",
                    "x-enum-value-path": "$.plans[*].id",
                    "x-enum-label-path": "$.plans[*].name",
                },
                "cursor": {
                    "type": "string",
                    "description": "Cursor from next_cursor in the previous response.",
                },
                "max_results": _MAX_RESULTS_PROP,
            },
            "required": ["plan_id"],
        },
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.add_atlassian_team_to_plan",
        "provider": "jira",
        "description": "Add an existing Atlassian team to a plan with its planning style and capacity",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "plan_id": {
                    "type": "integer",
                    "description": "Plan ID, from list_plans.",
                    "x-enum-from": "jira.list_plans",
                    "x-enum-value-path": "$.plans[*].id",
                    "x-enum-label-path": "$.plans[*].name",
                },
                "team_id": {"type": "string", "description": "Atlassian team ID."},
                "planning_style": {
                    "type": "string",
                    "enum": ["Scrum", "Kanban"],
                    "description": "Planning style of the team.",
                },
                "capacity": {
                    "type": "number",
                    "description": "Team capacity per sprint or week.",
                },
                "issue_source_id": {
                    "type": "integer",
                    "description": "Issue source ID of the plan, from get_plan.",
                },
                "sprint_length": {
                    "type": "integer",
                    "description": "Sprint length in weeks.",
                },
            },
            "required": ["plan_id", "team_id", "planning_style"],
        },
        "required_scopes": ["write:jira-work"],
        "destructive": True,
    },
    {
        "capability_id": "jira.get_plan_atlassian_team",
        "provider": "jira",
        "description": "Get planning settings of an Atlassian team in a plan",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "plan_id": {
                    "type": "integer",
                    "description": "Plan ID, from list_plans.",
                    "x-enum-from": "jira.list_plans",
                    "x-enum-value-path": "$.plans[*].id",
                    "x-enum-label-path": "$.plans[*].name",
                },
                "team_id": {
                    "type": "string",
                    "description": "Atlassian team ID, from list_plan_teams.",
                },
            },
            "required": ["plan_id", "team_id"],
        },
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.update_plan_atlassian_team",
        "provider": "jira",
        "description": "Update an Atlassian team in a plan with JSON Patch operations",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "plan_id": {
                    "type": "integer",
                    "description": "Plan ID, from list_plans.",
                    "x-enum-from": "jira.list_plans",
                    "x-enum-value-path": "$.plans[*].id",
                    "x-enum-label-path": "$.plans[*].name",
                },
                "team_id": {
                    "type": "string",
                    "description": "Atlassian team ID, from list_plan_teams.",
                },
                "operations": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "JSON Patch operations, e.g. op replace, path /name, value.",
                },
            },
            "required": ["plan_id", "team_id", "operations"],
        },
        "required_scopes": ["write:jira-work"],
        "destructive": True,
    },
    {
        "capability_id": "jira.remove_atlassian_team_from_plan",
        "provider": "jira",
        "description": "Detach an Atlassian team from a plan; the team itself is kept",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "plan_id": {
                    "type": "integer",
                    "description": "Plan ID, from list_plans.",
                    "x-enum-from": "jira.list_plans",
                    "x-enum-value-path": "$.plans[*].id",
                    "x-enum-label-path": "$.plans[*].name",
                },
                "team_id": {
                    "type": "string",
                    "description": "Atlassian team ID, from list_plan_teams.",
                },
            },
            "required": ["plan_id", "team_id"],
        },
        "required_scopes": ["write:jira-work"],
        "destructive": True,
    },
    {
        "capability_id": "jira.create_plan_only_team",
        "provider": "jira",
        "description": "Create a team that exists only in a plan",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "plan_id": {
                    "type": "integer",
                    "description": "Plan ID, from list_plans.",
                    "x-enum-from": "jira.list_plans",
                    "x-enum-value-path": "$.plans[*].id",
                    "x-enum-label-path": "$.plans[*].name",
                },
                "name": {"type": "string", "description": "Name of the team."},
                "planning_style": {
                    "type": "string",
                    "enum": ["Scrum", "Kanban"],
                    "description": "Planning style of the team.",
                },
                "capacity": {
                    "type": "number",
                    "description": "Team capacity per sprint or week.",
                },
                "issue_source_id": {
                    "type": "integer",
                    "description": "Issue source ID of the plan, from get_plan.",
                },
                "member_account_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Account IDs of team members, from search_users.",
                },
                "sprint_length": {
                    "type": "integer",
                    "description": "Sprint length in weeks.",
                },
            },
            "required": ["plan_id", "name", "planning_style"],
        },
        "required_scopes": ["write:jira-work"],
        "destructive": True,
    },
    {
        "capability_id": "jira.get_plan_only_team",
        "provider": "jira",
        "description": "Get a team that exists only in one plan, with members and capacity",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "plan_id": {
                    "type": "integer",
                    "description": "Plan ID, from list_plans.",
                    "x-enum-from": "jira.list_plans",
                    "x-enum-value-path": "$.plans[*].id",
                    "x-enum-label-path": "$.plans[*].name",
                },
                "team_id": {
                    "type": "integer",
                    "description": "Plan-only team ID, from list_plan_teams.",
                },
            },
            "required": ["plan_id", "team_id"],
        },
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.update_plan_only_team",
        "provider": "jira",
        "description": "Update a plan-only team with JSON Patch operations",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "plan_id": {
                    "type": "integer",
                    "description": "Plan ID, from list_plans.",
                    "x-enum-from": "jira.list_plans",
                    "x-enum-value-path": "$.plans[*].id",
                    "x-enum-label-path": "$.plans[*].name",
                },
                "team_id": {
                    "type": "integer",
                    "description": "Plan-only team ID, from list_plan_teams.",
                },
                "operations": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "JSON Patch operations, e.g. op replace, path /name, value.",
                },
            },
            "required": ["plan_id", "team_id", "operations"],
        },
        "required_scopes": ["write:jira-work"],
        "destructive": True,
    },
    {
        "capability_id": "jira.delete_plan_only_team",
        "provider": "jira",
        "description": "Delete a team that exists only in one plan",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "plan_id": {
                    "type": "integer",
                    "description": "Plan ID, from list_plans.",
                    "x-enum-from": "jira.list_plans",
                    "x-enum-value-path": "$.plans[*].id",
                    "x-enum-label-path": "$.plans[*].name",
                },
                "team_id": {
                    "type": "integer",
                    "description": "Plan-only team ID, from list_plan_teams.",
                },
            },
            "required": ["plan_id", "team_id"],
        },
        "required_scopes": ["write:jira-work"],
        "destructive": True,
    },
    {
        "capability_id": "jira.archive_issues_by_jql",
        "provider": "jira",
        "description": "Archive issues matching JQL, as an async task",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "jql": {
                    "type": "string",
                    "description": "JQL selecting the issues to archive.",
                }
            },
            "required": ["jql"],
        },
        "required_scopes": ["write:jira-work"],
        "destructive": True,
    },
    {
        "capability_id": "jira.export_archived_issues",
        "provider": "jira",
        "description": "Export archived issues to a CSV emailed to the caller, as an async task",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "projects": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Project keys, from list_projects.",
                },
                "issue_types": {
                    "type": "array",
                    "items": {"type": "integer"},
                    "description": "Issue type IDs, from list_all_issue_types.",
                },
                "reporters": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Reporter account IDs, from search_users.",
                },
                "archived_by": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Account IDs of users who archived the issues.",
                },
                "archived_date_range": {
                    "type": "object",
                    "description": "Object with dateAfter and dateBefore, YYYY-MM-DD.",
                },
            },
        },
        "required_scopes": ["read:jira-work"],
        "destructive": True,
    },
    {
        "capability_id": "jira.get_issue_limit_report",
        "provider": "jira",
        "description": "Report issues close to or over Jira's per-issue limits",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "is_returning_keys": {
                    "type": "boolean",
                    "description": "Return issue keys instead of IDs.",
                }
            },
        },
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.get_issue_adf_limit_report",
        "provider": "jira",
        "description": "Report issues close to Jira's rich-text field size limits",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "is_returning_keys": {
                    "type": "boolean",
                    "description": "Return issue keys instead of IDs.",
                },
                "field_types": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Rich-text field types to check, e.g. description.",
                },
            },
        },
        "required_scopes": ["read:jira-work"],
    },
    {
        "capability_id": "jira.bulk_delete_worklogs",
        "provider": "jira",
        "description": "Delete up to 5000 worklogs from an issue",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "issue_id_or_key": _issue_prop(),
                "adjust_estimate": {
                    "type": "string",
                    "enum": ["leave", "auto"],
                    "description": "How to adjust the remaining estimate.",
                },
                "override_editable_flag": {
                    "type": "boolean",
                    "description": "Let an app edit worklogs it does not own.",
                },
                "worklog_ids": {
                    "type": "array",
                    "items": {"type": "integer"},
                    "description": "Worklog IDs, from list_worklogs.",
                },
            },
            "required": ["issue_id_or_key", "worklog_ids"],
        },
        "required_scopes": ["write:jira-work"],
        "destructive": True,
    },
    {
        "capability_id": "jira.bulk_move_worklogs",
        "provider": "jira",
        "description": "Move up to 5000 worklogs to another issue",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "issue_id_or_key": _issue_prop(),
                "adjust_estimate": {
                    "type": "string",
                    "enum": ["leave", "auto"],
                    "description": "How to adjust the remaining estimate.",
                },
                "override_editable_flag": {
                    "type": "boolean",
                    "description": "Let an app edit worklogs it does not own.",
                },
                "worklog_ids": {
                    "type": "array",
                    "items": {"type": "integer"},
                    "description": "Worklog IDs, from list_worklogs.",
                },
                "target_issue_id_or_key": {
                    "type": "string",
                    "description": "Issue to move the worklogs to, from search_issues.",
                },
            },
            "required": ["issue_id_or_key", "worklog_ids", "target_issue_id_or_key"],
        },
        "required_scopes": ["write:jira-work"],
        "destructive": True,
    },
    {
        "capability_id": "jira.bulk_set_issues_properties",
        "provider": "jira",
        "description": "Set properties on many issues by ID, as an async task",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "issue_ids": {
                    "type": "array",
                    "items": {"type": "integer"},
                    "description": "Issue IDs, from search_issues.",
                },
                "properties": {
                    "type": "object",
                    "description": "Map of property key to JSON value.",
                },
            },
            "required": ["issue_ids", "properties"],
        },
        "required_scopes": ["write:jira-work"],
        "destructive": True,
    },
    {
        "capability_id": "jira.bulk_set_issue_properties_by_issue",
        "provider": "jira",
        "description": "Set different properties on each of many issues, as an async task",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "issues": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "Objects with issueID and a properties map.",
                }
            },
            "required": ["issues"],
        },
        "required_scopes": ["write:jira-work"],
        "destructive": True,
    },
    {
        "capability_id": "jira.bulk_set_issue_property",
        "provider": "jira",
        "description": "Set one property on issues matching a filter, as an async task",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "property_key": {
                    "type": "string",
                    "description": "Issue property key to set.",
                },
                "value": {"description": "JSON value to store under the property key."},
                "expression": {
                    "type": "string",
                    "description": "Jira expression computing the value per issue.",
                },
                "filter": {
                    "type": "object",
                    "description": "Filter with entityIds, currentValue or hasProperty.",
                },
            },
            "required": ["property_key"],
        },
        "required_scopes": ["write:jira-work"],
        "destructive": True,
    },
    {
        "capability_id": "jira.bulk_delete_issue_property",
        "provider": "jira",
        "description": "Delete one property from many issues, as an async task",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "property_key": {
                    "type": "string",
                    "description": "Issue property key, from list_issue_property_keys.",
                },
                "issue_ids": {
                    "type": "array",
                    "items": {"type": "integer"},
                    "description": "Issue IDs to limit the delete to, from search_issues.",
                },
                "current_value": {
                    "description": "Only delete where the property has this value."
                },
            },
            "required": ["property_key"],
        },
        "required_scopes": ["write:jira-work"],
        "destructive": True,
    },
    {
        "capability_id": "jira.bulk_move_issues",
        "provider": "jira",
        "description": "Move issues to other projects and issue types, as an async task",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "target_to_sources_mapping": {
                    "type": "object",
                    "description": "Map of project,issueType target keys to issues and field mappings.",
                },
                "send_bulk_notification": {
                    "type": "boolean",
                    "description": "Send a bulk change notification email.",
                },
            },
            "required": ["target_to_sources_mapping"],
        },
        "required_scopes": ["write:jira-work"],
        "destructive": True,
    },
    {
        "capability_id": "jira.bulk_edit_dashboards",
        "provider": "jira",
        "description": "Change owner or permissions of many dashboards",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "action": {
                    "type": "string",
                    "enum": [
                        "changeOwner",
                        "changePermission",
                        "addPermission",
                        "removePermission",
                    ],
                    "description": "Bulk action.",
                },
                "dashboard_ids": {
                    "type": "array",
                    "items": {"type": "integer"},
                    "description": "Dashboard IDs, from list_dashboards.",
                },
                "change_owner_details": {
                    "type": "object",
                    "description": "Object with newOwner account ID and autofixName.",
                },
                "permission_details": {
                    "type": "object",
                    "description": "Object with sharePermissions and editPermissions.",
                },
                "extend_admin_permissions": {
                    "type": "boolean",
                    "description": "Use admin rights to edit dashboards the user does not own.",
                },
            },
            "required": ["action", "dashboard_ids"],
        },
        "required_scopes": ["write:jira-work"],
        "destructive": True,
    },
    {
        "capability_id": "jira.start_agent_sessions_batch",
        "provider": "jira",
        "description": "Start Rovo agent sessions on issues, each with its own agent and prompt",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "client_mutation_id": {
                    "type": "string",
                    "description": "Unique ID you choose for this request, so a retry does not start agents twice.",
                },
                "invocations": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "1 to 50 objects with agentId, issueId, requestId and userPrompt.",
                },
            },
            "required": ["client_mutation_id", "invocations"],
        },
        "required_scopes": ["write:jira-work"],
        "destructive": True,
    },
    {
        "capability_id": "jira.start_agent_sessions_uniform",
        "provider": "jira",
        "description": "Start one Rovo agent with one prompt on many issues",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "client_mutation_id": {
                    "type": "string",
                    "description": "Unique ID you choose for this request, so a retry does not start agents twice.",
                },
                "agent_id": {"type": "string", "description": "Rovo agent ID."},
                "issue_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Issue IDs, from search_issues.",
                },
                "user_prompt": {
                    "type": "string",
                    "description": "Prompt to give the agent.",
                },
            },
            "required": ["client_mutation_id", "agent_id", "issue_ids"],
        },
        "required_scopes": ["write:jira-work"],
        "destructive": True,
    },
    {
        "capability_id": "jira.list_invalid_jql_searches",
        "provider": "jira",
        "description": "List recent JQL searches that failed validation (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "account_id": {
                    "type": "string",
                    "description": "Only searches by this user, from search_users.",
                },
                "next_page_token": {
                    "type": "string",
                    "description": "Cursor from next_page_token in the previous response.",
                },
                "max_results": _MAX_RESULTS_PROP,
            },
        },
        "required_scopes": ["manage:jira-configuration"],
    },
    {
        "capability_id": "jira.convert_jql_user_identifiers",
        "provider": "jira",
        "description": "Convert usernames and user keys in JQL to account IDs",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "queries": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "JQL queries to convert.",
                }
            },
            "required": ["queries"],
        },
        "required_scopes": ["read:jira-user"],
    },
    {
        "capability_id": "jira.sanitize_jql",
        "provider": "jira",
        "description": "Remove references the user cannot see from JQL queries (admin)",
        "parameter_schema": {
            "type": "object",
            "properties": {
                "queries": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "Objects with query and an optional accountId.",
                }
            },
            "required": ["queries"],
        },
        "required_scopes": ["manage:jira-configuration"],
    },
    {
        "capability_id": "jira.list_board_projects_full",
        "provider": "jira",
        "description": "List all projects tied to a board, including via its filter",
        "parameter_schema": {
            "type": "object",
            "properties": {"board_id": _board_id_prop()},
            "required": ["board_id"],
        },
        "required_scopes": [
            "read:board-scope.admin:jira-software",
            "read:project:jira",
        ],
    },
]
